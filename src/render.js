// Draws the inside of the vault: sand, brass, treasures, light and glass. WebGL2, one canvas.
//   tiny passes (120x168 and smaller): shape of the pile, light, glow  ->  one full pass for the sand  ->  sprites  ->  glass
import { CELL, GW, GH, LIMIT, WALL, THING, WORLDS, THINGS } from './data.js';

const N = GW * GH;
const lin = (v) => Math.pow(v, 2.2);
const rgb = (hex) => [1, 3, 5].map((i) => lin(parseInt(hex.substr(i, 2), 16) / 255));
const CURVE = new Uint8Array(257).map((_, i) => 255 * Math.pow(i / 255, 0.8)); // light in the sand, a bit softer than linear
const SILT_RGB = ['#45494f', '#787d82', '#9fa4a8'];

// How each world is lit. sun = where the light comes from, hard = how deep the shadows are, water = moving light ripples
const MOOD = {
  beach: { sun: [-0.5, -0.75], tint: '#fff0d2', sky: '#d6dcff', hard: 0.6, water: 0 },
  harbour: { sun: [-0.62, -0.62], tint: '#ffdccb', sky: '#dcd0ff', hard: 0.6, water: 0 },
  desert: { sun: [-0.35, -0.88], tint: '#fff2cf', sky: '#ffc9a8', hard: 0.63, water: 0 },
  deepsea: { sun: [-0.15, -0.95], tint: '#ecfffb', sky: '#b4dcff', hard: 0.58, water: 1 },
  moon: { sun: [-0.66, -0.62], tint: '#ffffff', sky: '#b9c3f2', hard: 0.72, water: 0 },
};

// ---------------------------------------------------------------- shaders
const HEAD = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
const vec2 G=vec2(${GW}.,${GH}.); const float CELL=${CELL}.;
float sat(float x){return clamp(x,0.,1.);}
`;
const FULL = `#version 300 es
uniform float uFlip; out vec2 vUv;
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);vUv=p;gl_Position=vec4(p.x*2.-1.,(1.-p.y*2.)*uFlip,0.,1.);}`;

// A clearing vein. The sim holds f at 255 until the wave gets there, then it runs down: white heat, colour, dust. e = f/255, r = random
const BURN = `
float burnAt(float e,float r){return e>.998?0.:clamp(1.-e+(r-.5)*.16,0.001,1.);}
vec2 burn(float e,float r){ // x = white heat, y = coloured light
  if(e<=0.)return vec2(0); if(e>.998)return vec2(0,.24);
  float k=burnAt(e,r); return vec2(exp(-k*k*34.),1.15*exp(-k*.9)*smoothstep(0.,.12,e));
}`;

// One grain of sand, lit. q = from its middle, gap = how far to the next grain, mac = slope of the pile
const GRAIN = `
uniform vec3 uPal[27]; uniform vec3 uSun,uTint,uSky; uniform float uHard,uT,uPx; uniform sampler2D uNoise;
vec2 rnd2(float v){return fract(v*vec2(.7548777,.5698403)+.13);}
vec3 tone(int c,float v){
  int k=(c-1)*3; float r=fract(v*.6180339);
  vec3 a=mix(uPal[k],uPal[k+1],.42+.58*smoothstep(0.,.42,r));
  a=mix(a,uPal[k+2],.62*smoothstep(.72,1.,r));
  float s=fract(v*.3819660+.31);
  if(c==7)return a*(.82+.3*r);
  a=mix(a,uPal[k]*.42,.7*step(s,.05));
  return mix(a,mix(uPal[k+2],vec3(1),.35),.62*step(.965,s));
}
vec3 grain(int c,float v,vec2 q,float gap,vec2 mac,float lit,float wet,vec3 glow){
  vec2 r=rnd2(v*1.7+3.)-.5; float fine=sat((uPx-2.)*.35);
  vec3 m=texture(uNoise,q*.085+r).xyz-.5;
  float silt=c==7?1.:0.;
  vec3 a=tone(c,v);
  vec3 n=normalize(vec3((q*1.25+r*.8+m.yz*1.5)*fine*(1.-wet*.45)*(1.-silt*.35)+mac,1.));
  vec3 L=normalize(vec3(uSun.xy,.62));
  float nl=sat(dot(n,L)*1.12+.06), shade=mix(1.,lit,uHard);
  float crack=mix(1.,mix(.42,1.,smoothstep(0.,.3,gap)),fine*(1.-wet*.35));
  a=mix(a,pow(a,vec3(1.3))*.5,wet);
  vec3 light=uTint*nl*shade*1.9+uSky*(.24-.15*n.y)*(.5+.5*shade);
  vec3 o=a*light*crack+a*glow*(1.1-.3*nl)*crack;
  vec3 h=normalize(L+vec3(0,0,1)); float nh=sat(dot(n,h));
  float spec=mix(pow(nh,26.)*.16,pow(nh,70.)*1.1+pow(nh,12.)*.08,wet)*(1.-silt*.92);
  o+=(uTint*spec*(.25+.75*lit)+glow*spec*1.4)*crack;
  if(wet>.5){vec3 w=normalize(vec3(mac*1.7+m.yz*.45+q*.25,1.));float s=sat(dot(w,h));o+=mix(uTint,uSky,.25)*(pow(s,60.)*.85+pow(s,9.)*.085)*(.35+.65*lit);}
  return o;
}
// light caught by a few flat facets
float glint(vec2 q,float v,vec2 cell,float speed){
  float p=dot(cell,vec2(2.399,1.713))+v*.9;
  float t=max(0.,sin(uT*speed+p)); t*=t;t*=t;t*=t;t*=t;
  vec2 a=abs(q);
  return t*(exp(-dot(q,q)*9.)*1.5+exp(-a.x*11.-a.y*2.6)*.55+exp(-a.y*11.-a.x*2.6)*.55);
}
vec3 film(vec3 c){c=max(c,0.);vec3 k=max(c-.72,0.);c=min(c,.72)+.28*(1.-exp(-k/.42));return pow(c,vec3(1./2.2));}
`;

// Shape of the pile and of each colour in it: rg slope, b light, a how full
const FIELD = HEAD + `
uniform sampler2D uGrid; in vec2 vUv; out vec4 o;
void main(){
  ivec2 p=ivec2(vUv*G); int c0=int(texelFetch(uGrid,p,0).r*255.+.5)&15;
  float W=0.,occ=0.,li=0.,lw=0.; vec2 go=vec2(0),gs=vec2(0);
  for(int j=-3;j<=3;j++)for(int i=-3;i<=3;i++){
    ivec2 k=p+ivec2(i,j); vec2 f=vec2(i,j); float r=dot(f,f),w=exp(-r/5.5),l=exp(-r/2.5);
    vec4 t=texelFetch(uGrid,clamp(k,ivec2(0),ivec2(G)-1),0); int c=int(t.r*255.+.5)&15;
    if(k.y<0){t=vec4(0,0,0,1);c=0;}
    float s=c>0?(t.b>0.?smoothstep(.1,.6,t.b):1.):0.;
    occ+=w*s;W+=w;go+=f*w*s;gs+=f*w*(c==c0?1.:0.);li+=l*t.a;lw+=l;
  }
  vec2 n=-(go*1.25+(c0>0?gs*.85:vec2(0)))/W;
  o=vec4(clamp(n*.5+.5,0.,1.),li/lw,occ/W);
}`;

// What shines: clearing veins, and a little colour bouncing off the lit sand
const SHINE = HEAD + BURN + `
uniform sampler2D uGrid; uniform vec3 uPal[27]; in vec2 vUv; out vec4 o;
void main(){
  ivec2 p=ivec2(gl_FragCoord.xy)*2; vec3 s=vec3(0);
  for(int j=0;j<2;j++)for(int i=0;i<2;i++){
    ivec2 k=p+ivec2(i,j); vec4 t=texelFetch(uGrid,k,0); int c=int(t.r*255.+.5)&15;
    if(c==0||c>7)continue; int b=(c-1)*3;
    vec2 h=burn(t.b,.5);
    s+=mix(uPal[b+1],uPal[b+2],.22)*h.y*.62+mix(uPal[b+1],uPal[b+2],.5)*h.x*1.25;
    if(t.b==0.)s+=uPal[b+1]*t.a*.1;
  }
  o=vec4(s*.25,1);
}`;
const BLUR = HEAD + `
uniform sampler2D uA,uB; uniform vec2 uDir; uniform float uKeep; in vec2 vUv; out vec4 o;
void main(){
  vec3 s=texture(uA,vUv).rgb*.1964;
  s+=(texture(uA,vUv+uDir*1.41).rgb+texture(uA,vUv-uDir*1.41).rgb)*.2969;
  s+=(texture(uA,vUv+uDir*3.29).rgb+texture(uA,vUv-uDir*3.29).rgb)*.0945;
  s+=(texture(uA,vUv+uDir*5.18).rgb+texture(uA,vUv-uDir*5.18).rgb)*.0104;
  if(uKeep>0.)s=max(s,texture(uB,vUv).rgb*uKeep-.0006);
  o=vec4(s,1);
}`;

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

const MAIN = HEAD + BURN + GRAIN + `
uniform sampler2D uGrid,uField,uBack,uNear,uFar,uWall; uniform float uWalls,uWater,uDrain; in vec2 vUv; out vec4 o;
vec3 env(vec3 r){ // a warm room for the brass to look at
  float y=-r.y; vec3 c=mix(vec3(.10,.055,.05),vec3(.30,.20,.16),smoothstep(-1.,-.1,y));
  c=mix(c,vec3(.95,.86,.74),smoothstep(-.06,.34,y)); c=mix(c,vec3(.62,.60,.66),smoothstep(.45,1.,y));
  c+=vec3(2.6,2.3,1.9)*smoothstep(.34,.12,length(r.xy-vec2(-.52,-.62)));
  return c+vec3(.5,.42,.36)*smoothstep(.16,.02,abs(r.x-.72));
}
void main(){
  vec2 g=vUv*G; float aa=.75/uPx;
  // the polished edge of the glass mirrors what lies next to it
  g.x+=2.9*max(0.,1.6-g.x)-2.9*max(0.,g.x-G.x+1.6); g.y-=2.9*max(0.,g.y-G.y+1.6); vec2 vUv=g/G;
  vec4 fl=texture(uField,vUv), bk=texture(uBack,vUv);
  vec3 near=texture(uNear,vUv).rgb, far=texture(uFar,vUv).rgb, glow=near*1.15+far*.75;
  if(uDrain>0.){ // the floor is open: light from below
    float x=max(abs(g.x-G.x*.5)-uDrain,0.),y=G.y-g.y;
    glow+=vec3(1.,.62,.22)*sat(uDrain/14.)*(exp(-length(vec2(x*.8,y*.5))*.13)*1.5+exp(-length(vec2(x,y))*.03)*.3);
  }
  float cau=0.;
  if(uWater>0.){
    vec2 a=texture(uNoise,g/78.+vec2(uT*.021,uT*.013)).xy,b=texture(uNoise,g/61.-vec2(uT*.017,-uT*.019)).xy;
    float k=1.-abs(a.x+b.x-1.)*3.4; cau=uWater*pow(sat(k),5.)*(1.-vUv.y*.55);
  }
  // back wall: shadow of the sand, glow caught by the brass lines
  float sh=texture(uField,vUv+uSun.xy*vec2(.05,.036)).a;
  vec3 col=bk.rgb*bk.rgb*(.5+.5*fl.b)*(1.-.5*sh)*(1.+cau*1.4);
  col+=glow*(.10+bk.a*1.25)*(1.-.3*sh);
  float lit=fl.b; vec2 mac=(fl.xy-.5)*3.1;

  if(fl.a>.003){
    ivec2 ci=ivec2(g); float d1=9.,d2=9.,tw=0.,v1=0.; vec4 t1=vec4(0); vec2 q1=vec2(0),p1=vec2(0);
    for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
      ivec2 p=ci+ivec2(i,j); vec4 t=texelFetch(uGrid,p,0); int b=int(t.r*255.+.5),c=b&15;
      if(c==0||c>7)continue;
      float v=t.g*255.; vec2 pf=vec2(p),q=g-pf-.5,jt=(rnd2(v)-.5)*.88; float rad=.76+.26*fract(v*.2360679);
      if(t.b>0.){ // burning away: it shrinks and drifts
        float k=burnAt(t.b,fract(v*.414)); float s=smoothstep(.2,.95,k);
        q+=vec2(sin(v*1.7+k*7.)*.6,cos(v*2.3)*.45+k*.5)*s; rad*=1.-s*.93;
      }
      // a grain and a smaller one beside it
      vec2 qa=(q-jt)/rad,qb=(q+jt)/(rad*.8); float d=length(qa),e=length(qb);
      if(d<d1){d2=d1;d1=d;t1=t;v1=v;q1=qa;p1=pf;}else if(d<d2)d2=d;
      if(e<d1){d2=d1;d1=e;t1=t;v1=v+77.3;q1=qb;p1=pf;}else if(e<d2)d2=e;
      if(v>246.&&c!=7&&t.b==0.)tw+=glint(q-jt,v,pf,(b>15?.7:1.1)+fract(v*.37)*.8)*(b>15?1.7:1.);
    }
    if(d1<8.){
      int b=int(t1.r*255.+.5),c=b&15; float v=v1,wet=b>15?1.:0.;
      float al=smoothstep(.78+aa,.78-aa,d1); if(t1.b==0.)al=max(al,smoothstep(.72,.86,fl.a));
      // crest: the last grains before the air catch the sun
      float up=sat(dot(fl.xy-.5,uSun.xy)*5.5-.25)*smoothstep(1.,.62,fl.a)*lit;
      vec3 big=texture(uNoise,vec2(g.x/118.,g.y/52.)+float(c)*.37).xyz; // old layers in the pile
      vec3 s=grain(c,v,q1,d2-d1,mac+(big.yz-.5)*(.55+.5*wet),lit,wet,glow*1.1+cau*.9*lit*uTint);
      s*=.80+.40*big.x;
      if(c==7)s*=.62+.38*smoothstep(.0,.05,abs(texture(uNoise,g/46.).x-.5));
      s*=1.+up*(c==7?.5:1.1); s+=mix(tone(c,v),uTint,.35)*up*(c==7?.12:.42)*sat(.9-q1.y*.8-q1.x*.5)*(1.-.45*wet);
      s+=(uTint*(.35+.65*lit)+glow)*tw*(.35+.65*lit);
      if(t1.b>0.){
        int k=(c-1)*3; vec2 h=burn(t1.b,fract(v*.414)); 
        if(t1.b>.998){ // still waiting: it shimmers, and sparks jump ahead of the front
          h.y+=.3*pow(.5+.5*sin(uT*21.+v*.7-p1.x*.09),3.); float n=max(near.r,max(near.g,near.b)); h.x=smoothstep(.0,.35,n-.28-.5*fract(v*.414))*.9; h.y+=h.x*.6;
        }
        float core=sat(1.25-d1*1.7); core*=core; float em=burnAt(t1.b,fract(v*.414)); em*=em; h.y*=1.+1.6*em; // embers burn brighter as they get smaller
        vec3 hot=mix(uPal[k+1],uPal[k+2],.05+.6*core+.3*em)*h.y*(.14+.98*core)+mix(uPal[k+2],vec3(1),.45)*h.x*(.06+1.5*core);
        s=s*(1.-.6*sat(h.y))+hot*(.3+.7*smoothstep(0.,.34,d2-d1));
      }
      // sand pressed on glass is darkest right where it touches the wall behind
      col=mix(col*(1.-.45*sat(fl.a*1.6)),s,al);
    }
  }
  if(uWalls>0.){
    vec4 w=texture(uWall,vUv); float wd=w.x;
    float cs=texture(uWall,vUv+uSun.xy*vec2(.021,.015)).x;
    col*=1.-.62*smoothstep(-2.6,.6,cs)*step(wd,.0+aa*2.); col*=1.-.4*smoothstep(-1.5,0.,wd);
    float al=smoothstep(-aa,aa,wd);
    if(al>0.){
      float h=sat(wd/3.6),sl=(1.-h); vec2 dir=-w.yz/max(1.,length(w.yz));
      vec3 br=texture(uNoise,vec2(g.x/7.,g.y/150.)).xyz-.5,sm=texture(uNoise,g/46.).xyz;
      float gr=exp(-pow((wd-3.1)/.26,2.)); // a turned groove
      vec3 n=normalize(vec3(dir*(sl*sl*1.5+.05)+dir*gr*.5*sign(wd-3.1)+br.yz*.09+(sm.yz-.5)*.12,1.));
      vec3 r=reflect(vec3(0,0,-1),n),e=env(r+vec3(0,-.16,0));
      vec3 brass=vec3(.86,.56,.20); float fr=pow(1.-n.z,3.);
      vec3 m=e*mix(brass,vec3(1,.92,.78),fr)*(.72+.34*sm.x)*(.45+.55*lit)*(1.-.5*gr);
      m*=.55+.45*smoothstep(0.,.5,wd); m+=glow*mix(brass,vec3(1),.3)*(1.2+1.6*sl)+cau*.35*brass;
      col=mix(col,m,al);
    }
  }
  o=vec4(film(col)+(texelFetch(uNoise,ivec2(gl_FragCoord.xy)&255,0).w-.5)/200.,1);
}`;

// Blocks: pressed sand that is still one piece. Also the ghost and the light under it
const BLOCK_V = HEAD + `
layout(location=0) in vec4 aBox; layout(location=1) in vec4 aInf; uniform vec4 uView; uniform float uFlip;
out vec2 vP; flat out vec4 vI; flat out vec2 vS; flat out vec2 vO; out vec2 vUv;
void main(){
  vec2 k=vec2(gl_VertexID&1,gl_VertexID>>1); int nb=int(aInf.y+.5); vec2 s=aBox.zw;
  if(aInf.z<2.5){ if(k.x<.5&&(nb&64)==0)k.x-=1./s.x; if(k.x>.5&&(nb&4)==0)k.x+=1./s.x; if(k.y<.5&&(nb&1)==0)k.y-=1./s.y; if(k.y>.5&&(nb&16)==0)k.y+=1./s.y; }
  vP=k*s; vS=s; vI=aInf; vO=aBox.xy; vec2 g=aBox.xy+vP; vUv=g/G; vec2 u=(g-uView.xy)/uView.zw;
  gl_Position=vec4(u.x*2.-1.,(1.-u.y*2.)*uFlip,0.,1.);
}`;
const BLOCK = HEAD + GRAIN + `
in vec2 vP,vUv; flat in vec4 vI; flat in vec2 vS,vO; out vec4 o;
void main(){
  int ci0=int(vI.x+.5),c=ci0&15,nb=int(vI.y+.5),k=(c-1)*3; float wet=ci0>15?1.:0.,kind=vI.z,aa=.75/uPx;
  if(kind>2.5){ // light falling from the ghost to where it will land
    vec2 u=vP/vS; float ex=min((nb&64)>0?9.:vP.x,(nb&4)>0?9.:vS.x-vP.x),up=vI.w;
    float fade=up>.5?u.y*u.y:.55+.45*u.y; float a=(.20*smoothstep(0.,2.,ex)+.16*exp(-pow((ex-.5)*2.2,2.)))*fade;
    if(up<.5)a+=.5*exp(-(vS.y-vP.y)*.9)*smoothstep(0.,1.5,ex);
    vec3 b=pow(mix(uPal[k+1],uPal[k+2],.5),vec3(1./2.2)); o=vec4(b*a*.9,a*.25); return;
  }
  vec2 p=vP; bool n=(nb&1)>0,e=(nb&4)>0,s=(nb&16)>0,w=(nb&64)>0;
  float dx=9.,dy=9.,sx=0.,sy=0.,seam=9.;
  if(!w){dx=p.x;sx=-1.;} if(!e&&CELL-p.x<dx){dx=CELL-p.x;sx=1.;}
  if(!n){dy=p.y;sy=-1.;} if(!s&&CELL-p.y<dy){dy=CELL-p.y;sy=1.;}
  if(w)seam=min(seam,p.x); if(e)seam=min(seam,CELL-p.x); if(n)seam=min(seam,p.y); if(s)seam=min(seam,CELL-p.y);
  float R=3.,d=min(dx,dy); vec2 dir=dx<dy?vec2(sx,0):vec2(0,sy);
  if(dx<R&&dy<R){vec2 v=vec2(R-dx,R-dy);float l=length(v);d=R-l;dir=vec2(sx,sy)*v/max(l,.001);}
  // inside corners
  for(int i=0;i<4;i++){int bit=i==0?2:i==1?8:i==2?32:128; if((nb&bit)>0)continue;
    vec2 cn=vec2(i<2?CELL:0.,(i==1||i==2)?CELL:0.); bool a=i<2?e:w,b=(i==1||i==2)?s:n;
    if(a&&b){vec2 v=cn-p;float l=length(v);if(l<d){d=l;dir=v/max(l,.001);}}}
  // grains
  ivec2 ci=ivec2(floor(p)),off=ivec2(int(vI.w*199.),int(vI.w*71.)); float d1=9.,d2=9.,v1=0.,tw=0.; vec2 q1=vec2(0);
  for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){
    ivec2 f=ci+ivec2(i,j); float v=floor(texelFetch(uNoise,(f+off)&255,0).w*255.);
    vec2 q=p-vec2(f)-.5,jt=(rnd2(v)-.5)*.88; float rad=.76+.26*fract(v*.2360679); vec2 qa=(q-jt)/rad,qb=(q+jt)/(rad*.8); float l=length(qa),u=length(qb);
    if(l<d1){d2=d1;d1=l;v1=v;q1=qa;}else if(l<d2)d2=l; if(u<d1){d2=d1;d1=u;v1=v+77.3;q1=qb;}else if(u<d2)d2=u;
    if(v>247.)tw+=glint(q,v,vec2(f),1.3);
  }
  float rough=(.8-d1)*.5*sat(uPx*.4);
  float a=smoothstep(-aa,aa,d-.34+rough);
  float h=sat(d/3.4),sl=1.-h; vec2 mac=dir*sl*sl*1.5;
  vec3 big=texture(uNoise,(p+vec2(off))/60.).xyz; mac+=(big.yz-.5)*.5;
  float lit=.93+.07*big.x;
  vec3 col=grain(c,v1,q1,d2-d1,mac,lit,wet,vec3(0));
  float gro=exp(-seam*seam*1.1); col*=1.-.30*gro; col*=.82+.36*big.x;
  col*=.70+.30*smoothstep(.1,2.,d+.6);
  float rim=sat(dot(dir,uSun.xy))*smoothstep(3.2,.9,d)*smoothstep(-.1,.9,d); col+=mix(uPal[k+2],uTint,.3)*rim*.55;
  col+=uTint*tw*.8;
  if(wet>.5){vec3 hv=normalize(normalize(vec3(uSun.xy,.62))+vec3(0,0,1));col=col*.74+uTint*pow(sat(dot(normalize(vec3(mac*1.1,1.)),hv)),40.)*.55;}
  vec3 f=film(col);
  if(kind<.5){o=vec4(f*a,a);return;}
  // ghost
  float ring=exp(-pow((d-.75)/.5,2.))*a+.5*smoothstep(-1.,.2,d)*(1.-a);
  vec3 b=pow(mix(uPal[k+1],uPal[k+2],.55),vec3(1./2.2)); float al=.74,pl=.5+.5*sin(uT*4.);
  if(kind>1.5){ float hz=smoothstep(.42,.5,abs(fract((vP.x+vP.y+vO.x+vO.y)/5.)-.5)); f=mix(vec3(dot(f,vec3(.33)))*vec3(1.,.42,.36),vec3(.95,.39,.29),hz*.5); b=vec3(1.,.42,.32); al=.42; }
  o=vec4(f*a*al+b*ring*(.7+.25*pl),max(a*al,ring*.55));
}`;

const SPRITE_V = HEAD + `
uniform vec4 uBox; uniform float uFlip; out vec2 vUv,vG;
void main(){vec2 k=vec2(gl_VertexID&1,gl_VertexID>>1);vUv=k;vG=uBox.xy+k*uBox.zw;vec2 u=vG/G;gl_Position=vec4(u.x*2.-1.,(1.-u.y*2.)*uFlip,0.,1.);}`;
const SPRITE = HEAD + `
uniform sampler2D uTex,uNear,uFar,uField; uniform vec4 uBox; uniform vec3 uSun,uTint; uniform float uT,uSeed; in vec2 vUv,vG; out vec4 o;
void main(){
  vec4 t=texture(uTex,vUv); vec2 u=vG/G; float lit=texture(uField,u).b;
  vec3 glow=texture(uNear,u).rgb+texture(uFar,u).rgb*.7;
  float sh=textureLod(uTex,vUv+uSun.xy*.05,4.2).a*.8+textureLod(uTex,vUv,3.4).a*.5;
  vec3 c=t.rgb*(.72+.34*lit); c+=c*glow*1.6+glow*.12*t.a;
  // now and then a sheen runs over it, so you can find it in the sand
  float ph=fract(uT*.19+uSeed),x=(vG.x-uBox.x+(vG.y-uBox.y)*.5)/(uBox.z*1.5);
  float sw=exp(-pow((x-ph*3.2+.2)*9.,2.)); c+=(c*1.3+.16*t.a)*sw;
  float aura=textureLod(uTex,vUv,4.6).a*(1.-t.a);
  o=vec4(c+aura*uTint*(.05+.05*sin(uT*2.+uSeed*6.)),t.a+(1.-t.a)*sat(sh)*.8);
}`;

// Specks floating in the light
const MOTE_V = HEAD + `
uniform sampler2D uField; uniform float uT,uPx,uWater,uSlow; uniform vec3 uGlow; out float vA;
float h(float n){return fract(sin(n*12.9898)*43758.5453);}
void main(){
  float i=float(gl_VertexID),a=h(i+1.),b=h(i+7.3),c=h(i+3.1); float up=mix(-.6,2.4,uWater)*(.4+c)*uSlow;
  vec2 p=vec2(a*G.x+sin(uT*.23*(.5+b)+i)*7.,mod(b*G.y-uT*up,G.y)); p.x=mod(p.x+uT*.5*(c-.5),G.x);
  float occ=textureLod(uField,p/G,0.).a; vA=(1.-smoothstep(.0,.25,occ))*(.25+.75*pow(.5+.5*sin(uT*(.5+c)+i*2.),2.))*smoothstep(0.,10.,p.y)*smoothstep(1.1,.1,p.y/G.y);
  gl_Position=vec4(p.x/G.x*2.-1.,1.-p.y/G.y*2.,0,1); gl_PointSize=uPx*(.5+c*c*1.5)*1.6;
}`;
const MOTE = HEAD + `uniform vec3 uGlow; uniform float uWater; in float vA; out vec4 o;
void main(){vec2 q=gl_PointCoord*2.-1.;float r=length(q);float m=exp(-r*r*4.)-.018;float ring=uWater*.5*exp(-pow((r-.72)*7.,2.));o=vec4(pow(uGlow,vec3(.45))*max(m+ring,0.)*vA*.42,0);}`;

const GLASS = HEAD + `
uniform sampler2D uPane,uNear,uFar; uniform float uDanger,uPulse,uTilt,uPx,uT; uniform vec3 uGlow,uTint; in vec2 vUv; out vec4 o;
void main(){
  vec2 g=vUv*G; vec4 p=texture(uPane,vUv); float win=texture(uPane,vUv+vec2(uTilt*.09,0.)).g;
  vec3 near=texture(uNear,vUv).rgb,far=texture(uFar,vUv).rgb,bl=near*.24+far*.55;
  vec3 a=pow(bl,vec3(.62))*.62*smoothstep(.015,.3,max(bl.r,max(bl.g,bl.b)));
  vec3 sky=pow(uGlow,vec3(1./2.2)); float x=min(g.x,G.x-g.x);
  a+=mix(vec3(.72,.95,.92),sky,.5)*p.r*.42+p.r*pow(near*1.6+far,vec3(.6))*1.1;
  a+=mix(vec3(1),sky,.6)*win*(.044+.03*p.b)+sky*p.b*.012;
  float al=p.a*.8;
  // the limit: a dashed line etched in the glass
  float ly=abs(g.y-${LIMIT}.); float dash=smoothstep(.3,.3+.5/uPx,abs(fract(g.x/5.)-.5));
  float beat=uDanger*(.62+.38*uPulse);
  if(ly<9.){ float l=sat((.22-ly)*uPx+.5)*dash; vec3 w=mix(vec3(1.,.95,.85)*.2,vec3(1.,.50,.36)*1.05,sat(beat*1.5)); a+=w*l+vec3(1.,.28,.18)*exp(-ly*.75)*beat*.42; al+=l*.1; }
  if(uDanger>0.){
    float e=exp(-g.y/24.)*.62+exp(-x/5.)*.5*smoothstep(1.1,.0,vUv.y)+.05;
    a+=vec3(.95,.20,.13)*e*beat*.72; al+=e*beat*.3;
  }
  o=vec4(a,sat(al));
}`;

// ---------------------------------------------------------------- small helpers
function noisePixels() { // r = soft clouds, gb = their slope, a = white noise
  const S = 256, h = new Float32Array(S * S), px = new Uint8Array(S * S * 4);
  let s = 1234567; const rnd = () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9e3779b9 | 0) >>> 0) / 4294967296;
  let amp = 0.5;
  for (const f of [4, 8, 16, 32, 64]) {
    const g = new Float32Array(f * f).map(rnd), st = S / f, e = (t) => t * t * t * (t * (t * 6 - 15) + 10);
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const gx = Math.floor(x / st), gy = Math.floor(y / st), u = e(x / st - gx), v = e(y / st - gy), gx1 = (gx + 1) % f, gy1 = (gy + 1) % f;
      h[y * S + x] += amp * ((g[gy * f + gx] * (1 - u) + g[gy * f + gx1] * u) * (1 - v) + (g[gy1 * f + gx] * (1 - u) + g[gy1 * f + gx1] * u) * v);
    }
    amp *= 0.55;
  }
  let lo = 9, hi = -9; for (const v of h) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const at = (a, b) => (h[((b + S) % S) * S + (a + S) % S] - lo) / (hi - lo), i = (y * S + x) * 4;
    px[i] = at(x, y) * 255; px[i + 1] = 127.5 + (at(x + 1, y) - at(x - 1, y)) * 900; px[i + 2] = 127.5 + (at(x, y + 1) - at(x, y - 1)) * 900; px[i + 3] = rnd() * 256;
  }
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
const SS = 2, PAD = 8;
function wallField(mask0) {
  // small round lumps are pegs: take them out and put true circles back
  const mask = mask0.slice(), seen = new Uint8Array(N), pegs = [];
  for (let i = 0; i < N; i++) {
    if (!mask[i] || seen[i]) continue; const q = [i]; seen[i] = 1; let x0 = GW, x1 = 0, y0 = GH, y1 = 0;
    for (let k = 0; k < q.length; k++) { const j = q[k], x = j % GW, y = (j - x) / GW; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); for (const [d, ok] of [[1, x < GW - 1], [-1, x > 0], [GW, y < GH - 1], [-GW, y > 0]]) if (ok && mask[j + d] && !seen[j + d]) { seen[j + d] = 1; q.push(j + d); } }
    const w = x1 - x0 + 1, h = y1 - y0 + 1, full = q.length / (w * h);
    if (w < 30 && w > 3 && Math.abs(w - h) < 2 && full > 0.6 && full < 0.93) { pegs.push([(x0 + x1 + 1) / 2, (y0 + y1 + 1) / 2, Math.sqrt(q.length / Math.PI) + 0.15]); for (const j of q) mask[j] = 0; }
  }
  const W = GW * SS + PAD * 2, H = GH * SS + PAD * 2;
  const cl = (v, m) => v < 0 ? 0 : v > m ? m : v;
  const on = new Uint8Array(W * H); for (let y = 0; y < H; y++) { const r = cl((y - PAD) >> 1, GH - 1) * GW; for (let x = 0; x < W; x++) on[y * W + x] = mask[r + cl((x - PAD) >> 1, GW - 1)]; }
  const far = (want) => { // steps to the nearest cell that is `want`: one sweep down, one up
    const d = new Float32Array(W * H), A = 1, B = Math.SQRT2, near = (i, j, k) => { if (d[j] + k < d[i]) d[i] = d[j] + k; };
    for (let i = 0; i < d.length; i++) d[i] = on[i] === want ? 0 : 99;
    for (let y = 1; y < H; y++) for (let x = 1, i = y * W + 1; x < W - 1; x++, i++) if (d[i]) { near(i, i - 1, A); near(i, i - W, A); near(i, i - W - 1, B); near(i, i - W + 1, B); }
    for (let y = H - 2; y >= 0; y--) for (let x = W - 2, i = y * W + x; x > 0; x--, i--) if (d[i]) { near(i, i + 1, A); near(i, i + W, A); near(i, i + W + 1, B); near(i, i + W - 1, B); }
    return d;
  };
  const a = far(0), b = far(1); let d = new Float32Array(W * H), o = new Float32Array(W * H);
  for (let i = 0; i < d.length; i++) d[i] = Math.max(-9, Math.min(9, (a[i] - b[i]) / SS));
  for (let pass = 0; pass < 3; pass++) for (const [st, n, ln, m] of [[1, W, W, H], [W, H, 1, W]]) { // three box blurs make a soft one
    const R = 3, k = 1 / (R * 2 + 1);
    for (let j = 0; j < m; j++) { const q = j * ln; let s = d[q] * (R + 1); for (let x = 1; x <= R; x++) s += d[q + x * st]; for (let x = 0; x < n; x++) { o[q + x * st] = s * k; s += d[q + cl(x + R + 1, n - 1) * st] - d[q + cl(x - R, n - 1) * st]; } }
    const t = d; d = o; o = t;
  }
  const w = GW * SS, h = GH * SS, out = new Float32Array(w * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y + PAD) * W + x + PAD, o = (y * w + x) * 4;
    out[o] = d[i] + 0.12; out[o + 1] = d[i + 1] - d[i - 1]; out[o + 2] = d[i + W] - d[i - W];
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
    this.light = new Float32Array(N).fill(1); this.px = new Uint8Array(N * 4); this.cell = new Uint8Array(N); this.wallMask = new Uint8Array(N);
    this.inst = new Float32Array(8 * 256); this.pulse = 0; this.art = {}; this.slow = { n: 0, sum: 0, last: 0, tried: 0 };
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.lost = true; });
    canvas.addEventListener('webglcontextrestored', () => { this.lost = false; this.start(); });
    this.start();
  }

  start() {
    const gl = this.gl = this.canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: false });
    if (!gl) throw new Error('This browser has no WebGL2');
    const half = gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float');
    this.hdr = half ? [gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT] : [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE];
    this.pr = {}; for (const [k, v, f] of [['field', FULL, FIELD], ['shine', FULL, SHINE], ['blur', FULL, BLUR], ['back', FULL, BACK], ['pane', FULL, PANE], ['main', FULL, MAIN], ['block', BLOCK_V, BLOCK], ['sprite', SPRITE_V, SPRITE], ['mote', MOTE_V, MOTE], ['glass', FULL, GLASS]]) this.pr[k] = this.program(k, v, f);
    this.empty = gl.createVertexArray();
    this.vao = gl.createVertexArray(); this.vbo = gl.createBuffer();
    gl.bindVertexArray(this.vao); gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo); gl.bufferData(gl.ARRAY_BUFFER, this.inst.byteLength, gl.DYNAMIC_DRAW);
    for (let i = 0; i < 2; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 32, i * 16); gl.vertexAttribDivisor(i, 1); }
    const C = gl.CLAMP_TO_EDGE, L = gl.LINEAR;
    this.grid = this.tex(GW, GH, [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE], gl.NEAREST, C);
    this.noise = this.tex(256, 256, [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE], L, gl.REPEAT, noisePixels());
    this.wall = this.tex(GW * SS, GH * SS, [gl.RGBA16F, gl.RGBA, gl.FLOAT], L, C, new Float32Array(GW * GH * SS * SS * 4).fill(-9));
    this.field = this.target(GW, GH);
    this.n0 = this.target(GW / 2, GH / 2, this.hdr); this.n1 = this.target(GW / 2, GH / 2, this.hdr);
    this.f0 = this.target(GW / 4, GH / 4, this.hdr); this.f1 = this.target(GW / 4, GH / 4, this.hdr); this.f2 = this.target(GW / 4, GH / 4, this.hdr);
    this.back = this.pane = this.shot = null; this.wallMask.fill(0); this.walls = false; this.thingTex = {};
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
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.texImage2D(gl.TEXTURE_2D, 0, i, w, h, 0, f, t, data);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, filter], [gl.TEXTURE_MAG_FILTER, filter], [gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, wrap]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    return x;
  }
  target(w, h, fmt) {
    const gl = this.gl, tex = this.tex(w, h, fmt || [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE], gl.LINEAR, gl.CLAMP_TO_EDGE), fb = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); return { tex, fb, w, h };
  }
  free(t) { if (t) { this.gl.deleteTexture(t.tex); this.gl.deleteFramebuffer(t.fb); } }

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

  loadThing(id) {
    const gl = this.gl, t = THINGS[id], K = 12, P = 2;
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
    if (!this.pane || this.pane.w !== cw || this.pane.h !== ch) { this.free(this.back); this.free(this.pane); this.back = this.target(cw, ch); this.pane = this.target(cw, ch); this.baked = false; }
    this.uPx = cw / GW;
  }

  // id, index or an entry of WORLDS
  world(w) {
    const W = typeof w === 'number' ? WORLDS[w] : typeof w === 'string' ? WORLDS.find((a) => a.id === w) : w;
    this.W = W || WORLDS[0]; this.id = this.W.id; const m = MOOD[this.id] || MOOD.beach;
    this.sunny = m;
    this.common = { uPal: new Float32Array([...this.W.sand, SILT_RGB, SILT_RGB, SILT_RGB].flat().flatMap(rgb)), uSun: [...m.sun, 0], uTint: rgb(m.tint), uSky: rgb(m.sky), uHard: m.hard, uWater: m.water, uGlow: rgb(this.W.glow), uTop: rgb(this.W.inside[0]), uBot: rgb(this.W.inside[1]), uNoise: this.noise, uGrid: this.grid, uField: this.field, uSlow: this.W.gravity };
    this.baked = false;
  }

  // Everything the small passes need, from the sim: 4 bytes per grain = what | wet, random, glow, light
  read(sim) {
    const { c, v, f, w } = sim, P = this.px, L = this.light, C = this.cell, M = this.wallMask; let walls = 0, moved = false;
    for (let i = 0; i < N; i++) { const a = c[i]; C[i] = a; const b = a === WALL ? 1 : 0; walls += b; if (M[i] !== b) { M[i] = b; moved = true; } }
    if (moved && !this.lost) { this.walls = walls > 0; const gl = this.gl; gl.bindTexture(gl.TEXTURE_2D, this.wall); if (walls) gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, GW * SS, GH * SS, gl.RGBA, gl.FLOAT, wallField(M)); }
    // treasures lie in the sand: fill the corners of their box with what's next to it
    for (const t of sim.things || []) {
      const s = THINGS[t.type]; if (!s || t.got) continue; const x0 = Math.round(t.x), y0 = Math.round(t.y);
      for (let y = Math.max(0, y0); y < Math.min(GH, y0 + s.h); y++) {
        const l = x0 > 0 ? c[y * GW + x0 - 1] : 0, r = x0 + s.w < GW ? c[y * GW + x0 + s.w] : 0;
        for (let x = Math.max(0, x0); x < Math.min(GW, x0 + s.w); x++) { const i = y * GW + x; if (C[i] !== THING) continue; const a = x - x0 < s.w / 2 ? (l && l < WALL ? l : r) : (r && r < WALL ? r : l); C[i] = a < WALL ? a : THING; }
      }
    }
    // blocks in the air throw shade too
    const S = this.shade || (this.shade = new Uint8Array(N)); S.set(C);
    for (const b of sim.falling || []) for (const [bx, by] of b.piece.cells) {
      const x0 = Math.round(b.x) + bx * CELL, y0 = Math.round(b.y) + by * CELL;
      for (let y = Math.max(0, y0); y < Math.min(GH, y0 + CELL); y++) for (let x = Math.max(0, x0); x < Math.min(GW, x0 + CELL); x++) S[y * GW + x] = 1;
    }
    // light comes in at the top and sinks away in the sand
    const sl = Math.min(0.6, -this.sunny.sun[0] * 0.8), k = 0.13, mid = 1 - sl - 2 * k; let prev = this.r0 || (this.r0 = new Float32Array(GW)), now = this.r1 || (this.r1 = new Float32Array(GW)); prev.fill(1);
    for (let y = 0, i = 0; y < GH; y++) {
      for (let x = 0; x < GW; x++, i++) {
        const a = prev[x ? x - 1 : 0], b = prev[x], d = prev[x < GW - 1 ? x + 1 : x]; let l = a * (sl + k) + b * mid + d * k;
        const fi = f[i], out = S[i] && !fi ? l * 0.945 : Math.min(1, l * 1.004 + 0.004);
        now[x] = out; L[i] += (l - L[i]) * 0.4;
        const o = i * 4; P[o] = C[i] | (w && w[i] && C[i] < WALL ? 16 : 0); P[o + 1] = c[i] === THING ? (i * 167 + (i >> 5) * 31) & 255 : v[i]; P[o + 2] = fi; P[o + 3] = CURVE[L[i] * 255 | 0];
      }
      const t = prev; prev = now; now = t;
    }
  }

  // Blocks of a piece as instances: box, then colour, which neighbours, kind, seed
  blocks(n, piece, x, y, kind, seed = 0) {
    const at = {}; for (const [bx, by, c] of piece.cells) at[bx + ',' + by] = c;
    const D = [[0, -1], [1, -1], [1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1]];
    for (const [bx, by, c] of piece.cells) { if (n >= 250) break; let m = 0; D.forEach(([dx, dy], i) => { if (at[(bx + dx) + ',' + (by + dy)]) m |= 1 << i; }); this.inst.set([x + bx * CELL, y + by * CELL, CELL, CELL, piece.wet ? c + 16 : c, m, kind, ((bx * 7 + by * 13 + c * 5 + seed) % 64) / 64 + 0.008], n++ * 8); }
    return n;
  }
  // Light around the ghost: a column coming down on it, and one going on if it still has to fall
  beams(n, piece, gx, gy, c) {
    const low = {}, top = {}; for (const [bx, by, k] of piece.cells) { if (!low[bx] || low[bx][0] < by) low[bx] = [by, k]; if (!top[bx] || top[bx][0] > by) top[bx] = [by, k]; }
    gx = Math.round(gx); gy = Math.round(gy); const down = []; let gap = GH;
    for (const bx in low) {
      const i = +bx, x0 = gx + i * CELL, side = (t) => (low[i - 1] && t ? 64 : 0) | (low[i + 1] && t ? 4 : 0), y0 = gy + (low[bx][0] + 1) * CELL, y1 = gy + top[bx][0] * CELL, h = Math.min(y1, 64); let y = y0;
      if (h > 0) this.inst.set([x0, y1 - h, CELL, h, top[bx][1], side(1), 3, 1], n++ * 8);
      down: for (; y < GH; y++) { if (y < 0) continue; for (let x = Math.max(0, x0); x < Math.min(GW, x0 + CELL); x++) if (c[y * GW + x]) break down; }
      gap = Math.min(gap, y - y0); down.push([x0, y0, CELL, y - y0, low[bx][1], side(1), 3, 0]);
    }
    if (gap > 2) for (const d of down) this.inst.set(d, n++ * 8);
    return n;
  }
  drawBlocks(n, view, flip, uPx) {
    if (!n) return; const gl = this.gl; gl.bindVertexArray(this.vao); gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo); gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.inst.subarray(0, n * 8));
    this.use('block', { uView: view, uFlip: flip, uT: this.t || 0, uPx }); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
  }

  draw(sim, t, { ghost = null, danger = 0 } = {}) {
    if (this.lost) return; this.pace();
    if (sim.busy === false && !ghost && danger < 0.05 && (this.skip = !this.skip)) return; // nothing moves: half the frames will do
    const gl = this.gl, dt = Math.min(0.1, Math.max(0, t - (this.t ?? t))); this.t = t;
    this.pulse += dt * (3 + danger * 5); const beat = Math.pow(0.5 + 0.5 * Math.sin(this.pulse), 1.6);
    gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.disable(gl.SCISSOR_TEST);
    if (!this.baked) { this.pass('back', this.back, { uPx: this.uPx }); this.pass('pane', this.pane, { uPx: this.uPx }); this.baked = true; }
    this.read(sim); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.grid); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, GW, GH, gl.RGBA, gl.UNSIGNED_BYTE, this.px);
    this.pass('field', this.field);
    const n = this.n0, f = this.f0;
    this.pass('shine', n); this.pass('blur', this.n1, { uA: n, uB: n, uDir: [1 / n.w, 0], uKeep: 0 }); this.pass('blur', n, { uA: this.n1, uB: n === this.n0 ? this.n1 : n, uDir: [0, 1 / n.h], uKeep: 0 });
    this.pass('blur', this.f1, { uA: n, uB: this.f2, uDir: [1.7 / f.w, 0], uKeep: Math.pow(0.9, dt * 60) }); this.pass('blur', f, { uA: this.f1, uB: this.f1, uDir: [0, 1.7 / f.h], uKeep: 0 });
    { const k = this.f2; this.f2 = this.f0; this.f0 = k; } const far = this.f2;
    const s = { uT: t, uPx: this.uPx, uNear: n, uFar: far };
    this.pass('main', null, { ...s, uBack: this.back, uWall: this.wall, uWalls: this.walls ? 1 : 0, uDrain: Math.min(GW / 2, (sim.draining || 0) * 1.6) });
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    this.use('mote', { ...s }); gl.bindVertexArray(this.empty); gl.drawArrays(gl.POINTS, 0, 34);
    (sim.things || []).forEach((o, i) => { const z = THINGS[o.type], tex = this.thingTex[o.type]; if (!z || !tex || o.got) return; this.use('sprite', { ...s, uFlip: 1, uTex: tex, uBox: [o.x - 2, o.y - 2, z.w + 4, z.h + 4], uSeed: i * 0.37 }); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); });
    let m = 0; (sim.falling || []).forEach((b) => { m = this.blocks(m, b.piece, b.x, b.y, 0); });
    if (ghost && ghost.piece) { if (ghost.ok) m = this.beams(m, ghost.piece, ghost.gx, ghost.gy, sim.c); m = this.blocks(m, ghost.piece, ghost.gx, ghost.gy, ghost.ok ? 1 : 2); }
    this.drawBlocks(m, [0, 0, GW, GH], 1, this.uPx);
    this.tilt = (this.tilt || 0) + ((sim.tiltNow || 0) - (this.tilt || 0)) * Math.min(1, dt * 8);
    this.pass('glass', null, { ...s, uPane: this.pane, uDanger: danger, uPulse: beat, uTilt: this.tilt });
    gl.disable(gl.BLEND);
  }

  // A piece on its own. pxPerBlock is in CSS pixels; the canvas itself is as sharp as the screen (dpr times bigger), styled to w x h blocks
  pieceImage(piece, pxPerBlock) {
    const gl = this.gl, px = pxPerBlock * Math.min(3, Math.max(1, this.dpr)), out = document.createElement('canvas'), w = out.width = Math.max(1, Math.round(piece.w * px)), h = out.height = Math.max(1, Math.round(piece.h * px));
    out.style.width = piece.w * pxPerBlock + 'px'; out.style.height = piece.h * pxPerBlock + 'px'; if (this.lost) return out;
    const k = px < 60 ? 2 : 1, W = w * k, H = h * k, T = this.target(W, H);
    gl.viewport(0, 0, W, H); gl.disable(gl.SCISSOR_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const keep = this.t; this.t = 0.4; this.drawBlocks(this.blocks(0, piece, 0, 0, 0), [0, 0, piece.w * CELL, piece.h * CELL], -1, (px * k) / CELL); this.t = keep; gl.disable(gl.BLEND);
    const d = new Uint8ClampedArray(W * H * 4); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, d); gl.bindFramebuffer(gl.FRAMEBUFFER, null); this.free(T);
    for (let i = 0; i < d.length; i += 4) { const a = d[i + 3]; if (a && a < 255) { const q = 255 / a; d[i] *= q; d[i + 1] *= q; d[i + 2] *= q; } }
    const img = new ImageData(d, W, H), x = out.getContext('2d'); if (k === 1) { x.putImageData(img, 0, 0); return out; }
    const big = document.createElement('canvas'); big.width = W; big.height = H; big.getContext('2d').putImageData(img, 0, 0); x.imageSmoothingQuality = 'high'; x.drawImage(big, 0, 0, w, h); return out;
  }

  // Watch the frame rate; draw fewer pixels when it stays low, and go back if that didn't help
  pace() {
    if (!this.auto) return; const s = this.slow, now = performance.now(), d = now - s.last; s.last = now; if (d > 120) { s.n = s.sum = 0; return; }
    s.sum += d; if (++s.n < 90) return; const ms = s.sum / s.n; s.n = s.sum = 0;
    if (s.before && ms > s.before * 0.9) { this.q = s.was; s.before = 0; s.tried = 9; this.resize(this.w, this.h, this.dpr); return; }
    s.before = 0; if (ms > 21 && s.tried < 3 && this.q > 0.55) { s.before = ms; s.was = this.q; s.tried++; this.q *= 0.8; this.resize(this.w, this.h, this.dpr); }
  }
}
