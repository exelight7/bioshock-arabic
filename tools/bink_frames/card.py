"""Replace line 2 of the PlaneSequence title card with Arabic. card.py RAW FONT OUT.avi"""
import sys,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,features
raw,font,out=sys.argv[1:4]
f=np.memmap(raw,dtype=np.uint8,mode='r').reshape(-1,720,1280,4)
Y0,Y1=360,460; HOLD,LAST=180,400
card=f[HOLD][:,:,:3].astype(np.float32); line=card[Y0:Y1]
assert features.check('raqm')
ft=ImageFont.truetype(font,56); im=Image.new('L',(1280,720)); d=ImageDraw.Draw(im)
T='وسط المحيط الأطلسي'
x0,y0,x1,y1=d.textbbox((0,0),T,font=ft,direction='rtl',language='ar'); d.text((640-(x0+x1)/2,372-y0),T,font=ft,fill=255,direction='rtl',language='ar')
print('arabic box',d.textbbox((640-(x0+x1)/2,372-y0),T,font=ft,direction='rtl'))
m=np.asarray(im,np.float32); assert m[:Y0].max()==0 and m[Y1:].max()==0
ar=m[Y0:Y1,:,None]
hp=lambda a:np.diff(a,axis=1)
G=hp(line[:,:,1]); GG=(G*G).sum()
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r','30','-i','-','-c:v','rawvideo','-pix_fmt','bgr24',out],stdin=subprocess.PIPE)
ks=[]
for i in range(len(f)):
    a=np.array(f[i][:,:,:3])
    if i<LAST:
        b=a[Y0:Y1].astype(np.float32); k=float((hp(b[:,:,1])*G).sum()/GG); ks.append(round(k,3))
        if k>.004: a[Y0:Y1]=np.clip(np.rint(np.clip(b-k*line,0,255)+k*ar),0,255)
    if i in(120,HOLD,250,290,320,345): Image.fromarray(np.hstack([np.array(f[i][240:480,320:960,:3]),a[240:480,320:960]])[:,:,::-1].copy()).save(f'chk_{i}.png')
    p.stdin.write(a.tobytes())
p.stdin.close(); assert p.wait()==0
print('k',ks[80::12]); print('changed until',max(i for i,k in enumerate(ks) if k>.004))
