"""One blade as code, as a solid, as a stage, as part of the engine. The code is read from the source file, unedited.   codepic.py MODEL.glb MODEL.bin.gz OUT.png"""
import sys,os,io,re,json,struct
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);sys.path.insert(0,os.path.join(HERE,'..','viewer'));sys.dont_write_bytecode=True
from PIL import Image,ImageDraw,ImageFont
from finish import font
from shots import Studio,film
INK=(14,16,19);WHITE=(247,249,251);SOFT=(188,196,205);ORANGE=(255,158,88);BLUE=(120,192,244);W,H=2400,1350;BG=[.00117,.00157,.00229]
glb,data,out=sys.argv[1:4]
b=open(glb,'rb').read(20);n=struct.unpack('<I',b[12:16])[0];f=open(glb,'rb');f.seek(20);g=json.loads(f.read(n));mesh={}
for r in g['scenes'][0]['nodes']:
    for i in g['nodes'][r]['children']: mesh.setdefault(g['nodes'][i]['name'].split('.')[0],set()).add(g['nodes'][i]['mesh'])
st=Studio(data)
def only(name=None,one=None):
    k=sorted(mesh[name]) if name else [];st.p.evaluate("([k,c])=>{R.all=R.all||R.meshes;R.meshes=k.length?R.all.filter((m,i)=>k.includes(i)).map(m=>c===null?m:{...m,ni:1,i0:m.i0+c}):R.all}",[k,one])
# the copy that stands upright at the top of the ring
import math
nod=[g['nodes'][i] for r in g['scenes'][0]['nodes'] for i in g['nodes'][r]['children'] if g['nodes'][i]['name'].split('.')[0]=='lpc_r1'];ac=g['accessors'][g['meshes'][nod[0]['mesh']]['primitives'][0]['attributes']['POSITION']];c=[(p+q)/2 for p,q in zip(ac['min'],ac['max'])];base=math.atan2(c[2],c[1])
up=min(range(len(nod)),key=lambda i:abs(math.remainder(base+2*math.atan2(nod[i].get('rotation',[0,0,0,1])[0],nod[i].get('rotation',[0,0,0,1])[3]),2*math.pi)));print(len(nod),'blades, upright one: number',up,' centre',[round(x,3) for x in c])
pic=lambda **o:Image.open(io.BytesIO(st.shot(**o))).convert('RGB');w,h=748,560
cam=dict(floor=False,bg=BG,n=64,w=w,h=h);one=lambda e,t,x:dict(eye=[e],tgt=[t],tx=[x])
only('lpc_r1',up);A=pic(**cam,**one([-.62,.588,-.55],[.205,.440,0],.196),wire=[.60,.9,.8])
only('lpc_r1');B=pic(**cam,**one([-1.75,.25,1.15],[.205,-.115,0],.455),wire=[.22,.6,.55])
only();C=pic(**cam,**one([2.70-8.6*math.sin(.42)*.985,1.42,8.6*math.cos(.42)*.985],[2.86,-.40,0],.375),pan=[[None]*5],wire=[.12,.45,.55]);st.close()
im=Image.new('RGB',(W,H),INK);d=ImageDraw.Draw(im)
d.text((60,72),'Every part of my model is a function like this one',font=font(58,2),fill=WHITE,anchor='lm')
d.text((62,132),'A blade of the low-pressure compressor, code as it is in the file. Independent study, not affiliated with Boom Supersonic.',font=font(31,5),fill=SOFT,anchor='lm')
# the code, straight from the file
src=open(os.path.join(HERE,'..','lpc','lpc.gsl')).read();i=src.index('rotorBlade(i) {');code=src[i:src.index('\n}',i)+2].split('\n');mono=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',35);cw=mono.getlength('0');y=214;d.rounded_rectangle([60,178,W-60,178+len(code)*49+44],16,fill=(23,26,31))
for ln in code:
    x=92
    for t in re.findall(r'//.*|[A-Za-z_]\w*(?:\.\w+)*|\d+(?:\.\d+)?|\s+|.',ln):
        after=ln[round((x-92)/cw)+len(t):].lstrip()[:1];c=SOFT if t.startswith('//') else (255,186,110) if t[0].isdigit() else BLUE if t[0].isalpha() and after=='(' else (214,160,240) if t=='return' else (232,236,240);d.text((x,y+10),t,font=mono,fill=c,anchor='lm');x+=cw*len(t)
    y+=49
top=y+58
for k,(p,a,s) in enumerate(((A,'1 blade','what this function makes'),(B,'33 copies','the first compressor stage'),(C,'7,393 solids','the whole engine, here with the casing open'))):
    x=60+k*(w+18);im.paste(p,(x,top));d.text((x+20,H-92),a,font=font(37,2),fill=WHITE,anchor='lm');d.text((x+20,H-46),s,font=font(29,5),fill=SOFT,anchor='lm')
im.save(out,optimize=True);print(out,len(code),'lines of code, longest',max(map(len,code)),'characters, pictures start at',top)
