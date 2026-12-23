# -*- coding: utf-8 -*-
"""Find bare faces (caulk, or a texture that was never drawn) that the player can see, in a compiled CoD1 .bsp.

    python caulk_check.py map.bsp [--json holes.json] [--list 30] [--box x0 y0 x1 y1] [--top 700]

Why: buildings cut from a stock map were only textured on the sides the original player saw. Turned round, the bare side faces the town.
How: the air is flooded (16 unit voxels) from every path node; brushes and drawn triangles stop it. A face cell (8 units) is bare when no drawn
triangle lies on it, the air in front of it was reached and a standing player on some path node has a clear line to it. Bare cells are merged to rectangles; the json gives for each one
[shader of the nearest similar wall, 4 corners, u per unit, v per unit, normal] so that the generator can put a quad there.
"""
import argparse, collections, json, math, re
import numpy as np
import bsplib

ap = argparse.ArgumentParser()
ap.add_argument('bsp'); ap.add_argument('--json'); ap.add_argument('--list', type=int, default=30)
ap.add_argument('--box', nargs=4, type=float); ap.add_argument('--top', type=float, default=700); ap.add_argument('--min', type=int, default=4)
A = ap.parse_args()
b = bsplib.load(A.bsp); V = 16.0
E = [dict(re.findall(r'"([^"]+)" "([^"]*)"', t)) for t in re.findall(r'\{([^{}]*)\}', b.entity_text)]
N = np.array([list(map(float, e['origin'].split())) for e in E if re.match(r'node_', e.get('classname', '')) and 'origin' in e])
lo = N.min(0)-[500, 500, 200]; hi = N.max(0)+[500, 500, A.top]
dim = np.ceil((hi-lo)/V).astype(int); sol = np.zeros(dim, bool)
SEE = re.compile(r'sky|common/|foliage|decal|masked|transparent|glass|water|sfx|light', re.I)
unit = lambda v: v/(np.linalg.norm(v) or 1)
T = []
for s in b.soups[:]:
    sh = b.shaders[s['shader']]
    if re.search(r'sky|common/|decal|sfx', sh, re.I):
        continue
    fv, fi = s['firstVert'], s['firstIndex']
    for k in range(0, s['numIndexes']-2, 3):
        ii = [fv+b.indexes[fi+k+j] for j in range(3)]; P = np.array([b.vert(i) for i in ii])
        if (P.max(0) < lo).any() or (P.min(0) > hi).any():
            continue
        c = np.cross(P[1]-P[0], P[2]-P[0]); a = np.linalg.norm(c)
        if a < 1:
            continue
        T.append((sh, P, c/a, a/2, ii))
# winding: the ground must point up
if sum(t[3]*np.sign(t[2][2]) for t in T if abs(t[2][2]) > .8 and re.search('ground|dirt|grass|road', t[0])) < 0:
    T = [(t[0], t[1], -t[2], t[3], t[4]) for t in T]
bins = collections.defaultdict(list)
for i, t in enumerate(T):
    P = t[1]
    for x in range(int(P[:, 0].min()//128), int(P[:, 0].max()//128)+1):
        for y in range(int(P[:, 1].min()//128), int(P[:, 1].max()//128)+1):
            bins[x, y].append(i)
    if not SEE.search(t[0]):
        k = max(1, int(max(np.linalg.norm(P[1]-P[0]), np.linalg.norm(P[2]-P[0]), np.linalg.norm(P[2]-P[1]))/10)+1)
        u, v = np.meshgrid(np.arange(k+1)/k, np.arange(k+1)/k); m = u+v <= 1.0001; u, v = u[m], v[m]
        q = ((P[0]+np.outer(u, P[1]-P[0])+np.outer(v, P[2]-P[0])-lo)/V).astype(int); q = q[((q >= 0) & (q < dim)).all(1)]
        sol[q[:, 0], q[:, 1], q[:, 2]] = True
m0 = b.models[0]; BR = []
for i in range(m0['firstBrush'], m0['firstBrush']+m0['numBrushes']):
    f = b.faces(i); names = [q[4] for q in f]
    if any(re.search('clip|sky|hint|trigger|shadow|water|foliage|mantle|ladder|portal', q) for q in names) or all('nodraw' in q for q in names):
        continue
    F = np.array([q[:4] for q in f]); mn, mx = np.array([-F[0][3], -F[2][3], -F[4][3]]), np.array([F[1][3], F[3][3], F[5][3]])
    if (mx < lo).any() or (mn > hi).any():
        continue
    BR.append((F, names, mn, mx))
    a = np.maximum(((mn-7-lo)/V).astype(int), 0); z = np.minimum(((mx+7-lo)/V).astype(int)+1, dim)
    if (z <= a).any():
        continue
    g = np.stack(np.meshgrid(*[np.arange(a[k], z[k]) for k in range(3)], indexing='ij'), -1).reshape(-1, 3)
    c = lo+(g+.5)*V; ok = (c@F[:, :3].T <= F[:, 3]+6).all(1); g = g[ok]; sol[g[:, 0], g[:, 1], g[:, 2]] = True
air = np.zeros(dim, bool); fr = ((N+[0, 0, 24]-lo)/V).astype(int); fr = fr[~sol[fr[:, 0], fr[:, 1], fr[:, 2]]]; air[fr[:, 0], fr[:, 1], fr[:, 2]] = True
D = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]])
S1, A1 = sol.ravel(), air.ravel(); st = np.array([dim[1]*dim[2], dim[2], 1]); fr = np.unique(fr@st)
sol[0], sol[-1], sol[:, 0], sol[:, -1], sol[:, :, 0], sol[:, :, -1] = (True,)*6; S1 = sol.ravel()
while len(fr):
    q = (fr[:, None]+np.concatenate([st, -st])).ravel(); q = q[~(S1[q] | A1[q])]
    A1[q] = True; fr = np.unique(q)
air = A1.reshape(dim); EYE = N+[0, 0, 40]; rng = np.random.default_rng(1)


def seen(p, n):
    """is point p (in front of a face with normal n) visible from a standing player on some path node?"""
    v = EYE-p; r = np.linalg.norm(v, axis=1); m = np.where((v@n > 12) & (r < 2200))[0]
    if not len(m):
        return False
    m = m[np.argsort(r[m])]; m = np.concatenate([m[:40], rng.permutation(m[40:])[:60]])
    for k in range(0, len(m), 25):
        t = np.linspace(0, 1, 200)[None, :, None]; w = p+(EYE[m[k:k+25]]-p)[:, None]*t; q = ((w-lo)/V).astype(int); q = np.clip(q, 0, dim-1)
        h = S1[q@st]; h[:, :3] = False; h[:, -4:] = False
        if (~h.any(1)).any():
            return True
    return False


out = []; C = 8.0; GN = np.array([q[2] for q in BR]); GX = np.array([q[3] for q in BR])
for F, names, mn, mx in BR:
    if A.box and not (A.box[0] <= (mn[0]+mx[0])/2 <= A.box[2] and A.box[1] <= (mn[1]+mx[1])/2 <= A.box[3]):
        continue
    for k in range(len(F)):
        n, d = F[k, :3], F[k, 3]
        if n[2] > .5:
            continue
        u = unit(np.cross([0, 0, 1], n)) if abs(n[2]) < .9 else np.array([1., 0, 0]); v = np.cross(n, u)
        co = np.array([[x, y, z] for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])])
        a, c = co@u, co@v
        us, vs = np.arange(a.min()+C/2, a.max(), C), np.arange(c.min()+C/2, c.max(), C)
        if not len(us) or not len(vs) or len(us)*len(vs) > 60000:
            continue
        U, W = np.meshgrid(us, vs, indexing='ij'); P = U[..., None]*u+W[..., None]*v+n*d
        ok = np.ones(U.shape, bool)
        for j in range(len(F)):
            if j != k:
                ok &= P@F[j, :3] <= F[j, 3]-.5
        if ok.sum() < A.min:
            continue
        q = ((P+n*15-lo)/V).astype(int); inn = ((q >= 0) & (q < dim)).all(-1); ok &= inn; q = np.where(inn[..., None], q, 0)
        ok &= air[q[..., 0], q[..., 1], q[..., 2]]
        if ok.sum() < A.min:
            continue
        for gi in np.where((GX >= mn-2).all(1) & (GN <= mx+2).all(1))[0]:  # buried in another solid brush: q3map drops the face, nobody sees it
            G = BR[gi][0]
            if G is F:
                continue
            ok &= ~((P+n)@G[:, :3].T < G[:, 3]-.05).all(-1)
        if ok.sum() < A.min:
            continue
        near = {i for x in range(int((mn[0]-3)//128), int((mx[0]+3)//128)+1) for y in range(int((mn[1]-3)//128), int((mx[1]+3)//128)+1) for i in bins.get((x, y), ())}
        for i in near:
            t = T[i]
            if t[2]@n < .95 or abs((t[1]@n-d)).min() > 4.5:
                continue
            p = np.stack([t[1]@u, t[1]@v], 1); s = []
            for j in range(3):
                e = p[(j+1) % 3]-p[j]; s.append((e[0]*(W-p[j][1])-e[1]*(U-p[j][0]))/(np.hypot(*e) or 1))
            s = np.stack(s); ok &= ~((s >= -1.5).all(0) | (s <= 1.5).all(0))
        if ok.sum() < A.min:
            continue
        for i in range(0, ok.shape[0], 8):                           # 64 unit blocks: visible from a player's eye?
            for j in range(0, ok.shape[1], 8):
                h = np.argwhere(ok[i:i+8, j:j+8])
                if len(h):
                    h = h[len(h)//2]
                    if not seen(P[i+h[0], j+h[1]]+n*15, n):
                        ok[i:i+8, j:j+8] = False
        if ok.sum() < A.min:
            continue
        cen = P[ok].mean(0); best = collections.Counter(); den = {}
        for r in (160, 420):
            for x in range(int((cen[0]-r)//128), int((cen[0]+r)//128)+1):
                for y in range(int((cen[1]-r)//128), int((cen[1]+r)//128)+1):
                    for i in bins.get((x, y), ()):
                        t = T[i]
                        if SEE.search(t[0]) or (abs(n[2]) < .5) != (abs(t[2][2]) < .5) or re.search('trim|door|window|ground|metal|paper|sign|shutter|roof', t[0]):
                            continue
                        w = t[3]*(3 if t[2]@n > .9 else 1)*(3 if 'walls/' in t[0] else 1)/(60+np.linalg.norm(t[1].mean(0)-cen)); best[t[0]] += w; den.setdefault(t[0], i)
            if best:
                break
        if best:
            sh = best.most_common(1)[0][0]; t = T[den[sh]]; uv = np.array([b.vert_uv(i) for i in t[4]])
            M = np.linalg.norm(uv[1:]-uv[0])/max(1, np.linalg.norm(t[1][1:]-t[1][0])); M = float(min(max(M, 1/256.), 1/48.))
        else:
            sh, M = 'normandy/walls/rock@normndy_extvillage1', 1/128.
        ok = ok.copy()
        while ok.sum() >= A.min:                                     # greedy rectangles
            i, j = np.argwhere(ok)[0]; w = 1
            while i+w < ok.shape[0] and ok[i+w, j]:
                w += 1
            h = 1
            while j+h < ok.shape[1] and ok[i:i+w, j+h].all():
                h += 1
            ok[i:i+w, j:j+h] = False
            if w*h < A.min:
                continue
            u0, u1, v0, v1 = us[i]-C/2, us[i+w-1]+C/2, vs[j]-C/2, vs[j+h-1]+C/2
            u1, v1 = min(u1, a.max()), min(v1, c.max())
            q = [(p*u+r*v+n*(d+.35)).round(2).tolist() for p, r in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
            out.append((int(w*h*64), sh, q, [float(u0*M), float(u1*M), float(v0*M), float(v1*M)], n.round(4).tolist(), names[k]))
out.sort(key=lambda o: -o[0])
print('bare faces the player can see: %d rectangles, %d square units' % (len(out), sum(o[0] for o in out)))
for o in out[:A.list]:
    c = np.mean(o[2], 0); print('  %6d at %5d %5d %4d  normal %5.2f %5.2f %5.2f  %-22s <- %s' % (o[0], *c, *o[4], o[5][-22:], o[1]))
if A.json:
    json.dump([o[1:5] for o in out], open(A.json, 'w'))
