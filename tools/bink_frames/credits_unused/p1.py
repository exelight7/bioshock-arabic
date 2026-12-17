import sys; from crd import *
w=sys.argv[1]; S=[];I=[];P=[];pr=None
for i,f in enumerate(frames(w)):
    g=f[:,170:1000,1].astype(np.int16)
    P.append(np.where(g>150,1,0).sum(1).astype(np.int16))
    if i%45==0: S.append(f[:,:1250].copy()); I.append(i)
    if i%45==0 or True: M=f.mean() if i%15==0 else 0
np.save(f'prof{w}.npy',np.array(P)); np.savez(f'samp{w}.npz',S=np.array(S),I=np.array(I)); print(w,'frames',i+1,len(S))
