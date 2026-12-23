#!/usr/bin/env python3
"""Cut a piece out of a CoD1 .map and place it elsewhere, rotated, with the textures locked.

    python map_cut.py in.map out.map --box X0 Y0 Z0 X1 Y1 Z1 [--to X Y Z] [--yaw DEG]
                      [--pivot X Y Z] [--ents misc_model,light] [--skip sky/,common/hint]

The CoD Tools ship one real Infinity Ward source: maps/dawnville.map. Use it as the parts store of a Normandy town.
For other stock maps make a .map with bsp_to_map.py first.

As a library:
    m = load('dawnville.map')
    p = m.cut((x0, y0, z0, x1, y1, z1))          # Piece: prims (world), ents
    q = p.moved(yaw=90, pivot=(cx, cy, z), to=(X, Y, Z))
    lines = q.text_prims();  ents = q.ents       # paste into your generator
A brush belongs to the piece when its centre lies in the box (mode='touch': any overlap).
"""
import copy
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsplib

FACE = re.compile(r'\s*\(\s*(\S+) (\S+) (\S+)\s*\)\s*\(\s*(\S+) (\S+) (\S+)\s*\)\s*\(\s*(\S+) (\S+) (\S+)\s*\)\s*(\S+)\s+(.*)$')
# base normal, u axis, v axis (TextureAxisFromPlane; the first best wins)
BASE = (((0, 0, 1), (1, 0, 0), (0, -1, 0)), ((0, 0, -1), (1, 0, 0), (0, -1, 0)),
        ((1, 0, 0), (0, 1, 0), (0, 0, -1)), ((-1, 0, 0), (0, 1, 0), (0, 0, -1)),
        ((0, 1, 0), (1, 0, 0), (0, 0, -1)), ((0, -1, 0), (1, 0, 0), (0, 0, -1)))


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def num(v):
    r = round(v, 4)
    return str(int(r)) if r == int(r) else ('%.4f' % r).rstrip('0').rstrip('.')


def plane_of(p):
    a, b = [[p[i][k] - p[0][k] for k in range(3)] for i in (2, 1)]
    n = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    l = math.sqrt(dot(n, n)) or 1.0
    n = (n[0] / l, n[1] / l, n[2] / l)
    return n, dot(n, p[0])


def base_axis(n):
    best, pick = 0.0, BASE[0]
    for b in BASE:
        d = dot(n, b[0])
        if d > best + 1e-6:
            best, pick = d, b
    return pick


def uv_vectors(n, t):
    """t = (xshift, yshift, rotate, xscale, yscale) -> U, V, xshift, yshift in texels"""
    _, bu, bv = base_axis(n)
    s, c = math.sin(math.radians(t[2])), math.cos(math.radians(t[2]))
    sv, tv = [next(i for i in range(3) if a[i]) for a in (bu, bv)]
    U, V = [0.0] * 3, [0.0] * 3
    sx, sy = t[3] or .25, t[4] or .25
    U[sv], U[tv] = c * bu[sv] / sx, s * bu[sv] / sx
    V[sv], V[tv] = -s * bv[tv] / sy, c * bv[tv] / sy
    return U, V, t[0], t[1]


def uv_params(n, d, U, V, ou, ov):
    """inverse of uv_vectors for a face on the plane n.x = d. Returns the five numbers and the shear error."""
    bn, bu, bv = base_axis(n)
    out = []
    for A, o in ((U, ou), (V, ov)):
        k = -dot(A, bn) / dot(n, bn)
        out.append(([A[i] + k * n[i] for i in range(3)], o - k * d))
    (A, ou), (B, ov) = out
    sv, tv = [next(i for i in range(3) if a[i]) for a in (bu, bv)]
    r = math.atan2(A[tv] / bu[sv], A[sv] / bu[sv])
    la = math.hypot(A[sv], A[tv]) or 1e-9
    e = (-math.sin(r) * bv[tv], math.cos(r) * bv[tv])
    lb = B[sv] * e[0] + B[tv] * e[1]
    shear = abs(B[sv] * e[1] - B[tv] * e[0]) / (math.hypot(B[sv], B[tv]) or 1.0)
    if abs(lb) < 1e-6:
        lb = 1.0 / .25
    wrap = lambda v: v - 1024 * math.floor(v / 1024 + .5)          # stock textures are powers of two, 1024 at most
    return (wrap(ou), wrap(ov), math.degrees(r) % 360, 1 / la, 1 / lb), shear


class Xf(object):
    """rotate around the vertical axis through pivot, then move the pivot to `to`"""

    def __init__(self, yaw=0.0, pivot=(0, 0, 0), to=(0, 0, 0)):
        self.yaw, self.pv, self.to = yaw, pivot, to
        q = yaw % 360
        self.c, self.s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}.get(
            q, (math.cos(math.radians(q)), math.sin(math.radians(q))))

    def vec(self, v):
        return (self.c * v[0] - self.s * v[1], self.s * v[0] + self.c * v[1], v[2])

    def pt(self, p):
        v = self.vec([p[i] - self.pv[i] for i in range(3)])
        return (v[0] + self.to[0], v[1] + self.to[1], v[2] + self.to[2])


class Brush(object):
    kind = 'brush'

    def __init__(self, faces):
        self.faces = faces                     # [(p1, p2, p3), shader, [nine numbers]]
        self._v = None

    def planes(self):
        return [plane_of(f[0]) + (f[1],) for f in self.faces]

    def verts(self):
        if self._v is None:
            self._v = bsplib.verts_of([(n[0], n[1], n[2], d, s) for n, d, s in self.planes()])
        return self._v

    def shaders(self):
        return [f[1] for f in self.faces]

    def moved(self, x):
        out = []
        for pts, sh, t in self.faces:
            q = [x.pt(p) for p in pts]
            if sh.startswith('common/') or sh.startswith('sky/'):
                out.append((q, sh, t))
                continue
            n, _ = plane_of(pts)
            U, V, ou, ov = uv_vectors(n, t)
            U2, V2 = x.vec(U), x.vec(V)
            p0 = q[0]
            ou2 = dot(U, pts[0]) + ou - dot(U2, p0)
            ov2 = dot(V, pts[0]) + ov - dot(V2, p0)
            n2, d2 = plane_of(q)
            five, _ = uv_params(n2, d2, U2, V2, ou2, ov2)
            out.append((q, sh, list(five) + list(t[5:])))
        return Brush(out)

    def text(self):
        l = ['{']
        for pts, sh, t in self.faces:
            l.append(' '.join('( %s %s %s )' % tuple(num(v) for v in p) for p in pts)
                     + ' %s %s' % (sh, ' '.join(num(v) for v in t[:5]) + ' ' + ' '.join(str(int(v)) for v in t[5:9])))
        return '\r\n'.join(l + ['}'])


def winding(pl, i, big=70000.0):
    """polygon of face i of a brush given as [(n, d)] with n outward"""
    n, d = pl[i]
    a = max(range(3), key=lambda k: abs(n[k]))
    up = (1.0, 0, 0) if a == 2 else (0, 0, 1.0)
    k = dot(up, n)
    up = [up[j] - k * n[j] for j in range(3)]
    l = dot(up, up) ** .5
    up = [v / l for v in up]
    r = (up[1] * n[2] - up[2] * n[1], up[2] * n[0] - up[0] * n[2], up[0] * n[1] - up[1] * n[0])
    w = [[n[j] * d + big * (sx * r[j] + sy * up[j]) for j in range(3)] for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    for q, (m, e) in enumerate(pl):
        if q == i or not w:
            continue
        ds = [dot(m, p) - e for p in w]
        o = []
        for j, p in enumerate(w):
            b, db = w[(j + 1) % len(w)], ds[(j + 1) % len(w)]
            if ds[j] <= 0.01:
                o.append(p)
            if (ds[j] < -0.01 and db > 0.01) or (ds[j] > 0.01 and db < -0.01):
                t = ds[j] / (ds[j] - db)
                o.append([p[c] + t * (b[c] - p[c]) for c in range(3)])
        w = o if len(o) > 2 else []
    return w


def area(w):
    s = [0.0, 0.0, 0.0]
    for a, b in zip(w[1:], w[2:]):
        u, v = [a[i] - w[0][i] for i in range(3)], [b[i] - w[0][i] for i in range(3)]
        for i in range(3):
            s[i] += u[(i + 1) % 3] * v[(i + 2) % 3] - u[(i + 2) % 3] * v[(i + 1) % 3]
    return dot(s, s) ** .5 / 2


def clean(b, eps=0.35):
    """Drop near-duplicate planes and sliver faces. Brushes recovered from a .bsp often hold several copies of
    one plane that differ in the last digit; q3map then prints 'duplicate plane' or HANGS after writing the .prt.
    Returns a new Brush, or None when nothing solid is left."""
    f, pl = list(b.faces), [plane_of(q[0]) for q in b.faces]
    i = 0
    while i < len(f):                                    # near-duplicates: keep the first
        for j in range(i):
            if dot(pl[i][0], pl[j][0]) > .9985:
                w = winding(pl[:i] + pl[i + 1:], j if j < i else j - 1) or winding(pl, i)
                if not w or max(abs(dot(pl[i][0], p) - pl[i][1]) for p in w) < eps:
                    del f[i], pl[i]
                    i -= 1
                    break
        i += 1
    while True:                                          # slivers: remove the smallest one, then look again
        a = [area(w) if w else 0.0 for w in (winding(pl, k) for k in range(len(f)))]
        if len(f) < 4 or not a:
            return None
        k = min(range(len(f)), key=lambda q: a[q])
        if a[k] >= .5:
            break
        if len(f) == 4:
            return None
        del f[k], pl[k]
    return Brush(f)


class Patch(object):
    def __init__(self, kind, shader, head, rows):
        self.kind, self.shader, self.head, self.rows = kind, shader, head, rows   # rows of [x y z u v r g b a 0]

    def verts(self):
        return [tuple(c[:3]) for r in self.rows for c in r]

    def shaders(self):
        return [self.shader]

    def moved(self, x):
        return Patch(self.kind, self.shader, self.head, [[list(x.pt(c[:3])) + c[3:] for c in r] for r in self.rows])

    def text(self):
        l = [' {', '  ' + self.kind, '  {', '   ' + self.shader, '   ' + self.head, '(']
        for r in self.rows:
            l.append('( ' + ' '.join('( ' + ' '.join(('%.6f' % v if 3 <= i < 5 else num(v)) for i, v in enumerate(c))
                                     + ' )' for c in r) + ' )')
        return '\r\n'.join(l + [')', '  }', ' }'])


def parse_prim(lines):
    s = [x.strip() for x in lines if x.strip() not in ('', '{', '}') and not x.strip().startswith('//')]
    if not s:
        return None
    if not s[0].startswith('('):
        rows = []
        k = next(i for i, x in enumerate(s) if x == '(')
        for x in s[k + 1:]:
            if x == ')' or x == '}':
                break
            rows.append([[float(v) for v in c.split()] for c in re.findall(r'\(([^()]*)\)', x)])
        return Patch(s[0], s[1], s[2], rows)
    faces = []
    for x in s:
        m = FACE.match(x)
        if m:
            v = [float(m[i]) for i in range(1, 10)]
            faces.append(((tuple(v[0:3]), tuple(v[3:6]), tuple(v[6:9])), m[10], [float(q) for q in m[11].split()[:9]]))
    return Brush(faces)


class Ent(object):
    def __init__(self, keys=None, prims=None):
        self.keys, self.prims = keys or {}, prims or []

    def cls(self):
        return self.keys.get('classname', '')

    def origin(self):
        o = self.keys.get('origin')
        return tuple(float(v) for v in o.split()) if o else None

    def moved(self, x):
        k = dict(self.keys)
        if 'origin' in k and not (self.prims and self.cls() == 'worldspawn'):
            k['origin'] = ' '.join(num(v) for v in x.pt(self.origin()))
        if x.yaw % 360:
            if 'angles' in k:
                a = [float(v) for v in k['angles'].split()]
                k['angles'] = '%s %s %s' % (num(a[0]), num((a[1] + x.yaw) % 360), num(a[2]))
            elif 'angle' in k and float(k['angle']) >= 0:
                k['angle'] = num((float(k['angle']) + x.yaw) % 360)
            elif k.get('classname', '').startswith(('misc_model', 'script_model', 'node_', 'actor_', 'misc_mg42')):
                k['angles'] = '0 %s 0' % num(x.yaw % 360)
        return Ent(k, [p.moved(x) for p in self.prims])

    def text(self):
        l = ['{'] + ['"%s" "%s"' % kv for kv in self.keys.items()] + [p.text() for p in self.prims]
        return '\r\n'.join(l + ['}'])


def bounds(vs):
    return bsplib.aabb(vs) if vs else None


def inside(prim, b, mode):
    v = prim.verts()
    if not v:
        return False
    a = bounds(v)
    if mode == 'touch':
        return all(a[i] <= b[i + 3] and a[i + 3] >= b[i] for i in range(3))
    if mode == 'full':
        return all(a[i] >= b[i] - .5 and a[i + 3] <= b[i + 3] + .5 for i in range(3))
    return all(b[i] <= (a[i] + a[i + 3]) / 2 <= b[i + 3] for i in range(3))


class Piece(object):
    def __init__(self, prims, ents):
        self.prims, self.ents = prims, ents

    def moved(self, yaw=0, pivot=(0, 0, 0), to=None):
        x = Xf(yaw, pivot, pivot if to is None else to)
        return Piece([p.moved(x) for p in self.prims], [e.moved(x) for e in self.ents])

    def text_prims(self):
        return [p.text() for p in self.prims]

    def bounds(self):
        return bounds([v for p in self.prims for v in p.verts()])


class Map(object):
    def __init__(self, ents):
        self.ents = ents
        self.world = ents[0]

    def cut(self, box, ents=('misc_model', 'light', 'script_brushmodel', 'func_cullgroup'), skip=(), mode='centre',
            want=None):
        """func_cullgroup and func_group geometry is returned as entities / world prims"""
        ok = lambda p: not any(s.lower().startswith(tuple(skip)) for s in p.shaders()) if skip else True
        pr = [p for p in self.world.prims if inside(p, box, mode) and ok(p) and (want is None or want(p))]
        out = []
        for e in self.ents[1:]:
            c = e.cls()
            if c == 'func_group':
                pr += [p for p in e.prims if inside(p, box, mode) and ok(p) and (want is None or want(p))]
            elif c in ents or any(x.endswith('*') and c.startswith(x[:-1]) for x in ents):
                if e.prims:
                    q = [p for p in e.prims if inside(p, box, mode)]
                    if q and (c != 'func_cullgroup' or ok(q[0])):
                        out.append(Ent(dict(e.keys), q if c == 'func_cullgroup' else e.prims))
                elif e.origin() and all(box[i] <= e.origin()[i] <= box[i + 3] for i in range(3)):
                    out.append(copy.deepcopy(e))
        return Piece(pr, out)


def load(path):
    ents, d, cur, br = [], 0, None, None
    for l in open(path, encoding='latin-1'):
        s = l.strip()
        if s == '{':
            d += 1
            if d == 1:
                cur = Ent()
            elif d == 2:
                br = []
        elif s == '}':
            d -= 1
            if d == 0:
                ents.append(cur)
            elif d == 1:
                p = parse_prim(br)
                if p:
                    cur.prims.append(p)
        elif d == 1:
            m = re.match(r'"([^"]*)"\s+"([^"]*)"', s)
            if m:
                cur.keys[m[1]] = m[2]
        elif d >= 2:
            br.append(s)
    return Map(ents)


def main():
    a = sys.argv[1:]
    if len(a) < 3 or '--box' not in a:
        raise SystemExit(__doc__)

    def opt(name, n, dflt):
        if name not in a:
            return dflt
        k = a.index(name)
        return [float(v) for v in a[k + 1:k + 1 + n]]
    m = load(a[0])
    box = opt('--box', 6, None)
    kw = {}
    if '--ents' in a:
        kw['ents'] = tuple(a[a.index('--ents') + 1].split(','))
    if '--skip' in a:
        kw['skip'] = tuple(a[a.index('--skip') + 1].split(','))
    p = m.cut(box, **kw)
    pv = opt('--pivot', 3, [(box[0] + box[3]) / 2, (box[1] + box[4]) / 2, box[2]])
    p = p.moved(opt('--yaw', 1, [0])[0], pv, opt('--to', 3, pv))
    w = dict(m.world.keys)
    w['classname'] = 'worldspawn'
    out = [Ent(w, p.prims).text()] + [e.text() for e in p.ents]
    open(a[1], 'w', newline='', encoding='latin-1').write('\r\n'.join(out) + '\r\n')
    print('%d brushes, %d patches, %d entities -> %s' % (
        sum(q.kind == 'brush' for q in p.prims), sum(q.kind != 'brush' for q in p.prims), len(p.ents), a[1]))


if __name__ == '__main__':
    main()
