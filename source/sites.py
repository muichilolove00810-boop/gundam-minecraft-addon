# 우주시설 30곳 (자료집의 외형 개요를 보고 새로 만든 단순화 디자인): 복셀로 만들어 구조물 파일(48칸 조각)로 저장하고, 플레이어가 우주에서 가까이 가면 한 번만 지어진다
# blender -b --python sites.py -- <데이터팩> [그림 폴더] [id...]      (numpy 때문에 블렌더 파이썬)
#   자리: 행성 사이의 빈 곳 (420 칸 간격, 원점에서 가까운 순서). 명령: ms:site/list, ms:site/go/<id>
import sys, os, json
try: import numpy as np
except ImportError: np = None
CY = 150; NEAR = 230; PC = 48
PAL = dict(w='white_concrete', l='light_gray_concrete', g='gray_concrete', k='black_concrete', i='iron_block', s='smooth_stone', r='red_concrete', b='blue_concrete', y='yellow_concrete', G='green_concrete', c='cyan_concrete', o='orange_concrete', p='purple_concrete', m='magenta_concrete',
    L='sea_lantern', E='glowstone', W='glass', B='light_blue_stained_glass', S='stone', A='andesite', D='deepslate', d='cobbled_deepslate', t='tuff', e='grass_block', q='quartz_block', n='dirt', T='brown_terracotta', O='orange_terracotta', P='pink_concrete', v='green_wool', a='blue_ice', x='purple_stained_glass', z='gold_block')
CH = '. '+''.join(PAL); ID = {c: i for i, c in enumerate(CH)}      # '.' 비움
SITES = []
def site(id, ko, un, size):
    def deco(f): SITES.append(dict(id=id, ko=ko, un=un, size=size, f=f)); return f
    return deco
class V:      # 가운데가 원점, x 오른쪽, y 위, z 앞
    def __init__(s, X, Y, Z): s.a = np.zeros((X, Y, Z), 'u1'); s.x, s.y, s.z = np.ogrid[tuple(slice(-n/2+.5, n/2+.5) for n in (X, Y, Z))]
    def put(s, m, b): s.a[np.broadcast_to(m, s.a.shape)] = ID[b]
    def on(s, m, b): s.put(np.broadcast_to(m, s.a.shape) & (s.a > 0), b)      # 이미 있는 블록만 칠하기
    def box(s, b, x0, x1, y0, y1, z0, z1, m=0): xx = abs(s.x) if m else s.x; s.put((xx >= x0) & (xx <= x1) & (s.y >= y0) & (s.y <= y1) & (s.z >= z0) & (s.z <= z1), b)
    def ax(s, ax, c): p = [s.x-c[0], s.y-c[1], s.z-c[2]]; h = p.pop('xyz'.index(ax)); return h, np.sqrt(p[0]**2+p[1]**2), p
    def cyl(s, b, ax, c, r, h0, h1, t=0, r2=None):
        h, d, _ = s.ax(ax, c); R = r+(r2-r)*np.clip((h-h0)/max(h1-h0, 1e-6), 0, 1) if r2 is not None else r; M = (h >= h0) & (h <= h1) & (d <= R); s.put(M & (d > R-t) if t else M, b)
    def ell(s, b, c, r, t=0):
        q = [(p-o)/k for p, o, k in zip((s.x, s.y, s.z), c, r)]; d = np.sqrt(q[0]**2+q[1]**2+q[2]**2); s.put((d <= 1) & (d > 1-t/min(r)) if t else d <= 1, b)
    def tor(s, b, ax, c, R, r): h, d, _ = s.ax(ax, c); s.put(np.sqrt(h**2+(d-R)**2) <= r, b)
    def tube(s, b, p0, p1, r):
        p0, p1 = np.array(p0, float), np.array(p1, float); u = p1-p0; t = np.clip(((s.x-p0[0])*u[0]+(s.y-p0[1])*u[1]+(s.z-p0[2])*u[2])/(u@u), 0, 1); s.put((s.x-p0[0]-t*u[0])**2+(s.y-p0[1]-t*u[1])**2+(s.z-p0[2]-t*u[2])**2 <= r*r, b)
    def noise(s, seed, sc=.09, n=7):
        g = np.random.default_rng(seed); o = 0
        for i in range(n): k = g.normal(size=3)*sc*(1+i*.45); o = o+np.sin(k[0]*s.x+k[1]*s.y+k[2]*s.z+g.uniform(0, 6))/(1+i*.4)
        return o/2.4
    def skin(s, M, seed, cols):      # 겉 3칸만 남기고 네 가지 돌로 칠한다
        I = M.copy()
        for _ in range(3):
            J = I.copy()
            for a in range(3):
                for e in (-1, 1): J &= np.roll(I, e, a)
            I = J
        n = s.noise(seed, .2); M = M & ~I; s.put(M, cols[0]); s.put(M & (n > .35), cols[1]); s.put(M & (n < -.4), cols[2]); s.put(M & (n > .8), cols[3])
    def rock(s, c, r, seed, amp=.22, cols='SAtd'): s.skin(np.sqrt(sum(((p-o)/k)**2 for p, o, k in zip((s.x, s.y, s.z), c, r)))+s.noise(seed)*amp <= .92, seed+1, cols)
    def lamp(s, ax, step, sel, b='L'): s.on(sel & (np.floor(dict(x=s.x, y=s.y, z=s.z)[ax]) % step == 0), b)
    def ring(s, ax, n): i = 'xyz'.index(ax); return [np.insert(np.array([np.cos(t), np.sin(t)]), i, 0) for t in np.arange(n)*2*np.pi/n]
    def city(s, y, r, seed, h=9, n=60, zr=None, cols='wlgqs'):      # 바닥 y 위의 건물들
        g = np.random.default_rng(seed)
        for _ in range(n):
            x, z = g.uniform(-r, r), g.uniform(-(zr or r), zr or r); a, b, H = g.integers(1, 4), g.integers(1, 4), g.integers(3, h+1)
            if np.hypot(x/r, z/(zr or r)) < .92: s.box(cols[g.integers(len(cols))], x-a, x+a, y, y+H, z-b, z+b); s.box('E' if g.random() < .5 else 'B', x-a, x+a, y+H*.6, y+H*.6+.9, z-b, z+b)
def arms(v, b, n, r0, r1, w, z0, z1):      # z 축 둘레의 네모 날개 n장
    for u in v.ring('z', n):
        al = v.x*u[0]+v.y*u[1]; sd = -v.x*u[1]+v.y*u[0]; v.put((al >= r0) & (al <= r1) & (abs(sd) <= w) & (v.z >= z0) & (v.z <= z1), b)
def colony(v, R, h0, h1, seed=1, ends='l', land='e'):      # 개방형 원통 주거지: 육지 3 + 창 3
    h, d, p = v.ax('z', (0, 0, 0)); a = np.arctan2(p[1], p[0]); k = np.floor((a+np.pi)/(np.pi/3)).astype(int) % 6; sh = (h >= h0) & (h <= h1) & (d <= R) & (d > R-3); W = k % 2 == 1
    v.put(sh & ~W, 'l'); v.put(sh & W & (d > R-1.6), 'B'); v.put(sh & ~W & (d <= R-1.8), land); v.put(sh & (np.floor(h) % 16 == 0) & (d > R-2), 'g'); v.put(sh & (abs((a+np.pi) % (np.pi/3)-np.pi/6) > np.pi/6-.06), 'w')
    g = np.random.default_rng(seed)
    for _ in range(110):      # 안쪽 땅 위의 건물과 나무
        t = g.integers(0, 3)*2*np.pi/3-np.pi+np.pi/6+g.uniform(-.4, .4); z = g.uniform(h0+5, h1-5); H = g.uniform(3, 8); u = np.array([np.cos(t), np.sin(t)])
        v.tube('wlqs'[g.integers(4)] if g.random() < .7 else 'v', (u[0]*(R-3), u[1]*(R-3), z), (u[0]*(R-3-H), u[1]*(R-3-H), z), g.uniform(1, 2))
    for q, e in ((h0, -1), (h1, 1)): v.cyl(ends, 'z', (0, 0, q), R, min(0, e*4), max(0, e*4)); v.cyl('g', 'z', (0, 0, q+e*5), R*.7, -2, 2); v.cyl('L', 'z', (0, 0, q+e*7), R*.25, -1, 1)
    v.cyl('E', 'z', (0, 0, 0), .8, h0, h1)
def mirrors(v, R, h0, h1, open_=.55, w=11):      # 태양광 거울 판 3장
    for i in range(3):
        t = i*2*np.pi/3; u = (np.cos(t), np.sin(t)); al = v.x*u[0]+v.y*u[1]; sd = -v.x*u[1]+v.y*u[0]; k = (v.z-h0)/(h1-h0); M = (abs(al-(R+3+k*(h1-h0)*open_)) <= .9) & (abs(sd) <= w) & (k >= 0) & (k <= 1); v.put(M, 'a'); v.put(M & (abs(sd) > w-1.2), 'l')
def dock(v, z, r, b='g'): v.cyl('.', 'z', (0, 0, z), r, -8, 8); v.cyl(b, 'z', (0, 0, z), r+1.5, -8, 8, t=1.6); v.cyl('L', 'z', (0, 0, z), r+.4, 6, 7, t=1.2)
def bunker(v, seed, n, lim, b='g'):      # 바위에 박힌 포대와 불빛
    g = np.random.default_rng(seed)
    for _ in range(n):
        u = g.normal(size=3); u /= np.linalg.norm(u); hit = None
        for t in np.arange(lim, 6, -1.):
            p = tuple(int(q+n_/2) for q, n_ in zip(u*t, v.a.shape))
            if all(0 <= q < n_ for q, n_ in zip(p, v.a.shape)) and v.a[p] > 1: hit = u*t; break
        if hit is not None: v.ell(b, hit, (3.4, 3.4, 3.4)); v.tube('k', hit, hit+u*6, .9); v.ell('E', hit+u*2.6, (1.3, 1.3, 1.3))
def island(v, r, y, seed, top='e', cols='SAtd', under=.8):      # 떠 있는 땅: 윗면이 평평하고 아래로 뾰족
    d = np.hypot(v.x, v.z)+v.noise(seed)*5; M = (v.y <= y) & (d < r*(1-np.clip((y-v.y)/(r*under), 0, 1)**1.6)); v.skin(M, seed+1, cols); S = M & (v.a > 0); v.put(S & (v.y > y-3), 'n' if top == 'e' else top); v.put(S & (v.y > y-1), top)
UC, FC, AC, AW, CE, AD, AG, RC, AS = '우주세기', '미래세기', '애프터 콜로니', '애프터 워', '코즈믹 이라', '서기', '어드밴스드 제너레이션', '리길드 센추리', '애드 스텔라'
@site('gryps2', '그리프스 2', UC, (96, 96, 144))
def _(v):
    colony(v, 24, -62, 40, seed=2); v.cyl('g', 'z', (0, 0, 0), 27, 40, 60, t=5); v.cyl('k', 'z', (0, 0, 0), 22, 44, 60, t=2); v.cyl('y', 'z', (0, 0, 0), 27.6, 48, 50, t=1.5); v.cyl('m', 'z', (0, 0, 0), 19, 45, 47); v.cyl('L', 'z', (0, 0, 0), 9, 47, 48); arms(v, 'l', 4, 26, 46, 2, -46, -10); arms(v, 'g', 4, 40, 46, 5, -40, -16)
@site('megalanica', '메가라니카', UC, (128, 96, 144))
def _(v):
    v.cyl('w', 'z', (0, 0, 0), 13, -56, 44); v.cyl('l', 'z', (0, 0, 0), 14, -30, -10); v.cyl('b', 'z', (0, 0, 0), 14.2, 6, 10); v.cyl('w', 'z', (0, 0, 0), 13, 44, 62, r2=5); v.cyl('k', 'z', (0, 0, -60), 9, -6, 5); v.cyl('L', 'z', (0, 0, -66), 6, -1, 1)
    v.tor('w', 'z', (0, 0, 18), 38, 6); v.tor('B', 'z', (0, 0, 18), 34, 4.6); v.tor('E', 'z', (0, 0, 18), 38, 1.5); [v.tube('l', u*12+[0, 0, 18], u*34+[0, 0, 18], 2.2) for u in v.ring('z', 6)]; v.tor('l', 'z', (0, 0, -34), 26, 4); [v.tube('g', u*12+[0, 0, -34], u*24+[0, 0, -34], 1.6) for u in v.ring('z', 4)]
    v.box('a', 34, 62, -.9, .9, -56, -38, 1); v.box('g', 12, 34, -1, 1, -48, -46, 1)
@site('industrial7', '인더스트리얼 7', UC, (112, 112, 144))
def _(v):
    colony(v, 24, -20, 60, seed=5); mirrors(v, 24, -18, 58, .32); v.cyl('g', 'z', (0, 0, 0), 14, -34, -24); v.cyl('l', 'z', (0, 0, 0), 10, -70, -34); v.cyl('z', 'z', (0, 0, 0), 10.6, -44, -41); [v.tube('i', u*10+[0, 0, -40], u*30+[0, 0, -66], 2) for u in v.ring('z', 6)]; v.tor('g', 'z', (0, 0, -64), 29, 3); v.cyl('L', 'z', (0, 0, -70), 5, -1, 1)
@site('palau', '팔라우', UC, (144, 96, 112))
def _(v):
    for c, r, s in (((-26, 4, 6), (34, 30, 30), 11), ((30, 8, -8), (30, 28, 28), 12), ((4, -20, 14), (26, 18, 26), 13), ((6, 24, -20), (20, 16, 20), 14)): v.rock(c, r, s)
    for a, b in (((-26, 4, 6), (30, 8, -8)), ((4, -20, 14), (-20, 0, 8)), ((6, 24, -20), (26, 10, -10))): v.tube('g', a, b, 4)
    bunker(v, 3, 26, 60); [v.box('w', x-5, x+5, -8, 8, z-12, z+4) or v.box('L', x-3, x+3, -4, 4, z+4, z+4.9) for x, z in ((-26, 34), (28, 18))]
@site('laplace', '라플라스', UC, (112, 48, 112))
def _(v):
    v.tor('w', 'y', (0, 0, 0), 44, 7); v.tor('.', 'y', (0, 1.6, 0), 43, 5); v.tor('B', 'y', (0, 1.6, 0), 41, 5.4); v.tor('.', 'y', (0, 1.6, 0), 42, 4.6); v.on((v.y > -5) & (v.y < -3) & (abs(np.hypot(v.x, v.z)-43) < 6), 'e'); v.cyl('q', 'y', (0, 0, 0), 9, -9, 9); v.cyl('B', 'y', (0, 0, 0), 9.3, -2, 2, t=1.4); v.cyl('E', 'y', (0, 0, 0), 4, 9, 12); v.cyl('i', 'y', (0, 0, 0), 1, 12, 22)
    [v.tube('l', u*8, u*37, 2.2) for u in v.ring('y', 6)]; h, d, p = v.ax('y', (0, 0, 0)); a = np.arctan2(p[1], p[0]); v.put((abs(a-.9) < .16) & (d > 34), '.'); g = np.random.default_rng(4); [v.box('wlg'[i % 3], x-1, x+1, y-1, y+1, z-1, z+1) for i, (x, y, z) in enumerate(np.stack([g.uniform(20, 40, 26), g.uniform(-14, 14, 26), g.uniform(26, 52, 26)], 1))]
@site('axis', '액시즈', UC, (144, 112, 96))
def _(v):
    v.rock((-16, 0, 0), (46, 38, 34), 21); v.rock((28, 8, 2), (34, 26, 24), 22); v.rock((8, 30, 0), (18, 22, 16), 23); v.box('g', -40, 20, -4, 4, 28, 36); v.box('k', -34, 14, -2, 2, 35, 37); v.box('E', -34, 14, 4, 5, 32, 35)
    v.cyl('g', 'x', (-52, 0, 0), 17, -8, 4); v.cyl('k', 'x', (-62, 0, 0), 14, -4, 3); v.cyl('o', 'x', (-64, 0, 0), 10, -3, 2); v.tor('y', 'x', (-56, 0, 0), 17, 1); bunker(v, 5, 34, 68); v.cyl('r', 'y', (8, 50, 0), 3, -10, 4)
@site('abaoaqu', '아 바오아 쿠', UC, (128, 144, 128))
def _(v):
    d = np.hypot(v.x, v.z); n = v.noise(31)*4; cap = (np.sqrt((d/56)**2+((v.y-26)/24)**2)+n*.02 <= 1) & (v.y > 20); stem = (d+n < 13+np.clip(v.y+30, 0, 50)*.16) & (v.y > -66) & (v.y <= 26); waist = (d+n < 40-abs(v.y-8)*3) & (v.y < 26); v.skin(cap | stem | waist, 32, 'SAtd')
    v.cyl('G', 'y', (0, 20, 0), 50, -1, 1, t=3); v.cyl('E', 'y', (0, 20, 0), 48, -2, -1, t=1.5); [v.tube('g', u*44+[0, 24, 0], u*60+[0, 24, 0], 3) or v.tube('L', u*60+[0, 24, 0], u*61+[0, 24, 0], 2) for u in v.ring('y', 8)]; bunker(v, 7, 34, 70, 'G')
@site('solomon', '솔로몬', UC, (144, 112, 144))
def _(v):
    v.rock((0, 0, 0), (34, 30, 34), 41); [v.rock(tuple(u*36), (30, 14, 14) if abs(u[0]) > .9 else (22, 16, 26), 42+i) for i, u in enumerate(v.ring('y', 6))]; v.rock((0, 30, 0), (14, 22, 14), 49); v.rock((0, -28, 0), (13, 20, 13), 50); bunker(v, 9, 44, 70, 'G'); v.box('g', -10.5, 10.5, -6.5, 6.5, 24, 46); v.box('.', -9, 9, -5, 5, 26, 47); v.box('E', -9, 9, 4, 5, 30, 40); v.box('k', -9, 9, -5, 5, 25, 26)
@site('luna2', '루나 II', UC, (128, 96, 112))
def _(v): v.rock((0, 0, 0), (56, 38, 42), 61, .26, 'AStg'); v.box('l', -20, 20, -8, 8, 30, 48); v.box('.', -17, 17, -5.5, 5.5, 33, 49); v.box('E', -17, 17, 4.5, 5.5, 36, 47); v.box('b', -20, 20, 8, 9.5, 36, 48); bunker(v, 11, 36, 62, 'l'); v.cyl('w', 'y', (0, 40, 0), 7, -8, 5); v.cyl('B', 'y', (0, 40, 0), 7.3, 1, 3, t=1.4)
@site('jaburo', '자브로', UC, (128, 96, 128))
def _(v):
    island(v, 60, 10, 71); g = np.random.default_rng(6); river = abs(v.x-12*np.sin(v.z/14)-6) < 4; v.on((v.y > 9) & river, 'c')
    for _ in range(150):
        x, z = g.uniform(-52, 52, 2)
        if np.hypot(x, z) < 50 and abs(x-12*np.sin(z/14)-6) > 6 and not (abs(x+18) < 18 and abs(z) < 22): h = g.integers(5, 12); v.box('T', x-.6, x+.6, 10, 10+h, z-.6, z+.6); v.ell('v', (x, 10+h, z), (3.4, 2.4, 3.4))
    v.box('l', -32, -4, -15, 11, -18, 18); v.box('.', -28, -8, -13, 12, -14, 14); v.box('y', -29, -7, 10, 11, -15.4, -14.4); v.box('y', -29, -7, 10, 11, 14.4, 15.4); v.box('E', -28.6, -27.6, -12, -10, -13, 13); v.box('E', -8.4, -7.4, -12, -10, -13, 13); v.cyl('w', 'y', (-18, 0, 0), 4, -13, 20); v.cyl('w', 'y', (-18, 0, 0), 4, 20, 27, r2=.6); v.cyl('r', 'y', (-18, 0, 0), 4.4, 8, 10)
    for x, z in ((30, 26), (34, -24), (-40, 34)): v.cyl('G', 'y', (x, 12, z), 4, -2, 2); v.tube('k', (x, 13, z), (x+5, 17, z), .9)
@site('solar_system', '솔라 시스템', UC, (144, 112, 48))
def _(v):
    for i in range(9):
        for j in range(7): x, y = (i-4)*15+(7 if j % 2 else 0), (j-3)*14; z = -14+(x*x+y*y)/330; v.box('a', x-5.5, x+5.5, y-5.5, y+5.5, z-.6, z+.4); v.box('i', x-1, x+1, y-1, y+1, z-3, z-.6); v.box('L', x-.5, x+.5, y-.5, y+.5, z-4, z-3)
@site('solar_ray', '솔라 레이', UC, (112, 112, 144))
def _(v):
    v.cyl('G', 'z', (0, 0, 0), 30, -60, 60, t=4); v.cyl('g', 'z', (0, 0, 0), 26, -56, 50, t=2); v.cyl('l', 'z', (0, 0, 0), 32, 52, 64, t=6); v.cyl('k', 'z', (0, 0, 0), 24, 40, 42); v.cyl('E', 'z', (0, 0, 0), 14, 42, 43); v.cyl('L', 'z', (0, 0, 0), 25, 58, 60, t=1.6); v.lamp('z', 12, (np.hypot(v.x, v.y) > 28.8) & (abs(v.x) < 3), 'y'); v.cyl('l', 'z', (0, 0, -62), 26, -4, 3); arms(v, 'g', 4, 29, 42, 3, -52, -28); arms(v, 'a', 4, 42, 44, 12, -66, -14); arms(v, 'a', 4, 42, 54, .9, -66, -14)
@site('neo_japan', '네오 재팬 콜로니', FC, (144, 112, 96))
def _(v):
    bow = 26*(1-(v.x/66)**2)-14; M = (abs(v.y-bow) < 4.5+3*(1-(v.x/66)**2)) & (abs(v.z) < 16) & (abs(v.x) < 66); v.put(M, 'w'); v.put(M & (v.y > bow+3), 'e'); v.put(M & (abs(v.z) > 14), 'r'); v.city(17, 26, 8, 13, 46, 11); v.box('q', -4, 4, 17, 30, -4, 4); [v.box('r', -7+i*2, 7-i*2, 22+i*4, 23+i*4, -7+i*2, 7-i*2) for i in range(3)]; v.ell('B', (0, 12, 0), (44, 28, 15), 1.6); v.cyl('l', 'y', (0, -14, 0), 7, -26, 12); v.cyl('r', 'y', (0, -14, 0), 9, -10, -7); v.cyl('L', 'y', (0, -40, 0), 4, -2, 1); v.cyl('r', 'z', (0, -14, 17), 8, -9, 1)
@site('barge', '바지', AC, (112, 112, 96))
def _(v):
    v.ell('g', (0, 0, 0), (30, 30, 30), 3); v.ell('l', (0, 0, 0), (31, 31, 31), 1.2); v.on(abs(v.y) < 2, 'k'); v.on(abs(v.y) < .9, 'E'); v.cyl('k', 'z', (0, 0, 0), 9, 20, 36); v.cyl('l', 'z', (0, 0, 0), 11, 22, 40, t=2.2); v.cyl('m', 'z', (0, 0, 0), 7, 36, 37); arms(v, 'g', 4, 29, 46, 4, -10, 10); [v.ell('r', tuple(u*49), (5, 5, 11)) for u in v.ring('z', 4)]; bunker(v, 13, 30, 40)
@site('dome', 'D.O.M.E.', AW, (112, 80, 112))
def _(v):
    island(v, 52, 0, 81, 'l', 'lAtS', .7); d = np.hypot(v.x, v.z); v.put((d < 48) & (d > 40) & (v.y > 0) & (v.y < 5-abs(d-44)), 'A'); v.ell('w', (0, 0, 0), (26, 24, 26), 2); v.on((v.y > 0) & (abs(v.x) < 1.5) & (d < 27), 'B'); v.on((v.y > 0) & (abs(v.z) < 1.5) & (d < 27), 'B'); v.cyl('l', 'y', (0, 0, 0), 28, 0, 3, t=3); v.box('.', -5, 5, 0, 10, 16, 30); v.box('E', -6, 6, 10, 11, 23, 27); v.cyl('E', 'y', (0, 1, 0), 6, 0, 1); v.cyl('w', 'y', (0, 24, 0), 2, -1, 12); v.cyl('L', 'y', (0, 36, 0), 3, -1, 1)
    for t in (.8, 2.4, 3.9, 5.4): x, z = 42*np.cos(t), 42*np.sin(t); v.cyl('g', 'y', (x, 0, z), 3.5, 0, 8); v.tube('w', (x, 9, z), (x*.8, 17, z*.8), 3); v.ell('.', (x*.74, 19, z*.74), (4, 4, 4))
@site('genesis', '제네시스', CE, (112, 112, 144))
def _(v):
    h, d, _ = v.ax('z', (0, 0, 0)); v.put((abs(h-(-46+d*d/46)) < 2.2) & (d < 48), 'l'); v.put((abs(h-(-44+d*d/46)) < 1.3) & (d < 46), 'a'); v.cyl('i', 'z', (0, 0, 0), 3, -44, 40); v.cyl('g', 'z', (0, 0, 0), 14, 24, 40, r2=4); v.cyl('k', 'z', (0, 0, 0), 11, -66, -46); v.cyl('o', 'z', (0, 0, 0), 11.6, -60, -57); v.cyl('L', 'z', (0, 0, 24), 10, -1, 1); [v.tube('l', u*46, u*6+[0, 0, 40], 1.3) for u in v.ring('z', 6)]; arms(v, 'g', 6, 42, 54, 4, -8, 6)
@site('requiem', '레퀴엠', CE, (112, 96, 112))
def _(v):
    island(v, 54, 0, 91, 'A', 'AStd', .75); d = np.hypot(v.x, v.z); v.put((d < 34) & (d > 26) & (v.y > 0) & (v.y < 7), 'g'); v.cyl('k', 'y', (0, 0, 0), 28, -28, 0); v.cyl('.', 'y', (0, 0, 0), 26, -26, 6); v.cyl('r', 'y', (0, 0, 0), 11, -26, -24); v.cyl('E', 'y', (0, 0, 0), 7, -24, -23); [v.tube('l', u*34+[0, 5, 0], u*24+[0, 16, 0], 2.4) or v.ell('L', u*24+[0, 17, 0], (2.4, 2.4, 2.4)) for u in v.ring('y', 8)]; v.cyl('o', 'y', (0, 0, 0), 26.4, -4, -2, t=1.4); v.tor('l', 'y', (0, 38, 0), 24, 3); v.tor('B', 'y', (0, 38, 0), 20, 1.3)
@site('messiah', '메사이어', CE, (144, 112, 96))
def _(v): v.rock((0, 2, 0), (44, 32, 36), 101); v.rock((-32, -6, 4), (24, 20, 20), 102); v.rock((34, -4, 0), (24, 18, 20), 103); v.cyl('l', 'z', (0, 2, 0), 16, 24, 42); v.cyl('.', 'z', (0, 2, 0), 13, 34, 43); v.cyl('p', 'z', (0, 2, 0), 12, 32, 34); v.cyl('g', 'z', (0, 2, 0), 5, 30, 44); v.ell('x', (0, 0, 0), (68, 46, 46), 1.1); v.on((np.sqrt((v.x/68)**2+(v.y/46)**2+(v.z/46)**2) > .96) & (np.floor(v.x+v.y) % 14 > 1) & (np.floor(v.x-v.y) % 14 > 1), '.'); bunker(v, 15, 34, 40); v.cyl('w', 'y', (0, 34, 0), 6, -8, 8); v.cyl('E', 'y', (0, 34, 0), 6.3, 3, 5, t=1.4)
@site('heliopolis', '헬리오폴리스', CE, (112, 112, 144))
def _(v): colony(v, 26, -46, 30, seed=9); mirrors(v, 26, -44, 28, .28, 12); v.rock((0, 0, 51), (28, 26, 16), 111); v.tube('g', (0, 0, 30), (0, 0, 62), 7); dock(v, 64, 8)
@site('plant', '플랜트', CE, (112, 144, 112))
def _(v):
    for q in (1, -1):
        h = v.y*q; d = np.hypot(v.x, v.z); R = 8+np.clip((h-6)/50, 0, 1)**.75*40; S = (h > 6) & (h < 58) & (d < R) & (d > R-2.4); v.put(S, 'w'); v.put(S & (np.floor(h) % 9 < 5), 'B'); v.put((h > 52) & (h < 56) & (d < R-1), 'c'); v.put((h > 53) & (h < 56) & (d < 30), 'e' if q > 0 else 'n'); v.put((h > 56) & (h < 58) & (d < R) & (d > R-4), 'l')
    v.city(56, 26, 12, 7, 40); v.ell('g', (0, 0, 0), (9, 9, 9)); v.cyl('L', 'y', (0, 0, 0), 9.4, -1, 1, t=1.4); [v.tube('i', u*46+[0, 56, 0], u*46+[0, -56, 0], 1.2) or v.box('a', u[0]*46-4, u[0]*46+4, -20, 20, u[2]*46-1, u[2]*46+1) for u in v.ring('y', 6)]
@site('junius7', '유니우스 7', CE, (128, 96, 128))
def _(v):
    island(v, 50, 4, 121, 'e', 'lgAi', .5); n = v.noise(122, .12); v.put((n > .55) & (v.y > -30) & (v.y < 3), '.'); v.on((v.y > 3) & (n < -.1), 'a'); v.on((v.y > 3) & (n < -.5), 'w'); v.city(4, 34, 14, 8, 34, cols='lgsA'); v.put((v.noise(123, .16) > .5) & (v.y > 6), '.'); [v.tube('i', u*40, u*56+[0, -24, 0], 1.6) for u in v.ring('y', 5)]; g = np.random.default_rng(9)
    for _ in range(34): c = g.uniform(-58, 58, 3)*[1, .6, 1]; v.ell('lgAB'[g.integers(4)], c, g.uniform(1.2, 3.6, 3))
    v.box('q', -3, 3, 4, 6, -3, 3); v.box('k', -1, 1, 6, 18, -1, 1); v.box('L', -1, 1, 18, 19, -1, 1)
@site('artemis', '아르테미스', CE, (112, 96, 112))
def _(v):
    v.rock((0, 0, 0), (36, 28, 36), 131); v.cyl('l', 'z', (0, 0, 0), 12, 20, 40); v.cyl('.', 'z', (0, 0, 0), 9.6, 24, 41); v.cyl('k', 'z', (0, 0, 0), 9.6, 22, 24); v.lamp('z', 5, (np.hypot(v.x, v.y) > 9) & (np.hypot(v.x, v.y) < 11) & (v.z > 25)); bunker(v, 17, 24, 44); h, d, p = v.ax('y', (0, 0, 0)); rr = np.sqrt(d*d+(v.y*1.15)**2); a = np.arctan2(p[1], p[0]); v.put((rr < 53) & (rr > 51.6) & ((np.floor(a*9.55) % 6 == 0) | (np.floor(v.y) % 14 == 0)), 'B'); [v.tube('w', u*30, u*50, 1.2) or v.ell('L', tuple(u*50), (2.4, 2.4, 2.4)) for u in v.ring('y', 6)]
@site('memento_mori', '메멘토 모리', AD, (96, 64, 144))
def _(v):
    v.box('g', -9, 9, -9, 9, -58, 30); v.box('l', -11, 11, -5, 5, -50, 20); v.box('l', -5, 5, -11, 11, -50, 20); v.cyl('w', 'z', (0, 0, 0), 12, 30, 62, t=3); v.cyl('k', 'z', (0, 0, 0), 9.2, 32, 60, t=1.6); v.cyl('P', 'z', (0, 0, 0), 7, 34, 35); v.cyl('o', 'z', (0, 0, 0), 12.6, 44, 46, t=1.4); v.cyl('k', 'z', (0, 0, -60), 8, -5, 2); v.cyl('E', 'z', (0, 0, -65), 5, -1, 1); v.box('i', 9, 20, -1.5, 1.5, -22, -18, 1); v.box('a', 20, 46, -.9, .9, -44, 6, 1); v.on((abs(v.x) > 19) & (np.floor(v.z) % 10 == 0) & (abs(v.y) < 1), 'i'); [v.tube('r', (q*10, 10, z), (q*16, 18, z), 1.4) for q in (-1, 1) for z in (-40, -10, 14)]
@site('orbital_elevator', '궤도 엘리베이터', AD, (96, 240, 96))
def _(v):
    island(v, 42, -78, 141, 'e', 'SAtd', .8); v.cyl('w', 'y', (0, 0, 0), 20, -78, -66, r2=9); v.cyl('l', 'y', (0, 0, 0), 5, -78, 100, t=2); [v.tube('i', u*8+[0, -70, 0], u*8+[0, 90, 0], 1.) for u in v.ring('y', 6)]
    for y in range(-54, 88, 18): v.cyl('g', 'y', (0, y, 0), 10, -1, 1, t=3); v.cyl('E', 'y', (0, y, 0), 10.4, -.6, .6, t=1.2)
    v.tor('w', 'y', (0, 60, 0), 38, 5); v.tor('B', 'y', (0, 60, 0), 35, 3.6); [v.tube('l', u*6+[0, 60, 0], u*36+[0, 60, 0], 2) for u in v.ring('y', 6)]; v.cyl('l', 'y', (0, 100, 0), 16, -8, 6); v.cyl('B', 'y', (0, 100, 0), 16.3, -2, 2, t=1.5); v.cyl('w', 'y', (0, 100, 0), 16, 6, 14, r2=3); v.box('b', 8, 13, -40, -28, -3, 3, 1); v.box('b', -3, 3, 10, 22, 8, 13)
@site('la_gramis', '라 그라미스', AG, (128, 112, 128))
def _(v):
    v.ell('p', (0, 0, 0), (30, 24, 30), 3); v.cyl('k', 'y', (0, 0, 0), 31, -4, 4, t=3); v.cyl('m', 'y', (0, 0, 0), 31.6, -1, 1, t=1.6); [v.tube('p', u*24+[0, 4, 0], u*50+[0, 14, 0], 6) or v.tube('k', u*48+[0, 14, 0], u*60+[0, -10, 0], 3.4) or v.ell('m', u*50+[0, 17, 0], (4, 4, 4)) for u in v.ring('y', 5)]; v.cyl('p', 'y', (0, 20, 0), 12, 0, 22, r2=2); v.cyl('E', 'y', (0, 42, 0), 2, -1, 4); v.cyl('k', 'y', (0, -22, 0), 14, -14, 4); v.cyl('m', 'y', (0, -36, 0), 11, -1, 1); [v.ell('L', u*29+[0, 7, 0], (2, 2, 2)) for u in v.ring('y', 10)]
@site('capital_tower', '캐피털 타워', RC, (96, 240, 96))
def _(v):
    island(v, 40, -80, 151, 'e', 'SAtd', .8); v.box('q', -16, 16, -80, -70, -16, 16); v.box('z', -17, 17, -71, -69, -17, 17); [v.box('l', -12+i*2, 12-i*2, -70+i*8, -62+i*8, -12+i*2, 12-i*2) for i in range(4)]; [v.tube('w', (x, -60, z), (x*.6, 108, z*.6), 1.4) for x in (-6, 6) for z in (-6, 6)]; v.tube('L', (0, -40, 0), (0, 106, 0), .9)
    for i, y in enumerate(range(-30, 100, 22)): v.cyl('w', 'y', (0, y, 0), 17-i, -4, 4); v.cyl('E', 'y', (0, y, 0), 17.4-i, -1, 1, t=1.5); v.cyl('o', 'y', (0, y, 0), 17-i, 4, 5); v.box('g', 15-i, 27-i, y-1, y+1, -4, 4, 1); v.box('L', 26-i, 27-i, y-1, y+1, -4, 4, 1)
    v.cyl('z', 'y', (0, 108, 0), 11, -2, 8, r2=2)
@site('venus_globe', '비너스 글로브', RC, (144, 112, 144))
def _(v):
    v.ell('B', (0, 0, 0), (26, 26, 26), 1.7); v.put((np.sqrt(v.x**2+v.y**2+v.z**2) < 24) & (v.y > -10) & (v.y < -4), 'e'); v.city(-4, 17, 16, 9, 30); [v.tor('z' if i == 0 else 'w', 'xyz'[i], (0, 0, 0), 32+i*5, 2) for i in range(3)]; v.tor('l', 'y', (0, 0, 0), 60, 5); v.tor('c', 'y', (0, 0, 0), 57, 3.4); [v.tube('w', u*25, u*56, 1.8) or v.ell('a', u*60+[0, 9, 0], (5, 6, 5)) for u in v.ring('y', 8)]
@site('plant_quetta', '플랜트 쿠에타', AS, (128, 80, 112))
def _(v):
    v.rock((0, -14, 0), (52, 22, 40), 161); v.box('l', -40, 40, -4, 4, -26, 26); v.box('g', -40, 40, 4, 5, -26, 26); [v.box('w', x-8, x+8, 5, 13+(i % 3)*5, z-7, z+7) or v.box('E', x-8.2, x+8.2, 9, 10, z-7.2, z+7.2) for i, (x, z) in enumerate(((-28, -14), (-6, -14), (18, -14), (-28, 12), (30, 10)))]; [v.cyl('o', 'y', (x, 5, 12), 5, 0, 16) or v.ell('o', (x, 21, 12), (5, 4, 5)) for x in (-6, 8)]; v.box('.', -14, 14, -3, 3, 12, 40); v.box('y', -15, 15, 3, 4, 24, 40); v.box('y', -15, 15, -4, -3, 24, 40); v.box('E', -14, 14, 2, 3, 14, 24); v.box('i', 40, 58, -1, 1, -3, 3, 1); v.box('a', 48, 62, -.8, .8, -24, 24, 1); v.tube('r', (34, 5, -18), (34, 34, -18), 1.2)
@site('quiet_zero', '콰이어트 제로', AS, (144, 80, 144))
def _(v):
    v.ell('w', (0, 0, 0), (22, 26, 22), 2.4); v.ell('B', (0, 0, 0), (22.8, 9, 22.8), 1.6); [v.tube('w', u*20, u*62+[0, 6, 0], 5) or v.tube('b', u*30+[0, 5, 0], u*60+[0, 11, 0], 1.6) or v.tube('w', u*62+[0, 24, 0], u*62+[0, -18, 0], 3.4) or v.ell('m', u*62+[0, 26, 0], (3, 3, 3)) for u in v.ring('y', 6)]; v.tor('l', 'y', (0, 0, 0), 44, 2.4); v.tor('P', 'y', (0, 0, 0), 41.6, 1.2); v.cyl('w', 'y', (0, 24, 0), 6, 0, 14, r2=1); v.cyl('P', 'y', (0, -26, 0), 8, -2, 3)
@site('asticassia', '아스티카시아 학원', AS, (144, 80, 112))
def _(v):
    d = np.hypot(v.x/1.25, v.z); v.put((abs(v.y+10) < 6) & (d < 52), 'l'); v.put((v.y > -7) & (v.y < -4) & (d < 50), 'e'); v.put((v.y < -16) & (v.y > -30) & (d < 52-(-16-v.y)*2.4), 'w'); v.city(-4, 40, 18, 8, 46, 34, 'wqlw'); v.box('.', -17, 17, -4, 20, -17, 17); v.cyl('n', 'y', (0, -4, 0), 15, -1, 0); v.cyl('w', 'y', (0, -4, 0), 16, 0, 2, t=1.5); v.box('q', -36, -24, -4, 16, -8, 8); v.box('B', -36.5, -23.5, 6, 8, -8.5, 8.5); v.cyl('q', 'y', (-30, 16, 0), 3, 0, 8, r2=.6)
    q = np.sqrt((v.x/1.25)**2+v.z**2+((v.y+6)*1.45)**2); v.put((q < 52) & (q > 50.6) & (v.y > -4), 'B'); v.put((q < 52.4) & (q > 50.4) & (v.y > -4) & ((np.floor(v.x) % 24 == 0) | (np.floor(v.z) % 24 == 0)), 'w'); [v.cyl('g', 'z', (x, -12, 52), 5, -6, 3) for x in (-20, 20)]
# ---------- 저장 ----------
def spots(n):      # 자리 n개: 420 간격, 원점에서 가까운 순서. 행성 네 개의 한가운데라 비어 있다
    return sorted([(420*i, 420*j) for i in range(-3, 4) for j in range(-3, 4)], key=lambda p: (max(abs(p[0]), abs(p[1])), abs(p[0])+abs(p[1]), p))[:n]
def nbt(path, a, names):      # 구조물 파일. 빈칸은 넣지 않는다. 26.3 형식(자료 번호 5023, 블록 이름은 id)
    import struct, gzip; s_ = lambda t: struct.pack('>H', len(t))+t.encode(); T = lambda i, n: bytes([i])+s_(n); ix = np.argwhere(a > 1); used = sorted(set(a[a > 1].tolist())); st = {b: i for i, b in enumerate(used)}
    pal = b'\x0a'+struct.pack('>i', len(used))+b''.join(T(8, 'id')+s_('minecraft:'+names[b])+b'\x00' for b in used); h1 = T(9, 'pos')+b'\x03'+struct.pack('>i', 3); h2 = T(3, 'state')
    rec = np.zeros(len(ix), np.dtype([('a', 'u1', (len(h1),)), ('p', '>i4', (3,)), ('b', 'u1', (len(h2),)), ('s', '>i4'), ('e', 'u1')])); rec['a'] = np.frombuffer(h1, 'u1'); rec['p'] = ix; rec['b'] = np.frombuffer(h2, 'u1'); rec['s'] = [st[b] for b in a[tuple(ix.T)].tolist()]
    d = b'\x0a\x00\x00'+T(3, 'DataVersion')+struct.pack('>i', 5023)+T(9, 'size')+b'\x03'+struct.pack('>4i', 3, *a.shape)+T(9, 'palette')+pal+T(9, 'blocks')+b'\x0a'+struct.pack('>i', len(ix))+rec.tobytes()+T(9, 'entities')+b'\x00\x00\x00\x00\x00'+b'\x00'
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'wb').write(gzip.compress(d, 6, mtime=0))
ROCK = 'stone tuff andesite cobbled_deepslate deepslate diamond_ore gold_ore iron_ore copper_ore redstone_ore emerald_ore'
def make(S):
    v = V(*S['size']); S['f'](v); a = v.a; a[a == 1] = 0
    edge = [k for k, q in zip('xXyYzZ', (a[0], a[-1], a[:, 0], a[:, -1], a[..., 0], a[..., -1])) if (q > 1).sum() > 60]
    if edge: print('잘림?', S['id'], edge)
    return a
def build(dp, only=(), pics=None):
    names = [None, None]+list(PAL.values())
    def F(n, s): p = f'{dp}/data/ms/function/site/{n}.mcfunction'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf8', newline='\n').write(s.strip()+'\n')
    near = []; tick = []; tot = 0; L = ['tellraw @s {"text":"===== 우주시설 (누르면 이동 명령이 채워집니다) =====","color":"gold"}']
    for i, (S, (X, Z)) in enumerate(zip(SITES, spots(len(SITES)))):
        if only and S['id'] not in only: continue
        a = make(S); sx, sy, sz = a.shape; o = (X-sx//2, CY-sy//2, Z-sz//2); tot += int((a > 1).sum()); st = []; pl = []; id = S['id']; assert o[1] > -60, id
        if pics: picture(a, f'{pics}/{id}.png')
        for x in range(0, sx, 32):      # 자리에 있던 소행성(자연 블록만)을 치운다
            for z in range(0, sz, 32):
                for y in range(0, sy, 32): st.append('fill %d %d %d %d %d %d air replace #ms:space_rock' % (o[0]+x, o[1]+y, o[2]+z, o[0]+min(x+31, sx-1), o[1]+min(y+31, sy-1), o[2]+min(z+31, sz-1)))
        for x in range(0, sx, PC):
            for y in range(0, sy, PC):
                for z in range(0, sz, PC):
                    b = a[x:x+PC, y:y+PC, z:z+PC]
                    if (b > 1).any(): nm = f'{id}/{x//PC}_{y//PC}_{z//PC}'; nbt(f'{dp}/data/ms/structure/site/{nm}.nbt', b, names); pl.append(f'place template ms:site/{nm} {o[0]+x} {o[1]+y} {o[2]+z}')
        go = [(k+1, c) for k, c in enumerate(st[j:j+2] for j in range(0, len(st), 2))]; n0 = len(go); go += [(n0+2+k*2, [c]) for k, c in enumerate(pl)]; end = go[-1][0]+2; q = 'execute if score #sw ms_ct matches '; fl = lambda t: f'forceload {t} {o[0]} {o[2]} {o[0]+sx-1} {o[2]+sz-1}'
        F(f'b/{id}', ''.join(f'{q}..0 unless loaded {x} 100 {z} run return 0\n' for x in (o[0], X, o[0]+sx-1) for z in (o[2], Z, o[2]+sz-1))+'scoreboard players add #sw ms_ct 1\n'+'\n'.join(f'{q}{t} run {c}' for t, cs in go for c in cs)
          +f'\n{q}{end}.. run {fl("remove")}\n{q}{end}.. run scoreboard players set #s_{id} ms_ct 1\n{q}{end}.. run scoreboard players set #sb ms_ct 0')
        F(f's/{id}', f'execute if score #sb ms_ct matches 1.. run return 0\n{fl("add")}\nscoreboard players set #sw ms_ct -10\nscoreboard players set #sb ms_ct {i+1}')
        go_ = f'execute in ms:space run tp @s {X} {CY} {Z+sz//2+34} 180 0'; F(f'go/{id}', f'execute if entity @s[tag=any_pilot] on vehicle run return run {go_}\n{go_}')
        near += [f'execute positioned {X} {CY} {Z} if entity @s[distance=..{NEAR}] unless score #s_{id} ms_ct matches 1 run function ms:site/s/{id}', f'execute positioned {X} {CY} {Z} if entity @s[distance=..{max(sx, sz)//2+45}] run return run function ms:site/hi {{id:"{i+1}",n:"{S["ko"]}",u:"{S["un"]}"}}']
        tick.append(f'execute if score #sb ms_ct matches {i+1} in ms:space run return run function ms:site/b/{id}')
        L.append('tellraw @s '+json.dumps(['', {'text': f'[{S["ko"]}] ', 'color': 'yellow' if i % 2 else 'white', 'click_event': {'action': 'suggest_command', 'command': f'/function ms:site/go/{id}'}}, {'text': f'{S["un"]}  x {X}, z {Z}', 'color': 'gray'}], ensure_ascii=False))
    F('near', '\n'.join(near)+'\nscoreboard players set @s ms_hi 0'); F('tick', '\n'.join(tick)); F('list', '\n'.join(L)+'\ntellraw @s {"text":"우주에서 가까이 가면 저절로 지어집니다 (처음 한 번, 몇 초)","color":"gray"}')
    F('hi', '$execute if score @s ms_hi matches $(id) run return 0\n$scoreboard players set @s ms_hi $(id)\ntitle @s times 10 50 20\n$title @s subtitle {"text":"$(u)","color":"gray"}\n$title @s title {"text":"$(n)","color":"aqua"}')
    p = f'{dp}/data/ms/tags/block/space_rock.json'; os.makedirs(os.path.dirname(p), exist_ok=True); json.dump({'values': ['minecraft:'+b for b in ROCK.split()]}, open(p, 'w')); print('SITES', len(tick), 'blocks', tot)
# ---------- 베드락: 우주 차원이 없어서 엔드의 빈 하늘에 시설 30곳과 작은 행성 8개를 스크립트로 짓는다 ----------
BE_Y = 128; MAP = {'smooth_stone': 'smooth_stone', 'quartz_block': 'quartz_block', 'grass_block': 'grass_block'}
def planets():      # (id, 이름, 만드는 함수). 속은 비우고 겉 3칸
    def ball(R, seed, cols, amp=0., bands=None, ring=None, cloud=None):
        def f(v):
            d = np.sqrt(v.x**2+v.y**2+v.z**2); n = v.noise(seed, .11); v.skin(d <= R-2+n*amp, seed+1, cols[0]*4); k = v.noise(seed+3, .16); S = v.a > 1
            if bands:
                for q, b in bands: v.put(S & (v.y < q*R+k*1.5), b)
            else: v.put(S & (k > .28), cols[1]); v.put(S & (k < -.3), cols[2]); v.put(S & (abs(v.y) > R*.86+k*2), cols[3])
            if cloud: q = v.noise(seed+9, .14); v.put((d > R+4) & (d < R+5.4) & (q > .35), cloud)
            if ring: h, e, _ = v.ax('y', (0, 0, 0)); v.put((abs(h+v.x*.3) < 1) & (e > ring[0]) & (e < ring[1]) & (np.floor(e) % 7 > 0), ring[2])
        return f
    return [('moon', '달', ball(34, 201, 'SltA', 3), 80), ('mars', '화성', ball(42, 211, 'OTow', 3), 96), ('earth', '지구형 행성', ball(44, 221, 'beGw', 2, cloud='W'), 112), ('venus', '금성', ball(38, 231, 'yOyz', 1), 88),
        ('jupiter', '목성', ball(52, 241, 'OOOO', 0, [(1.1, 'T'), (.8, 'q'), (.6, 'O'), (.4, 'q'), (.15, 'T'), (-.05, 'q'), (-.3, 'O'), (-.5, 'q'), (-.75, 'T')]), 112), ('saturn', '토성', ball(36, 251, 'yyyy', 0, [(1.1, 'y'), (.6, 'z'), (.3, 'q'), (0, 'y'), (-.4, 'z'), (-.7, 'q')], (44, 66, 'q')), 144), ('ice', '얼음 행성', ball(36, 261, 'awBw', 3), 88), ('lava', '용암 행성', ball(34, 271, 'DkoE', 4), 88)]
CH93 = [chr(c) for c in range(33, 127) if chr(c) not in '"\\']      # 92자
def boxes(a):      # 16x16 기둥마다 같은 블록의 상자로 묶는다 -> [(x0, x1, y0, y1, z0, z1, 블록)]
    out = []
    for z in range(a.shape[2]):
        for x in range(a.shape[0]):
            c = a[x, :, z]; e = np.flatnonzero(np.diff(np.concatenate([[0], c, [0]]))); out += [(x, x, y0, y1-1, z, z, int(c[y0])) for y0, y1 in zip(e, e[1:]) if c[y0]]
    for i, j in ((0, 1), (4, 5)):      # x, z 로 차례로 합치기
        g = {}
        for b in out: g.setdefault(tuple(v for k, v in enumerate(b) if k not in (i, j)), []).append((b[i], b[j]))
        out = []
        for k, v in g.items():
            v.sort(); m = [list(v[0])]
            for p, q in v[1:]:
                if p == m[-1][1]+1: m[-1][1] = q
                else: m.append([p, q])
            for p, q in m: t = list(k); t[i:i] = [p, q] if i == 0 else []; t[4:4] = [p, q] if i == 4 else []; out.append(tuple(t))
    return out
def enc(b):      # 상자 하나 = 6자
    x0, x1, y0, y1, z0, z1, c = b; n = x0 | x1 << 4 | z0 << 8 | z1 << 12 | y0 << 16 | (y1-y0) << 24 | c << 32; o = ''
    for _ in range(6): o += CH93[n % 92]; n //= 92
    return o
def bedrock(path):
    L = [(S['id'], S['ko'], S['un'], make(S)) for S in SITES]
    for id, ko, f, n in planets(): v = V(n, n if id != 'saturn' else 88, n); f(v); v.a[v.a == 1] = 0; L.append(('planet_'+id, ko, '행성', v.a))
    P = [p for p in spots(49) if p != (0, 0)]; D = []; tot = 0      # 원점은 드래곤이 사는 섬
    for (id, ko, un, a), (X, Z) in zip(L, P):
        sx, sy, sz = a.shape; o = ((X-sx//2)//16*16, BE_Y-sy//2, (Z-sz//2)//16*16); C = {}; assert 0 <= o[1] and o[1]+sy <= 256, id
        for x in range(0, sx, 16):
            for z in range(0, sz, 16):
                b = boxes(a[x:x+16, :, z:z+16]); tot += len(b)
                if b: C[f'{x//16},{z//16}'] = ''.join(map(enc, sorted(b, key=lambda t: t[2])))
        D.append(dict(id=id, ko=ko, un=un, o=o, s=(sx, sy, sz), c=C))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s = '// 우주시설과 행성의 블록 자료 (sites.py 가 만든다). 상자 하나 = 6자 (92진수): x0 x1 z0 z1 4비트씩, 바닥 높이 8, 높이 8, 블록 번호\nexport const KEYS = '+json.dumps(''.join(CH93))+';\nexport const BLOCKS = '+json.dumps(['', '']+['minecraft:'+MAP.get(b, b) for b in PAL.values()])+';\n/** @type {any[]} */\nexport const SITES = '+json.dumps(D, ensure_ascii=False, separators=(',', ':'))+';\n'
    open(path, 'w', encoding='utf8', newline='\n').write(s); print('BESITES', len(D), 'boxes', tot, round(len(s)/1e6, 2), 'MB')
LOAD = 'scoreboard objectives add ms_hi dummy\n'
TICK = ['execute if score #sb ms_ct matches 1.. run function ms:site/tick', 'scoreboard players add #sc ms_ct 1', 'execute if score #sc ms_ct matches 20.. as @a at @s if dimension ms:space run function ms:site/near', 'execute if score #sc ms_ct matches 20.. run scoreboard players set #sc ms_ct 0']
RGB = dict(w='E8ECEC', l='8E8E86', g='3C4044', k='0C0E12', i='DCDCDC', s='A0A0A0', r='8E2222', b='2E3090', y='F0B014', G='4A5C24', c='147888', o='E06200', p='641E9C', m='AA30A0', L='CFE8E0', E='FFD890', W='D0E8F0', B='70B0E0', S='7E7E7E', A='888A88', D='505054', d='4C4C50', t='6C6E66', e='6C9A44', q='EDE8E0', n='866044', T='4E3424', O='A25426', P='D66890', v='50701C', a='7AAAFC', x='8040B0', z='F8D040')
def picture(a, path, W=420):      # 비스듬한 위에서 본 그림 (유리도 막힌 것으로)
    import bpy; m = np.pad(a > 1, 1); p = np.argwhere(a > 1); f = [m[tuple((p+1+np.array(d)).T)] for d in ((0, 1, 0), (0, 0, 1), (1, 0, 0))]; keep = ~(f[0] & f[1] & f[2]); p = p[keep]; f = [q[keep] for q in f]
    col = np.array([[0]*3]*2+[[int(RGB[c][i:i+2], 16) for i in (0, 2, 4)] for c in PAL])[a[tuple(p.T)]]/255*np.where(~f[0], 1., np.where(~f[1], .8, .6))[:, None]
    X, Y, Z = (p-np.array(a.shape)/2).T; u = (X-Z)*.866; w = Y-(X+Z)*.42; d = X+Z+Y; k = W/max(np.ptp(u), np.ptp(w))*.94; im = np.zeros((W, W, 4)); im[..., :3] = .06; im[..., 3] = 1; r = int(np.ceil(k*1.2)); U = ((u-(u.max()+u.min())/2)*k+W/2).astype(int); Q = ((w-(w.max()+w.min())/2)*k+W/2).astype(int); zb = np.full((W, W), -1e9)
    P_ = [(np.clip(U+i, 0, W-1), np.clip(Q+j, 0, W-1)) for i in range(r+1) for j in range(r+1)]
    for x, y in P_: np.maximum.at(zb, (y, x), d)
    for x, y in P_: ok = zb[y, x] == d; im[y[ok], x[ok], :3] = col[ok]
    os.makedirs(os.path.dirname(path), exist_ok=True); I = bpy.data.images.new('p', W, W); I.pixels = im.astype('f4').ravel(); I.file_format = 'PNG'; I.save(filepath=path)
if __name__ == '__main__' and '--' in sys.argv:
    dp, *r = sys.argv[sys.argv.index('--')+1:]
    if dp == 'bedrock': bedrock(os.path.abspath(r[0]))
    else: build(os.path.abspath(dp), set(r[1:]), os.path.abspath(r[0]) if r else None)
