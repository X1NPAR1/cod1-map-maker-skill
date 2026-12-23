#!/usr/bin/env python
"""border_check.py map.bsp [--map map.map] [--out X] [--reach 90] : can the player leave the play area, and is there an invisible wall in open ground?

1 LEAK: a player wide flood (16 unit cells, body half width 15) starts at info_player_start and walks over the terrain. Only things that reach the head (ground + 62)
  stop it, because the player can jump on anything lower. If the flood touches the edge of the terrain the border is open: the place is printed.
2 INVISIBLE WALL: where the flood is stopped by common/clip* alone, a visible thing (model, solid brush) must stand within --reach units. Otherwise the player
  runs into nothing. Give --map so that misc_model bushes count (they are not in the .bsp brush list).
"""
import argparse, collections, math, re, sys
import numpy as np
import bsplib
ap = argparse.ArgumentParser(); ap.add_argument('bsp'); ap.add_argument('--map'); ap.add_argument('--reach', type=float, default=90); ap.add_argument('--list', type=int, default=20)
ap.add_argument('--ground', default=r'ground|dirt|grass|road|mud|sand|snow|terrain|field'); A = ap.parse_args()
b = bsplib.load(A.bsp); S = 16.0; G = re.compile(A.ground, re.I)
E = [dict(re.findall(r'"([^"]+)" "([^"]*)"', t)) for t in re.findall(r'\{([^{}]*)\}', b.entity_text)]
start = next(e for e in E if e.get('classname') == 'info_player_start'); sx, sy, sz = map(float, start['origin'].split())
T = []
for s in b.soups:
    sh = b.shaders[s['shader']]
    if G.search(sh) and not re.search('masked|foliage|model', sh, re.I): T += [np.array(t) for t in b.triangles(s)]
P = np.array(T); lo = P.min((0, 1))[:2]; hi = P.max((0, 1))[:2]; W, H = (np.ceil((hi-lo)/S)+1).astype(int); z = np.full((W, H), np.nan)
for t in T:                                                                    # height of the ground in every cell
    d = (t[1][1]-t[2][1])*(t[0][0]-t[2][0])+(t[2][0]-t[1][0])*(t[0][1]-t[2][1])
    if abs(d) < 1: continue
    i0, j0 = np.floor((t[:, :2].min(0)-lo)/S).astype(int); i1, j1 = np.ceil((t[:, :2].max(0)-lo)/S).astype(int)
    I, J = np.meshgrid(np.arange(max(0, i0), min(W, i1+1)), np.arange(max(0, j0), min(H, j1+1)), indexing='ij'); x, y = lo[0]+(I+.5)*S, lo[1]+(J+.5)*S
    u = ((t[1][1]-t[2][1])*(x-t[2][0])+(t[2][0]-t[1][0])*(y-t[2][1]))/d; v = ((t[2][1]-t[0][1])*(x-t[2][0])+(t[0][0]-t[2][0])*(y-t[2][1]))/d; m = (u > -.01) & (v > -.01) & (u+v < 1.01)
    h = u*t[0][2]+v*t[1][2]+(1-u-v)*t[2][2]; z[I[m], J[m]] = np.fmax(z[I[m], J[m]], h[m])
wall = np.zeros((W, H), np.int8); see = np.zeros((W, H), bool); m0 = b.models[0]                     # 1 clip only, 2 real
for i in range(m0['firstBrush'], m0['firstBrush']+m0['numBrushes']):
    f = b.faces(i); nm = ' '.join(q[4] for q in f)
    if re.search('sky|trigger|hint|portal|water|shadow|clip_ai|clipai|clipmonster', nm): continue
    F = np.array([q[:4] for q in f]); mn, mx = np.array([-F[0][3], -F[2][3], -F[4][3]]), np.array([F[1][3], F[3][3], F[5][3]])
    a, c = np.floor((mn[:2]-15-lo)/S).astype(int), np.ceil((mx[:2]+15-lo)/S).astype(int); a = np.maximum(a, 0); c = np.minimum(c, (W, H))
    if (c <= a).any(): continue
    I, J = np.meshgrid(np.arange(a[0], c[0]), np.arange(a[1], c[1]), indexing='ij'); Z = z[I, J]; Q = np.stack([lo[0]+(I+.5)*S, lo[1]+(J+.5)*S, Z+62], -1)
    grow = 15*np.abs(F[:, :2]).sum(1); ok = (np.nan_to_num(Q, nan=1e9)@F[:, :3].T <= F[:, 3]+grow).all(-1); clip = 'common/clip' in nm
    wall[I[ok], J[ok]] = np.maximum(wall[I[ok], J[ok]], 1 if clip else 2)
    if not clip:
        Q[..., 2] -= 40; low = (np.nan_to_num(Q, nan=1e9)@F[:, :3].T <= F[:, 3]+grow).all(-1); see[I[low], J[low]] = True
si, sj = int((sx-lo[0])/S), int((sy-lo[1])/S); air = np.zeros((W, H), bool); air[si, sj] = True; fr = collections.deque([(si, sj)]); leak = []; stop = set(); prev = {}
while fr:
    i, j = fr.popleft()
    if i in (0, W-1) or j in (0, H-1) or np.isnan(z[i, j]): leak.append((i, j)); continue
    for p, q in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
        if not (0 <= p < W and 0 <= q < H) or air[p, q]: continue
        if wall[p, q]: stop.add((p, q)) if wall[p, q] == 1 else None; continue
        air[p, q] = True; prev[p, q] = (i, j); fr.append((p, q))
w = lambda c: (int(lo[0]+(c[0]+.5)*S), int(lo[1]+(c[1]+.5)*S))
print('ground cells', int((~np.isnan(z)).sum()), 'walked', int(air.sum())); print('LEAK' if leak else 'border closed', len(leak))
if leak:
    c = leak[0]; way = [c]
    while c in prev: c = prev[c]; way.append(c)
    print('  way out:', [w(q) for q in way[::-1][::25]], w(way[0]))
M = [w(c) for c in np.argwhere(see)]
if A.map:
    for e in re.findall(r'\{[^{}]*"classname" "misc_model"[^{}]*', open(A.map, encoding='latin-1').read()):
        if re.search('grass|decal|flower', e): continue
        M.append(tuple(float(v) for v in re.search(r'"origin" "(\S+) (\S+)', e).groups()))
M = np.array(M); bad = [w(c) for c in stop if len(M) and np.hypot(*(M-w(c)).T).min() > A.reach]; g = []
for p in bad:
    if all(math.dist(p, q) > 150 for q in g): g.append(p)
print('invisible wall in open ground:', len(bad), 'cells,', len(g), 'places', g[:A.list]); sys.exit(1 if leak or g else 0)
