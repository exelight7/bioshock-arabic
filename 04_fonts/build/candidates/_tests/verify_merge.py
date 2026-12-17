# compare: TTF glyph filled nonzero (truth) vs injected SWF glyph filled even-odd (what gameswf/preview do)
import sys, importlib.util, cairo
spec=importlib.util.spec_from_file_location('sfi','tools/swf_font_inject.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
swfp, ttf, ttfb, names = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split('|')
swf=m.SWF(open(swfp,'rb').read()); reg=m.ttf_loader(ttf); bold=m.ttf_loader(ttfb) if ttfb!='-' else None
def render(cont, rule, bb, px):
    W=int((bb[1]-bb[0])*px)+4; H=int((bb[3]-bb[2])*px)+4
    s=cairo.ImageSurface(cairo.FORMAT_A8,W,H); c=cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_NONE)
    c.translate(2-bb[0]*px,2-bb[2]*px); c.scale(px,px)
    for st,segs in cont:
        c.move_to(*st); cur=st
        for ctl,e in segs:
            if ctl: c.curve_to(cur[0]+2/3*(ctl[0]-cur[0]),cur[1]+2/3*(ctl[1]-cur[1]),e[0]+2/3*(ctl[0]-e[0]),e[1]+2/3*(ctl[1]-e[1]),*e)
            else: c.line_to(*e)
            cur=e
        c.close_path()
    c.set_fill_rule(rule); c.fill(); s.flush()
    return bytes(s.get_data())
for t,f in m.fonts_of(swf):
    if f.empty or f.name.strip() not in names: continue
    src=bold if (bold and f.flags&1) else reg
    cap,_,_=f.reference(); alef=src(0x627)
    s=cap/max(p[1] for c in alef[0] for p in [c[0]]+[e for _,e in c[1]])
    px=200/1024 if f.tag==48 else 200/20480
    worst=[]; holes_before=0
    for i,code in enumerate(f.codes):
        if not (0x600<=code<=0x6ff or 0xfb50<=code<=0xfeff): continue
        orig=m.to_swf(src(code)[0],s,False); new=m.decode_shape(f.shapes[i])[0]
        if not orig: continue
        bb=m.bbox(orig)
        a=render(orig,cairo.FILL_RULE_WINDING,bb,px); b=render(new,cairo.FILL_RULE_EVEN_ODD,bb,px); e0=render(orig,cairo.FILL_RULE_EVEN_ODD,bb,px)
        on=sum(1 for x in a if x); d=sum(1 for x,y in zip(a,b) if bool(x)!=bool(y)); d0=sum(1 for x,y in zip(a,e0) if bool(x)!=bool(y))
        if d0>0.01*on: holes_before+=1
        worst.append((d/max(on,1),'%04X'%code,d))
    worst.sort(reverse=True)
    print(swfp.split('/')[-1],f.name,'bold' if f.flags&1 else 'reg','| glyphs with >1%% even-odd holes before fix: %d | after fix worst pixel diff:'%holes_before, [(f'{r:.4f}',c,d) for r,c,d in worst[:3]])
