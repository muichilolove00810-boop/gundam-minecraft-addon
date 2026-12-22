# 탈라스 심해함대 20기: 잠수복과 배, 바다 생물에서 따온 수륙 양용 기체 (오리지널)
from orig import *
@unit('th_bathy','배티스','TH-01 BATHYS',18.0,'w=D8A03A b=6A3A22 r=E8E0C8 k=20282C f=6A6A62 P=8AE8FF E=8AF8E0 G=8AF8E0',{1:'잠수 도끼',2:('beam','압력 소총'),3:('missile','어뢰',{'src':'back'}),4:('whip','생명줄'),5:('vulcan','기포 발칸')})
def _(): mk('dome','egg','belt','drum','coil','diver','tanks'); rifle('b',7.6,'b',c2='w'); melee('axe',c='b',b='s')
@unit('th_abyssal','아비살','TH-02 ABYSSAL',21.0,'w=1E2A4A b=3A6A8A r=8AF0E0 k=0E1424 f=46587A P=6AFFF0 E=FF6AA0 G=6AFFE0',{1:'이빨 톱검',2:('beam','유광 소총'),3:('mega','심연의 눈',{'src':'chest'}),4:('funnel','발광 포자'),5:('vulcan','수압 발칸')})
def _(): mk('lure','shell','fins','fin','claw','flare','tent',k=1.06); rifle('b',8,'h',c2='k'); funnels('cone',6,'G','b',.8); melee('great',10,c='b',b='r')
@unit('th_mantara','만타라','TH-03 MANTARA',19.2,'w=3A4A5A b=E8EEF2 r=5AB8D8 k=18222C f=5A6A7A P=8ADFFF E=8ADFFF',{1:'꼬리 가시',2:('beam','파동 소총'),3:('fist','활공 돌진'),4:('missile','수중 어뢰',{'src':'back'}),5:('vulcan','초음파',{'src':'head'})})
def _(): mk('manta','keel','tail','blade','wing','flare',None); wg('ray','w','b','r'); jet((.8,15.8,-2.6,.6,4.0)); rifle('r',8.6,'b',c2='b'); melee('spear',9,c='r',b='b')
@unit('th_nautil','노틸레온','TH-04 NAUTILEON',20.0,'w=F0DCC0 b=B8583A r=3A6A7A k=2A2420 f=7A7064 P=FFD8A8 E=5AE8E0 G=5AE8E0',{1:'나선 송곳',2:('gat','촉수 개틀링'),3:('mega','나선 포',{'src':'back'}),4:('whip','촉수 결박'),5:('vulcan','먹물 발칸')})
def _():
    mk('nauti','shell','drape','shell','coil','diver',None); part('torso'); [C('w' if i%2 else 'b',(0,18.6+.35*i,-3.6-.1*i),3.9-.75*i,2.2+.45*i,'x',n=14) for i in range(4)]; jet((1.2,15.6,-3.0,.5,3.6)); rifle('r',7.8,'g',c2='b'); melee('lance',8,c='b',b='w')
@unit('th_crustac','크러스토어','TH-05 CRUSTORE',22.2,'w=C83A2A b=F0C89A r=2A3A4A k=2A1A18 f=7A5A50 P=FFB08A E=3AF0FF',{1:('fist','집게 분쇄'),2:('beam2','집게 쌍포',{'src':'arm'}),3:('bz','고둥 포'),4:('fist','옆걸음 돌진'),5:('vulcan','거품 발칸',{'src':'chest'})})
def _():
    mk('tri','egg','belt','spike','shell','bird','shell',k=1.1); part('farmL'); H('w',[(3.0,12.0,1.4),(6.4,12.4,1.4),(7.2,8.6,1.0),(6.0,5.0,.4),(5.0,8.6,1.2),(3.2,11.8,-1.4),(6.4,12.2,-1.4),(6.6,8.6,-1.0)]); H('b',[(2.8,11.6,1.0),(4.0,11.4,1.0),(4.6,7.6,.8),(5.0,5.6,.3),(2.8,8.4,.8),(3.0,11.4,-1.0),(3.6,8,-.8)]); bazooka('b',10,.8,'w','b'); rifle('r',6,'p',c2='b'); melee('fist')
@unit('th_medusal','메두셀','TH-06 MEDUSELLE',18.8,'w=C8B8E8 b=6A5AA8 r=F8F0FF k=2A2444 f=7E76A0 P=F0B8FF E=FF8AE8 G=E8C0FF',{1:'자포 채찍',2:('beam','해류 소총'),3:('flame','자포 안개',{'src':'chest'}),4:('funnel','새끼 해파리'),5:('vulcan','자포 발칸')})
def _():
    mk('dome','cage','drape','shell','coil','stilt','tent'); part('head'); L('w',[(23.0,0,0,2.0,2.0),(22.0,0,0,4.6,4.6),(21.4,0,0,5.6,5.6),(21.1,0,0,5.0,5.0)]); rifle('b',7.2,'b',c2='w'); funnels('cone',6,'w','b',.9); melee('whip',9,c='b',b='P')
@unit('th_keelhaul','킬홀','TH-07 KEELHAUL',21.6,'w=4A3A32 b=C8B48A r=A83A3A k=1E1816 f=66584E P=FFC87A E=FFD86A',{1:'닻',2:('beam2','현측 연장포'),3:('bz','함포'),4:('whip','닻줄'),5:('mg','갑판 기총',{'src':'chest'})})
def _():
    mk('peri','keel','belt','roof','box','diver','anchor',k=1.1); part('hood',True); [C('k',(6.0,18.0+i*1.1,.9),.26,1.8,'z',n=8) for i in range(2)]; rifle('b',9,'t',c2='k'); bazooka('k',12,.75,'b','c'); part('saber'); C('b',(0,1.6,0),.24,7.0,n=8); ring('b',(0,5.6,0),.6,.14,8,'x'); ring('k',(0,-.6,0),2.4,.36,8,'x',200,340); [cone('k',(0,-1.4,q*2.2),(0,.6,q*2.9),.5,4) for q in(-1,1)]; M_['mel']='mace'
@unit('th_coralis','코랄리스','TH-08 CORALIS',17.4,'w=F08A7A b=F8E8D8 r=2AA89A k=3A2A2E f=8A6E6C P=FFB8B0 E=3AFFE0 G=3AFFE0',{1:'산호 창',2:('rapid','폴립 소총'),3:('missile','산란 유도탄',{'src':'back'}),4:('funnel','열대어 편대'),5:('vulcan','석회 발칸')})
def _():
    mk('fan','ribbon','fins','fin','wing','diver',None,k=.97); part('wing',True); [(tube('w' if i%2 else 'b',[(1.4,18.4-i*.8,-2.6),(3.6+i*.6,21.6-i*1.8,-3.2),(4.2+i*1.2,25.4-i*3.4,-3.0)],.36,1,5),tube('w' if i%2 else 'b',[(3.6+i*.6,21.6-i*1.8,-3.2),(6.0+i*.6,23.0-i*2.6,-3.6)],.28,1,5),C('r',(4.2+i*1.2,25.6-i*3.4,-3.0),.45,.5,n=6)) for i in range(4)]; jet((.8,16,-2.6,.5,3.6)); rifle('r',7.4,'b',c2='b'); funnels('sword',6,'r','b',.7); melee('spear',9,c='r',b='w')
@unit('th_orcan','오르칸','TH-09 ORCAN',20.8,'w=1C1E28 b=F2F2F2 r=3A7AB8 k=101218 f=52566A P=8AD8FF E=F2F2F2',{1:'지느러미 대검',2:('beam','음향 소총'),3:('fist','돌고래 도약'),4:('missile','유도 어뢰',{'src':'back'}),5:('vulcan','초음파',{'src':'head'})})
def _():
    mk('shark','keel','tail','fin','shell','flare','screw',k=1.06); part('torso'); H('w',[(-.25,19.8,-1.6),(.25,19.8,-1.6),(0,25.8,-4.6),(0,19.0,-4.2),(0,21.4,-4.4)]); part('head'); B('b',(.8,.7),(20.9,21.25),(.5,.9),m=True); rifle('r',8.6,'b',c2='b'); melee('great',11,c='w',b='b')
@unit('th_sentinel','등대지기','TH-10 LIGHTKEEPER',23.6,'w=F0F0EC b=C83A3A r=2A4A6A k=20262E f=7A808A P=FFF0A0 E=FFF0A0 G=FFF0A0',{1:'파수 창',2:('beam3','탐조 저격포'),3:('sat','탐조등 집속',{'src':'head'}),4:('missile','조명탄',{'src':'hood'}),5:('vulcan','안개 나팔')})
def _():
    mk('lamp','tower','kilt','turret','box','pillar','crane',k=1.14); part('torso'); [B('b',(0,0),(16.0+i*1.5,16.7+i*1.5),(4.0-.16*i,3.4-.1*i),(1,1)) for i in range(3)]; rifle('r',12.5,'l',c2='w'); melee('spear',10,c='b',b='w')
@unit('th_puffer','퍼퍼돔','TH-11 PUFFERDOME',16.0,'w=E8D84A b=3A8A9A r=F8F4E0 k=24302E f=76786A P=FFF08A E=FF5A3A G=FFD83A',{1:'가시 철퇴',2:('gat','가시 개틀링'),3:('grenade','팽창 폭뢰',{'src':'chest'}),4:('missile','가시 유도탄',{'src':'back'}),5:('vulcan','가시 발칸')})
def _():
    mk('sunk','egg','belt','spike','shell','diver','tanks',k=.96); part('torso'); [cone('r',(2.4*cos(t)*cos(p),17.6+2.0*sin(p),.2+2.1*sin(t)*cos(p)),(4.3*cos(t)*cos(p),17.6+3.8*sin(p),.2+3.9*sin(t)*cos(p)),.32,4) for p in(-.5,.15) for t in np.radians((35,70,110,145,215,325))]; rifle('b',7,'g',c2='k'); melee('mace',c='b',b='r')
@unit('th_triton','트리톤 코르','TH-12 TRITON KOR',22.8,'w=2A8A8A b=E0C05A r=F0F4F0 k=163234 f=5E8282 P=8AFFE8 E=FFE87A G=8AFFE8',{1:'조류 삼지창',2:('beam','소라 소총'),3:('sat','해일 소환',{'src':'chest'}),4:('whip','물기둥'),5:('gat','파도 발칸',{'src':'arm'})},mel=1)
def _(): mk('plume','shell','kilt','roof','shell','flare','shell',k=1.12); rifle('b',8.6,'h',c2='w'); shield([(0,4.8),(2.0,3.8),(3.0,1.4),(2.2,-1.4),(.8,-3.4),(-.8,-3.4),(-2.2,-1.4),(-3.0,1.4),(-2.0,3.8)],(('b',1),('w',.84),('r',.4)),s=1.0); melee('trident',c='b',b='P',s=1.2)
@unit('th_diverbell','다이버벨','TH-13 DIVER BELL',14.8,'w=E86A3A b=F4ECD8 r=2A5A7A k=24282E f=70747A P=8AE0FF E=FFF0A0 G=9AF0FF',{1:'수중 절단기',2:('mg','작살 기관총'),3:('whip','견인 밧줄'),4:('grenade','폭뢰',{'src':'hand'}),5:('vulcan','작업등')})
def _(): mk('dome','boiler','belt','cog','saw','diver','screw',k=.9); rifle('r',6,'m',c2='b'); melee('axe',c='r',b='s',s=.9)
@unit('th_leviath','레비아손','TH-14 LEVIATHORN',25.2,'w=2E5A4A b=B8D0A0 r=E86A4A k=14241E f=567064 P=A8FFB0 E=FF7A3A G=A8FFB0',{1:'해룡 대검',2:('mega','해룡 포효',{'src':'head'}),3:('missile','비늘 일제사격',{'src':'back'}),4:('whip','해룡 꼬리'),5:('gat','물살 발칸',{'src':'arm'})})
def _():
    mk('beetle','shell','tail','blade','claw','hoof','shell',k=1.18); part('torso'); [H('r',[(-.14,20.6-i*1.5,-2.6-.5*i),(.14,20.6-i*1.5,-2.6-.5*i),(0,23.4-i*2.0,-4.8-.5*i),(0,19.2-i*1.5,-3.6-.5*i)]) for i in range(3)]; rifle('b',9.4,'h',c2='w'); melee('great',12.5,c='b',b='r')
@unit('th_sailmaster','세일마스터','TH-15 SAILMASTER',19.6,'w=8A5A34 b=F4EEDC r=2A3A6A k=2A201A f=786654 P=FFE0A8 E=8AE0FF',{1:'항해사의 검',2:('beam','육분의 저격기'),3:('bz','갑판 포'),4:('missile','신호 로켓',{'src':'back'}),5:('vulcan','포도탄')})
def _(): mk('peri','keel','belt','cog','piston','hoof',None); wg('sail','b','w','r',1.02); part('torso'); tube('w',[(0,18.0,-2.6),(0,28.4,-3.0)],.28,1,6); H('r',[(0,28.2,-3.0),(0,26.8,-3.0),(.1,27.6,-6.2),(-.1,27.2,-5.0)]); jet((.8,16,-2.6,.5,3.8)); rifle('r',10.5,'l',c2='w'); bazooka('w',9.5,.7,'r','b'); melee('katana',9,c='r',b='s')
@unit('th_glacier','글레이시어','TH-16 GLACIERE',22.0,'w=D8ECF4 b=5A9AC0 r=2A4A6A k=1E3240 f=7A96A4 P=C8F8FF E=5AD8FF G=C8F8FF',{1:'빙하 쐐기',2:('beam','결빙 소총'),3:('mega','극저온 포',{'src':'chest'}),4:('grenade','얼음 폭뢰',{'src':'hand'}),5:('vulcan','우박 발칸')})
def _():
    mk('obel','slab','plates','spike','box','tread',None,k=1.12); part('wing',True); [cone('w' if i%2 else 'b',(1.6,18.6-i*1.2,-2.4),(3.4+i*1.6,26.0-i*3.0,-4.2),1.0,5) for i in range(4)]; jet((1.0,15.8,-2.4,.55,3.6)); rifle('r',8.8,'h',c2='w'); melee('lance',9,c='b',b='w')
@unit('th_eelion','일렉시온','TH-17 ELEXION',17.8,'w=3A3A6A b=E8E03A r=C8D8F0 k=18182E f=56587C P=FFFF6A E=FFFF4A G=FFFF6A',{1:'방전 채찍',2:('rapid','방전 소총'),3:('mega','뇌격 방류',{'src':'chest'}),4:('whip','전기 사슬'),5:('vulcan','정전기 발칸')},mel=1)
def _(): mk('shark','ribbon','tail','blade','coil','blade',None); part('torso'); P=[(1.0,17.0,-2.6),(3.4,19.6,-4.4),(6.2,19.0,-4.6),(8.0,15.4,-4.0),(8.6,11.0,-3.0)]; [(tube('w',P,.5,1,7,m=True),[C('G',p,.62,.34,n=8,m=True) for p in P[1:4]])]; jet((.7,15.8,-2.6,.45,3.6)); rifle('b',8,'t',c2='w'); melee('whip',10,c='b',b='P')
@unit('th_bubbler','버블러','TH-18 BUBBLER',15.2,'w=8AD0F0 b=F8F8FC r=F0708A k=223A4A f=7A98AA P=D8F8FF E=FF8AA8 G=D8F4FF',{1:'뜰채 망치',2:('grenade','거품 포탄',{'src':'hand'}),3:('bz','대형 거품 포'),4:('funnel','떠다니는 거품'),5:('vulcan','거품 발칸')})
def _(): mk('owl','egg','belt','shell','shell','flare','tanks',k=.92); rifle('r',6.4,'h',c2='b'); bazooka('b',8.5,.8,'r','b'); funnels('cone',6,'G','b',.9); melee('hammer',c='r',b='b',s=.9)
@unit('th_tidecaller','타이드콜러','TH-19 TIDECALLER',20.4,'w=3A6AA0 b=D8E8F0 r=E8C88A k=1A2A40 f=6280A0 P=A8E0FF E=A8F0FF G=A8F0FF',{1:'조석 지팡이',2:('beam','월광 소총'),3:('sat','만조',{'src':'back'}),4:('funnel','달의 위상'),5:('vulcan','물안개 발칸')})
def _(): mk('halo','cage','drape','roof','wing','flare','ring',k=1.05); rifle('b',9,'l',c2='r'); funnels('sword',6,'r','b',.8); melee('spear',11,c='r',b='b')
@unit('th_krakenor','크라케노르','TH-20 KRAKENOR',27.0,'w=6A2A4A b=E0A89A r=3AD8C8 k=240F1A f=7A5060 P=6AFFE8 E=FFE04A G=6AFFE8',{1:'촉수 대낫',2:('beam2','쌍안 광선',{'src':'head'}),3:('sat','소용돌이 포',{'src':'chest'}),4:('whip','여덟 촉수'),5:('missile','먹물 어뢰',{'src':'back'})},mel=1)
def _():
    mk('lure','egg','drape','shell','claw','flare','tent',k=1.22); part('waist'); [tube('w' if i%2 else 'b',[(2.2*cos(t),13.4,1.9*sin(t)),(3.6*cos(t),10.4,3.2*sin(t)),(3.4*cos(t+.2),7.0,3.6*sin(t+.2)),(4.8*cos(t+.4),4.2,4.8*sin(t+.4))],.5,1,6) for i,t in enumerate(np.radians((20,160,200,235,305,340)))]; rifle('b',9,'h',c2='k'); melee('scythe',c='b',b='P',s=1.15)
