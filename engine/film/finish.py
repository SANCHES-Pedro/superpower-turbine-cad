"""Adds captions, the read-out, a light vignette and fine grain, then writes the MP4.
   finish.py FRAMES_DIR OUT.mp4 [--sound sound.wav] [--height 1080] [--crf 18] [--still N out.png]"""
import sys,os,subprocess,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
from clock import *
AV='/System/Library/Fonts/Avenir Next.ttc'
def font(size,idx): return ImageFont.truetype(AV,size,index=idx)      # 0 bold, 2 demi, 5 medium, 7 regular, 10 ultralight
def spaced(d,xy,text,f,fill,track):
    x,y=xy
    for ch in text: d.text((x,y),ch,font=f,fill=fill);x+=d.textlength(ch,font=f)+track
    return x
def io(t,a,b,i=0.45,o=0.35): return float(sm((t-a)/i)*(1-sm((t-b+o)/o)))
class Finish:
    def __init__(s,W,H):
        s.W,s.H=W,H;k=s.k=H/1080;s.fh=font(round(30*k),2);s.fs=font(round(29*k),5);s.fb=font(round(128*k),10);s.fu=font(round(44*k),7);s.fl=font(round(21*k),5)
        y,x=np.mgrid[0:H,0:W].astype(np.float32);r=np.hypot(x/W-0.5,(y/H-0.5)*0.9);s.vig=1-0.34*np.clip((r-0.30)/0.42,0,1)**2
        s.pool=np.exp(-(((x-300*k)/(560*k))**2+((y-950*k)/(150*k))**2)**1.25)                 # soft shade behind the captions
        s.pool2=np.exp(-(((x-330*k)/(560*k))**2+((y-930*k)/(190*k))**2)**1.25)                # and behind the read-out
        s.noise=np.random.default_rng(7).normal(0,1,(H+256,W+256)).astype(np.float32)
    def cards(s,t):
        W,H,k=s.W,s.H,s.k;im=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(im);x0=round(104*k);y0=round(904*k);shade=0
        for a,b,h,u in CAPTIONS:
            v=io(t,a,b)
            if v<=0: continue
            shade=max(shade,v);dy=(1-float(sm((t-a)/0.6)))*14*k;d.rectangle([x0-22*k,y0+4*k,x0-22*k+max(1,round(3*k)),y0+4*k+76*k*float(sm((t-a)/0.6))],fill=(255,150,80,int(255*v)))
            spaced(d,(x0,y0-2*k+dy),h,s.fh,(255,255,255,int(250*v)),2.8*k);d.text((x0,y0+42*k+dy),u,font=s.fs,fill=(226,230,235,int(245*v)))
        v=float(sm((t-T_READ)/0.6))
        if v>0:
            p=float(power(t));n=f'{p:.0f}' if p>41.95 or p<0.05 else f'{p:.1f}';y=round(836*k);w=d.textlength(n,font=s.fb)
            d.text((x0-6*k,y),n,font=s.fb,fill=(255,255,255,int(250*v)));d.text((x0+w+16*k,y+82*k),'MW',font=s.fu,fill=(255,170,105,int(250*v)))
            spaced(d,(x0,y+158*k),'POWER AT THE OUTPUT SHAFT',s.fl,(222,226,231,int(238*v)),2.2*k)
        return im,shade,v
    def frame(s,im,f):
        if im.size!=(s.W,s.H): im=im.resize((s.W,s.H),Image.LANCZOS)
        a=np.asarray(im.convert('RGB'),dtype=np.float32);card,v,r=s.cards(f/FPS);m=s.vig
        if v>0: m=m*(1-0.72*v*s.pool)
        if r>0: m=m*(1-0.60*r*s.pool2)
        a=a*m[...,None];q=np.random.default_rng(1000+f);y,x=q.integers(0,256,2);g=s.noise[y:y+s.H,x:x+s.W]*(1.15-0.45*a[...,1]/255);a+=g[...,None]          # fine grain, mostly in the dark: it hides banding
        b=Image.fromarray(np.clip(a+0.5,0,255).astype(np.uint8)).convert('RGBA');b.alpha_composite(card);return b.convert('RGB')
if __name__=='__main__':
    opt=lambda k,d=None:sys.argv[sys.argv.index(k)+1] if k in sys.argv else d
    D,O=sys.argv[1:3];snd=opt('--sound');fr=sorted(x for x in os.listdir(D) if x.startswith('f_') and x.endswith('.png') and '.tmp' not in x);ids=[int(x[2:7]) for x in fr];st=min(b-a for a,b in zip(ids,ids[1:])) if len(ids)>1 else 1
    W,H=Image.open(os.path.join(D,fr[0])).size;h=int(opt('--height',H));W,H=round(W*h/H/2)*2,h;F=Finish(W,H);one=lambda n:F.frame(Image.open(os.path.join(D,f'f_{n:05d}.png')),n)
    if '--still' in sys.argv: n=int(opt('--still'));one(n).save(O);sys.exit()
    tag='setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
    q=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',f'{FPS/st}','-i','-']+(['-i',snd] if snd else [])
    q+=['-vf',f'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,{tag}','-c:v','libx264','-preset','slow','-crf',opt('--crf','18'),'-profile:v','high','-x264-params','aq-mode=3','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv']
    q+=(['-c:a','aac','-b:a','192k','-ar','48000'] if snd else [])+['-t',f'{len(ids)*st/FPS}','-movflags','+faststart',O]
    from concurrent.futures import ThreadPoolExecutor
    P=subprocess.Popen(q,stdin=subprocess.PIPE)
    with ThreadPoolExecutor(4) as ex:
        for i in range(0,len(fr),16):
            for im in ex.map(lambda n:one(n).tobytes(),ids[i:i+16]): P.stdin.write(im)
    P.stdin.close();print('encode exit',P.wait(),O,len(ids),'frames',round(os.path.getsize(O)/1e6,1),'MB')
