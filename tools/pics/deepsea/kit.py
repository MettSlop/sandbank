import math, os, numpy as np
from contextlib import contextmanager
SAND={'P':['#c43565','#ff5c8f','#ffa6c2'],'Y':['#c7a21a','#ffe04f','#fff5a8'],'B':['#1f63c9','#4a9bff','#a8d2ff'],'G':['#10917a','#35e0b5','#a6ffe4'],'O':['#c2581c','#ff8a3c','#ffc494'],'W':['#aac3cc','#e6f6fa','#ffffff']}
def col(c): return SAND[c[0]][int(c[1])]
OUT=os.path.dirname(os.path.abspath(__file__))
W,H=120,128
def _noise(n=64):
    rng=np.random.default_rng(5); a=rng.random((n,n))
    fx=np.fft.fftfreq(n)[:,None]; fy=np.fft.fftfreq(n)[None]; g=np.exp(-2*(math.pi*1.5)**2*(fx**2+fy**2))
    for _ in range(60):
        b=a-np.real(np.fft.ifft2(np.fft.fft2(a)*g)); r=b.ravel().argsort().argsort(); a=(r.reshape(n,n)+.5)/n/n
    return a
S=2 # grains per unit
BN=np.tile(_noise(),(4,4))[:H*S,:W*S]
YY,XX=np.mgrid[0:H*S,0:W*S]; XX=(XX+.5)/S; YY=(YY+.5)/S
n2=lambda v:('%.2f'%v).rstrip('0').rstrip('.')
def runs(m):
    d=[]
    for y in range(H*S):
        x=0; r=m[y]
        while x<W*S:
            if r[x]:
                j=x
                while j<W*S and r[j]: j+=1
                d.append(f'M{x} {y}h{j-x}v1h{x-j}z'); x=j
            else: x+=1
    return ''.join(d)
# ---- shapes: element strings without a fill
def C(x,y,r): return f'<circle cx="{n2(x)}" cy="{n2(y)}" r="{n2(r)}"/>'
def E(x,y,a,b,rot=0): return f'<ellipse cx="{n2(x)}" cy="{n2(y)}" rx="{n2(a)}" ry="{n2(b)}"'+(f' transform="rotate({n2(rot)} {n2(x)} {n2(y)})"' if rot else '')+'/>'
def R(x,y,w,h,r=0,rot=0): return f'<rect x="{n2(x)}" y="{n2(y)}" width="{n2(w)}" height="{n2(h)}" rx="{n2(r)}"'+(f' transform="rotate({n2(rot)} {n2(x+w/2)} {n2(y+h/2)})"' if rot else '')+'/>'
def D(d): return f'<path d="{d}"/>'
def poly(*pts): return '<path d="M'+'L'.join(f'{n2(x)} {n2(y)}' for x,y in pts)+'z"/>'
def _spl(pts,closed,k=12):
    P=[np.array(p[:2],float) for p in pts]; n=len(P); o=[]
    for i in range(n if closed else n-1):
        a=P[(i-1)%n] if closed or i>0 else 2*P[0]-P[1]; b=P[i]; c=P[(i+1)%n]; d=P[(i+2)%n] if closed or i+2<n else 2*P[-1]-P[-2]
        for j in range(k):
            t=j/k; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    if not closed: o.append(P[-1])
    return o
def blob(*pts,k=8): return poly(*[tuple(q) for q in _spl(pts,True,k)])
def taper(pts,ws,k=10,cap=True):
    """tube along a spline; ws = widths at the points"""
    if isinstance(ws,(int,float)): ws=[ws]*len(pts)
    if len(ws)==2 and len(pts)>2: ws=[ws[0]+(ws[1]-ws[0])*i/(len(pts)-1) for i in range(len(pts))]
    s=_spl(pts,False,k); m=len(s); w=np.interp(np.linspace(0,len(pts)-1,m),range(len(pts)),ws)/2
    L,Rr=[],[]
    for i in range(m):
        t=s[min(i+1,m-1)]-s[max(i-1,0)]; t=t/(np.hypot(*t)+1e-9); q=np.array([-t[1],t[0]])
        L.append(tuple(s[i]+q*w[i])); Rr.append(tuple(s[i]-q*w[i]))
    o=poly(*(L+Rr[::-1]))
    if cap: o+=C(*s[0],w[0])+C(*s[-1],max(w[-1],.1))
    return o
def spline(pts,k=10): return [tuple(q) for q in _spl(pts,False,k)]
def wave(y,amp,n,ph=0,bottom=140,x0=-4,x1=124):
    q=[(x,y+amp*math.sin(2*math.pi*(x/120*n)+ph)) for x in range(x0,x1+1,3)]
    return poly(*q,(x1,bottom),(x0,bottom))
def scallop(y,r,bottom=-10,x0=-4,x1=130,ph=0):
    """band with round scallops along its lower edge"""
    d=f'M{x0} {bottom}V{y}'; x=x0+ph
    while x<x1: d+=f'a{r} {r*.9} 0 0 0 {2*r} 0'; x+=2*r
    return D(d+f'V{bottom}z')
def star(x,y,r,r2,n=5,rot=-90): return poly(*[(x+(r if i%2==0 else r2)*math.cos(math.radians(rot+i*180/n)),y+(r if i%2==0 else r2)*math.sin(math.radians(rot+i*180/n))) for i in range(2*n)])
def ray(x,y,a,w,l=220):
    a=math.radians(a); b=math.radians(w/2); return poly((x,y),(x+l*math.cos(a-b),y+l*math.sin(a-b)),(x+l*math.cos(a+b),y+l*math.sin(a+b)))
def ring(x,y,r,w): return D(f'M{n2(x-r)} {n2(y)}a{r} {r} 0 1 0 {2*r} 0a{r} {r} 0 1 0 {-2*r} 0zM{n2(x-r+w)} {n2(y)}a{r-w} {r-w} 0 1 1 {2*(r-w)} 0a{r-w} {r-w} 0 1 1 {-2*(r-w)} 0z')
def arc(x,y,r,w,a0,a1,k=3):
    n=max(4,int(abs(a1-a0)/12)); return taper([(x+r*math.cos(math.radians(a0+(a1-a0)*i/n)),y+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)],w,k)
# ---- fields 0..1
def rad(x,y,r0,r1,ky=1): return np.clip((np.hypot(XX-x,(YY-y)*ky)-r0)/(r1-r0),0,1)
def lin(x0,y0,x1,y1): d=(x1-x0)**2+(y1-y0)**2; return np.clip(((XX-x0)*(x1-x0)+(YY-y0)*(y1-y0))/d,0,1)
ALL=[]
class Pic:
    def __init__(s,name,title): s.name,s.title,s.o,s.defs,s.n=name,title,[],[],0; ALL.append(s)
    def id(s): s.n+=1; return f'i{s.n}'
    def add(s,x): s.o.append(x)
    def f(s,c,*sh): s.add(f'<g fill="{col(c)}">'+''.join(sh)+'</g>')
    def bg(s,c): s.f(c,R(-5,-5,130,138))
    def clipid(s,sh): i=s.id(); s.defs.append(f'<clipPath id="{i}">{sh}</clipPath>'); return f'url(#{i})'
    @contextmanager
    def clip(s,*sh):
        s.add(f'<g clip-path="{s.clipid("".join(sh))}">'); yield; s.add('</g>')
    @contextmanager
    def at(s,x=0,y=0,rot=0,sx=1,sy=None):
        s.add(f'<g transform="translate({n2(x)} {n2(y)}) rotate({n2(rot)}) scale({n2(sx)} {n2(sy if sy is not None else abs(sx))})">'); yield; s.add('</g>')
    def _cres(s,sh,c,dx,dy):
        i=s.id(); s.defs.append(f'<mask id="{i}" maskUnits="userSpaceOnUse" x="-300" y="-300" width="800" height="800"><rect x="-300" y="-300" width="800" height="800" fill="#fff"/><g fill="#000" transform="translate({n2(dx)} {n2(dy)})">{sh}</g></mask>')
        s.add(f'<rect x="-300" y="-300" width="800" height="800" fill="{col(c)}" mask="url(#{i})"/>')
    def sh(s,fam,*shape,d=(3,3),l=(2,2),inner=None,base=1):
        """shape in its main tone, dark crescent lower right (d), light crescent upper left (l)"""
        q=''.join(shape); s.add(f'<g clip-path="{s.clipid(q)}">'); s.f(fam+str(base),q)
        if inner: inner()
        if d: s._cres(q,fam+'0',-d[0],-d[1])
        if l: s._cres(q,fam+'2',l[0],l[1])
        s.add('</g>')
    def sph(s,fam,x,y,r,inner=None,hard=3.,dk=1.12,lt=.52,shape=None):
        """round and grainy, lit from the upper left"""
        q=shape or C(x,y,r); s.f(fam+'1',q)
        if inner:
            with s.clip(q): inner()
        a,b=x-r*.36,y-r*.36; s.stip(fam+'0',rad(a,b,r*(dk-.16),r*(dk+.16)),q); s.stip(fam+'2',1-rad(a,b,r*(lt-.14),r*(lt+.14)),q)
    def stip(s,c,field,*shape,hard=1.):
        """grains of c where field (0..1) beats the noise; hard>1 = narrower transition"""
        m=np.clip((field-.5)*hard+.5,0,1)>BN; p=f'<path transform="scale({1/S})" fill="{col(c)}" shape-rendering="crispEdges" d="{runs(m)}"/>'
        s.add(f'<g clip-path="{s.clipid("".join(shape))}">{p}</g>' if shape else p)
    def grad(s,fam,t,amp=.5):
        """background in three tones, t 0..3, grainy edges"""
        k=np.clip(np.floor(t+(BN-.5)*amp),0,2).astype(int); s.bg(fam+'1')
        for i in (0,2): s.add(f'<path transform="scale({1/S})" fill="{col(fam+str(i))}" shape-rendering="crispEdges" d="{runs(k==i)}"/>')
    # ---- props
    def eye(s,x,y,r,dx=0,dy=0,k=.55,pup='B',ry=None,white='W'):
        s.f(white+'2',E(x,y,r,ry or r)); q=max(r*k,2.3); s.f(pup+'0',C(x+dx,y+dy,q)); s.f(pup+'2',C(x+dx-q*.35,y+dy-q*.35,max(q*.33,.8)))
    def lid(s,x,y,r,c,drop=.5,rot=0):
        """heavy upper eyelid covering part of an eye"""
        with s.clip(C(x,y,r+.8)): s.f(c,R(x-r*2,y-r*3+r*(drop*2-1)+0,r*4,r*3,0,0) if not rot else f'<g transform="rotate({rot} {x} {y})">'+R(x-r*2,y-r*4+r*(drop*2-1),r*4,r*4)+'</g>')
    def bub(s,x,y,r,fam='B'):
        s.f(fam+'2',C(x,y,r)); 
        if r>3.4: s.f(fam+'1',C(x+r*.1,y+r*.1,r*.72)); s.f('W2' if r>7 else fam+'2',E(x-r*.38,y-r*.38,r*.26,r*.2,-45))
    def fish(s,x,y,L=18,fam='O',flip=False,rot=0,st=None,eye=True,mouth=None,look=(0,0),ew='W'):
        """faces left; L = length"""
        k=L/20
        with s.at(x,y,rot,-k if flip else k,k):
            s.sh(fam,blob((4,-1.5),(12,-7),(11,0),(12,7),(4,1.5)),d=(0,3),l=None)
            s.sh(fam,blob((-1,-5),(3,-9),(6,-8),(4,-3)),blob((0,4),(4,8),(4,3)),d=(0,2),l=None)
            def inn():
                if st: s.f(st+'1',poly((-2,-10),(2,-10),(1,10),(-3,10)))
            s.sh(fam,blob((-10,0),(-5,-5.4),(1,-5.6),(7,-1),(7,1),(1,5.6),(-5,5)),d=(0,3),l=(0,2),inner=inn)
            if eye:
                r=max(2.9,2.3/k)
                if k>=1.15: s.eye(-5,-1.2,3.2,-.4+look[0],look[1],.62,white=ew)
                else: s.f('B0',C(-5,-1.2,2.3/k)); s.f('B2',C(-5.6,-1.9,.8/k))
    def weed(s,x,y,h,fam='G',w=6,sw=4,n=4,lean=0):
        pts=[(x+lean*i/n+sw*math.sin(i*1.7+x),y-h*i/n) for i in range(n+1)]; s.sh(fam,taper(pts,[w]+[w*.95]*(n-1)+[w*.35]),d=(2,0),l=(1.3,0))
    def coral(s,x,y,h,fam='P',w=5,d=(2,1),l=(1.5,0),flip=1):
        k=h/30; f=flip
        q=taper([(x,y),(x+1*f,y-14*k),(x-1*f,y-30*k)],[w*1.3,w]); q+=taper([(x,y-9*k),(x+9*k*f,y-15*k),(x+11*k*f,y-27*k)],[w,w*.95]); q+=taper([(x,y-6*k),(x-9*k*f,y-11*k),(x-11*k*f,y-21*k)],[w,w*.9]); q+=taper([(x+8*k*f,y-15*k),(x+17*k*f,y-17*k),(x+19*k*f,y-22*k)],[w*.9,w*.8])
        s.sh(fam,q,d=d,l=l)
    def shafts(s,c,x,y,*aw):
        for a,w in aw: s.f(c,ray(x,y,a,w))
    def svg(s): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 128"><title>{s.title}</title><defs>{"".join(s.defs)}</defs>{"".join(s.o)}</svg>\n'
def save(only=None):
    os.makedirs(OUT,exist_ok=True)
    for p in ALL:
        if only is None or p.name[:2] in only: open(f'{OUT}/{p.name}.svg','w').write(p.svg())
