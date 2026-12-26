"""Packs an exported GLB for the browser viewer: 16-bit positions, 8-bit surface directions, and for each side of each triangle whether it is a real edge of the part.
   pack.py model.glb out.bin.gz"""
import sys,json,struct,gzip,math
import numpy as np
CT={5121:np.uint8,5123:np.uint16,5125:np.uint32,5126:np.float32};NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
ROOTS=['spool_low_pressure','spool_high_pressure','spool_power_turbine','fixed_parts','stands','window_panels']      # panels become groups 5 to 9
def section(name,x):          # same split of the window panels as in film.py
    if name.startswith('bleed_box'): return 1
    if name.startswith(('fuel_','bleed_','air_','acc_','conduits','exciter','sensor')): return 2
    return 0 if x<0.83 else 1 if x<1.60 else 3 if x<3.53 else 4
def pack(path,out):
    b=open(path,'rb').read();n=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+n]);o=20+n+8
    def acc(i): a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];c=NC[a['type']];return np.frombuffer(b,CT[a['componentType']],a['count']*c,o+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],c)
    cut=[i for i,m in enumerate(g['materials']) if m['name']=='cut'];M=[];PX=[];PY=[];PZ=[];NN=[];I0=[];I1=[];I2=[];FL=[];sharp=0;edges=0
    for m in g['meshes']:
        P=acc(m['primitives'][0]['attributes']['POSITION']);N=acc(m['primitives'][0]['attributes']['NORMAL']);T=[];R=[]
        for p in m['primitives']: t=acc(p['indices']).reshape(-1,3).astype(np.int64);T.append(t);R.append(np.full(len(t),p['material'] in cut))
        T=np.concatenate(T);R=np.concatenate(R);lo=P.min(0);S=np.maximum(P.max(0)-lo,1e-6)
        # which sides are real edges: the two faces meet at more than 32 degrees, or one of them is a cut face
        _,w=np.unique(np.round(P*1e5).astype(np.int64),axis=0,return_inverse=True);W=w.reshape(-1)[T];a,c,d=P[T[:,0]],P[T[:,1]],P[T[:,2]];F=np.cross(c-a,d-a).astype(np.float64);F/=np.maximum(np.linalg.norm(F,axis=1,keepdims=True),1e-20)
        E=np.concatenate([W[:,[1,2]],W[:,[2,0]],W[:,[0,1]]]);E.sort(1);k=E[:,0]*(W.max()+1)+E[:,1];q=np.argsort(k,kind='stable');ks=k[q];tri=q%len(T);same=ks[1:]==ks[:-1];first=np.concatenate([[True],~same]);cnt=np.diff(np.concatenate([np.flatnonzero(first),[len(ks)]]));st=np.flatnonzero(first)
        e2=cnt==2;s0=st[e2];A,B=tri[s0],tri[s0+1];hard=np.ones(len(ks),bool);soft=(np.einsum('ij,ij->i',F[A],F[B])>math.cos(math.radians(32)))&(R[A]==R[B]);hard[s0[soft]]=False;hard[s0[soft]+1]=False
        fl=np.zeros(3*len(T),bool);fl[q]=hard;fl=fl.reshape(3,-1).T;sharp+=fl.sum();edges+=fl.size
        # smallest index first, then sort: small steps between numbers compress well
        r=np.argmin(T,1);j=(np.arange(3)[None]+r[:,None])%3;T=np.take_along_axis(T,j,1);fl=np.take_along_axis(fl,j,1);q=np.lexsort((T[:,2],T[:,1],T[:,0]));T=T[q];f=(fl[q]*[1,2,4]).sum(1)+8*R[q]
        Q=np.round((P-lo)/S*65535).astype(np.int64);PX.append(np.diff(Q[:,0],prepend=0)&65535);PY.append(Q[:,1]);PZ.append(Q[:,2]);NN.append(np.clip(np.round(N*127),-127,127).astype(np.int8))
        I0.append(np.diff(T[:,0],prepend=0));I1.append(T[:,1]-T[:,0]);I2.append(T[:,2]-T[:,0]);FL.append(f);M.append([len(P),len(T),*[round(float(x),6) for x in lo],*[round(float(x),6) for x in S]])
    inst=[]
    for r in g['scenes'][0]['nodes']:
        root=ROOTS.index(g['nodes'][r]['name'])
        for i in g['nodes'][r]['children']:
            nd=g['nodes'][i];q=nd.get('rotation',[0,0,0,1]);a=2*math.atan2(q[0],q[3]);z=M[nd['mesh']];inst.append((nd['mesh'],a,root if root<5 else 5+section(nd['name'].split('.')[0],z[2]+z[5]/2)))
    inst.sort(key=lambda x:x[0]);H=json.dumps(dict(meshes=M,count=np.bincount([x[0] for x in inst],minlength=len(M)).tolist()),separators=(',',':')).encode();H+=b' '*(-len(H)%4)
    cat=lambda L,t:np.concatenate(L).astype(t);u16=lambda L:[(cat(L,np.int64)&255).astype(np.uint8),(cat(L,np.int64)>>8).astype(np.uint8)];u24=lambda L:[((cat(L,np.int64)>>s)&255).astype(np.uint8) for s in (0,8,16)];nn=np.concatenate(NN)
    blob=struct.pack('<I',len(H))+H+np.array([x[1] for x in inst],np.float32).tobytes()+np.array([x[2] for x in inst],np.uint8).tobytes()+b''.join(x.tobytes() for x in [*u16(PX),*u16(PY),*u16(PZ),nn[:,0].copy(),nn[:,1].copy(),nn[:,2].copy(),*u24(I0),*u24(I1),*u24(I2),cat(FL,np.uint8)])
    z=gzip.compress(blob,9,mtime=0);open(out,'wb').write(z);tr=sum(m[1] for m in M);drawn=sum(M[x[0]][1] for x in inst)
    print(f'{len(M)} meshes, {tr/1e6:.2f} M triangles, {len(inst)} solids, {drawn/1e6:.2f} M drawn, {sharp/edges:.0%} of the sides are real edges, {len(blob)/1e6:.1f} MB -> {len(z)/1e6:.1f} MB')
if __name__=='__main__': pack(*sys.argv[1:3])
