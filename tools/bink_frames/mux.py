"""Put the sound tracks of one Bink file into another, packet for packet. mux.py SOUND.bik VIDEO.bik OUT.bik"""
import sys,struct
def parse(p):
    b=open(p,'rb').read(); h=list(struct.unpack_from('<4s10I',b,0)); o=44
    tag=h[0]; n=h[2]; na=h[10]
    x2=(tag[:3]==b'KB2' and tag[3:4] in b'ijk') or tag==b'BIKk'
    if x2:o+=4
    mx=struct.unpack_from(f'<{na}I',b,o); o+=4*na
    fm=struct.unpack_from(f'<{2*na}H',b,o); o+=4*na
    ids=struct.unpack_from(f'<{na}I',b,o); o+=4*na
    idx=struct.unpack_from(f'<{n+1}I',b,o); o+=4*(n+1)
    assert idx[0]&~1==o,(p,idx[0],o); assert idx[n]&~1==len(b),(idx[n],len(b)); assert h[1]==len(b)-8
    fr=[]
    for i in range(n):
        q=idx[i]&~1; e=idx[i+1]&~1; au=[]
        for t in range(na):
            s,=struct.unpack_from('<I',b,q); au.append(b[q:q+4+s]); q+=4+s
        assert q<=e; fr.append((idx[i]&1,au,b[q:e]))
    return h,mx,fm,ids,fr
if __name__=='__main__':
    a,*vs,out=sys.argv[1:]                                        # VIDEO.bik or VIDEO.bik:FRAMES, several parts are joined
    ha,mx,fm,ids,fa=parse(a); fv=[]
    for v in vs: v,_,k=v.partition(':'); hv,_,_,_,q=parse(v); assert q[0][0]; fv+=q[:int(k) if k else None]
    assert hv[0]==b'BIKi' and hv[10]==0 and abs(ha[7]/ha[8]-hv[7]/hv[8])<1e-3,(ha,hv); print('frames',len(fa),len(fv),'tracks',ids,fm)
    n=min(len(fa),len(fv)); na=len(ids); body=[b''.join(fa[i][1])+fv[i][2] for i in range(n)]
    o=44+12*na+4*(n+1); idx=[]
    for i in range(n): idx.append(o|fv[i][0]); o+=len(body[i])
    idx.append(o); h=hv[:]; h[2]=n; h[7:9]=ha[7:9]; h[1]=o-8; h[3]=max(map(len,body)); h[10]=na
    r=struct.pack('<4s10I',*h)+struct.pack(f'<{na}I',*mx)+struct.pack(f'<{2*na}H',*fm)+struct.pack(f'<{na}I',*ids)+struct.pack(f'<{n+1}I',*idx)+b''.join(body)
    open(out,'wb').write(r)
    q=parse(out); assert all(q[4][i][1]==fa[i][1] and q[4][i][2]==fv[i][2] for i in range(n)); print('mux ok',len(r))
