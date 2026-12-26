"""The labelled section: what Boom publishes in white, what I guessed in orange with a question mark.   section.py STRIP.png OUT.png [x0 x1 y0]"""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
from PIL import Image,ImageDraw
from finish import font
INK=(14,16,19);WHITE=(247,249,251);SOFT=(188,196,205);ORANGE=(255,158,88);W,H=2400,1350
x0,x1,y0=map(float,sys.argv[3:6]) if len(sys.argv)>5 else (-0.30,5.86,-1.12)
im=Image.new('RGB',(W,H),INK);s=Image.open(sys.argv[1]).convert('RGB');w=2330;k=w/(x1-x0);h=round(s.height*w/s.width);ox,oy=35,322;im.paste(s.resize((w,h),Image.LANCZOS),(ox,oy));d=ImageDraw.Draw(im,'RGBA')
X=lambda x:ox+(x-x0)*k;Y=lambda y:oy+h-(y-y0)*k
f1,f2,f3,f4=font(58,2),font(33,5),font(35,2),font(31,5)
d.text((60,72),'My CAD model of Superpower, cut along the shafts',font=f1,fill=WHITE,anchor='lm')
x=62
for t,c in (('White: published by Boom.  ',WHITE),('Orange: my guess, please correct me.',ORANGE)): d.text((x,132),t,font=f2,fill=c,anchor='lm');x+=d.textlength(t,font=f2)
def label(tx,ty,name,known,guess,to,up=True):
    """name, then the published line, then the guess. The line under (or over) the text runs to the part"""
    rows=[(name,f3,WHITE)]+([(known,f4,WHITE)] if known else [])+[(g,f4,ORANGE) for g in guess];n=len(rows);hh=42;top=ty-n*hh if up else ty+14
    wid=max(d.textlength(t,font=f) for t,f,_ in rows);px,py=X(to[0]),Y(to[1]);near=min(max(px,tx),tx+wid)
    d.line([tx,ty,tx+wid,ty],fill=(*SOFT,150),width=2);d.line([near,ty,px,py],fill=(*SOFT,150),width=2);d.ellipse([px-6,py-6,px+6,py+6],fill=WHITE)
    for i,(t,f,c) in enumerate(rows): d.text((tx,top+i*hh+hh/2-4),t,font=f,fill=c,anchor='lm')
label(62,338,'Low-pressure compressor','4 stages',['162 blades?  6,400 rpm?'],(.548,.50))
label(528,338,'High-pressure compressor','6 stages',['358 blades?  10,500 rpm?'],(1.527,.355))
label(1000,338,'Burner','',['one ring, 16 fuel nozzles?'],(1.985,.43))
label(1425,338,'Power turbine','3 stages on a shaft of their own',['236 blades?  3,600 rpm?'],(3.30,.60))
low=1172
label(62,low,'Bearings','',['7 of them, in these places?'],(.880,-.118),False)
label(560,low,'High-pressure turbine','1 stage',['68 blades?'],(2.33,-.40),False)
label(990,low,'Low-pressure turbine','one stage fewer than Symphony',['2 stages?  190 blades?'],(2.62,-.40),False)
label(1560,low,'Output shaft to the generator','',['215 mm thick?'],(4.9,-.107),False)
for z,r in ((.084,.103),(.880,.118),(1.172,.122),(2.398,.083),(2.730,.100),(3.543,.145),(3.700,.134)):
    for q in (1,-1): e=17;d.ellipse([X(z)-e,Y(q*r)-e,X(z)+e,Y(q*r)+e],outline=ORANGE,width=4)
yy=oy+h-6
a,b=X(-.19),X(5.74);yy=1140;d.line([a,yy,b,yy],fill=(*ORANGE,220),width=2)
for q,s_ in ((a,1),(b,-1)): d.line([q,yy-14,q,yy+14],fill=(*ORANGE,220),width=2);d.polygon([(q,yy),(q+16*s_,yy-6),(q+16*s_,yy+6)],fill=ORANGE)
t='5.93 m long?';m=X(4.05);wd=d.textlength(t,font=f4);d.rectangle([m-wd/2-14,yy-22,m+wd/2+14,yy+22],fill=INK);d.text((m,yy-2),t,font=f4,fill=ORANGE,anchor='mm')
d.text((W-60,H-32),'Independent CAD study from public pictures and data. Not affiliated with Boom Supersonic.',font=font(25,5),fill=SOFT,anchor='rm')
im.save(sys.argv[2],optimize=True);print(sys.argv[2],im.size,'picture height',h,'ends at',oy+h)
