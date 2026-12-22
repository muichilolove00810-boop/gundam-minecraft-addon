# 베드락 모델 눈으로 확인: blender -b --factory-startup --python bedrock_preview.py -- <gundam_rp> <그림 폴더> <id>[/지오메트리][:애니,애니...[@초][~시선각도]][+cockpit=등급] ...
# 게임과 같은 규칙으로 지오메트리·애니메이션·텍스처를 읽는다. +cockpit 이면 눈 위치에서 앞을 본다
import sys, os, json, bpy, numpy as np
from math import radians, sin, cos
from mathutils import Matrix, Vector
rp, out, *jobs = sys.argv[sys.argv.index('--')+1:]; rp, out = os.path.abspath(rp), os.path.abspath(out); os.makedirs(out, exist_ok=True); F = np.array([1, 1, -1.])
def rot(r): a, b, c = map(radians, (r[0], -r[1], -r[2])); X = np.array([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]]); Y = np.array([[cos(b), 0, sin(b)], [0, 1, 0], [-sin(b), 0, cos(b)]]); Z = np.array([[cos(c), -sin(c), 0], [sin(c), cos(c), 0], [0, 0, 1]]); return Z@Y@X
def val(v, t, pitch):
    if isinstance(v, dict):
        ks = sorted(v, key=float); T = [float(k) for k in ks]; return np.array([np.interp(t, T, [v[k][i] if isinstance(v[k], list) else v[k] for k in ks]) for i in range(3)])
    if isinstance(v, (int, float)): return np.array([v]*3, float)
    return np.array([(min(30, max(-40, pitch)) if isinstance(x, str) and '-40' in x else pitch if isinstance(x, str) else x) for x in v], float)
S = {'east': ((-1, 0, 0), (0, 0, 1), (0, 1, 0)), 'west': ((1, 0, 0), (0, 0, -1), (0, 1, 0)), 'north': ((0, 0, 1), (1, 0, 0), (0, 1, 0)), 'south': ((0, 0, -1), (-1, 0, 0), (0, 1, 0)), 'up': ((0, 1, 0), (-1, 0, 0), (0, 0, 1)), 'down': ((0, -1, 0), (-1, 0, 0), (0, 0, -1))}      # 바깥 방향, 그림의 오른쪽, 그림의 위 (저자 좌표)
def load(geo, tex, E, blend=False):
    d = json.load(open(f'{rp}/models/entity/{geo}.geo.json'))['minecraft:geometry'][0]; tw, th = d['description']['texture_width'], d['description']['texture_height']; T = {}; V = []; UV = []
    for b in d['bones']:
        P, t, h = T[b['parent']] if b.get('parent') else (np.eye(3), np.zeros(3), False); e = E.get(b['name'], {}); p = np.array(b['pivot'])*F; M = P@rot(e.get('rotation', (0, 0, 0))); dl = np.array(e.get('position', (0, 0, 0)))*F; T[b['name']] = (M, P@(p+dl)+t-M@p, h or not np.any(np.array(e.get('scale', 1)))); M, t, h = T[b['name']]
        if h: continue
        for c in b.get('cubes', []):
            s = np.array(c['size'], float); m = (np.array(c['origin'])+s/2)*F; R = rot(c['rotation']) if 'rotation' in c else np.eye(3)
            for sd, u in c['uv'].items():
                n, r, up = map(np.array, S[sd]); ctr = m+R@(n*s/2); a = R@(r*s/2); w = R@(up*s/2); (x, y), (q, k) = u['uv'], u['uv_size']
                if sd in ('up', 'down'): x, y, q, k = x+q, y+k, -q, -k
                V += [M@v+t for v in (ctr-a-w, ctr+a-w, ctr+a+w, ctr-a+w)]; UV += [(x/tw, 1-(y+k)/th), ((x+q)/tw, 1-(y+k)/th), ((x+q)/tw, 1-y/th), (x/tw, 1-y/th)]
    V = np.array(V)/16; me = bpy.data.meshes.new('m'); me.from_pydata([(v[0], -v[2], v[1]) for v in V], [], [(i, i+1, i+2, i+3) for i in range(0, len(V), 4)]); l = me.uv_layers.new()
    for i, q in enumerate(UV): l.data[i].uv = q
    mt = bpy.data.materials.new('t'); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(f'{rp}/textures/entity/{tex}.png'); im.interpolation = 'Closest'; em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); o = nt.nodes.new('ShaderNodeOutputMaterial'); L = nt.links.new
    g = nt.nodes.new('ShaderNodeNewGeometry'); ml = nt.nodes.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; sb = nt.nodes.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; sb.inputs[0].default_value = 1; L(g.outputs['Backfacing'], sb.inputs[1]); L(im.outputs['Alpha'], ml.inputs[0]); L(sb.outputs[0], ml.inputs[1])
    if blend: ml.inputs[1].default_value = 1; nt.links.remove(ml.inputs[1].links[0])
    dt = nt.nodes.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; dt.inputs[1].default_value = (-.35, -.5, .79); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[3].default_value = .45; L(g.outputs['Normal'], dt.inputs[0]); L(dt.outputs['Value'], mr.inputs[0]); L(im.outputs['Color'], em.inputs[0]); L(mr.outputs[0], em.inputs[1])
    L(ml.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); mt.surface_render_method = 'BLENDED' if blend else 'DITHERED'; me.materials.append(mt); ob = bpy.data.objects.new('o', me); bpy.context.collection.objects.link(ob); return V
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'; sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.35, .55, .85, 1); sc.eevee.taa_render_samples = 4; cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .05; cam.data.clip_end = 500
for j in jobs:
    for o in [o for o in bpy.data.objects if o.type == 'MESH']: bpy.data.objects.remove(o)
    ck = None; j0 = j
    if '+cockpit=' in j: j, ck = j.split('+cockpit=')
    pitch = 0.
    if '~' in j: j, p = j.split('~'); pitch = float(p)
    t = 0.
    if '@' in j: j, q = j.split('@'); t = float(q)
    id, _, an = j.partition(':'); id, _, geo = id.partition('/'); geo = geo or id; an = an or 'stand,hold_none,left_stand,funnel_stow,jet_off'; E = {}; A = json.load(open(f'{rp}/animations/{id}.animation.json', encoding='utf8'))['animations']
    for a in ['look']*('tf_' not in an)+an.split(','):
        d = A[f'animation.gundam.{id}.{a}']; tt = (min(60, max(-60, pitch))+60)*.01 if 'anim_time_update' in d else t
        for n, e in d['bones'].items(): E.setdefault(n, {}).update({k: val(v, tt, pitch) for k, v in e.items()})
    r = sc.render; V = np.zeros((1, 3)) if ck else load(geo, geo, E)      # 게임에서도 조종석 시점이면 자기 기체를 숨긴다
    if ck:
        load('cockpit_'+ck, 'cockpit', {}, True); load('display_'+ck, 'display', {'display': {'rotation': (pitch, 0, 0)}}, True); g = json.load(open(f'{rp}/models/entity/display_{ck}.geo.json'))['minecraft:geometry'][0]['bones'][0]['pivot']
        cam.data.type = 'PERSP'; cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = radians(70); cam.location = (0, 0, g[1]/16); f = Vector((0, -cos(radians(pitch)), -sin(radians(pitch)))); cam.rotation_euler = f.to_track_quat('-Z', 'Y').to_euler(); r.resolution_x, r.resolution_y = 960, 540
    else:
        lo, hi = V.min(0), V.max(0); c = (lo+hi)/2; cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(hi[1]-lo[1], hi[0]-lo[0], hi[2]-lo[2])*1.08; f = Vector((.62, .75, -.16)).normalized(); cam.location = Vector((c[0], -c[2], c[1]))-f*150; cam.rotation_euler = f.to_track_quat('-Z', 'Y').to_euler(); r.resolution_x = r.resolution_y = 420
    r.filepath = f"{out}/{j0.replace(':', '_').replace('/', '~').replace(',', '-').replace('=', '_')[:90]}.png"; bpy.ops.render.render(write_still=True); print('PV', j0, '발', round(float(V[:, 1].min()), 2), '머리', round(float(V[:, 1].max()), 2))
