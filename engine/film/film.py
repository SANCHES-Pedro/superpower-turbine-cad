"""The film. Everything is a function of time t (seconds); it is baked to keyframes so motion blur sees the true path.
   blender -b engine.blend -P film.py -- --out DIR [--stills 0,4,8] [--frames 0:600[:step]] [--scale 0.5] [--spp 32] [--probe file.json]
"""
import bpy,sys,os,math,json,time
import numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);sys.dont_write_bytecode=True
import studio,look
from clock import *
# ---------------------------------------------------------------- scene
def key(ob,path,index,ts,vs,group=''):
    ad=ob.animation_data or ob.animation_data_create();ac=ad.action
    if ac is None: ac=bpy.data.actions.new(ob.name+'_a');ad.action=ac
    fc=ac.fcurves.new(path,index=index);n=len(ts);fc.keyframe_points.add(n);co=np.empty(2*n);co[0::2]=np.asarray(ts)*FPS;co[1::2]=vs;fc.keyframe_points.foreach_set('co',co);fc.keyframe_points.foreach_set('interpolation',np.full(n,1,np.int32));fc.update()
    if ad.action_slot is None: ad.action_slot=ac.slots[0]     # Blender 4.4: an action only plays through a slot
    return fc
def section(name,ob):
    name=name.split('.')[0]
    if name.startswith('bleed_box'): return 1
    if name.startswith(('fuel_','bleed_','air_','acc_','conduits','exciter','sensor')): return 2
    x=sum(c[0] for c in ob.bound_box)/8
    return 0 if x<0.83 else 1 if x<1.60 else 3 if x<3.53 else 4
def flames(col):
    m=bpy.data.materials.new('flame');m.use_nodes=True;g=look.G(m.node_tree);g.n.clear();at=lambda n:g.node('ShaderNodeAttribute',out=2,attribute_type='VIEW_LAYER',attribute_name=n)
    co=g.node('ShaderNodeTexCoord',out='Object');rnd=g.node('ShaderNodeObjectInfo',out='Random');ck=at('clock');s=g.node('ShaderNodeSeparateXYZ',{0:co},out=None)
    fl=g.v('ADD',co,g.node('ShaderNodeCombineXYZ',{0:g.m('MULTIPLY',ck,-1.5),1:g.m('MULTIPLY',rnd,9.0),2:g.m('MULTIPLY',rnd,31.0)}))
    ns=g.noise(fl,26.0,4,0.62,0.9);ns2=g.noise(fl,70.0,2,0.6,0.0);w=g.rng(g.m('ADD',g.m('MULTIPLY',ns,0.72),g.m('MULTIPLY',ns2,0.28)),0.43,0.64,0.02,1.0,True)
    fac=g.node('ShaderNodeLayerWeight',{0:0.5},out='Facing');edge=g.m('ADD',0.03,g.m('MULTIPLY',g.m('POWER',g.m('SUBTRACT',1.0,fac),1.7),1.5));x=s.outputs[0]
    fade=g.m('MULTIPLY',g.rng(x,0.0,0.010,0.0,1.0,True),g.rng(x,0.050,0.185,1.0,0.0,True))
    c=g.steps(g.m('DIVIDE',x,0.19),[(0.0,(0.16,0.42,1.0)),(0.22,(0.03,0.17,1.0)),(0.55,(0.05,0.07,0.95)),(1.0,(0.55,0.10,0.22))])
    e=g.node('ShaderNodeEmission',{0:c,1:g.m('MULTIPLY',g.m('MULTIPLY',g.m('MULTIPLY',w,edge),fade),g.m('MULTIPLY',at('flame'),2.3))});o=g.node('ShaderNodeOutputMaterial',out=None)
    g.l.new(g.node('ShaderNodeAddShader',{0:g.node('ShaderNodeBsdfTransparent'),1:e}),o.inputs[0]);m.cycles.emission_sampling='NONE'
    def shell(nm,prof,seg=48):
        v=[];f=[]
        for x,r in prof:
            for j in range(seg): a=2*math.pi*j/seg;v.append((x,r*math.cos(a),r*math.sin(a)))
        for i in range(len(prof)-1):
            for j in range(seg): k=(j+1)%seg;f.append((i*seg+j,i*seg+k,(i+1)*seg+k,(i+1)*seg+j))
        me=bpy.data.meshes.new(nm);me.from_pydata(v,[],f);me.polygons.foreach_set('use_smooth',[True]*len(f));me.materials.append(m);return me
    A=shell('flameA',[(0.190*i/22,0.038+0.022*math.sin(min(1,i/8)*math.pi/2)-0.046*max(0,(i-8)/14)**1.25) for i in range(23)]);B=shell('flameB',[(0.105*i/14,0.024+0.014*math.sin(min(1,i/6)*math.pi/2)-0.036*max(0,(i-5)/9)**1.4) for i in range(15)])
    L=[]
    for k in range(16):
        a=2*math.pi*k/16+math.pi/16;c0=Vector((1.957,0.392*math.cos(a),0.392*math.sin(a)))
        for me in (A,B): o=bpy.data.objects.new(me.name,me);col.objects.link(o);o.matrix_world=Matrix.Translation(c0)@Matrix.Rotation(a,4,'X');o.visible_shadow=False;o.visible_diffuse=False
        l=bpy.data.lights.new('fl','POINT');l.shadow_soft_size=0.030;l.color=(0.16,0.34,1.0);o=bpy.data.objects.new('fl',l);col.objects.link(o);o.location=c0+Vector((0.055,0,0));L.append(l)
    l=bpy.data.lights.new('warm','POINT');return L
def relook():
    E={k:bpy.data.objects['E_'+k] for k in ('LP','HP','PT')};old=[m for m in bpy.data.materials if '|' in m.name];names=[m.name for m in old]
    for m in old: m.name='old_'+m.name
    L=look.Look(E)
    for m,n in zip(old,names): m.user_remap(L(*n.split('|')));bpy.data.materials.remove(m)
def setup(scale,spp):
    relook();sc=bpy.context.scene;col=sc.collection;ts=np.arange(-1,N+2)/FPS;half=np.arange(-2,2*N+3)/(2*FPS);sc.render.fps=FPS;sc.frame_start=0;sc.frame_end=N-1
    LT=studio.dark();studio.floor();studio.engine_render(int(SIZE[0]*scale),int(SIZE[1]*scale),spp);sc.cycles.transparent_max_bounces=14
    E={k:bpy.data.objects['E_'+k] for k in ('LP','HP','PT','LIFT')}
    for k in ('LP','HP','PT'): key(E[k],'rotation_euler',0,half,np.radians(angle(half)*RATIO[k]))
    S=[]
    for i in range(5):
        e=bpy.data.objects.new('S_'+PANELS[i],None);col.objects.link(e);p=panel(i,half);S.append(e)
        for a in (1,2): key(e,'location',a,half,p[:,a])
    for o in list(E['LIFT'].children):
        i=section(o.name,o);m=o.matrix_basis.copy();o.parent=S[i];o.matrix_basis=m;end=UNLATCH[i]+T_PANEL
        f=key(o,'hide_render',0,[0,end+0.05],[0,1]);f.keyframe_points.foreach_set('interpolation',np.zeros(2,np.int32))
    c=bpy.data.cameras.new('cam');co=bpy.data.objects.new('cam',c);col.objects.link(co);sc.camera=co;c.sensor_width=36;c.clip_start=0.02;c.clip_end=200;co.rotation_mode='QUATERNION'
    p,a,l,f=camera(ts);q=[];last=None
    for i in range(len(ts)):
        x=(Vector(a[i])-Vector(p[i])).to_track_quat('-Z','Y')
        if last and last.dot(x)<0: x.negate()
        q.append(x);last=x
    for k in range(3): key(co,'location',k,ts,p[:,k])
    for k in range(4): key(co,'rotation_quaternion',k,ts,[x[k] for x in q])
    key(c,'lens',0,ts,l);c.dof.use_dof=True;key(c,'dof.aperture_fstop',0,ts,f);key(c,'dof.focus_distance',0,ts,np.linalg.norm(p-a,axis=1)-np.interp(ts,[0,3,7,10,13,16,18,20,23,26],[0.10,0.30,0.55,0.55,0.42,0.40,0.38,0.5,0.9,0.9]))
    for n,v in (('heat',heat(ts)),('flame',flame(ts)),('clock',ts)): sc[n]=0.0;key(sc,f'["{n}"]',0,ts,v)
    if 'heat' in bpy.context.view_layer: del bpy.context.view_layer['heat']
    # travelling lamp, then the room dims a little as the burner takes over
    o=studio.area('sweep',(0,-2.6,2.5),(0,0,0.1),0.34,2.6,300,(1.0,0.97,0.92),70);x=sweep(ts);key(o,'location',0,ts,x);key(o.data,'energy',0,ts,230*sm((ts-0.7)/1.2)*(1-sm((ts-6.4)/1.2)))
    dim=1-0.58*sm((ts-10.4)/2.4)-0.12*sm((ts-14.0)/2.4)+0.38*sm((ts-20.2)/3.0)
    for k,on in (('top',sm((ts+0.6)/3.5)*0.75+0.25),('key',0.35+0.65*sm((ts-2)/4)),('low',1+0*ts),('rim',1+0*ts),('nose',1-0.7*sm((ts-3)/4))): key(LT[k].data,'energy',0,ts,LT[k].data.energy*on*(dim if k!='rim' else (0.35+0.65*dim)))
    F=flames(col);rng=np.random.default_rng(11)
    for l in F: ph=rng.uniform(0,6.28,4);w=rng.uniform(7,17,4);fk=1+0.10*np.sin(np.outer(ts,w)+ph).sum(1)/2;key(l,'energy',0,ts,0.95*flame(ts)*fk)
    warm=[];
    for ang in (200,150,250): 
        l=bpy.data.lights.new('hot','POINT');l.color=(1.0,0.33,0.08);l.shadow_soft_size=0.05;o=bpy.data.objects.new('hot',l);col.objects.link(o);o.location=(2.29,0.36*math.cos(math.radians(ang)),0.36*math.sin(math.radians(ang+0)));key(l,'energy',0,ts,2.2*heat(ts))
    for o in bpy.data.objects:
        if o.type=='MESH' and (o.parent is None or o.parent.name in('E_FIX','E_STAND')): o.cycles.use_motion_blur=False
    r=sc.render;r.use_motion_blur=True;key(sc,'render.motion_blur_shutter',0,ts,shutter(ts));r.motion_blur_position='CENTER';sc.cycles.seed=0
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8';r.film_transparent=False
    # bloom on what is truly bright
    sc.use_nodes=True;nt=sc.node_tree;nt.nodes.clear();rl=nt.nodes.new('CompositorNodeRLayers');gl=nt.nodes.new('CompositorNodeGlare');gl.glare_type='BLOOM';gl.quality='HIGH'
    for k,v in (('Threshold',1.6),('Smoothness',0.3),('Strength',0.16),('Size',0.55),('Saturation',1.0)):
        if k in gl.inputs: gl.inputs[k].default_value=v
    out=nt.nodes.new('CompositorNodeComposite');nt.links.new(rl.outputs[0],gl.inputs[0]);nt.links.new(gl.outputs[0],out.inputs[0]);return sc
if __name__=='__main__':
    A=sys.argv[sys.argv.index('--')+1:]
    def opt(k,d=None): return A[A.index(k)+1] if k in A else d
    if opt('--probe'): probe(opt('--probe'))
    if opt('--stills') or opt('--frames'):
        a=time.time();sc=setup(float(opt('--scale','0.5')),int(opt('--spp','24')));out=opt('--out');os.makedirs(out,exist_ok=True);print('SETUP',round(time.time()-a,1),'s',flush=True)
        if opt('--stills'): fr=[int(round(float(x)*FPS)) for x in opt('--stills').split(',')]
        else: q=[int(x) for x in opt('--frames').split(':')];fr=list(range(q[0],q[1],q[2] if len(q)>2 else 1))
        for f in fr:
            fn=os.path.join(out,f'f_{f:05d}.png')
            if os.path.exists(fn): continue
            a=time.time();sc.frame_set(f);sc.cycles.seed=f if '--varyseed' in A else 0;sc.render.filepath=fn+'.tmp.png';bpy.ops.render.render(write_still=True);os.replace(fn+'.tmp.png',fn);print('FRAME',f,round(f/FPS,2),'s took',round(time.time()-a,1),flush=True)
