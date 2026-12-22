# 공용 도구: 볼록 다면체 부품으로 기체를 조립한다. 좌표: x=기체 왼쪽, y=위, z=앞 (1 = 1m = 1블록)
import numpy as np
from math import radians, sin, cos, pi

RES = 2/3    # 복셀 해상도 배율 (작을수록 세밀)
PRIMS = {}   # part -> [(color, points Nx3)]
# 색 이름
W,N,Y,R,F,D,G,P,S = 'white','navy','yellow','red','frame','dark','sensor','beam','silver'
JF,FI='flame','fire'

def rotm(rx=0, ry=0, rz=0):
    a,b,c = map(radians,(rx,ry,rz))
    X=np.array([[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]])
    Yy=np.array([[cos(b),0,sin(b)],[0,1,0],[-sin(b),0,cos(b)]])
    Z=np.array([[cos(c),-sin(c),0],[sin(c),cos(c),0],[0,0,1]])
    return Z@Yy@X

_mir=False; _part=None
def part(name, mirror=False):
    global _part,_mir
    _part,_mir=name,mirror
def H(col, pts, m=False, rot=None, at=None):
    """볼록 다면체. m=True 이면 같은 파트 안에서 좌우 대칭"""
    p=np.array(pts,float)
    if rot: 
        c=np.array(at,float) if at is not None else p.mean(0)
        p=(p-c)@rotm(*rot).T+c
    q=p*[-1,1,1]
    if _mir:
        PRIMS.setdefault(_part+'L',[]).append((col,p)); PRIMS.setdefault(_part+'R',[]).append((col,q))
    else:
        PRIMS.setdefault(_part,[]).append((col,p))
        if m: PRIMS[_part].append((col,q))
BEVCOL={W,N,'crimson','darkred','black'}
BEVEL=('head','torso','waist','uarm','farm','thigh','shin','foot')
def B(col, c, y, s, top=(1,1), sh=(0,0), **k):
    """위로 갈수록 좁아지는 상자: c=(x,z) y=(아래,위) s=(폭,깊이)"""
    thin=col==D and y[1]-y[0]<=.1; pts=[]; ch=min(s)*(.28 if thin and _part in('thigh','shin') else .15) if (col in BEVCOL or thin) and min(s)>=.9 and _part in BEVEL else 0      # 큰 장갑판은 모서리를 깎는다
    for (yy,tx,tz,dx,dz) in ((y[0],1,1,0,0),(y[1],top[0],top[1],sh[0],sh[1])):
        for i in(-1,1):
            for j in(-1,1):
                for a,b in(((ch,0),(0,ch)) if ch else ((0,0),)): pts.append((c[0]+dx+i*(s[0]/2-a)*tx, yy, c[1]+dz+j*(s[1]/2-b)*tz))
    H(col,pts,**k)
def L(col, rings, **k):
    """8각 단면을 이어 붙인 곡면 장갑: rings=[(y,x,z,폭,깊이[,모서리])] 위->아래"""
    def ring(y,x,z,a,b,c=None):
        c=min(a,b)*.27 if c is None else c
        return [(x+i*(a/2-p),y,z+j*(b/2-q)) for i in(-1,1) for j in(-1,1) for p,q in((c,0),(0,c))]
    for a,b in zip(rings,rings[1:]): H(col,ring(*a)+ring(*b),**k)
def C(col, c, r, h, ax='y', r2=None, n=16, **k):
    r2=r if r2 is None else r2; pts=[]
    for e,rr in((-h/2,r),(h/2,r2)):
        for i in range(n):
            a=2*pi*(i+.5)/n; u,v=rr*cos(a),rr*sin(a)
            pts.append({'y':(u,e,v),'z':(u,v,e),'x':(e,u,v)}[ax])
    H(col,np.array(pts)+np.array(c),**k)
def bar(col,a,b,w,t,**k):
    """xy 평면의 a->b 막대 (문양용), z중심/두께 t"""
    a,b=np.array(a,float),np.array(b,float); d=(b-a)/np.linalg.norm(b-a); n=np.array([-d[1],d[0]])*w/2
    H(col,[(q[0],q[1],z) for q in(a+n,a-n,b+n,b-n) for z in(t[0]-t[1]/2,t[0]+t[1]/2)],**k)

def jetpart(noz):
    """노즐 화염: noz=[(x,y,z,반지름,길이)]"""
    part('jet')      # 백팩 노즐 화염 (원점 = 몸통 좌표)
    for x,y,z,r,l in noz:
        for q in(-1,1):
            d=np.array([0,-.55,-1.]); d/=np.linalg.norm(d); u=np.cross(d,[1,0,0]); o=np.array([q*x,y,z])
            def cone(col,k,l):
                H(col,[o+d*t*l+k*r*f*(np.array([1,0,0])*cos(a)+u*sin(a)) for t,f in((0,.8),(.25,1),(1,.06)) for a in np.arange(8)*pi/4])
            cone(JF,1,l); cone('white_hot',1.04,l*.3)
def common(P):
    """탄과 섬광 (P=빔 색)"""
    part('shot_beam'); C(P,(0,0,0),.28,6.0,'z',n=8); C(P,(0,0,3.3),.28,.7,'z',r2=.08,n=8)
    part('shot_rocket'); C(W,(0,0,0),.34,1.8,'z',n=10); C(R,(0,0,1.2),.34,.7,'z',r2=.1,n=10); C(D,(0,0,-1.0),.3,.2,'z'); B(F,(0,-.75),(-.65,.65),(.12,.5)); B(F,(0,-.75),(-.06,.06),(1.3,.5))
    part('shot_bullet'); C(Y,(0,0,0),.12,1.6,'z',n=6)

    part('fx_flash')  # 빔 총구 섬광
    for i in range(3):
        a=pi*i/3; H(P,[(1.5*cos(a)*q,1.5*sin(a)*q,0) for q in(-1,1)]+[(.16*cos(a+pi/2)*q,.16*sin(a+pi/2)*q,z) for q in(-1,1) for z in(-.16,.5)])
    C(P,(0,0,.5),.5,1.4,'z',r2=.12,n=10)
    part('fx_fire')   # 폭발 화구
    rng=np.random.default_rng(5)
    for i in range(7):
        v=rng.standard_normal(3); v/=np.linalg.norm(v); c=v*.45*(i>0); r=.62 if i else .8
        g=np.arange(24)+.5; ph=np.arccos(1-2*g/24); th=pi*(1+5**.5)*g; H(FI if i%2 else JF,np.stack([np.cos(th)*np.sin(ph),np.cos(ph),np.sin(th)*np.sin(ph)],1)*r+c)

