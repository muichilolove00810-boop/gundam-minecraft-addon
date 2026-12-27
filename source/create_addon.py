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
print('CREATE_ADDON', cnt, 'blocks', len(blocks), 'materials', len(mats), 'units', len(units), 'tabs', len(tabs), 'reactors', len(reactors))
# ---------- 기체 데이터팩·리소스팩 (26.3 -> 1.21.1) ----------
if dp: subprocess.run([sys.executable, os.path.join(HERE, 'neo_port.py'), dp, rp, O], check=True)
