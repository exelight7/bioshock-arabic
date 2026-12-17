"""Arabic text for the Plasmid*Training films. plasmid_cards.py RAW_DIR FONT [--avi]
RAW_DIR holds P_<name>.raw (every frame, 1280x720 bgr0, from b.exe STEP=1); writes A_<name>.avi and prev_<name>.png"""
import sys,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,features
D,FONT=sys.argv[1:3]; AVI='--avi' in sys.argv; assert features.check('raqm')
W,H=1280,720; SS=3
# name: (first frame of scene with the TRY THIS! sign, its last+1, sign y, sign x); end card start
SIGN=dict(BefriendBigDaddy=None,CryoShard=(75,116,48,88),Decoy=(75,132,48,88),ElectroBolt=(75,161,48,88),Enrage=(75,135,48,88),Incinerate=(165,237,471,88),
 InsectSwarm=(75,132,48,88),SecurityBeacon=(111,155,26,72),SonicBoom=(166,237,48,88),Telekinesis=(146,178,38,78),VortexTrap=(165,240,48,88))
END=dict(BefriendBigDaddy=257,CryoShard=237,Decoy=228,ElectroBolt=254,Enrage=228,Incinerate=237,InsectSwarm=254,SecurityBeacon=253,SonicBoom=237,Telekinesis=225,VortexTrap=240)
rng=np.random.default_rng(1)
def mx(m,k): return np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k)))>127
def fill(img,m,bad):
    """push-pull fill of m from the pixels that are not bad, plus grain measured around it"""
    w=(~bad).astype(np.float32)[...,None]; lv=[(img*w,w)]
    while min(lv[-1][0].shape[:2])>2:
        a,b=lv[-1]; h,v=a.shape[0]//2*2,a.shape[1]//2*2
        s=lambda q:(q[:h:2,:v:2]+q[1:h:2,:v:2]+q[:h:2,1:v:2]+q[1:h:2,1:v:2])/4
        lv.append((s(a),s(b)))
    a,b=lv[-1]; r=np.where(b>1e-6,a/np.maximum(b,1e-6),img[~bad].mean(0))   # cells with no known pixel get the mean
    for a,b in lv[-2::-1]:
        up=np.stack([np.asarray(Image.fromarray(r[...,c].astype(np.float32)).resize(a.shape[1::-1],Image.BILINEAR)) for c in range(3)],-1)
        r=a+(1-b)*up   # a is already weighted
    sm=lambda q,s:np.stack([np.asarray(Image.fromarray(q[...,c].astype(np.float32)).resize((q.shape[1]//s,q.shape[0]//s),Image.BOX).resize(q.shape[1::-1],Image.BICUBIC)) for c in range(3)],-1)
    r=np.where(bad[...,None],sm(r,6),img)
    sd=min(2.5,float((img-sm(r,6))[~bad].std())); n=sm(rng.normal(0,1,img.shape[:2]+(1,)).repeat(3,-1),2); n*=sd/n.std()
    return np.where(m[...,None],r+n,img)
def text(t,size,cx,cy,deg=0,deco=False,maxw=None):
    """coverage mask 0..1 with t centred on cx,cy"""
    while True:
        f=ImageFont.truetype(FONT,size*SS); b=ImageDraw.Draw(Image.new('L',(1,1))).textbbox((0,0),t,font=f,direction='rtl',language='ar')
        if not maxw or b[2]-b[0]<=maxw*SS: break
        size-=1
    im=Image.new('L',(b[2]-b[0]+40,b[3]-b[1]+40)); ImageDraw.Draw(im).text((20-b[0],20-b[1]),t,font=f,fill=255,direction='rtl',language='ar')
    if deco: # the Latin card has an inline stripe on the left of every stem
        e=np.asarray(im.filter(ImageFilter.MinFilter(25))); s=np.zeros_like(e); s[:,13:]=e[:,:-13]
        a=np.asarray(im).copy(); a[(e>127)&(s<128)]=0; im=Image.fromarray(a)
    im=im.rotate(deg,Image.BICUBIC,expand=True); im=im.resize((round(im.width/SS),round(im.height/SS)),Image.LANCZOS)
    c=Image.new('L',(W,H)); c.paste(im,(round(cx-im.width/2),round(cy-im.height/2))); return np.asarray(c,np.float32)/255
def poly(p):
    i=Image.new('L',(W,H)); ImageDraw.Draw(i).polygon(p,fill=255); return np.asarray(i)>127
def job(f,a,b,area,thr,grow,cov,ref,inner=False):
    """(range, plate inside the touched pixels, coverage, erased mask, pixels used for the per-frame gain)"""
    R=f[ref:ref+12,:,:,:3].astype(np.float32).mean(0); m=mx(area&(R.max(-1)<thr),grow)&mx(area,5)
    bad=m|mx(R.max(-1)<thr,7)|(inner&~area); P=fill(R,m,bad); keep=area&~bad
    return a,b,P,cov[...,None],m,keep,R
def apply(a,j):
    _,_,P,c,m,keep,R=j; g=a[keep].astype(np.float32).mean()/R[keep].mean()
    soft=np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)),np.float32)[...,None]/255
    soft=np.maximum(soft,m[...,None]); o=a*(1-soft)+P*g*soft; return np.clip(np.rint(o*(1-c)+6*g*c),0,255).astype(np.uint8)
for n,s in SIGN.items():
    f=np.memmap(f'{D}/P_{n}.raw',dtype=np.uint8,mode='r').reshape(-1,H,W,4); J=[]
    J.append(job(f,0,75,poly([(195,582),(1090,582),(1090,668),(195,668)]),85,11,text('بلازميدات من صناعات رايان',92,641,622,maxw=760),30))
    e=END[n]; J.append(job(f,e,len(f),poly([(105,250),(1060,25),(1135,400),(170,650)]),80,15,np.maximum(text('تطوّر',300,640,205,-9,True),text('اليوم!',300,610,490,-9,True)),e+8))
    if s:
        a,b,y,x=s; q=[(x+u,y+v) for u,v in((114,88),(197,65),(213,121),(112,153),(107,120),(112,106))]
        J.append(job(f,a,b,poly(q),165,7,np.maximum(text('جرّب',45,x+157,y+90,15),text('هذا!',45,x+168,y+123,15)),a+8,True))
    if n=='Enrage':
        J.append(job(f,75,135,poly([(411,355),(518,370),(514,402),(411,390)]),190,7,text('سارّة',50,463,379,-9),83,True))
        J.append(job(f,75,135,poly([(538,381),(600,326),(612,323),(613,332),(607,350),(598,368),(545,398)]),190,7,text('أخبار',35,577,360,38),83,True))
    if AVI: p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r','5000000/166833','-i','-','-c:v','rawvideo','-pix_fmt','bgr24',f'{D}/A_{n}.avi'],stdin=subprocess.PIPE)
    show=[30,s[0]+20 if s else 100,e+20,len(f)-12]; pv=[]
    for i in (range(len(f)) if AVI else show):
        a=np.array(f[i][:,:,:3])
        for j in J:
            if j[0]<=i<j[1]: a=apply(a,j)
        if i in show: pv.append(a)
        if AVI: p.stdin.write(a.tobytes())
    if AVI: p.stdin.write(a.tobytes()); p.stdin.close(); assert p.wait()==0   # the encoder drops the last frame
    Image.fromarray(np.vstack([np.hstack(pv[:2]),np.hstack(pv[2:])])[:,:,::-1].copy()).save(f'{D}/prev_{n}.png'); print(n,len(f))
