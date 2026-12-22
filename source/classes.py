# 크기 등급(=데이터팩 이름공간) 목록. 기본 6등급 + 외부 기체 팩의 전용 골격 등급(_classes.json, ms_import.py 가 쓴다)
# 셰이더 표식은 9비트(등급*30+파트, 511 = 표식 없음) 라서 등급은 최대 17개
import json, os
STD = {'msa': .655, 'msb': .755, 'msc': .83, 'msd': .91, 'mse': 1.02, 'msf': 1.2, 'msg': 2.}
SHIP = 'msh'; _s = lambda n, x, y, z, par='torso': {n+k: [par, [x*q, y, z], [x*q, y, z]] for k, q in (('L', 1), ('R', -1))}
BUILTC = {SHIP: dict(K=2.4, seat=14.5, static=True, poses={}, pscale={}, abilities=dict(speed=1.1, boost=1.5, fly=True, step=1.2, damage=1.), J={'torso': [None, [0, 7, 0], [0, 7, 0]], 'waist': ['torso', [0, 7, 16], [0, 7, 16]], 'head': ['torso', [0, 14, -2], [0, 14, -2]], 'jet': ['torso', [0, 7, -26], [0, 7, -26]], 'bazooka': ['torso', [0, 12, 0], [0, 0, 0]],
    **_s('hood', 5, 7, -16), **_s('thigh', 6, 6, 14), **_s('wing', 10, 8, -8), **_s('uarm', 0, 13.2, 6), 'farmR': ['uarmR', [0, 13.2, 6], [0, 13.2, 6]], 'farmL': ['uarmL', [0, 13.2, 6], [0, 13.2, 6]], 'rifle': ['farmR', [0, 13.2, 6], [0, 0, 0]]})}      # 함선 (units/sh.py): 몸 동작이 없고 주포(rifle)만 시선을 따라간다
MAX = 17; SEAT0 = 22.3
# 내장 세계관 (units/<키>.py). 빌드·목록·점검이 모두 이 표를 쓴다. 앞 4개 = 오리지널, 나머지 = 원작 기체
BUILTIN = dict(vg='바이가르 공업연맹', ae='에테리온 비행단', kr='카르낙 투기회', th='탈라스 심해함대',
               uc='우주세기', fc='미래세기', aw='애프터 워', ac='애프터 콜로니', cc='정력(턴에이)', ce='코즈믹 이라', ad='서기(더블오)',
               ag='어드밴스드 제너레이션(AGE)', pd='포스트 디재스터(철혈)', as_='애드 스텔라(수성의 마녀)', rc='리길드 센추리(G레코)', sh='함선')
def custom(metad):
    p = os.path.join(metad, '_classes.json')
    return json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}
def order(metad):      # 셰이더 표식 순서 = 이 순서
    return list(STD)+list(BUILTC)+sorted(custom(metad))
def info(metad, c):    # (배율 K, 조종석 높이 m, 전용 설정 또는 None)
    if c in STD: return STD[c], round(SEAT0*STD[c], 2), None
    q = BUILTC.get(c) or custom(metad)[c]; return q['K'], round(q['seat']*q['K'], 2), q
# 전용 골격 등급: 관절 위치와 자세 덮어쓰기를 model(M) 에 적용
TABLE = lambda p: 'LEGS' if p[:-1] in ('thigh', 'shin', 'foot') else 'RIGHT' if p in ('uarmR', 'farmR', 'rifle', 'saber', 'blade', 'bazooka') else 'LEFT' if p in ('uarmL', 'farmL', 'shield') else 'HEAD' if p == 'head' else 'FUN' if p.startswith('funnel') else None
def apply(M, cfg):
    if not cfg: return
    for p, (par, at, pv) in cfg.get('J', {}).items(): M.J[p] = (par, tuple(at), tuple(pv))
    for name, parts in (cfg.get('poses') or {}).items():
        for p, q in parts.items():
            t = TABLE(p); tab = getattr(M, t) if t else None
            if tab is None or name not in tab: continue
            e = dict(tab[name].get(p, {}))
            if 'r' in q: e['r'] = tuple(q['r'])
            if 'd' in q: e['at'] = tuple(a+b for a, b in zip(M.J[p][1], q['d']))
            tab[name] = {**tab[name], p: e}
    if cfg.get('static'):      # 자세가 없는 기체: 모든 자세를 기본 위치로, 주포만 어깨 축으로 돈다
        import aim, mech_base
        for tab in (M.LEGS, M.RIGHT, M.LEFT, M.HEAD, M.FUN):
            for n in tab: tab[n] = {p: dict(hide=True) if p in ('saber', 'blade') else {} for p in tab[n]}
        for v in M.BODY: M.BODY[v] = (0, 0)
        for v in mech_base.WINGPOSE: mech_base.WINGPOSE[v] = (0, 0)
        for k in ('h', 'saber', 'm'): aim.CLAMP[k] = (0, 0)
def tall(M, u, f=1):      # 디스트로이 모드처럼 관절이 늘어나는 형태: 부착점을 옮기고 다리 길이만큼 몸을 올린다. f: 늘어난 정도
    if not u.get('tall') or not f: return
    for p, d in u['tall'].items(): par, at, pv = M.J[p]; M.J[p] = (par, tuple(a+b*f for a, b in zip(at, d)), pv)
    for v in (0, 1): M.BODY[v] = (M.BODY[v][0]+u['lift']*f, M.BODY[v][1])
    M.BODY[2] = (-M.lowest({**M.LEGS['crouch'], '_body': (0, 7)}), 7)
class Tall:      # with Tall(M, u): 안에서만 늘어난 골격
    def __init__(s, M, u, f=1): s.M, s.u, s.f = M, u, f
    def __enter__(s): s.J, s.B = dict(s.M.J), dict(s.M.BODY); tall(s.M, s.u, s.f)
    def __exit__(s, *a): s.M.J.clear(); s.M.J.update(s.J); s.M.BODY.clear(); s.M.BODY.update(s.B)
def icon(r, bpy, np, out, id):      # 128px 로 렌더해 64px 아이콘으로 줄인다 (ms_preview.py, preview.py 공용)
    os.makedirs(out, exist_ok=True); r.resolution_x = r.resolution_y = 128; r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.filepath = f'{out}/{id}.png'; bpy.ops.render.render(write_still=True)
    i = bpy.data.images.load(r.filepath); a = np.array(i.pixels[:]).reshape(64, 2, 64, 2, 4); bpy.data.images.remove(i); al = a[..., 3:]; s = al.sum((1, 3)); a = np.concatenate([(a[..., :3]*al).sum((1, 3))/np.maximum(s, 1e-6), (s/4 > .35)*1.], 2)
    o = bpy.data.images.new('ic', 64, 64, alpha=True); o.pixels = a.astype('f4').ravel(); o.file_format = 'PNG'; o.save(filepath=r.filepath); bpy.data.images.remove(o)
def frame(obs, cam, bpy, np, Vector):      # 주어진 물체가 꽉 차게 비스듬한 정면에서 본다
    a, e = np.radians(-28), np.radians(6); f = Vector((np.sin(a)*np.cos(e), -np.cos(a)*np.cos(e), np.sin(e))); cam.rotation_euler = (-f).to_track_quat('-Z', 'Y').to_euler(); cam.data.type = 'ORTHO'; cam.data.clip_end = 300; q = cam.rotation_euler.to_matrix()
    P = np.array([o.matrix_world@v.co for o in obs for v in o.data.vertices]); X, Y = (P@np.array(q.col[i]) for i in (0, 1)); F = P@np.array(f); m = lambda t: (t.min()+t.max())/2
    cam.data.ortho_scale = max(np.ptp(X), np.ptp(Y))*1.05; cam.location = q.col[0]*float(m(X))+q.col[1]*float(m(Y))+f*float(F.max()+20)
