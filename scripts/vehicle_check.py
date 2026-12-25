#!/usr/bin/env python
"""vehicle_check.py map.bsp : can anybody walk through a vehicle?
For every placed vehicle model (misc_model, script_model, script_vehicle) prints
  solid   how much of the hull (5x3 points at knee and waist height) lies inside a brush that stops PLAYER and AI (playerclip + monsterclip)
  paths   AI path links that cross the hull (AI follow links: a crossed hull means soldiers walk through the vehicle)
  nodes   path nodes inside the hull
script_vehicle hulls come from script_vehicle_collmap (reported as 'collmap'); they move, so the script must call disconnectpaths() where they stop.
A link that crosses is accepted when a script_brushmodel with spawnflags 1 fills the hull (the script calls disconnectpaths() on it at level start).
Gate: solid >= 60 %, paths 0, nodes 0 for everything that does not move."""
import math, os, re, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsplib, path_audit
HULL = {'flakpanzer': (-123, 134, 69), 'tiger': (-120, 136, 80), 'panzeriv': (-115, 115, 62), 'truck': (-140, 118, 42), 'halftrack': (-115, 115, 44), 'halftrack_shield': None,
        'car': (-75, 75, 32), 'peugeot': (-75, 75, 32), 'kubel': (-70, 70, 30), 'jeep': (-65, 65, 30), 'horch': (-90, 90, 36), 'sherman': (-110, 110, 55), 'panzer': (-110, 110, 55)}
path = sys.argv[1]; b = bsplib.load(path); ents, nodes, links = path_audit.read(path)
d = open(path, 'rb').read(); ln, of = struct.unpack_from('<ii', d, 8)
STOP = {}
for i in range(ln//72):
    STOP.setdefault(d[of+i*72:of+i*72+64].split(b'\0')[0].decode().replace('textures/', ''), 0)
    STOP[d[of+i*72:of+i*72+64].split(b'\0')[0].decode().replace('textures/', '')] |= struct.unpack_from('<I', d, of+i*72+68)[0]
m = b.models[0]; B = []
for i in range(m['firstBrush'], m['firstBrush']+m['numBrushes']):
    f = b.faces(i); c = 0
    for q in f:
        c |= STOP.get(q[4].replace('textures/', ''), 0)
    if c & 1 or (c & 0x10000 and c & 0x20000):
        B.append(np.array([q[:4] for q in f]))
P = np.array([list(map(float, n['origin'].split())) for n in nodes]) if nodes else np.zeros((0, 3))
E = [dict(re.findall(r'"([^"]+)" "([^"]*)"', t)) for t in re.findall(r'\{([^{}]*)\}', b.entity_text)]
DYN = []                                                              # script_brushmodel with spawnflags 1: the script cuts the paths with disconnectpaths()
for e in E:
    if e.get('classname') == 'script_brushmodel' and int(e.get('spawnflags', 0)) & 1 and e.get('model', '')[:1] == '*' and 'origin' not in e:
        q = b.models[int(e['model'][1:])]; DYN += [np.array([t[:4] for t in b.faces(i)]) for i in range(q['firstBrush'], q['firstBrush']+q['numBrushes'])]
B += DYN
# lump 24 is not always in entity order: map every graph index to its entity by link length, or links are drawn between the wrong points
if nodes:
    _id = path_audit.identify([tuple(p) for p in P], path_audit.weights(path)); P = np.array([P[v] if v >= 0 else (9e6, 9e6, 9e6) for v in _id])
cm = {e['targetname'] for e in E if e.get('classname') == 'script_vehicle_collmap'}; bad = 0
for e in E:
    mod = e.get('model', '').lower(); k = next((q for q in sorted(HULL, key=len, reverse=True) if q in mod), None)
    if 'vehicle_' not in mod or not k or not HULL[k] or 'origin' not in e or e.get('classname') == 'script_vehicle_collmap':
        continue
    o = np.array(list(map(float, e['origin'].split()))); ang = e.get('angles'); y = math.radians(float(ang.split()[1]) if ang else float(e.get('angle', 0)))
    x0, x1, w = HULL[k]; s = float(e.get('modelscale', 1)); x0, x1, w = x0*s, x1*s, w*s; ax, ay = np.array([math.cos(y), math.sin(y)]), np.array([-math.sin(y), math.cos(y)])
    loc = lambda p: ((p[0]-o[0])*ax[0]+(p[1]-o[1])*ax[1], (p[0]-o[0])*ay[0]+(p[1]-o[1])*ay[1])
    T = [o+np.array([*(ax*u+ay*v), z]) for u in np.linspace(x0*.85, x1*.85, 5) for v in (-w*.6, 0, w*.6) for z in (20, 40)]
    hit = sum(any((F[:, :3]@p <= F[:, 3]+.1).all() for F in B) for p in T)/len(T)
    ic = [i for i, p in enumerate(P) if x0 < loc(p)[0] < x1 and abs(loc(p)[1]) < w and abs(p[2]-o[2]) < 80]; gec = 0
    for i, l in enumerate(links):
        if i >= len(P) or np.hypot(*(P[i, :2]-o[:2])) > 700 or abs(P[i, 2]-o[2]) > 120:
            continue
        for j in l:
            j = j[0] if isinstance(j, tuple) else j
            q = P[i]+np.outer(np.linspace(0, 1, 25), P[j]-P[i]); r = np.array([loc(t) for t in q])
            gec += bool(((r[:, 0] > x0+8) & (r[:, 0] < x1-8) & (abs(r[:, 1]) < w-8)).any())
    dyn = any((F[:, :3]@(o+[0, 0, 30]) <= F[:, 3]).all() for F in DYN); mv = e['classname'] == 'script_vehicle'; f = (e['model'] not in cm) if mv else (hit < .6 or (gec and not dyn) or len(ic)); bad += bool(f)
    print('%s %-34s %-14s at %5d %5d %4d  solid %s  paths %d  nodes %d%s' % ('BAD' if f else 'ok ', e['model'][7:], e['classname'], *o, ('collmap' if e['model'] in cm else 'NONE   ') if mv else '%3d %%  ' % (hit*100), gec, len(ic), '  cut at run time' if dyn else ''))
print('vehicles that can be walked through: %d' % bad)
