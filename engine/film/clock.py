"""The clock of the film: when things happen, how fast the shafts turn, where the camera is. Picture, captions and sound all read this file."""
import math
import numpy as np
FPS=24;LENGTH=26.0;N=int(round(FPS*LENGTH));SIZE=(1920,1080)
# ---------------------------------------------------------------- the clock: when things happen
T_TURN=0.35;T_OPEN=7.6;STAG=0.42;T_PANEL=2.7;T_FIRE=15.6;T_FULL=22.6
PANELS=['A','B','C','D','E']                                     # front case and first compressor, second compressor, pipes, hot cases, exhaust
UNLATCH=[T_OPEN+STAG*i for i in range(5)]
def sm(x): x=np.clip(x,0,1);return x*x*x*(x*(6*x-15)+10)
def spline(keys,t):
    """one smooth curve through all keys (natural cubic): no stop and go"""
    k=np.array([a for a,_ in keys],float);y=np.array([b for _,b in keys],float)
    if y.ndim==1: y=y[:,None]
    n=len(k);h=np.diff(k);A=np.zeros((n,n));R=np.zeros((n,y.shape[1]));A[0,0]=A[-1,-1]=1
    A[0,0],A[0,1]=2*h[0],h[0];R[0]=6*((y[1]-y[0])/h[0]);A[-1,-1],A[-1,-2]=2*h[-1],h[-1];R[-1]=6*(-(y[-1]-y[-2])/h[-1])      # start and end at rest
    for i in range(1,n-1): A[i,i-1:i+2]=h[i-1],2*(h[i-1]+h[i]),h[i];R[i]=6*((y[i+1]-y[i])/h[i]-(y[i]-y[i-1])/h[i-1])
    M=np.linalg.solve(A,R);t=np.clip(np.atleast_1d(t),k[0],k[-1]);i=np.clip(np.searchsorted(k,t,side='right')-1,0,n-2);a=(k[i+1]-t)[:,None];b=(t-k[i])[:,None];H=h[i][:,None]
    return M[i]*a**3/(6*H)+M[i+1]*b**3/(6*H)+(y[i]/H-M[i]*H/6)*a+(y[i+1]/H-M[i+1]*H/6)*b
# camera: time, position, point looked at, lens (mm), f-stop
CAM=[(0.0,(-1.75,-1.02,0.30),(0.06,-0.02,0.02),42,4.0),
     (3.2,(-1.95,-1.95,0.52),(0.25,0.0,0.02),38,5.6),
     (7.4,(1.55,-6.05,0.80),(2.12,0.0,-0.02),33,8.0),
     (10.4,(1.95,-6.00,0.86),(2.20,0.0,0.00),33,8.0),
     (13.0,(0.62,-2.25,0.78),(0.86,0.0,0.05),35,5.6),
     (15.7,(1.80,-1.72,0.62),(1.90,0.0,0.06),36,4.8),
     (18.0,(2.42,-1.78,0.60),(2.34,0.0,0.04),36,4.8),
     (20.2,(3.30,-2.95,0.80),(2.95,0.0,0.00),35,6.3),
     (22.0,(1.35,-4.95,1.02),(2.35,0.0,-0.02),34,8.0),
     (24.0,(-1.38,-5.72,1.20),(2.02,0.0,-0.10),35,8.0),
     (26.0,(-1.52,-5.78,1.22),(2.00,0.0,-0.10),35,8.0)]
def camera(t):
    p=spline([(k[0],k[1]) for k in CAM],t);a=spline([(k[0],k[2]) for k in CAM],t);l=spline([(k[0],k[3]) for k in CAM],t)[:,0];f=np.exp(spline([(k[0],math.log(k[4])) for k in CAM],t)[:,0])
    t=np.atleast_1d(t);d=np.linalg.norm(p-a,axis=1,keepdims=True)     # a rig that breathes a little
    j=np.stack([np.sin(2*np.pi*(0.31*t+0.1))+0.6*np.sin(2*np.pi*(0.53*t+0.7)),np.sin(2*np.pi*(0.27*t+0.4))+0.5*np.sin(2*np.pi*(0.61*t+0.2)),np.sin(2*np.pi*(0.37*t+0.9))+0.5*np.sin(2*np.pi*(0.47*t+0.5))],1)
    return p+j*0.0011*d,a+j[:,[1,2,0]]*0.0007*d,l,f
# shaft speeds, degrees per second as shown. true ratio power turbine : low : high = 3600 : 6400 : 10500
RATIO={'PT':3600/3600,'LP':6400/3600,'HP':10500/3600}
SLOW=16.0;FULL=330.0           # power turbine, degrees per second: while we look inside, and at full power
FINE=np.arange(-1.0,LENGTH+1.0001,1/960)
def pt_speed(t):
    s=SLOW*sm((t-T_TURN)/3.2);k=sm((t-T_FIRE-0.9)/(T_FULL-T_FIRE-0.9));return s*np.exp(k*math.log(FULL/SLOW))
ANG=np.concatenate([[0],np.cumsum((pt_speed(FINE)[1:]+pt_speed(FINE)[:-1])/2*np.diff(FINE))]);ANG-=np.interp(0,FINE,ANG)
def angle(t): return np.interp(t,FINE,ANG)
def panel(i,t):
    u=(np.asarray(t,float)-UNLATCH[i])/T_PANEL;out=0.42*sm(u/0.55)+1.05*sm((u-0.15)/0.85);up=3.5*sm((u-0.22)/0.78)**1.15;return np.stack([0*u,-out,up],1)
def heat(t): return sm((t-T_FIRE-0.5)/4.6)
def flame(t): return sm((t-T_FIRE)/0.55)*(0.62+0.38*sm((t-T_FIRE-1.0)/5))
def shutter(t): return 0.5+0.5*sm((t-16.7)/1.6)          # share of a frame the shutter stays open: longer as soon as the blades outrun the frame rate
def sweep(t): return -3.2+9.6*sm((t-0.9)/6.4)        # the lamp that runs along the closed casing

# ---------------------------------------------------------------- what else hangs on the clock
CAPTIONS=[(0.9,4.6,'SUPERPOWER','Independent CAD study of the engine'),
 (12.2,13.9,'LOW-PRESSURE COMPRESSOR','4 stages'),
 (14.05,15.5,'HIGH-PRESSURE COMPRESSOR','6 stages'),
 (15.75,17.75,'BURNER','Natural gas burns in the compressed air'),
 (17.95,19.7,'CORE TURBINES','They drive the two compressors'),
 (19.9,21.3,'POWER TURBINE','3 stages on a shaft of their own')]
T_READ=21.3
def power(t): return 42.0*sm((np.asarray(t,float)-T_READ-0.15)/(T_FULL-T_READ+0.25))

# ---------------------------------------------------------------- motion check:  clock.py probe.json   then run motion.py on it
def probe(path):
    import json
    t=np.arange(N)/FPS;p,a,l,f=camera(t);P=dict(fps=FPS,duration=LENGTH,heroSize=5.7,hits=[],contacts={},points={'camera':p.tolist(),'look':a.tolist()})
    for i in range(5): P['points']['panel_'+PANELS[i]]=panel(i,t).tolist()
    for k in RATIO: b=np.radians(angle(t)*RATIO[k]*0.02);P['points'][k+'_rim']=np.stack([0*b,np.cos(b),np.sin(b)],1).tolist()
    json.dump(P,open(path,'w'))
if __name__=='__main__':
    import sys
    probe(sys.argv[1])
