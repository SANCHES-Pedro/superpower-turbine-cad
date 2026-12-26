"""Every unique part of the engine: which GSL function makes it, how many copies there are, what turns it, what it is made of.
name, packages, {body: (expression, material)}, region (mm), depth, n copies, spool, cut
spool: LP, HP, PT = turning, '-' = fixed.   cut: 'door' = copies inside the 135 degree window lift away with the case, '-' = stays
"""
P=[]
def add(name,pk,bodies,region,depth,n=1,spool='-',cut='-',phase=None,only=None,group=None):
    if phase is None: phase=0.0 if spool!='-' else (180.0/n if n>1 else 0.0)
    P.append(dict(name=name,packages=pk,bodies=bodies,region=region,depth=depth,n=n,spool=spool,cut=cut,phase=phase,only=only,group=group or pk[0]))

# ------------------------------------------------------------------ low-pressure compressor
add('lpc_cone',['lpc'],{'cone':('lpc.inletCone()','alu'),'ring':('lpc.inletRing()','steel'),'screws':('lpc.inletBolts()','dark')},[-6,-60,-205,385,60,60],8,24)
add('lpc_vigv_hub',['lpc'],{'hub':('lpc.vigvHubRing()','alu')},[320,-45,35,385,45,142],8,34,phase=0)
add('lpc_vigv',['lpc'],{'vane':('lpc.vigv(0)','steel'),'lever':('lpc.vigvLever(0)','steel')},[330,-62,10,700,62,145],9,34,cut='door',phase=0)
reg=[[340,-112,140,592,112,270],[360,-92,330,586,92,440],[375,-80,498,580,80,598],[388,-72,652,568,72,744]]
for i,n in enumerate((33,39,43,47)): add(f'lpc_r{i+1}',['lpc'],{'blade':(f'lpc.rotorBlade({i})','ti')},reg[i],8,n,'LP')
for i,(n,z0,z1) in enumerate(((48,262,336),(56,435,503),(64,594,656),(72,740,812))): add(f'lpc_s{i+1}',['lpc'],{'vane':(f'lpc.statorVane({i})','steel')},[352,-48,z0-8,600,48,z1+8],8,n,cut='door')
add('lpc_drum',['lpc'],{'drum':('lpc.drum()','ti'),'bolts':('lpc.drumBolts()','dark')},[60,-45,50,440,45,940],8,48,'LP')

# ------------------------------------------------------------------ high-pressure compressor
hz=[(1289,1347),(1413,1459),(1508,1546),(1587.5,1620.5),(1657,1687),(1719,1747)];hr=[210,235,250,262,268,272]
for i,n in enumerate((37,47,57,65,73,79)): add(f'hpc_r{i+1}',['hpc'],{'blade':(f'hpc.rotorBlade({i})','ti' if i<3 else 'nickel')},[hr[i],-56 if i==0 else -40,hz[i][0]-12,366,56 if i==0 else 40,hz[i][1]+12],8 if i<2 else 7,n,'HP')
sz=[None,(1464,1502),(1550,1584),(1625,1653),(1690.5,1715.5),(1750.5,1792)]
for i,n in ((1,64),(2,72),(3,80),(4,88),(5,96)): add(f'hpc_s{i+1}',['hpc'],{'vane':(f'hpc.statorVane({i})','steel')},[238,-22,sz[i][0]-6,372,22,sz[i][1]+6],7,n,cut='door')
add('hpc_igv',['hpc'],{'vane':('hpc.vsv(0,0)','steel'),'lever':('hpc.vsvLever(0,0)','steel')},[205,-42,1215,485,42,1297],8,40,cut='door')
add('hpc_s1',['hpc'],{'vane':('hpc.vsv(1,0)','steel'),'lever':('hpc.vsvLever(1,0)','steel')},[222,-42,1338,475,42,1417],8,56,cut='door')
dz=[1130,1404,1500,1581,1651,1714,1812]
for i in range(6): add(f'hpc_d{i+1}',['hpc'],{'drum':(f'hpc.drum({i})','ti' if i<3 else 'nickel')},[74,-28,dz[i]-6,305,28,dz[i+1]+6],8,40,'HP')
add('hpc_rear',['hpc'],{'shaft':('hpc.rearShaft()','nickel')},[170,-30,1804,292,30,2254],8,40,'HP')

# ------------------------------------------------------------------ turbines
bn=(68,92,98,84,80,72);br=[[296,-36,2294,414,36,2366],[303,-32,2468,455,32,2532],[300,-34,2588,484,34,2652],[425,-46,3112,648,46,3188],[428,-52,3256,734,52,3334],[430,-60,3408,816,60,3492]]
sp=('HP','LP','LP','PT','PT','PT');nm=('hpt','lpt1','lpt2','pt1','pt2','pt3')
for j in range(6):
    e='turbine.hptBlade()' if j==0 else f'turbine.rotorBlade({j})'
    add(f'{nm[j]}_blade',['turbine'],{'blade':(e,'hotblade' if j==0 else 'nickel')},br[j],8,bn[j],sp[j])
bo=(86,78,78,132,132,132);cw=(46,25,27,36,38,40);rt=(331,332,329,460,465,469);rz=(2330,2500,2620,3150,3295,3450)
for j in range(6): add(f'{nm[j]}_disc',['turbine'],{'disc':(f'turbine.disc({j})','nickel')},[bo[j]-6,-30,rz[j]-cw[j]-6,rt[j]+6,30,rz[j]+cw[j]+6],8,bn[j],sp[j])
vz=[(2237,2293),(2404,2473),(2531,2587),(3044,3121),(3185,3262),(3331,3414)];vr=[(312,424),(320,456),(316,496),(442,636),(450,726),(454,822)];vn=(40,48,64,56,64,64)
for j in range(6):
    e='turbine.hptVane()' if j==0 else f'turbine.vane({j})'
    add(f'{nm[j]}_vane',['turbine'],{'vane':(e,'tbc' if j==0 else 'hot')},[vr[j][0],-46,vz[j][0]-7,vr[j][1],46,vz[j][1]+7],8,vn[j],cut='door')
add('hpt_arms',['turbine'],{'arms':('turbine.arms(0)','nickel')},[94,-26,2240,325,26,2420],8,48,'HP')
add('lpt_arms',['turbine'],{'arms':('turbine.arms(1)','nickel')},[60,-26,2508,330,26,2764],8,48,'LP')
add('pt_arms',['turbine'],{'arms':('turbine.arms(2)','nickel')},[108,-36,3160,466,36,3508],8,48,'PT')

# ------------------------------------------------------------------ shafts, bearings, frames that carry them
for i,(a,b) in enumerate(((30,560),(560,1110),(1110,1660),(1660,2210),(2210,2790))): add(f'lp_shaft{i+1}',['core'],{'shaft':(f'core.lpShaft({a},{b})','steel')},[36,-28,a-6,92,28,b+6],7,12,'LP')
for i,(a,b) in enumerate(((3480,4210),(4210,4940),(4940,5740))): add(f'pt_shaft{i+1}',['core'],{'shaft':(f'core.ptShaft({a},{b})','steel')},[56,-42,a-6,178,42,b+6],8,16,'PT')
add('pt_coupling_bolts',['core'],{'bolt':('core.ptCouplingBolts()','dark')},[122,-24,5670,172,24,5760],7,16,'PT')
bg=[('lp_front',84,84,122,15,22,7.5,1,'LP'),('lp_thrust',880,94,142,19,17,14.5,0,'LP'),('hp_thrust',1172,97.5,146,19,17,14.5,0,'HP'),('inter',2398,66,99.5,13,24,6.6,1,'LP'),('pt_roller',3543,122,168,20,22,9.5,1,'PT'),('pt_thrust',3700,107,160,26,16,17,0,'PT')]
for nme,z,r0,r1,w,n,rb,rol,s in bg:
    fr=f'core.rollerBearing({z},{r0},{r1},{w},{n},{rb})' if rol else f'core.bearing({z},{r0},{r1},{w},{n},{rb})'
    fb=f'core.roller({z},{r0},{r1},{w},{rb})' if rol else f'core.ball({z},{r0},{r1},{rb})'
    hw=r1*0.21+4
    add('brg_'+nme,['core'],{'rings':(fr,'steel'),'ball':(fb,'mirror')},[r0-5,-hw,z-w-5,r1+5,hw,z+w+5],7,n)
add('frame_front',['core'],{'housing':('core.housingA()','alu')},[80,-74,48,356,74,118],8,16)
add('frame_mid',['core'],{'housing':('core.housingB()','alu')},[90,-86,840,408,86,1210],8,16)
# rear low-pressure bearing on a spring cage with an oil film: engine/rotor finds the stiffness and the damping
add('brg_lp_rear',['core'],{'inner':('core.rollerInner(2730,80,120,15,22,8)','steel'),'carrier':('core.rollerCarrier(2730,80,120,15,22,8)','brass'),'ball':('core.roller(2730,80,120,15,8)','mirror')},[75,-30,2710,125,30,2750],7,22,'LP')
add('brg_lp_rear_outer',['core'],{'ring':('core.rollerOuter(2730,80,120,15,24,8)','steel'),'nut':('core.bearingNut()','dark')},[103,-20,2702,125,20,2750],7,24,cut='door')
add('support_cage',['core'],{'cage':('core.springCage()','steel'),'rings':('core.pistonRings()','dark')},[106,-26,2698,166,26,2882],8,24,cut='door')
add('support_housing',['core'],{'housing':('core.damperHousing()','nickel')},[116,-132,2690,336,132,2872],9,8,cut='door')
add('support_seal',['core'],{'carrier':('core.sealCarrier()','nickel'),'carbon':('core.sealCarbon()','dark'),'bolts':('core.sealBolts()','dark')},[74,-32,2682,146,32,2708],8,16,cut='door')
add('support_cap',['core'],{'cap':('core.sumpCap()','alu')},[-4,-26,2870,166,26,2914],8,24,cut='door')
add('support_bolts',['core'],{'bolt':('core.supportBolts()','dark')},[136,-13,2838,162,13,2898],7,24,cut='door')
add('support_oil',['core'],{'pipe':('core.damperOil()','steel'),'nuts':('core.damperOilNuts()','dark')},[134,-14,2714,324,14,2798],8,2,cut='door',only=[45.0,292.5])
add('frame_pt',['core'],{'housing':('core.housingD()','nickel')},[102,-100,3496,472,100,3810],8,16)

# ------------------------------------------------------------------ cases
add('case_front',['casing'],{'shell':('casing.frontCase()','alu'),'bolts':('casing.frontCaseBolts()','steel')},[540,-68,-16,684,68,152],8,34,cut='door34',phase=0)
add('ring_vigv',['casing'],{'ring':('casing.unisonRing(646,659,95,123,34,4.7)','alu')},[638,-66,88,666,66,130],8,34,cut='door34',phase=0)
add('case_lpc_a',['casing'],{'skin':('casing.lpcSkin(145,600)','alu'),'rivets':('casing.lpcRivets()','steel')},[552,-36,138,682,36,892],9,64,cut='door')
add('case_lpc_b',['casing'],{'skin':('casing.lpcSkin(600,994)','alu'),'bolts':('casing.lpcSkinBolts()','steel')},[495,-36,112,682,36,1006],9,64,cut='door')
add('carrier_lpc_a',['casing'],{'carrier':('casing.lpcCarrier(160,480)','ti')},[552,-34,154,628,34,486],8,64,cut='door')
add('carrier_lpc_b',['casing'],{'carrier':('casing.lpcCarrier(480,813)','ti')},[540,-34,474,614,34,819],8,64,cut='door')
for i,(a,b,r0,r1) in enumerate(((156,254,570,590),(342,428,564,584),(510,586,556,576),(664,732,544,568))): add(f'rub_{i+1}',['casing'],{'strip':(f'casing.rubStrip({i})','abrade')},[r0,-34,a-4,r1,34,b+4],8,64,cut='door')
add('goose_outer',['casing'],{'wall':('casing.gooseOuter()','chromate')},[338,-34,805,594,34,1224],8,64,cut='door')
add('goose_inner',['casing'],{'wall':('casing.gooseInner()','alu')},[204,-26,808,442,26,1236],8,64)
add('goose_strut',['casing'],{'strut':('casing.gooseStrut()','alu')},[225,-46,872,575,46,1110],8,8,cut='door')
for k,(n,z0,z1) in enumerate(((40,1217,1335),(56,1335,1441))): add(f'case_hpc_{k+1}',['casing'],{'shell':(f'casing.hpcVarCase({k})','ti')},[345,-38,z0-6,434,38,z1+6],8,n,cut='door')
for k,(n,r0,r1,z,pr) in enumerate(((40,444,454,1282,3.1),(56,434,444,1402,3.1))): add(f'ring_vsv_{k+1}',['casing'],{'ring':(f'casing.unisonRing({r0},{r1},{z-9.5},{z+9.5},{n},{pr})','alu')},[r0-6,-40,z-15,r1+6,40,z+15],8,n,cut='door')
add('carrier_hpc',['casing'],{'carrier':('casing.hpcCarrier()','ti')},[330,-22,1434,380,22,1808],8,64,cut='door')
add('case_hpc_3',['casing'],{'skin':('casing.hpcSkin()','ti'),'bolts':('casing.hpcBolts()','steel')},[355,-28,1190,478,28,1608],8,64,cut='door')
add('case_bleed',['casing'],{'belt':('casing.bleedBelt()','steelcase')},[402,-28,1578,476,28,1722],8,64,cut='door')
add('case_dome',['casing'],{'cone':('casing.nozzleCone()','steelcase')},[395,-118,1704,575,118,1896],8,16,cut='door')
add('case_barrel',['casing'],{'barrel':('casing.barrel()','steelcase'),'bolts':('casing.barrelBolts()','steel')},[470,-32,1862,574,32,2412],8,64,cut='door')
add('diffuser',['casing'],{'diffuser':('casing.diffuser()','nickel')},[274,-46,1724,440,46,1866],8,32,cut='door')
add('case_inner',['casing'],{'wall':('casing.innerCase()','nickel')},[196,-38,1850,340,38,2242],8,32)

# ------------------------------------------------------------------ combustor
add('comb_outer',['combustor'],{'liner':('combustor.liner(0)','burnt')},[394,-52,1930,480,52,2246],8,32,cut='door')
add('comb_inner',['combustor'],{'liner':('combustor.liner(1)','burnt')},[306,-40,1930,342,40,2246],8,32)
add('comb_dome',['combustor'],{'dome':('combustor.dome()','burnt')},[308,-104,1866,476,104,1956],8,16)
add('comb_swirler',['combustor'],{'swirler':('combustor.swirler()','nickel')},[332,-60,1884,452,60,1964],8,16)
add('comb_stem',['combustor'],{'stem':('combustor.stem()','steel')},[368,-30,1768,524,30,1932],7,16,cut='door')
add('comb_igniter',['combustor'],{'igniter':('combustor.igniter()','steel')},[450,-32,1972,630,32,2036],7,1,only=[202.5+11.25,22.5],cut='door')

# ------------------------------------------------------------------ turbine cases, frames, exhaust
sr=[(396,442),(416,482),(452,516),(602,680),(684,768),(768,846)];s0=[2300,2476,2590,3125,3266,3418];s1=[2364,2528,2646,3182,3327,3482]
for j in range(6): add(f'{nm[j]}_shroud',['hotcase'],{'ring':(f'hotcase.shroudRing({j})','hot'),'comb':(f'hotcase.honeycomb({j})','abrade')},[sr[j][0],-46,s0[j]-5,sr[j][1],46,s1[j]+5],8,64,cut='door')
add('case_hot',['hotcase'],{'skin':('hotcase.hotCase()','steelcase'),'bolts':('hotcase.hotBolts()','steel')},[418,-34,2382,592,34,2982],8,64,cut='door')
add('hpt_support',['hotcase'],{'ring':('hotcase.hptSupport()','nickel')},[408,-30,2230,492,30,2386],8,64,cut='door')
add('duct_outer',['hotcase'],{'wall':('hotcase.ductOuter()','hot')},[468,-36,2644,584,36,3046],8,64,cut='door')
add('duct_inner',['hotcase'],{'wall':('hotcase.ductInner()','hot')},[150,-28,2644,474,28,3090],8,64)
add('duct_strut',['hotcase'],{'strut':('hotcase.ductStrut()','hot')},[300,-52,2680,560,52,2920],8,8,cut='door')
add('case_pt',['hotcase'],{'skin':('hotcase.ptCase()','steelcase')},[526,-48,2968,868,48,3546],8,64,cut='door')
add('pt_blocks',['hotcase'],{'block':('hotcase.ptBlock()','dark'),'bolt':('hotcase.ptBolts()','steel')},[796,-22,3470,868,22,3550],7,80,cut='door')
add('ex_frame',['hotcase'],{'frame':('hotcase.exFrame()','steelcase')},[788,-94,3478,870,94,3766],8,32,cut='door')
add('ex_sleeve',['hotcase'],{'sleeve':('hotcase.exSleeve()','lagging')},[790,-106,3745,966,106,4348],8,32,cut='door')
add('ex_hub',['hotcase'],{'cone':('hotcase.exHubCone()','hot')},[140,-60,3478,488,60,5690],9,32)
add('ex_strut',['hotcase'],{'strut':('hotcase.exStrut()','hot')},[385,-62,3505,850,62,3780],8,8,cut='door')
add('ex_drum',['hotcase'],{'drum':('hotcase.collector()','lagging'),'rings':('hotcase.collectorRings()','dark')},[150,-116,4318,1036,116,5692],9,32,cut='door')

# ------------------------------------------------------------------ fuel system
add('fuel_nozzle',['fuel'],{'body':('fuel.nozzleBody()','steel'),'screws':('fuel.nozzleScrews()','dark'),'plug':('fuel.nozzlePlug()','brass')},[452,-70,1612,712,70,1866],8,16,cut='door')
for k,(r0,r1,z,t) in enumerate(((664,740,1932,30),(666,736,1992,28),(630,684,2030,20))): add(f'fuel_ring{k+1}',['fuel'],{'ring':(f'fuel.manifold({k})','steel')},[r0-22,-150,z-t-4,r1+4,150,z+t+4],8,16,cut='door')
add('fuel_bracket',['fuel'],{'bracket':('fuel.manifoldBracket()','steel')},[546,-36,1888,730,36,2062],8,8,cut='door')
for v in (0,1): add(f'fuel_hose{v+1}',['fuel'],{'main':(f'fuel.mainHose({v})','sleeve'),'pilot':(f'fuel.pilotHose({v})','sleeve'),'liquid':('fuel.liquidTube()','steel'),'nuts':('fuel.hoseNuts()','steel')},[572,-112,1684,836,112,2064],8,8,cut='door',phase=11.25+22.5*v)

# ------------------------------------------------------------------ bleed and cooling air pipes (angles read off the side photo; the far side mirrors them)
def th(phi): return (180-phi)%360
for nme,d,phis in (('a',-6,(68,)),('b',10,(25,)),('c',13,(-9,)),('d',6,(-67,)),('e',8,(112,170,205,247))):
    add('bleed_'+nme,['piping'],{'pipe':(f'piping.bleedRun({d})','bronze'),'fittings':(f'piping.bleedFittings({d})','bronze'),'clamps':('piping.clamps()','steel')},[400,-125,1636,704,200,3028],9,1,only=[th(x) for x in phis],cut='door',phase=0)
add('air_ring',['piping'],{'ring':('piping.ringManifold()','bronze')},[608,-80,2970,764,80,3122],8,32,cut='door')
add('air_feed',['piping'],{'feed':('piping.ringFeed()','bronze')},[600,-40,3040,712,40,3162],7,16,cut='door')
add('air_stay',['piping'],{'stay':('piping.ringStay()','steel')},[600,-34,2965,806,34,3122],8,8,cut='door')
add('air_dump',['piping'],{'pipe':('piping.dumpPipe()','bronze')},[636,-92,2996,1016,92,4406],8,1,only=[61],phase=0)
add('acc_tubes',['piping'],{'tubes':('piping.coolingTubes()','steel')},[670,-94,3126,894,94,3406],8,32,cut='door')
for nme,skew,phis in (('a',6.5,(36.5,)),('b',3.5,(18.5,)),('c',-2.7,(-15.8,)),('d',-7.5,(-52,)),('e',0.0,(100,135,165,200,235))):      # near-side angles and lean read off the photo
    add('acc_strap_'+nme,['piping'],{'strap':(f'piping.coolingStrap({skew})','steelcase')},[676,-112,3096,942,112,3476],8,1,only=[th(x) for x in phis],cut='door',phase=0)

# ------------------------------------------------------------------ beams, bleed box, stands, hanger (whole-engine coordinates: phase 0, one copy)
def solo(name,pk,bodies,region,depth,cut='-',only=None): add(name,pk,bodies,region,depth,1,only=only or [0],cut=cut,phase=0)
solo('beam',['mounts'],{'beam':('mounts.beam()','alu'),'bolts':('mounts.beamBolts()','dark')},[-480,130,1130,-280,360,1580],8,'solo',[0,180])
for kk,ex in (('keep','max(mounts.bleedBox(), -kit.door())'),('lift','max(mounts.bleedBox(), kit.door())')): solo('bleed_box_'+kk,['mounts'],{'box':(ex,'black'),'bolts':(ex.replace('bleedBox','bleedBoxBolts'),'steel')},[-790,-900,800,790,770,1180],9,kk)
solo('stand_front',['mounts'],{'stand':('mounts.frontStand()','black'),'bolts':('mounts.standBolts(992, 106, 330)','steel')},[-460,-1090,840,460,-420,1145],8)
solo('stand_rear',['mounts'],{'stand':('mounts.rearStand()','black'),'yoke':('mounts.rearYoke()','steel'),'bolts':('mounts.standBolts(2912, 104, 520)','steel')},[-620,-1090,2770,620,-280,3054],9)
solo('front_leg',['service'],{'leg':('service.leg()','black'),'struts':('service.struts()','steel'),'bolts':('service.legBolts()','steel')},[-430,-1090,262,430,-462,482],9)
solo('drain_pump',['service'],{'pump':('service.pump()','dark')},[-388,-782,198,-272,-656,356],7)
solo('service_panel',['service'],{'panel':('service.panel()','dark'),'screws':('service.panelScrews()','steel'),'couplings':('service.couplings()','steel')},[-326,-1090,4,-236,-664,364],8)
solo('service_lines',['service'],{'lines':('service.lines()','steel'),'block':('service.floorBlock()','dark')},[-342,-1090,112,-214,-880,352],8)
solo('hanger',['mounts'],{'hanger':('mounts.hanger()','black')},[-800,340,3480,-560,1050,3745],8,'solo')
# ------------------------------------------------------------------ gearbox and accessories
solo('gearbox',['gear'],{'box':('gear.gearbox()','alu'),'bolts':('gear.gearboxBolts()','steel'),'pads':('gear.pads()','alu')},[-460,-850,480,460,-480,930],9)
solo('starter',['gear'],{'starter':('gear.starter()','steel')},[-220,-880,395,140,-540,590],8)
solo('accessories',['gear'],{'pumps':('gear.accessories()','black')},[-340,-850,375,400,-560,960],9)
solo('oil_tank',['gear'],{'tank':('gear.tank()','alu')},[-450,-765,1150,-50,-410,1530],8)
solo('oil_lines',['gear'],{'lines':('gear.oilLines()','steel'),'ends':('gear.lineEnds()','steel'),'clamps':('gear.lineClamps()','dark')},[-215,-680,1370,90,-470,2900],9)
solo('oil_block',['gear'],{'block':('gear.oilBlock()','dark')},[-85,-575,1350,85,-385,1470],8)
solo('act_vigv',['gear'],{'actuator':('gear.vigvActuator()','steel'),'bracket':('gear.vigvBracket()','dark')},[-560,380,-20,-150,740,150],8,'solo')
solo('act_vsv',['gear'],{'actuators':('gear.vsvActuators()','steel')},[-530,-20,1140,-420,200,1430],8,'solo')
solo('act_block_front',['gear'],{'block':('gear.sensorBlock(116, 668, 74)','dark')},[-290,600,60,-100,800,170],8,'solo')
solo('act_blocks_rear',['gear'],{'blocks':('min(gear.sensorBlock(1282, 474, 72), gear.sensorBlock(1402, 474, 72))','dark')},[-240,400,1235,-60,600,1450],8,'solo')
solo('crank_rail',['gear'],{'rail':('gear.crankRail()','dark')},[-300,320,1140,-160,470,1590],8,'solo')
solo('case_box',['gear'],{'box':('gear.caseBox()','dark')},[-720,60,580,-540,290,700],8,'solo')
solo('case_cables',['gear'],{'cables':('gear.caseCables()','rubber')},[-690,-190,420,-590,180,690],8,'solo')
solo('top_rail',['gear'],{'rail':('gear.topRail()','dark')},[-30,560,300,30,660,840],8,'solo')
add('case_strap',['gear'],{'strap':('gear.bandStrap()','dark')},[590,-130,400,632,130,444],8,16,cut='door')
add('case_tube',['gear'],{'tube':('gear.bandTube()','steel')},[590,-130,462,640,130,512],8,16,cut='door')
add('case_pad',['gear'],{'pad':('gear.casePad()','steel')},[608,-22,340,645,22,384],6,24,cut='door')
solo('control_unit',['gear'],{'box':('gear.controlUnit()','dark'),'screws':('gear.controlScrews()','steel')},[-740,-520,480,-450,-90,790],8,'solo')
solo('control_cables',['gear'],{'cables':('gear.controlCables()','rubber')},[-530,-690,500,-130,-420,760],8,'solo')
solo('slot_bar',['gear'],{'bar':('gear.slotBar()','dark')},[-500,380,190,-370,520,235],7,'solo')
solo('exciter_box',['gear'],{'box':('gear.exciterBox()','dark'),'cables':('gear.exciterCables()','rubber')},[-860,-930,2900,-230,-200,3500],9,'solo')
solo('conduits',['piping'],{'upper':('piping.upperConduit()','dark'),'lower':('piping.lowerConduit()','steel')},[-640,-460,2270,-10,640,2870],9,'solo',[0,180])
solo('beam_lines',['piping'],{'lines':('piping.beamLines()','steel')},[-525,-130,1320,-170,440,1380],8,'solo',[0,180])
add('sensor_cable',['piping'],{'cable':('piping.sensorCable()','rubber')},[715,-160,3070,778,160,3125],8,16,cut='door')
