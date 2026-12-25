/* A live 3D city drawn with WebGL 2, no libraries. Real perspective, sun shadows, glass that mirrors the sky, drifting clouds,
   traffic, water in harbour cities, and landmarks turned into solid shapes from their outlines.
   It rests when nobody has touched the page for a while, lowers its resolution on slow devices, and hands over to scene.js if it can't run. */
window.City3D = (() => {
  const LOOK = {
    day: { bloom: 0.07, sky: [[36, 103, 180], [79, 151, 216], [156, 203, 236], [222, 236, 241]], fog: [200, 220, 234], fogD: 2100, sun: [.62, .62, -.48], sunC: [1.5, 1.38, 1.14], amb: [.5, .58, .7], lit: 0, glow: [1, .95, .8], star: 0, cloudA: [255, 255, 255], cloudB: [150, 172, 200], cover: .5 },
    dawn: { bloom: 0.13, sky: [[34, 48, 95], [108, 90, 140], [213, 138, 146], [255, 204, 164]], fog: [232, 172, 156], fogD: 1550, sun: [-.15, .15, 1], sunC: [1.7, 1.0, .66], amb: [.46, .38, .5], lit: .16, glow: [1, .75, .5], star: .25, cloudA: [255, 200, 172], cloudB: [116, 86, 130], cover: .46 },
    dusk: { bloom: 0.34, sky: [[25, 26, 69], [89, 51, 111], [198, 90, 104], [255, 166, 106]], fog: [220, 124, 102], fogD: 1500, sun: [.15, .12, 1], sunC: [1.8, .74, .36], amb: [.38, .28, .44], lit: .36, glow: [1, .6, .32], star: .35, cloudA: [255, 152, 110], cloudB: [86, 48, 98], cover: .46 },
    night: { bloom: 0.8, sky: [[4, 7, 20], [10, 19, 48], [24, 38, 78], [54, 70, 112]], fog: [40, 52, 90], fogD: 2100, sun: [.15, .4, 1], sunC: [.13, .17, .3], amb: [.1, .125, .23], lit: .42, glow: [.3, .35, .5], star: 1, cloudA: [74, 88, 128], cloudB: [16, 22, 46], cover: .55 }
  };
  const VIEW = { today: [0, 128, 0, 0, 0], focus: [-6, 92, 50, -.07, .015], learn: [10, 158, -10, .1, -.05], me: [0, 205, -50, -.04, -.11], zen: [0, 112, 20, 0, 0] };
  const WALL = [[.36, .46, .56], [.7, .66, .58], [.5, .54, .59], [.58, .4, .31], [.42, .46, .52], [.78, .74, .66], [.28, .38, .47], [.64, .56, .48]], LAY = [0, 1, 2, 1, 0, 3, 0, 1];
  const rand = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const ease = t => t < 0 ? 0 : t > 1 ? 1 : 1 - Math.pow(1 - t, 3), lerp = (a, b, t) => Array.isArray(a) ? a.map((v, i) => v + (b[i] - v) * t) : a + (b - a) * t;
  const unit = v => { const l = Math.hypot(...v); return v.map(x => x / l); }, sq = c => c.map(v => (v / 255) ** 2);

  /* ================= shaders ================= */
  const HEAD = `#version 300 es
precision highp float; precision highp sampler2DShadow;
uniform vec3 uSk0,uSk1,uSk2,uSk3,uFog,uSun,uSunC,uAmb,uGlow,uCam; uniform float uT,uLit,uFogD,uStar,uWet,uSnow,uDry;
float h1(float n){return fract(sin(n*12.9898)*43758.5453);} float h2(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
vec3 skyC(vec3 d){float t=1.-clamp(d.y/.56,0.,1.);vec3 c=t<.38?mix(uSk0,uSk1,t/.38):t<.78?mix(uSk1,uSk2,(t-.38)/.4):mix(uSk2,uSk3,(t-.78)/.22);float g=max(dot(d,uSun),0.);return c+uGlow*(pow(g,40.)*.32+pow(g,7.)*.14);}
vec3 haze(vec3 c,vec3 p){vec3 v=p-uCam;float d=length(v);float f=1.-exp(-pow(d/uFogD,1.35));return mix(c,mix(uFog,skyC(normalize(vec3(v.x,max(v.y,0.)*.4+6.,v.z))),.45),clamp(f*(1.-clamp(p.y/900.,0.,.35)),0.,1.));}
float drift(vec2 p){p=p*.0032+vec2(uT*.012,uT*.005);return mix(1.,.36+.64*smoothstep(.62,.4,ns(p)*.65+ns(p*2.3+7.)*.35),uDry);}
vec4 show(vec3 c){c=mix(c,1.-exp(-c*1.25),smoothstep(.6,1.4,max(c.r,max(c.g,c.b))));return vec4(sqrt(max(c,0.)),1.);}
`;
  const SHADOW = `uniform sampler2DShadow uMap; uniform mat4 uLP; uniform float uSh;
float shade(vec3 p,vec3 n){vec4 q=uLP*vec4(p+n*1.1,1.);vec3 s=q.xyz*.5+.5;if(s.x<0.||s.x>1.||s.y<0.||s.y>1.||s.z>1.)return 1.;float r=0.,e=.7/2048.;s.z-=.0009;
r+=texture(uMap,s+vec3(-e,-e,0));r+=texture(uMap,s+vec3(e,-e,0));r+=texture(uMap,s+vec3(-e,e,0));r+=texture(uMap,s+vec3(e,e,0));return mix(1.,r*.25,uSh);}
`;
  const CITY_V = `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec3 aC;layout(location=3) in vec4 aU;layout(location=4) in vec3 aI;
uniform mat4 uVP;uniform float uGrow,uFlip;out vec3 vP,vN,vC;out vec4 vU;flat out vec3 vI;
void main(){float t=clamp(uGrow*1.7-aI.z*.7,0.,1.);t=1.-pow(1.-t,3.);vec3 p=aP;p.y*=t;if(aI.y>4.5&&aI.y<5.5)p.x+=sin(uT*1.3+aP.z*.7+aP.x)*.012*p.y;if(aI.y>5.5&&aI.y<6.5)p+=vec3(sin(uT*.05+aI.x)*46.,sin(uT*.21+aI.x*3.)*7.,cos(uT*.04+aI.x)*20.);vP=p;vN=aN;vC=aC;vU=aU;vI=aI;p.y*=uFlip;gl_Position=uVP*vec4(p,1.);}`;
  /* window layouts: 0 glass, 1 punched, 2 ribbons, 3 fins, 5 leaves, 8 lattice, 9 plain, 10 clock face */
  const CITY_F = SHADOW + `in vec3 vP,vN,vC;in vec4 vU;flat in vec3 vI;out vec4 o;
void main(){vec3 n=normalize(vN),v=normalize(vP-uCam),alb=vC*vC;float lay=vI.y,ndl=max(dot(n,uSun),0.),sh=ndl>0.?shade(vP,n)*drift(vP.xz+vP.y*.4):0.;vec3 emi=vec3(0),spec=vec3(0);
float ao=mix(.5,1.,smoothstep(0.,26.,vP.y));
if(lay>5.5&&lay<6.5&&(uLit>.2||uWet>.01||uSnow>.01))discard;
if(lay>7.5&&lay<8.5){vec2 q=vU.xy/vec2(7.,7.);vec2 w=fwidth(q);float a=abs(fract(q.x+q.y)-.5),b=abs(fract(q.x-q.y)-.5),k=abs(fract(q.y)-.5);float far=smoothstep(.35,.8,max(w.x,w.y));float m=max(max(step(.36,a),step(.36,b)),step(.4,k));if(vU.x<1.6||vU.z-vU.x<1.6)m=1.;if(m<.5&&h2(gl_FragCoord.xy)>far*.75)discard;emi=alb*vec3(1.6,1.05,.5)*uLit*(1.1+.25*sin(uT*2.+vP.y*.05));}
else if(n.y>.5&&lay<4.5){vec2 e=min(vU.xy,vU.zw-vU.xy);float rim=1.-smoothstep(.5,1.1,min(e.x,e.y));alb=mix(vec3(.2,.21,.225)*(.8+.35*ns(vP.xz*.35)),alb*1.1,rim);alb=mix(alb,vec3(.8,.84,.9),uSnow*smoothstep(.1,.45,ns(vP.xz*.12)+.35)*.94);ao=1.;}
else if(lay<4.5){vec2 cell=lay<.5?vec2(2.6,3.7):lay<1.5?vec2(3.6,3.6):lay<2.5?vec2(5.,3.7):vec2(2.2,3.8);vec2 cnt=max(vec2(1.),floor(vU.zw/cell+.5));vec2 q=vU.xy/vU.zw*cnt,w=fwidth(q),id=floor(q),f=fract(q);
vec2 a=lay<.5?vec2(.06,.12):lay<1.5?vec2(.24,.24):lay<2.5?vec2(.02,.3):vec2(.2,.06);vec2 aa=max(w,vec2(.02));vec2 m2=smoothstep(a-aa,a+aa,f)*(1.-smoothstep(1.-a-aa,1.-a+aa,f));float cov=(1.-2.*a.x)*(1.-2.*a.y),far=smoothstep(.45,1.1,max(w.x,w.y)),m=mix(m2.x*m2.y,cov,far);if(vU.y>vU.w-1.3)m=0.;
float r=h2(id+vI.x*7.1),slot=floor(uT/(14.+r*30.)+r*9.),r2=r<.1?h2(id+slot+vI.x):h2(id*1.7+vI.x*3.3),fl=h2(vec2(id.y,vI.x*5.));float on=step(r2,uLit*(fl>.8?1.7:.72));on=mix(on,uLit*.8,far*.8);
vec3 R=reflect(v,n);R.y=abs(R.y);vec3 j=(vec3(h2(id+3.),h2(id+5.),h2(id+9.))-.5)*.05*(1.-far);vec3 sk=skyC(normalize(R+j));float fr=.16+.84*pow(1.-max(dot(-v,n),0.),4.);vec3 gl=mix(vec3(.018,.03,.045)*(.6+r*.8),sk,lay<.5?.3+.55*fr:.16+.45*fr);
spec=uSunC*pow(max(dot(normalize(R+j*.6),uSun),0.),260.)*3.*m*sh;
vec3 warm=mix(vec3(1.,.62,.26),vec3(1.,.83,.58),h2(id+vI.x));if(r>.86)warm=vec3(.62,.76,1.);emi=warm*on*m*(.35+.75*h2(id+11.))*(.75+.25*f.y);
alb=mix(alb*(.92+.12*ns(vec2(vU.x*.6,vU.y*.12)+vI.x)),vec3(0),m);vec3 lit=alb*(uAmb*(.75+.25*n.y)*ao+uSunC*ndl*sh)+gl*m*(1.-on*.6)*mix(.6,1.,ao)+emi+spec;lit+=vec3(1.,.55,.22)*uLit*.16*exp(-vP.y/9.)*(alb*2.+.05);o=show(haze(lit,vP));return;}
if(vP.z>2300.)alb=mix(alb,vec3(.8,.84,.9),uSnow*.75*smoothstep(40.,330.,vP.y));else{float lf=step(4.5,lay)*step(lay,5.5);alb=mix(alb,vec3(.8,.84,.9),uSnow*smoothstep(mix(.45,-.15,lf),mix(.8,.45,lf),n.y)*mix(.92,.8,lf));}
if(lay>4.5&&lay<5.5){alb*=.75+.5*ns(vP.xz*1.7+vP.y);ndl=ndl*.7+.3*max(dot(uSun,vec3(0,1,0)),0.);sh=max(sh,.35);emi=vec3(.5,.3,.1)*alb*uLit*1.4;}
if(lay>11.5){vec2 q=vU.xy/vU.zw;float t=uT*.12+vI.x,m=floor(mod(t*.35+vI.x*.37,2.)),b=m<.5?.5+.5*sin(q.x*5.+t*5.+sin(q.y*4.+t*3.)*1.6):.5+.5*sin((q.x+q.y*.6)*7.-t*7.)*sin(q.y*5.+t*2.);vec3 a=.5+.5*cos(6.283*(vec3(0.,.33,.67)+vI.x*.37+t*.05)),d=.5+.5*cos(6.283*(vec3(.1,.45,.75)+vI.x*.61+t*.04));vec2 g=fract(vU.xy*2.2);float px=mix(1.,.75+.5*step(.18,g.x)*step(.18,g.y),1.-smoothstep(.3,.8,fwidth(vU.x)*2.2));o=show(haze(mix(a*a*.22,d*d*.8+.05,b)*px*(.34+uLit*2.2),vP));return;}
else if(lay>10.5){emi=alb*(.04+uLit*4.6)*(.85+.15*sin(uT*.7+vI.x));}
else if(lay>9.5){emi=vec3(1.,.8,.45)*(.25+uLit*1.8);}
if(lay>8.5&&lay<9.5)emi=alb*vec3(1.,.72,.42)*uLit*.55;
o=show(haze(alb*(uAmb*(.8+.2*n.y)*ao+uSunC*ndl*sh)+emi,vP));}`;
  const GROUND_V = `layout(location=0) in vec2 aP;uniform mat4 uVP;out vec3 vP;void main(){vP=vec3(aP.x,0.,aP.y);gl_Position=uVP*vec4(vP,1.);}`;
  const GROUND_F = SHADOW + `in vec3 vP;out vec4 o;uniform sampler2D uRef;uniform vec2 uRes;uniform float uShore;
float bx(float x,float a,float b){float w=fwidth(x)+.01;return smoothstep(a-w,a+w,x)*(1.-smoothstep(b-w,b+w,x));}
void main(){float d=length(vP-uCam);vec3 c;
if(vP.z<uShore){vec2 p=vP.xz;float k=clamp(260./d,.12,1.);vec2 g=vec2(ns(p*.16+vec2(uT*.5,uT*.22))-ns(p*.16+vec2(.9+uT*.5,uT*.22)),ns(p*.13-vec2(uT*.3,uT*.6))-ns(p*.13+vec2(-uT*.3,.9-uT*.6)))+.45*vec2(ns(p*.55+uT*.9)-ns(p*.55+.7+uT*.9),ns(p*.5-uT*.8)-ns(p*.5+.7-uT*.8));
vec3 n=normalize(vec3(g.x*.3*k,1.,g.y*.3*k)),v=normalize(vP-uCam),R=reflect(v,n);R.y=abs(R.y);float fr=.06+.94*pow(1.-max(dot(-v,n),0.),4.);vec2 uv=gl_FragCoord.xy/uRes+g*vec2(.014,.03)*k;vec4 rf=texture(uRef,clamp(uv,vec2(.002),vec2(.998)));vec3 mir=mix(skyC(R),rf.rgb*rf.rgb,rf.a);
c=mix(uSk1*.2+uAmb*vec3(.02,.06,.08),mir,clamp(fr*1.35+.2,0.,.8));c+=uSunC*pow(max(dot(R,uSun),0.),180.)*2.2;c=mix(c,vec3(.55)*(uAmb+uSunC*.4),.35*smoothstep(uShore-3.,uShore,vP.z));}
else{float ax=abs(vP.x),bz=mod(vP.z-176.,84.),cxq=mod(ax-22.,88.);float ave=1.-smoothstep(14.6,15.4,ax),cr=smoothstep(62.5,63.5,bz)*(1.-smoothstep(79.,80.,bz)),cs=step(22.,ax)*smoothstep(73.5,74.5,cxq)*(1.-smoothstep(85.,86.,cxq));float road=max(ave,max(cr,cs));
vec3 pave=vec3(.2,.2,.21)*(.85+.3*ns(vP.xz*.5)),tar=vec3(.045,.048,.056)*(.85+.4*ns(vP.xz*.9));c=mix(pave,tar,road);float fade=1.-smoothstep(300.,1100.,d);
float ln=bx(ax,.12,.42)*ave+ave*step(.45,fract(vP.z/11.))*(bx(ax,4.7,4.95)+bx(ax,8.4,8.65));ln+=ave*(bx(bz,58.,61.5))*step(.5,fract(ax/1.5));c=mix(c,vec3(.6),clamp(ln,0.,1.)*.7*fade);
c*=1.-.5*uWet;c=mix(c,vec3(.78,.82,.89),uSnow*(1.-.68*road)*smoothstep(.15,.5,ns(vP.xz*.11)+.25*ns(vP.xz*.7)+.18));
c*=uAmb*.9+uSunC*max(uSun.y,0.)*shade(vP,vec3(0,1,0))*drift(vP.xz);float lz=mod(vP.z,28.)-14.;c+=vec3(1.,.58,.24)*uLit*(.55*exp(-(pow(ax-16.,2.)+lz*lz)/70.)+.10*road+.03)*(.35+road*.3+.2);
if(uWet>.01){vec3 v=normalize(vP-uCam);float pud=smoothstep(.36,.66,ns(vP.xz*.07)*.75+.25*ns(vP.xz*.4)),fr=pow(1.-max(-v.y,0.),3.);vec2 rp=vec2(ns(vP.xz*1.4+uT*2.2)-.5,ns(vP.xz*1.3-uT*2.6)-.5);vec4 rf=texture(uRef,clamp(gl_FragCoord.xy/uRes+rp*vec2(.006,.02),vec2(.002),vec2(.998)));vec3 mir=mix(skyC(normalize(vec3(v.x,abs(v.y),v.z))),rf.rgb*rf.rgb,rf.a);c=mix(c,mir,uWet*mix(.22,.78,pud)*(.45+.55*fr)*(.45+.55*road));}}
o=show(haze(c,vP));}`;
  const FULL_V = `out vec2 vQ;void main(){vec2 p=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);vQ=p;gl_Position=vec4(p,.99999,1.);}`;
  const RAY = `uniform vec3 uR,uU,uF;uniform vec3 uK;vec3 ray(vec2 q){return normalize(uR*q.x*uK.x+uU*(q.y-uK.z)*uK.y+uF);}`;
  const CLOUD_F = RAY + `in vec2 vQ;out vec4 o;uniform vec3 uCA,uCB;uniform float uCover,uSeed;
float fb(vec2 p){return ns(p)*.5+ns(p*2.1+9.)*.26+ns(p*4.3+vec2(0,5))*.14+ns(p*8.7+3.)*.1;}
void main(){vec3 d=ray(vQ);if(d.y<.004){o=vec4(0);return;}vec2 p=d.xz/(d.y+.09)*.95+uSeed+vec2(uT*.011,uT*.004);float n=fb(p),a=clamp((n-uCover)/.2,0.,1.);a=a*a*(3.-2.*a);float l=clamp(.5+(n-fb(p+vec2(uSun.x*.3+.05,.14)))*4.2,0.,1.);o=vec4(mix(uCB,uCA,l),a*.85*smoothstep(.0,.12,d.y));}`;
  const SKY_F = RAY + `in vec2 vQ;out vec4 o;uniform sampler2D uCl;uniform float uDisk,uMoon;
void main(){vec3 d=ray(vQ);vec3 c=skyC(d);float s=0.;if(uStar>.01&&d.y>0.){vec2 g=vec2(atan(d.x,d.z),d.y)*95.;vec2 i=floor(g);float r=h2(i);if(r>.93){vec2 q=fract(g)-.5-(vec2(h2(i+1.),h2(i+2.))-.5)*.6;s=smoothstep(.13,.0,length(q))*(.45+.55*sin(uT*(1.+r*3.)+r*90.))*smoothstep(.03,.25,d.y);}}
c+=s*uStar*vec3(.9,.95,1.);vec3 x=normalize(cross(vec3(0,1,0),uSun)),y=cross(uSun,x);vec2 m=vec2(dot(d,x),dot(d,y))/.036;float r=length(m),disk=step(0.,dot(d,uSun))*(1.-smoothstep(.94,1.02,r))*uDisk;
if(uMoon>.5){float cr=ns(m*2.1+4.)*.6+ns(m*5.)*.3;vec3 mo=vec3(.8,.79,.73)*(.6+.4*smoothstep(.95,.1,cr))*(1.-.35*r*r);c=mix(c,mo,disk);}else c=mix(c,vec3(1.25,1.16,.94),disk);
vec4 k=texture(uCl,vQ*.5+.5);c=mix(c,k.rgb,k.a*(1.-.8*disk));c+=(h2(gl_FragCoord.xy)-.5)*.004;o=show(c);}`;
  const MOVE = `vec3 path(vec4 a,float off){float L=a.x<.5?1500.:1100.,s=sign(a.w),k=mod(a.z*L+a.w*uT+off*s,L);return a.x<.5?vec3(a.y,0.,uBase+k):a.x<1.5?vec3(k-550.,0.,a.y):vec3(a.y,0.,a.z);}`;
  const CAR_V = `layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec4 iA;layout(location=3) in vec3 iS;layout(location=4) in vec4 iC;uniform mat4 uVP;uniform float uBase,uFlip;out vec3 vP,vN,vC,vL;` + MOVE + `
void main(){vec3 q=aP*iS;vec3 b=path(iA,0.);vec3 n=aN;float s=sign(iA.w);if(iA.x<.5){q.z*=s;n.z*=s;}else{q=vec3(q.z*s,q.y,q.x);n=vec3(n.z*s,n.y,n.x);}vL=vec3(aP.xy,aN.z);vP=b+q+vec3(0,iC.a,0);vN=n;vC=iC.rgb;vec3 p=vP;p.y*=uFlip;gl_Position=uVP*vec4(p,1.);}`;
  const CAR_F = `in vec3 vP,vN,vC,vL;out vec4 o;void main(){vec3 n=normalize(vN);vec3 c=vC*vC*(uAmb+uSunC*max(dot(n,uSun),0.)*.8);if(vL.y>.55&&n.y<.5)c*=.3;if(vL.z>.5)c+=vec3(1.,.9,.7)*uLit*1.6;if(vL.z<-.5)c+=vec3(1.,.08,.04)*uLit*1.6;o=show(haze(c,vP));}`;
  const DOT_V = `layout(location=0) in vec4 iA;layout(location=1) in vec4 iC;layout(location=2) in vec3 iO;uniform mat4 uVP;uniform float uBase,uPx,uFlip,uGrow;out vec3 vC;` + MOVE + `
void main(){vec3 p=path(iA,iO.x)+vec3(0,iO.y*(iO.y>20.?uGrow:1.),0);float d=distance(p,uCam);p.y*=uFlip;gl_Position=uVP*vec4(p,1.);gl_PointSize=clamp(uPx*iC.a/max(gl_Position.w,1.),1.5,120.);float bl=iO.z>.5?.35+.65*step(.5,fract(uT*.45+iA.y*.13)):1.;vC=iC.rgb*bl*exp(-d/uFogD*.9)*smoothstep(.02,.2,uLit);}`;
  const DOT_F = `in vec3 vC;out vec4 o;void main(){float r=length(gl_PointCoord-.5)*2.;float a=max(0.,1.-r);o=vec4(vC*(a*a*a*.8+smoothstep(.22,.05,r)),0.);}`;
  /* rain streaks and snowflakes fall through a box of air that travels with the camera */
  const FALL_V = `uniform mat4 uVP;uniform vec3 uF;uniform float uPx,uRain,uFlake;out float vA;vec3 hh(float n){return vec3(h1(n),h1(n+31.7),h1(n+77.3));}
void main(){bool rain=uRain>uFlake;float n=float(rain?gl_VertexID/2:gl_VertexID);vec3 h=hh(n+1.),S=rain?vec3(130.,90.,130.):vec3(110.,80.,110.);vec3 w=h*S;if(rain){w.y-=uT*(62.+h.x*18.);w.x-=uT*7.;}else{w.y-=uT*(5.+h.x*4.);w.x+=sin(uT*.6+h.z*40.)*3.+uT*1.5;w.z+=cos(uT*.5+h.y*40.)*2.;}
vec3 c=uCam+normalize(vec3(uF.x,0.,uF.z))*S.z*.52,p=c+mod(w-c,S)-S*.5;if(rain&&gl_VertexID%2==1)p+=vec3(.32,2.6,0.);gl_Position=uVP*vec4(p,1.);float d=distance(p,uCam);gl_PointSize=clamp(uPx*(.1+h.y*.13)/max(gl_Position.w,1.),1.4,9.);vA=(rain?uRain*.34:uFlake*.9)*smoothstep(3.,12.,d)*(1.-smoothstep(S.z*.7,S.z,d));}`;
  const FALL_F = `in float vA;out vec4 o;uniform float uRain,uFlake;void main(){float a=vA;if(uFlake>=uRain)a*=smoothstep(.5,.2,length(gl_PointCoord-.5));vec3 c=sqrt(uAmb+uSunC*.12)*1.1+.12;o=vec4(min(c,vec3(1.)),a);}`;
  /* glow: the bright parts of the picture are copied small, blurred and added back */
  const GLOW_F = `in vec2 vQ;out vec4 o;uniform sampler2D uTex;uniform vec2 uDir;uniform float uMode,uAdd;
void main(){vec2 u=vQ*.5+.5;if(uMode<.5){vec3 c=vec3(0);for(int i=0;i<4;i++)c+=texture(uTex,u+uDir*(vec2(i&1,i>>1)-.5)).rgb*.25;float l=max(c.r,max(c.g,c.b));o=vec4(c*smoothstep(.58,.95,l),1.);}
else if(uMode<1.5){vec3 c=texture(uTex,u).rgb*.227;c+=(texture(uTex,u+uDir*1.385).rgb+texture(uTex,u-uDir*1.385).rgb)*.316;c+=(texture(uTex,u+uDir*3.231).rgb+texture(uTex,u-uDir*3.231).rgb)*.0703;o=vec4(c,1.);}else o=vec4(texture(uTex,u).rgb*uAdd,0.);}`;
  const DEPTH_F = `out vec4 o;void main(){o=vec4(1);}`;

  /* ================= geometry ================= */
  function mesh() {
    const a = [], api = {
      a,
      tri(p, n, c, u, i) { for (let k = 0; k < 3; k++) a.push(...p[k], ...n, ...c, ...u[k], ...i); },
      quad(p, n, c, w, h, i, u0 = 0) { const u = [[u0, 0, w, h], [u0 + w, 0, w, h], [u0 + w, h, w, h], [u0, h, w, h]]; api.tri([p[0], p[1], p[2]], n, c, [u[0], u[1], u[2]], i); api.tri([p[0], p[2], p[3]], n, c, [u[0], u[2], u[3]], i); },
      box(x, y, z, w, h, d, c, i) {
        const X = x + w, Y = y + h, Z = z + d;
        api.quad([[x, y, z], [X, y, z], [X, Y, z], [x, Y, z]], [0, 0, -1], c, w, h, i); api.quad([[X, y, z], [X, y, Z], [X, Y, Z], [X, Y, z]], [1, 0, 0], c, d, h, i);
        api.quad([[x, y, Z], [x, y, z], [x, Y, z], [x, Y, Z]], [-1, 0, 0], c, d, h, i); api.quad([[X, y, Z], [x, y, Z], [x, Y, Z], [X, Y, Z]], [0, 0, 1], c, w, h, i); api.quad([[x, Y, z], [X, Y, z], [X, Y, Z], [x, Y, Z]], [0, 1, 0], c, w, d, i);
      },
      ball(x, y, z, r, q, c, i) { // rough sphere: 6 by 4
        const P = (u, v) => { const t = u / 6 * 6.2832, f = v / 4 * Math.PI, k = 1 + (q[(u % 6) + v] - .5) * .4; return [Math.sin(f) * Math.cos(t) * k, Math.cos(f) * k, Math.sin(f) * Math.sin(t) * k]; }, S = p => [x + p[0] * r, y + p[1] * r * .95, z + p[2] * r], u = [[0, 0, 1, 1], [0, 0, 1, 1], [0, 0, 1, 1]];
        for (let v = 0; v < 4; v++) for (let k = 0; k < 6; k++) { const A = P(k, v), B = P(k + 1, v), C = P(k + 1, v + 1), D = P(k, v + 1), n = unit([A[0] + C[0], A[1] + C[1], A[2] + C[2]]); if (v) api.tri([S(A), S(B), S(C)], n, c, u, i); if (v < 3) api.tri([S(A), S(C), S(D)], n, c, u, i); }
      },
      ring(x, z, n, y0, r0, y1, r1, c, i, turn = 0, sx = 0) { // one band of a round or square tower
        const k = n === 4 ? Math.SQRT2 : 1, dr = r0 - r1, up = dr / Math.max(.01, y1 - y0);
        for (let q = 0; q < n; q++) {
          const t0 = (q + (n === 4 ? .5 : 0)) / n * 6.2832 + turn, t1 = t0 + 6.2832 / n, tm = (t0 + t1) / 2, p = (t, r, y) => [x + sx + Math.cos(t) * r * k, y, z + Math.sin(t) * r * k], w = 2 * r0 * k * Math.sin(Math.PI / n), N = unit([Math.cos(tm), up, Math.sin(tm)]);
          const wt = 2 * r1 * k * Math.sin(Math.PI / n), cu = (w - wt) / 2, u = [[0, y0, w, i[1] > 7.5 ? 1 : 400], [w, y0, w, 400], [w - cu, y1, w, 400], [cu, y1, w, 400]], pts = [p(t0, r0, y0), p(t1, r0, y0), p(t1, r1, y1), p(t0, r1, y1)];
          api.tri([pts[0], pts[1], pts[2]], N, c, [u[0], u[1], u[2]], i); api.tri([pts[0], pts[2], pts[3]], N, c, [u[0], u[2], u[3]], i);
        }
      }
    }; return api;
  }
  async function pack(a, rest) { const f = new Float32Array(a.length); for (let i = 0; i < a.length;) { const e = Math.min(a.length, i + 60000); for (; i < e; i++) f[i] = a[i]; await rest(); } return f; }
  /* reads the outline of a landmark row by row */
  function outline(lm) {
    const [a, b] = lm.clear, w = b - a + 40, c = document.createElement("canvas"); c.width = w * 2; c.height = 800; const x = c.getContext("2d", { willReadFrequently: true });
    return new Promise((ok, no) => { const im = new Image(); im.onerror = no; im.onload = () => { x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, c.width, 800).data, rows = []; for (let y = 799; y >= 0; y -= 5) { let l = -1, r = -1; for (let q = 0; q < c.width; q++) if (d[(y * c.width + q) * 4 + 3] > 100) { if (l < 0) l = q; r = q; } if (l < 0) continue; rows.push([(799 - y) / 2, (r - l + 1) / 4, (l + r) / 4 - w / 2]); } ok(rows); };
      im.src = "data:image/svg+xml," + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w * 2}" height="800" viewBox="${a - 20} 0 ${w} 400"><g fill="#fff">${lm.svg("#fff")}</g></svg>`); });
  }
  const TINT = [[.45, .8, 1], [1, .72, .38], [.75, .55, 1], [.4, 1, .8], [1, .5, .62]], BALLOON = [[.93, .3, .24], [.98, .72, .2], [.2, .5, .85], [.3, .7, .5], [.95, .5, .2], [.98, .95, .88], [.85, .3, .5]];
  const TOWER = { empire: [4, [.74, .72, .68], 3], willis: [4, [.2, .22, .26], 0], taipei101: [4, [.3, .52, .5], 0], bigben: [4, [.72, .6, .4], 9], eiffel: [4, [.5, .37, .27], 8], needle: [16, [.88, .88, .86], 9], tower: [16, [.72, .73, .75], 9], capitol: [16, [.9, .9, .88], 9], burj: [12, [.52, .6, .68], 0] };

  /* building work is done in slices of a few milliseconds, so taps and animations are never held up */
  function slicer() { let t = performance.now(), budget = 5; return async () => { const a = performance.now(); if (a - t > budget) { await new Promise(r => setTimeout(r, 0)); t = performance.now(); budget = t - a > 40 ? 14 : 5; } }; }
  async function build(s, stale) {
    const rest = slicer();
    const m = mesh(), r = rand(s.cfg.seed * 7919 + 13), cars = [], dots = [], cfg = s.cfg, bridge = s.lm === "goldengate", shore = bridge ? 520 : s.water ? 352 : -1e4;
    const T = TOWER[s.lm], rows = T ? await outline(s.landmark).catch(() => null) : null, mk = rows ? { x: 74, z: 640, w: Math.max(...rows.map(q => q[1])) * .86 } : null;
    const AV = 15, BL = 84, near = s.water || bridge ? shore + 14 : 110;
    for (let k = 0; k < 20; k++) {
      const z = 92 + k * BL; if (z < near) continue; if (stale()) return null;
      const reach = 330 + z * .85;
      for (let q = 0; AV + 7 + q * 88 < reach; q++) for (const sd of [-1, 1]) {
        await rest();
        if (q > 0 && z > near + 60 && r() < .07) { // a small park instead of buildings
          const x0 = AV + 7 + q * 88, X = sd > 0 ? x0 : -x0 - 72; m.box(X, 0, z, 72, .5, 56, [.42, .56, .34], [1, 9, 0]); m.box(X + 33, 0, z, 5, .62, 56, [.78, .72, .6], [1, 9, 0]); m.ring(X + 35.5, z + 28, 14, .4, 8, .9, 8, [.45, .66, .8], [1, 9, 0]); m.ring(X + 35.5, z + 28, 14, .9, 8, 1, .1, [.4, .64, .8], [1, 9, 0]);
          for (let i = 0; i < 15; i++) { const g = 1 + r() * .7, px = X + 5 + r() * 62, pz = z + 4 + r() * 48; if (Math.hypot(px - X - 35.5, pz - z - 28) < 11 || Math.abs(px - X - 35.5) < 5) continue; m.ball(px, 4.4 * g, pz, 3 * g, Array.from({ length: 12 }, r), [.3 * g, .48 * g, .25], [1, 5, 0]); } continue;
        }
        const lots = 1 + Math.floor(r() * 2.6), lw = 72 / lots;
        for (let i = 0; i < lots; i++) {
          const w = lw * (.8 + r() * .16), X = AV + 7 + q * 88 + i * lw, u = r(), core = Math.exp(-Math.pow((z - 820) / 430, 2)) * Math.exp(-Math.pow(X / 460, 2)), st = Math.floor(r() * 8), dl = Math.min(1, z / 1700 * .7 + r() * .3), e = r(), e2 = r(), d = 58 * (.7 + r() * .24), zz = z + r() * 4;
          let h = 13 + r() * 30 + core * cfg.h * (cfg.n / 22) * Math.pow(u, 1.7) * 340; if (z < 440 && !s.water) h = Math.min(h, 24 + r() * 44);
          const x = sd > 0 ? X : -X - w;
          if (mk && zz < mk.z + 60 && zz + d > mk.z - 60 && x < mk.x + mk.w + 6 && x + w > mk.x - mk.w - 6) continue;
          if (mk && zz < mk.z && (x + w) / zz > (mk.x - mk.w) / mk.z - .02 && x / zz < (mk.x + mk.w) / mk.z + .02) h = Math.min(h, 30);
          const v = .84 + r() * .3, c = WALL[st].map(k2 => Math.min(1, k2 * v)), I = [Math.floor(r() * 900), LAY[st], dl];
          let top = [x, zz, w, d]; const tall = h > 88 && !cfg.plain, shape = tall ? e2 : 0;
          if (tall && shape > .83) { // round towers, some narrowing to the top
            const R0 = Math.min(w, d) * .52, X1 = x + w / 2, Z1 = zz + d / 2, n = shape > .92 ? 18 : 8, R1 = R0 * (e < .5 ? .72 : 1), C2 = c.map(v2 => Math.min(1, v2 * 1.05)), glass = [I[0], n === 8 ? I[1] : 0, dl];
            m.ring(X1, Z1, n, 0, R0, h * .7, R0, C2, glass); m.ring(X1, Z1, n, h * .7, R0, h, R1, C2, glass); m.ring(X1, Z1, n, h, R1, h + .6, .2, [.5, .51, .53], [1, 9, dl]); m.ring(X1, Z1, n, h - 3.4, R1 + .35, h - 1.6, R1 + .35, TINT[I[0] % 5], [I[0], 11, dl]);
          } else if (h > 90 && e < .66) {
            const cut = h * (.55 + e2 * .22), a = w * (.09 + e2 * .09); m.box(x, 0, zz, w, cut, d, c, I); m.box(x + a, cut, zz + a, w - 2 * a, h - cut, d - 2 * a, c, I); top = [x + a, zz + a, w - 2 * a, d - 2 * a];
            if (e < .3) { const b = a * 2.1, hh = h * .12; top = [x + b, zz + b, Math.max(4, w - 2 * b), Math.max(4, d - 2 * b)]; m.box(top[0], h, top[1], top[2], hh, top[3], c, I); h += hh; }
          } else m.box(x, 0, zz, w, h, d, c, I);
          if (tall && h > 135 && shape <= .83 && e2 < .4) { m.box(top[0] - .3, h - 3, top[1] - .3, top[2] + .6, 1.4, top[3] + .6, TINT[I[0] % 5], [I[0], 11, dl]); } // a band of light near the top
          if (h > 46 && q < 2 && z > 420 && z < 1150 && I[0] % 7 === 0 && shape <= .83) { const W2 = w * .74, H2 = Math.min(26, h * .4), y0 = Math.min(h * .52, 74) - H2 / 2, f = zz - .5; m.quad([[x + w * .13, y0, f], [x + w * .13 + W2, y0, f], [x + w * .13 + W2, y0 + H2, f], [x + w * .13, y0 + H2, f]], [0, 0, -1], [1, 1, 1], W2, H2, [I[0], 12, dl]); } // big screen
          if (z < 900 && shape <= .83) for (let j = 0; j < 3; j++) m.box(top[0] + top[2] * (.14 + .26 * j + e * .06), h, top[1] + top[3] * (.25 + ((j * 7 + st) % 4) * .14), top[2] * (.1 + e2 * .08), 2 + e * 2.6, Math.min(4, top[3] * .2), [.5, .51, .53], [1, 9, dl]);
          if (h > 150 && (cfg.spire || e2 > .7)) { const l = 14 + e * 34; m.box(x + w / 2 - .6, h, zz + d / 2 - .6, 1.2, l, 1.2, [.6, .6, .62], [1, 9, dl]); dots.push([2, x + w / 2, zz + d / 2, 0, 1, .16, .1, 9, 0, h + l, 1]); }
        }
      }
    }
    /* trees or palms along the avenue */
    const z0 = Math.max(120, shore + 18);
    for (let z = z0; z < 1050; z += s.lm === "palms" ? 26 : 13) for (const sd of [-1, 1]) {
      await rest();      const x = sd * (AV + 2.6), g = .8 + r() * .4;
      if (s.lm === "palms") { const H = 15 + r() * 5; m.box(x - .3, 0, z, .6, H, .6, [.5, .42, .34], [1, 9, 0]); for (let k = 0; k < 9; k++) { const t = k / 9 * 6.2832 + r(), a = Math.cos(t), b = Math.sin(t), n = [-b * .9, H, a * .9]; m.quad([[x - n[0], H, z - n[2]], [x + n[0], H, z + n[2]], [x + a * 3.4 + n[0], H + 1.1, z + b * 3.4 + n[2]], [x + a * 3.4 - n[0], H + 1.1, z + b * 3.4 - n[2]]], [a * .2, .97, b * .2], [.36, .56, .3], 1, 1, [1, 5, 0]); m.tri([[x + a * 3.4 - n[0], H + 1.1, z + b * 3.4 - n[2]], [x + a * 3.4 + n[0], H + 1.1, z + b * 3.4 + n[2]], [x + a * 5.8, H - 1.7, z + b * 5.8]], [a * .5, .85, b * .5], [.32, .5, .27], [[0, 0, 1, 1], [0, 0, 1, 1], [0, 0, 1, 1]], [1, 5, 0]); } }
      else { const q = Array.from({ length: 12 }, r); m.box(x - .25, 0, z - .25, .5, 3, .5, [.35, .28, .22], [1, 9, 0]); m.ball(x, 4.7 * g, z, 2.9 * g, q, [.34 * g, .5 * g, .27], [1, 5, 0]); }
    }
    for (let z = z0; z < 1300; z += 28) for (const sd of [-1, 1]) dots.push([2, sd * 16.2, z, 0, 1, .62, .28, 5.5, 0, 7, 0]);
    /* hot-air balloons on dry days */
    for (let i = 0; i < 4; i++) {
      const X = (i % 2 ? 1 : -1) * (55 + r() * 170), Z = 470 + i * 130 + r() * 60, Y = 178 + r() * 95, I = [i * 2.1 + .3, 6, .2], c1 = BALLOON[Math.floor(r() * 5)], c2 = BALLOON[(Math.floor(r() * 4) + 5) % 7], S = 1.5;
      const prof = [[0, 1.6], [3, 3.6], [7, 6.2], [11, 7.6], [15, 7.7], [18.5, 6], [20.6, 3.4], [21.5, .2]]; for (let k = 0; k < 7; k++) m.ring(X, Z, 14, Y + prof[k][0] * S, prof[k][1] * S, Y + prof[k + 1][0] * S, prof[k + 1][1] * S, k % 2 ? c1 : c2, I); m.box(X - 1.4, Y - 7, Z - 1.4, 2.8, 2.4, 2.8, [.5, .34, .2], I); for (const [a, b] of [[-1.2, -1.2], [1.2, -1.2], [-1.2, 1.2], [1.2, 1.2]]) m.box(X + a - .08, Y - 4.8, Z + b - .08, .16, 5, .16, [.3, .25, .2], I);
    }
    /* landmark */
    if (rows) {
      const [n, c, lay] = T, k = .86, I = [77, lay, .35], { x, z } = mk; let i = 0;
      while (i < rows.length - 1) { let j = i + 1; while (j < rows.length - 1 && Math.abs(rows[j][1] - rows[i][1]) < .8 && Math.abs(rows[j][2] - rows[i][2]) < .8) j++; const a = rows[i], b = rows[j], step = Math.abs(b[1] - a[1]) > 3 && j - i > 1 ? rows[j - 1] : b, big = a[1] * k; m.ring(x, z, n, a[0] * k, Math.max(.7, big), b[0] * k + .05, Math.max(.5, step[1] * k), c, big < 3 ? [1, 9, .35] : I, 0, a[2] * k); if (step !== b) { const y = b[0] * k; m.box(x + a[2] * k - a[1] * k, y - .4, z - a[1] * k, n === 4 ? a[1] * 2 * k : .1, .4, n === 4 ? a[1] * 2 * k : .1, c, [1, 9, .35]); } i = j; }
      const top = rows[rows.length - 1][0] * k; dots.push([2, x, z, 0, 1, .2, .12, 12, 0, top, 1]);
      if (s.lm === "bigben") for (const [a, b, p] of [[0, -1, 0], [-1, 0, 1]]) { const R = 7, y = 264 * k, o = 16.6 * k * .85 + .5, C = [x + a * (o + 1), y, z + b * (o + 1)]; for (let q = 0; q < 20; q++) { const t = q / 20 * 6.2832, t1 = t + .3142, P = f => p ? [C[0], y + Math.sin(f) * R, z + Math.cos(f) * R] : [x + Math.cos(f) * R, y + Math.sin(f) * R, C[2]]; m.tri([C, P(t), P(t1)], [a, 0, b], [1, .95, .8], [[0, 0, 1, 1], [0, 0, 1, 1], [0, 0, 1, 1]], [1, 10, .35]); } }
      if (s.lm === "eiffel") dots.push(...[60, 120, 170, 210, 250].map(y => [2, x, z - 8, 0, 1, .7, .3, 26, 0, y * k, 0]));
    }
    if (bridge) { // red suspension bridge across the water
      const c = [.76, .26, .17], I = [1, 9, .1], Z = 400, S = 74, H = 112, D = 34, X0 = 14; for (const t of [-S, S]) { for (const o of [-5, 5]) m.box(X0 + t - 3, 0, Z + o - 2.5, 6, H, 5, c, I); for (const y of [D + 14, D + 38, D + 60, H - 5]) m.box(X0 + t - 2.6, y, Z - 5, 5.2, 4, 10, c, I); dots.push([2, X0 + t, Z, 0, 1, .15, .1, 8, 0, H + 1, 1]); }
      m.box(-620, D, Z - 7, 1240, 2.6, 14, c.map(v => v * .85), I); const cab = x => { const u = x - X0, a = Math.abs(u); return a <= S ? D + 5 + (H - D - 5) * (u / S) ** 2 : Math.max(D + 3, H - (a - S) * .62); };
      for (let x = X0 - S - 112; x < X0 + S + 112; x += 5) for (const o of [-6, 6]) { const a = cab(x), b = cab(x + 5); m.quad([[x, a - .6, Z + o], [x + 5, b - .6, Z + o], [x + 5, b + .6, Z + o], [x, a + .6, Z + o]], [0, .3, -.95], c, 5, 1, I); if ((Math.round(x / 5)) % 2 === 0) m.box(x, D + 2, Z + o - .12, .3, Math.max(.1, a - D - 2), .24, c, I); }
      for (let i = 0; i < 26; i++) { const d = i % 2 ? 1 : -1; cars.push([1, Z + d * 3, r(), d * (13 + r() * 5), 2, 1.5, 4.6, .3 + r() * .6, .3 + r() * .5, .3 + r() * .5, D + 2.6]); dots.push([1, Z + d * 3, cars[cars.length - 1][2], cars[cars.length - 1][3], 1, .8, .55, 4, 2.6, D + 3.6, 0]); }
    }
    if (s.lm === "opera") { const y = 6, X = 40, Z = shore + 2; m.box(X - 12, 0, Z - 8, 120, y, 46, [.72, .64, .56], [1, 9, 0]); for (const [dx, h, d] of [[6, 24, 1], [26, 38, 1], [48, 48, 1], [70, 34, 1], [90, 20, -1]]) { const n = 12; for (let q = 0; q < n; q++) for (const sd of [-1, 1]) { const P = t => { const a = t * 1.45; return [X + dx - d * 9 + d * Math.sin(a) * 9 + d * 16 * (1 - Math.cos(a)) * .55, y + Math.sin(a * 1.02) * h, Z + 14 + sd * 15 * Math.cos(a)]; }, A = P(q / n), B = P((q + 1) / n), b = X + dx + d * 20, C = [b + d * 4, y, Z + 14 + sd * 6]; m.tri([A, B, C], unit([-d * .35, .55, sd * .8]), [.95, .94, .9], [[0, 0, 1, 1], [0, 0, 1, 1], [0, 0, 1, 1]], [1, 9, .1]); } } }
    /* quay and boats */
    if (shore > 0) {
      m.box(-1600, -4, shore - 1, 3200, 5.2, 3, [.55, .54, .52], [1, 9, 0]);
      for (let i = 0; i < 7; i++) { const d = i % 2 ? 1 : -1, z = 205 + i * (shore - 235) / 7 + 8, v = d * (2.4 + r() * 3), p = r(), big = r() < .45, L = big ? 26 : 11; cars.push([1, z, p, v, L * .27, L * .13, L, .93, .93, .95, 0], [1, z, p, v, L * .2, L * .13, L * .5, .75, .8, .86, L * .13]); dots.push([1, z, p, v, 1, .85, .6, 8, L * .5, L * .3, 0], [1, z, p, v, 1, .7, .4, 6, -L * .3, L * .24, 0]); }
    }
    const paint = [[.92, .92, .93], [.12, .13, .15], [.6, .62, .65], [.72, .12, .1], [.12, .26, .52], [.95, .74, .12], [.3, .32, .35]];
    for (let i = 0; i < 150; i++) { const cross = i % 5 === 0, d = r() < .5 ? -1 : 1, lane = 3 + Math.floor(r() * 3) * 3.7, p = r(), v = d * (9 + r() * 7), bus = r() < .08, c = paint[Math.floor(r() * 7)], a = cross ? [1, 176 + Math.floor(r() * 12) * 84 + 71 + d * 3, p, v] : [0, d * lane, p, v]; if (cross && a[1] < shore + 20) continue;
      cars.push([...a, bus ? 2.6 : 1.9, bus ? 3.1 : 1.45, bus ? 11 : 4.5, ...c, .15]); dots.push([...a, 1, .88, .66, 4.6, bus ? 5.8 : 2.5, .8, 0], [...a, 1, .07, .03, 3.8, bus ? -5.8 : -2.5, .9, 0]); }
    /* hills beyond the city */
    if (cfg.terrain !== "flat") for (let k = 0; k < 3; k++) { const Z = 2500 + (2 - k) * 700, amp = (cfg.terrain === "mountains" ? 560 : 210) * (1 - k * .2), q = rand(cfg.seed * 5 + k), g = Array.from({ length: 300 }, q), n1 = x => { const i = Math.floor(x), f = x - i, t = f * f * (3 - 2 * f); return g[(i + 300) % 300] * (1 - t) + g[(i + 301) % 300] * t; }, hh = x => { let a = 1, f = 1 / 620, s2 = 0; for (let o = 0; o < 5; o++) { const v = n1((x + 6000) * f); s2 += a * (cfg.terrain === "mountains" ? 1 - Math.abs(2 * v - 1) : v); a *= .46; f *= 2.05; } return amp * s2 * .56; };
      for (let x = -4200; x < 4200; x += 45) { await rest(); const a = hh(x), b = hh(x + 45), n = unit([(a - b) / 45, .7, -.7]); m.quad([[x, 0, Z], [x + 45, 0, Z], [x + 45, b, Z + 60], [x, a, Z + 60]], n, k === 2 ? [.34, .42, .36] : [.4, .46, .46], 1, 1, [1, 9, 1]); } }
    await rest(); return { data: await pack(m.a, rest), n: m.a.length / 16, cars, dots, shore };
  }

  /* ================= engine ================= */
  let gl, cv, P = {}, G = null, shadow, cloud, mirror, quadV, groundV, ok = false, onfail = null, shot = null, blurA = null, blurB = null;
  let cur = null, want = null, look = null, from = null, fade = 1, grow = 0, growTo = 1, seedNow = 0, simT = 40, live = 1;
  const cam = [...VIEW.today]; let page = "today", nx = 0, ny = 0, sx = 0, sy = 0, yaw = 0, pit = 0, yawV = 0, swoop = 0, scroll = 0, scrollS = 0;
  let q = 1, slow = 0, still = false, raf = 0, last = 0, lastDraw = 0, awake = 0, busy = 0, frames = 0;
  const now = () => performance.now();
  function prog(v, f, attrs) {
    const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, HEAD + v], [gl.FRAGMENT_SHADER, HEAD + f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const k = gl.getActiveUniform(p, i).name; u[k] = gl.getUniformLocation(p, k); } return { p, u };
  }
  function buffer(data, parts, div) { const vao = gl.createVertexArray(), b = gl.createBuffer(); gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); const S = parts.reduce((a, x) => a + x[1], 0) * 4; let o = 0; for (const [l, n] of parts) { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, gl.FLOAT, false, S, o); if (div) gl.vertexAttribDivisor(l, div); o += n * 4; } gl.bindVertexArray(null); return { vao, b }; }
  function target(w, h, depth) { const t = gl.createTexture(), f = gl.createFramebuffer(); let r = null; gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); if (depth) { r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, r); } gl.bindFramebuffer(gl.FRAMEBUFFER, null); return { t, f, r, w, h }; }
  const drop = t => { if (!t) return; gl.deleteTexture(t.t); gl.deleteFramebuffer(t.f); if (t.r) gl.deleteRenderbuffer(t.r); };
  const mul = (a, b) => { const o = new Float32Array(16); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) o[j * 4 + i] += a[k * 4 + i] * b[j * 4 + k]; return o; };
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  function init(el, fail) {
    try {
      cv = document.createElement("canvas"); cv.id = "city3d"; cv.setAttribute("aria-hidden", "true");
      gl = cv.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "low-power" }); if (!gl) return false;
      P = { city: prog(CITY_V, CITY_F), depth: prog(CITY_V, DEPTH_F), ground: prog(GROUND_V, GROUND_F), cloud: prog(FULL_V, CLOUD_F), sky: prog(FULL_V, SKY_F), car: prog(CAR_V, CAR_F), dot: prog(DOT_V, DOT_F), fall: prog(FALL_V, FALL_F), glow: prog(FULL_V, GLOW_F) };
      quadV = gl.createVertexArray(); groundV = buffer(new Float32Array([-6000, -300, 6000, -300, 6000, 6000, -6000, -300, 6000, 6000, -6000, 6000]), [[0, 2]]);
      const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, 2048, 2048); for (const [a, b] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE], [gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, a, b);
      gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, t, 0); gl.drawBuffers([gl.NONE]); gl.readBuffer(gl.NONE); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) return false; gl.bindFramebuffer(gl.FRAMEBUFFER, null); shadow = { t, f, m: new Float32Array(16) };
    } catch (e) { console.warn("3D city unavailable:", e.message); gl = null; return false; }
    const mine = cv; cv.addEventListener("webglcontextlost", e => { e.preventDefault(); if (mine !== cv || !ok) return; ok = false; cancelAnimationFrame(raf); raf = 0; cv.remove(); if (onfail) onfail(); });
    onfail = fail; el.append(cv); ok = true; return true;
  }
  function size(w, h) {
    if (cv.width === w && cv.height === h && cloud) return; cv.width = w; cv.height = h; drop(cloud); drop(mirror); mirror = null; [shot, blurA, blurB].forEach(drop); shot = blurA = blurB = null; cloud = target(Math.max(2, Math.round(w / 4)), Math.max(2, Math.round(h / 4)));
  }
  function fit() { const w = cv.clientWidth || innerWidth, h = cv.clientHeight || innerHeight, d = Math.min(devicePixelRatio || 1, 2, Math.sqrt(1900000 / (w * h))) * q; size(Math.max(2, Math.round(w * d)), Math.max(2, Math.round(h * d))); }

  async function load(s, ready) { // the new city is made first; the old one stays until it is ready
    const id = ++seedNow, b = await build(s, () => id !== seedNow || !ok); if (!b || id !== seedNow || !ok) return false;
    if (ready) { await ready(); if (id !== seedNow || !ok) return false; }
    const car = new Float32Array(b.cars.flat()), dt = new Float32Array(b.dots.flat());
    const next = { n: b.n, nc: b.cars.length, nd: b.dots.length, shore: b.shore, cfg: s.cfg, main: buffer(b.data, [[0, 3], [1, 3], [2, 3], [3, 4], [4, 3]].map(x => x)) };
    { const vao = gl.createVertexArray(), c = mesh(), v = []; c.box(-.5, 0, -.5, 1, 1, 1, [0, 0, 0], [0, 0, 0]); for (let i = 0; i < c.a.length; i += 16) v.push(...c.a.slice(i, i + 6)); gl.bindVertexArray(vao); const a = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, a); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW); [0, 1].forEach(l => { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 3, gl.FLOAT, false, 24, l * 12); }); const e = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, e); gl.bufferData(gl.ARRAY_BUFFER, car, gl.STATIC_DRAW); [[2, 4, 0], [3, 3, 16], [4, 4, 28]].forEach(([l, n, o]) => { gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, gl.FLOAT, false, 44, o); gl.vertexAttribDivisor(l, 1); }); gl.bindVertexArray(null); next.car = { vao, b: a, e, k: v.length / 6 }; }
    next.dot = buffer(dt, [[0, 4], [1, 4], [2, 3]]);
    if (G) { gl.deleteBuffer(G.main.b); gl.deleteVertexArray(G.main.vao); gl.deleteBuffer(G.car.b); gl.deleteBuffer(G.car.e); gl.deleteVertexArray(G.car.vao); gl.deleteBuffer(G.dot.b); gl.deleteVertexArray(G.dot.vao); }
    G = next; settle = 8; slow = 0; still = false; shadows(LOOK[s.period]); return true;
  }
  function shadows(L) {
    const f = unit(L.sun).map(v => -v), c = [0, 60, 620], r = unit(cross([0, 1, 0], f)), u = cross(f, r), R = 660, D = 1500;
    shadow.m = new Float32Array([r[0] / R, u[0] / R, f[0] / D, 0, r[1] / R, u[1] / R, f[1] / D, 0, r[2] / R, u[2] / R, f[2] / D, 0, -dot(r, c) / R, -dot(u, c) / R, -dot(f, c) / D, 1]);
    gl.bindFramebuffer(gl.FRAMEBUFFER, shadow.f); gl.viewport(0, 0, 2048, 2048); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 3); gl.useProgram(P.depth.p); gl.uniformMatrix4fv(P.depth.u.uVP, false, shadow.m); gl.uniform1f(P.depth.u.uGrow, 1); gl.uniform1f(P.depth.u.uFlip, 1); gl.uniform1f(P.depth.u.uT, 0); gl.bindVertexArray(G.main.vao); gl.drawArrays(gl.TRIANGLES, 0, G.n); gl.disable(gl.POLYGON_OFFSET_FILL); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
  /* wx: grey 0 to 1, mist, rain, snow, storm. Clouds close, the sun fades, haze comes nearer, streets get wet or white */
  let wx = { grey: 0, mist: 0, rain: 0, snow: 0, storm: 0 };
  function flatten(L) {
    const g = wx.grey, day = L.lit === 0, dull = (c, k = 1) => { const l = (c[0] * .3 + c[1] * .55 + c[2] * .15) * k; return lerp(c, [l * .95, l, l * 1.08], g * .82); }, dim = 1 - g * (.18 + wx.rain * .22);
    return { bloom: L.bloom, sk: L.sky.map((c, i) => dull(sq(c), day && i < 2 ? 1.7 : 1).map(v => v * dim)), fog: dull(sq(L.fog)).map(v => v * dim), fogD: L.fogD * (1 - .38 * g) * (1 - .66 * wx.mist) * (1 - .2 * Math.max(wx.rain, wx.snow)), sun: unit(L.sun), sunC: L.sunC.map(v => v * (1 - .86 * g) * (1 - .6 * wx.mist)), amb: dull(L.amb).map(v => v * (day ? 1 + .12 * g : 1 + (L.star === 1 ? .9 : .25) * wx.snow)), lit: Math.min(.5, L.lit + (day ? .13 : .06) * g), glow: L.glow.map(v => v * (1 - .9 * g)), star: L.star * (1 - g), ca: dull(sq(L.cloudA)).map(v => v * (1 - .3 * g)), cb: dull(sq(L.cloudB)).map(v => v * (1 - .25 * g)), cover: L.cover - .3 * g, wet: wx.rain ? 1 : 0, white: wx.snow, rain: wx.rain, flake: wx.snow, dry: day ? Math.max(0, .85 - g * 1.4) : L.star === .25 ? Math.max(0, .5 - g) : 0, disk: Math.max(0, 1 - 1.25 * Math.max(g, wx.mist)), moon: L.star === 1 ? 1 : 0 };
  }
  const between = (a, b, t) => { const o = {}; for (const k in a) o[k] = k === "sk" ? a.sk.map((c, i) => lerp(c, b.sk[i], t)) : lerp(a[k], b[k], t); o.sun = unit(o.sun); return o; };

  function frame(W, H, hor) {
    const F = Math.max(H * .92, W * .5), L = bolt > .01 ? { ...look, amb: look.amb.map((v, i) => v + bolt * [.16, .18, .24][i]), sk: look.sk.map(c => c.map((v, i) => v + bolt * [.05, .055, .08][i])) } : look, a = cam[3] + yaw + sx * .05, b = cam[4] + pit + sy * .025, ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b);
    const drift = Math.sin(simT * .11), f = [sa * cb, sb, ca * cb], r = [ca, 0, -sa], u = cross(f, r).map(v => v), C = [cam[0] + drift * 9 + sx * 14, cam[1] + Math.sin(simT * .083) * 3 + sy * -6 + swoop * 150 + scrollS * .06, cam[2] + Math.sin(simT * .05) * 12 - swoop * 260];
    const kx = 2 * F / W, ky = 2 * F / H, h = 1 - 2 * hor, N = 4, Z = 6500, A = (Z + N) / (Z - N), B = -2 * Z * N / (Z - N), col = i => [kx * r[i], ky * u[i] + h * f[i], A * f[i], f[i]], t = [-dot(r, C), -dot(u, C), -dot(f, C)];
    const VP = new Float32Array([...col(0), ...col(1), ...col(2), kx * t[0], ky * t[1] + h * t[2], A * t[2] + B, t[2]]);
    const common = (p, flip) => { const U = p.u; gl.useProgram(p.p); [["uSk0", L.sk[0]], ["uSk1", L.sk[1]], ["uSk2", L.sk[2]], ["uSk3", L.sk[3]], ["uFog", L.fog], ["uSun", L.sun], ["uSunC", L.sunC], ["uAmb", L.amb], ["uGlow", L.glow], ["uCam", C], ["uR", r], ["uU", u], ["uF", f], ["uK", [1 / kx, 1 / ky, h]], ["uCA", L.ca], ["uCB", L.cb]].forEach(([k, v]) => { if (U[k]) gl.uniform3fv(U[k], v); }); [["uT", simT], ["uLit", L.lit], ["uFogD", L.fogD], ["uStar", L.star], ["uWet", L.wet], ["uSnow", L.white], ["uRain", L.rain], ["uFlake", L.flake], ["uDisk", L.disk], ["uDry", L.dry], ["uMoon", L.moon], ["uGrow", grow], ["uFlip", flip || 1], ["uSh", Math.max(0, grow * 2 - 1) * fade], ["uShore", G.shore], ["uBase", Math.max(120, G.shore + 6)], ["uPx", F * 1.9], ["uCover", L.cover], ["uSeed", G.cfg.seed * 3.7 % 97]].forEach(([k, v]) => { if (U[k]) gl.uniform1f(U[k], v); }); if (U.uVP) gl.uniformMatrix4fv(U.uVP, false, VP); if (U.uLP) gl.uniformMatrix4fv(U.uLP, false, shadow.m); if (U.uMap) { gl.uniform1i(U.uMap, 1); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, shadow.t); gl.activeTexture(gl.TEXTURE0); } };
    const solids = flip => { common(P.city, flip); gl.bindVertexArray(G.main.vao); gl.drawArrays(gl.TRIANGLES, 0, G.n); if (grow > .5) { common(P.car, flip); gl.bindVertexArray(G.car.vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, G.car.k, G.nc); } };
    const lights = flip => { if (L.lit < .03 || grow < .5) return; common(P.dot, flip); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); gl.depthMask(false); gl.bindVertexArray(G.dot.vao); gl.drawArrays(gl.POINTS, 0, G.nd); gl.depthMask(true); gl.disable(gl.BLEND); };
    gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.bindVertexArray(quadV);
    gl.bindFramebuffer(gl.FRAMEBUFFER, cloud.f); gl.viewport(0, 0, cloud.w, cloud.h); common(P.cloud); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.depthFunc(gl.LEQUAL);
    if (G.shore > 0 || L.wet > .01) { if (!mirror) mirror = target(Math.max(2, Math.round(W / 2)), Math.max(2, Math.round(H / 2)), true); gl.bindFramebuffer(gl.FRAMEBUFFER, mirror.f); gl.viewport(0, 0, mirror.w, mirror.h); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); solids(-1); lights(-1); }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.clear(gl.DEPTH_BUFFER_BIT);
    solids(1); common(P.ground); gl.uniform1i(P.ground.u.uRef, 0); gl.uniform2f(P.ground.u.uRes, W, H); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, mirror ? mirror.t : cloud.t); gl.bindVertexArray(groundV.vao); gl.drawArrays(gl.TRIANGLES, 0, 6);
    common(P.sky); gl.uniform1i(P.sky.u.uCl, 0); gl.bindTexture(gl.TEXTURE_2D, cloud.t); gl.bindVertexArray(quadV); gl.drawArrays(gl.TRIANGLES, 0, 3);
    lights(1);
    if (!calm && Math.max(L.rain, L.flake) > .02) { const r = L.rain > L.flake; common(P.fall); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.bindVertexArray(quadV); gl.drawArrays(r ? gl.LINES : gl.POINTS, 0, r ? 2 * Math.round(1500 * Math.min(1, L.rain + .2)) : 1300); gl.depthMask(true); gl.disable(gl.BLEND); }
    if (q > .6 && !still) { // slow devices go without
      const u = P.glow.u, w = Math.max(2, W >> 2), h2 = Math.max(2, H >> 2); if (!shot) { shot = target(W, H); blurA = target(w, h2); blurB = target(w, h2); }
      gl.disable(gl.DEPTH_TEST); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, shot.t); gl.copyTexImage2D(gl.TEXTURE_2D, 0, gl.RGB, 0, 0, W, H, 0); gl.useProgram(P.glow.p); gl.uniform1i(u.uTex, 0); gl.bindVertexArray(quadV);
      const pass = (to, from, mode, x, y) => { gl.bindFramebuffer(gl.FRAMEBUFFER, to ? to.f : null); gl.viewport(0, 0, to ? w : W, to ? h2 : H); gl.bindTexture(gl.TEXTURE_2D, from.t); gl.uniform1f(u.uMode, mode); gl.uniform2f(u.uDir, x, y); gl.drawArrays(gl.TRIANGLES, 0, 3); };
      pass(blurA, shot, 0, 2 / W, 2 / H); for (const k of [1, 2.4]) { pass(blurB, blurA, 1, k / w, 0); pass(blurA, blurB, 1, 0, k / h2); }
      gl.uniform1f(u.uAdd, L.bloom); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); pass(null, blurA, 2, 0, 0); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST);
    }
    gl.bindVertexArray(null); frames++;
  }
  const NIGHT = "night";
  function step(dt) {
    const k = 1 - Math.exp(-dt * 2.6); VIEW[page].forEach((v, i) => { cam[i] += (v - cam[i]) * k; });
    sx += (nx - sx) * (1 - Math.exp(-dt * 4)); sy += (ny - sy) * (1 - Math.exp(-dt * 4)); scrollS += (scroll - scrollS) * (1 - Math.exp(-dt * 5));
    yaw += yawV * dt; yawV *= Math.exp(-dt * 3); if (page !== "zen") { yaw *= Math.exp(-dt * 3); pit *= Math.exp(-dt * 3); } yaw = Math.max(-.62, Math.min(.62, yaw)); pit = Math.max(-.22, Math.min(.2, pit));
    if (grow !== growTo) { const d = dt / (growTo ? 1.5 : .36); grow = growTo ? Math.min(1, grow + d) : Math.max(0, grow - d); } swoop = growTo ? 1 - ease(grow) : swoop;
    if (fade < 1) { fade = Math.min(1, fade + dt / 1.1); look = between(from, want, fade); }
    simT += dt * live;
    // a storm: one soft glow in the clouds now and then, never a sharp flash
    if (wx.storm && live > .5) { boltIn -= dt; if (boltIn < 0) { boltIn = 11 + Math.random() * 14; boltT = 0; } } if (boltT < 1.6) { boltT += dt; bolt = Math.sin(Math.min(1, boltT / 1.6) * Math.PI) ** 2; } else bolt = 0;
  }
  const moving = () => grow !== growTo || fade < 1 || Math.abs(nx - sx) + Math.abs(ny - sy) > .004 || Math.abs(yawV) > .002 || Math.abs(scroll - scrollS) > .5 || VIEW[page].some((v, i) => Math.abs(v - cam[i]) > (i > 2 ? .0008 : .15));
  function loop(t) {
    raf = 0; if (!ok || !G || document.hidden) return;
    const idle = t - awake, act = moving(); live = still ? 0 : Math.max(0, Math.min(1, (REST - idle) / 2500));
    const dt = Math.min(.25, (t - last) / 1000);
    if (act || t < busy || t - lastDraw > 30) { if (lastDraw && t - last < 900) pace(t - last, act || t < busy); last = t; step(dt || .016); fit(); frame(cv.width, cv.height, .56); lastDraw = t; }
    if (act || live > 0) raf = requestAnimationFrame(loop); else lastDraw = 0;
  }
  /* too slow for this device: first fewer pixels, then motion only when something happens */
  let settle = 8; // the first frames of a new city are always slow and say nothing about the device
  function pace(ms, fast) { if (settle > 0) { settle--; return; } slow = ms > (fast ? 38 : 52) ? slow + (ms > 160 ? 5 : ms > 90 ? 2 : 1) : Math.max(0, slow - .5); if (slow > 24) { slow = 0; if (q > .6) q *= .72; else still = true; } }
  const REST = 60000;
  function wake(ms = 0) { const t = now(); awake = t; busy = Math.max(busy, t + ms); if (!raf && ok && G) { last = lastDraw = 0; last = t; raf = requestAnimationFrame(loop); } }

  let bolt = 0, boltT = 9, boltIn = 6;
  let showing = "", queue = 0, calm = false;
  /* s: {cfg, period, lm, landmark, water}; calm: no motion, draw one frame */
  async function show(s) {
    if (!ok) return false; const key = [s.cfg.seed, s.period].join(), city = cur !== s.cfg.seed, L = flatten(LOOK[s.period]); if (key === showing) return true; showing = key; const id = ++queue;
    from = look || L; want = L; fade = look && !calm ? 0 : 1; if (fade === 1) look = L;
    if (city) { if (!await load(s, G && !calm ? async () => { growTo = 0; wake(600); await new Promise(r => setTimeout(r, 340)); } : null)) return true; cur = s.cfg.seed; if (id !== queue && showing !== key) { cur = null; } grow = calm ? 1 : 0; growTo = 1; }
    else if (G) shadows(LOOK[s.period]);
    if (calm) { look = L; fade = 1; grow = growTo = 1; swoop = 0; live = 0; VIEW[page].forEach((v, i) => { cam[i] = v; }); fit(); frame(cv.width, cv.height, .56); } else wake(1800);
    document.body.classList.add("live3d"); return true;
  }
  return {
    init, show, wake,
    ready: () => ok,
    get on() { return ok && !!G; }, get info() { return { frames, q, still, grow, page, yaw, showing, live, cars: G && G.nc, tris: G && G.n / 3, shore: G && G.shore, wx: { ...wx }, wet: look && look.wet, cover: look && look.cover, cam: [...cam] }; },
    calm(v) { calm = v; },
    weather(w) { const n = { grey: 0, mist: 0, rain: 0, snow: 0, storm: 0, ...w }; if (Object.keys(n).every(k => n[k] === wx[k])) return; wx = n; const p = showing.split(",")[1]; if (!ok || !G || !p) return; from = look; want = flatten(LOOK[p]); if (calm) { look = want; fade = 1; fit(); frame(cv.width, cv.height, .56); } else { fade = 0; wake(1300); } },
    view(p) { page = VIEW[p] ? p : "today"; if (calm && G) { VIEW[page].forEach((v, i) => { cam[i] = v; }); fit(); frame(cv.width, cv.height, .56); } else wake(900); },
    look(x, y) { nx = Math.max(-1, Math.min(1, x)); ny = Math.max(-1, Math.min(1, y)); if (!calm) wake(120); },
    drag(dx, dy, v) { yaw -= dx * .0022; pit += dy * .0016; yawV = v ? -v * .0022 : 0; if (calm && G) { yaw = Math.max(-.62, Math.min(.62, yaw)); pit = Math.max(-.22, Math.min(.2, pit)); fit(); frame(cv.width, cv.height, .56); } else wake(200); },
    scroll(y) { scroll = Math.min(900, y); if (!calm) wake(120); },
    resize() { if (!ok || !G) return; if (calm) { fit(); frame(cv.width, cv.height, .56); } else wake(200); },
    /* a still picture of the city for the share image */
    snap(w, h, hor) { if (!ok || !G) return null; const old = [cv.width, cv.height], keep = [grow, swoop, fade, look, sx, sy, yaw, pit, [...cam]]; grow = 1; swoop = 0; fade = 1; look = want; sx = sy = yaw = pit = 0; VIEW.today.forEach((v, i) => { cam[i] = v; }); size(w, h); frame(w, h, hor); const c = document.createElement("canvas"); c.width = w; c.height = h; c.getContext("2d").drawImage(cv, 0, 0); [grow, swoop, fade, look, sx, sy, yaw, pit] = keep; keep[8].forEach((v, i) => { cam[i] = v; }); size(...old); frame(...old, .56); return c; },
    stop() { ok = false; cancelAnimationFrame(raf); raf = 0; if (cv) cv.remove(); const x = gl && gl.getExtension("WEBGL_lose_context"); if (x) x.loseContext(); gl = null; G = null; cur = null; showing = ""; look = null; cloud = mirror = shot = blurA = blurB = null; document.body.classList.remove("live3d"); }
  };
})();
