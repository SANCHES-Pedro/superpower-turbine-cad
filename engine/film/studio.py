"""Dark studio round the engine: a long overhead softbox, side strips, a rim light and a polished dark floor."""
import bpy,math
from mathutils import Vector
import look
FLOOR=-1.0815
def area(name,loc,target,sx,sy,energy,col=(1,1,1),spread=180,cam=False):
    l=bpy.data.lights.new(name,'AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=energy;l.color=col;l.spread=math.radians(spread)
    o=bpy.data.objects.new(name,l);bpy.context.scene.collection.objects.link(o);o.location=loc;d=Vector(target)-Vector(loc)
    # keep the long side (local x) along the engine
    z=(-d).normalized();x=Vector((1,0,0));x=(x-z*x.dot(z)).normalized();y=z.cross(x)
    from mathutils import Matrix
    o.matrix_world=Matrix((( x.x,y.x,z.x,loc[0]),(x.y,y.y,z.y,loc[1]),(x.z,y.z,z.z,loc[2]),(0,0,0,1)));o.visible_camera=cam;return o
def world(top,horizon,bottom,strength=1.0):
    w=bpy.data.worlds.new('w');bpy.context.scene.world=w;w.use_nodes=True;g=look.G(w.node_tree);bg=w.node_tree.nodes['Background']
    z=g.node('ShaderNodeSeparateXYZ',{0:g.node('ShaderNodeTexCoord',out=0)},out=2)
    c=g.steps(g.rng(z,-1,1,0,1),[(0.0,bottom),(0.48,horizon),(1.0,top)]);g.l.new(c,bg.inputs[0]);bg.inputs[1].default_value=strength
def floor():
    me=bpy.data.meshes.new('floor');s=30;me.from_pydata([(-s,-s,FLOOR),(s+4,-s,FLOOR),(s+4,s,FLOOR),(-s,s,FLOOR)],[],[(0,1,2,3)]);o=bpy.data.objects.new('floor',me);bpy.context.scene.collection.objects.link(o)
    m=bpy.data.materials.new('floor');m.use_nodes=True;g=look.G(m.node_tree);b=m.node_tree.nodes['Principled BSDF'];P=g.node('ShaderNodeNewGeometry',out=0)
    a=g.noise(P,0.9,5,0.55,0.2);b2=g.noise(P,14.0,4,0.65);sc=g.noise(g.v('MULTIPLY',P,(3.0,55.0,1.0)),2.0,2,0.6)
    g.l.new(g.mix(g.rng(a,0.35,0.7,0,1),(0.020,0.021,0.023),(0.036,0.037,0.039)),b.inputs['Base Color'])
    g.l.new(g.m('ADD',g.m('ADD',0.17,g.m('MULTIPLY',a,0.16)),g.m('MULTIPLY',g.m('SUBTRACT',b2,0.5),0.10)),b.inputs['Roughness'])
    g.l.new(g.node('ShaderNodeBump',{'Height':g.m('ADD',b2,g.m('MULTIPLY',sc,0.5)),'Distance':0.0006,'Strength':0.35}),b.inputs['Normal']);me.materials.append(m);return o
def dark():
    world((0.010,0.011,0.013),(0.0035,0.0038,0.0045),(0.001,0.001,0.001));L={}
    L['top']=area('top',(2.0,-1.1,3.3),(2.0,0.0,0.2),7.0,0.40,560,(1.0,0.985,0.96),120)
    L['key']=area('key',(0.2,-4.2,1.7),(1.6,0,0.0),2.6,0.8,170,(1.0,0.965,0.92),110)
    L['low']=area('low',(2.4,-3.6,-0.72),(2.2,0,-0.2),6.0,0.16,52,(0.80,0.88,1.0),120)
    L['rim']=area('rim',(2.0,3.3,1.9),(2.0,0,0.3),7.5,0.5,600,(0.78,0.87,1.0),120)
    L['nose']=area('nose',(-3.4,-1.6,0.9),(0.0,0,0.0),1.9,1.9,92,(0.92,0.96,1.0),100)
    return L
def neutral():
    world((1.0,1.0,1.0),(0.62,0.63,0.65),(0.20,0.20,0.20),0.75);area('top',(2.0,-1.8,3.4),(2.0,0,0),7,1.4,420);area('key',(0.5,-4.5,1.2),(2,0,0),3,2,260);return {}
def engine_render(w,h,spp,denoise=True):
    sc=bpy.context.scene;sc.render.engine='CYCLES';p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices()
    for d in p.devices: d.use=(d.type=='METAL')
    c=sc.cycles;c.device='GPU';c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=0.03;c.use_denoising=denoise;c.denoiser='OPENIMAGEDENOISE';c.denoising_use_gpu=True;c.denoising_prefilter='FAST'
    c.max_bounces=4;c.diffuse_bounces=1;c.glossy_bounces=4;c.transmission_bounces=2;c.transparent_max_bounces=4;c.caustics_reflective=False;c.caustics_refractive=False;c.sample_clamp_indirect=6.0;c.blur_glossy=0.4
    sc.render.use_persistent_data=True;sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
