"""blender -b --factory-startup -P make_blend.py -- out.blend     builds the engine once; the film and the stills open this file"""
import bpy,sys,os,time
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);sys.dont_write_bytecode=True
import assembly,look
t=time.time();out=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
E,objs=assembly.build(look.Look)
bpy.context.view_layer['heat']=0.0
print('BUILD',round(time.time()-t,1),'s, meshes',len(bpy.data.meshes),'materials',len(bpy.data.materials));bpy.ops.wm.save_as_mainfile(filepath=out,compress=False);print('SAVED',round(os.path.getsize(out)/1e6),'MB',round(time.time()-t,1),'s')
