"""Repaint the wall writing of WouldYouKindly in Arabic. wall.py RAW FONT [OUT.avi]   (needs track.py beside it)"""
import sys,os,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
raw,font=sys.argv[1:3]; out=sys.argv[3:]
from track import hom,app,samp,blur
f=np.memmap(raw,dtype=np.uint8,mode='r').reshape(-1,720,1280,4); REF,A,B=280,213,len(f)-1
rgb=lambda i:f[i][:,:,:3].astype(np.float64); lum=lambda i:rgb(i)@[.2,.5,.3]
C0=np.array([[330,140],[1030,140],[1030,510],[330,510]],float)
# old paint, traced on REF
OLD=[[(358,190),(368,225),(376,262),(378,308)],[(376,262),(386,240),(396,258),(404,275),(410,290)],[(407,145),(406,200),(408,260),(410,333)],
 [(437+16*np.cos(t),269+32*np.sin(t)) for t in np.linspace(0,6.3,20)],[(466,226),(468,255),(476,282),(486,292),(496,284)],[(499,232),(500,275),(503,305)],
 [(526,168),(530,230),(533,280),(535,316)],[(581,182),(583,240),(583,284)],[(578,241),(564,246),(554,262),(553,278),(558,290),(566,296),(574,293)],
 [(486,342),(492,365),(502,395),(510,422)],[(537,352),(526,375),(518,400),(510,422),(503,450),(498,478)],[(553,404),(540,404),(530,418),(528,434),(535,446),(544,444),(553,425),(556,408)],
 [(570,402),(568,425),(572,445),(584,441),(595,428),(599,398)],
 [(762,272),(766,300),(775,335),(785,370),(789,400),(792,440),(797,480)],[(826,332),(812,350),(795,372)],[(790,385),(805,410),(822,437),(838,460),(845,468)],[(838,369),(838,374)],
 [(836,406),(843,425),(851,447),(857,460)],[(855,380),(861,400),(869,430)],[(863,405),(875,392),(886,390),(893,402),(897,418)],[(936,310),(937,350),(938,390),(940,420),(943,440)],
 [(935,392),(920,392),(907,400),(904,416),(912,430),(925,436),(938,430)],[(955,305),(957,340),(960,375),(962,400),(965,425)],[(978,380),(992,402)],[(1003,372),(994,400),(980,430),(968,455),(955,480),(950,500)]]
def strokes(P,w):
    im=Image.new('L',(2560,1440)); d=ImageDraw.Draw(im)
    for p in P:
        p=[(2*x,2*y) for x,y in p]; d.line(p,fill=255,width=2*w,joint='curve')
        for x,y in p: d.ellipse((x-w,y-w,x+w,y+w),fill=255)
    return np.asarray(im.resize((1280,720),Image.BOX),float)/255
M=blur(strokes(OLD,20),1.2); CORE=strokes(OLD,5)
def paint():
    rng=np.random.default_rng(5); a=np.zeros((720,1280)); X,Y=np.meshgrid(np.arange(1280.),np.arange(720.))
    for t,size,xr,yb in [('هلا',116,988,432),('تفضّلتَ',92,592,318)]:
        l=Image.new('L',(1280,720)); ImageDraw.Draw(l).text((1000,400),t,font=ImageFont.truetype(font,size),fill=255,anchor='rs',direction='rtl',language='ar',stroke_width=1)
        n=np.asarray(l,float)/255; u,v=X-xr,Y-yb; c,s=np.cos(.13),np.sin(.13); U=u*c+v*s; V=-u*s+v*c
        w=lambda A,L:A*(np.sin(U/L*6.28+rng.uniform(0,6))+np.sin(V/(L*.8)*6.28+rng.uniform(0,6)))/2
        a=np.maximum(a,samp(n,1000+U+.06*V+w(4,120),400+V+w(5,95)))
    return blur(a,1.8)
INK=paint()
X,Y=np.meshgrid(np.arange(335.,1030,3),np.arange(140.,510,3)); X=X.ravel(); Y=Y.ravel()
def track():
    P={REF:C0}; R={s:blur(lum(REF),s) for s in(4,1.5)}
    for rng in(range(REF-1,A-1,-1),range(REF+1,B+1)):
        st=rng.step
        for i in rng:
            p=P[i-st]; c=2*p-P.get(i-2*st,p) if i-2*st in P else p; J0=lum(i)
            for s in(4,1.5):
                J=blur(J0,s); gy,gx=np.gradient(J); t=samp(R[s],X,Y)
                for _ in range(25):
                    u,w=app(hom(C0,c),X,Y); q=samp(J,u,w); a=samp(gx,u,w); b=samp(gy,u,w); D=[]
                    for k in range(8):
                        e=np.zeros(8); e[k]=.01; uu,ww=app(hom(C0,c+e.reshape(4,2)),X,Y); D.append((a*(uu-u)+b*(ww-w))/.01)
                    D=np.array(D+[-t,-np.ones_like(t)]).T; sol=np.linalg.lstsq(D,-q,rcond=None)[0]; d=sol[:8].reshape(4,2); c=c+d*min(1,8/np.abs(d).max())
                    if np.abs(d).max()<.01: break
            r=q+D@sol; P[i]=c; Q[i]=1-r.var()/q.var()
    return P
Q={REF:1.}; N=raw+'.pose.npy'
if os.path.exists(N): P=dict(zip(range(A,B+1),np.load(N)))
else:
    P=track(); np.save(N,np.array([P[k] for k in range(A,B+1)])); print({k:round(Q[k],3) for k in sorted(Q) if k%12==0 or k<218 or k>B-6})
def frame(i):
    a=rgb(i); H=hom(P[i],C0); XX,YY=np.meshgrid(np.arange(1280.),np.arange(720.)); u,w=app(H,XX,YY); ok=(u>0)&(u<1278)&(w>0)&(w<718)
    m,core,ink=[samp(q,u,w)*ok for q in(M,CORE,INK)]; dark=np.sort(a[core>.6],0); dark=dark[:len(dark)//6].mean(0)                            # paint colour of this frame, fade included
    k=1-np.clip(m*1.6,0,1); b=lambda q:blur(q,4.5)+.02*blur(q,15); lo=np.stack([b(a[...,c]*k) for c in range(3)],-1)/(b(k)[...,None]+1e-6)
    g=np.clip(m*1.5,0,1)[...,None]; a=a*(1-g)+lo*g; j=(.95*ink)[...,None]; a=a*(1-j)+np.minimum(a,dark)*j
    o=f[i][:,:,:3].copy(); t=(m>.004)|(ink>.004); o[t]=np.clip(np.rint(a),0,255).astype(np.uint8)[t]; return o
if __name__=='__main__':
    if not out:
        Image.fromarray(frame(REF)[:,:,::-1]).save('wallnew.png'); S=Image.new('RGB',(3*640,3*360))
        for k,i in enumerate([216,222,232,250,310,340,356,366,378]): S.paste(Image.fromarray(frame(i)[:,:,::-1]).resize((640,360)),(k%3*640,k//3*360))
        S.save('wallpv.png'); sys.exit()
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r','30','-i','-','-c:v','rawvideo','-pix_fmt','bgr24',out[0]],stdin=subprocess.PIPE)
    for i in range(len(f)): p.stdin.write((frame(i) if i>=A+1 else f[i][:,:,:3]).tobytes())
    p.stdin.close(); assert p.wait()==0
