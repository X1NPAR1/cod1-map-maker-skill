#!/usr/bin/env python3
"""cover_study.py <map.bsp|map.d3dbsp> [out.json] : how cover nodes sit against the geometry (CoD1 v59 and CoD2 v4).
Every node_cover_*/node_concealment_* is measured in its own frame (forward = its angle):
  wall    distance from the node to the first solid straight ahead, 20 u above the node
  top     height of that solid above the node (rays every 6 u up to 96)
  edge_l / edge_r  how far to the left / right (u) the solid ends at chest height (999 = no end within 96)
  prop    when no brush/mesh is ahead: the misc_model in front (name, distance)
  path    distance to the nearest node_pathnode, cover: to the nearest other cover node"""
import json, math, re, struct, sys, collections
import numpy as np
SKIP = ('sky', 'clipplayer', 'clip_player', 'trigger', 'hint', 'portal', 'origin', 'aitrig', 'foliage', 'mine', 'mantle', 'ladder', 'vehicle', 'decal', 'smoke', 'grass', 'fence', 'light')


class Map:
    def __init__(s, path, shift=None):
        d = open(path, 'rb').read(); v = struct.unpack_from('<i', d, 4)[0]; s.v = v
        lump = lambda i: (lambda a, b: d[b:b + a])(*struct.unpack_from('<ii', d, 8 + i * 8))
        L = dict(plane=2, side=3, brush=4, soup=6, vert=7, idx=8, model=27, ent=29, vs=44) if v == 59 else dict(plane=4, side=5, brush=6, soup=7, vert=8, idx=9, model=35, ent=37, vs=68)
        mats = [lump(0)[i:i + 64].split(b'\0')[0].decode('latin-1').lower().replace('\\', '/') for i in range(0, len(lump(0)), 72)]
        s.mats = [m[9:] if m.startswith('textures/') else m for m in mats]
        P = np.frombuffer(lump(L['plane']), '<f4').reshape(-1, 4).astype(float)
        sf = np.frombuffer(lump(L['side']), '<f4').reshape(-1, 2)[:, 0]; si = np.frombuffer(lump(L['side']), '<u4').reshape(-1, 2)
        B = np.frombuffer(lump(L['brush']), '<u2').reshape(-1, 2)
        txt = lump(L['ent']).split(b'\0')[0].decode('latin-1')
        s.ents = [dict(re.findall(r'"([^"]+)" "([^"]*)"', e)) for e in re.findall(r'\{([^{}]*)\}', txt)]
        mr = np.frombuffer(lump(L['model']), '<f4').reshape(-1, 12); mi = np.frombuffer(lump(L['model']), '<i4').reshape(-1, 12)
        first = np.concatenate([[0], np.cumsum(B[:, 0].astype(int))])
        s.box, s.pl = [], []
        use = [(0, (0, 0, 0))]
        for e in s.ents:
            if e.get('model', '')[:1] == '*' and not e.get('classname', '').startswith(('trigger', 'info')) :
                k = (shift or {}).get(e.get('targetname'), (0, 0, 0))          # compiled at an offset and moved in at run time; None = ignore
                if k is not None: use.append((int(e['model'][1:]), tuple(float(a) - b for a, b in zip(e.get('origin', '0 0 0').split(), k))))
        for m, ofs in use:
            if m >= len(mi): continue
            for b in range(mi[m][10], mi[m][10] + mi[m][11]):
                f, n = first[b], int(B[b, 0]); name = s.mats[si[f, 1]] if si[f, 1] < len(s.mats) else ''
                if any(k in name for k in SKIP): continue
                N = np.zeros((n, 4)); lo, hi = sf[[f, f + 2, f + 4]] + ofs, sf[[f + 1, f + 3, f + 5]] + ofs
                for a in range(3): N[2 * a, a] = -1; N[2 * a, 3] = -lo[a]; N[2 * a + 1, a] = 1; N[2 * a + 1, 3] = hi[a]
                if n > 6:
                    q = P[si[f + 6:f + n, 0]].copy(); q[:, 3] += q[:, :3] @ np.array(ofs); N[6:] = q
                s.box.append((*lo, *hi)); s.pl.append(N)
        s.box = np.array(s.box, float)
        vb = np.frombuffer(lump(L['vert']), np.uint8).reshape(-1, L['vs'])[:, :12].copy().view('<f4').astype(float)
        ix = np.frombuffer(lump(L['idx']), '<u2').astype(int); T = []
        for q in struct.iter_unpack('<hhihhi' if v == 59 else '<HHIHHI', lump(L['soup'])):
            if any(k in s.mats[q[0]] for k in SKIP): continue
            T.append(vb[q[2] + ix[q[5]:q[5] + q[4] // 3 * 3]].reshape(-1, 3, 3))
        s.T = np.concatenate(T) if T else np.zeros((0, 3, 3)); s.tc = s.T.mean(1); s.tr = np.linalg.norm(s.T - s.tc[:, None], axis=2).max(1)

    def near(s, c, r):
        """geometry subset around c: every ray below is traced only against it"""
        if not hasattr(s, 'tlo'):
            s.tlo, s.thi = s.T.min(1), s.T.max(1); m = max(map(len, s.pl)); s.PL = np.zeros((len(s.pl), m, 4)); s.PL[:, :, 3] = 1e9
            for i, N in enumerate(s.pl): s.PL[i, :len(N)] = N
        k = ((s.box[:, :3] < c + r) & (s.box[:, 3:] > c - r)).all(1); s._nb, s._bx = s.PL[k], s.box[k]
        k = ((s.tlo < c + r) & (s.thi > c - r)).all(1); t = s.T[k]; s._a, s._u, s._w, s._lo, s._hi = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], s.tlo[k], s.thi[k]

    def cull(s, O, D, far):
        """keep only what the bounding box of this ray bundle touches"""
        E = O + D * far; lo = np.minimum(O.min(0), E.min(0)) - .1; hi = np.maximum(O.max(0), E.max(0)) + .1
        s.nb = s._nb[((s._bx[:, :3] < hi) & (s._bx[:, 3:] > lo)).all(1)]
        k = ((s._lo < hi) & (s._hi > lo)).all(1); s.a, s.u, s.w = s._a[k], s._u[k], s._w[k]

    def rays(s, O, D, far):
        """distance along D for each origin (far when free)"""
        out = np.full(len(O), float(far)); s.cull(O, D, far)
        if len(s.nb):
            den = s.nb[:, :, :3] @ D; num = s.nb[None, :, :, 3] - np.einsum('ri,bpi->rbp', O, s.nb[:, :, :3])
            with np.errstate(divide='ignore', invalid='ignore'): t = num / den
            t0 = np.maximum(0, np.where(den < -1e-9, t, 0).max(2)); t1 = np.where(den > 1e-9, t, far).min(2)
            ok = (t0 <= t1) & ((abs(den) >= 1e-9) | (num >= 0)).all(2); out = np.minimum(out, np.where(ok, t0, far).min(1))
        if len(s.a):
            h = np.cross(D, s.w); det = (s.u * h).sum(1); k = abs(det) > 1e-6
            if k.any():
                a, u, w, h, det = s.a[k], s.u[k], s.w[k], h[k], det[k]; q = O[:, None] - a; m = (q * h).sum(2) / det
                g = np.cross(q, u); n = g @ D / det; t = (g * w).sum(2) / det
                out = np.minimum(out, np.where((m >= 0) & (n >= 0) & (m + n <= 1) & (t >= 0), t, far).min(1))
        return out


def study(path):
    M = Map(path); N = []
    for e in M.ents:
        c = e.get('classname', '')
        if c.startswith('node_') and 'negot' not in c and 'origin' in e:
            a = e.get('angles', '0 %s 0' % e.get('angle', 0)).split()
            N.append((c[5:], np.array([float(v) for v in e['origin'].split()]), float(a[1]) if len(a) > 1 else 0., int(e.get('spawnflags', 0) or 0)))
    pr = [(e['model'].split('/')[-1], np.array([float(v) for v in e['origin'].split()])) for e in M.ents if e.get('classname') in ('misc_model', 'script_model', 'script_vehicle') and '/' in e.get('model', '') and 'origin' in e]
    PP = np.array([p for _, p in pr]) if pr else np.zeros((0, 3))
    path_ = np.array([p for c, p, _, _ in N if c == 'pathnode']) if N else []; cov = [(c, p, y, f) for c, p, y, f in N if c.startswith(('cover', 'conceal'))]
    CP = np.array([p for _, p, _, _ in cov]); out = []
    Z = np.arange(8, 98, 6.); S = np.arange(-96, 97, 4.)
    for c, p, yaw, fl in cov:
        r = math.radians(yaw); F = np.array([math.cos(r), math.sin(r), 0]); Lf = np.array([-F[1], F[0], 0])
        M.near(p, 150); dn = M.rays((p + [0, 0, 24])[None], np.array([0, 0, -1.]), 120)[0]; g = p - [0, 0, dn - 24]        # floor under the node
        v = M.rays(g + np.outer(Z, [0, 0, 1.]), F, 72); wall = float(v[2]); top = 0
        for z, t in zip(Z, v):
            if t >= 72: break
            top = float(z) + 3
        row = dict(t=c, wall=round(min(v[:4]), 1), top=top, flags=fl, z=round(float(24 - dn), 1) if dn < 119 else None)
        h = 30 if top < 48 else 48
        if min(v[:4]) < 72:
            a = M.rays(g + np.outer(S, Lf) + [0, 0, h if top > h else max(8, top - 6)], F, 90); m = len(S) // 2; lim = min(v[:4]) + 28
            el = next((S[i] for i in range(m, len(S)) if a[i] > lim), 999); er = next((-S[i] for i in range(m, -1, -1) if a[i] > lim), 999)
            row.update(edge_l=float(el), edge_r=float(er))
        if len(PP):
            q = PP - g; f = q @ F; l = q @ Lf; ok = np.nonzero((f > 4) & (f < 90) & (abs(l) < 60) & (abs(q[:, 2]) < 40))[0]
            if len(ok): i = ok[np.argmin(f[ok] + abs(l[ok]))]; row.update(prop=pr[i][0], pf=round(float(f[i]), 1), pl=round(float(l[i]), 1))
        if len(path_): row['path'] = round(float(np.linalg.norm(path_ - p, axis=1).min()), 1)
        if len(CP) > 1: row['cover'] = round(float(np.sort(np.linalg.norm(CP - p, axis=1))[1]), 1)
        out.append(row)
    return out


if __name__ == '__main__':
    o = study(sys.argv[1]); print(sys.argv[1], len(o), dict(collections.Counter(x['t'] for x in o)))
    if len(sys.argv) > 2: json.dump(o, open(sys.argv[2], 'w'))
