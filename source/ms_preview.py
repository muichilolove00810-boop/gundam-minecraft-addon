# 218기 미리보기: 내보낸 모델 JSON 을 그대로 읽어 8기씩 한 장(정면+후면)으로 렌더
# blender -b --factory-startup --python ms_preview.py -- <리소스팩> <메타 폴더> <출력 폴더> <세계관> [id...] [--pose 자세이름]
# --icon: 시트 대신 아이템 아이콘(머리만, 투명 배경, 64px)을 <출력 폴더>/<id>.png 로
import sys, os, re, json, bpy, numpy as np
os.environ['MECH'] = 'base'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M, transform as TR, classes as CLX, copy, textures as T_
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--')+1:]; rp, metad, out, uni, *ids = a; pz = 'stand'
if '--pose' in ids: i = ids.index('--pose'); pz = ids[i+1]; del ids[i:i+2]
TF_ = float(os.environ.get('OPEN', 1)); ICON = '--icon' in ids; BUST = '--bust' in ids; ids = [i for i in ids if i not in ('--icon', '--bust')]      # --bust: 기체마다 머리 쪽을 크게, 상체까지 보이게 한 장 (<출력>/<id>.png)
rp, metad, out = map(os.path.abspath, (rp, metad, out)); A = rp+'/assets/ms'; meta = json.load(open(f'{metad}/{uni}.json', encoding='utf8')); fm_ = f'{metad}/_forms_{uni}.json'; ids = ids or list(meta); meta.update(json.load(open(fm_, encoding='utf8')) if os.path.exists(fm_) else {}); Q = 23.4/16
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; r.engine = [e.identifier for e in r.bl_rna.properties['engine'].enum_items if 'EEVEE' in e.identifier][0]; sc.eevee.taa_render_samples = 8
W, H = (128, 128) if ICON else ((1200, 960) if pz.startswith('tf') else (960, 1200)) if BUST else (460, 300) if uni == 'sh' else (300, 380); S_ = float(os.environ.get('SCALE', 1)); W, H = (W, H) if ICON or BUST else (int(W*S_), int(H*S_)); sc.eevee.taa_render_samples = 64 if BUST else 8; r.film_transparent = ICON; r.resolution_x, r.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .66, .72, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
for e, rx, rz in ((2.6, 50, -35), (1.2, 60, 150)): l = bpy.data.lights.new('s', 'SUN'); l.energy = e; o = bpy.data.objects.new('s', l); o.rotation_euler = np.radians([rx, 0, rz]); sc.collection.objects.link(o)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
X = Matrix([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]]); mats = {}
def mat(t, g):
    if (t, g) not in mats:
        m = bpy.data.materials.new(t); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(f'{A}/textures/item/{t}.png' if '/' in t else f'{A}/textures/item/{t}.png', check_existing=True); tx.image.colorspace_settings.name = 'sRGB'; tx.interpolation = 'Closest'
        at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        L(tx.outputs[0], mx.inputs[6]); L(at.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs['Base Color'])
        if re.fullmatch(r'[a-z_]+\d+', t):      # 면 모양 페이지: 가장자리 거리 알파를 이어 읽어 0.5 에서 자른다 (게임 item.fsh 와 같다)
            T_.edge_image(tx.image, np); tx.interpolation = 'Linear'; gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .5; L(tx.outputs[1], gt.inputs[0]); L(gt.outputs[0], b.inputs['Alpha'])
        else: L(tx.outputs[1], b.inputs['Alpha'])
        b.inputs['Roughness'].default_value = .8; b.inputs['Specular IOR Level'].default_value = .1
        if g: L(mx.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.
        mats[t, g] = m
    return mats[t, g]
lin = lambda c: [(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in c]
def load(id, p, tints, Rw, tw, k):
    d = json.load(open(f'{A}/models/item/{id}/{p.lower()}.json')); v = []; f = []; uv = []; mi = []; ms = []; cols = []
    for e in d['elements']:
        (x0,y0,z0), (x1,y1,z1) = e['from'], e['to']; q = e['rotation']; o = Vector(q['origin']); R = Matrix.Rotation(np.radians(q['z']), 3, 'Z')@Matrix.Rotation(np.radians(q['y']), 3, 'Y')@Matrix.Rotation(np.radians(q['x']), 3, 'X')
        S = {'south': ((x0,y1,z1),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1)), 'north': ((x1,y1,z0),(x1,y0,z0),(x0,y0,z0),(x0,y1,z0)), 'east': ((x1,y1,z1),(x1,y0,z1),(x1,y0,z0),(x1,y1,z0)), 'west': ((x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)), 'up': ((x0,y1,z0),(x0,y1,z1),(x1,y1,z1),(x1,y1,z0)), 'down': ((x0,y0,z1),(x0,y0,z0),(x1,y0,z0),(x1,y0,z1))}
        for s, fc in e['faces'].items():
            m = mat(d['textures'][fc['texture'][1:]].split('ms:item/')[-1], bool(e.get('light_emission'))); u0, v0, u1, v1 = [c/16 for c in fc['uv']]; i = len(v); v += [(R@(Vector(q_)-o)+o-Vector((8,8,8)))/Q for q_ in S[s]]; f.append((i,i+1,i+2,i+3)); uv += [(u0,1-v0),(u0,1-v1),(u1,1-v1),(u1,1-v0)]
            if m not in ms: ms.append(m)
            mi.append(ms.index(m)); t = tints[fc['tintindex']]; cols += [(*lin([(t>>16)/255, (t>>8&255)/255, (t&255)/255]), 1)]*4
    me = bpy.data.meshes.new(p); me.from_pydata(v, [], f); l = me.uv_layers.new(); l.data.foreach_set('uv', np.array(uv).ravel()); ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', np.array(cols).ravel())
    for m in ms: me.materials.append(m)
    me.polygons.foreach_set('material_index', mi); o = bpy.data.objects.new(p, me); sc.collection.objects.link(o)
    T4 = Matrix.Identity(4)
    for i in range(3):
        for j in range(3): T4[i][j] = Rw[i, j]
        T4[i][3] = tw[i]
    o.matrix_world = X@T4@Matrix.Rotation(np.pi, 4, 'Y'); return o
def pose(mel):
    r_ = {'stand': 'mstand' if mel else 'stand'}.get(pz, pz); o = {'funnel': 'orbit_a'}.get(pz, 'stow'); p = {**M.LEGS['stand' if pz != 'walk' else 'walk_a'], **M.RIGHT[r_ if r_ in M.RIGHT else 'stand'], **M.LEFT['guard' if pz == 'guard' else 'stand'], **M.HEAD['mid'], **M.FUN[o], **M.JET['off' if pz != 'boost' else 'a']}; p['_body'] = M.BODY[0]
    if pz == 'down':      # 쓰러진 자세 (ms_engine.py _down 과 같은 값)
        p = {k: dict(v) for k, v in p.items() if k != '_body'}; p['_body'] = (-9.6, -78)
        for k, d in (('uarmL', (-30, 0, 40)), ('uarmR', (-30, 0, -40)), ('thighL', (12, 0, 6)), ('thighR', (17, 0, -6))): p.setdefault(k, {}); p[k]['r'] = tuple(a+b for a, b in zip(p[k].get('r', (0, 0, 0)), d))
    return M.world(p)
def tfpose(id, mel):      # --pose tf | tf:alt | tf.50 (변신 중간)
    d = TR.POSES[TR.TF[id]]; k = TR.TF[id]
    if pz.startswith('tf.') and k in TR.STAGES: return TR.world(TR.STAGES[k][min(2, int(float(pz[2:])*4)-1)])
    if ':' in pz: return TR.world(d[pz.split(':')[1]])
    P = d['main'] if pz == 'tf' else TR.stage({**M.LEGS['stand'], **M.RIGHT['mstand' if mel else 'stand'], **M.LEFT['stand'], **M.HEAD['mid'], **M.FUN['stow'], **M.JET['off'], '_body': (0, 0)}, d['main'], float(pz[2:]))
    if mel: P = {**P, 'saber': dict(TR.MEL), 'blade': {}} if pz == 'tf' or float(pz[2:]) >= .5 else P
    return TR.world(P)
J0 = dict(M.J); T0 = {t: copy.deepcopy(getattr(M, t)) for t in ('LEGS', 'RIGHT', 'LEFT', 'HEAD', 'FUN')}
for i in ids: TR.register(meta[i])
if pz.startswith('tf'): ids = [i for i in ids if i in TR.TF]
cells = []
for id in ids:
    u = meta[id]; M.J.clear(); M.J.update(J0); [setattr(M, t, copy.deepcopy(T0[t])) for t in T0]; CLX.apply(M, CLX.info(metad, u['cls'])[2]); CLX.tall(M, u, TF_); TR.register(u)
    Wd = tfpose(id, u['mel']) if pz.startswith('tf') else pose(u['mel']); obs = []
    for p, t in u['parts'].items():
        R, t_, hide = Wd[p]
        if hide: continue
        piv = np.array(M.J[p][2], float); obs.append(load(id, p, t, R, R@piv+t_, 1))
        if p in u.get('eqp', ()) and os.environ.get('EQ', '1') == '1':      # 추가 장비 (equip.py): 아이템 정의의 두 번째 모델 색
            x_ = json.load(open(f'{A}/items/{id}/{p.lower()}.json'))['model']['models'][1]['on_true']; tx_ = {d_['index']: d_['default'] for d_ in x_['tints']}
            obs.append(load(id, p+'_x', [tx_.get(i, 0xFFFFFF) for i in range(max(tx_)+1)], R, R@piv+t_, 1))
    bpy.context.view_layer.update(); P = np.array([o.matrix_world@Vector(c) for o in obs for c in o.bound_box]); lo, hi = P.min(0), P.max(0); size = max(hi[2]-lo[2], (hi[0]-lo[0])*H/W*.98, 22)*1.04; c = Vector(((lo[0]+hi[0])/2, 0, (lo[2]+hi[2])/2)); cam.data.ortho_scale = size
    if os.environ.get('ZOOM'): fy, fr = map(float, os.environ['ZOOM'].split(',')); c = Vector((c[0], 0, lo[2]+(hi[2]-lo[2])*fy)); cam.data.ortho_scale = size*fr      # 확인용 확대: ZOOM=높이비율,배율
    if u.get('ship') and not ICON: Vs = [o.matrix_world@v.co for o in obs for v in o.data.vertices]; c = (lo+hi)/2; c = Vector(c)
    if BUST:      # 머리를 위쪽 1/4 에 두고 허리까지: 비스듬한 정면, 살짝 아래에서
        Hh = hi[2]-lo[2]; top = hi[2]
        if pz.startswith('tf') or (u.get('form_of') and os.environ.get('FULL')):      # 변신 형태: 기체 전체가 들어오게, 비스듬히 위에서
            x, e = np.radians(-38), np.radians(16); Vs = [o.matrix_world@v.co for o in obs for v in o.data.vertices]; c = Vector((lo+hi)/2)
            rt = Vector((np.cos(x), np.sin(x), 0)); up = Vector((-np.sin(x)*np.sin(e), np.cos(x)*np.sin(e), np.cos(e)))
            cam.data.ortho_scale = 1.12*max(2*max(abs((q-c)@rt) for q in Vs), 2*max(abs((q-c)@up) for q in Vs)*W/H)
        elif not u.get('ship'):
            hd = [o for o in obs if o.name.split('.')[0] == 'head']
            if hd: top = (max((o.matrix_world@Vector(b))[2] for o in hd for b in o.bound_box))
            span = (top-lo[2])*.58; c = Vector(((lo[0]+hi[0])/2, 0, top-span*.47)); cam.data.ortho_scale = span*1.08; x, e = np.radians(-30), np.radians(-3)
        else: cam.data.ortho_scale = size*.9; x, e = np.radians(-50), np.radians(22)
        cam.location = c+Vector((np.sin(x)*np.cos(e), -np.cos(x)*np.cos(e), np.sin(e)))*80; cam.rotation_euler = (c-cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_end = 300
        r.image_settings.file_format = 'PNG'; r.filepath = f'{out}/{id}.png'; bpy.ops.render.render(write_still=True)
        for o in obs: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
        continue
    if ICON:
        hd = [o for o in obs if o.name.split('.')[0] == 'head' and not u.get('ship')] or obs
        for o in obs: o.hide_render = o not in hd
        CLX.frame(hd, cam, bpy, np, Vector)
        if os.environ.get('HEAD'):      # 확인용: 머리를 크게 (HEAD=픽셀). 비스듬한 앞과 정면 두 장
            r.resolution_x = r.resolution_y = int(os.environ['HEAD']); r.film_transparent = False; r.image_settings.file_format = 'PNG'; r.filepath = f'{out}/{id}_head.png'; bpy.ops.render.render(write_still=True)
            ce = Vector(np.mean([o.matrix_world@Vector(b) for o in hd for b in o.bound_box], 0)); cam.location = ce+Vector((0, -60, 0)); cam.rotation_euler = (ce-cam.location).to_track_quat('-Z', 'Y').to_euler(); r.filepath = f'{out}/{id}_head_f.png'; bpy.ops.render.render(write_still=True)
        else: CLX.icon(r, bpy, np, out, id)
        for o in obs: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
        continue
    im = []
    for az in ((-50, 140) if u.get('ship') else (-28, 208)):
        x, e = np.radians(az), np.radians(22 if u.get('ship') else 6);
        if u.get('ship'): rt = Vector((np.cos(x), np.sin(x), 0)); up = Vector((-np.sin(x)*np.sin(e), np.cos(x)*np.sin(e), np.cos(e))); cam.data.ortho_scale = 2.08*max(max(abs((q-c)@rt) for q in Vs), max(abs((q-c)@up) for q in Vs)*W/H)
        cam.location = c+Vector((np.sin(x)*np.cos(e), -np.cos(x)*np.cos(e), np.sin(e)))*80; cam.rotation_euler = (c-cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_end = 300
        r.filepath = f'{out}/_t_{uni}.png'; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(r.filepath); im.append(np.array(i.pixels[:]).reshape(H, W, 4)); bpy.data.images.remove(i)
    g = np.concatenate(im, 1); g[:, -2:] = 0; g[:2] = 0; cells.append(g)
    for o in obs: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
if ICON or BUST: print('PV', 'bust' if BUST else 'icon', uni, len(ids)); sys.exit()
os.remove(f'{out}/_t_{uni}.png')
for k in range(0, len(cells), 8):
    g = cells[k:k+8]; n = min(4, len(g)); g += [np.full_like(g[0], .7)]*(-len(g) % n); rows = [np.concatenate(g[i:i+n], 1) for i in range(0, len(g), n)]; img = np.concatenate(rows[::-1], 0); h, w_ = img.shape[:2]; o = bpy.data.images.new('o', w_, h); o.pixels = img.astype('f4').ravel(); o.file_format = 'PNG'; o.save(filepath=f'{out}/ms_{uni}_{"" if len(ids) == len(meta) else "sel_"}{k//8+1}{"" if pz == "stand" else "_"+pz.replace(":", "_").replace(".", "")}.png'); print('PV', k, ids[k:k+8])
