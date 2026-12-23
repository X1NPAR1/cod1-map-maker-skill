"""room_check.py (example from the camp map; expects evler.py/gen.py with ic, merkez, cift, bolme per house) : kapi onu (ic+dis), ic kapi, soba yeri ve kapilar arasi gecis denetimi. --dis: dunyadaki esyalar da"""
import sys, math, collections
import os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.getcwd()]
from xmodel_bounds import bounds
from evler import *
MAIN = 'F:/Activision/Call of Duty/Main'; _b = {}
def olc(ad):
    if ad not in _b: _b[ad] = bounds(MAIN, ad)
    return _b[ad]
def kut(ad, x, y, z, w):
    b = olc(ad)
    if not b: return None
    r = math.radians(w); c, s = math.cos(r), math.sin(r); P = [(x + u * c - v * s, y + u * s + v * c) for u in (b[0], b[3]) for v in (b[1], b[4])]
    return (min(p[0] for p in P), min(p[1] for p in P), z + b[2], max(p[0] for p in P), max(p[1] for p in P), z + b[5])
kes = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
U = {'g': (0, -1), 'k': (0, 1), 'd': (1, 0), 'b': (-1, 0)}
def dik_(x, y, u, a, b, en):                                                 # kapidan u yonunde a..b, yan en
    X, Y = sorted((x + u[0] * a, x + u[0] * b)), sorted((y + u[1] * a, y + u[1] * b))
    if u[0]: Y = [y - en, y + en]
    else: X = [x - en, x + en]
    return X[0], Y[0], X[1], Y[1]
def ic_denet(y):
    if not hasattr(y, 'ic'): return []
    n = []; ix0, iy0, ix1, iy1 = y.ic; E = []
    for ad, a, b, z, w, k in y.m:
        q = kut(ad, a, b, z, w)
        if q is None: print('OLCUSUZ', ad); continue
        if q[2] < 60 and q[5] > 10: E.append((q[0], q[1], q[3], q[4], ad))
    for br in y.b:
        q = M.bounds(br.verts())
        if q[2] < 60 and q[5] > 10 and q[0] > ix0 - 1 and q[3] < ix1 + 1 and q[1] > iy0 - 1 and q[4] < iy1 + 1: E.append((q[0], q[1], q[3], q[4], 'firca'))
    B = []
    for yz, x, yy, ad in y.merkez:
        u = U[yz]; c = ad in y.cift; en = y.en.get(ad, 60) / 2.; B.append((ad, dik_(x - u[0] * 17, yy - u[1] * 17, (-u[0], -u[1]), 1, 112 if c else 80, en + 6 if c else en + 4)))
    for bx, ky, en in getattr(y, "bolme", []):
        for s in (-1, 1): B.append(('bolme%d%+d' % (bx, s), dik_(bx, ky, (s, 0), 5, 70, en / 2. + 4)))
    for ad, r in B:
        for e in E:
            if e[4] == 'firca' and max(e[2] - e[0], e[3] - e[1]) < 6: continue           # kapi kasasi
            if kes(r, e) and not (e[4] == 'firca' and max(e[2] - e[0], e[3] - e[1]) > 60 and min(e[2] - e[0], e[3] - e[1]) < 17 and ad.startswith('bolme')): n.append('%s ONU %s: %s (%d %d %d %d)' % (y.ad, ad, e[4], *e[:4]))
    for ad, a, b, z, w, k in y.m:
        if ad == 'stove':
            q = kut(ad, a, b, z, w); d = min(q[0] - ix0, q[1] - iy0, ix1 - q[3], iy1 - q[4], *[min(abs(q[0] - v - 4), abs(v - 4 - q[3])) for v, _, _ in getattr(y, "bolme", [])] or [999])
            if d > 14 or d < 0: n.append('%s SOBA duvardan %d (%d %d %d %d)' % (y.ad, d, q[0], q[1], q[3], q[4]))
    A, H = 6, set()                                                          # yurunen alan: 17 yaricapli govde
    for i in range(int(ix0 // A), int(ix1 // A) + 1):
        for j in range(int(iy0 // A), int(iy1 // A) + 1):
            p = (i * A, j * A); r = (p[0] - 17, p[1] - 17, p[0] + 17, p[1] + 17)
            if r[0] < ix0 or r[1] < iy0 or r[2] > ix1 or r[3] > iy1 or any(kes(r, e) for e in E): continue
            if any(abs(p[0] - b[0]) < 21 and abs(p[1] - b[1]) > b[2] / 2. - 17 for b in getattr(y, "bolme", [])): continue
            H.add((i, j))
    def bul(p): l = [h for h in H if abs(h[0] * A - p[0]) < 22 and abs(h[1] * A - p[1]) < 22]; return min(l, key=lambda h: math.dist((h[0] * A, h[1] * A), p)) if l else None
    N = [(ad, bul((x - U[yz][0] * 40, yy - U[yz][1] * 40))) for yz, x, yy, ad in y.merkez] + [('oda%d' % (b[0] + s * 40), bul((b[0] + s * 40, b[1]))) for b in getattr(y, "bolme", []) for s in (-1, 1)]
    if N and N[0][1]:
        g, s = {N[0][1]}, [N[0][1]]
        while s:
            a = s.pop()
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c = (a[0] + d[0], a[1] + d[1])
                if c in H and c not in g: g.add(c); s.append(c)
        for ad, h in N:
            if h not in g: n.append('%s GECILMEZ %s -> %s' % (y.ad, N[0][0], ad))
        if len(g) < .9 * len(H): n.append('%s kapali kose %d%%' % (y.ad, 100 - 100 * len(g) / len(H)))
    else: n.append(y.ad + ' ANA KAPI TIKALI')
    return n
if __name__ == '__main__':
    T = []
    for a, f in EVLER.items(): T += ic_denet(f())
    if '--dis' in sys.argv:
        sys.argv = ['gen.py']; import gen, ek; sys.modules['__main__'].__dict__.update({k: v for k, v in gen.__dict__.items() if not k.startswith('__') and k not in globals()}); ek_ = ek.ekle; ek.ekle = lambda g: ek_(gen); gen.kur()
        D = []
        for e in gen.varlik:
            if e.cls() == 'misc_model':
                o = [float(v) for v in e.keys['origin'].split()]; q = kut(e.keys['model'][7:], *o, float(e.keys.get('angles', '0 0 0').split()[1]))
                if q and 'searchlight' not in e.keys['model']: D.append((e.keys['model'][7:], q))
        for b in gen.dunya:
            if getattr(b, 'kind', '') != 'brush': continue
            v = b.verts()
            if v: D.append((b.faces[0][1], M.bounds(v)))
        for a, (yaw, (cx, cy)) in gen.YAPI.items():
            X = M.Xf(yaw, (0, 0, 0), (cx, cy, 0)); y = gen.EV[a]; zz = gen.PADZ[a] + 12
            for yz, x, yy, ad in y.merkez:
                u = U[yz]; c = ad in y.cift; en = y.en.get(ad, 60) / 2.; r = dik_(x, yy, u, 26, 130 if c else 90, en * 2 + 6 if c else en + 6)
                P = [X.pt((r[i], r[j], 0)) for i in (0, 2) for j in (1, 3)]; r = (min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P))
                for n_, q in D:
                    if kes(r, (q[0], q[1], q[3], q[4])) and q[5] > zz + 6 and q[2] < zz + 60: T.append('DIS %s: %s (%d %d %d - %d %d %d)' % (ad, n_, *q))
    print('\n'.join(T) or 'temiz'); print('toplam', len(T))
