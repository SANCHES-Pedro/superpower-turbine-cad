"""Pictures from the browser renderer, with the clock and the camera of the film.   from shots import Studio"""
import sys,os,base64,json
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','film'));sys.dont_write_bytecode=True
import clock as C
gl=lambda v:np.stack([v[...,0],v[...,2],-v[...,1]],-1)          # film axes (z up) -> viewer axes (y up)
class Studio:
    """opens the renderer in Chrome (no window) and hands back PNG bytes"""
    def __init__(s,data):
        from playwright.sync_api import sync_playwright
        s.pw=sync_playwright().start();s.b=s.pw.chromium.launch(channel='chrome',headless=True,args=['--use-angle=metal','--ignore-gpu-blocklist','--enable-gpu']);s.p=s.b.new_page(viewport=dict(width=800,height=600));s.p.on('console',lambda m:print('page:',m.text));s.p.on('pageerror',lambda e:print('page error:',e))
        s.p.set_content('<canvas id="c"></canvas><script>'+open(os.path.join(HERE,'render.js')).read()+'</script>')
        s.info=s.p.evaluate("""async d=>{const s=atob(d),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);const R=window.R=await new Renderer(document.getElementById('c')).load(u);const e=R.gl.getExtension('WEBGL_debug_renderer_info');return [R.solids,R.tris,R.drawn,e?R.gl.getParameter(e.UNMASKED_RENDERER_WEBGL):'']}""",base64.b64encode(open(data,'rb').read()).decode())
    def shot(s,**o):
        b=base64.b64decode(s.p.evaluate('o=>shot(window.R,o)',o))
        if s.p.evaluate('()=>R.gl.isContextLost()'): raise RuntimeError('the graphics chip was taken away: this picture is empty. Start again, finished pictures are kept')
        return b
    def close(s): s.b.close();s.pw.stop()
def film(t,w,h,n=32,sub=32,**o):
    """everything the film camera sees at time t, spread over the time the shutter is open"""
    k=(np.arange(sub)+0.5)/sub-0.5;ts=t+k*float(C.shutter(t))/C.FPS;p,a,l,_=C.camera(ts);pan=[[None if x>=C.UNLATCH[i]+C.T_PANEL else [float(-C.panel(i,[x])[0,1]),float(C.panel(i,[x])[0,2])] for i in range(5)] for x in ts]
    return dict(w=w,h=h,n=n,eye=gl(p).tolist(),tgt=gl(a).tolist(),tx=(18/l).tolist(),a=[float(C.angle(x)) for x in ts],pan=pan,**o)
GREY=[.125,.133,.147]
def across(x,w,h,half,cy=0.0,ang=0.0,blur=0.0,n=32,**o):
    """front view, everything ahead of station x (metres) cut away. half: metres from the middle to the side of the picture"""
    k=(np.arange(n)+0.5)/n-0.5;v=half*h/w;e=dict(kw=2.0,key=[-.75,.75,-.55],rim=[-.3,.2,.9],rw=.7);return dict(w=w,h=h,n=n,ortho=dict(eye=[-3,cy,0],dir=[1,0,0],up=[0,1,0],l=-half,r=half,b=-v,t=v),a=(ang+k*blur).tolist(),cut=[-1,0,0,-x],floor=False,red=GREY,lamps=e,**{'wire':[.16,.42,.5],**o})
def along(w,h,x0,x1,y0,ang=0.0,n=48,z=0.0,**o):
    """side view, cut along the shaft"""
    v=(x1-x0)*h/w;return dict(w=w,h=h,n=n,ortho=dict(eye=[0,0,4],dir=[0,0,-1],up=[0,1,0],l=x0,r=x1,b=y0,t=y0+v),a=[ang],cut=[0,0,1,z],floor=False,red=GREY,**{'wire':[.10,.35,.5],**o})
