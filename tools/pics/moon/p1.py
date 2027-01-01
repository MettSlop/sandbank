from lib import *
# 01 ------------------------------------------------------------
s=sky('v',0)+P(circ(84,36,62),'v1')+P(circ(84,36,45),'v2')+dust('v2',26,(0,0,40,60),4)+planet(84,36,30,-18)
s+=ground([(-4,90),(18,85),(46,87),(84,95),(124,88)])
s+=P(ell(70,110,38,5,4),'w0')
s+=crater(104,104,11,4)+crater(12,99,8,3)+crater(98,121,15,5)
s+=P('M34 106H52C55 114 64 121 76 130H8C22 121 31 114 34 106Z','r1')+P('M34 106H38C36 115 28 122 16 130H8C22 121 31 114 34 106Z','r2')+P('M52 106C55 114 64 121 76 130H68C57 121 50 114 48 106Z','r0')
s+=at(lander(),43,108,1.12)
s+=spark(16,20,'w2',6,1.8)+spark(9,54,'w2',5,1.6)
save('01-front','Now Open',s)
# ---- the queue goes all the way round
s=sky('b',0)+P(circ(60,66,60),'b1')+P(circ(60,66,46),'b2')+dust('b2',20,(0,0,120,128),9)
M=circ(60,66,34)
i=0; cols=['r','y','g']*4; N=12
for j in range(1,N+1):
    a=360/(N+1.35)*(j+.17); c=cols[j-1]; 
    s+=G(at(astro(c,trim='w',look=-3,la=(-12,-8),ra=(11,-9),vis='y' if c!='y' else 'r'),0,-33,.49),f'translate(60 66) rotate({f(a)})')
s+=sh(M,'w',9,3,over=''.join(crater(*q) for q in ((48,54,8,6),(70,60,5,4),(74,80,9,7),(50,80,11,8),(62,44,5,3.4),(36,66,5,4),(62,93,6,4))))
s+=G(at(lander(),0,-33,.5),'translate(60 66)')
save('01-behind','Back of the Queue',s)
# 02 ------------------------------------------------------------
s=sky('r',1)+rays(60,62,20,'r0',4)+P(circ(60,58,57),'r2')
D='M18 98V56C18 30 36 14 60 14C84 14 102 30 102 56V98Z'
s+=sh(D,'b',7,0,over=P('M26 100V56C26 36 36 24 48 20C40 32 36 44 36 60V100Z','b2'))
s+=sh(circ(60,11,6),'y',2.5,1.5)
# cheese
s0=s;s=''
top=poly((28,62),(70,46),(95,60)); fr=poly((28,62),(95,60),(95,90),(28,90))
s+=sh(fr,'y',0,0,over=''.join(P(circ(*q),'y0')+clip(P(circ(q[0]+2,q[1]+2,q[2]),'v0'),circ(*q)) for q in ((45,75,7),(68,82,5),(82,70,6.5),(33,88,5),(62,66,3.6)))+P(rect(20,62,80,2.6),'y2'))
s+=clip(P(top,'y2')+P(ell(66,56,8,3),'y1')+P(ell(80,58,5,2),'y1')+P(ell(50,60,5,2),'y1'),top)
s=s0+G(s,'translate(60 92) scale(1.02 1.22) translate(-61 -91)')
s+=P('M84 22C95 30 97 42 97 54V92H92V54C92 42 90 32 84 22Z','b2')
# plinth
s+=sh(rect(12,92,96,9,3),'y',3,2.4)+sh(poly((20,101),(100,101),(106,130),(14,130)),'v',8,4)+sh(rect(28,105,64,19,3),'w',2.5,2)+text('LUNCH',60,108,2.9,'v0',py=2.5)
save('02-front','Solid Assets',s)
# ---- the moon is short one octant
s=sky('v',0)+P(circ(42,86,74),'v1')+P(circ(42,86,53),'v2')+dust('v2',30,(0,0,120,40),seed=12)
cx,cy,R=42,86,40
e=math.radians(33); az=math.radians(28)
X=(math.cos(az)*R,math.sin(az)*math.sin(e)*R); Y=(-math.sin(az)*R,math.cos(az)*math.sin(e)*R); Z=(0,-math.cos(e)*R)
def face(A,B): return 'M%s %sL'%(f(cx),f(cy))+'L'.join(f'{f(cx+math.cos(t)*A[0]+math.sin(t)*B[0])} {f(cy+math.cos(t)*A[1]+math.sin(t)*B[1])}' for t in [i*math.pi/2/20 for i in range(21)])+'Z'
def on(A,B,u,v,r): # round hole lying in a face
    return 'M'+'L'.join(f'{f(cx+(u+r*math.cos(t))*A[0]+(v+r*math.sin(t))*B[0])} {f(cy+(u+r*math.cos(t))*A[1]+(v+r*math.sin(t))*B[1])}' for t in [i*math.pi/10 for i in range(20)])+'Z'
s+=sh(circ(cx,cy,R),'w',10,3,over=''.join(crater(*q) for q in ((17,71,6,7),(11,92,4.5,7),(28,109,8,5.5),(30,56,7,4.4),(60,115,8,4))))
s+=P(face(Y,Z),'y1')+P(face(X,Z),'y2')+P(face(X,Y),'y0')
for A,B,h,c in ((Y,Z,((.4,.35,.14),(.3,.72,.1),(.72,.3,.1)),'y0'),(X,Z,((.3,.3,.12),(.62,.45,.15),(.3,.7,.1),(.8,.15,.07)),'y1'),(X,Y,((.35,.4,.13),(.72,.3,.1)),'y1')):
    for u,v,r in h: s+=P(on(A,B,u,v,r),c)
s+=L(f'M{cx} {cy}L{cx+Z[0]} {cy+Z[1]}','y0',1.6,'butt')
# the thief and the slice
s+=L('M101 24Q104 38 100 56','r0',3)
sl=poly((-20,4),(14,-10),(19,1)); s+=at(P(poly((-20,4),(19,1),(19,15),(-20,16)),'y1')+P(sl,'y2')+P(poly((14,-10),(19,1),(19,15),(23,11),(23,0),(18,-11)),'w1')+P(circ(-8,10,3.6),'y0')+P(circ(8,8,4.4),'y0')+P(ell(7,-2,4,1.8),'y1'),98,62,.94,7)
s+=at(rocket('g','r','y',True,.8),94,23,.9,54)
save('02-behind','Large Withdrawal',s)
# 03 ------------------------------------------------------------
s=sky('b',0)
s+=P('M46 58L72 78L40 168L-40 110Z','b1')+P('M46 58L62 71L4 150L-40 100Z','b2')
s+=dust('b2',18,(60,60,120,128),5)
s+=at(L('M-25 7A26 6 0 0 1 25 -7','y0',4)+sh(circ(0,0,17),'v',7,2.5,over=P(rect(-20,-5,40,5),'v2')+P(rect(-20,6,40,4),'v0'))+L('M-25 7C-20 14 22 2 25 -7','y1',4),25,27)
s+=''.join(sh(circ(*q),'w',4,2) for q in ((4,122,20),(28,128,17),(10,104,13),(30,108,11),(46,122,11),(56,128,9),(24,96,7)))
s+=at(rocket('w','r','v',True,1.15),75,48,1.28,38)
s+=spark(104,92,'w2',7,2)+spark(50,12,'w2',5.5,1.7)+spark(92,112,'y2',5,1.6)
save('03-front','Express Transfer',s)
# ---- 
s=sky('y',1)+rays(58,88,18,'y2',0)+P(circ(58,88,44),'y2')+P(circ(58,88,34),'y1')
s+=ground([(-4,94),(20,86),(60,90),(96,84),(124,90)])
s+=P(ell(84,102,40,6,-3),'v2')+P(ell(54,101,24,8),'w0')+P(ell(56,103,20,6),'v0')
s+=at(rocket('w','r','v',False),52,70,1.3,194)
s+=P(ell(50,111,34,7),'w0')+''.join(sh(blob(*[(x+r*1.15*math.cos(i*1.05+x),y+r*.8*math.sin(i*1.05+x)) for i in range(6)]),'w',r*.45,1.5) for x,y,r in ((20,109,6),(74,109,7),(30,112,7),(63,113,7),(40,114,8),(52,115,8)))
s+=crater(20,123,13,3.6)
s+=''.join(sh(circ(*q),'w',3,1.5) for q in ((31,24,8),(20,17,6),(11,10,4.6),(4,4,3.4)))
s+=at(astro('g','y','r',la=(-15,-15),ra=(13,-26),look=-3,tilt=-6),98,112,.95)+at(P(rect(-8,-10,16,20,1.5),'v0')+P(rect(-5.5,-6.5,11,14),'w2')+P(rect(-3.5,-3,7,2.4),'v1')+P(rect(-3.5,2,7,2.4),'v1')+P(rect(-4,-12,8,4,1),'y0'),82,96,1,-12)
save('03-behind','Transfer Received',s)
