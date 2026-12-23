#!/usr/bin/env python
"""prop_rest.py my.bsp stock1.bsp stock2.bsp ... [--tol 5] [--json out.json]
Do props rest on the ground the way they do in the stock maps? A model's origin is not its foot (a hedgehog is authored around its centre, a desk
around its middle), so "origin above the floor" says nothing. This measures for every model the usual height of its origin over the surface
below it in the stock maps (median, upright ones only) and lists those of my.bsp that sit higher (FLOATS) or much lower (SUNK).
--json writes {model: stock height}: the generator places z = ground + height."""
import argparse, collections, json, math, os, re, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsplib


def rest(path, want=None):
    b = bsplib.load(path); P = []
    for t in re.findall(r'\{([^{}]*)\}', b.entity_text):
        e = dict(re.findall(r'"([^"]+)" "([^"]*)"', t)); m = e.get('model', '')
        if e.get('classname') not in ('misc_model', 'script_model') or not m.lower().startswith('xmodel/') or 'origin' not in e or (want and m[7:].lower() not in want):
            continue
        a = [float(v) for v in e.get('angles', '0 0 0').split()]
        if len(a) == 3 and max(abs((v+180) % 360-180) for v in (a[0], a[2])) > 12:
            continue
        P.append((m[7:].lower(), [float(v) for v in e['origin'].split()], float((re.findall(r'[0-9.]+', e.get('modelscale', '1')) or [1])[-1])))
    T, bx = [], collections.defaultdict(list)
    for s in b.soups:
        if re.search(r'sky|common/|foliage|decal|sfx|glass', b.shaders[s['shader']], re.I):
            continue
        for t in b.triangles(s):
            n = (t[1][0]-t[0][0])*(t[2][1]-t[0][1])-(t[1][1]-t[0][1])*(t[2][0]-t[0][0])
            if abs(n) < 4:
                continue
            i = len(T); T.append(t)
            for x in range(int(min(p[0] for p in t)//128), int(max(p[0] for p in t)//128)+1):
                for y in range(int(min(p[1] for p in t)//128), int(max(p[1] for p in t)//128)+1):
                    bx[x, y].append(i)
    A = np.array(T); out = []
    for m, o, sc in P:
        k = bx.get((o[0]//128, o[1]//128))
        if not k:
            continue
        t = A[k]; a, c, d = t[:, 0], t[:, 1], t[:, 2]; D = (c[:, 0]-a[:, 0])*(d[:, 1]-a[:, 1])-(c[:, 1]-a[:, 1])*(d[:, 0]-a[:, 0])
        u = ((o[0]-a[:, 0])*(d[:, 1]-a[:, 1])-(o[1]-a[:, 1])*(d[:, 0]-a[:, 0]))/D; v = ((c[:, 0]-a[:, 0])*(o[1]-a[:, 1])-(c[:, 1]-a[:, 1])*(o[0]-a[:, 0]))/D
        z = a[:, 2]+u*(c[:, 2]-a[:, 2])+v*(d[:, 2]-a[:, 2]); ok = (u >= -.001) & (v >= -.001) & (u+v <= 1.001) & (z <= o[2]+12) & (z > o[2]-160)
        if ok.any():
            out.append((m, (o[2]-z[ok].max())/sc, o, sc))
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('bsp'); ap.add_argument('stock', nargs='*'); ap.add_argument('--tol', type=float, default=5); ap.add_argument('--json'); A_ = ap.parse_args()
    me = rest(A_.bsp); W = {q[0] for q in me}; H = collections.defaultdict(list)
    with ProcessPoolExecutor(5) as ex:
        for r in ex.map(rest, A_.stock, [W]*len(A_.stock)):
            for m, g, o, s in r:
                H[m].append(g)
    S = {m: (float(np.median(g)), len(g)) for m, g in H.items() if len(g) > 2}; bad = 0
    for m, g, o, s in sorted(me, key=lambda q: -abs(q[1]-S.get(q[0], (q[1],))[0])):
        if m in S and abs(g-S[m][0]) > A_.tol:
            bad += 1; print('%s %-30s at %5d %5d %4d  height %5.1f  stock %5.1f (%d)' % ('FLOATS' if g > S[m][0] else 'SUNK  ', m, *o, g, *S[m]))
    print('props off their stock height: %d of %d;  models never seen in stock: %s' % (bad, len(me), ' '.join(sorted(W-set(S)))))
    if A_.json:
        json.dump({m: round(v[0], 1) for m, v in S.items()}, open(A_.json, 'w'), indent=0)
