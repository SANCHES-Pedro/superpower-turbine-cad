"""One GLB of the whole assembled engine for any 3D viewer: every copy is a node that shares its mesh, the three spools turn.
   blender -b --factory-startup -P export_glb.py -- out.glb PARTS_DIR [triangles for a part and all its copies, 70000] [at least this many per copy, 300] [allowed change of volume, 0.02] [parts that may change more, by name]"""
import bpy,sys,os,json,struct,time,math
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);sys.dont_write_bytecode=True
import assembly as ASM
A=sys.argv[sys.argv.index('--')+1:];out,src=A[0],A[1];budget=float(A[2]) if len(A)>2 else 70000;least=float(A[3]) if len(A)>3 else 300;tol=float(A[4]) if len(A)>4 else 0.02;loose=A[5].split(',') if len(A)>5 else [];t0=time.time()
# colour, metal, roughness for plain viewers (the film uses the richer materials in look.py)
COL={'alu':(0.62,0.62,0.617,1,.3),'steel':(0.60,0.59,0.575,1,.3),'steelcase':(0.47,0.456,0.438,1,.35),'ti':(0.44,0.43,0.415,1,.3),'nickel':(0.50,0.47,0.43,1,.3),'hot':(0.40,0.325,0.255,1,.4),'hotblade':(0.50,0.455,0.375,.75,.42),'tbc':(0.72,0.68,0.58,0,.7),'mirror':(0.80,0.80,0.79,1,.16),'chromate':(0.60,0.62,0.20,.85,.35),'abrade':(0.46,0.42,0.36,.15,.8),'burnt':(0.42,0.33,0.26,1,.35),'lagging':(0.62,0.61,0.59,1,.4),'brass':(0.78,0.56,0.24,1,.3),'braid':(0.56,0.56,0.55,1,.35),'sleeve':(0.018,0.018,0.019,0,.5),'bronze':(0.52,0.335,0.19,1,.3),'black':(0.014,0.0145,0.016,0,.4),'dark':(0.03,0.031,0.034,.5,.42),'rubber':(0.012,0.012,0.013,0,.6),'cut':(0.23,0.0045,0.0035,0,.5)}
mats=[];mi={};missing=set()
def mat(n):
    if n not in COL: missing.add(n);n='steel'
    if n not in mi: c=COL[n];mi[n]=len(mats);mats.append(dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=[*c[:3],1],metallicFactor=c[3],roughnessFactor=c[4])))
    return mi[n]
buf=bytearray();views=[];acc=[];meshes=[];nodes=[]
def add(a,ct,ty,target=None,mm=False):
    while len(buf)%4: buf.append(0)
    b=a.tobytes();v=dict(buffer=0,byteOffset=len(buf),byteLength=len(b))
    if target: v['target']=target
    views.append(v);buf.extend(b);d=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=ty)
    if mm: d['min']=np.atleast_1d(a.min(0)).tolist();d['max']=np.atleast_1d(a.max(0)).tolist()
    acc.append(d);return len(acc)-1
sc=bpy.context.scene
def lighter(W,F,want):
    """fewer triangles by collapsing edges, flat areas first; sharp edges and thin blades keep their shape"""
    n=len(F);me=bpy.data.meshes.new('t');me.vertices.add(len(W));me.vertices.foreach_set('co',(W*1000).ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel())
    me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,F.size,3,dtype=np.int32));me.polygons.foreach_set('loop_total',np.full(n,3,np.int32));me.update(calc_edges=True)
    o=bpy.data.objects.new('t',me);sc.collection.objects.link(o);m=o.modifiers.new('d','DECIMATE');m.ratio=want/n;m.use_collapse_triangulate=True
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();q.calc_loop_triangles();V=np.empty(len(q.vertices)*3,np.float32);q.vertices.foreach_get('co',V);T=np.empty(len(q.loop_triangles)*3,np.int32);q.loop_triangles.foreach_get('vertices',T)
    bpy.data.objects.remove(o);bpy.data.meshes.remove(me);return V.reshape(-1,3)*0.001,T.reshape(-1,3)
def exact_normals(W,F,P,N,F0):
    """shade the lighter mesh with the surface directions of the CAD mesh, so round parts stay round"""
    src=ASM.make_mesh('s',P,N,F0,[]);so=bpy.data.objects.new('s',src);sc.collection.objects.link(so)
    me=bpy.data.meshes.new('t');me.vertices.add(len(W));me.vertices.foreach_set('co',W.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel())
    me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,3,dtype=np.int32));me.polygons.foreach_set('loop_total',np.full(len(F),3,np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(F),bool));me.update(calc_edges=True)
    o=bpy.data.objects.new('t',me);sc.collection.objects.link(o);m=o.modifiers.new('n','DATA_TRANSFER');m.object=so;m.use_loop_data=True;m.data_types_loops={'CUSTOM_NORMAL'};m.loop_mapping='NEAREST_POLYNOR'
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();c=np.empty(len(q.loops)*3,np.float32);q.corner_normals.foreach_get('vector',c);assert len(q.loops)==F.size
    for x in (o,so): bpy.data.objects.remove(x)
    bpy.data.meshes.remove(me);bpy.data.meshes.remove(src);return c.reshape(-1,3,3)
def weld(P,F):
    _,first,inv=np.unique(np.round(P*200).astype(np.int64),axis=0,return_index=True,return_inverse=True);return P[first],inv.reshape(-1)[F].astype(np.int32)
unique=drawn=0;groups={};shape=[];lo=np.full(3,1e9);hi=-lo
for p in ASM.PARTS.P:
    L=ASM.placements(p);made={}
    for file in dict.fromkeys(f for f,_,_ in L):
        B=ASM.read_glb(os.path.join(src,file+'.glb'));tot=sum(len(b[3]) for b in B);copies=sum(1 for f,_,_ in L if f==file);share=min(1,max(budget/copies,least)/tot);pl=ASM.cut_planes(p,file);made[file]=[]
        for bn,P1,N1,F1 in B:
            P,F=weld(P1.astype(np.float64),F1.astype(np.int64));W=(P[:,[2,0,1]]*0.001).astype(np.float32);v0=np.einsum('ij,ij->i',W[F[:,0]],np.cross(W[F[:,1]],W[F[:,2]])).sum()/6
            want=max(int(len(F)*share),min(len(F),int(least*0.4)))
            W0,F0=W,F
            while want<len(F0)*0.97:          # add triangles back until the volume stays within the limit
                W,F=lighter(W0,F0,want);v=np.einsum('ij,ij->i',W[F[:,0]],np.cross(W[F[:,1]],W[F[:,2]])).sum()/6
                if v0==0 or abs(v/v0-1)<(0.3 if file+'.'+bn in loose else tol): break
                want=int(want*1.8);W,F=W0,F0
            a,b,c=W[F[:,0]],W[F[:,1]],W[F[:,2]];N=np.cross(b-a,c-a);l=np.linalg.norm(N,axis=1);ok=l>1e-12;F,N,l=F[ok],N[ok],l[ok];U=N/l[:,None];v1=np.einsum('ij,ij->i',W[F[:,0]],np.cross(W[F[:,1]],W[F[:,2]])).sum()/6;shape.append((abs(v1/v0-1)*100 if v0 else 0,file+'.'+bn,len(F)))
            red=np.zeros(len(F),bool)
            for nx,ny in pl or []: red|=(np.abs(W[:,1]*nx+W[:,2]*ny)<0.0004)[F].all(1)&(np.abs(U[:,1]*nx+U[:,2]*ny)>0.97)
            cn=exact_normals(W,F,P1,N1,F1);d=np.einsum('mik,mk->mi',cn,U);cn=np.where((d>0.6)[...,None],cn,U[:,None,:]).reshape(-1,3);co=W[F].reshape(-1,3)
            key=np.concatenate([np.round(co*1e5),np.round(cn*60)],1).astype(np.int32);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);I=inv.reshape(-1,3);co,cn=co[first],cn[first]
            gl=lambda x:np.stack([x[:,0],x[:,2],-x[:,1]],1).astype(np.float32);cn=gl(cn);cn/=np.maximum(np.linalg.norm(cn,axis=1,keepdims=True),1e-9);small=len(co)<65536
            pa=add(gl(co),5126,'VEC3',34962,True);na=add(cn,5126,'VEC3',34962);pr=[]
            for flag,m in ((False,p['bodies'][bn][1]),(True,'cut')):
                if (red==flag).any(): pr.append(dict(attributes=dict(POSITION=pa,NORMAL=na),indices=add(I[red==flag].reshape(-1).astype(np.uint16 if small else np.uint32),5123 if small else 5125,'SCALAR',34963),material=mat(m)))
            meshes.append(dict(name=file+'.'+bn,primitives=pr));made[file].append((bn,len(meshes)-1,len(F),gl(co)));unique+=len(F)
    for file,ang,g in L:
        a=math.radians(ang);ca,sa=math.cos(a),math.sin(a)
        for bn,m,nt,G in made[file]:
            n=dict(name=p['name']+'.'+bn,mesh=m)
            if abs(a)>1e-9: n['rotation']=[math.sin(a/2),0,0,math.cos(a/2)]
            nodes.append(n);groups.setdefault(g,[]).append(len(nodes)-1);drawn+=nt
            R=np.stack([G[:,0],G[:,1]*ca-G[:,2]*sa,G[:,1]*sa+G[:,2]*ca],1);lo=np.minimum(lo,R.min(0));hi=np.maximum(hi,R.max(0))
LAB={'LP':'spool_low_pressure','HP':'spool_high_pressure','PT':'spool_power_turbine','FIX':'fixed_parts','LIFT':'window_panels','STAND':'stands'};root=[];at={}
for g in LAB: nodes.append(dict(name=LAB[g],children=groups[g]));at[g]=len(nodes)-1;root.append(at[g])
# 40 s loop: 4, 7 and 12 whole turns, close to the real speed ratios 1 : 1.78 : 2.92
sam=[];cha=[]
for g,turns in (('PT',4),('LP',7),('HP',12)):
    k=np.arange(turns*4+1);h=k*math.pi/4;ti=add((k*40/(turns*4)).astype(np.float32),5126,'SCALAR',None,True);ro=add(np.stack([np.sin(h),0*h,0*h,np.cos(h)],1).astype(np.float32),5126,'VEC4');sam.append(dict(input=ti,output=ro,interpolation='LINEAR'));cha.append(dict(sampler=len(sam)-1,target=dict(node=at[g],path='rotation')))
while len(buf)%4: buf.append(0)
J=json.dumps(dict(asset=dict(version='2.0',generator='engine/film/export_glb.py',copyright='Independent study model, not made or endorsed by Boom Supersonic'),scene=0,scenes=[dict(name='engine',nodes=root)],nodes=nodes,meshes=meshes,materials=mats,animations=[dict(name='running',samplers=sam,channels=cha)],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(buf))]),separators=(',',':')).encode();J+=b' '*(-len(J)%4)
with open(out,'wb') as f: f.write(struct.pack('<4sII',b'glTF',2,12+8+len(J)+8+len(buf)));f.write(struct.pack('<I4s',len(J),b'JSON'));f.write(J);f.write(struct.pack('<I4s',len(buf),b'BIN\0'));f.write(buf)
shape.sort(reverse=True);print('GLB',os.path.basename(out),round((len(J)+len(buf))/1e6,1),'MB, unique tris',unique,'drawn',drawn,'placed solids',sum(len(v) for v in groups.values()),'meshes',len(meshes),'size m',np.round(hi-lo,3).tolist(),round(time.time()-t0),'s')
print('GLB volume change after lightening, worst:',[(n,f'{v:.1f} %',t) for v,n,t in shape[:8]],'median %.2f %%'%np.median([v for v,_,_ in shape]),'no colour for',missing)
