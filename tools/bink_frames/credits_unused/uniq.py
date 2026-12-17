import numpy as np,json
from PIL import Image,ImageDraw,ImageFont
L=json.load(open('L.json')); T={w:np.load(f'strip{w}.npy') for w in('pc','26')}; U=[]
for l in L:
    t=T[l['f']]; a,bl=l['y0'],l['block']; pit=24 if l['f']=='pc' else 31.2; x0=20 if l['f']=='pc' else 4
    if l['kind']=='first':
        q=t[a:a+min(bl,100),x0:1000]>70; run=np.zeros(q.shape[1],int); best=run.copy()
        for r in q: run=(run+1)*r; best=np.maximum(best,run)
        head=(best>(30 if l['f']=='26' else 33)).sum()>=3; l['head']=bool(head); l['y1']=a+bl if head else min(a+bl,int(a+pit)); xa,xb=x0,1000
    else: l['head']=False; xa,xb=290,1000
    c=t[l['y0']:l['y1'],xa:xb]; col=np.where((c>70).any(0))[0]; rr=np.where((c>70).any(1))[0]
    if len(col)==0: l['u']=-1; continue
    l['x0'],l['x1']=xa+int(col[0]),xa+int(col[-1])+1; l['y1']=l['y0']+int(rr[-1])+1; l['y0']+=int(rr[0]); c=t[l['y0']:l['y1'],l['x0']:l['x1']].astype(float)
    l['bold']=float((c>120).sum()/max(1,(np.abs(np.diff((c>120).astype(int),axis=1))).sum()/2))
    if l['bold']<3.4 and not l['head'] and l['kind']=='first': l['u']=-1; continue
    for k,u in enumerate(U):
        d=u['c']
        if u['head']!=l['head'] or u['f']!=l['f'] or abs(d.shape[1]-c.shape[1])>3 or abs(d.shape[0]-c.shape[0])>5: continue
        h=min(d.shape[0],c.shape[0]); w=min(d.shape[1],c.shape[1]); r=max(np.corrcoef(np.roll(d,(dy,dx),(0,1))[:h,:w].ravel(),c[:h,:w].ravel())[0,1] for dy in(-1,0,1) for dx in(-2,-1,0,1,2))
        if r>.68: l['u']=k; u['n']+=1; break
    else: l['u']=len(U); U.append(dict(c=c,f=l['f'],head=l['head'],n=1,bold=l['bold'],kind=l['kind']))
json.dump(L,open('L2.json','w')); print(len(U),sum(u['head'] for u in U),np.histogram([u['bold'] for u in U if not u['head']],12))
ft=ImageFont.truetype('/usr/share/fonts/paktype-naskh-basic-fonts/PakTypeNaskhBasic.ttf',18); 
per=40; COL=3; pages=[]
for s in range(0,len(U),per*COL):
    im=Image.new('RGB',(1860,per*36),'black'); d=ImageDraw.Draw(im)
    for j,u in enumerate(U[s:s+per*COL]):
        x=j//per*620; y=j%per*36; d.text((x,y+2),str(s+j),fill='yellow',font=ft); c=Image.fromarray(u['c'].astype(np.uint8)); f=min(1,34/c.height,570/c.width); c=c.resize((max(1,int(c.width*f)),max(1,int(c.height*f))),3); im.paste(c,(x+46,y+1))
    im.save(f'u{s//(per*COL)}.png')
print((len(U)-1)//(per*COL)+1)
