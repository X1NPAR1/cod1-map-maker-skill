#!/usr/bin/env python3
"""spawn_study.py <map.bsp> [more.bsp ...] [--team axis] [--json out.json] : how a level spawns its AI.
For every trigger -> spawner pair: distance player(trigger)-spawner, is the spawner in view from the trigger, how far the AI runs to its first
node, is that node in view, what kind of node it is, how often the spawner refills, group size per trigger. One process per map."""
import sys, struct, json, collections, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cover_study as cs
from concurrent.futures import ProcessPoolExecutor
UP = np.array([0, 0, 1.])


def study(a):
    f, team = a
    try: import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    except Exception: pass
    M = cs.Map(f); d = open(f, 'rb').read(); n, o = struct.unpack_from('<ii', d, 8 + 27 * 8)
    mod = [struct.unpack_from('<6f', d, o + i) for i in range(0, n, 48)]
    P = lambda e: np.array([float(v) for v in e.get('origin', '0 0 0').split()])
    T = collections.defaultdict(list)
    for e in M.ents:
        if 'targetname' in e: T[e['targetname']].append(e)

    def see(eyes, p):
        for q in eyes:
            v = p - q; L = np.linalg.norm(v)
            if L < 1: return True
            M.near((p + q) / 2, L / 2 + 8)
            if M.rays(q[None], v / L, L)[0] >= L - 1: return True
        return False
    R, G = [], []
    for t in M.ents:
        if not t.get('classname', '').startswith('trigger') or t.get('model', '')[:1] != '*' or 'target' not in t: continue
        b = np.array(mod[int(t['model'][1:])]).reshape(2, 3) + P(t); c = b.mean(0)
        S = [s for s in T[t['target']] if s.get('classname', '').startswith('actor_' + team)]
        if not S: continue
        G.append(len(S)); eyes = []
        for x, y in ((.5, .5), (.1, .5), (.9, .5), (.5, .1), (.5, .9)):
            q = np.array([b[0][0] + (b[1][0] - b[0][0]) * x, b[0][1] + (b[1][1] - b[0][1]) * y, min(c[2] + 40, b[1][2])])
            M.near(q, 20); g = M.rays(q[None], -UP, 400)[0]; eyes.append(q - UP * (g - 60) if g < 400 else q)
        for s in S:
            p = P(s); N = [q for q in T.get(s.get('target'), []) if q.get('classname', '').startswith('node_')]
            r = dict(kind=t.get('targetname', 'plain')[:16], d=float(math.dist(p[:2], c[:2])), dz=float(p[2] - c[2]), vis=see(eyes, p + UP * 45), n=int(s.get('count', 1)), goal=None)
            if N:
                g = P(N[0]); r.update(goal=float(np.linalg.norm(g - p)), gd=float(math.dist(g[:2], c[:2])), gvis=see(eyes, g + UP * 45), node=N[0]['classname'], rad=N[0].get('radius'))
            R.append(r)
    return os.path.basename(f), R, G


def q(v): v = sorted(v); return '%d / %d / %d' % tuple(v[int(len(v) * k)] for k in (.1, .5, .9)) if v else '-'


def line(name, R, G):
    if not R: return
    g = [r for r in R if r['goal'] is not None]
    print('%-18s pairs %3d group %s | player-spawner %s | hidden at trigger %d%% | run to node %s | node-player %s | node in view %d%% | cover nodes %d%% | closer than 500 & visible %d'
          % (name, len(R), q(G), q([r['d'] for r in R]), 100 * sum(not r['vis'] for r in R) / len(R), q([r['goal'] for r in g]), q([r['gd'] for r in g]),
             100 * sum(r['gvis'] for r in g) / max(1, len(g)), 100 * sum('cover' in r['node'] for r in g) / max(1, len(g)), sum(r['vis'] and r['d'] < 500 for r in R)))


if __name__ == '__main__':
    a = sys.argv[1:]; team = a[a.index('--team') + 1] if '--team' in a else 'axis'
    F = [x for x in a if x.lower().endswith('.bsp')]; A, B = [], []
    print('values are p10 / median / p90 in units')
    with ProcessPoolExecutor(min(8, max(1, len(F)))) as ex:
        for n, R, G in ex.map(study, [(f, team) for f in F]): line(n, R, G); A += R; B += G
    line('ALL', A, B)
    for k, c in collections.Counter(r['kind'] for r in A).most_common(6): line('  ' + k, [r for r in A if r['kind'] == k], [0])
    v = [r['d'] for r in A if r['vis']]; print('visible spawns: distance', q(v), ' count per spawner', collections.Counter(r['n'] for r in A).most_common(6))
    if '--json' in a: json.dump(A, open(a[a.index('--json') + 1], 'w'))
