"""Mass of every turning part along the engine axis, straight from the CAD meshes.
Volume and polar inertia per slice come from the surface alone (divergence theorem, the field has no axial part), so a sector needs no caps.
masses.py OUT.json"""
import sys,os,json,struct
import numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,ROOT);sys.dont_write_bytecode=True
import parts
RHO={'ti':4430,'steel':7830,'nickel':8190,'hotblade':8700,'brass':8500.,'dark':7830,'mirror':7830}      # kg/m3
DZ=10.0;Z=np.arange(0,5800+DZ,DZ)                                                          # slices of 10 mm
def read(path):
    b=open(path,'rb').read();n=struct.unpack('<I',b[12:16])[0];g=json.loads(b[20:20+n]);raw=b[28+n:];out=[]
    def acc(i,dt):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(raw,dt,a['count']*{'SCALAR':1,'VEC3':3}[a['type']],v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3)
    for nd in g['nodes']:
        if 'mesh' in nd:
            p=g['meshes'][nd['mesh']]['primitives'][0];t={5125:np.uint32,5123:np.uint16}[g['accessors'][p['indices']]['componentType']]
            out.append((nd['name'].rstrip('_'),acc(p['attributes']['POSITION'],np.float32).astype(float),acc(p['indices'],t)))
    return out
def slices(P,F,k=4):
    """volume (mm3) and polar moment (mm5) per axial slice; every triangle is split into k*k equal ones"""
    a,b,c=P[F[:,0]],P[F[:,1]],P[F[:,2]];n=np.cross(b-a,c-a)/2;V=np.zeros(len(Z));J=np.zeros(len(Z))
    for i in range(k):
        for j in range(k-i):
            for up in (0,1):
                if up and j>=k-i-1: continue
                u,v=((i+1/3)/k,(j+1/3)/k) if not up else ((i+2/3)/k,(j+2/3)/k)
                q=a+(b-a)*u+(c-a)*v;f=(q[:,0]*n[:,0]+q[:,1]*n[:,1])/k**2;r2=q[:,0]**2+q[:,1]**2;s=np.clip((q[:,2]/DZ).astype(int),0,len(Z)-1)
                V+=np.bincount(s,f/2,len(Z));J+=np.bincount(s,f*r2/4,len(Z))
    return V,J
def table():
    T={}
    for p in parts.P:
        if p['spool']=='-': continue
        for bn,P,F in read(os.path.join(ROOT,'parts',p['name']+'.glb')):
            V,J=slices(P,F);rho=RHO[p['bodies'][bn][1]];T[p['name']+'.'+bn]=dict(spool=p['spool'],m=V*1e-9*rho*p['n'],J=J*1e-15*rho*p['n'])      # kg, kg m2 per slice, all copies
    return T
if __name__=='__main__':
    T=table();json.dump({k:dict(spool=v['spool'],m=[round(x,6) for x in v['m']],J=[round(x,8) for x in v['J']]) for k,v in T.items()},open(sys.argv[1],'w'))
    for s in ('LP','HP','PT'):
        L=[(v['m'].sum(),v['J'].sum(),(v['m']*(Z+DZ/2)).sum()/v['m'].sum(),k) for k,v in T.items() if v['spool']==s]
        print(s,'mass %.0f kg, polar inertia %.1f kg m2'%(sum(x[0] for x in L),sum(x[1] for x in L)))
        for m,J,z,k in L: print('   %-24s %7.1f kg %8.3f kg m2  at %6.0f mm'%(k,m,J,z))
