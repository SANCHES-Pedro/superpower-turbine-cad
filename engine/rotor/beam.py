"""Rotor dynamics with beam elements, for supports that are equally stiff all round.
Sideways motion is one complex number per point, x + i y, plus its slope: forward whirl turns with +i, backward whirl with -i.
M q'' + (C - i W G) q' + K q = unbalance * W^2, W = shaft speed. Shear, rotary inertia and gyroscopic effect are included.
beam.py runs the checks against published and textbook values."""
import os
for k in ('OMP','OPENBLAS','VECLIB_MAXIMUM','MKL'): os.environ.setdefault(k+'_NUM_THREADS' if k!='VECLIB_MAXIMUM' else k+'_THREADS','1')     # many threads make these small matrices 100 times slower
import copy
import numpy as np
from scipy.linalg import eigh
RPM=np.pi/30
class Rotor:
    def __init__(s,n): s.n=n;N=2*n;s.M=np.zeros((N,N));s.K=np.zeros((N,N));s.C=np.zeros((N,N));s.G=[];s.P=None
    def spool(s): s.G.append(np.zeros_like(s.M));return len(s.G)-1
    def beam(s,a,b,L,EI,GA,mA=0,mI=0,sp=0):
        """element between points a and b; mA, mI = mass and rotary inertia per length (0: the masses come from the CAD as points)"""
        f=12*EI/(GA*L*L) if GA else 0;d=[2*a,2*a+1,2*b,2*b+1];x=np.ix_(d,d)
        s.K[x]+=EI/(L**3*(1+f))*np.array([[12,6*L,-12,6*L],[6*L,(4+f)*L*L,-6*L,(2-f)*L*L],[-12,-6*L,12,-6*L],[6*L,(2-f)*L*L,-6*L,(4+f)*L*L]])
        if mA:
            R=mI/(30*L)*np.array([[36,3*L,-36,3*L],[3*L,4*L*L,-3*L,-L*L],[-36,-3*L,36,-3*L],[3*L,-L*L,-3*L,4*L*L]])
            s.M[x]+=mA*L/420*np.array([[156,22*L,54,-13*L],[22*L,4*L*L,13*L,-3*L*L],[54,13*L,156,-22*L],[-13*L,-3*L*L,-22*L,4*L*L]])+R;s.G[sp][x]+=2*R
    def mass(s,a,m,Id,Ip,sp=0): s.M[2*a,2*a]+=m;s.M[2*a+1,2*a+1]+=Id;s.G[sp][2*a+1,2*a+1]+=Ip
    def spring(s,a,k,c=0,b=None):
        for i,j,g in ((a,a,1),)+(((b,b,1),(a,b,-1),(b,a,-1)) if b is not None else ()): s.K[2*i,2*j]+=g*k;s.C[2*i,2*j]+=g*c
    def hinge(s,a,b,k):
        for i,j,g in ((a,a,1),(b,b,1),(a,b,-1),(b,a,-1)): s.K[2*i+1,2*j+1]+=g*k
    def tie(s,a,b,k=1e11,kr=1e9): s.spring(a,k,0,b);s.hinge(a,b,kr)
    def reduced(s,keep=60):
        """the same rotor described by its lowest modes at rest: far less work for sweeps (tune.py checks it against the full model)"""
        _,P=eigh(s.K,s.M,subset_by_index=[0,keep-1]);r=copy.copy(s);r.P=P;r.M,r.K,r.C=(P.T@a@P for a in (s.M,s.K,s.C));r.G=[P.T@g@P for g in s.G];return r
    def modes(s,W):
        """W = speed of every spool in rad/s -> eigenvalues and shapes, smallest frequency first"""
        N=len(s.M);D=s.C.astype(complex)
        for g,w in zip(s.G,W): D-=1j*w*g
        A=np.block([[np.zeros((N,N)),np.eye(N)],[-np.linalg.solve(s.M,s.K),-np.linalg.solve(s.M,D)]]);l,v=np.linalg.eig(A);o=np.argsort(abs(l.imag));v=v[:N,o];return l[o],v if s.P is None else s.P@v
    def response(s,W,U,w=None):
        """steady motion for unbalance U (kg m per point), turning with the first spool"""
        w=W[0] if w is None else w;Z=s.K-w*w*s.M+1j*w*s.C
        for g,x in zip(s.G,W): Z=Z+w*x*g
        F=np.zeros(2*s.n,complex);F[0::2]=U*w*w;return np.linalg.solve(Z,F) if s.P is None else s.P@np.linalg.solve(Z,s.P.T@F)
def criticals(R,ratio=lambda w:[w],sign=1,top=7000,loops=30):
    """speeds (rpm) where a whirl mode turns exactly as fast as the shaft, from K q = W^2 (M -+ G) q; ratio(W) = speed of every spool"""
    out=[]
    for k in range(8):
        w=100.
        for _ in range(loops):
            B=R.M-sign*sum(g*x/w for g,x in zip(R.G,ratio(w)));m,v=eigh(B,R.K);q=np.sort(1/m[m>1e-14])**.5      # K is positive, B may not be
            if k>=len(q): return out
            if abs(q[k]/w-1)<1e-7: break
            w=q[k]
        if w/RPM>top: return out
        out.append(w/RPM)
    return out
def damped(R,rpm,ratio=lambda w:[w],sign=1):
    """the same crossing with damping: speed (rpm), damping ratio, shape"""
    w=rpm*RPM
    for _ in range(12):
        l,v=R.modes(ratio(w));j=np.argmin(abs(sign*l.imag-w)+1e3*(sign*l.imag<1));n=sign*l[j].imag
        if abs(n/w-1)<1e-5: break
        w=n
    return w/RPM,-l[j].real/abs(l[j]),v[:,j]
def check():
    ok=True
    def test(what,got,want,tol):
        nonlocal ok;e=got/want-1;ok&=abs(e)<tol;print(f'  {what:58s} {got:10.1f}  reference {want:10.1f}  difference {100*e:+.2f} %')
    # 1. the test rotor of Nelson and McVaugh (1976): z in cm, inner and outer radius in cm
    T=[(0,0,.51),(1.27,0,1.02),(5.08,0,.76),(7.62,0,2.03),(8.89,0,2.03),(10.16,0,3.30),(10.67,1.52,3.30),(11.43,1.78,2.54),(12.70,0,2.54),(13.46,0,1.27),(16.51,0,1.27),(19.05,0,1.52),(22.86,0,1.52),(26.67,0,1.27),(28.70,0,1.27),(30.48,0,3.81),(31.50,0,2.03),(34.54,1.52,2.03),(35.50,0,0)]
    R=Rotor(len(T));R.spool()
    for i in range(len(T)-1):
        ri,ro=T[i][1]/100,T[i][2]/100;A=np.pi*(ro**2-ri**2);I=np.pi/4*(ro**4-ri**4);R.beam(i,i+1,(T[i+1][0]-T[i][0])/100,2.078e11*I,0,7806*A,7806*I)
    R.mass(4,1.401,.00136,.00203);R.spring(10,4.378e7);R.spring(14,4.378e7)
    f=criticals(R,top=6e4);b=criticals(R,sign=-1,top=6e4)
    for w,g,r in (('Nelson-McVaugh rotor, 1st backward critical speed, rpm',b[0],15470),('1st forward',f[0],17159),('2nd backward',b[1],46612),('2nd forward',f[1],49983)): test(w,g,r,.005)
    # 2. slender shaft on two pins: pi^2 sqrt(EI/mL^4)
    n=21;L=2.0;ro,ri=.06,.042;E,rho=2e11,7830.;A=np.pi*(ro**2-ri**2);I=np.pi/4*(ro**4-ri**4);R=Rotor(n);R.spool()
    for i in range(n-1): R.beam(i,i+1,L/(n-1),E*I,0,rho*A,1e-9)
    R.spring(0,1e13);R.spring(n-1,1e13);l,_=R.modes([0.]);test('plain shaft on two pins, 1st bending, rad/s',abs(l[0].imag),np.pi**2*(E*I/(rho*A*L**4))**.5,.002)
    # 3. one mass on spring and damper: peak of the unbalance response against the closed formula
    R=Rotor(2);R.spool();R.beam(0,1,.1,1e9,0);R.mass(0,300,1,1e-6);R.mass(1,300,1,1e-6);k,c=1e7,3e4;R.spring(0,k,c);R.spring(1,k,c);w=np.linspace(150,220,400);y=[abs(R.response([x],np.array([.001,.001]))[0]) for x in w]
    z=c/(2*(k*300)**.5);test('mass on spring and damper, peak motion, micrometres',max(y)*1e6,.001/300/(2*z*(1-z*z)**.5)*1e6,.002);print('all checks passed' if ok else 'CHECK FAILED');return ok
if __name__=='__main__': check()
