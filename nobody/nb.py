#!/usr/bin/env python3
"""NOBODY content library: text compression, line pictures, the world DSL
and the nobody.dat blob. nobodygen.py is the command that runs it."""
import argparse
import collections
import os
import struct
import sys

# ---------------------------------------------------------------- text

T_END, T_NL, T_PARA, T_HI, T_LO, T_ROOM, T_DIM = 0x00, 0x7F, 0x7E, 0x7D, 0x7C, 0x7B, 0x7A
MARKUP = {"\n": T_NL, "{p}": T_PARA, "{hi}": T_HI, "{lo}": T_LO, "{room}": T_ROOM, "{dim}": T_DIM}


def screencodes(s):
    """ASCII text -> VDC screen codes of the lower/upper character set."""
    out = []
    for ch in s:
        o = ord(ch)
        if "a" <= ch <= "z":
            out.append(o - 0x60)
        elif "A" <= ch <= "Z":
            out.append(o)
        elif 0x20 <= o <= 0x3F:
            out.append(o)
        elif ch == "[":
            out.append(27)
        elif ch == "]":
            out.append(29)
        else:
            raise ValueError(f"character {ch!r} has no screen code in {s!r}")
    return out


def tokens(s):
    """Split text into markup codes and plain runs."""
    i = 0
    run = ""
    while i < len(s):
        for m, code in MARKUP.items():
            if s.startswith(m, i):
                if run:
                    yield run
                    run = ""
                yield code
                i += len(m)
                break
        else:
            run += s[i]
            i += 1
    if run:
        yield run


class TextPool:
    """Strings compressed with a 128-word dictionary (codes $80-$FF)."""

    def __init__(self):
        self.strings = []
        self.ids = {}

    def add(self, key, text):
        if key in self.ids:
            raise ValueError(f"duplicate string {key}")
        self.ids[key] = len(self.strings)
        self.strings.append(text)
        return self.ids[key]

    def build(self):
        count = collections.Counter()
        for s in self.strings:
            for t in tokens(s):
                if isinstance(t, str):
                    for w in t.split(" "):
                        if len(w) >= 3:
                            count[w + " "] += 1
        scored = sorted(count, key=lambda w: -(len(w) - 1) * count[w])
        self.words = [w for w in scored if count[w] > 1][:128]
        self.wordcode = {w: 0x80 + i for i, w in enumerate(self.words)}
        dict_index, dict_data = [], []
        for w in self.words:
            dict_index.append(len(self.words) * 2 + len(dict_data))
            sc = screencodes(w)
            dict_data += [len(sc)] + sc
        self.dict_blob = b"".join(struct.pack("<H", o) for o in dict_index) + bytes(dict_data)
        self.encoded = [self.encode(s) for s in self.strings]
        raw = sum(len(s) for s in self.strings)
        packed = sum(len(e) for e in self.encoded)
        return raw, packed

    def encode(self, s):
        out = []
        for t in tokens(s):
            if isinstance(t, int):
                out.append(t)
                continue
            i = 0
            while i < len(t):
                at_word = i == 0 or t[i - 1] == " "
                hit = None
                if at_word:
                    j = t.find(" ", i)
                    if j >= 0:
                        w = t[i:j + 1]
                        if w in self.wordcode:
                            hit = w
                if hit:
                    out.append(self.wordcode[hit])
                    i += len(hit)
                else:
                    out += screencodes(t[i])
                    i += 1
        out.append(T_END)
        return bytes(out)


# ------------------------------------------------------------- pictures

PIC_END, PIC_PAL, PIC_CLEAR, PIC_PEN, PIC_MOVE, PIC_LINE, PIC_RECT, PIC_DITHER, PIC_PLOT = range(9)

C64_RGB = [
    (0, 0, 0), (255, 255, 255), (129, 51, 56), (117, 206, 200),
    (142, 60, 151), (86, 172, 77), (46, 44, 155), (237, 241, 113),
    (142, 80, 41), (85, 56, 0), (196, 108, 113), (74, 74, 74),
    (123, 123, 123), (169, 255, 159), (112, 109, 235), (178, 178, 178),
]
BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW = range(8)
ORANGE, BROWN, PINK, DGREY, GREY, LGREEN, LBLUE, LGREY = range(8, 16)


def clamp(v, hi):
    return max(0, min(hi, int(round(v))))


class Pic:
    """A line picture: a list of opcodes, and a rasteriser identical to gfx.c."""

    def __init__(self, name):
        self.name = name
        self.ops = []
        self.pal_ = (BLACK, BLUE, PURPLE, CYAN)

    # ---- authoring
    def pal(self, bg, c1, c2, c3):
        self.pal_ = (bg, c1, c2, c3)
        self.ops.append((PIC_PAL, bg, c1, c2, c3))
        self.ops.append((PIC_CLEAR,))
        return self

    def pen(self, c):
        self.ops.append((PIC_PEN, c))
        return self

    def move(self, x, y):
        self.ops.append((PIC_MOVE, clamp(x, 159), clamp(y, 199)))
        return self

    def line(self, x, y):
        self.ops.append((PIC_LINE, clamp(x, 159), clamp(y, 199)))
        return self

    def poly(self, pts, pen=None, closed=False):
        if pen is not None:
            self.pen(pen)
        self.move(*pts[0])
        for p in pts[1:]:
            self.line(*p)
        if closed:
            self.line(*pts[0])
        return self

    def seg(self, x0, y0, x1, y1, pen=None):
        return self.poly([(x0, y0), (x1, y1)], pen)

    def rect(self, x0, y0, x1, y1, pen=None, dither=False):
        if pen is not None:
            self.pen(pen)
        x0, x1 = sorted((clamp(x0, 159), clamp(x1, 159)))
        y0, y1 = sorted((clamp(y0, 199), clamp(y1, 199)))
        self.ops.append((PIC_DITHER if dither else PIC_RECT, x0, y0, x1, y1))
        return self

    def plot(self, x, y, pen=None):
        if pen is not None:
            self.pen(pen)
        self.ops.append((PIC_PLOT, clamp(x, 159), clamp(y, 199)))
        return self

    def glow(self, pts, core=3, halo=1, closed=False):
        """A neon tube: a halo one pixel either side, then the bright core."""
        self.pen(halo)
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            self.poly([(x + dx, y + dy) for x, y in pts], closed=closed)
        self.poly(pts, core, closed)
        return self

    # ---- output
    def blob(self):
        out = []
        for op in self.ops:
            out += op
        out.append(PIC_END)
        return bytes(out)

    def render(self):
        """Rasterise exactly like gfx.c: returns 200 rows of 160 pen values."""
        px = [[0] * 160 for _ in range(200)]
        pen = 3
        cx = cy = 0

        def plot(x, y):
            if 0 <= x < 160 and 0 <= y < 200:
                px[y][x] = pen

        for op in self.ops:
            k = op[0]
            if k == PIC_CLEAR:
                px = [[0] * 160 for _ in range(200)]
            elif k == PIC_PEN:
                pen = op[1]
            elif k == PIC_MOVE:
                cx, cy = op[1], op[2]
            elif k == PIC_LINE:
                x1, y1 = op[1], op[2]
                x, y = cx, cy
                dx, sx = abs(x1 - x), (1 if x1 >= x else -1)
                dy, sy = abs(y1 - y), (1 if y1 >= y else -1)
                err = dx - dy
                while True:
                    plot(x, y)
                    if x == x1 and y == y1:
                        break
                    e2 = err * 2
                    if e2 > -dy:
                        err -= dy
                        x += sx
                    if e2 < dx:
                        err += dx
                        y += sy
                cx, cy = x1, y1
            elif k in (PIC_RECT, PIC_DITHER):
                _, x0, y0, x1, y1 = op
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        if k == PIC_RECT or ((x ^ y) & 1) == 0:
                            plot(x, y)
            elif k == PIC_PLOT:
                plot(op[1], op[2])
        return px

    def png(self, path):
        from PIL import Image
        rows = self.render()
        cols = [C64_RGB[c] for c in self.pal_]
        img = Image.new("RGB", (160, 200))
        img.putdata([cols[v] for row in rows for v in row])
        img.resize((640, 400), Image.NEAREST).save(path)


# ------------------------------------------------------------ the world

# engine numbers, the same as engine.h
V_GO, V_LOOK, V_INV, V_EXAMINE, V_TAKE, V_DROP, V_WAIT = 1, 2, 3, 4, 5, 6, 7
V_SAVE, V_RESTORE, V_RESTART, V_HINT, V_AGAIN, V_MENU, V_TURN = 8, 9, 10, 11, 12, 13, 0xFE
V_NOUN = 0xFD                            # a command that starts with a noun
W_VERB, W_NOUN, W_DIR, W_PREP, W_NOISE = 1, 2, 3, 4, 5
L_NOWHERE, L_CARRIED, L_HERE = 0, 0xFF, 0xFE
OF_PORTABLE, OF_SCENERY = 1, 2
COND = {"in": (0x01, "r"), "notin": (0x02, "r"), "here": (0x03, "o"), "nothere": (0x04, "o"),
        "carry": (0x05, "o"), "notcarry": (0x06, "o"), "at": (0x07, "ol"), "flag": (0x08, "f"),
        "noflag": (0x09, "f"), "cnt=": (0x0A, "cb"), "cnt>": (0x0B, "cb"), "cnt<": (0x0C, "cb"),
        "chance": (0x0D, "b")}
ACT = {"msg": (0x40, "s"), "goto": (0x41, "r"), "put": (0x42, "ol"), "set": (0x43, "f"),
       "clr": (0x44, "f"), "cnt": (0x45, "cb"), "inc": (0x46, "c"), "dec": (0x47, "c"),
       "pic": (0x48, "p"), "look": (0x49, ""), "score": (0x4A, "b"), "die": (0x4B, "s"),
       "episode": (0x4C, "b"), "win": (0x4D, "s"), "cont": (0x4E, ""), "pause": (0x4F, ""),
       "move": (0x50, "r"), "roompic": (0x51, "rp")}
DIRS = ["north", "south", "east", "west", "northeast", "northwest",
        "southeast", "southwest", "up", "down", "in", "out"]

# the engine's own messages, in the order of their fixed ids (msg.h)
ENGINE_MSGS = [
    "M_GAMENAME", "M_DONTKNOW", "M_DONTKNOW2", "M_HUH", "M_NOVERB", "M_WHERE", "M_CANTGO",
    "M_WAIT", "M_SAVED", "M_NOSAVE", "M_RESTORED", "M_RESTARTED", "M_NOHINT", "M_WHAT",
    "M_NOTHERE", "M_ALREADY", "M_CANTTAKE", "M_TAKEN", "M_DONTHAVE", "M_DROPPED", "M_CANTDO",
    "M_CARRYING", "M_CARRYNONE", "M_YOUSEE", "M_COMMA", "M_AND", "M_PERIOD", "M_EXITS",
    "M_NONE"] + [f"M_DIR{i}" for i in range(12)] + [
    "M_PRESSKEY", "M_DEAD", "M_THEEND", "M_DEADHINT", "M_WONHINT", "M_MENU", "M_LOADING"]
DIR_SHORT = ["n", "s", "e", "w", "ne", "nw", "se", "sw", "u", "d", "in", "out"]

# limits of the bank-0 tables in engine.c
VOCAB_MAX, ROOMS_MAX, OBJS_MAX, RULES_MAX = 0x1000, 64, 254, 0xA000 - 0x8F40


# condition / action helpers for the content files
def In(r): return ("in", r)
def NotIn(r): return ("notin", r)
def Here(o): return ("here", o)
def NotHere(o): return ("nothere", o)
def Carry(o): return ("carry", o)
def NotCarry(o): return ("notcarry", o)
def At(o, loc): return ("at", o, loc)
def Flag(f): return ("flag", f)
def NoFlag(f): return ("noflag", f)
def CntEq(c, v): return ("cnt=", c, v)
def CntGt(c, v): return ("cnt>", c, v)
def CntLt(c, v): return ("cnt<", c, v)
def Chance(p): return ("chance", p)
def Msg(t): return ("msg", t)
def Goto(r): return ("goto", r)
def Move(r): return ("move", r)
def RoomPic(r, p): return ("roompic", r, p)
def Put(o, loc): return ("put", o, loc)
def Set(f): return ("set", f)
def Clr(f): return ("clr", f)
def Cnt(c, v): return ("cnt", c, v)
def Inc(c): return ("inc", c)
def Dec(c): return ("dec", c)
def ShowPic(p): return ("pic", p)
def Look(): return ("look",)
def Score(n): return ("score", n)
def Die(t): return ("die", t)
def Win(t): return ("win", t)
def Episode(n): return ("episode", n)
def Cont(): return ("cont",)
def Pause(): return ("pause",)


class World:
    def __init__(self):
        self.pool = TextPool()
        self.texts = {}                         # text -> string id
        self.consts = {}                        # world.h name -> value
        self.words = {}                         # WORD -> (id, type)
        self.verb_ids = {}                      # canonical verb -> id
        self.noun_ids = {}                      # canonical noun -> id
        self.next_verb, self.next_noun = 20, 20
        self.rooms, self.room_ids = [], {}
        self.objs, self.obj_ids = [], {}
        self.flags, self.counters = {}, {}
        self.pics, self.pic_ids = [], {}
        self.rules = collections.defaultdict(list)
        self.card_ = None                       # (picture, intro text)
        self.start = None
        engine_verbs = [
            (V_GO, "go walk run head"), (V_LOOK, "look l"), (V_INV, "inventory inv i"),
            (V_EXAMINE, "examine x inspect check read search"), (V_TAKE, "take get grab pick"),
            (V_DROP, "drop leave discard"), (V_WAIT, "wait z"), (V_SAVE, "save"),
            (V_RESTORE, "restore load"), (V_RESTART, "restart"), (V_HINT, "hint help"),
            (V_AGAIN, "again g"), (V_MENU, "menu chapters")]
        for vid, words in engine_verbs:
            canon = words.split()[0]
            self.verb_ids[canon] = vid
            for w in words.split():
                self._word(w, vid, W_VERB)
        for i, (long, short) in enumerate(zip(DIRS, DIR_SHORT)):
            self._word(long, i + 1, W_DIR)
            self._word(short, i + 1, W_DIR)
            self.noun_ids[long] = i + 1
        self._word("enter", 11, W_DIR)
        self._word("exit", 12, W_DIR)
        for w in "with on onto at to into from under over through about behind using".split():
            self._word(w, 1, W_PREP)
        for w in ("the a an some my your this that it please and then "
                  "service steel grey gray black old red pink big small little large neon "
                  "burning cracked status security achaean").split():
            self._word(w, 1, W_NOISE)

    # ---- words
    def _word(self, w, wid, wtype):
        key = w.upper()[:10]
        old = self.words.get(key)
        if old and old != (wid, wtype):
            raise ValueError(f"word {w} already means {old}")
        self.words[key] = (wid, wtype)

    def verb(self, *words):
        canon = words[0].lower()
        if canon not in self.verb_ids:
            self.verb_ids[canon] = self.next_verb
            self.next_verb += 1
        for w in words:
            self._word(w, self.verb_ids[canon], W_VERB)
        return canon

    def noun(self, *words):
        canon = words[0].lower()
        if canon not in self.noun_ids:
            self.noun_ids[canon] = self.next_noun
            self.next_noun += 1
        for w in words:
            self._word(w, self.noun_ids[canon], W_NOUN)
        return canon

    def verb_id(self, v):
        if v == "TURN":
            return V_TURN
        if v == "NOUN":
            return V_NOUN
        if v.lower() not in self.verb_ids:
            raise KeyError(f"unknown verb {v}")
        return self.verb_ids[v.lower()]

    def noun_id(self, n):
        if n is None:
            return 0
        if n == "-":
            return 0xFF
        if n.lower() not in self.noun_ids:
            raise KeyError(f"unknown noun {n}")
        return self.noun_ids[n.lower()]

    # ---- texts
    def text(self, t, key=None):
        if t in self.texts and key is None:
            return self.texts[t]
        sid = self.pool.add(key or f"t{len(self.pool.strings)}", t)
        if key is None:
            self.texts[t] = sid
        return sid

    def const_text(self, name, t):
        self.consts[name] = self.text(t, key=name)
        return self.consts[name]

    # ---- pictures, rooms, objects
    def pic(self, p):
        if p.name in self.pic_ids:
            raise ValueError(f"duplicate picture {p.name}")
        self.pic_ids[p.name] = len(self.pics)
        self.pics.append(p)
        return p.name

    def room(self, key, name, desc, pic, exits=None):
        if key in self.room_ids:
            raise ValueError(f"duplicate room {key}")
        self.rooms.append(dict(key=key, name=self.text(name), desc=self.text(desc),
                               pic=pic, exits=exits or {}))
        self.room_ids[key] = len(self.rooms)
        return key

    def obj(self, key, noun, name, desc, loc=None, portable=False, scenery=False):
        if key in self.obj_ids:
            raise ValueError(f"duplicate object {key}")
        if noun.lower() not in self.noun_ids:
            self.noun(noun)
        self.objs.append(dict(key=key, noun=noun, name=self.text(name), desc=self.text(desc),
                              loc=loc, flags=(OF_PORTABLE if portable else 0) |
                              (OF_SCENERY if scenery else 0)))
        self.obj_ids[key] = len(self.objs)
        return key

    def card(self, pic, intro):
        """The chapter's title card: a picture and an intro, then RETURN."""
        self.card_ = (pic, self.text(intro))

    def rule(self, ep, verb, n1=None, n2=None, when=(), do=()):
        self.rules[ep].append((verb, n1, n2, list(when), list(do)))

    # ---- resolving
    def _loc(self, loc):
        if loc is None or loc == "nowhere":
            return L_NOWHERE
        if loc == "carried":
            return L_CARRIED
        if loc == "here":
            return L_HERE
        return self.room_ids[loc]

    def _num(self, table, name, limit):
        if name not in table:
            if len(table) >= limit:
                raise ValueError(f"too many of {name}")
            table[name] = len(table)
        return table[name]

    def _args(self, kinds, args):
        out = []
        for k, a in zip(kinds, args):
            if k == "r":
                out.append(self.room_ids[a])
            elif k == "o":
                out.append(self.obj_ids[a])
            elif k == "l":
                out.append(self._loc(a))
            elif k == "f":
                out.append(self._num(self.flags, a, 256))
            elif k == "c":
                out.append(self._num(self.counters, a, 15))
            elif k == "b":
                out.append(int(a))
            elif k == "p":
                out.append(self.pic_ids[a])
            elif k == "s":
                sid = self.text(a)
                out += [sid & 0xFF, sid >> 8]
        if len(args) != len(kinds):
            raise ValueError(f"wrong arguments {args} for {kinds}")
        return out

    def _rule_bytes(self, verb, n1, n2, when, do):
        body = []
        for c in when:
            code, kinds = COND[c[0]]
            body += [code] + self._args(kinds, c[1:])
        for a in do:
            code, kinds = ACT[a[0]]
            body += [code] + self._args(kinds, a[1:])
        rec = [len(body) + 4, self.verb_id(verb), self.noun_id(n1), self.noun_id(n2)] + body
        if rec[0] > 255:
            raise ValueError(f"rule too long: {verb} {n1} {n2}")
        return bytes(rec)

    # ---- output
    def engine_texts(self, texts):
        """The engine's own messages, at the fixed ids of msg.h."""
        for i, name in enumerate(ENGINE_MSGS):
            if self.const_text(name, texts[name]) != i:
                raise ValueError(f"engine text {name} must be added first")
        self.consts["M_DIR"] = self.consts["M_DIR0"]

    def _assemble(self, kind, info, tables=()):
        """header, dictionary, strings, pictures, the info block, then any
        tables; info(offsets) gets the offset of every table by name."""
        raw, packed = self.pool.build()
        s_offs, s_data = index_blob(self.pool.encoded)
        p_blobs = [p.blob() for p in self.pics]
        for p, b in zip(self.pics, p_blobs):
            assert len(b) <= 6000, f"picture {p.name} is {len(b)} bytes"
        for k, e in zip(self.pool.ids, self.pool.encoded):
            assert len(e) <= 1200, f"string {k} is {len(e)} bytes"
        assert len(self.pool.dict_blob) <= 1400
        p_offs, p_data = index_blob(p_blobs)
        pos = 16
        layout = {}
        for name, size in [("dict", len(self.pool.dict_blob)), ("sidx", 2 * len(s_offs)),
                           ("sdata", len(s_data)), ("pidx", 2 * len(p_offs)),
                           ("pdata", len(p_data)), ("info", len(info({})))] + \
                [(n, len(d)) for n, d in tables]:
            layout[name] = pos
            pos += size
        blob = bytearray(b"NB" + struct.pack("<HHHHHHBB", layout["dict"], layout["sidx"],
                                             len(self.pool.strings), layout["pidx"],
                                             len(self.pics), layout["info"], kind, 1))
        blob += self.pool.dict_blob
        blob += b"".join(struct.pack("<H", layout["sdata"] + o) for o in s_offs)
        blob += s_data
        blob += b"".join(struct.pack("<H", layout["pdata"] + o) for o in p_offs)
        blob += p_data
        blob += info(layout)
        for _, d in tables:
            blob += d
        assert len(blob) == pos
        stats = dict(blob=len(blob), text_raw=raw, text_packed=packed, pictures=len(self.pics),
                     pic_bytes=len(p_data))
        return bytes(blob), stats

    def build_menu(self, title_pic, title_text, chapters):
        """The menu file: title picture and text, and the chapter names."""
        assert 1 <= len(chapters) <= 9
        tid = self.text(title_text)
        cids = [self.text(c) for c in chapters] + [0] * (9 - len(chapters))
        def info(_):
            return struct.pack("<BBH9H", self.pic_ids[title_pic], len(chapters), tid, *cids)
        return self._assemble(0, info)

    def build_chapter(self, number, name, start_room):
        """One chapter: everything the engine needs to play it, alone."""
        name_id = self.text(name)
        rules = b"".join(self._rule_bytes(*r) for ep in sorted(self.rules, reverse=True)
                         for r in self.rules[ep] if ep) + \
            b"".join(self._rule_bytes(*r) for r in self.rules.get(0, [])) + b"\0"
        if len(rules) > RULES_MAX:
            raise ValueError(f"chapter {number} rules too big: {len(rules)} > {RULES_MAX}")
        vocab = b""
        for w, (wid, wtype) in sorted(self.words.items()):
            vocab += bytes([len(w)]) + w.encode("ascii") + bytes([wid, wtype])
        vocab += b"\0"
        assert len(vocab) <= VOCAB_MAX, f"vocabulary {len(vocab)} > {VOCAB_MAX}"
        assert len(self.rooms) <= ROOMS_MAX and len(self.objs) <= OBJS_MAX
        rooms = b""
        for r in self.rooms:
            ex = [0] * 12
            for d, dest in r["exits"].items():
                ex[DIR_SHORT.index(d)] = self.room_ids[dest]
            rooms += struct.pack("<HHB", r["name"], r["desc"], self.pic_ids[r["pic"]]) + bytes(ex)
        objs = b""
        for o in self.objs:
            objs += struct.pack("<BHHBB", self.noun_ids[o["noun"].lower()], o["name"], o["desc"],
                                self._loc(o["loc"]), o["flags"])
        card_pic, intro = (self.pic_ids[self.card_[0]], self.card_[1]) if self.card_ else (255, 0)
        tables = [("vocab", vocab), ("rooms", rooms), ("objs", objs), ("rules", rules)]
        def info(at):
            return struct.pack("<HHHHHHHHBBBBHH",
                               at.get("vocab", 0), len(vocab), at.get("rooms", 0), len(self.rooms),
                               at.get("objs", 0), len(self.objs), at.get("rules", 0), len(rules),
                               number, self.room_ids[start_room], card_pic, 0, name_id, intro)
        blob, stats = self._assemble(1, info, tables)
        stats.update(rooms=len(self.rooms), objects=len(self.objs), words=len(self.words),
                     vocab=len(vocab), flags=len(self.flags), rules=len(rules))
        return blob, stats


def write_msg_h(path):
    """msg.h: the engine message ids, the same for every adventure."""
    with open(path, "w") as f:
        f.write("/* generated by nb.py - the engine's message ids, fixed for every "
                "adventure */\n#ifndef MSG_H\n#define MSG_H\n")
        for i, name in enumerate(ENGINE_MSGS):
            f.write(f"#define {name} {i}\n")
        f.write(f"#define M_DIR {ENGINE_MSGS.index('M_DIR0')}\n#endif\n")


def index_blob(items):
    """count+1 offsets (relative to the item data start) + the items."""
    offs, data = [], b""
    for it in items:
        offs.append(len(data))
        data += it
    offs.append(len(data))
    return offs, data
