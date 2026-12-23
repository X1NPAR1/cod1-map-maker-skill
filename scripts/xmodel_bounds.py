#!/usr/bin/env python
"""xmodel_bounds.py <Main folder> model [model ...] : real extents of CoD1 xmodels (version 14) read from their collision triangles.
The six floats at the start of the file are only a radius box. The collision surfaces carry true mins/maxs: mins z is where the foot is, so a prop
stands on the ground when  origin z = ground - mins z.  Models without collision surfaces (grass, trees, decals) return None."""
import glob, struct, sys, zipfile
_Z = {}


def data(main, name):
    if main not in _Z:
        _Z[main] = {}
        for p in sorted(glob.glob(main+'/pak*.pk3')):
            z = zipfile.ZipFile(p)
            for i in z.namelist():
                if i.lower().startswith('xmodel/'):
                    _Z[main][i.lower()] = (z, i)
    e = _Z[main].get('xmodel/'+name.lower())
    return e and e[0].read(e[1])


def bounds(main, name):
    d = data(main, name)
    if not d or struct.unpack_from('<H', d)[0] != 14:
        return None
    o = 26
    for _ in range(3):
        o = d.index(b'\0', o+4)+1
    _, n = struct.unpack_from('<iI', d, o); o += 8
    if not 0 < n < 200:
        return None
    lo, hi = [1e9]*3, [-1e9]*3
    for _ in range(n):
        t = struct.unpack_from('<i', d, o)[0]; o += 4+48*t; b = struct.unpack_from('<6f', d, o); o += 36
        if not all(abs(v) < 5000 for v in b):
            return None
        lo = [min(a, c) for a, c in zip(lo, b[:3])]; hi = [max(a, c) for a, c in zip(hi, b[3:])]
    return lo+hi


if __name__ == '__main__':
    for m in sys.argv[2:]:
        b = bounds(sys.argv[1], m); print('%-32s %s' % (m, 'no collision surface' if not b else 'x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f' % (b[0], b[3], b[1], b[4], b[2], b[5])))
