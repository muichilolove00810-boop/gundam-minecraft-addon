# 조종석 모니터 느낌의 화면 덮개: blender -b --python display.py -- <리소스팩>  -> assets/nu/textures/misc/display.png, boot0~3.png
# 보조손의 조종석 아이템 equippable.camera_overlay 로 1인칭일 때만 보인다
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from screens import Cv; from textures import png
rp = sys.argv[sys.argv.index('--')+1]; out = f'{rp}/assets/nu/textures/misc'; os.makedirs(out, exist_ok=True); W, H = 1280, 720; CY, WH, RD = (120, 225, 245), (225, 245, 255), (255, 84, 96); yy, xx = np.mgrid[0:H, 0:W]
def over(a, c, al):      # 아래 그림 a 위에 색 c 를 알파 al(0~1) 로 얹는다
    al = np.broadcast_to(np.asarray(al, float), (H, W))[..., None]; b = a[..., 3:]/255; o = al+b*(1-al); a[..., :3] = np.where(o > 0, (np.array(c, float)*al+a[..., :3]*b*(1-al))/np.maximum(o, 1e-6), 0); a[..., 3:] = o*255
def base():
    a = np.zeros((H, W, 4)); u, v = (xx-W/2)/(W/2), (yy-H/2)/(H/2); over(a, (70, 170, 200), .045); over(a, (4, 12, 22), np.clip((np.hypot(u, v)-.72)*.75, 0, .5)); over(a, (0, 8, 16), np.where(yy % 4 < 1, .13, 0)); over(a, (150, 230, 255), np.where(yy % 4 == 2, .025, 0)); over(a, (0, 10, 18), np.where(xx % 4 == 0, .035, 0))
    for s in (-1, 1):      # 전천주위 모니터의 패널 이음매 (가장자리로 휜 선)
        d = np.abs(xx-(W/2+s*W*(.27+.035*(yy/H-.5)**2*4))); over(a, (4, 10, 18), np.clip(1.6-d*.7, 0, .62)); over(a, CY, np.where((d >= 2) & (d < 3), .16, 0))
    d = np.abs(yy-(H*.115+H*.03*u*u)); over(a, (4, 10, 18), np.clip(1.5-d*.7, 0, .55)); over(a, CY, np.where((d >= 2) & (d < 3), .14, 0))
    r = 46; qx, qy = np.maximum(np.abs(xx-W/2+.5)-(W/2-14-r), 0), np.maximum(np.abs(yy-H/2+.5)-(H/2-12-r), 0); e = np.hypot(qx, qy)-r; over(a, (16, 20, 28), np.clip(e+.5, 0, 1)); over(a, CY, np.clip(1.4-np.abs(e+3), 0, 1)*.4)      # 모니터 테두리
    return a
def marks(a):
    c = Cv(W, H, (0, 0, 0), 0); cx, cy = W//2, H//2; L = lambda x, y, w, h, k=CY: c.box(x, y, w, h, k)
    for s in (-1, 1):
        for t in (-1, 1): x, y = cx+s*170, cy+t*100; L(min(x, x-s*34), y-1, 34, 2); L(x-1, min(y, y-t*22), 2, 22)
        for k in range(-6, 7): L(cx+s*330-(0 if s > 0 else (22 if k % 3 == 0 else 12)), cy+k*24, 22 if k % 3 == 0 else 12, 1)
        L(cx+s*24-(0 if s > 0 else 26), cy-1, 26, 2, WH)
    L(cx-1, cy+14, 2, 14, WH); L(cx-1, cy-28, 2, 14, WH)
    for k in range(-12, 13): L(cx+k*20, 58, 1, 14 if k % 3 == 0 else 7)
    L(cx-4, 76, 9, 2, WH); c.text(60, 44, 'MAIN MONITOR', CY, 2); c.text(60, 64, 'CAM-01 / LINK OK', WH); c.text(W-60-8*12, 44, 'REC', RD, 2); L(W-60-8*12-20, 46, 10, 10, RD); c.text(W-60-16*6, 64, 'PANORAMIC VIEW', WH)
    over(a, (0, 0, 0), 0); m = c.a[..., 3] > 0; col = c.a[..., :3]
    for k in {tuple(x) for x in np.unique(col[m], axis=0)}: over(a, k, np.where(m & (col == k).all(-1), .55, 0))
    return a
png(f'{out}/display.png', np.clip(marks(base()), 0, 255)); rng = np.random.default_rng(3)
for i in range(4):      # 켜지는 과정: 암전 -> 가로선 -> 잡음 -> 밝은 화면
    a = np.zeros((H, W, 4)); d = np.abs(yy-H/2)
    if i == 0: over(a, (2, 4, 8), 1.); over(a, CY, np.exp(-(d/1.6)**2)*np.clip(1.1-np.abs(xx-W/2)/(W*.18), 0, 1))
    if i == 1: over(a, (2, 4, 8), np.clip((d-H*.09)/6, 0, 1)); over(a, CY, .35*(d < H*.09)); over(a, WH, np.exp(-((d-H*.09)/3)**2)*.9)
    if i == 2: n = np.repeat(np.repeat(rng.random((H//4, W//4)), 4, 0), 4, 1); over(a, (4, 14, 24), .55); over(a, CY, np.where(n > .72, (n-.72)*1.6, 0)); over(a, (2, 4, 8), np.clip((d-H*.42)/8, 0, 1)); over(a, WH, np.where(np.abs(yy-H*.63) < 9, .3, 0))
    if i == 3: a = marks(base()); over(a, (170, 235, 255), .3); over(a, WH, np.where(yy % 90 < 3, .2, 0))
    png(f'{out}/boot{i}.png', np.clip(a, 0, 255))
# NT-D: 켜지는 순간의 전체 화면(ntd_full)과 유지되는 자홍색 화면 틀(ntd)
import ntd
n = ntd.draw(960, 675, .2, 1); fw, fh = 700, 492; pic = n[np.linspace(0, 674, fh).astype(int)][:, np.linspace(0, 959, fw).astype(int)]; x0, y0 = (W-fw)//2, (H-fh)//2-14
def arcs(a, k=1.):
    for s in (-1, 1):
        X = np.abs(xx-W/2) if s else 0; m = (xx-W/2)*s > 0
        for o, c in ((0, (255, 60, 150)), (26, (190, 70, 230))):
            P = [(372+o, 96-o*.6), (470+o, 104-o*.6), (500+o, 128-o*.6), (590, 150-o*.5), (618, 178-o*.5), (640, 196)]
            for (u0, v0), (u1, v1) in zip(P, P[1:]): d = np.array([u1-u0, v1-v0], float); u = np.clip(((X-u0)*d[0]+(yy-v0)*d[1])/(d@d), 0, 1); over(a, c, np.clip(1.8-np.hypot(X-u0-u*d[0], yy-v0-u*d[1]), 0, 1)*m*.75*k)
    return a
a = marks(base()); al = a[..., 3].copy(); g = a[..., :3].max(-1); hot = np.array([255, 70, 190.]); a[..., :3] = np.where((g > 60)[..., None], hot*(g/255)[..., None], a[..., :3]*[1.4, .5, .9]); over(a, (255, 20, 120), .035+np.clip((np.hypot((xx-W/2)/(W/2), (yy-H/2)/(H/2))-.8)*.55, 0, .3)); png(f'{out}/ntd.png', np.clip(arcs(a), 0, 255))
a = np.zeros((H, W, 4)); over(a, (6, 0, 6), .55); arcs(a); a[y0-7:y0+fh+7, x0-7:x0+fw+7] = (150, 150, 156, 255); a[y0-4:y0+fh+4, x0-4:x0+fw+4] = (30, 30, 34, 255); a[y0:y0+fh, x0:x0+fw, :3] = pic; a[y0:y0+fh, x0:x0+fw, 3] = 245; png(f'{out}/ntd_full.png', np.clip(a, 0, 255))
print('DISPLAY ok')
