"""Quick Look file for the Mac: the opened engine with its three spools turning. Reads a GLB made by export_glb.py.
   blender -b --factory-startup -P export_usdz.py -- engine.glb out.usdz"""
import sys,os,json,struct,math,re,time
import numpy as np
from pxr import Usd,UsdGeom,UsdShade,UsdUtils,Sdf,Gf,Vt
A=sys.argv[sys.argv.index('--')+1:];src,out=A[0],os.path.abspath(A[1]);t0=time.time()
b=open(src,'rb').read();n=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+n]);raw=memoryview(b)[28+n:]
CT={5123:np.uint16,5125:np.uint32,5126:np.float32};NC={'SCALAR':1,'VEC3':3,'VEC4':4}
def acc(i):
    a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(raw,CT[a['componentType']],a['count']*NC[a['type']],v['byteOffset']).reshape(a['count'],-1)
ok=lambda s:re.sub(r'\W','_',s)
tmp=out[:-1]+'c';st=Usd.Stage.CreateNew(tmp);UsdGeom.SetStageUpAxis(st,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(st,1.0)
SEC,FPS=40,24;st.SetTimeCodesPerSecond(FPS);st.SetFramesPerSecond(FPS);st.SetStartTimeCode(0);st.SetEndTimeCode(SEC*FPS)
top=UsdGeom.Xform.Define(st,'/engine');st.SetDefaultPrim(top.GetPrim());Usd.ModelAPI(top.GetPrim()).SetKind('assembly');top.GetPrim().SetMetadata('comment',g['asset']['copyright'])
TURNS={'spool_power_turbine':4,'spool_low_pressure':7,'spool_high_pressure':12};placed=tri=solid=0;mats={}
def material(i):
    if i not in mats:
        x=g['materials'][i];q=x['pbrMetallicRoughness'];path=f'/engine/materials/{ok(x["name"])}';mt=UsdShade.Material.Define(st,path);s=UsdShade.Shader.Define(st,path+'/surface');s.CreateIdAttr('UsdPreviewSurface')
        s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*q['baseColorFactor'][:3]));s.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(float(q['metallicFactor']));s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(float(q['roughnessFactor']))
        mt.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');mats[i]=mt
    return mats[i]
UsdGeom.Scope.Define(st,'/engine/materials')
for r in g['nodes']:
    if not r.get('children') or r['name']=='window_panels': continue
    G=UsdGeom.Xform.Define(st,f'/engine/{r["name"]}');pile={}
    if r['name'] in TURNS: op=G.AddRotateXOp();op.Set(0.0,0);op.Set(360.0*TURNS[r['name']],SEC*FPS)
    for c in r['children']:                       # all copies of one material in a group become one mesh: Apple's viewers need seconds, not minutes
        nd=g['nodes'][c];q=nd.get('rotation');a=2*math.atan2(q[0],q[3]) if q else 0.0;R=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]);placed+=1
        for p in g['meshes'][nd['mesh']]['primitives']:
            u,inv=np.unique(acc(p['indices']).reshape(-1).astype(np.int64),return_inverse=True);L=pile.setdefault(p['material'],[[],[],[],0]);L[0].append(acc(p['attributes']['POSITION'])[u]@R.T);L[1].append(acc(p['attributes']['NORMAL'])[u]@R.T);L[2].append(inv.reshape(-1)+L[3]);L[3]+=len(u)
    for m,(P,N,I,_) in pile.items():
        P,N,I=np.concatenate(P).astype(np.float32),np.concatenate(N).astype(np.float32),np.concatenate(I).astype(np.int32);M=UsdGeom.Mesh.Define(st,f'/engine/{r["name"]}/{ok(g["materials"][m]["name"])}');solid+=1;tri+=len(I)//3
        M.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(P));M.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(N));M.SetNormalsInterpolation('vertex');M.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(I));M.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(I)//3,3,np.int32)))
        M.CreateSubdivisionSchemeAttr('none');M.CreateExtentAttr(Vt.Vec3fArray([Gf.Vec3f(*map(float,P.min(0))),Gf.Vec3f(*map(float,P.max(0)))]));UsdShade.MaterialBindingAPI.Apply(M.GetPrim()).Bind(material(m))
st.GetRootLayer().Save();done=UsdUtils.CreateNewUsdzPackage(Sdf.AssetPath(tmp),out);os.remove(tmp)
print('USDZ',done,os.path.basename(out),round(os.path.getsize(out)/1e6,1),'MB, solids',placed,'merged into',solid,'meshes, triangles',tri,round(time.time()-t0,1),'s')
