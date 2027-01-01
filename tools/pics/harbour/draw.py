# python3 tools/pics/harbour/draw.py   draws the 24 harbour SVGs (f = front, b = behind), then run build.mjs harbour
import math, os, random, contextlib
OUT=os.path.dirname(os.path.abspath(__file__))+'/'
PAL=dict(r=['#b3274a','#ee4a6b','#ff93a6'],o=['#c9761a','#ff9f3d','#ffcf8c'],b=['#1c5aa8','#3f8ef0','#9cc8ff'],g=['#14806a','#2fc9a0','#98f2d4'],p=['#6c3596','#a95fd8','#dbadf8'],w=['#c4b8c9','#f3eaf5','#ffffff'])
C=lambda c:PAL[c[0]][int(c[1])]
f=lambda v:('%.1f'%v).rstrip('0').rstrip('.')
class Pic:
    def __init__(s,name,title): s.name,s.title,s.o,s.k=name,title,[],0; s.rnd=random.Random(name)
    def a(s,t): s.o.append(t)
    def p(s,d,c): s.a(f'<path d="{d}" fill="{C(c)}"/>')
    def s(s,d,c,w,cap='round',dash=None): s.a(f'<path d="{d}" fill="none" stroke="{C(c)}" stroke-width="{f(w)}" stroke-linecap="{cap}" stroke-linejoin="round"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    def c(s,x,y,r,c,ry=None,rot=0): s.a(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(r)}" ry="{f(ry or r)}" fill="{C(c)}"'+(f' transform="rotate({rot} {f(x)} {f(y)})"' if rot else '')+'/>')
    def r(s,x,y,w,h,c,rx=0,rot=0): s.a(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{C(c)}"'+(f' rx="{f(rx)}"' if rx else '')+(f' transform="rotate({rot} {f(x+w/2)} {f(y+h/2)})"' if rot else '')+'/>')
    @contextlib.contextmanager
    def clip(s,d):
        s.k+=1; s.a(f'<clipPath id="c{s.k}"><path d="{d}"/></clipPath><g clip-path="url(#c{s.k})">'); yield; s.a('</g>')
    @contextlib.contextmanager
    def g(s,t): s.a(f'<g transform="{t}">'); yield; s.a('</g>')
    def shape(s,d,c,*inner):   # base shape, then shadows and lights clipped to it
        s.p(d,c)
        with s.clip(d):
            for q,k in inner: s.p(q,k)
    def spray(s,x0,y0,x1,y1,c,dens,clip=None,G=.5):   # airbrushed grains, dens(x,y) 0..1
        d=''; R=s.rnd.random; y=math.floor(y0/G)*G
        while y<y1:
            x=max(0,math.floor(x0/G)*G); e=min(x1,120)
            while x<e:
                n=0
                while x+n*G<e and R()<dens(x+n*G+G/2,y+G/2): n+=1
                if n: d+=f'M{f(x)} {f(y)}h{f(n*G)}v.5h-{f(n*G)}z'
                x+=(n+1)*G
            y+=G
        if d:
            if clip:
                with s.clip(clip): s.p(d,c)
            else: s.p(d,c)
    def ball(s,x,y,r,F,d=None,k=1):   # a round thing lit from the top left
        d=d or ell(x,y,r); s.p(d,F+'1')
        D=lambda X,Y:math.hypot(X-(x-r*.35),Y-(y-r*.42))/r
        s.spray(x-r,y-r,x+r,y+r,F+'0',lambda X,Y:k*lin(.95,1.35)(D(X,Y)),d); s.spray(x-r,y-r,x+r,y+r,F+'2',lambda X,Y:k*(1-lin(.3,.85)(D(X,Y))),d)
    def waves(s,y,amp,wl,ph,c,bottom=130,x0=-4,x1=124):
        s.p(wave(y,amp,wl,ph,x0,x1)+f'V{bottom}H{x0}Z',c)
    def save(s):
        open(OUT+s.name+'.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 128" shape-rendering="crispEdges">\n<title>{s.title}</title>\n'+'\n'.join(s.o)+'\n</svg>\n')
def wave(y,amp,wl,ph,x0=-4,x1=124):
    d=f'M{x0} {f(y+amp*math.sin((x0+ph)/wl*2*math.pi))}'; x=x0
    while x<x1: x+=3; d+=f'L{x} {f(y+amp*math.sin((x+ph)/wl*2*math.pi))}'
    return d
def ell(x,y,rx,ry=None):
    ry=ry or rx; return f'M{f(x-rx)} {f(y)}a{f(rx)} {f(ry)} 0 1 0 {f(2*rx)} 0a{f(rx)} {f(ry)} 0 1 0 {f(-2*rx)} 0Z'
def box(x,y,w,h): return f'M{f(x)} {f(y)}h{f(w)}v{f(h)}h{f(-w)}Z'
def poly(*p): return 'M'+'L'.join(f'{f(x)} {f(y)}' for x,y in p)+'Z'
def rays(cx,cy,n,R,a0=0,frac=.5):
    return ''.join(poly((cx,cy),(cx+R*math.cos(a),cy+R*math.sin(a)),(cx+R*math.cos(b),cy+R*math.sin(b))) for a,b in ((a0+i*2*math.pi/n,a0+(i+frac)*2*math.pi/n) for i in range(n)))
def lin(a,b): return lambda v: max(0,min(1,(v-a)/(b-a)))
def star(x,y,r=3.4): return f'M{f(x)} {f(y-r)}L{f(x+r*.45)} {f(y-r*.45)}L{f(x+r)} {f(y)}L{f(x+r*.45)} {f(y+r*.45)}L{f(x)} {f(y+r)}L{f(x-r*.45)} {f(y+r*.45)}L{f(x-r)} {f(y)}L{f(x-r*.45)} {f(y-r*.45)}Z'
def rot(px,py,cx,cy,a):
    a=math.radians(a); dx,dy=px-cx,py-cy; return cx+dx*math.cos(a)-dy*math.sin(a),cy+dx*math.sin(a)+dy*math.cos(a)
def crom(pts,n=14,closed=False):   # catmull-rom through points (any dimension)
    P=[pts[-1]]+pts+[pts[0],pts[1]] if closed else [pts[0]]+pts+[pts[-1]]; out=[]
    for i in range(1,len(P)-2):
        a,b,c,d=P[i-1:i+3]
        for k in range(n):
            t=k/n; out.append(tuple(.5*(2*b[j]+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(3*b[j]-a[j]-3*c[j]+d[j])*t**3) for j in range(len(b))))
    if not closed: out.append(tuple(pts[-1]))
    return out
def smooth(*pts): return 'M'+'L'.join(f'{f(x)} {f(y)}' for x,y in crom(list(pts),8,True))+'Z'
def line(*pts): return 'M'+'L'.join(f'{f(x)} {f(y)}' for x,y in crom(list(pts),8))

class Rope:   # a rope or an arm through points (x,y,z); z says what goes over what
    def __init__(s,pts,F,W,kind='rope',taper=None,n=16):
        P=crom(pts,n); s.P=[]; l=0
        for i,(x,y,z) in enumerate(P):
            a,b=P[max(0,i-1)],P[min(len(P)-1,i+1)]; dx,dy=b[0]-a[0],b[1]-a[1]; m=math.hypot(dx,dy) or 1
            if i: l+=math.hypot(x-P[i-1][0],y-P[i-1][1])
            s.P.append((l,x,y,z,-dy/m,dx/m))
        s.L,s.F,s.W,s.kind,s.t=l,F,W,kind,taper or (lambda v:1)
    def at(s,l,v,ex=0):
        l=max(0,min(s.L,l)); P=s.P; lo,hi=0,len(P)-1
        while hi-lo>1:
            m=(lo+hi)//2
            if P[m][0]<=l: lo=m
            else: hi=m
        a,b=P[lo],P[hi]; t=(l-a[0])/((b[0]-a[0]) or 1); x,y,z,nx,ny=(a[k]+(b[k]-a[k])*t for k in range(1,6)); h=s.W/2*s.t(l/s.L)+ex
        return x+nx*h*v,y+ny*h*v
    def runs(s,base=0):
        out=[]; i=0; P=s.P
        sg=lambda p:p[3]>=base
        while i<len(P)-1:
            j=i
            while j<len(P)-1 and sg(P[j])==sg(P[i]): j+=1
            out.append((sum(p[3] for p in P[i:j+1])/(j+1-i),P[i][0]-.3,P[j][0]+.3,s)); i=j
        return out
    def draw(s,q,a,b,out='p0',ow=1.7):
        n=max(2,int((b-a)/1.2)); L=[a+(b-a)*i/n for i in range(n+1)]
        LL=[a-3,*L,b+3]; pg=lambda ex,dx=0,dy=0,v0=-1,v1=1: poly(*[(x+dx,y+dy) for x,y in [s.at(l,v0,ex) for l in (LL if dx else L)]+[s.at(l,v1,ex) for l in (LL if dx else L)[::-1]]])
        q.p(pg(ow),out); body=pg(0); q.p(body,s.F+'0')
        cap=b>=s.L and s.kind=='arm'
        if cap: x,y=s.at(s.L,0); r=s.W/2*s.t(1); q.c(x,y,r+ow,out); q.c(x,y,r,s.F+'1')
        with q.clip(body):
            q.p(pg(0,-s.W*.12,-s.W*.2),s.F+'1')
            if s.kind=='arm': q.p(pg(-s.W*.33,-s.W*.13,-s.W*.2),s.F+'2')
            else:
                k=s.W*.56; sl=s.W*.34; m=math.floor((a-sl)/k)*k
                V=[i/5 for i in range(-5,6)]
                cv=lambda m,w: poly(*[s.at(m+sl*(v+.35*math.sin(v*3.14)),v*1.05) for v in V]+[s.at(m+w+sl*(v+.35*math.sin(v*3.14)),v*1.05) for v in V[::-1]])
                lt=lambda m,w: poly(*[s.at(m+sl*v,v*.6) for v in V]+[s.at(m+w+sl*v,v*.6) for v in V[::-1]])
                while m<b+sl: 
                    q.p(lt(m+k*.38,k*.34),s.F+'2'); q.p(cv(m,1.7),s.F+'0'); m+=k
def weave(q,ropes,**kw):
    for z,a,b,r in sorted((t for r in ropes for t in r.runs(getattr(r,'base',0))),key=lambda t:t[0]): r.draw(q,a,b,**kw)
def f01():
    q=Pic('01-front','Last ferry'); S=(92,90)
    q.r(0,0,120,128,'p0')
    for R,c in((94,'p1'),(70,'r1'),(54,'r2'),(40,'o1'),(30,'o2')): q.c(*S,R,c)
    dist=lambda x,y:math.hypot(x-S[0],y-S[1])
    q.spray(0,0,120,60,'p1',lambda x,y:.5*(1-lin(94,108)(dist(x,y))) if dist(x,y)>94 else 0)
    q.spray(0,0,120,90,'r2',lambda x,y:.5*(1-lin(54,64)(dist(x,y))) if dist(x,y)>54 else 0)
    # smoke ribbon
    puffs=[(-4,10,17),(14,9,13),(27,14,9.5),(33,21,7),(37,27,5)]
    for x,y,r in puffs: q.ball(x,y,r,'w')
    # sea
    q.r(0,90,120,40,'b1')
    for x,y,w in((70,93,46),(78,97,44)): q.r(x,y,w,3,'o2',1.5)
    # ferry
    q.shape('M31 36L45 33L47 55H33Z','r1',(box(41,30,9,30),'r0'),('M28 40L48 36V42L28 46Z','w1'))
    q.p('M30 32L45 29L46 35L31 38Z','p0')
    q.shape('M17 54H77L82 67H17Z','w1',(box(17,54,70,3),'w2'),(box(17,64,70,3),'w0'))
    q.shape('M56 42H76L82 55H56Z','w1',(box(50,42,40,3),'w2')); q.p('M60 46H75L77 52H60Z','b0')
    q.shape('M9 67H91L98 82H9Z','w1',(box(9,67,90,3),'w2'),(box(0,78,110,5),'w0'))
    for i in range(6): q.r(22+i*9,58,5,5,'o1')
    for i in range(8): q.r(15+i*9.4,71,5.4,6,'o1' if i%3 else 'r1')
    q.shape('M4 81H95L118 74C116 88 111 97 104 108H14C7 100 4 92 4 81Z','p0',('M4 81H95L118 74V79L96 87H4Z','p1'),('M0 98H120V110H0Z','r1'),('M0 103H120V112H0Z','r0'))
    for i in range(8): q.c(16+i*11,92,2.3,'o2')
    # water in front
    q.waves(104,1.6,26,4,'b0'); q.s(wave(104,1.6,26,4),'b2',3,dash='22 15')
    q.p('M90 108C100 107 108 101 113 94C116 92 122 94 124 97V109Z','w1'); [q.ball(x,y,r,'w') for x,y,r in((98,107,3.6),(104,105,4.6),(118,103,7),(111,104,6))]; q.s('M-2 102C6 103 12 106 20 106','w1',4)
    q.s(wave(113,1.5,30,12),'b1',4); q.s(wave(122,1.6,34,0),'b1',5)
    q.r(-4,106,0,0,'b0')
    for x,y,w in((84,112,30),(92,117,24),(86,123,22)): q.r(x,y,w,3.4,'o1',1.5)
    q.save()
def b01():
    q=Pic('01-behind','Nearly')
    q.r(0,0,120,128,'r0'); q.r(0,20,120,64,'r1'); q.r(0,47,120,40,'r2'); q.r(0,66,120,20,'o2')
    q.spray(0,10,120,20,'r1',lambda x,y:lin(8,21)(y)*.8); q.spray(0,36,120,47,'r2',lambda x,y:lin(35,48)(y)*.8)
    for x,y,w in((-6,8,40),(8,13,48),(78,26,60),(92,31,40),(-8,34,34)): q.r(x,y,w,5,'r2',2.5)
    # the ferry, leaving
    for x,y,r in((98,56,3.4),(104,51,4.6),(112,46,6),(121,42,7)):
        if r: q.c(x,y,r,'w1')
    q.p('M82 72H116L112 80H86Z','p0'); q.r(87,65,22,7,'w1'); q.r(94,58,5.4,7,'r1'); q.r(89,67.5,18,3,'o1')
    # sea
    q.r(0,79,120,50,'b1'); q.r(0,79,120,3,'b2'); q.waves(98,1.5,30,0,'b0')
    for x,y,w in((88,84,26),(96,90,20),(4,86,20),(-4,93,16),(104,101,20),(2,106,16)): q.r(x,y,w,3,'b2' if y<100 else 'b1',1.5)
    # jetty
    P='M8 130L24 104H92L112 130Z'; q.shape(P,'o1',('M0 110H120V113H0Z','o0'),('M0 119H120V122H0Z','o0'),('M70 100L92 104L112 130H84Z','o0')); q.r(22,102,72,4,'o2')
    for x in(20,94): q.shape(box(x-5,90,10,40),'p1',(box(x+1,90,5,40),'p0')); q.r(x-6,88,12,4,'p2',1.5)
    # suitcase
    q.s('M50 84C50 78 64 78 64 84','g0',3.4)
    K='M36 84H80a5 5 0 0 1 5 5V109a5 5 0 0 1-5 5H36a5 5 0 0 1-5-5V89a5 5 0 0 1 5-5Z'
    q.shape(K,'g1',(box(30,84,60,4),'g2'),(box(30,107,60,9),'g0'),(box(78,84,8,30),'g0'))
    for x in(39,71): q.r(x,84,5,30,'o0'); q.r(x,96,5,5,'o2')
    q.r(60,92,8,6,'w2',rot=-12); q.c(51,104,3.6,'r1')
    # cat
    q.s(line((62,82),(70,92),(66,103),(58,105)),'p0',5.4)
    B=smooth((58,45),(68,58),(75,74),(72,86),(58,88),(44,86),(41,74),(48,58))
    q.shape(B,'p0',(smooth((66,50),(75,60),(82,80),(76,92),(70,84),(70,70)),'p1'))
    H=smooth((58,23),(70,27),(74,38),(69,48),(58,51),(47,48),(42,38),(46,27))
    q.p('M44 32L43 14L56 25Z','p0'); q.p('M72 32L73 14L60 25Z','p0'); q.p('M70 29L71 19L64 25Z','p1')
    q.shape(H,'p0',(smooth((68,24),(80,30),(78,50),(66,52),(71,40)),'p1'))
    q.p('M46 47C52 52 64 52 70 47L72 53C64 58 52 58 44 53Z','r1'); q.p('M64 52L74 62L66 65L60 55Z','r1')
    q.save()
def f02():
    q=Pic('02-front','Always on')
    q.r(0,0,120,128,'p0'); q.spray(0,40,120,90,'p1',lambda x,y:lin(36,86)(y)**1.3); q.r(0,86,120,12,'p1')
    q.p('M60 33L-4 -6V48Z','o1'); q.p('M60 33L-4 6V36Z','o2'); q.p('M60 33L124 18V76Z','o1'); q.p('M60 33L124 31V62Z','o2')
    for x,y in((16,62),(96,8),(104,92-4),(30,80)): q.p(star(x,y,3.8),'w2')
    q.p(star(84,20,3),'p2')
    # sea behind
    q.r(0,94,120,40,'b0'); q.waves(95,1.5,24,0,'b1',101); q.r(70,97,50,3,'o1',1.5)
    # rock
    q.shape(smooth((16,126),(24,112),(34,106),(44,98),(60,96),(78,98),(88,106),(100,111),(112,128),(60,136)),'g1',
        (poly((40,98),(30,112),(44,116),(36,132),(10,132),(20,100)),'g2'),(poly((72,94),(82,108),(74,116),(86,130),(120,130),(112,100)),'g0'),(poly((54,104),(62,112),(56,122),(48,112)),'g0'))
    # tower
    T='M48 46H72L80 104H40Z'
    q.shape(T,'w1',(box(36,57,50,13),'r1'),(box(36,82,50,13),'r1'))
    with q.clip(T):
        q.p('M40 46H54L48 104H30Z','w2'); q.p('M67 46H84V104H70Z','w0')
        for y in(57,82):
            with q.clip(box(30,y,60,13)): q.p('M40 46H54L48 104H30Z','r2'); q.p('M67 46H84V104H70Z','r0')
        q.p(box(36,46,50,4),'p0')
    q.p('M54 104V96a5 5 0 0 1 11 0V104Z','p0'); q.r(57,73.5,6,6,'o1',1)
    # lantern
    q.r(50,24,20,19,'o2'); q.c(60,33,6.5,'w2'); q.r(48,23,3.4,20,'p0'); q.r(68.6,23,3.4,20,'p0')
    q.r(42,41,36,5.4,'p0',1); q.r(42,41,36,2,'p2')
    q.shape('M45 25C47 12 73 12 75 25Z','r1',('M62 10H80V26H66C67 20 66 15 62 10Z','r0'),('M50 24C51 18 54 15 58 14L55 25Z','r2')); q.c(60,12,3.4,'r1')
    # surf
    q.waves(114,2.5,34,8,'b0')
    for x,y,r in((12,113,8),(24,114,7),(33,119,6),(100,113,8),(111,112,9),(90,118,6),(4,118,8)): q.c(x,y,r,'w1')
    for x,y,r in((11,111,5.4),(23,112,4.4),(100,111,5.4),(112,109,6)): q.c(x,y,r,'w2')
    q.waves(119,2,30,0,'b1'); q.waves(123,2,26,11,'b0'); q.s(wave(119,2,30,0),'b2',3,dash='18 14')
    q.save()
def b02():
    q=Pic('02-behind','Too bright')
    q.r(0,0,120,128,'o1'); q.p(rays(60,50,13,120,.1),'o2'); d=lambda x,y:math.hypot(x-60,y-50)
    q.c(60,50,35,'o2'); q.spray(0,0,120,112,'o2',lambda x,y:.9*(1-lin(34,46)(d(x,y))) if d(x,y)>34 else 0)
    q.p('M0 0H120V8C90 15 30 15 0 8Z','r0'); q.p('M0 0H120V3C90 10 30 10 0 3Z','r1')
    for x in(5,107): q.r(x,0,8,128,'b0'); q.r(x,0,3.4,128,'b1')
    B=smooth((60,56),(78,70),(92,84),(100,104),(100,136),(60,140),(20,136),(20,104),(28,84),(42,70))
    q.shape(B,'w1',(smooth((74,62),(96,80),(106,110),(100,140),(74,140),(82,104)),'w0'),(smooth((50,76),(62,80),(66,104),(60,130),(44,130),(40,96)),'w2'))
    # mantle
    q.shape(smooth((33,78),(41,92),(44,112),(40,136),(10,136),(10,110),(18,90)),'b1',(smooth((28,78),(32,94),(30,136),(4,136),(8,98)),'b2'),('M26 118L46 108V136H22Z','p0'))
    q.shape(smooth((87,78),(79,92),(76,112),(80,136),(110,136),(110,110),(102,90)),'b1',(smooth((96,80),(92,100),(96,136),(120,136),(116,98)),'b0'),('M94 118L74 108V136H98Z','p0'))
    H=smooth((60,20),(76,24),(85,38),(84,56),(75,69),(60,73),(45,69),(36,56),(35,38),(44,24))
    q.shape(H,'w1',(smooth((74,16),(94,36),(90,64),(68,80),(80,54)),'w0'),(smooth((48,24),(60,23),(58,31),(46,37),(40,36)),'w2'))
    q.p('M57 22C55 13 62 10 67 13C64 16 65 19 66 22Z','w1')
    q.r(34,37,52,6,'p0',1)
    for m in(-1,1):
        x=60+m*3.5; q.shape(f'M{x} 38H{x+m*22}V47C{x+m*22} 58 {x+m*15} 60 {x+m*10} 60C{x+m*3} 60 {x} 54 {x} 47Z','p0',(poly((x+m*12-4,41),(x+m*12+3,41),(x+m*12-2,54),(x+m*12-9,54)),'p2'))
    q.shape('M49 61C53 55 67 55 71 61C71 70 65 77 60 79C55 77 49 70 49 61Z','r1',('M62 54H74V82H62Z','r0'),('M50 60C53 57 57 56 59 56V63H51Z','r2')); q.s('M54.5 64L57 65.5','r0',1.6)
    q.r(0,118,120,12,'r0'); q.r(0,118,120,4,'r1')
    q.save()
def f03():
    q=Pic('03-front','Loan approved')
    q.r(0,0,120,128,'r1'); q.spray(0,40,120,92,'r2',lambda x,y:lin(38,84)(y)); q.r(0,84,120,12,'r2'); q.spray(0,0,120,24,'r0',lambda x,y:1-lin(-2,22)(y))
    q.shape(ell(84,40,30),'o2',(box(50,48,70,4),'r2'),(box(50,58,70,5),'r1'))
    for x,y,w in((-6,16,30),(4,21,36),(70,10,0)): 
        if w: q.r(x,y,w,5,'r2',2.5)
    # sea
    q.r(0,92,120,40,'g1'); q.r(0,92,120,3,'g2'); q.waves(106,2,32,0,'g0')
    for x,y,w in((4,98,24),(94,99,22),(70,97,14),(0,113,20),(92,112,24),(12,121,22),(86,121,30)): q.r(x,y,w,3.2,'g2' if y<104 else 'g1',1.5)
    # bollard
    q.shape('M46 100H80V130H46Z','p1',(box(68,98,14,34),'p0'),(box(46,98,7,34),'p2'),(box(40,112,50,6),'o1'),(box(68,112,20,6),'o0')); q.shape('M44 92H82a4 4 0 0 1 4 4v4a4 4 0 0 1-4 4H44a4 4 0 0 1-4-4v-4a4 4 0 0 1 4-4Z','p1',(box(38,92,50,4),'p2'),(box(72,92,20,14),'p0'))
    for x in(58,70): q.s(f'M{x} 78V92M{x-6} 93H{x+2}','o1',3.4)
    # gull
    q.p('M88 66L118 72L116 80L86 82Z','w1'); q.p('M90 74L117 76L115 81L86 82Z','w0')
    B=smooth((36,26),(46,24),(53,32),(56,44),(72,48),(88,56),(98,68),(90,79),(70,85),(50,82),(36,70),(32,54),(30,42),(28,33))
    q.shape(B,'w1',(smooth((40,70),(60,74),(90,70),(100,80),(60,96),(34,84)),'w0'),(smooth((38,26),(44,27),(42,48),(42,64),(34,60),(28,38)),'w2'))
    W=smooth((54,54),(66,49),(82,54),(98,66),(114,82),(96,80),(74,78),(58,70))
    q.shape(W,'b1',(smooth((54,50),(70,46),(90,56),(100,68),(84,66),(62,60)),'b2'),(poly((94,60),(120,76),(120,92),(98,84)),'p0'),(smooth((54,66),(72,72),(92,76),(92,84),(60,82)),'b0'))
    q.c(40,33,2.8,'p0'); q.s('M35 28L44 29','w0',2.6)
    # the paper
    with q.g('rotate(-7 20 60)'):
        q.shape(box(3,43,31,42),'o2',(box(30,40,10,50),'o1'),(box(3,81,40,8),'o1'))
        for y,w in((49,19),(56,15)): q.r(8,y,w,3.2,'b0')
        q.p('M17 72L13 86L19 83L24 87L23 72Z','r0'); q.c(19,71,7,'r1'); q.p('M15.5 71L18 74L23 68.5','r1'); q.s('M15.5 71L18.3 73.6L23 68.4','w2',2.6)
    q.shape('M31 32C24 32 14 37 11 42C12 46 16 46 18 44C24 43 30 43 33 41Z','o1',('M8 41H36V50H8Z','o0')); q.c(17,40.5,2.3,'r1')
    q.save()
def b03():
    q=Pic('03-behind','Fully invested')
    q.r(0,0,120,128,'p0'); q.p(rays(60,70,12,120,.13),'p1'); q.spray(0,0,120,110,'p1',lambda x,y:.9*(1-lin(40,66)(math.hypot(x-60,y-62))))
    # chips behind
    rn=q.rnd
    def chip(x,y,w,h,a,t=1):
        with q.g(f'rotate({a} {x} {y+h})'): q.r(x-w/2,y,w,h,'o1'); q.r(x-w/2,y,w*.4,h,'o2'); q.r(x+w/2-2,y,2.4,h,'o0'); q.r(x-w/2,y,w,3,'o2')
    for x,y,a in((14,58,-24),(26,48,-16),(38,54,-8),(104,54,22),(94,46,15),(82,52,8),(8,74,-34),(112,70,34)): chip(x,y,9,60,a)
    # gull, round
    B=smooth((60,38),(80,45),(94,62),(95,84),(84,102),(60,108),(36,102),(25,84),(26,62),(40,45))
    q.shape(B,'w1',(smooth((84,44),(106,66),(100,104),(60,114),(84,94),(90,70)),'w0'),(ell(50,68,15,17),'w2'))
    H=smooth((60,10),(74,14),(81,26),(80,38),(72,47),(60,50),(48,47),(40,38),(39,26),(46,14))
    q.shape(H,'w1',(smooth((74,10),(88,26),(84,44),(66,54),(76,34)),'w0'),(ell(51,21,7,6),'w2'))
    q.p('M57 12C56 5 62 2 66 4C63 7 64 10 65 13Z','w1')
    q.s('M44 29C47 32 51 32 54 29M66 29C69 32 73 32 76 29','p0',3)
    q.c(44,37,3.6,'r2'); q.c(76,37,3.6,'r2')
    q.shape('M53 34C56 31 64 31 67 34C67 40 63 46 60 47C57 46 53 40 53 34Z','r1',(box(60,30,10,20),'r0'))
    with q.g('rotate(24 60 42)'): q.r(58,38,26,6,'o1'); q.r(58,38,26,2.6,'o2')
    # wings on belly
    q.shape(smooth((27,60),(36,64),(50,78),(54,86),(44,88),(30,84),(22,74)),'b1',(smooth((26,58),(38,64),(46,76),(30,74)),'b2'),(poly((44,76),(60,78),(58,94),(42,90)),'p0'))
    q.shape(smooth((93,60),(84,64),(70,78),(66,86),(76,88),(90,84),(98,74)),'b1',(smooth((96,66),(98,80),(84,92),(74,88),(88,80)),'b0'),(poly((76,76),(60,78),(62,94),(78,90)),'p0'))
    # chips in front
    for x,y,a in((18,84,-20),(31,88,-10),(44,92,6),(57,90,-5),(70,93,9),(84,87,7),(98,83,18)): chip(x,y,9.5,40,a)
    # tray
    T='M10 104H110L100 130H20Z'; q.shape(T,'w1',*[(poly((14+i*19,100),(23.5+i*19,100),(26.5+i*16,132),(18.5+i*16,132)),'r1') for i in range(5)])
    with q.clip(T): q.p('M80 100H112V130H78Z','w0'); [q.p(poly((14+i*19,100),(23.5+i*19,100),(26.5+i*16,132),(18.5+i*16,132)),'r0') for i in (4,)]; q.p('M10 104H110V107H10Z','w2')
    q.save()
def rower(q):
    q.s('M28 116L46 107M92 115L76 108','o0',3.2)
    q.c(76,98,8.5,'o1'); q.c(76,98,5,'o2'); q.s('M76 112V104','p0',3)
    q.p(smooth((54,90),(61,96),(63,112),(45,112),(47,96)),'g1'); q.p(smooth((58,93),(62,98),(64,112),(56,112)),'g0'); q.c(54,89,5,'o2'); q.p('M46 88C47 80 61 80 62 88L66 91H42Z','g1'); q.p('M56 82C60 83 62 86 62 88L66 91H56Z','g0')
    q.shape('M32 106C44 112 76 112 88 106C86 117 80 122 73 123H47C40 122 34 117 32 106Z','o1',('M62 106H92V126H66Z','o0'),('M32 106C44 112 76 112 88 106V109.5C76 116 44 116 32 109.5Z','o2'))
def f04():
    q=Pic('04-front','Fog')
    q.r(0,0,120,128,'p1'); q.spray(0,0,120,34,'p2',lambda x,y:lin(-4,34)(y)); q.r(0,34,120,30,'p2')
    for x in(33,87): q.c(x,31,12,'o1'); q.c(x,31,7.5,'o2')   # two lights. probably nothing.
    def bank(y,cs,F=('w0','w1','w2')):
        for x,r,dy in cs:
            q.c(x,y+dy,r,F[1]); d=ell(x,y+dy,r); D=lambda X,Y:math.hypot(X-(x-r*.3),Y-(y+dy-r*.5))/r
            q.spray(x-r,y+dy-r,x+r,y+dy+r,F[2],lambda X,Y:1-lin(.25,.8)(D(X,Y)),d); q.spray(x-r,y+dy-r,x+r,y+dy+r,F[0],lambda X,Y:lin(.8,1.3)(D(X,Y)),d)
        q.r(0,y+6,120,60,F[1]); q.spray(0,y-6,120,y+6,F[1],lambda X,Y:lin(y-7,y+6)(Y))
    bank(57,((84,8,-3),(40,9,-2),(4,16,1),(24,11,3),(62,15,1),(46,11,4),(80,11,4),(100,17,2),(118,12,2)),('p1','w0','w1'))
    bank(77,((28,8,-2),(92,9,-2),(-2,15,1),(16,12,2),(37,11,3),(56,12,3),(74,15,2),(94,11,3),(112,16,1)))
    q.r(0,96,120,40,'b2'); q.waves(95,1.3,46,10,'b2',100); q.r(0,110,120,20,'b1'); q.spray(0,101,120,110,'b1',lambda x,y:.8*lin(100,111)(y))
    for x,y,w in((-4,102,26),(98,100,30),(4,118,18),(100,119,26),(84,126,24)): q.r(x,y,w,3.2,'w1' if y<112 else 'b2',1.6)
    rower(q); q.r(60,123,26,3.2,'o1',1.6)
    q.save()
def b04():
    q=Pic('04-behind','Oh')
    q.r(0,0,120,128,'p0'); q.spray(0,10,120,92,'p1',lambda x,y:lin(4,84)(y))
    for x,y,w in((-8,46,24),(-10,70,40),(100,38,30),(90,78,40)): q.r(x,y,w,7,'w0',3.5); q.r(x+4,y-1,w-9,4,'w1',2)
    L='M60 -4V98C51 90 45 78 40 60C33 36 20 16 0 2V-4Z'; R='M60 -4V98C69 90 75 78 80 60C87 36 100 16 120 2V-4Z'
    q.shape(L,'r1',('M0 0H34L48 60L60 98H30Z','r2'),('M0 -4L60 -4V12L8 14Z','w1'),('M0 -4H37L40 13H8Z','w2'))
    q.shape(R,'r0',('M60 14H68L64 98H60Z','r1'),('M120 -4L60 -4V12L112 14Z','w0'))
    with q.clip(L+R): q.r(0,76,60,4,'w2'); q.r(60,76,60,4,'w0'); q.r(0,80,120,30,'p0'); q.r(52,80,8,30,'p1')
    for x,c in((33,'o2'),(87,'o2')): q.c(x,31,7.5,'p0'); q.c(x,31,5,c)
    for m in(-1,1):
        x=60+m*15; c='w1' if m<0 else 'w0'; q.c(x,43,4.5,'p0'); q.s(f'M{x} 43V58M{x-7} 51C{x-6} 60 {x+6} 60 {x+7} 51',c,3.4)
    q.r(0,92,120,40,'b0'); q.waves(92,1.5,28,0,'b1',97)
    for pts in(((58,86),(42,92),(24,96),(-4,95),(0,101),(34,102),(56,97)),((62,86),(78,92),(96,96),(124,95),(120,101),(86,102),(64,97))): q.p(smooth(*pts),'w1')
    q.p(smooth((60,84),(51,90),(44,97),(60,100),(76,97),(69,90)),'w2')
    for x,y,w in((-4,106,26),(98,107,30),(4,116,18),(98,118,30),(20,125,16),(84,125,20)): q.r(x,y,w,3.2,'b1',1.6)
    rower(q)
    q.save()
def fish(q,x,y,L,a,F,flip=1,eye='w2'):
    h=L*.34
    with q.g(f'translate({x} {y}) rotate({a}) scale({flip} 1)'):
        q.shape(f'M{f(L*.3)} 0L{f(L*.52)} {f(-h*.8)}C{f(L*.44)} {f(-h*.2)} {f(L*.44)} {f(h*.2)} {f(L*.52)} {f(h*.8)}Z',F+'0')
        q.p(f'M{f(-L*.12)} {f(-h*.7)}L{f(L*.06)} {f(-h*1.05)}L{f(L*.2)} {f(-h*.45)}Z',F+'0')
        b=f'M{f(-L*.5)} {f(h*.08)}C{f(-L*.34)} {f(-h)} {f(L*.1)} {f(-h)} {f(L*.36)} 0C{f(L*.1)} {f(h)} {f(-L*.34)} {f(h)} {f(-L*.5)} {f(h*.08)}Z'
        q.shape(b,F+'1',(f'M{f(-L*.5)} {f(h*.2)}C{f(-L*.2)} {f(h*.3)} {f(L*.1)} {f(h*.3)} {f(L*.4)} 0V{f(h)}H{f(-L*.5)}Z',F+'2'),(f'M{f(-L*.1)} {f(-h)}H{f(L*.5)}V{f(-h*.3)}H{f(-L*.02)}Z',F+'0'))
        q.s(f'M{f(-L*.2)} {f(-h*.55)}C{f(-L*.13)} {f(-h*.2)} {f(-L*.13)} {f(h*.2)} {f(-L*.2)} {f(h*.55)}',F+'0',2.6)
        q.c(-L*.34,-h*.12,max(2.3,L*.08),eye)
        if L>45: q.c(-L*.355,-h*.08,2.3,'p0')
def bones(q,x,y,L,a,F,flip=1):
    with q.g(f'translate({x} {y}) rotate({a}) scale({flip} 1)'):
        q.s(f'M{f(-L*.2)} 0H{f(L*.38)}',F,3.2)
        for i,h in enumerate((8,7,5.4)): q.s(f'M{f(-L*.08+i*6.6)} {-h}V{h}',F,3)
        q.p(f'M{f(L*.34)} 0L{f(L*.54)} -8C{f(L*.47)} -3 {f(L*.47)} 3 {f(L*.54)} 8Z',F)
        q.p(f'M{f(-L*.5)} 1C{f(-L*.42)} -9 {f(-L*.24)} -10 {f(-L*.17)} -8V8C{f(-L*.24)} 10 {f(-L*.42)} 9 {f(-L*.5)} 1Z',F); q.c(-L*.3,-2,2.5,'w2')
def stall(q):
    q.r(0,0,120,128,'p0')
    d=lambda x,y:math.hypot(x-60,(y-44)*1.15)
    q.spray(0,22,120,76,'p1',lambda x,y:1-lin(22,64)(d(x,y)))
    with q.g('translate(0 -4)'): q.r(58,24,4,10,'b0'); q.c(60,43,8.5,'o1'); q.c(60,42.6,5.4,'o2'); q.shape('M46 42C47 32 73 32 74 42Z','b1',('M62 30H78V44H64Z','b0'),('M46 42C47 36 52 34 56 34L53 42Z','b2')); q.r(44,40,32,3,'b0',1)
def awning(q):
    for i in range(7):
        x=i*17.2-.3; k='r' if i%2==0 else 'w'
        q.p(f'M{f(x)} -2H{f(x+17.3)}V22a8.65 8 0 0 1 -17.3 0Z',k+'1'); q.r(x,0,17.3,5,k+'2')
        with q.clip(f'M{f(x)} -2H{f(x+17.3)}V22a8.65 8 0 0 1 -17.3 0Z'): q.r(x,18,18,14,k+'0'); 
def counter(q,y=106):
    q.r(0,y,120,24,'o1'); q.r(0,y,120,4,'o2'); q.r(0,y+10,120,2,'o0'); q.r(0,y+19,120,4,'o0')
    for x in(28,90): q.r(x,y+4,2,18,'o0')
def f05():
    q=Pic('05-front','Catch of the day'); stall(q)
    I=smooth((-8,70),(8,64),(22,67),(38,62),(54,66),(70,62),(86,66),(100,62),(116,66),(130,70),(130,120),(-8,120))
    q.shape(I,'w1'); q.spray(0,64,120,106,'w2',lambda x,y:.55 if (x*7+y*13)%23<9 else .1)
    for x,y,w in((0,104,120),): q.r(x,y-3,w,8,'w0')
    for x in(6,22,38,56,72,90,108): q.p(poly((x-5,104),(x-2,98),(x+4,97),(x+6,104)),'w2')
    fish(q,22,76,36,-14,'b'); fish(q,60,73,34,-12,'r'); fish(q,98,74,36,-12,'b')
    fish(q,32,93,50,-9,'r'); fish(q,86,92,54,-9,'g')
    counter(q); q.shape('M46 108H74V122H46Z','w2',(box(46,119,30,4),'w0')); q.s('M52 114H62','r1',3.2); q.c(67,114,2.6,'r1')
    awning(q); q.save()
def b05():
    q=Pic('05-behind','Sold out'); stall(q)
    I=smooth((-8,76),(10,72),(30,76),(54,73),(80,76),(104,72),(130,76),(130,126),(-8,126))
    q.shape(I,'w1'); q.spray(0,72,120,112,'w2',lambda x,y:.5 if (x*7+y*13)%23<9 else .08); q.r(0,107,120,6,'w0')
    # legs in the air
    q.s(line((96,74),(102,64),(100,54)),'o0',9); q.s(line((84,76),(89,64),(86,53)),'o1',10); q.c(86,52,5.4,'w2'); q.c(100,53,4.8,'w0')
    for x,y in((83.5,50),(88.5,50)): q.c(x,y,1.5,'r2')
    B=smooth((28,80),(34,64),(50,52),(70,51),(88,61),(98,75),(98,87),(84,94),(56,95),(36,92))
    q.shape(B,'o1',(smooth((30,88),(60,88),(100,79),(104,99),(60,105),(28,101)),'o0'),(smooth((38,66),(52,55),(70,55),(83,63),(82,73),(60,76),(44,75)),'w2'),(smooth((66,53),(78,53),(88,62),(86,74),(70,76),(78,66)),'w1'))
    q.s('M57 58C61 61 66 61 70 58','w0',2)
    for x,y in((46,86),(60,88),(74,87)): q.s(f'M{x} {y+8}C{x-2} {y+3} {x-1} {y} {x+2} {y-6}','o0',3.6)
    q.s(line((94,86),(107,86),(114,93),(112,102),(102,105),(95,102)),'o1',7.4); q.s('M110 92L118 91M109 99L115 106','o0',3.4,'butt'); q.c(95.5,102,4,'w0'); q.c(95,101.6,3.2,'w2')
    with q.g('translate(25 77) rotate(-16)'):
        q.p('M-15 -5L-16 -21L-2 -12Z','o1'); q.p('M15 -5L16 -21L2 -12Z','o0'); q.p('M-12 -9L-13 -16L-6 -12Z','r2')
        q.shape(smooth((0,-14),(13,-10),(17,2),(11,12),(0,15),(-11,12),(-17,2),(-13,-10)),'o1',(smooth((10,-14),(22,2),(10,18),(2,16),(12,4)),'o0'),(ell(-4,9,7,6),'w2'),(ell(4,9,7,6),'w2'))
        for x in(-5.5,-1.3,2.9): q.r(x,-15,2.6,7 if x!=-1.3 else 9,'o0')
        q.s('M-11.5 -1C-9.5 2.5 -5.5 2.5 -3.5 -1M3.5 -1C5.5 2.5 9.5 2.5 11.5 -1','p0',2.4); q.p('M-4.6 2.4H4.6L0 7.8Z','r1'); q.s('M0 7C0 11 -5 11.5 -6.5 9M0 7C0 11 5 11.5 6.5 9','p0',1.9)
        for m in(-1,1): q.s(f'M{m*10} 6L{m*19} 4M{m*10} 9L{m*19} 10.5','w2',1.5)
    q.s(line((42,74),(53,68),(62,70)),'o1',8); q.c(63,70,4.8,'w2')
    counter(q,110)
    for x,y,L,a,fl in((23,102,42,3,1),(64,103,38,-5,1)): bones(q,x,y,L,a,'b0',fl)
    with q.g('rotate(-4 60 119)'): q.shape('M38 112H74V126H38Z','w2',(box(38,123,40,4),'w0')); q.s('M44 118H62','w0',2.6); q.s('M42 122L70 115','r1',3)
    awning(q); q.save()
L3=[(-10,-11,0),(22,-11,0),(37,-11,1),(60,-16,-1),(75,-25,-.1),(86,-12,1),(90,0,0),(86,12,-1),(75,25,.1),(60,16,1),(37,11,-1),(22,11,0),(-10,11,0)]
def f06():
    q=Pic('06-front','A simple knot'); c=64
    q.r(0,0,120,128,'g1')
    for i in range(6): x=i*21-4; q.r(x,0,3.4,128,'g0'); q.r(x+3.4,0,4,128,'g2')
    q.spray(0,70,120,128,'g0',lambda x,y:.55*lin(70,130)(y))
    O=ell(60,c,55)+ell(60,c,29); 
    q.a(f'<path d="{ell(62,c+4,55)}{ell(62,c+4,29)}" fill="{C("g0")}" fill-rule="evenodd"/>')
    def ring(r,w,col,a0=None,a1=None):
        if a0 is None: q.a(f'<circle cx="60" cy="{c}" r="{r}" fill="none" stroke="{C(col)}" stroke-width="{w}"/>')
        else:
            A,B=math.radians(a0),math.radians(a1); q.s(f'M{f(60+r*math.cos(A))} {f(c+r*math.sin(A))}A{r} {r} 0 0 1 {f(60+r*math.cos(B))} {f(c+r*math.sin(B))}',col,w,'butt')
    ring(42,26,'w1'); ring(48,8,'w2',180,300); ring(33.5,9,'w0',190,340); ring(51,8,'w0',-20,120)
    for a in(45,135,225,315): ring(42,26,'r1',a-19,a+19); ring(33.5 if a>180 else 51,8,'r0',a-19,a+19); 
    for a in(225,): ring(50,6,'r2',a-19,a+19)
    weave(q,[Rope([(x,c+y,z) for x,y,z in L3],'o',15),Rope([(120-x,c+y,-z) for x,y,z in L3],'b',15)])
    q.save()
def b06():
    q=Pic('06-behind','All hands'); c=82
    q.r(0,0,120,128,'g0'); q.p(''.join(poly((a,-4),(a+12,-4),(a*1.5+10-30,132),(a*1.5-26-20,132)) for a in(8,40,72,104)),'g1'); q.spray(0,0,120,50,'g1',lambda x,y:.9*(1-lin(0,50)(y)))
    for x,y,r in((12,16,5.4),(23,8,3.4),(103,14,6),(113,25,3.6),(8,72,3.6),(112,70,0.1)): q.c(x,y,r,'w2')
    arm=lambda t:1 if t<.6 else 1-.6*(t-.6)/.4
    R=[]
    for pts,w in(([(48,54),(32,58),(15,52),(7,38),(14,28),(22,33),(19,40)],9),([(72,54),(90,56),(106,50),(113,37),(105,28),(98,34),(102,41)],9),
        ([(50,56),(40,84),(38,106),(26,121),(11,118),(11,107),(19,107)],10),([(70,56),(80,84),(82,106),(94,121),(109,118),(109,107),(101,107)],10)):
        r=Rope([(x,y,-5) for x,y in pts],'r',w,'arm',arm); r.base=-9; R.append(r)
    K=[(x,c+y*.84,z) for x,y,z in L3]
    R.append(Rope([(50,50,-1.5),(28,56,-1.2),(17,66,-.4)]+K[2:11]+[(26,c+13,-.2),(12,c+14,-.2),(6,c+5,-.2),(13,c,-.2)],'r',11.5,'arm',lambda t:1 if t<.8 else 1-.6*(t-.8)/.2))
    R.append(Rope([(120-x,y,-z) for x,y,z in K],'o',11))
    weave(q,R)
    H=smooth((60,4),(80,9),(91,26),(86,44),(78,56),(60,62),(42,56),(34,44),(29,26),(40,9))
    q.shape(H,'r1',(smooth((82,4),(98,26),(84,58),(56,68),(78,46),(84,26)),'r0'),(smooth((42,12),(54,8),(56,15),(44,22),(38,32),(34,24)),'r2'))
    for m in(-1,1):
        q.c(60+m*12,40,8.6,'w2'); q.c(60+m*9.5,43.5,4.2,'p0'); q.s(f'M{60+m*5} 30L{60+m*19} {27 if m<0 else 33}','r0',3.6)
    q.s('M55 54C58 51 62 51 65 54','p0',3)
    q.save()
def boat(q,dx=0,dy=0):
    with q.g(f'translate({dx} {dy})'):
        q.r(57,8,4,62,'p0')
        q.shape('M62 10C80 24 92 42 94 62H62Z','w1',('M62 10C68 26 70 44 69 62H62Z','w2'),('M84 20L96 62H84C86 48 84 32 76 20Z','w0'),('M62 47H96V55H62Z','r1'),('M83 47H96V55H84Z','r0'))
        q.shape('M56 16C44 30 34 46 30 62H56Z','r1',('M56 16C50 32 48 48 49 62H58Z','r0'),('M50 20C40 34 33 48 30 62H38C40 46 46 30 54 20Z','r2'))
        q.p('M59 5L46 1V9Z','o1' if 0 else 'r0')
        q.shape('M26 66H98C96 76 90 82 82 84H42C34 82 28 76 26 66Z','p1',('M70 66H100V86H66Z','p0'),('M24 66H100V70H24Z','p2'),('M72 66H100V70H72Z','p1'))
def sky7(q):
    q.r(0,0,120,128,'o1'); q.spray(0,12,120,46,'o2',lambda x,y:lin(8,46)(y)); q.r(0,46,120,40,'o2'); q.spray(0,0,120,12,'o0',lambda x,y:.6*(1-lin(-2,11)(y)))
def f07():
    q=Pic('07-front','Calm sea'); sky7(q)
    q.c(92,56,27,'r1')
    with q.clip(ell(92,56,27)): q.r(50,42,80,2.4,'o2'); q.r(50,51,80,3.4,'o2'); q.r(50,61,80,4.4,'o2'); q.p(smooth((70,40),(84,34),(90,60),(80,84),(60,80)),'r2') if 0 else None
    for x,y,w in((-10,30,34),(2,36,30),(86,14,40)): q.r(x,y,w,5.4,'w1',2.7); q.r(x+3,y+3,w-3,3,'w0',1.5)
    q.r(0,76,120,60,'g1'); q.r(0,76,120,3.4,'g2')
    q.spray(0,79,120,92,'g2',lambda x,y:.5*(1-lin(78,91)(y)))
    boat(q,-7,0)
    H=smooth((-20,104),(8,96),(30,84),(60,79),(90,84),(112,96),(140,104),(140,150),(-20,150))
    q.shape(H,'g1',(smooth((-20,116),(20,104),(60,96),(100,104),(140,116),(140,160),(-20,160)),'g0'))
    q.spray(0,80,120,128,'g0',lambda x,y:lin(-15,1)(y-(98+(x-60)**2*.005))*.8,H)
    q.s(line((26,90),(44,84.5),(62,83),(80,85)),'g2',3.4); q.s(line((8,104),(24,98),(40,94)),'g2',3); q.s(line((84,95),(98,100),(112,107)),'g2',3)
    for x,y,w in((48,92,22),(54,100,18),(46,108,26),(56,116,14)): q.r(x,y,w,3.6,'r1' if y<110 else 'r1',1.8)
    for x,y,w in((6,116,24),(84,117,26),(20,124,20),(74,124,16)): q.r(x,y,w,3.2,'g1',1.6)
    q.save()
def b07():
    q=Pic('07-behind','Calm whale'); sky7(q)
    for x,y,w in((-10,30,34),(2,36,30),(86,14,40)): q.r(x,y,w,5.4,'w1',2.7); q.r(x+3,y+3,w-3,3,'w0',1.5)
    q.r(0,86,120,50,'g1'); q.r(0,86,120,3.4,'g2'); q.spray(0,92,120,128,'g0',lambda x,y:lin(88,112)(y))
    boat(q,-7,0)
    # tail
    with q.g('translate(-6 0)'): q.shape(smooth((96,92),(104,80),(106,66),(98,58),(92,50),(104,50),(112,56),(118,48),(130,46),(126,58),(118,68),(117,84),(110,100)),'b1',(smooth((112,56),(118,66),(114,84),(104,104),(124,100),(132,50),(118,50)),'b0'))
    W=smooth((-6,98),(2,86),(20,80),(46,78),(74,79),(98,84),(114,90),(112,102),(92,114),(62,124),(30,126),(6,120),(-6,110))
    q.p(W,'b1'); q.spray(0,80,120,104,'b2',lambda x,y:.6*(1-lin(82,96)(y))*(1-lin(70,110)(x)),W); q.spray(40,84,120,116,'b0',lambda x,y:.75*lin(84,112)(y+(x-60)*.18)*lin(36,60)(x),W)
    with q.clip(W): q.p(smooth((-8,108),(10,108),(40,110),(70,106),(96,100),(120,92),(110,120),(50,140),(-10,130)),'w1'); q.p(smooth((2,86),(20,78),(60,77),(96,82),(70,84),(30,84),(8,92)),'b2')
    q.spray(0,90,120,128,'w0',lambda x,y:lin(-.1,1)((x-20)/60+(y-112)/30),f'{smooth((-8,108),(10,108),(40,110),(70,106),(96,100),(112,95),(110,103),(92,114),(62,124),(30,126),(6,120),(-6,110))}')
    with q.clip(W): [q.s(line((-4,y),(24,y+2),(44,y+1),(60,y-3)),'w0',2.8) for y in(115,121)]
    q.shape(smooth((48,104),(60,106),(66,116),(64,128),(54,126),(46,114)),'b0')
    q.s(line((-6,107),(10,108),(22,106),(28,101)),'p0',3); q.c(33,98,4.6,'w2'); q.c(32.4,98.4,2.8,'p0'); q.s('M28 92.5C31 90 36 90 38 93','b0',3)
    q.save()
def anchor(q,F='r'):
    a=f'M-4.5 -36H4.5V26H-4.5Z'
    q.a(f'<circle cx="0" cy="-44" r="7.5" fill="none" stroke="{C(F+"1")}" stroke-width="5.4"/>'); q.s('M-5.4 -49.5A7.5 7.5 0 0 1 4 -50.5',F+'2',3)
    q.r(-25,-32,50,8,F+'1',3.5); q.r(-22,-32,40,3,F+'2',1.5); q.r(0,-28,25,4,F+'0',2)
    A='M-38 2L-27 -14L-20 4L-26 3C-22 16 -12 22 0 23C12 22 22 16 26 3L20 4L27 -14L38 2L33 3C29 24 14 32 0 38C-14 32 -29 24 -33 3Z'
    q.shape(A,F+'1',('M0 20C14 18 22 10 26 3L20 4L27 -14L40 0V40H0Z',F+'0'),('M-38 2L-27 -14L-25 -6L-31 3C-28 18 -18 26 -4 31L-6 36C-22 30 -32 20 -34 2Z',F+'2'))
    q.shape(box(-4.5,-37,9,64),F+'1',(box(1.4,-40,5,70),F+'0'),(box(-4.5,-40,2.6,70),F+'2'))
def f08():
    q=Pic('08-front','Anchored')
    q.r(0,0,120,128,'g1'); q.p(rays(60,-30,26,220,.06,.5),'g2'); q.spray(0,0,120,128,'g1',lambda x,y:lin(20,80)(y)*.75); q.spray(0,60,120,128,'g0',lambda x,y:lin(56,112)(y))
    q.waves(9,1.6,24,0,'w2',-4) if 0 else None
    q.shape(smooth((18,-10),(102,-10),(98,2),(84,11),(60,15),(36,11),(22,2)),'p0',(smooth((18,-10),(102,-10),(92,0),(60,5),(28,0)),'p1'))
    for y in(20,33): q.a(f'<ellipse cx="60" cy="{y}" rx="4" ry="6" fill="none" stroke="{C("o1")}" stroke-width="3.4"/>')
    q.r(58,24,4,7,'o0',1.5)
    for x,y,a,fl in((21,38,6,1),(33,50,0,1),(13,56,4,1),(97,32,-6,-1),(108,46,-4,-1)): fish(q,x,y,20,a,'o',fl,'p0')
    q.p(smooth((-10,118),(20,110),(50,114),(84,109),(130,114),(130,140),(-10,140)),'p0')
    with q.g('translate(60 82)'): anchor(q)
    q.p(smooth((-10,124),(16,116),(44,119),(60,115),(80,119),(104,115),(130,122),(130,140),(-10,140)),'p1'); q.s(line((6,121),(18,118),(32,120)),'p2',3); q.s(line((88,119),(104,117.5),(116,121)),'p2',3)
    for x,h in((8,22),(112,26),(102,16)): q.s(line((x,122),(x-3,122-h*.35),(x+3,122-h*.7),(x-1,122-h)),'g1',4.4); q.s(line((x+1,122),(x-2,122-h*.35),(x+4,122-h*.7)),'g2',1.6)
    for x,y,r in((92,68,2.6),(97,60,3.2),(91,51,2.2)): q.c(x,y,r,'g2')
    q.save()
def b08():
    q=Pic('08-behind','Laundry day')
    q.r(0,0,120,128,'b1'); q.p(''.join(poly((a,-4),(a+13,-4),(a-20,132),(a-50,132)) for a in(20,56,92,128,164)),'b2'); q.spray(0,0,120,128,'b1',lambda x,y:lin(10,70)(y)*.9); q.spray(0,50,120,110,'b0',lambda x,y:lin(46,104)(y))
    q.p(smooth((-10,106),(20,98),(56,103),(90,97),(130,102),(130,140),(-10,140)),'o0')
    for x,h,c in((98,26,'g1'),(114,40,'g0'),(106,30,'g0'),(56,18,'g0'),(64,24,'g1')): q.s(line((x,112),(x-4,112-h*.35),(x+4,112-h*.7),(x-1,112-h)),c,5)
    with q.g('translate(22 76) rotate(-9) scale(.92)'): anchor(q)
    q.shape(smooth((-10,114),(14,106),(40,108),(70,112),(100,105),(130,111),(130,140),(-10,140)),'o1',(smooth((-10,126),(20,118),(60,122),(100,116),(130,124),(130,140),(-10,140)),'o0'))
    for p in(((8,112),(22,109.5),(36,111)),((78,111),(94,108.5),(108,109))): q.s(line(*p),'o2',3.4)
    # the line
    q.s(line((16,35),(44,37),(70,37),(98,32),(124,22)),'w1',2.4)
    # jumper, eight sleeves
    for i,A in enumerate((172,148,122,101,79,58,32,8)):
        A=math.radians(A); ux,uy=math.cos(A),math.sin(A); ox,oy=66+ux*9,50+uy*9; F='p1' if i<5 else 'p0'; P=lambda t,v:(ox+ux*t-uy*v,oy+uy*t+ux*v); R=31 if 0<i<7 else 27
        q.p(poly(P(0,-4.6),P(R,-4),P(R,4),P(0,4.6)),'b0'if 0 else F)
        for t,w in((16,4),(R-4,5)): q.p(poly(P(t,-4.1),P(t+w,-4.1),P(t+w,4.1),P(t,4.1)),'w2' if i<5 else 'w0')
    J='M50 37C58 41 74 41 82 37C86 44 88 52 84 60C80 68 74 71 66 71C58 71 52 68 48 60C44 52 46 44 50 37Z'
    q.shape(J,'p1',(box(40,46,60,5),'w2'),(box(40,56,60,5),'w2'),('M78 34C80 48 76 62 64 72H92V34Z','p0'),('M78 46H92V51H78.4ZM77 56H92V61H74Z','w0'),('M48 35C58 41 74 41 84 35V39C74 44 58 44 48 39Z','w2'))
    for x,y in((52,37),(80,37)): q.r(x-1.6,y-5,3.4,9,'o1',1)
    # socks
    for x,y,c in((95,32,'g'),(109,27.5,'o')):
        q.shape(f'M{x} {y}h9v15c0 3 -2 5 -4 7l-8 4c-4 1 -7 -4 -3 -7l6 -5Z',c+'1',(box(x+5,y-2,6,40),c+'0'),(box(x-2,y-2,14,5),c+'2')); q.r(x+2.6,y-4,3.6,7,'r0',1)
    fish(q,70,94,24,-4,'g',-1,'p0') if 0 else fish(q,18,14,22,4,'o',-1,'p0')
    q.save()
def house(q,x,w,top,F,kind,base=92,win=('o2','o1'),nx=2,ny=3,trim='w2',door=True):
    m=x+w/2; sh=top+w*.52
    if kind=='tri': d=f'M{x} {base}V{f(sh)}L{f(m)} {top}L{x+w} {f(sh)}V{base}Z'
    elif kind=='step':
        k=w/7; d=f'M{x} {base}V{f(sh)}'+''.join(f'h{f(k)}v{f(-(sh-top)/3)}' for _ in range(3)).replace('h','h',1)+f'h{f(k)}'+''.join(f'v{f((sh-top)/3)}h{f(k)}' for _ in range(3))+f'V{base}Z'
    else: d=f'M{x} {base}V{f(sh)}C{f(x+w*.22)} {f(sh)} {f(x+w*.14)} {f(top+w*.14)} {f(x+w*.32)} {f(top+w*.1)}C{f(x+w*.36)} {f(top-w*.06)} {f(x+w*.64)} {f(top-w*.06)} {f(x+w*.68)} {f(top+w*.1)}C{f(x+w*.86)} {f(top+w*.14)} {f(x+w*.78)} {f(sh)} {x+w} {f(sh)}V{base}Z'
    q.shape(d,F+'1',(box(x+w*.72,0,w,base),F+'0'),(box(x,0,w*.1,base),F+'2'))
    with q.clip(d): q.s(d,trim,2.6)
    q.c(m,top+w*.4,w*.09,win[0])
    ww=w*.2; gy=(base-sh)/(ny+(.55 if door else .1))
    for j in range(ny):
        for i in range(nx):
            X=x+w*(i+.5)/nx+(w*.03 if i==0 else -w*.03)-ww/2; Y=sh+gy*(j+.28); h=gy*.62
            lit=win[(i*2+j+int(x))%5==0]; q.r(X-1,Y-1,ww+2,h+2,trim if trim!=F+'1' else F+'0'); q.r(X,Y,ww,h,lit)
    if door: q.p(f'M{f(m-w*.12)} {base}V{f(base-gy*.45)}a{f(w*.12)} {f(w*.12)} 0 0 1 {f(w*.24)} 0V{base}Z','p0' if F!='p' else 'o1')
def f09():
    q=Pic('09-front','Old town')
    q.r(0,0,120,128,'b0'); q.spray(0,0,120,66,'b1',lambda x,y:lin(0,54)(y)); q.r(0,62,120,30,'b1')
    q.c(21,17,10,'o2'); q.c(25.5,14.5,8.6,'b0'); q.spray(14,4,36,26,'b1',lambda x,y:lin(0,54)(y),ell(25.5,14.5,8.7))
    for x,y in((8,34),(44,10),(98,12),(112,26),(84,24)): q.p(star(x,y,2.6),'w2')
    for x,h in((17,44),(64,24),(88,46),(109,38)): q.shape(box(x,h,5,20),'p0'); q.r(x-1,h,7,2,'p1')
    house(q,-3,26,42,'r','tri'); house(q,23,23,36,'w','step',win=('o1','b0'),trim='w0'); house(q,46,27,21,'o','bell',win=('b0','b1'),ny=4); house(q,73,23,44,'g','tri'); house(q,96,27,37,'p','step')
    q.r(0,91,120,6,'w0'); q.r(0,91,120,2,'w2'); 
    q.r(0,97,120,40,'b0')
    for (x,w,F) in((-3,26,'r'),(23,23,'w'),(46,27,'o'),(73,23,'g'),(96,27,'p')):
        for i,y in enumerate(range(97,126,4)):
            sh=2.4*math.sin(y*.9+x); s=w*(.92-.085*i)*(1 if F!='o' else 1.06); q.r(x+w/2-s/2+sh,y,s,3-.1*i,F+('0' if i%3==1 else '1'),1.4)
    for x,y in((34,109),(60,117),(85,113)): q.r(x-5,y,10,1.8,'o2',.9)
    for x,y,w in((2,122,18),(96,123,20),(38,125,16)): q.r(x,y,w,2,'b2',1)
    # a boat asleep
    q.r(99,84,2.4,22,'o0') if 0 else None
    q.save()
def b09():
    q=Pic('09-behind','Fully insured')
    q.r(0,0,120,128,'r1')
    for i in range(7): q.r(i*18-3,0,9,110,'r0')
    q.spray(0,60,120,100,'r0',lambda x,y:.7*lin(56,100)(y))
    # the cat, behind
    H=smooth((52,6),(74,9),(87,24),(86,42),(74,56),(52,60),(30,56),(18,42),(17,24),(30,9))
    q.p('M19 30L15 -6L44 9Z','p0'); q.p('M85 30L89 -6L60 9Z','p0'); q.p('M22 20L20 3L34 10Z','r2'); q.p('M82 20L84 3L70 10Z','r2')
    q.shape(H,'p0'); q.spray(14,4,90,60,'p1',lambda x,y:.95*(1-lin(.5,1.05)(math.hypot((x-44)/36,(y-22)/28))),H)
    for x in(44.5,50.5,56.5): q.s(f'M{x} 5V{14 if x!=50.5 else 17}','p0',2.6)
    for m in(-1,1):
        x=52+m*16; q.c(x,32,10,'p0'); q.c(x,32,8.6,'g2'); q.p(f'M{x-8.6} 32a8.6 8.6 0 0 0 17.2 0C{x+4} 28 {x-4} 28 {x-8.6} 32Z','g1'); q.c(x+1,35,3.2,'p0',5); q.c(x-2.5,29,1.8,'w2')
    q.p('M47.5 42H56.5L52 47Z','r2')
    for m in(-1,1):
        for dy in(0,5): q.s(f'M{52+m*17} {45+dy*.6}L{52+m*36} {41+dy*1.7}','w1',1.6)
    # shelf
    q.r(0,100,120,8,'o1'); q.r(0,100,120,2.4,'o2'); q.r(0,108,120,20,'o0'); q.r(0,108,120,2.4,'p0'); 
    for x,y,w in((6,114,40),(60,119,46),(20,123,30),(84,113,30)): q.r(x,y,w,1.8,'o1',.9)
    # bottle
    G='M24 52H78C90 52 93 62 101 65H110V85H101C93 88 90 101 78 101H24C12 101 5 92 5 76C5 61 12 52 24 52Z'
    q.r(108,64,14,22,'o1',2); q.r(108,64,14,5,'o2',2); q.r(108,80,14,6,'o0',2)
    q.shape(G,'b1',(box(0,84,130,30),'b0')); q.spray(5,52,105,84,'b2',lambda x,y:.75*lin(60,86)(y),G.replace('101','90') if 0 else G)
    with q.clip(G): q.r(0,84,120,30,'b0')
    for x,w,t,F,k in((11,15,65,'r','tri'),(26,13,61,'w','step'),(39,17,55,'o','bell'),(56,14,64,'g','tri'),(70,15,60,'p','step')):
        house(q,x,w,t,F,k,87,ny=0,nx=0,trim=F+'2' if F!='w' else 'w0',door=False)
        for j in range(1 if k=='tri' else 2): q.r(x+w/2-4.6 if F=='o' else x+w/2-2.4,79-j*8 if F!='o' else 78.5-j*8.5,4.8 if F!='o' else 9.2,5,'o2' if F!='o' else 'b0')
    q.r(9,86,79,3.4,'w0',1); q.r(9,86,79,1.4,'w2')
    for x,y,w,c in((14,91.5,10,'r1'),(28,91.5,9,'w1'),(41,91.5,13,'o1'),(57,91.5,11,'g1'),(71,91.5,11,'p1'),(28,95.5,40,'b1')): q.r(x,y,w,2,c,1)
    with q.clip(G): q.s(G,'w1',3); q.s('M16 60C20 56.5 26 56 32 56H70','w2',3.2); q.s('M10 82C11 90 16 96 22 97.5','w2',2.4)
    q.r(99,62,5,26,'w1',2); q.r(99,62,2,26,'w2',1)
    # paws
    for m in(-1,1):
        x=52+m*33; P=smooth((x-8,44),(x+8,44),(x+9.5,56),(x+6,62),(x,63),(x-6,62),(x-9.5,56)); q.p(smooth((x-9.5,43),(x+9.5,43),(x+11,56),(x+7,63.5),(x,64.5),(x-7,63.5),(x-11,56)),'p0'); q.shape(P,'p1',(smooth((x-8,42),(x,42),(x-2,54),(x-8,58)),'p2'))
        for dx in(-3,3): q.s(f'M{x+dx} 57V62','p0',1.6)
    q.save()
def f10():
    q=Pic('10-front','Three buoys'); S=(60,58)
    q.r(0,0,120,128,'r0'); d=lambda x,y:math.hypot(x-S[0],y-S[1])
    q.spray(0,0,120,90,'r1',lambda x,y:1-lin(58,84)(d(x,y))); q.c(*S,57,'r1'); q.spray(0,0,120,90,'r2',lambda x,y:1-lin(44,57)(d(x,y))); q.c(*S,44,'r2')
    q.c(*S,35,'o1'); q.c(*S,30,'o2'); q.spray(24,24,96,86,'w2',lambda x,y:0)
    for x,y,w in((-6,24,40),(4,30,44),(84,40,44),(74,46,30),(-10,66,34)): q.r(x,y,w,3.6,'p1',1.8)
    for (x,y) in((70,17),(82,11),(90,20)): q.s(f'M{x-5} {y-2}C{x-3} {y-3.6} {x-1} {y-2} {x} {y}C{x+1} {y-2} {x+3} {y-3.6} {x+5} {y-2}','p0',1.8)
    q.r(0,82,120,50,'g1'); q.r(0,82,120,2,'g2'); q.spray(0,92,120,128,'g0',lambda x,y:lin(88,118)(y))
    for i,(y,w) in enumerate(((84,58),(88,50),(92.5,62),(97,40),(101.5,52),(106,34),(110.5,42),(115,24),(119.5,30),(124,14))): q.r(60-w/2+(3 if i%2 else -3),y,w,2.6,'o2' if i%3 else 'o1',1.3)
    for x,y,k in((21,89,0),(60,86,1),(99,90,0)):
        R=15.5
        if not k: q.a(f'<circle cx="{x}" cy="{y-R-2}" r="4" fill="none" stroke="{C("p0")}" stroke-width="2.6"/>')
        D=f'M{x-R} {y}A{R} {R+(2 if k else 0)} 0 0 1 {x+R} {y}V{y+9}C{x+R*.5} {y+13} {x-R*.5} {y+13} {x-R} {y+9}Z'
        q.shape(D,'p0'); q.spray(x-R,y-R-3,x+R,y+12,'p1',lambda X,Y:.9*lin(.78,1.12)(math.hypot(X-x,(Y-y-3)/(1.12 if k else 1))/R)*(Y<y+6),D)
        if not k:
            with q.clip(D): q.p(f'M{x-R} {y-3}C{x-6} {y+1} {x+6} {y+1} {x+R} {y-3}V{y+4}C{x+6} {y+8} {x-6} {y+8} {x-R} {y+4}Z','w0'); q.p(f'M{x-5} {y}C{x-2} {y+.6} {x+2} {y+.6} {x+5} {y}V{y+7}H{x-5}Z','w1')
        q.s(line((x-22,y+11),(x-11,y+13.5),(x,y+14),(x+11,y+13.5),(x+22,y+11)),'g2',2.2); q.s(line((x-14,y+18),(x,y+19.5),(x+14,y+18)),'g2',1.8)
        q.p(f'M{x-12} {y+22}H{x+12}L{x+7} {y+27}H{x-7}Z','p0') if 0 else None
    q.save()
def b10():
    q=Pic('10-behind','Two buoys')
    q.r(0,0,120,128,'p1'); q.spray(0,0,120,40,'p0',lambda x,y:1-lin(-4,36)(y)); q.spray(0,34,120,86,'p2',lambda x,y:lin(32,70)(y)); q.r(0,70,120,20,'p2')
    q.r(0,84,120,50,'g1'); q.r(0,84,120,2,'g2'); q.spray(0,96,120,128,'g0',lambda x,y:lin(92,122)(y))
    for x,y,a in((13,84,-9),(108,85,10)):
        with q.g(f'rotate({a} {x} {y})'):
            q.s(f'M{x-6} {y-20}L{x-3} {y-38}M{x+6} {y-20}L{x+3} {y-38}','p0',2.4); q.r(x-6,y-41,12,3,'p0',1); q.c(x,y-49,10.5,'o1'); q.c(x,y-49,7,'o2')
            R=24; D=f'M{x-R} {y}A{R} {R} 0 0 1 {x+R} {y}V{y+14}C{x+R*.5} {y+22} {x-R*.5} {y+22} {x-R} {y+14}Z'; q.p(D,'r1')
            B=f'M{x-R} {y-6}C{x-9} {y} {x+9} {y} {x+R} {y-6}V{y+5}C{x+9} {y+11} {x-9} {y+11} {x-R} {y+5}Z'
            with q.clip(D): q.p(B,'w1')
            L=lambda X,Y:math.hypot(X-(x-8),Y-(y-10))/R
            q.spray(x-R,y-R,x+R,y+22,'r0',lambda X,Y:lin(.85,1.35)(L(X,Y)),D); q.spray(x-R,y-R,x+R,y+20,'r2',lambda X,Y:1-lin(.1,.6)(L(X,Y)),D)
            with q.clip(D):
                q.p(B,'w1'); q.spray(x-R,y-8,x+R,y+12,'w0',lambda X,Y:lin(.8,1.3)(L(X,Y)),B); q.spray(x-R,y-8,x+R,y+12,'w2',lambda X,Y:1-lin(.3,.7)(L(X,Y)),B)
    # the third one
    N=smooth((60,16),(76,20),(87,34),(89,52),(86,68),(90,86),(97,104),(92,112),(60,116),(28,112),(23,104),(30,86),(34,68),(31,52),(33,34),(44,20))
    q.p(N,'w1'); L=lambda X,Y:math.hypot((X-48)/34,(Y-40)/46)
    q.spray(22,14,100,116,'w0',lambda X,Y:lin(.75,1.35)(L(X,Y)),N); q.spray(22,14,100,116,'w2',lambda X,Y:1-lin(.15,.62)(L(X,Y)),N)
    for x,y,r in((79,30,3),(84,40,2.2),(74,24,2),(82,90,3.6),(74,97,2.6),(86,99,2.4),(40,92,2.6),(36,84,2)): q.c(x,y,r,'w0') if x<60 else q.c(x,y,r,'p1')
    for m in(-1,1):
        x=60+m*15; q.c(x,46,7.4,'p0',8); q.c(x-2,42.5,2.5,'w2'); q.c(x+2.5,49.5,1.4,'p2'); q.s(f'M{x-m*4} 33L{x+m*4} 34.5','w0' if m<0 else 'p1',2.2)
    for m in(-1,1): q.c(60+m*8,64,10,'w2',8.4)
    q.spray(60,58,80,74,'w0',lambda X,Y:lin(.6,1.3)(math.hypot(X-64,Y-60)/13),ell(68,64,10,8.4))
    q.s('M60 62V69M60 69C56 75 49 74 46 71M60 69C64 75 71 74 74 71','p0',2.2); q.p('M53 54C56 52 64 52 67 54C67 59 63 62 60 62.5C57 62 53 59 53 54Z','p0'); q.r(56,54.6,5,1.8,'p2',.9)
    for m in(-1,1):
        for a,b in((62,58),(66,66),(70,74)): q.s(f'M{60+m*13} {a}L{60+m*33} {b}','p0' if 0 else 'w2' if 0 else 'p0',1.5)
    # waterline
    q.p(smooth((8,108),(24,103),(44,107.5),(60,108.5),(76,107.5),(96,103),(112,108),(112,140),(8,140)),'g1'); q.spray(6,104,114,128,'g0',lambda x,y:lin(104,120)(y))
    q.s(line((8,108),(24,103),(44,107.5),(60,108.5),(76,107.5),(96,103),(112,108)),'g2',2.8); q.s(line((28,113),(44,115.5),(60,116),(76,115.5),(92,113)),'g2',2.2)
    for x in(13,107): q.s(line((x-26,101),(x-12,106),(x,107),(x+12,106),(x+26,101)),'g2',2.6)
    for x,y,w in((2,118,22),(96,119,26),(46,123,28)): q.r(x,y,w,2.2,'g1' if x==46 else 'g2',1.1)
    q.save()
def f11():
    q=Pic('11-front','Vacancy')
    q.r(0,0,120,128,'r1'); q.spray(0,0,120,30,'r0',lambda x,y:.9*(1-lin(-4,28)(y))); q.spray(0,24,120,58,'r2',lambda x,y:lin(22,52)(y)); q.r(0,52,120,10,'r2')
    q.r(0,60,120,40,'b1'); q.r(0,60,120,2,'b2'); q.spray(0,70,120,96,'b0',lambda x,y:lin(66,92)(y))
    for x,y,w in((2,66,10),(-4,73,14),(110,68,14),(112,78,12),(1,82,9)): q.r(x,y,w,2,'b2',1)
    q.r(0,94,120,40,'p1'); q.r(0,94,120,3,'p2')
    for y in(106,118): q.r(0,y,120,2,'p0')
    for x,y in((20,97),(64,97),(104,97),(40,108),(86,108),(14,120),(62,120),(108,120)): q.r(x,y,2,11,'p0')
    # pot: back hoop, slats, front hoop
    A=lambda x0,x1,t,b:f'M{x0} {b}V{t+(x1-x0)/2}A{(x1-x0)/2} {(x1-x0)/2} 0 0 1 {x1} {t+(x1-x0)/2}V{b}Z'
    q.p(A(26,114,20,100),'o0'); 
    for dx,dy in((14,-8),(10.5,-6),(7,-4),(3.5,-2)): q.p(A(12+dx,98+dx,28+dy,108+dy*.8),'o0' if int(dx*2)%2==0 else 'o1')
    for a in(-62,-38,-14,10,34): 
        r=math.radians(a-10); x,y=55+44*math.cos(r),71+44*math.sin(r); q.s(f'M{f(x)} {f(y)}l14 -8','o2' if a<0 else 'o1',4)
    q.p(A(12,98,28,108),'o1'); q.p(A(17.5,92.5,33.5,103),'p0')
    I=A(17.5,92.5,33.5,103)
    with q.clip(I):
        for k in range(-3,14): q.s(f'M{k*11-10} 110L{k*11+70} 24','g0',2); 
        for k in range(-3,14): q.s(f'M{k*11+70} 110L{k*11-10} 24','g1',2)
        q.s(A(17.5,92.5,33.5,103),'o0',3)
    with q.clip(A(12,98,28,108)): q.s('M13 108V71A42 42 0 0 1 55 29','o2',2.4); q.r(12,102,90,8,'o0'); q.r(12,102,90,2,'o2')
    # way in
    q.c(55,77,20,'o0'); q.c(55,77,18.4,'w1'); q.spray(36,58,75,97,'w0',lambda x,y:lin(.5,1.3)(((x-55)+(y-77))/22+.3),ell(55,77,18.4)); q.c(55,77,14,'p0'); q.spray(40,62,70,92,'p1',lambda x,y:.8*lin(.4,1)(math.hypot(x-50,y-72)/17),ell(55,77,14))
    for i in range(12): a=i*math.pi/6; q.s(f'M{f(55+14.6*math.cos(a))} {f(77+14.6*math.sin(a))}L{f(55+18*math.cos(a+.16))} {f(77+18*math.sin(a+.16))}','o1',1.8)
    # sign: one bed
    q.s('M46 33L38 42M64 33L72 42','w0',1.8)
    q.r(33,40,44,17,'b0',2); q.r(34.5,41.5,41,14,'w2',1.4); q.s('M43 44V53M43 50.5H67V53','b0',2.6); q.r(45,46,7,4,'r1',1.5); q.p('M53 50V47.5C57 45.5 64 46 68 48V50Z','r1')
    # float
    q.s(line((92,104),(100,112),(110,113),(122,108)),'o2',2.6); q.ball(104,109,10,'r'); q.s('M95.5 106C100 110 108 110 113 105','w1',3.4); q.c(104,98.5,2,'o1')
    q.s(line((18,112),(30,117),(46,114),(40,110),(22,115),(8,122),(-4,120)),'o2',2.8)
    q.save()
def b11():
    q=Pic('11-behind','No vacancy')
    q.r(0,0,120,128,'p0'); q.spray(0,0,120,100,'p1',lambda x,y:1-lin(14,62)(math.hypot(x-98,y-26)))
    for k in range(-5,9): q.s(f'M{k*18-10} 90L{k*18+80} -6','p1',1.9); q.s(f'M{k*18+80} 90L{k*18-10} -6','p1',1.9)
    # night through the porthole
    q.c(23,24,15,'o0'); q.c(23,24,13.4,'o1'); q.c(23,24,11,'b0'); q.spray(10,12,36,36,'b1',lambda x,y:lin(18,36)(y),ell(23,24,11)); q.c(20,21,4,'w2'); q.c(22,20,3.4,'b0')
    # lamp
    q.s('M98 -2V12','o0',2.6); q.c(98,29,8,'o1'); q.c(98,29,5,'o2'); q.shape('M84 27C85 12 111 12 112 27Z','g1',('M100 8H114V30H102Z','g0'),('M84 27C85 19 89 15 94 14L90 27Z','g2'))
    # bed
    q.shape('M10 128V60C10 52 18 50 24 50C34 50 40 40 60 40C80 40 86 50 96 50C102 50 110 52 110 60V128Z','o1',('M88 40H114V128H88Z','o0'),('M8 60C10 50 18 48 24 48C34 48 40 38 60 38C72 38 80 42 86 46L84 50C76 45 70 44 60 44C42 44 36 54 24 54C18 54 15 56 14 60V128H8Z','o2'))
    for x in(10,110): q.c(x,54,5.4,'o1'); q.c(x-1.4,52.6,2.4,'o2')
    q.shape(smooth((20,62),(30,57),(60,59),(90,57),(100,62),(101,78),(92,86),(60,88),(28,86),(19,78)),'w1',(smooth((70,80),(92,74),(104,70),(100,90),(60,92),(24,88)),'w0'),(smooth((22,62),(40,60),(50,62),(34,68),(24,76)),'w2'))
    # lobster
    q.s(line((52,56),(44,38),(30,40),(20,50)),'r1',2.2) ; q.s(line((68,56),(76,38),(86,42),(94,52)),'r0',2.2)
    H=smooth((60,48),(70,51),(76,62),(76,76),(72,92),(60,96),(48,92),(44,76),(44,62),(50,51))
    q.p(H,'r1'); q.spray(42,46,78,96,'r0',lambda x,y:lin(.8,1.3)(math.hypot((x-54)/17,(y-62)/26)),H); q.spray(42,46,78,96,'r2',lambda x,y:1-lin(.15,.6)(math.hypot((x-53)/17,(y-56)/20)),H)
    q.s('M42 68C50 64 70 64 78 68','b0',2.6); q.shape('M46 63C50 60 57 61 60 64C63 61 70 60 74 63C77 68 74 75 68 75C64 75 62 72 60 71C58 72 56 75 52 75C46 75 43 68 46 63Z','b1',('M62 58H80V78H66Z','b0'),('M46 62C50 60 54 61 56 63L48 68H44Z','b2')); q.s('M49.5 68C51 70 54 70 55.5 68M64.5 68C66 70 69 70 70.5 68','w2',1.7)
    q.s('M55 82C58 84.5 62 84.5 65 82','p0',2); 
    # blanket
    Q='M6 92C20 86 40 92 60 92C80 92 100 86 114 92L120 128H0Z'
    q.p(Q,'g1')
    with q.clip(Q):
        for j in range(3):
            for i in range(8):
                if (i+j)%2==0: q.r(i*16-4,98+j*13,16,13,'g0')
                elif (i+j*2)%4==1: q.c(i*16+4,104.5+j*13,3.4,'o2')
        q.p('M0 84H120V99C100 94 80 99 60 99C40 99 20 94 0 99Z','w1'); q.p('M70 84H120V99C100 94 84 98 66 99Z','w0'); q.p('M6 92C20 86 40 92 60 92L60 94C40 94 20 89 4 95Z','w2')
    # claws on top
    for m in(-1,1):
        F=lambda p:[(60+m*(x-60),y) for x,y in p]; c='r1'
        q.s(line(*F([(46,88),(38,94),(30,92)])),'r0' if m>0 else 'r1',6)
        K=smooth(*F([(32,96),(22,98),(12,93),(8,83),(13,73),(20,70),(20,78),(24,82),(29,75),(35,78),(37,88)]))
        q.p(smooth(*F([(33,98),(22,100),(10.5,95),(6,83),(12,71),(21.5,67),(22,77),(24,79),(29,72),(37,77),(39,89)])),'p0'); q.p(K,c)
        cx=60+m*(22-60)-3; q.spray(0,66,120,100,'r0',lambda x,y:lin(.5,1.2)(math.hypot(x-cx+2,y-80)/17),K); q.spray(0,66,120,100,'r2',lambda x,y:1-lin(.1,.5)(math.hypot(x-cx+3,y-80)/17),K)
    q.save()
def souwester(q,y=0):
    with q.g(f'translate(0 {y})'):
        q.shape('M31 40C30 16 42 5 60 5C78 5 90 16 89 40Z','o1',('M72 2C84 12 84 28 80 44H96V2Z','o0'),('M37 40C36 22 42 12 54 8C46 16 44 28 46 40Z','o2')); q.s('M60 6C61 16 61 26 60 36','o0',1.8)
        q.shape(smooth((14,46),(26,38),(44,33),(60,32),(76,33),(94,38),(106,46),(102,51),(84,46),(60,43.5),(36,46),(18,51)),'o1',(smooth((76,30),(110,40),(108,54),(82,48)),'o0'),(smooth((14,45),(28,37),(50,32),(66,33),(44,37),(24,44)),'o2')); q.s(line((18,51),(36,46),(60,43.5),(84,46),(102,51)),'o0',2)
def rain(q,c,y1=128,n=26):
    for i in range(n):
        x,y=q.rnd.uniform(-4,122),q.rnd.uniform(-4,y1); l=q.rnd.uniform(6,13); q.s(f'M{f(x)} {f(y)}l{f(-l*.36)} {f(l)}',c,1.7)
def f12():
    q=Pic('12-front','The skipper')
    q.r(0,0,120,128,'g0'); q.spray(0,0,120,128,'g1',lambda x,y:1-lin(34,82)(math.hypot(x-60,y-52))); rain(q,'g2',n=34)
    # back of the hat, coat
    q.p(smooth((24,46),(60,38),(96,46),(104,66),(100,82),(60,86),(20,82),(16,66)),'o0')
    q.shape('M-4 132C-2 104 18 92 40 86H80C102 92 122 104 124 132Z','o1',('M76 84C104 90 124 104 126 134H84Z','o0'),('M-4 128C0 106 18 95 36 90L40 94C22 100 10 112 8 132H-4Z','o2'))
    q.s('M28 106L20 130M92 106L100 130','o0',2)
    # face
    q.p(smooth((40,42),(60,40),(80,42),(83,58),(78,72),(60,78),(42,72),(37,58)),'r2'); q.p(smooth((70,40),(84,42),(86,62),(76,76),(70,70),(76,56)),'r1'); q.p('M36 42H84V50C70 47 50 47 36 50Z','r1')
    # beard
    B=smooth((36,56),(42,64),(50,66),(60,64),(70,66),(78,64),(84,56),(90,72),(87,92),(76,108),(66,120),(60,126),(54,120),(44,108),(33,92),(30,72))
    q.p(B,'b1'); q.spray(28,54,92,128,'b0',lambda x,y:lin(.55,1.1)(((x-60)/30+(y-86)/44)*.7+.35),B); 
    with q.clip(B):
        for x0,x1,x2,c in((38,40,50,'b2'),(46,49,55,'b2'),(56,57,59,'b2'),(68,67,64,'b1'),(77,77,70,'b1')): q.s(f'M{x0} 74C{x0} 88 {x1} 100 {x2} 114',c,2.2)
        for x0,x1,x2 in((42,44,53),(62,62,61),(73,72,67)): q.s(f'M{x0} 78C{x0} 92 {x1} 102 {x2} 116','b0',2)
    # moustache
    M='M60 65C54 60 44 62 38 72C34 78 29 77 27 74C29 84 40 86 48 82C54 80 58 76 60 73C62 76 66 80 72 82C80 86 91 84 93 74C91 77 86 78 82 72C76 62 66 60 60 65Z'
    q.s(M,'b0',3); q.shape(M,'b2'); q.spray(26,62,94,86,'b1',lambda x,y:lin(70,84)(y+(x-60)*.12),M); q.s('M36 78C44 82 54 78 60 71C66 78 76 82 84 78','b0',0.1)
    # eyes, nose
    for m in(-1,1): q.c(60+m*11,55,4.6,'w2'); q.c(60+m*10.4,55.6,2.5,'b0'); q.s(f'M{60+m*5.5} 50.5L{60+m*17} {48.5}','b0' if m>0 else 'b1',3.4)
    q.ball(60,61,6.4,'r'); q.c(42,64,3.4,'r1'); q.c(78,64,3.2,'r0')
    # pipe
    q.s('M69 80L84 86','r0',3.2); q.shape('M80 80H95V90C95 95 80 95 80 90Z','r1',(box(89,78,10,20),'r0'),(box(80,80,20,2.6),'r2'))
    for x,y,r in((119,24,13),(112,37,9.5),(118,46,7),(106,48,7.5),(103,57,6),(95,61,4.6),(94,69,4),(88,74,3.4)): q.ball(x,y,r,'w')
    souwester(q)
    for y in(112,124): q.c(0,0,.1,'o1')
    q.save()
def b12():
    q=Pic('12-behind','The actual skipper')
    q.r(0,0,120,128,'b0'); q.spray(0,0,120,90,'b1',lambda x,y:1-lin(36,80)(math.hypot(x-60,y-50))); rain(q,'b2',90,24)
    q.waves(84,3,44,6,'b1'); q.s(wave(84,3,44,6),'b2',2.4); q.waves(94,3,38,22,'b0'); q.s(wave(94,3,38,22),'b2',2)
    q.p(smooth((24,46),(60,38),(96,46),(104,62),(98,76),(60,80),(22,76),(16,62)),'o0')
    q.shape('M14 132C14 108 28 92 44 84H76C92 92 106 108 106 132Z','o1',('M74 82C96 92 110 108 110 134H82Z','o0'),('M12 130C14 108 28 94 42 87L45 91C32 99 24 112 24 132H12Z','o2'))
    # ears through the hat come later. head:
    H=smooth((60,40),(78,43),(88,56),(87,70),(78,81),(60,86),(42,81),(33,70),(32,56),(42,43))
    q.p(H,'w1'); q.spray(30,40,90,88,'w0',lambda x,y:lin(.8,1.3)(math.hypot((x-52)/30,(y-58)/26)),H); q.shape(H,'w1') if 0 else None
    with q.clip(H): q.p(smooth((62,38),(92,38),(94,62),(82,72),(68,66),(62,54)),'p1'); q.p(smooth((80,38),(94,40),(94,66),(84,70),(84,54)),'p0'); q.p('M30 42H90V49C72 46 48 46 30 49Z','p1'); q.p('M30 42H62V47C50 46 40 47 30 49Z','w0')
    for m in(-1,1):
        x=60+m*13.5; q.c(x,59,7.4,'p0' ,7); q.c(x,59,5.8,'b2' ,5.4); q.c(x-.6,60,2.1,'p0',4.6); q.p(f'M{x-7.4} 51H{x+7.4}V56.6H{x-7.4}Z','w1' if m<0 else 'p1'); q.s(f'M{x-7} 57H{x+7}','p0',2)
    for m in(-1,1): q.c(60+m*6,72.5,7.4,'w2',6)
    q.p('M55.4 66H64.6L60 71Z','r1'); q.s('M60 70V73.5M60 73.5C57.5 77 53 77 51 75M60 73.5C62.5 77 67 77 69 75','p0',1.9)
    for m in(-1,1):
        for a,b in((69,66),(73,74)): q.s(f'M{60+m*14} {a}L{60+m*35} {b}','w2',1.6)
    q.shape('M40 82C52 88 68 88 80 82L83 89C70 96 50 96 37 89Z','r1',('M66 80H86V96H68Z','r0'),('M38 83C44 86 48 87 54 88L52 90C46 90 42 88 37 86Z','r2'))
    souwester(q)
    for m in(-1,1):   # ears, through
        x=60+m*20; q.shape(poly((x-9,31),(x+m*5,9),(x+9,30)),'w1' if m<0 else 'p1',(poly((x+2,31),(x+m*5,9),(x+12,31)),'w0' if m<0 else 'p0')); q.p(poly((x-4,29),(x+m*3.4,16),(x+4.6,28.6)),'r2'); q.s(f'M{x-10} 32C{x-4} 30 {x+4} 29.4 {x+10} 30.6','o0',2)
    # wheel
    cx,cy=60,140; R=38
    for a in(-162,-126,-90,-54,-18):
        r=math.radians(a); c,s=math.cos(r),math.sin(r); q.s(f'M{f(cx+10*c)} {f(cy+10*s)}L{f(cx+(R+12)*c)} {f(cy+(R+12)*s)}','p0',5.4); q.s(f'M{f(cx+(R+6)*c)} {f(cy+(R+6)*s)}L{f(cx+(R+11)*c)} {f(cy+(R+11)*s)}','r1',5.4)
    q.a(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{C("p0")}" stroke-width="10"/><circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{C("r1")}" stroke-width="7"/>'); q.s(f'M{cx-R*.98} {cy-8}A{R+1.6} {R+1.6} 0 0 1 {cx} {cy-R-1.6}','r2',2.2); q.s(f'M{cx+5} {cy-R+2}A{R-1} {R-1} 0 0 1 {cx+R-1} {cy-4}','r0',3)
    for m in(-1,1):
        x,y=60+m*22,107; P=smooth((x-8,y-5),(x,y-8),(x+8,y-5),(x+8.6,y+4),(x+4,y+8),(x-4,y+8),(x-8.6,y+4)); q.c(x,y,10.4,'p0',9.8); q.shape(P,'w1',(smooth((x+2,y-9),(x+12,y-4),(x+8,y+12),(x+1,y+8),(x+5,y)),'w0'),(smooth((x-7,y-4),(x,y-7),(x-1,y-2),(x-6,y+2)),'w2')); q.s(f'M{x-2.8} {y+3}V{y+8}M{x+2.8} {y+3}V{y+8}','p0',1.5)
    q.save()
for n in list(globals()):
    if n[0] in'fb' and n[1:].isdigit(): globals()[n]()
