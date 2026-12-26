"""The soundtrack, computed from the same clock as the picture. One fixed gain and a peak limiter bring it to -14 LUFS.   sound.py OUT.wav"""
import re,sys,os,wave,subprocess,json
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
from clock import *
SR=48000;n=round(SR*LENGTH);T=np.arange(n)/SR;rng=np.random.default_rng(7);mix=np.zeros((n,2))
def put(s,at=0.0,gain=1.0,pan=0.0):
    i=round(at*SR)
    if i>=n: return
    s=s[:n-i]*gain;pan=pan if np.isscalar(pan) else pan[:len(s)];mix[i:i+len(s),0]+=s*np.sqrt((1-pan)/2);mix[i:i+len(s),1]+=s*np.sqrt((1+pan)/2)
def noise(sec,lo,hi,tilt=0.0):
    m=round(sec*SR);f=np.fft.rfftfreq(m,1/SR);w=(f>lo)&(f<hi);g=np.where(w,1.0,0.0)*np.where(f>0,(np.maximum(f,1)/max(lo,20))**(-tilt),0);x=np.fft.irfft(np.fft.rfft(rng.standard_normal(m))*g,m);return x/np.abs(x).max()
def lfo(rate,depth,ph=0): return 1+depth*np.sin(2*np.pi*rate*T+ph)
db=lambda x:10**(x/20)
v=np.interp(T,FINE,pt_speed(FINE))                       # power-turbine speed as shown
s1=np.clip(v/SLOW,0,1);s2=np.log(np.maximum(v,SLOW)/SLOW)/np.log(FULL/SLOW)      # 0..1 cranking, then 0..1 from idle to full power
end=1-sm((T-(LENGTH-0.9))/0.9)
def tone(f): return 2*np.pi*np.cumsum(f)/SR
# room
put(noise(LENGTH,40,380,0.3),0,db(-37));put(np.sin(2*np.pi*60*T)+0.4*np.sin(2*np.pi*120*T+1),0,db(-50))
# shafts: high-pressure whine and low-pressure growl, pitch follows the speed
fh=95+150*s1**1.4+1750*s2**1.5;ph=tone(fh*lfo(4.3,0.0018))
wh=sum(a*np.sin(r*ph+o) for r,a,o in ((1,1,0),(1.272,.55,1.1),(1.541,.42,2.2),(2.0,.28,.4),(2.757,.16,1.9),(3.97,.08,.7)))
put(wh*(0.10*s1+0.55*s2**0.9)*lfo(0.7,0.12)*end,0,db(-19),0.12*np.sin(2*np.pi*0.07*T))
fl=34+26*s1+95*s2**1.2;pl=tone(fl*lfo(3.1,0.002,1));gr=sum(np.sin(k*pl+k*k*0.7)/k**1.15 for k in range(1,12))
put(gr*(0.16*s1+0.75*s2)*end,0,db(-20),-0.08)
# air going through
b=[noise(LENGTH,lo,hi) for lo,hi in ((180,700),(600,1900),(1700,5200),(4800,11000))];w=[0.17*s1+0.68*s2,0.07*s1+0.68*s2**1.2,0.03*s1+0.50*s2**1.6,0.22*s2**2.2]
for i,(x,g) in enumerate(zip(b,w)): put(x*g*lfo(0.23+0.11*i,0.15,i)*end,0,db(-17-1.5*i),(-0.35,0.3,-0.2,0.35)[i])
# panels: latch, then the air they push
def clack(p):
    t=np.arange(round(0.5*SR))/SR;m=sum(a*np.sin(2*np.pi*p*r*t+r)*np.exp(-t*d) for r,a,d in ((1,1,26),(2.76,.6,38),(5.4,.42,60),(8.9,.25,90)));c=noise(0.5,1200,9000)*np.exp(-t*210);body=np.sin(2*np.pi*(92*t+5*(1-np.exp(-t*50))/50*10))*np.exp(-t*22);return (0.55*m+0.8*c+0.9*body)*np.minimum(1,t/0.0008)
for i,u in enumerate(UNLATCH):
    q=(-0.5,-0.15,0.05,0.2,0.5)[i];put(clack(310*rng.uniform(.93,1.07)),u-0.02,db(-9+0.25*i),q);put(clack(470*rng.uniform(.93,1.07)),u+0.075,db(-15),q)
    m=round(T_PANEL*SR);x=np.linspace(0,1,m);e=np.sin(np.pi*np.clip(x*1.15,0,1))**2;put(noise(T_PANEL,140,520)*e*(1-x)+noise(T_PANEL,420,1500)*e*x*0.6,u,db(-15),np.linspace(q,q*0.4,m))
# spark, light-off, burner
for i,a in enumerate(np.arange(T_FIRE-1.02,T_FIRE-0.02,0.145)):
    t=np.arange(round(0.06*SR))/SR;put(noise(0.06,2500,12000)*np.exp(-t*170),a,db(-21+0.7*i),0.1)
t=np.arange(round(2.4*SR))/SR;wo=np.sin(2*np.pi*(43*t+2.2*(1-np.exp(-t*9))))*np.exp(-t*2.6)*np.minimum(1,t/0.018)+0.7*noise(2.4,60,650,0.4)*np.exp(-t*3.3)*np.minimum(1,t/0.03);put(wo,T_FIRE-0.01,db(-5.5))
fl_=flame(T);rr=noise(LENGTH,45,420,0.45)*(1+0.35*noise(LENGTH,3,14));put(rr*fl_*(0.55+0.6*s2)*end,0,db(-13),0.05)
# power turbine: 60 turns a second at full power, so the hum is a true 60 Hz
k=sm((T-19.6)/3.2);put(sum(a*np.sin(2*np.pi*60*h*T+h) for h,a in ((1,1),(2,.7),(3,.32),(4,.2),(6,.1)))*k*end,0,db(-17))
# a slow chord under it: open fifth while cold, turns major when the power arrives
def pad(f,g,p): return sum(np.sin(2*np.pi*f*(1+c)*T+p*7+c*900)*w for c,w in ((-0.0021,.5),(0,.8),(0.0024,.5)))*g*(1+0.10*np.sin(2*np.pi*0.11*T+p))
in1=sm((T-0.2)/3);cold=0.42*in1*(1-0.35*sm((T-T_FIRE)/1.5));warm=sm((T-T_READ+0.3)/1.9)
for f,g,p in ((73.42,cold+0.6*warm,0),(110.0,0.75*cold+0.5*warm,1),(146.83,0.42*cold+0.6*warm,2),(174.61,0.13*in1*sm((T-10)/3)*(1-sm((T-18.5)/2.0)),3),(185.0,0.55*warm,4),(220.0,0.42*warm,5),(293.66,0.30*warm,6),(440.0,0.12*warm,7)): put(pad(f,g,p)*end,0,db(-22),(-1)**p*0.25*(p>1))
t=np.arange(round(2.3*SR))/SR;put(np.sin(2*np.pi*(55*t+1.0*(1-np.exp(-t*12))))*np.exp(-t*2.4)*np.minimum(1,t/0.01),T_FULL-0.05,db(-12))
a=round(0.03*SR);mix[:a]*=np.linspace(0,1,a)[:,None];z=round(0.25*SR);mix[-z:]*=(0.5+0.5*np.cos(np.linspace(0,np.pi,z)))[:,None]
mix=np.tanh(mix*1.15)/1.15;mix*=0.8/np.abs(mix).max()
out=sys.argv[1];raw=out[:-4]+'_raw.wav'
with wave.open(raw,'wb') as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype('<i2').tobytes())
def loud(p):
    """integrated loudness from the formula in ITU-R BS.1770-4 (ffmpeg's loudnorm reads 1.5 dB high on this track); true peak and range from ffmpeg's ebur128"""
    from scipy.signal import lfilter
    w=wave.open(p);x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768;y=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,0.73248077421585],x,axis=0);y=lfilter([1,-2,1],[1,-1.99004745483398,0.99007225036621],y,axis=0)
    c=np.concatenate([[0],np.cumsum((y**2).sum(1))]);k=np.arange(0,len(y)-19199,4800);z=(c[k+19200]-c[k])/19200;l=lambda q:-0.691+10*np.log10(np.maximum(q,1e-12));z=z[l(z)>-70];i=l(z[l(z)>l(z.mean())-10].mean())
    e=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;e=e[e.rindex('Summary'):]
    return float(i),float(re.search(r'Peak:\s*(-?[\d.]+)',e)[1]),float(re.search(r'LRA:\s*(-?[\d.]+)',e)[1])
g=0.0
for _ in range(3):        # fixed gain, then a limiter that only touches the highest peaks
    g+=-14.0-loud(out if _ else raw)[0];subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-i',raw,'-af',f'volume={g:.2f}dB,aresample=192000,alimiter=limit=0.82:level=false:attack=3:release=80,aresample={SR}','-t',str(LENGTH),'-c:a','pcm_s16le',out],check=True)
os.remove(raw);i,tp,lra=loud(out);w=wave.open(out);print('gain',round(g,2),'dB  integrated',round(i,2),'LUFS  true peak',tp,'dB  range',lra,' length',round(w.getnframes()/w.getframerate(),4),'s')
