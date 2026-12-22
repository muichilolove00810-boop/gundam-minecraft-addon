# 외부 기체 팩 가져오기 + 모델 검사: blender -b --python ms_import.py -- <리소스팩> <메타 폴더> [--check] [--only <기체 id>...] [--report 파일]
# Blockbench(.bbmodel, Java .json) 는 큐브 요소를 그대로, OBJ 는 복셀로 바꿔 공용 엔진 형식(파트별 모델 + 메타)으로 내보낸다.
# 좌표: 모델(앞 = north, -z) -> 저자 좌표(22m 골격, y 위, z 앞, x 기체 왼쪽) -> 파트 아이템 모델(관절 중심)
import sys, os, json, zlib, struct, base64, re, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mechpack as MP, classes as CLX, mech_base as JB
from kit import rotm
a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
rp, metad = os.path.abspath(a[0]), os.path.abspath(a[1]); CHECK = '--check' in a
ONLY = []
if '--only' in a:
    for x in a[a.index('--only')+1:]:
        if x.startswith('--'): break
        ONLY.append(x)
REPORT = a[a.index('--report')+1] if '--report' in a else None
A = f'{rp}/assets/ms'; FLIP = np.diag([-1., 1., -1.]); Q = 23.4/16; REACH = 16.
STD_J = {p: (v[0], np.array(v[1], float), np.array(v[2], float)) for p, v in JB.J.items()}
GUI = {'rifle': (0, -90, -35), 'saber': (0, -60, -45), 'bazooka': (0, -90, -35), 'funnel0': (0, 205, -35), 'torso': (12, 205, 0), 'head': (8, 205, 0), 'shield': (0, -60, -20)}
HIDE = {'scale': [0, 0, 0]}
rd = lambda v, k=4: [round(float(x), k)+0. for x in v]
def euler(R):
    y = np.arcsin(np.clip(-R[2, 0], -1, 1))
    if abs(R[2, 0]) < .99999: return np.degrees([np.arctan2(R[2, 1], R[2, 2]), y, np.arctan2(R[1, 0], R[0, 0])])
    return np.degrees([np.arctan2(-R[1, 2], R[1, 1]), y, 0])
def png(path, a):
    a = np.clip(a, 0, 255).astype(np.uint8); h, w, c = a.shape; raw = b''.join(b'\0'+a[i].tobytes() for i in range(h))
    ck = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n'+ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6 if c == 4 else 2, 0, 0, 0))+ck(b'IDAT', zlib.compress(raw, 9))+ck(b'IEND', b''))
def png_size(b):
    if b[:8] != b'\x89PNG\r\n\x1a\n': return None
    return struct.unpack('>II', b[16:24])
YAW = {'north': 0, 'south': 180, 'east': 90, 'west': -90}
SEG = [('torso', (0, 14.9, 0), (0, 19.6, 0), 2.6), ('waist', (0, 14.9, 0), (0, 12.0, 0), 2.2), ('head', (0, 20.2, 0), (0, 22.4, 0), 1.6)]+[
    (n+k, (s*a[0], a[1], a[2]), (s*b[0], b[1], b[2]), r) for k, s in (('L', 1), ('R', -1)) for n, a, b, r in (('hood', (3.0, 18.6, 0), (4.6, 18.8, 0), 1.6), ('uarm', (3.8, 18.4, 0), (4.1, 15.4, 0), 1.2), ('farm', (4.1, 15.4, 0), (4.2, 10.4, 0), 1.2),
                                                                             ('thigh', (1.5, 12.2, 0), (1.95, 8.3, 0), 1.4), ('shin', (1.95, 8.3, 0), (2.15, 2.2, 0), 1.4), ('foot', (2.15, 2.0, 0), (2.15, 0, 1.5), 1.4))]
def auto_part(P):      # 사람형 골격에서 가장 가까운 뼈 (P: N x 3 저자 좌표)
    best = np.full(len(P), 1e9); out = np.zeros(len(P), int)
    for i, (_, a, b, r) in enumerate(SEG):
        a, b = np.array(a, float), np.array(b, float); d = b-a; t = np.clip(((P-a)@d)/max(d@d, 1e-9), 0, 1); dist = np.linalg.norm(P-(a+t[:, None]*d), axis=1)/r
        m = dist < best; best[m] = dist[m]; out[m] = i
    return [SEG[i][0] for i in out]
class Mech:
    def __init__(s, m, pack):
        s.m, s.pack, s.E, s.W = m, pack, [], []; s.id = m['id']; s.path = os.path.join(m['_dir'], m['model']); s.ext = s.path.lower().rsplit('.', 1)[-1]
        s.upm = float(m.get('units_per_meter') or (1 if s.ext == 'obj' else 16)); s.G = rotm(0, YAW[m.get('front', 'north')], 0); s.bonemap = {k: v for k, v in (m.get('bones') or {}).items() if v}
        s.els = []; s.piv_px = {}; s.locs = {}; s.tex = []; s.anims = []; s.glow = set(m.get('glow_bones') or [])
    # ---------- 읽기 ----------
    def tex_file(s, ref):
        """텍스처 참조 -> png 바이트"""
        t = (s.m.get('textures') or {}).get(ref) or ref
        for c in (t, t+'.png', os.path.basename(t), os.path.basename(t)+'.png', os.path.join('textures', os.path.basename(t)+'.png')):
            p = os.path.join(s.m['_dir'], c.split(':')[-1]) if not os.path.isabs(c) else c
            if os.path.isfile(p): return open(p, 'rb').read()
        return None
    def add(s, c, R, size, faces, bone, glow=False):      # c, R, size: 모델 픽셀 좌표 (앞 회전 전)
        s.els.append((s.G@c/s.upm, s.G@R, np.asarray(size, float)/s.upm, faces, bone, glow))
    def read_bb(s):
        d = json.load(open(s.path, encoding='utf8')); res = d.get('resolution', {'width': 16, 'height': 16})
        for i, t in enumerate(d.get('textures', [])):
            b = None; src = t.get('source', '')
            if src.startswith('data:image/png;base64,'): b = base64.b64decode(src.split(',', 1)[1])
            for k in ('relative_path', 'path', 'name'):
                if b is None and t.get(k): b = s.tex_file(t[k])
            if b is None: s.E.append(f"텍스처를 찾을 수 없음: {t.get('name')}"); b = b''
            sz = png_size(b) if b else None; s.tex.append(dict(name=f't{i}', data=b, uvw=float(t.get('uv_width') or res['width']), uvh=float(t.get('uv_height') or res['height']), size=sz))
        el = {e['uuid']: e for e in d.get('elements', [])}; used = set()
        def walk(nodes, A_, b_, bone):
            for n in nodes:
                if isinstance(n, str):
                    e = el.get(n)
                    if e is None: continue
                    used.add(n); typ = e.get('type', 'cube')
                    if typ == 'locator': s.locs[e['name'].lower()] = A_@np.array(e.get('position', e.get('from', [0, 0, 0])), float)+b_; continue
                    if typ != 'cube': s.W.append(f"큐브가 아닌 요소는 건너뜀 ({typ}): {e.get('name')} -> OBJ 로 내보내 쓰세요"); continue
                    if e.get('visibility') is False or e.get('export') is False: continue
                    f, t = np.array(e['from'], float), np.array(e['to'], float); inf = float(e.get('inflate', 0)); c = (f+t)/2; size = np.abs(t-f)+2*inf
                    o = np.array(e.get('origin', c), float); Re = rotm(*e.get('rotation', [0, 0, 0])); c = Re@(c-o)+o
                    faces = {}
                    for k, fc in (e.get('faces') or {}).items():
                        ti = fc.get('texture')
                        if ti is None or ti is False or not isinstance(ti, int) or ti >= len(s.tex): continue
                        T = s.tex[ti]; uv = np.array(fc.get('uv', [0, 0, 0, 0]), float)*np.array([16/T['uvw'], 16/T['uvh']]*2)
                        q = {'uv': rd(uv), 'texture': f'#{ti}', 'tintindex': 0}
                        if fc.get('rotation'): q['rotation'] = int(fc['rotation'])
                        faces[k] = q
                    s.add(A_@c+b_, A_@Re, size, faces, bone, bone in s.glow)
                else:
                    nm = n.get('name', ''); o = np.array(n.get('origin', [0, 0, 0]), float); R = rotm(*n.get('rotation', [0, 0, 0]))
                    s.piv_px.setdefault(nm, A_@o+b_); A2 = A_@R; b2 = A_@(o-R@o)+b_
                    walk(n.get('children', []), A2, b2, nm if nm in s.bonemap or bone is None else bone if bone in s.bonemap else nm)
        walk(d.get('outliner', []), np.eye(3), np.zeros(3), None)
        for u, e in el.items():
            if u not in used and e.get('type', 'cube') == 'cube': walk([u], np.eye(3), np.zeros(3), None)
            if u not in used and e.get('type') == 'locator': walk([u], np.eye(3), np.zeros(3), None)
        for an in d.get('animations', []):
            bones = {}
            for uid, ar in (an.get('animators') or {}).items():
                ks = {}
                for k in ar.get('keyframes', []):
                    try: v = [float(str(k['data_points'][0].get(x, 0)).strip() or 0) for x in 'xyz']
                    except (ValueError, IndexError): s.W.append(f"애니메이션 {an.get('name')}: 숫자가 아닌 키프레임 값은 0 으로 처리"); v = [0, 0, 0]
                    ks.setdefault(k.get('channel', 'rotation'), []).append((float(k.get('time', 0)), v, k.get('interpolation', 'linear')))
                bones[ar.get('name', uid)] = {c: sorted(v, key=lambda x: x[0]) for c, v in ks.items()}
            s.anims.append(dict(name=an.get('name', '').lower(), length=float(an.get('length') or 0), loop=an.get('loop') in ('loop', True), bones=bones))
    def read_java(s):
        d = json.load(open(s.path, encoding='utf8')); keys = {}
        for k, ref in (d.get('textures') or {}).items():
            if k == 'particle' and ref.startswith('#'): continue
            b = s.tex_file(ref) or s.tex_file(k)
            if b is None: s.E.append(f'텍스처를 찾을 수 없음: {k} = {ref} (mech.json 의 textures 에 파일을 지정하세요)'); b = b''
            keys[k] = len(s.tex); s.tex.append(dict(name=f't{len(s.tex)}', data=b, size=png_size(b) if b else None))
        bone_of = {}
        def walk(nodes, bone):
            for n in nodes:
                if isinstance(n, int): bone_of[n] = bone
                elif isinstance(n, dict):
                    nm = n.get('name', ''); s.piv_px.setdefault(nm, np.array(n.get('origin', [8, 0, 8]), float))
                    walk(n.get('children', []), nm if nm in s.bonemap or bone is None else bone if bone in s.bonemap else nm)
        walk(d.get('groups', []), None)
        for i, e in enumerate(d.get('elements', [])):
            f, t = np.array(e['from'], float), np.array(e['to'], float); c = (f+t)/2; size = np.abs(t-f); r = e.get('rotation') or {}
            o = np.array(r.get('origin', c), float)
            R = rotm(*[r.get('angle', 0) if r.get('axis') == x else 0 for x in 'xyz']) if 'axis' in r else rotm(r.get('x', 0), r.get('y', 0), r.get('z', 0)); c = R@(c-o)+o
            faces = {}
            for k, fc in (e.get('faces') or {}).items():
                ref = fc.get('texture', '#0').lstrip('#')
                if ref not in keys: continue
                uv = fc.get('uv') or {'down': [f[0], 16-t[2], t[0], 16-f[2]], 'up': [f[0], f[2], t[0], t[2]], 'north': [16-t[0], 16-t[1], 16-f[0], 16-f[1]], 'south': [f[0], 16-t[1], t[0], 16-f[1]], 'west': [f[2], 16-t[1], t[2], 16-f[1]], 'east': [16-t[2], 16-t[1], 16-f[2], 16-f[1]]}[k]
                q = {'uv': rd(np.clip(uv, 0, 16)), 'texture': f'#{keys[ref]}', 'tintindex': 0}
                if fc.get('rotation'): q['rotation'] = int(fc['rotation'])
                faces[k] = q
            b = bone_of.get(i); s.add(c, R, size, faces, b, b in s.glow or bool(e.get('light_emission')))
    def read_obj(s):
        import bpy
        V, VT, tris = [], [], []; grp = None; mtl = None; mats = {}; d0 = os.path.dirname(s.path)
        for l in open(s.path, encoding='utf8', errors='replace'):
            p = l.split()
            if not p: continue
            if p[0] == 'v': V.append([float(x) for x in p[1:4]])
            elif p[0] == 'vt': VT.append([float(x) for x in p[1:3]])
            elif p[0] in ('o', 'g'): grp = ' '.join(p[1:]) or None
            elif p[0] == 'usemtl': mtl = ' '.join(p[1:])
            elif p[0] == 'mtllib':
                f = os.path.join(d0, ' '.join(p[1:])); cur = None
                if os.path.exists(f):
                    for q in open(f, encoding='utf8', errors='replace'):
                        q = q.split()
                        if not q: continue
                        if q[0] == 'newmtl': cur = ' '.join(q[1:]); mats[cur] = {'kd': (.8, .8, .8)}
                        elif q[0] == 'Kd' and cur: mats[cur]['kd'] = tuple(float(x) for x in q[1:4])
                        elif q[0] == 'map_Kd' and cur: mats[cur]['map'] = os.path.join(d0, q[-1])
            elif p[0] == 'f':
                ix = [[int(x) if x else 0 for x in (t.split('/')+['', ''])[:2]] for t in p[1:]]
                ix = [(a-1 if a > 0 else len(V)+a, (b-1 if b > 0 else len(VT)+b) if b else -1) for a, b in ix]
                for k in range(1, len(ix)-1): tris.append((ix[0], ix[k], ix[k+1], grp, mtl))
        if not tris: s.E.append('OBJ 에 면이 없음'); return
        V = (np.array(V, float)@s.G.T)/s.upm; VT = np.array(VT, float) if VT else np.zeros((1, 2)); imgs = {}
        for k, q in mats.items():
            if q.get('map') and os.path.exists(q['map']):
                im = bpy.data.images.load(q['map']); w, h = im.size; imgs[k] = np.array(im.pixels[:], float).reshape(h, w, 4)
            elif q.get('map'): s.W.append(f"재질 텍스처 없음 -> 단색 사용: {q['map']}")
        s.obj = (V, VT, tris, mats, imgs)
    # ---------- 정규화 / 파트 ----------
    def build(s, J_override=None):
        {'bbmodel': s.read_bb, 'json': s.read_java, 'obj': s.read_obj}[s.ext]()
        if s.E: return
        m = s.m; H = float(m['height'])
        if s.ext == 'obj':
            V = s.obj[0]; lo, hi = V.min(0), V.max(0)
        else:
            if not s.els: s.E.append('요소가 하나도 없음'); return
            C = np.array([c+R@(np.array([i, j, k])*sz/2) for c, R, sz, *_ in s.els for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]); lo, hi = C.min(0), C.max(0)
        hm = hi[1]-lo[1]
        if hm <= 1e-6: s.E.append('모델 높이가 0'); return
        tb = s.piv_px.get(next((b for b, p in s.bonemap.items() if p == 'torso'), None))
        cx, cz = (s.G@tb/s.upm)[[0, 2]] if tb is not None else ((lo+hi)/2)[[0, 2]]
        s.base = np.array([cx, lo[1], cz]); s.sc = H/hm; s.K = H/22; S = s.sc/s.K
        s.toA = lambda p: (np.asarray(p, float)-s.base)*S@FLIP.T      # 모델 m -> 저자 좌표
        s.px2A = lambda p: s.toA(s.G@np.asarray(p, float)/s.upm)
        s.R2A = lambda R: FLIP@R; s.S = S
        P = {}      # 파트 -> [(중심, R, 크기, 면, 발광)] 저자 좌표
        if s.ext == 'obj': s.voxels(P)
        else:
            cen = np.array([s.toA(c) for c, *_ in s.els]); auto = auto_part(cen); nb = 0
            for i, (c, R, sz, F, bone, gl) in enumerate(s.els):
                p = s.bonemap.get(bone) if bone else None
                if p is None: p = auto[i]; nb += 1
                if sum(x <= 1e-6 for x in sz) > 1: s.W.append('크기 0 인 요소 제거'); continue
                P.setdefault(p, []).append((cen[i], s.R2A(R), sz*S, F, gl))
            if nb: s.W.append(f'뼈 대응이 없는 요소 {nb}개를 위치로 자동 배정함')
        s.parts = P
        # 관절 중심
        piv = {}
        for b, p in s.bonemap.items():
            if b in s.piv_px and p not in piv: piv[p] = s.px2A(s.piv_px[b])
        for p, v in (m.get('joints') or {}).items(): piv[p] = s.px2A(v)
        for p in P:
            if p not in piv: piv[p] = STD_J[p][2].copy() if p in STD_J and np.abs(STD_J[p][2]).sum() > 0 else np.mean([e[0] for e in P[p]], 0)
        if 'waist' not in piv and 'torso' in piv: piv['waist'] = piv['torso'].copy()
        s.std = m.get('skeleton') == 'standard'
        if s.std:      # 공용 골격: 파트를 표준 관절 자리로 옮긴다
            for p in list(P):
                d = (STD_J[p][2] if np.abs(STD_J[p][2]).sum() > 0 else piv[p])-piv[p]
                if np.linalg.norm(d) > 1.2 and p in MP.REQUIRED: s.W.append(f'{MP.PART_KO[p]} 관절이 표준 골격과 {np.linalg.norm(d)*s.K:.1f}m 차이 (공용 골격으로 옮김)')
                P[p] = [(c+d, R, sz, F, g) for c, R, sz, F, g in P[p]]; piv[p] = piv[p]+d
        s.piv = piv
        # 도달 범위 / 파트 배율
        s.pscale = {}; s.extents = {}
        for p, es in P.items():
            C = np.array([c+R@(np.array([i, j, k])*sz/2) for c, R, sz, *_ in es for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])-piv[p]
            r = float(np.abs(C).max()); s.extents[p] = [rd(C.min(0), 2), rd(C.max(0), 2)]
            if r > REACH:
                if s.std: s.E.append(f'{MP.PART_KO[p]} 가 관절에서 너무 멂 ({r*s.K:.1f}m, 최대 {REACH*s.K:.1f}m): 전용 골격(custom)이면 자동 축소 표시')
                else: s.pscale[p] = round(r/REACH*1.02, 3)
            if len(es) > 1500: s.E.append(f'{MP.PART_KO[p]} 요소가 너무 많음 ({len(es)}개, 최대 1500): OBJ 는 voxel 값을 키우세요')
            elif len(es) > 600: s.W.append(f'{MP.PART_KO[p]} 요소 {len(es)}개: 많으면 게임이 느려질 수 있음')
        miss = [x for x in MP.REQUIRED if x not in P]
        if miss: s.W.append('모양이 없는 필수 파트: '+', '.join(MP.PART_KO[x] for x in miss))
        for t in s.tex:
            if t['data'] and not t['size']: s.E.append(f"PNG 가 아닌 텍스처: {t['name']}")
            elif t['size'] and max(t['size']) > 2048: s.W.append(f"큰 텍스처 {t['size']}: 2048 이하 권장")
        if not (6 <= H <= 60): s.E.append('키는 6~60m')
        s.joints_for_class()
        s.animate(); s.records()
    def voxels(s, P):
        V, VT, tris, mats, imgs = s.obj; vs = float(s.m.get('voxel') or .4); rng = np.random.default_rng(7)
        pts, cols, labs = [], [], []
        TV = np.array([[V[a[0]], V[b[0]], V[c[0]]] for a, b, c, *_ in tris]); Tm = (TV-s.base)*s.sc
        area = .5*np.linalg.norm(np.cross(Tm[:, 1]-Tm[:, 0], Tm[:, 2]-Tm[:, 0]), axis=1); n = np.clip((area/(vs*vs)*8).astype(int)+3, 3, 4000)
        if n.sum() > 6e6: s.E.append(f'OBJ 가 너무 촘촘함: voxel 값을 키우세요 (표본 {n.sum()})'); return
        for i, (ta, tb_, tc, g, mt) in enumerate(tris):
            r = rng.random((n[i], 2)); f = r.sum(1) > 1; r[f] = 1-r[f]; w = np.c_[1-r.sum(1), r]
            w = np.vstack([w, np.eye(3), [[1/3]*3]]); pts.append(w@Tm[i]); q = mats.get(mt, {'kd': (.8, .8, .8)})
            if mt in imgs and min(ta[1], tb_[1], tc[1]) >= 0:
                uv = w@VT[[ta[1], tb_[1], tc[1]]]; im = imgs[mt]; h, wd = im.shape[:2]
                x = (np.mod(uv[:, 0], 1)*wd).astype(int).clip(0, wd-1); y = (np.mod(uv[:, 1], 1)*h).astype(int).clip(0, h-1); cols.append(im[y, x, :3])
            else: cols.append(np.tile(q['kd'], (len(w), 1)))
            labs += [g]*len(w)
        pts = np.vstack(pts); cols = np.vstack(cols); A_ = (pts/s.K)@FLIP.T      # 실제 m (base 기준) -> 저자 좌표
        grp = np.array([s.bonemap.get(g) if g else None for g in labs], object); need = np.array([x is None for x in grp])
        if need.any(): grp[need] = auto_part(A_[need])
        if need.all(): s.W.append('뼈 대응이 없어 사람형 골격으로 자동 분할함')
        q = np.round(np.clip(cols, 0, 1)*31).astype(int); s.pal = []; pid = {}
        cell = np.floor(pts/vs).astype(int); vsA = vs/s.K
        for part in sorted(set(grp)):
            mk = grp == part; key = {}
            for c, col in zip(map(tuple, cell[mk]), map(tuple, q[mk])): key.setdefault(c, {}).setdefault(col, 0); key[c][col] += 1
            vox = {}
            for c, d in key.items():
                col = max(d, key=d.get)
                if col not in pid: pid[col] = len(pid)
                vox[c] = pid[col]
            P[part] = s.greedy(vox, vs, vsA)
        if len(pid) > 1024: s.E.append(f'색이 너무 많음 ({len(pid)}): 텍스처를 단순하게')
        s.pal = sorted(pid, key=pid.get)
        n = len(s.pal); rows = (n+15)//16; img = np.zeros((max(2, rows*2), 32, 4));
        for i, c in enumerate(s.pal): y, x = (i//16)*2, (i % 16)*2; img[y:y+2, x:x+2, :3] = np.array(c)/31*255; img[y:y+2, x:x+2, 3] = 255
        H = img.shape[0]; s.tex = [dict(name='t0', data=None, img=img, size=(32, H))]
        for p, es in P.items():
            for e in es:
                for k, f in e[3].items():
                    i = f.pop('_c'); y, x = (i//16)*2, (i % 16)*2; f['uv'] = rd([(x+.5)/32*16, (y+.5)/H*16, (x+1.5)/32*16, (y+1.5)/H*16]); f['texture'] = '#0'; f['tintindex'] = 0
    def greedy(s, vox, vs, vsA):
        seen = set(); out = []; occ = vox
        for c in sorted(vox):
            if c in seen: continue
            col = vox[c]; x, y, z = c; ok = lambda q: q in vox and q not in seen and vox[q] == col
            x1 = x
            while ok((x1+1, y, z)): x1 += 1
            y1 = y
            while all(ok((i, y1+1, z)) for i in range(x, x1+1)): y1 += 1
            z1 = z
            while all(ok((i, j, z1+1)) for i in range(x, x1+1) for j in range(y, y1+1)): z1 += 1
            for i in range(x, x1+1):
                for j in range(y, y1+1):
                    for k in range(z, z1+1): seen.add((i, j, k))
            F = {}
            sides = {'east': [((x1+1, j, k)) for j in range(y, y1+1) for k in range(z, z1+1)], 'west': [((x-1, j, k)) for j in range(y, y1+1) for k in range(z, z1+1)],
                     'up': [((i, y1+1, k)) for i in range(x, x1+1) for k in range(z, z1+1)], 'down': [((i, y-1, k)) for i in range(x, x1+1) for k in range(z, z1+1)],
                     'south': [((i, j, z1+1)) for i in range(x, x1+1) for j in range(y, y1+1)], 'north': [((i, j, z-1)) for i in range(x, x1+1) for j in range(y, y1+1)]}
            for k, cells in sides.items():
                if not all(q in occ for q in cells): F[k] = {'_c': col}
            if not F: continue
            cm = (np.array([x+x1+1, y+y1+1, z+z1+1], float)/2)*vs; size = np.array([x1-x+1, y1-y+1, z1-z+1], float)*vsA
            out.append(((cm/s.K)@FLIP.T, FLIP.copy(), size, F, False))
        return out
    def joints_for_class(s):
        J = {}
        for p, (par, at, pv) in STD_J.items():
            if p in s.piv: v = s.piv[p]; J[p] = [par, rd(v, 3), rd(v, 3)]
        s.J = J
        ck = s.m.get('cockpit'); loc = s.locs.get('cockpit')
        if ck: s.seat = float(s.px2A(ck)[1])
        elif loc is not None: s.seat = float(s.px2A(loc)[1])
        else: s.seat = max(max((e[0][1]+abs(e[2][1])/2 for e in s.parts.get('head', [])), default=22.3)+.4, 4)      # 기본: 머리 꼭대기 바로 위
        if not (3 <= s.seat <= 30): s.E.append(f'조종석 높이가 이상함 ({s.seat*s.K:.1f}m)')
    # ---------- 애니메이션 / 자세 ----------
    def ang(s, v, sign):      # 모델 축 회전(도) -> 저자 좌표 회전 (x, y, z)
        R = s.G@rotm(*(np.array(v, float)*sign))@s.G.T; return rd(euler(FLIP@R@FLIP), 2)
    def sample(s, ks, t):
        if not ks: return None
        if t <= ks[0][0]: return np.array(ks[0][1])
        for (t0, v0, _), (t1, v1, it) in zip(ks, ks[1:]):
            if t0 <= t <= t1:
                k = 0 if it == 'step' or t1 <= t0 else (t-t0)/(t1-t0); return np.array(v0)+(np.array(v1)-np.array(v0))*k
        return np.array(ks[-1][1])
    def pose_at(s, an, t):
        sign = np.array(s.m.get('anim_sign') or [1, 1, 1], float); out = {}
        for b, ch in an['bones'].items():
            p = s.bonemap.get(b)
            if not p: continue
            q = {}
            r = s.sample(ch.get('rotation'), t)
            if r is not None: q['r'] = s.ang(r, sign)
            pv = s.sample(ch.get('position'), t)
            if pv is not None and np.abs(pv).sum() > 1e-6: q['d'] = rd(FLIP@s.G@pv/s.upm*s.S, 3)
            if q: out[p] = q
        return out
    def animate(s):
        """애니메이션 이름 -> 엔진 자세 이름. 반복 동작은 여러 장면으로 나눠 뽑는다"""
        SPL = {'walk': [('walk_a', 0), ('walk_b', .25), ('walk_c', .5), ('walk_d', .75)], 'climb': [('climb_a', 0), ('climb_b', .5)], 'fly': [('fly', 0), ('fly_b', .5)],
               'attack': [('swing_a', 0), ('swing_b', .5)], 'attack2': [('swing_c', 0), ('swing_d', .5)], 'idle': [('idle', .5)]}
        ARM = {'walk': [('arm_b', 0), ('arm_a', .5)]}
        P = {}
        for an in s.anims:
            n, L = an['name'], an['length'] or 1
            if n == 'transform': continue
            if n.startswith('transform_'): continue
            for name, f in SPL.get(n, [(n, 0)]): P[name] = s.pose_at(an, f*L)
            for name, f in ARM.get(n, []): P.setdefault(name, {}).update({k: v for k, v in s.pose_at(an, f*L).items() if k[:4] in ('uarm', 'farm')})
        for name, q in (s.m.get('poses') or {}).items():
            sign = np.array(s.m.get('anim_sign') or [1, 1, 1], float)
            if name == 'transform': continue
            P[name] = {p: {'r': s.ang(v, sign)} for p, v in q.items() if p in MP.PARTS}
        s.poses = P
        t = s.m.get('transform'); s.tf = None
        if t:
            k = t['kind']; d = dict(name=t.get('name') or {'jet': '비행', 'pod': '비행', 'tank': '전차', 'sub': '잠항', 'beast': '맹수', 'brute': '맹수'}.get(k, '변신'), kind=k)
            if k == 'custom':
                an = next((x for x in s.anims if x['name'] == 'transform'), None); sign = np.array(s.m.get('anim_sign') or [1, 1, 1], float)
                if an: L = an['length'] or 1; d['main'] = s.pose_at(an, L); d['stages'] = [s.pose_at(an, L*f) for f in (.25, .5, .75)]
                else: d['main'] = {p: {'r': s.ang(v, sign)} for p, v in ((t.get('pose') or s.m['poses'].get('transform')) or {}).items()}; d['stages'] = None
                for nm in ('walk', 'idle'):
                    an2 = next((x for x in s.anims if x['name'] == 'transform_'+nm), None)
                    if an2: d['walk' if nm == 'walk' else 'alt'] = [s.pose_at(an2, 0), s.pose_at(an2, (an2['length'] or 1)/2)]
                d['body'] = t.get('body') or [0, 0]; d['move'] = t.get('move', 'ground'); d['gait'] = t.get('gait', 'roll'); d['speed'] = t.get('speed') or [1.4, .7]
            s.tf = d
    def records(s):
        P, piv = s.parts, s.piv; rec = {}
        def pts(p): return np.array([c+R@(np.array([i, j, k])*sz/2) for c, R, sz, *_ in P.get(p, []) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]) if P.get(p) else None
        T = pts('torso'); Hd = pts('head')
        rec['chest'] = rd([0, (T[:, 1].min()+T[:, 1].max())/2, T[:, 2].max()+.2] if T is not None else [0, 17, 2], 2)
        rec['vul'] = rd([0, (Hd[:, 1].min()+Hd[:, 1].max())/2, Hd[:, 2].max()] if Hd is not None else [0, 20.8, 1.3], 2)
        for p in ('rifle', 'bazooka'):
            X = pts(p)
            if X is None: continue
            d = np.linalg.norm(X-piv[p], axis=1); rec[p] = rd(X[d.argmax()], 2)
            if p == 'bazooka': rec['backb'] = rd(2*piv[p]-X[d.argmax()], 2)
        rec.setdefault('backb', rd(rec['chest'], 2))
        for k, p, f in (('hand', 'farmR', 'low'), ('arm', 'farmL', 'low'), ('hood', 'hoodL', 'top'), ('leg', 'thighL', 'front'), ('back', 'torso', 'back')):
            X = pts(p)
            if X is None: continue
            c = (X.min(0)+X.max(0))/2
            rec[k] = rd({'low': [c[0], X[:, 1].min()+.4, c[2]], 'top': [c[0], X[:, 1].max(), c[2]+.6], 'front': [c[0], c[1], X[:, 2].max()], 'back': [c[0], X[:, 1].max(), X[:, 2].min()]}[f], 2)
        s.rec = rec
    # ---------- 쓰기 ----------
    def write(s):
        d = f'{A}/textures/item/{s.id}'; os.makedirs(d, exist_ok=True)
        for t in s.tex:
            if t.get('img') is not None: png(f"{d}/{t['name']}.png", t['img'])
            elif t['data']: open(f"{d}/{t['name']}.png", 'wb').write(t['data'])
        for sub in ('items', 'models/item'): os.makedirs(f'{A}/{sub}/{s.id}', exist_ok=True)
        tx = {str(i): f"ms:item/{s.id}/{t['name']}" for i, t in enumerate(s.tex)}; tx['particle'] = tx.get('0', 'ms:item/r0'); tints = {}
        for p, es in s.parts.items():
            f = s.pscale.get(p, 1.); out = []
            for c, R, sz, F, gl in es:
                cc = FLIP@(c-s.piv[p])*Q/f+8; ss = sz*Q/f; e = euler(FLIP@R)
                o = {'from': rd(cc-ss/2), 'to': rd(cc+ss/2), 'rotation': {'origin': rd(cc), 'x': round(float(e[0]), 3)+0., 'y': round(float(e[1]), 3)+0., 'z': round(float(e[2]), 3)+0.}, 'faces': F}
                if gl: o['light_emission'] = 15
                out.append(o)
            mdl = {'textures': tx, 'elements': out}
            if p in GUI:
                C = np.array([c for c, *_ in es]); size = float(np.ptp(C, 0).max()+max(np.max(e[2]) for e in es)) if len(es) else 1; sc = min(4., 17./(max(size, .1)*Q/f))
                mdl['display'] = {'gui': {'rotation': GUI[p], 'scale': [round(sc, 3)]*3}, **{k: HIDE for k in ('firstperson_righthand', 'firstperson_lefthand', 'thirdperson_righthand', 'thirdperson_lefthand')}}
            json.dump(mdl, open(f'{A}/models/item/{s.id}/{p.lower()}.json', 'w'), separators=(',', ':'))
            json.dump({'model': {'type': 'minecraft:model', 'model': f'ms:item/{s.id}/{p.lower()}', 'tints': [{'type': 'minecraft:custom_model_data', 'index': 0, 'default': 0xFFFFFF}]}}, open(f'{A}/items/{s.id}/{p.lower()}.json', 'w'), separators=(',', ':'))
            tints[p] = [0xFFFFFF]
        m = lambda n: {'type': 'minecraft:model', 'model': n}
        key = lambda k, a, b: {'type': 'minecraft:condition', 'property': 'minecraft:keybind_down', 'keybind': k, 'on_true': a, 'on_false': b}
        left = m('ms:item/ck_l_n')
        for k, n in (('key.jump', 'ck_l_u'), ('key.right', 'ck_l_r'), ('key.left', 'ck_l_l'), ('key.back', 'ck_l_b'), ('key.forward', 'ck_l_f')): left = key(k, m('ms:item/'+n), left)
        scr = {'type': 'minecraft:select', 'property': 'minecraft:custom_model_data', 'index': 0, 'cases': [{'when': n, 'model': m('ms:item/ck_scr_'+n)} for n in ('saber', 'rifle', 'bazooka', 'funnel', 'vulcan')], 'fallback': m('ms:item/ck_scr_none')}
        ck = {'type': 'minecraft:composite', 'models': [m('ms:item/ck_base'), scr, left, key('key.use', m('ms:item/ck_r_p'), m('ms:item/ck_r_n'))]}
        fb = m(f"ms:item/{s.id}/{'shield' if 'shield' in s.parts else 'head' if 'head' in s.parts else next(iter(s.parts)).lower()}")
        json.dump({'hand_animation_on_swap': False, 'model': {'type': 'minecraft:select', 'property': 'minecraft:display_context', 'cases': [{'when': ['firstperson_lefthand', 'firstperson_righthand'], 'model': ck}, {'when': ['thirdperson_lefthand', 'thirdperson_righthand'], 'model': {'type': 'minecraft:empty'}}], 'fallback': fb}}, open(f'{A}/items/{s.id}/cockpit.json', 'w'), separators=(',', ':'))
        return tints
def cls_std(h): return min(CLX.STD, key=lambda c: abs(CLX.STD[c]*22-h))
def main():
    builtin = set()
    for f in os.listdir(metad):
        if f[0] != '_' and f.endswith('.json') and not f.startswith('x_') and f != 'common.json': builtin |= set(json.load(open(f'{metad}/{f}', encoding='utf8')))
    builtin |= {'nu', 'sazabi'}
    packs = MP.find_packs(); report = {}; allm = []
    for name, folder in packs:
        try: pk, ms = MP.load_pack(folder)
        except Exception as e: report[f'팩:{name}'] = {'errors': [f'pack.json 읽기 실패: {e}'], 'warnings': []}; continue
        for m in ms: allm.append((name, folder, pk, m))
    ids = [m['id'] for *_, m in allm]
    for x in set(i for i in ids if ids.count(i) > 1): report.setdefault(x, {'errors': [], 'warnings': []})['errors'].append('여러 팩에서 같은 id')
    customs = {}; metas = {}; done = []
    for name, folder, pk, m in allm:
        if ONLY and m['id'] not in ONLY: continue
        E, W = MP.check_mech(m, builtin, set(ids)); r = report.setdefault(m['id'], {'errors': [], 'warnings': []}); r['errors'] += E; r['warnings'] += W
        if E: continue
        try:
            u = Mech(m, pk); u.build()
        except Exception as e:
            import traceback; r['errors'].append(f'읽기 실패: {type(e).__name__}: {e}'); traceback.print_exc(); continue
        r['errors'] += u.E; r['warnings'] += list(dict.fromkeys(u.W))
        if u.E: continue
        cls = f"mx_{u.id}" if not u.std else cls_std(float(m['height']))
        if not u.std:
            if len(customs) >= CLX.MAX-len(CLX.STD): r['errors'].append(f'전용 골격(custom) 기체는 최대 {CLX.MAX-len(CLX.STD)}기: 이 기체는 skeleton 을 standard 로 바꾸세요'); continue
            customs[cls] = dict(K=round(u.K, 4), seat=round(u.seat, 3), J=u.J, pscale=u.pscale, unit=u.id, abilities=m.get('abilities') or {}, poses=u.poses)
        elif u.poses: r['warnings'].append('공용 골격에서는 애니메이션/자세가 적용되지 않음')
        uni = 'x_'+(MP.slug(name).strip('_') or MP.slug(pk.get('faction') or '').strip('_') or 'pack')
        w = {k: [v[0], v[1], v[2] if len(v) > 2 else {}] for k, v in (m.get('weapons') or {}).items()}
        meta = dict(id=u.id, ko=m['ko'], en=m['en'], h=float(m['height']), uni=uni, uni_name=pk.get('faction') or pk.get('name') or name, cls=cls, mel=1 if m.get('melee_stance') else 0, w=w, rec=u.rec, beam=(m.get('beam_color') or 'FF6FC4').lstrip('#').upper(), parts={}, ext=u.extents, src=f"{name}/{m['id']}", pack=pk.get('name', name))
        if u.tf: meta['tf'] = u.tf
        if m.get('combine'): meta['combo'] = dict(role='combined', members=m['combine']['members'], range=float(m['combine'].get('range', 48)), name=m['combine'].get('name') or m['ko'])
        r['stats'] = dict(parts=len(u.parts), elements=sum(len(v) for v in u.parts.values()), textures=len(u.tex), cls=cls, height=float(m['height']), seat=round(u.seat*u.K, 2))
        if not CHECK: meta['parts'] = u.write()
        metas.setdefault(uni, {})[u.id] = meta; done.append(u.id)
    for uni, us in metas.items():      # 합체 구성 기체 표시
        for u in list(us.values()):
            c = u.get('combo')
            if c and c['role'] == 'combined':
                for i, x in enumerate(c['members']):
                    t = next((q[x] for q in metas.values() if x in q), None)
                    if t is None: report[u['id']]['errors'].append(f'합체 구성 기체를 가져오지 못함: {x}'); continue
                    if t.get('combo') and t['combo'].get('cid') != u['id']: report[u['id']]['errors'].append(f'{x} 는 이미 다른 합체에 들어 있음'); continue
                    t['combo'] = dict(role='leader' if i == 0 else 'member', cid=u['id'])
    bad = sum(len(r['errors']) for r in report.values())
    for k, r in report.items():
        for e in r['errors']: print('MPERR', k, e)
        for w in r['warnings']: print('MPWARN', k, w)
        if r.get('stats'): print('MPOK', k, json.dumps(r['stats'], ensure_ascii=False))
    if REPORT: json.dump(report, open(REPORT, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    if not CHECK:
        for f in os.listdir(metad):
            if f.startswith('x_') and f.endswith('.json'): os.remove(f'{metad}/{f}')
        for uni, us in metas.items():
            if any(report[i]['errors'] for i in us): us = {i: u for i, u in us.items() if not report[i]['errors']}
            json.dump(us, open(f'{metad}/{uni}.json', 'w', encoding='utf8'), ensure_ascii=False)
        json.dump(customs, open(f'{metad}/_classes.json', 'w', encoding='utf8'), ensure_ascii=False)
    print('MPDONE', len(packs), 'packs', len(done), 'mechs', bad, 'errors')
main()
