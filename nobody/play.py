#!/usr/bin/env python3
"""Play NOBODY in the x128 test instance: type commands through the monitor's
keybuf, and take a VDC screenshot after each group.

play.py PORT OUTPREFIX GROUP [GROUP ...]
  GROUP = commands separated by "|", e.g. "take deck|unplug deck"
  an empty command is a bare RETURN.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from vice_monitor import ViceMonitor  # noqa: E402

port, prefix, groups = int(sys.argv[1]), sys.argv[2], sys.argv[3:]
for gi, group in enumerate(groups):
    for cmd in group.split("|"):
        ViceMonitor(port=port, timeout=8.0).command_sequence([f"keybuf {cmd}\\x0d"])
        time.sleep(2.5 + 0.06 * len(cmd))
    time.sleep(2.0)
    shot = f"{prefix}{gi:02d}.png"
    ViceMonitor(port=port, timeout=8.0).command_sequence([f'screenshot "{shot}" 2'])
    print(shot)
