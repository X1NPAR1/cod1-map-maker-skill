#!/usr/bin/env python
"""prop_drop.py map.bsp <Main folder> --json drop.json [--skip REGEX] : seat every prop on the surface under it.
Uses the REAL foot of each xmodel (xmodel_bounds.py) and the drawn surfaces of the compiled map, five points under the footprint.
drop.json = [[model, x, y, z_old, dz], ...] for |dz| > 1.5; the generator adds dz to the entity and the next build must print 0.
Props that stand on another prop keep to it; small things lying on a moved prop move with it."""
import argparse, collections, json, math, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsplib, xmodel_bounds as xb
ap = argparse.ArgumentParser(); ap.add_argument('bsp'); ap.add_argument('main'); ap.add_argument('--json'); ap.add_argument('--skip', default=r'light|lamp|sign|vehicle|bomb|mg42|picture|flag|hanging')
A = ap.parse_args(); b = bsplib.load(A.bsp); T, bx = [], collections.defaultdict(list)
for s in b.soups:
    if re.search(r'sky|common/|foliage|decal|sfx|glass', b.shaders[s['shader']], re.I):
        continue
    for t in b.triangles(s):
        n = np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0]))
        if abs(n[2]) < .5*np.linalg.norm(n) or abs(n[2]) < 2:
            continue
        i = len(T); T.append(t)
        for x in range(int(min(p[0] for p in t)//128), int(max(p[0] for p in t)//128)+1):
            for y in range(int(min(p[1] for p in t)//128), int(max(p[1] for p in t)//128)+1):
                bx[x, y].append(i)
T = np.array(T)


def floor(x, y, z):
    k = bx.get((x//128, y//128))
    if not k:
        return None
    t = T[k]; a, c, d = t[:, 0], t[:, 1], t[:, 2]; D = (c[:, 0]-a[:, 0])*(d[:, 1]-a[:, 1])-(c[:, 1]-a[:, 1])*(d[:, 0]-a[:, 0])
    u = ((x-a[:, 0])*(d[:, 1]-a[:, 1])-(y-a[:, 1])*(d[:, 0]-a[:, 0]))/D; v = ((c[:, 0]-a[:, 0])*(y-a[:, 1])-(c[:, 1]-a[:, 1])*(x-a[:, 0]))/D
    h = a[:, 2]+u*(c[:, 2]-a[:, 2])+v*(d[:, 2]-a[:, 2]); ok = (u >= -.001) & (v >= -.001) & (u+v <= 1.001) & (h <= z)
    return float(h[ok].max()) if ok.any() else None


P = []
for t in re.findall(r'\{([^{}]*)\}', b.entity_text):
    e = dict(re.findall(r'"([^"]+)" "([^"]*)"', t)); m = e.get('model', '')
    if e.get('classname') == 'misc_model' and m.startswith('xmodel/') and 'origin' in e:
        an = [float(v) for v in e.get('angles', '0 0 0').split()]; s = float((re.findall(r'[0-9.]+', e.get('modelscale', '1')) or [1])[-1])
        P.append((m[7:], np.array([float(v) for v in e['origin'].split()]), an, s, xb.bounds(A.main, m[7:])))
out, moved = [], []
for m, o, an, s, B in P:
    if not B or re.search(A.skip, m, re.I) or max(abs((v+180) % 360-180) for v in (an[0], an[2])) > 12:
        continue
    B = [v*s for v in B]; r = math.radians(an[1]); tree = 'tree' in m or 'tall' in m; f = 24 if tree else None; foot = o[2]+B[2]
    if any(q[4] and abs(q[1][2]+q[4][5]*q[3]-foot) < 5 and math.dist(q[1][:2], o[:2]) < max(q[4][3], q[4][4])*q[3] and q[1] is not o for q in P if q[4] and not re.search('tree|vehicle', q[0])):
        continue                                                              # stands on another prop
    Z = []
    for u, v in ((0, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        x = u*f if tree else (B[0]+B[3])/2+u*(B[3]-B[0])*.36; y = v*f if tree else (B[1]+B[4])/2+v*(B[4]-B[1])*.36
        z = floor(o[0]+x*math.cos(r)-y*math.sin(r), o[1]+x*math.sin(r)+y*math.cos(r), foot+34)
        if z is not None:
            Z.append(z)
    if not Z:
        continue
    Z.sort(); dz = (Z[0]-6 if tree else Z[min(1, len(Z)-1)]-.4)-foot
    if (tree and dz < -1.5) or (not tree and 1.5 < abs(dz) < 120):
        out.append([m, *map(float, o), round(dz, 1)]); moved.append((o, B, dz))
for m, o, an, s, B in P:
    if not B or re.search('bottle|crystal|plate|book', m):
        for q, C, dz in moved:
            if math.dist(q[:2], o[:2]) < max(C[3], C[4])*.9 and q[2]+C[5]*.5 < o[2] < q[2]+C[5]+14:
                out.append([m, *map(float, o), dz]); break
print('props not on their surface: %d of %d' % (len(out), len(P)))
for (m, n), v in sorted(collections.Counter((q[0], round(q[4]/4)*4) for q in out).items(), key=lambda k: -abs(k[0][1]))[:30]:
    print('   %-28s dz about %4d   x%d' % (m, n, v))
if A.json:
    json.dump(out, open(A.json, 'w'))
