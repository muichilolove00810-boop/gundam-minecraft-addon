# 바이가르 공업연맹 20기: 굴뚝과 보일러, 포신으로 이루어진 중장갑 공성기 (오리지널)
from orig import *
A1={1:'단조 망치',2:('mg','리벳 기관포'),3:('bz','공성 박격포'),5:('vulcan','근접 방어포')}
@unit('vg_kettle','케틀로어','VG-01 KETTLEROAR',17.0,'w=B5622E b=3E4A48 r=E0C27A y=E0C27A k=1E1D1C f=6C6A62 P=FFB04A E=FFD86A',{1:'단조 망치',2:('mg','리벳 기관포'),3:('bz','공성 박격포'),4:('flame','증기 방사',{'src':'chest'}),5:('vulcan','근접 방어포')})
def _(): mk('slot','boiler','plates','drum','piston','pillar','stacks'); rifle('k',7.2,'m',c2='f'); bazooka('b',9.5,.75,'y','b'); melee('hammer',c='b',b='y')
@unit('vg_anvil','안빌로드','VG-02 ANVILORD',20.0,'w=5A6670 b=D88A2E r=E8E2D0 k=20242A f=4E5258 P=FF8A3A E=FFB04A F=FF7A2A',{1:'쌍두 해머',2:('grenade','산탄 포',{'src':'hand'}),3:('mega','용광로 포',{'src':'chest'}),4:('fist','모루 돌진'),5:('mg','동축 기관포')})
def _(): mk('bull','slab','belt','cog','box','tread','gear',k=1.1); rifle('k',6.4,'g',c2='f'); melee('hammer',c='w',b='b'); shield('box',(('b',1),('k',.7)),s=1.2)
@unit('vg_smelter','스멜터','VG-03 SMELTER',18.4,'w=3C3230 b=8A3A20 r=F0B23A k=1A1614 f=6A5A50 P=FF7A2A E=FF8A2A G=FF8A2A',{1:'용융 도끼',2:('flame','화염 방사기',{'src':'hand'}),3:('mega','용융 포',{'src':'chest'}),4:('grenade','쇳물 탄',{'src':'arm'}),5:('mg','동축 기관포')})
def _(): mk('lamp','cage','kilt','shell','box','pillar','tanks'); rifle('b',7.0,'h',c2='k'); melee('axe',c='b',b='P')
@unit('vg_longbarrow','롱배로우','VG-04 LONGBARROW',19.0,'w=8A8F6A b=4C5240 r=C9B98A k=23261E f=5E6052 P=FFD06A E=9AF0C0',{1:'야전삽 칼날',2:('beam3','장거리 저격포'),3:('bz','280mm 장포신 포'),4:('missile','관측 유도탄',{'src':'back'}),5:('mg','동축 기관포')})
def _(): mk('peri','tower','plates','plate','piston','tread','crane'); rifle('b',13.0,'l',c2='k'); bazooka('b',15.5,.5,'k','c'); melee('spear',8,c='b',b='s')
@unit('vg_mortarch','모르타크','VG-05 MORTARCH',21.5,'w=6E4A5E b=C8B088 r=2E2A34 k=241C24 f=6E6270 P=FFB86A E=FFE08A',{1:'철퇴',2:('mg','중기관포'),3:('missile','등 박격포 일제사격',{'src':'back'}),4:('grenade','확산 유탄',{'src':'hood'}),5:('vulcan','근접 방어포')})
def _():
    mk('sunk','boiler','belt','turret','box','pillar',None,k=1.15); part('torso'); B('k',(0,-2.6),(16.0,20.4),(5.0,2.2),(.9,.9)); [(C('b',(x,21.4,-2.2+z),.62,2.6,n=10),C('k',(x,22.75,-2.2+z),.44,.1,n=10)) for x in(-1.8,-.6,.6,1.8) for z in(-.8,.7)]; rifle('k',7.6,'m',c2='b'); melee('mace',c='r',b='b')
@unit('vg_bulwark','벌와크','VG-06 BULWARK',22.5,'w=D8D2BE b=7A2A2E r=3A3A40 k=26262A f=6A665E P=FFC86A E=FF5A4A',{1:'성문 망치',2:('mg','총안 기관포',{'src':'chest'}),3:('mega','성벽 주포'),4:('fist','방벽 돌진'),5:('vulcan','근접 방어포')})
def _():
    mk('slot','tower','plates','plate','box','tread','tanks',k=1.2); part('torso'); [B('w',(x,1.4),(20.0,20.8),(.7,.5)) for x in(-1.2,0,1.2)]; shield([(-2.4,6.0),(2.4,6.0),(2.4,-6.4),(-2.4,-6.4)],(('w',1),('b',.8)),s=1.0,slit='k'); part('shield'); [B('w',(.3,z),(6.0,7.0),(.6,1.0)) for z in(-1.7,0,1.7)]; rifle('r',10,'h',c2='b'); melee('hammer',c='r',b='b')
@unit('vg_sprocket','스프로켓','VG-07 SPROCKET',14.6,'w=E0B030 b=3A4048 r=E8E4DA k=22262A f=6E7076 P=FFE06A E=5AF0E0',{1:'회전 톱날',2:('mg','못 발사기'),4:('whip','갈고리 사슬'),5:('vulcan','용접 불꽃')})
def _(): mk('owl','slab','belt','cog','saw','bird','gear',k=.92); rifle('b',5.4,'p',c2='k'); melee('axe',c='b',b='s')
@unit('vg_derrick','데릭','VG-08 DERRICK',20.4,'w=C2502A b=E2DCCB r=2E3034 k=24262A f=70706A P=FFD25A E=FFF0A0',{1:'드릴 창',2:('grenade','폭파 작약',{'src':'hand'}),3:('missile','시추 유도탄',{'src':'back'}),4:('whip','크레인 갈고리'),5:('mg','동축 기관포')})
def _(): mk('lamp','cross','belt','turret','piston','tread','crane',k=1.05); rifle('k',6.6,'g',c2='f'); melee('lance',7.5,c='b',b='s')
@unit('vg_cinder','신더잭','VG-09 CINDERJACK',16.2,'w=44484E b=E26A2A r=F2E2B0 k=1C1E22 f=62666C P=FF8A3A E=FF6A2A G=FF8A3A',{1:'쌍날 부지깽이',2:('gat','불씨 개틀링'),3:('flame','화염 폭풍',{'src':'arm'}),4:('grenade','소이탄',{'src':'hood'}),5:('vulcan','근접 방어포')})
def _(): mk('slash','cage','kilt','spike','piston','hoof','stacks',k=.95); rifle('b',7.8,'g',c2='k'); melee('trident',c='k',b='P')
@unit('vg_ballast','발라스트','VG-10 BALLAST',23.5,'w=4A6A72 b=C8A46A r=D8E0DC k=1E2A2E f=5E6E70 P=FFD88A E=FFD86A',{1:'파성추',2:('mg','쌍열 기관포',{'src':'arm'}),3:('bz','중력추 투척기'),4:('fist','몸통 박치기'),5:('vulcan','근접 방어포')})
def _():
    mk('sunk','egg','plates','drum','shell','pillar','tanks',k=1.2); part('torso'); C('b',(0,16.8,2.6),1.3,1.6,'z',n=10,r2=.9); bazooka('k',8.5,.85,'b','b'); melee('mace',c='b',b='r'); rifle('w',6.0,'h',c2='k')
@unit('vg_gantry','갠트리','VG-11 GANTRY',25.5,'w=A8A294 b=34506A r=E28A2A k=22282E f=6A6C6C P=8AE0FF E=8AE0FF',{1:'궤도 절단기',2:('beam2','쌍열 레일포'),3:('sat','열차포',{'src':'bazooka'}),4:('missile','수직 발사관',{'src':'back'}),5:('gat','측면 개틀링')})
def _():
    mk('peri','slab','plates','turret','box','tread',None,k=1.15); part('torso'); B('b',(0,-2.8),(15.4,21.0),(4.6,2.4),(.9,.9)); [B('r',(x,-4.1),(16.2,20.2),(.8,.3)) for x in(-1.4,0,1.4)]; jet((1.2,15.4,-3.6,.6,4.0)); bazooka('b',16.0,.8,'k','d'); rifle('b',9.5,'t',c2='k'); melee('great',11,c='k',b='P')
@unit('vg_tinderbox','틴더박스','VG-12 TINDERBOX',15.4,'w=A83228 b=2C2A2E r=F0D890 k=1E1C20 f=5E5A5C P=FFC04A E=FFE08A',{1:'폭쇄 곤봉',2:('grenade','연발 유탄',{'src':'hand'}),3:('missile','상자형 일제사격',{'src':'hood'}),4:('missile','등 일제사격',{'src':'back'}),5:('vulcan','근접 방어포')})
def _():
    mk('tri','slab','belt','drum','box','hoof','tanks',k=.95); part('hood',True); B('b',(4.9,0),(19.6,23.0),(2.4,3.0),(1,1)); [C('r',(4.4+x,20.4+y,1.55),.3,.16,'z',n=8) for x in(0,1.0) for y in(0,.9,1.8)]; rifle('k',6.0,'g',c2='b'); melee('mace',c='b',b='r')
@unit('vg_furrow','퍼로우','VG-13 FURROW',17.6,'w=6E7E3A b=D8C8A0 r=8A4A2A k=24281A f=64665A P=E8FF6A E=E8FF8A',{1:'쟁기날 대낫',2:('mg','씨앗 기관포'),3:('bz','퇴비 투척포'),4:('fist','쟁기 돌진'),5:('vulcan','근접 방어포')})
def _():
    mk('bull','keel','tail','plate','piston','hoof','tanks'); part('waist'); H('r',[(0,13.6,1.6),(2.6,13.0,1.8),(2.2,11.2,3.4),(0,11.0,4.2),(0,12.4,1.4)],m=True); rifle('k',7.2,'m',c2='b'); bazooka('b',9,.65,'r','b'); melee('scythe',c='r',b='P')
@unit('vg_gavel','가벨','VG-14 GAVEL',19.6,'w=3E3A5A b=C8C0D8 r=D8A83A k=1E1C2A f=5E5A70 P=FFD86A E=FFE89A',{1:'판결의 대망치',2:('beam','기립 소총'),3:('mega','선고 포',{'src':'chest'}),4:('fist','낙하 판결'),5:('mg','동축 기관포')})
def _(): mk('obel','tower','drape','roof','box','pillar','banner'); rifle('b',8.6,'b',c2='k'); melee('hammer',c='r',b='b',s=1.1)
@unit('vg_rustking','러스트킹','VG-15 RUST KING',24.5,'w=7A4428 b=4A5A4A r=C8C09A k=22201C f=66584C P=9AFF6A E=AAFF5A G=9AFF6A',{1:'녹슨 왕검',2:('gat','고철 개틀링'),3:('mega','방사 심장 포',{'src':'chest'}),4:('whip','고철 사슬'),5:('mg','동축 기관포')})
def _():
    mk('plume','cage','drape','spike','claw','pillar','gear',k=1.15); part('head'); [cone('r',(1.1*cos(t),21.8,1.1*sin(t)),(1.5*cos(t),23.2,1.5*sin(t)),.26,4) for t in np.arange(6)*pi/3]; rifle('b',8.4,'g',c2='k'); melee('great',12,c='b',b='r')
@unit('vg_pylon','파일런','VG-16 PYLON',18.8,'w=E4E4DA b=E04A3A r=2E3440 k=24282E f=6E7278 P=7AD8FF E=7AD8FF G=7AD8FF',{1:'고압 창',2:('beam','아크 방전기'),3:('mega','송전탑 포',{'src':'back'}),4:('whip','고압 전선'),5:('vulcan','근접 방어포')})
def _():
    mk('halo','cross','belt','turret','coil','stilt',None); part('torso'); [tube('b',[(q*2.0,16.4,-2.4),(q*.5,26.4,-3.0)],.2,1,5) for q in(-1,1)]; [B('w',(0,-2.7-.05*i),(18.6+i*2.4,18.9+i*2.4),(5.6-i*1.4,.3)) for i in range(4)]; [C('G',(q*(2.8-.7*i),18.2+i*2.4,-2.7),.26,.5,n=8) for q in(-1,1) for i in range(3)]; jet((1.0,16.2,-2.8,.5,3.6)); rifle('r',8.0,'t',c2='b'); melee('spear',9,c='r',b='P')
@unit('vg_quarry','쿼리맨','VG-17 QUARRYMAN',16.8,'w=9A8E80 b=5E4E44 r=E8B83A k=26221E f=6A625A P=FFC86A E=FFD86A',{1:'곡괭이',2:('grenade','암석 투척',{'src':'hand'}),3:('missile','발파 로켓',{'src':'hood'}),4:('fist','낙석 주먹'),5:('mg','동축 기관포')})
def _(): mk('lamp','shell','plates','shell','claw','tread','stacks'); rifle('b',5.8,'h',c2='k'); melee('axe',c='b',b='s')
@unit('vg_clarion','클라리온','VG-18 CLARION',20.8,'w=C8A23A b=5A1E2A r=F0E8D0 k=2A1A1C f=7A6A4A P=FFE88A E=FFF0B0 G=FFE88A',{1:'군기 창',2:('beam','나팔 소총'),3:('sat','음파 나팔포',{'src':'back'}),4:('missile','축포',{'src':'hood'}),5:('vulcan','근접 방어포')})
def _():
    mk('plume','boiler','kilt','roof','piston','hoof','banner'); part('torso'); [tube('w',[(q*1.6,18.4,-2.6),(q*3.2,22.0,-3.0),(q*3.4,23.4,-1.0)],.4,1,8) for q in(-1,1)]; cone('w',(3.4,23.4,-1.0),(3.6,23.8,2.2),.45,10,1.5,m=True); rifle('b',8.4,'b',c2='w'); melee('spear',10,c='w',b='r')
@unit('vg_foundling','파운들링','VG-19 FOUNDLING',14.4,'w=7AA8A0 b=E8E0CC r=E07A4A k=2A3432 f=6A7672 P=FFD88A E=FFF0C0 G=FFE8A0',{1:'렌치 망치',2:('mg','연습용 기관총'),3:('bz','신호탄 발사기'),5:('vulcan','섬광등')})
def _(): mk('dome','egg','belt','drum','piston','tread','tanks',k=.88); rifle('b',5.6,'p',c2='k'); bazooka('b',7.5,.5,'r','b'); melee('hammer',c='r',b='b',s=.85)
@unit('vg_colossus','콜 그라눔','VG-20 COL GRANUM',27.0,'w=54585E b=B8863A r=C83A2A k=1C1E22 f=64666A P=FF9A4A E=FF6A3A F=FF8A3A',{1:'대륙 분쇄추',2:('gat','쌍열 개틀링',{'src':'arm'}),3:('sat','공성 주포'),4:('missile','굴뚝 일제사격',{'src':'back'}),5:('mg','총안 기관포',{'src':'chest'})})
def _():
    mk('bull','boiler','plates','turret','claw','tread','stacks',k=1.25); part('torso'); B('b',(0,1.6),(19.2,19.9),(4.0,1.0)); part('farm',True); [C('k',(5.9,12.6,.8*q),.3,5.0,n=8) for q in(-1,1)]; bazooka('w',15,1.0,'b','b'); rifle('k',8,'g',c2='b'); melee('mace',c='b',b='r',s=1.1)
