"""Plan of the 5 second clip about the rear low-pressure bearing: shaft speed, turn angle and the calculated motion for every picture.
bearing_plan.py RESULT.json PLAN.json      RESULT.json comes from engine/rotor/tune.py"""
import sys,json
import numpy as np
from scipy.interpolate import PchipInterpolator
FPS,DUR=30,5.0
MOTION=900.0                                   # the real motion is about 4 thousandths of a millimetre
GAP=43.0                                       # the oil gap is 0.15 mm, drawn as 6.5 mm
def plan(R):
    n=int(FPS*DUR);t=np.arange(n)/FPS;rpm=PchipInterpolator([0,1.0,2.0,3.0,4.2,5.0],[600,1450,2250,3100,4500,4500])(t)
    turns=.37+.33*(rpm/4500)**.8;th=2*np.pi*np.r_[0,np.cumsum((turns[1:]+turns[:-1])/2/FPS)]            # slow motion, at most 8.4 degrees from picture to picture: the shaft nut has 12 slots, faster would look like turning backwards
    x=np.array(R['x']);q=np.array(R['q']);q=q[...,0]+1j*q[...,1];Q=np.array([np.interp(rpm,x,q[:,k].real)+1j*np.interp(rpm,x,q[:,k].imag) for k in range(q.shape[1])]).T
    u=Q*np.exp(1j*th)[:,None]*1e-6*MOTION                                                                                          # metres in the picture
    return dict(fps=FPS,rpm=rpm.tolist(),turn=th.tolist(),z=R['z'],shaft=[[[v.real,v.imag] for v in r[:-2]] for r in u],ring=[[v.real,v.imag] for v in u[:,-2]],house=[[v.real,v.imag] for v in u[:,-1]])
if __name__=='__main__':
    P=plan(json.load(open(sys.argv[1])));json.dump(P,open(sys.argv[2],'w'));a=np.hypot(*np.array(P['ring']).T)*1e3;print('pictures',len(P['rpm']),'turns %.1f'%(P['turn'][-1]/2/np.pi),'ring motion in the picture, mm: ',np.round(a[::12],2),'rpm',np.round(np.array(P['rpm'][::12])))
