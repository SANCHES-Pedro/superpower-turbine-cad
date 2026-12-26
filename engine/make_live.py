#!/usr/bin/env python3
"""Writes live_*.gsl next to the packages they import: each turning module as one live implicit scene that spins with time.
   Built from the same part list and the same functions as the meshes; nothing is modelled twice.
   The browser viewer only reads tables at fixed positions, and it merges a function that is called for several stages.
   So every function that looks up a table by stage number is written out once per stage here, with the number filled in."""
import os,re,sys
R=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,R);sys.dont_write_bytecode=True
import parts
COL={'ti':'[0.62,0.61,0.59]','nickel':'[0.66,0.62,0.55]','steel':'[0.68,0.67,0.66]','dark':'[0.10,0.10,0.11]','hot':'[0.55,0.42,0.32]','hotblade':'[0.72,0.62,0.45]','alu':'[0.80,0.80,0.79]','mirror':'[0.86,0.86,0.85]','bronze':'[0.62,0.41,0.23]','brass':'[0.80,0.60,0.28]','tbc':'[0.80,0.77,0.68]','burnt':'[0.50,0.36,0.27]','steelcase':'[0.60,0.59,0.57]'}
MOD={'1_low_pressure_compressor':(lambda n:n.startswith('lpc_'),2200,490),'2_high_pressure_compressor':(lambda n:n.startswith('hpc_'),2000,1650),'3_core_turbines':(lambda n:n.startswith(('hpt_','lpt')),1700,2480),'4_power_turbine':(lambda n:n.startswith(('pt1','pt2','pt3','pt_arms')),2800,3310)}
WORD=re.compile(r'//[^\n]*|[A-Za-z_]\w*|\d+\.?\d*|\s+|.')

def closing(s,i,a,b):
    n=0
    for k in range(i,len(s)):
        n+=(s[k]==a)-(s[k]==b)
        if n==0: return k
def arguments(s):                       # split at commas that are not inside brackets
    out=[];n=0;cur=''
    for c in s:
        n+=(c in '([{')-(c in ')]}')
        if c==',' and n==0: out.append(cur);cur=''
        else: cur+=c
    return [x.strip() for x in out+[cur]] if s.strip() else []
class Package:
    def __init__(s,name):
        s.name=name;t=re.sub(r'//[^\n]*','',open(os.path.join(R,name,name+'.gsl')).read());s.f={};s.v=set();i=0
        s.imports=re.findall(r'import\s+"(\w+)"',t);t=re.sub(r'import\s+"\w+";','',t)
        while True:
            m=re.compile(r'\s*([A-Za-z_]\w*)\s*(\(|=)').match(t,i)
            if not m: break
            if m[2]=='(':
                e=closing(t,m.end()-1,'(',')');b=t.index('{',e);z=closing(t,b,'{','}');s.f[m[1]]=(arguments(t[m.end():e]),t[b+1:z]);i=z+1
            else: s.v.add(m[1]);i=t.index(';',m.end())+1
        assert not t[i:].strip(),(name,t[i:i+80])
        s.need={k:s.stage(k) for k in s.f}
    def stage(s,k,seen=()):              # which arguments are used as a table position, here or further down
        ps,b=s.f[k];r=set()
        for x in re.findall(r'\[([^\[\],]*)\]',b): r|=set(re.findall(r'[A-Za-z_]\w*',x))
        for v,x in re.findall(r'([A-Za-z_]\w*)\s*=\s*([^;=]*);',b):
            if v in r: r|=set(re.findall(r'[A-Za-z_]\w*',x))
        for g in s.f:
            if g==k or g in seen: continue
            for m in re.finditer(r'(?<![\w.])'+g+r'\(',b):
                a=arguments(b[m.end():closing(b,m.end()-1,'(',')')])
                for q,x in zip(s.f[g][0],a):
                    if q in s.stage(g,seen+(k,)): r|=set(re.findall(r'[A-Za-z_]\w*',x))
        return {q for q in ps if q in r}
# places where a costly detail cannot be: (function, what it returns there). The result is the same, the view is only faster
SKIP={'turbine.tree':('p.x > turbine.rootTop[{0}] + 6','p.x - turbine.rootTop[{0}] - 1')}
LATE={'turbine.hptBlade':('body','body > 4')}          # details cut into a body: (its name, where they are out of reach)
def write_out(pkg,name,args,done,out):
    """text of one function with the stage numbers filled in; returns its new name and the arguments that are left"""
    ps,body=pkg.f[name];fixed={q:a for q,a in zip(ps,args) if q in pkg.need[name]};left=[a for q,a in zip(ps,args) if q not in fixed]
    if not fixed and f'{pkg.name}.{name}' not in LATE: return f'{pkg.name}.{name}',left
    assert all(re.fullmatch(r'\d+',a) for a in fixed.values()),(name,args)
    new='_'.join([pkg.name,name,*fixed.values()])
    if new not in done:
        done.add(new);local=set(ps)|set(re.findall(r'(?<![\w.=<>!])([A-Za-z_]\w*)\s*=(?!=)',body))
        for m in re.findall(r'\(([\w\s,]*)\)\s*\{',body): local|=set(arguments(m))
        text=fill(pkg,body,fixed,local,done,out)
        if f'{pkg.name}.{name}' in SKIP:
            far,there=(x.format(*fixed.values()) for x in SKIP[f'{pkg.name}.{name}']);a,b=text.rsplit('return ',1);text=f'{a}return choose({far}, {there}, {b.rsplit(";",1)[0]});\n'
        if f'{pkg.name}.{name}' in LATE:
            v,far=LATE[f'{pkg.name}.{name}'];m=re.search(r'\n\s*'+v+r' = ([^;]*);',text);out.append(f"{new}_details({v}) {{{text.replace(m[0],'')}}}");text=f'\n  {v} = {m[1]};\n  return choose({far}, {v}, {new}_details({v}));\n'
        out.append(f"{new}({', '.join(q for q in ps if q not in fixed)}) {{{text}}}")
    return new,left
def fill(pkg,s,fixed,local,done,out):
    r='';i=0
    while i<len(s):
        w=WORD.match(s,i)[0];i+=len(w)
        if re.match(r'[A-Za-z_]',w) and not r.rstrip().endswith('.'):
            if w in fixed: w=fixed[w]
            elif w in local: pass
            elif w in pkg.f and s[i:i+1]=='(':
                e=closing(s,i,'(',')');a=[fill(pkg,x,fixed,local,done,out) for x in arguments(s[i+1:e])];w,a=write_out(pkg,w,a,done,out);w+='('+', '.join(a)+')';i=e+1
            elif w in pkg.v or w in pkg.f: w=pkg.name+'.'+w
        r+=w
    return r

HEAD='''@range(0, 60) speed = 6;              // output shaft, turns a minute as shown (3,600 in life)
base = speed * 6 * time;                 // degrees
turnPT = base;
turnLP = base * 6400 / 3600;             // the shafts keep their estimated speed ratio
turnHP = base * 10500 / 3600;

// distance to the ring-shaped zone a part lives in. Well outside it the part itself is not worked out: that keeps the view fast
zone(r0, r1, z0, z1) { r = length(p.xy); return max(max(r0 - r, r - r1), kit.slab(z0, z1)); }
// n copies of a shape round the engine axis, turned by a degrees. slant: tangential shift per mm along the axis of the slot a
// compressor blade is cut to, zc: axial position of the blade
ring(shape, n, a, slant, zc, far) { return choose(far > 15, far, max(remap(shape, fold(spun(a), n, slant, zc)), far)); }
spun(a) { t = radians(-a); return [p.x * cos(t) - p.y * sin(t), p.x * sin(t) + p.y * cos(t), p.z]; }
fold(q, n, slant, zc) {
  s = tau / n;
  r = length(q.xy);
  a = atan(q.y, q.x);
  c = a - s * round((a - slant * (q.z - zc) / max(r, 1)) / s);
  return [r * cos(c), r * sin(c), q.z];
}
'''
if __name__=='__main__':
    PK={}
    for mod,(test,size,zc) in MOD.items():
        used=set();B=[];names=[];done=set();F=[]
        for p in parts.P:
            if p['spool']=='-' or not test(p['name']): continue
            for b,(e,m) in p['bodies'].items():
                if b=='bolts': continue
                k,fn,a=re.fullmatch(r'(\w+)\.(\w+)\((.*)\)',e).groups();pkg=PK.setdefault(k,None) or PK.__setitem__(k,Package(k)) or PK[k];used|={k,*pkg.imports}
                fn,a=write_out(pkg,fn,arguments(a),done,F);n='s_'+p['name']+'_'+b;r=p['region'];names.append(n)
                i=re.fullmatch(r'(lpc|hpc)\.rotorBlade\((\d)\)',e);slot=f'tan(radians({i[1]}.rHub[{i[2]}].x)), spec.{i[1]}Rz[{i[2]}]' if i else '0, 0'
                B.append(f"{n} = ring({fn}({', '.join(a)}), {p['n']}, turn{p['spool']} + {p['phase']:.4f}, {slot}, zone({r[0]:g}, {r[3]:g}, {r[2]:g}, {r[5]:g}));\n{n}.color = {COL.get(m,'[0.6,0.6,0.6]')};")
        L=[f'@scene({size})',f"// Live, turning view of module {mod[2:].replace('_',' ')}. Written by make_live.py from the part list and the packages: do not edit.",'import "kit";']+[f'import "{x}";' for x in sorted(used-{'kit'})]
        L+=['',HEAD]+(['// functions of the packages, written out per stage']+F+[''] if F else [])+B
        L+=['rotor = '+'min('*(len(names)-1)+names[0]+''.join(f', {n})' for n in names[1:])+';','// the engine axis lies across the view, module centred',f'return remap(rotor, [p.z, -p.y, p.x + {zc}]);']
        open(os.path.join(R,'live_'+mod+'.gsl'),'w').write('\n'.join(L)+'\n');print(mod,len(names),'bodies,',len(F),'functions written out')
