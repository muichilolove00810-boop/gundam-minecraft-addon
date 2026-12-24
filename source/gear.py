# 플레이어용 소형 무장 (자바 모드 nu_blocks:gear_*): 기체 무기 모델(ms:item/<기체>/<부품>)을 부모로 두고 손에 맞는 크기·방향만 새로 준다
# blocks.py 가 부른다: gear.build(w, ko, en, out, ID, rp)   rp = 리소스팩 폴더 (부모 모델의 크기와 틴트를 읽는다)
import json, os, numpy as np
import textures as T
# 부품: (기체/부품, 덧붙일 이동). hold: 손에서 몸 쪽으로 쥐는 곳 (모델 길이 비율, 0 = 뒤끝). L = 3인칭에서 보이는 길이 (1/16 블록)
GEAR = [
    dict(id='gear_beam_rifle', ko='미니 빔 라이플', en='Mini Beam Rifle', parts=['rx78/rifle'], kind='gun', L=15, hold=.65),
    dict(id='gear_beam_magnum', ko='미니 빔 매그넘', en='Mini Beam Magnum', parts=['unicorn/rifle'], kind='gun', L=17, hold=.65),
    dict(id='gear_bazooka', ko='미니 바주카', en='Mini Bazooka', parts=['rx78/bazooka'], kind='gun', L=19, hold=.5),
    dict(id='gear_beam_saber', ko='빔 사벨', en='Beam Saber', parts=['rx78/saber', 'rx78/blade'], kind='blade', L=20, hold=.08),
    dict(id='gear_heat_hawk', ko='히트 호크', en='Heat Hawk', parts=['zaku2/saber'], kind='blade', L=15, hold=.15),
    dict(id='gear_shield', ko='미니 실드', en='Mini Shield', parts=['rx78/shield'], kind='shield', L=16, hold=.5),
    dict(id='gear_jetpack', ko='미니 제트팩', en='Mini Jetpack', parts=['rx78/jet'], kind='pack', L=12, hold=.5, gui=(25, 135, 0)),
]
RECIPE = {      # A 합금, P 장갑판, F 무버블 프레임, 1~5 핵융합로 Mk.
    'gear_beam_rifle': (['AA1', ' P '], {}), 'gear_beam_magnum': (['AA3', 'PP '], {}), 'gear_bazooka': (['AAA', 'TP '], dict(T='minecraft:tnt')),
    'gear_beam_saber': ([' 1 ', ' A ', ' A '], {}), 'gear_heat_hawk': (['PB', 'PA', ' A'], dict(B='minecraft:blaze_powder')),
    'gear_shield': (['PAP', 'PPP', ' P '], {}), 'gear_jetpack': (['A1A', 'RFR', 'P P'], dict(R='minecraft:firework_rocket')),
}
def rot(r):      # 마인크래프트 표시 회전 (도, XYZ 순)
    x, y, z = np.radians(r); cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]); return X@Y@Z
def bounds(rp, srcs):
    P = []
    for s in srcs:
        m = json.load(open(f'{rp}/assets/ms/models/item/{s}.json', encoding='utf8')); P += [e['from'] for e in m['elements']]+[e['to'] for e in m['elements']]
    P = np.array(P, float); return P.min(0), P.max(0)
def view(lo, hi, r, s, at, hold, ax):      # 모델에서 쥐는 점이 화면 at(1/16 블록)에 오도록 이동 값을 계산 (표시 변환: 8,8,8 둘레로 크기 -> 회전, 그 뒤 이동)
    g = (lo+hi)/2; g[ax] = lo[ax]+(hi[ax]-lo[ax])*hold; t = np.array(at, float)-rot(r)@((g-8)*s)
    return {'rotation': [float(v) for v in r], 'translation': [float(np.clip(v, -80, 80)) for v in t], 'scale': [float(min(4, s))]*3}
# 손 방향 (게임 안에서 후보를 찍어 고름, game_test.py --scene gtest): 3인칭은 팔이 아래로 처져 있어 앞으로 눕힌다. 총구는 모델의 -z 끝
POSE = dict(gun=((0, 0, 0), (0, 0, 0)),      # 총: 3인칭에서는 두 팔을 앞으로 들므로 팔과 나란히
            blade=((25, 0, 0), (-25, 0, 0)), shield=((90, 90, 0), (0, 90, 0)), pack=((80, 0, 0), (0, 0, 0)))
def display(g, lo, hi):
    ext = hi-lo; ax = int(np.argmax(ext)); n = ext[ax]; k = g['kind']; tr, fr = POSE[k]
    fp_at = (3, 1, -2) if k == 'shield' else (2, 3, -3)
    d = {'thirdperson_righthand': view(lo, hi, tr, g['L']/n, (0, 3, 1), g['hold'], ax), 'firstperson_righthand': view(lo, hi, fr, g['L']/n*.9, fp_at, g['hold'], ax),
         'ground': view(lo, hi, (0, 0, 0), g['L']/n*.6, (0, 2, 0), .5, ax), 'head': {'scale': [0, 0, 0]}}
    if g.get('gui') or len(g['parts']) > 1:      # 부모(기체 무기) 모델의 목록 그림 각도를 쓰지 못하는 것만
        d['gui'] = view(lo, hi, g.get('gui', (0, 0, -45)), 15/max(ext), (0, 0, 0), .5, ax); d['fixed'] = view(lo, hi, g.get('gui', (0, 0, -45)), 14/max(ext), (0, 0, 0), .5, ax)
    for a, b in (('thirdperson_righthand', 'thirdperson_lefthand'), ('firstperson_righthand', 'firstperson_lefthand')):
        q = d[a]; d[b] = {'rotation': [q['rotation'][0], -q['rotation'][1], -q['rotation'][2]], 'translation': [-q['translation'][0], q['translation'][1], q['translation'][2]], 'scale': q['scale']}
    return d
def jetpack_tex():      # 갑옷 층 (64x32): 몸통 뒤 (32,20)-(40,32) 에 추진기 등짐, 앞 (20,20)-(28,32) 에 멜빵
    im = np.zeros((32, 64, 4))
    def box(x0, y0, x1, y1, c): im[y0:y1, x0:x1] = [*c, 255]
    box(32, 20, 40, 31, (200, 204, 210)); box(33, 21, 39, 23, (232, 236, 240)); box(32, 27, 34, 32, (70, 74, 82)); box(38, 27, 40, 32, (70, 74, 82))
    box(33, 24, 39, 26, (40, 70, 160)); box(35, 21, 37, 23, (200, 40, 48))
    for x in (21, 26): box(x, 20, x+1, 32, (70, 74, 82))
    box(20, 26, 28, 27, (70, 74, 82)); box(23, 26, 25, 28, (220, 190, 60))
    for x in (28, 40): box(x, 20, x+4, 31, (150, 156, 166))      # 옆면
    box(28, 16, 36, 20, (176, 182, 190))      # 윗면
    return im
def build(w, ko, en, out, ID, rp):
    for g in GEAR:
        i = g['id']; lo, hi = bounds(rp, g['parts']); disp = display(g, lo, hi); ms = []
        for k, s in enumerate(g['parts']):
            tn = json.load(open(f'{rp}/assets/ms/items/{s}.json', encoding='utf8'))['model'].get('tints', [])
            w(f'assets/{ID}/models/item/gear/{i}_{k}.json', {'parent': f'ms:item/{s}', 'display': disp}); ms.append({'type': 'minecraft:model', 'model': f'{ID}:item/gear/{i}_{k}', 'tints': tn})
        w(f'assets/{ID}/items/{i}.json', {'model': ms[0] if len(ms) == 1 else {'type': 'minecraft:composite', 'models': ms}})
        ko[f'item.{ID}.{i}'] = g['ko']; en[f'item.{ID}.{i}'] = g['en']
        pat, key = RECIPE[i]; kk = dict(A=f'{ID}:gundarium_alloy', P=f'{ID}:armor_plate', F=f'{ID}:movable_frame', **{str(n): f'{ID}:reactor_{n}' for n in range(1, 6)}, **key)
        w(f'data/{ID}/recipe/{i}.json', {'type': 'minecraft:crafting_shaped', 'category': 'equipment', 'pattern': pat, 'key': {c: kk[c] for c in set(''.join(pat)) - {' '}}, 'result': {'id': f'{ID}:{i}', 'count': 1}})
    w(f'assets/{ID}/equipment/jetpack.json', {'layers': {'humanoid': [{'texture': f'{ID}:jetpack'}]}})
    p = f'{out}/assets/{ID}/textures/entity/equipment/humanoid/jetpack.png'; os.makedirs(os.path.dirname(p), exist_ok=True); T.png(p, jetpack_tex())
    w(f'data/{ID}/advancement/recipes/gear.json', {'parent': 'minecraft:recipes/root', 'criteria': {'alloy': {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'items': [f'{ID}:gundarium_alloy']}]}}}, 'requirements': [['alloy']], 'rewards': {'recipes': [f"{ID}:{g['id']}" for g in GEAR]}})
    box = lambda a, b, t: {'from': a, 'to': b, 'faces': {f: {'texture': t} for f in ('north', 'south', 'east', 'west', 'up', 'down')}}      # 조종석 조종간 (1인칭에서 두 손이 잡는다)
    R = lambda e: {**e, 'rotation': {'angle': -22.5, 'axis': 'x', 'origin': [8, 8, 8]}}      # 손잡이는 앞으로 기운다
    btn = [R(box([5.9 + 0.9 * n, 12.4, 4.4], [6.6 + 0.9 * n, 13.4, 5], '#s')) for n in range(5)]      # 손가락 끝 아래 버튼 줄 (주 사격, 보조, 무기 선택 앞·뒤, 명령)
    w(f'assets/{ID}/models/item/gear/cockpit_stick.json', {'textures': {'s': 'minecraft:block/light_gray_concrete', 'g': 'minecraft:block/black_concrete', 'd': 'minecraft:block/gray_concrete', 'r': 'minecraft:block/red_concrete', 'y': 'minecraft:block/yellow_concrete', 'particle': 'minecraft:block/black_concrete'},
        'elements': [box([3, 0, 4], [13, 3, 16], '#d'), box([3.5, 3, 12], [12.5, 3.6, 15.5], '#g'),      # 팔걸이 끝 (손잡이 받침)
                     box([6.5, 3, 7], [9.5, 8.5, 10], '#g'),      # 목
                     R(box([5.5, 8, 5], [10.5, 14, 11], '#g')), R(box([5.5, 14, 5.5], [10.5, 15.4, 11], '#s')),      # 손잡이와 손바닥이 덮는 윗면
                     R(box([7, 15.4, 6.2], [9, 16, 8.2], '#y')),      # 엄지 버튼
                     R(box([7.2, 9.4, 4.3], [8.8, 11.6, 5], '#s')),      # 방아쇠
                     R(box([10.5, 12, 7], [11.1, 13.6, 9], '#r')), *btn]})      # 옆 비상 탈출
    w(f'assets/{ID}/items/cockpit_stick.json', {'model': {'type': 'minecraft:model', 'model': f'{ID}:item/gear/cockpit_stick'}})
    ko[f'itemGroup.{ID}.gear'] = '건담 소형 무장'; en[f'itemGroup.{ID}.gear'] = 'Gundam Hand Gear'
    print('GEAR', len(GEAR))
