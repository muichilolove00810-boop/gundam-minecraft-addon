# 건다리움 블록 모드 자원 생성: blender -b --python blocks.py -- <출력(jar 내용) 폴더> <미리보기.png>
import sys, os, json, shutil, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import textures as T
out, prev = [os.path.abspath(a) for a in sys.argv[sys.argv.index('--')+1:][:2]]; ID = 'nu_blocks'; N = 128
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
def tex(h, kind, seed):      # 128px 매끈한 도장: 픽셀 잡음 없이 부드러운 홈·둥근 나사·번지는 모서리
    rng = np.random.default_rng(seed); c = rgb(h); lum = c.mean()/255; yy, xx = np.mgrid[0:N, 0:N]+.5; S = N/64
    hi = .07 if lum > .6 else .16 if lum > .2 else .5; lo = .30 if lum > .2 else .42
    v = 1.035-.07*yy/N+.008*noise(rng, 40, 40)
    def groove(p, a, b, hor, w=.9*S):      # 홈 한 줄: 가운데 어둡고 아래/오른쪽이 살짝 밝다
        s = (yy if hor else xx)-p; t = xx if hor else yy; m = np.clip(t-a, 0, 1)*np.clip(b-t, 0, 1)
        v[:] *= 1+m*(-lo*np.exp(-(s/w)**2)+hi*np.exp(-((s-1.8*S)/w)**2))
    def rect(x0, y0, x1, y1, up=True, k=1.):      # 판 테두리 (도드라짐 / 들어감)
        sg = 1 if up else -1; e = 1.4*S
        v[:] *= 1+k*sg*(hi*np.exp(-np.abs(yy-y0)/e)*((xx > x0) & (xx < x1))+hi*np.exp(-np.abs(xx-x0)/e)*((yy > y0) & (yy < y1))
                        -lo*.6*np.exp(-np.abs(y1-yy)/e)*((xx > x0) & (xx < x1))-lo*.6*np.exp(-np.abs(x1-xx)/e)*((yy > y0) & (yy < y1)))
    def rivet(x, y, r=1.6*S):      # 둥근 나사: 위왼쪽 밝고 아래오른쪽 어둡다, 바깥 그림자 고리
        dx, dy = (xx-x)/r, (yy-y)/r; q = np.hypot(dx, dy); m = np.clip((1-q)*r, 0, 1)
        v[:] *= (1-m*(.12+.18*(dx+dy)/1.4))*(1-.25*np.exp(-((q-1.1)*r/(.7*S))**2))
    if kind == 'psycho':      # 유니콘·밴시의 사이코 프레임과 같은 칠 (ms_export.py paint 'f'): 가운데가 밝고 가장자리가 부드럽게 어둡다
        d = np.minimum.reduce([xx, yy, N-xx, N-yy]); v = .86+.14*np.clip(d/d.max(), 0, 1)**.8; v *= 1-.1*np.exp(-d/(1.2*S)); return np.clip(c*v[..., None], 0, 255)
    rect(0, 0, N, N)
    mk = np.zeros((N, N))
    if kind == 'armor':
        groove(36*S, 0, 27*S, False); groove(27*S, 0, N, True); groove(22*S, 27*S, N, False); groove(48*S, 0, 27*S, False); groove(12*S, 36*S, 48*S, True)
        for x, y in ((4, 4), (31, 4), (41, 4), (59, 4), (4, 59), (17, 59), (27, 59), (59, 59), (41, 23), (59, 23)): rivet(x*S, y*S)
        for k in range(3): x0, x1, y = 42*S, 56*S, (41+4.5*k)*S; groove(y, x0, x1, True, .8*S)
        rect(28*S, 33*S, 58*S, 37*S, False, .6)      # 가는 정비 해치
        m = np.clip(.8*S-np.abs(yy-15*S), 0, 1)*np.clip(xx-7*S, 0, 1)*np.clip(17*S-xx, 0, 1); m2 = np.clip(.8*S-np.abs(yy-18*S), 0, 1)*np.clip(xx-7*S, 0, 1)*np.clip(13*S-xx, 0, 1); mk = np.maximum(m, m2)
    else:                                    # 방열구: 들어간 틀 안의 둥근 슬릿 5줄
        rect(7*S, 9*S, 57*S, 55*S, False); inner = np.clip(xx-8*S, 0, 1)*np.clip(56*S-xx, 0, 1)*np.clip(yy-10*S, 0, 1)*np.clip(54*S-yy, 0, 1); v *= 1-.18*inner
        for k in range(5):
            y0 = (13+8*k)*S; t = (yy-y0)/(4*S); m = np.clip(yy-y0, 0, 1)*np.clip(y0+4*S-yy, 0, 1)*np.clip(xx-11*S, 0, 1)*np.clip(53*S-xx, 0, 1)
            v *= 1-m*((.55 if lum > .2 else .45)*(1-.5*t)); v *= 1+hi*np.exp(-((yy-y0-4.8*S)/(.8*S))**2)*np.clip(xx-11*S, 0, 1)*np.clip(53*S-xx, 0, 1)
        for x, y in ((3.5, 3.5), (60.5, 3.5), (3.5, 60.5), (60.5, 60.5)): rivet(x*S, y*S)
    img = c*v[..., None]; mc = np.array((176, 52, 58.) if lum > .45 else (200, 204, 210.)); img = img*(1-mk[..., None])+mc*mk[..., None]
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
def mat_tex(kind, core=None):      # 64x64 매끈한 그림: 16칸 좌표로 그리고 4배 초과 표본으로 가장자리를 부드럽게
    R, SS = 64, 4; H = R*SS; V, U = (np.mgrid[0:H, 0:H]+.5)*16/H; rgbA = np.zeros((H, H, 3)); al = np.zeros((H, H))
    def put(m, col): m = m.astype(bool); rgbA[m] = (col[m] if np.ndim(col) == 3 else np.asarray(col, float)); al[m] = 1
    def poly(pts):      # 볼록 다각형 안쪽
        p_ = np.ones((H, H), bool); q_ = np.ones((H, H), bool); n = len(pts)
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[(i+1) % n]; c_ = (x1-x0)*(V-y0)-(y1-y0)*(U-x0); p_ &= c_ >= 0; q_ &= c_ <= 0
        return p_ | q_
    rr = lambda x0, y0, x1, y1, r: np.hypot(np.maximum(np.maximum(x0+r-U, U-(x1-r)), 0), np.maximum(np.maximum(y0+r-V, V-(y1-r)), 0)) <= r      # 둥근 사각형
    sh = lambda col, f: np.clip(np.asarray(col, float)*f[..., None], 0, 255)      # 명암 배율 f 를 곱한 색 면
    def dome(x, y, r, col):      # 둥근 볼트/관절: 구 모양 빛
        dx, dy = (U-x)/r, (V-y)/r; q = dx*dx+dy*dy; put(q <= 1, sh(col, .78+.5*np.clip(np.sqrt(np.clip(1-q, 0, 1))*.6-(dx+dy)*.28, 0, 1)))
    if kind == 'alloy':          # 주괴: 윗면·앞면·옆면, 대각선 반사광
        put(poly([(2, 12.6), (14, 12.6), (12.4, 7.4), (3.6, 7.4)]), sh((150, 164, 184), 1.08-.28*(V-7.4)/5.2+.32*np.exp(-((U*.8+V*.5-12.2)/.7)**2)))
        put(poly([(3.6, 7.4), (12.4, 7.4), (11, 4.6), (5, 4.6)]), sh((206, 220, 238), 1.06-.1*(7.4-V)/2.8+.2*np.exp(-((U-6.5)/1.2)**2)))
        put(poly([(12.4, 7.4), (14, 12.6), (14.6, 12.6), (12.9, 7.4)]) & (U > 12.3), sh((104, 116, 136), 1-.2*(V-7.4)/5.2))
        put((np.abs(V-7.4) < .12) & (U > 3.6) & (U < 12.4), (236, 244, 255))      # 윗모서리 반짝임
        put(rr(6, 9.2, 10, 10.8, .5), sh((128, 142, 162), 1-.15*(V-9.2)))      # 새긴 각인
    elif kind == 'plate':        # 둥근 모서리 장갑판: 빛 받는 경사, 부드러운 홈, 둥근 리벳, 붉은 표식
        b = rr(1.6, 1.6, 14.4, 14.4, 1.3); d = np.minimum.reduce([U-1.6, V-1.6, 14.4-U, 14.4-V])
        f = 1.02-.08*(V-1.6)/12.8+.14*np.exp(-d/.5)*((U+V) < 16)-.22*np.exp(-d/.5)*((U+V) >= 16); put(b, sh((210, 214, 220), f))
        for (x0, y0, x1, y1) in ((8.2, 2.6, 8.6, 8), (2.6, 8, 13.4, 8.4), (6, 8.4, 6.4, 13.4)): put(rr(x0, y0, x1, y1, .2), sh((132, 138, 148), 1+0*U)); put(rr(x0+.15, y0+.15, x1+.35, y1+.35, .2) & ~rr(x0, y0, x1, y1, .2) & b, sh((232, 236, 240), 1+0*U))
        for x, y in ((4, 4), (12, 4), (4, 12), (12, 12)): dome(x, y, .7, (150, 156, 166))
        put(rr(9.2, 10, 12.4, 11, .45), sh((206, 58, 64), 1.08-.2*(V-10)))
        for k in range(3): put(rr(9.4, 3+1.1*k, 12.6, 3.5+1.1*k, .25), sh((96, 102, 112), 1+0*U))      # 방열 슬릿
    elif kind == 'frame':        # 원통 뼈대와 구 관절
        for x0 in (3, 10): put(rr(x0, 1.2, x0+3, 14.8, 1.4), sh((120, 126, 136), .62+.55*np.clip(np.cos((U-x0-1.1)/1.5*1.4), 0, 1)))
        for y0 in (4, 10): put(rr(5.5, y0, 10.5, y0+2, .9), sh((108, 114, 124), .7+.45*np.clip(np.cos((V-y0-.8)/1.0*1.4), 0, 1)))
        put(rr(6.8, 6, 9.2, 10, .6), sh((58, 62, 70), .8+.4*np.clip(np.cos((U-7.7)/1.2*1.4), 0, 1)))
        for x, y in ((4.5, 4), (11.5, 4), (4.5, 12), (11.5, 12)): dome(x, y, 1.45, (186, 192, 202))
    else:                        # 핵융합로: 금속 고리, 냉각 핀, 등급 색으로 빛나는 노심
        r = np.hypot(U-8, V-8); ang = np.arctan2(V-8, U-8); lt = 1-.22*((U-8)+(V-8))/7
        put(r <= 7.2, sh((150, 156, 168), lt*(.8+.35*np.exp(-((r-6.5)/.45)**2))))
        put((r <= 6.1) & (r > 4.3), sh((62, 66, 76), lt*(.85+.3*(np.cos(ang*12) > .6))))      # 냉각 핀 12장
        put((r <= 4.5) & (r > 4.1), sh((196, 202, 212), lt))
        c = np.asarray(core, float); g = np.clip(1-r/4.1, 0, 1); put(r <= 4.1, np.clip(c*(.55+.45*g)[..., None]+255*(g**3*.8)[..., None], 0, 255))
        for k in range(4): x, y = 8+6.7*np.cos(k*np.pi/2+np.pi/4), 8+6.7*np.sin(k*np.pi/2+np.pi/4); dome(x, y, .55, (196, 202, 212))
    w_ = al.reshape(R, SS, R, SS); A = w_.mean((1, 3)); C = (rgbA*al[..., None]).reshape(R, SS, R, SS, 3).sum((1, 3))/np.maximum(w_.sum((1, 3)), 1e-6)[..., None]
    return np.clip(np.dstack([C, A*255]), 0, 255)
RX = [('copper_block', '구리 블록', (232, 122, 72)), ('iron_block', '철 블록', (236, 240, 248)), ('gold_block', '금 블록', (255, 206, 64)), ('diamond', '다이아몬드', (90, 232, 226)), ('netherite_ingot', '네더라이트 주괴', (178, 96, 236))]
MAT = [dict(id='gundarium_alloy', ko='건다리움 합금', en='Gundarium Alloy', img=mat_tex('alloy'), pattern=['IGI', 'GRG', 'IGI'], key=dict(I='minecraft:iron_ingot', G=f'{ID}:gundarium_ingot', R='minecraft:redstone'), count=4),
       dict(id='armor_plate', ko='건다리움 장갑판', en='Gundarium Armor Plate', img=mat_tex('plate'), pattern=['AA', 'AA'], key=dict(A=f'{ID}:gundarium_alloy'), count=3),
       dict(id='movable_frame', ko='무버블 프레임', en='Movable Frame', img=mat_tex('frame'), pattern=[' A ', 'APA', ' A '], key=dict(A=f'{ID}:gundarium_alloy', P='minecraft:piston'), count=1)]
for k, (x, xk, c) in enumerate(RX):
    n = 'I II III IV V'.split()[k]; MAT.append(dict(id=f'reactor_{k+1}', ko=f'미노프스키 핵융합로 Mk.{n}', en=f'Minovsky Fusion Reactor Mk.{n}', img=mat_tex('reactor', c), pattern=['AXA', 'ARA', 'AXA'], key=dict(A=f'{ID}:gundarium_alloy', X='minecraft:'+x, R='minecraft:redstone_block'), count=1, tier=k+1))
os.makedirs(f'{out}/assets/{ID}/textures/item/material'); lm = []
for m in MAT:
    i = m['id']; T.png(f'{out}/assets/{ID}/textures/item/material/{i}.png', m['img']); w(f'assets/{ID}/items/{i}.json', {'model': {'type': 'minecraft:model', 'model': f'{ID}:item/{i}'}}); w(f'assets/{ID}/models/item/{i}.json', {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'{ID}:item/material/{i}'}})
    ko[f'item.{ID}.{i}'] = m['ko']; en[f'item.{ID}.{i}'] = m['en']; lm.append({k: v for k, v in m.items() if k != 'img'})
    w(f'data/{ID}/recipe/{i}.json', {'type': 'minecraft:crafting_shaped', 'category': 'misc', 'pattern': m['pattern'], 'key': m['key'], 'result': {'id': f'{ID}:{i}', 'count': m['count']}})
w(f'data/{ID}/advancement/recipes/materials.json', {'parent': 'minecraft:recipes/root', 'criteria': {'iron': {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'items': ['minecraft:iron_ingot', f'{ID}:gundarium_ingot']}]}}}, 'requirements': [['iron']], 'rewards': {'recipes': [f"{ID}:{m['id']}" for m in MAT]}})
ko[f'itemGroup.{ID}.materials'] = '건담 재료'; en[f'itemGroup.{ID}.materials'] = 'Gundam Materials'; w('nu_blocks.materials.json', {'materials': lm})
import ore; ore.build(w, ko, en, out, ID)      # 건다리움 광물 (광석·원석·주괴, 월드 생성)
import gear; gear.build(w, ko, en, out, ID, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'nu_gundam_resourcepack'))      # 플레이어용 소형 무장
GEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gundarium_mod', 'gen')      # kits.py 가 만든 기체 키트 제작법 (모드가 있을 때만 쓰는 판)
if os.path.isdir(GEN): shutil.copytree(GEN, out, dirs_exist_ok=True)
print('MATS', len(MAT))
w(f'assets/{ID}/lang/ko_kr.json', ko); w(f'assets/{ID}/lang/en_us.json', en); w('nu_blocks.units.json', {'units': lu}); print('UNITS', len(lu))
w('nu_blocks.mixins.json', {'required': True, 'package': 'nu.blocks.mixin', 'compatibilityLevel': 'JAVA_25', 'client': ['GearPoseMixin', 'GearHandsMixin', 'GearCockpitMixin'], 'injectors': {'defaultRequire': 1}})      # 소형 무장을 든 자세 (3인칭 두 팔, 1인칭 양팔)
w('fabric.mod.json', {'schemaVersion': 1, 'id': ID, 'version': '1.3.0', 'name': 'Gundarium Blocks', 'description': '건다리움 장갑 블록과 기체 소환 아이템, 제작 재료, 플레이어용 소형 무장, 전용 크리에이티브 탭 4개, 분리 유닛 조종 키', 'environment': '*', 'entrypoints': {'main': ['nu.blocks.GundariumBlocks'], 'client': ['nu.blocks.UnitKeysClient']}, 'mixins': [{'config': 'nu_blocks.mixins.json', 'environment': 'client'}], 'depends': {'fabricloader': '>=0.20.0', 'minecraft': '~26.3', 'java': '>=25', 'fabric-creative-tab-api-v1': '*', 'fabric-networking-api-v1': '*', 'fabric-key-mapping-api-v1': '*', 'fabric-lifecycle-events-v1': '*'}})
while len(sheet) % 12: sheet.append(np.full((N, N, 3), 60.))
pad = [np.pad(np.clip(a, 0, 255), ((3, 3), (3, 3), (0, 0)), constant_values=60) for a in sheet]; T.png(prev, np.concatenate([np.concatenate(pad[i:i+12], 1) for i in range(0, len(pad), 12)], 0)); print('BLK', len(lst))
