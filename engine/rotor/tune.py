"""Rear low-pressure bearing: spring cage and oil film, chosen so that the first critical speed is crossed without a real peak.
tune.py [OUT.json] [--map]   writes the curves for the clip and prints the numbers; --map adds the damping for other stiffness and oil values"""
import sys,os,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import engine as G,beam
import numpy as np
from beam import RPM
# spring cage, as in engine/core/core.gsl: 24 bars, 8.5 mm wide, 6 mm high, slots 98 mm long with 6 mm round ends; both ends of a bar stay parallel
BARS,B,H,L,ROUND,E_CAGE=24,8.5e-3,6e-3,98e-3,6e-3,1.95e11
def cage():
    z=np.linspace(0,L,4001);e=np.minimum(z,L-z);b=B+2*np.where(e<ROUND,ROUND-np.sqrt(np.maximum(ROUND**2-(ROUND-e)**2,0)),0);k=0
    for I in (b**3*H/12,b*H**3/12): f=(L/2-z)**2/(E_CAGE*I)+1.2*2.6/(E_CAGE*b*H);k+=1/((f[1:]+f[:-1])/2*np.diff(z)).sum()      # bending and shear
    return BARS/2*k
ENDS=.875                                             # the closed rings at both ends of the bars give a little: 3D calculation in cage3d.py
CAGE=cage()*ENDS
# oil film: radius, length, gap, viscosity of turbine oil at about 80 C; open ends, full film: pi mu R (L/c)^3. Piston rings at both ends hold the oil back
R_F,L_F,GAP,MU,SEAL=.130,.036,.15e-3,.0078,2.3
OPEN=np.pi*MU*R_F*(L_F/GAP)**3;FILM=OPEN*SEAL
RUN=(4500,6400)
def reduced(*a):
    """rotor described by its lowest modes, after a check against the full model at three speeds"""
    R=G.model(*a);r=R.reduced(84);x=[1500,2500,6000];p,q=G.sweep(R,x),G.sweep(r,x);e=max(abs(i-j)[0::2].max()/abs(i[0::2]).max() for i,j in zip(p,q));assert e<.01,e;return r
def worst(r):
    """the least damped forward mode that meets the 1x line below the running range: (rpm, damping ratio)"""
    best=(0,1.)
    for n in np.arange(900,4500,100.):
        l,_=r.modes(G.ratio(n*RPM));m=l[(l.imag>0)&(abs(l.imag/RPM-n)<=100)]
        for a in m:
            z=-a.real/abs(a)
            if z<best[1]: best=(a.imag/RPM,z)
    return best
def crossing(r,n=2300.):
    """where the first bending mode meets the 1x line, damping included: (rpm, damping ratio)"""
    for _ in range(30): l,_v=r.modes(G.ratio(n*RPM));m=[a for a in l if a.imag>0 and -a.real<.6*abs(a)];a=min(m,key=lambda q:abs(q.imag/RPM-n));n=a.imag/RPM
    return n,-a.real/abs(a)
if __name__=='__main__':
    x=np.arange(100,6601,25.);run=(x>=RUN[0])&(x<=RUN[1]);A=reduced();N=reduced(CAGE,FILM);mid=2*A.S[A.sh.index(min(A.sh,key=lambda z:abs(z-1680)))];out=dict(x=x.tolist(),run=RUN)
    print('spring cage %.1f kN/mm, oil film %.0f kN s/m (open ends %.0f)'%(CAGE/1e6,FILM/1e3,OPEN/1e3))
    for nm,R in (('before',A),('after',N)):
        c=beam.criticals(R,G.ratio,1,7000);y=G.sweep(R,x);m=abs(y[:,mid])*1e6;p=G.peaks(x,m);i=p[0];q=G.Q(x,m,i);b=2*R.at(2730);out[nm]=dict(mid=m.tolist(),peak=[x[i],m[i]],Q=q,crit=c)
        print(nm,'| undamped criticals',[round(v) for v in c],'| peak %d rpm %.0f um, amplification %s'%(x[i],m[i],'%.1f'%q if q else 'too flat to measure'),'| all peaks',[int(x[j]) for j in p],'| running range: shaft %.0f um, turbine %.0f um'%(m[run].max(),abs(y[run][:,2*R.at(2560)]).max()*1e6))
        print('      at the peak: shaft in the bearing %.1f um, outer ring %.1f um, ring against housing %.1f um, force on the frame %.0f N; largest force in the running range %.0f N'%(abs(y[i,b])*1e6,abs(y[i,2*R.ring])*1e6,abs(y[i,2*R.ring]-y[i,2*R.house])*1e6,abs(y[i,2*R.house])*G.FRAME_C,abs(y[run][:,2*R.house]).max()*G.FRAME_C))
        n,z=crossing(R);out[nm]['cross']=[n,z];print('      first bending mode meets the 1x line at %.0f rpm with %.1f %% damping'%(n,100*z))
        # Campbell lines: forward modes below 120 Hz that are not damped away
        F=[];zs=np.arange(0,6601,150.)
        for n in zs:
            l,v=R.modes(G.ratio(max(n,1)*RPM));F.append([(round(a.imag/2/np.pi,2),round(-a.real/abs(a),4)) for a in l if 6<a.imag<2*np.pi*140])
        out[nm]['camp']=[zs.tolist(),F]
        if nm=='after':
            out['z']=[z for z in R.sh if z>=2480];k=[2*R.at(z) for z in out['z']]+[2*R.ring,2*R.house];out['q']=[[[round(v.real*1e6,3),round(v.imag*1e6,3)] for v in r[k]] for r in y]
            f=G.model(CAGE,FILM);g=np.zeros(2*f.n);g[0::2]=np.diag(f.M)[0::2]*9.81;s=np.linalg.solve(f.K,g);print('      weight on the rear bearing %.0f N, the cage sags %.2f mm under it (so it is machined off centre by that much); stress in the bars %.0f MPa'%(s[2*R.house]*G.FRAME_C,(s[2*R.ring]-s[2*R.house])*1e3,3*E_CAGE*B*(s[2*R.ring]-s[2*R.house])/L**2/1e6))
    for f in (.5,.7,1.5,2):
        R=reduced(CAGE,FILM*f);m=abs(G.sweep(R,x)[:,mid])*1e6;p=G.peaks(x,m);q=G.Q(x,m,p[0]);print('oil damping x %.1f: peak %.0f um at %d rpm, amplification %s, running range %.0f um'%(f,m[p[0]],x[p[0]],'%.1f'%q if q else 'too flat',m[run].max()))
    if '--map' in sys.argv:
        print('damping of the mode at the first crossing, %, and its speed (rpm), for cage stiffness (rows, kN/mm) and oil damping (columns, kN s/m)');fs=(25,50,75,100,150,250);print('       '+''.join('%14d'%f for f in fs));out['map']=[]
        for k in (5,10,15,20,30,50,100):
            row=[]
            for f in fs:
                r=G.model(k*1e6,f*1e3).reduced(60);n,z=worst(r);row.append((round(100*z,1),round(n)))
            out['map'].append([k,row]);print('%6d '%k+''.join('%7.1f @%5d'%q for q in row))
    out['cage'],out['film']=CAGE/1e6,FILM/1e3
    if len(sys.argv)>1 and sys.argv[1]!='--map': json.dump(out,open(sys.argv[1],'w'))
