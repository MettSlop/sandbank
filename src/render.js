// Draws the inside of the vault: the sand picture, loose sand, brass, treasures, light and glass. WebGL2, one canvas.
//   Sand has no outlines anywhere. Its shape comes from heights that are blurred at several sizes and lit softly; its grain is fine noise, finer than a grain.
//   The picture and the wall behind it are drawn once into a texture as big as the canvas; rubbing redraws only the tiles that changed.
//   Every frame: small passes at grain size (colour, falling sand, blurs, shape, glow)  ->  one full pass  ->  treasures  ->  glass.
import { GW, GH, PH, LIMIT, WALL, THING, WORLDS, THINGS } from './data.js';

const SOLID = 10; // in sim.a: the picture whose turn it is
const N = GW * GH, NP = GW * PH, TILE = 16, TX = GW / TILE, TY = GH / TILE;
const U = GW / 120;                   // grains per unit: wall, brass and glass are drawn on a 120 wide sheet
const lin = (v) => Math.pow(v, 2.2);
const rgb = (hex) => [1, 3, 5].map((i) => lin(parseInt(hex.substr(i, 2), 16) / 255));
const SILT_RGB = ['#4d5156', '#74797e', '#969ba0'];

// How each world is lit. sun = where the light comes from, hard = how dark the deep gets, water = moving light ripples, spark = glints
const MOOD = {
  beach: { sun: [-0.5, -0.75], tint: '#fff3dc', sky: '#d3dcff', hard: 0.78, water: 0, spark: 0.5 },
  harbour: { sun: [-0.62, -0.62], tint: '#ffeadf', sky: '#d6ccff', hard: 0.78, water: 0, spark: 0.5 },
  desert: { sun: [-0.35, -0.88], tint: '#fff3d6', sky: '#ffdcc4', hard: 0.78, water: 0, spark: 0.5 },
  deepsea: { sun: [-0.22, -0.9], tint: '#effffb', sky: '#b8e2ff', hard: 0.78, water: 1, spark: 1 },
  moon: { sun: [-0.66, -0.62], tint: '#ffffff', sky: '#c3ccf5', hard: 0.86, water: 0, spark: 1.4 },
};

// ---------------------------------------------------------------- shaders
// g = units (120 wide), r = grains
const HEAD = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
const vec2 G=vec2(${GW / U}.,${GH / U}.),R=vec2(${GW}.,${GH}.); const float PH=${PH / U}.,PR=${PH}.;
float sat(float x){return clamp(x,0.,1.);}
`;
const FULL = `#version 300 es
uniform float uFlip; out vec2 vUv;
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);vUv=p;gl_Position=vec4(p.x*2.-1.,(1.-p.y*2.)*uFlip,0.,1.);}`;

const SAND = `
uniform vec3 uPal[27]; uniform vec3 uSun,uTint,uSky; uniform float uHard,uT,uPx,uSpark; uniform sampler2D uNoise,uFine;
vec2 rnd2(float v){return fract(v*vec2(.7548777,.5698403)+.13);}
// The texture of sand, r in grains, about one and a half pixels a dot: x = height, yz = which way a dot faces, w = random
vec4 fine(vec2 r){return texture(uFine,r*max(1.,uPx*${1 / 1.5 / U})/256.);}
// v: dark 0-79, main 80-175, light 176-255. calm = how far the three tones move together
vec3 tone(int c,float v,float calm){
  int k=(c-1)*3,t=v<79.5?0:v<175.5?1:2; return mix(uPal[k+t],uPal[k+1],calm)*(.965+.07*fract(v*.6180339));
}
// Dry sand in soft light. sl = slope of its surface, lit 0..1, thin 0..1 = light gets through, F = fine()
vec3 sand(vec3 a,vec2 sl,float lit,float thin,float wet,vec3 glow,vec4 F){
  vec3 L=normalize(vec3(uSun.xy,1.)),h=normalize(L+vec3(0,0,1)),n=normalize(vec3(sl,1.)),m=normalize(vec3(sl+(F.yz-.5)*mix(.78,.36,wet),1.));
  lit=mix(1.,lit,uHard); float d=mix(dot(n,L),dot(m,L),.6)/L.z;
  a*=1.+(F.x-.5)*.28+(F.w-.5)*.20; a*=1.+.42*smoothstep(.91,1.,F.w)-.42*smoothstep(.09,.0,F.w);
  a=mix(a,pow(a,vec3(1.32))*.52,wet);
  vec3 b=a*mix(vec3(1),a/max(a.r,max(a.g,max(a.b,.01))),.45),o=a*uTint*max(d,0.)*lit*.86+b*uSky*(.18-.07*n.y)*(.8+.2*lit);   // light from the sun, and light that has been around between the grains
  o+=a*vec3(1.1,.94,.78)*thin*.30;                                                     // light through thin edges
  o+=mix(a,vec3(1),.22)*(1.-n.z)*.30*(.35+.65*lit);                                    // velvet
  o+=uTint*pow(sat(dot(m,h)),18.)*.022*lit*(1.-wet);
  o+=mix(uTint,uSky,.3)*(pow(sat(dot(m,h)),120.)*.20+pow(sat(dot(n,h)),30.)*.05)*wet*(.3+.7*lit);
  return o+a*glow;
}
// a few flat facets, slowly turning through the light
float glint(vec4 F,vec2 r){return smoothstep(.86,.97,F.w)*pow(.5+.5*sin(uT*(.5+F.x)+F.y*50.+r.x*.11+r.y*.07),48.)*uSpark;}
vec3 film(vec3 c){c=max(c,0.);vec3 k=max(c-.76,0.);c=min(c,.76)+.24*(1.-exp(-k/.36));return pow(c,vec3(1./2.2));}
`;

const ENV = `
vec3 env(vec3 r){ // a warm room for the brass to look at
  float y=-r.y; vec3 c=mix(vec3(.10,.055,.05),vec3(.30,.20,.16),smoothstep(-1.,-.1,y));
  c=mix(c,vec3(.95,.86,.74),smoothstep(-.06,.34,y)); c=mix(c,vec3(.62,.60,.66),smoothstep(.45,1.,y));
  c+=vec3(2.6,2.3,1.9)*smoothstep(.34,.12,length(r.xy-vec2(-.52,-.62)));
  return c+vec3(.5,.42,.36)*smoothstep(.16,.02,abs(r.x-.72));
}
`;

// Back wall, baked once per size and world. rgb = sqrt of light, a = brass inlay that catches the glow
const BACK = HEAD + `
uniform vec3 uTop,uBot,uGlow; uniform float uPx; uniform sampler2D uNoise; in vec2 vUv; out vec4 o;
float line(float d,float w){return sat((w-abs(d))*uPx+.5);}
void main(){
  vec2 g=vUv*G;
  vec3 n=texture(uNoise,g/90.).xyz; float fine=texture(uNoise,g/13.).w;
  vec3 col=mix(uTop,uBot,smoothstep(0.,1.,vUv.y));
  // art deco fans, pressed into the wall and inlaid with brass
  float R=15.,inl=0.,tonal=0.; float row=floor(g.y/7.5);
  for(float k=3.;k>=0.;k--){
    float j=row+k; vec2 m=vec2((floor((g.x-mod(j,2.)*R)/(2.*R))+.5)*2.*R+mod(j,2.)*R,j*7.5+7.5),q=g-m; float l=length(q);
    if(l>R||q.y>0.)continue; float t=atan(q.x,-q.y),st=3.14159/10.,ry=abs(fract(t/st)-.5)*st*l;
    inl=line(l-R+.34,.2)+.7*line(l-R*.80,.11)+.7*line(l-R*.44,.11)+.5*sat((.09-(.5*st*l-ry))*uPx+.5)*step(R*.44,l)*step(l,R*.8);
    tonal=.16*(l/R-.5)+(l>R*.8?.10:l>R*.44?.05*(mod(floor(t/st),2.)*2.-1.):-.06)-.10*smoothstep(.72,1.,l/R)*step(l,R*.97); break;
  }
  col*=1.+tonal*1.5; col*=.84+.34*n.x; col*=.965+.07*fine;
  // light falling in from the top left
  float shaft=smoothstep(.95,.0,abs((vUv.x-.34)+(vUv.y)*-.28)*1.9)*smoothstep(1.05,.0,vUv.y);
  col+=uGlow*(.022*shaft+.008*smoothstep(.5,0.,vUv.y));
  // the frame is thick: its shadow falls on the wall
  vec2 e=min(g,G-g); float edge=min(e.x,e.y);
  col*=.32+.68*smoothstep(-2.,15.,edge); col*=.55+.45*smoothstep(0.,26.,g.y);
  inl=sat(inl)*(.6+.8*n.x); col+=mix(uGlow,vec3(.9,.6,.25),.6)*inl*.030*smoothstep(-6.,30.,edge);
  o=vec4(sqrt(col)+(fine-.5)/170.,inl);
}`;

// Glass, baked: r = polished edges, g = window reflections, b = wipe marks, a = shade
const PANE = HEAD + `
uniform float uPx; uniform sampler2D uNoise; in vec2 vUv; out vec4 o;
float line(float d,float w){return sat((w-abs(d))*uPx+.5);}
float soft(float d,float w){return exp(-d*d/(w*w));}
void main(){
  vec2 g=vUv*G,q=abs(g-G*.5)-G*.5+3.; float d=-(length(max(q,0.))+min(max(q.x,q.y),0.)-3.);
  vec3 n=texture(uNoise,g/70.).xyz; float wn=texture(uNoise,vec2(g.x/40.,g.y/170.)).x;
  vec2 a=(g-G*.5)/(G*.5);
  float left=sat(.5-a.x*.5),top=sat(.5-a.y*.5);
  float rim=soft(d-.55,.3)*(.3+.9*left*left+.5*top)*(.7+.5*wn)+soft(d-2.1,.22)*(.14+.34*(1.-left))*(.5+wn);
  rim+=.13*smoothstep(3.6,0.,d);
  float shade=.55*smoothstep(1.1,0.,d)+.22*soft(d-2.9,.9);
  // two tall windows somewhere behind you
  float s=g.x+g.y*.46; float w=smoothstep(28.,30.,s)*smoothstep(58.,56.,s)+.7*smoothstep(62.,63.5,s)*smoothstep(71.,69.5,s);
  w+=.55*smoothstep(168.,170.,s)*smoothstep(186.,184.,s);
  w*=.35+.65*smoothstep(1.,.1,vUv.y); w*=smoothstep(2.4,4.5,d);
  float wipe=smoothstep(.52,.9,texture(uNoise,vec2(length(g-vec2(150.,210.))/34.,atan(g.y-210.,g.x-150.)*.5)).x);
  o=vec4(rim,w,wipe*.6,shade);
}`;

// ---- loose sand, at grain size
// The sim's bytes become colours: A = sand that lies still or moves as a mass, B = sand in the air, F = wet, glowing, solid things
// oS: r = everything solid (loose, packed, brass), g = packed. It all lies in one plane, so it gets one shape and one light
const WAVE = `
uniform vec4 uOpen; // where the light spreads from, how far it is, which picture is in front
float wave(sampler2D n,vec2 g){return uOpen.z*1.6-length(g-uOpen.xy)/150.-(texture(n,g/90.).x-.5)*.16;}
float waits(float layer,float k){return layer>uOpen.w+.5?1.:layer>uOpen.w-.5&&uOpen.z<1.?1.-smoothstep(0.,.26,k):0.;}
`;
const MIX = HEAD + WAVE + `
uniform sampler2D uC,uV,uW,uF,uS,uNoise; uniform vec3 uPal[27]; layout(location=0) out vec4 oA; layout(location=1) out vec4 oB; layout(location=2) out vec4 oF; layout(location=3) out vec4 oS;
int at(ivec2 p){return int(texelFetch(uC,p,0).r*255.+.5);}
void main(){
  ivec2 p=ivec2(gl_FragCoord.xy); int c=at(p); oA=oB=oF=vec4(0); float packed=c==10?1.-waits(uOpen.w,uOpen.z<1.?wave(uNoise,gl_FragCoord.xy/${U}.):1.):0.;
  oS=vec4(c==8?1.:packed,packed,0,1); if(c==0||c>7)return;
  float v=texelFetch(uV,p,0).r*255.,s=texelFetch(uS,p,0).r*255.,n=0.; for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){ivec2 k=p+ivec2(i,j);if(k.x<0||k.x>=int(R.x)||k.y>=int(R.y)||at(k)>0)n+=.04;}
  bool fly=s>127.,free=fly||(p.y<int(R.y)-1&&at(p+ivec2(0,1))==0); if(fly)s-=128.; float air=max(fly?smoothstep(3.,15.,s):0.,s>4.||free?1.-smoothstep(.45,.8,n):0.); // s: 128 = in the air, plus half its speed
  int k=(c-1)*3,t=v<79.5?0:v<175.5?1:2; vec3 a=sqrt(mix(uPal[k+t],uPal[k+1],mix(mix(.10,.55,smoothstep(PR,PR+30.,float(p.y))),.3,air))*(.965+.07*fract(v*.6180339))); // sand in a heap has been stirred: its tones lie closer together. On a ledge of the picture it keeps them
  float gl=texelFetch(uF,p,0).r; oA=vec4(a,1)*(1.-air); oB=vec4(a,1)*air; oS.r=1.-air;
  oF=vec4((texelFetch(uW,p,0).r>0.?1.:0.)*(1.-air),gl*(1.-air),gl,v/255.); // b: glow, also in the air
}`;
const BLUR = HEAD + `
uniform sampler2D uA,uB; uniform vec2 uDir; uniform float uKeep; in vec2 vUv; out vec4 o;
void main(){
  vec4 s=texture(uA,vUv)*.1964;
  s+=(texture(uA,vUv+uDir*1.41)+texture(uA,vUv-uDir*1.41))*.2969;
  s+=(texture(uA,vUv+uDir*3.29)+texture(uA,vUv-uDir*3.29))*.0945;
  s+=(texture(uA,vUv+uDir*5.18)+texture(uA,vUv-uDir*5.18))*.0104;
  if(uKeep>0.)s=max(s,texture(uB,vUv)*uKeep-.0006);
  o=s;
}`;
// Falling sand becomes a curtain: smeared along its way, and a little of the last frame stays
const CURTAIN = HEAD + `
uniform sampler2D uA,uB; uniform float uKeep; in vec2 vUv; out vec4 o;
void main(){ vec4 s=vec4(0); float W=0.; for(int i=-4;i<=4;i++){float f=float(i),w=exp(-f*f/9.);s+=w*texture(uA,vUv+vec2(0,f*2.6)/R);W+=w;} o=max(s/W,mix(s/W,texture(uB,vUv-vec2(0,2.)/R),uKeep)-.002); }`;
// Shape of all the sand from four blurs: xy slope, z light, w how full, softly
const SHAPE = HEAD + `
uniform sampler2D uQ0,uQ1,uQ2,uQ3; uniform vec3 uSun; in vec2 vUv; out vec4 o;
vec2 slope(sampler2D t,float d){vec2 e=d/R;return vec2(texture(t,vUv-vec2(e.x,0)).r-texture(t,vUv+vec2(e.x,0)).r,texture(t,vUv-vec2(0,e.y)).r-texture(t,vUv+vec2(0,e.y)).r);}
void main(){
  vec2 n=slope(uQ0,1.)*.45+slope(uQ1,2.)*1.1+slope(uQ2,4.)*1.8+slope(uQ3,8.)*2.6; vec2 l=uSun.xy/R;
  float u=.28*texture(uQ1,vUv+l*7.).r+.32*texture(uQ2,vUv+l*20.).r+.40*texture(uQ3,vUv+l*46.).r;
  o=vec4(n,1.-.86*pow(u,1.5),texture(uQ1,vUv).r);
}`;
// What shines: sand on its way by magic. And a little colour bouncing off the rest
const SHINE = HEAD + `
uniform sampler2D uA,uB,uM; in vec2 vUv; out vec4 o;
void main(){ vec3 s=vec3(0); for(int j=0;j<2;j++)for(int i=0;i<2;i++){vec2 u=vUv+(vec2(i,j)*2.-1.)/R;vec4 a=texture(uA,u)+texture(uB,u),m=texture(uM,u);vec3 c=a.rgb/max(a.a,.01);s+=c*c*a.a*(m.b*1.5+.05);} o=vec4(s*.25,1); }`;

// ---- the picture
// colour and height of every grain of it. Height: bare wall 0, every picture in front of it one higher
const PICA = HEAD + `
uniform sampler2D uPic; uniform vec3 uPal[27]; uniform float uLayers,uFront; layout(location=0) out vec4 o; layout(location=1) out vec4 o1; layout(location=2) out vec4 o2;
void main(){
  vec4 t=texelFetch(uPic,ivec2(gl_FragCoord.xy),0); int b=int(t.r*255.+.5),c=b&15; if(c==0){o=o1=o2=vec4(0);return;}
  float v=t.g*255.; int k=(c-1)*3+(v<79.5?0:v<175.5?1:2); vec3 a=uPal[k]*(.975+.05*fract(v*.6180339));
  o=vec4(sqrt(a),1); o2=o*step(uFront+.5,t.b*255.); o1=vec4((uLayers-t.b*255.+.6)/6.,sqrt(dot(a,vec3(.3,.5,.2))),(b&16)>0?1.:0.,1);
}`;
const TILE_V = HEAD + `
layout(location=0) in vec2 aT; out vec2 vUv;
void main(){vUv=(aT+vec2(gl_VertexID&1,gl_VertexID>>1))*${TILE}./R;gl_Position=vec4(vUv*2.-1.,0.,1.);}`;
// The still part of the scene: wall and pictures, packed smooth. Their big shape and light come later. o = sqrt(light/2) and the colour it is, o1 = slope, wet or brass, height
const ART = HEAD + SAND + `
uniform sampler2D uPic,uPA,uP0,uP1,uBack; uniform float uLayers; in vec2 vUv; layout(location=0) out vec4 o; layout(location=1) out vec4 o1;
vec4 pic(sampler2D t,vec2 r){return texture(t,r/vec2(R.x,PR));}
vec4 cell(vec2 r){return texelFetch(uPic,clamp(ivec2(r),ivec2(0),ivec2(R.x,PR)-1),0);}
void main(){
  vec2 r=vUv*R; vec4 F=fine(r),bk=texture(uBack,vUv); vec3 M=texture(uNoise,r/44.).xyz-.5,B=texture(uNoise,r/170.).xyz-.5,C=texture(uNoise,r/17.).xyz-.5;
  // an open edge crumbles, elsewhere colours meet grain by grain
  float br=max(sat(abs(pic(uP0,r).r-pic(uP1,r).r)*9.),smoothstep(PR-7.,PR-2.,r.y)); vec2 q=r+(F.yz-.5)*(1.3+2.6*br)+M.yz*(.9+3.*br)+C.yz*3.4*br; float in1=step(q.y,PR);
  vec4 A=pic(uPA,q)*in1,H=pic(uP1,q)*in1,t=cell(q)*in1; float al=smoothstep(.28,.72,A.a),on=step(.5,A.a); int id=int(t.r*255.+.5)&15;
  if(br>.1&&on>.5)A=texelFetch(uPA,ivec2(q),0);
  else{ vec2 k=r+(F.yz-.5)*3.4+M.zy*1.6; vec4 b=cell(k); if(al>0.&&(int(b.r*255.+.5)&15)==id&&b.b==t.b&&k.y<PR)A=pic(uPA,k); } // tones of one colour melt into each other, grain by grain
  vec3 col=bk.rgb*bk.rgb*(1.-.45*exp(-max(r.y-PR,0.)/9.)*step(PR,r.y)); vec2 sl=vec2(0); float wet=0.;
  if(al>0.){
    wet=step(.5,H.b/max(H.a,.01)); vec2 dx=vec2(1,0),dy=vec2(0,1);
    sl=vec2(pic(uP0,r-dx).g-pic(uP0,r+dx).g,pic(uP0,r-dy).g-pic(uP0,r+dy).g)*.14+M.yz*.09+B.yz*.38; sl/=1.+.35*length(sl); // a low relief where tones meet, and never quite flat
    vec3 a=A.rgb/max(A.a,.01); a*=a; float e=min(min(r.x,R.x-r.x),r.y); col=mix(col,sand(a,sl,.80+.20*smoothstep(0.,12.,e),0.,wet,vec3(0),F)*(1.02-.08*vUv.y+B.x*.10),al);
  }
  o=vec4(sqrt(min(col*.5,1.))+(F.w-.5)/255.*(1.-on),float(on>.5?id:0)/255.); o1=vec4(clamp(sl*.5+.5,0.,1.),on>.5?wet:bk.a,on*(uLayers-t.b*255.+.6)/6.);
}`;

const MAIN = HEAD + SAND + ENV + WAVE + `
// the colour sand has once it came loose
vec3 dry(vec3 c){return c*1.06+max(1.-c,0.)*(c/max(max(c.r,c.g),max(c.b,.02))*.20+.05);}
uniform sampler2D uMixA,uMixB,uMixF,uS0,uQ0,uCur,uShape,uArt,uArtN,uSmoke,uNear,uFar,uWall; uniform vec3 uBrush; uniform float uWalls,uWater,uSweep,uSlow,uLayers,uLast; in vec2 vUv; out vec4 o;
void main(){
  vec2 g=vUv*G; float aa=.75/uPx;
  // the polished edge of the glass mirrors what lies next to it
  g.x+=2.9*max(0.,1.6-g.x)-2.9*max(0.,g.x-G.x+1.6); g.y-=2.9*max(0.,g.y-G.y+1.6); vec2 vUv=g/G,r=g*${U}.;
  vec4 S=texture(uShape,vUv),A=texture(uArt,vUv),B=texture(uArtN,vUv),K=texture(uCur,vUv),F=fine(r);
  vec3 near=texture(uNear,vUv).rgb,far=texture(uFar,vUv).rgb,glow=near*1.15+far*.75; float cau=0.;
  if(uWater>0.){
    vec2 a=texture(uNoise,g/78.+vec2(uT*.021,uT*.013)).xy,b=texture(uNoise,g/61.-vec2(uT*.017,-uT*.019)).xy;
    float k=1.-abs(a.x+b.x-1.)*2.6; cau=uWater*pow(sat(k),4.)*.62*(1.-vUv.y*.55);
  }
  // ---- wall and pictures
  int ac=int(A.a*255.+.5); float hgt=B.a*6.,is=ac>0?1.:0.,sandy=is,wet=is*step(.5,B.b),k=uOpen.z<1.?wave(uNoise,g):1.,w=is>0.?waits(floor(uLayers-hgt+1.1),k):0.,pk=is*(1.-w); vec2 sl=(B.xy-.5)*2.; vec3 col=A.rgb*A.rgb*2.;
  // the sand in front throws its shadow on whatever is behind it
  vec2 so=uSun.xy/R; float sh=max(max(smoothstep(.06,.9,texture(uShape,vUv+so*9.).w),.7*smoothstep(.05,1.,texture(uShape,vUv+so*22.).w)),.55*smoothstep(.0,.55,texture(uCur,vUv+so*9.).a));
  vec2 big=S.xy*1.35; big/=1.+.28*length(big); vec3 L=normalize(vec3(uSun.xy,1.)); float ds=dot(normalize(vec3(big,1.)),L)/L.z,rim=sat(1.-(S.w-.46)*2.2); rim*=rim;
  if(pk>0.){ // the picture whose turn it is: packed sand, with warm light on its open edges
    vec3 a=col*(.40+.62*(ds<1.?1.-(1.-ds)*.35:ds))*(.95+.14*S.z); a+=col*vec3(1.16,.98,.78)*rim*(.66+.10*sin(uT*1.7-g.x*.11+g.y*.07))+uTint*rim*rim*.035; a+=a*glow*1.3+uTint*glint(F,r)*.5;
    if(wet>.5)a+=uTint*pow(sat(dot(normalize(vec3(sl+big*.6+(F.yz-.5)*.3,1.)),normalize(vec3(-.28+.3*sin(uT*.4+g.y*.03),-.36+.2*cos(uT*.31+g.x*.03),1.)))),90.)*.12;
    if(uSweep>0.){ float q=(g.x+g.y*.55)/190.-uSweep*1.35+.18; a+=(a*1.5+uTint*.08)*exp(-q*q*190.); }
    if(uOpen.z<1.){ float b=exp(-pow((k-.16)*8.,2.)); a+=(a*1.1+uTint*.05)*b+uTint*smoothstep(.80,.97,F.w)*b*.45; } // the moment it lights up
    a+=(a*.55+uTint*.10)*uLast*(.5+.5*sin(uT*4.2)); // the last scraps call for a finger
    col=mix(col*(1.-.6*sh),a*(1.+cau*.8),pk);
  }else col=col*(1.-.64*sh)*(1.+cau*1.4)+glow*(.10+B.b*1.25)*(1.-.3*sh);
  if(w>0.){ // the others wait behind smoked glass: dim, grey and blurred, with the room mirrored in it
    vec4 s=texture(uSmoke,r/vec2(R.x,PR)); vec3 c=s.rgb/max(s.a,.02); c*=c; c=mix(vec3(dot(c,vec3(.3,.55,.15))),c,.38)*mix(vec3(.9,.92,1.),uSky,.5);
    c=c*.27+uSky*(.006+.010*smoothstep(.55,1.,sin((g.x*.8+g.y)*.085+1.))); col=mix(col,c*(1.-.74*sh),w); sl*=1.-w; wet*=1.-w; sandy*=1.-.85*w;
  }
  // ---- loose sand: the same stuff, but dry: paler, and every grain for itself
  vec4 s0=texture(uS0,vUv);
  if(s0.a>.03){
    vec2 top=R-1.; float v=texelFetch(uMixF,ivec2(clamp(r+(F.yz-.5)*1.6,vec2(0),top)),0).a*255.; vec4 f=fine(r+rnd2(v)*83.); f.xyz=(f.xyz-.5)*1.5+.5; vec4 a0=texelFetch(uMixA,ivec2(clamp(r+(f.yz-.5)*3.,vec2(0),top)),0),m=texture(uMixF,vUv);
    float n=(f.x-.5)*.24+(f.w-.5)*.10,al=mix(smoothstep(.27,.43,texture(uQ0,vUv).r+n),smoothstep(.36,.64,s0.a+n*1.6),pk); // no gap where it leans against the picture
    if(al>0.){
      vec3 c2=s0.rgb/s0.a,c=a0.a>.25?mix(a0.rgb/a0.a,c2,.35):c2; float deep=smoothstep(PR,PR+40.,r.y); c*=c; c=dry(c)*(1.+(f.w-.5)*.30+(f.x-.5)*.16); m.xy/=max(s0.a,.3); m.x*=.25; // stirred up, wet sand dries
     
      vec3 M=texture(uNoise,r/46.).xyz-.5,Q=texture(uNoise,vec2(r.x/260.,r.y/120.)).xyz-.5; vec2 q=big*mix(mix(.25,.8,smoothstep(.8,1.15,ds)),1.,deep)+M.yz*.16+Q.yz*.34*mix(.6,1.,deep); // the picture around it holds it up: a ledge hardly leans away from the sun
      q/=1.+.1*length(q);
      float up=smoothstep(.72,.10,texture(uQ0,vUv+uSun.xy*2.6/R).r),lit=mix(1.10+.12*S.z,mix(1.,S.z,.85),deep);                  // on a ledge it lies open in the light, heaps on the counter go deep into the dark
      vec3 s=sand(c,q,lit,sat(1.-S.w*1.15),m.x,glow*1.1+cau*.8*S.z*uTint,f)*(1.+Q.x*.12);
      s+=(c*.50+uTint*.055)*up*(.5+.5*S.z)*(1.-.4*m.x);                                                                                   // the crest in the sun
      s+=uTint*glint(f,r)*.6*S.z;
      if(m.y>.02){ float w=.5+.5*sin(uT*6.+r.x*.05-r.y*.09+f.x*3.); s=mix(s,c*(1.05+.55*w*w)+(c+vec3(.5,.41,.25))*(.03+.75*smoothstep(.74,1.,f.w)*w),m.y*.9); } // called by its bucket
      col=mix(col,s,al); sl=mix(sl,q,al); wet=mix(wet,m.x,al); sandy=max(sandy,al);
    }
  }
  // ---- falling sand: a curtain with fine streaks
  if(K.a>.004){
    float q=max(1.,uPx*${1 / 1.5 / U})/256.,v=sqrt(uSlow); vec4 a=texture(uFine,vec2(r.x*q,r.y*q*.34-uT*.9*v)),b=texture(uFine,vec2(r.x*q*.5+.3,r.y*q*.05-uT*.14*v)); vec3 c=K.rgb/K.a; vec4 one=texelFetch(uMixB,ivec2(clamp(r+(a.yz-.5)*vec2(3.5,11.),vec2(0),R-1.)),0); if(one.a>.2)c=mix(c,one.rgb/one.a,.75); c*=c; c=dry(c);   // every grain keeps its own colour
    float n=(a.x*.4+b.x*.6-.5)*2.,D=K.a*1.6,al=smoothstep(-.3,.3,D-.58-n*.42-(a.w-.5)*.95)*sat(D*4.)*(1.-pk*.9);
    float side=sat(.5+(texture(uCur,vUv+vec2(3.,1.)/R).a-texture(uCur,vUv-vec2(3.,1.)/R).a)*1.5),deep=S.w;   // a round stream, lit from the left
    vec3 s=c*(uTint*(.66+.34*side)+uSky*.16)*(1.+n*.12+(a.w-.5)*.30+.4*smoothstep(.91,1.,a.w)-.36*smoothstep(.09,.0,a.w))*(1.-.12*deep)+c*glow;
    col=mix(col,s,al); sl*=1.-al; sandy=max(sandy,al);
  }
  // ---- the light in your fingertip
  if(uBrush.z>0.){
    vec3 n=normalize(vec3(sl+(F.yz-.5)*.7*sandy,1.)),d=vec3(uBrush.xy-g,9.); float q=length(d.xy),at=uBrush.z*smoothstep(42.,3.,q)/(1.+q*q/300.); d=normalize(d); float df=sat(dot(n,d)),s=sat(dot(n,normalize(d+vec3(0,0,1))));
    vec3 lc=mix(uTint,vec3(1.,.80,.52),.6); col+=col*lc*at*(.12+.80*df)+lc*at*(sandy*pow(s,40.)*(.05+.5*wet)+(1.-sandy)*(.010+.10*B.b));
  }
  if(uWalls>0.){
    vec4 w=texture(uWall,vUv); w.x/=${U}.; float wd=w.x,cs=texture(uWall,vUv+uSun.xy*vec2(.021,.015)).x/${U}.;
    col*=1.-.55*smoothstep(-2.6,.6,cs)*step(wd,.0+aa*2.); col*=1.-.4*smoothstep(-1.5,0.,wd);
    float al=smoothstep(-aa,aa,wd);
    if(al>0.){
      float h=sat(wd/3.6),s1=(1.-h); vec2 dir=-w.yz/max(1.,length(w.yz));
      vec3 br=texture(uNoise,vec2(g.x/7.,g.y/150.)).xyz-.5,sm=texture(uNoise,g/46.).xyz;
      float gr=exp(-pow((wd-3.1)/.26,2.)); // a turned groove
      vec3 n=normalize(vec3(dir*(s1*s1*1.5+.05)+dir*gr*.5*sign(wd-3.1)+br.yz*.09+(sm.yz-.5)*.12,1.));
      vec3 rf=reflect(vec3(0,0,-1),n),e=env(rf+vec3(0,-.16,0));
      vec3 brass=vec3(.86,.56,.20); float fr=pow(1.-n.z,3.);
      vec3 m=e*mix(brass,vec3(1,.92,.78),fr)*(.72+.34*sm.x)*(.6+.4*S.z)*(1.-.5*gr);
      m*=.55+.45*smoothstep(0.,.5,wd); m+=glow*mix(brass,vec3(1),.3)*(1.2+1.6*s1)+cau*.35*brass;
      if(uBrush.z>0.)m+=brass*uBrush.z*.5*exp(-length(uBrush.xy-g)/16.)*(.4+s1);
      col=mix(col,m,al);
    }
  }
  o=vec4(film(col)+(texelFetch(uNoise,ivec2(gl_FragCoord.xy)&255,0).w-.5)/200.,1);
}`;

// A heap of one colour, for the buckets
const HEAP = HEAD + SAND + `
uniform vec2 uSize; uniform float uC; in vec2 vUv; out vec4 o;
float top(float x){float u=x/uSize.x*2.-1.;return 2.6+u*u*min(9.,uSize.x*.09)+(texture(uNoise,vec2(x/190.,uC*.13)).x-.5)*3.;}
void main(){
  vec2 r=vUv*uSize; vec4 F=fine(r+uC*31.); vec3 M=texture(uNoise,r/46.+uC*.21).xyz-.5,Q=texture(uNoise,vec2(r.x/200.,r.y/100.)+uC*.37).xyz-.5;
  float y=r.y-top(r.x),al=smoothstep(-.9,.9,y+(F.x-.5)*2.6+(F.w-.5)*.8),x=min(r.x,uSize.x-r.x); int c=int(uC+.5);
  vec2 sl=vec2((top(r.x-3.)-top(r.x+3.))*-.10,-1.)*(.55*exp(-max(y,0.)/5.)+.35*exp(-max(y,0.)/16.)); sl.x+=(r.x/uSize.x-.5)*.5; sl+=M.yz*.12+Q.yz*.4;
  float w=texelFetch(uNoise,ivec2(r+(F.yz-.5)*1.6)&255,0).w*255.,lit=1.-.80*(1.-exp(-max(y,0.)/34.)),t=w<40.?w*1.98:w<200.?80.+(w-40.)*.595:176.+(w-200.)*1.43;
  vec3 a=tone(c,t,.82); vec3 s=sand(a,sl,lit*(.72+.28*smoothstep(0.,9.,x)),exp(-max(y,0.)/3.)*.6,0.,vec3(0),F)*(1.+Q.x*.12);
  s+=(a*.45+uTint*.05)*exp(-max(y,0.)*.45);
  o=vec4(film(s)*al,al);
}`;

const SPRITE_V = HEAD + `
uniform vec4 uBox; uniform float uFlip; out vec2 vUv,vG;
void main(){vec2 k=vec2(gl_VertexID&1,gl_VertexID>>1);vUv=k;vG=uBox.xy+k*uBox.zw;vec2 u=vG/R;gl_Position=vec4(u.x*2.-1.,(1.-u.y*2.)*uFlip,0.,1.);}`;
const SPRITE = HEAD + `
uniform sampler2D uTex,uNear,uFar,uShape,uArtN,uNoise,uCur; uniform vec4 uBox; uniform vec3 uSun,uTint; uniform float uT,uSeed,uTop; in vec2 vUv,vG; out vec4 o;
void main(){
  vec4 t=texture(uTex,vUv); vec2 u=vG/R; float lit=texture(uShape,u).z,ao=0.,see=1.;
  if(uTop<90.){ // still stuck in its picture: whatever lies in front covers it, sand creeps over its rim
    see=step(texture(uArtN,u).a*6.,uTop+.1); ao=sat(texture(uShape,u+uSun.xy*6./R).w*1.2);
    float rim=textureLod(uTex,vUv+(texture(uNoise,vG/26.).yz-.5)*.05,3.5).a; t*=smoothstep(.52,.62,rim+(texture(uNoise,vG/11.).x-.5)*.2); see*=1.-sat(texture(uCur,u).a*1.8);
  }
  vec3 glow=texture(uNear,u).rgb+texture(uFar,u).rgb*.7;
  float sh=textureLod(uTex,vUv+uSun.xy*.05,3.6).a*.7+textureLod(uTex,vUv,2.8).a*.4;
  vec3 c=t.rgb*(.78+.28*lit)*(1.-.5*ao); c+=c*glow*1.6+glow*.12*t.a;
  // now and then a sheen runs over it, so you can find it in the sand
  float ph=fract(uT*.19+uSeed),x=(vG.x-uBox.x+(vG.y-uBox.y)*.5)/(uBox.z*1.5);
  float sw=exp(-pow((x-ph*3.2+.2)*9.,2.)); c+=(c*1.3+.16*t.a)*sw;
  float aura=textureLod(uTex,vUv,4.).a*(1.-t.a);
  o=vec4(c+aura*uTint*(.04+.04*sin(uT*2.+uSeed*6.)),t.a+(1.-t.a)*sat(sh)*.7)*see;
}`;

// Specks floating in the light
const MOTE_V = HEAD + `
uniform sampler2D uShape; uniform float uT,uPx,uWater,uSlow; uniform vec3 uGlow; out float vA;
float h(float n){return fract(sin(n*12.9898)*43758.5453);}
void main(){
  float i=float(gl_VertexID),a=h(i+1.),b=h(i+7.3),c=h(i+3.1); float up=mix(-.6,2.4,uWater)*(.4+c)*uSlow;
  vec2 p=vec2(a*G.x+sin(uT*.23*(.5+b)+i)*7.,mod(b*G.y-uT*up,G.y)); p.x=mod(p.x+uT*.5*(c-.5),G.x);
  float occ=textureLod(uShape,p/G,0.).w; vA=(1.-smoothstep(.0,.25,occ))*(.25+.75*pow(.5+.5*sin(uT*(.5+c)+i*2.),2.))*smoothstep(0.,10.,p.y)*smoothstep(1.1,.1,p.y/G.y);
  gl_Position=vec4(p.x/G.x*2.-1.,1.-p.y/G.y*2.,0,1); gl_PointSize=uPx*(.5+c*c*1.5)*1.6;
}`;
const MOTE = HEAD + `uniform vec3 uGlow; uniform float uWater; in float vA; out vec4 o;
void main(){vec2 q=gl_PointCoord*2.-1.;float r=length(q);float m=exp(-r*r*4.)-.018;float ring=uWater*.5*exp(-pow((r-.72)*7.,2.));o=vec4(pow(uGlow,vec3(.45))*max(m+ring,0.)*vA*.3,0);}`;

const GLASS = HEAD + `
uniform sampler2D uPane,uNear,uFar; uniform float uDanger,uPulse,uTilt,uPx,uT,uLimit; uniform vec3 uGlow,uTint; in vec2 vUv; out vec4 o;
void main(){
  vec2 g=vUv*G; vec4 p=texture(uPane,vUv); float win=texture(uPane,vUv+vec2(uTilt*.09,0.)).g;
  vec3 near=texture(uNear,vUv).rgb,far=texture(uFar,vUv).rgb,bl=near*.24+far*.55;
  vec3 a=pow(bl,vec3(.62))*.62*smoothstep(.015,.3,max(bl.r,max(bl.g,bl.b)));
  vec3 sky=pow(uGlow,vec3(1./2.2)); float x=min(g.x,G.x-g.x);
  a+=mix(vec3(.72,.95,.92),sky,.5)*p.r*.42+p.r*pow(near*1.6+far,vec3(.6))*1.1;
  a+=mix(vec3(1),sky,.6)*win*(.044+.03*p.b)+sky*p.b*.012;
  float al=p.a*.8;
  // the limit: a dashed line etched in the glass
  float k=g.y-uLimit,ly=abs(k); float dash=smoothstep(.3,.3+.5/uPx,abs(fract(g.x/5.)-.5));
  float beat=uDanger*(.62+.38*uPulse);
  if(ly<9.){ float l=sat((.24-ly)*uPx+.5)*dash; vec3 w=mix(vec3(1.,.95,.85)*.30,vec3(1.,.50,.36)*1.05,sat(beat*1.5)); a+=w*l+vec3(1.,.28,.18)*exp(-ly*.75)*beat*.42; al+=l*.1; }
  if(uDanger>0.){ // the counter heats up
    float e=(k<0.?exp(k/7.)*.5:.34+.22*exp(-k/9.))+exp(-x/6.)*.55*smoothstep(-46.,10.,k);
    a+=vec3(.95,.20,.13)*e*beat*.62; al+=e*beat*.26;
  }
  o=vec4(a,sat(al));
}`;

// ---------------------------------------------------------------- small helpers
const noise01 = (seed) => () => { let t = seed = (seed + 0x6D2B79F5) | 0; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
function cloudPixels() { // r = soft clouds, gb = the slope of their big shapes, a = white noise
  const S = 256, h = new Float32Array(S * S), b = new Float32Array(S * S), px = new Uint8Array(S * S * 4), rnd = noise01(1234567); let amp = 0.5;
  for (const f of [4, 8, 16, 32, 64]) {
    const g = new Float32Array(f * f).map(rnd), st = S / f, e = (t) => t * t * t * (t * (t * 6 - 15) + 10);
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const gx = Math.floor(x / st), gy = Math.floor(y / st), u = e(x / st - gx), v = e(y / st - gy), gx1 = (gx + 1) % f, gy1 = (gy + 1) % f;
      h[y * S + x] += amp * ((g[gy * f + gx] * (1 - u) + g[gy * f + gx1] * u) * (1 - v) + (g[gy1 * f + gx] * (1 - u) + g[gy1 * f + gx1] * u) * v);
    }
    amp *= 0.55; if (f === 16) b.set(h);
  }
  let lo = 9, hi = -9; for (const v of h) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const at = (X, Y) => b[((Y + S) % S) * S + (X + S) % S] / (hi - lo), i = (y * S + x) * 4;
    px[i] = (h[y * S + x] - lo) / (hi - lo) * 255; px[i + 1] = Math.max(0, Math.min(255, 127.5 + (at(x + 1, y) - at(x - 1, y)) * 1700)); px[i + 2] = Math.max(0, Math.min(255, 127.5 + (at(x, y + 1) - at(x, y - 1)) * 1700)); px[i + 3] = rnd() * 256;
  }
  return px;
}
// The texture of sand: even, fine noise without any lumps. r = height, gb = facing, a = random
function finePixels() {
  const S = 256, M = S - 1, rnd = noise01(424242), w = new Float32Array(S * S).map(rnd), px = new Uint8Array(S * S * 4);
  const soft = (a, K) => { for (const [dx, dy] of [[1, 0], [0, 1]]) { const o = new Float32Array(S * S); for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { let s = 0; for (let k = -K.length + 1; k < K.length; k++) s += K[Math.abs(k)] * a[((y + dy * k) & M) * S + ((x + dx * k) & M)]; o[y * S + x] = s; } a = o; } return a; };
  const a = soft(w, [0.6, 0.2]), b = soft(w, [0.2, 0.17, 0.12, 0.07, 0.04]), h = a.map((v, i) => v - b[i]); let sd = 0; for (const v of h) sd += v * v; sd = Math.sqrt(sd / h.length);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) { const i = y * S + x, o = i * 4, k = 46 / sd, c = (v) => Math.max(0, Math.min(255, 127.5 + v)); px[o] = c(h[i] * k); px[o + 1] = c((h[y * S + ((x - 1) & M)] - h[y * S + ((x + 1) & M)]) * k * 0.3 + (rnd() - 0.5) * 200); px[o + 2] = c((h[((y - 1) & M) * S + x] - h[((y + 1) & M) * S + x]) * k * 0.3 + (rnd() - 0.5) * 200); px[o + 3] = rnd() * 256; }
  return px;
}

// Stand-ins for the treasures until (or in case) assets/vault/<id>.webp isn't there
function paintThing(id, w, h) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'), m = Math.min(w, h), cx = w / 2, cy = h / 2;
  const lg = (x0, y0, x1, y1, ...s) => { const g = x.createLinearGradient(x0, y0, x1, y1); s.forEach((k, i) => g.addColorStop(i / (s.length - 1), k)); return g; };
  const rg = (x0, y0, r, ...s) => { const g = x.createRadialGradient(x0, y0, 0, x0, y0, r); s.forEach((k, i) => g.addColorStop(i / (s.length - 1), k)); return g; };
  const fill = (path, k) => { x.fillStyle = k; x.fill(path); }, line = (path, k, lw) => { x.strokeStyle = k; x.lineWidth = lw; x.stroke(path); };
  const circ = (a, b, r) => { const p = new Path2D(); p.arc(a, b, r, 0, 7); return p; }, poly = (...p) => new Path2D('M' + p.map((q) => q.join(' ')).join('L') + 'Z');
  const gold = (y0, y1) => lg(0, y0, w * 0.3, y1, '#fff3b8', '#ffd75e', '#e9a526', '#a8660f', '#f0b53a'); x.lineJoin = x.lineCap = 'round';
  if (id === 'coin') {
    fill(circ(cx, cy, m * 0.49), gold(0, h)); fill(circ(cx, cy, m * 0.405), '#8f560d'); fill(circ(cx, cy + 1.5, m * 0.39), lg(0, 0, w, h, '#f7bf45', '#ffdf7a', '#d8931f'));
    for (let i = 0; i < 40; i++) { const a = i / 40 * 6.283; fill(circ(cx + Math.cos(a) * m * 0.445, cy + Math.sin(a) * m * 0.445, m * 0.011), '#9c6212'); }
    x.save(); x.translate(cx, cy + m * 0.13); for (const [dy, k] of [[3, '#fff0b0'], [-2, '#9a5d0e'], [0, '#e8a62c']]) for (let i = -3; i <= 3; i++) { x.save(); x.translate(0, dy); x.rotate(i * 0.36); const p = new Path2D(); p.ellipse(0, -m * 0.17, m * 0.042, m * 0.15, 0, 0, 7); fill(p, k); x.restore(); } x.restore();
    fill(circ(cx - m * 0.19, cy - m * 0.23, m * 0.16), rg(cx - m * 0.19, cy - m * 0.23, m * 0.16, '#fffbe0cc', '#fffbe000'));
  } else if (id === 'pearl') {
    fill(circ(cx, cy, m * 0.48), rg(cx - m * 0.14, cy - m * 0.18, m * 0.68, '#ffffff', '#fdeff2', '#e6d3e6', '#a9a4cf', '#7f86b4'));
    fill(circ(cx + m * 0.13, cy + m * 0.2, m * 0.26), rg(cx + m * 0.13, cy + m * 0.2, m * 0.26, '#ffdcc8aa', '#ffdcc800')); fill(circ(cx - m * 0.18, cy - m * 0.2, m * 0.11), rg(cx - m * 0.18, cy - m * 0.2, m * 0.11, '#ffffff', '#ffffff', '#ffffff00'));
  } else if (id === 'bar') {
    fill(poly([w * 0.16, h * 0.05], [w * 0.84, h * 0.05], [w * 0.9, h * 0.3], [w * 0.1, h * 0.3]), lg(0, 0, w, 0, '#fff6c8', '#ffe68a', '#fff1b0')); fill(poly([w * 0.1, h * 0.3], [w * 0.9, h * 0.3], [w * 0.99, h * 0.97], [w * 0.01, h * 0.97]), lg(0, h * 0.3, w * 0.2, h, '#ffd65c', '#eda92b', '#b06d12'));
    line(poly([w * 0.17, h * 0.44], [w * 0.83, h * 0.44], [w * 0.88, h * 0.84], [w * 0.12, h * 0.84]), '#9c5f10', 4); line(poly([w * 0.17, h * 0.465], [w * 0.83, h * 0.465], [w * 0.88, h * 0.86], [w * 0.12, h * 0.86]), '#ffe48c', 2);
    x.font = `900 ${h * 0.3}px Georgia,serif`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = '#ffeaa0'; x.fillText('999.9', cx, h * 0.665); x.fillStyle = '#8f560d'; x.fillText('999.9', cx, h * 0.645); line(new Path2D(`M${w * 0.1} ${h * 0.3}H${w * 0.9}`), '#fffbe2', 3);
  } else if (id === 'shell') {
    const bx = cx, by = h * 0.9, n = 9, rim = [];
    for (let i = 0; i <= n * 8; i++) { const a = -Math.PI * (0.03 + 0.94 * i / (n * 8)), r = h * 0.84 * (1 + 0.035 * Math.abs(Math.sin(i / 8 * Math.PI))); rim.push([bx + Math.cos(a) * r * (w * 0.5 / (h * 0.86)), by + Math.sin(a) * r]); }
    const body = poly(...rim, [bx - w * 0.1, by], [bx + w * 0.1, by]); fill(poly([bx - w * 0.2, h * 0.84], [bx + w * 0.2, h * 0.84], [bx + w * 0.13, h * 0.99], [bx - w * 0.13, h * 0.99]), lg(0, h * 0.8, 0, h, '#ffc2a2', '#d06b56')); fill(body, rg(bx, by, h * 0.9, '#fff0df', '#ffd3b4', '#ff9d83', '#ffc9a8', '#f28368'));
    x.save(); x.clip(body); for (let i = 0; i <= n; i++) { const a = -Math.PI * (0.03 + 0.94 * i / n), p = new Path2D(`M${bx} ${by}L${bx + Math.cos(a) * w} ${by + Math.sin(a) * w}`); line(p, '#b9503f77', 5); x.translate(3, 1); line(p, '#fff4e4aa', 3); x.translate(-3, -1); } x.restore(); fill(circ(w * 0.33, h * 0.35, m * 0.2), rg(w * 0.33, h * 0.35, m * 0.2, '#ffffff99', '#ffffff00'));
  } else if (id === 'key') {
    const p = new Path2D(); p.rect(cx - w * 0.085, h * 0.4, w * 0.17, h * 0.58); p.rect(cx, h * 0.76, w * 0.3, h * 0.075); p.rect(cx, h * 0.88, w * 0.38, h * 0.085); p.rect(cx - w * 0.17, h * 0.43, w * 0.34, h * 0.045);
    const ring = [[cx, h * 0.12], [cx - w * 0.25, h * 0.27], [cx + w * 0.25, h * 0.27]]; for (const [a, b] of ring) line(circ(a, b, w * 0.17), '#8a520c', w * 0.17); fill(p, '#8a520c'); line(p, '#8a520c', 4); for (const [a, b] of ring) line(circ(a, b, w * 0.17), gold(0, h * 0.4), w * 0.12); fill(p, lg(cx - w * 0.1, 0, cx + w * 0.2, 0, '#ffe387', '#fff3bd', '#e3a02a', '#c27f18'));
  } else if (id === 'gem') {
    const T = [[0.24, 0.05], [0.5, 0.05], [0.76, 0.05]], M = [[0.01, 0.36], [0.33, 0.36], [0.67, 0.36], [0.99, 0.36]], B = [0.5, 0.98], q = (...a) => poly(...a.map(([u, v]) => [u * w, v * h]));
    fill(q(T[0], T[2], M[3], B, M[0]), '#18b5a0'); [[[T[0], M[1], M[0]], '#8ff5e2'], [[T[0], T[1], M[1]], '#4fdcc6'], [[T[1], M[2], M[1]], '#d6fff6'], [[T[1], T[2], M[2]], '#37c9b4'], [[T[2], M[3], M[2]], '#1ba896'], [[M[0], M[1], B], '#3fd6c0'], [[M[1], M[2], B], '#14a08f'], [[M[2], M[3], B], '#0a6f69']].forEach(([a, k]) => { fill(q(...a), k); line(q(...a), '#e6fffa66', 2); });
    fill(q(M[1], [0.5, 0.36], B), '#ffffff2e');
  }
  return c;
}

// Distance to the edge of the brass (in grains, + is inside) with its slope, from the cells that are WALL. Runs once per level
const SS = 1, PAD = 8;
function wallField(mask0) {
  // small round lumps are pegs: take them out and put true circles back
  const mask = mask0.slice(), seen = new Uint8Array(N), pegs = [];
  for (let i = 0; i < N; i++) {
    if (!mask[i] || seen[i]) continue; const q = [i]; seen[i] = 1; let x0 = GW, x1 = 0, y0 = GH, y1 = 0;
    for (let k = 0; k < q.length; k++) { const j = q[k], x = j % GW, y = (j - x) / GW; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); for (const [d, ok] of [[1, x < GW - 1], [-1, x > 0], [GW, y < GH - 1], [-GW, y > 0]]) if (ok && mask[j + d] && !seen[j + d]) { seen[j + d] = 1; q.push(j + d); } }
    const w = x1 - x0 + 1, h = y1 - y0 + 1, full = q.length / (w * h);
    if (w < 60 && w > 7 && Math.abs(w - h) < 3 && full > 0.6 && full < 0.93) { pegs.push([(x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2, Math.sqrt(q.length / Math.PI) + 0.2]); for (const j of q) mask[j] = 0; }
  }
  const W = GW * SS + PAD * 2, H = GH * SS + PAD * 2;
  const cl = (v, m) => v < 0 ? 0 : v > m ? m : v;
  const on = new Uint8Array(W * H); for (let y = 0; y < H; y++) { const r = cl(Math.floor((y - PAD) / SS), GH - 1) * GW; for (let x = 0; x < W; x++) on[y * W + x] = mask[r + cl(Math.floor((x - PAD) / SS), GW - 1)]; }
  const far = (want) => { // steps to the nearest cell that is `want`: one sweep down, one up
    const d = new Float32Array(W * H), A = 1, B = Math.SQRT2, near = (i, j, k) => { if (d[j] + k < d[i]) d[i] = d[j] + k; };
    for (let i = 0; i < d.length; i++) d[i] = on[i] === want ? 0 : 99;
    for (let y = 1; y < H; y++) for (let x = 1, i = y * W + 1; x < W - 1; x++, i++) if (d[i]) { near(i, i - 1, A); near(i, i - W, A); near(i, i - W - 1, B); near(i, i - W + 1, B); }
    for (let y = H - 2; y >= 0; y--) for (let x = W - 2, i = y * W + x; x > 0; x--, i--) if (d[i]) { near(i, i + 1, A); near(i, i + W, A); near(i, i + W + 1, B); near(i, i + W - 1, B); }
    return d;
  };
  const a = far(0), b = far(1); let d = new Float32Array(W * H), o = new Float32Array(W * H);
  for (let i = 0; i < d.length; i++) d[i] = Math.max(-18, Math.min(18, (a[i] - b[i]) / SS));
  for (let pass = 0; pass < 3; pass++) for (const [st, n, ln, m] of [[1, W, W, H], [W, H, 1, W]]) { // three box blurs make a soft one
    const R = 3, k = 1 / (R * 2 + 1);
    for (let j = 0; j < m; j++) { const q = j * ln; let s = d[q] * (R + 1); for (let x = 1; x <= R; x++) s += d[q + x * st]; for (let x = 0; x < n; x++) { o[q + x * st] = s * k; s += d[q + cl(x + R + 1, n - 1) * st] - d[q + cl(x - R, n - 1) * st]; } }
    const t = d; d = o; o = t;
  }
  const w = GW * SS, h = GH * SS, out = new Float32Array(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y + PAD) * W + x + PAD, o = (y * w + x) * 4;
    out[o] = d[i] + 0.12; out[o + 1] = (d[i + 1] - d[i - 1]) * SS / 2; out[o + 2] = (d[i + W] - d[i - W]) * SS / 2;
    for (const [cx, cy, r] of pegs) { const a = (x + 0.5) / SS - cx, b = (y + 0.5) / SS - cy, l = Math.hypot(a, b), e = r - l; if (e > out[o]) { const k = 1 / Math.max(l, 0.6); out[o] = e; out[o + 1] = -a * k; out[o + 2] = -b * k; } }
  }
  return out;
}

// ---------------------------------------------------------------- the view
export class SandView {
  constructor(canvas, opts = {}) {
    this.canvas = canvas;
    this.auto = opts.auto !== false;      // lower the resolution by itself if the phone can't keep up
    this.w = 300; this.h = 420; this.dpr = 1; this.q = 1; this.id = WORLDS[0].id;
    this.cell = new Uint8Array(N); this.push = new Uint8Array(N); this.zero = new Uint8Array(N); this.wallMask = new Uint8Array(N);
    this.pic = new Uint8Array(NP * 4); this.seen = [0, 0, 0, 0].map(() => new Uint8Array(NP)); this.dirty = new Uint8Array(TX * TY); this.tiles = new Float32Array(TX * TY * 2);
    this.touch = { x: 60, y: 64, a: 0 }; this.front = 0; this.open = 1; this.sweepT = 0; this.pulse = 0; this.calm = 0; this.art = {}; this.slow = { n: 0, sum: 0, last: 0, tried: 0 };
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.lost = true; });
    canvas.addEventListener('webglcontextrestored', () => { this.lost = false; this.start(); });
    this.start();
  }

  start() {
    const gl = this.gl = this.canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
    if (!gl) throw new Error('This browser has no WebGL2');
    const half = gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'), B = gl.UNSIGNED_BYTE, C = gl.CLAMP_TO_EDGE, L = gl.LINEAR;
    this.raw = [gl.RGBA8, gl.RGBA, B]; this.hdr = half ? [gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT] : this.raw;
    this.pr = {}; for (const [k, v, f] of [['mix', FULL, MIX], ['curtain', FULL, CURTAIN], ['shape', FULL, SHAPE], ['shine', FULL, SHINE], ['blur', FULL, BLUR], ['back', FULL, BACK], ['pane', FULL, PANE], ['main', FULL, MAIN], ['pica', FULL, PICA], ['art', TILE_V, ART], ['heap', FULL, HEAP], ['sprite', SPRITE_V, SPRITE], ['mote', MOTE_V, MOTE], ['glass', FULL, GLASS]]) this.pr[k] = this.program(k, v, f);
    this.empty = gl.createVertexArray(); this.vao = gl.createVertexArray(); this.vbo = gl.createBuffer();
    gl.bindVertexArray(this.vao); gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo); gl.bufferData(gl.ARRAY_BUFFER, this.tiles.byteLength, gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 8, 0); gl.vertexAttribDivisor(0, 1);
    this.noise = this.tex(256, 256, this.raw, L, gl.REPEAT, cloudPixels()); this.fine = this.tex(256, 256, this.raw, L, gl.REPEAT, finePixels());
    this.in = {}; for (const k of ['uC', 'uV', 'uW', 'uF', 'uS']) this.in[k] = this.tex(GW, GH, [gl.R8, gl.RED, B], gl.NEAREST, C, this.zero);
    this.wall = this.tex(GW, GH, [gl.RGBA16F, gl.RGBA, gl.FLOAT], L, C, new Float32Array(N * 4).fill(-18));
    const two = (k, w, h, f) => { this[k] = this.target(w, h, f); this[k + '_'] = this.target(w, h, f); }, H = this.hdr;
    this.mix = this.target(GW, GH, this.raw, 4); two('s0', GW, GH, H); two('q0', GW, GH, H); two('q1', GW / 2, GH / 2, H); two('q2', GW / 4, GH / 4, H); two('q3', GW / 8, GH / 8, H); two('cur', GW, GH); this.shape = this.target(GW, GH, H);
    this.picT = this.tex(GW, PH, this.raw, gl.NEAREST, C); this.picA = this.target(GW, PH, this.raw, 3); two('smoke', GW / 2, PH / 2, H); two('p0', GW, PH, H); two('p1', GW / 2, PH / 2, H);
    two('n', GW / 2, GH / 2, H); two('f', GW / 4, GH / 4, H); this.trail = this.target(GW / 4, GH / 4, H);
    this.back = this.pane = this.scene = null; this.sim = null; this.wallMask.fill(0); this.walls = false; this.calm = 0; this.thingTex = {};
    for (const id in THINGS) this.loadThing(id);
    this.baked = false; this.resize(this.w, this.h, this.dpr); this.world(this.id);
  }

  program(name, vs, fs) {
    const gl = this.gl, p = gl.createProgram();
    for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); gl.attachShader(p, o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(name + ': ' + gl.getShaderInfoLog(o)); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(name + ': ' + gl.getProgramInfoLog(p));
    const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) || 0;
    for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name.replace('[0]', '')] = [gl.getUniformLocation(p, a.name), a.type, a.size]; }
    return { p, u };
  }
  tex(w, h, [i, f, t], filter, wrap, data = null) {
    const gl = this.gl, x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, i, w, h, 0, f, t, data);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, filter], [gl.TEXTURE_MAG_FILTER, filter], [gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, wrap]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    return x;
  }
  // n textures written at once: .tex, and all of them in .all
  target(w, h, fmt = this.raw, n = 1, filter = this.gl.LINEAR) {
    const gl = this.gl, all = Array.from({ length: n }, () => this.tex(w, h, fmt, filter, gl.CLAMP_TO_EDGE)), fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    all.forEach((t, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, t, 0)); gl.drawBuffers(all.map((_, i) => gl.COLOR_ATTACHMENT0 + i));
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); return { tex: all[0], all, fb, w, h };
  }
  free(t) { if (t) { for (const x of t.all) this.gl.deleteTexture(x); this.gl.deleteFramebuffer(t.fb); } }

  // Set uniforms by name; textures get a unit each
  use(name, vals) {
    const gl = this.gl, { p, u } = this.pr[name]; gl.useProgram(p); let unit = 0;
    for (const src of [this.common, vals]) for (const k in src) {
      const a = u[k]; if (!a) continue; const v = src[k], [l, t] = a;
      if (t === gl.SAMPLER_2D) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, v.tex || v); gl.uniform1i(l, unit++); }
      else if (t === gl.FLOAT) gl.uniform1f(l, v); else if (t === gl.FLOAT_VEC2) gl.uniform2fv(l, v); else if (t === gl.FLOAT_VEC3) gl.uniform3fv(l, v); else gl.uniform4fv(l, v);
    }
  }
  pass(name, to, vals) {
    const gl = this.gl; gl.bindFramebuffer(gl.FRAMEBUFFER, to ? to.fb : null); gl.viewport(0, 0, to ? to.w : this.canvas.width, to ? to.h : this.canvas.height);
    this.use(name, { uFlip: to ? -1 : 1, ...vals }); gl.bindVertexArray(this.empty); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  // this[k] = `from`, softened by about 2d grains
  soft(k, from, d, h = GH) { const a = this[k], b = this[k + '_']; this.pass('blur', b, { uA: from, uB: from, uDir: [d / GW, 0], uKeep: 0 }); this.pass('blur', a, { uA: b, uB: b, uDir: [0, d / h], uKeep: 0 }); return a; }
  send(tex, data) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, GW, GH, gl.RED, gl.UNSIGNED_BYTE, data); }

  loadThing(id) {
    const gl = this.gl, t = THINGS[id], K = 6, P = 2 * U;
    const put = (img) => {
      if (this.gl !== gl || gl.isContextLost()) return;
      const c = document.createElement('canvas'); c.width = (t.w + P * 2) * K; c.height = (t.h + P * 2) * K;
      const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(img, P * K, P * K, t.w * K, t.h * K);
      const old = this.thingTex[id], tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, c); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      if (old) gl.deleteTexture(old); this.thingTex[id] = tex;
    };
    if (this.art[id]) return put(this.art[id]);
    put(paintThing(id, t.w * K, t.h * K));
    const img = new Image(); img.onload = () => { this.art[id] = img; put(img); }; img.src = new URL(`../assets/vault/${id}.webp`, import.meta.url).href;
  }

  resize(w, h, dpr = 1) {
    this.w = w; this.h = h; this.dpr = dpr;
    const k = Math.min(dpr, 3) * this.q, cw = Math.max(1, Math.round(w * k)), ch = Math.max(1, Math.round(h * k));
    if (this.canvas.width !== cw || this.canvas.height !== ch) { this.canvas.width = cw; this.canvas.height = ch; }
    if (!this.pane || this.pane.w !== cw || this.pane.h !== ch) { for (const k of ['back', 'pane', 'scene']) this.free(this[k]); this.back = this.target(cw, ch); this.pane = this.target(cw, ch); this.scene = this.target(cw, ch, this.raw, 2, this.gl.NEAREST); this.baked = false; }
    this.uPx = cw / GW * U;
  }

  // id, index or an entry of WORLDS
  world(w) {
    const W = typeof w === 'number' ? WORLDS[w] : typeof w === 'string' ? WORLDS.find((a) => a.id === w) : w;
    this.W = W || WORLDS[0]; this.id = this.W.id; const m = MOOD[this.id] || MOOD.beach;
    this.common = { uPal: new Float32Array([...this.W.sand, SILT_RGB, SILT_RGB, SILT_RGB].flat().flatMap(rgb)), uSun: [...m.sun, 0], uTint: rgb(m.tint), uSky: rgb(m.sky), uHard: m.hard, uWater: m.water, uSpark: m.spark, uGlow: rgb(this.W.glow), uTop: rgb(this.W.inside[0]), uBot: rgb(this.W.inside[1]), uNoise: this.noise, uFine: this.fine, uSlow: this.W.gravity };
    this.baked = false; this.calm = 0;
  }

  // Loose sand: the sim's own bytes go to the graphics chip, which does the rest
  read(sim) {
    const c = sim.a || sim.c, { v, f, w, u, pc, pd } = sim, C = this.cell, M = this.wallMask, gl = this.gl; C.set(c); // .a: everything in the grid, the solid picture too. Without it the picture is put in here
    if (!sim.a && pc) for (let i = 0; i < NP; i++) if (!C[i] && pc[i] && pd[i] <= this.front) C[i] = SOLID;
    if (this.walled !== sim || !(this.tick % 40)) { // brass never moves, so it's enough to look now and then
      this.walled = sim; let walls = 0, moved = false; for (let i = 0; i < N; i++) { const b = c[i] === WALL ? 1 : 0; walls += b; if (M[i] !== b) { M[i] = b; moved = true; } }
      if (moved) { this.walls = walls > 0; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.wall); if (walls) gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, GW, GH, gl.RGBA, gl.FLOAT, wallField(M)); }
    }
    for (const t of sim.things || []) { // treasures lie in the sand: fill the corners of their box with what's next to it
      const z = THINGS[t.type]; if (!z || t.got) continue; const x0 = Math.round(t.x), y0 = Math.round(t.y);
      for (let y = Math.max(0, y0); y < Math.min(GH, y0 + z.h); y++) {
        const l = x0 > 0 ? c[y * GW + x0 - 1] : 0, r = x0 + z.w < GW ? c[y * GW + x0 + z.w] : 0;
        for (let x = Math.max(0, x0); x < Math.min(GW, x0 + z.w); x++) { const i = y * GW + x; if (C[i] === THING) { const ok = (k) => k && (k < WALL || k === SOLID), a = x - x0 < z.w / 2 ? (ok(l) ? l : r) : (ok(r) ? r : l); C[i] = ok(a) ? a : 0; } }
      }
    }
    const t = this.in; this.send(t.uC, C); this.send(t.uV, v); this.send(t.uW, w || this.zero); this.send(t.uF, f || this.zero); if (u) { const S = this.push; for (let i = 0; i < N; i++) { const a = u[i]; S[i] = a && ((a & 4) << 5 | Math.min(127, a >> 4)); } this.send(t.uS, S); }
  }

  // The picture: find what changed since last time, send those rows, and note which tiles have to be drawn again
  picture(sim) {
    const fresh = this.sim !== sim, { pc, pv, pd, pw } = sim, D = this.dirty; if (!fresh && !sim.picDirty && this.baked) return 0;
    const gl = this.gl, P = this.pic, [C, V, L, W] = this.seen; this.sim = sim; sim.picDirty = false; let y0 = PH, y1 = -1, deep = Math.max(1, sim.layers?.length || 0, fresh ? 0 : this.deep || 0);
    if (!pc) { if (fresh) { C.fill(0); P.fill(0); y0 = 0; y1 = PH - 1; } }
    else for (let y = 0, i = 0; y < PH; y++) for (let x = 0; x < GW; x++, i++) {
      const c = pc[i], v = pv[i], l = pd[i], w = pw ? pw[i] : 0; if (C[i] === c && V[i] === v && L[i] === l && W[i] === w && !fresh) continue;
      C[i] = c; V[i] = v; L[i] = l; W[i] = w; if (c && l >= deep) deep = l + 1; if (y < y0) y0 = y; y1 = y; D[(y / TILE | 0) * TX + (x / TILE | 0)] = 1; const o = i * 4; P[o] = c | (c && w ? 16 : 0); P[o + 1] = v; P[o + 2] = c ? l : 0;
    }
    if (deep !== this.deep || fresh || !this.baked) { this.deep = deep; D.fill(1); y0 = 0; y1 = PH - 1; }
    if (y1 < 0) return 0;
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.picT); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y0, GW, y1 - y0 + 1, gl.RGBA, gl.UNSIGNED_BYTE, P.subarray(y0 * GW * 4, (y1 + 1) * GW * 4));
    // slopes and shadows reach a tile further
    let n = 0; const T = this.tiles; for (let y = 0; y < TY; y++) for (let x = 0; x < TX; x++) { let on = 0; for (let j = Math.max(0, y - 1); j <= Math.min(TY - 1, y + 1) && !on; j++) for (let i = Math.max(0, x - 1); i <= Math.min(TX - 1, x + 1); i++) if (D[j * TX + i]) { on = 1; break; } if (on) { T[n++] = x; T[n++] = y; } }
    D.fill(0); return n / 2;
  }
  // Draw those tiles: wall and pictures
  still(n) {
    const gl = this.gl, A = this.picA, L = { uLayers: this.deep, uPic: this.picT, uFront: this.front - (this.open < 1 ? 1 : 0) }; this.pass('pica', A, L);
    const p0 = this.soft('p0', A.all[1], 0.45, PH), p1 = this.soft('p1', p0, 1.5, PH); this.soft('smoke', A.all[2], 1.3, PH);
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.scene.fb); gl.viewport(0, 0, this.scene.w, this.scene.h); this.use('art', { ...L, uPA: A, uP0: p0, uP1: p1, uBack: this.back, uPx: this.uPx, uT: 0 });
    gl.bindVertexArray(this.vao); gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.tiles.subarray(0, n * 2)); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
  }
  // A band of light runs over the picture once, e.g. when a hidden one comes out
  shine() { this.sweepT = 1e-3; }

  // brush: { x, y, down } in grains, or null. down = rubbing, otherwise just pointing
  draw(sim, t, { brush = null, danger = 0, limit = LIMIT } = {}) {
    if (limit !== this.limit) { this.limit = limit; this.calm = 0; } // where the counter is full, per level
    if (this.lost) return; this.pace(); const q = this.touch; this.tick = (this.tick || 0) + 1;
    if (sim.busy !== false || this.sim !== sim) this.calm = 0; else this.calm++;
    if (this.calm > 40 && !sim.picDirty && this.baked && !brush && q.a < 0.01 && this.open === 1 && !this.sweepT && danger < 0.05 && (this.skip = !this.skip)) return; // nothing moves: half the frames will do
    const gl = this.gl, dt = Math.min(0.1, Math.max(0, t - (this.t ?? t))); this.t = t;
    this.pulse += dt * (3 + danger * 5); const beat = Math.pow(0.5 + 0.5 * Math.sin(this.pulse), 1.6);
    if (brush) { q.x = brush.x / U; q.y = brush.y / U; } // its light comes and goes softly
    const go = (v, to, up, down) => v + (to - v) * (1 - Math.exp(-dt * (to > v ? up : down))); q.a = go(q.a, brush ? (brush.down === false ? 0.45 : 1) : 0, 22, 7);
    // pictures behind sim.layer wait in the dark; when one's turn comes, the light spreads from where the finger was
    const front = sim.layer ?? 99; if (this.sim !== sim || front < this.front) { this.front = front; this.open = 1; } else if (front > this.front) { this.front = front; this.open = 0; this.from = [q.x, Math.min(q.y, PH / U)]; }
    if (this.open < 1) { this.open = Math.min(1, this.open + dt / 1.2); this.calm = 0; }
    this.opening = [...(this.from || [60, 64]), this.open, this.front];
    const rest = sim.rest ?? 1; this.last = go(this.last || 0, rest > 0 && rest < 0.08 ? 1 : 0, 3, 8);
    if (this.sweepT && (this.sweepT += dt / 1.1) > 1) this.sweepT = 0;
    gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.disable(gl.SCISSOR_TEST);
    if (!this.baked) { this.pass('back', this.back, { uPx: this.uPx }); this.pass('pane', this.pane, { uPx: this.uPx }); }
    const tiles = this.picture(sim); if (tiles) this.still(tiles); this.baked = true;
    if (this.calm < 40) this.loose(sim, dt);
    const s = { uT: t, uPx: this.uPx, uNear: this.n, uFar: this.trail, uArtN: this.scene.all[1], uShape: this.shape, uCur: this.cur, uOpen: this.opening };
    this.pass('main', null, { ...s, uMixA: this.mix, uMixB: this.mix.all[1], uMixF: this.mix.all[2], uS0: this.s0, uQ0: this.q0, uArt: this.scene, uWall: this.wall, uWalls: this.walls ? 1 : 0, uBrush: [q.x, q.y, q.a < 0.01 ? 0 : q.a], uSweep: this.sweepT, uLast: this.last, uLayers: this.deep, uSmoke: this.smoke });
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    this.use('mote', { ...s }); gl.bindVertexArray(this.empty); gl.drawArrays(gl.POINTS, 0, 20);
    (sim.things || []).forEach((o, i) => { const z = THINGS[o.type], tex = this.thingTex[o.type], m = 2 * U; if (!z || !tex || o.got) return; this.use('sprite', { ...s, uFlip: 1, uTex: tex, uBox: [o.x - m, o.y - m, z.w + 2 * m, z.h + 2 * m], uSeed: i * 0.37, uTop: o.free === false ? this.deep - o.depth + 0.6 : 99 }); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); });
    this.tilt = (this.tilt || 0) + ((sim.tiltNow || 0) - (this.tilt || 0)) * Math.min(1, dt * 8);
    this.pass('glass', null, { ...s, uPane: this.pane, uDanger: danger, uPulse: beat, uTilt: this.tilt, uLimit: this.limit / U });
    gl.disable(gl.BLEND);
  }
  // The small passes for loose sand: colour, curtain, four sizes of softness, shape, glow
  loose(sim, dt) {
    this.read(sim); const M = this.mix, [A, B, F, Q] = M.all; this.pass('mix', M, { ...this.in, uOpen: this.opening });
    this.pass('blur', this.s0_, { uA: B, uB: B, uDir: [0.3 / GW, 1 / GH], uKeep: 0 }); this.pass('curtain', this.cur_, { uA: this.s0_, uB: this.cur, uKeep: Math.pow(0.7, dt * 60) }); [this.cur, this.cur_] = [this.cur_, this.cur];
    this.soft('s0', A, 0.55); this.soft('q0', Q, 0.55); this.soft('q1', this.q0, 2); this.soft('q2', this.q1, 6); this.soft('q3', this.q2, 14); this.pass('shape', this.shape, { uQ0: this.q0, uQ1: this.q1, uQ2: this.q2, uQ3: this.q3 });
    this.pass('shine', this.n, { uA: A, uB: B, uM: F }); this.soft('n', this.n, 2); this.soft('n', this.n, 2.5);
    this.pass('blur', this.f_, { uA: this.n, uB: this.trail, uDir: [7 / GW, 0], uKeep: Math.pow(0.9, dt * 60) }); this.pass('blur', this.f, { uA: this.f_, uB: this.f_, uDir: [0, 7 / GH], uKeep: 0 }); [this.f, this.trail] = [this.trail, this.f];
  }

  // A heap of loose sand of one colour, w x h in CSS pixels (the canvas itself is as sharp as the screen). Grains as big as in the vault; a soft mound on top, see-through above it
  sandImage(color, w, h) {
    const gl = this.gl, k = Math.min(3, Math.max(1, this.dpr)), out = document.createElement('canvas'), W = out.width = Math.max(1, Math.round(w * k)), H = out.height = Math.max(1, Math.round(h * k));
    out.style.width = w + 'px'; out.style.height = h + 'px'; if (this.lost) return out; const px = this.w * k / GW, T = this.target(W, H);
    gl.disable(gl.BLEND); gl.disable(gl.SCISSOR_TEST); this.pass('heap', T, { uSize: [W / px, H / px], uC: color, uPx: px * U, uT: 0.4 });
    const d = new Uint8ClampedArray(W * H * 4); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, d); gl.bindFramebuffer(gl.FRAMEBUFFER, null); this.free(T);
    for (let i = 0; i < d.length; i += 4) { const a = d[i + 3]; if (a && a < 255) { const q = 255 / a; d[i] *= q; d[i + 1] *= q; d[i + 2] *= q; } }
    out.getContext('2d').putImageData(new ImageData(d, W, H), 0, 0); return out;
  }

  // Watch the frame rate; draw fewer pixels when it stays low, and go back if that didn't help
  pace() {
    if (!this.auto) return; const s = this.slow, now = performance.now(), d = now - s.last; s.last = now; if (d > 120) { s.n = s.sum = 0; return; }
    s.sum += d; if (++s.n < 90) return; const ms = s.sum / s.n; s.n = s.sum = 0;
    if (s.before && ms > s.before * 0.9) { this.q = s.was; s.before = 0; s.tried = 9; this.resize(this.w, this.h, this.dpr); return; }
    s.before = 0; if (ms > 21 && s.tried < 3 && this.q > 0.55) { s.before = ms; s.was = this.q; s.tried++; this.q *= 0.8; this.resize(this.w, this.h, this.dpr); }
  }
}
