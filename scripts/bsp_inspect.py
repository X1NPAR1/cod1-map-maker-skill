#!/usr/bin/env python3
"""Measure a CoD1 .bsp (IBSP v59): the numbers behind a stock map's look.

  python bsp_inspect.py <map.bsp>                 full report
  python bsp_inspect.py <map.bsp> --box x0 y0 x1 y1   only this area
  python bsp_inspect.py <map.bsp> --ents classname[:key]  list entities
  python bsp_inspect.py <map.bsp> --plan out.svg      top view (walls + nodes)

Reads: entity text, shader use by area (from the drawn triangles), props per
1000^2, path node spacing, light statistics, lightmap/PVS sizes, bounds.
"""
import collections, math, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsplib


def entities(b):
    out = []
    for blok in re.findall(r'\{([^{}]*)\}', b.entity_text):
        out.append(dict(re.findall(r'"([^"]+)" "([^"]*)"', blok)))
    return out


def org(e):
    try:
        return tuple(float(v) for v in e['origin'].split())
    except (KeyError, ValueError):
        return None


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(len(v) * p))] if v else 0


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); return
    b = bsplib.load(a[0])
    E = entities(b)
    box = None
    if '--box' in a:
        i = a.index('--box'); box = [float(v) for v in a[i + 1:i + 5]]
    inb = lambda p: box is None or (box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3])
    if '--ents' in a:
        q = a[a.index('--ents') + 1].split(':')
        for e in E:
            if e.get('classname') == q[0] and (len(q) < 2 or q[1] in e) and (org(e) is None or inb(org(e))):
                print({k: v for k, v in e.items() if k != 'classname'})
        return
    nodes = [(org(e), e['classname']) for e in E if e.get('classname', '').startswith('node_')
             and 'negotiation' not in e['classname'] and org(e) and inb(org(e))]
    if '--plan' in a:
        plan(b, nodes, box, a[a.index('--plan') + 1]); return
    print('== %s  brushes %d  soups %d  verts %d  entities %d' %
          (b.name, b.num_brushes, len(b.soups), b.num_verts, len(E)))
    print('worldspawn', E[0])
    print('lightmap %d bytes (%d pages), PVS %d bytes' %
          (b._lu[1][1], b._lu[1][1] // 49152, b._lu[28][1]))
    c = collections.Counter(e.get('classname') for e in E if org(e) is None or inb(org(e)))
    print('classes', dict(c.most_common(30)))
    ar = collections.Counter()
    for s in b.soups:
        for t in b.triangles(s):
            m = [sum(p[k] for p in t) / 3 for k in range(3)]
            if not inb(m):
                continue
            u = [t[1][k] - t[0][k] for k in range(3)]; v = [t[2][k] - t[0][k] for k in range(3)]
            n = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
            ar[b.shaders[s['shader']]] += .5 * math.sqrt(sum(x*x for x in n))
    tot = sum(ar.values()) or 1
    print('shaders by drawn area:')
    for k, v in ar.most_common(28):
        print('   %5.1f%%  %s' % (100 * v / tot, k))
    pr = collections.Counter(e['model'] for e in E if e.get('classname') in ('misc_model', 'script_model')
                             and 'model' in e and org(e) and inb(org(e)))
    print('props', dict(pr.most_common(24)))
    if nodes:
        P = [n[0] for n in nodes]
        x0, x1 = min(p[0] for p in P), max(p[0] for p in P)
        y0, y1 = min(p[1] for p in P), max(p[1] for p in P)
        d = []
        for i, p in enumerate(P):
            d.append(min(math.dist(p, q) for j, q in enumerate(P) if j != i) if len(P) > 1 else 0)
        cov = sum(1 for n in nodes if 'cover' in n[1] or 'conceal' in n[1])
        cells = {(int(p[0] // 512), int(p[1] // 512)) for p in P}
        print('nodes %d, cover %d%%, nearest neighbour p10/50/90 = %d/%d/%d' %
              (len(P), 100 * cov / len(P), pct(d, .1), pct(d, .5), pct(d, .9)))
        print('playable (node) box %d,%d .. %d,%d; occupied 512-cells %d (%.0f%% of the box)' %
              (x0, y0, x1, y1, len(cells), 100 * len(cells) * 512 * 512 / max(1, (x1-x0+512)*(y1-y0+512))))
        print('props per 1000^2 of playable cells: %.1f' %
              (sum(1 for e in E if e.get('classname') == 'misc_model' and org(e) and
                   (int(org(e)[0] // 512), int(org(e)[1] // 512)) in cells) / (len(cells) * .262144)))
    L = [e for e in E if e.get('classname') == 'light' and org(e) and inb(org(e))]
    if L:
        li = [float(e.get('light', 300)) for e in L]
        print('lights %d, intensity p10/50/90 = %d/%d/%d, colors %s' %
              (len(L), pct(li, .1), pct(li, .5), pct(li, .9),
               collections.Counter(e.get('_color') for e in L).most_common(3)))
    m = b.models[0]
    print('world box', [int(v) for v in m['mins'] + m['maxs']])


def plan(b, nodes, box, out):
    seg = []
    w = b.models[0]
    for i in range(w['firstBrush'], w['firstBrush'] + w['numBrushes']):
        f = b.faces(i)
        x0, x1, y0, y1, z0, z1 = -f[0][3], f[1][3], -f[2][3], f[3][3], -f[4][3], f[5][3]
        sh = f[0][4]
        if 'sky' in sh or 'hint' in sh or 'portal' in sh or z1 - z0 < 60 or x1 - x0 > 3000 or y1 - y0 > 3000:
            continue
        if box and (x1 < box[0] or x0 > box[2] or y1 < box[1] or y0 > box[3]):
            continue
        seg.append((x0, y0, x1, y1, 'common/' in sh))
    B = box or [min(s[0] for s in seg), min(s[1] for s in seg), max(s[2] for s in seg), max(s[3] for s in seg)]
    k = 1600 / max(B[2] - B[0], B[3] - B[1])
    f = open(out, 'w')
    f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d"><rect width="100%%" height="100%%" fill="#fff"/>\n'
            % ((B[2]-B[0])*k, (B[3]-B[1])*k))
    for s in seg:
        f.write('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" fill-opacity=".45"/>\n' %
                ((s[0]-B[0])*k, (B[3]-s[3])*k, max(1, (s[2]-s[0])*k), max(1, (s[3]-s[1])*k), '#f90' if s[4] else '#234'))
    for p, c in nodes:
        f.write('<circle cx="%.1f" cy="%.1f" r="2.2" fill="%s"/>\n' %
                ((p[0]-B[0])*k, (B[3]-p[1])*k, '#d00' if 'cover' in c else '#0a0'))
    f.write('</svg>\n'); f.close()
    print('wrote', out)


if __name__ == '__main__':
    main()
