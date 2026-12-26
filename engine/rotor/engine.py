"""The low-pressure and the high-pressure rotor of this engine as beams, with the masses from the CAD. The rear low-pressure bearing sits either
in the plain cone of version 1 (rigid) or on a spring cage with an oil film (squeeze-film damper) next to it.
Stiffness of bearings, frames and oil are textbook values, not Boom data."""
import sys,os,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
import beam,masses          # beam first: it sets the maths library to one thread
import numpy as np
from scipy.linalg import eigh
from beam import RPM
FULL_LP,FULL_HP=6400.,10500.
def ratio(w): return [w,FULL_HP*RPM*(max(w,1e-3)/(FULL_LP*RPM))**.40]              # two-spool operating line: the core leads at low speed
E={'ti':1.10e11,'steel':1.95e11,'nickel':1.80e11};NU=.31
BALL,ROLLER,FRAME_A,FRAME_B,FRAME_C=2.0e8,4.0e8,3.0e8,3.0e8,2.0e8                  # N/m: ball and roller bearings, front, middle and turbine frame
M_CAGE,M_HOUSING=17.,45.                                                          # kg: 6 of steel moving with the bearing's outer ring and about 11 that the oil film adds; housing with seal and cap
LP_SHAFT=[(62,.066),(930,.066),(938,.060),(2370,.060),(2376,.066),(2420,.066),(2426,.060),(2560,.060),(2568,.066),(2636,.066),(2640,.062),(2774,.062)];BORE=.042
def tube(ro,ri,e): return e*np.pi/4*(ro**4-ri**4),e/(2*(1+NU))*np.pi*(ro+ri)/2*(ro-ri)
def shell(r,t,a,e): c=np.cos(a);return e*np.pi*r**3*t*c**3,e/(2*(1+NU))*np.pi*r*t*c        # wall of a cone, a = angle to the axis
def web(b,a,h,e): return e*h**3/np.interp(b/a,[.1,.2,.3,.4,.5,.6,.7,.8,.9],[1.403,.820,.500,.301,.169,.084,.035,.010,.002])   # disc web tilting between radius b and a (Roark)
TABLE={}
def model(cage=None,film=0.,own=.02):
    """cage = stiffness of the spring cage in N/m (None: rigid seat), film = damping of the oil film in N s/m, own = damping ratio every mode has without a damper (joints, bearings, frames: my assumption)"""
    Z=[];X=[];pt=lambda z:(Z.append(z),len(Z)-1)[1]
    def cone(a,b,z0,r0,z1,r1,t,e,k=3):
        al=np.arctan2(abs(r1-r0),z1-z0);p=[a]+[pt(z0+(z1-z0)*i/k) for i in range(1,k)]+[b]
        for i in range(k): r=r0+(r1-r0)*(i+.5)/k;X.append((p[i],p[i+1],(z1-z0)/k/1000,*shell(r/1000,t/1000,al,e)))
    # low-pressure shaft
    sh=[62,96,126]+list(np.linspace(220,900,8))+[938]+list(np.linspace(1060,2300,11))+[2398,2480,2560,2604,2650,2690,2730,2774];S=[pt(z) for z in sh]
    for i in range(len(sh)-1): ro=np.interp((sh[i]+sh[i+1])/2,*zip(*LP_SHAFT));X.append((S[i],S[i+1],(sh[i+1]-sh[i])/1000,*tube(ro,BORE,E['steel'])))
    at=lambda z:S[sh.index(z)]
    # compressor drum
    t=E['ti'];d=[pt(z) for z in (84,96,124,190,205,385,548,698,712,838,880,924)];X+=[(d[0],d[1],.012,*tube(.0836,.0664,t)),(d[1],d[2],.028,*tube(.0836,.0664,t))]
    cone(d[2],d[3],124,84,190,236,10,t)
    for a,b,L in ((4,5,.180),(5,6,.163),(6,7,.150)): X.append((d[a],d[b],L,*shell(.37,.0075,0,t)))
    cone(d[8],d[9],712,262,838,96,10,t);X+=[(d[9],d[10],.042,*tube(.094,.082,t)),(d[10],d[11],.044,*tube(.094,.082,t))]
    # low-pressure turbine: two discs, cone, tube on the shaft end
    n=E['nickel'];u=[pt(z) for z in (2500,2620,2628,2664,2690,2730)];X.append((u[0],u[1],.120,*shell(.309,.0052,0,n)));cone(u[2],u[3],2628,176,2652,120,8.8,n,2);X+=[(u[3],u[4],.026,*tube(.080,.0662,n)),(u[4],u[5],.040,*tube(.080,.0662,n))]
    # high-pressure rotor
    h=[pt(z) for z in (1150,1172,1222,1306,1318,1436,1527,1604,1672,1733,1796,1872,2060,2242,2256,2322,2330,2342,2384,2398)]
    X+=[(h[0],h[1],.022,*tube(.0972,.0868,t)),(h[1],h[2],.050,*tube(.0972,.0868,t))];cone(h[2],h[3],1222,97,1306,160,8.8,t);zz=[1318,1436,1527,1604,1672,1733,1796]
    for i in range(6): X.append((h[4+i],h[5+i],(zz[i+1]-zz[i])/1000,*shell((.228,.247,.260,.269,.275,.277)[i],(.0056,.005,.0046,.0044,.0044,.0064)[i],0,t if i<2 else n)))
    cone(h[10],h[11],1796,277,1872,196,7.2,n);X+=[(h[11],h[12],.188,*shell(.193,.0084,0,n)),(h[12],h[13],.182,*shell(.193,.0084,0,n)),(h[13],h[14],.014,*shell(.196,.012,0,n)),(h[14],h[15],.066,*shell(.198,.009,.17,n))];cone(h[17],h[18],2342,168,2384,104,8.4,n);X.append((h[18],h[19],.014,*tube(.1082,.0998,n)))
    ring,house=pt(2730),pt(2731);R=beam.Rotor(len(Z));lp,hp=R.spool(),R.spool()
    for a,b,L,EI,GA in X: R.beam(a,b,L,EI,GA)
    for a,b in ((at(96),d[1]),(at(126),d[2]),(at(2690),u[4]),(at(2730),u[5])): R.tie(a,b)      # splines
    for a,b,k in ((d[3],d[4],web(.236,.350,.013,t)),(d[7],d[8],web(.262,.390,.0115,t)),(u[1],u[2],web(.176,.309,.016,n)),(h[3],h[4],web(.160,.220,.009,t)),(h[15],h[16],web(.204,.320,.022,n)),(h[16],h[17],web(.168,.320,.022,n))): R.spring(a,1e11,0,b);R.hinge(a,b,k)
    # masses: every CAD slice goes to its two neighbours on its own chain
    T=TABLE.setdefault('t',None) or TABLE.update(t=masses.table()) or TABLE['t'];U=np.zeros(len(Z));tot={'LP':0,'HP':0}
    for name,q in T.items():
        if q['spool']=='PT': continue
        c=S if name.startswith(('lp_shaft','brg_lp')) else d if name.startswith('lpc') else u if name.startswith('lpt') else h;c=sorted(c,key=lambda i:Z[i]);zc=np.array([Z[i] for i in c],float);sp=lp if q['spool']=='LP' else hp
        for i in np.where(q['m']>1e-9)[0]:
            z=min(max(masses.Z[i]+masses.DZ/2,zc[0]),zc[-1]);k=min(np.searchsorted(zc,z,side='right')-1,len(c)-2);f=(z-zc[k])/(zc[k+1]-zc[k])
            for a,g in ((c[k],1-f),(c[k+1],f)): R.mass(a,g*q['m'][i],g*q['J'][i]/2+1e-9,g*q['J'][i],sp);U[a]+=g*q['m'][i]*(sp==lp)
            tot[q['spool']]+=q['m'][i]
    for a in range(len(Z)):
        if R.M[2*a,2*a]==0: R.mass(a,1e-4,1e-7,0)
    # bearings: stiffness of the bearing in series with the frame that carries it
    ser=lambda *k:1/sum(1/x for x in k);R.spring(d[0],ser(ROLLER,FRAME_A));R.spring(d[10],ser(BALL,FRAME_B));R.spring(h[1],ser(BALL,FRAME_B));R.spring(at(2398),3e8,0,h[19])
    R.spring(at(2730),ROLLER,0,ring);R.spring(ring,1e10 if cage is None else cage,0,house);R.spring(house,FRAME_C)
    R.mass(ring,M_CAGE,.05,0);R.mass(house,M_HOUSING,.5,0);R.K[2*ring+1,2*ring+1]+=1e6;R.K[2*house+1,2*house+1]+=1e6
    w2,P=eigh(R.K,R.M);B=R.M@P;R.C+=(B*(2*own*np.sqrt(w2)))@B.T
    if cage: R.spring(ring,0,film,house)
    R.Z=np.array(Z,float);R.S=S;R.sh=sh;R.at=at;R.ring=ring;R.house=house;R.mass_by=tot;R.U=U*2.5e-3/(FULL_LP*RPM);return R      # unbalance grade G2.5 at full speed, all on one side
def peaks(x,y): return [i for i in range(1,len(y)-1) if y[i]>y[i-1] and y[i]>=y[i+1]]
def Q(x,y,i):
    """amplification: speed of the peak over the width of the peak at 0.707 of its height (API 617)"""
    h=y[i]/2**.5;a=i
    while a>0 and y[a]>h: a-=1
    b=i
    while b<len(y)-1 and y[b]>h: b+=1
    if y[a]>h or y[b]>h: return None
    xa=np.interp(h,[y[a],y[a+1]],[x[a],x[a+1]]);xb=np.interp(h,[y[b],y[b-1]],[x[b],x[b-1]]);return x[i]/(xb-xa)
def sweep(R,x): return np.array([R.response(ratio(n*RPM),R.U) for n in x])          # rows = speeds in rpm
if __name__=='__main__':
    R=model();print('masses',{k:round(v) for k,v in R.mass_by.items()},'points',R.n);x=np.arange(200,8001,20.)
    for name,sg in (('forward',1),('backward',-1)): print(name,'critical speeds, rigid seat:',[round(c) for c in beam.criticals(R,ratio,sg,9000)])
    y=sweep(R,x);mid=2*R.S[R.sh.index(sorted(R.sh,key=lambda z:abs(z-1700))[0])]
    for nm,a in (('middle of the shaft',mid),('rear bearing, shaft',2*R.at(2730)),('low-pressure turbine',2*R.at(2560))):
        v=abs(y[:,a])*1e6;print(nm,[(int(x[i]),'%.0f um'%v[i],'Q %.1f'%(Q(x,v,i) or 0)) for i in peaks(x,v)])
