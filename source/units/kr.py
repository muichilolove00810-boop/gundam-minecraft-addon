# 카르낙 투기회 20기: 투기장의 가면과 장식, 짐승을 본뜬 근접 격투기체 (오리지널)
from orig import *
@unit('kr_retiar','레티아르','KR-01 RETIAR',17.8,'w=B88A4A b=2E6A72 r=E8DCC0 k=2A2420 f=6E665A P=8AF0E0 E=8AF0E0',{1:'투망 삼지창',2:('whip','강철 투망'),3:('fist','발 걸기'),5:('vulcan','모래 뿌리기')},mel=1)
def _(): mk('slash','cross','kilt','plate','piston','hoof','banner'); rifle('b',5.4,'p',c2='w'); melee('trident',c='b',b='w',s=1.1)
@unit('kr_murmil','무르밀로 강','KR-02 MURMILO GANG',19.8,'w=8E8E96 b=A82A2A r=E0B04A k=22222A f=606068 P=FFB05A E=FFC84A',{1:'투기장 단검',2:('beam','관중석 저격기'),3:('fist','방패 강타'),4:('whip','사슬 올가미'),5:('vulcan','면갑 발칸')},mel=1)
def _(): mk('plume','slab','kilt','shell','box','pillar',None,k=1.05); jet((.8,16.4,-2.2,.5,3.4)); shield([(-2.0,4.6),(2.0,4.6),(2.3,2.6),(2.3,-3.4),(1.4,-5.0),(-1.4,-5.0),(-2.3,-3.4),(-2.3,2.6)],(('b',1),('r',.82),('b',.68)),s=1.05); rifle('k',8,'b',c2='r'); melee('sword',8,c='r',b='s')
@unit('kr_minotaur','래비린토스','KR-03 LABYRINTH',22.6,'w=5A3A2A b=C8B08A r=D83A2A k=241A16 f=6A5A4E P=FF6A4A E=FF4A2A G=FF6A4A',{1:'미궁 양날도끼',2:('grenade','돌팔매',{'src':'hand'}),3:('fist','뿔 돌진'),4:('flame','콧김 화염',{'src':'head'}),5:('mg','가슴 기관포',{'src':'chest'})},mel=1)
def _(): mk('bull','shell','drape','spike','shell','hoof','gear',k=1.15); rifle('k',6,'h',c2='b'); melee('axe',c='k',b='b',s=1.25)
@unit('kr_jackal','자칼 세트','KR-04 JACKAL SETT',18.4,'w=26262E b=D8A83A r=2A7AA8 k=141418 f=5A5A62 P=FFD85A E=5ADFFF',{1:'갈고리 곡검',2:('beam','태양 소총'),3:('mega','심판의 저울',{'src':'chest'}),4:('whip','붕대 결박'),5:('vulcan','모래 발칸')},mel=1)
def _():
    mk('slash','glass','drape','roof','wing','bird',None); part('head'); H('w',[(.5,21.8,.2),(1.1,21.4,-.1),(.9,21.6,-.7),(1.2,25.2,-.5),(.5,21.8,-.5)],m=True); H('w',[(-.5,20.8,.8),(.5,20.8,.8),(-.3,20.0,2.6),(.3,20.0,2.6),(-.5,19.8,.9),(.5,19.8,.9)]); B('b',(0,.1),(19.3,19.7),(2.6,2.2)); jet((.7,16.4,-2.2,.5,3.6)); rifle('b',8.6,'b',c2='w'); melee('scythe',c='b',b='P')
@unit('kr_oni','홍련 나찰','KR-05 CRIMSON RAKSHA',20.6,'w=A8222E b=2A2226 r=E8C870 k=1A1416 f=5E5254 P=FF7A5A E=FFE05A',{1:'쇠방망이',2:('flame','도깨비 화염',{'src':'head'}),3:('fist','벼락 주먹'),4:('grenade','북 폭뢰',{'src':'back'}),5:('vulcan','구슬 발칸')},mel=1)
def _():
    mk('bull','slab','kilt','roof','claw','hoof',None,k=1.08); part('torso'); ring('b',(0,20.0,-3.0),4.2,.2,14,'z',-20,200); [C('r',(4.2*cos(t),20+4.2*sin(t),-3.0),1.05,.8,'z',n=12) for t in np.radians((0,45,90,135,180))]; [C('w',(4.2*cos(t),20+4.2*sin(t),-2.56),.6,.1,'z',n=10) for t in np.radians((0,45,90,135,180))]; jet((.8,16.2,-2.4,.5,3.6)); rifle('b',6,'p',c2='r'); melee('mace',c='k',b='r',s=1.1)
@unit('kr_cicada','매미장군','KR-06 CICADA SHOGUN',19.4,'w=3A4A3A b=8A6A3A r=E04A2A k=1A221C f=5E6656 P=FFC86A E=FFB04A',{1:'매미날개 장도',2:('beam','화승 소총'),3:('fist','연속 베기'),4:('fist','발도 돌진'),5:('vulcan','울음 음파',{'src':'head'})},mel=1)
def _(): mk('beetle','shell','plates','roof','box','hoof',None); wg('bug','b','w','r',.7); jet((.8,16.2,-2.4,.5,3.6)); rifle('b',9.6,'l',c2='k'); melee('katana',11.5,c='r',b='s')
@unit('kr_lucha','엘 코메타','KR-07 EL COMETA',18.8,'w=1E4AB8 b=F0D03A r=F0F0F4 k=141E3A f=6470A0 P=FFF06A E=FFF06A G=FFF06A',{1:('fist','유성 박치기'),2:('rapid','꼬리별 탄',{'src':'arm'}),3:('mega','혜성 낙하',{'src':'chest'}),4:('fist','회전 메치기'),5:('vulcan','별똥별')})
def _():
    mk('slash','cross','belt','shell','shell','blade',None,k=1.06); part('waist'); C('b',(0,13.8,1.7),1.1,.7,'z',n=12); C('G',(0,13.8,2.1),.5,.1,'z',n=5); wg('cape','w','b','r',.9); melee('fist'); rifle('b',4.8,'p',c2='w')
@unit('kr_scorpio','스콜피라','KR-08 SCORPIRA',17.4,'w=7A2A5A b=D0B89A r=3AE0A0 k=241420 f=66505E P=7AFFC0 E=5AFFB0 G=5AFFB0',{1:'집게 손톱',2:('beam','꼬리 독침포',{'src':'back'}),3:('flame','독 안개',{'src':'chest'}),4:('whip','꼬리 찌르기'),5:('vulcan','모래 발칸')},mel=1)
def _():
    mk('tri','shell','tail','spike','claw','bird',None); part('torso'); P=[(0,16.6,-2.4),(0,17.6,-4.6),(0,20.2,-5.8),(0,23.4,-5.2),(0,25.4,-3.0),(0,25.6,-.6)]; [C('w' if i%2 else 'b',p,.95-.1*i,1.5,'x',n=10) for i,p in enumerate(P)]; tube('k',P,.4,1,6); cone('G',(0,25.4,-.4),(0,23.6,1.6),.5,6); M_['backb']=(0,23.6,1.8); jet((1.0,16,-2.4,.45,3.4)); rifle('b',6,'p',c2='w'); melee('sword',6,c='b',b='r')
@unit('kr_harlequin','할리퀸 노트','KR-09 HARLEQUIN KNOT',16.6,'w=E83A7A b=2A2A3A r=F4F0E4 k=181822 f=64647A P=FFB0F0 E=5AFFD0',{1:'광대 지팡이',2:('rapid','색종이 소총'),3:('grenade','깜짝 상자',{'src':'hand'}),4:('funnel','저글링 구슬'),5:('vulcan','종이 폭죽')})
def _():
    mk('slash','ribbon','kilt','drum','coil','stilt',None,k=.95); part('head'); [(tube(c,[(q*.5,21.8,-.2),(q*1.8,23.2,-.4),(q*2.8,22.4,-.2)],.32,1,6),C('r',(q*2.9,22.0,-.2),.35,.5,n=8)) for q,c in((1,'w'),(-1,'b'))]; jet((.7,16.4,-2.2,.45,3.4)); rifle('b',7,'t',c2='w'); funnels('cone',5,'r','w',.8); melee('mace',c='b',b='r')
@unit('kr_golem','테라코트','KR-10 TERRACOT',21.8,'w=B8764E b=E0C8A0 r=3A7A6A k=3A2820 f=86705E P=FFD8A0 E=6AFFD8 G=6AFFD8',{1:'돌기둥',2:('grenade','진흙 포탄',{'src':'hand'}),3:('fist','지진 강타'),4:('mega','봉인 해방',{'src':'chest'}),5:('vulcan','파편 발칸')})
def _(): mk('obel','tower','plates','shell','claw','pillar','shell',k=1.12); part('torso'); [B('G',(q*.9,1.48),(16.6+i*1.0,16.75+i*1.0),(.7,.1)) for i in range(3) for q in(-1,1)]; rifle('b',6,'h',c2='k'); melee('mace',c='b',b='r',s=1.1)
@unit('kr_lupine','늑대왕 파르','KR-11 WOLFLORD FARR',19.0,'w=6A7686 b=E8ECF0 r=3A4A9A k=1E242E f=5E6876 P=AEE0FF E=FFD84A',{1:'서리 송곳니',2:('beam','한랭 소총'),3:('fist','무리 사냥'),4:('flame','서리 숨결',{'src':'head'}),5:('vulcan','얼음 발칸')},mel=1)
def _():
    mk('bird','keel','drape','spike','claw','bird',None); part('head'); H('b',[(.5,21.6,.2),(1.1,21.3,0),(.9,21.4,-.6),(1.3,23.4,-.4)],m=True); part('torso'); [cone('b',(1.9*cos(t),19.4+.9*sin(t),-.4),(3.3*cos(t),20.2+1.9*sin(t),-1.6),.55,5) for t in np.radians((20,50,80,100,130,160))]; jet((.8,16.2,-2.2,.5,4.0)); rifle('b',8,'b',c2='r'); melee('katana',8.5,c='r',b='b')
@unit('kr_pharos','파로스 검투기','KR-12 PHAROS',23.4,'w=F0E8D4 b=C89A3A r=2A5A8A k=2E2A2A f=8A8272 P=FFE89A E=FFE05A G=FFE89A',{1:'등대 대검',2:('beam2','쌍등 광선',{'src':'head'}),3:('sat','등대 집광포',{'src':'chest'}),4:('fist','거상의 발구름'),5:('vulcan','갈매기 발칸')},mel=1)
def _(): mk('lamp','tower','drape','cog','box','pillar','ring',k=1.15); rifle('r',8.6,'b',c2='b'); melee('great',12.5,c='b',b='w')
@unit('kr_serpent','나가리스','KR-13 NAGARIS',18.2,'w=2A8A5A b=E8D06A r=7A2A8A k=16281E f=567060 P=C8FF6A E=FFD83A',{1:'쌍사 채찍',2:('beam','독니 광선',{'src':'head'}),3:('flame','맹독 분사',{'src':'head'}),4:('whip','똬리 조이기'),5:('vulcan','비늘 발칸')},mel=1)
def _():
    mk('manta','ribbon','tail','blade','coil','blade',None); part('torso'); H('w',[(0,22.4,-2.0),(3.6,21.4,-1.8),(4.4,18.6,-1.8),(2.0,15.8,-1.8),(0,15.6,-1.8),(2.0,19,-2.8)],m=True); [B('b',(x,-1.6),(19.2,20.6),(.9,.2)) for x in(-2.6,2.6)]; jet((.8,15.8,-2.4,.45,3.4)); rifle('b',7,'b',c2='w'); melee('whip',10,c='b',b='P')
@unit('kr_drum','북극성 타고','KR-14 POLESTAR DRUM',17.0,'w=D86A2A b=F0E0B8 r=2A3A5A k=2A1E1A f=74645A P=FFE08A E=8AF0FF',{1:'북채 곤봉',2:('grenade','울림 포탄',{'src':'chest'}),3:('mega','대고 충격파',{'src':'chest'}),4:('fist','장단 연타'),5:('vulcan','방울 발칸')})
def _():
    mk('plume','boiler','belt','drum','piston','hoof','banner',k=.96); part('torso'); C('b',(0,17.8,2.2),1.8,1.0,'z',n=14); C('w',(0,17.8,2.5),2.0,.4,'z',n=14); C('r',(0,17.8,2.76),.7,.1,'z',n=3); M_['chest']=(0,17.8,3); rifle('r',6,'p',c2='b'); melee('mace',c='b',b='w')
@unit('kr_rhino','라이노그라드','KR-15 RHINOGRAD',21.0,'w=72747C b=B8B4A0 r=E07A2A k=202228 f=5C5E66 P=FFB86A E=FF8A3A',{1:'코뿔 창',2:('mg','중기관포'),3:('fist','돌파 돌진'),4:('grenade','진흙탄',{'src':'arm'}),5:('mg','어깨 기총',{'src':'hood'})})
def _(): mk('beetle','egg','plates','plate','shell','pillar','tanks',k=1.12); part('head'); cone('r',(0,20.8,1.2),(0,22.6,3.8),.6,6); rifle('k',7.6,'m',c2='b'); melee('lance',9.5,c='b',b='r')
@unit('kr_duelist','에스파다 루','KR-16 ESPADA LU',17.6,'w=F4F0F0 b=8A1A3A r=2E2E3A k=1C1C24 f=72707C P=FF9AB8 E=FF4A6A',{1:'결투용 세검',2:('beam','결투 권총'),3:('fist','세 번 찌르기'),4:('whip','망토 흘리기'),5:('vulcan','장미 발칸')},mel=1)
def _():
    mk('bird','glass','fins','fin','wing','blade',None); part('wing',True); H('b',[(.6,20.4,-2.0),(5.4,20.2,-1.8),(6.6,14.2,-2.8),(5.2,7.2,-3.4),(2.6,8.6,-3.4),(.6,12,-2.6),(3.6,15,-3.4)]); part('hoodR'); B('b',(-4.6,0),(17.6,18.2),(2.6,2.8)); jet((.6,16.4,-2.2,.45,4.0)); rifle('r',5.6,'p',c2='w'); melee('spear',8,c='b',b='s')
@unit('kr_idol','삼면 아수','KR-17 THREEFACE ASU',22.0,'w=2E5A7A b=E0B84A r=E8604A k=1A2430 f=607480 P=FFD88A E=FFE86A G=FFD88A',{1:'육도 곡검',2:('beam2','쌍면 광선',{'src':'head'}),3:('mega','삼매 포',{'src':'chest'}),4:('funnel','공양 팔찌'),5:('vulcan','염주 발칸')},mel=1)
def _():
    mk('fan','cage','kilt','roof','piston','pillar',None,k=1.1); part('wing',True); [(tube('w',[(1.8,19.6-i*2.2,-2.0),(5.6,21.6-i*2.6,-2.4),(8.4,25.4-i*4.8,-1.4)],.5,1,6),C('b',(5.6,21.6-i*2.6,-2.4),.7,.8,n=8),C('b',(8.5,25.7-i*4.8,-1.3),.75,.7,n=8)) for i in range(2)]; H('r',[(8.2,25.6,-1.6),(8.9,25.6,-1.0),(8.2,25.6,-.9),(9.8,31.0,-.6),(8.0,28.2,-1.3)]); ring('G',(8.8,20.6,0),1.2,.14,10); jet((.8,15.8,-2.4,.5,3.6)); rifle('r',6,'p',c2='b'); funnels('cone',6,'b','r',.8); melee('katana',10,c='b',b='r')
@unit('kr_gecko','벽호 사냥꾼','KR-18 GECKO HUNTER',15.2,'w=5AB89A b=F0E0A0 r=E0503A k=1E302A f=5E7C72 P=D0FF8A E=FFE85A',{1:'송곳 단검',2:('rapid','독침 대롱'),3:('fist','벽 차기'),4:('whip','혀 낚아채기',{'src':'head'}),5:('vulcan','비늘 발칸')})
def _(): mk('owl','ribbon','tail','blade','claw','bird',None,k=.9); jet((.6,16.2,-2.2,.45,3.4)); rifle('r',7.6,'b',c2='b'); melee('katana',6,c='r',b='b')
@unit('kr_gravedigger','묘지기 모른','KR-19 GRAVEKEEPER MORN',20.0,'w=4A4A52 b=8AA08A r=C8C4B4 k=1C1C20 f=5E6260 P=AAFFC8 E=8AFFB8 G=8AFFB8',{1:'묘비 대검',2:('beam','혼불 소총'),3:('flame','혼불 방사',{'src':'arm'}),4:('funnel','떠도는 혼불'),5:('vulcan','뼈 발칸')},mel=1)
def _(): mk('obel','cage','drape','plate','claw','flare','anchor',k=1.04); rifle('b',8.4,'b',c2='k'); funnels('cone',6,'G','b',.75); shield([(-1.8,-4.6),(1.8,-4.6),(1.8,2.8),(1.1,4.4),(-1.1,4.4),(-1.8,2.8)],(('r',1),('b',.8)),s=1.05,em=('bar','k')); melee('great',12,c='r',b='b')
@unit('kr_champion','카르나크 대왕','KR-20 KARNAK REX',26.8,'w=D8A42A b=3A1E4A r=F0ECE0 k=1E1426 f=7A6A52 P=FFD0FF E=FF6AE0 G=FF8AF0',{1:'패자의 대검',2:('mega','왕관 광선',{'src':'head'}),3:('sat','개선 포',{'src':'chest'}),4:('fist','사자 발톱'),5:('gat','환호 발칸',{'src':'hood'})},mel=1)
def _():
    mk('plume','cage','drape','spike','claw','hoof','gear',k=1.2); part('torso'); [cone('w',(2.6*cos(t),19.2+1.4*sin(t),-1.2),(5.0*cos(t),20.6+3.6*sin(t),-2.6),.7,5) for t in np.radians((5,30,55,80,100,125,150,175))]; wg('cape','b','w','r',1.1); rifle('b',9,'h',c2='w'); melee('great',13.5,c='w',b='r')
