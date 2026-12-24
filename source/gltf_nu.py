# ν건담·사자비 (손으로 만든 2기)를 다른 게임으로 옮기는 GLB 로: gltf_export.py 와 같은 꼴 (뼈대 + 몸·무기 메시 + 애니메이션 + 그 기체만의 텍스처)
# MECH=nu|sazabi blender -b --factory-startup --python gltf_nu.py -- <프로젝트 폴더> <출력 폴더>
# 자세는 데이터팩의 자세 함수(transformation)를 그대로 읽는다 (preview.py 와 같은 방법). 자세 사이는 행렬을 나눠 보간한다
import bpy, sys, re, json, os, numpy as np
from mathutils import Matrix, Vector, Quaternion
MECH = os.environ.get('MECH', 'nu'); NS = {'nu': 'nu', 'sazabi': 'sz'}[MECH]
P, out = sys.argv[sys.argv.index('--')+1:][:2]; sys.path.insert(0, P+'/source'); import textures as T
A = P+'/nu_gundam_resourcepack/assets/'+NS; F = P+'/nu_gundam_datapack/data/'+NS+'/function'; FPS = 24
read = lambda f: open(f'{F}/{f}.mcfunction', encoding='utf8').read()
X = Matrix([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]]); SEAT = float(re.search(r'summon item_display ~ ~([\d.]+)', read('spawn_here'))[1])
WEAP = {'shield', 'rifle', 'bazooka', 'saber', 'blade'}; isweap = lambda p: p in WEAP or p.startswith('funnel')
IMG = {}
def image(t):
    if t not in IMG:
        f = f'{A}/textures/item/{t}.png'; i = bpy.data.images.load(f); i.colorspace_settings.name = 'Non-Color'; w, h = i.size; a = np.empty(w*h*4, 'f4'); i.pixels.foreach_get(a); bpy.data.images.remove(i)
        a = np.round(a.reshape(h, w, 4)[::-1]*255).astype('u1')
        if os.path.exists(f+'.mcmeta'): a = a[:json.load(open(f+'.mcmeta'))['animation'].get('height', w)]
        if re.fullmatch(r'p\d+', t): a = T.edge_clean(a).round().astype('u1')      # 면 모양 페이지: 숨긴 모서리 선 -> 거리 알파
        IMG[t] = a
    return IMG[t]
def faces(model, tints):      # preview.py load 와 같은 읽기 (판 모델: 남쪽 면만)
    d = json.load(open(f'{A}/models/item/{model}.json')); o_ = []
    for e in d['elements']:
        (x0, y0, z0), (x1, y1, z1) = e['from'], e['to']; r = e['rotation']; o = Vector(r['origin'])
        R = Matrix.Rotation(np.radians(r['z']), 3, 'Z')@Matrix.Rotation(np.radians(r['y']), 3, 'Y')@Matrix.Rotation(np.radians(r['x']), 3, 'X')
        fc = e['faces']['south']; t = fc['texture'][1:]; im = image(t); h, w = im.shape[:2]; u0, v0, u1, v1 = fc['uv']
        us, vs = (u0*w/16, u1*w/16), (v0*h/16, v1*h/16); rr = (int(round(min(us))), int(round(min(vs))), max(1, int(round(max(us)))-int(round(min(us)))), max(1, int(round(max(vs)))-int(round(min(vs)))))
        ti = fc.get('tintindex'); col = tints[ti].get('default', 0xFFFFFF) if tints and ti is not None and ti < len(tints) else 0xFFFFFF
        o_.append(([(R@(Vector(q)-o)+o)/16-Vector((.5, .5, .5)) for q in ((x0,y1,z1),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1))], t, rr, [(us[0], vs[0]), (us[0], vs[1]), (us[1], vs[1]), (us[1], vs[0])], col & 0xFFFFFF, bool(e.get('light_emission'))))
    return o_
def atlas(keys):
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
num = lambda s: [float(x) for x in re.findall(r'-?[\d.]+(?=f)', s)]
parts = {}
for p, m in re.findall(NS+r'_p_(\w+)\],item:\{id:"minecraft:paper",count:1,components:\{"minecraft:item_model":"'+NS+r':(\w+)"', read('spawn_here')):
    it = json.load(open(f'{A}/items/{m}.json'))['model']; it = it.get('fallback', it); parts[p] = faces(it['model'].split('/')[-1], it.get('tints'))
cur = {}
def pose(*fs):      # 자세 함수 -> 부위 행렬 (블렌더 좌표), 숨김
    for f in fs:
        for p, s in re.findall(r''+NS+r'_p_(\w+)\].*?(transformation:\{translation.*?right_rotation)', read(f)):
            t, q, k = [num(re.search(n+r':(\[[^\]]*\])', s)[1]) for n in ('translation', 'left_rotation', 'scale')]
            cur[p] = (X@Matrix.Translation((0, SEAT, 0))@Matrix.Translation(t)@Quaternion((q[3], *q[:3])).to_matrix().to_4x4()@Matrix.Diagonal((*k, 1))@Matrix.Rotation(np.pi, 4, 'Y'), k[0] < .01)
    return {p: v for p, v in cur.items()}
def fp(v=0, leg='stand', r='stand', l='stand', h='mid', f='stow', j='off'):
    def fn(x):      # 조준 각도별로 나뉜 자세 (pose/v/r_rifle/0..12) 는 가운데(수평)
        d = f'{F}/pose/{v}/{x}'
        if os.path.isdir(d): n = sorted(int(q[:-11]) for q in os.listdir(d) if q.endswith('.mcfunction')); return f'pose/{v}/{x}/{n[len(n)//2]}'
        return f'pose/{v}/{x}' if os.path.exists(d+'.mcfunction') else None
    pose('spawn_here'); return pose(*[q for q in (fn(x) for x in ('body', 'h_'+h, 'leg_'+leg, 'r_'+r, 'l_'+l, 'f_'+f, 'j_'+j)) if q])
S0 = fp()
AN = {
    'idle': [(0, S0), (24, fp(r='idle', l='idle')), (48, S0)],
    'walk': [(0, fp(leg='walk_a', r='arm_a', l='arm_b')), (8, fp(leg='walk_b', r='arm_a', l='arm_b')), (16, fp(leg='walk_c', r='arm_b', l='arm_a')), (24, fp(leg='walk_d', r='arm_b', l='arm_a')), (32, fp(leg='walk_a', r='arm_a', l='arm_b'))],
    'fly': [(0, fp(1, 'fly', j='a')), (6, fp(1, 'fly_b', j='b')), (12, fp(1, 'fly', j='a'))],
    'climb': [(0, fp(leg='climb_a')), (12, fp(leg='climb_b')), (24, fp(leg='climb_a'))],
    'land': [(0, S0), (5, fp(2, 'crouch')), (16, fp(2, 'crouch')), (26, S0)],
    'guard': [(0, S0), (8, fp(l='guard')), (14, fp(l='guard_k')), (20, fp(l='guard')), (30, S0)],
    'head_look': [(0, S0), (10, fp(h='up')), (20, fp(h='down')), (30, fp(h='shake')), (40, S0)],
    'rifle': [(0, S0), (10, fp(r='rch_rifle')), (20, fp(r='rifle', l='aim', h='aim')), (24, fp(r='rifle_k', l='aim', h='aim')), (30, fp(r='rifle', l='aim', h='aim')), (34, fp(r='rifle_k', l='aim', h='aim')), (40, fp(r='rifle', l='aim', h='aim')), (50, fp(r='rce_rifle')), (60, S0)],
    'bazooka': [(0, S0), (10, fp(r='rch_bazooka')), (20, fp(r='bazooka', l='aim', h='aim')), (26, fp(r='bazooka_k', l='aim', h='aim')), (36, fp(r='bazooka', l='aim', h='aim')), (46, fp(r='rce_bazooka')), (56, S0)],
    'saber': [(0, S0), (10, fp(r='rch_saber')), (18, fp(r='saber')), (24, fp(r='swing_a')), (28, fp(r='swing_b')), (32, fp(r='swing_c')), (36, fp(r='swing_d')), (44, fp(r='saber')), (54, fp(r='rce_saber')), (64, S0)],
    'funnel': [(0, S0), (10, fp(f='launch')), (22, fp(f='orbit_a', r='rifle', l='raise')), (34, fp(f='orbit_b', r='rifle', l='raise')), (46, fp(f='orbit_a', r='rifle', l='raise')), (58, fp(f='launch')), (68, S0)],
}
def wx(P, dz=0., lean=0.):      # 몸 전체를 위로 dz(m) 올리고 허리를 중심으로 앞으로 lean 도 숙인다 (블렌더 좌표: 앞 -Y, 위 +Z)
    c = next((m.to_translation() for q, (m, h) in P.items() if q == 'waist' and not h), Vector((0, 0, 0)))
    W_ = Matrix.Translation((0, 0, dz))@Matrix.Translation(c)@Matrix.Rotation(np.radians(lean), 4, 'X')@Matrix.Translation(-c)
    return {q: (W_@m, h) for q, (m, h) in P.items()}
AN['takeoff'] = [(0, S0), (8, fp(2, 'crouch')), (12, fp(2, 'crouch', j='b')), (18, wx(fp(j='b'), 3., 4)), (28, wx(fp(1, 'fly', j='b'), 7.)), (36, wx(fp(1, 'fly', j='a'), 8.))]
AN['dash'] = [(0, wx(fp(1, 'fly_b', j='b'), 0, 39)), (8, wx(fp(1, 'fly', j='b'), .3, 36)), (16, wx(fp(1, 'fly_b', j='b'), 0, 39))]
# ---------- 장면 ----------
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; id = MECH
rest = {}      # 기준 자세: 서 있을 때, 숨어 있으면 처음 보이는 자세 (크기 0 행렬은 기준이 될 수 없다)
for p in parts:
    for ks in [[(0, S0)]]+list(AN.values()):
        hit = next((st[p][0] for _, st in ks if p in st and not st[p][1]), None)
        if hit is not None: rest[p] = hit; break
names = [p for p in parts if p in rest]
keys = {(t, r, col) for p in names for _, t, r, _, col, _ in parts[p]}; img, pos = atlas(keys); H, W = img.shape[:2]
tp = f'{out}/_{id}_tex.png'; os.makedirs(out, exist_ok=True); T.png(tp, img); bi = bpy.data.images.load(tp); bi.pack(); bi.name = id; bi.filepath_raw = ''; os.remove(tp)
def mat(glow):
    m = bpy.data.materials.new(id+('_glow' if glow else '')); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bi; tx.interpolation = 'Linear'; L(tx.outputs[0], b.inputs['Base Color'])
    rn = nt.nodes.new('ShaderNodeMath'); rn.operation = 'ROUND'; L(tx.outputs[1], rn.inputs[0]); L(rn.outputs[0], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = .55; b.inputs['Metallic'].default_value = .15
    if glow: L(tx.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 2.
    return m
MB, MG = mat(False), mat(True)
def piv(p): return rest[p].to_translation()
ad = bpy.data.armatures.new(id+'_rig'); rig = bpy.data.objects.new(id, ad); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
rb = ad.edit_bones.new('root'); rb.head = (0, 0, 0); rb.tail = (0, 1, 0)
for p in names: b = ad.edit_bones.new(p); b.head = piv(p); b.tail = piv(p)+Vector((0, 0, .6)); b.parent = rb
bpy.ops.object.mode_set(mode='OBJECT')
groups = {'body': [p for p in names if not isweap(p)]}; groups.update({p: [p] for p in names if isweap(p)})
for gn, ps in groups.items():
    if not ps: continue
    v = []; f = []; uv = []; mi = []; vg = {}
    for p in ps:
        vg[p] = []
        for vs, t, r, uvs, col, gl in parts[p]:
            x0, y0 = pos[(t, r, col)]; i = len(v); v += [tuple(rest[p]@Vector(q)) for q in vs]; f.append((i, i+1, i+2, i+3)); vg[p] += [i, i+1, i+2, i+3]
            uv += [((x0+uu-r[0])/W, 1-(y0+vv-r[1])/H) for uu, vv in uvs]; mi.append(1 if gl else 0)
    me = bpy.data.meshes.new(gn); me.from_pydata(v, [], f); me.uv_layers.new().data.foreach_set('uv', np.array(uv).ravel()); me.materials.append(MB); me.materials.append(MG); me.polygons.foreach_set('material_index', mi)
    ob = bpy.data.objects.new(gn, me); sc.collection.objects.link(ob); ob.parent = rig; mo = ob.modifiers.new('rig', 'ARMATURE'); mo.object = rig
    for p, ix in vg.items(): g = ob.vertex_groups.new(name=p); g.add(ix, 1., 'REPLACE')
# ---------- 애니메이션 ----------
pbs = rig.pose.bones; ad_ = rig.animation_data_create(); SM = Matrix.Diagonal((1e-3, 1e-3, 1e-3, 1))
def blend(a, b, k):      # 행렬 보간: 위치·크기 선형, 회전 구면
    la, ra, sa = a.decompose(); lb, rb_, sb = b.decompose(); return Matrix.LocRotScale(la.lerp(lb, k), ra.slerp(rb_, k), sa.lerp(sb, k))
for name, ks in AN.items():
    ac = bpy.data.actions.new(name); ac.use_fake_user = True; ad_.action = ac
    for (fa, pa), (fb, pb) in zip(ks, ks[1:]+[ks[-1]]):
        for f_ in (range(fa, fb) if fb > fa else [fa]):
            s = (f_-fa)/(fb-fa) if fb > fa else 0; s = s*s*(3-2*s)
            for p in names:
                (ma, ha), (mb, hb) = pa[p], pb[p]; hid = hb if s >= .5 else ha
                if hid: m_ = rest[p]
                elif ha or hb: m_ = mb if not hb else ma
                else: m_ = blend(ma, mb, s)
                D = m_@rest[p].inverted(); m2 = D@pbs[p].bone.matrix_local; pbs[p].matrix = m2@SM if hid else m2; bpy.context.view_layer.update()
                for c in ('location', 'rotation_quaternion', 'scale'): pbs[p].keyframe_insert(c, frame=f_)
ad_.action = None
for p in names: pbs[p].matrix_basis = Matrix.Identity(4)
bpy.ops.export_scene.gltf(filepath=f'{out}/{id}.glb', export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_skins=True, export_yup=True, export_apply=False, export_force_sampling=True, export_frame_step=1, export_optimize_animation_size=True, export_image_format='AUTO')
print('GLB', id, len(names), 'parts', W, 'x', H, 'tex', len(AN), 'clips', flush=True)
