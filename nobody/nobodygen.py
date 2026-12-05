#!/usr/bin/env python3
"""Build the data files of an adventure for the engine (NOBODY by default):

  menu   the title picture and text, and the list of chapters
  chN    chapter N, complete in itself: its own words, rooms, objects,
         rules, texts and pictures, and the state it starts from

The engine loads one file at a time into bank 1 at $0400, so each file can
use up to 62 KB and the chapters can be played in any order. Also writes
msg.h (the engine's message ids, the same for every adventure) and, with
--previews, a PNG of every picture rendered exactly as the C128 draws it.

An adventure is a Python module (--story) with:
  CHAPTERS    a list of (number, name, module name, start room)
  menu(W)     builds the menu file: W.build_menu(title picture, text, names)
  common(W)   what every chapter shares: W.engine_texts(...), verbs, rules
and one module per chapter with define(W).

usage: nobodygen.py [--story MODULE] [--previews DIR] [--out DIR]
"""
import argparse
import importlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nb  # noqa: E402

LIMIT = 0xFF00 - 0x0400                 # bank 1 from $0400


def write(path, blob):
    if len(blob) > LIMIT:
        sys.exit(f"{path} is {len(blob)} bytes, bank 1 holds {LIMIT}")
    with open(path, "wb") as f:
        f.write(struct.pack("<H", 0x0400) + blob)


def previews(W, prefix, outdir):
    os.makedirs(outdir, exist_ok=True)
    for i, p in enumerate(W.pics):
        p.png(os.path.join(outdir, f"{prefix}_{i:02d}_{p.name}.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--previews")
    ap.add_argument("--out", default="disk")
    ap.add_argument("--story", default="story")
    args = ap.parse_args()
    story = importlib.import_module(args.story)
    os.makedirs(args.out, exist_ok=True)
    nb.write_msg_h(os.path.join(os.path.dirname(os.path.abspath(__file__)), "msg.h"))

    W = nb.World()
    blob, stats = story.menu(W)
    write(os.path.join(args.out, "menu"), blob)
    print("menu: " + ", ".join(f"{k} {v}" for k, v in stats.items()))
    if args.previews:
        previews(W, "menu", args.previews)

    for number, name, module, start in story.CHAPTERS:
        W = nb.World()
        story.common(W)
        importlib.import_module(module).define(W)
        blob, stats = W.build_chapter(number, name, start)
        write(os.path.join(args.out, f"ch{number}"), blob)
        print(f"ch{number}: " + ", ".join(f"{k} {v}" for k, v in stats.items()))
        if args.previews:
            previews(W, f"ch{number}", args.previews)


if __name__ == "__main__":
    main()
