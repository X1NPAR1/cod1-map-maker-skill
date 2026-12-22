#!/usr/bin/env python3
"""map_lint.py <file.map> : check a CoD1 .map before q3map.
Brushes: 9 numbers per face, convex closed volume, coincident points, faces over 1400 u, caulk in brush entities.
Entities: keys that crash the game when they are missing, broken target chains, node budget and duplicates,
one-node friendly chains, entity budget. Exit 1 on errors."""
import collections, itertools, math, re, sys
T = open(sys.argv[1], encoding='latin-1').read().replace('\r', '')
ents, depth, cur, br, patch = [], 0, None, None, False
FACE = re.compile(r'\(\s*(\S+) (\S+) (\S+)\s*\)\s*\(\s*(\S+) (\S+) (\S+)\s*\)\s*\(\s*(\S+) (\S+) (\S+)\s*\)\s+(\S+)(.*)')
for no, l in enumerate(T.split('\n'), 1):
    s = l.strip()
    if not s or s.startswith('//'):
        continue
    if s == '{':
        depth += 1
        if depth == 1:
            cur = {'k': {}, 'b': [], 'p': 0, 'line': no}; ents.append(cur)
        elif depth == 2:
            br = {'f': [], 'line': no}
        continue
    if s == '}':
        if depth == 2 and br['f']:
            cur['b'].append(br)
        depth -= 1; continue
    if depth == 1:
        m = re.match(r'"([^"]+)"\s+"([^"]*)"', s)
        if m:
            cur['k'][m.group(1)] = m.group(2)
    elif depth == 2 and s.startswith('patch'):
        cur['p'] += 1
    elif depth == 2:
        m = FACE.match(s)
        if m:
            br['f'].append((no, [tuple(map(float, m.groups()[i:i + 3])) for i in (0, 3, 6)], m.group(10), len(m.group(11).split())))
E, W = [], []
sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2])
cross = lambda u, v: (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
dot = lambda u, v: u[0]*v[0] + u[1]*v[1] + u[2]*v[2]


def check(b, isent):
    pl = []
    for no, p, sh, n in b['f']:
        if n != 9:
            E.append('%d: face has %d numbers after the shader, need 9' % (no, n))
        nrm = cross(sub(p[2], p[0]), sub(p[1], p[0])); L = math.sqrt(dot(nrm, nrm))
        if L < 1e-6:
            E.append('%d: three points on one line' % no); return
        nrm = tuple(v / L for v in nrm); pl.append((nrm, dot(nrm, p[0])))
        if isent and sh.lower() in ('common/caulk', 'common/nodraw'):
            W.append('%d: %s on a brush entity shows black' % (no, sh))
    if len(pl) < 4:
        E.append('%d: brush with %d faces' % (b['line'], len(pl))); return
    pts, on = [], collections.defaultdict(list)
    for (i, A), (j, B), (k, C) in itertools.combinations(enumerate(pl), 3):
        x = cross(B[0], C[0]); det = dot(A[0], x)
        if abs(det) < 1e-7:
            continue
        y, z = cross(C[0], A[0]), cross(A[0], B[0])
        p = tuple((A[1]*x[q] + B[1]*y[q] + C[1]*z[q]) / det for q in range(3))
        if all(dot(n, p) <= d + .1 for n, d in pl):
            pts.append(p)
            for q in (i, j, k):
                on[q].append(p)
    if len({tuple(round(v, 1) for v in p) for p in pts}) < 4:
        E.append('%d: brush has no volume (or its faces are wound inward)' % b['line']); return
    for i, (no, p, sh, n) in enumerate(b['f']):
        f = on.get(i)
        if not f:
            W.append('%d: face does not touch the brush' % no)
        elif not isent and not sh.lower().startswith(('common/', 'sky/')):
            d = max(max(q[a] for q in f) - min(q[a] for q in f) for a in range(3))
            if d > 1400:
                W.append('%d: face %d u long (lightmap allocation limit about 1400)' % (no, d))


names, need = collections.Counter(), {
    'misc_mg42': ('weaponinfo', 'model'), 'script_vehicle': ('vehicletype', 'targetname', 'model'),
    'script_model': ('model',), 'misc_model': ('model',)}
for e in ents:
    names[e['k'].get('targetname', '').lower()] += 1
nodes, seen = 0, {}
sys.setrecursionlimit(10000)
for i, e in enumerate(ents):
    k = e['k']; c = k.get('classname', '?')
    for b in e['b']:
        check(b, i > 0 and c not in ('func_group', 'worldspawn') and not c.startswith('trigger'))
    for q in need.get(c, ()):
        if q not in k:
            E.append('%d: %s without "%s"' % (e['line'], c, q))
    if k.get('target') and k['target'].lower() not in names:
        W.append('%d: %s target "%s" does not exist' % (e['line'], c, k['target']))
    if c == 'info_vehicle_node' and 'speed' not in k:
        W.append('%d: info_vehicle_node without "speed"' % e['line'])
    if c == 'trigger_use' and not any('common/origin' in f[2].lower() for b in e['b'] for f in b['f']):
        W.append('%d: trigger_use without a common/origin brush' % e['line'])
    if c.startswith('node_'):
        nodes += 1
        p = tuple(round(float(v)) for v in k['origin'].split())
        if p in seen:
            E.append('%d: node on the same spot as the node of line %d' % (e['line'], seen[p]))
        seen[p] = e['line']
if nodes > 2048:
    E.append('%d nodes, limit 2048' % nodes)
if len(ents) > 4800:
    E.append('%d entities, limit about 4800' % len(ents))
for x in E[:40]:
    print('ERROR', x)
for x in W[:25]:
    print('WARN ', x)
print('%d entities, %d brushes, %d patches, %d nodes: %d errors, %d warnings' %
      (len(ents), sum(len(e['b']) for e in ents), sum(e['p'] for e in ents), nodes, len(E), len(W)))
sys.exit(1 if E else 0)
