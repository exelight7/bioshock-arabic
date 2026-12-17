import numpy as np
from PIL import Image
for w in('pc','26'):
    p=np.load(f'prof{w}.npy').astype(float); S=np.load(f'S{w}.npy',mmap_mode='r'); bg=np.asarray(Image.open(f'bg{w}.png'))[:,:,1].astype(float)   # green
    # position of every 60th frame from chained profile shifts, then a straight line
    st=60; pos=[0.]; idx=[]; a0=200
    for i in range(a0,len(p)-st-250,st):
        a=p[i];b=p[i+st]; c=np.array([(lambda u,v:((u-u.mean())*(v-v.mean())).sum()/np.sqrt(((u-u.mean())**2).sum()*((v-v.mean())**2).sum()+1e-9))(a[s:],b[:1080-s]) for s in range(235,262)]); k=int(c.argmax()); d=0
        if 0<k<26: d=(c[k-1]-c[k+1])/(2*(c[k-1]-2*c[k]+c[k+1])+1e-12)
        pos.append(pos[-1]+235+k+d); idx.append(i)
    X=np.arange(len(pos))*st+a0; v,c0=np.polyfit(X,pos,1); r=np.array(pos)-v*X-c0; print(w,'v %.5f'%v,'resid max %.2f std %.2f'%(abs(r).max(),r.std()))
    H=int(1080+v*len(p)); T=np.zeros((H,1080),np.float32); N=np.zeros(H,np.float32)
    for k in range(len(S)):
        i=k*45; o=int(round(v*i)); g=np.clip(S[k][:,170:,1].astype(np.float32)-bg[:,170:].astype(np.float32),0,255); g[:30]=0; T[o+30:o+1050]+=g[30:1050]; N[o+30:o+1050]+=1
    T/=np.maximum(N,1)[:,None]; np.save(f'strip{w}.npy',T.astype(np.uint8)); np.save(f'v{w}.npy',v); Image.fromarray(T[3000:4400].astype(np.uint8)).save(f'st{w}.png')
