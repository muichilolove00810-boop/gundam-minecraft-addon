# 내보낸 마인크래프트 모델 JSON + 데이터팩 transformation 을 그대로 읽어 블렌더에서 재현 렌더
# blender -b --factory-startup --python preview.py -- <프로젝트 폴더> <출력 폴더> [이름필터...]
import bpy, sys, re, json, os, numpy as np
from mathutils import Matrix, Vector, Quaternion
MECH = os.environ.get('MECH', 'nu'); NS, PRE = {'nu': ('nu', 'mc_'), 'sazabi': ('sz', 'sz_')}[MECH]
P, out, *flt = sys.argv[sys.argv.index('--')+1:]
A = P+'/nu_gundam_resourcepack/assets/'+NS; F = P+'/nu_gundam_datapack/data/'+NS+'/function'
bpy.ops.wm.open_mainfile(filepath=P+'/blender/nu.blend'); sc = bpy.context.scene; sc.eevee.taa_render_samples = 32
for o in list(sc.objects):
    if o.type == 'MESH' and o.name != 'floor': bpy.data.objects.remove(o)
read = lambda f: open(f'{F}/{f}.mcfunction', encoding='utf8').read()
X = Matrix([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]])
SEAT = float(re.search(r'summon item_display ~ ~([\d.]+)', read('spawn_here'))[1])
sys.path.insert(0, P+'/source'); import textures as T_
mats = {}; objs = {}
def mat(n, glow, tint=16777215):      # tint: 아이템 정의의 도색 틴트 (게임처럼 텍스처에 곱한다)
    k = (n, glow, tint)
    if k not in mats:
        fp = f'{A}/textures/item/{n}.png'; m = bpy.data.materials.new(f'mc_{n}_{glow}_{tint}'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(fp, check_existing=True); t.interpolation = 'Linear' if re.fullmatch(r'p\d+', n) else 'Closest'
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*[(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in ((tint >> 16)/255, (tint >> 8 & 255)/255, (tint & 255)/255)], 1)
        L(t.outputs[0], mx.inputs[6]); L(mx.outputs[2], b.inputs['Base Color'])
        if re.fullmatch(r'p\d+', n): T_.edge_image(t.image, np); gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .5; L(t.outputs[1], gt.inputs[0]); L(gt.outputs[0], b.inputs['Alpha'])      # 면 모양 페이지: 가장자리 거리 알파 (item.fsh 와 같다)
        else: L(t.outputs[1], b.inputs['Alpha'])
        b.inputs['Roughness'].default_value = .9; b.inputs['Specular IOR Level'].default_value = .08
        if glow: L(mx.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = {15: 1.1, 14: .9}.get(glow, .3)
        fr = 1
        if os.path.exists(fp+'.mcmeta'): fr = t.image.size[1]//json.load(open(fp+'.mcmeta'))['animation']['height']
        mats[k] = (m, fr)
    return mats[k]
def load(p, name=None, tints=None):
    d = json.load(open(f'{A}/models/item/{p}.json')); v = []; f = []; uv = []; mi = []; ms = []
    for e in d['elements']:
        (x0,y0,z0), (x1,y1,z1) = e['from'], e['to']; r = e['rotation']; o = Vector(r['origin'])
        R = Matrix.Rotation(np.radians(r['z']), 3, 'Z')@Matrix.Rotation(np.radians(r['y']), 3, 'Y')@Matrix.Rotation(np.radians(r['x']), 3, 'X')
        fc = e['faces']['south']; ti = fc.get('tintindex'); m, fr = mat(fc['texture'][1:], e.get('light_emission', 0), tints[ti].get('default', 16777215) if tints and ti is not None and ti < len(tints) else 16777215); u0,v0,u1,v1 = [c/16 for c in fc['uv']]; v0, v1 = v0/fr, v1/fr
        i = len(v); v += [(R@(Vector(q)-o)+o)/16-Vector((.5,.5,.5)) for q in ((x0,y1,z1),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1))]; f.append((i,i+1,i+2,i+3))
        uv += [(u0,1-v0),(u0,1-v1),(u1,1-v1),(u1,1-v0)]
        if m not in ms: ms.append(m)
        mi.append(ms.index(m))
    me = bpy.data.meshes.new(p); me.from_pydata(v, [], f); l = me.uv_layers.new(); l.data.foreach_set('uv', np.array(uv).ravel())
    for m in ms: me.materials.append(m)
    me.polygons.foreach_set('material_index', mi); o = bpy.data.objects.new(p, me); sc.collection.objects.link(o); objs[name or p] = o; return o
num = lambda s: [float(x) for x in re.findall(r'-?[\d.]+(?=f)', s)]
def pose(*fs):
    for f in fs:
        for p, s in re.findall(r''+NS+r'_p_(\w+)\].*?(transformation:\{translation.*?right_rotation)', read(f)):
            t, q, k = [num(re.search(n+r':(\[[^\]]*\])', s)[1]) for n in ('translation', 'left_rotation', 'scale')]
            objs[p].matrix_world = X@Matrix.Translation((0,SEAT,0))@Matrix.Translation(t)@Quaternion((q[3],*q[:3])).to_matrix().to_4x4()@Matrix.Diagonal((*k,1))@Matrix.Rotation(np.pi, 4, 'Y')
            objs[p].hide_render = k[0] < .01
for p, m in re.findall(NS+r'_p_(\w+)\],item:\{id:"minecraft:paper",count:1,components:\{"minecraft:item_model":"'+NS+r':(\w+)"', read('spawn_here')):
    it = json.load(open(f'{A}/items/{m}.json'))['model']; it = it.get('fallback', it); load(it['model'].split('/')[-1], p, it.get('tints'))
cam = sc.camera; r = sc.render
def shot(n, az, el, dist, t, size=(1280,1000), lens=50):
    if flt and not any(x in n for x in flt): return
    r.resolution_x, r.resolution_y = size; cam.data.lens = lens; a, e = np.radians(az), np.radians(el); t = Vector(t)
    cam.location = t+Vector((np.sin(a)*np.cos(e), -np.cos(a)*np.cos(e), np.sin(e)))*dist
    cam.rotation_euler = (t-cam.location).to_track_quat('-Z', 'Y').to_euler(); r.filepath = f'{out}/{n.replace("mc_", PRE)}.png'; bpy.ops.render.render(write_still=True)
pose('spawn_here'); C = (1.5,0,13)
if flt == ['icon']:      # 크리에이티브 탭 아이콘
    sys.path.insert(0, P+'/source'); import classes; bpy.data.objects['floor'].hide_render = True
    for o in objs.values(): o.hide_render = o is not objs['head']
    bpy.context.view_layer.update(); classes.frame([objs['head']], cam, bpy, np, Vector); classes.icon(r, bpy, np, out, MECH); sys.exit()
if flt == ['bust']:      # 머리 쪽을 크게, 상체까지 (ms_preview.py --bust 와 같은 구도)
    flt = []; bpy.context.view_layer.update(); vis = [o for o in objs.values() if not o.hide_render]; lo = min((o.matrix_world@Vector(b))[2] for o in vis for b in o.bound_box)
    top = max((objs['head'].matrix_world@Vector(b))[2] for b in objs['head'].bound_box); span = (top-lo)*.58      # ms_preview.py --bust 와 같은 구도: 머리 위에서 몸 58% 까지
    shot('mc_bust', -30, -3, span*1.08/2/np.tan(np.radians(19.8))+2, (0.5, 0, top-span*.47), size=(960, 1200)); os.replace(f'{out}/{PRE}bust.png', f'{out}/{MECH}.png'); sys.exit()
shot('mc_01_stand', -28, 5, 52, C); shot('mc_02_back', 205, 8, 62, (3,0,14)); shot('mc_03_head', -24, 4, 17, (0,0,19.3))
def V(v, *n): pose(*[f'pose/{v}/{x}' for x in n])
V(0, 'leg_walk_a', 'r_rifle'); shot('mc_04_rifle', -50, 4, 52, (0,-2,13))
V(0, 'leg_stand', 'r_bazooka'); shot('mc_05_bazooka', -40, 6, 48, (0,-2,14))
V(0, 'r_saber'); shot('mc_06_saber', -28, 5, 58, (-1,-3,14))
V(0, 'r_rifle', 'l_raise', 'f_orbit_a'); shot('mc_07_funnel', -25, 4, 66, (0,0,15))
V(0, 'f_stow', 'l_guard'); shot('mc_08_guard', -25, 4, 52, C)
V(0, 'leg_climb_a', 'r_stand', 'l_stand'); shot('mc_09_climb', -60, 4, 52, C)
V(1, 'body', 'h_mid', 'leg_fly', 'r_rifle', 'l_stand', 'f_stow'); shot('mc_10_boost', -62, 4, 56, (0,0,13))
V(2, 'body', 'h_mid', 'leg_crouch', 'r_stand', 'l_stand', 'f_stow'); shot('mc_11_landing', -50, 4, 52, (1,0,12))
V(0, 'body', 'h_mid', 'leg_stand', 'r_rch_rifle', 'l_stand', 'f_launch'); shot('mc_12_swap_launch', -100, 8, 62, (2,0,15))
V(0, 'r_rch_saber', 'f_stow'); shot('mc_13_draw_saber', -50, 8, 48, (0,0,15))
# 1인칭 조종석 (손 아이템은 세로 시야각 70도로 그려짐)
if not flt or any('cockpit' in f for f in flt):
    for o in objs.values(): o.hide_render = True
    for n in ('ck_base', 'ck_scr_rifle', 'ck_l_f', 'ck_r_p'):
        o = load(n); t = json.load(open(f'{A}/models/item/{n}.json'))['display']['firstperson_lefthand']['translation']
        o.matrix_world = X@Matrix.Translation((0,60,0))@Matrix.Translation((-.56-t[0]/16, -.52+t[1]/16, -.72+t[2]/16))@Matrix.Scale(2, 4)      # 왼손: x 반전 + 손 위치
    cam.matrix_world = X@Matrix.Translation((0,60,0)); cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = np.radians(70); cam.data.clip_start = .05
    r.resolution_x, r.resolution_y = 1600, 900; r.filepath = f'{out}/{PRE}00_cockpit.png'; bpy.ops.render.render(write_still=True)
