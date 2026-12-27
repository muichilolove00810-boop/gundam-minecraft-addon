# 베드락 애드온 묶기: python bedrock_pack.py <중간 폴더> <출력 폴더(gundam_bp, gundam_rp 가 들어갈 곳)>    (모델은 bedrock_export.py 가 먼저 만든다)
import json, os, sys, glob, shutil, uuid, zipfile, struct, zlib, stats, damage
HERE = os.path.dirname(os.path.abspath(__file__)); tmp, out = sys.argv[1:3]; BP, RP = f'{out}/gundam_bp', f'{out}/gundam_rp'; NU = HERE+'/../nu_gundam_resourcepack/assets/nu'
VER = [0, 19, 0]; ENG = [1, 21, 100]; API = '2.0.0'; FV = '1.21.100'; FAM = 'gundam_mech'
uid = lambda n: str(uuid.uuid5(uuid.UUID('6ba7b811-9dad-11d1-80b4-00c04fd430c8'), 'gundam-bedrock/'+n))      # 다시 만들어도 같은 팩으로 인식되게 고정
def w(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf8', newline='\n').write(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False, indent=1))
order = ['nu']; ms = {}
BEAMS = json.load(open(f'{tmp}/_beams.json'))
for f in sorted(os.listdir(tmp)):
    if f[0] != '_': d = json.load(open(f'{tmp}/{f}', encoding='utf8')); ms[d['id']] = d
meta = [json.load(open(f, encoding='utf8')) for f in sorted(glob.glob(HERE+'/meta_orig/[a-z]*.json'))]; order = ['nu', 'sazabi']+[k for f in meta for k in f]+[k for f in sorted(glob.glob(HERE+'/meta_orig/_forms_*.json')) for k in json.load(open(f, encoding='utf8'))]
ms = {k: ms[k] for k in sorted(ms, key=order.index)}
shutil.rmtree(BP, ignore_errors=True)
# ---------- 매니페스트 ----------
UNITS = {k: m for k, m in ms.items() if 'form_of' not in m}; desc = f'탑승형 거대 기체 {len(UNITS)}기'
w(f'{BP}/manifest.json', {'format_version': 2, 'header': {'name': '건담 탑승 (행동)', 'description': desc, 'uuid': uid('bp'), 'version': VER, 'min_engine_version': ENG},
   'modules': [{'type': 'data', 'uuid': uid('bp/data'), 'version': VER}, {'type': 'script', 'language': 'javascript', 'uuid': uid('bp/script'), 'version': VER, 'entry': 'scripts/main.js'}],
   'dependencies': [{'uuid': uid('rp'), 'version': VER}, {'module_name': '@minecraft/server', 'version': API}]})
w(f'{RP}/manifest.json', {'format_version': 2, 'header': {'name': '건담 탑승 (리소스)', 'description': desc, 'uuid': uid('rp'), 'version': VER, 'min_engine_version': ENG}, 'modules': [{'type': 'resources', 'uuid': uid('rp/res'), 'version': VER}], 'dependencies': [{'uuid': uid('bp'), 'version': VER}]})
def icon():      # 팩 아이콘: 흰 바탕의 V 안테나
    n = 128; px = bytearray()
    for y in range(n):
        px.append(0)
        for x in range(n):
            u, v = abs(x-63.5), y; c = (30, 38, 66)
            if v > 28 and abs(v-(78-u*.95)) < 7 and u < 52: c = (240, 184, 46)
            if u < 9 and 62 < v < 92: c = (200, 40, 54)
            if 12 < u < 34 and abs(v-(100-u*.35)) < 5: c = (60, 230, 130)
            px += bytes(c)
    ck = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d)); return b'\x89PNG\r\n\x1a\n'+ck(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 2, 0, 0, 0))+ck(b'IDAT', zlib.compress(bytes(px), 9))+ck(b'IEND', b'')
for p in (BP, RP): open(p+'/pack_icon.png', 'wb').write(icon())
# ---------- 우주 (엔드를 우주로 쓴다): 별이 박힌 검은 하늘과 어두운 안개 ----------
def sky(n=256):
    import random; r = random.Random(7); a = bytearray(n*n*3)
    for i in range(n*n): g = r.random(); v = 3+int(g*5); a[i*3:i*3+3] = bytes((v, v, v+4))
    for _ in range(420):
        x, y = r.randrange(n), r.randrange(n); b = r.random()**3; c = (int(150+105*b), int(150+105*b), 255) if r.random() < .3 else (int(160+95*b),)*3
        a[(y*n+x)*3:(y*n+x)*3+3] = bytes(c)
        if b > .55:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): q = ((y+dy) % n*n+(x+dx) % n)*3; a[q:q+3] = bytes(k//3 for k in c)
    px = b''.join(b'\0'+bytes(a[y*n*3:(y+1)*n*3]) for y in range(n)); ck = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d))
    return b'\x89PNG\r\n\x1a\n'+ck(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 2, 0, 0, 0))+ck(b'IDAT', zlib.compress(px, 9))+ck(b'IEND', b'')
os.makedirs(f'{RP}/textures/environment', exist_ok=True); open(f'{RP}/textures/environment/end_sky.png', 'wb').write(sky())
# ---------- 쏠 때 이펙트: 총구 섬광(빔 색), 불꽃 튐, 연기, 궤적. 색은 variable.color, 크기는 variable.size (스크립트가 넘김) ----------
def glow(n=32):      # 가운데가 밝은 둥근 점 (RGBA)
    rows = b''
    for y in range(n):
        r_ = b'\0'
        for x in range(n): d = ((x+.5-n/2)**2+(y+.5-n/2)**2)**.5/(n/2); a_ = max(0., 1-d)**1.6; r_ += bytes((255, 255, 255, int(255*a_)))
        rows += r_
    ck = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d))
    return b'\x89PNG\r\n\x1a\n'+ck(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 6, 0, 0, 0))+ck(b'IDAT', zlib.compress(rows, 9))+ck(b'IEND', b'')
os.makedirs(f'{RP}/textures/particle', exist_ok=True); open(f'{RP}/textures/particle/gundam_glow.png', 'wb').write(glow())
SZ = 'math.max(variable.size, 0.05)'; AGE = '(variable.particle_age/variable.particle_lifetime)'
def particle(id, mat, n, life, size, tint, shape=None, speed=0, motion=None, once=.05):
    c = {'minecraft:emitter_rate_instant': {'num_particles': n}, 'minecraft:emitter_lifetime_once': {'active_time': once},
         **(shape or {'minecraft:emitter_shape_point': {}}), 'minecraft:particle_lifetime_expression': {'max_lifetime': life}, 'minecraft:particle_initial_speed': speed,
         'minecraft:particle_appearance_billboard': {'size': [size, size], 'facing_camera_mode': 'rotate_xyz', 'uv': {'texture_width': 32, 'texture_height': 32, 'uv': [0, 0], 'uv_size': [32, 32]}},
         'minecraft:particle_appearance_tinting': {'color': tint}}
    if motion: c['minecraft:particle_motion_dynamic'] = motion
    w(f'{RP}/particles/{id}.json', {'format_version': '1.10.0', 'particle_effect': {'description': {'identifier': 'gundam:'+id, 'basic_render_parameters': {'material': mat, 'texture': 'textures/particle/gundam_glow'}}, 'components': c}})
COL = lambda a: ['variable.color.r', 'variable.color.g', 'variable.color.b', a]
particle('muzzle', 'particles_add', 3, '0.08 + variable.particle_random_1*0.06', f'{SZ}*(0.6 + variable.particle_random_2*0.5)*(1 - {AGE}*0.6)', COL(f'1 - {AGE}'))
particle('spark', 'particles_add', '6 + variable.size*4', '0.25 + variable.particle_random_1*0.2', f'{SZ}*0.09*(1 - {AGE})', ['1', 'math.lerp(variable.color.g, 1, 0.5)', 'math.lerp(variable.color.b, 1, 0.3)', '1'],
         {'minecraft:emitter_shape_sphere': {'radius': 0.2, 'direction': 'outwards'}}, f'(5 + variable.particle_random_2*9)*{SZ}', {'linear_acceleration': [0, -9, 0], 'linear_drag_coefficient': 3})
particle('smoke', 'particles_blend', '3 + variable.size*2', '0.9 + variable.particle_random_1*0.7', f'{SZ}*(0.35 + {AGE}*0.9)', ['0.62', '0.62', '0.64', f'0.55*(1 - {AGE})'],
         {'minecraft:emitter_shape_sphere': {'radius': 0.3, 'direction': 'outwards'}}, f'0.8*{SZ}', {'linear_acceleration': [0, 0.8, 0], 'linear_drag_coefficient': 1.5})
particle('trail', 'particles_add', 1, 0.22, f'{SZ}*(1 - {AGE}*0.7)', COL(f'0.9*(1 - {AGE})'))
particle('ring', 'particles_add', 1, 0.3, f'{SZ}*(0.4 + {AGE}*2.2)', COL(f'0.8*(1 - {AGE})'))
w(f'{RP}/fogs/gundam_space.json', {'format_version': '1.16.100', 'minecraft:fog_settings': {'description': {'identifier': 'gundam:space'}, 'distance': {'air': {'fog_start': 180, 'fog_end': 420, 'fog_color': '#02030A', 'render_distance_type': 'fixed'}}}})
w(f'{RP}/biomes_client.json', {'biomes': {'the_end': {'fog_identifier': 'gundam:space'}}})
# ---------- 기체 ----------
B = lambda: {'type': 'bool', 'default': False, 'client_sync': True}; I = lambda a, b: {'type': 'int', 'range': [a, b], 'default': 0, 'client_sync': True}; F = lambda a, b: {'type': 'float', 'range': [a, b], 'default': 0.0, 'client_sync': True}
P = lambda n: f"q.property('gundam:{n}')"
EGG = {}; lang = {'pack.name': '건담 탑승', 'pack.description': desc, 'action.interact.gundam': '탑승'}
STG = {}; TFA = ['tf_to', 'tf_back', 'tf_idle', 'tf_move']; CKP = P('cockpit'); TFP = P('tf'); UNITRC = {}
WP_ = {'rifle', 'saber', 'blade', 'bazooka'}
def visible(m, glow):      # 손상 단계(gundam:dmg)에 따라 떨어진 부위와 그 손상 표시를 숨기고, 분리 조종 중에는 떨어져 나간 부위를 숨긴다
    bl = set(m['bones']); V = [{'*': not glow}, {'*_glow': glow}]; sf = '_glow'*glow; gone = {p: k for k, q in enumerate(m['ls'], 2) for p in q}; away = m['dr']['p'] if 'dr' in m and not m['dr']['all'] else []
    if not glow: V += [{'d_'+p: ' && '.join([f"{P('dmg')} >= {k}"]+([f"{P('dmg')} < {gone[p]}"] if p in gone else [])+['!'+P('split')]*(p in away))} for k, q in enumerate(m['dc'], 1) for p in q]
    V += [{p+'_x'+sf: P('eq')} for p in ('torso', 'shinL', 'shinR') if p+'_x'+sf in bl]      # 추가 장비 (equip.py)
    return V+[{p+sf: ' && '.join(([f"{P('dmg')} < {gone[p]}"] if p in gone else [])+['!'+P('split')]*(p in away))} for p in sorted(set(gone) | set(away)) if p+sf in bl]
fx = lambda n, props, fam, col=(.1, .1), phys=None, extra=None: {'format_version': FV, 'minecraft:entity': {'description': {'identifier': n, 'is_spawnable': False, 'is_summonable': True, **({'properties': props} if props else {})}, 'components': {'minecraft:type_family': {'family': [fam, 'gundam_fx', 'inanimate']}, 'minecraft:health': {'value': 1, 'max': 1}, 'minecraft:collision_box': {'width': col[0], 'height': col[1]}, 'minecraft:physics': phys or {'has_gravity': False, 'has_collision': False}, 'minecraft:pushable': {'is_pushable': False, 'is_pushable_by_piston': False}, 'minecraft:fire_immune': {}, 'minecraft:damage_sensor': {'triggers': [{'cause': 'all', 'deals_damage': 'no'}]}, **(extra or {})}}}
DECK = {k: v for f_ in glob.glob(HERE+'/meta_orig/_decks_*.json') for k, v in json.load(open(f_, encoding='utf8')).items() if v}      # 어깨 받침 (ms_engine.py): [x 왼쪽, 윗면 높이, z 앞, 크기]
for id, m in ms.items():
    if id in DECK: m['dk'] = DECK[id]
    K = m['K']; n = f'gundam:{id}'; an = lambda k: f'animation.gundam.{id}.{k}'; tf = m.get('tf'); cls = m['cls']
    ship = bool(m.get('ship')); sz = (12., 14.) if ship else (round(5*K, 1), round(20*K, 1)); sz = (sz[0], min(sz[1], round(min(d[1] for d in m['dk'])-1.2, 1))) if m.get('dk') else sz;      # 몸 충돌 상자는 어깨 받침보다 낮게 (위에 서는 곳은 받침)
    ntd = bool(m.get('ntd')); away = 'dr' in m and not m['dr']['all']; m['bones'] = [b['name'] for b in json.load(open(f'{RP}/models/entity/{id}.geo.json', encoding='utf8'))['minecraft:geometry'][0]['bones']]
    w(f'{BP}/entities/{id}.json', {'format_version': FV, 'minecraft:entity': {'description': {'identifier': n, 'is_spawnable': id in UNITS, 'is_summonable': True, 'properties': {'gundam:dark': B(), 'gundam:down': B(), 'gundam:paint': I(0, 17), 'gundam:hit': I(0, 6), 'gundam:weapon': I(0, 7), 'gundam:hold': I(0, 3), 'gundam:move': I(0, 3), 'gundam:tf': I(0, 3), 'gundam:fire': B(), 'gundam:guard': B(), 'gundam:left': B(), 'gundam:orbit': B(), 'gundam:cockpit': B(), 'gundam:pitch': F(-90., 90.), 'gundam:yaw': {**F(-181., 180.), 'default': -181.0}, 'gundam:dmg': I(0, 5), **({'gundam:split': B()} if away else {}), **({'gundam:eq': {**B(), 'default': True}} if m.get('eq') else {}), **({'gundam:awake': B()} if ntd else {}), **({'gundam:stg': I(0, m['stg'])} if m.get('stg') else {})}},
        'components': {'minecraft:type_family': {'family': [FAM, 'inanimate']}, 'minecraft:health': {'value': stats.hp(m), 'max': stats.hp(m)}, 'minecraft:collision_box': {'width': sz[0], 'height': sz[1]}, 'minecraft:is_collidable': {}, 'minecraft:custom_hit_test': {'hitboxes': [{'width': sz[0] if ship else round(9*K, 1), 'height': sz[1] if ship else round(23*K, 1), 'pivot': [0, (sz[1] if ship else round(23*K, 1))/2, 0]}]}, 'minecraft:physics': {'has_gravity': False} if ship else {}, 'minecraft:pushable': {'is_pushable': False, 'is_pushable_by_piston': False}, 'minecraft:knockback_resistance': {'value': 1.0}, 'minecraft:fire_immune': {}, 'minecraft:persistent': {}, 'minecraft:breathable': {'breathes_water': True, 'breathes_air': True},
            'minecraft:movement': {'value': 0.0}, 'minecraft:inventory': {'container_type': 'container', 'inventory_size': 9, 'private': True}, 'minecraft:damage_sensor': {'triggers': [{'cause': c, 'deals_damage': 'no'} for c in ('fall', 'suffocation', 'drowning')]},
            'minecraft:rideable': {'seat_count': 1, 'family_types': ['player'], 'interact_text': 'action.interact.gundam', 'crouching_skip_interact': True, 'dismount_mode': 'on_top_center', 'seats': [{'position': [0.0, round(m['seat']-1.2, 2), 0.0], 'lock_rider_rotation': 181}]}, 'minecraft:conditional_bandwidth_optimization': {}, 'minecraft:body_rotation_blocked': {}}}})
    acts = ['stand', 'walk', 'fly', 'crouch', 'hold_none', 'hold_saber', 'hold_rifle', 'kick_rifle', 'hold_bazooka', 'kick_bazooka', 'swing', 'left_stand', 'left_guard', 'left_aim', 'funnel_stow', 'funnel_orbit', 'jet_off', 'jet_on', 'look']+TFA*bool(tf)+([f'hit_{i}' for i in range(1, 7)]+['down'])*(not ship); ctl = ['legs', 'right', 'left', 'funnel']
    egg = 'gundam_egg_'+m.get('form_of', id)
    if id in UNITS: EGG[egg] = {'textures': [f'textures/items/unit/{id}']}; os.makedirs(f'{RP}/textures/items/unit', exist_ok=True); shutil.copy(f'{HERE}/icons/{id}.png', f'{RP}/textures/items/unit/{id}.png')
    w(f'{RP}/entity/{id}.entity.json', {'format_version': '1.10.0', 'minecraft:client_entity': {'description': {'identifier': n, 'materials': {'default': 'entity_alphatest_one_sided', 'soft': 'entity_alphablend'}, 'textures': {'default': f'textures/entity/{id}', 'cockpit': 'textures/entity/cockpit', 'display': 'textures/entity/display', **{f's{i}': f'textures/entity/{id}_s{i}' for i in range(1, m.get('stg', 0)+1)}}, 'geometry': {'default': f'geometry.gundam.{id}', 'cockpit': f'geometry.gundam.cockpit_{cls}', 'display': f'geometry.gundam.display_{cls}', **{f's{i}': f'geometry.gundam.{id}_s{i}' for i in range(1, m.get('stg', 0)+1)}},
        'animations': {**{a: an(a) for a in acts}, 'display': 'animation.gundam.display', 'face': 'animation.gundam.face', **{'c_'+c: f'controller.animation.gundam.{c}' for c in ctl+['jet']+['tf']*bool(tf)+['down']*(not ship)}},
        'scripts': {'animate': ([{'look': TFP+' == 0'}]+[{'c_'+c: TFP+' == 0'} for c in ctl]+[{'c_tf': TFP+' > 0'}] if tf else ['look']*(not ship)+['c_'+c for c in ctl])+['c_jet', 'display', 'face']+([{f'hit_{i}': f"{P('hit')} == {i}"} for i in range(1, 7)]+['c_down'])*(not ship)},
        'render_controllers': [{f'controller.render.gundam.{id}': '!'+CKP}]+[{f'controller.render.gundam.{id}_glow': '!'+CKP+(f" && {P('stg')} == 0" if m.get('stg') else '')}]*bool(m['glow'])+[{f'controller.render.gundam.{id}_fpw': CKP}]*bool(WP_ & set(m['bones']))+[{f'controller.render.gundam.{id}_fpw_glow': CKP}]*bool(m['glow'] and {p+'_glow' for p in WP_} & set(m['bones']))+[{'controller.render.gundam_cockpit'+'_ntd'*ntd: CKP+' && !'+P('dark')}, {'controller.render.gundam_display': CKP+' && !'+P('dark')}], **({'spawn_egg': {'texture': egg, 'texture_index': 0}} if id in UNITS else {})}}})
    lang[f'entity.{n}.name'] = m['ko']; UNITRC[f'controller.render.gundam.{id}'] = visible(m, False)
    if m.get('stg'): STG[f'controller.render.gundam.{id}'] = m['stg']      # 디스트로이 모드 변신 중간 단계: 장갑이 덜 벌어진 모델 (gundam:stg 1, 2)
    if m['glow']: UNITRC[f'controller.render.gundam.{id}_glow'] = (visible(m, True), ntd)
    if WP_ & set(m['bones']): UNITRC[f'controller.render.gundam.{id}_fpw'] = [{'*': False}]+[{p: True} for p in sorted(WP_) if p in m['bones']]      # 조종석 시점에서도 손에 든 무기는 보인다
    if m['glow'] and {p+'_glow' for p in WP_} & set(m['bones']): UNITRC[f'controller.render.gundam.{id}_fpw_glow'] = ([{'*': False}]+[{p+'_glow': True} for p in sorted(WP_) if p+'_glow' in m['bones']], ntd)
    # 잔해: 같은 모델에서 부위 하나만 보이는 엔티티. 관절이 엔티티 자리에 오게 옮기고 그 부위만 눕힌다
    wr = [(i, p) for i, p in enumerate(damage.WRECK) if p in m['j']]; pt = P('part'); wn = f'gundam:wreck_{id}'; soft = {'default': 'entity_alphatest_one_sided'}
    w(f'{BP}/entities/wreck_{id}.json', fx(wn, {'gundam:part': I(0, len(damage.WRECK)-1), **{'gundam:p'+a: F(-1600., 1600.) for a in 'xyz'}, 'gundam:roll': F(-180., 180.), 'gundam:lie': F(-180., 180.)}, 'gundam_wreck', (1.2, .8), {}, {'minecraft:persistent': {}, 'minecraft:conditional_bandwidth_optimization': {}}))
    w(f'{RP}/entity/wreck_{id}.entity.json', {'format_version': '1.10.0', 'minecraft:client_entity': {'description': {'identifier': wn, 'materials': soft, 'textures': {'default': f'textures/entity/{id}'}, 'geometry': {'default': f'geometry.gundam.{id}'}, 'animations': {'lie': f'animation.gundam.{id}.wreck'}, 'scripts': {'animate': ['lie']}, 'render_controllers': [f'controller.render.gundam.{id}_wreck']}}}); lang[f'entity.{wn}.name'] = m['ko']+' 잔해'
    w(f'{RP}/animations/wreck_{id}.animation.json', {'format_version': '1.8.0', 'animations': {f'animation.gundam.{id}.wreck': {'loop': True, 'bones': {'body': {'position': [P('px'), P('py'), P('pz')]}, **{p: {'rotation': [f"{pt} == {i} ? {P('lie')} : 0", 0, f"{pt} == {i} ? {P('roll')} : 0"]} for i, p in wr}}}}})
    UNITRC[f'controller.render.gundam.{id}_wreck'] = [{'*': False}]+[{p+s: f'{pt} == {i}'} for i, p in wr for s in ('', '_glow') if p+s in m['bones']]
    if 'dr' in m:      # 따로 조종하는 분리 유닛
        d = m['dr']; src = ms[d['src']]; dn = f'gundam:dr_{id}'; sb = src.get('bones') or [b['name'] for b in json.load(open(f"{RP}/models/entity/{d['src']}.geo.json", encoding='utf8'))['minecraft:geometry'][0]['bones']]; an2 = [f"animation.gundam.{d['src']}.{k}" for k in (['tf_idle'] if d['tf'] else ['stand', 'hold_none', 'left_stand', 'funnel_stow'])]
        w(f'{BP}/entities/dr_{id}.json', fx(dn, {}, 'gundam_drone', (3., 3.), None, {'minecraft:conditional_bandwidth_optimization': {}}))
        w(f'{RP}/entity/dr_{id}.entity.json', {'format_version': '1.10.0', 'minecraft:client_entity': {'description': {'identifier': dn, 'materials': soft, 'textures': {'default': f"textures/entity/{d['src']}"}, 'geometry': {'default': f"geometry.gundam.{d['src']}"}, 'animations': {'at': f'animation.gundam.{id}.drone', **{f'a{i}': a for i, a in enumerate(an2)}}, 'scripts': {'animate': ['at']+[f'a{i}' for i in range(len(an2))]}, 'render_controllers': [f'controller.render.gundam.{id}_drone', f'controller.render.gundam.{id}_drone_glow']}}}); lang[f'entity.{dn}.name'] = d['n']
        w(f'{RP}/animations/dr_{id}.animation.json', {'format_version': '1.8.0', 'animations': {f'animation.gundam.{id}.drone': {'loop': True, 'bones': {'body': {'position': [round(-d['c'][0]*16, 2), round(-d['c'][1]*16, 2), round(d['c'][2]*16, 2)]}}}}})
        UNITRC[f'controller.render.gundam.{id}_drone'] = [{'*': False}]+[{p: True} for p in d['p'] if p in sb]; UNITRC[f'controller.render.gundam.{id}_drone_glow'] = ([{'*': False}]+[{p+'_glow': True} for p in d['p'] if p+'_glow' in sb], False)
    if id in UNITS: lang[f'item.spawn_egg.entity.{n}.name'] = f"{m['ko']} ({m['h']:g}m)"
FACE = f"{P('yaw')} < -180 ? 0 : math.mod({P('yaw')} - q.body_y_rotation + 3780, 360) - 180"      # 기체 엔티티는 돌리지 않고 모델만 gundam:yaw 쪽으로 돌린다 (탄 사람 시선이 따라 돌지 않게)
w(f'{RP}/animations/face.animation.json', {'format_version': '1.8.0', 'animations': {'animation.gundam.face': {'loop': True, 'bones': {b: {'rotation': [0, FACE, 0]} for b in ('body', 'cockpit', 'display')}}}})
w(f'{RP}/animations/display.animation.json', {'format_version': '1.8.0', 'animations': {'animation.gundam.display': {'loop': True, 'bones': {'display': {'rotation': [P('pitch'), 0, 0]}}}}})
st = lambda anims, tr=(), bl=.2: {'animations': anims, **({'transitions': [{k: v} for k, v in tr]} if tr else {}), 'blend_transition': bl}
W = P('hold'); hold = {k: f'{W} == {i}' for i, k in enumerate(('none', 'saber', 'rifle', 'bazooka'))}; act = {'saber': 'swing', 'rifle': 'kick_rifle', 'bazooka': 'kick_bazooka'}
right = {k if k != 'none' else 'default': st(['hold_'+k], ([(act[k], f"{P('fire')} && {hold[k]}")] if k in act else [])+[(j if j != 'none' else 'default', hold[j]) for j in hold if j != k], .25) for k in hold}
for k, a in act.items(): right[a] = st([a], [(k, f"!{P('fire')}")], .1 if k == 'saber' else .05)
mv = P('move'); two = lambda a, b, prop, bl=.2: {'default': st([a], [('on', P(prop))], bl), 'on': st([b], [('default', '!'+P(prop))], bl)}
w(f'{RP}/animation_controllers/gundam.animation_controllers.json', {'format_version': '1.10.0', 'animation_controllers': {'controller.animation.gundam.'+k: {'initial_state': 'default', 'states': v} for k, v in dict(
    legs={k: st([v], [(j, f'{mv} == {i}') for j, i in (('default', 0), ('walk', 1), ('fly', 2), ('crouch', 3)) if j != k], .3 if k in ('fly', 'crouch') else .22) for k, v in (('default', 'stand'), ('walk', 'walk'), ('fly', 'fly'), ('crouch', 'crouch'))},
    right=right, left={k: st([v], [(j, c) for j, c in (('default', f"!{P('guard')} && !{P('left')}"), ('guard', P('guard')), ('aim', f"{P('left')} && !{P('guard')}")) if j != k], .2) for k, v in (('default', 'left_stand'), ('guard', 'left_guard'), ('aim', 'left_aim'))},
    funnel=two('funnel_stow', 'funnel_orbit', 'orbit', .4), down={'default': st([], [('down', P('down'))], .45), 'down': st(['down'], [('default', '!'+P('down'))], .6)}, jet={'default': st(['jet_off'], [('on', mv+' == 2')], 0.), 'on': st(['jet_on'], [('default', mv+' != 2')], 0.)},
    # 변신: gundam:tf 0 인간형, 1 변신 중, 2 변신 형태, 3 되돌아가는 중
    tf={'default': st(['tf_to'], [('idle', TFP+' == 2'), ('back', TFP+' == 3')], .1), 'idle': st(['tf_idle'], [('move', f'{TFP} == 2 && {mv} > 0'), ('back', TFP+' == 3')], .15), 'move': st(['tf_move'], [('idle', f'{TFP} == 2 && {mv} == 0'), ('back', TFP+' == 3')], .15), 'back': st(['tf_back'], [('default', TFP+' < 2')], .1)}).items()}})
rc = lambda vis, **k: {'geometry': 'Geometry.default', 'materials': [{'*': 'Material.default'}], 'textures': ['Texture.default'], 'part_visibility': vis, **k}
GREEN = {'r': 52/255, 'g': 245/255, 'b': 166/255, 'a': P('awake')+' ? 0.8 : 0.0'}      # 각성: 빛나는 사이코 프레임을 초록으로
SG = lambda n: {'arrays': {'geometries': {'Array.g': ['Geometry.default']+[f'Geometry.s{i}' for i in range(1, n+1)]}, 'textures': {'Array.t': ['Texture.default']+[f'Texture.s{i}' for i in range(1, n+1)]}}, 'geometry': f"Array.g[{P('stg')}]", 'textures': [f"Array.t[{P('stg')}]"]}
PCOL = [0xC3C6CB, 0, 0xF0F0EE, 0xA8ACB2, 0x5E636B, 0x26282E, 0x7A5230, 0xC22F35, 0xE8792A, 0xE9B52C, 0x7BC83A, 0x4E6A34, 0x1E969A, 0x5AB4E6, 0x2B4C9B, 0x6E3FA6, 0xC850B4, 0xE38FB0]      # gundam:paint: 0 회색(새 기체), 1 원작, 2~17 염료 (자바 ms_engine.py PDYE 와 같은 색)
def pch(sh): return ''.join(f"{P('paint')} == {i} ? {(c >> sh & 255)/255:.3f} : " for i, c in enumerate(PCOL) if i != 1)+'0'
PAINT = {'overlay_color': {'r': pch(16), 'g': pch(8), 'b': pch(0), 'a': f"{P('paint')} == 1 ? 0 : ({P('paint')} == 0 ? 0.62 : 0.5)"}}      # 몸 전체에 색을 덧입힌다 (빛나는 부분은 그대로)
PAINTED = lambda k: not k.endswith(('_wreck', '_glow', '_drone'))
w(f'{RP}/render_controllers/units.render_controllers.json', {'format_version': '1.10.0', 'render_controllers': {k: rc(v[0], ignore_lighting=True, **({'overlay_color': GREEN} if v[1] else {})) if isinstance(v, tuple) else {**rc(v), **(SG(STG[k]) if k in STG else {}), **(PAINT if PAINTED(k) else {})} for k, v in UNITRC.items()}})
scr = lambda n: {**rc([{'*': True}]+[{'ck_scr_'+k: P('weapon')+(f' == {i}' if i else ' == 0 || '+P('weapon')+' > 5')} for i, k in enumerate(('none', 'saber', 'rifle', 'bazooka', 'funnel', 'vulcan'))]+[{'ck_scr_ntd': n}], ignore_lighting=True), 'geometry': 'Geometry.cockpit', 'materials': [{'*': 'Material.soft'}], 'textures': ['Texture.cockpit']}
w(f'{RP}/render_controllers/gundam.render_controllers.json', {'format_version': '1.10.0', 'render_controllers': {'controller.render.gundam_shot': rc([{'*': True}], ignore_lighting=True), 'controller.render.gundam_lift': rc([{'*': True}]),
    'controller.render.gundam_beam': {**rc([{'*': True}], ignore_lighting=True), 'arrays': {'textures': {'Array.beams': [f'Texture.b{i}' for i in range(len(BEAMS))]}}, 'textures': [f"Array.beams[{P('skin')}]"]},
    'controller.render.gundam_cockpit': scr(False), 'controller.render.gundam_cockpit_ntd': scr(True), 'controller.render.gundam_field': {**rc([{'*': True}], ignore_lighting=True), 'materials': [{'*': 'Material.soft'}], 'arrays': {'textures': {'Array.f': ['Texture.default', 'Texture.big']}}, 'textures': [f"Array.f[{P('skin')}]"]},
    'controller.render.gundam_display': {**rc([{'*': True}], ignore_lighting=True), 'geometry': 'Geometry.display', 'materials': [{'*': 'Material.soft'}], 'textures': ['Texture.display']}}})
# ---------- 탄 ----------
for s, ko in (('shot_beam', '빔'), ('shot_rocket', '로켓탄'), ('shot_bullet', '기관포탄')):
    w(f'{BP}/entities/{s}.json', {'format_version': FV, 'minecraft:entity': {'description': {'identifier': 'gundam:'+s, 'is_spawnable': False, 'is_summonable': True, 'properties': {'gundam:yaw': F(-180., 180.), 'gundam:pitch': F(-90., 90.), **({'gundam:skin': I(0, len(BEAMS)-1)} if s == 'shot_beam' else {})}}, 'components': {'minecraft:type_family': {'family': ['gundam_shot', 'inanimate']}, 'minecraft:health': {'value': 1, 'max': 1}, 'minecraft:collision_box': {'width': .1, 'height': .1}, 'minecraft:physics': {'has_gravity': False, 'has_collision': False}, 'minecraft:pushable': {'is_pushable': False, 'is_pushable_by_piston': False}, 'minecraft:damage_sensor': {'triggers': [{'cause': 'all', 'deals_damage': 'no'}]}, 'minecraft:timer': {'looping': False, 'time': 4.0, 'time_down_event': {'event': 'gundam:despawn'}}}, 'component_groups': {'gundam:gone': {'minecraft:instant_despawn': {}}}, 'events': {'gundam:despawn': {'add': {'component_groups': ['gundam:gone']}}}}})
    w(f'{RP}/entity/{s}.entity.json', {'format_version': '1.10.0', 'minecraft:client_entity': {'description': {'identifier': 'gundam:'+s, 'materials': {'default': 'entity_alphatest_one_sided'}, 'textures': {f'b{i}': 'textures/entity/beam/'+c.lower() for i, c in enumerate(BEAMS)} if s == 'shot_beam' else {'default': 'textures/entity/'+s}, 'geometry': {'default': 'geometry.gundam.'+s}, 'animations': {'aim': 'animation.gundam.shot.aim'}, 'scripts': {'animate': ['aim']}, 'render_controllers': ['controller.render.gundam_beam' if s == 'shot_beam' else 'controller.render.gundam_shot']}}}); lang[f'entity.gundam:{s}.name'] = ko
w(f'{RP}/animations/shot.animation.json', {'format_version': '1.8.0', 'animations': {'animation.gundam.shot.aim': {'loop': True, 'bones': {'body': {'rotation': [P('pitch'), '-'+P('yaw'), 0]}}}}})
# ---------- 승하차 와이어 ----------
DECK_SIZES = range(1, 9)      # 받침 크기별 충돌 상자 (엔티티 하나는 크기 하나라서 묶음으로 바꾼다)
w(f'{BP}/entities/deck.json', {'format_version': FV, 'minecraft:entity': {'description': {'identifier': 'gundam:deck', 'is_spawnable': False, 'is_summonable': True},
    'component_groups': {f's{n}': {'minecraft:collision_box': {'width': n, 'height': .5}} for n in DECK_SIZES},
    'components': {'minecraft:type_family': {'family': ['gundam_deck', 'inanimate']}, 'minecraft:health': {'value': 1000, 'max': 1000}, 'minecraft:collision_box': {'width': 1, 'height': .5}, 'minecraft:is_collidable': {},
        'minecraft:physics': {'has_gravity': False, 'has_collision': False}, 'minecraft:pushable': {'is_pushable': False, 'is_pushable_by_piston': False}, 'minecraft:knockback_resistance': {'value': 1},
        'minecraft:damage_sensor': {'triggers': [{'cause': 'all', 'deals_damage': 'no'}]}, 'minecraft:fire_immune': {}, 'minecraft:custom_hit_test': {'hitboxes': [{'width': 0, 'height': 0, 'pivot': [0, 0, 0]}]}},
    'events': {f'gundam:s{n}': {'add': {'component_groups': [f's{n}']}, 'remove': {'component_groups': [f's{k}' for k in DECK_SIZES if k != n]}} for n in DECK_SIZES}}})
w(f'{RP}/entity/deck.entity.json', {'format_version': '1.10.0', 'minecraft:client_entity': {'description': {'identifier': 'gundam:deck', 'materials': {'default': 'entity_alphatest'}, 'textures': {'default': 'textures/entity/lift'}, 'geometry': {'default': 'geometry.gundam.deck'}, 'render_controllers': ['controller.render.gundam_lift']}}})
w(f'{RP}/models/entity/deck.geo.json', {'format_version': '1.12.0', 'minecraft:geometry': [{'description': {'identifier': 'geometry.gundam.deck', 'texture_width': 16, 'texture_height': 16}, 'bones': [{'name': 'root', 'pivot': [0, 0, 0]}]}]})      # 보이지 않음
w(f'{BP}/entities/lift.json', {'format_version': FV, 'minecraft:entity': {'description': {'identifier': 'gundam:lift', 'is_spawnable': False, 'is_summonable': True, 'properties': {'gundam:len': F(0., 40.)}}, 'components': {'minecraft:type_family': {'family': ['gundam_lift', 'inanimate']}, 'minecraft:health': {'value': 1, 'max': 1}, 'minecraft:collision_box': {'width': .1, 'height': .1}, 'minecraft:physics': {'has_gravity': False, 'has_collision': False}, 'minecraft:pushable': {'is_pushable': False, 'is_pushable_by_piston': False}, 'minecraft:damage_sensor': {'triggers': [{'cause': 'all', 'deals_damage': 'no'}]}, 'minecraft:rideable': {'seat_count': 1, 'family_types': ['player'], 'pull_in_entities': False, 'seats': [{'position': [0., .1, 0.]}]}, 'minecraft:timer': {'looping': False, 'time': 15.0, 'time_down_event': {'event': 'gundam:despawn'}}}, 'component_groups': {'gundam:gone': {'minecraft:instant_despawn': {}}}, 'events': {'gundam:despawn': {'add': {'component_groups': ['gundam:gone']}}}}})
w(f'{RP}/entity/lift.entity.json', {'format_version': '1.10.0', 'minecraft:client_entity': {'description': {'identifier': 'gundam:lift', 'materials': {'default': 'entity_alphatest'}, 'textures': {'default': 'textures/entity/lift'}, 'geometry': {'default': 'geometry.gundam.lift'}, 'animations': {'wire': 'animation.gundam.lift.wire'}, 'scripts': {'animate': ['wire']}, 'render_controllers': ['controller.render.gundam_lift']}}}); lang['entity.gundam:lift.name'] = '승강 와이어'
w(f'{RP}/animations/lift.animation.json', {'format_version': '1.8.0', 'animations': {'animation.gundam.lift.wire': {'loop': True, 'bones': {'wire': {'scale': [1, P('len'), 1]}}}}})
# ---------- 사이코 필드 방어막 ----------
w(f'{BP}/entities/field.json', fx('gundam:field', {'gundam:size': F(0., 40.), 'gundam:skin': I(0, 1)}, 'gundam_field'))
w(f'{RP}/entity/field.entity.json', {'format_version': '1.10.0', 'minecraft:client_entity': {'description': {'identifier': 'gundam:field', 'materials': {'default': 'entity_alphatest', 'soft': 'entity_alphablend'}, 'textures': {'default': 'textures/entity/field', 'big': 'textures/entity/field2'}, 'geometry': {'default': 'geometry.gundam.field'}, 'animations': {'size': 'animation.gundam.field.size'}, 'scripts': {'animate': ['size']}, 'render_controllers': ['controller.render.gundam_field']}}}); lang['entity.gundam:field.name'] = '사이코 필드'
w(f'{RP}/animations/field.animation.json', {'format_version': '1.8.0', 'animations': {'animation.gundam.field.size': {'loop': True, 'bones': {'body': {'scale': P('size')}}}}})
# ---------- 제작법(자바와 같은 재료), 크리에이티브 묶음 ----------
BE = {'iron_chain': 'lead', 'note_block': 'noteblock', 'slime_block': 'slime'}; shutil.rmtree(f'{BP}/recipes', ignore_errors=True); GR = {}
BI = lambda x: {'item': 'gundam:'+x[10:] if x.startswith('nu_blocks:') else 'minecraft:'+BE.get(x[10:], x[10:])}      # 자바 이름 -> 베드락 이름 (모드 재료는 gundam:)
JZ = zipfile.ZipFile(glob.glob(f'{HERE}/../gundarium_mod/gundarium-blocks-*.jar')[0])      # 키트 제작법은 모드 판(전용 재료)을 쓴다
for id, m in UNITS.items():
    d = json.loads(JZ.read(f'data/nu_blocks/recipe/kit/{id}.json')); key = {c: BI(x) for c, x in d['key'].items()}
    w(f'{BP}/recipes/{id}.json', {'format_version': '1.20.10', 'minecraft:recipe_shaped': {'description': {'identifier': f'gundam:kit_{id}'}, 'tags': ['crafting_table'], 'pattern': d['pattern'], 'key': key, 'unlock': [{'item': 'gundam:gundarium_alloy'}], 'result': {'item': f'gundam:{id}_spawn_egg', 'count': 1}}}); GR.setdefault(m['u'], []).append(f'gundam:{id}_spawn_egg')
MATS = json.loads(JZ.read('nu_blocks.materials.json'))['materials']; MK = json.loads(JZ.read('assets/nu_blocks/lang/ko_kr.json')); os.makedirs(f'{RP}/textures/items/material', exist_ok=True); MTX = {}
for mt in MATS:      # 제작 재료 (자바 모드와 같은 그림, 이름, 제작법)
    i = mt['id']; open(f'{RP}/textures/items/material/{i}.png', 'wb').write(JZ.read(f'assets/nu_blocks/textures/item/material/{i}.png')); MTX['gundam_mat_'+i] = {'textures': ['textures/items/material/'+i]}
    w(f'{BP}/items/mat_{i}.json', {'format_version': FV, 'minecraft:item': {'description': {'identifier': 'gundam:'+i, 'menu_category': {'category': 'items', 'group': 'gundam:gundam.group.mat'}}, 'components': {'minecraft:icon': {'textures': {'default': 'gundam_mat_'+i}}, 'minecraft:max_stack_size': 64}}}); lang[f'item.gundam:{i}.name'] = MK[f'item.nu_blocks.{i}']
    w(f'{BP}/recipes/mat_{i}.json', {'format_version': '1.20.10', 'minecraft:recipe_shaped': {'description': {'identifier': f'gundam:mat_{i}'}, 'tags': ['crafting_table'], 'pattern': mt['pattern'], 'key': {c: BI(x) for c, x in mt['key'].items()}, 'unlock': [{'item': 'minecraft:iron_ingot'}, {'item': 'gundam:gundarium_ingot'}], 'result': {'item': 'gundam:'+i, 'count': mt['count']}}})
lang['gundam:gundam.group.mat'] = '건담 재료'
for i, u in enumerate(GR): lang[f'gundam.group.u{i}'] = '건담 기체: '+u
# ---------- 플레이어용 소형 무장 (자바 모드 gear_* 와 같은 이름, 제작법). 아이콘은 bedrock_gear.py 가 기체 무기 모델로 그린다. 쏘기·불·제트팩은 스크립트 ----------
GE = json.load(open(f'{tmp}/_gear/gear.json', encoding='utf8')); os.makedirs(f'{RP}/textures/items/gear', exist_ok=True); GEARS = []      # gear.py 의 목록 (bedrock_gear.py 가 넘김: 이 파이썬에는 numpy 가 없다)
GC = {'gear_beam_rifle': {'minecraft:durability': {'max_durability': 600}}, 'gear_beam_magnum': {'minecraft:durability': {'max_durability': 300}}, 'gear_bazooka': {'minecraft:durability': {'max_durability': 200}},
      'gear_beam_saber': {'minecraft:damage': 8, 'minecraft:durability': {'max_durability': 1500}, 'minecraft:enchantable': {'slot': 'sword', 'value': 12}, 'minecraft:can_destroy_in_creative': False},
      'gear_heat_hawk': {'minecraft:damage': 9, 'minecraft:durability': {'max_durability': 1500}, 'minecraft:enchantable': {'slot': 'axe', 'value': 12}, 'minecraft:can_destroy_in_creative': False},
      'gear_shield': {'minecraft:allow_off_hand': True, 'minecraft:wearable': {'slot': 'slot.weapon.offhand', 'protection': 0}, 'minecraft:durability': {'max_durability': 900}},
      'gear_jetpack': {'minecraft:wearable': {'slot': 'slot.armor.chest', 'protection': 3}, 'minecraft:durability': {'max_durability': 500}, 'minecraft:enchantable': {'slot': 'armor_torso', 'value': 10}}}
for g in GE['GEAR']:
    i = g['id']; shutil.copy(f'{tmp}/_gear/{i}.png', f'{RP}/textures/items/gear/{i}.png'); MTX['gundam_'+i] = {'textures': ['textures/items/gear/'+i]}; GEARS.append('gundam:'+i)
    w(f'{BP}/items/{i}.json', {'format_version': FV, 'minecraft:item': {'description': {'identifier': 'gundam:'+i, 'menu_category': {'category': 'equipment', 'group': 'gundam:gundam.group.gear'}}, 'components': {
        'minecraft:icon': {'textures': {'default': 'gundam_'+i}}, 'minecraft:max_stack_size': 1, 'minecraft:hand_equipped': g['kind'] in ('gun', 'blade'), 'minecraft:display_name': {'value': f'item.gundam:{i}.name'}, **GC[i]}}}); lang[f'item.gundam:{i}.name'] = g['ko']
    pat, key = GE['RECIPE'][i]; kk = dict(A='gundam:gundarium_alloy', P='gundam:armor_plate', F='gundam:movable_frame', T='minecraft:tnt', B='minecraft:blaze_powder', R='minecraft:firework_rocket', **{str(n): f'gundam:reactor_{n}' for n in range(1, 6)})
    w(f'{BP}/recipes/{i}.json', {'format_version': '1.20.10', 'minecraft:recipe_shaped': {'description': {'identifier': 'gundam:'+i}, 'tags': ['crafting_table'], 'pattern': pat, 'key': {c: {'item': kk[c]} for c in set(''.join(pat)) - {' '}}, 'unlock': [{'item': 'gundam:gundarium_alloy'}], 'result': {'item': 'gundam:'+i, 'count': 1}}})
assert all(f'gundam:{x["id"]}' in [f'gundam:{m["id"]}' for m in MATS] for x in [{'id': 'gundarium_alloy'}, {'id': 'armor_plate'}, {'id': 'movable_frame'}]+[{'id': f'reactor_{n}'} for n in range(1, 6)])
lang['gundam:gundam.group.gear'] = '건담 소형 무장'
os.makedirs(f'{RP}/textures/models/armor', exist_ok=True); open(f'{RP}/textures/models/armor/gundam_jetpack.png', 'wb').write(zipfile.ZipFile(glob.glob(f'{HERE}/../완성본/자바/gundam-java-*.jar')[0]).read('assets/nu_blocks/textures/entity/equipment/humanoid/jetpack.png'))      # 자바 모드와 같은 등짐 그림 (64x32 갑옷 층)
w(f'{RP}/attachables/gear_jetpack.json', {'format_version': '1.10.0', 'minecraft:attachable': {'description': {'identifier': 'gundam:gear_jetpack', 'materials': {'default': 'armor', 'enchanted': 'armor_enchanted'},
    'textures': {'default': 'textures/models/armor/gundam_jetpack', 'enchanted': 'textures/misc/enchanted_item_glint'}, 'geometry': {'default': 'geometry.humanoid.armor.chestplate'}, 'scripts': {'parent_setup': 'variable.chest_layer_visible = 0.0;'}, 'render_controllers': ['controller.render.armor']}}})
# ---------- 건다리움 블록 (자바 모드 gundarium-blocks 와 같은 모양, 이름, 제작법) ----------
JAR = glob.glob(f'{HERE}/../gundarium_mod/gundarium-blocks-*.jar')[0]; BG = {'armor': [], 'vent': [], 'psycho': []}
with zipfile.ZipFile(JAR) as z:
    BL = json.loads(z.read('nu_blocks.blocks.json'))['blocks']; BK = json.loads(z.read('assets/nu_blocks/lang/ko_kr.json')); os.makedirs(f'{RP}/textures/blocks/gundam', exist_ok=True); TD = {}
    for b in BL:
        i = b['id']; open(f'{RP}/textures/blocks/gundam/{i}.png', 'wb').write(z.read(f'assets/nu_blocks/textures/block/{i}.png')); TD['gundam_'+i] = {'textures': f'textures/blocks/gundam/{i}'}
        g = 'psycho' if b['light'] else 'vent' if i.endswith('_vent') else 'armor'; BG[g].append('gundam:'+i)
        w(f'{BP}/blocks/{i}.json', {'format_version': FV, 'minecraft:block': {'description': {'identifier': 'gundam:'+i, 'menu_category': {'category': 'construction'}}, 'components': {
            'minecraft:geometry': 'minecraft:geometry.full_block', 'minecraft:material_instances': {'*': {'texture': 'gundam_'+i, 'render_method': 'opaque'}}, 'minecraft:destructible_by_mining': {'seconds_to_destroy': 2.5}, 'minecraft:destructible_by_explosion': {'explosion_resistance': 9},
            **({'minecraft:light_emission': min(15, b['light'])} if b['light'] else {}), 'tag:gundarium': {}}}})
        lang[f'tile.gundam:{i}.name'] = BK[f'block.nu_blocks.{i}']
        if i != 'nu_white_armor':      # 석재 절단기: 기본 블록 <-> 나머지 (두 번이면 어느 것이든)
            for a_, b_ in (('nu_white_armor', i), (i, 'nu_white_armor')): w(f'{BP}/recipes/cut_{a_}_to_{b_}.json', {'format_version': '1.20.10', 'minecraft:recipe_shapeless': {'description': {'identifier': f'gundam:cut_{a_}_to_{b_}'}, 'tags': ['stonecutter'], 'ingredients': [{'item': 'gundam:'+a_}], 'unlock': [{'item': 'gundam:'+a_}], 'result': {'item': 'gundam:'+b_, 'count': 1}}})
# ---------- 건다리움 광물 (자바 모드 ore.py 와 같은 이름·그림·생성 높이): 광석 -> 원석 -> 주괴 -> 합금 ----------
with zipfile.ZipFile(JAR) as z:
    OR = json.loads(z.read('nu_blocks.ores.json')); os.makedirs(f'{RP}/textures/blocks/gundam/ore', exist_ok=True); os.makedirs(f'{RP}/textures/items/ore', exist_ok=True); ORE_B = {}
    for b in OR['blocks']:
        i = b['id']; open(f'{RP}/textures/blocks/gundam/ore/{i}.png', 'wb').write(z.read(f'assets/nu_blocks/textures/block/ore/{i}.png')); TD['gundam_'+i] = {'textures': f'textures/blocks/gundam/ore/{i}'}; ORE_B[i] = b['sound']
        ore = i.endswith('_ore')
        w(f'{BP}/blocks/{i}.json', {'format_version': FV, 'minecraft:block': {'description': {'identifier': 'gundam:'+i, 'menu_category': {'category': 'construction', 'group': 'gundam:gundam.group.b_ore'}}, 'components': {
            'minecraft:geometry': 'minecraft:geometry.full_block', 'minecraft:material_instances': {'*': {'texture': 'gundam_'+i, 'render_method': 'opaque'}},
            'minecraft:destructible_by_mining': {'seconds_to_destroy': b['hard'], 'item_specific_speeds': [{'item': {'tags': "q.any_tag('minecraft:is_pickaxe')"}, 'destroy_speed': round(b['hard'] / 5, 2)}]},
            'minecraft:destructible_by_explosion': {'explosion_resistance': b['res']}, 'minecraft:loot': f'loot_tables/blocks/gundam_{i}.json'}}})
        w(f'{BP}/loot_tables/blocks/gundam_{i}.json', {'pools': [{'rolls': 1, 'entries': [{'type': 'item', 'name': 'gundam:'+('raw_gundarium' if ore else i), 'weight': 1}]}]})      # 광석은 원석 1개
        lang[f'tile.gundam:{i}.name'] = b['ko']
    for it in OR['items']:
        i = it['id']; open(f'{RP}/textures/items/ore/{i}.png', 'wb').write(z.read(f'assets/nu_blocks/textures/item/ore/{i}.png')); MTX['gundam_'+i] = {'textures': ['textures/items/ore/'+i]}
        w(f'{BP}/items/{i}.json', {'format_version': FV, 'minecraft:item': {'description': {'identifier': 'gundam:'+i, 'menu_category': {'category': 'items', 'group': 'gundam:gundam.group.mat'}}, 'components': {'minecraft:icon': {'textures': {'default': 'gundam_'+i}}, 'minecraft:max_stack_size': 64}}}); lang[f'item.gundam:{i}.name'] = it['ko']
for src in ('raw_gundarium', 'gundarium_ore', 'deepslate_gundarium_ore'):      # 화로·용광로
    w(f'{BP}/recipes/smelt_{src}.json', {'format_version': '1.12', 'minecraft:recipe_furnace': {'description': {'identifier': f'gundam:smelt_{src}'}, 'tags': ['furnace', 'blast_furnace'], 'input': 'gundam:'+src, 'output': 'gundam:gundarium_ingot'}})
for blk, it in (('raw_gundarium_block', 'raw_gundarium'), ('gundarium_ingot_block', 'gundarium_ingot')):      # 9개 <-> 블록
    w(f'{BP}/recipes/{blk}.json', {'format_version': '1.20.10', 'minecraft:recipe_shaped': {'description': {'identifier': 'gundam:'+blk}, 'tags': ['crafting_table'], 'pattern': ['###', '###', '###'], 'key': {'#': {'item': 'gundam:'+it}}, 'unlock': [{'item': 'gundam:'+it}], 'result': {'item': 'gundam:'+blk, 'count': 1}}})
    w(f'{BP}/recipes/{it}_from_{blk}.json', {'format_version': '1.20.10', 'minecraft:recipe_shapeless': {'description': {'identifier': f'gundam:{it}_from_{blk}'}, 'tags': ['crafting_table'], 'ingredients': [{'item': 'gundam:'+blk}], 'unlock': [{'item': 'gundam:'+blk}], 'result': {'item': 'gundam:'+it, 'count': 9}}})
V = OR['vein']      # 오버월드 지하: 돌 -> 광석, 심층암 -> 심층암 광석
w(f'{BP}/features/gundarium_ore_feature.json', {'format_version': '1.13.0', 'minecraft:ore_feature': {'description': {'identifier': 'gundam:gundarium_ore_feature'}, 'count': V['size'], 'replace_rules': [
    {'places_block': 'gundam:gundarium_ore', 'may_replace': ['minecraft:stone', 'minecraft:granite', 'minecraft:diorite', 'minecraft:andesite']}, {'places_block': 'gundam:deepslate_gundarium_ore', 'may_replace': ['minecraft:deepslate', 'minecraft:tuff']}]}})
w(f'{BP}/feature_rules/gundarium_ore_rule.json', {'format_version': '1.13.0', 'minecraft:feature_rules': {'description': {'identifier': 'gundam:gundarium_ore_rule', 'places_feature': 'gundam:gundarium_ore_feature'},
    'conditions': {'placement_pass': 'underground_pass', 'minecraft:biome_filter': [{'test': 'has_biome_tag', 'operator': '==', 'value': 'overworld'}]},
    'distribution': {'iterations': V['count'], 'coordinate_eval_order': 'zyx', 'x': {'distribution': 'uniform', 'extent': [0, 16]}, 'y': {'distribution': 'uniform', 'extent': [V['lo'], V['hi']]}, 'z': {'distribution': 'uniform', 'extent': [0, 16]}}}})
w(f'{RP}/textures/terrain_texture.json', {'resource_pack_name': 'gundam', 'texture_name': 'atlas.terrain', 'padding': 8, 'num_mip_levels': 4, 'texture_data': TD})
w(f'{RP}/blocks.json', {'format_version': '1.21.40', **{'gundam:'+b['id']: {'sound': 'metal'} for b in BL}, **{'gundam:'+i: {'sound': snd} for i, snd in ORE_B.items()}})
w(f'{BP}/recipes/gundarium.json', {'format_version': '1.20.10', 'minecraft:recipe_shaped': {'description': {'identifier': 'gundam:gundarium'}, 'tags': ['crafting_table'], 'pattern': ['###', '#C#', '###'], 'key': {'#': {'item': 'minecraft:iron_ingot'}, 'C': {'item': 'minecraft:copper_ingot'}}, 'unlock': [{'item': 'minecraft:iron_ingot'}], 'result': {'item': 'gundam:nu_white_armor', 'count': 4}}})
BG['ore'] = ['gundam:'+b['id'] for b in OR['blocks']]
for k, ko in (('armor', '건다리움 장갑'), ('vent', '건다리움 방열 장갑'), ('psycho', '사이코 프레임'), ('ore', '건다리움 광물')): lang[f'gundam:gundam.group.b_{k}'] = ko
w(f'{BP}/item_catalog/crafting_item_catalog.json', {'format_version': '1.21.60', 'minecraft:crafting_items_catalog': {'categories': [{'category_name': 'equipment', 'groups': [{'group_identifier': {'icon': v[0], 'name': f'gundam:gundam.group.u{i}'}, 'items': v} for i, v in enumerate(GR.values())]+[{'group_identifier': {'icon': GEARS[0], 'name': 'gundam:gundam.group.gear'}, 'items': GEARS}]},
    {'category_name': 'construction', 'groups': [{'group_identifier': {'icon': v[0], 'name': f'gundam:gundam.group.b_{k}'}, 'items': v} for k, v in BG.items()]},
    {'category_name': 'items', 'groups': [{'group_identifier': {'icon': 'gundam:'+MATS[-1]['id'], 'name': 'gundam:gundam.group.mat'}, 'items': ['gundam:raw_gundarium', 'gundam:gundarium_ingot']+['gundam:'+mt['id'] for mt in MATS]}]}]}})      # 생성 알은 장비 탭, 재료는 아이템 탭에 따로 묶는다
for i in range(len(GR)): lang[f'gundam:gundam.group.u{i}'] = lang[f'gundam.group.u{i}']
# ---------- 아이템, 카메라, 소리, 글자, 스크립트 ----------
IT = {'saber': ('격투 무장', 'iron_sword'), 'rifle': ('사격 무장', 'spyglass'), 'bazooka': ('중화기', 'blaze_rod'), 'funnel': ('특수 무장', 'end_crystal'), 'vulcan': ('보조 무장', 'iron_nugget'), 'shield': ('방패', 'netherite_scrap'), 'view': ('시점 전환', 'ender_eye'), 'tf': ('변신', 'nether_star'), 'combo': ('합체 / 분리', 'slimeball'), 'unit': ('분리 유닛 조종', 'elytra'), 'psycho': ('사이코 필드', 'amethyst_shard'), 'equip': ('추가 장비', 'firework_rocket')}
for k, (ko, tex) in IT.items():
    w(f'{BP}/items/{k}.json', {'format_version': FV, 'minecraft:item': {'description': {'identifier': 'gundam:w_'+k, 'menu_category': {'category': 'none'}}, 'components': {'minecraft:icon': {'textures': {'default': 'gundam_'+k}}, 'minecraft:max_stack_size': 1, 'minecraft:hand_equipped': False, 'minecraft:display_name': {'value': f'item.gundam:w_{k}'}}}}); lang[f'item.gundam:w_{k}'] = ko
w(f'{RP}/textures/item_texture.json', {'resource_pack_name': 'gundam', 'texture_name': 'atlas.items', 'texture_data': {'gundam_'+k: {'textures': ['textures/items/'+t]} for k, (_, t) in IT.items()}|EGG|MTX})
w(f'{BP}/cameras/presets/chase.json', {'format_version': '1.21.90', 'minecraft:camera_preset': {'identifier': 'gundam:chase', 'inherit_from': 'minecraft:follow_orbit', 'radius': 34, 'entity_offset': [0, 0, 0], 'view_offset': [0, 0]}})
SND = {'beam_rifle': ['beam_rifle1', 'beam_rifle2', 'beam_rifle3'], 'beam_hit': ['beam_hit'], 'bazooka': ['bazooka'], 'explosion': ['explosion1', 'explosion2', 'explosion3'], 'vulcan': ['vulcan1', 'vulcan2', 'vulcan3'], 'funnel_fire': ['funnel_fire1', 'funnel_fire2', 'funnel_fire3'], 'funnel_launch': ['funnel_launch'], 'saber_on': ['saber_on'], **{x: [x] for x in ('barrier', 'dock', 'undock')}, 'saber_swing': ['saber_swing1', 'saber_swing2'], 'step': ['step1', 'step2', 'step3', 'step4'], 'boot': ['boot'], **{x: [x] for x in ('saber_hit', 'jet_loop', 'shield_block')}}
w(f'{RP}/sounds/sound_definitions.json', {'format_version': '1.20.20', 'sound_definitions': {'gundam.'+k: {'category': 'player', 'max_distance': 96., 'sounds': [f'sounds/gundam/{x}' for x in v]} for k, v in SND.items()}}); os.makedirs(f'{RP}/sounds/gundam', exist_ok=True)
for x in sum(SND.values(), []): shutil.copy(f'{NU}/sounds/{x}.ogg', f'{RP}/sounds/gundam/{x}.ogg')
for p in (BP, RP):
    for l in ('ko_KR', 'en_US'): w(f'{p}/texts/{l}.lang', '\n'.join(f'{k}={v}' for k, v in lang.items())+'\n')
    w(f'{p}/texts/languages.json', ['ko_KR', 'en_US'])
s = open(HERE+'/bedrock_main.js', encoding='utf8').read(); assert '/*DATA*/ {}' in s; w(f'{BP}/scripts/main.js', s.replace('/*DATA*/ {}', json.dumps({k: {a: m[a] for a in ('ko', 'en', 'K', 'w', 'shield', 'seat', 'ds', 'dl', 'df', 'tf', 'form', 'combo', 'ship', 'ntd', 'stg', 'ls', 'j', 'dk', 'eq') if a in m}|({'dr': {a: m['dr'][a] for a in ('n', 'all', 'c', 'tf')}} if 'dr' in m else {})|{'beam': BEAMS.index(m['beam']), 'bc': m['beam']} for k, m in ms.items()}, ensure_ascii=False)))
shutil.copy(f'{tmp}/_sites.js', f'{BP}/scripts/sites.js')
z = f'{out}/gundam.mcaddon'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as Z:
    for p in (BP, RP):
        for r, _, fs in os.walk(p):
            for x in fs: f = os.path.join(r, x); Z.write(f, os.path.relpath(f, out).replace('\\', '/'))
print('MCADDON', len(ms), 'mechs', round(os.path.getsize(z)/1e6, 1), 'MB')
