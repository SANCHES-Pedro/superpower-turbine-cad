"""Sound of the proof clip: the film's own track, then a calm bed with one soft note for every rotor disc the cut passes.   proof_sound.py FILM.wav OUT.wav"""
import sys,os,wave,re,subprocess
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.dont_write_bytecode=True
from clock import sm
from proof import CUT,ROW,T_SCAN,SCAN,TOTAL
SR=48000;n=round(SR*TOTAL);T=np.arange(n)/SR;rng=np.random.default_rng(11);mix=np.zeros((n,2));db=lambda x:10**(x/20)
def put(s,at=0.0,gain=1.0,pan=0.0):
    i=round(at*SR);s=s[:n-i]*gain;p=pan if np.isscalar(pan) else pan[:len(s)];mix[i:i+len(s),0]+=s*np.sqrt((1-p)/2);mix[i:i+len(s),1]+=s*np.sqrt((1+p)/2)
def noise(sec,lo,hi):
    m=round(sec*SR);f=np.fft.rfftfreq(m,1/SR);x=np.fft.irfft(np.fft.rfft(rng.standard_normal(m))*((f>lo)&(f<hi)),m);return x/np.abs(x).max()
film,out=sys.argv[1:3];w=wave.open(film);assert w.getframerate()==SR and w.getnchannels()==2;f=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768
# the film's track, untouched up to its own fade at the end
on=sm((T-T_SCAN+0.7)/0.9);off=1-sm((T-(TOTAL-1.0))/1.0);bed=on*off;d=T-T_SCAN
# the bed: room, a shaft that turns slowly, a chord that opens up on the end card
put(noise(TOTAL,40,380)*bed,0,db(-33))
ph=2*np.pi*np.cumsum(243*(1+0.0018*np.sin(2*np.pi*4.3*T)))/SR;put(sum(a*np.sin(r*ph+o) for r,a,o in ((1,1,0),(1.272,.5,1.1),(1.541,.35,2.2),(2.0,.2,.4)))*bed,0,db(-41),0.12*np.sin(2*np.pi*0.07*T))
pad=lambda q,p:sum(np.sin(2*np.pi*q*(1+c)*T+p*7+c*900)*g for c,g in ((-0.0021,.5),(0,.8),(0.0024,.5)))*(1+0.10*np.sin(2*np.pi*0.11*T+p))
last=sm((d-SCAN-0.05)/1.1)
for q,g,p in ((73.42,.9,0),(110.0,.62,1),(146.83,.55,2),(220.0,.30+.15*last,3),(185.0,.10+.45*last,4),(293.66,.05+.28*last,5),(369.99,.18*last,6)): put(pad(q,p)*g*bed,0,db(-25))
# air, louder the faster the cut moves
x=CUT(np.clip(d,0,SCAN));v=np.abs(np.gradient(x,1/SR));put(noise(TOTAL,260,1500)*np.clip(v/1.6,0,1)**0.8*(d>0)*(d<SCAN)*bed,0,db(-26),np.interp(d,[0,SCAN],[-0.35,0.35]))
# one note per disc: up through the compressors, down through the turbines
grid=np.linspace(0,SCAN,4001);at=np.interp([z for r in ROW.values() for z in r],CUT(grid),grid)
NOTE=[293.66,329.63,369.99,440.0, 493.88,587.33,659.26,739.99,880.0,987.77, 739.99, 659.26,587.33, 440.0,369.99,293.66]
def ping(q):
    t=np.arange(round(1.7*SR))/SR;s=sum(a*np.sin(2*np.pi*q*r*t)*np.exp(-t*k) for r,a,k in ((1,1,3.1),(2,.30,5.5),(3.01,.13,9),(5.4,.05,22)))*np.minimum(1,t/0.004);y=s.copy()
    for dly,g in ((.043,.30),(.071,.24),(.109,.19),(.167,.14),(.241,.10)): i=round(dly*SR);y[i:]+=s[:-i]*g
    return y
for k,(a,q) in enumerate(zip(at,NOTE)): put(ping(q)*(880/max(q,300))**0.12,T_SCAN+a,db(-23.5+0.8*np.sin(k*2.1)),-0.35+0.7*k/15)
t=np.arange(round(2.3*SR))/SR;put(np.sin(2*np.pi*(55*t+1.0*(1-np.exp(-t*12))))*np.exp(-t*2.4)*np.minimum(1,t/0.01),T_SCAN+SCAN+0.02,db(-15))
mix*=db(5.5);mix[:len(f)]+=f                      # the bed sits a little under the film's full power
z=round(0.03*SR);mix[-z:]*=np.linspace(1,0,z)[:,None]
raw=out[:-4]+'_raw.wav';k=0.98/max(0.98,np.abs(mix).max())
with wave.open(raw,'wb') as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*k*32767).astype('<i2').tobytes())
def loud(p):
    e=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',p,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;e=e[e.rindex('Summary'):];return [float(re.search(q,e)[1]) for q in (r'I:\s*(-?[\d.]+)',r'Peak:\s*(-?[\d.]+)')]
g=0.0
for _ in range(3): g+=-14.0-loud(out if _ else raw)[0];subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-i',raw,'-af',f'volume={g:.2f}dB,aresample=192000,alimiter=limit=0.82:level=false:attack=3:release=80,aresample={SR}','-t',str(TOTAL),'-c:a','pcm_s16le',out],check=True)
os.remove(raw);w=wave.open(out);y=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768
print('gain',round(g,2),'dB  loudness and peak',loud(out),' length',w.getnframes()/SR,'s');print('level by second:',' '.join(f'{20*np.log10(np.sqrt((y[i*SR:(i+1)*SR]**2).mean())+1e-9):.0f}' for i in range(int(TOTAL))))
print('notes at',np.round(T_SCAN+at,2).tolist(),' closest pair',round(float(np.diff(at).min()),2),'s')
