#!/usr/bin/env python3
"""Turn a CoD1 .bsp back into a .map you can open, measure or cut with map_cut.py.

    python bsp_to_map.py map.bsp <game>/Main out.map [--box X0 Y0 Z0 X1 Y1 Z1]

- Brush faces get their real texture position back: it is solved from the drawn triangles on the same plane.
- Triangles that lie on no brush (terrain, roads, roofs, rubble) become patchTerrainDef3 pieces, two triangles to a
  quad where they fit.
- Entities are copied as they are; brush entities get their brushes back (plus an origin brush).
It is a reference and a parts store: cut pieces out of it. A whole map is not meant to be compiled again.
"""
import collections
import math
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsplib
import map_cut as M
from bsp_render import Files


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def tri_plane(P):
    n = cross(sub(P[2], P[0]), sub(P[1], P[0]))          # drawn triangles are clockwise
    l = math.sqrt(M.dot(n, n))
    if l < 1e-4:
        return None
    n = (n[0] / l, n[1] / l, n[2] / l)
    return n, M.dot(n, P[0])


def key(n, d):
    return (round(n[0] * 50), round(n[1] * 50), round(n[2] * 50), round(d / 2))


def near_keys(n, d):
    k = key(n, d)
    for e in (0, -1, 1):
        yield k[:3] + (k[3] + e,)


class Sizes(object):
    def __init__(self, main):
        self.fs, self.c = Files(main), {}

    def get(self, sh):
        if sh not in self.c:
            im = self.fs.texture('textures/' + sh)
            self.c[sh] = im.size if im else (256, 256)
        return self.c[sh]


def affine(P, val, n):
    """vector A in the plane and offset with A.p + o = val at the three corners"""
    e1, e2 = sub(P[1], P[0]), sub(P[2], P[0])
    a, b, c = M.dot(e1, e1), M.dot(e1, e2), M.dot(e2, e2)
    det = a * c - b * b
    if abs(det) < 1e-6:
        return None
    v1, v2 = val[1] - val[0], val[2] - val[0]
    s, t = (v1 * c - v2 * b) / det, (v2 * a - v1 * b) / det
    A = [s * e1[i] + t * e2[i] for i in range(3)]
    return A, val[0] - M.dot(A, P[0])


def convert(path, main, box=None):
    b = bsplib.load(path)
    sizes = Sizes(main)
    tris, index = [], collections.defaultdict(list)
    seen_soups = b.models[0], struct.unpack_from('<6f6i', b._d, b._lu[27][0])[6:8]
    for s in b.soups[seen_soups[1][0]:seen_soups[1][0] + seen_soups[1][1]]:
        sh = b.shaders[s['shader']]
        fv, fi = s['firstVert'], s['firstIndex']
        for k in range(0, s['numIndexes'] - 2, 3):
            ii = [fv + b.indexes[fi + k + j] for j in range(3)]
            P = [b.vert(i) for i in ii]
            if box and not all(box[j] <= sum(p[j] for p in P) / 3 <= box[j + 3] for j in range(3)):
                continue
            pl = tri_plane(P)
            if pl is None:
                continue
            index[key(*pl)].append(len(tris))
            tris.append([sh, P, [b.vert_uv(i) for i in ii], pl, False, s['i']])
    stats = collections.Counter()

    def brush(i, org=(0, 0, 0)):
        f = b.faces(i)
        v = bsplib.verts_of(f)
        if len(v) < 4:
            return None
        out = []
        for nx, ny, nz, d, sh in f:
            n = (nx, ny, nz)
            fc = [p for p in v if abs(M.dot(n, p) - d) < .15]
            if len(fc) < 3:
                continue                                            # bevel plane: touches no corner
            t = (0, 0, 0, .25, .25, 0, 0, 0, 0)
            c = tuple(sum(p[j] for p in fc) / len(fc) for j in range(3))
            if not sh.startswith(('common/', 'sky/')):
                best = None
                for kk in near_keys(n, d):
                    for q in index.get(kk, ()):
                        T = tris[q]
                        if T[0] != sh or M.dot(T[3][0], n) < .999:
                            continue
                        m = tuple(sum(p[j] for p in T[1]) / 3 for j in range(3))
                        if all(M.dot(g[:3], m) - g[3] < .3 for g in f):
                            T[4] = True
                            if best is None:
                                best = T
                if best:
                    w, h = sizes.get(sh)
                    a1 = affine(best[1], [q[0] * w for q in best[2]], n)
                    a2 = affine(best[1], [q[1] * h for q in best[2]], n)
                    if a1 and a2 and M.dot(a1[0], a1[0]) > 1e-9 and M.dot(a2[0], a2[0]) > 1e-9:
                        # the brush may be an entity with an origin: shift the offset
                        dd = d + M.dot(n, org)
                        five, _ = M.uv_params(n, dd, a1[0], a2[0], a1[1] - M.dot(a1[0], org), a2[1] - M.dot(a2[0], org))
                        t = tuple(five) + (0, 0, 0, 0)
                        stats['solved'] += 1
                    else:
                        stats['open'] += 1
                else:
                    stats['hidden'] += 1
            u = cross(n, (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0))
            l = math.sqrt(M.dot(u, u))
            u = (u[0] / l, u[1] / l, u[2] / l)
            w2 = cross(n, u)
            c = tuple(c[j] + org[j] for j in range(3))
            p2 = tuple(c[j] + 64 * w2[j] for j in range(3))
            p3 = tuple(c[j] + 64 * u[j] for j in range(3))
            if M.dot(M.plane_of((c, p2, p3))[0], n) < 0:
                p2, p3 = p3, p2
            out.append(((c, p2, p3), sh, list(t)))
        return M.Brush(out) if len(out) >= 4 else None

    world, m0 = [], b.models[0]
    for i in range(m0['firstBrush'], m0['firstBrush'] + m0['numBrushes']):
        if box:
            a = [b._side_f[(b._first[i] + k) * 2] for k in (0, 2, 4, 1, 3, 5)]
            if not all(box[j] <= (a[j] + a[j + 3]) / 2 <= box[j + 3] for j in range(3)):
                continue
        q = brush(i)
        if q:
            world.append(q)
        else:
            stats['bad brush'] += 1
    # triangles without a brush: pair them inside their soup
    free = [T for T in tris if not T[4]]
    edges = collections.defaultdict(list)
    rk = lambda p: (round(p[0], 1), round(p[1], 1), round(p[2], 1))
    used = set()
    for i, T in enumerate(free):
        for j in range(3):
            edges[T[5], frozenset((rk(T[1][j]), rk(T[1][(j + 1) % 3])))].append((i, j))
    col = lambda p, u: list(p) + [u[0], u[1], 255, 255, 255, 255, 0]
    for i, T in enumerate(free):
        if i in used:
            continue
        used.add(i)
        pick = None
        for j in range(3):
            for o, k in edges[T[5], frozenset((rk(T[1][j]), rk(T[1][(j + 1) % 3])))]:
                if o not in used and M.dot(free[o][3][0], T[3][0]) > .9995:
                    pick = (j, o, k)
                    break
            if pick:
                break
        P, W = T[1], T[2]
        if pick:
            j, o, k = pick
            used.add(o)
            a, bb, c = j, (j + 1) % 3, (j + 2) % 3
            e = (k + 2) % 3
            q = [(P[c], W[c]), (P[a], W[a]), (free[o][1][e], free[o][2][e]), (P[bb], W[bb])]   # ring c a e b
            rows = [[col(*q[0]), col(*q[1])], [col(*q[3]), col(*q[2])]]
            stats['quads'] += 1
        else:
            rows = [[col(P[0], W[0]), col(P[1], W[1])], [col(P[2], W[2]), col(P[2], W[2])]]
            stats['single triangles'] += 1
        world.append(M.Patch('patchTerrainDef3', T[0], '( 2 2 0 0 0 0 8 )', rows))
    ents = []
    for t in re.findall(r'\{([^}]*)\}', b.entity_text):
        k = dict(re.findall(r'"([^"]*)" "([^"]*)"', t))
        e = M.Ent(k)
        mo = k.get('model', '')
        if mo.startswith('*'):
            m = b.models[int(mo[1:])]
            del k['model']
            org = tuple(float(v) for v in k.get('origin', '0 0 0').split())
            e.prims = [q for q in (brush(i, org) for i in range(m['firstBrush'], m['firstBrush'] + m['numBrushes'])) if q]
            if 'origin' in k and e.prims:
                e.prims.append(cube(org, 4, 'common/origin'))
                del k['origin']
        ents.append(e)
    ents[0].prims = world
    if box:
        ents = [ents[0]] + [e for e in ents[1:] if (e.origin() and M.inside(M.Patch('', '', '', [[list(e.origin())]]), box, 'full'))
                            or any(M.inside(p, box, 'centre') for p in e.prims)]
    return M.Map(ents), stats


def cube(c, r, sh):
    x0, y0, z0, x1, y1, z1 = [c[i] - r for i in range(3)] + [c[i] + r for i in range(3)]
    t = [0, 0, 0, .25, .25, 0, 0, 0, 0]
    return M.Brush([(q, sh, t) for q in (
        ((x1, y1, z0), (x0, y1, z0), (x0, y0, z0)), ((x0, y0, z1), (x0, y1, z1), (x1, y1, z1)),
        ((x0, y0, z1), (x1, y0, z1), (x1, y0, z0)), ((x1, y0, z1), (x1, y1, z1), (x1, y1, z0)),
        ((x1, y1, z1), (x0, y1, z1), (x0, y1, z0)), ((x0, y1, z1), (x0, y0, z1), (x0, y0, z0)))])


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        raise SystemExit(__doc__)
    box = [float(v) for v in a[a.index('--box') + 1:a.index('--box') + 7]] if '--box' in a else None
    m, st = convert(a[0], a[1], box)
    open(a[2], 'w', newline='', encoding='latin-1').write('\r\n'.join(e.text() for e in m.ents) + '\r\n')
    print(dict(st), 'entities', len(m.ents))


if __name__ == '__main__':
    main()
