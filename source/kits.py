# 서바이벌 제작법: 기체마다 작업대 제작법 1개 -> "기체 키트"(땅에 우클릭하면 소환) : python kits.py <데이터팩> <리소스팩> [표.md]   (ms_list.py 다음에 실행)
# 키트 = 표식(marker)을 낳는 생성 알. 표식의 data.id 를 보고 ms:summon/<id> 를 부른다. 치트가 필요 없다
#   [색1][머리][색2]      색: 기체에 많이 쓰인 색 2가지의 염료    머리: 겹치지 않게 고르는 부품 (변신 기체는 팬텀 막, 합체 기체는 슬라임볼 먼저)
#   [1번][심장][2번]      1번/2번: 격투/사격 무장의 종류          심장, 뼈대: 위력(stats.py)이 셀수록 비싸다
#   [뼈대][출신][뼈대]    출신: 세계관
import json, os, sys, glob, shutil
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.environ['MECH'] = 'base'; import classes as CLX, stats
sys.stdout.reconfigure(encoding='utf8'); dp, rp = sys.argv[1:3]; out = sys.argv[3] if len(sys.argv) > 3 else ''
DYE = dict(white=0xF0F0F0, light_gray=0xA0A4AA, gray=0x5A5F66, black=0x1E2026, brown=0x7A5230, red=0xC83232, orange=0xF08228, yellow=0xF2C63A, lime=0x78C832, green=0x4E6A34, cyan=0x1E969A, light_blue=0x5AB4E6, blue=0x3246B4, purple=0x7A3CAA, magenta=0xC850B4, pink=0xF096B4)
KO = dict(white='하얀색', light_gray='회백색', gray='회색', black='검은색', brown='갈색', red='빨간색', orange='주황색', yellow='노란색', lime='연두색', green='초록색', cyan='청록색', light_blue='하늘색', blue='파란색', purple='보라색', magenta='자홍색', pink='분홍색')
W1 = dict(melee=('iron_sword', '철 검'), fist=('piston', '피스톤'), whip=('iron_chain', '철 사슬'), flame=('blaze_powder', '블레이즈 가루'))
W2 = {**W1, 'melee': ('iron_axe', '철 도끼'), 'flame': ('fire_charge', '화염구'), **dict.fromkeys(('beam', 'beam2', 'beam3'), ('amethyst_shard', '자수정 조각')), 'rapid': ('quartz', '네더 석영'), **dict.fromkeys(('mega', 'sat'), ('blaze_rod', '블레이즈 막대')), **dict.fromkeys(('bz', 'grenade', 'missile'), ('tnt', 'TNT')), **dict.fromkeys(('mg', 'gat', 'vulcan'), ('gunpowder', '화약')), 'funnel': ('ender_pearl', '엔더 진주')}
UNI = dict(uc=('lapis_block', '청금석 블록'), fc=('emerald', '에메랄드'), aw=('sea_lantern', '바다 랜턴'), ac=('feather', '깃털'), cc=('wheat', '밀'), ce=('nether_wart', '네더 와트'), ad=('glowstone', '발광석'), ag=('copper_ingot', '구리 주괴'), pd=('bone_block', '뼈 블록'), as_=('honeycomb', '벌집 조각'), rc=('slime_block', '슬라임 블록'),
    vg=('coal_block', '석탄 블록'), ae=('phantom_membrane', '팬텀 막'), kr=('prismarine_shard', '프리즈머린 조각'), th=('lantern', '랜턴')); UNI['as'] = UNI['as_']; EXT = ('ender_eye', '엔더의 눈')
HEAD = [('glass', '유리'), ('observer', '관측기'), ('compass', '나침반'), ('comparator', '레드스톤 비교기'), ('clock', '시계'), ('lightning_rod', '피뢰침'), ('spyglass', '망원경'), ('repeater', '레드스톤 중계기'), ('target', '과녁'), ('daylight_detector', '햇빛 감지기'), ('bell', '종'), ('jukebox', '주크박스'), ('note_block', '소리 블록'), ('redstone_lamp', '레드스톤 조명'), ('dispenser', '발사기'), ('ender_chest', '엔더 상자')]
TIER = [(.93, ('copper_block', '구리 블록'), ('redstone', '레드스톤 가루')), (1.05, ('iron_block', '철 블록'), ('redstone_block', '레드스톤 블록')), (1.2, ('gold_block', '금 블록'), ('blast_furnace', '용광로')), (1.35, ('diamond', '다이아몬드'), ('conduit', '전달체')), (9, ('netherite_ingot', '네더라이트 주괴'), ('nether_star', '네더의 별'))]
def dyes(u):      # 부위별 색 목록에서 많이 나온 색 2가지. 회색 뼈대 색은 뒤로 미룬다
    c = Counter()
    for n, cs in u['parts'].items():
        for i, x in enumerate(cs):
            r, g, b = x >> 16 & 255, x >> 8 & 255, x & 255; d = min(DYE, key=lambda k: 2*((DYE[k] >> 16 & 255)-r)**2+4*((DYE[k] >> 8 & 255)-g)**2+3*((DYE[k] & 255)-b)**2); c[d] += (.25 if d in ('gray', 'light_gray') else .6 if d == 'black' else 1)*(1.5 if n in ('torso', 'head', 'shield') else 1)
    q = [k for k, _ in c.most_common()]; return (q+['white', 'gray'])[:2] if len(q) > 1 else (q[0], 'gray' if q[0] != 'gray' else 'white')
src = open(HERE+'/transform.py', encoding='utf8').read(); g_ = {}; exec(src[src.index('TF = '):src.index('NAME = ')], g_); TFS = set(g_['TF'])      # transform.py 는 numpy 가 필요해서 표만 읽는다
units = [dict(id='nu', ko='ν건담', en='RX-93 NU GUNDAM', h=22, uni='uc', dy=('white', 'black'), w={'1': 'x', '2': ['beam'], '4': ['funnel']}, un='우주세기'), dict(id='sazabi', ko='사자비', en='MSN-04 SAZABI', h=23, uni='uc', dy=('red', 'yellow'), w={'1': 'x', '2': ['beam3'], '4': ['funnel']}, un='우주세기')]
B = list(CLX.BUILTIN); MD = HERE+'/meta_orig'
for k in B[4:]+B[:4]+sorted(os.path.basename(f)[:-5] for f in glob.glob(MD+'/x_*.json')): units += [{**u, 'un': CLX.BUILTIN.get(k) or u['uni_name']} for u in json.load(open(f'{MD}/{k}.json', encoding='utf8')).values()]
def w(p, d): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf8', newline='\n').write(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False, separators=(',', ':')))
NOMOD = 'fabric:load_conditions'; NOT_MOD = {'condition': 'fabric:not', 'value': {'condition': 'fabric:all_mods_loaded', 'values': ['nu_blocks']}}      # 모드(nu_blocks)가 있으면 재료를 쓰는 판으로 바뀐다
ing = lambda x: 'minecraft:'+x[0]; used = {}; rows = []; TX = f'{rp}/assets/ms/textures/block/kit'
for d in (f'{dp}/data/ms/recipe', f'{dp}/data/ms/advancement', TX, f'{rp}/assets/ms/models/item/kit', f'{rp}/assets/ms/items/kit'): shutil.rmtree(d, ignore_errors=True)
os.makedirs(TX)
for u in units:
    i = u['id']; kind = lambda s, df: (df if isinstance(u['w'][s], str) else u['w'][s][0]) if s in u['w'] else None; a, b = u.get('dy') or dyes(u); a, b = [(x+'_dye', KO[x]+' 염료') for x in (a, b)]; k1 = kind('1', 'melee'); k2 = kind('2', 'beam') or kind('3', 'bz') or kind('4', 'funnel') or 'melee'
    w1, w2 = W1.get(k1, W1['melee']), W2[k2]; _, fr, core = next(t for t in TIER if stats.power(u) < t[0]); un = UNI.get(u['uni'], EXT); first = [('phantom_membrane', '팬텀 막')]*bool(i in TFS or u.get("transform"))+[('slime_ball', '슬라임볼')]*bool(u.get('combo')); hd = None
    for h in first+HEAD:      # 좌우로 뒤집어도 같은 제작법으로 인식되므로 그것까지 겹치지 않게
        g = [a, h, b, w1, core, w2, fr, un, fr]; key = min(tuple(x[0] for x in g), tuple(g[j][0] for j in (2, 1, 0, 5, 4, 3, 8, 7, 6)))
        if key not in used: hd = h; break
    assert hd, f'{i}: 남은 머리 부품이 없음'
    used[key] = i; L = {}; pat = ''.join(L.setdefault(x[0], 'ABCDEFGHI'[len(L)]) for x in g); lore = [{'text': u['en'], 'color': 'gray', 'italic': False}, {'text': f"{u['un']} / {u['h']:g}m", 'color': 'gray', 'italic': False}, {'text': '땅에 우클릭: 앞쪽에 소환', 'color': 'yellow', 'italic': False}]
    w(f'{dp}/data/ms/recipe/kit/{i}.json', {NOMOD: [NOT_MOD], 'type': 'minecraft:crafting_shaped', 'category': 'misc', 'show_notification': False, 'pattern': [pat[:3], pat[3:6], pat[6:]], 'key': {c: 'minecraft:'+x for x, c in L.items()}, 'result': {'id': 'minecraft:iron_golem_spawn_egg', 'count': 1, 'components': {
        'minecraft:item_name': {'text': u['ko']+' 키트', 'color': 'gold'}, 'minecraft:lore': lore, 'minecraft:item_model': f'ms:kit/{i}', 'minecraft:max_stack_size': 1, 'minecraft:rarity': 'rare', 'minecraft:entity_data': {'id': 'minecraft:marker', 'Tags': ['ms_kit'], 'data': {'id': i}}}}})
    shutil.copy(f'{HERE}/icons/{i}.png', f'{TX}/{i}.png'); w(f'{rp}/assets/ms/items/kit/{i}.json', {'model': {'type': 'minecraft:model', 'model': f'ms:item/kit/{i}'}}); w(f'{rp}/assets/ms/models/item/kit/{i}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'ms:block/kit/{i}'}}); rows.append((u, [x[1] for x in g]))
# 모드 판: [장갑판][머리][장갑판] / [1번][핵융합로 Mk.N][2번] / [무버블 프레임][출신][무버블 프레임]. 결과는 모드의 기체 소환 아이템
GEN = HERE+'/../gundarium_mod/gen'; shutil.rmtree(GEN, ignore_errors=True); used2 = {}; rows2 = []; M = lambda x: ('nu_blocks:'+x[0], x[1]); PL, FR = M(('armor_plate', '건다리움 장갑판')), M(('movable_frame', '무버블 프레임'))
for u in units:
    i = u['id']; kind = lambda s, df: (df if isinstance(u['w'][s], str) else u['w'][s][0]) if s in u['w'] else None; k1 = kind('1', 'melee'); k2 = kind('2', 'beam') or kind('3', 'bz') or kind('4', 'funnel') or 'melee'
    w1, w2 = W1.get(k1, W1['melee']), W2[k2]; t = next(j for j, x in enumerate(TIER) if stats.power(u) < x[0]); rx = M((f'reactor_{t+1}', f"핵융합로 Mk.{'I II III IV V'.split()[t]}")); un = UNI.get(u['uni'], EXT)
    first = [('phantom_membrane', '팬텀 막')]*bool(i in TFS or u.get("transform"))+[('slime_ball', '슬라임볼')]*bool(u.get('combo')); hd = None
    for h in first+HEAD:
        g = [PL, h, PL, w1, rx, w2, FR, un, FR]; key = min((h[0], w1[0], w2[0], rx[0], un[0]), (h[0], w2[0], w1[0], rx[0], un[0]))
        if key not in used2: hd = h; break
    assert hd, f'{i}: 모드 판에 남은 머리 부품이 없음'
    used2[key] = i; L = {}; full = lambda x: x[0] if ':' in x[0] else 'minecraft:'+x[0]; pat = ''.join(L.setdefault(full(x), 'ABCDEFGHI'[len(L)]) for x in g)
    w(f'{GEN}/data/nu_blocks/recipe/kit/{i}.json', {'type': 'minecraft:crafting_shaped', 'category': 'misc', 'show_notification': False, 'pattern': [pat[:3], pat[3:6], pat[6:]], 'key': {c: x for x, c in L.items()}, 'result': {'id': f'nu_blocks:unit_{i}', 'count': 1}}); rows2.append((u, [x[1] for x in g]))
w(f'{GEN}/data/nu_blocks/advancement/recipes/kits.json', {'parent': 'minecraft:recipes/root', 'criteria': {'alloy': {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'items': ['nu_blocks:gundarium_alloy']}]}}}, 'requirements': [['alloy']], 'rewards': {'recipes': [f"nu_blocks:kit/{u['id']}" for u in units]}})      # 합금을 처음 만들면 제작법 책에 전부 나온다
ids = [f"ms:kit/{u['id']}" for u in units]
w(f'{dp}/data/ms/advancement/kits.json', {NOMOD: [NOT_MOD], 'criteria': {'iron': {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'items': ['minecraft:iron_ingot', 'minecraft:copper_ingot']}]}}}, 'rewards': {'recipes': ids}})      # 철이나 구리를 처음 얻으면 제작법 책에 전부 나온다
w(f'{dp}/data/ms/function/kit/open.mcfunction', 'execute if entity @p[distance=..8] run function ms:kit/player with entity @s data\nexecute unless entity @p[distance=..8] run function ms:kit/here with entity @s data\nkill @s\n')
w(f'{dp}/data/ms/function/kit/player.mcfunction', '$execute as @p at @s run function ms:summon/$(id)\n'); w(f'{dp}/data/ms/function/kit/here.mcfunction', '$function ms:summon/$(id)\n')
t = f'{dp}/data/ms/function/tick.mcfunction'; s = open(t, encoding='utf8').read(); line = 'execute as @e[type=marker,tag=ms_kit] at @s run function ms:kit/open\n'; open(t, 'w', encoding='utf8', newline='\n').write(s if line in s else s+line)
if out:
    T = '# 기체 제작법 (작업대 3x3)\n\n완성품은 "기체 키트"이고, 땅에 우클릭하면 앞쪽에 기체가 나온다. 철이나 구리를 처음 얻으면 제작법 책에 전부 나타난다. 이 파일은 source/kits.py 가 만든다.\n\n'; last = None
    for u, g in rows:
        if u['un'] != last: last = u['un']; T += f'\n## {last}\n\n| 기체 | 윗줄 | 가운뎃줄 | 아랫줄 |\n|---|---|---|---|\n'
        T += f"| {u['ko']} | {' / '.join(g[:3])} | {' / '.join(g[3:6])} | {' / '.join(g[6:])} |\n"
    T += '\n\n# 모드(gundarium-blocks)가 있을 때\n\n모드가 있으면 위 제작법 대신 이것을 쓴다. 재료(건다리움 합금, 장갑판, 무버블 프레임, 핵융합로)는 모드의 "건담 재료" 탭에 있다. 완성품은 기체 소환 아이템이다.\n'; last = None
    for u, g in rows2:
        if u['un'] != last: last = u['un']; T += f'\n## {last}\n\n| 기체 | 윗줄 | 가운뎃줄 | 아랫줄 |\n|---|---|---|---|\n'
        T += f"| {u['ko']} | {' / '.join(g[:3])} | {' / '.join(g[3:6])} | {' / '.join(g[6:])} |\n"
    open(out, 'w', encoding='utf8', newline='\n').write(T)
print('KITS', len(units), '모드 판', len(rows2), '위력 단계', dict(Counter(g[6] for _, g in rows)), '머리', dict(Counter(g[1] for _, g in rows)))
