"""Stiffness of the spring cage in 3D: one bar with the closed rings at both ends, as a check of the bar formula in tune.py.
20-node bricks, reduced integration, one slice of 15 degrees laid flat; the thick bearing ring and the flange are taken as rigid. Takes ten seconds."""
import os
for v in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS'): os.environ[v]='2'
import numpy as np,scipy.sparse as sp,scipy.sparse.linalg as sl,itertools
E,NU=1.95e5,.3                                                         # N/mm2
D=np.zeros((6,6));D[:3,:3]=NU;D[range(3),range(3)]=1-NU;D*=E/((1+NU)*(1-2*NU));D[range(3,6),range(3,6)]=E/2/(1+NU)
N20=[(a,b,c) for a,b,c in itertools.product((-1,0,1),repeat=3) if (a==0)+(b==0)+(c==0)<=1]
def shape(r):
    N=np.empty(20);d=np.empty((20,3))
    for i,n in enumerate(N20):
        z=[k for k in range(3) if n[k]==0]
        if z:
            k=z[0];o=[q for q in range(3) if q!=k];f=1-r[k]**2;g=[1+r[q]*n[q] for q in o];N[i]=.25*f*g[0]*g[1];d[i,k]=-.5*r[k]*g[0]*g[1];d[i,o[0]]=.25*f*n[o[0]]*g[1];d[i,o[1]]=.25*f*g[0]*n[o[1]]
        else:
            g=[1+r[q]*n[q] for q in range(3)];s=sum(r[q]*n[q] for q in range(3))-2;N[i]=g[0]*g[1]*g[2]*s/8
            for q in range(3): a,b=[w for w in range(3) if w!=q];d[i,q]=n[q]*g[a]*g[b]*(s+g[q])/8
    return N,d
GP=[(np.array(p)/3**.5,shape(np.array(p)/3**.5)[1]) for p in itertools.product((-1,1),repeat=3)]
def solve(cols,thick,zs,pos,exists,periodic,move):
    """structured grid of bricks; pos maps grid indices to a place; returns the force for a unit shift of the far end"""
    I,J,K=len(cols)-1,len(thick)-1,len(zs)-1;num={};X=[]
    def node(i,j,k):
        ii=0 if periodic and i==2*I else i
        key=(ii,j,k)
        if key not in num: num[key]=len(X);X.append(pos(i if not(periodic and i==2*I) else 0,j,k))
        return num[key],np.array(pos(i,j,k))
    R,C,V=[],[],[]
    for i,j,k in itertools.product(range(I),range(J),range(K)):
        if not exists(i,k): continue
        q=[node(2*i+1+a,2*j+1+b,2*k+1+c) for a,b,c in N20];e=np.array([m for m,_ in q]);x=np.array([m for _,m in q]);ke=np.zeros((60,60))
        for _,d in GP:
            Jm=d.T@x;g=d@np.linalg.inv(Jm).T;B=np.zeros((6,60));B[0,0::3]=g[:,0];B[1,1::3]=g[:,1];B[2,2::3]=g[:,2];B[3,0::3]=g[:,1];B[3,1::3]=g[:,0];B[4,1::3]=g[:,2];B[4,2::3]=g[:,1];B[5,0::3]=g[:,2];B[5,2::3]=g[:,0];ke+=B.T@D@B*np.linalg.det(Jm)
        f=(3*e[:,None]+np.arange(3)).ravel();R.append(np.repeat(f,60));C.append(np.tile(f,60));V.append(ke.ravel())
    n=3*len(X);A=sp.csr_matrix((np.concatenate(V),(np.concatenate(R),np.concatenate(C))),shape=(n,n));Z=np.array(X)[:,2];lo=np.where(Z<Z.min()+1e-6)[0];hi=np.where(Z>Z.max()-1e-6)[0]
    u=np.zeros(n);u[3*hi+move]=1;fix=np.zeros(n,bool);fix[(3*np.r_[lo,hi][:,None]+np.arange(3)).ravel()]=True;fr=~fix;u[fr]=sl.spsolve(A[fr][:,fr].tocsc(),-(A[fr][:,fix]@u[fix]));return (A@u)[3*hi+move].sum(),n
grid=lambda g:np.sort(np.r_[g,(g[1:]+g[:-1])/2])
# check: a straight bar held at both ends against the formula with bending and shear
B0,H0,L0=8.5,6.,98.;c=grid(np.linspace(-B0/2,B0/2,3));t=grid(np.linspace(0,H0,3));z=grid(np.linspace(0,L0,25));P=lambda i,j,k:(c[i],t[j],z[k])
for m,I0 in ((1,B0*H0**3/12),(0,H0*B0**3/12)):
    k,n=solve(c[::2],t[::2],z[::2],P,lambda i,k:True,False,m);print('straight bar, %s: 3D %.1f N/mm, formula %.1f'%(('radial','sideways')[m==0],k,1/(L0**3/12/E/I0+1.2*L0*2.6/(E*B0*H0))))
# the slice of the cage: 6 mm of closed tube, slots of 98 mm with 6 mm round corners, 6 mm of closed tube; thick ring and flange beyond that taken as rigid
PIT=2*np.pi*126/24;W=2*(16.45-12.22);END,RO=6.,6.;half=lambda e:W/2+(RO-np.sqrt(max(RO**2-(RO-e)**2,0)) if e<RO else 0)
def cage(nb,ns,nt,nl,nr):
    zz=grid(np.r_[np.linspace(0,END,3),END+RO*(1-np.cos(np.linspace(0,np.pi/2,nr+1)))[1:],END+np.linspace(RO,98-RO,nl+1)[1:],END+98-RO*(1-np.cos(np.linspace(np.pi/2,0,nr+1)))[1:],END+98+np.linspace(0,END,3)[1:]]);t=grid(np.linspace(0,6,nt+1));I=nb+2*ns
    def pos(i,j,k):
        zk=zz[k];e=min(zk-END,END+98-zk);h=half(max(e,0)) if e>=0 else W/2+RO;s=i/2
        y=-PIT/2+(PIT/2-h)*s/ns if s<ns else h*(2*(s-ns)/nb-1) if s<=ns+nb else h+(PIT/2-h)*(s-ns-nb)/ns
        return y,t[j],zk
    mid=(zz[:-2:2]+zz[2::2])/2;ex=lambda i,k:(ns<=i<ns+nb) or not END<mid[k]<END+98
    return [solve(np.arange(I+1),t[::2],zz[::2],pos,ex,True,m) for m in (1,0)]
import sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import tune
for a in ((4,1,2,18,3),(6,2,3,26,5)): (r,n),(s,_)=cage(*a);print('cage slice, %d unknowns: radial %.1f, sideways %.1f N/mm -> whole cage %.2f kN/mm = %.3f of the bar formula'%(n,r,s,12*(r+s)/1e3,12*(r+s)*1e3/tune.cage()),flush=True)
