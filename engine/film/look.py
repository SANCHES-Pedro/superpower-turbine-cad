"""Materials for the engine: procedural, tied to the engine's own coordinates, so nothing swims when a part moves or spins."""
import bpy,math
class G:
    """tiny helper to write node graphs as expressions"""
    def __init__(s,tree): s.t=tree;s.n=tree.nodes;s.l=tree.links
    def put(s,sock,v):
        if v is None: return
        if isinstance(v,bpy.types.NodeSocket): s.l.new(v,sock)
        else:
            if hasattr(sock.default_value,'__len__') and not hasattr(v,'__len__'): v=[v]*len(sock.default_value)
            if hasattr(v,'__len__') and len(sock.default_value)==4 and len(v)==3: v=(*v,1)
            sock.default_value=v
    def node(s,typ,ins=None,out=0,**attr):
        nd=s.n.new(typ)
        for k,v in attr.items(): setattr(nd,k,v)
        for k,v in (ins or {}).items(): s.put(nd.inputs[k],v)
        return nd if out is None else nd.outputs[out]
    def m(s,op,a,b=None,c=None,clamp=False):
        nd=s.n.new('ShaderNodeMath');nd.operation=op;nd.use_clamp=clamp
        for i,v in enumerate((a,b,c)):
            if v is not None: s.put(nd.inputs[i],v)
        return nd.outputs[0]
    def v(s,op,a,b=None,scale=None):
        nd=s.n.new('ShaderNodeVectorMath');nd.operation=op;s.put(nd.inputs[0],a)
        if b is not None: s.put(nd.inputs[1],b)
        if scale is not None: s.put(nd.inputs['Scale'],scale)
        return nd.outputs['Value' if op in('DOT_PRODUCT','LENGTH','DISTANCE') else 'Vector']
    def mix(s,f,a,b,mode='MIX'):
        nd=s.n.new('ShaderNodeMix');nd.data_type='RGBA';nd.blend_type=mode;s.put(nd.inputs[0],f);s.put(nd.inputs[6],a);s.put(nd.inputs[7],b);return nd.outputs[2]
    def rng(s,x,a,b,c,d,smooth=False):
        nd=s.n.new('ShaderNodeMapRange');nd.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'
        for i,q in enumerate((x,a,b,c,d)): s.put(nd.inputs[i],q)
        return nd.outputs[0]
    def noise(s,co,scale,detail=3,rough=0.55,dist=0.0):
        return s.node('ShaderNodeTexNoise',{'Vector':co,'Scale':scale,'Detail':detail,'Roughness':rough,'Distortion':dist})
    def steps(s,x,stops):
        nd=s.n.new('ShaderNodeValToRGB');s.put(nd.inputs[0],x);e=nd.color_ramp.elements
        while len(e)>1: e.remove(e[0])
        e[0].position=stops[0][0];e[0].color=(*stops[0][1],1)
        for p,c in stops[1:]: q=e.new(p);q.color=(*c,1)
        return nd.outputs[0]
# name: base colour, metallic, roughness, roughness spread, lathe marks (0..1), stretched highlight, dirt
SPEC={
 'alu':((0.62,0.62,0.617),1,0.215,0.10,0.55,0.35,0.32),
 'steel':((0.56,0.55,0.535),1,0.225,0.10,0.35,0.35,0.30),
 'steelcase':((0.47,0.456,0.438),1,0.285,0.13,0.30,0.40,0.45),
 'ti':((0.44,0.428,0.412),1,0.205,0.09,0.0,0.0,0.15),
 'nickel':((0.49,0.460,0.418),1,0.225,0.09,0.0,0.0,0.18),
 'hot':((0.40,0.325,0.255),1,0.40,0.14,0.18,0.2,0.45),
 'hotblade':((0.50,0.455,0.375),0.75,0.42,0.10,0.0,0.0,0.25),
 'tbc':((0.72,0.68,0.58),0.0,0.72,0.08,0.0,0.0,0.45),
 'mirror':((0.86,0.86,0.85),1,0.09,0.05,0.30,0.3,0.05),
 'chromate':((0.60,0.62,0.20),0.85,0.34,0.10,0.10,0.1,0.25),
 'abrade':((0.46,0.42,0.36),0.15,0.80,0.06,0.45,0.0,0.35),
 'burnt':((0.42,0.33,0.26),1,0.34,0.12,0.15,0.25,0.35),
 'lagging':((0.62,0.61,0.59),1,0.36,0.10,0.0,0.0,0.25),
 'brass':((0.78,0.56,0.24),1,0.28,0.08,0.0,0.0,0.2),
 'braid':((0.56,0.56,0.55),1,0.34,0.05,0.0,0.0,0.35),
 'sleeve':((0.018,0.018,0.019),0.0,0.50,0.06,0.0,0.0,0.0),
 'bronze':((0.52,0.335,0.19),1,0.27,0.12,0.0,0.0,0.30),
 'black':((0.014,0.0145,0.016),0.0,0.40,0.08,0.0,0.0,0.0),
 'dark':((0.030,0.031,0.034),0.55,0.42,0.10,0.0,0.0,0.0),
 'rubber':((0.012,0.012,0.013),0.0,0.62,0.08,0.0,0.0,0.0),
 'cut':((0.23,0.0045,0.0035),0.0,0.52,0.05,0.0,0.0,0.0)}
class Look:
    def __init__(s,frames): s.E=frames;s.M={};s.heat=None
    def __call__(s,name,group='-'):
        k=name+'|'+group
        if k in s.M: return s.M[k]
        m=bpy.data.materials.new(k);m.use_nodes=True;g=G(m.node_tree);g.n.clear();s.M[k]=m;m.cycles.emission_sampling='NONE'   # glowing blades are seen, not sampled as millions of lamps
        col,me,ro,dr,lathe,ani,dirt=SPEC[name]
        geo=g.node('ShaderNodeNewGeometry',out=None);P=geo.outputs['Position'];Nn=geo.outputs['Normal']
        if group=='-': co=g.v('SUBTRACT',P,g.node('ShaderNodeObjectInfo',out=0))
        else: co=g.node('ShaderNodeTexCoord',out=None,object=s.E[group]).outputs['Object']
        sep=g.node('ShaderNodeSeparateXYZ',{0:co},out=None);x,y,z=sep.outputs
        r=g.m('SQRT',g.m('ADD',g.m('MULTIPLY',y,y),g.m('MULTIPLY',z,z)))
        cloud=g.noise(co,5.0,4,0.62,0.0);smudge=g.noise(co,42.0,2,0.6)
        rough=g.m('ADD',ro,g.m('MULTIPLY',dr,g.m('ADD',g.m('MULTIPLY',g.m('SUBTRACT',cloud,0.5),2.4),g.m('MULTIPLY',g.m('SUBTRACT',smudge,0.5),1.0))),clamp=True)
        c=g.mix(g.rng(cloud,0.35,0.75,0.0,1.0),col,tuple(q*0.80 for q in col))
        h=None;dist=0.00004
        if lathe>0:       # turning marks: rings of equal x and r
            ring=g.node('ShaderNodeCombineXYZ',{0:g.m('MULTIPLY',x,520.0),1:g.m('MULTIPLY',r,520.0),2:0.0})
            lines=g.noise(ring,1.0,2,0.7);h=g.m('MULTIPLY',lines,lathe)
            rough=g.m('ADD',rough,g.m('MULTIPLY',g.m('SUBTRACT',lines,0.5),0.30*lathe),clamp=True)
        if name in('ti','nickel','hotblade'):     # milling or grinding marks, almost radial
            mk=g.noise(g.node('ShaderNodeCombineXYZ',{0:g.m('MULTIPLY',x,140.0),1:g.m('MULTIPLY',y,140.0),2:g.m('MULTIPLY',z,1400.0)}),1.0,2,0.5);h=g.m('MULTIPLY',mk,0.25)
        if name in('tbc','abrade','cut','black','lagging'):
            h=g.noise(co,900.0 if name!='lagging' else 38.0,3,0.55);dist={'tbc':0.00012,'abrade':0.00022,'cut':0.00005,'black':0.00006,'lagging':0.0005}[name]
        if name in('braid','sleeve'):  # two sets of crossing wires
            a=g.m('MULTIPLY',g.m('ADD',x,g.m('ADD',y,z)),1150.0);b=g.m('MULTIPLY',g.m('SUBTRACT',x,g.m('ADD',y,z)),1150.0)
            w=g.m('MULTIPLY',g.m('ABSOLUTE',g.m('SINE',a)),g.m('ABSOLUTE',g.m('SINE',b)));h=w;dist=0.0006;c=g.mix(g.rng(w,0.0,0.45,1.0,0.0),c,(0.05,0.05,0.05))
        if name=='bronze':
            t=g.noise(co,2.2,3,0.6,0.0);c=g.mix(g.rng(t,0.42,0.68,0,1,True),c,(0.36,0.19,0.135));c=g.mix(g.rng(t,0.30,0.42,0.75,0,True),c,(0.60,0.45,0.23))
        if name=='chromate':
            t=g.noise(co,7.0,4,0.65,0.0);c=g.mix(g.rng(t,0.40,0.66,0,1,True),c,(0.66,0.50,0.15));c=g.mix(g.rng(t,0.34,0.44,0.7,0,True),c,(0.42,0.56,0.27))
        if name in('burnt','hot'):   # temper colours: straw, brown, purple, blue in drifting bands
            t=g.m('ADD',g.noise(co,3.0,4,0.6,0.0),g.m('MULTIPLY',g.m('SINE',g.m('MULTIPLY',x,9.0)),0.06))
            tint=g.steps(t,[(0.30,(0.50,0.44,0.34)),(0.44,(0.46,0.33,0.19)),(0.53,(0.36,0.22,0.20)),(0.61,(0.24,0.23,0.31)),(0.72,(0.34,0.33,0.34))]);c=g.mix(0.75 if name=='burnt' else 0.45,c,tint)
        if name=='lagging': pass
        if name in('tbc','hotblade'):  # soot
            t=g.noise(co,14.0,3,0.65,0.0);c=g.mix(g.rng(t,0.45,0.75,0.0,0.55,True),c,(0.20,0.16,0.12))
        if dirt>0:   # grime where the surface is hollow, bright worn edges where it is sharp
            pt=geo.outputs['Pointiness'];c=g.mix(g.rng(pt,0.40,0.495,dirt*1.6,0.0,True),c,(0.055,0.047,0.040))
            rough=g.m('ADD',rough,g.rng(pt,0.40,0.495,0.25*dirt,0.0,True),clamp=True)
        bs=g.node('ShaderNodeBsdfPrincipled',{'Base Color':c,'Metallic':me,'Roughness':rough,'IOR':1.5},out=None)
        if h is not None: g.l.new(g.node('ShaderNodeBump',{'Height':h,'Distance':dist,'Strength':0.8}),bs.inputs['Normal'])
        if ani>0:
            bs.inputs['Anisotropic'].default_value=ani;ax=(1,0,0);g.l.new(g.v('NORMALIZE',g.v('ADD',g.v('CROSS_PRODUCT',Nn,g.v('CROSS_PRODUCT',ax,Nn)),(1e-4,1e-4,0))),bs.inputs['Tangent'])
        if name=='black': bs.inputs['Coat Weight'].default_value=0.25;bs.inputs['Coat Roughness'].default_value=0.18
        if name in('hotblade','tbc','hot','nickel') : s.glow(g,bs,name,group,x,r)
        # what the camera sees directly gets every scratch; light that bounces on meets a plain version of the same metal (much faster, same picture)
        pl=g.node('ShaderNodeBsdfPrincipled',{'Base Color':tuple(q*0.88 for q in col),'Metallic':me,'Roughness':min(1,ro+0.05),'IOR':1.5},out=None)
        for q in ('Emission Color','Emission Strength'):
            if bs.inputs[q].is_linked: g.l.new(bs.inputs[q].links[0].from_socket,pl.inputs[q])
        mx=g.node('ShaderNodeMixShader',{0:g.node('ShaderNodeLightPath',out='Is Camera Ray'),1:pl.outputs[0],2:bs.outputs[0]})
        o=g.node('ShaderNodeOutputMaterial',out=None);g.l.new(mx,o.inputs[0]);return m
    # glow of the hot section. temperature (kelvin) by position along the engine; strength is one scene property, "heat" 0..1
    def glow(s,g,bs,name,group,x,r):
        heat=g.node('ShaderNodeAttribute',out=None,attribute_type='VIEW_LAYER',attribute_name='heat').outputs['Fac']
        T=g.steps(g.m('DIVIDE',x,4.0),[(0.0,(0,0,0)),(0.478,(0.0,0,0)),(0.500,(0.62,0,0)),(0.545,(0.90,0,0)),(0.565,(0.98,0,0)),(0.580,(0.80,0,0)),(0.600,(0.60,0,0)),(0.640,(0.38,0,0)),(0.700,(0.12,0,0)),(0.780,(0,0,0))])
        k=g.m('MULTIPLY',g.node('ShaderNodeSeparateColor',{0:T},out=0),g.rng(r,0.235,0.365,0.0,1.0,True))      # discs stay cool at the bore
        k=g.m('MULTIPLY',k,g.rng(heat,0.0,1.0,0.55,1.0))                                                       # as it warms up: dull red first, then orange
        # not evenly hot: slow drift along the span plus finer mottling, so the metal keeps its shape under the glow
        co=g.node('ShaderNodeCombineXYZ',{0:x,1:r,2:0.0}) if group=='-' else g.node('ShaderNodeTexCoord',out=None,object=s.E[group]).outputs['Object']
        k=g.m('MULTIPLY',k,g.m('ADD',0.80,g.m('MULTIPLY',g.noise(co,34.0,2,0.6),0.42)),clamp=True)
        col=g.steps(k,[(0.0,(0.25,0.0,0.0)),(0.40,(0.62,0.010,0.0008)),(0.70,(1.0,0.080,0.003)),(1.0,(1.0,0.26,0.022))])
        amt={'hotblade':1.0,'tbc':0.8,'hot':0.45,'nickel':0.30}[name]
        st=g.m('MULTIPLY',g.m('MULTIPLY',g.m('POWER',k,3.0),g.rng(heat,0.0,0.35,0.0,1.0)),1.75*amt)
        # hot metal is dark, oxidised metal: it stops mirroring the blue of the flames
        old=bs.inputs['Base Color'].links[0].from_socket;g.l.new(g.mix(g.m('MULTIPLY',g.m('MULTIPLY',k,g.rng(heat,0.0,0.6,0.0,1.0)),0.92,clamp=True),old,(0.055,0.026,0.014)),bs.inputs['Base Color'])
        g.l.new(col,bs.inputs['Emission Color']);g.l.new(st,bs.inputs['Emission Strength'])
