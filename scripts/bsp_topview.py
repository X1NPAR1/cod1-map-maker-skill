#!/usr/bin/env python3
"""bsp_topview.py <map.bsp> <out.jpg> [x0 y0 x1 y1] : shaded bird's-eye picture of a map (needs Pillow).
Brown road/dirt, green grass, grey rubble/concrete, red roofs. Yellow dots nodes, red rings MG42s, magenta squares flak
panzers, blue vehicle nodes, cyan player start. Without a box the area around all nodes is drawn."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bsplib,bsp_inspect as I
from PIL import Image,ImageDraw
b=bsplib.load(sys.argv[1])
if len(sys.argv)>6: x0,y0,x1,y1=map(float,sys.argv[3:7])
else:
    N=[I.org(e) for e in I.entities(b) if e.get('classname','').startswith('node_') and I.org(e)]
    x0,x1,y0,y1=min(p[0] for p in N)-600,max(p[0] for p in N)+600,min(p[1] for p in N)-600,max(p[1] for p in N)+600
k=1700/max(x1-x0,y1-y0)
im=Image.new('RGB',(int((x1-x0)*k),int((y1-y0)*k)),'white'); d=ImageDraw.Draw(im)
P=lambda p:((p[0]-x0)*k,(y1-p[1])*k)
T=[]
for s in b.soups:
    n=b.shaders[s['shader']]
    if 'sky' in n: continue
    c=(150,120,80) if 'road' in n or 'dirt' in n else (120,160,90) if 'grass' in n or 'foliage' in n else (150,150,150) if 'rubble' in n or 'concrete' in n else (190,90,70) if 'roof' in n or 'shingle' in n else (90,90,110)
    for t in b.triangles(s):
        if all(x0<p[0]<x1 and y0<p[1]<y1 for p in t): T.append((max(p[2] for p in t),t,c))
T.sort(key=lambda t:t[0])
for z,t,c in T: d.polygon([P(p) for p in t],fill=tuple(min(255,int(v*(.75+z/900))) for v in c))
for e in I.entities(b):
    o=I.org(e); c=e.get('classname','')
    if o and x0<o[0]<x1 and y0<o[1]<y1:
        q=P(o)
        if c.startswith('node_'): d.point(q,'yellow')
        if c=='misc_mg42': d.ellipse((q[0]-7,q[1]-7,q[0]+7,q[1]+7),outline='red',width=3)
        if 'flakpanzer' in e.get('model',''): d.rectangle((q[0]-12,q[1]-12,q[0]+12,q[1]+12),outline='magenta',width=4)
        if c=='info_player_start': d.ellipse((q[0]-10,q[1]-10,q[0]+10,q[1]+10),fill='cyan')
        if c=='info_vehicle_node': d.ellipse((q[0]-3,q[1]-3,q[0]+3,q[1]+3),fill='blue')
for v in range(int(x0//1000+1)*1000,int(x1),1000): d.text(((v-x0)*k,2),str(v),fill='black'); d.line(((v-x0)*k,0,(v-x0)*k,14),fill='black')
for v in range(int(y0//1000+1)*1000,int(y1),1000): d.text((2,(y1-v)*k),str(v),fill='black')
im.save(sys.argv[2],quality=88)
