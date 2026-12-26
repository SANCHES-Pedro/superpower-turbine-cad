"""Builds the whole engine in Blender from the meshed CAD parts. Engine z -> world X, near side -> world -Y, up -> world Z, metres."""
import bpy,sys,os,math,json,struct
import numpy as np
from mathutils import Matrix,Vector
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
sys.path.insert(0,ROOT);sys.path.insert(0,HERE);sys.dont_write_bytecode=True
import parts as PARTS
CT={5121:np.uint8,5123:np.uint16,5125:np.uint32,5126:np.float32};NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def read_glb(path):
    b=open(path,'rb').read();n=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+n]);off=20+n;m=struct.unpack('<I',b[off:off+4])[0];raw=b[off+8:off+8+m]
    def acc(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0);c=NC[a['type']];dt=np.dtype(CT[a['componentType']]);st=v.get('byteStride',0);sz=dt.itemsize*c
        if st and st!=sz:
            r=np.frombuffer(raw,np.uint8,st*(a['count']-1)+sz,o);return r[np.arange(a['count'])[:,None]*st+np.arange(sz)[None]].copy().view(dt).reshape(a['count'],c)
        return np.frombuffer(raw,dt,a['count']*c,o).reshape(a['count'],c)
    out=[]
    for nd in g['nodes']:
        if 'mesh' in nd:
            pr=g['meshes'][nd['mesh']]['primitives'][0];at=pr['attributes'];out.append((nd['name'].rstrip('_'),acc(at['POSITION']),acc(at['NORMAL']),acc(pr['indices']).reshape(-1,3)))
    return out
def th_in_door(deg): d=deg%360; return 90.0<d<225.0
def make_mesh(name,P,N,F,mats,cutplanes=None,cosang=0.80):
    P=P.astype(np.float32);F=F.astype(np.int32);N=N.astype(np.float32);W=P[:,[2,0,1]]*0.001;Nw=N[:,[2,0,1]]
    a,b,c=W[F[:,0]],W[F[:,1]],W[F[:,2]];fn=np.cross(b-a,c-a);l=np.linalg.norm(fn,axis=1,keepdims=True);ok=l[:,0]>1e-14
    F=F[ok];fn=fn[ok]/l[ok];vn=Nw[F];vn/=np.maximum(np.linalg.norm(vn,axis=2,keepdims=True),1e-9)
    d=np.einsum('mik,mk->mi',vn,fn);flat=(d.max(1,keepdims=True)>0.9994)&(d<0.9903);cn=np.where(((d>cosang)&~flat)[...,None],vn,fn[:,None,:]).reshape(-1,3)
    me=bpy.data.meshes.new(name);me.vertices.add(len(W));me.vertices.foreach_set('co',W.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel())
    me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,3,dtype=np.int32));me.polygons.foreach_set('loop_total',np.full(len(F),3,np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    for m in mats: me.materials.append(m)
    if cutplanes is not None and len(mats)>1:
        on=np.zeros(len(F),bool)
        for nx,ny in cutplanes:
            dd=np.abs(P[:,0]*nx+P[:,1]*ny)<0.03;on|=dd[F].all(1)&(np.abs(fn[:,1]*nx+fn[:,2]*ny)>0.97)
        me.polygons.foreach_set('material_index',on.astype(np.int32))
    me.update(calc_edges=True);me.normals_split_custom_set(cn);return me
def placements(p):
    """every copy of one part: (mesh file, angle about the shaft in degrees, group it belongs to)"""
    n,nme=p['n'],p['name'];angs=p['only'] if p['only'] is not None else [360.0*k/n+p['phase'] for k in range(n)];out=[]
    for ang in angs:
        if p['spool']!='-': par=p['spool']
        elif p['cut']=='door': par='LIFT' if th_in_door(ang if n>1 or p['only'][0]!=0 else 180) else 'FIX'
        elif p['cut']=='solo': par='LIFT' if ang==0 else 'FIX'
        elif p['cut']=='keep': par='FIX'
        elif p['cut']=='lift': par='LIFT'
        elif p['cut']=='door34':
            if abs((ang%360)-21*360/34)<0.1: continue          # this slice straddles the cut and is meshed in two halves
            par='LIFT' if th_in_door(ang) else 'FIX'
        else: par='STAND' if nme.startswith('stand') else 'FIX'
        out.append((nme,ang,par))
    if p['cut']=='door34': out+=[(nme+'_keep',0,'FIX'),(nme+'_lift',0,'LIFT')]
    return out
def cut_planes(p,file):
    """the flat faces where the window was cut out of the casing: they get the red section colour"""
    if file!=p['name'] or p['cut'] in('keep','lift'): return [(1,0),(0.70710678,-0.70710678)]
    if p['spool']=='-' and p['cut'] in('door','door34') and p['n']>1: a=math.pi/p['n'];return [(-math.sin(a),math.cos(a)),(math.sin(a),math.cos(a))]
def build(make_look,scene=None,include=None,exclude=(),cut_mat='cut',log=True):
    """returns dict of parent empties: LP, HP, PT, FIX, LIFT (the removable window) and per-part object lists"""
    sc=scene or bpy.context.scene;col=sc.collection;E={}
    for k in ('LP','HP','PT','FIX','LIFT','STAND'):
        e=bpy.data.objects.new('E_'+k,None);col.objects.link(e);E[k]=e
    look=make_look(E);objs={};tri=0;inst=0;D=os.path.join(ROOT,'parts')
    for p in PARTS.P:
        nme=p['name']
        if include and not any(x in nme for x in include): continue
        if any(x in nme for x in exclude): continue
        if not os.path.exists(os.path.join(D,nme+'.glb')): print('missing',nme);continue
        ms={};L=objs.setdefault(nme,[])
        for file,ang,par in placements(p):
            if file not in ms:
                pl=cut_planes(p,file);ms[file]=[(bn,make_mesh(file+'.'+bn,P,N,F,[look(p['bodies'][bn][1],p['spool'])]+([look(cut_mat)] if pl else []),pl)) for bn,P,N,F in read_glb(os.path.join(D,file+'.glb'))]
                tri+=sum(len(m.polygons) for _,m in ms[file]) if file==nme else 0
            for bn,m in ms[file]:
                o=bpy.data.objects.new(nme+'.'+bn,m);col.objects.link(o);o.parent=E[par];o.matrix_basis=Matrix.Rotation(math.radians(ang),4,'X');L.append((o,ang,par));inst+=1
    if log: print(f'ENGINE unique tris {tri/1e6:.2f} M, copies {inst}')
    return E,objs
