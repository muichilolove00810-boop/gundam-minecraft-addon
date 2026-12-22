# 선택한 기체(MECH 환경 변수) + 공용 자세/골격 계산/조종석
import os, importlib, kit
from kit import *
MECH=os.environ.get('MECH','nu'); _m=importlib.import_module('mech_'+MECH)
globals().update({k:v for k,v in vars(_m).items() if not k.startswith('_')})
SHOTS=['shot_beam','shot_rocket','shot_bullet','fx_flash','fx_fire']
# ---------------- 포즈: part -> dict(r=회전, at=부착점 교체, p=부모 교체, hide) ----------------
def legs(L,Rr):
    o={}
    for k,s,(t,sh,f) in(('L',1,L),('R',-1,Rr)):
        o['thigh'+k]=dict(r=(t,0,5*s)); o['shin'+k]=dict(r=(sh,0,0)); o['foot'+k]=dict(r=(f,0,-5*s))
    return o
LEGS={'stand':legs((-4,6,-2),(-4,6,-2)),
 'walk_a':legs((-27,8,14),(17,16,-12)),'walk_b':legs((-6,5,1),(-14,48,-12)),
 'walk_c':legs((17,16,-12),(-27,8,14)),'walk_d':legs((-14,48,-12),(-6,5,1)),
 'climb_a':legs((-82,88,-4),(8,10,-14)),'climb_b':legs((8,10,-14),(-82,88,-4)),
 'fly':legs((-16,38,30),(8,24,30)),'fly_b':legs((-10,30,34),(2,30,26)),'crouch':legs((-52,88,-36),(-40,78,-38))}
NOSABER={'saber':dict(hide=True),'blade':dict(hide=True)}
def right(u,f,hold,w=None,blade=True):
    o=dict(uarmR=dict(r=u),farmR=dict(r=f),rifle=dict(RACK_R),bazooka=dict(RACK_B),**NOSABER)
    if hold=='rifle': o['rifle']=dict(r=w)
    if hold=='bazooka': o['bazooka']=w
    if hold=='saber': o['saber']=dict(r=w); o['blade']=dict(hide=not blade)
    return o
LOW=((38,0,-16),(-28,0,0)); OVER=((-158,0,14),(-70,0,0))
BHAND=dict(p='farmR',at=HAND,r=(80,0,0))
RIGHT={
 'stand':right((2,0,-9),(-24,0,0),'rifle',(62,0,0)),'idle':right((4,0,-10.5),(-27,0,0),'rifle',(62,0,0)),
 'arm_a':right((24,0,-9),(-20,0,0),'rifle',(50,0,0)),'arm_b':right((-22,0,-9),(-34,0,0),'rifle',(70,0,0)),
 'rifle':right((-78,0,-4),(-12,0,0),'rifle',(90,0,0)),'rifle_k':right((-84,0,-6),(-26,0,0),'rifle',(96,0,0)),
 'bazooka':right((-38,0,-4),(-112,0,0),'bazooka',SHOULDER),'bazooka_k':right((-28,0,-6),(-118,0,0),'bazooka',SHOULDER_K),
 'saber':right((-48,0,-14),(-45,0,0),'saber',(125,0,0)),
 'swing_a':right((-160,0,-20),(-25,0,0),'saber',(160,0,0)),'swing_b':right((-38,0,22),(-8,0,0),'saber',(150,0,0)),
 'swing_c':right((-80,-35,-70),(-20,0,0),'saber',(100,0,0)),'swing_d':right((-78,30,30),(-12,0,0),'saber',(110,0,0)),
 'rch_rifle':right(*LOW,'rifle',(78,0,0)),'rce_rifle':right(*LOW,None),
 'rch_bazooka':right(*LOW,'bazooka',BHAND),'rce_bazooka':right(*LOW,None),
 'rch_saber':right(*OVER,'saber',(-40,0,0),False),'rce_saber':right(*OVER,None)}
def left(u,f,sr=(0,0,0)): return dict(uarmL=dict(r=u),farmL=dict(r=f),shield=dict(r=sr))
LEFT={'stand':left((4,0,9),(-22,0,0)),'idle':left((6,0,10.5),(-25,0,0)),'arm_a':left((-22,0,9),(-34,0,0)),'arm_b':left((24,0,9),(-18,0,0)),
 'aim':left((-78,0,4),(-12,0,0)),'raise':left((-30,0,48),(-25,0,0)),'guard':left((-62,-58,10),(-38,0,0)),'guard_k':left((-54,-58,10),(-48,0,0))}
HEAD={'mid':dict(head=dict(r=(0,0,0))),'up':dict(head=dict(r=(-22,0,0))),'down':dict(head=dict(r=(20,0,0))),'shake':dict(head=dict(r=(-5,3,0)))}
FUN={'stow':{'funnel%d'%i:dict(r=(0,0,-(3+3.6*i))) for i in range(6)},
 'launch':{'funnel%d'%i:dict(at=(1.6+2.3*i,19+.9*i,-6),r=(-14,0,-(8+9*i))) for i in range(6)}}
for n,ph in(('orbit_a',0),('orbit_b',1)):
    FUN[n]={}
    for i in range(6):
        a=radians([62,90,118,-62,-90,-118][i]); r=11.5+(.9 if (i+ph)%2 else -.4)
        FUN[n]['funnel%d'%i]=dict(at=(r*sin(a),17+7.7*cos(a)+(1.0 if (i+ph)%2 else -1.0),-4),r=(80+(6 if (i+ph)%2 else -4),0,0))
_m.poses(RIGHT,LEFT,FUN)      # 기체별 자세 조정
JET={'off':dict(jet=dict(hide=True)),'a':dict(jet=dict()),'b':dict(jet=dict(k=.88))}
# 몸 전체 변형: 0 기본 / 1 부스트 전경 / 2 착지·탑승 웅크림  (높이 이동, 앞으로 기울기)
BODY={0:(0,0),1:(0,16),2:(None,7)}
def world(pose):
    M={}; dy,rx=pose.get('_body',(0,0)); Rb=rotm(rx); piv0=np.array([0,12.5,0.]); tb=piv0-Rb@piv0+[0,dy,0]
    for n in ORDER:
        par,at,piv=J[n]; q=pose.get(n,{}); par=q.get('p',par); at=q.get('at',at)
        Rr=rotm(*q.get('r',(0,0,0))); t=np.array(at,float)
        PR,Pt=M[par][:2] if par else (Rb,tb)
        # M: 저자좌표 -> 기체좌표 : R*(p)+t
        Rw=PR@Rr; M[n]=(Rw, PR@t+Pt-Rw@np.array(piv,float), q.get('hide',n=='nose' and n not in pose))      # nose 는 자세에 없으면 숨김
    return M

def lowest(pose):
    W=world(pose); return min(((W[p][0]@np.concatenate([q for _,q in PRIMS[p]]).T).T+W[p][1])[:,1].min() for p in('footL','footR'))
SEAT=22.3; MECHS=['nu','sazabi','base']      # 조종석(탑승 기준점) 높이
def hide_table(extra=()):
    """조종석 카메라에서 본 파트별 (최대 수평 거리, 최저, 최고). 이 범위 안일 때만 숨긴다 = 탑승자만"""
    eye=SEAT+1.02; out=[]
    for n in ORDER:
        pts=np.concatenate([np.asarray(q) for _,q in PRIMS[n]]); R_=0; lo=99; hi=-99
        for G_ in(LEGS,RIGHT,LEFT,HEAD,FUN):
            for q in G_.values():
                if n not in q and not(G_ is LEGS): continue
                for b in BODY.values():
                    A_,t,h=world({**q,'_body':b})[n]
                    if h: continue
                    v=(A_@pts.T).T+t; R_=max(R_,np.hypot(v[:,0],v[:,2]).max()); lo=min(lo,v[:,1].min()-eye); hi=max(hi,v[:,1].max()-eye)
        for W in extra:      # 조준 자세 (aim.py)
            if n in W and not W[n][2]: v=(W[n][0]@pts.T).T+W[n][1]; R_=max(R_,np.hypot(v[:,0],v[:,2]).max()); lo=min(lo,v[:,1].min()-eye); hi=max(hi,v[:,1].max()-eye)
        out.append((-2.5,0.,0.) if n in WEAPON else (round(float(R_)+1.5,1),round(float(lo)-2,1),round(float(hi)+2,1)))      # 손에 든 무기는 1인칭에서도 보인다: 눈 2.5m 안만 숨김
    return out
WEAPON={'rifle','saber','blade','bazooka'}
def tint(i): return (255-i%5)<<16|(255-i//5)<<8|(253-MECHS.index(MECH))      # 셰이더에 파트 번호와 기체 번호를 알려 주는 색
BODY[2]=(-lowest({**LEGS['crouch'],'_body':(0,7)}),7)
# ---------------- 조종석 (1인칭 전용, 카메라 좌표: x 오른쪽, y 위, z 시청자 쪽, 1 = 1m) ----------------
CK='console'; CD='console2'; MR='maroon'; PLANES={}
def con(p,o=(0,-.56,-1.28),r=(-24,0,0)): return (np.asarray(p,float)@rotm(*r).T)+o
def K(col,c,s_,ch=0,**k):      # 콘솔 좌표계의 상자 (ch: 앞면 모서리 깎기)
    x,y,z=c; a,b,d=[q/2 for q in s_]
    H(col,con([(x+i*(a-(ch if e>0 else 0)),y+j*(b-(ch if e>0 else 0)),z+e*d) for i in(-1,1) for j in(-1,1) for e in(-1,1)],**k))
def scr(tex,c,w,h,o=(0,-.56,-1.28),r=(-24,0,0)): PLANES.setdefault(kit._part,[]).append((tex,con(c,o,r),rotm(*r),w,h))
part('ck_base')
K(CK,(0,0,-.06),(.80,.54,.14),.02); K(D,(0,.005,.0),(.67,.465,.03)); K(CD,(0,.255,-.02),(.62,.02,.09))
for q in(-1,1):
    K(CK,(q*.475,.0,-.05),(.14,.47,.10),.015); K(CD,(q*.475,.0,.0),(.118,.44,.012))
    for k in range(2):
        y=.165-.105*k; PRIMS['ck_base'].append((MR,con([(q*.475+.036*cos(a),y+.036*sin(a),z) for z in(.0,.032) for a in np.arange(12)*pi/6]))); K('labels',(q*.475+.012*q,y+.018,.033),(.006,.026,.006))
    for k in range(3): K(MR,(q*.475,-.03-.066*k,.012),(.085,.05,.03),.008); K('labels',(q*.475-.02,-.02-.066*k,.028),(.03,.006,.004))
    K('labels',(q*.475,.213,.007),(.08,.007,.004))
K(CK,(0,-.335,-.05),(.84,.13,.15),.02)
for k in range(6): K(MR,(-.285+.114*k,-.335,.035),(.098,.095,.04),.012); K('labels',(-.30+.114*k,-.312,.056),(.04,.008,.004)); K('labels',(-.262+.114*k,-.345,.056),(.012,.012,.004))
K(CK,(0,-.66,-.12),(.60,.52,.16),.03); K(D,(.07,-.56,-.04),(.30,.28,.02))
for k in range(3): K(MR,(-.2,-.47-.085*k,-.035),(.13,.06,.03),.008)
scr('scr_low',(.07,-.56,-.028),.27,.25); scr('scr_hud',(0,0,0),.86,.5,(-1.12,.60,-1.62),(10,26,4)); scr('scr_side',(0,0,0),.42,.62,(1.36,.40,-1.62),(6,-32,0))
for q in(-1,1):      # 주름 호스 + 팔걸이
    for k in range(11):
        t=k/10; x=q*(.40+.30*t); y=-.80-.30*sin(t*pi*.5)+.05*sin(t*pi); z=-1.22+.42*t
        a=np.arange(10)*pi/5; H('hose',[(x+e*q,y+.034*cos(b),z+.034*sin(b)) for e in(-.011,.011) for b in a])
    H(CK,[(q*x,y,z) for x in(.60,.86) for y,z in((-.84,-1.15),(-.80,-.45),(-1.1,-1.15),(-1.1,-.45))]); H(CD,[(q*x,y,z) for x in(.64,.82) for y,z in((-.825,-1.1),(-.795,-.6),(-.85,-1.1),(-.85,-.6))])
def stick(name,q,tilt,press=False):
    part(name); o=np.array([q*.73,-.80,-.93]); R_=rotm(*tilt)
    def S_(col,pts): H(col,(np.asarray(pts,float)@R_.T)+o)
    H(D,[(o[0]+.075*cos(a),o[1]+h,o[2]+.075*sin(a)) for a in np.arange(12)*pi/6 for h in(-.02,.02)])
    S_('hose',[(.022*cos(a),y,.022*sin(a)) for a in np.arange(8)*pi/4 for y in(0,.14)])
    S_(D,[(x,y,z) for x in(-.034,.034) for y,z in((.12,-.035),(.12,.04),(.30,-.06),(.30,.025))]); S_('hose',[(x,y,z) for x in(-.045,.045) for y,z in((.29,-.09),(.29,.04),(.345,-.085),(.345,.03))])
    S_(MR,[(x,y,z) for x in(-.018,.018) for y,z in((.345,-.05),(.345,-.015),(.352 if press else .364,-.05),(.352 if press else .364,-.015))]); S_(CD,[(x,y,z) for x in(-.05,.05) for y,z in((.105,-.05),(.105,.05),(.125,-.05),(.125,.05))])
    S_('red' if press else MR,[(x,y,z) for x in(-.014,.014) for y,z in((.2,-.075+.02*press),(.26,-.085+.02*press),(.2,-.04),(.26,-.05))])
for n,t in(('n',(0,0,0)),('f',(-17,0,0)),('b',(15,0,0)),('l',(0,0,15)),('r',(0,0,-15)),('u',(-4,0,0))): stick('ck_l_'+n,-1,t)
stick('ck_r_n',1,(0,0,0)); stick('ck_r_p',1,(-6,0,0),True)
COCKPIT=[p for p in PRIMS if p.startswith('ck_')]
