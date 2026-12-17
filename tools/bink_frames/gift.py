"""Rewrite the gift card of PlaneSequence in Arabic. gift.py RAW POSE.npy FONT [AVI_IN AVI_OUT]
AVI_IN is card.py's output; without the AVIs only the previews are written."""
import sys,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
from track import REF,C0,hom,app,samp,blur,f
raw,pose,font=sys.argv[1:4]; avi=sys.argv[4:6]
P={703+i:c for i,c in enumerate(np.load(pose))}
# motion-blurred frames, corners read by eye
for i,c in {704:[(109,59),(260,44),(305,230),(133,254)],705:[(88,45),(243,30),(290,230),(115,254)],706:[(70,36),(232,18),(283,231),(103,257)],
            827:[(63,87),(226,64),(298,285),(104,312)],828:[(100,135),(255,115),(326,306),(138,333)]}.items(): P[i]=np.array(c,float)+[360,320]
P[703]=2*P[704]-P[705]; P[829]=2*P[828]-P[827]
BLUR={704,705,706,826,827,828}; A,B=704,828
rgb=lambda i:f[i][:,:,:3].astype(np.float64)
sst=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
Q=4; OX,OY=340,330; SW,SH=1280,1400                                   # card drawings live on a 4x view of REF
def inpoly(pts,s=0):
    im=Image.new('L',(SW,SH)); ImageDraw.Draw(im).polygon(pts,fill=255); return blur(np.asarray(im,float)/255,s) if s else np.asarray(im,float)/255
# old ink
r=rgb(REF); g=r[:,:,1]; AREA=inpoly([(225,160),(735,115),(760,250),(880,245),(975,240),(1010,290),(1025,452),(940,600),(770,700),(700,800),(600,850),(330,850),(300,700),(240,330)])
gx,gy=np.meshgrid(np.arange(SW)/Q+OX,np.arange(SH)/Q+OY)
card=sst(r[:,:,1]/(r[:,:,2]+4),.3,.5)*sst(r[:,:,2],25,45)
def lowfill(img,w,s):
    b=lambda q:blur(q,s)+.03*blur(q,3*s)                                                     # the wide part serves places with no paper nearby
    return np.stack([b(img[...,k]*w) for k in range(img.shape[2])],-1)/(b(w)+1e-5)[...,None]
y0,y1,x0,x1=300,700,320,700
def small(a): return a[y0:y1,x0:x1]
base=lowfill(small(r),small((card>.9)*(g>blur(g,5)*.97)*1.),5)[...,1]
Tr=np.ones((720,1280)); Tr[y0:y1,x0:x1]=np.clip(small(g)/np.maximum(base,1),0,1)
Told=1-(1-samp(Tr,gx,gy))*AREA
m=(blur(Told,2)<.93)*1.; OLD=np.minimum(1,blur(m,6)*4)*(AREA>0); OLD=blur(OLD,2)
# new ink, written flat then bent a little so that it reads as handwriting
def ink():
    rng=np.random.default_rng(7); im=Image.new('L',(SW,SH)); a=np.zeros((SH,SW))
    for t,xr,yb,size,w in [('إلى جاك',700,222,98,1),('مع حبّنا،',945,308,94,1),('من أمك وأبيك',972,414,94,1),('هلا تفضّلتَ',905,532,98,2),('بعدم فتحها',722,656,96,2),('إلا عند:',628,772,96,2)]:
        l=Image.new('L',(900,320)); d=ImageDraw.Draw(l); d.text((860,200),t,font=ImageFont.truetype(font,size),fill=255,anchor='rs',direction='rtl',language='ar',stroke_width=w)
        n=np.asarray(l,float)/255; X,Y=np.meshgrid(np.arange(900.),np.arange(320.))
        wob=lambda amp,lx:amp*sum(np.sin(2*np.pi*(X/(lx*k)+Y/(260*k))+rng.uniform(0,6.28)) for k in(1,.61))/2
        th=-.125+rng.uniform(-.012,.012); u,v=X-860,Y-200; c,s=np.cos(th),np.sin(th); U=u*c+v*s; V=-u*s+v*c      # slope of the card lines
        n=samp(n,860+U+.13*V+wob(3.5,170),200+V+wob(4.5,210))                                                       # slant and wobble
        n*=1-.12*(1+np.sin(X/37+rng.uniform(0,6)))/2
        ox,oy=xr-860,yb-200; sy,sx=max(0,-oy),max(0,-ox); h=min(320,SH-oy); ww=min(900,SW-ox); a[oy+sy:oy+h,ox+sx:ox+ww]=np.maximum(a[oy+sy:oy+h,ox+sx:ox+ww],n[sy:h,sx:ww])
    return blur(a,2.2)
INK=ink()
SAFE=blur(inpoly([(150,100),(1000,30),(1010,420),(890,450),(880,520),(790,530),(670,690),(545,870),(520,1250),(150,1250)]),10)   # paper the bow never reaches
noise=blur(np.random.default_rng(3).normal(size=(SH,SW)),3.2); noise/=noise.std()
def look(i,maps,poses):
    """average of the 4x maps seen through the given poses, on the frame window"""
    c=P[i]; wx0,wy0=(c.min(0)-12).astype(int); wx1,wy1=(c.max(0)+12).astype(int); wy1=min(wy1,719)
    X,Y=np.meshgrid(np.arange(wx0,wx1,1.),np.arange(wy0,wy1,1.)); out=0
    for c in poses:
        u,w=app(hom(c,C0),X,Y); u=(u-OX)*Q; w=(w-OY)*Q; ok=(u>0)&(u<SW-2)&(w>0)&(w<SH-2); out=out+np.stack([samp(q,u,w) for q in maps],-1)*ok[...,None]
    return (slice(wy0,wy1),slice(wx0,wx1)),out/len(poses)
def frame(i,full):
    poses=[P[i]] if i not in BLUR else [P[i]+t*(P[i+1]-P[i-1])/2 for t in np.linspace(-.25,.25,31)]
    s,m=look(i,[OLD,1-Told,INK,noise,AREA,SAFE],poses); a=rgb(i)[s]; old,told,new,nz,area,safe=np.moveaxis(m,-1,0)
    notbow=sst(blur(a[...,1],.6)/(blur(a[...,2],.6)+3),.3,.46)                                  # ink keeps the paper's hue, the bow does not
    notbow=np.maximum(notbow,np.maximum(safe**2,(1-sst(a[...,2]-a[...,1],30,48))*(blur(a[...,1],2)>9)))
    if i in BLUR:
        w=notbow*(a[...,2]>40); lo=lowfill(a,w,5)/np.maximum(lowfill(1-told[...,None],w,5),.3); k=blur(np.minimum(1,area*1.0),1.5)*notbow
        a=a*(1-k[...,None])+lo*k[...,None]
    else:
        w=notbow*(old<.15)*sst(a[...,2],30,60); lo=lowfill(a,w,3.2); k=np.clip(old*1.3,0,1)*notbow
        a=a*(1-k[...,None])+lo*(1+.028*nz[...,None])*k[...,None]
    tint=1-(new*notbow)[...,None]*np.array([.97,.94,.9])                                        # bgr
    out=full.copy(); d=np.clip(np.rint(a*tint),0,255).astype(np.uint8); t=(k>.004)|(new*notbow>.004); out[s][t]=d[t]; return out
if __name__=='__main__':
    if not avi:
        L=[704,705,706,707,709,715,740,790,823,826,827,828]; S=Image.new('RGB',(4*420,3*420))
        for k,i in enumerate(L): S.paste(Image.fromarray(frame(i,np.array(f[i][:,:,:3]))[300:720,320:740,::-1].copy()),(k%4*420,k//4*420))
        S.save('pv.png'); Image.fromarray(frame(790,np.array(f[790][:,:,:3]))[330:680,340:660,::-1].copy()).resize((1280,1400),3).save('pv790.png'); sys.exit()
    r=subprocess.Popen(['ffmpeg','-v','error','-i',avi[0],'-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r','30','-i','-','-c:v','rawvideo','-pix_fmt','bgr24',avi[1]],stdin=subprocess.PIPE)
    i=0
    while len(b:=r.stdout.read(2764800))==2764800:
        a=np.frombuffer(b,np.uint8).reshape(720,1280,3)
        if A<=i<=B: assert (a==f[i][:,:,:3]).all(),i; a=frame(i,a)
        p.stdin.write(a.tobytes()); i+=1
    p.stdin.write(a.tobytes())                                       # the encoder drops the last frame
    p.stdin.close(); assert p.wait()==0; print('frames',i)
