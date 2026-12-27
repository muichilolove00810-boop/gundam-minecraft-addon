# 베드락 애드온용 기체 자산: 자바 리소스팩의 모델(JSON)을 읽어 지오메트리(.geo.json) + 색을 입힌 텍스처 + 자세 애니메이션으로 바꾼다
# MECH=nu|sazabi  blender -b --factory-startup --python bedrock_export.py -- <출력 RP> <중간 폴더> nu|sazabi    (nu 는 탄과 조종석까지)
# MECH=base       blender -b --factory-startup --python bedrock_export.py -- <출력 RP> <중간 폴더> zeta rx78 ...  (전용 골격 mx_ 기체는 한 번에 하나만)
# 좌표: 저자(x 왼쪽, y 위, z 앞) -> 베드락 파일(x, y, -z)*16. 회전: 저자 (x, y, z) -> 파일 (x, -y, -z), 적용 순서 Z*Y*X 는 같다
import sys, os, json, glob, struct, zlib, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
rp, tmp, *ids = sys.argv[sys.argv.index('--')+1:]; rp, tmp = os.path.abspath(rp), os.path.abspath(tmp); A = os.path.abspath(HERE+'/../nu_gundam_resourcepack/assets')
import model as M, classes as CLX, bpy, stats, transform as TR, damage, drone, equip
FLIP = np.diag([-1., 1., -1.]); TEX = 512 if M.MECH == 'base' else 1024      # 기체 하나의 텍스처 한 변 (모바일 한도 안)
rd = lambda a, k=3: [round(float(x), k)+0. for x in a]
def write(p, d): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf8', newline='\n').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
IMG = {}
def image(ns, n):
    if (ns, n) not in IMG:
        i = bpy.data.images.load(f'{A}/{ns}/textures/item/{n}.png'); i.colorspace_settings.name = 'Non-Color'; w, h = i.size; a = np.empty(w*h*4, 'f4'); i.pixels.foreach_get(a); IMG[ns, n] = np.round(a.reshape(h, w, 4)[::-1]*255).astype('u1'); bpy.data.images.remove(i); mc = f'{A}/{ns}/textures/item/{n}.png.mcmeta'
        if os.path.exists(mc): IMG[ns, n] = IMG[ns, n][:json.load(open(mc))['animation'].get('height', w)]      # 움직이는 그림은 첫 장만
        if n == 'dmg': a = IMG[ns, n].astype('f4').reshape(64, 4, 64, 4, 4); q = a[..., 3:]; IMG[ns, n] = np.round(np.concatenate([(a[..., :3]*q).sum((1, 3))/np.maximum(q.sum((1, 3)), 1), q.mean((1, 3))], 2)).astype('u1')      # 그을음과 금은 작게
    return IMG[ns, n]
def png(path, a):
    h, w, _ = a.shape; raw = b''.join(b'\0'+a[i].tobytes() for i in range(h)); ck = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d)); os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n'+ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))+ck(b'IDAT', zlib.compress(raw, 9))+ck(b'IEND', b''))
def euler(R):
    y = np.arcsin(np.clip(-R[2, 0], -1, 1))
    if abs(R[2, 0]) < .99999: return np.degrees([np.arctan2(R[2, 1], R[2, 2]), y, np.arctan2(R[1, 0], R[0, 0])])
    return np.degrees([np.arctan2(-R[1, 2], R[1, 1]), y, 0])
# ---------- 모델 ----------
def faces(ns, path):
    """자바 모델 -> [(중심, 크기, 회전, {면: (텍스처, 픽셀 사각형, 좌우 뒤집힘, 색 번호)}, 발광)]"""
    d = json.load(open(path)); tx = d['textures']; out = []
    for e in d['elements']:
        if 'south' in e['faces'] and e['faces']['south']['texture'] == '#glow': continue      # 번지는 빛은 반투명이라 자바에서만
        fr, to = np.array(e['from'], float), np.array(e['to'], float); r = e.get('rotation', {}); F = {}
        for s, f in e['faces'].items():
            t = tx[f['texture'][1:]]; tn, tp = t.split(':item/'); h, w = image(tn, tp).shape[:2]; u0, v0, u1, v1 = f['uv']; fl = u1 < u0; u0, u1 = sorted((u0, u1)); q = [round(u0*w/16), round(v0*h/16), round(u1*w/16), round(v1*h/16)]
            F[s] = ((tn, tp), (q[0], q[1], max(q[2], q[0]+1), max(q[3], q[1]+1)), fl, f.get('tintindex'))
        out.append(((fr+to)/2, to-fr, (r.get('x', 0), r.get('y', 0), r.get('z', 0)), F, bool(e.get('light_emission'))))
    return out
class Atlas:      # 면마다 색을 곱해 구운 조각을 한 장에 모은다. 넘치면 전체를 줄인다
    def __init__(s): s.k = {}
    def add(s, t, q, col): return s.k.setdefault((t, q, col), len(s.k))
    def build(s, path, soft=False):
        ks = list(s.k); f = 1.
        while True:
            sz = [(max(1, round((q[2]-q[0])*f)), max(1, round((q[3]-q[1])*f))) for _, q, _ in ks]; x = y = row = 0; pos = [0]*len(ks); ok = True
            for i in sorted(range(len(ks)), key=lambda i: (-sz[i][1], -sz[i][0])):
                w, h = sz[i][0]+2, sz[i][1]+2
                if x+w > TEX: x = 0; y += row; row = 0
                if y+h > TEX or w > TEX: ok = False; break
                pos[i] = (x+1, y+1); x += w; row = max(row, h)
            if ok: break
            f *= .94
        im = np.zeros((TEX, TEX, 4), 'u1'); uv = []
        for (t, q, col), (w, h), (x, y) in zip(ks, sz, pos):
            a = image(*t)[q[1]:q[3], q[0]:q[2]].astype('f4'); H, W = a.shape[:2]
            if (H, W) != (h, w):      # 넓이 평균으로 줄이기 (투명 부분의 색은 빼고)
                yi = np.minimum((np.arange(H)*h/H).astype(int), h-1); xi = np.minimum((np.arange(W)*w/W).astype(int), w-1); al = a[..., 3:]/255; acc = np.zeros((h, w, 4)); n = np.zeros((h, w, 1)); np.add.at(acc, (yi[:, None], xi[None]), np.concatenate([a[..., :3]*al, al], 2)); np.add.at(n, (yi[:, None], xi[None]), 1); a = np.concatenate([acc[..., :3]/np.maximum(acc[..., 3:], 1e-6), (acc[..., 3:]/np.maximum(n, 1)*255. if soft else (acc[..., 3:]/np.maximum(n, 1) > .35)*255.)], 2)
            a[..., :3] *= np.array([col>>16 & 255, col>>8 & 255, col & 255])/255; im[y-1:y+h+1, x-1:x+w+1] = np.pad(np.clip(a, 0, 255), ((1, 1), (1, 1), (0, 0)), 'edge').astype('u1'); uv.append((x, y, w, h))
        png(path, im); return uv, f
def geometry(name, bones, path, tex, K, bounds=None, soft=False, glow=True):
    """bones: [(이름, 부모, 관절(저자 m), 모델 경로 정보)]"""
    at = Atlas(); cubes = {}
    for b, par, jt, src in bones:
        if not src: continue
        ns, mp, tints, c, s = src
        for e, size, rot, F, gl in faces(ns, mp):
            ctr = (FLIP@((e-8)*s/16)+c)*K+jt; sz = size*s/16*K*16      # 저자 좌표(m) 중심, 픽셀 크기
            p = np.array([ctr[0], ctr[1], -ctr[2]])*16; u = {}
            for sd, (t, q, fl, ti) in F.items(): u[sd] = (at.add(t, q, tints[ti] if ti is not None and ti < len(tints) else 0xFFFFFF), fl)
            cubes.setdefault(b+('_glow' if gl and glow else ''), []).append((p, sz, rot, u))
    uv, f = at.build(tex, soft); out = []
    def cube(p, sz, rot, u):
        o = {'origin': rd([p[0]-sz[0]/2, p[1]-sz[1]/2, p[2]-sz[2]/2]), 'size': rd(sz)}
        if any(abs(r) > 1e-3 for r in rot): o['pivot'] = rd(p); o['rotation'] = rd([-rot[0], -rot[1], rot[2]])
        F = {}
        for sd, (k, fl) in u.items():
            x, y, w, h = uv[k]; a, b = [x, y], [w, h]
            if fl: a[0] += w; b[0] = -w
            if sd in ('up', 'down'): a = [a[0]+b[0], a[1]+b[1]]; b = [-b[0], -b[1]]
            F[sd] = {'uv': a, 'uv_size': b}
        o['uv'] = F; return o
    for b, par, jt, _ in bones:
        e = {'name': b, 'pivot': rd([jt[0]*16, jt[1]*16, -jt[2]*16])}
        if par: e['parent'] = par
        if b in cubes: e['cubes'] = [cube(*c) for c in cubes[b]]
        out.append(e)
        if b+'_glow' in cubes: out.append({'name': b+'_glow', 'parent': b, 'pivot': e['pivot'], 'cubes': [cube(*c) for c in cubes[b+'_glow']]})
    w, h, o = bounds or (4, 4, 0)
    write(path, {'format_version': '1.12.0', 'minecraft:geometry': [{'description': {'identifier': 'geometry.'+name, 'texture_width': TEX, 'texture_height': TEX, 'visible_bounds_width': w, 'visible_bounds_height': h, 'visible_bounds_offset': [0, o, 0]}, 'bones': out}]})
    n = sum(map(len, cubes.values())); print('BE', name, 'cubes', n, 'faces', sum(len(c[3]) for q in cubes.values() for c in q), 'regions', len(uv), 'tex', TEX, 'scale %.2f' % f); return any(b.endswith('_glow') for b in cubes)
# ---------- 자세 -> 애니메이션 ----------
LEG = ['thighL', 'thighR', 'shinL', 'shinR', 'footL', 'footR']; RGT = ['uarmR', 'farmR', 'rifle', 'bazooka', 'saber', 'blade']; LFT = ['uarmL', 'farmL', 'shield']; FUN = [f'funnel{i}' for i in range(6)]
def rest():
    W = M.world({}); return {n: W[n][0]@np.array(M.J[n][2], float)+W[n][1] for n in M.ORDER}
def local(pose, names, K, r0, parts, W=None):
    W = W or M.world(pose); o = {}
    for n in names:
        if n not in parts: continue
        p = M.J[n][0]; R, t, hide = W[n]; j = R@np.array(M.J[n][2], float)+t; Rp, jp, j0 = (W[p][0], W[p][0]@np.array(M.J[p][2], float)+W[p][1], r0[p]) if p else (np.eye(3), np.zeros(3), np.zeros(3))
        r = euler(Rp.T@R); d = (Rp.T@(j-jp)-(r0[n]-j0))*K*16; o[n] = (rd([r[0], -r[1], -r[2]], 2), rd([d[0], d[1], -d[2]], 2), 0 if hide else 1)
    return o
# 조준: 시선 각도 -60~60 을 10도씩 13칸으로 나눠 든 팔을 어깨 중심으로 돌린 자세. 애니메이션 시간 = 시선 각도 (anim_time_update)
PIV = {'r': 'uarmR', 'l': 'uarmL', 'h': 'head'}; BINS = range(-60, 61, 10); CLAMP = {'saber': (-50, 30), 'h': (-40, 30)}
def held(pose, side, shoulder=False):
    out = []
    for n in M.ORDER:
        p = n
        while p and p != PIV[side]: p = pose.get(p, {}).get('p', M.J[p][0])
        if p or (shoulder and n == 'bazooka'): out.append(n)
    return out
joint = lambda W, n: W[n][0]@np.array(M.J[n][2], float)+W[n][1]
def pitched(pose, side, names, K, r0, parts, clamp=(-60, 60), shoulder=False):
    W0 = M.world(pose); hd = held(pose, side, shoulder); S = joint(W0, PIV[side]); fr = []
    for i, p in enumerate(BINS):
        Q = M.rotm(min(clamp[1], max(clamp[0], p))); W = dict(W0)
        for n in hd: R, t, h = W0[n]; W[n] = (Q@R, Q@(t-S)+S, h)
        fr.append((i*.1, local(pose, names, K, r0, parts, W)))
    q = anim(fr); q['anim_time_update'] = "(math.clamp(q.property('gundam:pitch'), -60, 60) + 60) * 0.01"; q['animation_length'] = 1.25; return q
def full(l='stand', r='stand', s='stand', h='mid', o='stow'): p = {k: dict(q) for k, q in {**M.LEGS[l], **M.RIGHT[r], **M.LEFT[s], **M.HEAD[h], **M.FUN[o], **M.JET['off']}.items()}; p['_body'] = (M.BODY[0][0], 0); return p
def anim(frames, loop=True, body=None):
    """frames: [(초, 자세 표)]. 하나면 고정 자세"""
    b = {}; one = len(frames) == 1
    for n in frames[0][1]:
        e = {}
        for i, k in enumerate(('rotation', 'position')):
            v = [f[1][n][i] for f in frames]
            if i == 0:      # 각도가 반대쪽으로 돌아가지 않게 이어 준다
                for a in range(1, len(v)): v[a] = [x-360*round((x-y)/360) for x, y in zip(v[a], v[a-1])]
            if one or all(x == v[0] for x in v):
                if any(v[0]): e[k] = v[0]
            else: e[k] = {f'{f[0]:.2f}': x for f, x in zip(frames, v)}
        s = [f[1][n][2] for f in frames]
        if not all(s): e['scale'] = s[0] if one or len(set(s)) == 1 else {f'{f[0]:.2f}': x for f, x in zip(frames, s)}
        if e: b[n] = e
    if body: b['body'] = body
    q = {'loop': loop, 'bones': b}
    if not one: q['animation_length'] = frames[-1][0]
    return q
def animations(id, K, parts, mel, tfk=None):
    r0 = rest(); L = lambda t, n, names: local({**getattr(M, t)[n]}, names, K, r0, parts); A_ = {}
    lean = lambda v: {'rotation': rd([M.BODY[v][1], 0, 0]), 'position': rd([0, M.BODY[v][0]*K*16, 0])}
    leg = lambda n: L('LEGS', n, LEG); rt = lambda n: L('RIGHT', ('m'+n if mel and 'm'+n in M.RIGHT else n), RGT); lf = lambda n: L('LEFT', n, LFT); fn = lambda n: L('FUN', n, FUN)
    up = lean(0) if M.BODY[0][0] else None; A_['stand'] = anim([(0, leg('stand'))], body=up); A_['walk'] = anim([(.32*i, leg('walk_'+k)) for i, k in enumerate('abcda')], body=up); A_['fly'] = anim([(0, leg('fly')), (1.2, leg('fly_b')), (2.4, leg('fly'))], body=lean(1))
    rn = lambda n: 'm'+n if mel and 'm'+n in M.RIGHT else n; ptc = lambda n, **k: pitched(full(r=rn(n)), 'r', RGT, K, r0, parts, **k)
    A_['crouch'] = anim([(0, leg('crouch'))], body=lean(2)); A_['hold_none'] = anim([(0, rt('stand')), (1.6, rt('idle')), (3.2, rt('stand'))]); A_['hold_saber'] = ptc('saber', clamp=CLAMP['saber'])
    A_['hold_rifle'] = ptc('rifle'); A_['kick_rifle'] = ptc('rifle_k'); sh = 'bazooka' in parts and M.MECH != 'sazabi'
    bz = 'bazooka' if sh or M.MECH == 'sazabi' else 'mega' if 'mega' in M.RIGHT else 'stand'; bk = bz+'_k' if bz+'_k' in M.RIGHT else bz
    hb = (lambda n: ptc(n, shoulder=True)) if sh else (lambda n: anim([(0, L('RIGHT', rn(n), RGT))])); A_['hold_bazooka'] = hb(bz); A_['kick_bazooka'] = hb(bk)
    A_['swing'] = anim([(t, rt(n)) for t, n in ((0, 'saber'), (.15, 'swing_a'), (.35, 'swing_b'), (.55, 'swing_c'), (.75, 'swing_d'), (1., 'saber'))], 'hold_on_last_frame')
    A_['left_stand'] = anim([(0, lf('stand')), (1.6, lf('idle')), (3.2, lf('stand'))]); A_['left_guard'] = anim([(0, lf('guard'))]); A_['left_aim'] = pitched(full(s='aim'), 'l', LFT, K, r0, parts)
    A_['funnel_stow'] = anim([(0, fn('stow'))]); A_['funnel_orbit'] = anim([(0, fn('launch')), (.6, fn('orbit_a')), (1.4, fn('orbit_b')), (2.2, fn('orbit_a')), (3., fn('orbit_b')), (3.8, fn('orbit_a'))], 'hold_on_last_frame')
    A_['jet_off'] = {'loop': True, 'bones': {'jet': {'scale': [0, 0, 0]}}}; A_['jet_on'] = {'loop': True, 'animation_length': .2, 'bones': {'jet': {'scale': {'0.00': [1, 1, 1], '0.10': [.88, .88, .88], '0.20': [1, 1, 1]}}}}      # 크기는 배열로 (숫자 하나는 기기에 따라 무시될 수 있다)
    jolt = lambda bones: {'animation_length': .3, 'bones': {b: {'rotation': {'0.0': [0, 0, 0], '0.08': list(r), '0.3': [0, 0, 0]}} for b, r in bones.items() if b == 'body' or b in parts}}      # 피격 반응 (자바 ms_engine.py 와 같은 순서: 1 머리 2 왼팔 3 오른팔 4 왼다리 5 오른다리 6 몸통)
    for i, b in enumerate(({'head': (-16, 14, 0)}, {'uarmL': (-28, 0, 18)}, {'uarmR': (-28, 0, -18)}, {'thighL': (-12, 0, 0), 'shinL': (16, 0, 0)}, {'thighR': (-12, 0, 0), 'shinR': (16, 0, 0)}, {'body': (-7, 0, 0)}), 1): A_[f'hit_{i}'] = jolt(b)
    A_['down'] = {'loop': True, 'bones': {'body': {'rotation': [-78, 0, 0], 'position': rd([0, -9.6*K*16, 0])}, **{b: {'rotation': list(r)} for b, r in (('uarmL', (-30, 0, 40)), ('uarmR', (-30, 0, -40)), ('thighL', (12, 0, 6)), ('thighR', (17, 0, -6))) if b in parts}}}
    A_['look'] = {'loop': True, 'bones': {'head': {'rotation': ["math.clamp(q.property('gundam:pitch'), -40, 30)", 0, 0]}}}
    if tfk:      # 변신: 인간형 -> 탈것 4단계, 되돌아오기, 대기, 달리기
        P_ = TR.POSES[tfk]; pts = [n for n in M.ORDER if n in parts and n != 'jet']; st = full(r=rn('stand')); fr = lambda q: local(q, pts, K, r0, parts, TR.world(q)); cs = TR.STAGES.get(tfk)
        seq = [fr(st)]+([fr(q) for q in cs] if cs else [fr(TR.stage(st, P_['main'], t)) for t in TR.T[:-1]])+[fr(P_['main'])]
        A_['tf_to'] = anim([(.31*i, q) for i, q in enumerate(seq)], 'hold_on_last_frame'); A_['tf_back'] = anim([(.31*i, q) for i, q in enumerate(seq[::-1])], 'hold_on_last_frame')
        A_['tf_idle'] = anim([(0, seq[-1]), (1.2, fr(P_['alt'])), (2.4, seq[-1])]); gal = TR.GAIT.get(tfk) == 'gallop'; A_['tf_move'] = anim([(.18*i, fr(P_[k])) for i, k in enumerate(('left', 'main', 'right', 'main', 'left'))]) if gal else A_['tf_idle']
    write(f'{rp}/animations/{id}.animation.json', {'format_version': '1.8.0', 'animations': {f'animation.gundam.{id}.{k}': v for k, v in A_.items()}})
S6 = ('north', 'south', 'east', 'west', 'up', 'down'); DEF = {'1': 'melee', '2': 'beam', '3': 'bz', '4': 'funnel', '5': 'vulcan'}; SEAT = CLX.SEAT0
def weapon(id, u, s, kind, nm, o, P, rec, K, tfk, src=None, pos=None, offs=None):
    """무장 하나 -> 스크립트용 표. m 총구들(m), pv 조준 회전축(어깨), lo/hi 각도 한계, mt 변신 형태의 총구, hold 오른팔 자세, left 왼팔 조준"""
    src = src or o.get('src') or {'1': 'hand', '2': 'rifle' if 'rifle' in P else 'hand', '3': 'bazooka' if 'bazooka' in P else 'chest', '4': 'arm', '5': 'head' if kind in ('vulcan', 'mg', 'gat', 'beam') else 'hood'}[s]; w = dict(k=kind, n=nm, d=stats.damage(u, kind))
    gun = src in ('hand', 'rifle'); w['hold'] = {'1': 1, '2': 2, '3': 2 if gun and kind not in ('fist', 'whip') else 3, '4': 2 if gun and kind not in ('fist', 'whip', 'funnel') else 3 if kind in ('fist', 'whip') and 'bazooka' not in P else 0, '5': 2 if gun else 0}[s]; w['left'] = src == 'arm' and kind not in ('fist', 'whip', 'funnel')
    cd = {'beam': 10, 'rapid': 4, 'beam2': 12, 'beam3': 16, 'mega': 45, 'sat': 160, 'mg': 3, 'gat': 2, 'vulcan': 2, 'bz': 30, 'grenade': 25, 'missile': 60, 'fist': 40, 'whip': 22, 'flame': 3, 'melee': 22, 'funnel': 200}[kind]; w['cd'] = max(1, o.get('cd', cd))
    if kind in ('melee', 'fist', 'whip', 'funnel'): return w
    part, dp = {'rifle': ('rifle', rec.get('rifle', (0, .7, 8))), 'hand': ('farmR', rec.get('hand', (-4.2, 10.2, 0))), 'bazooka': ('bazooka', rec.get('bazooka', (0, 0, 5))), 'chest': ('torso', rec.get('chest', (0, 17., 2.1))), 'arm': ('farmL', rec.get('arm', (4.4, 10.2, 0))), 'head': ('head', (0, rec['vul'][1], rec['vul'][2]+.2)), 'hood': ('torso', rec.get('hood', (4.2, 19.6, 1.6))), 'leg': ('torso', rec.get('leg', (2.4, 8.5, 1.8))), 'back': ('torso', rec.get('back', (2., 21.5, -1.5)))}[src]
    x, y, z = pos or dp; pair = [0, -2*x] if x > 1 and src in ('hood', 'back', 'leg') else [-.6, .6] if kind == 'missile' else [0]
    n = offs or {'beam2': [(-.4, 0), (.4, 0)], 'beam3': [(0, .4), (-.7, -.2), (.7, -.2)], 'mega': [(0, 0), (-.9, .4), (.9, .4), (-.6, -.6), (.6, -.6)], 'sat': [(0, 0), (1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3)], 'mg': [(0, 0)], 'gat': [(-.3, 0), (.3, 0)], 'vulcan': [(-.6, 0), (.6, 0)]}.get(kind, [(0, 0)])
    pts = [((x+a+p, y, z+b) if src in ('hand', 'arm') else (x+a+p, y+b, z)) for p in pair for a, b in n]; pose = full(r='rifle' if w['hold'] == 2 else 'bazooka' if s == '3' and 'bazooka' in P else 'mega' if s == '3' and 'mega' in M.RIGHT else 'stand', s='aim' if w['left'] else 'stand')
    W = M.world(pose); R, t, _ = W[part]; at = lambda W_, q: rd((W_[part][0]@np.array(q, float)+W_[part][1])*K, 2); w['m'] = [at(W, q) for q in pts]
    side = 'h' if part == 'head' else 'l' if w['left'] else 'r' if part in held(pose, 'r', M.MECH != 'sazabi') and (w['hold'] == 2 or part == 'bazooka') else None
    if side: w['pv'] = rd(joint(W, PIV[side])*K, 2); w['lo'], w['hi'] = CLAMP.get(side, (-60, 60))
    if tfk: T = TR.world(TR.POSES[tfk]['main']); w['mt'] = [at(T, q) for q in pts]
    return w
def finish(id, info, bones, K, parts, mel, tfk=None):
    info['glow'] = geometry('gundam.'+id, bones, f'{rp}/models/entity/{id}.geo.json', f'{rp}/textures/entity/{id}.png', K, (48, 40, 12)); animations(id, K, set(parts)|{'blade'}, mel, tfk)
    info.update(ds=stats.damage(info, 'stomp'), dl=stats.damage(info, 'land'), df=stats.damage(info, 'funnel')); write(f'{tmp}/{id}.json', info)
def tints(ns, n): return [t['default'] for t in json.load(open(f'{A}/{ns}/items/{n}.json'))['model'].get('tints', [])]
PS = 16/(23.4/16)      # 공용 기체 모델 1칸의 배율 (ms_engine.py 와 같은 값)
def hurt_of(P, K, arm, ship=False, dec=()):      # 손상 표 (damage.py 와 같은 규칙): ls 단계 2~5 에서 떨어지는 부위, dc 단계 1~3 에 그을리는 부위, j 잔해가 될 부위의 관절
    gone = []; ls = []
    for q in damage.loss(P, arm, ship):
        x = [y for p in q for y in [p]+([] if ship and p == 'thighL' else damage.KID.get(p, [])) if y in P and y not in gone]; gone += x; ls.append(x)
    r0 = rest(); return dict(ls=ls, dc=[[p for p in q if p in dec] for q in damage.DEC], j={p: rd(r0[p]*K, 2) for p in damage.WRECK if p in P})
def bones_of(ns, pre, parts, meta, K, ps={}, dec=(), eqp=()):
    r0 = rest(); out = [('body', None, np.array([0, 12.5, 0])*K, None)]
    for n in M.ORDER:
        m = (meta or {}).get(n)
        if n not in parts: src = None
        elif ns != 'ms':      # 방패 아이템은 조종석 겸용이라 모델을 바로 읽는다
            a = M.CFG.get('alias', {}).get(n, n).lower(); src = (ns, f'{A}/{ns}/models/item/{a}.json', [0xFFFFFF], np.array(m['c'], float), m['s'])
        else: src = (ns, f'{A}/{ns}/models/item/{pre}{n.lower()}.json', parts[n], np.zeros(3), PS*ps.get(n, 1))
        out.append((n, M.J[n][0] or 'body', r0[n]*K, src))
        if ns != 'ms' and n in (meta or {}).get('_eqp', ()):      # ν·사자비: 같은 중심·배율, 같은 색 번호
            out.append((n+'_x', n, r0[n]*K, (ns, f'{A}/{ns}/models/item/{n.lower()}_x.json', [0xFFFFFF], np.array(m['c'], float), m['s'])))
        if n in eqp and ns == 'ms':      # 추가 장비 (equip.py): 부위에 붙어 다니고 gundam:eq 이면 보인다
            x_ = json.load(open(f'{A}/ms/items/{pre}{n.lower()}.json', encoding='utf8'))['model']['models'][1]['on_true']; tx_ = {d_['index']: d_['default'] for d_ in x_['tints']}
            out.append((n+'_x', n, r0[n]*K, (ns, f'{A}/{ns}/models/item/{pre}{n.lower()}_x.json', [tx_.get(i, 0xFFFFFF) for i in range(max(tx_)+1)], np.zeros(3), PS*ps.get(n, 1))))
        if n in dec: out.append(('d_'+n, n, r0[n]*K, (ns, f'{A}/{ns}/models/item/{pre}d_{n.lower()}.json', [0xF8F8F8], np.zeros(3), PS*ps.get(n, 1))))      # 손상 표시: 부위에 붙어 다니고 단계가 되면 보인다
    return out
if M.MECH in ('nu', 'sazabi'):
    id = M.MECH; ns = M.CFG['ns']; meta = json.load(open(f'{HERE}/meta_{id}.json')); parts = [n for n in M.ORDER if n in meta]; h = dict(nu=22, sazabi=23)[id]; u = dict(id=id, h=h); rec = dict(vul=(.63, 21.6, 1.1)); P = parts; X = lambda s, k, n, **q: weapon(id, u, s, k, n, {}, P, rec, 1., None, **q)
    if id == 'nu': w = {'1': X('1', 'melee', '빔 사벨'), '2': X('2', 'beam', '빔 라이플', pos=(0, .58, 8.6)), '3': X('3', 'bz', '뉴 하이퍼 바주카', pos=(0, 0, 5.4)), '4': X('4', 'funnel', '핀 판넬'), '5': X('5', 'vulcan', '60mm 발칸')}
    else: w = {'1': X('1', 'melee', '빔 토마호크'), '2': X('2', 'beam3', '빔 샷 라이플', pos=(0, .5, 8.9)), '3': X('3', 'mega', '확산 메가입자포', src='chest', pos=(0, 16.3, 3.)), '4': X('4', 'funnel', '판넬'), '5': X('5', 'missile', '실드 미사일', src='arm')}
    ep = equip.prof(id); ei = {'eq': dict(n=ep['missile'], b=ep['booster'], s=ep['shield'], a=ep['armor'], names=ep['names'], f=equip.fuel(ep), sq=equip.shield(ep), **({'w': X('5', 'missile', '미사일', src='back', pos=(2.1, 21.6, -2.0))} if ep['missile'] else {}))} if ep and meta.get('_eqp') else {}
    finish(id, dict(id=id, ko=dict(nu='ν건담', sazabi='사자비')[id], en=M.CFG['title'].replace('ν', 'NU'), u='우주세기', h=h, K=1., cls='nu', w=w, shield=True, seat=22.3, beam='FF4AA8' if id == 'nu' else 'FFC040', **hurt_of(parts, 1., id == 'sazabi'), **ei), bones_of(ns, '', parts, meta, 1.), 1., parts, 0)
if M.MECH == 'nu':
    TEX = 64; BM = sorted({u['beam'].upper() for f in glob.glob(HERE+'/meta_orig/[a-z]*.json')+glob.glob(HERE+'/meta_orig/_forms_*.json') for u in json.load(open(f, encoding='utf8')).values() if u}|{'FF4AA8', 'FFC040'}); write(f'{tmp}/_beams.json', BM)
    for s in ('shot_beam', 'shot_rocket', 'shot_bullet'):      # 탄: 방향은 속성(yaw, pitch)으로 돌린다
        if s == 'shot_rocket': TEX = 128
        geometry('gundam.'+s, [('body', None, np.zeros(3), ('nu', f'{A}/nu/models/item/{s}.json', [0xFFFFFF], np.array(meta[s]['c'], float), meta[s]['s']))], f'{rp}/models/entity/{s}.geo.json', f'{rp}/textures/entity/{s}.png', 1., (10, 10, 0), glow=False)
    i = bpy.data.images.load(f'{rp}/textures/entity/shot_beam.png'); i.colorspace_settings.name = 'Non-Color'; a = np.array(i.pixels[:]).reshape(64, 64, 4)[::-1]; mx = a[..., :3].max(2, keepdims=True); wh = a[..., :3].min(2, keepdims=True)/np.maximum(mx, 1e-6)
    for c in BM: col = np.array([int(c[j:j+2], 16) for j in (0, 2, 4)])/255; png(f'{rp}/textures/entity/beam/{c.lower()}.png', np.round(np.concatenate([(col*(1-wh)+wh)*mx, a[..., 3:]], 2)*255).astype('u1'))
    os.remove(f'{rp}/textures/entity/shot_beam.png')
    TEX = 512; geometry('gundam.field', [('body', None, np.zeros(3), ('ms', f'{A}/ms/models/item/field.json', [0xFF6E8A], np.zeros(3), 1.))], f'{rp}/models/entity/field.geo.json', f'{rp}/textures/entity/field.png', 1., (64, 64, 0), soft=True, glow=False); geometry('gundam.field', [('body', None, np.zeros(3), ('ms', f'{A}/ms/models/item/field.json', [0x34F5A6], np.zeros(3), 1.))], f'{rp}/models/entity/field.geo.json', f'{rp}/textures/entity/field2.png', 1., (64, 64, 0), soft=True, glow=False)      # 사이코 필드 방어막
    # 조종석: 조종사에게만 보이는 별도 모델. 자바 1인칭 조종석을 2배로 키워 눈 위치에 둔다 (좌석 높이가 등급마다 달라서 등급별로 하나)
    ks = {'nu': 22.3, **{c: CLX.info(HERE+'/meta_orig', c)[1] for c in CLX.order(HERE+'/meta_orig')}}; TEX = 1024; ck = ['ck_base', 'ck_l_n', 'ck_r_n']+['ck_scr_'+n for n in ('none', 'saber', 'rifle', 'bazooka', 'funnel', 'vulcan', 'ntd')]
    for c, seat in ks.items():
        eye = np.array([0, seat, 0]); geometry('gundam.cockpit_'+c, [('cockpit', None, eye, None)]+[(n, 'cockpit', eye, ('ms', f'{A}/ms/models/item/{n}.json', [0xFFFFFF], np.zeros(3), 4.)) for n in ck], f'{rp}/models/entity/cockpit_{c}.geo.json', f'{rp}/textures/entity/cockpit.png', 1., (48, 40, 12), soft=True, glow=False)
        D = 1.05; W2, H2 = 1.27*D, 1.27*D*9/16; write(f'{rp}/models/entity/display_{c}.geo.json', {'format_version': '1.12.0', 'minecraft:geometry': [{'description': {'identifier': 'geometry.gundam.display_'+c, 'texture_width': 640, 'texture_height': 360, 'visible_bounds_width': 48, 'visible_bounds_height': 40, 'visible_bounds_offset': [0, 12, 0]}, 'bones': [{'name': 'display', 'pivot': rd(eye*16), 'cubes': [{'origin': rd([-W2*16, (seat-H2)*16, -D*16]), 'size': rd([W2*32, H2*32, 0]), 'uv': {'south': {'uv': [0, 0], 'uv_size': [640, 360]}}}]}]}]})
    a = np.zeros((16, 16, 4), 'u1'); a[...] = (96, 100, 108, 255); a[::4] = (60, 63, 70, 255); png(f'{rp}/textures/entity/lift.png', a); face = lambda: {k: {'uv': [0, 0], 'uv_size': [16, 16]} for k in S6}
    write(f'{rp}/models/entity/lift.geo.json', {'format_version': '1.12.0', 'minecraft:geometry': [{'description': {'identifier': 'geometry.gundam.lift', 'texture_width': 16, 'texture_height': 16, 'visible_bounds_width': 6, 'visible_bounds_height': 60, 'visible_bounds_offset': [0, 20, 0]}, 'bones': [{'name': 'step', 'pivot': [0, 0, 0], 'cubes': [{'origin': [-6, -1, -8], 'size': [12, 1, 8], 'uv': face()}, {'origin': [-5, 14, -9], 'size': [10, 1.5, 1.5], 'uv': face()}]}, {'name': 'wire', 'pivot': [0, 0, -8], 'cubes': [{'origin': [-.6, 0, -8.6], 'size': [1.2, 16, 1.2], 'uv': face()}]}]}]})      # 승하차 와이어: wire 를 길이만큼 늘인다
    i = bpy.data.images.load(f'{A}/nu/textures/misc/display.png'); i.colorspace_settings.name = 'Non-Color'; i.scale(640, 360); png(f'{rp}/textures/entity/display.png', np.round(np.array(i.pixels[:]).reshape(360, 640, 4)[::-1]*255).astype('u1'))
if M.MECH == 'base':
    U = {}; UN = {}
    for f in glob.glob(HERE+'/meta_orig/[a-z]*.json')+glob.glob(HERE+'/meta_orig/_forms_*.json'):
        for k, v in json.load(open(f, encoding='utf8')).items():
            if isinstance(v, dict): U[k] = v; UN[k] = CLX.BUILTIN.get(v['uni']) or v.get('uni_name', '외부 팩')
    applied = False
    MATE = {v['form_of']: v for v in U.values() if v.get('form_of')}
    for id in ids:
        u = U[id]; K, seat, CC = CLX.info(HERE+'/meta_orig', u['cls'])
        if CC and not applied: assert len({U[i]['cls'] for i in ids}) == 1, id; CLX.apply(M, CC); applied = True
        J_, B_ = dict(M.J), dict(M.BODY); CLX.tall(M, u)      # 디스트로이 모드: 늘어난 골격
        TR.register(u); tfk = TR.TF.get(id); rec = u['rec']; P = u['parts']; w = {}
        for s, k in u['w'].items(): kind, nm, o = (DEF[s], k, {}) if isinstance(k, str) else (k[0], k[1], k[2] if len(k) > 2 else {}); w[s] = weapon(id, u, s, kind, nm, o, P, rec, K, tfk)
        info = dict(id=id, ko=u['ko'], en=u['en'], u=UN[id], h=u['h'], K=K, cls=u['cls'], w=w, shield='shield' in P, seat=seat, beam=u['beam'].upper(), **hurt_of(P, K, any(x.get('left') for x in w.values()), bool(u.get('ship')), u.get('dec', ())))
        if u.get('ship'): info['ship'] = 1
        if 'tall' in u: info['ntd'] = 1
        if u.get('stages'): info['stg'] = len(u['stages'])
        k = drone.key(u)
        if k and not u.get('combo'):      # 따로 조종하는 분리 유닛: 부위와 가운데
            ps = drone.GROUP.get(k) or drone.FORM[k]; src = u if ps else U[u['form_of']] if u.get('form_of') else MATE[id]; ps = [p for p in (ps or M.ORDER) if p in src['parts'] and p not in ('jet', 'saber', 'blade')]
            Wd = TR.world(TR.POSES[k]['main'] if k in drone.GROUP else {}); info['dr'] = dict(n=drone.NAME[k], p=ps, src=src['id'], all=src is not u, c=rd(np.mean([joint(Wd, p) for p in ps], 0)*K, 2), tf=k in drone.GROUP)

        if tfk: info['tf'] = dict(name=TR.UNAME.get(id) or TR.NAME.get(tfk, '변신'), speed=TR.SPEED[tfk], fly=tfk in TR.FLY, swim=tfk in TR.SWIM, water=TR.WATER)
        if u.get('form_of'): info |= dict(form_of=u['form_of'], form=dict(to=u['form_of'], name=u['back']))
        elif id in MATE: info['form'] = dict(to=MATE[id]['id'], name=MATE[id]['form'])      # 모습이 바뀌는 변신
        if u.get('combo'): info['combo'] = {**u['combo'], 'cid': u['combo'].get('cid', id)}
        ep = equip.prof(id)
        if ep and u.get('eqp'): info['eq'] = dict(n=ep['missile'], b=ep['booster'], s=ep['shield'], a=ep['armor'], names=ep['names'], f=equip.fuel(ep), sq=equip.shield(ep), **({'w': weapon(id, u, '5', 'missile', '미사일', {'src': 'back', 'cd': 30}, P, rec, K, tfk)} if ep['missile'] else {}))
        finish(id, info, bones_of('ms', id+'/', P, None, K, (CC or {}).get('pscale', {}), u.get('dec', ()), u.get('eqp', ()) if info.get('eq') else ()), K, P, u['mel'], tfk); M.J.clear(); M.J.update(J_); M.BODY.clear(); M.BODY.update(B_)
        for i, (n_, t_) in enumerate(u.get('stages', ()), 1):      # 디스트로이 모드 변신 중간 단계: 장갑이 덜 벌어진 모델과 덜 늘어난 골격
            Ps = {n: [q['default'] for q in json.load(open(f'{A}/ms/items/{n_}/{n.lower()}.json', encoding='utf8'))['model']['tints']] for n in P if os.path.exists(f'{A}/ms/items/{n_}/{n.lower()}.json')}      # 중간 모델은 부위마다 색 순서가 달라 자기 색을 쓴다
            with CLX.Tall(M, u, t_): geometry(f'gundam.{id}_s{i}', bones_of('ms', n_+'/', Ps, None, K, (CC or {}).get('pscale', {})), f'{rp}/models/entity/{id}_s{i}.geo.json', f'{rp}/textures/entity/{id}_s{i}.png', K, (48, 40, 12), glow=False)
            g_ = f'{rp}/models/entity/{id}_s{i}.geo.json'; d_ = json.load(open(g_, encoding='utf8')); dy = -(1-t_)*u['lift']*K*16      # 애니메이션은 다 늘어난 다리 기준으로 몸을 올리므로 덜 늘어난 만큼 내린다
            for b_ in d_['minecraft:geometry'][0]['bones']:
                b_['pivot'][1] = round(b_['pivot'][1]+dy, 3)
                for c_ in b_.get('cubes', []):
                    c_['origin'][1] = round(c_['origin'][1]+dy, 3)
                    if 'pivot' in c_: c_['pivot'][1] = round(c_['pivot'][1]+dy, 3)
            write(g_, d_)
print('BEDONE', *(ids or ['nu']))
