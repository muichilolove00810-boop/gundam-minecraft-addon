# 218기 내보내기: blender -b --factory-startup --python ms_export.py -- <리소스팩> <메타 폴더> <uc|fc|...|common> [기체 id...]
# 면 모양만 회색 텍스처로 굽고 색은 아이템 틴트로 입힌다 -> 사각 패널 텍스처는 전 기체 공유(r0), 다각형 면은 세계관별 페이지
import sys, os, json, zlib, shutil, importlib, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import textures as T, frame, kit, mech_base as J_, classes as CLX, damage, equip
from hull import hull
from plates import plates
rp, metad, uni, *only = sys.argv[sys.argv.index('--')+1:]; rp = os.path.abspath(rp); A = f'{rp}/assets/ms'
PPM = (24, 50)      # 텍스처 밀도 (픽셀/m): 몸, 머리. (34, 72) 로 올리면 아이템 아틀라스가 16384 한도를 넘는다 (게임에서 재 본 값, game_test.py)
PAGE = 2048; FLIP = np.diag([-1., 1., -1.]); REACH = 16.; Q = 23.4/REACH      # 모든 파트: 중심 = 관절, 같은 배율
HEAD = {'l': 1.12, 'd': 1.4, 'f': 1.0}; BINS = [.82, .91, 1., 1.09, 1.18]
for d in ('items', 'models/item', 'textures/item'): os.makedirs(f'{A}/{d}', exist_ok=True)
# ---------- 질감 ----------
NM = 512; rng0 = np.random.default_rng(93)
def smooth(sx, sy):
    f = np.fft.fft2(rng0.standard_normal((NM, NM))); fx = np.fft.fftfreq(NM)[None]; fy = np.fft.fftfreq(NM)[:, None]
    g = np.real(np.fft.ifft2(f*np.exp(-2*np.pi**2*((fx*sx)**2+(fy*sy)**2)))); return g/g.std()
BRUSH = .009*smooth(48, 48)      # 매끈한 도장: 픽셀 잡음·흠집·마모 없이 아주 넓은 명암만
def paint(st, W, H, poly, seed):
    yy, xx = np.mgrid[0:H, 0:W]+.5; d = np.full((H, W), 1e9); n = len(poly); nx = np.zeros((H, W)); ny = np.zeros((H, W))
    for i in range(n):
        a, b = poly[i], poly[(i+1) % n]; e = b-a; l = np.hypot(*e)
        if l > 1e-6: di = (e[0]*(yy-a[1])-e[1]*(xx-a[0]))/l; k = di < d; d = np.where(k, di, d); nx = np.where(k, -e[1]/l, nx); ny = np.where(k, e[0]/l, ny)      # 가장 가까운 모서리와 그 안쪽 방향
    rect = (d > -.75).all(); fin = lambda g: np.dstack([np.repeat(g[..., None], 3, 2), np.full((H, W), 255.)]) if rect else T.edge_pack(np.repeat(g[..., None], 3, 2), d, nx, ny); rng = np.random.default_rng(zlib.crc32(seed.encode()))
    if st == 'f': v = .86+.14*np.clip(d/max(d.max(), 1), 0, 1); v[d < 1.2] *= .9; return fin(v*255)
    ox, oy = rng.integers(0, NM, 2); g = np.ix_((np.arange(H)+oy) % NM, (np.arange(W)+ox) % NM); lt = st == 'l'
    v = (1+BRUSH[g])*np.linspace(1.03, .955, H)[:, None]
    def line(h, p, a, b):
        dk, hi = (.76, 1.05) if lt else (.68, 1.1)      # 부드러운 홈: 가운데 어둡고 양옆으로 번진다
        for o, k in ((-1, (1+dk)/2*1.04), (0, dk), (1, hi)):
            k = min(k, 1) if o < 0 else k
            if h: v[min(max(p+o, 0), H-1), a:b] *= k
            else: v[a:b, min(max(p+o, 0), W-1)] *= k
    if min(W, H) >= 20:
        if W >= H*1.3 or (W >= H and rng.random() < .5):
            p = int(W*rng.uniform(.28, .72)); line(0, p, 0, H)
            if H > 36: line(1, int(H*rng.uniform(.3, .7)), *((0, p) if rng.random() < .5 else (p, W)))
        else:
            p = int(H*rng.uniform(.28, .72)); line(1, p, 0, W)
            if W > 36: line(0, int(W*rng.uniform(.3, .7)), *((0, p) if rng.random() < .5 else (p, H)))
        for x in (4, W-6):
            for y in (4, H-6):
                if d[y, x] > 3: v[y:y+2, x:x+2] *= .8; v[y, x] *= .9; v[min(y+2, H-1), x:x+2] *= 1.06
        if W > 40 and H > 30 and rng.random() < .28:
            x, y = int(rng.uniform(.12, .55)*W), int(rng.uniform(.15, .6)*H)
            if d[min(y+9, H-1), min(x+13, W-1)] > 4 and d[y, x] > 4:
                for k in range(3): v[y+4*k:y+4*k+2, x:x+13] *= .66; v[y+4*k+2, x:x+13] *= 1.06
        if W > 60 and H > 46 and rng.random() < .4:      # 정비 해치: 작은 홈 사각형 + 네 귀퉁이 나사
            w_, h_ = int(W*rng.uniform(.22, .32)), int(H*rng.uniform(.22, .32)); x, y = int(rng.uniform(.55, .9)*W)-w_, int(rng.uniform(.55, .9)*H)-h_
            if d[y, x] > 5 and d[y+h_, x+w_] > 5:
                for yy_ in (y, y+h_): v[yy_, x:x+w_+1] *= .8; v[min(yy_+1, H-1), x:x+w_+1] *= 1.04
                for xx_ in (x, x+w_): v[y:y+h_+1, xx_] *= .8; v[y:y+h_+1, min(xx_+1, W-1)] *= 1.04
                for xx_, yy_ in ((x+2, y+2), (x+w_-3, y+2), (x+2, y+h_-3), (x+w_-3, y+h_-3)): v[yy_:yy_+2, xx_:xx_+2] *= .85
    e1, e2 = (1.07, .92) if lt else (1.14, .95)
    if min(W, H) > 5: v *= 1+(e1-1)*np.exp(-(np.maximum(d, 0)/1.1)**2)+(e2-1)*np.exp(-((d-2.)/.9)**2)      # 둥근 모서리: 계단 없이 번지는 하이라이트
    return fin(np.clip(v/HEAD[st], 0, 1)*255)
def png(path, a):
    a = np.clip(a, 0, 255).astype(np.uint8); h, w, c = a.shape; raw = b''.join(b'\0'+a[i].tobytes() for i in range(h)); import struct
    ck = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n'+ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {1: 0, 2: 4, 3: 2, 4: 6}[c], 0, 0, 0))+ck(b'IDAT', zlib.compress(raw, 9))+ck(b'IEND', b''))
# ---------- 공유 사각 패널 ----------
SZ = [2, 3, 4, 6, 8, 11, 16, 22, 32, 44, 64, 90, 128, 180]; OFF = np.cumsum([0]+[s+2 for s in SZ]); BLK = 640
def snap(x): return int(np.argmin([abs(np.log(max(x, 1)/s)) for s in SZ]))
def rect_uv(st, i, j, var):      # 블록: l0~3 d0~3 f
    b = {'l': 0, 'd': 4}.get(st, 8)+(var % 4 if st != 'f' else 0); return (b % 3*BLK+OFF[i]+1, b//3*BLK+OFF[j]+1, SZ[i], SZ[j])
if uni == 'common':
    png(f'{A}/textures/item/dmg.png', damage.texture())
    g_ = (np.mgrid[0:32, 0:32]+.5)/16-1; r_ = np.clip(1-(g_[0]**2+g_[1]**2), 0, 1)**1.6; png(f'{A}/textures/item/glow.png', np.dstack([np.full((32, 32), 255.), r_*190]))
    pg = np.zeros((PAGE, PAGE, 4))
    for st in 'ldf':
        for var in range(4 if st != 'f' else 1):
            for i, W in enumerate(SZ):
                for j, H in enumerate(SZ):
                    x, y, *_ = rect_uv(st, i, j, var); pg[y-1:y+H+1, x-1:x+W+1] = T.edge_pad(paint(st, W, H, np.array([(0, 0), (W, 0), (W, H), (0, H)], float), f'{st}{W}x{H}{var}'))
    png(f'{A}/textures/item/r0.png', pg)
# ---------- 면 ----------
L0 = np.array([.2, 1, -.7]); L0 /= np.linalg.norm(L0); L1 = np.array([-.2, 1, .7]); L1 /= np.linalg.norm(L1)
lit = lambda n: min(1, .4+.6*(max(0, n@L0)+max(0, n@L1)))
def shade(n): a = np.zeros(3); i = np.argmax(np.abs(n)); a[i] = np.sign(n[i]); return int(np.argmin([abs((lit(n)+.35)/(lit(a)+.35)-b) for b in BINS]))
def probe(v):
    c = v.mean(0); m = (v+np.roll(v, 1, 0))/2; q1 = v*.25+np.roll(v, 1, 0)*.75; q3 = v*.75+np.roll(v, 1, 0)*.25; E = np.vstack([v, m, q1, q3])
    return np.vstack([c[None]]+[c+(E-c)*t for t in (.97, .8, .6, .4, .2)])
def faces_of(pr):
    data = []
    for col, p in pr:
        bm = hull(np.asarray(p)); bm.normal_update(); fs = [(np.array(f.normal), np.array([v.co[:] for v in f.verts])) for f in bm.faces]; bm.free()
        data.append((col, fs, np.array([n for n, _ in fs]), np.array([n@v[0] for n, v in fs]), np.asarray(p).min(0), np.asarray(p).max(0)))
    out = []
    for k, (col, fs, *_) in enumerate(data):
        vis = []; near = [d for j, d in enumerate(data) if j != k and (data[k][5] > d[4]).all() and (data[k][4] < d[5]).all()]
        for n, v in fs:
            pts = probe(v); hid = np.zeros(len(pts), bool)      # 면 위 여러 점이 모두 다른 모양 안에 있어야 버린다 (점이 적으면 일부만 가려진 면이 빠져 구멍이 보임)
            for _, _, N2, D2, lo, hi in near:
                if (v.min(0) > hi).any() or (v.max(0) < lo).any(): continue
                hid |= ((pts@N2.T-D2) < -1e-4).all(1)
                if hid.all(): break
            if not hid.all(): vis.append((n, v))
        if vis: out.append((col, fs, vis, .0012*(k % 7)))
    return out
def axes(n, v):
    e = np.roll(v, -1, 0)-v; best = None
    for d in e:
        l = np.linalg.norm(d)
        if l < 1e-5: continue
        u = d/l; w = np.cross(n, u); a = np.ptp(v@u)*np.ptp(v@w)
        if best is None or a < best[0]-1e-6: best = (a, u, w)
    _, u, w = best
    if abs(u[1]) > abs(w[1])+1e-6: u, w = w, -u
    if w[1] < -1e-6: u, w = -u, -w
    return u, w
def isbox(fs):
    if len(fs) != 6 or any(len(v) != 4 for _, v in fs): return False
    N = np.array([n for n, _ in fs]); g = np.abs(N@N.T); return bool(((g < 1e-3) | (g > .999)).all()) and all(abs((v[1]-v[0])@(v[2]-v[1])) < 1e-4 for _, v in fs)
def euler(R):
    y = np.arcsin(np.clip(-R[2, 0], -1, 1))
    if abs(R[2, 0]) < .99999: return np.degrees([np.arctan2(R[2, 1], R[2, 2]), y, np.arctan2(R[1, 0], R[0, 0])])
    return np.degrees([np.arctan2(-R[1, 2], R[1, 1]), y, 0])
rd = lambda a, k=3: [round(float(x), k)+0. for x in a]
# ---------- 다각형 모양 텍스처 ----------
shapes = {}      # key -> 자리
def region(st, wd, ht, poly, ppm):
    """poly: 0..1 정규 좌표(왼쪽 위 원점). (키, 좌우 뒤집힘)"""
    if len(poly) == 4 and all(min(x, 1-x) < 2e-3 and min(y, 1-y) < 2e-3 for x, y in poly): return ('R', st, snap(wd*ppm*1.25), snap(ht*ppm*1.25), zlib.crc32(f'{wd:.2f}{ht:.2f}'.encode()) % 4), False
    W, H = wd*ppm, ht*ppm
    if max(W, H) <= 44: W, H = SZ[snap(W)], SZ[snap(H)]; g = 16
    else: W, H = [max(2, int(round(x/2))*2) for x in (min(W, 400), min(H, 400))]; g = 64 if max(W, H) < 120 else 128
    def canon(p):
        q = [tuple(r) for r in np.round(p*g).astype(int)]; q = [r for i, r in enumerate(q) if r != q[i-1]]; i = q.index(min(q)); return tuple(q[i:]+q[:i])
    ar = lambda p: sum(p[i][0]*p[(i+1) % len(p)][1]-p[(i+1) % len(p)][0]*p[i][1] for i in range(len(p)))
    a = poly if ar(poly) > 0 else poly[::-1]; m = (a*[-1, 1]+[1, 0])[::-1]; ka, km = canon(a), canon(m); fl = km < ka; k = ('S', st, W, H, g, min(ka, km)); shapes.setdefault(k, None); return k, fl
def colour(pal, c): h = pal.get(c) or T.PAL[c]; return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float)
FLATN = {'sensor', 'beam', 'beam_y', 'labels', 'flame', 'white_hot', 'fire'}
class TL(list): pass      # 색 목록 + .info: 색마다 [팔레트 글자, 밝기 번호(0~9), 원래 색] 또는 원래 색(고정, 도색 안 함)
def export_part(name, pr, pal, piv, ppm):
    tints = TL(); tints.info = []; els = []
    def tint(c, sh):
        rgb = colour(pal, c); fl = c in FLATN or (len(c) == 1 and c.isupper()); st = 'f' if fl else 'l' if rgb.mean() > 88 else 'd'
        t = np.clip(rgb*HEAD[st]*(1 if fl else BINS[sh]), 0, 255).astype(int); t = int(t[0])<<16 | int(t[1])<<8 | int(t[2]) | 0x070707      # 아래 3비트는 셰이더 표식용 (7 = 표식 없음)
        if t not in tints: tints.append(t); tints.info.append(t if fl else [c, sh+5*(st == 'd'), t])
        return st, tints.index(t), 15 if fl else 0
    for col, fs, vis, off in faces_of(pr):
        if isbox(fs):
            n, v = max(vis, key=lambda t: abs(t[0][2])); u, w = axes(n, v); R = np.stack([u, w, n], 1); P = np.concatenate([q for _, q in fs])@R; lo, hi = P.min(0)-off, P.max(0)+off; F = {}; gl = 0
            for nn, _ in vis:
                a = nn@R; i = int(np.argmax(np.abs(a))); s = int(a[i] > 0); wd, ht = {0: (hi[2]-lo[2], hi[1]-lo[1]), 1: (hi[0]-lo[0], hi[2]-lo[2]), 2: (hi[0]-lo[0], hi[1]-lo[1])}[i]
                st, ti, gl = tint(col, shade(nn)); k, _ = region(st, wd, ht, np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float), ppm); F[(('west', 'east'), ('down', 'up'), ('north', 'south'))[i][s]] = (k, False, ti)
            els.append((R@((lo+hi)/2), R, hi-lo, F, gl)); continue
        for n, v in vis:
            u, w = axes(n, v); pu, pw = v@u, v@w; wd, ht = np.ptp(pu), np.ptp(pw)
            if wd < .012 or ht < .012: continue
            poly = np.stack([(pu-pu.min())/wd, (pw.max()-pw)/ht], 1); st, ti, gl = tint(col, shade(n)); k, fl = region(st, wd, ht, poly, ppm)
            els.append((u*(pu.min()+wd/2)+w*(pw.max()-ht/2)+n*(n@v[0]+off), np.stack([u, w, n], 1), np.array([wd, ht, 0]), {'south': (k, fl, ti)}, gl))
    if name == 'head':      # 눈: 가운데는 거의 흰 심지, 그 둘레는 눈 색, 바깥은 얼굴로 번지는 빛 (안쪽에서 새어 나오는 느낌)
        def glow(rgb):
            t = int(rgb[0])<<16 | int(rgb[1])<<8 | int(rgb[2]) | 0x070707
            if t not in tints: tints.append(t); tints.info.append(t)
            return tints.index(t)
        area = lambda v: np.linalg.norm(sum(np.cross(v[i], v[(i+1) % len(v)]) for i in range(len(v))))/2
        for col, fs, vis, off in faces_of(pr):
            if col not in ('E', 'Q'): continue      # Q: 평평한 눈 (빛 번짐을 작게)
            n, v = max(vis, key=lambda t: area(t[1])*max(t[0][2], 0))
            if n[2] < .3 or area(v) < .004: continue
            E = colour(pal, col); u, w = axes(n, v); c = v.mean(0); q = c+(v-c)*.62; pu, pw = q@u, q@w; wd, ht = np.ptp(pu), np.ptp(pw); R = np.stack([u, w, n], 1); at = lambda a_, b_, o_: u*a_+w*b_+n*(n@v[0]+off+o_)
            if min(wd, ht) > .012: k, fl = region('f', wd, ht, np.stack([(pu-pu.min())/wd, (pw.max()-pw)/ht], 1), ppm); els.append((at(pu.min()+wd/2, pw.max()-ht/2, .012), R, np.array([wd, ht, 0]), {'south': (k, fl, glow(E*.25+255*.75))}, 15))
            pu, pw = v@u, v@w; wd, ht = np.ptp(pu), np.ptp(pw); p_ = .2+.5*min(wd, ht) if col == 'E' else .05+.2*min(wd, ht); els.append((at(pu.min()+wd/2, pw.max()-ht/2, .03), R, np.array([wd+2*p_, ht+2*p_, 0]), {'south': (('G',), False, glow(E*.85+255*.15))}, 15))
    return tints, [(FLIP@(c-piv)*Q+8, euler(FLIP@R), s*Q, F, gl) for c, R, s, F, gl in els]
GUI = {'rifle': (0, -90, -35), 'saber': (0, -60, -45), 'bazooka': (0, -90, -35), 'funnel0': (0, 205, -35), 'torso': (12, 205, 0), 'head': (8, 205, 0), 'shield': (0, -60, -20), 'shot_rocket': (0, -60, -35)}
HIDE = {'scale': [0, 0, 0]}
def main():
    jobs = []; meta = {}; bad = []; global PAINT, PALS; PAINT = {}; PALS = {}; XP = {}; XR = {}
    if uni == 'common':
        kit.PRIMS.clear(); kit.common('P'); jobs.append(('', None, {k: list(v) for k, v in kit.PRIMS.items()}, {'P': 'FF6FC4'}))
        json.dump({'model': {'type': 'minecraft:empty'}}, open(f'{A}/items/void.json', 'w'))
    else:
        importlib.import_module('units.'+uni)
        from units import forms; US = list(frame.UNITS)+(forms.of(frame.UNITS))
        for u in US:
            if only and u['id'] not in only: continue
            try: pr, rec = frame.build(u)
            except Exception as e:
                import traceback; t = traceback.extract_tb(e.__traceback__); bad.append(u['id']); print('MSERR', u['id'], type(e).__name__, e, [f'{os.path.basename(x.filename)}:{x.lineno}:{x.colno}' for x in t[1:]]); continue
            jobs.append((u['id']+'/', u, pr, u['pal'])); XP[u['id']+'/'] = equip.prims(u, pr); PALS[u['id']] = {'pal': {k: v for k, v in u['pal'].items() if len(k) == 1}}; meta[u['id']] = dict(id=u['id'], ko=u['ko'], en=u['en'], h=u['h'], uni=uni, cls=CLX.SHIP if u.get('ship') else frame.BIGGER.get(u.get('form_of', u['id'])) or frame.cls_of(u['h']), mel=u['mel'], w=u['w'], rec=rec, beam=u['pal']['P'], parts={}, **({'fr': u['pal']['R']} if 'tall' in u else {}), **({'ship': 1} if u.get('ship') else {}), **{k: u[k] for k in ('form_of', 'form', 'back', 'tall', 'lift') if k in u})
            for i, (_, b) in enumerate(u.get('stage', ()), 1): sp, _r = frame.build({**u, 'build': b}); jobs.append((f"{u['id']}_{i}/", None, sp, u['pal'])); meta[u['id']].setdefault('stages', []).append([f"{u['id']}_{i}", _])
            assert all(p in J_.ORDER for p in pr), [p for p in pr if p not in J_.ORDER]
    if bad: raise SystemExit(1)
    res = []; dec = []
    if uni == 'sh': J_.J.update({k: (a, tuple(b), tuple(c)) for k, (a, b, c) in CLX.BUILTC[CLX.SHIP]['J'].items()})
    for pre, u, pr, pal in jobs:
        tot = 0; ext = {}
        for p, prims in pr.items():
            if pre and not (u and u.get('ship')) and os.environ.get('PLATES', '1') == '1': prims = plates(prims)      # 고급화: 덧댄 장갑판 (plates.py). 변신 중간 단계(u 없음)도 같이, 함선은 빼고
            piv = np.array(J_.J[p][2], float) if p in J_.J else np.zeros(3); P = np.concatenate([np.asarray(q) for _, q in prims])-piv
            if np.abs(P).max() > REACH: print('MSERR 범위 초과', pre, p, round(float(np.abs(P).max()), 1)); bad.append(pre); continue
            t, e = export_part(p, prims, pal, piv, 11 if u and u.get('ship') else PPM[p == 'head']/(1.6 if u and u['h'] > 34 else 1))
            while u and max(np.abs(np.concatenate([x[0]-x[2]/2-8, x[0]+x[2]/2-8])).max() for x in e) > 24:      # 기울어진 요소가 모델 한계(-16~32)를 넘으면 부품을 조금 줄인다
                prims = [(c, (np.asarray(q)-piv)*.96+piv) for c, q in prims]; t, e = export_part(p, prims, pal, piv, 11 if u and u.get('ship') else PPM[p == 'head']/(1.6 if u and u['h'] > 34 else 1))
            res.append((pre, u, p, t, e, float(np.ptp(P, axis=0).max()))); PAINT.setdefault(pre.rstrip('/'), {})[p] = t.info; tot += sum(len(x[3]) for x in e)
            if u and p in sum(damage.DEC, ()):      # 그을음과 금 (damage.py)
                D = damage.decals(prims, faces_of, axes, zlib.crc32((pre+p).encode()))
                if D: dec.append((pre, p, [(FLIP@(c-piv)*Q+8, euler(FLIP@R), s*Q, k) for c, R, s, k in D], list(CLX.STD).index(meta[u['id']]['cls']) if meta[u['id']]['cls'] in CLX.STD else len(CLX.STD))); meta[u['id']].setdefault('dec', []).append(p)
            if u: meta[u['id']]['parts'][p] = t; R_ = float(np.linalg.norm(P, axis=1).max()); meta[u['id']].setdefault('ext', {})[p] = [P.min(0).round(2).tolist(), P.max(0).round(2).tolist()]
        for p, prims in XP.get(pre, {}).items():      # 추가 장비 (equip.py): 같은 관절 기준의 장비만 담은 모델
            piv = np.array(J_.J[p][2], float); P = np.concatenate([np.asarray(q) for _, q in prims])-piv
            if np.abs(P).max() > REACH: prims = [(c, (np.asarray(q)-piv)*min(1, REACH*.98/np.abs(P).max())+piv) for c, q in prims]
            t, e = export_part(p, prims, pal, piv, PPM[0]/(1.6 if u['h'] > 34 else 1))
            while max(np.abs(np.concatenate([x[0]-x[2]/2-8, x[0]+x[2]/2-8])).max() for x in e) > 24: prims = [(c, (np.asarray(q)-piv)*.96+piv) for c, q in prims]; t, e = export_part(p, prims, pal, piv, PPM[0]/(1.6 if u['h'] > 34 else 1))
            ci = list(CLX.STD).index(meta[u['id']]['cls']) if meta[u['id']]['cls'] in CLX.STD else len(CLX.STD); code = ci*30+J_.ORDER.index(p)
            t = TL([(c & ~0x070707) | (code & 7) << 16 | (code >> 3 & 7) << 8 | code >> 6 for c in t]); t.info = []      # 조종석 시점 숨김 표식을 미리 (도색하지 않는 색)
            XR[(pre, p)] = t; res.append((pre, None, p+'_x', t, e, 0.)); meta[u['id']].setdefault('eqp', []).append(p)
        print('MS', pre, 'elements', sum(len(r[4]) for r in res if r[0] == pre), 'faces', tot)
    if bad: raise SystemExit(1)
    # 모양 텍스처 배치 -> 페이지
    live = {k for r in res for x in r[4] for k, fl, ti in x[3].values()}; [shapes.pop(k) for k in list(shapes) if k not in live]      # 줄이면서 버린 모양 빼기
    ks = sorted(shapes, key=lambda k: (-k[3], -k[2], str(k))); shelves = []; used = [0]
    for k in ks:
        W, H = k[2]+2, k[3]+2
        sh = next((s for s in shelves if s[2] >= H and s[2] <= H*1.25+4 and s[3]+W <= PAGE), None)
        if sh is None:
            pg = next((i for i in range(len(used)) if used[i]+H <= PAGE), None)
            if pg is None: used.append(0); pg = len(used)-1
            sh = [pg, used[pg], H, 0]; used[pg] += H; shelves.append(sh)
        shapes[k] = (sh[0], sh[3]+1, sh[1]+1); sh[3] += W
    hs = [min(PAGE, -(-x//64)*64) for x in used]; pages = [np.zeros((h, PAGE, 4)) for h in hs]
    for k in ks: pg, x, y = shapes[k]; pages[pg][y-1:y+k[3]+1, x-1:x+k[2]+1] = T.edge_pad(paint(k[1], k[2], k[3], np.array(k[5], float)/k[4]*[k[2], k[3]], str(k)))
    for i, p in enumerate(pages):
        if ks: png(f'{A}/textures/item/{uni}{i}.png', p)
    def uv(k, fl):
        if k[0] == 'G': return 'glow', [0, 0, 16, 16]
        if k[0] == 'R': x, y, w, h = rect_uv(*k[1:]); t, HH = 'r0', PAGE
        else: pg, x, y = shapes[k]; w, h = k[2], k[3]; t, HH = f'{uni}{pg}', hs[pg]
        a = rd([x*16/PAGE, y*16/HH, (x+w)*16/PAGE, (y+h)*16/HH], 4); return t, [a[2], a[1], a[0], a[3]] if fl else a
    for pre in {r[0] for r in res}:
        for d in ('items', 'models/item'): os.makedirs(f'{A}/{d}/{pre}', exist_ok=True)
    for pre, u, p, tints, els, size in res:
        tx = set(); out = []
        for c, e, s, F, gl in els:
            fc = {}
            for side, (k, fl, ti) in F.items(): t, q = uv(k, fl); tx.add(t); fc[side] = {'uv': q, 'texture': '#'+t, 'tintindex': ti}
            o = {'from': rd(c-s/2, 4), 'to': rd(c+s/2, 4), 'rotation': {'origin': rd(c, 4), 'x': round(float(e[0]), 3)+0., 'y': round(float(e[1]), 3)+0., 'z': round(float(e[2]), 3)+0.}, 'faces': fc}
            if gl: o['light_emission'] = gl
            out.append(o)
        tx = sorted(tx); mdl = {'textures': {**{t: f'ms:item/{t}' for t in tx}, 'particle': f'ms:item/{tx[0]}'}, 'elements': out}
        if p in GUI: s = min(4., 17./(size*Q)); mdl['display'] = {'gui': {'rotation': GUI[p], 'scale': [round(s, 3)]*3}, **{k: HIDE for k in ('firstperson_righthand', 'firstperson_lefthand', 'thirdperson_righthand', 'thirdperson_lefthand')}}
        n = pre+p.lower(); json.dump(mdl, open(f'{A}/models/item/{n}.json', 'w'), separators=(',', ':'))
        d_ = {'type': 'minecraft:model', 'model': f'ms:item/{n}', 'tints': [{'type': 'minecraft:custom_model_data', 'index': i, 'default': t} for i, t in enumerate(tints)]}
        if (pre, p) in XR: d_ = equip.item_def(d_, f'ms:item/{n}_x', XR[(pre, p)], len(tints))
        if not p.endswith('_x'): json.dump({'model': d_}, open(f'{A}/items/{n}.json', 'w'), separators=(',', ':'))
    for pre, p, D, ci in dec:
        code = ci*30+J_.ORDER.index(p); E_ = []      # 색 아래 3비트: 조종석 시점에서 숨기는 표식 (classes.order 순서 = 셰이더 표)
        for c, e, s, k in D: x, y = k % 2*8, k//2*8; E_.append({'from': rd(c-s/2, 4), 'to': rd(c+s/2, 4), 'rotation': {'origin': rd(c, 4), 'x': round(float(e[0]), 3)+0., 'y': round(float(e[1]), 3)+0., 'z': round(float(e[2]), 3)+0.}, 'faces': {'south': {'uv': [x+.06, y+.06, x+7.94, y+7.94], 'texture': '#d', 'tintindex': 0}}})
        n = f'{pre}d_{p.lower()}'; json.dump({'textures': {'d': 'ms:item/dmg', 'particle': 'ms:item/dmg'}, 'elements': E_}, open(f'{A}/models/item/{n}.json', 'w'), separators=(',', ':'))
        json.dump({'model': {'type': 'minecraft:model', 'model': f'ms:item/{n}', 'tints': [{'type': 'minecraft:custom_model_data', 'index': 0, 'default': 0xF8F8F8 | (code & 7) << 16 | (code >> 3 & 7) << 8 | code >> 6}]}}, open(f'{A}/items/{n}.json', 'w'), separators=(',', ':'))
    m = lambda n: {'type': 'minecraft:model', 'model': n}
    key = lambda k, a, b: {'type': 'minecraft:condition', 'property': 'minecraft:keybind_down', 'keybind': k, 'on_true': a, 'on_false': b}
    left = m('ms:item/ck_l_n')
    for k, n in (('key.jump', 'ck_l_u'), ('key.right', 'ck_l_r'), ('key.left', 'ck_l_l'), ('key.back', 'ck_l_b'), ('key.forward', 'ck_l_f')): left = key(k, m('ms:item/'+n), left)
    scr = {'type': 'minecraft:select', 'property': 'minecraft:custom_model_data', 'index': 0, 'cases': [{'when': n, 'model': m('ms:item/ck_scr_'+n)} for n in ('saber', 'rifle', 'bazooka', 'funnel', 'vulcan', 'ntd')], 'fallback': m('ms:item/ck_scr_none')}
    ck = {'type': 'minecraft:composite', 'models': [m('ms:item/ck_base'), scr, left, key('key.use', m('ms:item/ck_r_p'), m('ms:item/ck_r_n'))]}
    for pre, u, pr, pal in jobs:      # 조종석 아이템: 1인칭 = 조종석, 화면 = 방패(없으면 머리)
        if not u: continue
        p = 'shield' if 'shield' in pr else 'head'; fb = json.load(open(f'{A}/items/{pre}{p}.json'))['model']
        json.dump({'hand_animation_on_swap': False, 'model': {'type': 'minecraft:select', 'property': 'minecraft:display_context', 'cases': [{'when': ['firstperson_lefthand', 'firstperson_righthand'], 'model': ck}, {'when': ['thirdperson_lefthand', 'thirdperson_righthand'], 'model': {'type': 'minecraft:empty'}}], 'fallback': fb}}, open(f'{A}/items/{pre}cockpit.json', 'w'), separators=(',', ':'))
    if uni == 'common':      # 사이코 필드 방어막 (psycho.py): 삼각형 80개로 된 구. 안팎에서 다 보인다
        import psycho
        S_ = 256; yy, xx = np.mgrid[0:S_, 0:S_]+.5; e_ = np.minimum((S_-yy)*.87, np.minimum(xx-(S_-yy)/2, S_-xx-(S_-yy)/2)*.87); al = np.where(e_ < 0, 0, 12+34*np.exp(-e_/14)+110*np.exp(-(e_/1.7)**2)); png(f'{A}/textures/item/field.png', np.dstack([205+50*np.exp(-np.maximum(e_, 0)/6), np.clip(al, 0, 200)]))
        el = []
        for c, R, (a_, b_) in psycho.model():
            c, a_, b_ = c*16+8, a_*16, b_*16; e = euler(R); el.append({'from': rd(c-[a_/2, b_/2, 0], 4), 'to': rd(c+[a_/2, b_/2, 0], 4), 'rotation': {'origin': rd(c, 4), 'x': round(float(e[0]), 3)+0., 'y': round(float(e[1]), 3)+0., 'z': round(float(e[2]), 3)+0.}, 'light_emission': 15, 'faces': {s_: {'uv': uv_, 'texture': '#f', 'tintindex': 0} for s_, uv_ in (('south', [0, 0, 16, 16]), ('north', [16, 0, 0, 16]))}})
        json.dump({'textures': {'f': 'ms:item/field', 'particle': 'ms:item/field'}, 'elements': el}, open(f'{A}/models/item/field.json', 'w'), separators=(',', ':')); json.dump({'model': {'type': 'minecraft:model', 'model': 'ms:item/field', 'tints': [{'type': 'minecraft:custom_model_data', 'index': 0, 'default': 0xFF6E8A}]}}, open(f'{A}/items/field.json', 'w'))
    if uni == 'common':      # 조종석 모델은 nu 것을 쓰고 화면만 공용으로
        import screens, glob
        screens.build(f'{A}/textures/item', {'screen': dict(code='HEAVY FRAME', name='HEAVY FRAME', org='PILOT SYSTEM', mark='H.F.', colors=((24, 40, 78), (170, 226, 255), (92, 150, 220)), weapons={'none': 'STANDBY', 'saber': 'MELEE WEAPON', 'rifle': 'MAIN WEAPON', 'bazooka': 'HEAVY WEAPON', 'funnel': 'SPECIAL WEAPON', 'vulcan': 'SUB WEAPON'}), 'id': 'ms', 'code': 'H.F.', 'name': 'HF', 'ntd': 1})
        for fp in glob.glob(f'{rp}/assets/nu/models/item/ck_*.json'):
            s = open(fp).read().replace('nu:item/scr_', 'ms:item/scr_'); open(f'{A}/models/item/{os.path.basename(fp)}', 'w').write(s)
        s = open(f'{A}/models/item/ck_scr_none.json').read(); open(f'{A}/models/item/ck_scr_ntd.json', 'w').write(s.replace('scr_none', 'scr_ntd'))
    os.makedirs(metad, exist_ok=True); json.dump({k: v for k, v in meta.items() if 'form_of' not in v}, open(f'{metad}/{uni}.json', 'w'), ensure_ascii=False); fm = {k: v for k, v in meta.items() if 'form_of' in v}
    if fm: json.dump(fm, open(f'{metad}/_forms_{uni}.json', 'w'), ensure_ascii=False)
    if uni != 'common': json.dump({'pal': {k: v['pal'] for k, v in PALS.items()}, 'models': PAINT}, open(f'{metad}/_paint_{uni}.json', 'w'), separators=(',', ':'))      # 도색 (ms_engine.py paint)
    print('MSDONE', uni, 'units', len(meta), 'shapes', len(ks), 'px', sum(h*PAGE for h in hs)//1000, 'k')
main()
