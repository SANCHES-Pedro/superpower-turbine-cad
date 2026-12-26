"""How far the result moves when my estimated values are wrong: each one halved and doubled, everything else as in tune.py"""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import engine as G,beam,tune
import numpy as np
from beam import RPM
x=np.r_[np.arange(700,4500,25.),np.arange(4500,6401,50.)]
def case(name,**kw):
    old={k:getattr(G,k) for k in kw}
    for k,v in kw.items(): setattr(G,k,v)
    out=[]
    for c,f in ((None,0),(tune.CAGE,tune.FILM)):
        R=G.model(c,f).reduced(60);m=abs(G.sweep(R,x)[:,2*R.S[R.sh.index(min(R.sh,key=lambda z:abs(z-1680)))]])*1e6;k=x<4500;p=G.peaks(x[k],m[k]);i=max(p,key=lambda j:m[j]) if p else int(np.argmax(m[k]));d=beam.damped(R,x[i],G.ratio);out.append((x[i],m[i],100*d[1],m[~k].max()))
    for k,v in old.items(): setattr(G,k,v)
    a,b=out;print(f'{name:44s} old: {a[0]:5.0f} rpm {a[1]:5.0f} um {a[2]:4.1f} %   new: {b[0]:5.0f} rpm {b[1]:5.1f} um {b[2]:5.1f} %   running range {a[3]:4.0f} -> {b[3]:3.0f} um',flush=True)
if __name__=='__main__':
    case('as estimated')
    for k,n in (('FRAME_A','front frame'),('FRAME_B','middle frame'),('FRAME_C','rear frame'),('BALL','ball bearings'),('ROLLER','roller bearings')): v=getattr(G,k);case(n+' half as stiff',**{k:v/2});case(n+' twice as stiff',**{k:v*2})
    case('shaft steel 10 % softer',E=dict(G.E,steel=G.E['steel']*.9));case('other core speed at part load',ratio=lambda w:[w,G.FULL_HP*RPM*(max(w,1e-3)/(G.FULL_LP*RPM))**.6])
