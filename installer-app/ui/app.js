(() => {
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
  const Q = new URLSearchParams(location.search), SNAP = Q.has('snap');
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const rand = (a, b) => a + Math.random() * (b - a), clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const scene = $('#scene');
  if (SNAP) { document.documentElement.classList.add('snap'); scene.style.animation = 'none'; scene.style.opacity = 1; $('#pane').style.animation = 'none'; $('#pane').style.opacity = 1; }
  /* ================= 1. مشهد WebGL2 خام: منارة وبحر وغيوم حجمية (بلا مكتبات) ================= */
  const stageEl = $('.stage'), canvas = $('#gl'), glLogEl = $('#glLog');
  const glErr = []; const logGL = m => { glErr.push(m); console.error(m); glLogEl.textContent += m + '\n'; };
  let gl = null;
  try { gl = canvas.getContext('webgl2', {antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: SNAP}); } catch (e) {}
  window.__bsGL = {errors: glErr};

  const VS_FULL = `#version 300 es
  out vec2 vUv; void main(){ vec2 p=vec2((gl_VertexID<<1)&2, gl_VertexID&2); vUv=p; gl_Position=vec4(p*2.-1.,0.,1.); }`;

  /* --- الشيدر الرئيسي: سماء حجمية + بحر Gerstner + منارة SDF + حزمة حجمية --- */
  const FS_SCENE = `#version 300 es
  precision highp float; precision highp sampler3D;
  in vec2 vUv; out vec4 oCol;
  uniform vec2 uRes; uniform float uTime, uTanF, uQ;
  uniform vec3 uCam, uFwd, uRight, uUp; uniform vec2 uShift;
  uniform float uLamp, uFlash, uStorm, uBad, uBeamA;
  uniform vec3 uFlashPos; uniform sampler3D uNoise;
  const float PI = 3.14159265;
  const vec3 LAMP = vec3(0., 48.9, 0.);
  const vec3 MOON = vec3(-.50, .55, .67);
  const vec3 WRECK = vec3(-4.,0.,-21.), FIRE = vec3(-4.4,1.3,-20.3);   // حطام الطائرة المشتعل
  float fireI(){ return .78+.14*sin(uTime*9.1)+.09*sin(uTime*23.7+1.3)+.08*sin(uTime*5.3+2.); }

  float hash21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
  float Nr(vec3 p){ return texture(uNoise,p).r; }   // fBm مخبوزة (3 أوكتافات)
  float Ng(vec3 p){ return texture(uNoise,p).g; }
  float Nb(vec3 p){ return texture(uNoise,p).b; }
  float Na(vec3 p){ return texture(uNoise,p).a; }
  float smin(float a,float b,float k){ float h=clamp(.5+.5*(b-a)/k,0.,1.); return mix(b,a,h)-k*h*(1.-h); }

  /* ---------- سماء وغيوم حجمية ---------- */
  vec3 horizonCol(){ return vec3(.040,.060,.086); }
  vec3 skyBase(vec3 rd){
    float h=clamp(rd.y,0.,1.);
    vec3 c=mix(horizonCol(), vec3(.010,.017,.028), pow(h,.4));
    c += uFlash*vec3(.10,.14,.22)*(.45+.55*(1.-h));
    return c;
  }
  // طبقة غيوم بين 70 و120 متراً؛ اللمعان الداخلي يتبع موضع الصاعقة
  vec4 clouds(vec3 ro, vec3 rd, int N, float jit){
    if(rd.y<.004) return vec4(0.,0.,0.,1.);
    float t0=(70.-ro.y)/rd.y, t1=min((120.-ro.y)/rd.y, t0+900.);
    if(t0>3500.) return vec4(0.,0.,0.,1.);
    float dt=(t1-t0)/float(N); float T=1.; vec3 acc=vec3(0.);
    for(int i=0;i<40;i++){
      if(i>=N) break;
      float tt=t0+(float(i)+jit)*dt; vec3 p=ro+rd*tt;
      vec3 q=p*vec3(.0072,.015,.0072)+vec3(uTime*.0030,0.,uTime*.0018);
      float b=Nr(q)*.62+Nr(q*2.7+.37)*.38;
      float h=(p.y-70.)/50.;
      float prof=smoothstep(0.,.2,h)*(1.-smoothstep(.5,1.,h));
      float dens=smoothstep(.45-.06*uStorm,.80,b)*prof;
      if(dens>.003){
        float sh=Nr((p+MOON*14.)*vec3(.0072,.015,.0072)+vec3(uTime*.0030,0.,uTime*.0018))*.62+Nr(((p+MOON*14.)*vec3(.0072,.015,.0072))*2.7+.37)*.38;
        float lit=clamp(1.-smoothstep(.45,.82,sh)*.8,0.,1.);
        vec3 amb=mix(vec3(.010,.015,.022), vec3(.030,.043,.062), h);
        vec3 L=amb+vec3(.16,.22,.32)*lit*.8;
        vec3 dl=p-uFlashPos;
        L+=uFlash*vec3(.55,.70,1.)*(2.0*exp(-dot(dl,dl)/(14000.))+.14);
        float a=1.-exp(-dens*dt*.055);
        acc+=T*a*L; T*=1.-a;
        if(T<.03) break;
      }
    }
    return vec4(acc,T);
  }
  vec3 skyCol(vec3 ro, vec3 rd, int N, float jit){
    vec3 b=skyBase(rd); vec4 c=clouds(ro,rd,N,jit);
    return b*c.a+c.rgb;
  }

  /* ---------- البحر: أمواج Gerstner متعددة النطاقات ---------- */
  const vec4 WV[6]=vec4[6](vec4(0.,62.,1.15,0.),vec4(.38,34.,.62,1.7),vec4(-.52,21.,.34,3.1),vec4(.95,11.,.17,.6),vec4(-1.15,6.,.085,2.2),vec4(1.55,3.1,.04,4.));
  const float WIND=.5;
  float damp(vec2 p){ return mix(.12,1.,smoothstep(9.,34.,length(p))); }
  // يعيد الإزاحة (dx,h,dz) ويملأ التسطيح comp وميل السطح n
  vec3 gers(vec2 p,int n,float dm,out vec3 nrm,out float comp){
    vec3 d=vec3(0.); comp=0.; nrm=vec3(0.,1.,0.);
    for(int i=0;i<6;i++){
      if(i>=n) break;
      vec4 w=WV[i]; float k=6.2831853/w.y, om=sqrt(9.81*k), a=w.z*dm*(.65+.5*uStorm);
      vec2 dir=vec2(cos(WIND+w.x),sin(WIND+w.x)); float th=k*dot(dir,p)-om*uTime+w.w;
      float Q=.13/(k*w.z), s=sin(th), c=cos(th);
      d.xz+=dir*(Q*a*c); d.y+=a*s; comp+=Q*k*a*s;
      nrm.xz-=dir*(k*a*c); nrm.y-=Q*k*a*s;
    }
    return d;
  }
  float ringH(vec2 xz){ float r=length(xz); return .30*sin(r*.9-uTime*1.9)*exp(-max(r-12.,0.)*.08)*smoothstep(10.,13.,r)*(.5+.5*uStorm); }
  float seaH(vec2 xz,int n){
    vec3 nr; float c; vec2 p0=xz;
    for(int i=0;i<2;i++){ vec3 d=gers(p0,n,damp(p0),nr,c); p0=xz-d.xz; }
    vec3 d=gers(p0,n,damp(p0),nr,c); return d.y+ringH(xz);
  }
  float seaHit(vec3 ro, vec3 rd){
    if(rd.y>=-.0008) return -1.;
    float amax=2.2*(.65+.5*uStorm);
    float tTop=max((amax-ro.y)/rd.y,0.), tBot=min((-amax-ro.y)/rd.y,2600.);
    if(tBot<=tTop) return -1.;
    float tp=tTop;
    for(int i=1;i<=16;i++){
      float tc=mix(tTop,tBot,float(i)/16.); vec3 pc=ro+rd*tc;
      if(pc.y-seaH(pc.xz,3)<0.){
        float a=tp,b=tc;
        for(int j=0;j<5;j++){ float m=.5*(a+b); vec3 pm=ro+rd*m; if(pm.y-seaH(pm.xz,3)>0.) a=m; else b=m; }
        return .5*(a+b);
      }
      tp=tc;
    }
    return tBot;
  }
  float islandR(vec2 xz){ return 12.4+2.2*(Nr(vec3(normalize(xz+1e-4)*.4+.5,.3))-.5)*2.; }
  vec3 seaShade(vec3 ro, vec3 rd, float t, float jit){
    vec3 p=ro+rd*t; vec2 xz=p.xz; vec3 nr; float comp; vec2 p0=xz;
    for(int i=0;i<2;i++){ vec3 d=gers(p0,6,damp(p0),nr,comp); p0=xz-d.xz; }
    vec3 d=gers(p0,6,damp(p0),nr,comp);
    vec3 n=normalize(nr);
    vec2 mu=vec2(Na(vec3(xz*.33+vec2(uTime*.05,0.),.2)),Na(vec3(xz*.33+vec2(0.,uTime*.04),.6)))-.5;
    n=normalize(n+vec3(mu.x,0.,mu.y)*(.16+.14*uStorm));
    vec3 refl=reflect(rd,n); refl.y=abs(refl.y)+.015; refl=normalize(refl);
    float cv=clamp(dot(n,-rd),0.,1.);
    float F=.02+.98*pow(1.-cv,5.);
    vec3 sky=skyCol(p,refl,int(8.*uQ)+2,jit);
    float hh=clamp(d.y/(1.8*(.65+.5*uStorm))*.5+.5,0.,1.);
    vec3 deep=vec3(.005,.020,.031), scat=vec3(.018,.075,.088)*pow(hh,2.2)*(.35+2.4*uFlash+.3*uStorm);
    vec3 col=mix(deep+scat,sky,F);
    // زبد: القمم المتقاربة + حافة الجزيرة
    float r=length(xz), ir=islandR(xz);
    float nz=Na(vec3(xz*.55+uTime*.03,.9));
    float crest=smoothstep(.30,.60,comp)*(.35+.65*nz);
    float shore=exp(-max(r-ir,0.)*.22)*smoothstep(ir-3.,ir,r)*(.55+.45*sin(r*1.5-uTime*2.2+nz*6.));
    float foam=clamp(crest+shore*.9,0.,1.);
    vec3 fl=vec3(.020,.030,.040)+uFlash*vec3(.45,.58,.85)*.8+uLamp*vec3(1.,.72,.4)*(45./(dot(p-LAMP,p-LAMP)+160.));
    col=mix(col,vec3(.62,.70,.76)*fl*3.2,foam*.85);
    // بريق المصباح والبرق على الماء
    vec3 L=normalize(LAMP-p), h=normalize(L-rd);
    col+=uLamp*vec3(1.,.74,.42)*pow(max(dot(n,h),0.),160.)*(9000./(dot(p-LAMP,p-LAMP)+3000.));
    vec3 Lf=normalize(uFlashPos-p), hf=normalize(Lf-rd);
    col+=uFlash*vec3(.6,.75,1.)*pow(max(dot(n,hf),0.),70.)*.55;
    vec3 vw=FIRE-p; float dw2=dot(vw,vw); vec3 hw=normalize(normalize(vw)-rd);
    col+=vec3(1.,.45,.14)*fireI()*(pow(max(dot(n,hw),0.),50.)*(700./(dw2+80.))+.55*(14./(dw2+14.))*(.4+.6*foam));
    return col;
  }

  /* ---------- منارة Rapture: برج آرت ديكو مثمّن بمصاطب متدرّجة، درج إلى الباب، وحطام طائرة يحترق ---------- */
  float towerR(float y){ return y<15.?5.:(y<31.?4.:3.2); }   // نصف قطر الوجه (apothem) لكل مصطبة
  float oct(vec2 q,float r){ q=abs(q); return max(max(q.x,q.y),(q.x+q.y)*.70710678)-r; }
  float sdBox(vec3 p,vec3 b){ vec3 q=abs(p)-b; return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.); }
  float torusXZ(vec3 p,float R,float r,float y){ return length(vec2(length(p.xz)-R,p.y-y))-r; }
  float rockD(vec3 p){
    float r=length(p.xz);
    float bound=length(max(vec2(r-19.,p.y-6.6),0.));
    if(bound>.6) return bound;
    float yy=clamp(p.y,-2.,5.2);
    float d=(r-14.*pow(clamp(1.-yy/5.2,0.,1.),.78))*.8;
    d=smin(d,length(p-vec3(9.5,.9,3.5))-3.0,1.6);
    d=smin(d,length(p-vec3(-8.5,.8,6.0))-3.3,1.6);
    d=smin(d,length(p-vec3(2.5,.6,-10.5))-3.4,1.6);
    d=smin(d,length(p-vec3(-5.,.5,-9.5))-2.4,1.2);
    d+=(texture(uNoise,p*.06).r-.5)*2.8+(texture(uNoise,p*.23).g-.5)*.5;
    return max(d,p.y-5.6);
  }
  // عمود زاوية يعلو فوق مصطبته كقمة
  float pier(vec2 q,float y,float R,float y0,float y1){ float c=R*1.0824; return max(max(abs(q.y)-.3,q.x-(c+.24)),max(max(y0-y,y-y1),(c-.7)-q.x)); }
  vec2 map(vec3 p){
    float y=p.y, r=length(p.xz);
    vec2 res=vec2(rockD(p),2.);
    // حطام الطائرة: جسم نصف غارق وذيل قائم ولهب
    vec3 wq=p-WRECK; float wb=length(wq)-7.5;
    if(wb<.5){
      vec3 a=vec3(-4.,-.7,2.4), b=vec3(4.4,.8,-1.4), pa=wq-a, ba=b-a; float h=clamp(dot(pa,ba)/dot(ba,ba),0.,1.);
      float dw=length(pa-ba*h)-(1.05-.35*h);
      vec3 fq=wq-b; float ca=.879, sa=-.476; fq.xz=vec2(ca*fq.x+sa*fq.z,-sa*fq.x+ca*fq.z); fq.x-=max(fq.y,0.)*.55;
      dw=min(dw,sdBox(fq-vec3(-.6,1.5,0.),vec3(.9,1.5,.09)));
      dw=min(dw,sdBox(fq-vec3(-.5,.2,0.),vec3(.6,.06,1.6)));
      dw=max(dw,-.6-y);
      if(dw<res.x) res=vec2(dw,6.);
      vec3 f=p-FIRE; f.y=f.y>0.?f.y*.42:f.y*1.6;
      float df=length(f)-1.15-(Nr(p*.32+vec3(0.,-uTime*.9,uTime*.1))-.5)*2.2;
      vec3 f2=p-(FIRE+vec3(2.6,-.9,-1.8)); f2.y=f2.y>0.?f2.y*.5:f2.y*1.6;
      df=min(df,length(f2)-.7-(Nr(p*.4+vec3(.3,-uTime*1.1,0.))-.5)*1.6);
      df=max(df,-.3-y);
      if(df<res.x) res=vec2(df,7.);
    } else res.x=min(res.x,wb);
    // البرج: ثلاث مصاطب مثمّنة بأفاريز
    float dT=max(oct(p.xz,5.),max(1.4-y,y-15.));
    dT=min(dT,max(oct(p.xz,4.),max(14.-y,y-31.)));
    dT=min(dT,max(oct(p.xz,3.2),max(30.-y,y-45.9)));
    dT=min(dT,max(oct(p.xz,5.4),abs(y-15.)-.35));
    dT=min(dT,max(oct(p.xz,4.4),abs(y-31.)-.32));
    dT=min(dT,max(oct(p.xz,3.55),abs(y-42.9)-.3));
    dT=min(dT,max(oct(p.xz,5.7),max(2.4-y,y-4.1)));   // المنصة عند الباب
    if(r<6.){
      float s8=.78539816, a8=mod(atan(p.z,p.x)-.39269908+s8*.5,s8)-s8*.5; vec2 q8=vec2(cos(a8),sin(a8))*r;
      dT=min(dT,pier(q8,y,5.,4.1,17.4)); dT=min(dT,pier(q8,y,4.,15.,33.2)); dT=min(dT,pier(q8,y,3.2,31.,45.9));
    }
    if(dT<res.x) res=vec2(dT,1.);
    // الدرج من الماء إلى الباب، وعمودا إنارة
    float sb=sdBox(p-vec3(9.,1.8,0.),vec3(4.4,4.4,3.));
    if(sb<.4){
      float k=clamp(floor((p.x-5.6)/.55),0.,11.), hs=4.1-k*.37;
      float st=max(max(abs(p.z)-1.75,y-hs),max(p.x-12.3,max(5.4-p.x,-1.4-y)));
      float wl=max(max(abs(abs(p.z)-2.)-.2,y-(4.65-(p.x-5.6)*.66)),max(p.x-12.5,max(5.4-p.x,-1.4-y)));
      vec2 lz=vec2(abs(p.z)-2.,p.x-12.25);
      float post=max(length(lz)-.13,max(-1.-y,y-2.9));
      float d=min(st,min(wl,post)); if(d<res.x) res=vec2(d,1.);
      float gl=length(vec3(lz.y,y-3.15,lz.x))-.3; if(gl<res.x) res=vec2(gl,8.);
    } else res.x=min(res.x,sb);
    // الشرفة السفلية (y=31) مع درابزين
    float bl=length(max(vec2(r-6.,abs(y-30.8)-1.6),0.));
    if(bl<.4){
      float dS=max(r-(towerR(31.)+1.35),abs(y-31.45)-.18); if(dS<res.x) res=vec2(dS,1.);
      float a=atan(p.z,p.x), sec=6.2831853/22., an=mod(a+sec*.5,sec)-sec*.5; vec2 q=vec2(cos(an),sin(an))*r;
      float rr=towerR(31.)+1.2;
      float dI=min(max(length(vec2(q.x-rr,q.y))-.04,abs(y-32.1)-.65),min(torusXZ(p,rr,.045,32.75),torusXZ(p,rr,.03,31.85)));
      if(dI<res.x) res=vec2(dI,3.);
    } else res.x=min(res.x,bl);
    // المجموعة العليا كما في صورة Rapture: شرفة خشب واسعة بدرابزين خشبي، غرفة زجاج أسطوانية بقوائم، تاج مربّع متدرّج وسارية
    float bu=length(max(vec2(r-6.,abs(y-51.5)-6.5),0.));
    if(bu<.5){
      float dS=max(r-5.,abs(y-46.3)-.4); if(dS<res.x) res=vec2(dS,5.);          // أرضية الشرفة (خشب)
      float a=atan(p.z,p.x), s28=6.2831853/28., an=mod(a+s28*.5,s28)-s28*.5; vec2 q=vec2(cos(an),sin(an))*r;
      float dW=min(max(length(vec2(q.x-4.75,q.y))-.06,abs(y-47.47)-.78),min(torusXZ(p,4.75,.09,48.22),torusXZ(p,4.75,.05,47.45)));
      dW=min(dW,max(r-.1,max(53.-y,y-57.5)));                                  // السارية
      if(dW<res.x) res=vec2(dW,5.);
      float s12=6.2831853/12., a12=mod(a+s12*.5,s12)-s12*.5; vec2 q12=vec2(cos(a12),sin(a12))*r;
      float dI=min(max(length(vec2(q12.x-1.8,q12.y))-.07,abs(y-48.9)-1.7),max(r-2.15,abs(y-46.95)-.25));
      if(dI<res.x) res=vec2(dI,3.);
      float dG=max(r-1.8,abs(y-48.9)-1.7); if(dG<res.x) res=vec2(dG,4.);
      float dD=sdBox(p-vec3(0.,50.92,0.),vec3(1.85,.32,1.85));
      dD=min(dD,sdBox(p-vec3(0.,51.54,0.),vec3(1.45,.3,1.45)));
      dD=min(dD,sdBox(p-vec3(0.,52.14,0.),vec3(1.,.3,1.)));
      dD=min(dD,sdBox(p-vec3(0.,52.72,0.),vec3(.55,.28,.55)));
      if(dD<res.x) res=vec2(dD,1.);
    } else res.x=min(res.x,bu);
    return res;
  }
  vec3 calcN(vec3 p){
    const vec2 e=vec2(1.,-1.)*.0035; float s=max(length(p-uCam)*.12,1.);
    vec2 k=e*s;
    return normalize(k.xyy*map(p+k.xyy).x+k.yyx*map(p+k.yyx).x+k.yxy*map(p+k.yxy).x+k.xxx*map(p+k.xxx).x);
  }
  // مواد الحجر: كتل متعاقبة، ملاط، رطوبة، وصدأ يسيل من الشرفات
  vec3 stoneAlb(vec3 p, out float wet){
    float a=atan(p.z,p.x), r=length(p.xz), u=a*r, v=p.y;
    float row=floor(v/.9), off=mod(row,2.)*.55;
    float cu=(u+off*1.15)/1.15; float cid=floor(cu); vec2 f=vec2(fract(cu),fract(v/.9));
    float mor=smoothstep(0.,.07,min(f.x,1.-f.x))*smoothstep(0.,.07,min(f.y,1.-f.y));
    float h=hash21(vec2(cid,row));
    vec3 base=mix(vec3(.16,.185,.21),vec3(.26,.29,.32),h)*(.8+.4*Na(p*2.6));
    base*=mix(.45,1.,mor);
    float streak=smoothstep(.5,.78,Nb(vec3(u*.55,v*.045,.37)));
    float rust=0.;
    for(int i=0;i<3;i++){ float yl=i==0?15.:(i==1?31.:44.6); float dd=yl-v; if(dd>0.) rust+=exp(-dd/(i==0?3.5:4.5))*smoothstep(.5,.7,Nb(vec3(u*1.3,v*.03,.5+float(i))))*step(0.,dd); }
    base=mix(base,vec3(.30,.14,.08)*(.6+.8*Na(p*4.)),clamp(rust*.9,0.,.75));
    base*=1.-.35*streak;
    wet=(1.-smoothstep(2.,16.,v))*.7+streak*.4;
    base=mix(base,base*vec3(.75,.95,.8),(1.-smoothstep(2.,7.,v))*.6);
    return base;
  }
  vec3 shadeHit(vec3 p, vec3 rd, float mat, float t, out float emisAmt){
    emisAmt=0.;
    if(mat>6.5){
      if(mat<7.5){ float hh=clamp((p.y+.3)/4.5,0.,1.), nn=Nr(p*.55+vec3(0.,-uTime*1.4,0.));
        emisAmt=1.; return mix(vec3(1.,.30,.05),vec3(1.,.82,.42),(1.-hh)*nn)*(1.4+2.2*nn)*fireI()*(1.-hh*.6); }
      emisAmt=1.; return vec3(1.,.80,.50)*2.2*(1.-uBad*.85);
    }
    vec3 n=calcN(p); float wet=.2; vec3 alb; float gloss=.15;
    if(mat<1.5){
      alb=stoneAlb(p,wet); gloss=.15+wet*.5;
    } else if(mat<2.5){
      float st=sin(p.y*5.5+Nr(p*.12)*5.)*.5+.5;
      alb=vec3(.07,.082,.092)*(.55+.9*Na(p*.9))*mix(.8,1.2,st);
      alb=mix(alb,vec3(.025,.05,.04),(1.-smoothstep(.2,2.2,p.y))*.8);
      wet=.85; gloss=.55;
    } else if(mat<3.5){
      alb=vec3(.045,.042,.044); float rst=smoothstep(.5,.68,Na(p*3.2)); alb=mix(alb,vec3(.28,.12,.06),rst*.85); wet=.3; gloss=.2+(1.-rst)*.4;
    } else if(mat>5.5){ alb=vec3(.05,.052,.055)*(.6+.8*Na(p*1.3)); alb=mix(alb,vec3(.02,.016,.014),smoothstep(.4,.7,Nb(p*.8))); gloss=.35; wet=.6;
    } else { float sm=fract(atan(p.z,p.x)*7.6394); alb=vec3(.20,.135,.08)*(.6+.6*Na(p*vec3(1.5,9.,1.5)));   // خشب مبلول بفواصل ألواح
      alb*=mix(.5,1.,smoothstep(0.,.07,min(sm,1.-sm))); gloss=.3; wet=.55; }
    // إضاءة: قمر خافت، برق، مصباح دافئ، سماء محيطة
    float ao=1.; for(int i=1;i<=3;i++){ float hh=.45*float(i); ao-=(hh-map(p+n*hh).x)*.5/float(i*i+1); } ao=clamp(ao,.25,1.);
    vec3 amb=mix(vec3(.012,.016,.021),vec3(.026,.036,.054),n.y*.5+.5)*(1.+uFlash*3.);
    vec3 col=alb*amb*ao*1.6;
    vec3 Lm=normalize(MOON); col+=alb*vec3(.30,.42,.60)*.85*max(dot(n,Lm),0.)*ao; col+=alb*vec3(.22,.30,.42)*.35*pow(1.-max(dot(n,-rd),0.),3.)*ao; // حافة قمرية
    vec3 Lf=normalize(uFlashPos-p); col+=alb*vec3(.55,.70,1.)*uFlash*1.0*max(dot(n,Lf),0.)*ao;
    vec3 Ld=LAMP-p; float dl=length(Ld); col+=alb*vec3(1.,.70,.40)*uLamp*(70./(dl*dl+5.))*max(dot(n,Ld/dl)*.8+.2,0.)*ao*(1.-step(1.5,mat)*0.);
    // لمعان الأسطح الرطبة
    vec3 refl=reflect(rd,n); float F=.04+.96*pow(1.-max(dot(n,-rd),0.),5.);
    col+=skyBase(refl)*F*gloss*ao;
    vec3 h=normalize(Lm-rd); col+=vec3(.5,.62,.85)*.08*pow(max(dot(n,h),0.),40.)*gloss;
    h=normalize(Lf-rd); col+=vec3(.6,.75,1.)*uFlash*.5*pow(max(dot(n,h),0.),50.)*gloss;
    h=normalize(Ld/dl-rd); col+=vec3(1.,.8,.5)*uLamp*pow(max(dot(n,h),0.),60.)*gloss*(60./(dl*dl+5.));
    // ضوء الحطام المشتعل
    vec3 Lw=FIRE-p; float dw=length(Lw); col+=alb*vec3(1.,.42,.13)*fireI()*(110./(dw*dw+10.))*max(dot(n,Lw/dw)*.8+.2,0.)*ao;
    // شقوق نوافذ رأسية طويلة على الأوجه بالتناوب، وباب مقوّس على الوجه الأمامي
    if(mat<1.5){
      float a=atan(p.z,p.x), s8=.78539816, fi=floor(a/s8+.5), fa=fi*s8;
      vec2 nF=vec2(cos(fa),sin(fa)); float u=dot(p.xz,vec2(-nF.y,nF.x)), dn=dot(p.xz,nF), R=towerR(p.y);
      vec3 em=vec3(0.);
      if(dn<R+.06&&abs(u)<R*.414-.12&&p.y>4.1&&p.y<44.6){
        float tier=p.y<15.?0.:(p.y<31.?1.:2.);
        float y0=tier<.5?6.8:(tier<1.5?18.:33.5), y1=tier<.5?12.6:(tier<1.5?28.4:41.4);
        float lit=step(.5,mod(fi+tier,2.)); if(abs(fi)<.5&&tier<.5) lit=0.;
        if(abs(u)<.17&&p.y>y0&&p.y<y1){
          if(lit>.5){ float fl=.86+.08*sin(uTime*(2.3+fi*.7+tier)+fi*7.1)+.06*sin(uTime*(7.9+fi)+tier*3.);
            em=mix(vec3(1.,.42,.14),vec3(1.,.72,.38),smoothstep(y0,y1,p.y))*1.25*fl*(.7+.3*smoothstep(.17,0.,abs(u))); }
          else col*=.3;
        } else if(abs(u)<.34&&p.y>y0-.3&&p.y<y1+.3) col*=.55;
        // الباب
        float dv=p.y-4.1;
        if(abs(fi)<.5&&abs(u)<1.05&&dv<3.2&&(dv<2.15||length(vec2(u,dv-2.15))<1.05)){
          col=vec3(.012,.012,.014)+vec3(1.,.55,.22)*.85*(1.-smoothstep(0.,1.6,dv))*(1.-uBad);
          if(abs(u)>.92||abs(u)<.05) col*=.4;
        }
      }
      em*=1.-uBad*.95; col+=em; emisAmt=length(em);
    }
    return col;
  }
  vec3 glassShade(vec3 p, vec3 rd){
    vec3 n=calcN(p); float F=.04+.96*pow(1.-max(dot(n,-rd),0.),5.);
    vec3 refl=reflect(rd,n);
    float lens=.55+.45*sin(p.y*34.);
    vec3 inner=vec3(1.,.78,.42)*(2.4*lens+.5)*uLamp*(1.-.5*F);
    vec3 dark=vec3(.006,.010,.016)+skyBase(refl)*F*1.4;
    return dark+inner;
  }

  /* ---------- حجوم: ضباب، حزمة المنارة، رذاذ ---------- */
  float fogDens(vec3 p){
    float h=exp(-max(p.y,0.)/55.);
    float base=(.0011+.0040*uStorm*h)*(.55+.9*Nr(p*vec3(.02,.03,.02)+vec3(uTime*.010,0.,0.)));
    float band=0.; for(int i=0;i<2;i++){ float c=i==0?21.:38.; float qy=(p.y-c)/3.6; band+=.042*exp(-qy*qy)*smoothstep(.34,.76,Nr(p*.028+float(i)*.31+vec3(uTime*.004,0.,0.))); }
    return base+band+.0005*uStorm;
  }
  float beamScatter(vec3 ro, vec3 rd, float tmax, vec3 dB, float inten){
    vec3 w0=ro-LAMP; float b=dot(rd,dB), d=dot(rd,w0), e=dot(dB,w0), den=1.-b*b;
    float tc=den>1e-4?(b*e-d)/den:0.;
    float sc=den>1e-4?(e-b*d)/den:e;
    float sg=.5+max(sc,0.)*.05;
    float sinG=sqrt(max(den,.0004));
    float W=clamp(3.2*sg/sinG,2.,160.);
    float acc=0.; float dtS=2.*W/16.;
    for(int i=0;i<16;i++){
      float tt=tc+(float(i)/15.*2.-1.)*W;
      if(tt<0.||tt>tmax) continue;
      vec3 p=ro+rd*tt; vec3 v=p-LAMP; float s=dot(v,dB); if(s<0.) continue;
      float dist=length(v-dB*s), sig=.45+s*.045;
      float I=exp(-.5*dist*dist/(sig*sig))*(inten/(1.+s*s*.0016))*(10./(sig*sig+8.));
      acc+=I*(fogDens(p)*60.+.15)*dtS;
    }
    return acc*.9;
  }

  void main(){
    vec2 uv=(gl_FragCoord.xy/uRes)*2.-1.+uShift; uv.x*=uRes.x/uRes.y; // إزاحة العدسة: الخطوط الرأسية تبقى رأسية
    vec3 rd=normalize(uFwd+uRight*uv.x*uTanF+uUp*uv.y*uTanF);
    vec3 ro=uCam;
    float jit=hash21(gl_FragCoord.xy+fract(uTime*.37)*91.);
    float tHit=1e9; float mat=0.; vec3 col=vec3(0.); float emis=0.;
    // اختبار اسطوانة حدّية حول المنارة
    float a2=dot(rd.xz,rd.xz), b2=dot(ro.xz,rd.xz), c2=dot(ro.xz,ro.xz)-35.*35.;
    float disc=b2*b2-a2*c2; bool tower=false; float tn=0., tf=0.;
    if(disc>0.&&a2>1e-6){
      float s=sqrt(disc); float t1=(-b2-s)/a2, t2=(-b2+s)/a2;
      float ty0=(-2.-ro.y)/rd.y, ty1=(58.-ro.y)/rd.y; if(ty0>ty1){ float tmp=ty0; ty0=ty1; ty1=tmp; }
      if(abs(rd.y)<1e-5){ ty0=-1e9; ty1=1e9; }
      tn=max(max(t1,ty0),0.); tf=min(t2,ty1); tower=tf>tn;
    }
    float ts=seaHit(ro,rd);
    if(tower){
      float t=tn; int NS=int(70.*uQ)+14;
      for(int i=0;i<84;i++){
        if(i>=NS) break;
        vec2 m=map(ro+rd*t);
        if(m.x<.0018*t){ tHit=t; mat=m.y; break; }
        t+=m.x*.92; if(t>tf) break;
      }
    }
    float tSurf=tHit; vec3 surf=vec3(0.); bool isSky=false;
    if(tHit<1e8){
      vec3 p=ro+rd*tHit;
      if(mat>3.5&&mat<4.5) surf=glassShade(p,rd); else surf=shadeHit(p,rd,mat,tHit,emis);
      if(ts>0.&&ts<tHit){ tSurf=ts; surf=seaShade(ro,rd,ts,jit); }
    } else if(ts>0.){
      tSurf=ts; surf=seaShade(ro,rd,ts,jit);
    } else { isSky=true; tSurf=900.; surf=skyCol(ro,rd,int(24.*uQ)+6,jit); }
    // ضباب حجمي + إضاءة المصباح والحزمة
    float tm=min(tSurf,isSky?150.:320.); int NF=int(16.*uQ)+6; float dtf=tm/float(NF);
    float T=1.; vec3 ins=vec3(0.);
    vec3 fogC=vec3(.022,.034,.050)+uFlash*vec3(.07,.095,.15);
    for(int i=0;i<22;i++){
      if(i>=NF) break;
      vec3 p=ro+rd*((float(i)+jit)*dtf);
      float dn=fogDens(p)*dtf; vec3 vL=p-LAMP;
      vec3 vF=p-FIRE; vec3 li=fogC+uLamp*vec3(1.,.74,.44)*3.2/(1.+dot(vL,vL)*.05)+vec3(1.,.42,.12)*fireI()*1.6/(1.+dot(vF,vF)*.07);
      ins+=T*(1.-exp(-dn))*li; T*=exp(-dn);
    }
    if(isSky) T=mix(T,T*.55+.0,0.);
    col=surf*T+ins;
    if(uLamp>.01){
      vec3 dB=vec3(cos(uBeamA),-.010,sin(uBeamA)); dB=normalize(dB);
      float bs=beamScatter(ro,rd,tm,dB,1.)+.5*beamScatter(ro,rd,tm,-dB,1.);
      col+=uLamp*vec3(1.,.80,.52)*bs;
      vec3 toL=LAMP-ro; float dlL=length(toL); float ca=max(dot(rd,toL/dlL),0.);
      if(tSurf>dlL) col+=uLamp*vec3(1.,.8,.5)*(pow(ca,1800.)*1.4+pow(ca,140.)*.28)*clamp(40./dlL,.25,2.5);
    }
    // تعتيم الحالة غير المتوافقة وتحويل لونها
    float lum=dot(col,vec3(.30,.55,.15)); col=mix(col,vec3(lum)*.55,uBad*.8)*mix(1.,.5,uBad);
    // تحويل لوني سينمائي + غاما
    col*=1.25; col=(col*(2.51*col+.03))/(col*(2.43*col+.59)+.14);
    col=pow(clamp(col,0.,1.),vec3(1./2.2));
    col+=(hash21(gl_FragCoord.xy+fract(uTime)*17.)-.5)/200.;
    float depth=sqrt(clamp(tSurf/400.,0.,1.));
    oCol=vec4(col,depth);
  }`;

  const FS_BLUR = `#version 300 es
  precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D uTex; uniform vec2 uDir; uniform float uThr;
  void main(){
    vec3 s=vec3(0.); float w[5]=float[5](.227,.194,.121,.054,.016);
    for(int i=-4;i<=4;i++){ vec3 c=texture(uTex,vUv+uDir*float(i)*1.6).rgb; if(uThr>0.){ c=max(c-uThr,0.)/(1.-uThr+.001); c=c*c; } s+=c*w[abs(i)>3?4:abs(i)]; }
    o=vec4(s,1.);
  }`;
  const FS_COMP = `#version 300 es
  precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D uScene, uBloom; uniform vec2 uRes;
  float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
  void main(){
    vec3 c=texture(uScene,vUv).rgb; vec3 b=texture(uBloom,vUv).rgb;
    vec2 q=(vUv-.5)*vec2(uRes.x/uRes.y,1.);
    float vg=mix(.62,1.,1.-smoothstep(.30,1.05,length(q)));
    vec3 col=(c+b*.95)*vg;
    col+=(h21(gl_FragCoord.xy)-.5)/120.;
    o=vec4(col,1.);
  }`;

  /* --- جسيمات: مطر ثلاثي الأبعاد، رذاذ، وصاعقة. رباعيات في فضاء الشاشة --- */
  const VS_STREAK_HEAD = `#version 300 es
  precision highp float;
  uniform vec3 uCam, uFwd, uRight, uUp; uniform float uTanF, uTime, uStorm, uFlash, uLamp, uBeamA, uPx; uniform vec2 uRes, uShift;
  out vec2 vE; out float vA; out float vDist; out vec3 vTint;
  vec4 proj(vec3 p){ vec3 d=p-uCam; float w=dot(d,uFwd); return vec4(dot(d,uRight)/(uTanF*uRes.x/uRes.y)-uShift.x*w, dot(d,uUp)/uTanF-uShift.y*w, 0., w); }
  float beamAt(vec3 p, vec3 dB){ vec3 v=p-vec3(0.,48.6,0.); float s=dot(v,dB); if(s<0.) return 0.; float d=length(v-dB*s), sg=.5+s*.05+.8; return exp(-.5*d*d/(sg*sg))*(1./(1.+s*s*.002)); }
  void emit(vec3 p0, vec3 p1, float wpx, float alpha, vec3 tint, float dist){
    vec4 a=proj(p0), b=proj(p1); int id=gl_VertexID; float side=float(id&1)*2.-1.; int end=id>>1;
    if(a.w<.15||b.w<.15||alpha<.002){ gl_Position=vec4(2.,2.,2.,1.); vE=vec2(0.); vA=0.; vDist=0.; vTint=vec3(0.); return; }
    vec2 na=a.xy/a.w, nb=b.xy/b.w; vec2 dir=(nb-na)*uRes; float L=length(dir); dir=L>1e-4?dir/L:vec2(0.,1.); vec2 nrm=vec2(-dir.y,dir.x);
    vec2 pos=(end==0?na:nb); vec2 off=nrm*side*wpx/uRes + dir*(end==0?-1.:1.)*wpx*.5/uRes;
    gl_Position=vec4(pos+off,0.,1.); vE=vec2(side,0.); vA=alpha; vDist=dist; vTint=tint;
  }`;
  const VS_RAIN = VS_STREAK_HEAD + `
  in vec4 aSeed; uniform float uMode;
  void main(){
    if(uMode<.5){
      vec3 S=vec3(46.,34.,46.); vec3 v=vec3(3.2,-11.,1.4)*(.8+.3*uStorm);
      // المطر يتحرك مع سرعته v (كان بالعكس فيصعد)
      vec3 q=aSeed.xyz*S+v*uTime; vec3 pos=uCam+(mod(q-uCam+S*.5,S)-S*.5);
      vec3 p1=pos-v*(.045+.03*aSeed.w);
      float dist=length(pos-uCam);
      float a=.34*(1.-smoothstep(16.,44.,dist))*smoothstep(.5,1.6,dist)*(.45+.55*aSeed.w);
      if(pos.y<.3||pos.y>110.) a=0.;
      float bf=0.; vec3 dB=normalize(vec3(cos(uBeamA),-.01,sin(uBeamA))); bf=beamAt(pos,dB)+.5*beamAt(pos,-dB); bf=clamp(bf*uLamp,0.,1.);
      vec3 tint=mix(vec3(.52,.64,.80),vec3(1.,.84,.58),bf)*(1.+uFlash*.8);
      a=a*(1.+uFlash*.6)+bf*.4*step(.002,a);
      float w=(.8+1.5*(1.-smoothstep(1.,14.,dist)))*uPx;
      emit(pos,p1,w,a,tint,dist);
    } else {
      float ang=aSeed.x*6.2831853, rad=10.5+aSeed.y*8.;
      float life=fract(uTime*.30+aSeed.z); float hgt=4.*life*(1.-life)*(1.2+3.2*aSeed.w)*(.45+.55*uStorm);
      vec3 pos=vec3(cos(ang)*(rad+life*1.5),.15+hgt,sin(ang)*(rad+life*1.5)); vec3 p1=pos-vec3(0.,.55,0.);
      float dist=length(pos-uCam); float a=(1.-life)*.30*smoothstep(.8,2.,dist)*(1.-smoothstep(30.,80.,dist));
      vec3 tint=vec3(.72,.82,.92)*(1.+uFlash*2.4)+vec3(1.,.7,.4)*uLamp*.05;
      emit(pos,p1,2.4*uPx,a,tint,dist);
    }
  }`;
  const VS_BOLT = VS_STREAK_HEAD + `
  in vec3 aP0; in vec3 aP1; in vec2 aW; uniform float uAmp;
  void main(){
    vec3 mid=(aP0+aP1)*.5; float dist=length(mid-uCam);
    vec3 tint=mix(vec3(.88,.94,1.),vec3(.45,.62,1.),smoothstep(3.,6.,aW.x));
    emit(aP0,aP1,aW.x*uPx,aW.y*uAmp,tint,dist);
  }`;
  const FS_STREAK = `#version 300 es
  precision highp float; in vec2 vE; in float vA; in float vDist; in vec3 vTint; out vec4 o;
  uniform sampler2D uScene; uniform vec2 uRes; uniform float uBolt;
  void main(){
    float edge=1.-smoothstep(.25,1.,abs(vE.x));
    float sd=texture(uScene,gl_FragCoord.xy/uRes).a; sd=sd*sd*400.;
    float vis=1.-smoothstep(sd-.3,sd+(uBolt>.5?10.:.9),vDist);
    o=vec4(vTint,vA*edge*vis);
  }`;

  const GLS = {};
  function compile(type, src, name) {
    const sh = gl.createShader(type); gl.shaderSource(sh, src); gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) { logGL(`[shader ${name}] ` + gl.getShaderInfoLog(sh)); return null; }
    return sh;
  }
  function program(name, vs, fs, attribs) {
    const v = compile(gl.VERTEX_SHADER, vs, name + '.vs'), f = compile(gl.FRAGMENT_SHADER, fs, name + '.fs'); if (!v || !f) return null;
    const p = gl.createProgram(); gl.attachShader(p, v); gl.attachShader(p, f);
    (attribs || []).forEach((a, i) => gl.bindAttribLocation(p, i, a)); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { logGL(`[link ${name}] ` + gl.getProgramInfoLog(p)); return null; }
    const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (let i = 0; i < n; i++) { const info = gl.getActiveUniform(p, i), nm = info.name.replace(/\[0\]$/, ''); u[nm] = gl.getUniformLocation(p, info.name); }
    return {p, u};
  }
  const hasGL = !!gl;
  let glReady = false;
  const cam = {pos: [0, 5, 27], fwd: [-1, 0, 0], right: [0, 0, 1], up: [0, 1, 0], tanF: Math.tan(24 * Math.PI / 180), shift: [0, 0]};
  let bolt = null, flashEnv = 0, flashPos = [0, 95, 100], boltAmp = 0;
  let sceneTex, sceneFbo, bloomTex = [], bloomFbo = [], noiseTex, rainBuf, boltBuf, rainN = 0, emptyVao, rainVao, boltVao, scale = 1, fixedScale = Q.has('res') ? +Q.get('res') : null;
  // جودة الرسم: عالية (الافتراضي، تخفيض محدود)، تلقائي، منخفضة. تُحفظ في localStorage
  const QUAL = {high: {ar: 'عالية', start: 1, min: .7, q: 1}, auto: {ar: 'تلقائي', start: .8, min: .4, q: 1}, low: {ar: 'منخفضة', start: .5, min: .5, q: .55}};
  let qmode = 'high'; try { const v = localStorage.getItem('bs-quality'); if (QUAL[v]) qmode = v; } catch (e) {}
  let MINS = 1, MAXS = 1, slowSince = 0, calmSince = 0, blurred = false;

  function mulberry(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  // نسيج ضجيج ثلاثي الأبعاد دوري يُولَّد مرة واحدة على CPU: R,A fBm، G,B بتردد مختلف
  function makeNoise(N) {
    const rnd = mulberry(1337), data = new Uint8Array(N * N * N * 4), vals = new Float32Array(N * N * N * 4);
    const cfg = [[[4, .55], [8, .3], [16, .15]], [[8, 1]], [[5, .6], [10, .4]], [[6, .5], [12, .3], [24, .2]]];
    for (let ch = 0; ch < 4; ch++) {
      const oct = cfg[ch].map(([f, a]) => { const l = new Float32Array(f * f * f); for (let i = 0; i < l.length; i++) l[i] = rnd(); return {f, a, l}; });
      let sum = 0, sq = 0;
      for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
        let v = 0;
        for (const o of oct) {
          const f = o.f, gx = x / N * f, gy = y / N * f, gz = z / N * f, ix = gx | 0, iy = gy | 0, iz = gz | 0;
          let tx = gx - ix, ty = gy - iy, tz = gz - iz; tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty); tz = tz * tz * (3 - 2 * tz);
          const X = (ix + 1) % f, Y = (iy + 1) % f, Z = (iz + 1) % f, l = o.l, I = (a, b, c) => l[(c * f + b) * f + a];
          const c00 = I(ix, iy, iz) * (1 - tx) + I(X, iy, iz) * tx, c10 = I(ix, Y, iz) * (1 - tx) + I(X, Y, iz) * tx, c01 = I(ix, iy, Z) * (1 - tx) + I(X, iy, Z) * tx, c11 = I(ix, Y, Z) * (1 - tx) + I(X, Y, Z) * tx;
          v += o.a * ((c00 * (1 - ty) + c10 * ty) * (1 - tz) + (c01 * (1 - ty) + c11 * ty) * tz);
        }
        vals[((z * N + y) * N + x) * 4 + ch] = v; sum += v; sq += v * v;
      }
      const n = N * N * N, mean = sum / n, sd = Math.sqrt(sq / n - mean * mean);
      for (let i = 0; i < n; i++) { const v = .5 + (vals[i * 4 + ch] - mean) / (sd * 4.6); data[i * 4 + ch] = Math.max(0, Math.min(255, v * 255)); }
    }
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_3D, t);
    gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA8, N, N, N, 0, gl.RGBA, gl.UNSIGNED_BYTE, data);
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    for (const w of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(gl.TEXTURE_3D, w, gl.REPEAT);
    return t;
  }
  function makeTarget(w, h) {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    return {t, f, w, h};
  }
  let cw = 0, ch = 0, tScene, tB1, tB2, dprC = 1;
  function resizeGL() {
    dprC = Math.min(devicePixelRatio || 1, 1.5);
    cw = Math.max(2, Math.round(stageEl.clientWidth * dprC)); ch = Math.max(2, Math.round(stageEl.clientHeight * dprC));
    if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; }
    const sw = Math.max(2, Math.round(cw * scale)), sh = Math.max(2, Math.round(ch * scale));
    if (!tScene || tScene.w !== sw || tScene.h !== sh) { tScene = makeTarget(sw, sh); }
    const bw = Math.max(2, cw >> 2), bh = Math.max(2, ch >> 2);
    if (!tB1 || tB1.w !== bw || tB1.h !== bh) { tB1 = makeTarget(bw, bh); tB2 = makeTarget(bw, bh); }
    dirtyView = true;
  }
  let dirtyView = true;

  if (hasGL) {
    try {
      GLS.scene = program('scene', VS_FULL, FS_SCENE); GLS.blur = program('blur', VS_FULL, FS_BLUR); GLS.comp = program('comp', VS_FULL, FS_COMP);
      GLS.rain = program('rain', VS_RAIN, FS_STREAK, ['aSeed']); GLS.bolt = program('bolt', VS_BOLT, FS_STREAK, ['aP0', 'aP1', 'aW']);
      glReady = !!(GLS.scene && GLS.blur && GLS.comp && GLS.rain && GLS.bolt);
      if (glReady) {
        noiseTex = makeNoise(48);
        emptyVao = gl.createVertexArray();
        const rnd = mulberry(99), MAXR = 3200, seeds = new Float32Array(MAXR * 4); for (let i = 0; i < seeds.length; i++) seeds[i] = rnd();
        rainBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, rainBuf); gl.bufferData(gl.ARRAY_BUFFER, seeds, gl.STATIC_DRAW);
        rainVao = gl.createVertexArray(); gl.bindVertexArray(rainVao); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0); gl.vertexAttribDivisor(0, 1);
        boltBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, boltBuf); gl.bufferData(gl.ARRAY_BUFFER, 8 * 4 * 600, gl.DYNAMIC_DRAW);
        boltVao = gl.createVertexArray(); gl.bindVertexArray(boltVao);
        [[0, 3, 0], [1, 3, 12], [2, 2, 24]].forEach(([loc, n, off]) => { gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, n, gl.FLOAT, false, 32, off); gl.vertexAttribDivisor(loc, 1); });
        gl.bindVertexArray(null);
        resizeGL();
      }
    } catch (e) { logGL('init: ' + e.message); glReady = false; }
  }
  window.__bsGL.ready = glReady;
  if (!glReady) { scene.classList.add('noGL'); $('.flat').innerHTML = flatTower(); }

  /* --- صاعقة متفرعة ثلاثية الأبعاد في الغيوم، أمام الكاميرا --- */
  function genBolt() {
    const segs = [], th = rand(.22, .5), fx = cam.fwd[0], fz = cam.fwd[2], fl = Math.hypot(fx, fz) || 1, D = rand(170, 250);
    const dx = (fx / fl) * Math.cos(th) - (cam.right[0] / (Math.hypot(cam.right[0], cam.right[2]) || 1)) * Math.sin(th), dz = (fz / fl) * Math.cos(th) - (cam.right[2] / (Math.hypot(cam.right[0], cam.right[2]) || 1)) * Math.sin(th);
    const cx = cam.pos[0] + dx * D, cz = cam.pos[2] + dz * D;
    const top = [cx + rand(-15, 15), rand(100, 118), cz + rand(-15, 15)], end = [cx + rand(-30, 30), 0, cz + rand(-30, 30)];
    const sub = (a, b, off, depth, w, al) => {
      if (!depth) { segs.push([...a, ...b, w, al]); return; }
      const m = [(a[0] + b[0]) / 2 + rand(-off, off), (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + rand(-off, off)];
      sub(a, m, off * .55, depth - 1, w, al); sub(m, b, off * .55, depth - 1, w, al);
      if (depth === 4 && Math.random() < .6) sub(m, [m[0] + rand(-30, 30), m[1] - rand(18, 38), m[2] + rand(-30, 30)], off * .6, 3, w * .55, al * .75);
    };
    sub(top, end, 15, 5, 2.4, 1);
    const n = segs.length, out = new Float32Array(n * 2 * 8);
    segs.forEach((s, i) => { out.set(s, i * 8); out.set([s[0], s[1], s[2], s[3], s[4], s[5], s[6] * 4.6, s[7] * .24], (n + i) * 8); });
    flashPos = [top[0], 95, top[2]];
    return {data: out, n: n * 2};
  }
  const flashEnvAt = tm => tm < 0 ? 0 : tm < .08 ? tm / .08 : tm < .28 ? 1 - .65 * (tm - .08) / .2 : tm < .42 ? .35 + .27 * (tm - .28) / .14 : tm < .95 ? .62 * (1 - (tm - .42) / .53) : 0;
  let flashT0 = -9, lastFlash = -9, flashAmp = 1;
  function startFlash(forced) {
    if (RM || !glReady) return; const now = performance.now() / 1000;
    if (!forced && now - lastFlash < 5) return; lastFlash = now; flashT0 = now; flashAmp = P.storm < .7 ? .6 : 1; bolt = genBolt();
    gl.bindBuffer(gl.ARRAY_BUFFER, boltBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, bolt.data.subarray(0, Math.min(bolt.data.length, 600 * 8)));
    bolt.n = Math.min(bolt.n, 600);
    thunder(rand(.4, 2.8), flashAmp);
  }
  let flashTimer; const schedule = first => { clearTimeout(flashTimer); flashTimer = setTimeout(() => { if (running) startFlash(); schedule(); }, first ? 2200 : (P.storm < .7 ? rand(13000, 22000) : rand(6500, 12000))); };

  /* --- مسار الكاميرا: لولب صاعد حول المنارة --- */
  const P = {phi: 0, R: 27, y: 5, ty: 17, storm: 1, lamp: 0, bad: 0};
  let Tg = {...P}, kPose = 1.3, ins = {on: false, p: 0};
  const sstep = (a, b, x) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  const mix = (a, b, t) => a + (b - a) * t;
  const KEYS = [[0, 12], [.18, 22], [.32, 31], [.9, 44], [1, 49.5]]; // ارتفاع الكاميرا عند حدود المراحل
  function installPose(p) {
    let y = KEYS[0][1];
    for (let i = 0; i < KEYS.length - 1; i++) { const [p0, y0] = KEYS[i], [p1, y1] = KEYS[i + 1]; if (p >= p0 && p <= p1) { y = mix(y0, y1, sstep(p0, p1, p)); break; } }
    return {phi: .9 + p * 5.4, R: mix(52, 17, sstep(0, 1, p)), y, ty: y + mix(6, 1.5, p)};
  }
  const POSES = { // لكل حالة: زاوية، نصف قطر، ارتفاع، نقطة النظر. lamp الخافت = الفانوس ينتظر
    home: {phi: 0, R: 64, y: 4, ty: 28.5, storm: 1, lamp: .14, bad: 0, k: 1.2},
    check: {phi: .7, R: 56, y: 9, ty: 29, storm: 1, lamp: .14, bad: 0, k: 1.5},
    bad: {phi: .7, R: 56, y: 9, ty: 29, storm: 1.15, lamp: 0, bad: 1, k: 1.5},
    done: {phi: 6.9, R: 25, y: 51.5, ty: 51, storm: .4, lamp: 1, bad: 0, k: .9},
    installed: {phi: 6.9, R: 25, y: 51.5, ty: 51, storm: .4, lamp: 1, bad: 0, k: .9},
    confirm: {phi: 6.2, R: 44, y: 24, ty: 30, storm: .6, lamp: .5, bad: 0, k: 1}
  };
  let beamA = .6, simT = 0, ema = .016, lastAdj = 0, frames = 0, running = true, lastT = performance.now();
  const BASE_T = Q.has('t') ? +Q.get('t') : 14;
  function updateCamera(dt) {
    const snap = SNAP || RM, f = k => snap ? 1 : 1 - Math.exp(-dt * k);
    if (ins.on) Object.assign(Tg, installPose(ins.p));
    const kk = ins.on ? 4 : kPose;
    for (const key of ['phi', 'R', 'y', 'ty']) P[key] += (Tg[key] - P[key]) * f(kk);
    P.storm += (Tg.storm - P.storm) * f(.8); P.lamp += (Tg.lamp - P.lamp) * f(.8); P.bad += (Tg.bad - P.bad) * f(1.6);
    const asp = cw / ch, mob = stageEl.clientWidth <= 820, shake = RM || snap ? 0 : P.storm;
    const sx = (Math.sin(simT * .7) * .06 + Math.sin(simT * 1.9 + 1) * .03) * shake, sy = (Math.sin(simT * .9 + 2) * .05 + Math.sin(simT * 2.3) * .02) * shake;
    // انجراف بطيء للكاميرا حين تكون ساكنة: المشهد حيّ دون أن يشتت
    const idle = snap || RM || ins.on ? 0 : 1, dphi = idle * (Math.sin(simT * .045) * .16 + Math.sin(simT * .11 + 1.3) * .04), dy = idle * Math.sin(simT * .07 + .5) * .7;
    const R = P.R * (mob ? 1.22 : 1), phi = P.phi + dphi;
    const pos = [R * Math.cos(phi) + sx, P.y + sy + dy, R * Math.sin(phi) + sx * .5];
    // كاميرا مستوية تنظر إلى محور البرج، والإطار يُزاح بالعدسة (لا بدوران الكاميرا) فلا يميل البرج
    const th = Math.tan(27 * Math.PI / 180), fw = norm([-pos[0], 0, -pos[2]]), rt = norm(cross(fw, [0, 1, 0])), up = [0, 1, 0];
    const dist = Math.hypot(pos[0], pos[2]);
    // البرج في ثلث الشاشة الأيسر (اللوح الزجاجي على اليمين)، أو في النصف العلوي على الجوال
    const nx = mob ? 0 : .34, ny = mob ? .6 : 0;
    cam.shift = [nx, clamp((P.ty - pos[1]) / (dist * th), -1.6, 1.6) - ny];
    cam.pos = pos; cam.fwd = fw; cam.right = rt; cam.up = up; cam.tanF = th;
    window.__bsGL.cam = {pos: pos.map(v => +v.toFixed(1)), shift: cam.shift.map(v => +v.toFixed(2)), P: {R: +P.R.toFixed(1), y: +P.y.toFixed(1), ty: +P.ty.toFixed(1), lamp: +P.lamp.toFixed(2)}};
  }
  function norm(v) { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; }
  function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }

  function drawFull(prog, tex0, tex1, uniforms) {
    gl.useProgram(prog.p); gl.bindVertexArray(emptyVao);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex0); if (tex1) { gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tex1); }
    uniforms && uniforms(prog.u); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function setCam(u) {
    gl.uniform3fv(u.uCam, cam.pos); gl.uniform3fv(u.uFwd, cam.fwd); gl.uniform3fv(u.uRight, cam.right); gl.uniform3fv(u.uUp, cam.up); gl.uniform1f(u.uTanF, cam.tanF); gl.uniform2fv(u.uShift, cam.shift);
  }
  function drawGL(now) {
    const dt = Math.min(.05, (now - lastT) / 1000); lastT = now;
    if (!RM) simT += dt; const T = BASE_T + simT;
    if (dirtyView) { resizeGL(); dirtyView = false; }
    updateCamera(dt);
    if (!RM && !SNAP) beamA += dt * (Math.PI * 2 / 10.5);
    const ft = performance.now() / 1000 - flashT0; flashEnv = SNAP && Q.has('flash') ? .8 : flashEnvAt(ft) * flashAmp * (RM ? 0 : 1);
    if (SNAP && Q.has('flash') && snapFrames >= 1 && !bolt) { bolt = genBolt(); gl.bindBuffer(gl.ARRAY_BUFFER, boltBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, bolt.data.subarray(0, Math.min(bolt.data.length, 4800))); bolt.n = Math.min(bolt.n, 600); }
    boltAmp = SNAP && Q.has('flash') ? 1 : (ft >= 0 && ft < .55 ? (ft < .1 ? ft / .1 : Math.max(0, 1 - (ft - .1) / .45)) * (.8 + .2 * Math.sin(ft * 90)) : 0);
    const qlow = Math.min(QUAL[qmode].q, scale < .5 ? .55 : 1), beamAng = (RM || SNAP) ? P.phi + 1.75 : beamA;
    // 1) المشهد
    gl.bindFramebuffer(gl.FRAMEBUFFER, tScene.f); gl.viewport(0, 0, tScene.w, tScene.h); gl.disable(gl.BLEND);
    gl.useProgram(GLS.scene.p); const u = GLS.scene.u; setCam(u);
    gl.uniform2f(u.uRes, tScene.w, tScene.h); gl.uniform1f(u.uTime, T); gl.uniform1f(u.uQ, qlow); gl.uniform1f(u.uLamp, Math.max(0, P.lamp)); gl.uniform1f(u.uFlash, flashEnv);
    gl.uniform1f(u.uStorm, P.storm); gl.uniform1f(u.uBad, Math.max(0, Math.min(1, P.bad))); gl.uniform1f(u.uBeamA, beamAng); gl.uniform3fv(u.uFlashPos, flashPos);
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_3D, noiseTex); gl.uniform1i(u.uNoise, 2);
    gl.bindVertexArray(emptyVao); gl.drawArrays(gl.TRIANGLES, 0, 3);
    // 2) توهج (bloom) بنصف ربع الدقة
    gl.bindFramebuffer(gl.FRAMEBUFFER, tB1.f); gl.viewport(0, 0, tB1.w, tB1.h);
    drawFull(GLS.blur, tScene.t, null, uu => { gl.uniform1i(uu.uTex, 0); gl.uniform2f(uu.uDir, 1 / tB1.w, 0); gl.uniform1f(uu.uThr, .62); });
    gl.bindFramebuffer(gl.FRAMEBUFFER, tB2.f);
    drawFull(GLS.blur, tB1.t, null, uu => { gl.uniform1i(uu.uTex, 0); gl.uniform2f(uu.uDir, 0, 1 / tB1.h); gl.uniform1f(uu.uThr, 0); });
    // 3) تركيب نهائي على الشاشة
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, cw, ch);
    drawFull(GLS.comp, tScene.t, tB2.t, uu => { gl.uniform1i(uu.uScene, 0); gl.uniform1i(uu.uBloom, 1); gl.uniform2f(uu.uRes, cw, ch); });
    // 4) مطر ورذاذ وصاعقة فوق المشهد، مع اختبار عمق من ألفا المشهد
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    const streakU = (prog, mode) => {
      const uu = prog.u; setCam(uu); gl.uniform2f(uu.uRes, cw, ch); gl.uniform1f(uu.uTime, T); gl.uniform1f(uu.uStorm, P.storm); gl.uniform1f(uu.uFlash, flashEnv);
      gl.uniform1f(uu.uLamp, Math.max(0, P.lamp)); gl.uniform1f(uu.uBeamA, beamAng); gl.uniform1f(uu.uPx, dprC * Math.max(.9, stageEl.clientHeight / 680));
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tScene.t); gl.uniform1i(uu.uScene, 0);
    };
    gl.useProgram(GLS.rain.p); streakU(GLS.rain); gl.bindVertexArray(rainVao); gl.uniform1f(GLS.rain.u.uBolt, 0);
    const nRain = Math.round(2600 * Math.min(1.2, P.storm) * (scale < .5 ? .6 : 1)); gl.uniform1f(GLS.rain.u.uMode, 0); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, nRain);
    gl.uniform1f(GLS.rain.u.uMode, 1); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, 260);
    if (bolt && boltAmp > .01) {
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE); gl.useProgram(GLS.bolt.p); streakU(GLS.bolt); gl.uniform1f(GLS.bolt.u.uBolt, 1); gl.uniform1f(GLS.bolt.u.uAmp, boltAmp);
      gl.bindVertexArray(boltVao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, bolt.n);
    }
    gl.bindVertexArray(null);
  }
  let snapFrames = 0, loopPend = false;
  const schedLoop = () => { if (!loopPend) { loopPend = true; requestAnimationFrame(t => { loopPend = false; loop(t); }); } };
  function loop(now) {
    if (!running) return;
    if (glReady) {
      const t0 = performance.now(); drawGL(now);
      if (SNAP) { if (++snapFrames >= 2) { running = false; window.__bsGL.done = true; return; } }
      else if (!fixedScale) { // ضبط تلقائي لدقة العرض بحسب زمن الإطار
        const d = Math.min(.1, (now - (loop.prev || now)) / 1000); loop.prev = now; ema = ema * .9 + d * .1;
        // يخفض الدقة فقط إذا بقي المعدل دون ~30fps لثانية ونصف، ويرفعها بعد 6 ثوانٍ من الراحة
        if (ema > .034) { slowSince = slowSince || now; calmSince = 0; } else if (ema < .024) { calmSince = calmSince || now; slowSince = 0; } else { slowSince = calmSince = 0; }
        if (slowSince && now - slowSince > 1500 && now - lastAdj > 1200 && scale > MINS) { scale = Math.max(MINS, scale - .07); lastAdj = now; slowSince = now; dirtyView = true; }
        else if (calmSince && now - calmSince > 6000 && now - lastAdj > 6000 && scale < MAXS) { scale = Math.min(MAXS, scale + .05); lastAdj = now; dirtyView = true; }
        window.__bsGL.scale = +scale.toFixed(2); window.__bsGL.ema = +(ema * 1000).toFixed(1);
      }
    }
    if (RM && !SNAP) { if (!kick.pending) return; kick.pending--; }
    schedLoop();
  }
  // بحركة مخفّضة: نرسم لقطة ثابتة عند كل تغيير حالة أو حجم
  function kick() { if (!glReady) return; kick.pending = 3; if (RM && running) schedLoop(); }
  kick.pending = 3;
  function applyQuality(m) {
    qmode = m; const c = QUAL[m]; MINS = c.min; MAXS = m === 'low' ? c.min : 1; scale = c.start; slowSince = calmSince = 0; ema = .016; dirtyView = true; kick();
    $('#qualLabel').textContent = c.ar; $('#qual').setAttribute('aria-label', 'جودة الرسم: ' + c.ar + '. اضغط للتبديل');
    try { localStorage.setItem('bs-quality', m); } catch (e) {}
  }
  applyQuality(qmode); if (fixedScale) scale = fixedScale; else if (SNAP) scale = .6;
  if (glReady) { const qb = $('#qual'); qb.hidden = false; qb.onclick = e => { e.stopPropagation(); applyQuality({high: 'auto', auto: 'low', low: 'high'}[qmode]); }; }
  addEventListener('resize', () => { dirtyView = true; kick(); });
  // الحلقة والجسيمات والصوت تتوقف كلياً عند إخفاء التبويب أو فقدان تركيز النافذة
  const syncActive = () => {
    const off = document.hidden || blurred;
    if (off) running = false; else if (!running && !SNAP) { running = true; lastT = performance.now(); loop.prev = 0; slowSince = calmSince = 0; schedLoop(); }
    audioVisibility();
  };
  document.addEventListener('visibilitychange', syncActive);
  addEventListener('blur', () => { blurred = true; syncActive(); }); addEventListener('focus', () => { blurred = false; syncActive(); });
  if (glReady) { dirtyView = true; if (SNAP) { for (let i = 0; i < 3; i++) {} } schedLoop(); }
  if (glReady && !SNAP && !RM) schedule(true);
  if (SNAP) { /* في اللقطات نثبّت الكاميرا فوراً */ }

  /* احتياطي مسطّح عند غياب WebGL2 (برج SVG ثابت) */
  function flatTower() {
    const TX = 200, hw = y => 40 + (y - 680) / 1470 * 46; let s = `<svg viewBox="0 400 400 1900" width="400" height="1900"><defs><linearGradient id="fb" x1="0" x2="1"><stop offset="0" stop-color="#3a5068"/><stop offset=".2" stop-color="#26394b"/><stop offset="1" stop-color="#080d14"/></linearGradient></defs>`;
    s += `<polygon fill="url(#fb)" points="${TX - hw(680)},680 ${TX - hw(2150)},2150 ${TX + hw(2150)},2150 ${TX + hw(680)},680"/>`;
    for (const y of [1010, 1190, 1390, 1590, 1840]) s += `<rect x="${TX - 8}" y="${y}" width="16" height="36" rx="8" fill="#ffcf86"/>`;
    s += `<rect x="${TX - 42}" y="566" width="84" height="72" fill="#ffd58f" opacity=".9"/><path d="M${TX - 52} 566 Q${TX} 486 ${TX + 52} 566Z" fill="#17232f"/><rect x="${TX - 70}" y="640" width="140" height="12" fill="#1c2b3a"/></svg>`;
    return s;
  }
  const setLampFlat = v => { if (!glReady) scene.style.setProperty('--lamp-on', v); };

  /* ================= 5. الصوت: Web Audio فقط، بلا ملفات ================= */
  let A = null, muted = false; try { muted = localStorage.getItem('bs-sound') === 'off'; } catch (e) {}
  const VOL = .5, snd = $('#snd');
  function noiseBuf(ctx, sec, brown) {
    const b = ctx.createBuffer(1, ctx.sampleRate * sec, ctx.sampleRate), d = b.getChannelData(0); let l = 0;
    for (let i = 0; i < d.length; i++) { const w = Math.random() * 2 - 1; if (brown) { l = (l + .02 * w) / 1.02; d[i] = l * 3.5; } else d[i] = w; }
    return b;
  }
  function startAudio() {
    if (A) { if (A.ctx.state === 'suspended') A.ctx.resume(); return; }
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
    const ctx = new AC(), g = (v = 0) => { const n = ctx.createGain(); n.gain.value = v; return n; };
    const master = g(0), analyser = ctx.createAnalyser(); analyser.fftSize = 1024;
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -16; comp.ratio.value = 4; master.connect(comp); comp.connect(ctx.destination); master.connect(analyser);
    const white = noiseBuf(ctx, 4, false), brown = noiseBuf(ctx, 8, true);
    const loop = buf => { const s = ctx.createBufferSource(); s.buffer = buf; s.loop = true; s.start(); return s; };
    const bq = (type, f, q = 1) => { const b = ctx.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; return b; };
    // مطر: ضوضاء بيضاء مرشَّحة + طبقة نقر أخف
    const rainG = g(0); loop(white).connect(bq('highpass', 320)).connect(bq('lowpass', 2300, .5)).connect(bq('lowpass', 2300, .5)).connect(rainG).connect(master);
    const patG = g(0); loop(white).connect(bq('bandpass', 1400, .4)).connect(bq('lowpass', 2000)).connect(patG).connect(master);
    const patLfo = ctx.createOscillator(); patLfo.frequency.value = .31; const patAmt = g(.004); patLfo.connect(patAmt).connect(patG.gain); patLfo.start();
    // ريح: ضوضاء بنّية مع band-pass يتحرك بـLFO + هبّات في الكسب
    const windG = g(0), windBP = bq('bandpass', 420, 1.3); loop(brown).connect(windBP).connect(windG).connect(master);
    const lf = ctx.createOscillator(); lf.frequency.value = .07; const lfA = g(230); lf.connect(lfA).connect(windBP.frequency); lf.start();
    const lg = ctx.createOscillator(); lg.frequency.value = .12; const lgA = g(.09); lg.connect(lgA).connect(windG.gain); lg.start();
    const bedG = g(0); loop(brown).connect(bq('lowpass', 150)).connect(bedG).connect(master);
    A = {ctx, master, analyser, rainG, patG, windG, bedG, brown, white, bq, g};
    A.master.gain.setTargetAtTime(muted ? 0 : VOL, ctx.currentTime, .4);
    audioLevels(true); label(); window.__bsAudio = A;
  }
  function audioLevels(now) {
    if (!A) return; const t = A.ctx.currentTime, tc = now ? .05 : 1.2, alt = clamp((Tg.y - 4) / 48, 0, 1), st = Tg.storm, att = 1 - .35 * alt;
    A.rainG.gain.setTargetAtTime(.055 * st * att, t, tc); A.patG.gain.setTargetAtTime(.010 * st * att, t, tc);
    A.windG.gain.setTargetAtTime(.34 * (.55 + .45 * st) * att, t, tc); A.bedG.gain.setTargetAtTime(.50 * st * att, t, tc);
  }
  function thunder(delay, power) {
    if (!A || A.ctx.state !== 'running') return; const {ctx} = A, t = ctx.currentTime + delay, dur = 5;
    const s = ctx.createBufferSource(); s.buffer = A.brown; const lp = A.bq('lowpass', 900, .7), gn = A.g(0);
    lp.frequency.setValueAtTime(900, t); lp.frequency.exponentialRampToValueAtTime(70, t + dur * .8);
    gn.gain.setValueAtTime(0, t); gn.gain.linearRampToValueAtTime(power * 1.35, t + .08);
    for (let i = 0; i < 5; i++) gn.gain.setTargetAtTime(power * 1.3 * rand(.3, .85) * Math.exp(-i * .5), t + .3 + i * .55, .25); // قرقعة متقطعة
    gn.gain.setTargetAtTime(0, t + 2.4, 1.1); s.connect(lp).connect(gn).connect(A.master); s.start(t, rand(0, 5)); s.stop(t + dur + 1.5);
    if (delay < 1) { const c = ctx.createBufferSource(); c.buffer = A.white; const hp = A.bq('highpass', 1400), cg = A.g(0); cg.gain.setValueAtTime(0, t); cg.gain.linearRampToValueAtTime(power * .4, t + .01); cg.gain.exponentialRampToValueAtTime(.001, t + .35); c.connect(hp).connect(cg).connect(A.master); c.start(t, rand(0, 2)); c.stop(t + .5); }
  }
  function label() {
    const on = A && !muted; snd.dataset.muted = muted ? '1' : '0';
    $('#sndLabel').textContent = muted ? 'تشغيل الصوت' : A ? 'كتم الصوت' : 'تشغيل الصوت';
    snd.setAttribute('aria-label', $('#sndLabel').textContent + ' (مفتاح M)');
  }
  function toggleSound() {
    if (!A) { muted = false; startAudio(); } else { muted = !muted; if (!muted && A.ctx.state === 'suspended') A.ctx.resume(); A.master.gain.setTargetAtTime(muted ? 0 : VOL, A.ctx.currentTime, .25); }
    try { localStorage.setItem('bs-sound', muted ? 'off' : 'on'); } catch (e) {} label();
  }
  function audioVisibility() { if (!A) return; if (document.hidden || blurred) A.ctx.suspend(); else if (!muted) A.ctx.resume(); }
  snd.onclick = e => { e.stopPropagation(); toggleSound(); };
  addEventListener('keydown', e => { if ((e.key === 'm' || e.key === 'M' || e.key === 'ם') && !e.ctrlKey && !e.metaKey && !e.altKey) toggleSound(); });
  // سياسة autoplay: أول تفاعل من المستخدم يبدأ الصوت (ما لم يكن قد كتمه سابقاً)
  const firstGesture = e => { if (e.target.closest && e.target.closest('#snd')) return; if (!muted) startAudio(); };
  addEventListener('pointerdown', firstGesture, {once: true}); addEventListener('keydown', e => { if (e.key !== 'm' && e.key !== 'M') firstGesture(e); }, {once: true});
  label();


  /* ================= 6. الواجهة تتحدث مع Rust عبر Tauri (shim ?mock للاختبار في المتصفح فقط) ================= */
  const STEPS = ['اكتشاف اللعبة', 'فحص النسخة', 'نسخة احتياطية', 'النصوص والخط', 'الأفلام', 'التحقق'];
  const tauriInvoke = window.__TAURI__ && window.__TAURI__.core.invoke;
  const ready = (async () => {
    if (!tauriInvoke && /[?&]mock/.test(location.search)) return (await import('../dev/mock.js')).invoke;
    return tauriInvoke || (async () => { throw {msg: 'يعمل هذا البرنامج داخل نافذته الخاصة فقط'}; });
  })();
  const call = async (cmd, args) => (await ready)(cmd, args);
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  // الرسالة العربية تأتي من المحرك كما هي؛ لا نعرض نصاً تقنياً خاماً للمستخدم
  const errText = e => e && typeof e.msg === 'string' && e.msg || 'حدث خطأ غير متوقع. أعد المحاولة.';

  let S = null, U = null, cur = 'home', gen = 0, timers = [], pollT = 0, lastFocus = null, toastT, job = null;
  const clearTimers = () => { timers.forEach(clearTimeout); timers = []; clearTimeout(pollT); };
  const later = (fn, ms) => timers.push(setTimeout(fn, ms));
  const found = () => !!S && ['ready', 'partial', 'upgrade', 'incompatible', 'installed'].includes(S.status);
  const cands = () => ((S && S.candidates) || []).map(c => typeof c === 'string' ? {path: c, label: c} : c);

  function setScene(name, bad) { // يحدد وضع الكاميرا والعاصفة والمصباح لكل حالة
    const c = POSES[name]; let phi = c.phi; phi += 2 * Math.PI * Math.round((P.phi - phi) / (2 * Math.PI));
    Tg = {phi, R: c.R, y: c.y, ty: c.ty, storm: c.storm, lamp: c.lamp, bad: c.bad}; kPose = c.k; ins.on = false;
    scene.classList.toggle('bad', !!bad); setLampFlat(c.lamp); audioLevels(); if (SNAP || RM) Object.assign(P, Tg); kick();
  }
  function setSteps(cur, mode, text) { // cur: 1..6
    $$('#steps li').forEach((li, i) => li.dataset.s = mode === 'all' ? 'done' : i + 1 < cur ? 'done' : i + 1 === cur ? (mode === 'bad' ? 'bad' : 'cur') : 'todo');
    $('#stepname').textContent = text || (mode === 'all' ? 'كل الخطوات مكتملة' : `الخطوة ${cur} من 6: ${STEPS[cur - 1]}`);
  }
  function toast(msg) { const t = $('#toast'); t.textContent = msg; t.classList.add('show'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('show'), 3600); }
  const activate = name => $$('.screen').forEach(el => el.classList.toggle('on', el.dataset.screen === name));
  const renderPath = () => {
    const c = S && S.game_dir && cands().find(x => x.path === S.game_dir);
    $('#gamePath').textContent = S && S.game_dir ? S.game_dir.replace(/\\/g, '\\​') : '—';
    $('#badge').hidden = !(S && S.game_dir); $('#badgeText').textContent = S && S.manual ? 'حُدّد يدوياً' : 'اكتُشفت: ' + (c ? c.label.split(' — ')[0] : 'تلقائياً');
    $('#appVer').hidden = !(S && S.app_version); $('#appVer').textContent = 'الإصدار ' + (S && S.app_version || '');
  };

  /* التنقل بين الشاشات: كل انتقال يلغي الاستمرارات غير المتزامنة القديمة عبر gen */
  const screenOf = {home: 'home', check: 'check', installing: 'installing', done: 'done', updated: 'updated', installed: 'installed', confirm: 'installed'};
  function show(name, focus = true) {
    gen++; clearTimers(); ins.on = false; closeOverlays(); cur = name;
    $('#pane').dataset.cur = screenOf[name]; activate(screenOf[name]); renderPath();
    $$('[data-act="launch"]').forEach(b => b.hidden = !(S && S.can_launch));
    if (name === 'home') { setScene('home'); setSteps(1); homeView(); }
    if (name === 'check') runCheck();
    if (name === 'installing') startJob();
    if (name === 'done') { setScene('done'); setSteps(6, 'all'); }
    if (name === 'updated') { setScene('done'); setSteps(6, 'all', 'تحديث التعريب مكتمل'); updatedView(); }
    if (name === 'installed') { setScene('installed'); setSteps(6, 'all'); installedView(); }
    if (name === 'confirm') { setScene('confirm'); setSteps(6, 'all'); installedView(); openRemove(); return; }
    if (focus) { const h = $(`[data-screen="${screenOf[name]}"] h1,[data-screen="${screenOf[name]}"] h2`); h && h.focus({preventScroll: true}); }
  }
  const startJobOf = j => { job = j; show('installing'); };

  function homeView() {
    const ok = found(), np = S && S.status === 'no_patch', nf = !!S && !ok && !np, pe = S && S.patch_error;
    $('[data-screen="home"]').dataset.state = nf || np ? 'nf' : '';
    $('#t-home').textContent = !S ? 'نبحث عن اللعبة' : ok ? 'وجدنا اللعبة على جهازك' : np ? 'ملفات التعريب غير موجودة' : 'لم نجد اللعبة';
    $('#homeLead').innerHTML = ok || !S ? 'راجع المجلد ثم ثبّت التعريب. يُنسخ الأصل أولاً إلى <span class="ltr">_arabic_patch_backup</span>.'
      : np ? esc(pe && pe.msg || (typeof pe === 'string' && pe) || 'لم نجد ملفات التعريب بجانب البرنامج. إن ظهر تحديث فاضغط «حدّث الآن»، أو نزّل البرنامج من جديد.')
      : 'بحثنا في Steam وEpic وعلى الأقراص ولم نجد BioShock Remastered. اختر المجلد بنفسك: يقبل مجلد اللعبة، أو أي مجلد يحويها، أو ملف <span class="ltr">BioshockHD.exe</span>.';
    $('#btnInstallHome').hidden = !ok; $('#btnChangeHome').classList.toggle('primary', !ok);
    $('#btnRecheckHome').hidden = ok || !S;
  }
  function installedView() {
    if (!S) return;
    $('#iVer').textContent = S.version; $('#iBuild').textContent = S.build || '—';
    $('#iFiles').textContent = `${S.total} ملفاً: النصوص والخط و${S.total - 2} فيلماً`;
  }

  /* فحص النسخة: detect حقيقي، والصفوف تتحرك بحد أدنى 1.5 ثانية كي لا يومض */
  async function runCheck() {
    const my = gen, rows = $$('#checks li'), set = (i, st) => rows[i].dataset.s = st;
    $('#checks').hidden = false; $('#vFound').textContent = '...';
    rows.forEach((_, i) => set(i, 'pend')); $('#checkResult').innerHTML = ''; $('#checkBtns').innerHTML = '';
    $('#t-check').textContent = 'جارٍ فحص النسخة'; $('#checkLead').textContent = 'نتأكد أن نسخة اللعبة هي التي بُني عليها التعريب.';
    setScene('check'); setSteps(2);
    set(0, 'run'); later(() => { set(0, 'ok'); set(1, 'run'); }, 500); later(() => { set(1, 'ok'); set(2, 'run'); }, 1000);
    const wait = new Promise(r => later(r, 1500));
    let st, err;
    try { st = await call('detect'); } catch (e) { err = e; }
    await wait; if (my !== gen) return;
    if (err) return showError('تعذّر الفحص', err, 2, {noJob: true});
    S = st; renderPath(); $('#vFound').textContent = S.build || '—';
    if (!found()) return show('home');
    if (S.status === 'installed') return show('installed');
    const bad = S.status === 'incompatible';
    set(0, 'ok'); set(1, 'ok'); set(2, bad ? 'fail' : 'ok'); $('#checkLead').textContent = '';
    if (bad) {
      setScene('bad', true); setSteps(2, 'bad', 'الخطوة 2 من 6: فحص النسخة، توقف الصعود');
      renderIncompat();
    } else {
      $('#t-check').textContent = 'النسخة مدعومة';
      $('#checkResult').innerHTML = `<div class="note"><p class="t">النسخة <span class="ltr">${esc(S.build || S.supported_build)}</span> تطابق التعريب.</p>
        <p class="small">${S.status === 'partial' ? 'وجدنا تثبيتاً سابقاً لم يكتمل، وسنكمله. ' : S.status === 'upgrade' ? 'وجدنا إصداراً سابقاً من التعريب، وسنحدّثه دون إزالة. أصل اللعبة محفوظ من التثبيت السابق. ' : ''}تُنسخ الملفات الأصلية أولاً إلى <span class="ltr">_arabic_patch_backup</span>، ثم يُكتب التعريب فوقها.</p></div>`;
      $('#checkBtns').innerHTML = `<button class="btn primary" data-act="install">ثبّت التعريب</button><button class="btn" data-act="change">غيّر المجلد</button>`;
    }
    $('#t-check').focus({preventScroll: true});
  }

  /* نسخة غير مطابقة: السبب بالعربية وحل بزر واحد، لا رفض صامت */
  function renderIncompat() {
    const mm = S.mismatches || [], li = m => `<li><span class="f">${esc(m.file)}</span>${m.explain ? `<span class="e">${esc(m.explain)}</span>` : ''}</li>`;
    const rest = mm.slice(5);
    $('#checks').hidden = true; $('#t-check').textContent = 'ملفات اللعبة تختلف عن المتوقع';
    $('#checkResult').innerHTML = `<div class="note bad"><p class="t">لم نثبّت شيئاً حتى لا نكسر اللعبة. الأسهل أن يعيد Steam الملفات الأصلية ثم تعيد الفحص.</p></div>
      ${mm.length ? `<ul class="mm">${mm.slice(0, 5).map(li).join('')}${rest.map(m => li(m).replace('<li>', '<li data-x hidden>')).join('')}${rest.length ? `<li><button class="lnk" data-act="more">+${rest.length} أخرى</button></li>` : ''}</ul>` : ''}
      ${S.can_force ? '<p class="small">«ثبّت رغم ذلك» يحفظ الموجود نسخة احتياطية أولاً، وإزالة التعريب تعيده.</p>' : ''}`;
    $('#checkBtns').innerHTML = `<button class="btn primary" data-act="steam">أصلح عبر Steam</button>${S.can_force ? '<button class="btn danger" data-act="force">ثبّت رغم ذلك</button>' : ''}<button class="btn" data-act="change">غيّر المجلد</button>`;
  }
  async function doSteam() {
    try { await call('validate_steam'); } catch (e) { return toast(errText(e)); }
    $('#checks').hidden = true; $('#checkLead').textContent = ''; $('#t-check').textContent = 'بانتظار Steam';
    $('#checkResult').innerHTML = '<div class="note"><p class="t">فتحنا Steam للتحقق من ملفات اللعبة.</p><p class="small">انتظر حتى ينتهي من إعادة الملفات الأصلية، ثم اضغط «أعد الفحص».</p></div>';
    $('#checkBtns').innerHTML = '<button class="btn primary" data-act="recheck">أعد الفحص</button><button class="btn" data-act="change">غيّر المجلد</button>';
    $('#t-check').focus({preventScroll: true});
  }

  /* خطأ حقيقي من المحرك: تتوقف الكاميرا وتُعرض الرسالة كما هي مع زر الحل المقابل لـfix */
  const FIX = { // fix: [نص الإرشاد، الإجراء، نص الزر]
    validate_steam: ['Steam يتحقق من ملفات اللعبة ويعيد الأصلية منها، ثم تعيد الفحص.', 'steam', 'أصلح عبر Steam'],
    force: ['يُحفظ الموجود نسخة احتياطية أولاً، وإزالة التعريب تعيده.', 'force', 'ثبّت رغم ذلك'],
    close_game: ['أغلق اللعبة ثم أعد المحاولة.', 'retry', 'أعد المحاولة'],
    run_admin: ['شغّل البرنامج كمسؤول (زر الفأرة الأيمن → Run as administrator).', 'retry', 'أعد المحاولة'],
    free_space: ['أفرغ مساحة ثم أعد المحاولة.', 'retry', 'أعد المحاولة'],
    retry: ['', 'retry', 'أعد المحاولة'],
  };
  function showError(title, e, step, o = {}) {
    gen++; clearTimers(); ins.on = false; closeOverlays(); cur = 'check'; activate('check'); $('#pane').dataset.cur = 'check';
    const fx0 = FIX[e && e.fix], det = e && e.detail || [], fx = fx0 && [fx0[0], fx0[1] === 'retry' && (o.noJob || !job) ? 'recheck' : fx0[1], fx0[2]];
    $('#checks').hidden = true; $('#checkLead').textContent = ''; $('#t-check').textContent = title;
    $('#checkResult').innerHTML = `<div class="note bad"><p class="t">${esc(errText(e))}</p>${fx && fx[0] ? `<p class="small">${esc(fx[0])}</p>` : ''}</div>
      ${det.length ? `<details class="det"><summary>التفاصيل</summary><ul>${det.slice(0, 20).map(d => `<li>${esc(d)}</li>`).join('')}</ul></details>` : ''}`;
    $('#checkBtns').innerHTML = (fx ? `<button class="btn primary" data-act="${fx[1]}">${fx[2]}</button>` : '')
      + `<button class="btn${fx ? '' : ' primary'}" data-act="recheck">أعد الفحص</button>` + (o.noDir ? '' : '<button class="btn" data-act="change">غيّر المجلد</button>');
    setScene('bad', true); setSteps(step, 'bad', o.stepText || `الخطوة ${step} من 6: ${STEPS[step - 1]}، توقف الصعود`);
    $('#t-check').focus({preventScroll: true});
  }

  /* التثبيت والتحديث: الكاميرا تتبع النسبة والمرحلة الفعلية من get_progress */
  async function startJob() {
    const my = gen, upd = job.op === 'update', prev = S && S.status;
    const PH = upd ? {download: 4, verify: 6, done: 6} : {check: 3, backup: 3, texts: 4, films: 5, verify: 6, done: 6};
    const TT = upd ? ['', '', '', 'ننزّل ملفات التحديث', 'ننزّل ملفات التحديث', 'ننزّل ملفات التحديث', 'نتحقق من الملفات']
      : ['', '', '', 'نحفظ ملفاتك الأصلية', 'نثبّت النصوص والخط', 'نثبّت الأفلام المترجمة', 'نتحقق من الملفات'];
    const stepText = upd ? 'تحديث التعريب' : undefined, failT = upd ? 'تعذّر التحديث' : 'لم يكتمل التثبيت', eo = {noDir: upd, stepText: upd ? 'تحديث التعريب، توقف الصعود' : undefined};
    setScene('check'); scene.classList.remove('bad'); Tg.y = 12; setSteps(upd ? 4 : 3, null, stepText);
    $('#fill').style.width = '0%'; $('#pct').innerHTML = '0<small>%</small>'; $('#tube').setAttribute('aria-valuenow', 0);
    $('#tube').setAttribute('aria-label', upd ? 'تقدم التحديث' : 'تقدم التثبيت');
    $('#instLead').textContent = upd ? 'لا تغلق البرنامج حتى ينتهي التحديث.' : 'لا تغلق البرنامج ولا اللعبة حتى ينتهي التثبيت.';
    $('#t-inst').textContent = TT[upd ? 4 : 3]; $('#curFile').textContent = '...'; $('#count').textContent = '';
    try { await call(upd ? 'apply_update' : 'install', upd ? undefined : {force: !!job.force}); } catch (e) { return my === gen && showError(failT, e, upd ? 4 : 3, eo); }
    let lastPh = -1, lastPct = -1;
    const poll = async () => {
      let p; try { p = await call('get_progress'); } catch (e) { return my === gen && showError('انقطع الاتصال بالبرنامج', null, upd ? 4 : 3, {...eo, noJob: true}); }
      if (my !== gen) return;
      if (p.error) return showError(failT, p.error, PH[p.phase] || (upd ? 4 : 3), eo);
      const ph = PH[p.phase] || (upd ? 4 : 3), pct = p.percent;
      ins.on = true; ins.p = pct / 100; Tg.lamp = ph === 6 ? 1 : .14 + .45 * ins.p; Tg.storm = ph === 6 ? .7 : 1 - .25 * ins.p; audioLevels();
      if (SNAP) { Object.assign(P, installPose(ins.p)); P.lamp = Tg.lamp; P.storm = Tg.storm; }
      $('#fill').style.width = `${pct}%`;
      if (ph !== lastPh) { lastPh = ph; setSteps(ph, null, stepText); $('#t-inst').textContent = TT[ph]; }
      $('#curFile').textContent = ph === 6 && !upd ? `${p.total} / ${p.total}` : p.current_file || '...';
      $('#count').textContent = ph === 6 ? (p.total ? `نتحقق من ${p.total} ملفاً` : '') : upd ? (p.total ? `ملف ${p.done} من ${p.total}` : '') : ph === 3 ? `نسخة احتياطية: ملف ${p.done} من ${p.total}` : `ملف ${p.done} من ${p.total}`;
      if (pct !== lastPct) { lastPct = pct; $('#pct').innerHTML = `${pct}<small>%</small>`; $('#tube').setAttribute('aria-valuenow', pct); }
      if (p.phase === 'done') {
        later(async () => {
          try { S = await call('get_state'); } catch (e) {} if (my !== gen) return;
          if (upd) { if (U && U.payload) U.payload.newer = false; renderUpd(); updWas = ['installed', 'upgrade', 'partial'].includes(prev); show('updated'); toast('حُدّث التعريب'); }
          else { show('done'); toast('ثُبّت التعريب'); }
        }, 700);
      } else pollT = setTimeout(poll, 250);
    };
    poll();
  }
  let updWas = false;
  function updatedView() {
    const again = updWas || (S && S.status === 'upgrade'), ok = found();
    $('#updLead').textContent = again ? 'نزّلنا ملفات التعريب الجديدة وتحققنا منها. ملفات اللعبة لم تتغير بعد: اضغط «حدّث اللعبة» لتثبيتها فوق الحالية.'
      : ok ? 'نزّلنا ملفات التعريب الجديدة وتحققنا منها. ثبّتها حين تريد.' : 'نزّلنا ملفات التعريب الجديدة وتحققنا منها.';
    $('#updBtns').innerHTML = (again ? '<button class="btn primary" data-act="install">حدّث اللعبة</button>' : ok ? '<button class="btn primary" data-act="install">ثبّت التعريب</button>' : '')
      + `<button class="btn${again || ok ? '' : ' primary'}" data-act="settle">تم</button>`;
  }

  /* شريط التحديث: صامت إن فشلت الشبكة، ويُظهر الخطأ فقط عند الضغط اليدوي */
  function renderUpd() {
    const p = U && U.payload && U.payload.newer ? U.payload : null, a = !!(U && U.installer && U.installer.newer);
    $('#updPay').hidden = !p; $('#updApp').hidden = !a; $('#upd').hidden = !(p || a);
    if (!p) return;
    const mb = (p.bytes || 0) / 1048576, mbT = mb < .1 ? 'أقل من 1' : mb < 10 ? mb.toFixed(1) : Math.round(mb);
    $('#updTxt').textContent = 'تحديث متاح للتعريب' + (p.files ? `: نزّل ${p.files} ملفاً (${mbT} ميغابايت)` : '');
  }
  const fetchUpdate = async manual => {
    let r; try { r = await call('check_update'); } catch (e) { r = null; }
    if (!r || r.error || r.checked === false) { if (manual) toast('تعذّر الاتصال بالإنترنت. تحقق من اتصالك وحاول لاحقاً.'); return; }
    U = r; renderUpd(); if (manual && !(r.payload && r.payload.newer) && !(r.installer && r.installer.newer)) toast('التعريب والبرنامج على آخر إصدار.');
  };
  $('#btnUpd').onclick = () => startJobOf({op: 'update'});
  $('#btnRel').onclick = () => call('open_release_page').catch(e => toast(errText(e)));
  $('#btnUpdCheck').onclick = async e => { const b = e.currentTarget; b.disabled = true; toast('نتحقق من التحديث...'); await fetchUpdate(true); b.disabled = false; };

  /* تأكيد الإزالة: تنزل الكاميرا، ثم تُستعاد الأصول فعلياً */
  const overlays = () => $$('.overlay');
  function closeOverlays() { overlays().forEach(o => o.classList.remove('on')); }
  function openOverlay(id, focusSel) { lastFocus = document.activeElement; $(id).classList.add('on'); $(focusSel).focus(); }
  function openRemove() { lastFocus = $('[data-act="askRemove"]'); $('#removeErr').textContent = ''; ['#btnRemove', '#btnCancel'].forEach(s => $(s).disabled = false); $('#btnRemove').textContent = 'أزل التعريب'; openOverlay('#overlay', '#btnCancel'); }
  function closeTop() {
    const o = overlays().find(x => x.classList.contains('on')); if (!o || o.dataset.busy) return;
    if (o.id === 'overlay') show('installed'); else { closeOverlays(); lastFocus && lastFocus.focus(); }
  }
  addEventListener('keydown', e => {
    const o = overlays().find(x => x.classList.contains('on')); if (!o) return;
    if (e.key === 'Escape') closeTop();
    if (e.key === 'Tab') {
      const f = [...o.querySelectorAll('button:not(:disabled),input')], i = f.indexOf(document.activeElement);
      e.preventDefault(); f[(i + (e.shiftKey ? -1 + f.length : 1)) % f.length].focus();
    }
  });
  $('#btnCancel').onclick = closeTop;
  $('#btnForceCancel').onclick = closeTop;
  $('#btnForceOk').onclick = () => startJobOf({op: 'install', force: true});
  $('#btnRemove').onclick = async () => {
    const my = gen, ov = $('#overlay'), btns = ['#btnRemove', '#btnCancel'].map($);
    const fail = m => { delete ov.dataset.busy; btns.forEach(b => b.disabled = false); $('#btnRemove').textContent = 'أزل التعريب'; $('#removeErr').textContent = m; };
    ov.dataset.busy = 1; btns.forEach(b => b.disabled = true); $('#btnRemove').textContent = 'جارٍ الإزالة'; $('#removeErr').textContent = '';
    try { await call('uninstall'); } catch (e) { return fail(errText(e)); }
    const poll = async () => {
      let p; try { p = await call('get_progress'); } catch (e) { return fail(errText(e)); }
      if (my !== gen) return;
      if (p.error) return fail(errText(p.error));
      if (p.phase !== 'done') return void (pollT = setTimeout(poll, 250));
      delete ov.dataset.busy; try { S = await call('get_state'); } catch (e) {}
      show('home'); toast('أُزيل التعريب');
    };
    poll();
  };

  /* تغيير المجلد: يُتحقق منه في Rust، والواجهة لا تكتب شيئاً بنفسها */
  function openDir() {
    $('#dirInput').value = S && S.game_dir || ''; $('#dirErr').textContent = '';
    const cs = cands();
    $('#dirCands').innerHTML = cs.length ? '<p class="small" style="margin:0">اللعبة المكتشفة، اختر واحدة:</p>' + cs.map(c => `<button class="btn" data-path="${esc(c.path)}"${S && c.path === S.game_dir ? ' aria-current="true"' : ''}><span class="cl">${esc(c.label)}</span><span class="cp">${esc(c.path)}</span></button>`).join('') : '';
    openOverlay('#overlayDir', '#dirInput');
  }
  async function applyDir() {
    try { S = await call('set_dir', {path: $('#dirInput').value}); } catch (e) { return void ($('#dirErr').textContent = errText(e)); }
    closeOverlays(); toast('حُدّد المجلد');
    show(S.status === 'installed' ? 'installed' : cur === 'check' || cur === 'installing' ? 'check' : 'home', false);
  }
  $('#btnDirOk').onclick = applyDir; $('#btnDirCancel').onclick = closeTop;
  $('#dirInput').addEventListener('keydown', e => { if (e.key === 'Enter') applyDir(); });
  $('#dirCands').addEventListener('click', e => { const b = e.target.closest('[data-path]'); if (b) { $('#dirInput').value = b.dataset.path; applyDir(); } });

  $('#btnInstallHome').onclick = () => show('check');
  document.addEventListener('click', e => {
    const gEl = e.target.closest('[data-go]'); if (gEl) return show(gEl.dataset.go);
    const a = e.target.closest('[data-act]'); if (!a) return;
    switch (a.dataset.act) {
      case 'change': openDir(); break;
      case 'recheck': show('check'); break;
      case 'install': case 'reinstall': startJobOf({op: 'install', force: false}); break;
      case 'retry': job ? show('installing') : show('check'); break;
      case 'steam': doSteam(); break;
      case 'force': openOverlay('#overlayForce', '#btnForceCancel'); break;
      case 'more': $$('.mm [data-x]').forEach(x => x.hidden = false); a.closest('li').remove(); break;
      case 'settle': show(S && S.status === 'installed' ? 'installed' : 'home'); break;
      case 'askRemove': show('confirm'); break;
      case 'launch': call('launch_game').catch(e => toast(errText(e))); break;
    }
  });

  show('home', false);
  fetchUpdate(false); // في الخلفية: لا ينتظره أحد ولا يعطّل الاكتشاف
  (async () => {
    try { S = await call('get_state'); } catch (e) { S = {status: 'no_patch', patch_error: errText(e), candidates: []}; }
    if (cur === 'home') show(S.status === 'installed' ? 'installed' : 'home', false);
  })();
})();
