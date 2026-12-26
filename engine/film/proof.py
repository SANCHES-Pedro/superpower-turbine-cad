"""The proof clip, 1080 x 1350: the film above, the 3D model it was rendered from below, then a cut through the whole engine.
   proof.py mesh|scan DATA.bin.gz OUTDIR [first:last:step]    proof.py strip DATA.bin.gz OUT.png    proof.py compose FILM_DIR MESH_DIR SCAN_DIR STRIP.png OUT.mp4 [--sound s.wav] [--still seconds out.png]"""
import sys,os,io,time,subprocess
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);sys.path.insert(0,os.path.join(HERE,'..','viewer'));sys.dont_write_bytecode=True
from scipy.interpolate import PchipInterpolator as Curve
import clock as C
from clock import sm,FPS
T_SCAN=26.0;SCAN=10.2;CARD=3.8;TOTAL=T_SCAN+SCAN+CARD;W,H=1080,1350;VH=608;SW,SH=1080,1040
# where the cut is at which moment (seconds, metres from the first compressor case), and how wide the picture is
CUT=Curve([0,0.75,1.0,2.7,3.25,5.75,6.55,7.75,8.15,9.45,10.2],[-0.24,0.10,0.16,0.80,1.25,1.78,2.21,2.67,3.04,3.50,5.05])
WIDE=Curve([-0.3,0.80,1.22,1.80,2.25,2.70,3.02,3.50,5.1],[0.86,0.85,0.64,0.63,0.66,0.72,0.98,1.05,1.12])
ROW={'Low-pressure compressor':[.205,.385,.548,.698],'High-pressure compressor':[1.318,1.436,1.527,1.604,1.672,1.733],'High-pressure turbine':[2.33],'Low-pressure turbine':[2.50,2.62],'Power turbine':[3.15,3.295,3.45]}
ZONE=[(-9,.13,'Inlet'),(.13,.83,'Low-pressure compressor'),(.83,1.24,'Duct between the compressors'),(1.24,1.81,'High-pressure compressor'),(1.81,2.235,'Burner'),(2.235,2.40,'High-pressure turbine'),(2.40,2.69,'Low-pressure turbine'),(2.69,3.045,'Duct to the power turbine'),(3.045,3.53,'Power turbine'),(3.53,9,'Exhaust')]
def where(x):
    n=next(z[2] for z in ZONE if z[0]<=x<z[1]);r=ROW.get(n)
    if not r or len(r)==1: return n,'1 stage' if r else ''
    return n,f'stage {1+sum(x>(a+b)/2+0.012 for a,b in zip(r,r[1:]))} of {len(r)}'
def scan_args(i,w=SW,h=SH,n=26):
    from shots import across
    t=i/FPS;x=float(CUT(min(t,SCAN)));return across(x,w,h,float(WIDE(x)),ang=C.SLOW*t,blur=C.SLOW*0.5/FPS,n=n)
STRIP=(-0.30,5.86,-1.12)                                      # left, right and lower end of the long cut, metres
def shoot(kind,data,out,rng):
    from shots import Studio,film,along
    st=Studio(data)
    if kind=='strip': open(out,'wb').write(st.shot(**along(3240,1160,*STRIP,n=48,bg=[.00117,.00157,.00229])));st.close();return
    os.makedirs(out,exist_ok=True);n=C.N if kind=='mesh' else round((SCAN+0.6)*FPS);q=[int(x) if x else None for x in (rng or '0').split(':')]+[None]*2;a=time.time();k=0
    for i in range(q[0] or 0,min(q[1] or n,n),q[2] or 1):
        f=os.path.join(out,f'f_{i:05d}.png')
        if os.path.exists(f): continue
        b=st.shot(**(film(i/FPS,W,VH) if kind=='mesh' else scan_args(i)));open(f+'.tmp','wb').write(b);os.replace(f+'.tmp',f);k+=1
    print(kind,k,'pictures',round((time.time()-a)/max(k,1),2),'s each');st.close()
if __name__=='__main__' and sys.argv[1] in ('mesh','scan','strip'): shoot(*sys.argv[1:4],sys.argv[4] if len(sys.argv)>4 else None)
# ---------------------------------------------------------------- layout
from PIL import Image,ImageDraw,ImageFont
INK=(14,16,19);WHITE=(247,249,251);SOFT=(196,203,211);ORANGE=(255,158,88);LP,HP,PT=(108,186,240),(246,176,66),(104,208,172)
TEXT=[(-1,3.7,'Real 3D model, no video generator','Every frame above is rendered from the model below'),
 (3.9,7.4,"Boom's Superpower turbine, rebuilt in CAD",'7,603 solids, all code, from public pictures and data'),
 (7.6,11.9,'Same camera, same frame','Watch the panels lift off in both pictures'),
 (12.1,13.95,'Low-pressure compressor','4 stages'),(14.05,15.6,'High-pressure compressor','6 stages'),
 (15.7,17.8,'Burner','The flames are added in the film, the parts are real geometry'),
 (17.9,19.8,'Core turbines','They drive the two compressors'),(19.9,21.4,'Power turbine','3 stages on a shaft of their own'),
 (21.6,25.75,'42 MW, the figure Boom publishes','Shown in slow motion')]
def io_(t,a,b,i=0.3,o=0.22): return float(sm((t-a)/i)*(1-sm((t-b+o)/o)))
class Layout:
    def __init__(s,film,mesh,scan,strip):
        from finish import Finish,font
        s.film,s.mesh,s.scan=film,mesh,scan;s.F=Finish(W,VH);blank=Image.new('RGBA',(W,VH),(0,0,0,0));s.F.cards=lambda t:(blank,0,0)
        s.big=font(41,2);s.sub=font(31,5);s.tag=font(25,2);s.num=font(25,5);s.leg=font(26,5);s.huge=font(62,2);s.mid=font(35,5);s.small=font(26,5)
        a=Image.open(strip).convert('RGB');s.strip=a;y=np.arange(SH)[:,None]/SH;x=np.arange(SW)[None]/SW
        top=np.clip(1-y/0.21,0,1)**1.3*np.clip(1.25-x*0.55,0,1);bot=np.clip((y-0.86)/0.14,0,1)**1.2;s.shade=1-np.clip(0.92*top+0.75*bot,0,0.94)[...,None].astype(np.float32)
    def tagline(s,d,x,y,text,right=None):
        w=d.textlength(text,font=s.tag);d.rounded_rectangle([x,y,x+w+28,y+42],8,fill=(8,9,11,190));d.text((x+14,y+21),text,font=s.tag,fill=WHITE,anchor='lm')
        if right: w=d.textlength('frame 000',font=s.num);d.rounded_rectangle([W-x-w-28,y,W-x,y+42],8,fill=(8,9,11,190));d.text((W-x-w-14,y+21),right,font=s.num,fill=SOFT,anchor='lm')
    def double(s,t):
        f=min(C.N-1,int(round(t*FPS)));im=Image.new('RGB',(W,H),INK);im.paste(s.F.frame(Image.open(f'{s.film}/f_{f:05d}.png'),f),(0,0));im.paste(Image.open(f'{s.mesh}/f_{f:05d}.png').convert('RGB'),(0,H-VH));o=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(o)
        s.tagline(d,22,20,'THE FILM',f'frame {f:03d}');s.tagline(d,22,H-VH+20,'THE 3D MODEL',f'frame {f:03d}')
        for a,b,h,u in TEXT:
            v=io_(t,a,b)
            if v>0: d.rectangle([36,VH+25,40,VH+109],fill=(*ORANGE,int(255*v)));d.text((62,VH+47),h,font=s.big,fill=(*WHITE,int(255*v)),anchor='lm');d.text((62,VH+93),u,font=s.sub,fill=(*SOFT,int(255*v)),anchor='lm')
        v=float(sm((t-9.6)/0.5));x=24;y=H-38
        if v>0:
            for c,k in ((LP,'low-pressure shaft'),(HP,'high-pressure shaft'),(PT,'power turbine shaft')): d.ellipse([x,y-9,x+18,y+9],fill=(*c,int(255*v)));d.text((x+27,y),k,font=s.leg,fill=(*WHITE,int(245*v)),anchor='lm',stroke_width=3,stroke_fill=(16,18,21,int(200*v)));x+=62+d.textlength(k,font=s.leg)
        im.paste(o,(0,0),o);return im
    def cut(s,t):
        """t seconds after the cut starts; from SCAN on the end card comes in"""
        im=Image.new('RGB',(W,H),INK);i=int(round(t*FPS));go=float(sm((t-SCAN+0.05)/0.75));x=float(CUT(min(t,SCAN)))
        if go<1: a=np.asarray(Image.open(f'{s.scan}/{min(s.frames,key=lambda q:abs(int(q[2:7])-i))}').convert('RGB'),np.float32)*s.shade;a=a*(1-go)+np.array(INK)*go;im.paste(Image.fromarray(a.astype(np.uint8)),(0,0))
        # the long cut: at the bottom while the cut travels, in the middle on the end card
        w0,w1=1000,1080;w=w0+(w1-w0)*go;k=w/s.strip.width;h=s.strip.height*k;x0=(W-w)/2;y0=(1050+(452-1050)*go);q=s.strip.resize((round(w),round(h)),Image.LANCZOS)
        if go<1: q=q.crop((0,round(h*0.03),q.width,round(h*0.86)));
        im.paste(q,(round(x0),round(y0)));o=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(o)
        if go<1:
            v=1-float(sm(go/0.4));X=x0+(x-STRIP[0])/(STRIP[1]-STRIP[0])*w;d.rectangle([x0,y0,max(x0,X),y0+q.height],fill=(14,16,19,int(150*v)));d.rectangle([X-2,y0-10,X+2,y0+q.height+4],fill=(*ORANGE,int(255*v)))
            d.text((36,58),'A cut through the whole engine',font=s.big,fill=(*WHITE,int(255*v)),anchor='lm');d.text((36,104),'front to back, straight from the 3D model',font=s.sub,fill=(*SOFT,int(255*v)),anchor='lm')
            a,b=where(x);d.text((36,SH-34),a,font=s.big,fill=(*WHITE,int(255*v)),anchor='lm');d.text((48+d.textlength(a,font=s.big),SH-31),b,font=s.sub,fill=(*ORANGE,int(255*v)),anchor='lm');d.text((W-36,SH-32),f'{max(0,(x+0.19)):.2f} m from the front',font=s.sub,fill=(*SOFT,int(255*v)),anchor='rm')
        if t>SCAN+0.35:
            v=lambda a:int(255*float(sm((t-SCAN-a)/0.45)));m=W/2
            d.text((m,160),'7,603 solids. 1,014 rotor blades.',font=s.big,fill=(*WHITE,v(.35)),anchor='mm');d.text((m,216),'Every part is code.',font=s.big,fill=(*WHITE,v(.5)),anchor='mm')
            d.text((m,322),'The outside is measured from public pictures.',font=s.mid,fill=(*SOFT,v(.7)),anchor='mm');d.text((m,372),'The inside is my estimate.',font=s.mid,fill=(*SOFT,v(.85)),anchor='mm')
            d.text((m,970),'Boom engineers,',font=s.huge,fill=(*ORANGE,v(1.2)),anchor='mm');d.text((m,1046),'what did I get wrong?',font=s.huge,fill=(*ORANGE,v(1.35)),anchor='mm')
            d.text((m,1284),'Independent study, not affiliated with Boom Supersonic',font=s.small,fill=(*SOFT,v(.7)),anchor='mm')
        im.paste(o,(0,0),o);return im
    def frame(s,i):
        t=i/FPS
        if t<T_SCAN-0.25: return s.double(t)
        if t>=T_SCAN: return s.cut(t-T_SCAN)
        return Image.blend(s.double(t),s.cut(0),float(sm((t-T_SCAN+0.25)/0.25)))
def compose(film,mesh,scan,strip,out,A):
    opt=lambda k,n=1:A[A.index(k)+1:A.index(k)+1+n] if k in A else None
    L=Layout(film,mesh,scan,strip);L.frames=sorted(f for f in os.listdir(scan) if f.endswith('.png'))
    if '--still' in A: t,o=opt('--still',2);L.frame(round(float(t)*FPS)).save(o);return
    a,b=(0,TOTAL) if '--part' not in A else map(float,opt('--part',2));q=range(round(a*FPS),round(b*FPS))
    lost=[f'{d}/f_{i:05d}.png' for d,i in {(mesh,min(i,C.N-1)) for i in q if i<T_SCAN*FPS}|{(scan,min(max(0,i-round(T_SCAN*FPS)),round((SCAN+0.6)*FPS)-1)) for i in q if (T_SCAN-0.25)*FPS<=i<(T_SCAN+SCAN+0.7)*FPS} if not os.path.exists(f'{d}/f_{i:05d}.png')]
    if lost: sys.exit(f'{len(lost)} pictures are missing, for example {sorted(lost)[0]}: nothing written')
    tag='setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709';snd=opt('--sound')
    c=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-']+(['-ss',str(a),'-i',snd[0]] if snd else [])+['-vf',f'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,{tag}','-c:v','libx264','-preset','slow','-crf',(opt('--crf') or ['19'])[0],'-profile:v','high','-x264-params','aq-mode=3','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv']+(['-c:a','aac','-b:a','192k','-ar','48000'] if snd else [])+['-t',f'{len(q)/FPS}','-movflags','+faststart',out]
    from concurrent.futures import ThreadPoolExecutor
    P=subprocess.Popen(c,stdin=subprocess.PIPE);one=lambda i:L.frame(i).tobytes()
    with ThreadPoolExecutor(6) as ex:
        for k in range(0,len(q),24):                          # a second at a time, so that few pictures wait in memory
            for x in ex.map(one,q[k:k+24]): P.stdin.write(x)
    P.stdin.close();print('encode exit',P.wait(),out,len(q),'frames',round(os.path.getsize(out)/1e6,1),'MB')
if __name__=='__main__' and sys.argv[1]=='compose': compose(*sys.argv[2:7],sys.argv[7:])
