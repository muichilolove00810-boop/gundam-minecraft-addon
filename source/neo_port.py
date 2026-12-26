# 26.3 데이터팩·리소스팩 (기체) -> NeoForge 1.21.1 모드 자원. python neo_port.py <데이터팩> <리소스팩> <출력 resources 폴더>
# 1.21.1 에 없는 것은 모드(nu.create)가 대신한다:
#   item_model -> 부품 컴포넌트 nu_blocks:model, custom_model_data(색·문자열 목록) -> nu_blocks:cmd, equippable 의 camera_overlay -> nu_blocks:overlay
#   rotate 명령, camera_distance 속성(nu_blocks:camera_distance), 플레이어 입력 조건(nu_blocks:input), 1인칭 숨김(셰이더 표 -> hide.json)
#   26.3 모델(축 여러 개 회전)·아이템 정의(select·condition·composite)는 assets/<ns>/nu26/ 에 그대로 두고 모드가 읽어 그린다 (바닐라가 읽지 않게 옮김)
import sys, os, re, json, shutil, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbt
DP, RP, OUT = sys.argv[1:4]
J = lambda p: json.load(open(p, encoding='utf-8'))
def W(p, d):
    p = os.path.join(OUT, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    if isinstance(d, (dict, list)): d = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
    open(p, 'wb').write(d.encode('utf-8') if isinstance(d, str) else d)
N = dict(func=0, pred=0, struct=0, json=0, skip=0)

# ---------- 함수 ----------
PLAYER_ATTR = {'entity_interaction_range', 'block_interaction_range', 'block_break_speed', 'mining_efficiency', 'sneaking_speed', 'submerged_mining_speed', 'sweeping_damage_ratio'}
def attr(name):      # 26.3 속성 이름 -> 1.21.1
    if name == 'camera_distance': return 'nu_blocks:camera_distance'
    return 'minecraft:' + ('player.' if name in PLAYER_ATTR else 'generic.') + name
SLOT = {'offhand': 'Inventory[{Slot:-106b}]', 'head': 'Inventory[{Slot:103b}]', 'chest': 'Inventory[{Slot:102b}]', 'legs': 'Inventory[{Slot:101b}]', 'feet': 'Inventory[{Slot:100b}]', 'mainhand': 'SelectedItem'}
def span(s, i):      # s[i] 가 { 또는 [ 일 때 짝이 맞는 닫는 괄호 다음 위치 (따옴표 안은 건너뜀)
    d = 0; q = None; k = i
    while k < len(s):
        c = s[k]
        if q:
            if c == '\\': k += 2; continue
            if c == q: q = None
        elif c in '"\'': q = c
        elif c in '{[': d += 1
        elif c in '}]':
            d -= 1
            if d == 0: return k+1
        k += 1
    raise ValueError('괄호 짝 없음: '+s[i:i+80])
def sq(t): return "'" + t.replace('\\', '\\\\').replace("'", "\\'") + "'"      # JSON 글자 -> SNBT 문자열
def texts(s):      # 아이템 인자의 글자 컴포넌트 (26.3 = SNBT 객체, 1.21.1 = JSON 문자열)
    for key in ('custom_name=', 'item_name=', '"minecraft:custom_name":', '"minecraft:item_name":'):
        k = 0
        while True:
            k = s.find(key, k)
            if k < 0: break
            v = k+len(key)
            if v < len(s) and s[v] == '{': e = span(s, v); s = s[:v]+sq(s[v:e])+s[e:]
            k = v
    for key in ('lore=', '"minecraft:lore":'):
        k = 0
        while True:
            k = s.find(key, k)
            if k < 0: break
            v = k+len(key)
            if v < len(s) and s[v] == '[':
                e = span(s, v); body = s[v+1:e-1]; items = []; j = 0
                while j < len(body):
                    if body[j] == '{': f = span(body, j); items.append(sq(body[j:f])); j = f
                    else: j += 1
                s = s[:v]+'['+','.join(items)+']'+s[e:]
            k = v
    return s
def equippable(s):      # equippable -> 카메라 덮개만 남김 (nu_blocks:overlay)
    for key, rep in (('equippable=', 'nu_blocks:overlay='), ('"minecraft:equippable":', '"nu_blocks:overlay":')):
        k = 0
        while True:
            k = s.find(key, k)
            if k < 0: break
            v = k+len(key)
            if s.startswith('"!', k-1) or s[v] != '{': k = v; continue
            e = span(s, v); m = re.search(r'camera_overlay:"([^"]+)"', s[v:e])
            if m: s = s[:k]+rep+'"'+m.group(1)+'"'+s[e:]
            else:
                a, b = k, e
                if s[a-1] == ',': a -= 1
                elif b < len(s) and s[b] == ',': b += 1
                s = s[:a]+s[b:]
            k += 1
    return s.replace('"!minecraft:equippable"', '"!nu_blocks:overlay"')
RX = [(re.compile(r'(?<![\w:"])item_model='), 'nu_blocks:model='), (re.compile(r'"minecraft:item_model"'), '"nu_blocks:model"'),
      (re.compile(r'(?<![\w:"])custom_model_data='), 'nu_blocks:cmd='), (re.compile(r'"minecraft:custom_model_data"'), '"nu_blocks:cmd"'),
      (re.compile(r'enchantments=\{("minecraft:vanishing_curse":1)\}'), r'enchantments={levels:{\1},show_in_tooltip:false}'),
      (re.compile(r'unbreakable=\{\}'), 'unbreakable={show_in_tooltip:false}'),
      (re.compile(r',?tooltip_display=\{hidden_components:\[[^\]]*\]\}'), ''),
      (re.compile(r'(particle minecraft:flash)\{[^}]*\}'), r'\1'),
      (re.compile(r'(attribute \S+ )minecraft:([a-z_]+)'), lambda m: m.group(1)+attr(m.group(2))),
      (re.compile(r'(\{id:")minecraft:([a-z_]+)(",base:)'), lambda m: m.group(1)+attr(m.group(2))+m.group(3)),      # 엔티티 attributes 목록
      (re.compile(r'\bequipment\.(offhand|head|chest|legs|feet|mainhand)\b'), lambda m: SLOT[m.group(1)])]
RX += [(re.compile(r'(item modify (?:entity|block) \S+(?: \S+ \S+)? \S+ )\{("?)type\2:"'), r'\1{\2function\2:"'),      # 바로 쓴 아이템 수정자·조건: 26.3 은 type, 1.21.1 은 function / condition
       (re.compile(r'((?:if|unless) predicate )\{("?)type\2:"'), r'\1{\2condition\2:"'),
       (re.compile(r'"minecraft:iron_chain"|minecraft:iron_chain\b'), lambda m: m.group(0).replace('iron_chain', 'chain'))]      # 1.21.9 에 바뀐 이름
def macro(s):      # 1.21.1 은 $( ) 없는 $ 줄을 오류로 본다
    return '\n'.join(l.replace('$', '', 1) if l.lstrip().startswith('$') and '$(' not in l else l for l in s.split('\n'))
def func(s):
    if 'equippable' in s: s = equippable(s)
    if 'custom_name' in s or 'item_name' in s or 'lore' in s: s = texts(s)
    for r, t in RX: s = r.sub(t, s)
    return macro(s) if '$' in s else s      # 바꾼 뒤에 (flash 색을 빼면 $( ) 가 없어지는 줄이 있다)

# ---------- 조건 (플레이어 입력 -> nu_blocks:input) ----------
def pred(d):
    if d.get('type') == 'minecraft:entity_properties':
        inp = d.get('predicate', {}).get('minecraft:type_specific/player', {}).get('input')
        if inp is not None: return {'condition': 'nu_blocks:input', **inp}
    raise ValueError('모르는 조건 '+json.dumps(d)[:200])

# ---------- 우주 차원 ----------
def hexc(x, dflt=0):
    if isinstance(x, str): return int(x.lstrip('#')[-6:], 16)
    return dflt if x is None else x
def dim_type(d):
    a = d.get('attributes', {})
    return {'ultrawarm': False, 'natural': False, 'piglin_safe': False, 'respawn_anchor_works': False, 'bed_works': False, 'has_raids': False, 'has_skylight': d.get('has_skylight', True), 'has_ceiling': d.get('has_ceiling', False),
            'coordinate_scale': d.get('coordinate_scale', 1.0), 'ambient_light': d.get('ambient_light', 0.0), 'fixed_time': 18000, 'logical_height': d['logical_height'], 'effects': 'minecraft:overworld',
            'infiniburn': d['infiniburn'], 'min_y': d['min_y'], 'height': d['height'], 'monster_spawn_light_level': d.get('monster_spawn_light_level', 0), 'monster_spawn_block_light_limit': d.get('monster_spawn_block_light_limit', 0)}
def biome(d):
    a = d.get('attributes', {}); e = d.get('effects', {}); sky = hexc(a.get('minecraft:visual/sky_color'), 0); fog = hexc(a.get('minecraft:visual/fog_color'), 0)
    wc = hexc(e.get('water_color'), 0x3f76e4)
    return {'has_precipitation': d.get('has_precipitation', False), 'temperature': d.get('temperature', 0.5), 'downfall': d.get('downfall', 0.0),
            'effects': {'sky_color': sky, 'fog_color': fog, 'water_color': wc, 'water_fog_color': hexc(e.get('water_fog_color'), 0x050533)}, 'spawners': {}, 'spawn_costs': {}, 'carvers': {}, 'features': []}
BIN = {'add', 'mul', 'max', 'min'}
def df(x):      # 26.3 밀도 함수 (left/right/input, sub, sqrt, cache, gradient) -> 1.21.1 (argument1/argument2/argument, 모드의 nu_blocks:gradient·sqrt)
    if isinstance(x, list): return [df(v) for v in x]
    if not isinstance(x, dict) or 'type' not in x: return x
    t = x['type'].split(':')[-1]
    if t in BIN: return {'type': 'minecraft:'+t, 'argument1': df(x['left']), 'argument2': df(x['right'])}
    if t == 'sub': return {'type': 'minecraft:add', 'argument1': df(x['left']), 'argument2': {'type': 'minecraft:mul', 'argument1': -1.0, 'argument2': df(x['right'])}}
    if t in ('square', 'abs', 'cube', 'half_negative', 'quarter_negative', 'squeeze'): return {'type': 'minecraft:'+t, 'argument': df(x['input'])}
    if t == 'sqrt': return {'type': 'nu_blocks:sqrt', 'argument': df(x['input'])}
    if t == 'cache': return {'type': 'minecraft:cache_once', 'argument': df(x['input'])}
    if t == 'interpolated': return {'type': 'minecraft:interpolated', 'argument': df(x['input'])}
    if t == 'gradient': return {**x, 'type': 'nu_blocks:gradient'}
    if t in ('clamp', 'range_choice', 'noise'): return {k: df(v) for k, v in x.items()}
    raise ValueError('모르는 밀도 함수 '+t)
def noise(d):      # 26.3 소음 {base_octave, base_amplitude, octave_count} -> 1.21.1 {firstOctave, amplitudes} (26.3 은 소음 계산이 달라 모양이 비슷할 뿐 같지는 않다)
    if 'firstOctave' in d: return d
    return {'firstOctave': d['base_octave'], 'amplitudes': [1.0]*d.get('octave_count', 1)}
ROUTER = ['barrier', 'fluid_level_floodedness', 'fluid_level_spread', 'lava', 'temperature', 'vegetation', 'continents', 'erosion', 'depth', 'ridges', 'initial_density_without_jaggedness', 'final_density', 'vein_toggle', 'vein_ridged', 'vein_gap']
def noise_settings(d, rules):
    r = d['noise_router']; nr = {k: df(r.get(k, 0.0)) for k in ROUTER}
    nr['initial_density_without_jaggedness'] = df(r.get('initial_density_without_jaggedness', r.get('final_density', 0.0)))
    mr = d.get('material_rule', d.get('surface_rule')); sr = rules[mr] if isinstance(mr, str) else mr
    n = d['noise']
    return {'sea_level': d.get('sea_level', -64), 'disable_mob_generation': d.get('disable_mob_generation', True), 'aquifers_enabled': d.get('aquifers_enabled', False), 'ore_veins_enabled': d.get('ore_veins_enabled', False),
            'legacy_random_source': d.get('legacy_random_source', False), 'default_block': {'Name': d['default_block']} if isinstance(d['default_block'], str) else d['default_block'],
            'default_fluid': {'Name': d['default_fluid']} if isinstance(d['default_fluid'], str) else d['default_fluid'],
            'noise': {'min_y': n['min_y'], 'height': n['height'], 'size_horizontal': n.get('size_horizontal', 1), 'size_vertical': n.get('size_vertical', 2)},
            'noise_router': nr, 'spawn_target': d.get('spawn_target', []), 'surface_rule': sr}
def blockstates(x):      # 26.3 표면 규칙의 블록 "minecraft:x" -> {"Name": ...}
    if isinstance(x, dict):
        if x.get('type') == 'minecraft:block' and isinstance(x.get('result_state'), str): x = {**x, 'result_state': {'Name': x['result_state']}}
        if x.get('type') == 'minecraft:biome' and isinstance(x.get('biome_is'), str): x = {**x, 'biome_is': [x['biome_is']]}
        return {k: blockstates(v) for k, v in x.items()}
    if isinstance(x, list): return [blockstates(v) for v in x]
    return x

# ---------- 데이터 ----------
D = os.path.join(DP, 'data'); rules = {}
for p in glob.glob(f'{D}/*/worldgen/material_rule/*.json'):
    ns = p.replace('\\', '/').split('/data/')[1].split('/')[0]; rules[f'{ns}:{os.path.basename(p)[:-5]}'] = blockstates(J(p))
for r, _, fs in os.walk(D):
    for f in fs:
        p = os.path.join(r, f); rel = os.path.relpath(p, DP).replace('\\', '/'); parts = rel.split('/')
        kind = parts[2] if len(parts) > 2 else ''
        if f.endswith('.mcfunction'): W(rel, func(open(p, encoding='utf-8').read())); N['func'] += 1
        elif kind == 'predicate': W(rel, pred(J(p))); N['pred'] += 1
        elif f.endswith('.nbt'):
            t = nbt.load(p); t['DataVersion'] = (3, 3955)      # 1.21.1
            for b in t['palette'][1][1]:
                if 'id' in b: b['Name'] = b.pop('id')
                if 'properties' in b: b['Properties'] = b.pop('properties')
            out = os.path.join(OUT, rel); os.makedirs(os.path.dirname(out), exist_ok=True); nbt.save(out, t); N['struct'] += 1
        elif kind in ('recipe', 'advancement'): N['skip'] += 1      # 모드 없는 판용 키트 (fabric:load_conditions). 모드판 키트 제작법은 create_addon.py 가
        elif kind == 'dimension_type': W(rel, dim_type(J(p))); N['json'] += 1
        elif rel.endswith('worldgen/material_rule/' + f): N['skip'] += 1
        elif '/worldgen/biome/' in rel: W(rel, biome(J(p))); N['json'] += 1
        elif '/worldgen/density_function/' in rel: W(rel, df(J(p))); N['json'] += 1
        elif '/worldgen/noise/' in rel: W(rel, noise(J(p))); N['json'] += 1
        elif '/worldgen/noise_settings/' in rel: W(rel, noise_settings(J(p), rules)); N['json'] += 1
        elif f.endswith('.json'): W(rel, open(p, 'rb').read()); N['json'] += 1
        else: raise ValueError('모르는 파일 '+rel)

# ---------- 자원 ----------
A = os.path.join(RP, 'assets'); M = dict(items=0, models=0, textures=0, other=0)
for ns in os.listdir(A):
    for r, _, fs in os.walk(os.path.join(A, ns)):
        for f in fs:
            p = os.path.join(r, f); rel = os.path.relpath(p, os.path.join(A, ns)).replace('\\', '/'); top = rel.split('/')[0]
            if top in ('items', 'models'): W(f'assets/{ns}/nu26/{rel}', open(p, 'rb').read()); M[top] += 1
            elif top == 'textures': W(f'assets/{ns}/textures/nu26/{rel[9:]}', open(p, 'rb').read()); M['textures'] += 1      # 아틀라스에 넣지 않는 자리 (모드가 장마다 따로 그린다)
            else: W(f'assets/{ns}/{rel}', open(p, 'rb').read()); M['other'] += 1
vsh = open(os.path.join(RP, 'firstperson/assets/minecraft/shaders/core/item.vsh'), encoding='utf-8').read()
box = [[float(x) for x in v] for v in re.findall(r'vec3\(([-\d.]+), ([-\d.]+), ([-\d.]+)\)', vsh[vsh.index('MS_BOX'):vsh.index(');', vsh.index('MS_BOX'))])]
W('assets/nu_blocks/nu26/hide.json', {'ms_box': box})      # 1인칭 숨김 표: 부위 번호 -> (가로 반지름, 아래, 위) 또는 (-반지름, 0, 0) 무기
print('NEO', N, M, '숨김', len(box))
