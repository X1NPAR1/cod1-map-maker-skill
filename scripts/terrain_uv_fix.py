"""terrain_uv_fix.py map.bsp [--fix] : q3map can rotate the vertex data (texture and lightmap coordinates, normal, blend alpha) of terrain
triangles that it splits. In the game one ground triangle is stretched and has the wrong material, although the .map is correct.
On terrain the texture coordinate is a linear function of x,y: triangles that differ from the majority are listed, --fix repairs them.
Run it right after q3map and BEFORE flare (flare reads the lightmap coordinates)."""
import sys, struct, math, collections
import bsplib
def grad(p,u):
    ax,ay=p[1][0]-p[0][0],p[1][1]-p[0][1]; bx,by=p[2][0]-p[0][0],p[2][1]-p[0][1]; D=ax*by-ay*bx
    if abs(D)<40: return None
    r=[]
    for k in (0,1):
        a,c=u[1][k]-u[0][k],u[2][k]-u[0][k]; r+= [(a*by-c*ay)/D,(c*ax-a*bx)/D]
    return tuple(r)
def tara(f):
    b=bsplib.load(f); out=[]
    for s in b.soups:
        n=b.shaders[s['shader']]
        if 'ground' not in n: continue
        G=[]
        for k,t in enumerate(b.triangles(s)):
            i0=s['firstIndex']+3*k; ix=[s['firstVert']+b.indexes[i0+j] for j in range(3)]
            g=grad(t,[b.vert_uv(j) for j in ix])
            if g: G.append((g,t,ix))
        if len(G)<20: continue
        C=collections.Counter(tuple(round(q,4) for q in g[0]) for g in G); m,say=C.most_common(1)[0]
        if say<.8*len(G) or len(G)<100: continue
        for g,t,ix in G:
            if max(abs(a-c) for a,c in zip(g,m))>0.0015: out.append((n,s['i'],t,ix,g,m))
    return b,out
f=sys.argv[1]; b,o=tara(f)
print('broken terrain triangles:', len(o))
for n, i, t, *_ in o: print('  ', n.split('/')[-1], [tuple(round(q) for q in v) for v in t])
if not o or '--fix' not in sys.argv: sys.exit()
d=bytearray(open(f,'rb').read()); off=b._vert_off
def oku(k): return struct.unpack_from('<11I',d,off+k*44)
topla={}
for n,i,t,ix,g,m in o: topla.setdefault(i,[]).append((ix,m))
kopya=bosta=0
for s in b.soups:
    if s['i'] not in topla: continue
    kotu=[set(ix) for ix,_ in topla[s['i']]]; m=topla[s['i']][0][1]
    hepsi=set().union(*kotu); saglam=set(); 
    kt={tuple(sorted(ix)) for ix,_ in topla[s['i']]}
    for k in range(s['numIndexes']//3):
        ix=[s['firstVert']+b.indexes[s['firstIndex']+3*k+j] for j in range(3)]
        if tuple(sorted(ix)) not in kt: saglam|=set(ix)
    konum={}
    for k in saglam: konum.setdefault(tuple(round(q,1) for q in b.vert(k)),k)

    ob=[]
    for q in kotu:
        q=set(q); kalan=[]
        for r in ob:
            if r&q: q|=r
            else: kalan.append(r)
        ob=kalan+[q]
    U=[]
    for k in range(s['numIndexes']//3):
        ix=[s['firstVert']+b.indexes[s['firstIndex']+3*k+j] for j in range(3)]
        if tuple(sorted(ix)) in kt: continue
        g=grad([b.vert(j) for j in ix],[b.vert_uv(j) for j in ix])
        if g: U.append((ix,g,k))
    lm=lambda j: struct.unpack_from('<2f',d,off+j*44+20)
    for q in ob:
        Q={tuple(round(v,1) for v in b.vert(k)) for k in q}
        ix,_,_=max(U,key=lambda u:(sum(tuple(round(v,1) for v in b.vert(j)) in Q for j in u[0]),-min(abs(j-k) for j in u[0] for k in q)))
        gl=grad([b.vert(j) for j in ix],[lm(j) for j in ix]); x0,y0=b.vert(ix[0])[:2]; u0=b.vert_uv(ix[0]); l0=lm(ix[0])
        for k in q:
            x,y=b.vert(k)[:2]; x-=x0; y-=y0
            e=min((j for j in saglam-q if math.dist(b.vert(j),b.vert(k))<.5),key=lambda j:abs(j-k),default=None)
            if e is None: bosta+=1
            else: d[off+k*44+28:off+k*44+44]=d[off+e*44+28:off+e*44+44]
            struct.pack_into('<4f',d,off+k*44+12,u0[0]+m[0]*x+m[1]*y,u0[1]+m[2]*x+m[3]*y,l0[0]+gl[0]*x+gl[1]*y,l0[1]+gl[2]*x+gl[3]*y); kopya+=1
open(f,'wb').write(d); bsplib._CACHE.clear(); print('fixed vertices %d (no twin found %d), broken triangles left %d'%(kopya,bosta,len(tara(f)[1])))
