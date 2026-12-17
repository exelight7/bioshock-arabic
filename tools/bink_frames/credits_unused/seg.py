import numpy as np,json
from PIL import Image,ImageDraw
U=[];L=[]
for w in('pc','26'):
    T=np.load(f'strip{w}.npy').astype(float); x0=20 if w=='pc' else 4; T[:,:x0]=0
    on=(T[:,:1000]>70).sum(1)>0; rows=[];st=None
    for y,v in enumerate(np.append(on,False)):
        if v and st is None: st=y
        if not v and st is not None: rows.append([st,y]); st=None
    B=[]                                                  # join pieces that are nearer than 9 rows: blocks
    for a,b in rows:
        if B and a-B[-1][1]<9 and not(B[-1][1]-B[-1][0]>34 and 0): B[-1][1]=b
        else: B.append([a,b])
    pit=24 if w=='pc' else 31.2; big=0
    for a,b in B:
        if b-a<8: continue
        head=T[a:b]; h=b-a; n=1
        def col(y0,y1,x1,x2): 
            c=np.where((T[y0:y1,x1:x2]>70).any(0))[0]; return None if len(c)==0 else (x1+int(c[0]),x1+int(c[-1])+1)
        # first line of the block
        y1=min(b,a+int(pit)-1); q=T[a:y1]
        gold=False; c=col(a,b if h<90 and h>30 and (T[a:b]>70).sum(1).min()>0 and h<1.9*pit+20 else y1,0,1000)
        L.append(dict(f=w,y0=a,y1=b,block=h,kind='first')); 
        if w=='26':
            for k in range(int(round((h+8)/pit))):
                ya=int(a+k*pit); yb=int(ya+pit-4)
                r=col(ya,min(yb,b),291,1000); m=col(ya,min(yb,b),262,291)
                if r and 294<=r[0]<=299 and m is None: L.append(dict(f=w,y0=ya,y1=min(yb,b),block=h,kind='right',k=k))
    print(w,len(B))
from collections import Counter
print(Counter((l['f'],l['kind']) for l in L)); print([ (l['y0'],l['block']) for l in L if l['kind']=='first' and l['f']=='pc'][:60])
json.dump(L,open('L.json','w'))
