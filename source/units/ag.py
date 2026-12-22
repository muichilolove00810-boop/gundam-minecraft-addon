# 어드밴스드 제너레이션(AGE) 20기
from frame import *
AP='w=E9ECEF b=2A50B4 r=C62A34 y=EBB92E k=22262E f=5E6672 s=CDD2D8 P=FF8AC4 E=FFE04A G=5AF0C8'
def amark(z=2.35,y=17.7,c='y'):      # 가슴의 A 문양
    part('torso'); S('k',[(1.0,y+.75,z-.55),(.5,y-1.0,z-.1),(.95,y-.6,z-.35),(.5,y+.8,z-.25)]); [kit.bar(c,(0,y+.7),(.62,y-.75),.24,(z,.3),m=True)]; kit.bar(c,(-.4,y-.32),(.4,y-.32),.18,(z,.3)); C('G',(0,y+.15,z-.1),.2,.5,'z',n=8)
def ahead(fins=((1.9,1.7,21.45,.34),),**k): head_g(fins=fins,**{**dict(crest='r',chin='r',eye='E',cam='G'),**k})
def age1(chest='b',sh=1,lg=1,arms=1):
    ahead(); chest_v(chest,vent='y',cock=None,belly='w',col='w'); amark(); skirt('w',cod='r',style='g',ln=.92)
    if sh: shoulder('b','w',w=1.02,h=1.0,trim='b')
    if arms: arm('w','w','b',cuff='b',guard='w')
    if lg: leg('w','w','g',knee='w',kc='b',foot='r',ankle='w',fin_='b')
def age2(c='w',b='b',fins=((2.1,1.2,21.45,.34),(1.3,.5))):
    ahead(fins=fins); chest_v(b,vent='y',cock=None,belly=c,col=c); amark(); skirt(c,cod='r',style='v',sq=None); shoulder('l',c,c2=b,trim=b); arm(c,c,'v',guard=b,cuff=b); leg(c,c,'v',knee=c,kc=b,foot='r',ft='v',fin_=b,ankle=c,fw=1.25)
def awing(c='w',b='b',l=7.5):      # AGE-2 의 네 장 날개
    wing((c,[(.6,1.2),(2.4,2.6),(l,5.2),(l+.4,4.0),(2.8,.2)],-.5,.45),(b,[(l-2.2,4.4),(l,5.2),(l+.4,4.0),(l-2.0,2.9)],-.5,.6),(c,[(.6,-.6),(2.4,-.4),(l-1,-5.2),(l-1.8,-6.2),(1.2,-2.4)],-.7,.45),(b,[(l-2.8,-3.4),(l-1,-5.2),(l-1.8,-6.2),(l-3.6,-4.4)],-.7,.6),rake=.06)
def age3():
    ahead(fins=((2.0,1.9,21.45,.38),(1.5,.7)),ridge=.55); chest_v('b',vent='y',cock=None,belly='w',col='r',w=1.08,d=1.1); amark(2.55); skirt('w',cod='r',style='g',w=1.05)
def vagan(eye='P',c='w',b='b',horn=1.5,w=1.):      # 베이간: 용 머리와 여러 개의 눈
    part('head'); neck(); L(c,[(21.9,0,-.6,.8*w,1.6),(21.4,0,-.2,1.7*w,2.4),(20.7,0,.2,1.8*w,2.7),(20.1,0,.2,1.2*w,2.0)]); S(b,[(.5*w,20.9,1.2),(.4*w,20.3,1.2),(.16,20.75,2.5),(.14,20.4,2.4),(.5,21.2,.6)]); S('d',[(.82*w,21.25,.75),(.7*w,20.85,.95),(.2,21.15,1.6),(.2,20.9,1.75)])
    H(eye,[(.2,21.14,1.7),(.8*w,21.24,.95),(.74*w,20.98,1.02),(.2,20.94,1.8)],m=True); [H(b,[(x,21.2,-.2),(x+.3,21.0,-.4),(x+.1,21.5,-.7),(x+.25+horn*.3,21.4+horn,-1.9)],m=True) for x in(.5,)]; M_['vul']=(.3,20.6,2.4)
def vbody(c='w',b='b',w=1.,d=1.):
    chest_r(c,belly=b,plate=b,w=w,d=d); part('torso'); H('P',[(.25,17.9,2.05*d),(1.5,18.5,1.85*d),(1.4,18.2,1.95*d),(.25,17.5,2.15*d),(.8,18,1.4)],m=True); C('P',(0,16.9,2.05*d),.42,.3,'z',n=10)
def vtail(c='w',b='b',n=6,s=1.):      # 꼬리
    part('waist')
    for i in range(n): r=(.75-.09*i)*s; a=(0,13.4-.95*i,-1.7-1.15*i); e=(0,12.5-.95*i,-2.9-1.15*i); cone(c if i%2==0 else b,a,e,r,6,r2=r*.8)
@unit('age1_normal','건담 AGE-1 노멀','AGE-1 GUNDAM AGE-1 NORMAL',18.0,AP,{1:'빔 사벨',2:('beam','도즈 라이플'),3:('fist','빔 대거 돌진'),5:('vulcan','빔 발칸')})
def _(): age1(); back('b','r',noz=((.9,16.8),),sab=2); shield('kite',(('b',1),('w',.78),('r',.42)),s=1.0,em=('v','y')); rifle('w',9.2,'l',c2='b',mag='b'); melee()
@unit('age1_titus','건담 AGE-1 타이터스','AGE-1T GUNDAM AGE-1 TITUS',18.2,AP+' b=C62A34 r=C62A34',{1:('fist','빔 래리어트'),2:('flame','빔 숄더 태클',{'src':'arm'}),3:('fist','빔 니 킥'),5:('vulcan','빔 발칸')},mel=1)
def _():
    age1('k',0,0,0); shoulder('r','r',w=1.5,h=1.25,d=1.4,trim='k'); part('hood',True); [cone('P',(5.9,19.2,z),(7.0,19.7,z*1.3),.26,6) for z in(-.7,0,.7)]
    arm('k','r','w',lw=1.5,w=1.25,cuff='k'); part('farm',True); [B('P',(4.2,z),(12.7,13.0),(2.95,.22)) for z in(-1.85,1.85)]; leg('w','r','h',knee='k',kc='y',foot='k',tw=1.25,w=1.02,fw=1.4); part('shin',True); cone('P',(2.0,8.2,1.4),(2.0,8.6,2.8),.4,6)
    back('k','b',noz=((1.0,16.8),)); part('torso'); L('r',[(19.7,0,-.3,4.2,2.0),(18.9,0,-.2,5.2,3.0)]); melee('fist',c='k')
@unit('age1_spallow','건담 AGE-1 스패로','AGE-1S GUNDAM AGE-1 SPALLOW',18.0,AP+' b=2FA3C8',{1:('melee','시구르 블레이드'),2:('fist','고속 베기'),3:('grenade','니들 건',{'src':'leg'}),5:('vulcan','빔 발칸')},mel=1)
def _():
    age1('b',0,0,0); shoulder('p','b',w=.95,h=.95,trim='w'); arm('w','b','v',w=.9,lw=.92,guard='w'); leg('w','b','v',knee='b',kc='y',foot='b',ft='v',w=.95,tw=.9,ankle='w'); part('shin',True); H('w',[(2.9,8.6,-.4),(3.2,7.2,.3),(3.5,4.6,-1.4),(3.0,3.2,-1.0),(3.3,7.4,-2.4)])
    back('b','s',noz=((.7,16.9),(1.1,18.0))); wing(('b',[(.2,1.2),(1.4,1.8),(5.4,3.6),(3.4,.6),(.8,-.6)],-.5,.3),('w',[(1.4,1.2),(4.4,2.9),(2.8,.9)],-.5,.45),rake=.15); melee('sword',8.5,c='b',b='s')
@unit('age1_glansa','건담 AGE-1 그란사','AGE-1G GUNDAM AGE-1 GLANSA',18.4,AP,{1:'빔 사벨',2:('beam','도즈 라이플'),3:('sat','실드 라이플 최대 출력',{'src':'arm'}),4:('missile','그라스트로 런처',{'src':'back'}),5:('vulcan','빔 발칸')})
def _():
    age1(); part('hood',True); H('b',[(3.2,20.3,1.5),(5.7,20.0,1.6),(5.9,18.2,1.9),(3.3,18.4,1.9),(3.2,20.3,-1.3),(5.7,20.0,-1.3),(5.9,18.2,-1.5)]); H('w',[(4.0,19.7,1.8),(5.3,19.5,1.85),(5.4,18.6,2.0),(4.0,18.7,2.0),(4.6,19.2,1.2)])
    part('torso'); H('b',[(.7,19.1,1.7),(2.7,19.0,1.3),(2.8,17.4,2.0),(.9,17.0,2.5),(1.6,18,.9)],m=True); part('shin',True); H('b',[(1.0,7.6,1.6),(3.2,7.6,1.5),(3.7,3.2,1.9),(.9,3.2,2.0),(2.1,5.5,.6),(3.7,3.2,-1.2)])
    back('b','b',c2='w',noz=((1.2,17.2),(1.2,16.0)),nr=.5); part('torso'); [B('w',(2.2,-3.4),(18.6,21.2),(1.3,1.6),m=True)]; [C('k',(2.2+a,21.3,-3.4+b),.22,.2,n=8,m=True) for a in(-.32,.32) for b in(-.4,.4)]
    shield('long',(('b',1),('w',.8)),s=1.0,em=('v','y')); rifle('w',9.4,'l',c2='b',mag='b'); melee()
@unit('age2_normal','건담 AGE-2 노멀','AGE-2 GUNDAM AGE-2 NORMAL',18.3,AP,{1:'빔 사벨',2:('beam','하이퍼 도즈 라이플'),3:('fist','스트라이더 돌진'),5:('vulcan','빔 발칸')})
def _(): age2(); back('w','b',c2='b',noz=((.9,16.8),)); awing(); shield('slim',(('b',1),('w',.75)),s=.85); rifle('w',11.5,'l',c2='b',s=1.05); melee()
@unit('age2_double_bullet','건담 AGE-2 더블 불릿','AGE-2DB GUNDAM AGE-2 DOUBLE BULLET',18.3,AP,{1:('melee','대형 빔 사벨'),2:('beam2','트윈 도즈 캐논',{'src':'hood'}),3:('missile','카프 미사일',{'src':'leg'}),4:('mega','도즈 캐논 최대 출력',{'src':'hood'}),5:('vulcan','빔 발칸')})
def _():
    age2(); part('hood',True); B('b',(6.0,-.2),(17.4,20.4),(1.2,2.2),(.85,.8)); C('w',(6.0,18.9,2.4),.62,4.0,'z',n=8); C('k',(6.0,18.9,4.5),.46,.3,'z',n=8); C('P',(6.0,18.9,4.6),.3,.2,'z',n=8); C('b',(6.0,18.9,1.0),.8,.8,'z',n=8)
    part('shin',True); B('b',(3.6,-.2),(3.4,6.6),(.8,2.0),(.8,.8)); back('w','b',c2='b',noz=((.9,16.8),)); awing(l=6.2); shield('slim',(('b',1),('w',.75)),s=.8); melee(ln=10.5,r=.3)
@unit('age2_dark_hound','건담 AGE-2 다크 하운드','AGE-2DH GUNDAM AGE-2 DARK HOUND',18.3,AP+' w=E4E6EC b=23263A r=C62A34 k=171A24 E=FF5A4A',{1:('melee','도즈 랜서'),2:('mg','랜서 발칸',{'src':'hand'}),3:('whip','앵커 샷'),4:('mega','플래시 아이',{'src':'head'}),5:('vulcan','빔 발칸')},mel=1)
def _():
    age2('b','k',((2.2,1.5,21.45,.36),)); part('head'); H('k',[(-.1,21.4,1.0),(-.85,21.35,.8),(-.8,20.9,.95),(-.1,20.85,1.3)]); part('torso'); C('w',(0,17.9,2.5),.55,.3,'z',n=8); B('w',(0,2.5),(17.1,17.5),(.6,.3)); kit.bar('w',(-1.0,18.7),(1.0,16.9),.22,(2.35,.2)); kit.bar('w',(1.0,18.7),(-1.0,16.9),.22,(2.35,.2)); [B('k',(x,2.68),(17.85,18.05),(.17,.1)) for x in(-.2,.2)]
    part('hood',True); H('k',[(4.8,20.2,.9),(6.8,21.0,.4),(6.6,18.4,.6),(5.4,17.6,1.2),(5.0,18.6,-1.3),(6.8,20.4,-1.0)]); back('k','b',c2='r',noz=((.9,16.8),)); awing('b','r'); melee('lance',9.5,c='r',b='s')
@unit('age3_normal','건담 AGE-3 노멀','AGE-3 GUNDAM AGE-3 NORMAL',18.7,AP,{1:'빔 사벨',2:('mega','시그마시스 라이플'),3:('fist','중장갑 돌진'),5:('vulcan','빔 발칸')})
def _(): age3(); shoulder('b','w',w=1.25,h=1.15,d=1.2,trim='r'); arm('w','w','w',guard='b',lw=1.2,cuff='r'); leg('w','w','f',knee='b',kc='y',foot='r',w=1.1,tw=1.1,fw=1.3,cuff='b'); back('b','b',c2='w',noz=((1.3,17.2),(1.3,16.0)),nr=.5); wing(('w',[(.4,.8),(2.6,1.6),(4.6,-1.4),(4.2,-5.4),(2.4,-3.4)],-.8,.8),('r',[(2.8,.6),(4.2,-1.4),(3.9,-4.2)],-.8,1.0)); rifle('w',11,'h',c2='b',s=1.1); melee()
@unit('age3_fortress','건담 AGE-3 포트리스','AGE-3F GUNDAM AGE-3 FORTRESS',18.7,AP+' b=34566E',{1:('fist','중장갑 강타'),2:('sat','시그마시스 캐논 일제 사격',{'src':'hood'}),3:('beam3','시그마시스 캐논',{'src':'arm'}),4:('mega','어깨 시그마시스 캐논',{'src':'hood'}),5:('vulcan','빔 발칸')})
def _():
    age3(); shoulder('b','b',w=1.5,h=1.35,d=1.4,trim='w'); part('hood',True); [(C('w',(5.0,20.95,1.4),.72,5.6,'z',n=8),C('k',(5.0,20.95,4.3),.55,.3,'z',n=8),C('P',(5.0,20.95,4.4),.36,.2,'z',n=8),B('b',(5.0,-.9),(20.0,21.8),(1.7,2.2)))]
    arm('w','b','w',lw=1.4,hc='k'); part('farm',True); C('w',(4.6,12.2,2.0),.62,3.4,'z',n=8); C('P',(4.6,12.2,3.75),.34,.16,'z',n=8); leg('b','b','h',knee='w',kc='y',foot='b',ft='g',tw=1.25,w=1.08,fw=1.5); back('b','b',c2='w',w=1.2,noz=((1.4,17.2),(1.4,16.0)),nr=.6); melee('fist',c='b')
@unit('age3_orbital','건담 AGE-3 오비탈','AGE-3O GUNDAM AGE-3 ORBITAL',18.7,AP+' b=6A4AA0',{1:'빔 사벨',2:('beam2','시그마시스 롱 라이플'),3:('fist','궤도 돌진'),4:('grenade','확산 빔탄',{'src':'arm'}),5:('vulcan','빔 발칸')})
def _(): age3(); shoulder('l','b',w=1.1,trim='w'); arm('w','b','v',guard='w'); leg('w','b','v',knee='w',kc='y',foot='b',ft='v',w=1.05,fin_='w'); back('b','b',c2='w',noz=((1.2,17.0),),nr=.55); [booster(1.9,18.6-.2*i,-3.0-.9*i,.6,4.4,c='w',nc='b',tilt=.12) for i in range(1)]; wing(('b',[(.6,1.6),(2.2,3.0),(6.4,7.4),(6.8,5.8),(2.8,.4)],-.8,.5),('w',[(3.2,3.2),(5.8,6.2),(6.0,5.2),(3.6,2.2)],-.8,.7),('b',[(.6,-.8),(2.6,-1.0),(5.4,-6.8),(4.4,-7.2)],-.8,.5),rake=.08); rifle('w',13,'l',c2='b',s=1.1); melee()
@unit('age_fx','건담 AGE-FX','AGE-FX GUNDAM AGE-FX',18.5,AP+' b=2A5AC8 G=6AF0FF',{1:('melee','빔 사벨'),2:('beam2','스턴글 라이플'),3:('sat','스턴글 라이플 차지 모드',{'src':'rifle'}),4:('funnel','C 판넬'),5:('fist','FX 버스트')})
def _():
    ahead(fins=((2.0,2.2,21.45,.36),(1.7,.9)),top='b'); chest_v('b',vent='y',cock=None,belly='w',col='w',c2='w'); amark(2.4,c='G'); skirt('w',cod='b',style='v',sq=None); shoulder('p','w',c2='b',w=1.05); arm('w','w','v',guard='b'); leg('w','w','v',knee='w',kc='b',foot='b',ft='v',fin_='b',ankle='w')
    fb=lambda x,y,z,l:H('G',[(x,y,z),(x+.25,y-.4,z),(x+.25,y+.5,z-l),(x+.1,y+.9,z-l*.9)]); part('hood',True); fb(5.6,19.8,0,2.6); H('b',[(5.2,20.4,1.0),(5.8,20.2,.8),(6.2,18.0,.8),(5.5,17.4,1.0),(5.5,20.2,-1.4),(6.1,18.0,-1.6)]); part('shin',True); fb(3.0,6.8,-.6,2.6); H('G',[(3.05,7.0,1.0),(3.2,4.0,1.2),(3.05,3.4,.9),(3.1,5,.6)]); part('farm',True); fb(5.1,14.4,-.3,2.2)
    back('b','b',c2='w',noz=((.9,16.8),)); wing(('w',[(.5,1.0),(1.8,1.8),(6.6,6.2),(6.2,4.4),(1.8,-.2)],-.6,.35),('G',[(2.0,1.4),(6.2,5.6),(6.0,4.8),(2.2,.8)],-.6,.5),('w',[(.5,-.8),(1.8,-.6),(4.4,-6.6),(3.4,-6.4)],-.7,.35),('G',[(1.6,-1.4),(4.0,-6.0),(3.5,-5.6)],-.7,.5),rake=.08); rifle('w',10.5,'t',c2='b',s=1.05); funnels('sword',6,'w','G',.9); melee()
VP='k=1C1E26 f=4C5060 P=FF4A8A E=FF4A8A d=20222A'
@unit('gafran','가프란','OVV-F GAFRAN',19.0,VP+' w=8E9AA0 b=4E5A66',{1:('melee','빔 사벨'),2:('beam','꼬리 빔 라이플',{'src':'hand'}),3:('mega','확산 빔포',{'src':'chest'}),4:('fist','드래곤 활강'),5:('vulcan','손바닥 빔 발칸',{'src':'arm'})})
def _(): vagan(); vbody(); skirt('w',cod='b',sq=None,style='r'); shoulder('p','w',c2='b',w=1.05); arm('w','w','r',claw=1); leg('w','w','r',knee='b',foot='b',ft='c',ankle='b'); vtail(n=7); wing(('w',[(.2,1.0),(1.6,2.8),(7.6,6.2),(5.4,2.4)],-.5,.3),('b',[(1.0,1.0),(5.4,2.4),(7.8,.2),(3.0,-1.4)],-.6,.2),('w',[(.4,.2),(3.0,-1.4),(4.4,-5.0),(1.6,-2.8)],-.7,.3),rake=.1); melee()
@unit('baqto','바크토','OVM-E BAQTO',18.6,VP+' w=6A7A4A b=3A4230',{1:('melee','빔 사벨'),2:('beam2','손바닥 빔 버스터',{'src':'hand'}),3:('mega','확산 빔포',{'src':'chest'}),4:('fist','전자 장갑 돌진'),5:('vulcan','빔 발칸',{'src':'arm'})})
def _(): vagan(horn=.6,w=1.1); vbody(w=1.12,d=1.1); skirt('w',cod='b',sq=None,style='r',w=1.1); shoulder('r','w',w=1.35,h=1.2,d=1.3,trim='b'); arm('b','w','w',lw=1.35,claw=1); leg('b','w','h',knee='b',foot='b',ft='c',tw=1.15,w=.95); vtail(n=5,s=1.1); back('b','b',c2='w',noz=((1.1,17.0),),nr=.5); melee()
@unit('zedas','제다스','XVV-XC ZEDAS',18.8,VP+' w=2E3442 b=8A2A3A r=C8A84A',{1:('melee','제다스 소드'),2:('rapid','빔 발칸',{'src':'hand'}),3:('mega','확산 빔포',{'src':'chest'}),4:('fist','고속 급습'),5:('vulcan','손목 빔 발칸',{'src':'arm'})},mel=1)
def _(): vagan(horn=2.2,b='b'); vbody(w=.95); skirt('w',cod='b',sq=None,style='v',ln=1.05); shoulder('p','w',c2='b',w=1.15,h=1.1); arm('w','w','v',guard='b',claw=1); leg('w','w','v',knee='b',foot='b',ft='c',fin_='b'); vtail('w','b',6,.85); wing(('w',[(.2,1.0),(1.4,3.0),(8.8,8.2),(6.6,3.4)],-.5,.28),('b',[(1.0,1.0),(6.6,3.4),(9.6,1.0),(3.2,-1.4)],-.6,.18),('w',[(.4,.2),(3.2,-1.4),(6.0,-6.6),(1.6,-3.0)],-.7,.28),rake=.08); melee('sword',9.2,c='b',b='s')
@unit('zeydra','제이드라','XVM-ZGC ZEYDRA',19.2,VP+' w=B4202C b=2A2630 r=E0B84A',{1:('melee','제이드라 소드'),2:('beam','제이드라 건'),3:('mega','확산 빔포',{'src':'chest'}),4:('fist','X 라운더 돌격'),5:('vulcan','빔 발칸',{'src':'arm'})})
def _(): vagan(horn=2.4); vbody(); skirt('w',cod='r',sq=None,style='v',ln=1.1); shoulder('l','w',c2='b',trim='r',w=1.15); arm('b','w','v',guard='r'); leg('b','w','v',knee='w',kc='r',foot='w',ft='v',fin_='b'); vtail('w','b',5,.8); back('b','r',noz=((.9,16.8),)); wing(('w',[(.3,1.4),(1.6,3.4),(7.2,9.8),(6.4,6.2),(2.2,.6)],-.6,.35),('r',[(2.4,3.0),(6.4,8.0),(6.0,6.4)],-.6,.5),('w',[(.4,-.4),(2.4,-.2),(6.6,-5.8),(5.6,-7.8),(1.4,-3.0)],-.7,.35),('b',[(2.4,-1.6),(5.8,-5.8),(5.2,-6.8)],-.7,.5),rake=.08); rifle('b',7.6,'b',c2='r'); melee('sword',10,c='r',b='P')
@unit('farsia','파르시아','XVB-FNC FARSIA',17.8,VP+' w=E6E2EA b=D05A8A r=8A4AA8 P=FF8AE0 E=8AF0FF',{1:('melee','빔 사벨'),2:('beam','손바닥 빔포',{'src':'hand'}),3:('mega','꽃잎 확산포',{'src':'chest'}),4:('funnel','파르시아 비트'),5:('vulcan','빔 발칸',{'src':'arm'})})
def _():
    vagan(eye='E',horn=1.8,w=.9); vbody('w','b',.88,.9); skirt('w',cod='b',sq=None,style='v',ln=1.25,w=1.05); shoulder('r','b',w=.95,trim='w'); arm('w','w','v',w=.88,lw=.95,cuff='b'); leg('w','w','v',knee='b',foot='b',ft='h',w=.92,tw=.9)
    part('wing',True); [H('b' if i%2 else 'w',[(1.4,18,-2.8),(1.4+3.6*cos(t)-1.2*sin(t),18+3.6*sin(t)+1.2*cos(t),-3.3),(1.4+3.6*cos(t)+1.2*sin(t),18+3.6*sin(t)-1.2*cos(t),-3.3),(1.4+6.8*cos(t),18+6.8*sin(t),-2.6),(1.4+3.4*cos(t),18+3.4*sin(t),-3.8)]) for i,t in enumerate(np.radians((70,30,-12,-54)))]; M_['jet']=[(.8,16.4,-2.6,.4,3.4)]; funnels('cone',6,'b','r',.85); melee()
@unit('vagan_gear','베이간기어','VAGAN GEAR',26.0,VP+' w=5A3A78 b=1E1C2C r=D8B04A P=FF5AD0 E=FF5AD0',{1:('fist','대형 빔 클로'),2:('mega','손가락 빔포',{'src':'hand'}),3:('sat','디그머스 캐논',{'src':'chest'}),4:('funnel','시드 비트'),5:('gat','빔 발칸',{'src':'arm'})},mel=1)
def _():
    vagan(horn=3.2,w=1.2); vbody(w=1.3,d=1.25); skirt('w',cod='r',sq=None,style='r',w=1.3,ln=1.2); shoulder('l','w',w=1.7,h=1.45,d=1.6,c2='b',trim='r'); part('hood',True); [cone('r',(6.2,19.8,z),(8.4,21.6,z*1.6),.4,6) for z in(-.8,.8)]
    arm('b','w','w',lw=1.7,w=1.35,claw=1); leg('b','w','h',knee='r',foot='w',ft='c',tw=1.4,w=1.15,fw=1.5); vtail('w','b',8,1.2); back('b','b',c2='r',w=1.3,noz=((1.4,17.2),(1.4,16.0)),nr=.6); wing(('w',[(.4,2.0),(2.4,4.4),(9.6,8.6),(8.4,4.8),(3.0,.6)],-.8,.8),('b',[(1.0,0),(5.8,1.6),(10.4,-.6),(8.4,-4.8),(2.6,-3.4)],-1.0,.6),('r',[(2.8,4.0),(8.8,7.8),(8.2,6.2)],-.8,1.0),rake=.08); funnels('cone',6,'w','r',1.0); melee('fist',c='r')
@unit('legilis','건담 레기르스','XVM-FZC GUNDAM LEGILIS',19.0,VP+' w=E8E4EC b=A81E36 r=2A2632 y=E0B84A P=FF4A6A E=FF4A6A',{1:('melee','빔 사벨'),2:('beam2','레기르스 라이플'),3:('mega','빔 버스터',{'src':'chest'}),4:('funnel','레기르스 비트'),5:('vulcan','빔 발칸',{'src':'arm'})})
def _():
    head_g(fins=((2.2,2.6,21.4,.4),(1.6,.9)),fc='b',crest='b',chin='b',eye='E',cam='P',top='r'); chest_v('w',vent='b',cock='r',belly='r',col='b',c2='r',orb='P',ob='y'); skirt('w',cod='b',sq=None,style='v',ln=1.1); shoulder('p','w',c2='b',w=1.15,h=1.1,trim='b'); arm('r','w','v',guard='b'); leg('r','w','v',knee='w',kc='b',foot='b',ft='v',fin_='b'); vtail('w','b',6,.75)
    back('r','b',c2='b',noz=((1.0,16.8),)); wing(('w',[(.3,1.4),(1.6,3.2),(8.6,8.8),(7.4,5.2),(2.2,.4)],-.6,.35),('b',[(2.4,2.6),(8.0,8.0),(7.2,6.0)],-.6,.5),('w',[(.4,-.4),(2.6,-.4),(7.4,-5.4),(5.4,-7.6),(1.4,-3.0)],-.7,.35),('b',[(2.4,-1.6),(6.6,-5.4),(5.2,-6.8)],-.7,.5),rake=.08); shield('slim',(('w',1),('b',.7)),s=.9); rifle('r',8.6,'b',c2='b'); funnels('cone',6,'P','w',.7); melee()
@unit('genoace','제노아스','RGE-B790 GENOACE',18.0,AP+' w=8A9468 b=5A6448 r=C8A040 G=FFE05A E=FFD04A',{1:('melee','히트 스틱'),2:('rapid','빔 스프레이 건'),5:('vulcan','발칸')})
def _(): head_m('w',vis='E',ear='b',crest='b',sq=1); chest_g('w',vent='b',cock='b',belly='b',col='b'); skirt('w',cod='b',style='g',sq=None); shoulder('b','w',trim='b'); arm('b','w','b'); leg('b','w','g',knee='b',foot='b'); back('b','r',noz=((.8,16.8),)); shield('box',(('w',1),('b',.7)),s=.75); rifle('k',6.2,'p',c2='f'); melee('mace',c='f',b='s')
@unit('adele','아델','RGE-G1100 ADELE',18.0,AP+' w=C6CCD2 b=3A6A7A r=D8A038 E=5AF0C8',{1:('melee','빔 사벨'),2:('beam','도즈 라이플'),3:('fist','돌격'),5:('vulcan','발칸')})
def _(): head_m('w',vis='E',ear='w',crest='b',vh=.42); part('head'); fin('r',1.3,1.0,21.6,.26,1.1); chest_v('b',vent='r',cock=None,belly='w',col='w'); part('torso'); C('G',(0,17.7,2.2),.42,.3,'z',n=10); skirt('w',cod='b',style='g',sq=None); shoulder('b','w',trim='b'); arm('w','w','b',cuff='b'); leg('w','w','g',knee='b',foot='b',ankle='w'); back('b','r',noz=((.9,16.8),),sab=1); shield('kite',(('b',1),('w',.72)),s=.9); rifle('b',8.8,'l',c2='w'); melee()
