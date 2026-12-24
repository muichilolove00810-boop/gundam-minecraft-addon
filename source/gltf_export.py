# 다른 게임으로 옮기는 기체 모델: 기체마다 GLB 하나 (뼈대 + 몸 메시 + 무기 메시 + 애니메이션 클립 + 그 기체만의 텍스처)
# blender -b --factory-startup --python gltf_export.py -- <리소스팩> <메타 폴더> <출력 폴더> <세계관> [id...]
# 좌표: 1 = 1 m, Y 위 (glTF). 부품마다 뼈 하나 (root 아래), 메시는 뼈에 100% 묶인 단단한 부품. 숨는 무기는 크기 0.001 로 줄여 숨긴다
import sys, os, re, json, copy, bpy, numpy as np
os.environ['MECH'] = 'base'; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import model as M, transform as TR, classes as CLX, textures as T
from mathutils import Matrix, Vector
rp, metad, out, uni, *ids = sys.argv[sys.argv.index('--')+1:]; rp, metad, out = map(os.path.abspath, (rp, metad, out)); A = rp+'/assets/ms'
meta = json.load(open(f'{metad}/{uni}.json', encoding='utf8')); ids = ids or [k for k, v in meta.items() if isinstance(v, dict) and v.get('cls')]
Q = 23.4/16; FPS = 24
WEAP = {'shield', 'rifle', 'bazooka', 'saber', 'blade'}; isweap = lambda p: p in WEAP or p.startswith('funnel')
X = Matrix([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]]); RY = Matrix.Rotation(np.pi, 4, 'Y')
IMG = {}
def image(t):      # 자바 텍스처 -> uint8 (h, w, 4), 움직이는 그림은 첫 장
    if t not in IMG:
        f = f'{A}/textures/item/{t}.png'; i = bpy.data.images.load(f); i.colorspace_settings.name = 'Non-Color'; w, h = i.size; a = np.empty(w*h*4, 'f4'); i.pixels.foreach_get(a); bpy.data.images.remove(i)
        a = np.round(a.reshape(h, w, 4)[::-1]*255).astype('u1')
        if os.path.exists(f+'.mcmeta'): a = a[:json.load(open(f+'.mcmeta'))['animation'].get('height', w)]
        if re.fullmatch(r'[a-z_]+\d+', t): a = T.edge_clean(a).round().astype('u1')      # 면 모양 페이지: 숨긴 모서리 선 -> 거리 알파 (MASK 0.5 로 곧게 잘린다)
        IMG[t] = a
    return IMG[t]
def faces(id, p, tints):      # 부품 모델 -> [(꼭짓점 4개 (부품 좌표), 텍스처, 픽셀 사각형, uv 4개 (픽셀), 틴트, 발광)]
    d = json.load(open(f'{A}/models/item/{id}/{p.lower()}.json')); o_ = []
    for e in d['elements']:
        (x0, y0, z0), (x1, y1, z1) = e['from'], e['to']; q = e['rotation']; o = Vector(q['origin']); R = Matrix.Rotation(np.radians(q['z']), 3, 'Z')@Matrix.Rotation(np.radians(q['y']), 3, 'Y')@Matrix.Rotation(np.radians(q['x']), 3, 'X')
        S = {'south': ((x0,y1,z1),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1)), 'north': ((x1,y1,z0),(x1,y0,z0),(x0,y0,z0),(x0,y1,z0)), 'east': ((x1,y1,z1),(x1,y0,z1),(x1,y0,z0),(x1,y1,z0)), 'west': ((x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)), 'up': ((x0,y1,z0),(x0,y1,z1),(x1,y1,z1),(x1,y1,z0)), 'down': ((x0,y0,z1),(x0,y0,z0),(x1,y0,z0),(x1,y0,z1))}
        for s, fc in e['faces'].items():
            t = d['textures'][fc['texture'][1:]].split('ms:item/')[-1]; im = image(t); h, w = im.shape[:2]; u0, v0, u1, v1 = fc['uv']
            us, vs = (u0*w/16, u1*w/16), (v0*h/16, v1*h/16); r = (int(round(min(us))), int(round(min(vs))), max(1, int(round(max(us)))-int(round(min(us)))), max(1, int(round(max(vs)))-int(round(min(vs)))))
            uv = [(us[0], vs[0]), (us[0], vs[1]), (us[1], vs[1]), (us[1], vs[0])]
            ti = fc.get('tintindex'); col = tints[ti] if ti is not None and ti < len(tints) else 0xFFFFFF
            o_.append(([(R@(Vector(q_)-o)+o-Vector((8, 8, 8)))/Q for q_ in S[s]], t, r, uv, col, bool(e.get('light_emission'))))
    return o_
def atlas(keys):      # 쓰는 사각형만 모아 틴트를 구워 넣는다 -> 그림, {키: (x, y)}
    ar = sum((w+2)*(h+2) for _, (_, _, w, h), _ in keys); W = 512
    while W < 8192 and W*W < ar*1.4: W *= 2
    pos = {}; x = y = row = 0
    for k in sorted(keys, key=lambda k: (-k[1][3], -k[1][2])):
        w, h = k[1][2]+2, k[1][3]+2
        if x+w > W: x = 0; y += row; row = 0
        pos[k] = (x+1, y+1); x += w; row = max(row, h)
    H = -(-(y+row)//4)*4; im = np.zeros((H, W, 4), 'f4')
    for k, (x, y) in pos.items():
        t, (rx, ry, w, h), col = k; a = image(t)[ry:ry+h, rx:rx+w].astype('f4')
        if a.shape[:2] != (h, w): a = np.pad(a, ((0, h-a.shape[0]), (0, w-a.shape[1]), (0, 0)), 'edge')
        a[..., :3] *= np.array([col >> 16 & 255, col >> 8 & 255, col & 255])/255; im[y-1:y+h+1, x-1:x+w+1] = np.pad(a, ((1, 1), (1, 1), (0, 0)), 'edge')
    return np.round(im), pos
def amat(R, t):      # 부품 변환 (저자 좌표 R, t) -> 블렌더 4x4
    T4 = Matrix.Identity(4)
    for i in range(3):
        for j in range(3): T4[i][j] = R[i, j]
        T4[i][3] = t[i]
    return X@T4@RY
def lerp(a, b, k):      # 자세 보간 (부모가 바뀌거나 숨김이 바뀌는 부위는 가운데서 바꾼다)
    o = {'_body': tuple(np.array(a.get('_body', (0, 0)), float)*(1-k)+np.array(b.get('_body', (0, 0)), float)*k)}
    for p in M.ORDER:
        A_, B_ = a.get(p, {}), b.get(p, {}); par = M.J[p][0]
        if A_.get('p', par) != B_.get('p', par) or A_.get('hide') != B_.get('hide'): o[p] = dict(B_ if k >= .5 else A_); continue
        ra, rb = (np.array(q.get('r', (0, 0, 0)), float) for q in (A_, B_)); pa, pb = (np.array(q.get('at', M.J[p][1]), float) for q in (A_, B_)); o[p] = {**A_, 'r': tuple(ra+(rb-ra)*k), 'at': tuple(pa+(pb-pa)*k)}
    return o
J0 = dict(M.J); T0 = {t: copy.deepcopy(getattr(M, t)) for t in ('LEGS', 'RIGHT', 'LEFT', 'HEAD', 'FUN')}
os.makedirs(out, exist_ok=True); done = 0
for id in ids:
    u = meta[id]; M.J.clear(); M.J.update(J0); [setattr(M, t, copy.deepcopy(T0[t])) for t in T0]; CLX.apply(M, CLX.info(metad, u['cls'])[2]); CLX.tall(M, u, 1.); TR.register(u)
    mel = bool(u.get('mel')); m_ = 'm' if mel else ''
    def P(leg='stand', r='stand', l='stand', h='mid', f='stow', j='off', body=0):
        r = {'stand': m_+'stand', 'idle': m_+'idle', 'arm_a': m_+'arm_a', 'arm_b': m_+'arm_b', 'mega': m_+'mega', 'mega_k': m_+'mega_k'}.get(r, r)
        p = {**M.LEGS[leg], **M.RIGHT[r if r in M.RIGHT else m_+'stand'], **M.LEFT[l], **M.HEAD[h], **M.FUN[f], **M.JET[j]}; p['_body'] = M.BODY[body] if isinstance(body, int) else body; return p
    S0 = P(); wn = {k[0] if isinstance(k, list) else {'1': 'melee', '2': 'beam'}[s] for s, k in u['w'].items()}
    AN = {      # 이름: [(프레임, 자세)] (반복 동작은 처음 자세로 끝난다)
        'idle': [(0, S0), (24, P(r='idle', l='idle')), (48, S0)],
        'walk': [(0, P('walk_a', 'arm_a', 'arm_b')), (8, P('walk_b', 'arm_a', 'arm_b')), (16, P('walk_c', 'arm_b', 'arm_a')), (24, P('walk_d', 'arm_b', 'arm_a')), (32, P('walk_a', 'arm_a', 'arm_b'))],
        'fly': [(0, P('fly', j='a', body=1)), (6, P('fly_b', j='b', body=1)), (12, P('fly', j='a', body=1))],
        'climb': [(0, P('climb_a')), (12, P('climb_b')), (24, P('climb_a'))],
        'land': [(0, S0), (5, P('crouch', body=2)), (16, P('crouch', body=2)), (26, S0)],
        'guard': [(0, S0), (8, P(l='guard')), (14, P(l='guard_k')), (20, P(l='guard')), (30, S0)],
        'head_look': [(0, S0), (10, P(h='up')), (20, P(h='down')), (30, P(h='shake')), (40, S0)],
    }
    if not mel:
        AN['rifle'] = [(0, S0), (10, P(r='rch_rifle')), (20, P(r='rifle', l='aim')), (24, P(r='rifle_k', l='aim')), (30, P(r='rifle', l='aim')), (34, P(r='rifle_k', l='aim')), (40, P(r='rifle', l='aim')), (50, P(r='rce_rifle')), (60, S0)]
        AN['bazooka'] = [(0, S0), (10, P(r='rch_bazooka')), (20, P(r='bazooka', l='aim')), (26, P(r='bazooka_k', l='aim')), (36, P(r='bazooka', l='aim')), (46, P(r='rce_bazooka')), (56, S0)]
        AN['saber'] = [(0, S0), (10, P(r='rch_saber')), (18, P(r='saber')), (24, P(r='swing_a')), (28, P(r='swing_b')), (32, P(r='swing_c')), (36, P(r='swing_d')), (44, P(r='saber')), (54, P(r='rce_saber')), (64, S0)]
    if 'mega' in wn or mel: AN['mega'] = [(0, S0), (12, P(r='mega', l='aim')), (18, P(r='mega_k', l='aim')), (30, P(r='mega', l='aim')), (42, S0)]
    if any(p.startswith('funnel') for p in u['parts']): AN['funnel'] = [(0, S0), (10, P(f='launch')), (22, P(f='orbit_a', r='arm_a', l='raise')), (34, P(f='orbit_b', r='arm_a', l='raise')), (46, P(f='orbit_a', r='arm_a', l='raise')), (58, P(f='launch')), (68, S0)]
    def sweep(p, k=1.):      # 빠른 비행: 팔을 뒤로 젖힌다
        p = {q: dict(v) if isinstance(v, dict) else v for q, v in p.items()}
        for q, r in (('uarmL', (38*k, 0, 12)), ('uarmR', (38*k, 0, -12)), ('farmL', (-12, 0, 0)), ('farmR', (-12, 0, 0))):
            if q in p: p[q] = {**p[q], 'r': r}
        return p
    # 날아오르기: 웅크렸다가 분사하며 약 8 m 위로 (마지막 자세가 비행 자세라 fly 로 이어진다)
    AN['takeoff'] = [(0, S0), (8, P('crouch', body=2)), (12, P('crouch', j='b', body=2)), (18, P(j='b', body=(3., 4))), (28, P('fly', j='b', body=(7., 12))), (36, P('fly', j='a', body=(8., 16)))]
    # 빠르게 앞으로 날기 (반복): 크게 숙이고 다리를 뒤로 뻗는다
    AN['dash'] = [(0, sweep(P('fly_b', j='b', body=(0, 55)))), (8, sweep(P('fly', j='b', body=(.3, 52)), .85)), (16, sweep(P('fly_b', j='b', body=(0, 55))))]
    AN['down'] = [(0, S0), (10, None), (40, None), (60, S0)]      # 쓰러짐 (ms_preview.py pose down 과 같은 값)
    dn = {k: dict(v) for k, v in S0.items() if k != '_body'}; dn['_body'] = (-9.6, -78)
    for k, d in (('uarmL', (-30, 0, 40)), ('uarmR', (-30, 0, -40)), ('thighL', (12, 0, 6)), ('thighR', (17, 0, -6))): dn.setdefault(k, {}); dn[k]['r'] = tuple(a+b for a, b in zip(dn[k].get('r', (0, 0, 0)), d))
    AN['down'] = [(0, S0), (12, dn), (40, dn), (60, S0)]
    TFS = None
    if id in TR.TF:      # 변신: 엔진의 변신 보간 (부위마다 시작 시점이 다르다) 으로 매 프레임
        d_ = TR.POSES[TR.TF[id]]; base = {**M.LEGS['stand'], **M.RIGHT[m_+'stand'], **M.LEFT['stand'], **M.HEAD['mid'], **M.FUN['stow'], **M.JET['off'], '_body': (0, 0)}
        def tfp(t):
            p_ = d_['main'] if t >= 1 else TR.stage(base, d_['main'], t)
            if mel and t >= .5: p_ = {**p_, 'saber': dict(TR.MEL), 'blade': {}}
            return TR.world(p_)
        TFS = tfp
    # ---------- 메시 ----------
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS
    W0 = M.world(S0); parts = [p for p in u['parts'] if p in W0]
    rest = {}
    for p in parts: R, t_, _ = W0[p]; piv = np.array(M.J[p][2], float); rest[p] = amat(R, R@piv+t_)
    F = {p: faces(id, p, u['parts'][p]) for p in parts}; keys = {(t, r, col) for fs in F.values() for _, t, r, _, col, _ in fs}; img, pos = atlas(keys); H, W = img.shape[:2]
    tp = f'{out}/_{uni}_tex.png'; T.png(tp, img); bi = bpy.data.images.load(tp); bi.pack(); bi.name = id; bi.filepath_raw = ''; os.remove(tp)
    def mat(glow):
        m = bpy.data.materials.new(id+('_glow' if glow else '')); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bi; tx.interpolation = 'Linear'; L(tx.outputs[0], b.inputs['Base Color'])
        rn = nt.nodes.new('ShaderNodeMath'); rn.operation = 'ROUND'; L(tx.outputs[1], rn.inputs[0]); L(rn.outputs[0], b.inputs['Alpha'])      # 알파 0.5 에서 자르기 (glTF MASK): 면 모양 가장자리 거리 알파를 이어 읽어 곧게 잘린다
        b.inputs['Roughness'].default_value = .55; b.inputs['Metallic'].default_value = .15
        if glow: L(tx.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 2.
        return m
    MB, MG = mat(False), mat(True)
    ad = bpy.data.armatures.new(id+'_rig'); rig = bpy.data.objects.new(id, ad); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    rb = ad.edit_bones.new('root'); rb.head = (0, 0, 0); rb.tail = (0, 1, 0)
    for p in parts:
        b = ad.edit_bones.new(p); h_ = rest[p].to_translation(); b.head = h_; b.tail = h_+Vector((0, 0, .6)); b.parent = rb
    bpy.ops.object.mode_set(mode='OBJECT')
    groups = {'body': [p for p in parts if not isweap(p)]}; groups.update({p: [p] for p in parts if isweap(p)})
    for gn, ps in groups.items():
        if not ps: continue
        v = []; f = []; uv = []; mi = []; vg = {}
        for p in ps:
            vg[p] = []
            for vs, t, r, uvs, col, gl in F[p]:
                x0, y0 = pos[(t, r, col)]; i = len(v); v += [tuple(rest[p]@Vector(q)) for q in vs]; f.append((i, i+1, i+2, i+3)); vg[p] += [i, i+1, i+2, i+3]
                uv += [((x0+uu-r[0])/W, 1-(y0+vv-r[1])/H) for uu, vv in uvs]; mi.append(1 if gl else 0)
        me = bpy.data.meshes.new(gn); me.from_pydata(v, [], f); me.uv_layers.new().data.foreach_set('uv', np.array(uv).ravel()); me.materials.append(MB); me.materials.append(MG); me.polygons.foreach_set('material_index', mi)
        ob = bpy.data.objects.new(gn, me); sc.collection.objects.link(ob); ob.parent = rig; mo = ob.modifiers.new('rig', 'ARMATURE'); mo.object = rig
        for p, ix in vg.items(): g = ob.vertex_groups.new(name=p); g.add(ix, 1., 'REPLACE')
    # ---------- 애니메이션 ----------
    pbs = rig.pose.bones; ad_ = rig.animation_data_create(); SM = Matrix.Diagonal((1e-3, 1e-3, 1e-3, 1))
    def key(Wd, fr):
        for p in parts:
            R, t_, hid = Wd[p]; piv = np.array(M.J[p][2], float); D = amat(R, R@piv+t_)@rest[p].inverted(); m = D@pbs[p].bone.matrix_local
            pbs[p].matrix = m@SM if hid else m; bpy.context.view_layer.update()
            for c in ('location', 'rotation_quaternion', 'scale'): pbs[p].keyframe_insert(c, frame=fr)
    def clip(name, frames):
        ac = bpy.data.actions.new(name); ac.use_fake_user = True; ad_.action = ac
        for fr, Wd in frames: key(Wd, fr)
        for fc in getattr(ac, 'fcurves', []):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    for name, ks in AN.items():
        fr_ = []
        for (fa, pa), (fb, pb) in zip(ks, ks[1:]):
            for f_ in range(fa, fb): s = (f_-fa)/(fb-fa); fr_.append((f_, M.world(lerp(pa, pb, s*s*(3-2*s)))))
        fr_.append((ks[-1][0], M.world(ks[-1][1]))); clip(name, fr_)
    if TFS and TR.TF[id] in TR.FLY:      # 변신한 비행 형태로 날기 (반복)
        mn = d_['main']; b0 = mn.get('_body', (0, 0)); sw = {'saber': dict(TR.MEL), 'blade': {}} if mel else {}; fr_ = []
        for f_ in range(25): s_ = (1-np.cos(f_/24*2*np.pi))/2; fr_.append((f_, TR.world({**mn, **sw, '_body': (b0[0]+.4*s_, b0[1])})))
        clip('tf_fly', fr_)
    if TFS: clip('transform', [(f_, TFS(min(1, f_/48))) for f_ in range(0, 61)]+[(60+f_, TFS(max(0, 1-f_/48))) for f_ in range(1, 61)])
    ad_.action = None
    for p in parts: pbs[p].matrix_basis = Matrix.Identity(4)
    bpy.ops.export_scene.gltf(filepath=f'{out}/{id}.glb', export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_skins=True, export_yup=True, export_apply=False, export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=True, export_image_format='AUTO')
    done += 1; print('GLB', id, len(parts), 'parts', W, 'x', H, 'tex', len(AN)+bool(TFS)+bool(TFS and TR.TF[id] in TR.FLY), 'clips', flush=True)
print('GLTF', uni, done)
