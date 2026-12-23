#!/usr/bin/env python3
"""Audit the baked AI path network of a CoD1 .bsp (lump 31).

    python path_audit.py map.bsp [--list 20] [--from X Y Z]

Lump 31: int32 version(7), u16 nodeCount, then per node: u16 linkCount, linkCount x (u16 target, f32 distance).
Node-to-node visibility data follows and is ignored. Nodes are numbered in the order of their entities. Reports: nodes without links, nodes that cannot be reached
from the player start, nodes that cannot get back, one-way links, nodes whose 32 u boxes overlap.
Exit code 1 when there are no paths, unlinked nodes or unreachable nodes. Doors that open by script split the
network at bake time: check such an island by hand and pass --islands N to accept N of them.
"""
import collections
import math
import re
import struct
import sys


def read(path):
    d = open(path, 'rb').read()
    if d[:4] != b'IBSP':
        raise SystemExit('not an IBSP file')

    def lump(i):
        ln, off = struct.unpack_from('<ii', d, 8 + i * 8)
        return d[off:off + ln]
    ents = [dict(re.findall(r'"([^"]*)" "([^"]*)"', b))
            for b in re.findall(r'\{([^}]*)\}', lump(29).split(b'\0')[0].decode('latin-1'))]
    nodes = [e for e in ents if e.get('classname', '').startswith('node_')]
    p = lump(31)
    if len(p) < 6:
        return ents, nodes, None
    n = struct.unpack_from('<H', p, 4)[0]
    o, links = 6, []
    for _ in range(n):
        c = struct.unpack_from('<H', p, o)[0]
        links.append([struct.unpack_from('<Hf', p, o + 2 + 6 * k)[0] for k in range(c)])
        o += 2 + 6 * c
    if any(b >= n for l in links for b in l):        # node visibility data follows the links; it is not read
        raise SystemExit('path lump: link target out of range, format differs')
    return ents, nodes, links


def weights(f):
    d=open(f,'rb').read(); ln,off=struct.unpack_from('<ii',d,8+31*8); b=d[off:off+ln]; n=struct.unpack_from('<H',b,4)[0]; o=6; L=[]
    for _ in range(n):
        c=struct.unpack_from('<H',b,o)[0]; L.append([struct.unpack_from('<Hf',b,o+2+6*k) for k in range(c)]); o+=2+6*c
    return L
def identify(O, L, tol=4.):
    """The engine sorts the nodes by type (unstable sort), so path lump index != entity index. Each link stores its length: every lump
    index is identified by the lengths to its known neighbours. Returns [entity index or -1]."""
    N=len(O); B=[dict() for _ in L]
    for i,l in enumerate(L):
        for j,w in l: B[i][j]=w; B[j].setdefault(i,w)
    iyi=lambda i: sum(abs(math.dist(O[i],O[j])-w)<tol for j,w in B[i].items())
    q=[-1]*N; bil={i for i in range(N) if B[i] and iyi(i)>=max(2,.5*len(B[i]))}
    while 1:                                             # drop inconsistent seeds
        k={i for i in bil if sum(abs(math.dist(O[i],O[j])-w)<tol for j,w in B[i].items() if j in bil)>=max(1,.8*sum(j in bil for j in B[i]))}
        if k==bil: break
        bil=k
    for i in bil: q[i]=i
    bos=set(range(N))-bil; deg=True; son=False
    while deg or not son:
        if not deg: son=True
        deg=False
        for i in sorted((i for i in range(N) if q[i]<0),key=lambda i:-sum(q[j]>=0 for j in B[i])):
            k=[(O[q[j]],w) for j,w in B[i].items() if q[j]>=0]
            if len(k)<(3 if sum(v<0 for v in q)>.02*N and not son else 1): continue
            s=sorted((sum(min(abs(math.dist(O[e],P)-w),50) for P,w in k)/len(k),e) for e in bos)[:2]
            if s and s[0][0]<tol and (len(s)<2 or s[1][0]>s[0][0]+1): q[i]=s[0][1]; bos.discard(s[0][1]); deg=True
    return q


def org(e):
    return tuple(float(v) for v in e.get('origin', '0 0 0').split())


def flood(start, links):
    seen, q = {start}, collections.deque([start])
    while q:
        for b in links[q.popleft()]:
            if b not in seen:
                seen.add(b)
                q.append(b)
    return seen


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('-'):
        raise SystemExit(__doc__)
    show = int(a[a.index('--list') + 1]) if '--list' in a else 15
    accept = int(a[a.index('--islands') + 1]) if '--islands' in a else 0
    ents, nodes, links = read(a[0])
    if not links:
        print('NO PATHS: bake the map with g_connectpaths 2 (%d node entities)' % len(nodes))
        return 1
    print('nodes %d (entities %d)  links %d' % (len(links), len(nodes), sum(map(len, links))))
    if len(links) != len(nodes):
        print('the entity text and the path lump differ: bake again')
        return 1
    pos = [org(e) for e in nodes]
    q = identify(pos, weights(a[0]))
    rest = [i for i in range(len(nodes)) if i not in set(q)]
    print('nodes identified by link length: %d of %d (the others are marked ?)' % (len(nodes) - len(rest), len(nodes)))
    nodes = [nodes[v] if v >= 0 else dict(nodes[rest.pop()], targetname='? place not certain') for v in q]
    pos = [org(e) for e in nodes]
    if '--from' in a:
        k = a.index('--from')
        s = tuple(map(float, a[k + 1:k + 4]))
    else:
        s = next((org(e) for e in ents if e.get('classname') == 'info_player_start'), pos[0])

    def name(i):
        return '%-26s %6.0f %6.0f %5.0f  %s' % (
            (nodes[i]['classname'],) + pos[i] + (nodes[i].get('targetname', ''),))
    back = [[] for _ in links]
    for i, l in enumerate(links):
        for b in l:
            back[b].append(i)
    linked = [i for i in range(len(links)) if links[i]]
    lone = [i for i in range(len(links)) if not links[i] and not back[i]]
    start = min(linked, key=lambda i: math.dist(pos[i], s))
    fwd, bwd = flood(start, links), flood(start, back)
    if len(fwd) < len(links) / 4:                      # start point outside of the network (vehicle intro)
        start = max(linked, key=lambda i: len(links[i]))
        fwd, bwd = flood(start, links), flood(start, back)
    unreach = [i for i in range(len(links)) if i not in fwd and i not in lone]
    noback = [i for i in fwd if i not in bwd]
    oneway = sum(1 for i, l in enumerate(links) for b in l if i not in set(links[b]))
    grid = collections.defaultdict(list)
    for i, q in enumerate(pos):
        grid[int(q[0] // 32), int(q[1] // 32)].append(i)
    over = collections.Counter()
    for (gx, gy), l in grid.items():
        for i in l:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for j in grid.get((gx + dx, gy + dy), ()):
                        if j != i and abs(pos[i][0] - pos[j][0]) < 32 and abs(pos[i][1] - pos[j][1]) < 32 \
                                and abs(pos[i][2] - pos[j][2]) < 72:
                            over[i] += 1
    print('start node: %s' % name(start))
    # islands among the unreachable nodes
    left, isl = set(unreach), []
    while left:
        i = left.pop()
        g = (flood(i, [links[k] + back[k] for k in range(len(links))]) & (left | {i}))
        left -= g
        isl.append(sorted(g))
    for title, l in (('unlinked', lone), ('unreachable', unreach), ('can not get back', noback)):
        print('%-18s %4d' % (title, len(l)))
        for i in l[:show]:
            print('    ' + name(i))
    print('islands            %4d  sizes %s' % (len(isl), sorted(map(len, isl), reverse=True)[:12]))
    print('one-way links      %4d' % oneway)
    print('overlapping nodes  %4d  (more than two partners: %d)' % (len(over), sum(1 for v in over.values() if v > 2)))
    return 1 if lone or len(isl) > accept else 0


if __name__ == '__main__':
    sys.exit(main())
