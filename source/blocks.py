# 건다리움 블록 모드 자원 생성: blender -b --python blocks.py -- <출력(jar 내용) 폴더> <미리보기.png>
import sys, os, json, shutil, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import textures as T
out, prev = [os.path.abspath(a) for a in sys.argv[sys.argv.index('--')+1:][:2]]; ID = 'nu_blocks'; N = 64
COL = [('nu_white','ν 화이트','Nu White','E2E3DE'),('nu_navy','ν 네이비','Nu Navy','191F31'),('gundam_yellow','건담 옐로','Gundam Yellow','E5B32B'),('gundam_red','건담 레드','Gundam Red','B92A37'),('gundam_blue','건담 블루','Gundam Blue','2C55A8'),
 ('frame_gray','프레임 그레이','Frame Gray','565B62'),('joint_black','조인트 블랙','Joint Black','24272C'),('silver','실버','Silver','9DA3AA'),('char_red','샤아 레드','Char Red','D4525A'),('sazabi_crimson','사자비 크림슨','Sazabi Crimson','A31420'),
 ('zaku_green','자쿠 그린','Zaku Green','5E7F52'),('zeon_dark_green','지온 다크 그린','Zeon Dark Green','2F4636'),('gouf_blue','구프 블루','Gouf Blue','3F6FA3'),('titans_navy','티탄즈 네이비','Titans Navy','262C55'),('hyaku_gold','백식 골드','Hyaku Shiki Gold','D9A02E'),
 ('qubeley_pink','큐베레이 핑크','Qubeley Pink','E38FB0'),('kshatriya_green','크샤트리아 그린','Kshatriya Green','2E6B50'),('banshee_black','밴시 블랙','Banshee Black','15171F'),('barbatos_ivory','발바토스 아이보리','Barbatos Ivory','D8CFB8'),('exia_blue','엑시아 블루','Exia Blue','3B7FC4'),
 ('aerial_sky','에어리얼 스카이','Aerial Sky','8FB9DE'),('rick_dom_purple','릭돔 퍼플','Rick Dom Purple','5B4379'),('desert_tan','데저트 탄','Desert Tan','B79A6B'),('orange','오렌지','Orange','DE6F24')]
SP = [('psycho_frame_red','사이코 프레임 (레드)','Psycho-Frame (Red)','FF3B46'),('psycho_frame_gold','사이코 프레임 (골드)','Psycho-Frame (Gold)','FFB32E'),('psycho_frame_green','사이코 프레임 (그린)','Psycho-Frame (Green)','36F08A'),('psycho_frame_blue','사이코 프레임 (블루)','Psycho-Frame (Blue)','3FB4FF')]
rgb = lambda h: np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float)
def noise(rng, sx, sy):
    f = np.fft.fft2(rng.standard_normal((N, N))); fx = np.fft.fftfreq(N)[None]; fy = np.fft.fftfreq(N)[:, None]
    g = np.real(np.fft.ifft2(f*np.exp(-2*np.pi**2*((fx*sx)**2+(fy*sy)**2)))); return g/g.std()
def tex(h, kind, seed):
    rng = np.random.default_rng(seed); c = rgb(h); lum = c.mean()/255; hi = 1.10 if lum > .6 else 1.28 if lum > .2 else 1.75; lo = .64 if lum > .2 else .5
    v = 1+.02*noise(rng, 7, .35)+.014*rng.standard_normal((N, N))+.02*noise(rng, 8, 8); yy, xx = np.mgrid[0:N, 0:N]
    def box(x0, y0, x1, y1, up=True):        # 도드라진 / 들어간 판
        a, b = (hi, lo) if up else (lo, hi); v[y0:y1, x0] *= a; v[y0, x0:x1] *= a; v[y0:y1, x1-1] *= b; v[y1-1, x0:x1] *= b
    def rivet(x, y): v[y:y+2, x:x+2] *= lo; v[y+2, x:x+2] *= hi
    glow = np.zeros((N, N, 1))
    if kind == 'psycho':      # 유니콘·밴시의 사이코 프레임과 같은 칠 (ms_export.py paint 'f': 가운데가 밝고 가장자리 한 줄이 어둡다, 무늬 없음)
        d = np.minimum.reduce([xx+.5, yy+.5, N-.5-xx, N-.5-yy]); v = .86+.14*np.clip(d/d.max(), 0, 1); v[d < 1.2] *= .9; return np.clip(c*v[..., None], 0, 255)
    if kind == 'frame':
        d = np.minimum.reduce([np.abs((xx+yy) % 32-16), np.abs((xx-yy) % 32-16)]); g = np.clip(1-d/3.2, 0, 1)[..., None]
        img = rgb('1B1D24')*v[..., None]*(1-g)+(c*.75+255*.25*g)*g; return np.clip(img, 0, 255)
    box(0, 0, N, N)
    if kind == 'armor':
        v[0:27, 36] *= lo; v[0:27, 37] *= hi; v[27, 0:N] *= lo; v[28, 0:N] *= hi; v[27:N, 22] *= lo; v[27:N, 23] *= hi
        for x, y in ((4, 4), (30, 4), (41, 4), (58, 4), (4, 57), (16, 57), (27, 57), (58, 57)): rivet(x, y)
        for k in range(3): v[40+4*k:42+4*k, 42:56] *= lo; v[42+4*k, 42:56] *= hi
        mk = np.zeros((N, N), bool); mk[14, 7:17] = mk[16, 7:13] = True
    else:                                    # 방열구
        box(7, 9, 57, 55, False); v[10:54, 8:56] *= .8
        for k in range(5): y = 13+8*k; v[y:y+4, 11:53] *= .38 if lum > .2 else .5; v[y+4, 11:53] *= hi; v[y+5:y+7, 11:53] *= 1.08
        for x, y in ((3, 3), (59, 3), (3, 58), (59, 58)): rivet(x, y)
        mk = np.zeros((N, N), bool)
    chip = (noise(rng, 1.2, 1.2) > 2.0) & ((xx < 2) | (yy < 2) | (xx > N-3) | (yy > N-3)); img = c*v[..., None]
    img[chip] = img[chip]*.55+np.array([158, 162, 168.])*.45; img[mk] = (176, 52, 58) if lum > .45 else (200, 204, 210)
    return np.clip(img, 0, 255)
shutil.rmtree(out, ignore_errors=True)
def w(p, o):
    p = f'{out}/{p}'; os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
os.makedirs(f'{out}/assets/{ID}/textures/block'); lst = []; ko = {}; en = {}; armor = []; sheet = []
def add(i, k, e, img, light=0):
    b = f'{ID}:{i}'; T.png(f'{out}/assets/{ID}/textures/block/{i}.png', img); sheet.append(img); armor.append(b); lst.append({'id': i, 'light': light}); ko[f'block.{ID}.{i}'] = k; en[f'block.{ID}.{i}'] = e
    m = {'parent': 'minecraft:block/cube_all', 'textures': {'all': f'{ID}:block/{i}'}}
    if light: m = {'parent': 'minecraft:block/block', 'textures': {'all': f'{ID}:block/{i}', 'particle': f'{ID}:block/{i}'}, 'elements': [{'from': [0, 0, 0], 'to': [16, 16, 16], 'light_emission': 15, 'faces': {d: {'texture': '#all', 'cullface': d} for d in ('down', 'up', 'north', 'south', 'west', 'east')}}]}
    w(f'assets/{ID}/models/block/{i}.json', m); w(f'assets/{ID}/blockstates/{i}.json', {'variants': {'': {'model': f'{ID}:block/{i}'}}}); w(f'assets/{ID}/items/{i}.json', {'model': {'type': 'minecraft:model', 'model': f'{ID}:block/{i}'}})
    w(f'data/{ID}/loot_table/blocks/{i}.json', {'type': 'minecraft:block', 'pools': [{'condition': {'type': 'minecraft:survives_explosion'}, 'entries': [{'type': 'minecraft:item', 'name': b}], 'rolls': 1}], 'random_sequence': f'{ID}:blocks/{i}'})
    w(f'data/{ID}/recipe/{i}_stonecutting.json', {'type': 'minecraft:stonecutting', 'ingredient': f'#{ID}:gundarium', 'result': {'id': b}})
for s, kind, kk, ek in ((1, 'armor', '장갑', 'Armor'), (2, 'vent', '방열 장갑', 'Vent Armor')):
    for n, (i, k, e, h) in enumerate(COL): add(f'{i}_{kind}', f'건다리움 {kk} ({k})', f'Gundarium {ek} ({e})', tex(h, kind, 100*s+n))
for n, (i, k, e, h) in enumerate(SP): add(i, k, e, tex(h, 'psycho', 400+n), 12)
w(f'data/{ID}/recipe/gundarium.json', {'type': 'minecraft:crafting_shaped', 'category': 'building', 'key': {'#': 'minecraft:iron_ingot', 'C': 'minecraft:copper_ingot'}, 'pattern': ['###', '#C#', '###'], 'result': {'id': f'{ID}:nu_white_armor', 'count': 4}})
w(f'data/{ID}/tags/item/gundarium.json', {'values': armor})
for t in ('mineable/pickaxe', 'needs_iron_tool'): w(f'data/minecraft/tags/block/{t}.json', {'values': armor})
ko[f'itemGroup.{ID}.armor'] = '건담 장갑 블록'; en[f'itemGroup.{ID}.armor'] = 'Gundam Armor Blocks'
ko[f'key.category.{ID}.units'] = '건담 분리 유닛'; en[f'key.category.{ID}.units'] = 'Gundam Detached Unit'
for k, a, b in (('forward', '앞으로', 'Forward'), ('back', '뒤로', 'Back'), ('left', '왼쪽', 'Left'), ('right', '오른쪽', 'Right'), ('up', '상승', 'Up'), ('down', '하강', 'Down'), ('fire', '발사', 'Fire')): ko[f'key.{ID}.{k}'] = '분리 유닛 '+a; en[f'key.{ID}.{k}'] = 'Detached Unit '+b
w(f'assets/{ID}/lang/ko_kr.json', ko); w(f'assets/{ID}/lang/en_us.json', en); w('nu_blocks.blocks.json', {'blocks': lst})
# ---------- 기체 소환 아이템 ---------- (탭 "건담 기체": 원작 -> 오리지널 -> 외부 팩. 아이콘은 build_icons.sh 가 만든 icons/)
os.environ['MECH'] = 'base'; import glob, classes as CLX, transform as TR, stats
KW = lambda s, k: (k[0], k[1]) if isinstance(k, list) else ({'1': 'melee', '2': 'beam'}[s], k)      # 무장 -> (종류, 이름)
import glob
FM = {u['form_of']: u['form'] for f in glob.glob(os.path.dirname(os.path.abspath(__file__))+'/meta_orig/_forms_*.json') for u in json.load(open(f, encoding='utf8')).values()}      # 모습이 바뀌는 변신
HERE = os.path.dirname(os.path.abspath(__file__)); MD = HERE+'/meta_orig'; units = [dict(id='nu', ko='ν건담', en='RX-93 NU GUNDAM', h=22, u='우주세기', w=[('melee', '빔 사벨'), ('beam', '빔 라이플'), ('bz', '뉴 하이퍼 바주카'), ('funnel', '핀 판넬'), ('vulcan', '60mm 발칸')]), dict(id='sazabi', ko='사자비', en='MSN-04 SAZABI', h=23, u='우주세기', w=[('melee', '빔 토마호크'), ('beam3', '빔 샷 라이플'), ('mega', '확산 메가입자포'), ('funnel', '판넬'), ('missile', '실드 미사일')])]
B = list(CLX.BUILTIN); US = B[4:]+B[:4]+sorted(os.path.basename(f)[:-5] for f in glob.glob(MD+'/x_*.json'))
for k in US:
    for u in json.load(open(f'{MD}/{k}.json', encoding='utf8')).values(): TR.register(u); units.append(dict(id=u['id'], ko=u['ko'], en=u['en'], h=u['h'], w=[KW(s, k) for s, k in sorted(u['w'].items())], u=CLX.BUILTIN.get(k) or u['uni_name'], tf=TR.UNAME.get(u['id']) or TR.NAME.get(TR.TF.get(u['id'])) or FM.get(u['id']), cb=(u.get('combo') or {}).get('role')))
os.makedirs(f'{out}/assets/{ID}/textures/block/unit'); lu = []
for u in units:      # 아이콘은 블록 아틀라스에 둔다 (아이템 아틀라스는 기체 텍스처로 가득 차 있다)
    i = u['id']; n = 'unit_'+i; shutil.copy(f'{HERE}/icons/{i}.png', f'{out}/assets/{ID}/textures/block/unit/{i}.png'); w(f'assets/{ID}/items/{n}.json', {'model': {'type': 'minecraft:model', 'model': f'{ID}:item/{n}'}}); w(f'assets/{ID}/models/item/{n}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'{ID}:block/unit/{i}'}})
    ko[f'item.{ID}.{n}'] = u['ko']; en[f'item.{ID}.{n}'] = u['en'].title(); lu.append({'id': i, 'lore': [u['en'], f"{u['u']} / {u['h']:g}m"]+[f'변신: {x}' for x in [u.get('tf')] if x]+['합체 기체']*bool(u.get('cb'))+[f'{nm}: 대미지 {stats.damage(u, k)}' for k, nm in u['w']]+[f'체력: {stats.hp(u)}']+['우클릭: 앞쪽에 소환']})
ko[f'itemGroup.{ID}.units'] = '건담 기체'; en[f'itemGroup.{ID}.units'] = 'Gundam Mobile Suits'; ko[f'message.{ID}.no_datapack'] = '이 월드에 nu_gundam_datapack 이 없어서 소환할 수 없습니다'; en[f'message.{ID}.no_datapack'] = 'nu_gundam_datapack is not installed in this world'
# ---------- 제작 재료 (탭 "건담 재료"). 기체 키트 제작법(kits.py -> 모드 data)과 베드락이 같은 목록을 쓴다 ----------
def mat_tex(kind, core=None):      # 16x16 RGBA 픽셀 그림
    a = np.zeros((16, 16, 4)); P = lambda x0, y0, x1, y1, c, al=255: a.__setitem__((slice(y0, y1), slice(x0, x1)), list(c)+[al])
    if kind == 'alloy':          # 주괴 모양, 푸른빛 은색
        for y in range(5, 12): P(2+(11-y)//2, y, 14-(11-y)//2, y+1, (150, 164, 182))
        P(4, 5, 12, 6, (214, 226, 240)); P(3, 6, 4, 9, (196, 208, 224)); P(2, 11, 14, 12, (92, 102, 118)); P(13, 7, 14, 11, (112, 124, 142)); P(6, 8, 10, 9, (186, 200, 218)); P(7, 7, 8, 8, (240, 246, 255))
    elif kind == 'plate':        # 패널 선과 리벳이 있는 흰 장갑판
        P(2, 2, 14, 14, (206, 210, 214)); P(2, 2, 14, 3, (240, 242, 244)); P(2, 2, 3, 14, (232, 234, 238)); P(2, 13, 14, 14, (122, 128, 136)); P(13, 2, 14, 14, (142, 148, 156))
        P(8, 3, 9, 8, (150, 156, 164)); P(3, 8, 13, 9, (150, 156, 164)); P(6, 9, 7, 13, (150, 156, 164))
        for x, y in ((4, 4), (11, 4), (4, 11), (11, 11)): P(x, y, x+1, y+1, (110, 116, 124))
        P(9, 10, 12, 11, (196, 52, 58))
    elif kind == 'frame':        # 회색 뼈대와 관절
        g, d, j = (112, 118, 126), (60, 64, 72), (180, 186, 194)
        P(3, 1, 6, 15, g); P(10, 1, 13, 15, g); P(5, 4, 11, 6, g); P(5, 10, 11, 12, g); P(3, 1, 4, 15, d); P(10, 1, 11, 15, d)
        for x, y in ((3, 3), (10, 3), (3, 11), (10, 11)): P(x, y, x+3, y+2, j)
        P(7, 6, 9, 10, d)
    else:                        # 핵융합로: 원통 몸체 + 등급 색 노심
        yy, xx = np.mgrid[0:16, 0:16]; r = np.hypot(xx-7.5, yy-7.5); body = r < 7; a[body] = [70, 74, 84, 255]; a[(r < 7) & (r >= 6)] = [130, 136, 146, 255]
        c = np.array(core, float); m = r < 4.2; a[m, :3] = c*(0.75+0.25*np.clip(1-r[m]/4.2, 0, 1))[:, None]+40*np.clip(1-r[m]/2, 0, 1)[:, None]; a[m, 3] = 255
        for k in range(4): x, y = [(7, 1), (7, 13), (1, 7), (13, 7)][k]; P(x, y, x+2, y+2, (180, 186, 194))
    return np.clip(a, 0, 255)
RX = [('copper_block', '구리 블록', (232, 122, 72)), ('iron_block', '철 블록', (236, 240, 248)), ('gold_block', '금 블록', (255, 206, 64)), ('diamond', '다이아몬드', (90, 232, 226)), ('netherite_ingot', '네더라이트 주괴', (178, 96, 236))]
MAT = [dict(id='gundarium_alloy', ko='건다리움 합금', en='Gundarium Alloy', img=mat_tex('alloy'), pattern=['ICI', 'CRC', 'ICI'], key=dict(I='minecraft:iron_ingot', C='minecraft:copper_ingot', R='minecraft:redstone'), count=4),
       dict(id='armor_plate', ko='건다리움 장갑판', en='Gundarium Armor Plate', img=mat_tex('plate'), pattern=['AA', 'AA'], key=dict(A=f'{ID}:gundarium_alloy'), count=3),
       dict(id='movable_frame', ko='무버블 프레임', en='Movable Frame', img=mat_tex('frame'), pattern=[' A ', 'APA', ' A '], key=dict(A=f'{ID}:gundarium_alloy', P='minecraft:piston'), count=1)]
for k, (x, xk, c) in enumerate(RX):
    n = 'I II III IV V'.split()[k]; MAT.append(dict(id=f'reactor_{k+1}', ko=f'미노프스키 핵융합로 Mk.{n}', en=f'Minovsky Fusion Reactor Mk.{n}', img=mat_tex('reactor', c), pattern=['AXA', 'ARA', 'AXA'], key=dict(A=f'{ID}:gundarium_alloy', X='minecraft:'+x, R='minecraft:redstone_block'), count=1, tier=k+1))
os.makedirs(f'{out}/assets/{ID}/textures/item/material'); lm = []
for m in MAT:
    i = m['id']; T.png(f'{out}/assets/{ID}/textures/item/material/{i}.png', m['img']); w(f'assets/{ID}/items/{i}.json', {'model': {'type': 'minecraft:model', 'model': f'{ID}:item/{i}'}}); w(f'assets/{ID}/models/item/{i}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'{ID}:item/material/{i}'}})
    ko[f'item.{ID}.{i}'] = m['ko']; en[f'item.{ID}.{i}'] = m['en']; lm.append({k: v for k, v in m.items() if k != 'img'})
    w(f'data/{ID}/recipe/{i}.json', {'type': 'minecraft:crafting_shaped', 'category': 'misc', 'pattern': m['pattern'], 'key': m['key'], 'result': {'id': f'{ID}:{i}', 'count': m['count']}})
w(f'data/{ID}/advancement/recipes/materials.json', {'parent': 'minecraft:recipes/root', 'criteria': {'iron': {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'items': ['minecraft:iron_ingot', 'minecraft:copper_ingot']}]}}}, 'requirements': [['iron']], 'rewards': {'recipes': [f"{ID}:{m['id']}" for m in MAT]}})
ko[f'itemGroup.{ID}.materials'] = '건담 재료'; en[f'itemGroup.{ID}.materials'] = 'Gundam Materials'; w('nu_blocks.materials.json', {'materials': lm})
GEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gundarium_mod', 'gen')      # kits.py 가 만든 기체 키트 제작법 (모드가 있을 때만 쓰는 판)
if os.path.isdir(GEN): shutil.copytree(GEN, out, dirs_exist_ok=True)
print('MATS', len(MAT))
w(f'assets/{ID}/lang/ko_kr.json', ko); w(f'assets/{ID}/lang/en_us.json', en); w('nu_blocks.units.json', {'units': lu}); print('UNITS', len(lu))
w('fabric.mod.json', {'schemaVersion': 1, 'id': ID, 'version': '1.3.0', 'name': 'Gundarium Blocks', 'description': '건다리움 장갑 블록과 기체 소환 아이템, 제작 재료, 전용 크리에이티브 탭 3개, 분리 유닛 조종 키', 'environment': '*', 'entrypoints': {'main': ['nu.blocks.GundariumBlocks'], 'client': ['nu.blocks.UnitKeysClient']}, 'depends': {'fabricloader': '>=0.20.0', 'minecraft': '~26.3', 'java': '>=25', 'fabric-creative-tab-api-v1': '*', 'fabric-networking-api-v1': '*', 'fabric-key-mapping-api-v1': '*', 'fabric-lifecycle-events-v1': '*'}})
while len(sheet) % 12: sheet.append(np.full((N, N, 3), 60.))
pad = [np.pad(np.clip(a, 0, 255), ((3, 3), (3, 3), (0, 0)), constant_values=60) for a in sheet]; T.png(prev, np.concatenate([np.concatenate(pad[i:i+12], 1) for i in range(0, len(pad), 12)], 0)); print('BLK', len(lst))
