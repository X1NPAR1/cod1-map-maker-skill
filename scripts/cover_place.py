#!/usr/bin/env python3
"""cover_place.py <map.bsp|map.d3dbsp> <out.json> [options] : finds cover positions the way the stock maps place them (CoD1 and CoD2).
Seeds = the path nodes compiled into the bsp (so every cover stays next to the network). From each seed rays find a wall/obstacle; the
node goes 18 u in front of it and FACES it (= the enemy direction). Type from the measured obstacle:
  top 26..40 -> node_cover_crouch (window sill with a lintel: node_cover_crouch_window, CoD2)   top 40..64 -> node_cover_stand
  higher: only where the obstacle ends 20 u to the side: node_cover_left (open on its left) / node_cover_right;
  low wall end -> +DONT_STAND (4), sill under the opening -> +DONT_CROUCH (8).
A cover is kept only with standing room, a free walk from its seed, a free line of fire and a path node of the map in front of it.
Options: --gap N min distance between covers (default 76), --max N, --shift f.json {targetname: [dx,dy,dz] or null} brushmodels compiled elsewhere,
--models f.npz (arrays x0,x1.. of extra collision triangles named by any key)"""
import json, math, sys, os, collections
import numpy as np
import cover_study as cs
from concurrent.futures import ProcessPoolExecutor
UP = np.array([0, 0, 1.]); M = None; PN = None


def opt(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def load():
    global M, PN
    sh = json.load(open(opt('--shift'))) if opt('--shift') else {}
    M = cs.Map(sys.argv[1], sh)
    if opt('--models'):
        z = np.load(opt('--models')); T = [z[k] for k in z.files if len(z[k])]
        if T: M.T = np.concatenate([M.T] + T)
    PN = [(np.array([float(v) for v in e['origin'].split()]), e) for e in M.ents if e.get('classname', '').startswith('node_') and 'negot' not in e['classname']]


def floor(p, up=30):
    d = M.rays((p + UP * up)[None], -UP, 130)[0]
    return p + UP * (up - d) if d < 129 else None


def ray(p, D, far): return M.rays(np.atleast_2d(p), D, far)


def room(g):
    """standing box: 15 u free to every side from +20 to +66, no ceiling"""
    if ray(g + UP * 20, UP, 48)[0] < 48: return False
    O = g + np.outer(np.arange(18, 70, 4.), UP)
    return all(ray(O, np.array([math.cos(a), math.sin(a), 0]), 15 * (1 if i % 2 == 0 else 1.2)).min() >= 15 for i, a in enumerate(np.arange(8) * math.pi / 4))


def walk(a, b):
    d = b - a; d[2] = 0; L = np.linalg.norm(d)
    if L < 4: return True
    D = d / L; s = np.array([-D[1], D[0], 0]); O = np.array([a + s * k + UP * z for k in (-14, 0, 14) for z in (18, 24, 34, 44, 62)])
    return ray(O, D, L).min() >= L - .5


def measure(g, F):
    Lf = np.array([-F[1], F[0], 0]); Z = np.arange(8, 122, 6.); v = ray(g + np.outer(Z, UP), F, 60); top = 0; ov = False
    for z, t in zip(Z, v):
        if t >= 60: break
        top = float(z) + 3
    if top and top < 118: ov = bool((v[Z > top + 16] < 40).any())
    return top, float(v[:4].min()), ov, Lf


def fire(g, F, h, off=0., far=260):
    Lf = np.array([-F[1], F[0], 0]); return ray(g + Lf * off + UP * h, F, far)[0] >= far


def front(p, F):
    q = P2 - p; L = np.linalg.norm(q[:, :2], axis=1); f = q @ F
    return ((L > 220) & (L < 1600) & (f > .85 * L) & (abs(q[:, 2]) < 260)).sum() >= 2


def turn(g, F, far):
    """square the direction to the surface: two parallel rays"""
    for _ in range(2):
        Lf = np.array([-F[1], F[0], 0]); d = ray(np.array([g + UP * 22 + Lf * 6, g + UP * 22 - Lf * 6]), F, far)
        if d.max() >= far or abs(d[0] - d[1]) > 14: return None
        a = math.atan2(d[1] - d[0], 12); c, s = math.cos(-a), math.sin(-a); F = np.array([F[0] * c - F[1] * s, F[0] * s + F[1] * c, 0])
    return F


def seat(g0, h, F, seed):
    """h: point on the obstacle (z = 22 above g0) -> floor point 18 u in front of it, or None"""
    p = floor(h - F * 18 - UP * 22)
    if p is None or abs(p[2] - g0[2]) > 40: return None
    d = ray(p + np.outer([20, 27], UP), F, 40).min()
    if d >= 40: return None
    w = ray(p + np.outer(np.arange(18, 70, 4.), UP), F, 44)                     # nearest thing at body height (a sill juts out further than the wall)
    d = min(d, w[w > 1].min() if (w > 1).any() else d); p = p + F * (d - 18); p = floor(p)
    if p is None: return None
    Lf = np.array([-F[1], F[0], 0]); O = np.array([p + Lf * k + UP * z for k in (-15.5, -8, 0, 8, 15.5) for z in range(6, 70, 6)])      # door/window trim beside the wall face
    e = 16.6 - ray(O, F, 30).min()
    if e > 0: p = p - F * min(e, 6)
    return p if room(p) and walk(seed.copy(), p) else None


def job(k):
    p0, e = PN[k]; M.near(p0, 330 if e['classname'] != 'node_pathnode' else 300); g0 = floor(p0); out = []
    if g0 is None: return out
    named = 'targetname' in e and 'cover' in e['classname']
    if named: r = math.radians(float(e.get('angles', '0 0 0').split()[1])); A = [r, r + .3, r - .3]
    else: A = np.arange(16) * math.pi / 8
    for a in A:
        F = np.array([math.cos(a), math.sin(a), 0]); d = ray(g0 + UP * 22, F, 110)[0]
        if d >= 110: continue
        F = turn(g0, F, 150)
        if F is None: continue
        d = ray(g0 + UP * 22, F, 150)[0]; h = g0 + UP * 22 + F * d; p = seat(g0, h, F, g0)
        if p is None: continue
        top, wall, ov, Lf = measure(p, F)
        def add(t, q, fl=0, s=0.):
            if front(q, F): out.append(dict(t=t, o=[round(float(v), 1) for v in q], yaw=round(math.degrees(math.atan2(F[1], F[0]))) % 360, fl=fl, s=s, top=top, n=k if named else -1))
        if 26 <= top < 64 and fire(p, F, top + 9 if top > 38 else 48):
            low = ray(p + np.outer(np.arange(-20, 21, 10.), Lf) + UP * (top - 8), F, 40).max() < 40      # solid over the whole body width
            if low: add('node_cover_crouch_window' if ov and top < 40 and M.v == 4 else 'node_cover_crouch' if top < 40 else 'node_cover_stand', p, 0, 6 if ov else 5)
        if top >= 29:
            hh = 46 if top > 52 else top - 7; S = np.arange(0, 141, 4.)
            for sg, t in ((1, 'node_cover_left'), (-1, 'node_cover_right')):
                w = ray(p + np.outer(S * sg, Lf) + UP * hh, F, 60); m = np.nonzero(w > 18 + 22)[0]
                if not len(m) or m[0] == 0 or m[0] + 6 >= len(S) or (w[m[0]:m[0] + 6] < 40).any(): continue
                op = w > 40; b = next((i for i in range(m[0], len(S)) if not op[i]), None)
                if b and 28 <= S[b] - S[m[0]] <= 120:                                          # opening with a sill = window: one node in its middle
                    q = floor(p + Lf * sg * (S[m[0]] + S[b] - 4) / 2)
                    if q is not None and room(q) and walk(p.copy(), q) and walk(g0.copy(), q):
                        t2, w2, ov2, _ = measure(q, F)
                        if 26 <= t2 < 64 and 12 < w2 < 24 and fire(q, F, max(48, t2 + 6)): add('node_cover_crouch_window' if ov2 and t2 < 40 and M.v == 4 else 'node_cover_crouch' if t2 < 40 else 'node_cover_stand', q, 0, 6)
                q = p + Lf * sg * (S[m[0]] - 21)
                q = floor(q) if abs(S[m[0]] - 21) > 3 else p
                if q is not None:
                    e = 16.6 - ray(np.array([q + Lf * k_ + UP * z for k_ in (-15.5, 0, 15.5) for z in range(6, 70, 6)]), F, 30).min()
                    if e > 6: continue
                    if e > 0: q = q - F * e
                if q is None or not room(q) or not walk(p.copy(), q) or not walk(g0.copy(), q): continue
                t2, w2, ov2, _ = measure(q, F)
                if t2 < 29 or not 12 < w2 < 24: continue
                if not fire(q, F, hh if t2 < 60 else 50, sg * 34): continue
                sill = ray(q + Lf * sg * 34 + UP * 20, F, 40)[0] < 40
                add(t, q, (4 if t2 < 60 else 0) | (8 if sill and t2 >= 60 else 0), 1 if t2 < 60 else 4 if not sill else 2)
    return out


def main():
    global P2
    load(); P2 = np.array([p for p, _ in PN]); n = len(PN); R = []
    with ProcessPoolExecutor(int(opt("--jobs", min(10, (os.cpu_count() or 4) - 2))), initializer=init) as ex:
        for r in ex.map(job, range(n), chunksize=12): R += r
    gap = float(opt('--gap', 76)); R.sort(key=lambda r: (-(r['n'] >= 0), -r['s'])); S = []; used = set()
    for r in R:
        if r['n'] >= 0:
            if r['n'] in used: continue
            used.add(r['n']); r['name'] = PN[r['n']][1]['targetname']
        o = np.array(r['o'])
        if any(abs(o[2] - q['o'][2]) < 60 and math.dist(r['o'][:2], q['o'][:2]) < (44 if (abs(r['yaw'] - q['yaw']) + 90) % 360 > 180 or {r['t'], q['t']} == {'node_cover_left', 'node_cover_right'} else gap) for q in S): continue
        S.append(r)
    S = S[:int(opt('--max', 600))]
    json.dump(S, open(sys.argv[2], 'w')); print(sys.argv[1].split('/')[-1], 'candidates', len(R), 'kept', len(S), dict(collections.Counter(r['t'] + ('+%d' % r['fl'] if r['fl'] else '') for r in S)), 'named', len(used), '/', sum('targetname' in e and 'cover' in e['classname'] for _, e in PN))


def init():
    global P2
    load(); P2 = np.array([p for p, _ in PN])


if __name__ == '__main__': main()
