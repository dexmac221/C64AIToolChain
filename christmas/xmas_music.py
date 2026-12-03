#!/usr/bin/env python3
"""
xmas_music.py - the tune of the 2026 Christmas demo, as data for
xmas_sound.s (the FULGOR driver without its sound effects).

A medley in G major, a row every six frames (sixteenths at 125 BPM):
two bars of sleigh bells, "Jingle Bells" (verse and chorus), then "We
Wish You a Merry Christmas" twice, and round again. Both songs are
traditional (Pierpont 1857; English West Country carol).

  voice 0  bass on the strong beats, sleigh bells on the others
  voice 1  the chords, broken in eighths on a soft triangle
  voice 2  the melody, pulse with a slow vibrato

No filter anywhere: an SX-64 has a 6581, and 6581 filters differ from
chip to chip.

Pattern bytes: $00-$5F a note (C-0 = 0), $60 a rest, $80+n rows per
note = n+1, $A0+n instrument n, $FF end. Wavetable steps are (control,
note): note with bit 7 set is absolute, otherwise added to the played
note; control 0 jumps to the step named by the note byte.
"""

import os

NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7,
        "G#": 8, "A": 9, "A#": 10, "B": 11}


def n(name):
    """'A4' -> note number (C0 = 0)."""
    return NOTE[name[:-1]] + 12 * int(name[-1])


ABS = 0x80
I_BASS, I_BELL, I_HARP, I_LEAD = range(4)
INSTR = [  # (attack/decay, sustain/release, wavetable)
    (0x09, 0x00, [(0x41, 0), ("loop", 0)]),                          # bass: a plucked pulse
    (0x05, 0x00, [(0x81, ABS | 88), (0x81, ABS | 92), (0x81, ABS | 86),
                  (0x81, ABS | 94), ("loop", 0)]),                    # sleigh bells: shimmering noise
    (0x0A, 0x04, [(0x11, 12), (0x11, 0), ("loop", 1)]),             # harp: triangle with a ping
    (0x09, 0xA9, [(0x41, 0), ("loop", 0)]),                          # lead: pulse, vibrato in the driver
]

# chord name -> (pitch class, intervals of the broken chord)
CHORDS = {
    "G": (7, (0, 4, 7, 12)), "C": (0, (0, 4, 7, 12)), "D": (2, (0, 4, 7, 12)),
    "D7": (2, (0, 4, 7, 10)), "A": (9, (0, 4, 7, 12)), "A7": (9, (0, 4, 7, 10)),
    "B7": (11, (0, 4, 7, 10)), "Em": (4, (0, 3, 7, 12)),
}


def place(pc, lo):
    """The pitch class pc as the first note at or above lo."""
    v = lo - lo % 12 + pc
    return v + 12 if v < lo else v


def bass_bar(chords, beats):
    """chords: [(name, beats)]. Bass on the first beat of each chord (and
    the fifth on beat 3 of a 4/4 bar), sleigh bells on the rest."""
    ev = []
    b = 0
    for name, nb in chords:
        pc = CHORDS[name][0]
        root = place(pc, 28)
        fifth = root + 7 if root + 7 <= 39 else root - 5
        for k in range(nb):
            if k == 0:
                ev.append((I_BASS, root, 4))
            elif beats == 4 and b + k == 2:
                ev.append((I_BASS, fifth, 4))
            else:
                ev.append((I_BELL, 60, 4))
        b += nb
    return ev


def harp_bar(chords, beats):
    up_down = [0, 1, 2, 3, 2, 1, 2, 3][:beats * 2]
    ev = []
    i = 0
    for name, nb in chords:
        pc, iv = CHORDS[name]
        root = place(pc, 40)
        for k in range(nb * 2):
            ev.append((I_HARP, root + iv[up_down[i]], 2))
            i += 1
    return ev


def lead_bar(text, rows):
    ev = []
    for tok in text.split():
        name, r = tok.split(":")
        ev.append((I_LEAD, None if name == "-" else n(name), int(r)))
    assert sum(e[2] for e in ev) == rows, (text, rows)
    return ev


# ------------------------------------------------------------------ score
INTRO = [(["G"], "-:16"), (["D7"], "-:16")]

VERSE = [  # "Dashing through the snow..."
    ("G", "D5:4 B4:4 A4:4 G4:4"),
    ("G", "D4:12 D4:2 D4:2"),
    ("G", "D4:4 B4:4 A4:4 G4:4"),
    ("C", "E4:16"),
    ("C", "E4:4 C5:4 B4:4 A4:4"),
    ("D", "F#4:16"),
    ("D7", "D5:4 D5:4 C5:4 A4:4"),
    ("G", "B4:16"),
    ("G", "D5:4 B4:4 A4:4 G4:4"),
    ("G", "D4:12 -:4"),
    ("G", "D4:4 B4:4 A4:4 G4:4"),
    ("C", "E4:12 E4:4"),
    ("C", "E4:4 C5:4 B4:4 A4:4"),
    ("D", "D5:4 D5:4 D5:4 D5:4"),
    ("D7", "E5:4 D5:4 C5:4 A4:4"),
    ("G", "G4:12 -:4"),
]
CHORUS = [  # "Jingle bells, jingle bells..."
    ("G", "B4:4 B4:4 B4:8"),
    ("G", "B4:4 B4:4 B4:8"),
    ("G", "B4:4 D5:4 G4:6 A4:2"),
    ("G", "B4:16"),
    ("C", "C5:4 C5:4 C5:6 C5:2"),
    ("G", "C5:4 B4:4 B4:4 B4:2 B4:2"),
    ("A7", "B4:4 A4:4 A4:4 B4:4"),
    ("D", "A4:8 D5:8"),
    ("G", "B4:4 B4:4 B4:8"),
    ("G", "B4:4 B4:4 B4:8"),
    ("G", "B4:4 D5:4 G4:6 A4:2"),
    ("G", "B4:16"),
    ("C", "C5:4 C5:4 C5:6 C5:2"),
    ("G", "C5:4 B4:4 B4:4 B4:2 B4:2"),
    ("D7", "D5:4 D5:4 C5:4 A4:4"),
    ("G", "G4:16"),
]
WEWISH = [  # 3/4, after a bar with the pickup "We"
    (["G"], "G4:4 G4:2 A4:2 G4:2 F#4:2"),
    (["C"], "E4:4 C4:4 E4:4"),
    (["A7"], "A4:4 A4:2 B4:2 A4:2 G4:2"),
    (["D"], "F#4:4 D4:4 F#4:4"),
    (["B7"], "B4:4 B4:2 C5:2 B4:2 A4:2"),
    (["Em"], "G4:4 E4:4 D4:2 D4:2"),
    (["C", "C", "D"], "E4:4 A4:4 F#4:4"),
]


def score():
    """[(chords [(name, beats)], beats, lead text)] bar by bar."""
    bars = []
    for ch, lead in INTRO:
        bars.append(([(ch[0], 4)], 4, lead))
    for ch, lead in VERSE + CHORUS:
        bars.append(([(ch, 4)], 4, lead))
    bars.append(([("G", 3)], 3, "-:8 D4:4"))
    for ending in ("G4:8 D4:4", "G4:12"):
        for chs, lead in WEWISH:
            merged = []
            for c in chs:
                if merged and merged[-1][0] == c:
                    merged[-1] = (c, merged[-1][1] + 1)
                else:
                    merged.append((c, 1 if len(chs) > 1 else 3))
            bars.append((merged, 3, lead))
        bars.append(([("G", 3)], 3, ending))
    return bars


# ---------------------------------------------------------------- compile
def compile_pattern(events):
    out, ins, dur = [], None, None
    for i, note, rows in events:
        if i != ins and note is not None:
            out.append(0xA0 + i)
            ins = i
        if rows != dur:
            out.append(0x80 + rows - 1)
            dur = rows
        out.append(0x60 if note is None else note)
    return out + [0xFF]


def build():
    patterns, index = [], {}

    def pat(events):
        b = tuple(compile_pattern(events))
        if b not in index:
            index[b] = len(patterns)
            patterns.append(list(b))
        return index[b]

    orders = [[], [], []]
    for chords, beats, lead in score():
        rows = beats * 4
        b = bass_bar(chords, beats)
        h = harp_bar(chords, beats)
        l = lead_bar(lead, rows)
        assert sum(e[2] for e in b) == rows and sum(e[2] for e in h) == rows
        orders[0].append(pat(b))
        orders[1].append(pat(h))
        orders[2].append(pat(l))
    flat, start, loop = [], [], []
    for v in range(3):
        start.append(len(flat))
        loop.append(len(flat))
        flat += orders[v] + [0xFF]
    assert len(flat) < 256 and len(patterns) < 256

    wt_ctl, wt_note, ins_wt = [], [], []
    for ad, sr, steps in INSTR:
        base = len(wt_ctl)
        ins_wt.append(base)
        for c, v in steps:
            if c == "loop":
                wt_ctl.append(0)
                wt_note.append(base + v)
            else:
                wt_ctl.append(c)
                wt_note.append(v)

    # PAL: register = Hz * 2^24 / 985248
    freq = [min(0xFFFF, int(round(440.0 * 2 ** ((k - 57) / 12.0) * 16777216 / 985248)))
            for k in range(96)]
    rows = sum(beats * 4 for _, beats, _ in score())
    return dict(patterns=patterns, orders=flat, ord_start=start, ord_loop=loop,
                wt_ctl=wt_ctl, wt_note=wt_note, ins_wt=ins_wt,
                ins_ad=[i[0] for i in INSTR], ins_sr=[i[1] for i in INSTR],
                freq=freq, rows=rows)


def emit(path):
    d = build()

    def bl(data, per=16):
        return "".join("    .byte " + ",".join("$%02X" % b for b in data[o:o + per])
                       + "\n" for o in range(0, len(data), per))
    with open(path, "w") as f:
        f.write("; generated by xmas_music.py - do not edit\n")
        f.write(".export ftab_lo, ftab_hi, ins_wt, ins_ad, ins_sr, wt_ctl, wt_note\n")
        f.write(".export pat_lo, pat_hi, orders, ord_start, ord_loop\n")
        f.write('.segment "RODATA"\n')
        f.write("ftab_lo:\n" + bl([v & 255 for v in d["freq"]]))
        f.write("ftab_hi:\n" + bl([v >> 8 for v in d["freq"]]))
        for k in ("ins_wt", "ins_ad", "ins_sr", "wt_ctl", "wt_note", "orders",
                  "ord_start", "ord_loop"):
            f.write(k + ":\n" + bl(d[k]))
        f.write("pat_lo:\n" + "".join("    .byte <pat%d\n" % i for i in range(len(d["patterns"]))))
        f.write("pat_hi:\n" + "".join("    .byte >pat%d\n" % i for i in range(len(d["patterns"]))))
        for i, p in enumerate(d["patterns"]):
            f.write("pat%d:\n" % i + bl(p))
    size = sum(len(p) for p in d["patterns"]) + len(d["orders"])
    secs = d["rows"] * 6 / 50.0
    print("music: %d patterns, %d bytes of song, %d rows = %.0f s a loop (PAL)"
          % (len(d["patterns"]), size, d["rows"], secs))


if __name__ == "__main__":
    emit(os.path.join(os.path.dirname(os.path.abspath(__file__)), "xmas_music.s"))
