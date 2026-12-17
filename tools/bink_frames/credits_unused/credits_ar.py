"""Arabic job titles for the two scrolling credits films. credits_ar.py pc|26 pv|avi FIRST LAST OUT.avi
The films scroll by a constant number of pixels per frame over a still picture, so a title is replaced by the still picture plus a moving Arabic line."""
import sys,json,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
from crd import frames
w=sys.argv[1]; V=float(np.load(f'v{w}.npy')); X0=170
BG=np.asarray(Image.open(f'bg{w}.png'))[:,:,::-1].astype(np.float32); REFM=BG[:,1050:1250].mean()
T={}
for f in('tr1.txt','tr2.txt'):
    for l in open(f,encoding='utf-8'): a,b=l.rstrip('\n').split('|',1); T[int(a)]=b
WRONGHEAD={211,237,254}                                   # two-line blocks taken for headings
L=[l for l in json.load(open('L2.json')) if l['f']==w and l['u']>=0 and T[l['u']]!='=']
FN=dict(b='f/Alexandria-700-BSAR.ttf',r='f/Alexandria-400-BSAR.ttf',h='f2.ttf')
def sprite(t,kind,size):
    K=4; f=ImageFont.truetype(FN[kind],size*K); W=int(f.getlength(t,direction='rtl',language='ar'))+12*K; H=(size*2+8)*K; im=Image.new('L',(W,H)); ImageDraw.Draw(im).text((W-6*K,int(size*1.35)*K),t,font=f,fill=255,anchor='rs',direction='rtl',language='ar')
    a=np.asarray(im); a=a[:,:a.shape[1]//K*K]; x=np.where(a.max(0)>30)[0][0]; a=np.roll(a,-x,1); out=[]
    for p in range(K): q=np.vstack([np.zeros((p,a.shape[1]),np.uint8),a,np.zeros((K-p,a.shape[1]),np.uint8)]); out.append(q[:q.shape[0]//K*K].reshape(q.shape[0]//K,K,-1,K).mean((1,3)).astype(np.float32)/255)
    return out,int(size*1.35)
COL=dict(pc=dict(h=(150,210,235),b=(205,222,228),r=(205,222,228)),**{'26':dict(h=(160,215,235),b=(222,222,222),r=(215,215,215))})[w]
for l in L:
    head=l['head'] and l['u'] not in WRONGHEAD; h=l['y1']-l['y0']; k='h' if head else 'b' if l['bold']>3.4 else 'r'; l['k']=k
    size=int(h*1.08) if head else 22 if w=='pc' else 25; l['sp'],asc=sprite(T[l['u']],k,size)
    l['top']=l['y0']+(int(h*.86) if head else 16 if w=='pc' else 19)-asc                    # baseline of the old line
    l['e0'],l['e1']=l['y0']-2,(l['y1']+3 if head else l['y0']+(24 if w=='pc' else 27)); l['xe0']=l['x0']+X0-4; l['xe1']=l['x1']+X0+5; l['xs']=l['x0']+X0
col={k:np.array(v,np.float32) for k,v in COL.items()}
def render(i,f):
    o=f.copy(); s=V*i; g=min(1.,float(f[:,1050:1250].astype(np.float32).mean()/REFM)); g=1. if g>.985 else g
    for l in L:
        if l['e1']-s<0 or l['e0']-s>1080: continue
        a,b=max(0,int(np.floor(l['e0']-s))),min(1080,int(np.ceil(l['e1']-s)))
        if a<b: o[a:b,l['xe0']:l['xe1']]=BG[a:b,l['xe0']:l['xe1']]*g
    for l in L:
        y=l['top']-s; yi=int(np.floor(y)); p=min(3,int((y-yi)*4+.5)); m=l['sp'][p]
        if yi+m.shape[0]<=0 or yi>=1080: continue
        a,b=max(0,yi),min(1080,yi+m.shape[0]); m=m[a-yi:b-yi,:,None]; x=l['xs']; q=o[a:b,x:x+m.shape[1]].astype(np.float32); o[a:b,x:x+m.shape[1]]=np.rint(q*(1-m)+col[l['k']]*g*m).astype(np.uint8)
    return o
if __name__=='__main__':
    if sys.argv[2]=='pv':
        S=np.load(f'S{w}.npy',mmap_mode='r'); ks=[int(x) for x in sys.argv[3:]]
        for k in ks: Image.fromarray(np.hstack([S[k][:,150:1250],render(k*45,S[k])[:,150:1250]])[:,:,::-1]).save(f'pv{w}_{k}.png')
        sys.exit()
    a,b,out=int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
    p=None; n=0
    for i,f in enumerate(frames(w)):
        if i<a: continue
        if i>b: break
        f=render(i,f) if i<b else last                    # one spare frame: the encoder may drop the last one
        if p is None: p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','30' if w=='pc' else '30000/1001','-i','-','-c:v','rawvideo','-pix_fmt','bgr24',out],stdin=subprocess.PIPE)
        p.stdin.write(f.tobytes()); last=f; n+=1
    if n<b-a+1: p.stdin.write(last.tobytes())
    p.stdin.close(); assert p.wait()==0; print(out,n)
