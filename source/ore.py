# 건다리움 광물: 광석(돌·심층암) -> 원석 -> 주괴 -> 건다리움 합금. 원석 블록·주괴 블록, 오버월드 지하에 생성
# blocks.py 가 부른다: ore.build(w, ko, en, out, ID)  (자바 모드). 베드락은 bedrock_pack.py 가 nu_blocks.ores.json 과 그림을 가져간다
import os, numpy as np
import textures as T
BLOCKS = [      # id, 한국어, 영어, 경도, 폭발 저항, 소리
    dict(id='gundarium_ore', ko='건다리움 광석', en='Gundarium Ore', hard=3.0, res=3.0, sound='stone', base='stone'),
    dict(id='deepslate_gundarium_ore', ko='심층암 건다리움 광석', en='Deepslate Gundarium Ore', hard=4.5, res=3.0, sound='deepslate', base='deepslate'),
    dict(id='raw_gundarium_block', ko='건다리움 원석 블록', en='Block of Raw Gundarium', hard=5.0, res=6.0, sound='stone', base='raw'),
    dict(id='gundarium_ingot_block', ko='건다리움 주괴 블록', en='Block of Gundarium', hard=5.0, res=6.0, sound='metal', base='ingot'),
]
ITEMS = [dict(id='raw_gundarium', ko='건다리움 원석', en='Raw Gundarium'), dict(id='gundarium_ingot', ko='건다리움 주괴', en='Gundarium Ingot')]
# 생성: 철과 비슷한 정도. 한 덩어리 크기, 청크당 횟수, 높이 (y)
VEIN = dict(size=8, count=9, lo=-56, hi=56)
CRY = np.array([196, 224, 255.]); CRY_D = np.array([70, 104, 178.]); CRY_H = np.array([246, 252, 255.])
def smooth(rng, n, k):      # 부드러운 얼룩 (작은 격자를 키워 겹침)
    a = np.zeros((n, n))
    for s, amp in ((4, 1.), (8, .5)):
        g = rng.random((s+1, s+1)); x = np.linspace(0, s, n, endpoint=False); i = x.astype(int); f = x-i; f = f*f*(3-2*f)
        r = g[i][:, i]*(1-f)[:, None]*(1-f)[None]+g[i+1][:, i]*f[:, None]*(1-f)[None]+g[i][:, i+1]*(1-f)[:, None]*f[None]+g[i+1][:, i+1]*f[:, None]*f[None]; a += amp*r
    return (a-a.mean())*k
def stone(base, n=16, seed=3):
    rng = np.random.default_rng(seed)
    if base == 'stone': c = np.array([128, 128, 130.]); im = c+smooth(rng, n, 22)[..., None]
    else:      # 심층암: 어둡고 가로 결
        c = np.array([78, 78, 86.]); im = c+smooth(rng, n, 14)[..., None]+(np.sin(np.arange(n)*1.6)*5)[:, None, None]
    return im
def crystals(im, spots, seed=7):      # 건다리움 결정: 가운데 밝고 가장자리 진한 파랑
    for (x, y, r) in spots:
        yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]; d = np.hypot(xx-x, (yy-y)*1.15)
        m = d <= r; im[m] = CRY_D; m2 = d <= r-.9; im[m2] = CRY; m3 = (d <= max(.5, r-1.9)) & (xx < x) & (yy < y+.5); im[m3] = CRY_H
    return im
ORE_SPOTS = [(3.5, 3.5, 2.1), (11.5, 2.5, 1.7), (8, 8, 2.3), (2.5, 12, 1.8), (12.5, 12.5, 2.0)]
def tex(base):
    if base in ('stone', 'deepslate'): im = crystals(stone(base), ORE_SPOTS)
    elif base == 'raw':      # 원석 덩어리를 뭉친 블록
        rng = np.random.default_rng(11); im = np.zeros((16, 16, 3))+CRY_D*.85+smooth(rng, 16, 30)[..., None]
        im = crystals(im, [(4, 4, 3.2), (12, 4.5, 3.0), (8, 10, 3.4), (3, 13, 2.6), (13, 13, 2.8)])
    else:      # 주괴 블록: 매끈한 판 네 장, 가장자리 밝게
        yy, xx = np.mgrid[0:16, 0:16]; im = np.zeros((16, 16, 3))+np.array([168, 188, 214.])+(8-yy)[..., None]*1.6
        im[(xx % 8 == 0) | (yy % 8 == 0)] = [118, 136, 166]; im[(xx % 8 == 1) | (yy % 8 == 1)] += 26
    return np.dstack([np.clip(im, 0, 255), np.full((16, 16), 255.)])
def item_tex(i, n=32):
    yy, xx = (np.mgrid[0:n, 0:n]+.5)*16/n; im = np.zeros((n, n, 4))
    if i == 'raw_gundarium':      # 울퉁불퉁한 원석
        d = np.hypot(xx-8, (yy-8.5)*1.2)+np.sin(np.arctan2(yy-8.5, xx-8)*5)*.8; m = d < 6.2; lt = 1-.06*((xx-8)+(yy-8))
        im[m, :3] = (CRY_D*.9)[None]*lt[m][:, None]; im[m, 3] = 255
        for (x, y, r) in ((6, 6.5, 2.2), (10.5, 9, 2.0), (6.5, 11, 1.6)):
            q = np.hypot(xx-x, yy-y) <= r; im[q & m, :3] = CRY; h = np.hypot(xx-x+.6, yy-y+.6) <= r*.45; im[h & m, :3] = CRY_H
    else:      # 주괴: 사다리꼴 막대
        top, bot = 6.2, 10.6; t = (yy-top)/(bot-top); half = 5.2+1.4*t; m = (yy >= top) & (yy <= bot) & (np.abs(xx-8) <= half)
        col = np.array([182, 202, 228.])*(1.08-.25*t)[..., None]; im[m, :3] = col[m]; im[m, 3] = 255
        e = m & ((yy < top+1) | (np.abs(xx-8) > half-.8)); im[e, :3] = [226, 238, 252]
        b = m & (yy > bot-.9); im[b, :3] = [104, 122, 156]
    return np.clip(im, 0, 255)
def build(w, ko, en, out, ID):
    os.makedirs(f'{out}/assets/{ID}/textures/block/ore', exist_ok=True); os.makedirs(f'{out}/assets/{ID}/textures/item/ore', exist_ok=True)
    for b in BLOCKS:
        i = b['id']; T.png(f'{out}/assets/{ID}/textures/block/ore/{i}.png', tex(b['base']))
        w(f'assets/{ID}/blockstates/{i}.json', {'variants': {'': {'model': f'{ID}:block/{i}'}}}); w(f'assets/{ID}/models/block/{i}.json', {'parent': 'minecraft:block/cube_all', 'textures': {'all': f'{ID}:block/ore/{i}'}})
        w(f'assets/{ID}/items/{i}.json', {'model': {'type': 'minecraft:model', 'model': f'{ID}:block/{i}'}}); ko[f'block.{ID}.{i}'] = b['ko']; en[f'block.{ID}.{i}'] = b['en']
    for it in ITEMS:
        i = it['id']; T.png(f'{out}/assets/{ID}/textures/item/ore/{i}.png', item_tex(i))
        w(f'assets/{ID}/items/{i}.json', {'model': {'type': 'minecraft:model', 'model': f'{ID}:item/{i}'}}); w(f'assets/{ID}/models/item/{i}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'{ID}:item/ore/{i}'}})
        ko[f'item.{ID}.{i}'] = it['ko']; en[f'item.{ID}.{i}'] = it['en']
    # 캐면: 실크 터치 = 광석 그대로, 아니면 원석 1개 (행운으로 더)
    for i in ('gundarium_ore', 'deepslate_gundarium_ore'):
        w(f'data/{ID}/loot_table/blocks/{i}.json', {'type': 'minecraft:block', 'random_sequence': f'{ID}:blocks/{i}', 'pools': [{'rolls': 1, 'entries': [{'type': 'minecraft:alternatives', 'children': [      # 26.3 형식 (바닐라 iron_ore 와 같게)
            {'type': 'minecraft:item', 'condition': 'minecraft:tool/can_silk_touch', 'name': f'{ID}:{i}'},
            {'type': 'minecraft:item', 'modifier': [{'type': 'minecraft:apply_bonus', 'enchantment': 'minecraft:fortune', 'formula': 'minecraft:ore_drops'}, {'type': 'minecraft:explosion_decay'}], 'name': f'{ID}:raw_gundarium'}]}]}]})
    for i in ('raw_gundarium_block', 'gundarium_ingot_block'):
        w(f'data/{ID}/loot_table/blocks/{i}.json', {'type': 'minecraft:block', 'random_sequence': f'{ID}:blocks/{i}', 'pools': [{'rolls': 1, 'condition': {'type': 'minecraft:survives_explosion'}, 'entries': [{'type': 'minecraft:item', 'name': f'{ID}:{i}'}]}]})
    allb = [f'{ID}:'+b['id'] for b in BLOCKS]
    w(f'data/minecraft/tags/block/mineable/pickaxe.json', {'replace': False, 'values': allb}); w(f'data/minecraft/tags/block/needs_iron_tool.json', {'replace': False, 'values': allb})
    w(f'data/c/tags/item/ores.json', {'replace': False, 'values': [f'{ID}:gundarium_ore', f'{ID}:deepslate_gundarium_ore']}); w(f'data/c/tags/block/ores.json', {'replace': False, 'values': [f'{ID}:gundarium_ore', f'{ID}:deepslate_gundarium_ore']})
    w(f'data/c/tags/item/ingots/gundarium.json', {'replace': False, 'values': [f'{ID}:gundarium_ingot']}); w(f'data/c/tags/item/raw_materials/gundarium.json', {'replace': False, 'values': [f'{ID}:raw_gundarium']})
    # 녹이기 (화로·용광로): 원석·광석 -> 주괴
    for src in ('raw_gundarium', 'gundarium_ore', 'deepslate_gundarium_ore'):
        for kind, t in (('smelting', 200), ('blasting', 100)):
            w(f'data/{ID}/recipe/gundarium_ingot_from_{kind}_{src}.json', {'type': f'minecraft:{kind}', 'category': 'misc', 'group': 'gundarium_ingot', 'ingredient': f'{ID}:{src}', 'result': {'id': f'{ID}:gundarium_ingot'}, 'experience': .8, 'cookingtime': t})
    for blk, it in (('raw_gundarium_block', 'raw_gundarium'), ('gundarium_ingot_block', 'gundarium_ingot')):      # 9개 <-> 블록
        w(f'data/{ID}/recipe/{blk}.json', {'type': 'minecraft:crafting_shaped', 'category': 'building', 'pattern': ['###', '###', '###'], 'key': {'#': f'{ID}:{it}'}, 'result': {'id': f'{ID}:{blk}', 'count': 1}})
        w(f'data/{ID}/recipe/{it}_from_{blk}.json', {'type': 'minecraft:crafting_shapeless', 'category': 'misc', 'ingredients': [f'{ID}:{blk}'], 'result': {'id': f'{ID}:{it}', 'count': 9}})
    w(f'data/{ID}/advancement/recipes/ore.json', {'parent': 'minecraft:recipes/root', 'criteria': {'raw': {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'items': [f'{ID}:raw_gundarium', f'{ID}:gundarium_ore', f'{ID}:deepslate_gundarium_ore']}]}}}, 'requirements': [['raw']],
        'rewards': {'recipes': [f'{ID}:gundarium_ingot_from_{k}_{s}' for s in ('raw_gundarium', 'gundarium_ore', 'deepslate_gundarium_ore') for k in ('smelting', 'blasting')]+[f'{ID}:raw_gundarium_block', f'{ID}:gundarium_ingot_block', f'{ID}:raw_gundarium_from_raw_gundarium_block', f'{ID}:gundarium_ingot_from_gundarium_ingot_block']}})
    # 지형 생성: 돌 -> 광석, 심층암 -> 심층암 광석. 모드가 오버월드 생물 군계의 지하 광석 단계에 넣는다 (Ore.java)
    rule = lambda lo, hi, tag: {'predicate_type': 'minecraft:any_of', 'rules': [{'predicate_type': 'minecraft:all_of', 'rules': [{'predicate_type': 'minecraft:tag_match', 'tag': 'minecraft:height_specific_ore_replaceables'}, {'predicate_type': 'minecraft:height_match', 'min_inclusive': lo, 'max_inclusive': hi}]},
        {'predicate_type': 'minecraft:all_of', 'rules': [{'predicate_type': 'minecraft:not', 'rule': {'predicate_type': 'minecraft:tag_match', 'tag': 'minecraft:height_specific_ore_replaceables'}}, {'predicate_type': 'minecraft:tag_match', 'tag': tag}]}]}      # 바닐라 ore_iron 과 같은 규칙
    w(f'data/{ID}/worldgen/feature/gundarium_ore.json', {'type': 'minecraft:ore', 'discard_chance_on_air_exposure': 0.0, 'size': VEIN['size'], 'targets': [
        {'state': f'{ID}:gundarium_ore', 'target': rule(0, 2031, 'minecraft:stone_ore_replaceables')}, {'state': f'{ID}:deepslate_gundarium_ore', 'target': rule(-2032, 8, 'minecraft:deepslate_ore_replaceables')}]})
    w(f'data/{ID}/worldgen/placed_feature/gundarium_ore.json', {'feature': f'{ID}:gundarium_ore', 'placement': [{'type': 'minecraft:count', 'count': VEIN['count']}, {'type': 'minecraft:in_square'},
        {'type': 'minecraft:height_range', 'height': {'type': 'minecraft:uniform', 'min_inclusive': {'absolute': VEIN['lo']}, 'max_inclusive': {'absolute': VEIN['hi']}}}, {'type': 'minecraft:biome'}]})
    w('nu_blocks.ores.json', {'blocks': BLOCKS, 'items': ITEMS, 'vein': VEIN})
    print('ORE', len(BLOCKS), len(ITEMS))
