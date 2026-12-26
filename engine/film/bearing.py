"""Close-up of the rear low-pressure bearing on its spring cage and oil film, with the calculated whirl made large enough to see.
blender -b -P bearing.py -- PLAN.json OUT_DIR FRAMES SAMPLES [SCALE] [film]      FRAMES: 0,40 or 0:150; film = the close-up of the oil film instead of the whole view"""
import bpy,sys,os,json,math,time
import numpy as np
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);sys.dont_write_bytecode=True
import assembly,look,studio
A=sys.argv[sys.argv.index('--')+1:];PLAN=json.load(open(A[0]));OUT=os.path.abspath(A[1]);os.makedirs(OUT,exist_ok=True);spp=int(A[3]);scale=float(A[4]) if len(A)>4 else 1.0;CLOSE='film' in A
frames=range(*map(int,A[2].split(':'))) if ':' in A[2] else [int(x) for x in A[2].split(',')]
W,H=1080,880;GAPR,BORE,JOURNAL=6.5,132.5,126.0          # oil film as drawn (mm): really 130.15 and 130.00
look.SPEC['cutnew']=((0.004,0.150,0.300),0.0,0.45,0.05,0.0,0.0,0.0);look.SPEC['cutring']=((0.42,0.43,0.45),0.0,0.45,0.05,0.0,0.0,0.0)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;bpy.context.view_layer['heat']=0.0
for p in assembly.PARTS.P:
    if p['name']=='duct_inner': p['cut']='door'          # opened like the support, only for this clip
NEW=('support_cage',)
E,objs=assembly.build(look.Look,include=['lp_shaft5','lpt_arms','lpt2_disc','lpt2_blade','brg_lp_rear','support_','duct_inner','duct_strut'],exclude=NEW)
L=look.Look(E);col=sc.collection
def empty(n): e=bpy.data.objects.new(n,None);col.objects.link(e);return e
RING,ROLL=empty('E_RING'),empty('E_ROLL')
for nme,l in objs.items():
    for o,ang,par in l:
        if par=='LIFT': o.hide_render=True;continue
        if nme=='brg_lp_rear_outer':
            o.parent=RING
            if len(o.data.materials)>1: o.data.materials[1]=L('cutring')
        if nme=='support_cap' and len(o.data.materials)>1: o.data.materials[1]=L('cutring')
        if nme=='brg_lp_rear' and not o.name.startswith('brg_lp_rear.inner'): o.parent=ROLL
def edit(prefix,f):
    """move the points of a part for the drawing: f(r,z) gives the new radius, mm"""
    seen=set()
    for o in bpy.data.objects:
        if o.name.startswith(prefix) and o.type=='MESH' and o.data.name not in seen:
            seen.add(o.data.name);me=o.data;c=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',c);c=c.reshape(-1,3);r=np.hypot(c[:,1],c[:,2])*1e3;k=f(r,c[:,0]*1e3)/np.maximum(r,1e-6);c[:,1]*=k;c[:,2]*=k;me.vertices.foreach_set('co',c.ravel());me.update()
edit('support_housing',lambda r,z:np.where((r<BORE)&(z<2761),BORE,r))
edit('support_seal.carbon',lambda r,z:np.where(r<83.5,r+4.6,r))
# the cage in one piece, so that its bars can bend
def joined(body,change):
    P,N,F=next(b[1:] for b in assembly.read_glb(os.path.join(assembly.ROOT,'parts','support_cage.glb')) if b[0]==body);Ps,Ns,Fs=[],[],[];k=0
    for i in range(24):
        a=7.5+15*i
        if assembly.th_in_door(a) or (CLOSE and not 0<a<90): continue          # the close-up shows only the top
        c,s=math.cos(math.radians(a)),math.sin(math.radians(a));R=np.array([[c,s,0],[-s,c,0],[0,0,1]]);Ps.append(P@R);Ns.append(N@R);Fs.append(F+k);k+=len(P)
    P=np.concatenate(Ps);r=np.hypot(P[:,0],P[:,1]);k=change(r,P[:,2])/r;P[:,0]*=k;P[:,1]*=k;return P,np.concatenate(Ns),np.concatenate(Fs)
def smooth(x): x=np.clip(x,0,1);return x*x*(3-2*x)
def bend(o,w):
    """two shape keys: 1 mm to the side and 1 mm up, times w (0 fixed .. 1 moves with the bearing)"""
    o.shape_key_add(name='Basis',from_mix=False);n=len(o.data.vertices);c=np.empty(n*3,np.float32);o.data.vertices.foreach_get('co',c)
    for i,nm in ((1,'side'),(2,'up')):
        k=o.shape_key_add(name=nm,from_mix=False);d=c.copy();d[i::3]+=1e-3*w;k.data.foreach_set('co',d);k.slider_min=-10;k.slider_max=10
    return o.data.shape_keys.key_blocks
planes=[(1,0),(0.70710678,-0.70710678)]
P,N,F=joined('cage',lambda r,z:r-(130-JOURNAL)*smooth((r-121.0)/3.5)*(1-smooth((z-2752.5)/6)));me=assembly.make_mesh('cage',P,N,F,[L('steel'),L('cutnew')],planes);cage=bpy.data.objects.new('cage',me);col.objects.link(cage)
z=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',z);z=z[0::3]*1e3;Kcage=bend(cage,1-smooth((z-2762)/98))          # a bar with both ends held parallel bends like this
P,N,F=joined('rings',lambda r,z:np.where(r<128,122.5,BORE));m=np.abs(P[:,0])<.02;P[m,0]-=.12;m=np.abs(P[:,0]-P[:,1])<.02;P[m,0]-=.09;P[m,1]+=.09
rings=bpy.data.objects.new('rings',assembly.make_mesh('rings',P,N,F,[L('dark'),L('dark')],planes));col.objects.link(rings)
# the oil film between ring and housing
def film():
    a=np.radians(np.linspace(-135,90,181));zz=(2711.3,2748.7);v=[(q/1e3,-r*math.cos(t)*1e-3*-1,r*math.sin(t)*1e-3) for t in a for r in (JOURNAL,BORE) for q in zz];f=[]
    for i in range(180):
        b=4*i;c=b+4;f+=[(b,b+1,c+1,c),(b+2,c+2,c+3,b+3),(b,c,c+2,b+2),(b+1,b+3,c+3,c+1)]
    f+=[(0,2,3,1),(720,721,723,722)];me=bpy.data.meshes.new('oil');me.from_pydata(v,[],f);me.update();return me
mat=bpy.data.materials.new('oil');mat.use_nodes=True;b=mat.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.50,.11,0,1);b.inputs['Roughness'].default_value=.6;b.inputs['Specular IOR Level'].default_value=0;b.inputs['Emission Color'].default_value=(1.0,.25,0,1);b.inputs['Emission Strength'].default_value=.25      # no mirrored light, it would wash the orange out
me=film();me.materials.append(mat);oil=bpy.data.objects.new('oil',me);col.objects.link(oil);Koil=bend(oil,np.array([1,1,0,0]*181,np.float32))
# light and camera
studio.world((0.030,0.033,0.040),(0.012,0.013,0.016),(0.004,0.004,0.005),1.0)
studio.area('key',(2.2,-2.0,1.5),(2.76,0,.1),1.1,.7,42,(1,.965,.92),120);studio.area('top',(2.9,-.5,1.9),(2.8,0,.1),1.6,.35,34,(1,.985,.96),120)
studio.area('aft',(4.4,-1.2,.5),(2.8,0,.1),.8,.8,26,(.80,.88,1),120);studio.area('rim',(3.1,1.6,1.2),(2.8,0,.15),1.6,.4,40,(.78,.87,1),120);studio.area('low',(2.9,-1.5,-.8),(2.8,0,0),1.4,.3,9,(.8,.88,1),120)
studio.engine_render(int(W*scale),int(H*scale),spp);sc.cycles.adaptive_threshold=.05
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);col.objects.link(co);sc.camera=co;cam.clip_start=.01;cam.lens=85
# second camera: straight at the cut through the oil film
LENS=(340,(2.7420,.1270),.084);cam2=bpy.data.cameras.new('c2');c2=bpy.data.objects.new('c2',cam2);col.objects.link(c2);cam2.type='ORTHO';cam2.ortho_scale=LENS[2];cam2.clip_start=.01;c2.location=(LENS[1][0],-.8,LENS[1][1]);c2.rotation_euler=(math.pi/2,0,0)
ANCHOR=dict(cage=(2.811,0,.1262),cage2=(2.825,.119,.030),film=(2.738,0,.1293),bearing=(2.726,-.0985,.004),housing=(2.790,.045,.215),flange=(2.872,0,.142),shaft=(2.62,0,.0))
if CLOSE: sc.view_settings.exposure-=.55          # lit from the front
info={};n=len(PLAN['rpm'])
for i in sorted(frames,key=lambda i:(i%2,i)):          # every second picture first: half the clip is enough for a first look
    k=i/(n-1);az,el=math.radians(24+7*k),math.radians(13);T=Vector((2.768,0,.108));d=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*1.34;co.location=T+d;co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    # shaft: calculated shift at the bearing, tilt from the points on both sides, and the turn
    zz=PLAN['z'];s=[complex(*v) for v in PLAN['shaft'][i]];at=lambda q:s[zz.index(q)];u=at(2730);sl=(at(2774)-at(2650))/.124;piv=Vector((2.730,0,0))
    tilt=Vector((1,0,0)).rotation_difference(Vector((1,sl.real,sl.imag))).to_matrix().to_4x4();rot=lambda f:Matrix.Rotation(PLAN['turn'][i]*f,4,'X');M=Matrix.Translation(Vector((0,u.real,u.imag))+piv)@tilt@Matrix.Translation(-piv)
    E['LP'].matrix_world=M@rot(1.0);ROLL.matrix_world=M@rot(.46);g=PLAN['ring'][i];RING.location=(0,g[0],g[1])
    for K in (Kcage,Koil): K['side'].value=g[0]*1e3;K['up'].value=g[1]*1e3
    bpy.context.view_layer.update();info[i]={a:[c.x*W,(1-c.y)*H] for a,q in ANCHOR.items() for c in [world_to_camera_view(sc,co,Vector(q))]}
    if CLOSE: sc.camera=c2;sc.render.resolution_x=sc.render.resolution_y=int(LENS[0]*scale)
    sc.render.filepath=os.path.join(OUT,('c' if CLOSE else 'b')+'_%04d.png'%i);t=time.time()
    if os.path.exists(sc.render.filepath): continue
    bpy.ops.render.render(write_still=True);print('PICTURE',i,round(time.time()-t,1),'s',flush=True)
if CLOSE: sys.exit()
json.dump(info,open(os.path.join(OUT,'anchors_%s.json'%A[2].replace(':','-').replace(',','_')[:40]),'w'))
