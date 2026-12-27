# 블렌더 형상 -> 마인크래프트 모델 (복셀 없이 다각형 면 그대로). 각 면 = 자유 회전 평면 + 개별로 구운 텍스처
# blender -b --factory-startup --python export_mc.py -- <리소스팩 폴더> <meta.json>
import sys, os, json, shutil, zlib, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import model as M, textures as T, screens, equip
from hull import hull
rp, metaf = [os.path.abspath(a) for a in sys.argv[sys.argv.index('--')+1:][:2]]
NS = M.CFG['ns']; A = f'{rp}/assets/{NS}'; [shutil.rmtree(f'{A}/{d}', ignore_errors=True) for d in ('items', 'models', 'textures')]
for d in ('items', 'models/item', 'textures/item'): os.makedirs(f'{A}/{d}')
PAGE = 2048; FLIP = np.diag([-1., 1., -1.])          # 아이템 디스플레이가 Y축 180도 돌려 그리는 것을 상쇄
ALIAS = M.CFG['alias']
GLOW = {'sensor': 15, 'beam': 15, 'beam_y': 15, 'labels': 14, 'flame': 15, 'white_hot': 15, 'fire': 15}; FLAT = ('sensor', 'beam', 'beam_y', 'labels', 'flame', 'white_hot', 'fire')
def ppm(part): return 420 if part.startswith('ck_') else {'head': 120, 'rifle': 72, 'bazooka': 60, 'saber': 80, 'torso': 72, 'shield': 52}.get(part, 56)

# ---------- 도색: 많이 쓰인 장갑 색 3가지는 무채색(NEU)으로 굽고 틴트(1~3번)로 칠한다. 뼈대·관절·빛나는 색은 그대로 ----------
NEU = 230; NOPAINT = set(FLAT) | {'frame', 'dark', 'silver', 'black', 'console', 'console2', 'hose', 'labels', 'maroon'}
def _slots():
    from collections import Counter
    c = Counter(col for part in M.ORDER if part in M.PRIMS for col, _ in M.PRIMS[part] if col not in NOPAINT and not col[:1].isupper())
    return [k for k, _ in c.most_common(3)]
SLOTS = _slots()
def ptint(col): h = T.PAL[col]; return min(255, int(int(h[0:2], 16)*255/NEU)) << 16 | min(255, int(int(h[2:4], 16)*255/NEU)) << 8 | min(255, int(int(h[4:6], 16)*255/NEU)) | 0x070707
# ---------- 재질 ----------
NM = 512; rng0 = np.random.default_rng(93)
def smooth(sx, sy):
    f = np.fft.fft2(rng0.standard_normal((NM, NM))); fx = np.fft.fftfreq(NM)[None]; fy = np.fft.fftfreq(NM)[:, None]
    g = np.real(np.fft.ifft2(f*np.exp(-2*np.pi**2*((fx*sx)**2+(fy*sy)**2)))); return g/g.std()
BRUSH = .009*smooth(48, 48)      # 매끈한 도장: 픽셀 잡음·흠집·마모 없이 아주 넓은 명암만 (ms_export.py 와 같다)
L0 = np.array([.2, 1, -.7]); L0 /= np.linalg.norm(L0); L1 = np.array([-.2, 1, .7]); L1 /= np.linalg.norm(L1)
lit = lambda n: min(1, .4+.6*(max(0, n@L0)+max(0, n@L1)))
def shade(n):       # 게임은 법선을 6방향으로 뭉뚱그리므로 실제 경사와의 차이를 텍스처에 굽는다
    a = np.zeros(3); i = np.argmax(np.abs(n)); a[i] = np.sign(n[i]); return float(np.clip((lit(n)+.35)/(lit(a)+.35), .8, 1.22))
def paint(col, W, H, poly, sh, part):
    base = np.array([int(T.PAL[col][i:i+2], 16) for i in (0, 2, 4)], float); lum = base.mean()/255
    yy, xx = np.mgrid[0:H, 0:W]+.5; d = np.full((H, W), 1e9); n = len(poly); nx = np.zeros((H, W)); ny = np.zeros((H, W))
    for i in range(n):
        a, b = poly[i], poly[(i+1) % n]; e = b-a; l = np.hypot(*e)
        if l < 1e-6: continue
        di = (e[0]*(yy-a[1])-e[1]*(xx-a[0]))/l; k = di < d; d = np.where(k, di, d); nx = np.where(k, -e[1]/l, nx); ny = np.where(k, e[0]/l, ny)      # 가장 가까운 모서리와 그 안쪽 방향
    rect = (d > -.75).all(); fin = lambda img: np.dstack([np.clip(img, 0, 255), np.full((H, W), 255.)]) if rect else T.edge_pack(np.clip(img, 0, 255), d, nx, ny)      # 가장자리 선 숨기기 (textures.edge_pack)
    rng = np.random.default_rng(zlib.crc32(f'{col}{W}x{H}{np.round(poly).tolist()}'.encode()))
    if col in FLAT:
        v = np.ones((H, W)); v[d < 1.5] *= .82; img = base*v[..., None]
        if col != 'labels': img += np.clip(d/max(d.max(), 1), 0, 1)[..., None]*40
        return fin(img)
    ox, oy = rng.integers(0, NM, 2); ix = (np.arange(W)+ox) % NM; iy = (np.arange(H)+oy) % NM; g = np.ix_(iy, ix)
    v = (1+BRUSH[g])*sh*np.linspace(1.03, .955, H)[:, None]
    def line(h, p, a, b):
        dk, hi = (.68, 1.06) if lum > .35 else (.62, 1.25)      # 부드러운 홈: 가운데 어둡고 양옆으로 번진다
        for o, k in ((-1, min(1, (1+dk)/2*1.04)), (0, dk), (1, hi)):
            if h: v[min(max(p+o, 0), H-1), a:b] *= k
            else: v[a:b, min(max(p+o, 0), W-1)] *= k
    big = min(W, H) >= 22 and col not in ('dark', 'maroon', 'hose')
    if big:
        if W >= H*1.3 or (W >= H and rng.random() < .5):
            p = int(W*rng.uniform(.28, .72)); line(0, p, 0, H)
            if H > 40: q = int(H*rng.uniform(.3, .7)); line(1, q, *((0, p) if rng.random() < .5 else (p, W)))
        else:
            p = int(H*rng.uniform(.28, .72)); line(1, p, 0, W)
            if W > 40: q = int(W*rng.uniform(.3, .7)); line(0, q, *((0, p) if rng.random() < .5 else (p, H)))
        for x in (5, W-7):
            for y in (5, H-7):
                if d[y, x] > 4: v[y:y+2, x:x+2] *= .8; v[y, x] *= .9; v[min(y+2, H-1), x:x+2] *= 1.06
        if W > 46 and H > 34 and rng.random() < .55:      # 방열 슬릿
            x, y = int(rng.uniform(.12, .55)*W), int(rng.uniform(.15, .6)*H)
            if d[min(y+9, H-1), min(x+15, W-1)] > 4 and d[y, x] > 4:
                for k in range(3): v[y+4*k:y+4*k+2, x:x+15] *= .66; v[y+4*k+2, x:x+15] *= 1.06
    e1, e2 = (1.075, .93) if lum > .6 else (1.28, .9) if lum > .25 else (1.5, .95)
    if min(W, H) > 5: v *= 1+(e1-1)*np.exp(-(np.maximum(d, 0)/1.2)**2)+(e2-1)*np.exp(-((d-2.1)/.9)**2)      # 둥근 모서리
    img = (np.full(3, float(NEU)) if col in SLOTS else base)*v[..., None]      # 흠집·마모 없음
    if big and col == 'white' and W > 40 and H > 30 and rng.random() < .5:      # 작은 주의 마킹
        x, y = int(rng.uniform(.15, .6)*W), int(rng.uniform(.2, .75)*H); c = np.array([176, 52, 58.]) if rng.random() < .5 else np.array([96, 100, 108.])
        if d[y, x] > 5 and d[min(y+4, H-1), min(x+10, W-1)] > 4: img[y, x:x+10] = c; img[y+2, x:x+6] = c; img[y:y+3, x-3:x-1] = c
    return fin(img)

# ---------- 면 수집 ----------
def faces_of(part):
    pr = M.PRIMS[part]; data = []
    for k, (col, p) in enumerate(pr):
        bm = hull(np.asarray(p)); bm.normal_update(); fs = []
        for f in bm.faces: fs.append((np.array(f.normal), np.array([v.co[:] for v in f.verts])))
        bm.free(); data.append((col, fs, np.array([n for n, _ in fs]), np.array([n@v[0] for n, v in fs]), np.asarray(p).min(0), np.asarray(p).max(0)))
    out = []
    for k, (col, fs, *_ ) in enumerate(data):
        for n, v in fs:
            c = v.mean(0); pts = np.vstack([c, c+(v-c)*.97, c+(v-c)*.55, c+((v+np.roll(v, 1, 0))/2-c)*.97]); hid = np.zeros(len(pts), bool)
            for j, (_, _, N2, D2, lo, hi) in enumerate(data):
                if j == k or (v.min(0) > hi).any() or (v.max(0) < lo).any(): continue
                hid |= ((pts@N2.T-D2) < -1e-4).all(1)
            if hid.all(): continue
            # 가장 긴 변에 맞춘 축 (세로가 위쪽을 향하도록)
            e = np.roll(v, -1, 0)-v; best = None
            for d in e:
                l = np.linalg.norm(d)
                if l < 1e-5: continue
                u = d/l; w = np.cross(n, u); a = np.ptp(v@u)*np.ptp(v@w)
                if best is None or a < best[0]-1e-6: best = (a, u, w)
            _, u, w = best
            if abs(u[1]) > abs(w[1])+1e-6: u, w = w, -u
            if w[1] < -1e-6: u, w = -u, -w
            out.append((col, n, v, u, w, .0012*(k % 7)))
            if part == 'head' and col == 'sensor' and n[2] > .3:      # 눈: 가운데에 흰 심지를 얹어 안쪽에서 빛이 새어 나오는 느낌
                c = v.mean(0); out.append(('white_hot', n, c+(v-c)*.62, u, w, .012))
    return out

# ---------- 텍스처 페이지 채우기 ----------
pages = []; cache = {}; quads = {}; jobs = []
todo = [p for p in M.ORDER+M.SHOTS+M.COCKPIT if p not in ALIAS]
EQX = equip.prims(dict(id=M.MECH, h=22), {p: M.PRIMS[p] for p in M.ORDER if p in M.PRIMS})      # 추가 장비 (equip.py): <부품>_x, 부품과 같은 관절·중심·배율
for p_, q_ in EQX.items(): M.PRIMS[p_+'_x'] = q_; todo.insert(todo.index(p_)+1, p_+'_x')
for part in todo:
    r = ppm(part); quads[part] = []
    for col, n, v, u, w, off in faces_of(part):
        pu, pw = v@u, v@w; u0, w1 = pu.min(), pw.max(); wd, ht = np.ptp(pu), np.ptp(pw); poly = np.stack([pu-u0, w1-pw], 1)
        rect = len(v) == 4 and all(min(abs(x), abs(x-wd)) < 1e-4 and min(abs(y), abs(y-ht)) < 1e-4 for x, y in poly)
        s = min(r, (PAGE-4)/max(wd, ht)); Wp, Hp = max(2, int(np.ceil(wd*s))), max(2, int(np.ceil(ht*s)))
        if rect: qw, qh = wd, ht; pp = poly*[Wp/wd, Hp/ht]
        else: qw, qh = Wp/s, Hp/s; pp = poly*s
        area = np.sum(pp[:, 0]*np.roll(pp[:, 1], -1)-np.roll(pp[:, 0], -1)*pp[:, 1])
        if area < 0: pp = pp[::-1]
        sh = round(shade(n), 2) if not part.startswith('ck_') else round(float(np.clip(.82+.3*n[2]+.12*n[1], .6, 1.15)), 2)
        key = (col, Wp, Hp, tuple(np.round(pp).astype(int).ravel()), sh)
        ctr = u*(u0+qw/2)+w*(w1-qh/2)+n*(n@v[0]+off*(.02 if part.startswith('ck_') else 1))
        quads[part].append((key, ctr, np.stack([u, w, n], 1), qw, qh, GLOW.get(col, 12 if part.startswith('ck_') else 0)))
        if key not in cache: cache[key] = None; jobs.append((key, pp, part))
jobs.sort(key=lambda j: (-j[0][2], -j[0][1])); shelves = []
for key, pp, part in jobs:
    W, H = key[1]+2, key[2]+2
    for sh in shelves:
        if sh[2] >= H and sh[2] <= H*1.35+6 and sh[3]+W <= PAGE: break
    else:
        top = {}
        for q in shelves: top[q[0]] = max(top.get(q[0], 0), q[1]+q[2])
        pg = next((i for i in range(len(pages)) if top.get(i, 0)+H <= PAGE), None)
        if pg is None: pages.append(np.zeros((PAGE, PAGE, 4))); pg = len(pages)-1
        sh = [pg, top.get(pg, 0), H, 0]; shelves.append(sh)
    x, y = sh[3]+1, sh[1]+1; sh[3] += W; img = paint(key[0], key[1], key[2], pp, key[4], part)
    pages[sh[0]][y-1:y+key[2]+1, x-1:x+key[1]+1] = T.edge_pad(img); cache[key] = (sh[0], x, y)
for i, p in enumerate(pages): T.png(f'{A}/textures/item/p{i}.png', p)
screens.build(f'{A}/textures/item', M.CFG)

# ---------- 모델 쓰기 ----------
def euler(R):       # R = Rz*Ry*Rx
    y = np.arcsin(np.clip(-R[2, 0], -1, 1))
    if abs(R[2, 0]) < .99999: return np.degrees([np.arctan2(R[2, 1], R[2, 2]), y, np.arctan2(R[1, 0], R[0, 0])])
    return np.degrees([np.arctan2(-R[1, 2], R[1, 1]), y, 0])
rd = lambda a, k=4: [round(float(x), k)+0. for x in a]
def element(c, R, w, h, uv, tex, glow, tint=True):
    f = {'uv': rd(uv), 'texture': '#'+tex}
    if tint is not False: f['tintindex'] = 0 if tint is True else tint
    e = {'from': rd([c[0]-w/2, c[1]-h/2, c[2]]), 'to': rd([c[0]+w/2, c[1]+h/2, c[2]]), 'faces': {'south': f}}
    x, y, z = rd(euler(R), 3); e['rotation'] = {'origin': rd(c), 'x': x, 'y': y, 'z': z}
    if glow: e['light_emission'] = glow
    return e
meta = {}; total = 0; GUI = M.CFG['gui']
TINTS = [{'type': 'minecraft:custom_model_data', 'index': 0, 'default': 16777215}]+[{'type': 'minecraft:custom_model_data', 'index': i+1, 'default': ptint(c)} for i, c in enumerate(SLOTS)]      # 0: 표식, 1~3: 도색
HIDE = {'scale': [0, 0, 0]}; CQ = 8.; CKD = {'translation': [-8.96, 8.32, 11.52], 'scale': [2, 2, 2]}      # 좌표 한계 때문에 절반 크기로 저장 후 2배 표시
def save(part, els, extra=None):
    tx = sorted({f['texture'][1:] for e in els for f in e['faces'].values()})
    json.dump({'textures': {**{t: f'{NS}:item/{t}' for t in tx}, 'particle': f'{NS}:item/{tx[0]}'}, 'elements': els, **(extra or {})}, open(f'{A}/models/item/{part.lower()}.json', 'w'), separators=(',', ':'))
for part in todo:
    ck = part.startswith('ck_'); bx = part[:-2] if part.endswith('_x') else None; piv = np.zeros(3) if ck or (bx or part) not in M.J else np.array(M.J[bx or part][2], float)
    allp = np.concatenate([np.asarray(p) for _, p in M.PRIMS[bx or part]])-piv; mid = np.zeros(3) if ck else (allp.min(0)+allp.max(0))/2
    q = CQ if ck else min(23.5/max(abs((FLIP@(c-piv-mid))[i])+(w/2, h/2, 0)[i] for _, c, _, w, h, _ in quads[part]+quads.get((bx or part)+'_x', [])+(quads[bx] if bx else []) for i in range(3)), 64.)      # 장비가 있으면 둘 다 들어가는 배율
    els = []
    for key, c, R, w, h, gl in quads[part]:
        pg, x, y = cache[key]; F = np.eye(3) if ck else FLIP
        els.append(element(F@(c-piv-mid)*q+8, F@R, w*q, h*q, np.array([x, y, x+key[1], y+key[2]])*16/PAGE, f'p{pg}', gl, False if ck else (SLOTS.index(key[0])+1 if key[0] in SLOTS else 0)))
    for tex, c, R, w, h in M.PLANES.get(part, []): els.append(element(np.asarray(c)*q+8, R, w*q, h*q, [0, 0, 16, 16], tex, 15, False))
    extra = {}
    if ck:      # 손 위치 이동을 상쇄해 모델 중심을 카메라에 맞춘다
        extra['display'] = {k: dict(CKD) for k in ('firstperson_lefthand', 'firstperson_righthand')}
    else:
        if not bx: meta[part] = {'c': rd(mid, 5), 's': 16/q}
        if part in GUI:
            s = min(4., 1.12*16/(np.ptp(allp, axis=0).max()*q)); extra['display'] = {'gui': {'rotation': GUI[part], 'scale': [round(s, 3)]*3}, **{k: HIDE for k in ('firstperson_righthand', 'firstperson_lefthand', 'thirdperson_righthand', 'thirdperson_lefthand')}}
    save(part, els, extra); total += len(els)
    if not ck and not bx and part != 'shield':
        d_ = {'type': 'minecraft:model', 'model': f'{NS}:item/{part.lower()}', 'tints': TINTS}
        if part in EQX: d_ = {'type': 'minecraft:composite', 'models': [d_, {'type': 'minecraft:condition', 'property': 'minecraft:custom_model_data', 'index': 0, 'on_true': {'type': 'minecraft:model', 'model': f'{NS}:item/{part.lower()}_x', 'tints': TINTS}, 'on_false': {'type': 'minecraft:empty'}}]}
        json.dump({'model': d_}, open(f'{A}/items/{part.lower()}.json', 'w'))
    print('MC', part, 'faces', len(els))
for a, b in ALIAS.items(): meta[a] = meta[b]; shutil.copy(f'{A}/items/{b}.json', f'{A}/items/{a}.json')
# 무기별 메인 스크린 모델
for n in M.CFG['screen']['weapons']:
    c = M.con((0, .005, .017)); save('ck_scr_'+n, [element(c*CQ+8, M.rotm(-24, 0, 0), .63*CQ, .432*CQ, [0, 0, 16, 16], 'scr_'+n, 15, False)], {'display': {k: dict(CKD) for k in ('firstperson_lefthand', 'firstperson_righthand')}})
# 방패 아이템: 1인칭=조종석, 3인칭 손=숨김, 그 외=방패
m = lambda n: {'type': 'minecraft:model', 'model': f'{NS}:item/{n}'}
key = lambda k, a, b: {'type': 'minecraft:condition', 'property': 'minecraft:keybind_down', 'keybind': k, 'on_true': a, 'on_false': b}
left = m('ck_l_n')
for k, n in (('key.jump', 'ck_l_u'), ('key.right', 'ck_l_r'), ('key.left', 'ck_l_l'), ('key.back', 'ck_l_b'), ('key.forward', 'ck_l_f')): left = key(k, m(n), left)
screen = {'type': 'minecraft:select', 'property': 'minecraft:custom_model_data', 'index': 0, 'cases': [{'when': n, 'model': m('ck_scr_'+n)} for n in M.CFG['screen']['weapons'] if n != 'none'], 'fallback': m('ck_scr_none')}
json.dump({'hand_animation_on_swap': False, 'model': {'type': 'minecraft:select', 'property': 'minecraft:display_context', 'cases': [
    {'when': ['firstperson_lefthand', 'firstperson_righthand'], 'model': {'type': 'minecraft:composite', 'models': [m('ck_base'), screen, left, key('key.use', m('ck_r_p'), m('ck_r_n'))]}},
    {'when': ['thirdperson_lefthand', 'thirdperson_righthand'], 'model': {'type': 'minecraft:empty'}}],
    'fallback': {'type': 'minecraft:model', 'model': NS+':item/shield', 'tints': TINTS}}}, open(f'{A}/items/shield.json', 'w'))
meta['_hide'] = M.hide_table(); meta['_paint'] = {'slots': SLOTS, 'orig': [int(T.PAL[c], 16) for c in SLOTS], 'neu': NEU}
if EQX: meta['_eqp'] = sorted(EQX)
json.dump(meta, open(metaf, 'w')); print('MC', M.MECH, 'total faces', total, 'pages', len(pages), 'regions', len(jobs))
