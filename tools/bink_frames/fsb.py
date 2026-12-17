"""FSB5/Vorbis sample -> ogg, with the setup headers kept in the game's fmodex.dll"""
import struct,re,subprocess
G="/home/kaito/.local/share/Steam/steamapps/common/BioShock Remastered/"
D=open(G+'Build/Final/fmodex.dll','rb').read(); pe=struct.unpack_from('<I',D,60)[0]; ns=struct.unpack_from('<H',D,pe+6)[0]; base=struct.unpack_from('<I',D,pe+52)[0]; so=pe+24+struct.unpack_from('<H',D,pe+20)[0]
secs=[struct.unpack_from('<4I',D,so+40*i+8) for i in range(ns)]
def off(va):
    r=va-base
    for vs,v,rs,ro in secs:
        if v<=r<v+rs: return r-v+ro
def setups(crc):
    p=D.index(struct.pack('<I',crc)); w=struct.unpack_from('<24I',D,p-32); out=[]
    for a,b in zip(w,w[1:]):
        o=off(a)
        if o and 200<b<20000 and D[o:o+7]==b'\x05vorbis': out.append(D[o:o+b])
    return out
T=[]
for i in range(256):
    r=i<<24
    for _ in range(8): r=((r<<1)^(0x04c11db7 if r>>31 else 0))&0xffffffff
    T.append(r)
def page(pk,seq,gran,fl):
    lac=b'\xff'*(len(pk)//255)+bytes([len(pk)%255]); h=b'OggS\0'+bytes([fl])+struct.pack('<qII',gran,1,seq)+b'\0\0\0\0'+bytes([len(lac)])+lac; c=0
    for x in h+pk: c=((c<<8)&0xffffffff)^T[(c>>24)^x]
    return h[:22]+struct.pack('<I',c)+h[26:]+pk
RATE={1:8000,2:11000,3:11025,4:16000,5:22050,6:24000,7:32000,8:44100,9:48000}
def bank(path):
    b=open(path,'rb').read(); _,n,sh,nt,ds,mode=struct.unpack_from('<6I',b,4); p=60; S=[]
    for i in range(n):
        q=struct.unpack_from('<Q',b,p)[0]; p+=8; more=q&1; e={'rate':RATE[q>>1&15],'ch':(q>>5&1)+1,'off':(q>>6&0xfffffff)*16,'n':q>>34}
        while more:
            x=struct.unpack_from('<I',b,p)[0]; p+=4; more=x&1; s=x>>1&0xffffff; t=x>>25
            if t==11: e['crc']=struct.unpack_from('<I',b,p)[0]
            if t==1: e['ch']=b[p]
            if t==2: e['rate']=struct.unpack_from('<I',b,p)[0]
            p+=s
        S.append(e)
    nb=60+sh; data=nb+nt
    for i,e in enumerate(S):
        o=nb+struct.unpack_from('<I',b,nb+4*i)[0]; e['name']=b[o:b.index(b'\0',o)].decode(); e['raw']=b[data+e['off']:data+(S[i+1]['off'] if i+1<n else ds)]
    return S
def ogg(e,setup):
    d=e['raw']; P=[];i=0
    while i+2<=len(d):
        s=struct.unpack_from('<H',d,i)[0]
        if not s or i+2+s>len(d): break
        P.append(d[i+2:i+2+s]); i+=2+s
    idh=b'\x01vorbis'+struct.pack('<IBIiiiBB',0,e['ch'],e['rate'],0,0,0,0xb8,1); com=b'\x03vorbis'+struct.pack('<I',1)+b'x'+struct.pack('<I',0)+b'\1'
    o=page(idh,0,0,2)+page(com,1,0,0)+page(setup,2,0,0)
    for k,x in enumerate(P): o+=page(x,k+3,min(e['n'],1024*(k+1)) if k+1==len(P) else -1,4 if k+1==len(P) else 0)
    return o
def wav(e,path):
    for s in setups(e['crc']):
        r=subprocess.run(['ffmpeg','-v','error','-y','-i','-','-ac','1','-ar','22050',path],input=ogg(e,s),capture_output=True)
        if not r.stderr: return True
    print(e['name'],'FAIL',len(setups(e['crc'])),r.stderr[:200] if setups(e['crc']) else ''); return False
