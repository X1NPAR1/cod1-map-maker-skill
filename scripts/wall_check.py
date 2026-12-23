#!/usr/bin/env python3
"""wall_check.py map.bsp boxes.json : finds houses that lack a wall.

boxes.json: {"name": [x0, y0, x1, y1, floor_z], ...}  (footprint of every house)
Rays go into each side at 60 and 100 units above the floor. A run of 110+ units where the rays pass the wall line and fly
deep into the house is reported as an opening. Doors and windows are narrower. Gate: 0 (or an opening you can name, such as a church porch)."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cover_study as cs


def openings(world, box, floor, least=110):
    x0, y0, x1, y1 = box
    world.near(np.array([(x0 + x1) / 2, (y0 + y1) / 2, floor]), 900)
    out = []
    for side, axis, sign in (('west', 0, 1), ('east', 0, -1), ('south', 1, 1), ('north', 1, -1)):
        wide, deep = (y1 - y0, x1 - x0) if axis == 0 else (x1 - x0, y1 - y0)
        t = np.arange(24, wide - 23, 8.0)
        d = np.array([sign, 0, 0.0]) if axis == 0 else np.array([0, sign, 0.0])
        free = np.ones(len(t), bool)
        for h in (60, 100):
            P = np.array([((x0 - 30 if sign > 0 else x1 + 30), y0 + s, floor + h) if axis == 0 else (x0 + s, (y0 - 30 if sign > 0 else y1 + 30), floor + h) for s in t])
            free &= world.rays(P, d, 2000) > 30 + deep * .42
        start = None
        for i, v in enumerate(list(free) + [False]):
            if v and start is None: start = i
            if not v and start is not None:
                if (i - start) * 8 >= least: out.append((side, int(t[start]), (i - start) * 8))
                start = None
    return out


def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    world, bad = cs.Map(sys.argv[1]), 0
    for name, b in json.load(open(sys.argv[2])).items():
        for side, at, width in openings(world, b[:4], b[4]):
            print('%-12s %-5s side: no wall for %d units, from %d' % (name, side, width, at)); bad += 1
    print('openings without a wall:', bad)
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
