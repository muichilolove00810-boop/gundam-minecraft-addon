# 건담 통합 모드 (NeoForge 1.21.1) 자원 만들기: python create_addon.py <26.3 블록 모드 jar> <create_addon 폴더> [<데이터팩> <리소스팩>]
# 26.3 판 블록 모드의 블록·광물·재료·기체 생성알 자원을 1.21.1 형식으로 바꾸고, Create 기계 제작법을 더한다 (Create 가 있을 때만 켜짐)
# 기체 데이터팩·리소스팩은 neo_port.py 가 1.21.1 용으로 바꿔 같은 곳에 넣는다 (모델은 모드가 그린다: nu.create.client.Nu26)
# 생성알 탭은 세기마다 하나, 탭 안은 진영별 (factions.py)
import sys, os, json, zipfile, shutil, struct, zlib, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import factions as F
src, root = sys.argv[1:3]; dp, rp = (sys.argv[3:5] + [None, None])[:2]
O = os.path.join(root, 'src', 'generated', 'resources'); shutil.rmtree(O, ignore_errors=True)
z = zipfile.ZipFile(src); N = [n for n in z.namelist() if not n.endswith('/')]; R = lambda n: json.loads(z.read(n))
unit_list = R('nu_blocks.units.json')['units']; units = {u['id'] for u in unit_list}
blocks = R('nu_blocks.blocks.json')['blocks']; mats = R('nu_blocks.materials.json')['materials']; ores = R('nu_blocks.ores.json')
GEAR = {n.rsplit('/', 1)[1][:-5] for n in N if n.startswith('assets/nu_blocks/items/gear_')}      # 소형 무장: 26.3 모델 그대로 (모드의 Nu26 가 그린다)
STICK = 'cockpit_stick'      # 조종석 조종간: 아이템은 없고 모델만 (모드가 1인칭에 그린다)
SKIP = set()
keep = {b['id'] for b in blocks} | {m['id'] for m in mats} | {b['id'] for b in ores['blocks']} | {i['id'] for i in ores['items']} | {'unit_'+u for u in units} | GEAR
def w(p, d):
    p = os.path.join(O, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(d if isinstance(d, bytes) else json.dumps(d, ensure_ascii=False, indent=1).encode())
for n in ('nu_blocks.blocks.json', 'nu_blocks.materials.json', 'nu_blocks.ores.json', 'nu_blocks.units.json'): w(n, z.read(n))
ING = lambda s: {'tag': s[1:]} if s.startswith('#') else {'item': {'minecraft:iron_chain': 'minecraft:chain'}.get(s, s)}      # 1.21.9 에 바뀐 이름      # 26.3 "minecraft:x" / "#tag" -> 1.21.1 {"item"} / {"tag"}
def recipe(d):
    if 'key' in d: d['key'] = {k: ING(v) if isinstance(v, str) else v for k, v in d['key'].items()}
    if isinstance(d.get('ingredient'), str): d['ingredient'] = ING(d['ingredient'])
    if 'ingredients' in d: d['ingredients'] = [ING(v) if isinstance(v, str) else v for v in d['ingredients']]
    d.pop('fabric:load_conditions', None); return d
cnt = dict(models=0, textures=0, recipes=0, kits=0, create=0)
for n in N:
    if n.startswith('assets/nu_blocks/blockstates/') or n.startswith('assets/nu_blocks/models/block/'): w(n, z.read(n)); cnt['models'] += 1
    elif n == 'assets/nu_blocks/textures/entity/equipment/humanoid/jetpack.png': w('assets/nu_blocks/textures/models/armor/jetpack_layer_1.png', z.read(n))      # 1.21.1 갑옷 그림 자리
    elif n.startswith('assets/nu_blocks/textures/'):
        w(n, z.read(n)); cnt['textures'] += 1
        w('assets/nu_blocks/textures/nu26/'+n[len('assets/nu_blocks/textures/'):], z.read(n))      # 소형 무장 모델이 쓰는 그림 (Nu26 는 textures/nu26/ 에서 읽는다)
    elif n.startswith('assets/nu_blocks/models/item/gear/'):
        if n.rsplit('/', 1)[1][:-5] not in SKIP: w('assets/nu_blocks/nu26/models/item/gear/'+n.rsplit('/', 1)[1], z.read(n))
    elif n.startswith('assets/nu_blocks/models/item/'): w(n, z.read(n))
    elif n.startswith('assets/nu_blocks/items/'):      # 1.21.4+ 아이템 모델 정의 -> 1.21.1 models/item
        i = n.rsplit('/', 1)[1][:-5]
        if i == STICK: w(f'assets/nu_blocks/nu26/items/{i}.json', z.read(n))
        elif i in GEAR:      # 26.3 정의는 Nu26 가 읽고, 바닐라에는 자리만 (그려지지 않는다)
            w(f'assets/nu_blocks/nu26/items/{i}.json', z.read(n)); w(f'assets/nu_blocks/models/item/{i}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'nu_blocks:item/faction_cloth'}})
        elif i in keep:
            m = R(n)['model']['model']; own = f'assets/nu_blocks/models/item/{i}.json'
            if m != f'nu_blocks:item/{i}': w(own, {'parent': m})      # 재료처럼 같은 이름의 모델이면 위에서 그대로 옮겼다 (부모로 쓰면 자기 자신을 가리켜 그림이 빠진다)
    elif n.startswith('assets/nu_blocks/lang/'):
        ko = n.endswith('ko_kr.json')
        d = {k: v for k, v in R(n).items() if not k.endswith('.'+STICK)}
        d.update({f'itemGroup.nu_blocks.era_{k.rstrip("_")}': ('건담 ' if ko else 'Gundam: ')+(F.ERA_KO if ko else F.ERA_EN)[k] for k in F.ORDER})
        d['item.nu_blocks.faction_flag'] = '진영' if ko else 'Faction'
        d['key.categories.nu_blocks'] = d.pop('key.category.nu_blocks.units', '건담 분리 유닛')
        d['attribute.name.nu_blocks.camera_distance'] = '카메라 거리' if ko else 'Camera Distance'
        d['message.nu_blocks.no_datapack'] = '기체 데이터를 찾지 못했습니다 (모드 파일이 손상됨)' if ko else 'Unit data is missing (the mod file is damaged)'
        w(n, d)
    elif n.startswith('data/nu_blocks/loot_table/') or n.startswith('data/nu_blocks/tags/') or n.startswith('data/minecraft/tags/') or n.startswith('data/c/tags/'): w(n, z.read(n))
    elif n.startswith('data/nu_blocks/recipe/'):
        d = R(n)
        if d['result']['id'].split(':')[1] not in keep: continue
        w(n, recipe(d)); cnt['kits' if '/kit/' in n else 'recipes'] += 1
missing = keep-{n.rsplit('/', 1)[1][:-5] for n in N if n.startswith('assets/nu_blocks/items/')}; assert not missing, missing
NB = lambda i: 'nu_blocks:'+i
# ---------- 광맥 (1.21.1: configured_feature + placed_feature + NeoForge 생물 군계 수정) ----------
feat = R('data/nu_blocks/worldgen/feature/gundarium_ore.json'); cfg = {k: v for k, v in feat.items() if k != 'type'}
cfg['targets'] = [{'target': {'predicate_type': 'minecraft:tag_match', 'tag': 'minecraft:'+base+'_ore_replaceables'}, 'state': {'Name': NB(ore)}}      # 1.21.1 에는 any_of 규칙이 없다
                  for base, ore in (('stone', 'gundarium_ore'), ('deepslate', 'deepslate_gundarium_ore'))]
w('data/nu_blocks/worldgen/configured_feature/gundarium_ore.json', {'type': feat['type'], 'config': cfg})
w('data/nu_blocks/worldgen/placed_feature/gundarium_ore.json', R('data/nu_blocks/worldgen/placed_feature/gundarium_ore.json'))
w('data/nu_blocks/neoforge/biome_modifier/gundarium_ore.json', {'type': 'neoforge:add_features', 'biomes': '#minecraft:is_overworld', 'features': 'nu_blocks:gundarium_ore', 'step': 'underground_ores'})
# ---------- 생성알 탭: 세기 -> 진영 ----------
got = [i for k in F.ORDER for _, l in F.FACTIONS[k] for i in l]
assert sorted(got) == sorted(units), ('진영 표와 기체 목록이 다름', set(got) ^ units)
tabs = [{'key': k.rstrip('_'), 'icon': F.FACTIONS[k][0][1][0], 'factions': [{'name': n, 'color': F.color(k, j), 'units': l} for j, (n, l) in enumerate(F.FACTIONS[k])]} for k in F.ORDER]
w('nu_blocks.tabs.json', {'eras': tabs})
# 진영 이름표 그림: 깃대(칠하지 않음) + 깃발(진영 색으로 칠함)
def png(wd, ht, px):
    raw = b''.join(b'\0' + bytes(c for p in px[y*wd:(y+1)*wd] for c in p) for y in range(ht))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', wd, ht, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b'')
pole = [(0, 0, 0, 0)]*256; cloth = [(0, 0, 0, 0)]*256
for y in range(1, 16):
    for x in (2, 3): pole[y*16+x] = (120, 120, 128, 255) if x == 2 else (80, 80, 88, 255)
pole[2] = pole[3] = (230, 200, 90, 255)
for y in range(2, 12):
    for x in range(4, 15):
        wave = 1 if (x // 3) % 2 else 0
        if 2 + wave <= y <= 9 + wave: cloth[y*16+x] = (255, 255, 255, 255) if (x + y) % 7 else (225, 225, 225, 255)
w('assets/nu_blocks/textures/item/faction_pole.png', png(16, 16, pole)); w('assets/nu_blocks/textures/item/faction_cloth.png', png(16, 16, cloth))
w('assets/nu_blocks/models/item/faction_flag.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'nu_blocks:item/faction_pole', 'layer1': 'nu_blocks:item/faction_cloth'}})
# ---------- Create 기계 제작법 ----------
C = [{'type': 'neoforge:mod_loaded', 'modid': 'create'}]
def cr(name, d): w(f'data/nu_blocks/recipe/create/{name}.json', {'neoforge:conditions': C, **d}); cnt['create'] += 1
NB = lambda i: 'nu_blocks:'+i
cr('mixing/gundarium_alloy', {'type': 'create:mixing', 'heat_requirement': 'heated', 'ingredients': [{'tag': 'c:ingots/iron'}, {'tag': 'c:ingots/iron'}, {'item': NB('gundarium_ingot')}, {'item': NB('gundarium_ingot')}, {'tag': 'c:dusts/redstone'}],
    'results': [{'id': NB('gundarium_alloy'), 'count': 3}]})      # 손 제작 (철4 건다리움4 레드스톤1 -> 4) 보다 재료가 덜 든다, 대신 블레이즈 버너 가열
cr('crushing/gundarium_ore', {'type': 'create:crushing', 'processing_time': 250, 'ingredients': [{'tag': 'c:ores/gundarium'}],
    'results': [{'id': NB('raw_gundarium')}, {'id': NB('raw_gundarium'), 'chance': 0.75}, {'id': 'create:experience_nugget', 'chance': 0.75}]})
cr('pressing/armor_plate', {'type': 'create:pressing', 'ingredients': [{'item': NB('gundarium_alloy')}], 'results': [{'id': NB('armor_plate')}]})      # 손 제작은 합금 4 -> 판 3
cr('mechanical_crafting/movable_frame', {'type': 'create:mechanical_crafting', 'accept_mirrored': False, 'category': 'misc', 'show_notification': False,
    'pattern': ['SPS', 'PMP', 'SPS'], 'key': {'S': {'item': 'create:shaft'}, 'P': {'item': NB('armor_plate')}, 'M': {'item': 'create:precision_mechanism'}}, 'result': {'id': NB('movable_frame'), 'count': 2}})
reactors = [m for m in mats if m['id'].startswith('reactor_')]
for m in reactors:
    x = m['key']['X']
    cr(f'mechanical_crafting/{m["id"]}', {'type': 'create:mechanical_crafting', 'accept_mirrored': False, 'category': 'misc', 'show_notification': False,
        'pattern': [' PPP ', 'PEXEP', 'PXRXP', 'PEXEP', ' PPP '], 'key': {'P': {'item': NB('armor_plate')}, 'E': {'item': 'create:electron_tube'}, 'X': ING(x), 'R': {'item': 'minecraft:redstone_block'}},
        'result': {'id': NB(m['id']), 'count': 2}})
cr('crushing/gundarium_blocks', {'type': 'create:crushing', 'processing_time': 250, 'ingredients': [{'tag': 'nu_blocks:gundarium'}],
    'results': [{'id': NB('gundarium_alloy'), 'count': 2}, {'id': NB('gundarium_alloy'), 'chance': 0.5}]})      # 장갑 블록을 부수면 합금이 돌아온다
w('data/c/tags/item/ores/gundarium.json', {'replace': False, 'values': [NB('gundarium_ore'), NB('deepslate_gundarium_ore')]})
# ---------- 자동 공정 기계 (nu.create.NuMachines): 정련기 / 재료 가공기 / MS 조립 공장 ----------
MACH = [('gundarium_refinery', '건다리움 정련기', 'Gundarium Refinery', (232, 116, 59), ['AAA', 'ABA', 'ARA'], {'A': NB('gundarium_alloy'), 'B': 'minecraft:blast_furnace', 'R': NB('reactor_1')},
         ['구울 수 있는 재료(건다리움 광석·원석 등)를 넣으면 자동으로 구워요', '위·옆에서 넣고 아래로 빼기 (호퍼·Create 벨트)']),
        ('material_fabricator', '재료 가공기', 'Material Fabricator', (59, 140, 232), ['APA', 'CMC', 'APA'], {'A': NB('gundarium_alloy'), 'P': NB('armor_plate'), 'C': 'minecraft:crafter', 'M': NB('movable_frame')},
         ['견본 칸에 만들 재료를 하나 두면, 들어온 재료로 그것을 계속 만들어요', '합금·장갑판·프레임·핵융합로·소형 무장 등']),
        ('ms_assembly_factory', 'MS 조립 공장', 'MS Assembly Factory', (232, 196, 59), ['PFP', 'FRF', 'PCP'], {'P': NB('armor_plate'), 'F': NB('movable_frame'), 'R': NB('reactor_2'), 'C': 'minecraft:crafter'},
         ['견본 칸에 기체 생성알을 하나 두면, 들어온 부품으로 그 기체를 계속 조립해요', '한 대에 10초'])]
def mtex(col, part, lit=False):
    S = 32; px = []
    for y in range(S):
        for x in range(S):
            edge = x in (0, S-1) or y in (0, S-1); bolt = (x in (2, S-3)) and (y in (2, S-3))
            base = (58, 64, 72) if edge else (150, 158, 168) if bolt else (96, 104, 114) if (x//8 + y//8) % 2 else (90, 98, 108)
            if part == 'top' and 6 <= x < 26 and 6 <= y < 26: base = (40, 44, 50) if (y % 4 < 2) else (70, 76, 84)      # 환기구
            if part == 'side' and y in (13, 14, 17, 18) and 3 < x < S-4: base = col      # 색 띠
            if part == 'front':
                if 5 <= x < 27 and 5 <= y < 21: base = (30, 34, 40) if not lit else tuple(min(255, int(c*0.55 + 120)) for c in col)      # 창
                if 5 <= x < 27 and 5 <= y < 21 and lit and (x + y) % 6 == 0: base = (255, 250, 230)
                if 8 <= x < 24 and 24 <= y < 28: base = col if lit else tuple(c // 2 for c in col)      # 표시등 띠
            px.append((*base, 255))
    return png(S, S, px)
for mid, ko, en, col, pat, key, lore in MACH:
    for part in ('front', 'side', 'top'): w(f'assets/nu_blocks/textures/block/{mid}_{part}.png', mtex(col, part))
    w(f'assets/nu_blocks/textures/block/{mid}_front_on.png', mtex(col, 'front', True))
    for on in ('', '_on'):
        w(f'assets/nu_blocks/models/block/{mid}{on}.json', {'parent': 'minecraft:block/orientable', 'textures': {'top': f'nu_blocks:block/{mid}_top', 'front': f'nu_blocks:block/{mid}_front{on}', 'side': f'nu_blocks:block/{mid}_side'}})
    w(f'assets/nu_blocks/blockstates/{mid}.json', {'variants': {f'facing={f},lit={str(l).lower()}': {'model': f'nu_blocks:block/{mid}{"_on" if l else ""}', **({'y': r} if r else {})}
        for f, r in (('north', 0), ('east', 90), ('south', 180), ('west', 270)) for l in (False, True)}})
    w(f'assets/nu_blocks/models/item/{mid}.json', {'parent': f'nu_blocks:block/{mid}'})
    w(f'data/nu_blocks/loot_table/blocks/{mid}.json', {'type': 'minecraft:block', 'pools': [{'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': NB(mid)}], 'conditions': [{'condition': 'minecraft:survives_explosion'}]}]})
    w(f'data/nu_blocks/recipe/{mid}.json', recipe({'type': 'minecraft:crafting_shaped', 'category': 'misc', 'pattern': pat, 'key': dict(key), 'result': {'id': NB(mid), 'count': 1}}))
pk = os.path.join(O, 'data/minecraft/tags/block/mineable/pickaxe.json'); t = json.load(open(pk, encoding='utf8')) if os.path.exists(pk) else {'replace': False, 'values': []}
t['values'] += [NB(m[0]) for m in MACH]; w('data/minecraft/tags/block/mineable/pickaxe.json', t)
GUI = {'template': ('견본', 'Sample'), 'idle': ('대기', 'Idle'), 'working': ('작동 중', 'Working'), 'need': ('재료 부족', 'Need items'), 'full': ('결과 칸 가득', 'Output full'),
       'paused': ('레드스톤 정지', 'Paused'), 'no_template': ('견본 없음', 'No sample')}
for lg, ko in (('ko_kr', True), ('en_us', False)):
    lp = os.path.join(O, f'assets/nu_blocks/lang/{lg}.json'); d = json.load(open(lp, encoding='utf8'))
    for mid, k, e, *_ in MACH: d[f'block.nu_blocks.{mid}'] = k if ko else e
    for k, (a, b) in GUI.items(): d[f'gui.nu_blocks.machine.{k}'] = a if ko else b
    w(f'assets/nu_blocks/lang/{lg}.json', d)
w('nu_blocks.machines.json', {'machines': [{'id': m[0], 'lore': m[6]} for m in MACH]})
cnt['machines'] = len(MACH)
# ---------- 재료 그림 다시 그리기: 주괴·합금 = 주괴 모양, 원석 = 덩어리 (item_art.py) ----------
import item_art
for k, v in item_art.all().items(): w(k, item_art.png_bytes(v))
cnt['item_art'] = len(item_art.all())
print('CREATE_ADDON', cnt, 'blocks', len(blocks), 'materials', len(mats), 'units', len(units), 'tabs', len(tabs), 'reactors', len(reactors))
# ---------- 기체 데이터팩·리소스팩 (26.3 -> 1.21.1) ----------
if dp: subprocess.run([sys.executable, os.path.join(HERE, 'neo_port.py'), dp, rp, O], check=True)
# ---------- 야생 무인 MS (nu.create.WildMs): 기체 소환 함수에서 부품 모델과 서 있는 자세를 뽑아 둔다 ----------
import re, glob
WILD = [('zaku2', 30), ('gouf', 18), ('zaku_warrior', 18), ('leo', 22), ('char_zaku', 6),      # (기체, 나오는 비율) 양산기는 자주, 건담은 드물게
        ('gundam_mk2', 4), ('wing_gundam', 3), ('gundam_x', 3), ('oo_gundam', 3), ('freedom', 3)]
PART = re.compile(r'"nu_blocks:model":"([^"]+)"\}\},(?:(?!nu_blocks:model).)*?transformation:\{translation:\[([^\]]+)\],left_rotation:\[([^\]]+)\],scale:\[([^\]]+)\]')
wl = []
for uid, weight in WILD:
    f = glob.glob(os.path.join(O, 'data', '*', 'function', 'm', uid, 'spawn.mcfunction'))
    if not f: continue
    t = open(f[0], encoding='utf8').read().split('\n')[0]; seat = float(re.match(r'summon item_display ~ ~([\d.]+) ~', t)[1])
    hp = int(re.search(r'hp:(\d+)', t)[1]); fl = lambda s: [float(x.rstrip('f')) for x in s.split(',')]
    parts = [[m]+fl(tr)+fl(q)+[fl(s)[0]] for m, tr, q, s in PART.findall(t) if m != 'ms:void']
    wl.append({'id': uid, 'w': weight, 'seat': seat, 'hp': hp, 'parts': parts})
w('nu_blocks.wildms.json', {'units': wl})
hostile = glob.glob(os.path.join(O, 'data', '*', 'tags', 'entity_type', 'hostile.json'))
for h in hostile:      # 탄 기체의 자동 조준이 무인 MS 도 노린다
    d = json.load(open(h, encoding='utf8')); d['values'].append({'id': 'nu_blocks:wild_ms', 'required': False}); json.dump(d, open(h, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
w('data/nu_blocks/loot_table/entities/wild_ms.json', {'type': 'minecraft:entity', 'pools': [      # 쓰러뜨리면: 건다리움 재료 (약탈 마법으로 더)
    {'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': 'nu_blocks:gundarium_ingot', 'functions': [{'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': 3, 'max': 8}}, {'function': 'minecraft:enchanted_count_increase', 'enchantment': 'minecraft:looting', 'count': {'min': 0, 'max': 2}}]}]},
    {'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': 'nu_blocks:gundarium_alloy', 'functions': [{'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': 1, 'max': 3}}]}]},
    {'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': 'nu_blocks:armor_plate', 'functions': [{'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': 0, 'max': 2}}]}]},
    {'rolls': 1, 'conditions': [{'condition': 'minecraft:random_chance', 'chance': 0.35}], 'entries': [{'type': 'minecraft:item', 'name': 'nu_blocks:movable_frame'}]},
    {'rolls': 1, 'conditions': [{'condition': 'minecraft:random_chance', 'chance': 0.12}], 'entries': [{'type': 'minecraft:item', 'name': 'nu_blocks:reactor_1'}]}]})
w('assets/nu_blocks/models/item/wild_ms_spawn_egg.json', {'parent': 'minecraft:item/template_spawn_egg'})
for lg, ko in (('ko_kr', True), ('en_us', False)):
    lp = os.path.join(O, f'assets/nu_blocks/lang/{lg}.json'); d = json.load(open(lp, encoding='utf8'))
    d.update({'entity.nu_blocks.wild_ms': '무인 MS' if ko else 'Unmanned MS', 'item.nu_blocks.wild_ms_spawn_egg': '무인 MS 생성알' if ko else 'Unmanned MS Spawn Egg',
              'message.nu_blocks.wild_ms': ('⚠ 무인 MS 접근: %s' if ko else '⚠ Unmanned MS approaching: %s'), 'gamerule.nuWildMs': '야생 무인 MS 출현' if ko else 'Wild unmanned MS spawn'})
    w(f'assets/nu_blocks/lang/{lg}.json', d)
print('WILD_MS', len(wl), [u['id'] for u in wl], 'parts', sum(len(u['parts']) for u in wl), 'hostile tags', len(hostile))
