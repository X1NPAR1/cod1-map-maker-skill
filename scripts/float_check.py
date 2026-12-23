# -*- coding: utf-8 -*-
"""Find floating geometry in a compiled CoD1 .bsp: walls that stop above the ground, pieces that touch nothing, props in the air.

    python float_check.py map.bsp [--terrain REGEX] [--gap 3 72] [--box x0 y0 x1 y1] [--list 40] [--json out.json]

1 HANGING EDGE  lower edge of a wall with nothing under it: no wall, no solid brush, first floor GAP units below
2 ISLAND        connected drawn pieces (10 unit voxels) that never reach the terrain
4 ROOF          a roof whose rim mostly has no wall under it (held at one side only)
3 PROP          misc_model / script_model whose origin is above every surface under it (lamps and wall props are skipped)
--json also writes 'feet': [p, q, gap, shader] of every wall edge hanging over TERRAIN; a generator can put a foundation brush under each one.
Run it on a stock map first: the numbers there are the normal level (table legs, sills, awnings).
"""
import argparse, collections, json, math, re, sys
import bsplib

ap = argparse.ArgumentParser()
ap.add_argument('bsp'); ap.add_argument('--terrain', default=r'ground|dirt|grass|road|terrain|snow|mud|sand')
ap.add_argument('--gap', nargs=2, type=float, default=[3, 72]); ap.add_argument('--box', nargs=4, type=float)
ap.add_argument('--list', type=int, default=40); ap.add_argument('--json')
ap.add_argument('--skip', default=r'foliage|tree|hedge|sky|common/|water|fence|glass|cloth|rope|wire|ivy|decal|light')
A = ap.parse_args()
b = bsplib.load(A.bsp); T = re.compile(A.terrain, re.I); SK = re.compile(A.skip, re.I); C = 64.0
nrm = lambda p, q, r: ((q[1]-p[1])*(r[2]-p[2])-(q[2]-p[2])*(r[1]-p[1]), (q[2]-p[2])*(r[0]-p[0])-(q[0]-p[0])*(r[2]-p[2]), (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))
inbox = lambda x, y: not A.box or (A.box[0] <= x <= A.box[2] and A.box[1] <= y <= A.box[3])
FL, WA, edge, vox, ground = collections.defaultdict(list), collections.defaultdict(list), {}, {}, set()
nworld = b.models[0]


def cells(P, pad=0):
    for i in range(int(math.floor((min(p[0] for p in P)-pad)/C)), int(math.floor((max(p[0] for p in P)+pad)/C))+1):
        for j in range(int(math.floor((min(p[1] for p in P)-pad)/C)), int(math.floor((max(p[1] for p in P)+pad)/C))+1):
            yield i, j


def z_at(t, x, y):
    (p, q, r), n = t[:2]
    for a, c in ((p, q), (q, r), (r, p)):
        if ((c[0]-a[0])*(y-a[1])-(c[1]-a[1])*(x-a[0])) * (1 if n[2] > 0 else -1) < -.5 * math.dist(a[:2], c[:2]):
            return None
    return p[2] - (n[0]*(x-p[0])+n[1]*(y-p[1]))/n[2]


for s in b.soups:
    sh = b.shaders[s['shader']]
    if re.search(r'sky|common/', sh, re.I):
        continue
    ter = bool(T.search(sh)); skip = bool(SK.search(sh))
    for t in b.triangles(s):
        n = nrm(*t); l = math.sqrt(sum(c*c for c in n))
        if l < 1:
            continue
        n = tuple(c/l for c in n); up = abs(n[2])
        if up > .35:
            for c in cells(t):
                FL[c].append((t, n, ter))
        if ter and up > .35:                       # terrain is looked up exactly, not voxelised
            continue
        if up < .35:
            for c in cells(t, 2):
                WA[c].append((t, n))
            if not skip:
                for p, q in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                    if math.dist(p[:2], q[:2]) > 12 and abs(p[2]-q[2]) < .3*math.dist(p[:2], q[:2]):
                        o = [w for w in t if w is not p and w is not q][0]
                        if o[2] > max(p[2], q[2]):
                            k = tuple(sorted((tuple(round(c) for c in p), tuple(round(c) for c in q))))
                            edge[k] = (p, q, sh)
        if not skip:
            m = max(math.dist(t[0], t[1]), math.dist(t[1], t[2]), math.dist(t[2], t[0])); k = max(1, min(80, int(m/8)+1))
            for i in range(k+1):
                for j in range(k+1-i):
                    u, v = i/k, j/k; w = 1-u-v
                    vox.setdefault(tuple(int((t[0][c]*w+t[1][c]*u+t[2][c]*v)//10) for c in range(3)), sh)

BR = collections.defaultdict(list)
for i in range(nworld['firstBrush'], nworld['firstBrush']+nworld['numBrushes']):
    f = b.faces(i)
    if any(re.search('sky|hint|trigger|clip', q[4]) for q in f[:6]):
        continue
    bb = (-f[0][3], -f[2][3], f[1][3], f[3][3])
    for c in cells([(bb[0], bb[1]), (bb[2], bb[3])]):
        BR[c].append(f)
solid = lambda x, y, z: any(all(p[0]*x+p[1]*y+p[2]*z <= p[3]+.6 for p in f) for f in BR.get((math.floor(x/C), math.floor(y/C)), ()))


def below(x, y, z):
    h = [(w, t[2]) for w, t in ((z_at(t, x, y), t) for t in FL.get((math.floor(x/C), math.floor(y/C)), ())) if w is not None and w <= z+2]
    below.ter = bool(h) and max(h)[1]
    return max(h)[0] if h else None


def wall_under(x, y, z):
    for t, n in WA.get((math.floor(x/C), math.floor(y/C)), ()):
        p = t[0]
        if abs(n[0]*(x-p[0])+n[1]*(y-p[1])+n[2]*(z-p[2])) > 2.5:
            continue
        s = [sum(m*c for m, c in zip(nrm(a, c2, (x, y, z)), n)) / max(1, math.dist(a, c2)) for a, c2 in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))]
        if min(s) > -1.5:
            return True
    return False


hang, feet = [], []
for p, q, sh in edge.values():
    G = []
    for f in (.12, .5, .88):
        x, y, z = [p[c]+(q[c]-p[c])*f for c in range(3)]
        l = math.dist(p[:2], q[:2]); nx, ny = -(q[1]-p[1])/l*3, (q[0]-p[0])/l*3
        if not inbox(x, y) or wall_under(x, y, z-2) or solid(x+nx, y+ny, z-2) or solid(x-nx, y-ny, z-2):
            continue
        g = below(x, y, z)
        if g is not None and A.gap[0] < z-g < A.gap[1]:
            G.append((z-g, x, y, z, below.ter))
    if G:
        w = max(G); hang.append([round(v) for v in w[:4]]+[sh+('' if w[4] else '  (over a floor)')])
        if w[4]:
            feet.append([[round(v, 1) for v in p], [round(v, 1) for v in q], round(w[0], 1), sh])
grp = {}
for h in sorted(hang, reverse=True):
    grp.setdefault((h[1]//160, h[2]//160, h[4]), []).append(h)
R = sorted(grp.values(), key=lambda v: -v[0][0]*len(v))
print('1 hanging edges %d in %d places' % (len(hang), len(R)))
for v in R[:A.list]:
    print('   gap %3d  at %5d %5d %4d  edges %2d  %s' % (*v[0][:4], len(v), v[0][4]))

seen, isl = set(), []
for s in vox:
    if s in seen:
        continue
    seen.add(s); st, comp, ok = [s], [], False
    while st:
        c = st.pop(); comp.append(c)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    k = (c[0]+dx, c[1]+dy, c[2]+dz)
                    if k in vox and k not in seen:
                        seen.add(k); st.append(k)
    for c in sorted(comp, key=lambda c: c[2])[:4000]:
        x, y, z = c[0]*10+5, c[1]*10+5, c[2]*10+10
        g = [w for w in (z_at(t, x, y) for t in FL.get((math.floor(x/C), math.floor(y/C)), ())) if w is not None and w <= z+4]
        if solid(x, y, c[2]*10-4) or (g and z-max(g) < 16):
            ok = True; break
    if not ok and len(comp) >= 4 and inbox(comp[0][0]*10, comp[0][1]*10):
        isl.append((len(comp), min(comp, key=lambda c: c[2]), max(c[2] for c in comp)*10, vox[s]))
isl.sort(reverse=True)
print('2 floating islands %d' % len(isl))
for n, c, zt, sh in isl[:A.list]:
    g = below(c[0]*10+5, c[1]*10+5, c[2]*10+10); print('   size %4d  at %5d %5d  z %d..%d  ground %s  %s' % (n, c[0]*10, c[1]*10, c[2]*10, zt, None if g is None else round(g), sh))

prop = []
for e in re.findall(r'\{([^{}]*)\}', b.entity_text):
    e = dict(re.findall(r'"([^"]+)" "([^"]*)"', e)); m = e.get('model', '')
    if e.get('classname') not in ('misc_model', 'script_model') or not m.startswith('xmodel/') or 'origin' not in e:
        continue
    if re.search(r'light|lamp|bulb|clock|picture|painting|frame|sign|flag|sconce|shutter|curtain|door|window|chandelier|bird|plane|tree|hedge|rope|wire|gun|weapon|mg42|knob|bottle|book|plate', m, re.I):
        continue
    x, y, z = map(float, e['origin'].split()); g = below(x, y, z)
    if inbox(x, y) and g is not None and z-g > 6 and not solid(x, y, z-3):
        prop.append((round(z-g), round(x), round(y), round(z), m[7:]))
prop.sort(reverse=True)
print('3 props in the air %d' % len(prop))
for p in prop[:A.list]:
    print('   gap %3d  at %5d %5d %4d  %s' % p)
# 4: roofs. 20 unit columns of roof shaders, clustered; share of the rim columns that have a wall within 40 units sideways and 80 below
RS = re.compile('roof|shingle|lattice', re.I)
rc = collections.defaultdict(lambda: 9999); wc = collections.defaultdict(list)
for s in b.soups:
    sh = b.shaders[s['shader']]
    if re.search('sky|common/', sh):
        continue
    rf = bool(RS.search(sh))
    if not rf and re.search('trim|beam|spout|decal|foliage|wood', sh, re.I):
        continue
    for t in b.triangles(s):
        n = nrm(*t); l = math.sqrt(sum(c*c for c in n)) or 1; flat = abs(n[2])/l > .35
        if (rf and not flat) or (not rf and flat):
            continue
        m = max(math.dist(t[0], t[1]), math.dist(t[1], t[2]), math.dist(t[2], t[0])); k = max(1, min(60, int(m/14)+1))
        for i in range(k+1):
            for j in range(k+1-i):
                u, v = i/k, j/k; w = 1-u-v; q = [t[0][c]*w+t[1][c]*u+t[2][c]*v for c in range(3)]; c = (int(q[0]//20), int(q[1]//20))
                if rf:
                    rc[c] = min(rc[c], q[2])
                else:
                    wc[c].append(q[2])
seen, roofs = set(), []
for c0 in list(rc):
    if c0 in seen:
        continue
    seen.add(c0); st, comp = [c0], []
    while st:
        c = st.pop(); comp.append(c)
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = (c[0]+d[0], c[1]+d[1])
            if k in rc and k not in seen and abs(rc[k]-rc[c]) < 60:
                seen.add(k); st.append(k)
    S = set(comp); rim = [c for c in comp if any((c[0]+d[0], c[1]+d[1]) not in S for d in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    if len(comp) < 12 or not inbox(comp[0][0]*20, comp[0][1]*20):
        continue
    ok = sum(any(rc[c]-80 < z < rc[c]+30 for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2) for z in wc.get((c[0]+dx, c[1]+dy), ())) for c in rim)
    if ok < .45*len(rim):
        roofs.append((round(100*ok/len(rim)), len(comp), comp[len(comp)//2][0]*20, comp[len(comp)//2][1]*20, round(min(rc[c] for c in comp))))
roofs.sort()
print('4 roofs without walls %d' % len(roofs))
for r in roofs[:A.list]:
    print('   rim on walls %2d%%  columns %3d  at %5d %5d  z %d' % r)
if A.json:
    json.dump({'feet': feet, 'hang': [v[0] for v in R], 'islands': [(n, [k*10 for k in c], zt, sh) for n, c, zt, sh in isl], 'props': prop}, open(A.json, 'w'))
