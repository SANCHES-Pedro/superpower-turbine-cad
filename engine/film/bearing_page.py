"""Puts title, labels, close-up and the two charts round the rendered pictures of the bearing clip.
bearing_page.py RESULT.json PLAN.json PICTURES_DIR OUT_DIR [FRAMES]"""
import sys,os,json,glob
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W,H,TOP=1080,1350,880;S=2                                   # charts and text are drawn twice as large and scaled down
BG=(13,15,18);INK=(239,239,239);SOFT=(172,174,178);GRID=(44,47,52);NEW=(57,135,229);OLD=(176,175,170);OIL=(255,166,64);RED=(226,58,50)
F=lambda n,b=False:ImageFont.truetype('/System/Library/Fonts/HelveticaNeue.ttc',int(n*S),index=1 if b else 0)
X0,X1=112,1048;RMAX=4800.
sx=lambda n:X0+(X1-X0)*np.asarray(n)/RMAX
C0,C1,HZ=1072,918,80.                                       # Campbell diagram: bottom, top, highest frequency
V0,V1,UM=1288,1128,120.                                     # vibration: bottom, top, highest value
cy=lambda f:C0-(C0-C1)*np.asarray(f)/HZ
vy=lambda u:V0-(V0-V1)*np.asarray(u)/UM
def line(d,x,y,c,w): d.line([(float(a)*S,float(b)*S) for a,b in zip(x,y)],fill=c,width=int(w*S),joint='curve')
def text(d,x,y,t,f,c=INK,a='ls',halo=0): d.text((x*S,y*S),t,font=f,fill=c,anchor=a,stroke_width=halo*S,stroke_fill=BG)
def dot(d,x,y,r,c,ring=BG): d.ellipse([(x-r-2)*S,(y-r-2)*S,(x+r+2)*S,(y+r+2)*S],fill=ring);d.ellipse([(x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S],fill=c)
def named(d,x,y,t,f,c,side='l'):
    """a name with a dot in the colour of its line"""
    w=d.textlength(t,f)/S;x0=x if side=='l' else x-w-20;d.ellipse([x0*S,(y-15)*S,(x0+12)*S,(y-3)*S],fill=c,outline=BG,width=0);text(d,x0+20,y,t,f,halo=4)
def first(R,nm,k=0):
    """first bending mode over the speed: frequency (k=0) or damping ratio (k=1)"""
    z,q=R[nm]['camp'];return np.array(z),np.array([min((abs(a-38),a,b) for a,b in f if a>5)[1+k] for f in q])
def base(R):
    """everything in the charts that does not move"""
    im=Image.new('RGB',(W*S,H*S),BG);d=ImageDraw.Draw(im);f=F(25);fs=F(23)
    for n in (0,1000,2000,3000,4000): x=float(sx(n));d.line([(x*S,C1*S),(x*S,C0*S)],fill=GRID,width=S);d.line([(x*S,V1*S),(x*S,V0*S)],fill=GRID,width=S);text(d,x,V0+28,f'{n:,}',fs,SOFT,'ms')
    text(d,X1,V0+28,'rpm',fs,SOFT,'rs')
    for v in (0,40,80): text(d,X0-14,float(cy(v)),str(v),fs,SOFT,'rm');d.line([(X0*S,float(cy(v))*S),(X1*S,float(cy(v))*S)],fill=GRID,width=S)
    for v in (0,50,100): text(d,X0-14,float(vy(v)),str(v),fs,SOFT,'rm');d.line([(X0*S,float(vy(v))*S),(X1*S,float(vy(v))*S)],fill=GRID,width=S)
    text(d,X0,C1-12,'Campbell diagram: first bending frequency of the shaft, Hz',F(26,True));text(d,X0,V1-12,'Vibration at mid-shaft, µm (0.001 mm)',F(26,True))
    n=np.array([0,RMAX]);line(d,sx(n),cy(n/60),SOFT,2)
    for nm,c in (('before',OLD),('after',NEW)): z,q=first(R,nm);k=z<=RMAX;line(d,sx(z[k]),cy(q[k]),c,3.5)
    x=np.array(R['x']);k=x<=RMAX;line(d,sx(x[k]),vy(np.array(R['before']['mid'])[k]),OLD,3.5);return im
def cross(R,nm): z,q=first(R,nm);n=np.linspace(500,4000,3501);g=np.interp(n,z,q)-n/60;i=np.where((g[:-1]>0)&(g[1:]<=0))[0][0];return n[i],n[i]/60
def ease(x): x=min(max(x,0),1);return x*x*(3-2*x)
def label(d,x,y,t,sub,at,c=INK,side='l'):
    """a name with a thin line to the part"""
    f=F(29,True);g=F(25);w=max(d.textlength(t,f),d.textlength(sub,g) if sub else 0)/S;h=66 if sub else 38;x0=x if side=='l' else x-w
    d.rounded_rectangle([(x0-14)*S,(y-32)*S,(x0+w+14)*S,(y-32+h+8)*S],radius=9*S,fill=(10,12,15,205));e=(x0+w+14,y-32+(h+8)/2) if side=='l' else (x0-14,y-32+(h+8)/2)
    d.line([(e[0]*S,e[1]*S),(at[0]*S,at[1]*S)],fill=(*c,255),width=int(2.2*S));d.ellipse([(at[0]-6)*S,(at[1]-6)*S,(at[0]+6)*S,(at[1]+6)*S],fill=(*c,255),outline=(10,12,15,255),width=2*S)
    text(d,x0,y,t,f,(*INK,255));sub and text(d,x0,y+30,sub,g,(*SOFT,255))
def page(i,R,P,pic,close,an,B):
    im=B.copy();top=pic.convert('RGB').resize((W*S,TOP*S),Image.LANCZOS)
    a=np.asarray(top).astype(np.float32);y=np.linspace(0,TOP,TOP*S);m=(1-.80*np.clip(1-y/190,0,1)**.8)*np.clip((TOP-y)/70,0,1)**.7;a=a*m[:,None,None]+np.array(BG)*(1-m[:,None,None]);im.paste(Image.fromarray(a.astype(np.uint8)),(0,0))
    ov=Image.new('RGBA',im.size,(0,0,0,0));d=ImageDraw.Draw(ov);n=P['rpm'][i];t=i/P['fps']
    # close-up of the oil film
    cx,cy0,r=196,356,150;fx,fy=an['film'];d.line([((cx+r*.86)*S,(cy0+r*.5)*S),(fx*S,fy*S)],fill=(*OIL,255),width=int(2.4*S));d.ellipse([(fx-24)*S,(fy-15)*S,(fx+24)*S,(fy+15)*S],outline=(*OIL,255),width=int(2.4*S))
    k=close.convert('RGB').resize((2*r*S,2*r*S),Image.LANCZOS);ms=Image.new('L',k.size,0);ImageDraw.Draw(ms).ellipse([0,0,k.size[0]-1,k.size[1]-1],fill=255);ov.paste(k,((cx-r)*S,(cy0-r)*S),ms);d.ellipse([(cx-r-2)*S,(cy0-r-2)*S,(cx+r+2)*S,(cy0+r+2)*S],outline=(*OIL,255),width=4*S)
    d.rounded_rectangle([(cx-126)*S,(cy0+r-22)*S,(cx+126)*S,(cy0+r+54)*S],radius=9*S,fill=(10,12,15,225));text(d,cx,cy0+r+10,'Oil film',F(29,True),(*INK,255),'ms');text(d,cx,cy0+r+40,'0.15 mm, the damper',F(23),(*SOFT,255),'ms')
    label(d,1050,590,'Spring cage',f"24 bars, {R['cage']:.0f} kN/mm",an['cage2'],NEW,'r');label(d,1050,262,'Ribbed housing','load path to 8 struts',an['housing'],RED,'r');label(d,30,742,'Roller bearing','',an['bearing'],INK,'l')
    text(d,36,66,'New rear bearing support',F(50,True),(*INK,255));text(d,36,110,'A spring and an oil film damp the first Campbell crossing',F(31),(210,212,216,255))
    im.paste(ov,(0,0),ov);d=ImageDraw.Draw(im)
    # moving part of the charts
    x=np.array(R['x']);y=np.array(R['after']['mid']);k=x<n;xx=np.r_[x[k],n];yy=np.r_[y[k],np.interp(n,x,y)];line(d,sx(xx),vy(yy),NEW,5);px=float(sx(n))
    d.line([(px*S,C1*S),(px*S,C0*S)],fill=INK,width=2*S);d.line([(px*S,V1*S),(px*S,V0*S)],fill=INK,width=2*S)
    text(d,float(sx(1120)),float(cy(5)),'1x shaft speed',F(25),SOFT,halo=4)
    for nm,c in (('before',OLD),('after',NEW)):
        a,b=cross(R,nm);pc=100*np.interp(a,*first(R,nm,1));dot(d,float(sx(a)),float(cy(b)),7,c)
        if nm=='before' or n>a:
            if nm=='before': named(d,float(sx(a))-22,float(cy(b))-22,f'rigid seat: {pc:.0f} % damping',F(25),c,'r')
            else: named(d,float(sx(a))+34,float(cy(b))+32,f'spring + oil: {pc:.0f} % damping',F(25,True),c)
    a,b=R['before']['peak'];
    named(d,float(sx(a))+20,float(vy(b))+22,f'rigid seat: {b:.0f} µm',F(27),OLD)
    a2,b2=R['after']['peak']
    if n>2900: named(d,float(sx(3170)),float(vy(b2))-26,f'spring + oil: {b2:.0f} µm',F(27,True),NEW)
    dot(d,px,float(vy(np.interp(n,x,y))),7,NEW);dot(d,px,float(cy(n/60)),7,INK)
    text(d,W/2,H-10,'Own calculation with estimated speeds. Motion x900, oil gap x43, slowed down.',F(21),SOFT,'ms');return im.resize((W,H),Image.LANCZOS)
if __name__=='__main__':
    R=json.load(open(sys.argv[1]));P=json.load(open(sys.argv[2]));D,O=sys.argv[3],sys.argv[4];os.makedirs(O,exist_ok=True);an={}
    for f in glob.glob(os.path.join(D,'anchors_*.json')): an.update(json.load(open(f)))
    fr=[int(q) for q in sys.argv[5].split(',')] if len(sys.argv)>5 and ':' not in sys.argv[5] else list(range(*map(int,sys.argv[5].split(':')))) if len(sys.argv)>5 else range(len(P['rpm']));B=base(R)
    for i in fr: page(i,R,P,Image.open(f'{D}/b_{i:04d}.png'),Image.open(f'{D}/c_{i:04d}.png'),an[str(i)],B).save(f'{O}/p_{i:04d}.png')
