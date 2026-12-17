"""Follow the gift card through PlaneSequence: homography of every frame to frame REF. track.py RAW OUT.npy"""
import sys,numpy as np
REF,A,B=790,703,829
f=np.memmap(sys.argv[1],dtype=np.uint8,mode='r').reshape(-1,720,1280,4)
C0=np.array([[203,148],[945,57],[1220,1128],[370,1253]],float)/4+[340,330]          # card corners in REF
lum=lambda i:f[i][:,:,:3].astype(np.float64)@[.1,.5,.4]
def hom(a,b):
    M=[];v=[]
    for (x,y),(u,w) in zip(a,b): M+=[[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-w*x,-w*y]]; v+=[u,w]
    return np.append(np.linalg.solve(np.array(M),np.array(v)),1).reshape(3,3)
def app(H,x,y): d=H[2,0]*x+H[2,1]*y+H[2,2]; return (H[0,0]*x+H[0,1]*y+H[0,2])/d,(H[1,0]*x+H[1,1]*y+H[1,2])/d
def samp(g,x,y):
    x=np.clip(x,0,g.shape[1]-1.01); y=np.clip(y,0,g.shape[0]-1.01); i=x.astype(int); j=y.astype(int); a=x-i; b=y-j
    if g.ndim==3: a=a[...,None]; b=b[...,None]
    return (g[j,i]*(1-a)+g[j,i+1]*a)*(1-b)+(g[j+1,i]*(1-a)+g[j+1,i+1]*a)*b
def blur(g,s):
    if s<=0: return g
    r=int(3*s+1); k=np.exp(-np.arange(-r,r+1)**2/(2*s*s)); k/=k.sum()
    for ax in(0,1): g=np.apply_along_axis(lambda v:np.convolve(np.pad(v,r,'edge'),k,'valid'),ax,g)
    return g
if __name__=='__main__':
    X,Y=np.meshgrid(np.arange(398,582,1.),np.arange(350,505,1.))
    s=((X-390)*-.123+(Y-367)>3); s&=(X-391-(Y-367)*.151>3); s&=(X-576-(Y-344)*.257<-4); s&=~((Y>436)&(X>560-(Y-436)*1.05)); s&=~((Y>446)&(X>570)); x=X[s]; y=Y[s]
    box=lambda g:g[300:640,340:700]; O=(340,300)
    def fit(i,c,sg):
        R=blur(lum(REF)[300:640,340:700],sg); J=lum(i); x0,y0=np.maximum((c.min(0)-60).astype(int),0); x1,y1=(c.max(0)+60).astype(int); J=blur(J[y0:y1,x0:x1],sg); t=samp(R,x-O[0],y-O[1]); gy,gx=np.gradient(J)
        for it in range(60):
            H=hom(C0,c); u,w=app(H,x,y); q=samp(J,u-x0,w-y0); a=samp(gx,u-x0,w-y0); b=samp(gy,u-x0,w-y0); D=[]
            for k in range(8):
                e=np.zeros(8); e[k]=.01; uu,ww=app(hom(C0,c+e.reshape(4,2)),x,y); D.append((a*(uu-u)+b*(ww-w))/.01)
            D=np.array(D+[-t,-np.ones_like(t),-t*(x-480)/90,-t*(y-430)/90]).T                     # gain, bias and light slope
            sol=np.linalg.lstsq(np.vstack([D,np.eye(12)*np.array([3.]*8+[0]*4)]),np.append(-q,np.zeros(12)),rcond=None)[0]; st=sol[:8].reshape(4,2); m=np.abs(st).max(); c=c+st*min(1,8/m)
            if m<.004: break
        r=q+D@sol; return c,1-r.var()/q.var()
    P={REF:C0}; Q={REF:1.}
    for rng in(range(REF-1,A-1,-1),range(REF+1,B+1)):
        st=1 if rng.step>0 else -1
        for i in rng:
            p=P[i-st]; pp=P.get(i-2*st,p); best=None
            for c in([p,2*p-pp] if 708<i<825 else [p,2*p-pp,p+[4,-8],p+[10,6],p+[12,14],p+[25,20],p+[0,25],p+[20,35],p+[35,45],p+[35,60]]):
                for ss in([1.2] if 708<i<825 else [(8,4),(6,3)]):
                    r=c
                    try:
                        for sg in (ss if isinstance(ss,tuple) else (2.5,ss) if i%1==0 else 0): r,q=fit(i,r,sg)
                    except (np.linalg.LinAlgError,ValueError): continue
                    z=lambda c:np.abs(np.cross(c[2]-c[0],c[3]-c[1])) if 0 else abs((c[2]-c[0])[0]*(c[3]-c[1])[1]-(c[2]-c[0])[1]*(c[3]-c[1])[0])
                    if not .85<z(r)/z(p)<1.12 or np.abs((r-p)-(r-p).mean(0)).max()>16: continue
                    if best is None or q>best[1]: best=(r,q)
            P[i],Q[i]=best or (2*p-pp,0)
    ks=sorted(P); np.save(sys.argv[2],np.array([P[k] for k in ks]))
    for k in ks:
        if k<716 or k>818 or k%10==0: print(k,round(Q[k],4),P[k].round(1).tolist())
    d=np.array([P[k] for k in ks if 712<=k<=820]); print('jitter px',np.abs(d[2:]-2*d[1:-1]+d[:-2]).max((1,2)).round(2).tolist())
