"""Still pictures of the engine from a list of views.   blender -b engine.blend -P still.py -- stills.json [OUT_DIR]"""
import bpy,sys,os,json,math,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import studio,film
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:];job=json.load(open(A[0]));DIR=os.path.abspath(A[1]) if len(A)>1 else '';sc=bpy.context.scene;film.relook()          # current materials, not the ones saved in the file
L=studio.dark() if job.get('mode','dark')=='dark' else studio.neutral()
if job.get('floor',job.get('mode','dark')=='dark'): studio.floor()
studio.engine_render(900,600,32)
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);sc.camera=co;cam.clip_start=0.01;cam.clip_end=300
kids={}
for o in bpy.data.objects:
    if o.parent and o.parent.name.startswith('E_'): kids.setdefault(o.parent.name[2:],[]).append(o)
vl=bpy.context.view_layer
for v in job['views']:
    hide=set(v.get('hide',[]))
    for k,obs in kids.items():
        for o in obs: o.hide_render=(k in hide) or any(o.name.startswith(h) for h in hide)
    vl['heat']=float(v.get('heat',0.0));sc.view_settings.exposure=v.get('exp',0.0)
    for k,a in v.get('spin',{}).items(): bpy.data.objects['E_'+k].rotation_euler=(math.radians(a),0,0)
    for k,m in v.get('light',{}).items(): L[k].data.energy*=m
    t=Vector(v['target'])
    if v.get('from'): co.location=Vector(v['from']);d=co.location-t
    else:
        az,el=math.radians(v['az']),math.radians(v['el']);d=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*v['dist'];co.location=t+d
    co.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    if v.get('ortho'): cam.type='ORTHO';cam.ortho_scale=v['ortho']
    else: cam.type='PERSP';cam.lens=v.get('lens',50)
    cam.dof.use_dof=bool(v.get('fstop'))
    if v.get('fstop'): cam.dof.aperture_fstop=v['fstop'];cam.dof.focus_distance=v.get('focus',d.length)
    sc.render.resolution_x=v.get('w',900);sc.render.resolution_y=v.get('h',600);sc.cycles.samples=v.get('spp',32);sc.render.filepath=os.path.join(DIR,v['out']);a=time.time();bpy.ops.render.render(write_still=True);print('RENDER',v['out'].split('/')[-1],round(time.time()-a,1),'s',flush=True)
