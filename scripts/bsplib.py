# -*- coding: utf-8 -*-
"""Reader for CoD1 .bsp files (IBSP v59). See references/bsp-reverse-engineering.md for the format.

    b = load('dawnville.bsp')
    b.shaders, b.models, b.soups, b.entity_text
    b.faces(i)       -> [(nx, ny, nz, d, shader), ...]   half spaces n.x <= d of brush i
    b.triangles(s)   -> [(v0, v1, v2), ...]              world triangles of soup s
    verts_of(faces)  -> corner points,   aabb(points)
"""
import io
import itertools
import math
import os
import struct

NUM_LUMPS = 33
AXIAL = ((-1.0, 0.0, 0.0), (1.0, 0.0, 0.0),
         (0.0, -1.0, 0.0), (0.0, 1.0, 0.0),
         (0.0, 0.0, -1.0), (0.0, 0.0, 1.0))
AXIAL_SIGN = (-1.0, 1.0, -1.0, 1.0, -1.0, 1.0)

_CACHE = {}


class Bsp(object):
    def __init__(self, path):
        self.path = path
        self.name = os.path.splitext(os.path.basename(path))[0]
        d = io.open(path, 'rb').read()
        ident, ver = struct.unpack_from('<4si', d, 0)
        if ident != b'IBSP':
            raise ValueError('not an IBSP file: %r' % ident)
        self.version = ver
        lu = []
        for i in range(NUM_LUMPS):
            ln, off = struct.unpack_from('<ii', d, 8 + i * 8)
            lu.append((off, ln))
        for i, (off, ln) in enumerate(lu):
            if off + ln > len(d):
                raise ValueError('lump %d runs past the end of the file (%s)' % (i, path))
        self._d = d
        self._lu = lu

        # shader
        off, ln = lu[0]
        self.shaders = []
        for i in range(ln // 72):
            nm = d[off + i * 72:off + i * 72 + 64].split(b'\x00')[0]
            nm = nm.decode('latin-1')
            # some stock maps store backslashes in shader names
            nm = nm.replace(chr(92), '/')
            if nm.startswith('textures/'):
                nm = nm[9:]
            self.shaders.append(nm)

        # plane
        off, ln = lu[2]
        f = struct.unpack_from('<%df' % (ln // 4), d, off)
        self.planes = [tuple(f[i * 4:i * 4 + 4]) for i in range(ln // 16)]

        # brushside
        off, ln = lu[3]
        self._side_f = struct.unpack_from('<%df' % (ln // 4), d, off)
        self._side_i = struct.unpack_from('<%di' % (ln // 4), d, off)

        # brush
        off, ln = lu[4]
        b = struct.unpack_from('<%dH' % (ln // 2), d, off)
        self._counts = [b[i * 2] for i in range(ln // 4)]
        self._first = []
        acc = 0
        for c in self._counts:
            self._first.append(acc)
            acc += c
        self.num_brushes = len(self._counts)

        # model
        off, ln = lu[27]
        self.models = []
        for i in range(ln // 48):
            v = struct.unpack_from('<6f6i', d, off + i * 48)
            self.models.append({'mins': list(v[0:3]), 'maxs': list(v[3:6]),
                                'firstBrush': v[10], 'numBrushes': v[11]})

        # soup / drawvert / drawindex
        off, ln = lu[6]
        self.soups = []
        for i in range(ln // 16):
            si, li, fv, nv, ni, fi = struct.unpack_from('<hhihhi', d, off + i * 16)
            self.soups.append({'i': i, 'shader': si, 'firstVert': fv,
                               'numVerts': nv, 'numIndexes': ni,
                               'firstIndex': fi})
        off, ln = lu[7]
        self._vert_off = off
        self.num_verts = ln // 44
        off, ln = lu[8]
        self.indexes = struct.unpack_from('<%dH' % (ln // 2), d, off)

        # entity text
        off, ln = lu[29]
        self.entity_text = d[off:off + ln].split(b'\x00')[0].decode('latin-1')

        self._faces_cache = {}

    # ---- brush ----------------------------------------------------------
    def faces(self, i):
        """faces of brush i: [(nx, ny, nz, d, shader), ...]"""
        c = self._faces_cache.get(i)
        if c is not None:
            return c
        out = []
        fs = self._first[i]
        for k in range(self._counts[i]):
            s = fs + k
            mat = self._side_i[s * 2 + 1]
            if k < 6:
                dd = self._side_f[s * 2] * AXIAL_SIGN[k]
                nx, ny, nz = AXIAL[k]
            else:
                pn = self._side_i[s * 2]
                if pn < 0 or pn >= len(self.planes):
                    continue
                nx, ny, nz, dd = self.planes[pn]
            sh = self.shaders[mat] if 0 <= mat < len(self.shaders) else 'common/caulk'
            out.append((nx, ny, nz, dd, sh))
        self._faces_cache[i] = out
        return out

    def vert(self, k):
        return struct.unpack_from('<3f', self._d, self._vert_off + k * 44)

    def vert_uv(self, k):
        """texture coordinate of a vertex (offset 12), 1.0 = one tile."""
        return struct.unpack_from('<2f', self._d, self._vert_off + k * 44 + 12)

    def triangles(self, soup):
        fv = soup['firstVert']
        fi = soup['firstIndex']
        out = []
        for k in range(0, soup['numIndexes'] - 2, 3):
            out.append((self.vert(fv + self.indexes[fi + k]),
                        self.vert(fv + self.indexes[fi + k + 1]),
                        self.vert(fv + self.indexes[fi + k + 2])))
        return out


def load(path):
    p = os.path.abspath(path)
    if p not in _CACHE:
        _CACHE[p] = Bsp(p)
    return _CACHE[p]


# ---- half spaces to corners ------------------------------------------------
EPS = 0.06


def verts_of(faces):
    n = len(faces)
    pts = []
    for a, b, c in itertools.combinations(range(n), 3):
        A, B, C = faces[a], faces[b], faces[c]
        det = (A[0] * (B[1] * C[2] - B[2] * C[1])
               - A[1] * (B[0] * C[2] - B[2] * C[0])
               + A[2] * (B[0] * C[1] - B[1] * C[0]))
        if abs(det) < 1e-6:
            continue
        dA, dB, dC = A[3], B[3], C[3]
        x = (dA * (B[1] * C[2] - B[2] * C[1])
             - A[1] * (dB * C[2] - B[2] * dC)
             + A[2] * (dB * C[1] - B[1] * dC)) / det
        y = (A[0] * (dB * C[2] - B[2] * dC)
             - dA * (B[0] * C[2] - B[2] * C[0])
             + A[2] * (B[0] * dC - dB * C[0])) / det
        z = (A[0] * (B[1] * dC - dB * C[1])
             - A[1] * (B[0] * dC - dB * C[0])
             + dA * (B[0] * C[1] - B[1] * C[0])) / det
        ok = True
        for f in faces:
            if f[0] * x + f[1] * y + f[2] * z - f[3] > EPS:
                ok = False
                break
        if ok:
            pts.append((x, y, z))
    uniq = []
    for p in pts:
        for q in uniq:
            if (abs(p[0] - q[0]) < 0.05 and abs(p[1] - q[1]) < 0.05
                    and abs(p[2] - q[2]) < 0.05):
                break
        else:
            uniq.append(p)
    return uniq


def aabb(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    zs = [p[2] for p in pts]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))
