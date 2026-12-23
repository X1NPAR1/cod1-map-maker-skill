#!/usr/bin/env python
"""coplanar_check.py x.map [--list N] : two different brushes with VISIBLE faces on the same plane, facing the same way and overlapping (flicker, nested textures).
Run it on the .map, before AND after an automatic caulk repair (the repair can texture a hidden face that shares a plane). Gate: 0.
Library use: tara (prims, ham=True) returns (primA, primB, faceA, faceB) so that a generator can cut or caulk one of the two faces."""
import sys, math, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import map_cut as M
GIZ = ('common/', 'sky/')


def kes(P, a, b):
    """clip the 2D polygon P to the left side of a->b"""
    o = []
    f = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    for i, p in enumerate(P):
        q = P[(i + 1) % len(P)]; u, v = f(p), f(q)
        if u >= 0: o.append(p)
        if (u > 0 > v) or (u < 0 < v): t = u / (u - v); o.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return o


def alan(P): return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) / 2


def tara(prims, zemin=None, ham=False):
    NO = []; F, D, izg = collections.defaultdict(list), [], collections.defaultdict(list)
    for i, p in enumerate(prims):
        if p.kind != 'brush': continue
        pl = [M.plane_of(f[0]) for f in p.faces]; v = p.verts()
        if not v: continue
        b = M.bounds(v); D.append((b, pl, all(f[1].startswith(GIZ) and 'caulk' not in f[1] for f in p.faces)))
        k = len(D) - 1; NO.append(i)
        if b[3] - b[0] < 9000 and not D[k][2]:
            for x in range(int(b[0] // 128), int(b[3] // 128) + 1):
                for y in range(int(b[1] // 128), int(b[4] // 128) + 1): izg[x, y].append(k)
        for j, (n, d) in enumerate(pl):
            if p.faces[j][1].startswith(GIZ): continue
            w = M.winding(pl, j)
            if not w or len(w) < 3: continue
            F[(round(n[0], 2) + 0., round(n[1], 2) + 0., round(n[2], 2) + 0., round(d / 2))].append((k, n, d, w, p.faces[j][1], j))
    def dolu(q, a, b):
        for i in izg.get((int(q[0] // 128), int(q[1] // 128)), ()):
            if i in (a, b): continue
            bb, pl, _ = D[i]
            if all(bb[k] - .01 <= q[k] <= bb[k + 3] + .01 for k in range(3)) and all(M.dot(n, q) <= d + .01 for n, d in pl): return True
        return False
    kotu, gor = [], set()
    for key, L in F.items():
        hepsi = L + F.get(key[:3] + (key[3] + 1,), [])
        for i, (a, n, d, w, s, ja) in enumerate(L):
            u = M.dot((0, 0, 1), n); U = (0, 0, 1) if abs(u) < .9 else (1, 0, 0)
            U = tuple(U[k] - M.dot(U, n) * n[k] for k in range(3)); l = math.sqrt(M.dot(U, U)); U = tuple(q / l for q in U); V = (n[1] * U[2] - n[2] * U[1], n[2] * U[0] - n[0] * U[2], n[0] * U[1] - n[1] * U[0])
            P = [(M.dot(q, U), M.dot(q, V)) for q in w]; P = P if alan(P) > 0 else P[::-1]
            x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
            for b, m, e, z, t, jb in hepsi[i + 1:]:
                if a == b or abs(d - e) > .08 or (min(a, b), max(a, b), key) in gor: continue
                Q = [(M.dot(q, U), M.dot(q, V)) for q in z]
                if min(q[0] for q in Q) > x1 - .3 or max(q[0] for q in Q) < x0 + .3 or min(q[1] for q in Q) > y1 - .3 or max(q[1] for q in Q) < y0 + .3: continue
                Q = Q if alan(Q) > 0 else Q[::-1]
                for g in range(len(P)):
                    Q = kes(Q, P[g], P[(g + 1) % len(P)])
                    if len(Q) < 3: break
                if len(Q) < 3 or alan(Q) < 1: continue
                c = (sum(q[0] for q in Q) / len(Q), sum(q[1] for q in Q) / len(Q)); acik = False
                for q in [c] + [((q[0] + c[0]) / 2, (q[1] + c[1]) / 2) for q in Q] + [(q[0] * .9 + c[0] * .1, q[1] * .9 + c[1] * .1) for q in Q]:
                    r = tuple(U[k] * q[0] + V[k] * q[1] + n[k] * (d + .4) for k in range(3))
                    if (zemin is None or r[2] > zemin(r[0], r[1]) + .5) and not dolu(r, a, b): acik = True; o = r; break
                if acik: gor.add((min(a, b), max(a, b), key)); kotu.append((round(alan(Q), 1), tuple(round(v) for v in o), s.split('/')[-1], t.split('/')[-1], tuple(round(v, 1) for v in n)) if not ham else (NO[a], NO[b], ja, jb))
    return sorted(kotu, reverse=True)


if __name__ == '__main__':
    m = M.load(sys.argv[1]); zemin = None                                 # zemin (x, y) -> ground height: faces under it are ignored
    top = 0
    for e in m.ents if hasattr(m, 'ents') else m:
        if len(e.prims) < 2: continue
        k = tara(e.prims, zemin); top += len(k)
        if k: print(e.keys.get('targetname', e.cls()), len(k), 'alan', round(sum(q[0] for q in k)))
        for q in k[:int(sys.argv[3]) if len(sys.argv) > 3 else 25]: print('  ', *q)
    print('COPLANAR OVERLAPS', top)
