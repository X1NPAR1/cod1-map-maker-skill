#!/usr/bin/env python3
"""Pictures of a compiled CoD1 .bsp without starting the game: real textures, real lightmaps, soft fog.

    python bsp_render.py map.bsp <game>/Main out_prefix views.json [--size 960x540] [--fov 80] [--jobs 6] [--full]

views.json: [["name", x, y, z, pitch, yaw], ...]  (game angles: pitch > 0 looks down). z is the eye.
The special view ["name", "top", x0, y0, x1, y1, zmax] looks straight down; geometry above zmax is cut away.
Models (trees, furniture, vehicles) are drawn as their triangles when the xmodel can be read, else left out.
--full ignores the lightmap (for a map that is not lit yet). Holes show in magenta where no sky brush is.
Needs numpy and Pillow. It checks geometry, textures, light and gaps. It does not replace the tour in the game.
"""
import glob
import io
import json
import math
import multiprocessing as mp
import os
import re
import struct
import sys
import zipfile

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsplib

SKIP = ('common/', 'textures/common/')


class Files(object):
    """game file system: loose files win over paks, later paks over earlier ones"""

    def __init__(self, main):
        self.main, self.idx = main, {}
        for p in sorted(glob.glob(os.path.join(main, '*.pk3')), key=lambda q: q.lower()):
            try:
                z = zipfile.ZipFile(p)
            except (zipfile.BadZipFile, OSError):
                continue
            for n in z.namelist():
                self.idx[n.lower()] = (z, n)

    def read(self, name):
        p = os.path.join(self.main, name)
        if os.path.isfile(p):
            return open(p, 'rb').read()
        e = self.idx.get(name.lower())
        return e[0].read(e[1]) if e else None

    def texture(self, name):
        for ext in ('.dds', '.tga', '.jpg'):
            d = self.read(name + ext)
            if d:
                try:
                    return Image.open(io.BytesIO(d)).convert('RGBA')
                except Exception:
                    pass
        return None

    def shader_maps(self):
        out, self.valpha = {}, set()
        for n in [k for k in self.idx if k.startswith('scripts/') and k.endswith('.shader')]:
            depth, name = 0, None
            for l in self.read(n).decode('latin-1').splitlines():
                l = l.split('//')[0].strip()
                if l == '{':
                    depth += 1
                elif l == '}':
                    depth -= 1
                elif depth == 0 and l:
                    name = l.lower().replace('\\', '/')
                elif depth == 2 and re.match(r'alphagen\s+vertex', l, re.I) and name:
                    self.valpha.add(name)
                elif depth == 2:
                    m = re.match(r'(?:clamp)?map\s+(textures/\S+|[a-z_0-9]+/\S+)', l, re.I)
                    if m and name not in out:
                        out[name] = os.path.splitext(m[1].replace('\\', '/'))[0]
        return out


def load_textures(b, fs):
    sm = fs.shader_maps()
    va = []
    tex = []
    for s in b.shaders:
        va.append('textures/' + s.lower() in fs.valpha and ('/ground/' in s or '/road/' in s) and '@' not in s)
        if s.lower().startswith('common/') or s.lower().startswith('sky/'):
            tex.append(None)
            continue
        im = fs.texture('textures/' + s) or fs.texture(sm.get('textures/' + s.lower(), 'x')) or fs.texture(s)
        if im is None:
            tex.append('miss')
            continue
        if max(im.size) > 256:
            im = im.resize((max(1, im.size[0] // 2), max(1, im.size[1] // 2)))
        tex.append(np.asarray(im, np.float32))
    return tex, va


class Scene(object):
    def __init__(self, path, main, full=False):
        b = self.b = bsplib.load(path)
        fs = Files(main)
        self.tex, self.va = load_textures(b, fs)
        d = b._d
        n = b.num_verts
        v = np.frombuffer(d, np.uint8, n * 44, b._vert_off).reshape(n, 44)
        f = v[:, :40].copy().view('<f4')
        self.P, self.UV, self.LM = f[:, 0:3].copy(), f[:, 3:5].copy(), f[:, 5:7].copy()
        ln, off = b._lu[1][1], b._lu[1][0]
        k = ln // 786432
        self.VA = v[:, 43].astype(np.float32) / 255
        self.lm = np.frombuffer(d, np.uint8, k * 786432, off).reshape(k, 512, 512, 3).astype(np.float32) if k and not full else None
        ents = [dict(re.findall(r'"([^"]*)" "([^"]*)"', e)) for e in re.findall(r'\{([^}]*)\}', b.entity_text)]
        off = {}
        for e in ents:
            if e.get('model', '').startswith('*'):
                off[int(e['model'][1:])] = [float(q) for q in e.get('origin', '0 0 0').split()]
        idx = np.asarray(b.indexes, np.int64)
        T, S, L, ALL = [], [], [], []
        mstart = [struct.unpack_from('<6f6i', d, b._lu[27][0] + i * 48)[6:8] for i in range(len(b.models))]
        owner = {}
        for m, (a, c) in enumerate(mstart):
            for i in range(a, a + c):
                owner[i] = m
        for s in b.soups:
            li = struct.unpack_from('<h', d, b._lu[6][0] + s['i'] * 16 + 2)[0]
            t = idx[s['firstIndex']:s['firstIndex'] + s['numIndexes']].reshape(-1, 3) + s['firstVert']
            m = owner.get(s['i'], 0)
            if m and m in off:
                q = np.unique(t)
                self.P[q] += off[m]
            T.append(t)
            S.append(np.full(len(t), s['shader']))
            L.append(np.full(len(t), li))
        self.T, self.S, self.L = np.concatenate(T), np.concatenate(S), np.concatenate(L)
        P = self.P[self.T]
        self.lo, self.hi = P.min(1), P.max(1)
        w = ents[0]
        self.miss = sorted({b.shaders[i] for i, t in enumerate(self.tex) if isinstance(t, str)})

    def render(self, view, W, H, fov):
        img = np.zeros((H, W, 3), np.float32) + (150, 160, 175)
        zb = np.full((H, W), 1e9, np.float32)
        top = view[1] == 'top'
        if top:
            x0, y0, x1, y1, zmax = map(float, view[2:7])
            k = min(W / (x1 - x0), H / (y1 - y0))
            sel = (self.hi[:, 0] > x0) & (self.lo[:, 0] < x1) & (self.hi[:, 1] > y0) & (self.lo[:, 1] < y1) & (self.hi[:, 2] < zmax)
        else:
            e = np.array(view[1:4], float)
            p, y = math.radians(view[4]), math.radians(view[5])
            F = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), -math.sin(p)])
            R = np.array([math.sin(y), -math.cos(y), 0.])
            U = np.cross(R, F)
            f = W / 2 / math.tan(math.radians(fov) / 2)
            c = (self.lo + self.hi) / 2 - e
            r = np.linalg.norm(self.hi - self.lo, axis=1) / 2
            z = c @ F
            t = W / 2 / f
            tv = H / 2 / f
            sel = (z > -r) & (np.abs(c @ R) < z * t + r * 1.9) & (np.abs(c @ U) < z * tv + r * 1.9)
        ids = np.nonzero(sel)[0]
        sh = self.S[ids]
        order = []
        for i, s in zip(ids, sh):
            tx = self.tex[s]
            n = self.b.shaders[s].lower()
            if tx is None and not n.startswith('sky/'):
                continue
            alpha = isinstance(tx, np.ndarray) and tx[..., 3].min() < 250
            soft = self.va[s] or alpha and ('decal' in n or 'trans' in n or 'sfx' in n or 'glass' in n)
            order.append((1.5 if self.va[s] else 2 if soft else 1 if alpha else 0, i, alpha, soft))
        order.sort(key=lambda o: o[0])
        for _, i, alpha, soft in order:
            t = self.T[i]
            P = self.P[t].astype(float)
            at = np.concatenate([self.UV[t], self.LM[t], self.VA[t][:, None]], 1).astype(float)
            if top:
                sx, sy = (P[:, 0] - x0) * k, (y1 - P[:, 1]) * k
                poly = [(sx[j], sy[j], zmax - P[j, 2], at[j], 1.0) for j in range(3)]
                if (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0]) <= 0:
                    continue
            else:
                q = P - e
                nrm = np.cross(P[1] - P[0], P[2] - P[0])
                if nrm @ q[0] <= 0:               # clockwise winding: front faces have cross.view > 0
                    continue
                cam = np.stack([q @ R, q @ U, q @ F], 1)
                pts = [(cam[j], at[j]) for j in range(3)]
                cl = []
                for j in range(3):
                    (a, ta), (c2, tc) = pts[j], pts[(j + 1) % 3]
                    if a[2] >= 4:
                        cl.append((a, ta))
                    if (a[2] >= 4) != (c2[2] >= 4):
                        g = (4 - a[2]) / (c2[2] - a[2])
                        cl.append((a + g * (c2 - a), ta + g * (tc - ta)))
                if len(cl) < 3:
                    continue
                poly = [(W / 2 + a[0] * f / a[2], H / 2 - a[1] * f / a[2], a[2], ta, a[2]) for a, ta in cl]
            for j in range(1, len(poly) - 1):
                self.tri(img, zb, poly[0], poly[j], poly[j + 1], self.S[i], self.L[i], alpha, soft, top, W, H)
        return np.clip(img, 0, 255).astype(np.uint8)

    def tri(self, img, zb, A, B, C, s, li, alpha, soft, top, W, H):
        x = (A[0], B[0], C[0])
        y = (A[1], B[1], C[1])
        l, r, t, d = max(0, int(min(x))), min(W - 1, int(max(x)) + 1), max(0, int(min(y))), min(H - 1, int(max(y)) + 1)
        if l > r or t > d:
            return
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-9:
            return
        X, Y = np.meshgrid(np.arange(l, r + 1) + .5, np.arange(t, d + 1) + .5)
        a = ((y[1] - y[2]) * (X - x[2]) + (x[2] - x[1]) * (Y - y[2])) / den
        b = ((y[2] - y[0]) * (X - x[2]) + (x[0] - x[2]) * (Y - y[2])) / den
        c = 1 - a - b
        m = (a >= -1e-4) & (b >= -1e-4) & (c >= -1e-4)
        if not m.any():
            return
        a, b, c = a[m], b[m], c[m]
        if top:
            z = a * A[2] + b * B[2] + c * C[2]
            wa, wb, wc = a, b, c
        else:
            iz = a / A[4] + b / B[4] + c / C[4]
            z = 1 / iz
            wa, wb, wc = a / A[4] * z, b / B[4] * z, c / C[4] * z
        Yi, Xi = Y[m].astype(int), X[m].astype(int)
        ok = z < zb[Yi, Xi] + (z * .002 + .5 if soft else 0)
        if not ok.any():
            return
        Yi, Xi, z, wa, wb, wc = Yi[ok], Xi[ok], z[ok], wa[ok], wb[ok], wc[ok]
        tx = self.tex[s]
        if tx is None:
            zb[Yi, Xi] = z                                         # sky: keep the background
            img[Yi, Xi] = (150, 160, 175)
            return
        if isinstance(tx, str):
            img[Yi, Xi] = (255, 0, 255)
            zb[Yi, Xi] = z
            return
        uv = wa[:, None] * A[3] + wb[:, None] * B[3] + wc[:, None] * C[3]
        h, w = tx.shape[:2]
        px = tx[np.floor(uv[:, 1] % 1 * h).astype(int) % h, np.floor(uv[:, 0] % 1 * w).astype(int) % w]
        rgb = px[:, :3]
        if self.lm is not None and 0 <= li < len(self.lm):
            q = self.lm[li][np.clip(uv[:, 3] * 512, 0, 511).astype(int), np.clip(uv[:, 2] * 512, 0, 511).astype(int)]
            rgb = rgb * q / 128.0
        elif self.lm is None:
            rgb = rgb * .8
        if not top:
            g = np.clip(z / 14000, 0, .7)[:, None]
            rgb = rgb * (1 - g) + np.array((150, 160, 175)) * g
        if soft:
            al = uv[:, 4:5] if self.va[s] else px[:, 3:] / 255
            img[Yi, Xi] = img[Yi, Xi] * (1 - al) + rgb * al
            return
        if alpha:
            k = px[:, 3] > 110
            Yi, Xi, z, rgb = Yi[k], Xi[k], z[k], rgb[k]
        img[Yi, Xi] = rgb
        zb[Yi, Xi] = z


SC = None


def init(a):
    global SC
    SC = Scene(*a)


def one(j):
    v, out, W, H, fov = j
    Image.fromarray(SC.render(v, W, H, fov)).save('%s_%s.jpg' % (out, v[0]), quality=88)
    return v[0]


def main():
    a = sys.argv[1:]
    if len(a) < 4:
        raise SystemExit(__doc__)
    o = lambda n, d: a[a.index(n) + 1] if n in a else d
    W, H = map(int, o('--size', '960x540').split('x'))
    views = json.load(open(a[3], encoding='utf-8'))
    jobs = min(int(o('--jobs', 6)), len(views))
    arg = (a[0], a[1], '--full' in a)
    work = [(v, a[2], W, H, float(o('--fov', 80))) for v in views]
    with mp.Pool(jobs, init, (arg,)) as p:
        for n in p.imap_unordered(one, work):
            print('ok', n)


if __name__ == '__main__':
    main()
