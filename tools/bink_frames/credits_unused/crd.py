import numpy as np,subprocess,os
D='/tmp/claude-1000/s/042814241582/scratchpad/bink'; W=os.path.expanduser('~/.cache/bioshock_ar_tmp/last'); B="/home/kaito/.local/share/Steam/steamapps/common/BioShock Remastered/ContentBaked/pc/BinkMovies/"
def frames(which):
    """every frame of a credits film as bgr, without storing it"""
    if which=='26': p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-i',B+'Credits_2026.bik','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE,bufsize=1<<24); s=p.stdout; n=3
    else:
        z=lambda f:'Z:'+(W+'/'+f).replace('/','\\'); F=f'{W}/cr{os.getpid()}.fifo'; os.mkfifo(F); e={k:v for k,v in os.environ.items() if k not in('DISPLAY','WAYLAND_DISPLAY','GOTO')}
        p=subprocess.Popen(['wine','b.exe'],cwd=D,env=dict(e,WINEPREFIX=D+'/pfx',WINEDEBUG='-all',WINEDLLOVERRIDES='mscoree=;mshtml=;winemenubuilder.exe=',IN=z('cr.bik'),OUT=z(os.path.basename(F)),STEP='1'),stdout=subprocess.DEVNULL); s=open(F,'rb',buffering=1<<24); os.remove(F); n=4
    while len(b:=s.read(1920*1080*n))==1920*1080*n: yield np.frombuffer(b,np.uint8).reshape(1080,1920,n)[:,:,:3]
    p.wait()
