"""which game recording is heard where: am.py FILM.wav GLOB  (2 s log-spectrum patches of the film against all recordings, by FFT)"""
import sys,glob,numpy as np,wave
exec(open('../wyk/m4.py').read().split('F=S(rd(')[0])
film,pats=sys.argv[1],sys.argv[2:]; F=S(rd(film)); w=120; R=[]
fs_=sorted({p for g in pats for p in glob.glob(g)}); V=[S(rd(p)) for p in fs_]; pos=np.cumsum([0]+[len(v)+w for v in V]); L=np.vstack([np.vstack([v,np.zeros((w,40))]) for v in V])
n=1<<int(np.ceil(np.log2(len(L)+w))); LF=np.fft.rfft(L,n,axis=0); e=np.concatenate([[0],np.cumsum((L**2).sum(1))]); E=np.sqrt(np.maximum(e[w:]-e[:-w],0))
for s in range(0,len(F)-w,40):
    c=F[s:s+w]; r=np.fft.irfft((LF*np.conj(np.fft.rfft(c,n,axis=0))).sum(1),n)[:len(E)]/(np.linalg.norm(c)*np.maximum(E,15)); k=int(r.argmax()); j=int(np.searchsorted(pos,k,'right')-1); r2=r.copy(); r2[max(0,k-60):k+60]=0; R.append((s/100,r[k],r2.max(),fs_[j][5:-4],(k-pos[j])/100))
G=[]
for t,a,b,nm,o in R:
    if a<.3 and a-b<.07: continue
    if G and G[-1][0]==nm and abs(G[-1][3]-(t-o))<.15: G[-1][2]=t+1.2; G[-1][4]=max(G[-1][4],a); G[-1][5]+=1
    else: G.append([nm,t,t+1.2,t-o,a,1])
for g in G: print('%-34s film %.1f-%.1f  line %.1f-%.1f  max %.2f n%d'%(g[0],g[1],g[2],g[1]-g[3],g[2]-g[3],g[4],g[5]))
