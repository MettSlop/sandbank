import math, random, os
PAL={'r':['#c2304f','#ff5470','#ff9fae'],'y':['#c98f1f','#ffc64a','#ffe79d'],'b':['#2b6fd6','#58a6ff','#b0d6ff'],'v':['#7a48d1','#aa7cff','#d8c2ff'],'g':['#1e9a6c','#46dd9c','#b2ffd9'],'w':['#9fa3b5','#e2e5f0','#ffffff']}
def k(s): return s if s[0]=='#' else PAL[s[0]][int(s[1])]
_n=[0]
def uid(): _n[0]+=1; return 'c%d'%_n[0]
def f(n): s='%.2f'%n; return s.rstrip('0').rstrip('.') if '.' in s else s
# ---- shapes as path data
def circ(x,y,r): return ell(x,y,r,r)
def ell(x,y,a,b,rot=0):
    t=math.radians(rot); dx,dy=a*math.cos(t),a*math.sin(t)
    return f'M{f(x-dx)} {f(y-dy)}A{f(a)} {f(b)} {rot} 1 1 {f(x+dx)} {f(y+dy)}A{f(a)} {f(b)} {rot} 1 1 {f(x-dx)} {f(y-dy)}Z'
def rect(x,y,w,h,r=0):
    if not r: return f'M{f(x)} {f(y)}h{f(w)}v{f(h)}h{f(-w)}Z'
    r=min(r,w/2,h/2); return f'M{f(x+r)} {f(y)}h{f(w-2*r)}a{f(r)} {f(r)} 0 0 1 {f(r)} {f(r)}v{f(h-2*r)}a{f(r)} {f(r)} 0 0 1 {f(-r)} {f(r)}h{f(2*r-w)}a{f(r)} {f(r)} 0 0 1 {f(-r)} {f(-r)}v{f(2*r-h)}a{f(r)} {f(r)} 0 0 1 {f(r)} {f(-r)}Z'
def poly(*p): return 'M'+'L'.join(f'{f(x)} {f(y)}' for x,y in p)+'Z'
def smooth(p,closed=True,t=.5):
    n=len(p); g=(lambda i:p[i%n]) if closed else (lambda i:p[max(0,min(n-1,i))]); d=f'M{f(p[0][0])} {f(p[0][1])}'
    for i in range(n if closed else n-1):
        a,b,c,e=g(i-1),g(i),g(i+1),g(i+2)
        d+=f'C{f(b[0]+(c[0]-a[0])*t/3)} {f(b[1]+(c[1]-a[1])*t/3)} {f(c[0]-(e[0]-b[0])*t/3)} {f(c[1]-(e[1]-b[1])*t/3)} {f(c[0])} {f(c[1])}'
    return d+('Z' if closed else '')
def blob(*p): return smooth(p,True,.55)
def curve(*p): return smooth(p,False,.55)
def star(x,y,r,q,n=4,rot=-90): return poly(*[(x+(r if i%2==0 else q)*math.cos(math.radians(rot+i*180/n)),y+(r if i%2==0 else q)*math.sin(math.radians(rot+i*180/n))) for i in range(2*n)])
def sector(x,y,r,a,b): 
    A,B=math.radians(a),math.radians(b); return f'M{f(x)} {f(y)}L{f(x+r*math.cos(A))} {f(y+r*math.sin(A))}A{f(r)} {f(r)} 0 {1 if b-a>180 else 0} 1 {f(x+r*math.cos(B))} {f(y+r*math.sin(B))}Z'
# ---- drawing
def P(d,c,rule=''): return f'<path fill="{k(c)}" d="{d}"'+(' fill-rule="evenodd"' if rule else '')+'/>'
def L(d,c,w,cap='round'): return f'<path fill="none" stroke="{k(c)}" stroke-width="{f(w)}" stroke-linecap="{cap}" stroke-linejoin="round" d="{d}"/>'
def ring(x,y,r,q): return circ(x,y,r)+circ(x,y,q)
def G(s,tr='',**a): return f'<g transform="{tr}">{s}</g>'
def at(s,x,y,sc=1,rot=0,flip=False): return G(s,f'translate({f(x)} {f(y)})'+(f' rotate({f(rot)})' if rot else '')+(f' scale({f(-sc if flip else sc)} {f(sc)})' if sc!=1 or flip else ''))
def clip(s,d,rule=''):
    i=uid(); return f'<clipPath id="{i}"><path d="{d}"'+(' clip-rule="evenodd"' if rule else '')+f'/></clipPath><g clip-path="url(#{i})">{s}</g>'
BIG='M-400-400h900v900h-900Z'
def inv(d,dx,dy,c): return f'<path fill="{k(c)}" fill-rule="evenodd" transform="translate({f(dx)} {f(dy)})" d="{BIG}{d}"/>'
def sh(d,c,s=3,h=1.6,a=(-1,-1),over='',t=(0,1,2)):
    """shape in colour family c, dark crescent s thick away from the light, light crescent h thick towards it"""
    o=P(d,c+str(t[1]))+over
    if h: o+=inv(d,-a[0]*h,-a[1]*h,c+str(t[2]))
    if s: o+=inv(d,a[0]*s,a[1]*s,c+str(t[0]))
    return clip(o,d)
def arm(d,c,w,tone=1): return L(d,c+'0',w)+G(L(d,c+str(tone),w*.62),f'translate({f(-w*.12)} {f(-w*.14)})')
def tones(draw,d,dx,dy):
    """draw(0) everywhere, draw(1) where the light falls: d moved by dx,dy"""
    i=uid(); return clip(draw(0)+f'<clipPath id="{i}"><path d="{d}" transform="translate({f(dx)} {f(dy)})"/></clipPath><g clip-path="url(#{i})">{draw(1)}</g>',d)
# ---- grain: soft transitions between the tones of one colour
def grain(c,fn,box=(0,0,120,128),n=.4,seed=1,base=None,tn=(0,1,2)):
    R=random.Random(seed); x0,y0,x1,y1=box; runs={0:'',1:'',2:''}; 
    for y in range(y0,y1):
        last=None; s=x0
        for x in range(x0,x1+1):
            if x<x1:
                v=fn(x+.5,y+.5); t=None if v is None else max(0,min(2,int(v+R.uniform(-n,n)*.5)))
            else: t=-1
            if t!=last:
                if last is not None and last!=-1 and x>s: runs[last]+=f'M{s} {y}h{x-s}v1h{s-x}z'
                last=t; s=x
    return ''.join(f'<path fill="{k(c+str(tn[t]))}" d="{d}"/>' for t,d in runs.items() if d)
def dust(c,n,box=(0,0,120,128),seed=3,size=(1,1,1,2)):
    R=random.Random(seed); d=''
    for _ in range(n): s=R.choice(size); x,y=R.randint(box[0],box[2]-1),R.randint(box[1],box[3]-1); d+=f'M{x} {y}h{s}v{s}h{-s}z'
    return P(d,c)
def spark(x,y,c='w2',r=5,q=1.5): return P(star(x,y,r,q),c)
def sky(c='v',t=0): return P(rect(-2,-2,124,132),c+str(t))
def halo(x,y,rs,c,tn): return ''.join(P(circ(x,y,r),c+str(t)) for r,t in zip(rs,tn))
def rays(x,y,n,c,off=0,r=200,frac=.5): return P(''.join(sector(x,y,r,off+i*360/n,off+(i+frac)*360/n) for i in range(n)),c)
# ---- letters, 3x5
FONT=dict(A='757 55',B='65656',C='74447',D='65556',E='74647',F='74644',G='74557',H='55755',I='72227',K='55655',L='44447',M='57755',N='65555',O='75557',P='75744',R='75655',S='74717',T='72222',U='55557',V='55552',W='55775',X='55255',Y='55722',Z='71247')
FONT['A']='75755';FONT['1']='26227';FONT['2']='71747';FONT['3']='71717';FONT['4']='55711';FONT['5']='74717';FONT['7']='71122';FONT['8']='75757';FONT['9']='75711';FONT['0']='75557';FONT['6']='74757';FONT['!']='22202';FONT['?']='71302';FONT['-']='00700';FONT[' ']='00000';FONT['%']='51245'
WIDE=dict(N=('1001','1101','1011','1001','1001'),M=('11111','10101','10101','10101','10001'),I=('1',)*5)
WIDE[' ']=('0',)*5
def text(s,x,y,p,c,gap=1,mid=True,py=None):
    py=py or p; g=[WIDE.get(ch) or [format(int(r),'03b') for r in FONT[ch]] for ch in s]; w=(sum(len(q[0])+gap for q in g)-gap)*p; x0=x-w/2 if mid else x; d=''
    for q in g:
        for r,row in enumerate(q):
            for i,v in enumerate(row):
                if v=='1': d+=rect(x0+i*p,y+r*py,p+.02,py+.02)
        x0+=(len(q[0])+gap)*p
    return P(d,c)
# ---- the cast
def crater(x,y,a,b,c='w',deep=None):
    o=ell(x,y,a,b); return P(ell(x-a*.05,y-b*.14,a*1.16,b*1.22),c+'2')+clip(P(o,c+'0')+P(ell(x+a*.28,y+b*.42,a,b),c+'1'),o)
def ground(pts,c='w',s=0,h=3): # hill line, left to right
    d=curve(*pts)+'L124 132L-4 132Z'; return P(d,c+'1')+clip(inv(d,0,h,c+'2'),d)
def astro(suit='w',vis='y',trim='r',la=(-15,-9),ra=(15,-9),look=0,tank=True,legs=((-5,-2),(5,-2)),lb=None,rb=None,panel=None,tilt=0):
    """40 high, feet on 0,0"""
    s=''
    if tank: s+=sh(rect(-11.5,-25,23,18,5),trim if suit!='w' else 'w',3,1.5,t=(0,1,2) if suit!='w' else (0,0,1))
    for (x,y),bx in zip(legs,(-4,4)): s+=arm(f'M{bx} -11L{f(x)} {f(y-2.5)}',suit,7.5)+sh(ell(x+look*.25,y-1.8,5,3.4),trim,2,1)
    def A(sx,h,b): m=b or ((sx+h[0])/2+(2.5 if sx>0 else -2.5),(-18+h[1])/2+2); return arm(f'M{sx} -18Q{f(m[0])} {f(m[1])} {f(h[0])} {f(h[1])}',suit,6.5)+sh(circ(h[0],h[1],3.9),trim,1.8,1)
    s+=A(-7,la,lb)
    s+=sh(rect(-9,-24,18,17,7),suit,3.5,2)
    s+=P(rect(-4+look*.3,-17,8,5,1),panel or trim+'1')
    s+=A(7,ra,rb)
    H=circ(0,-31,11.5); V=ell(look,-30.5,8.2,7); s2=sh(H,suit,3.2,2)+sh(V,vis,2.2,0)+clip(P(ell(look-3.2,-33,3,2.2,-25),vis+'2'),V)
    return s+(G(s2,f'rotate({tilt} 0 -24)') if tilt else s2)
def lander(door='b',flag='r',sign=None,open_=False,win='y'):
    """the branch: a safe on gold legs. 66 high, feet on 0,0"""
    s=''
    for a in (-1,1):
        s+=L(f'M{a*9} -15L{a*21} -1',"y0",4.5)+L(f'M{a*9-1} -16L{a*21-1} -2',"y1",2.6)+L(f'M{a*16} -17L{a*20} -3',"y0",2.5)+sh(ell(a*21.5,-.5,5.5,2.6),'y',1.5,1)
    s+=L('M0 -60V-69','y1',2.4)+P(poly((0,-72),(15,-68.5),(0,-63.5)),flag+'1')+P(poly((0,-67.5),(15,-68.5),(0,-63.5)),flag+'0')
    s+=sh(poly((-15,-20),(15,-20),(10,-11),(-10,-11)),'y',4,2)
    s+=sh(f'M-14 -49A14 12 0 0 1 14 -49Z','y',4,2.5)
    s+=sh(rect(-19,-50,38,31,3.5),'w',4,2)
    s+=sh(rect(-13.5,-46,27,24,2.5),door,2.4,0)+sh(rect(-10.5,-43.5,21,19,1.5),'w',2.5,1.2)
    w=''.join(L(f'M0 0L{f(8*math.cos(t))} {f(8*math.sin(t))}','y0',2.4) for t in [i*math.pi/3+.3 for i in range(6)])
    s+=at(w+P(ring(0,0,7,4),'y1','e')+P(circ(0,0,2.6),'y2'),0,-34)
    return s
def rocket(body='w',trim='r',win='b',flame=True,fl=1):
    """nose up, 62 long, centre 0,0; nose -32, nozzle 24"""
    s=''
    if flame:
        for w,l,c in ((11,38,'r1'),(8,29,'y1'),(4.5,18,'y2')): s+=P(f'M{-w} 22C{-w*1.3} {22+l*fl*.35} {-w*.3} {22+l*fl*.6} 0 {f(22+l*fl)}C{w*.3} {22+l*fl*.6} {w*1.3} {22+l*fl*.35} {w} 22Z',c)
    s+=P('M-11 4C-21 8 -23 18 -22 29C-18 23 -13 21 -9 20Z',trim+'1')+P('M11 4C21 8 23 18 22 29C18 23 13 21 9 20Z',trim+'0')
    s+=P(poly((-7,18),(7,18),(9,25),(-9,25)),'y0')+P(poly((-7,18),(0,18),(0,25),(-9,25)),'y1')
    B='M0 -33C9 -25 13 -14 13 -2C13 8 11 15 9 20H-9C-11 15 -13 8 -13 -2C-13 -14 -9 -25 0 -33Z'
    s+=sh(B,body,0,0,over=P('M3 -40H20V40H3C7 20 8 -20 3 -40Z',body+'0')+P('M-9 -40H-5C-9 -20 -9 10 -7 30H-20V-40Z',body+'2')+clip(P(rect(-20,-40,40,20.5),trim+'1')+P('M3 -40H20V-19.5H5Z',trim+'0')+P('M-20 -40H-5L-9 -19.5H-20Z',trim+'2'),B)+P(rect(-20,12,40,3.5),trim+'1')+P(rect(5,12,40,3.5),trim+'0'))
    s+=P(circ(0,-7,7.6),'y0')+P(circ(-.5,-7.5,6.8),'y1')+sh(circ(0,-7,5),win,2.4,0)+P(ell(-1.8,-9,1.9,1.4,-30),win+'2')
    return s
LAND=[blob((-26,-16),(-14,-24),(-2,-20),(2,-10),(-6,-4),(-12,4),(-18,0),(-28,-4)),blob((-8,4),(4,2),(10,10),(6,22),(-2,28),(-8,16)),blob((12,-26),(24,-20),(30,-8),(20,-6),(12,-12),(8,-20)),blob((18,8),(28,6),(30,16),(20,18))]
CLOUD=[rect(-30,-13,24,4,2)+rect(-20,-16,12,4,2),rect(4,-4,30,4,2)+rect(12,-7,12,4,2),rect(-22,12,22,4,2),rect(2,19,22,4,2)]
def planet(x,y,r,rot=0,dx=-.3,dy=-.22,clouds=True,rim=True):
    u=r/30; D=circ(0,0,30)
    def d(t): return P(D,'b'+str(t))+''.join(P(q,'g'+str(t)) for q in LAND)+(''.join(P(q,'w'+str(t*2)) for q in CLOUD) if clouds else '')
    return at(tones(d,D,dx*30,dy*30)+(clip(inv(D,2.2,2.2,'b2'),D) if rim else ''),x,y,u,rot)
def alien(la=(-20,-14),ra=(20,-14),lb=(-17,-24),rb=(17,-24),c='g',tie='r',eye='w',mouth='smile',look=(0,0),arms=4):
    """hammer-headed clerk's nightmare: wide flat head, eyes at the ends, four arms, a tie. 52 high, feet on 0,0"""
    s=''
    for a in (-1,1): s+=arm(f'M{a*5} -10L{a*6} -3',c,7)+sh(ell(a*7.5,-2,6,3),c,1.5,.8)
    def A(h,y): sx=-7 if h[0]<0 else 7; return arm(f'M{sx} {y}Q{f(h[0])} {f(y+5)} {f(h[0])} {f(h[1])}',c,5)+sh(circ(h[0],h[1],3.5),c,1.4,.8)
    if arms==4: s+=A(la,-15)+A(ra,-15)
    s+=A(lb,-23)+A(rb,-23)
    s+=sh(blob((-7,-34),(7,-34),(10,-20),(10,-8),(0,-5),(-10,-8),(-10,-20)),c,4,2)
    s+=P(poly((-3,-31),(3,-31),(2,-27),(4.5,-16),(0,-11),(-4.5,-16),(-2,-27)),tie+'1')+P(poly((0,-31),(3,-31),(2,-27),(4.5,-16),(0,-11)),tie+'0')
    s+=L('M0 -46V-54',c+'0',3)+sh(circ(0,-56,3.4),'y',1.4,.8)
    s+=sh(blob((-22,-46),(-12,-48),(0,-50),(12,-48),(22,-46),(24,-39),(16,-34),(0,-31),(-16,-34),(-24,-39)),c,4,2)
    for a in (-1,1): s+=sh(circ(a*16,-42,6.2),eye,1.6,0)+P(circ(a*16+look[0]+a*.2,-42+look[1],3.1),'v0')
    s+={'smile':L('M-5 -38Q0 -34 5 -38',c+'0',2.4),'o':P(ell(0,-37,3,2.6),c+'0'),'flat':L('M-5 -37H5',c+'0',2.4),'sad':L('M-5 -36Q0 -40 5 -36',c+'0',2.4),'tongue':L('M-5 -38.5Q0 -34.5 6 -38.5',c+'0',2.4)+P(ell(5,-35.5,2.6,3.4),'r1')}[mouth]
    return s
def claw(x,y,r,rot,c='r'):
    d=f'M0 9C-9 8 -11 -2 -7 -12C-5 -8 -3 -5 0 -4C2 -8 5 -12 9 -13C12 -4 10 8 0 9Z'
    return at(sh(d,c,3,1.6),x,y,r,rot)
def crab(la=(-27,-30,-15),ra=(27,-30,15),visor='g',tie='b',look=(0,0),mouth='big',c='r',cuff='w',iris=True):
    """Pinch. 52 high, feet on 0,0; la/ra = claw x,y,rot"""
    s=''
    for a in (-1,1):
        for x,y,z in ((19,-9,0),(24,-12,-3),(26,-16,-7)): s+=L(f'M{a*12} -12Q{a*(x-1)} {y-5} {a*x} {z-1}',c+'0',3.6)
    for (x,y,r),a in ((la,-1),(ra,1)):
        q=math.radians(r); bx,by=x-math.sin(q)*9,y-5+math.cos(q)*9
        s+=arm(f'M{a*14} -18Q{f(a*24)} {f((by-16)/2+4)} {f(bx)} {f(by+1)}',c,5.5)+claw(x,y-5,.85,r,c)+at(P(rect(-4.4,-2.2,8.8,4.4,1),cuff+'2')+P(rect(1.6,-2.2,2.8,4.4,1),cuff+'0'),bx,by,1,r)
    for a in (-1,1): s+=L(f'M{a*6} -26L{a*7.5} -36',c+'0',5)
    B=blob((0,-32),(13,-29),(20,-18),(15,-7),(0,-3),(-15,-7),(-20,-18),(-13,-29))
    s+=sh(B,c,5,2.5,over=P(ell(0,0,13,8),c+'2'))
    s+={'big':P('M-8 -20Q0 -18 8 -20Q6 -11 0 -11Q-6 -11 -8 -20Z','v0')+P(ell(0,-12.6,3.6,1.8),c+'2'),'small':L('M-5 -18Q0 -14 5 -18','v0',2.4),'o':P(ell(0,-17,3.4,3.8),'v0')}[mouth]
    s+=P(poly((0,-6.5),(-8,-10.5),(-8,-2.5)),tie+'1')+P(poly((0,-6.5),(8,-10.5),(8,-2.5)),tie+'0')+P(circ(0,-6.5,2.2),tie+'0')
    for a in (-1,1): s+=P(circ(a*7.5,-39,7.6),c+'0')+sh(circ(a*7.5,-39,6.6),'w',1.8,0)+(P(circ(a*7.5+look[0],-38.5+look[1],4.3),'y0')+P(circ(a*7.5+look[0],-38.5+look[1],3),'v0') if iris else P(circ(a*7.5+look[0],-38.5+look[1],3.9),'v0'))+P(circ(a*7.5+look[0]-1.3,-40+look[1],1.3),'w2')
    if visor: s+=sh('M-16 -43C-13 -54 13 -54 16 -43C8 -46 -8 -46 -16 -43Z',visor,2.5,1.5)+L('M-15 -43.6C-8 -46.6 8 -46.6 15 -43.6','y1',1.8)
    return s
OUT='/home/user/sandbank/tools/pics/moon'
def save(name,title,body):
    os.makedirs(OUT,exist_ok=True)
    open(f'{OUT}/{name}.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 128" shape-rendering="crispEdges"><title>{title}</title>\n{body}\n</svg>\n')
