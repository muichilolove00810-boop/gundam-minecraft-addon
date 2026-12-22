# 예제 기체 팩 생성 (오리지널 디자인): python source/make_sample_pack.py
# mechpacks/sample_terra/ 에 Blockbench(.bbmodel) 4기 + OBJ 1기. 형식 예시이자 가져오기 시스템 시험용
import json, os, zlib, struct, base64, uuid, math, mechpack as MP
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, 'mechpacks', 'sample_terra')
def png(w, h, px):
    raw = b''.join(b'\0'+bytes(px[y*w*4:(y+1)*w*4]) for y in range(h)); ck = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d))
    return b'\x89PNG\r\n\x1a\n'+ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))+ck(b'IDAT', zlib.compress(raw, 9))+ck(b'IEND', b'')
def skin(cols):      # 64x64, 8x8 칸마다 색 + 패널 선
    w = h = 64; px = bytearray(w*h*4)
    for i, c in enumerate(cols):
        r, g, b = (int(c[k:k+2], 16) for k in (0, 2, 4)); cx, cy = (i % 8)*8, (i//8)*8
        for y in range(8):
            for x in range(8):
                edge = x in (0, 7) or y in (0, 7); line = (y == 4 and 1 < x < 6); f = .72 if edge else .86 if line else 1.0 if (x+y) % 5 else .95
                o = ((cy+y)*w+cx+x)*4; px[o:o+4] = bytes([int(r*f), int(g*f), int(b*f), 255])
    return png(w, h, px)
U = lambda: str(uuid.uuid4())
class BB:
    def __init__(s, name, cols): s.name, s.cols, s.el, s.bones, s.order, s.anims = name, cols, [], {}, [], []
    def bone(s, name, origin, parent=None): s.bones[name] = dict(name=name, origin=list(origin), rotation=[0, 0, 0], uuid=U(), children=[], parent=parent); s.order.append(name); return name
    def box(s, bone, a, b, col, rot=None, origin=None):
        c = s.cols.index(col); cx, cy = (c % 8)*8, (c//8)*8; uv = [cx+.5, cy+.5, cx+7.5, cy+7.5]
        e = dict(name=f'{bone}_{len(s.el)}', type='cube', uuid=U(), **{'from': [min(a[i], b[i]) for i in range(3)], 'to': [max(a[i], b[i]) for i in range(3)]}, origin=list(origin or [(a[i]+b[i])/2 for i in range(3)]),
                 rotation=list(rot or [0, 0, 0]), faces={k: {'uv': uv, 'texture': 0} for k in ('north', 'south', 'east', 'west', 'up', 'down')})
        s.el.append(e); s.bones[bone]['children'].append(e['uuid'])
    def locator(s, bone, name, p): e = dict(name=name, type='locator', uuid=U(), position=list(p)); s.el.append(e); s.bones[bone]['children'].append(e['uuid'])
    def anim(s, name, length, keys):      # keys: {뼈: [(시간, (x, y, z)), ...]} (회전, 모델 축)
        s.anims.append(dict(name=name, length=length, loop='loop' if name != 'transform' else 'once', uuid=U(), animators={s.bones[b]['uuid']: dict(name=b, type='bone', keyframes=[dict(channel='rotation', data_points=[dict(x=v[0], y=v[1], z=v[2])], time=t, interpolation='linear', uuid=U()) for t, v in ks]) for b, ks in keys.items()}))
    def save(s, path):
        def node(n):
            b = s.bones[n]; return dict(name=b['name'], origin=b['origin'], rotation=b['rotation'], uuid=b['uuid'], children=b['children']+[node(c) for c in s.order if s.bones[c]['parent'] == n])
        d = dict(meta=dict(format_version='4.10', model_format='free', box_uv=False), name=s.name, resolution=dict(width=64, height=64), elements=s.el,
                 outliner=[node(n) for n in s.order if s.bones[n]['parent'] is None], textures=[dict(name='skin.png', uuid=U(), width=64, height=64, uv_width=64, uv_height=64, source='data:image/png;base64,'+base64.b64encode(skin(s.cols)).decode())], animations=s.anims)
        json.dump(d, open(path, 'w', encoding='utf8'), indent=1)
def humanoid(name, cols, k=1., arm=1., leg=1., wide=1., head='visor', back=None, weapon='rifle'):
    """22m 표준 골격 비율(1칸 = 22/48 m)의 사람형. 앞 = north(-z), 기체 왼쪽 = -x"""
    B = BB(name, cols); w, b, r, d, g = cols[:5]; s = 48/22
    P = lambda x, y, z: [x*s, y*s, z*s]
    hip, kn, an = 12.2*leg, 8.3*leg, 2.0*leg; sh = hip+6.3; el = sh-3.1*arm; hd = el-4.5*arm
    B.bone('waist', P(0, hip+2.7, 0)); B.bone('torso', P(0, hip+2.7, 0)); B.bone('head', P(0, sh+1, 0), 'torso')
    B.box('torso', P(-2.6*wide, hip+2.7, -1.9), P(2.6*wide, sh+1.2, 1.9), w); B.box('torso', P(-1.8*wide, sh-1.4, -2.3), P(1.8*wide, sh+.6, -1.9), b); B.box('torso', P(-.6, sh-2.6, -2.35), P(.6, sh-1.6, -2.0), g)
    B.box('waist', P(-2.2*wide, hip-.6, -1.6), P(2.2*wide, hip+2.7, 1.6), d); B.box('waist', P(-.8, hip-.2, -1.9), P(.8, hip+2.0, -1.5), r)
    if head == 'visor': B.box('head', P(-1.1, sh+1, -1.2), P(1.1, sh+3.1, 1.2), w); B.box('head', P(-.9, sh+1.9, -1.45), P(.9, sh+2.4, -1.15), g); B.box('head', P(-.2, sh+3.1, -.6), P(.2, sh+3.9, .9), r)
    elif head == 'dome': B.box('head', P(-1.3, sh+1, -1.3), P(1.3, sh+2.6, 1.3), b); B.box('head', P(-.9, sh+2.6, -.9), P(.9, sh+3.3, .9), w); B.box('head', P(-1.0, sh+1.6, -1.55), P(1.0, sh+2.1, -1.25), g)
    else: B.box('head', P(-1.0, sh+1, -1.0), P(1.0, sh+2.4, 1.0), w); [B.box('head', P(q*.6, sh+2.0, -.3), P(q*1.6, sh+4.0, .3), r, rot=[0, 0, -q*25], origin=P(q*.6, sh+2.0, 0)) for q in (-1, 1)]; B.box('head', P(-.7, sh+1.5, -1.25), P(.7, sh+1.9, -.95), g)
    for side, q in (('left', -1), ('right', 1)):
        X = lambda x: q*x
        B.bone(f'{side}_shoulder', P(X(3.2*wide), sh, 0), 'torso'); B.box(f'{side}_shoulder', P(X(2.4*wide), sh-1.0, -1.7), P(X(4.6*wide), sh+1.3, 1.7), b); B.box(f'{side}_shoulder', P(X(3.0*wide), sh+1.3, -1.0), P(X(4.4*wide), sh+1.7, 1.0), r)
        B.bone(f'{side}_arm', P(X(3.6*wide), sh, 0), 'torso'); B.box(f'{side}_arm', P(X(3.0*wide), el, -.9), P(X(4.2*wide), sh-.4, .9), d)
        B.bone(f'{side}_forearm', P(X(3.7*wide), el, 0), f'{side}_arm'); B.box(f'{side}_forearm', P(X(2.9*wide), hd+.8, -1.2), P(X(4.5*wide), el, 1.2), w); B.box(f'{side}_forearm', P(X(3.1*wide), hd-.3, -.8), P(X(4.3*wide), hd+.8, .8), d)
        B.bone(f'{side}_thigh', P(X(1.5*wide), hip, 0), 'waist'); B.box(f'{side}_thigh', P(X(.6*wide), kn, -1.3), P(X(2.4*wide), hip, 1.3), d); B.box(f'{side}_thigh', P(X(.5*wide), kn+1.0, -1.5), P(X(2.5*wide), hip-1.0, -1.2), b)
        B.bone(f'{side}_shin', P(X(1.6*wide), kn, 0), f'{side}_thigh'); B.box(f'{side}_shin', P(X(.4*wide), an+.4, -1.6), P(X(2.8*wide), kn+.6, 1.6), w); B.box(f'{side}_shin', P(X(.7*wide), kn-1.8, -2.0), P(X(2.5*wide), kn+.4, -1.6), r)
        B.bone(f'{side}_foot', P(X(1.6*wide), an, 0), f'{side}_shin'); B.box(f'{side}_foot', P(X(.3*wide), 0, -3.0), P(X(2.9*wide), an, 1.8), d); B.box(f'{side}_foot', P(X(.5*wide), .2, -3.3), P(X(2.7*wide), 1.2, -3.0), b)
    hx = 3.7*wide
    if weapon == 'rifle': B.bone('rifle', P(hx, hd+.2, 0), 'right_forearm'); B.box('rifle', P(hx-.35, hd-6.4, -.4), P(hx+.35, hd+.6, .4), d); B.box('rifle', P(hx-.55, hd-2.5, -.8), P(hx+.55, hd+.3, .8), b); B.box('rifle', P(hx-.2, hd-8.0, -.2), P(hx+.2, hd-6.4, .2), g)
    if weapon == 'drill': B.bone('sword', P(hx, hd+.2, 0), 'right_forearm'); [B.box('sword', P(hx-1.0+i*.25, hd-1.0-i*1.6, -1.0+i*.25), P(hx+1.0-i*.25, hd+.4-i*1.6, 1.0-i*.25), (r, d)[i % 2]) for i in range(4)]
    if back == 'wings':
        for side, q in (('left', -1), ('right', 1)): B.bone(f'{side}_wing', P(q*1.2, sh-.5, 2.0), 'torso'); B.box(f'{side}_wing', P(q*1.2, sh-1.5, 1.9), P(q*8.5, sh+.3, 2.5), r, rot=[0, 0, q*-18], origin=P(q*1.2, sh-.5, 2.2)); B.box(f'{side}_wing', P(q*1.4, sh-3.0, 2.0), P(q*6.0, sh-1.5, 2.4), w, rot=[0, 0, q*-8], origin=P(q*1.2, sh-.5, 2.2))
    if back == 'pack': B.box('torso', P(-2.0, hip+3.5, 1.9), P(2.0, sh+.5, 3.6), b); [B.box('torso', P(q*1.6-.6, hip+2.6, 2.3), P(q*1.6+.6, hip+3.5, 3.2), d) for q in (-1, 1)]
    if back == 'drill': B.box('torso', P(-1.4, hip+4.0, 1.9), P(1.4, sh+2.5, 3.2), r); B.box('torso', P(-.6, sh+2.5, 2.1), P(.6, sh+4.5, 3.0), d)
    B.locator('torso', 'cockpit', P(0, sh+.4, -.5))
    walk = {'left_thigh': [(0, (25, 0, 0)), (.5, (-25, 0, 0)), (1, (25, 0, 0))], 'right_thigh': [(0, (-25, 0, 0)), (.5, (25, 0, 0)), (1, (-25, 0, 0))],
            'left_shin': [(0, (-5, 0, 0)), (.25, (-45, 0, 0)), (.5, (-5, 0, 0)), (1, (-5, 0, 0))], 'right_shin': [(0, (-5, 0, 0)), (.5, (-5, 0, 0)), (.75, (-45, 0, 0)), (1, (-5, 0, 0))],
            'left_arm': [(0, (-20, 0, 0)), (.5, (20, 0, 0)), (1, (-20, 0, 0))], 'right_arm': [(0, (20, 0, 0)), (.5, (-20, 0, 0)), (1, (20, 0, 0))]}
    B.anim('walk', 1.0, walk); return B
def write_mech(B, id, cfg):
    d = os.path.join(OUT, 'mechs', id); os.makedirs(d, exist_ok=True); B.save(os.path.join(d, f'{id}.bbmodel'))
    json.dump({'id': id, 'model': f'{id}.bbmodel', **cfg}, open(os.path.join(d, 'mech.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
def main():
    os.makedirs(OUT, exist_ok=True)
    json.dump({'name': 'sample_terra', 'faction': '테라 구조대', 'author': '예제', 'license': '자유 사용 (예제)', 'format': 1}, open(os.path.join(OUT, 'pack.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    bones = lambda B: {n: None for n in B.order}
    # 1) 디거: 굴착 담당. 전용 골격, 드릴 팔
    B = humanoid('digger', ['E8B830', '3A3A40', 'E05A2A', '26262C', '7AF0FF', 'D8D8D0'], wide=1.15, head='dome', back='drill', weapon='drill', arm=1.05)
    B.anim('attack', .6, {'right_arm': [(0, (100, 0, 0)), (.3, (60, 0, 0)), (.6, (100, 0, 0))], 'right_forearm': [(0, (20, 0, 0)), (.3, (0, 0, 0)), (.6, (20, 0, 0))]})
    write_mech(B, 'tr_digger', {'ko': '테라 디거', 'en': 'TR-1 DIGGER', 'height': 15.0, 'skeleton': 'custom', 'bones': {n: MP.guess_part(n) for n in B.order}, 'beam_color': 'FFB040', 'melee_stance': True,
        'weapons': {'1': ['melee', '굴착 드릴', {}], '2': ['mg', '리벳 기관총', {}], '3': ['grenade', '발파 장약', {'src': 'hand'}], '5': ['vulcan', '파편 기관포', {}]},
        'abilities': {'speed': .9, 'boost': .9, 'fly': True, 'step': 8.5, 'damage': 1.2}})
    # 2) 하울러: 운반 담당. 공용 골격(standard) 시험
    B = humanoid('hauler', ['3A6AC8', 'E8E8F0', 'F0C030', '20283A', '8AF0A0', 'A0A8B0'], wide=1.3, leg=.95, head='visor', back='pack')
    write_mech(B, 'tr_hauler', {'ko': '테라 하울러', 'en': 'TR-2 HAULER', 'height': 16.0, 'skeleton': 'standard', 'bones': {n: MP.guess_part(n) for n in B.order}, 'beam_color': '60C0FF',
        'weapons': {'1': ['fist', '화물 강타', {}], '2': ['beam', '견인 빔', {}], '3': ['missile', '구조 신호탄', {'src': 'back'}], '5': ['vulcan', '경고 사격', {}]}})
    # 3) 플라이어: 정찰 담당. 직접 만든 변신(transform 애니메이션 -> 비행 형태)
    B = humanoid('flyer', ['D83A3A', 'F4F4F4', '2A2A3A', '3A3A44', 'FFE060', '8890A0'], arm=.95, leg=1.05, head='horns', back='wings')
    tf = {'left_thigh': [(0, (0, 0, 0)), (1, (-10, 0, 0))], 'right_thigh': [(0, (0, 0, 0)), (1, (-10, 0, 0))], 'left_shin': [(0, (0, 0, 0)), (1, (-5, 0, 0))], 'right_shin': [(0, (0, 0, 0)), (1, (-5, 0, 0))],
          'left_foot': [(0, (0, 0, 0)), (1, (-70, 0, 0))], 'right_foot': [(0, (0, 0, 0)), (1, (-70, 0, 0))], 'left_arm': [(0, (0, 0, 0)), (.5, (0, 0, 40)), (1, (-15, 0, 8))], 'right_arm': [(0, (0, 0, 0)), (.5, (0, 0, -40)), (1, (-15, 0, -8))],
          'left_wing': [(0, (0, 0, 0)), (.6, (0, 0, -30)), (1, (60, 0, 0))], 'right_wing': [(0, (0, 0, 0)), (.6, (0, 0, 30)), (1, (60, 0, 0))], 'head': [(0, (0, 0, 0)), (1, (70, 0, 0))]}
    B.anim('transform', 1.0, tf)
    write_mech(B, 'tr_flyer', {'ko': '테라 플라이어', 'en': 'TR-3 FLYER', 'height': 14.0, 'skeleton': 'custom', 'bones': {n: MP.guess_part(n) for n in B.order}, 'beam_color': 'FF5050',
        'weapons': {'1': ['melee', '날개 칼날', {}], '2': ['rapid', '속사 빔', {}], '3': ['missile', '정찰 미사일', {'src': 'back'}], '5': ['vulcan', '기수 발칸', {}]},
        'transform': {'kind': 'custom', 'name': '제트기', 'move': 'fly', 'body': [1.5, 82], 'speed': [2.0, 1.1]}, 'abilities': {'speed': 1.1, 'boost': 1.2, 'fly': True, 'step': 7.4, 'damage': 1.0}})
    # 4) 그랜드 테라: 세 기체의 합체 형태. 전용 골격, 조종석은 가슴, 능력값 조정
    B = humanoid('grand', ['E8B830', '3A6AC8', 'D83A3A', '26262C', '7AF0FF', 'F4F4F4'], wide=1.25, arm=1.08, head='horns', back='wings', weapon='rifle')
    B.box('torso', [-2.4*48/22, 19*48/22, -2.5*48/22], [2.4*48/22, 20.4*48/22, -2.2*48/22], 'D83A3A')
    write_mech(B, 'tr_grand', {'ko': '그랜드 테라', 'en': 'TR-X GRAND TERRA', 'height': 30.0, 'skeleton': 'custom', 'bones': {n: MP.guess_part(n) for n in B.order}, 'beam_color': 'FFE060',
        'weapons': {'1': ['melee', '대지 가르기', {}], '2': ['beam3', '삼중 빔', {}], '3': ['mega', '테라 블래스터', {'src': 'chest'}], '5': ['gat', '어깨 개틀링', {'src': 'hood'}]},
        'abilities': {'speed': .85, 'boost': .9, 'fly': True, 'step': 9.0, 'damage': 1.6}, 'combine': {'members': ['tr_digger', 'tr_hauler', 'tr_flyer'], 'range': 48, 'name': '그랜드 테라'}})
    # 5) OBJ 복셀 기체: 뼈 없이 한 덩어리 -> 자동 분할. 상자로 만든 OBJ + MTL 색
    d = os.path.join(OUT, 'mechs', 'ob_bastion'); os.makedirs(d, exist_ok=True); V, F, out = [], [], ['mtllib bastion.mtl', 'o bastion']
    def cube(a, b, m):
        i = len(V)+1; V.extend([(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); out.append(f'usemtl {m}')
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): out.append('f '+' '.join(str(i+k) for k in f))
    s = 1.0
    for q in (-1, 1):
        cube((q*.6, 0, -1.6), (q*2.6, 1.6, 1.4), 'dark'); cube((q*.7, 1.6, -1.0), (q*2.5, 8.2, 1.0), 'armor'); cube((q*.9, 4.0, -1.3), (q*2.3, 6.5, -1.0), 'accent')
        cube((q*.8, 8.2, -.9), (q*2.4, 12.4, .9), 'dark'); cube((q*2.8, 13.5, -1.0), (q*4.4, 18.6, 1.0), 'armor'); cube((q*3.0, 9.6, -.9), (q*4.3, 13.5, .9), 'dark')
        cube((q*2.6, 17.8, -1.8), (q*5.2, 20.4, 1.8), 'accent'); cube((q*3.2, 8.4, -1.0), (q*4.1, 9.6, 1.0), 'armor')
    cube((-2.4, 11.6, -1.6), (2.4, 14.9, 1.6), 'dark'); cube((-3.0, 14.9, -2.2), (3.0, 19.4, 2.0), 'armor'); cube((-1.6, 16.0, -2.5), (1.6, 18.4, -2.2), 'glow')
    cube((-1.0, 19.4, -1.1), (1.0, 21.4, 1.1), 'armor'); cube((-.8, 20.1, -1.3), (.8, 20.6, -1.1), 'glow'); cube((-2.2, 15.6, 2.0), (2.2, 19.8, 3.6), 'dark')
    for v in V: out.insert(2, 'v %.3f %.3f %.3f' % v)
    vs = [l for l in out if l.startswith('v ')]; rest = [l for l in out if not l.startswith('v ')]
    open(os.path.join(d, 'bastion.obj'), 'w').write('\n'.join(rest[:2]+[f'v {x:.3f} {y:.3f} {z:.3f}' for x, y, z in V]+rest[2:])+'\n')
    open(os.path.join(d, 'bastion.mtl'), 'w').write('newmtl armor\nKd 0.55 0.6 0.5\nnewmtl dark\nKd 0.18 0.2 0.2\nnewmtl accent\nKd 0.85 0.45 0.12\nnewmtl glow\nKd 0.4 1.0 0.7\n')
    json.dump({'id': 'ob_bastion', 'ko': '바스티온', 'en': 'OB-1 BASTION', 'model': 'bastion.obj', 'units_per_meter': 1, 'height': 21.0, 'skeleton': 'custom', 'voxel': .45, 'bones': {'bastion': None}, 'beam_color': '60FFB0',
               'weapons': {'1': ['fist', '방벽 강타', {}], '2': ['mg', '포탑 기관총', {}], '3': ['bz', '방벽 포', {'src': 'chest'}], '5': ['vulcan', '근접 방어포', {}]}, 'abilities': {'speed': .8, 'boost': .8, 'fly': False, 'step': 7.4, 'damage': 1.3}},
              open(os.path.join(d, 'mech.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('sample pack ->', OUT)
main()
