#!/usr/bin/env python3
"""Mesh every part of the engine with GSL, in parallel, and check each solid is closed.
   build.py [--only text[,text]] [--jobs 3] [--seconds 50] [--coarser 1 --out DIR]     parts that did not change are skipped; run again to continue
"""
import sys,os,json,re,hashlib,subprocess,time,threading
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,ROOT);sys.dont_write_bytecode=True
import parts
def opt(k,d):
    return sys.argv[sys.argv.index(k)+1] if k in sys.argv else d
OUT=os.path.abspath(opt('--out',os.path.join(ROOT,'parts')));os.makedirs(OUT,exist_ok=True);coarser=int(opt('--coarser','0'))
only=[x for x in opt('--only','').split(',') if x];jobs=int(opt('--jobs','3'));limit=float(opt('--seconds','50'))
src={}
def pkg(n,seen):
    if n in seen: return ''
    seen.add(n);f=os.path.join(ROOT,n,n+'.gsl');t=src.setdefault(n,open(f).read())
    return t+''.join(pkg(m,seen) for m in re.findall(r'^import "(\w+)";',t,re.M))
def code(p,wrap=None):
    lines=[f'import "{m}";' for m in sorted(set(p['packages']+['kit']))];names=[]
    for b,(e,_) in p['bodies'].items():
        lines.append(f'{b}_ = {e if wrap is None else wrap(e)};');names.append(b+'_')
    return '\n'.join(lines)+'\nreturn '+', '.join(names)+';\n'
def variants(p):
    v=[(p['name'],code(p),p['region'])]
    if p['cut']=='door34':      # 34 slices do not line up with the lower cut plane: slice 21 is split in two
        ang=21*360/34;r=p['region'];R=r[3]+4
        import math
        c,s=math.cos(math.radians(ang)),math.sin(math.radians(ang));xs=[x*c-y*s for x in(r[0],r[3]) for y in(r[1],r[4])];ys=[x*s+y*c for x in(r[0],r[3]) for y in(r[1],r[4])]
        reg=[min(xs)-2,min(ys)-2,r[2],max(xs)+2,max(ys)+2,r[5]]
        v.append((p['name']+'_keep',code(p,lambda e:f'max(transform.rotateZ({e}, radians({ang})), -kit.door())'),reg))
        v.append((p['name']+'_lift',code(p,lambda e:f'max(transform.rotateZ({e}, radians({ang})), kit.door())'),reg))
    return v
todo=[];total=0
for p in parts.P:
    if only and not any(o in p['name'] for o in only): continue
    for nme,c,reg in variants(p):
        h=hashlib.sha1((c+json.dumps(reg)+str(p['depth']-coarser)+pkg('kit',set())+''.join(pkg(m,set()) for m in p['packages'])).encode()).hexdigest()[:16];total+=1
        f=os.path.join(OUT,nme+'.json')
        if os.path.exists(f) and os.path.exists(os.path.join(OUT,nme+'.glb')) and json.load(open(f)).get('hash')==h: continue
        todo.append((nme,c,reg,p['depth']-coarser,h))
t0=time.time();bad=[];done=0
def run(a):
    nme,c,reg,d,h=a
    if time.time()-t0>limit: return None
    g=os.path.join(OUT,nme+'.glb');tmp=os.path.join(os.environ.get('TMPDIR','/tmp'),f'{nme}.{coarser}.req.json')
    json.dump(dict(op='mesh',code=c,out=g+'.tmp.glb',region=reg,subdivision=d),open(tmp,'w'));t=time.time()
    r=subprocess.run(['gsl','eval','-I',ROOT,tmp],capture_output=True,text=True)
    try: j=json.loads(r.stdout)
    except Exception: j={'ok':False,'error':(r.stdout+r.stderr)[-400:]}
    if not j.get('ok'): return nme,None,j.get('error','')[:500],0
    os.replace(g+'.tmp.glb',g);B=[dict(name=b['name'].rstrip('_'),tris=b['triangles'],open=b['openEdges'],nonmanifold=b['nonManifoldEdges'],volume_mm3=b['volumeMm3']) for b in j['bodies']]
    json.dump(dict(hash=h,bodies=B,seconds=round(time.time()-t,1)),open(os.path.join(OUT,nme+'.json'),'w'));return nme,B,'',time.time()-t
with ThreadPoolExecutor(jobs) as ex:
    for r in ex.map(run,todo):
        if r is None: continue
        done+=1;nme,B,e,s=r
        if B is None: bad.append(nme);print(f'FAIL {nme}: {e}',flush=True);continue
        w=[f"{b['name']} open {b['open']} nm {b['nonmanifold']} vol {b['volume_mm3']/1000:.0f}" for b in B if b['open'] or b['nonmanifold']>8 or b['volume_mm3']<=0]
        if w: bad.append(nme)
        print(f"{nme}: {sum(b['tris'] for b in B)} tris {s:.0f}s"+('  <<< '+'; '.join(w) if w else ''),flush=True)
print(f'meshed {done} of {len(todo)} changed parts ({total} in all) in {time.time()-t0:.0f}s; to check: {bad}')
