# 외부 기체 팩: 형식, 기본값, 뼈 이름 자동 대응, 설정 검사 (순수 파이썬: GUI 와 가져오기 도구가 함께 쓴다)
# 팩 = mechpacks/<팩 폴더>/pack.json + mechs/<기체 id>/mech.json + 모델(.bbmodel / Blockbench .json / .obj) + 텍스처
# 팩 폴더 대신 같은 구조의 .zip 도 자동 인식한다.
import json, os, re, zipfile, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); PACKS = os.path.join(ROOT, 'mechpacks')
PARTS = ['torso', 'waist', 'head', 'hoodL', 'hoodR', 'uarmL', 'uarmR', 'farmL', 'farmR', 'thighL', 'thighR', 'shinL', 'shinR', 'footL', 'footR', 'shield', 'rifle', 'saber', 'blade', 'bazooka']+['funnel%d' % i for i in range(6)]+['jet', 'wingL', 'wingR']
REQUIRED = ['torso', 'head', 'uarmL', 'uarmR', 'farmL', 'farmR', 'thighL', 'thighR', 'shinL', 'shinR', 'footL', 'footR']
PART_KO = dict(torso='몸통', waist='허리', head='머리', hoodL='왼어깨', hoodR='오른어깨', uarmL='왼위팔', uarmR='오른위팔', farmL='왼아래팔', farmR='오른아래팔', thighL='왼허벅지', thighR='오른허벅지', shinL='왼정강이', shinR='오른정강이', footL='왼발', footR='오른발', shield='방패', rifle='소총', saber='근접무기', blade='근접무기 날', bazooka='중화기', jet='추진 화염', wingL='왼날개', wingR='오른날개', **{f'funnel{i}': f'비행체{i+1}' for i in range(6)})
KINDS = ['beam', 'beam2', 'beam3', 'rapid', 'mega', 'sat', 'mg', 'gat', 'vulcan', 'bz', 'grenade', 'missile', 'fist', 'whip', 'flame', 'funnel', 'melee']
KIND_KO = dict(beam='빔', beam2='빔 2연발', beam3='빔 3연발', rapid='속사 빔', mega='확산 대구경 빔', sat='초대형 포', mg='기관총', gat='개틀링', vulcan='발칸', bz='바주카', grenade='유탄', missile='미사일', fist='강타/돌진', whip='채찍/와이어', flame='화염', funnel='원격 비행체', melee='근접 무기 휘두르기')
SRC = ['rifle', 'hand', 'bazooka', 'chest', 'arm', 'head', 'hood', 'leg', 'back']
TF_KINDS = ['jet', 'pod', 'tank', 'sub', 'beast', 'brute', 'custom']
TF_KO = dict(jet='비행기', pod='비행기(어깨 포드 앞으로)', tank='전차', sub='잠수함', beast='네발짐승', brute='네발짐승(낮은 앞몸)', custom='직접 만든 자세/애니메이션')
MOVE = ['fly', 'swim', 'ground']; GAIT = ['roll', 'gallop']
FRONTS = ['north', 'south', 'east', 'west']
# 뼈 이름 -> 파트 (소문자, 구분자 제거 후 비교). 좌우: 기체 기준 왼쪽 = L
ALIAS = {
 'torso': 'torso chest body upperbody spine 몸통 가슴 상체', 'waist': 'waist hip hips pelvis lowerbody 허리 골반 하체', 'head': 'head helmet 머리 투구',
 'hood': 'shoulder shoulderpad pauldron 어깨', 'uarm': 'upperarm arm uparm bicep 위팔 팔', 'farm': 'forearm lowerarm hand 아래팔 전완 손',
 'thigh': 'thigh upperleg leg 허벅지 다리', 'shin': 'shin lowerleg calf knee 정강이 종아리', 'foot': 'foot feet boot 발',
 'shield': 'shield 방패', 'rifle': 'rifle gun 소총 총', 'saber': 'saber sword melee blade 근접 칼 검', 'bazooka': 'bazooka cannon launcher 바주카 포', 'jet': 'jet flame thruster 화염 추진',
 'wing': 'wing 날개'}
SIDE = [('L', r'(left|_l$|^l_|\.l$|^l(?=[a-z])|(?<=[a-z])l$|왼)'), ('R', r'(right|_r$|^r_|\.r$|^r(?=[a-z])|(?<=[a-z])r$|오른)')]
def guess_part(name):
    n = name.lower(); side = next((s for s, rx in SIDE if re.search(rx, n)), None); key = re.sub(r'left|right|왼|오른|[^a-z0-9가-힣]', '', n)
    m = re.match(r'(funnel|bit|drone|비행체)(\d)', key)
    if m: return f'funnel{min(5, int(m[2]))}'
    best = None
    for part, words in ALIAS.items():
        for w in words.split():
            if key == w or (len(w) > 3 and w in key):
                if best is None or len(w) > best[1]: best = (part, len(w))
    if not best: return None
    p = best[0]
    if p in ('hood', 'uarm', 'farm', 'thigh', 'shin', 'foot', 'wing'): return p+(side or 'L')
    return p
def default_mech(id, model, bones=()):
    return {'id': id, 'ko': id, 'en': id.upper(), 'height': 20.0, 'model': model, 'units_per_meter': 16, 'front': 'north',
            'skeleton': 'custom', 'bones': {b: guess_part(b) for b in bones}, 'joints': {}, 'cockpit': None, 'textures': {},
            'voxel': 0.4, 'melee_stance': False, 'beam_color': 'FF6FC4',
            'weapons': {'1': ['melee', '근접 공격', {}], '2': ['beam', '주무장', {}], '3': ['bz', '중화기', {}], '5': ['vulcan', '보조 기관포', {}]},
            'abilities': {'speed': 1.0, 'boost': 1.0, 'fly': True, 'step': 7.4, 'damage': 1.0},
            'poses': {}, 'animations': {}, 'transform': None, 'combine': None}
def default_pack(name): return {'name': name, 'faction': name, 'author': '', 'license': '', 'format': 1}
# ---------------- 팩 찾기 ----------------
def find_packs(root=PACKS):
    """mechpacks 아래 폴더와 zip 을 모두 찾는다. zip 은 임시 폴더에 풀어 쓴다. [(팩 이름, 폴더)]"""
    out = []
    if not os.path.isdir(root): return out
    for n in sorted(os.listdir(root)):
        p = os.path.join(root, n)
        if os.path.isdir(p) and os.path.exists(os.path.join(p, 'pack.json')): out.append((n, p))
        elif n.lower().endswith('.zip'):
            d = os.path.join(tempfile.gettempdir(), 'mechpack_'+re.sub(r'\W', '_', n[:-4])); shutil.rmtree(d, ignore_errors=True)
            with zipfile.ZipFile(p) as z:
                for m in z.namelist():
                    if m.startswith('/') or '..' in m.split('/'): raise SystemExit(f'zip 안 경로가 잘못됨: {n}: {m}')
                z.extractall(d)
            top = d if os.path.exists(os.path.join(d, 'pack.json')) else next((os.path.join(d, x) for x in os.listdir(d) if os.path.exists(os.path.join(d, x, 'pack.json'))), None)
            if top: out.append((n[:-4], top))
    return out
def load_pack(folder):
    pk = json.load(open(os.path.join(folder, 'pack.json'), encoding='utf8')); mechs = []
    md = os.path.join(folder, 'mechs')
    for n in sorted(os.listdir(md)) if os.path.isdir(md) else []:
        f = os.path.join(md, n, 'mech.json')
        if os.path.exists(f):
            m = {**default_mech(n, ''), **json.load(open(f, encoding='utf8'))}; m['_dir'] = os.path.join(md, n); mechs.append(m)
    return pk, mechs
def save_mech(m):
    d = m['_dir']; os.makedirs(d, exist_ok=True); json.dump({k: v for k, v in m.items() if not k.startswith('_')}, open(os.path.join(d, 'mech.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
def slug(s): return re.sub(r'[^a-z0-9_]', '', s.lower().replace('-', '_').replace(' ', '_'))[:20]
# ---------------- 모델 뼈 목록 (GUI 대응표용) ----------------
def read_bones(path):
    ext = path.lower().rsplit('.', 1)[-1]
    if ext == 'obj':
        return list(dict.fromkeys(l.split(None, 1)[1].strip() for l in open(path, encoding='utf8', errors='replace') if l.startswith(('o ', 'g ')) and len(l.split()) > 1))
    d = json.load(open(path, encoding='utf8'))
    if ext == 'bbmodel':
        out = []
        def walk(n):
            for c in n:
                if isinstance(c, dict): out.append(c['name']); walk(c.get('children', []))
        walk(d.get('outliner', [])); return out
    out = []
    def walk(n):
        for c in n:
            if isinstance(c, dict): out.append(c['name']); walk(c.get('children', []))
    walk(d.get('groups', [])); return out
# ---------------- 설정 검사 (모델 모양 검사는 ms_import.py) ----------------
def anim_names(path):
    """bbmodel 안의 애니메이션 이름들 (소문자)"""
    try:
        if path.lower().endswith('.bbmodel'): return [str(a.get('name', '')).lower() for a in json.load(open(path, encoding='utf8')).get('animations', [])]
    except Exception: pass
    return []
def check_mech(m, all_ids=(), pack_ids=()):
    E, W = [], []
    if not re.fullmatch(r'[a-z][a-z0-9_]{1,23}', m['id']): E.append('id 는 영어 소문자/숫자/_ 2~24자, 첫 글자는 영어')
    if m['id'] in all_ids: E.append(f"id 가 다른 기체와 겹침: {m['id']}")
    if not m.get('ko') or not m.get('en'): E.append('이름(한글/영문)이 비어 있음')
    if '"' in m.get('ko', '')+m.get('en', '') or '\\' in m.get('ko', '')+m.get('en', ''): E.append('이름에 " 나 \\ 는 쓸 수 없음')
    if not (6 <= float(m.get('height', 0)) <= 60): E.append('키는 6~60m')
    mp = os.path.join(m['_dir'], m.get('model') or '')
    if not m.get('model') or not os.path.exists(mp): E.append(f"모델 파일 없음: {m.get('model')}")
    elif mp.lower().rsplit('.', 1)[-1] not in ('bbmodel', 'json', 'obj'): E.append('모델은 .bbmodel / .json / .obj')
    if m.get('front') not in FRONTS: E.append('front 는 north/south/east/west')
    if m.get('skeleton') not in ('custom', 'standard'): E.append('skeleton 은 custom(전용 골격) 또는 standard(공용 골격)')
    parts = set(v for v in m.get('bones', {}).values() if v)
    bad = [v for v in parts if v not in PARTS]
    if bad: E.append(f'모르는 파트 이름: {bad}')
    if mp.lower().endswith('.obj') and not parts: W.append('OBJ 에 뼈 대응이 없어 자동 분할(키에 맞춘 사람형 골격)로 나눔')
    elif m.get('model'):
        miss = [p for p in REQUIRED if p not in parts]
        if miss: W.append('대응되지 않은 필수 파트(그 자리는 비어 보임): '+', '.join(PART_KO[p] for p in miss))
    for s, v in m.get('weapons', {}).items():
        if s not in '12345' or len(s) != 1: E.append(f'무장 칸은 1~5: {s}'); continue
        if not (isinstance(v, list) and len(v) >= 2): E.append(f'무장 {s}: [종류, 이름, {{옵션}}]'); continue
        if v[0] not in KINDS: E.append(f'무장 {s} 종류 모름: {v[0]}')
        if v[0] == 'funnel' and (s != '4' or not any(p.startswith('funnel') for p in parts)): E.append('원격 비행체(funnel)는 4번 칸 + 비행체 파트가 있어야 함')
        if v[0] == 'melee' and s != '1': E.append('근접 무기 휘두르기(melee)는 1번 칸만')
        if len(v) > 2 and v[2].get('src') and v[2]['src'] not in SRC: E.append(f"무장 {s} 발사 위치 모름: {v[2]['src']}")
        if '"' in v[1]: E.append(f'무장 {s} 이름에 " 사용 불가')
    if '1' not in m.get('weapons', {}): W.append('1번 무장이 없으면 핫바 1번이 비어 있음')
    a = m.get('abilities', {})
    for k, lo, hi in (('speed', .2, 3), ('boost', .2, 3), ('step', 1, 20), ('damage', .1, 5)):
        if not lo <= float(a.get(k, 1 if k != 'step' else 7.4)) <= hi: E.append(f'능력 {k} 는 {lo}~{hi}')
    if m.get('skeleton') == 'standard' and (a.get('speed', 1) != 1 or a.get('boost', 1) != 1 or a.get('step', 7.4) != 7.4 or a.get('damage', 1) != 1 or a.get('fly', True) is not True or m.get('cockpit') or m.get('poses')):
        W.append('공용 골격(standard)에서는 능력값·조종석 위치·자세 덮어쓰기가 적용되지 않음 (custom 으로 바꾸면 적용)')
    t = m.get('transform')
    if t:
        if t.get('kind') not in TF_KINDS: E.append(f"변신 종류 모름: {t.get('kind')}")
        if t.get('kind') == 'custom' and not (t.get('pose') or 'transform' in m.get('animations', {}) or 'transform' in m.get('poses', {}) or 'transform' in anim_names(mp)): E.append('custom 변신은 transform 애니메이션 또는 자세(pose)가 필요')
        if t.get('move', 'ground') not in MOVE: E.append('변신 이동 방식은 fly/swim/ground')
        if t.get('gait', 'roll') not in GAIT: E.append('지상 이동 동작은 roll/gallop')
        if '"' in t.get('name', ''): E.append('변신 이름에 " 사용 불가')
    c = m.get('combine')
    if c:
        mem = c.get('members', [])
        if not (2 <= len(mem) <= 5): E.append('합체 구성 기체는 2~5기')
        if len(set(mem)) != len(mem): E.append('합체 구성 기체가 겹침')
        if m['id'] in mem: E.append('합체 기체 자신은 구성 기체가 될 수 없음')
        for x in mem:
            if x not in all_ids and x not in pack_ids: E.append(f'합체 구성 기체 없음: {x}')
        if not (8 <= float(c.get('range', 48)) <= 96): E.append('합체 범위는 8~96블록')
    return E, W
