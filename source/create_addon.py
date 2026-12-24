# Create 애드온 (NeoForge 1.21.1) 자원 만들기: python create_addon.py <26.3 블록 모드 jar> <create_addon 폴더>
# 26.3 판 블록 모드의 블록·재료 자원을 1.21.1 형식으로 바꾸고, Create 기계 제작법을 더한다 (Create 가 있을 때만 켜짐)
# 기체(유닛)는 넣지 않는다: 기체 모델은 1.21.4 이후의 아이템 모델 정의(tints)·item_display 칠을 쓰므로 1.21.1 에서는 표현할 수 없다
import sys, os, json, zipfile, shutil
src, root = sys.argv[1:]; O = os.path.join(root, 'src', 'generated', 'resources'); shutil.rmtree(O, ignore_errors=True)
z = zipfile.ZipFile(src); N = [n for n in z.namelist() if not n.endswith('/')]; R = lambda n: json.loads(z.read(n))
units = {u['id'] for u in R('nu_blocks.units.json')['units']}
blocks = R('nu_blocks.blocks.json')['blocks']; mats = R('nu_blocks.materials.json')['materials']; keep = {b['id'] for b in blocks} | {m['id'] for m in mats}
def w(p, d):
    p = os.path.join(O, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(d if isinstance(d, bytes) else json.dumps(d, ensure_ascii=False, indent=1).encode())
w('nu_blocks.blocks.json', z.read('nu_blocks.blocks.json')); w('nu_blocks.materials.json', z.read('nu_blocks.materials.json'))
ING = lambda s: {'tag': s[1:]} if s.startswith('#') else {'item': s}      # 26.3 "minecraft:x" / "#tag" -> 1.21.1 {"item"} / {"tag"}
cnt = dict(models=0, textures=0, recipes=0, create=0)
for n in N:
    if n.startswith('assets/nu_blocks/blockstates/') or n.startswith('assets/nu_blocks/models/block/'): w(n, z.read(n)); cnt['models'] += 1
    elif n.startswith('assets/nu_blocks/textures/'):
        if n.startswith('assets/nu_blocks/textures/block/') or n.startswith('assets/nu_blocks/textures/item/material/'): w(n, z.read(n)); cnt['textures'] += 1
    elif n.startswith('assets/nu_blocks/models/item/material/'): w(n, z.read(n))
    elif n.startswith('assets/nu_blocks/items/'):      # 1.21.4+ 아이템 모델 정의 -> 1.21.1 models/item
        i = n.rsplit('/', 1)[1][:-5]
        if i in keep: w(f'assets/nu_blocks/models/item/{i}.json', {'parent': R(n)['model']['model']})
    elif n.startswith('assets/nu_blocks/lang/'):
        d = R(n); w(n, {k: v for k, v in d.items() if not any(k.endswith('.'+u) or k.endswith('unit_'+u) for u in units) and 'units' not in k})
    elif n.startswith('data/nu_blocks/loot_table/') or n.startswith('data/nu_blocks/tags/') or n.startswith('data/minecraft/tags/'): w(n, z.read(n))
    elif n.startswith('data/nu_blocks/recipe/') and '/kit/' not in n:
        d = R(n)
        if d['result']['id'].split(':')[1] not in keep: continue
        if 'key' in d: d['key'] = {k: ING('minecraft:copper_ingot' if v == 'nu_blocks:gundarium_ingot' else v) for k, v in d['key'].items()}      # 1.21.1 판에는 건다리움 광물이 없어 합금은 구리로
        if 'ingredient' in d: d['ingredient'] = ING(d['ingredient'])
        if 'ingredients' in d: d['ingredients'] = [ING(v) for v in d['ingredients']]
        d.pop('fabric:load_conditions', None); w(n, d); cnt['recipes'] += 1
missing = keep-{n.rsplit('/', 1)[1][:-5] for n in N if n.startswith('assets/nu_blocks/items/')}; assert not missing, missing
# ---------- Create 기계 제작법 ----------
C = [{'type': 'neoforge:mod_loaded', 'modid': 'create'}]
def cr(name, d): w(f'data/nu_blocks/recipe/create/{name}.json', {'neoforge:conditions': C, **d}); cnt['create'] += 1
NB = lambda i: 'nu_blocks:'+i
cr('mixing/gundarium_alloy', {'type': 'create:mixing', 'heat_requirement': 'heated', 'ingredients': [{'tag': 'c:ingots/iron'}, {'tag': 'c:ingots/iron'}, {'tag': 'c:ingots/copper'}, {'tag': 'c:ingots/copper'}, {'tag': 'c:dusts/redstone'}],
    'results': [{'id': NB('gundarium_alloy'), 'count': 3}]})      # 손 제작 (철4 구리4 레드스톤1 -> 4) 보다 재료가 덜 든다, 대신 블레이즈 버너 가열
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
print('CREATE_ADDON', cnt, 'blocks', len(blocks), 'materials', len(mats), 'reactors', len(reactors))
