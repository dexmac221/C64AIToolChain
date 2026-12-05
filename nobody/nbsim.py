#!/usr/bin/env python3
"""Play a chapter in Python, with the same rules, parser and built-ins as
engine.c: a quick way to test walkthroughs, deaths and hints without the
emulator. Pictures show as their names.

nbsim.py [--story MODULE] CHAPTER "cmd|cmd|..."   (prints the transcript)"""
import importlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb

CAR, HERE = 0xFF, 0xFE
COND = {v[0]: (k, v[1]) for k, v in nb.COND.items()}
ACT = {v[0]: (k, v[1]) for k, v in nb.ACT.items()}
NB = {"r": 1, "o": 1, "l": 1, "f": 1, "c": 1, "b": 1, "p": 1, "s": 2}


def clean(t):
    t = t.replace("{p}", "\n\n").replace("{hi}", "").replace("{lo}", "").replace("{room}", "")
    return t.replace("{dim}", "")


class Sim:
    def __init__(self, num, story):
        ch = [c for c in story.CHAPTERS if c[0] == num][0]
        W = nb.World(); story.common(W); importlib.import_module(ch[2]).define(W)
        W.build_chapter(num, ch[1], ch[3])
        self.W = W
        self.rules = b"".join(W._rule_bytes(*r) for ep in sorted(W.rules, reverse=True)
                              for r in W.rules[ep] if ep) + \
            b"".join(W._rule_bytes(*r) for r in W.rules.get(0, [])) + b"\0"
        self.pics = [p.name for p in W.pics]
        self.room = W.room_ids[ch[3]]
        self.loc = [0] + [W._loc(o["loc"]) for o in W.objs]
        self.flags, self.cnt, self.rpic = set(), [0] * 16, {}
        self.dead = self.won = False
        self.score = self.turns = 0
        self.out = []
        self.flagname = {v: k for k, v in W.flags.items()}
        self.last = ""

    def say(self, sid):
        self.out.append(clean(self.W.pool.strings[sid]))

    def present(self, o):
        return self.loc[o] in (CAR, self.room)

    def look(self):
        r = self.W.rooms[self.room - 1]
        pic = self.rpic.get(self.room, self.W.pic_ids[r["pic"]])
        s = f"\n== {clean(self.W.pool.strings[r['name']])} [pic {self.pics[pic]}]\n" + \
            clean(self.W.pool.strings[r["desc"]])
        seen = [clean(self.W.pool.strings[o["name"]]) for i, o in enumerate(self.W.objs, 1)
                if self.loc[i] == self.room and not o["flags"] & nb.OF_SCENERY]
        if seen:
            s += " You can see " + ", ".join(seen) + "."
        s += " Exits: " + (", ".join(r["exits"]) or "none")
        self.out.append(s)

    def find(self, noun):
        any_ = 0
        for i, o in enumerate(self.W.objs, 1):
            if self.W.noun_ids[o["noun"].lower()] != noun:
                continue
            if self.loc[i] == CAR:
                return i
            if self.loc[i] == self.room:
                any_ = i | 0x100
            elif not any_:
                any_ = i
        return any_ & 0xFF

    def cond(self, p):
        r, ok = self.rules, True
        while r[p] in COND:
            name, kinds = COND[r[p]]
            a = r[p + 1:p + 1 + len(kinds)]
            if name == "in": ok &= self.room == a[0]
            elif name == "notin": ok &= self.room != a[0]
            elif name == "here": ok &= self.present(a[0])
            elif name == "nothere": ok &= not self.present(a[0])
            elif name == "carry": ok &= self.loc[a[0]] == CAR
            elif name == "notcarry": ok &= self.loc[a[0]] != CAR
            elif name == "at": ok &= self.loc[a[0]] == a[1]
            elif name == "flag": ok &= a[0] in self.flags
            elif name == "noflag": ok &= a[0] not in self.flags
            elif name == "cnt=": ok &= self.cnt[a[0]] == a[1]
            elif name == "cnt>": ok &= self.cnt[a[0]] > a[1]
            elif name == "cnt<": ok &= self.cnt[a[0]] < a[1]
            elif name == "chance": ok &= True
            p += 1 + len(kinds)
        return ok, p

    def act(self, p, end):
        r, done = self.rules, True
        while p < end:
            name, kinds = ACT[r[p]]
            a = r[p + 1:p + 1 + sum(NB[k] for k in kinds)]
            p += 1 + len(a)
            if name == "msg": self.say(a[0] | a[1] << 8)
            elif name == "goto": self.room = a[0]; self.look()
            elif name == "move": self.room = a[0]
            elif name == "put": self.loc[a[0]] = self.room if a[1] == HERE else a[1]
            elif name == "set": self.flags.add(a[0])
            elif name == "clr": self.flags.discard(a[0])
            elif name == "cnt": self.cnt[a[0]] = a[1]
            elif name == "inc": self.cnt[a[0]] = (self.cnt[a[0]] + 1) & 0xFF
            elif name == "dec": self.cnt[a[0]] = max(0, self.cnt[a[0]] - 1)
            elif name == "pic": self.out.append(f"[PICTURE {self.pics[a[0]]}]")
            elif name == "look": self.look()
            elif name == "score": self.score += a[0]
            elif name == "die": self.say(a[0] | a[1] << 8); self.out.append("*** DEAD ***"); self.dead = True; return True
            elif name == "win": self.say(a[0] | a[1] << 8); self.out.append("*** THE END ***"); self.won = True; return True
            elif name == "episode": self.out.append(f"[EPISODE {a[0]}]"); self.won = True; return True
            elif name == "cont": done = False
            elif name == "pause": self.out.append("[RETURN]")
            elif name == "roompic": self.rpic[a[0]] = a[1]
        return done

    def run_rules(self, v, n1, n2, daemon):
        r, i, hit = self.rules, 0, False
        while r[i]:
            ok_w = lambda want, got: want == 0 or want == got or (want == 0xFF and got == 0)
            if r[i + 1] == v and ok_w(r[i + 2], n1) and ok_w(r[i + 3], n2):
                ok, p = self.cond(i + 4)
                if ok:
                    hit = True
                    if self.act(p, i + r[i]) and not daemon:
                        return True
                    if self.dead or self.won:
                        return True
            i += r[i]
        return hit if daemon else False

    def parse(self, line):
        toks = []
        for w in line.split()[:8]:
            k = w.upper()[:10]
            if k not in self.W.words:
                self.out.append(f'I don\'t know the word "{w}".'); return None
            wid, t = self.W.words[k]
            if t != nb.W_NOISE:
                toks.append((wid, t))
        if not toks:
            self.out.append("Say that again?"); return None
        k = 1
        if toks[0][1] == nb.W_DIR: verb, k = nb.V_GO, 0
        elif toks[0][1] == nb.W_VERB: verb = toks[0][0]
        elif toks[0][1] == nb.W_NOUN: verb, k = nb.V_NOUN, 0
        else:
            self.out.append("(no verb)"); return None
        nouns = []
        for j in range(k, len(toks)):
            wid, t = toks[j]
            if t in (nb.W_PREP, nb.W_VERB): continue
            if t == nb.W_DIR and verb != nb.V_GO and j + 1 < len(toks): continue
            nouns.append(wid)
        n1 = nouns[0] if nouns else 0
        n2 = nouns[1] if len(nouns) > 1 else 0
        if verb == nb.V_LOOK and n1: verb = nb.V_EXAMINE
        return verb, n1, n2

    def builtin(self, verb, n1):
        W = self.W
        if verb == nb.V_GO:
            if not n1 or n1 > 12: self.out.append("Go where?"); return False
            r = W.rooms[self.room - 1]
            d = nb.DIR_SHORT[n1 - 1]
            if d not in r["exits"]: self.out.append("You can't go that way."); return False
            self.room = W.room_ids[r["exits"][d]]; self.look(); return True
        if verb == nb.V_LOOK: self.look(); return True
        if verb == nb.V_INV:
            inv = [clean(W.pool.strings[o["name"]]) for i, o in enumerate(W.objs, 1)
                   if self.loc[i] == CAR and not o["flags"] & nb.OF_SCENERY]
            self.out.append("You are carrying " + (", ".join(inv) or "nothing")); return True
        if verb == nb.V_WAIT: self.out.append("Time passes."); return True
        if verb == nb.V_HINT: self.out.append("PALLAS is silent."); return False
        if verb == nb.V_NOUN: self.out.append("Start with what you want to do."); return False
        if not n1: self.out.append("What do you want to do that to?"); return False
        o = self.find(n1)
        if not o or not self.present(o): self.out.append("You can't see that here."); return False
        ob = W.objs[o - 1]
        if verb == nb.V_EXAMINE: self.say(ob["desc"]); return True
        if verb == nb.V_TAKE:
            if self.loc[o] == CAR: self.out.append("You already have it.")
            elif not ob["flags"] & nb.OF_PORTABLE: self.out.append("That isn't going anywhere.")
            else: self.loc[o] = CAR; self.out.append("Taken.")
            return True
        if verb == nb.V_DROP:
            if self.loc[o] != CAR: self.out.append("You aren't carrying that.")
            else: self.loc[o] = self.room; self.out.append("Dropped.")
            return True
        self.out.append("That doesn't get you anywhere."); return False

    def command(self, line):
        self.out.append(f"\n> {line}")
        pr = self.parse(line)
        if not pr: return
        verb, n1, n2 = pr
        if self.dead or self.won:
            self.out.append("(over: restore/restart)"); return
        took = True
        if not self.run_rules(verb, n1, n2, False):
            took = self.builtin(verb, n1)
        if took and not self.dead and not self.won and verb != nb.V_HINT:
            self.turns += 1
            self.run_rules(nb.V_TURN, 0, 0, True)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", default="story")
    ap.add_argument("chapter", type=int)
    ap.add_argument("commands")
    args = ap.parse_args()
    s = Sim(args.chapter, importlib.import_module(args.story))
    s.look()
    for c in args.commands.split("|"):
        s.command(c)
    print("\n".join(s.out))
    print(f"\n[score {s.score}, turns {s.turns}, flags {sorted(s.flagname[f] for f in s.flags)}]")
