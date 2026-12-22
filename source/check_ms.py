# 공용 엔진(오리지널 + 원작 기체) 정적 점검, 게임 실행 없음: python source/check_ms.py
import re, json, sys, os, glob
from pathlib import Path
from collections import Counter
P = Path(__file__).resolve().parent.parent; D = P/'nu_gundam_datapack'; R = P/'nu_gundam_resourcepack'; A = R/'assets/ms'; HERE = Path(__file__).parent; bad = []
sys.path.insert(0, str(HERE)); import classes as CLX
CL = CLX.order(str(HERE/'meta_orig')); FAC = list(CLX.BUILTIN)+sorted(p.stem for p in (HERE/'meta_orig').glob('x_*.json'))
units = {}
for k in FAC:
    for u in json.loads((HERE/f'meta_orig/{k}.json').read_text('utf8')).values():
        if u['id'] in units: bad.append(f"id 중복 {u['id']}")
        units[u['id']] = u
    n = sum(u['uni'] == k for u in units.values())
    want = (HERE/f'units/{k}.py').read_text('utf8').count('\n@'+('ship(' if k == 'sh' else 'unit(')) if not k.startswith('x_') else n      # 설계 파일의 기체가 모두 들어갔는지
    if n != want: bad.append(f'{k}: {n}기 (설계 {want}기)')
forms = {k: u for f in sorted((HERE/'meta_orig').glob('_forms_*.json')) for k, u in json.loads(f.read_text('utf8')).items()}      # 모습이 바뀌는 변신
for k, u in forms.items():
    if u['form_of'] not in units or units[u['form_of']]['cls'] != u['cls']: bad.append(f'{k} 원래 기체')
nf = len(re.findall(r'\n(?:@form\(|    U_ = mod\(.uc.\); destroy\()', (HERE/'units/forms.py').read_text('utf8')))      # 디스트로이는 단계 함수가 만든다
if len(forms) != nf: bad.append(f'형태 {len(forms)}개 (설계 {nf}개)')
mates = set(forms)|{u['form_of'] for u in forms.values()}
for key in ('ko', 'en'):
    for x, n in Counter(u[key] for u in units.values()).items():
        if n > 1: bad.append(f'이름 중복 {x}')
items = {p.relative_to(A/'items').as_posix()[:-5] for p in (A/'items').rglob('*.json')}; models = {p.relative_to(A/'models/item').as_posix()[:-5] for p in (A/'models/item').rglob('*.json')}; tex = {p.stem for p in (A/'textures/item').glob('*.png')}
for d in {i.split('/')[0] for i in items if '/' in i}-set(units)-set(forms)-{'kit'}-{x[0] if isinstance(x, list) else x for u in forms.values() for x in u.get('stages', [])}: bad.append(f'목록에 없는 기체 자산 {d}')
src = (HERE/'transform.py').read_text('utf8').split('TF = ')[1].split('NAME =')[0]      # numpy 없이 읽으려고 글자에서 뽑는다
tf = {w for q in re.findall(r"'([^']+)'", src) for w in q.split()}-set(re.findall(r'(\w+)=', (HERE/'transform.py').read_text('utf8').split('NAME = dict(')[1].split('\n')[0]))
for x in tf-set(units): bad.append(f'변신 목록에 없는 기체 {x}')
tf |= {i for i, u in units.items() if u.get('tf')}
for c in [u for u in units.values() if u.get('combo', {}).get('role') == 'combined']:
    for f in ('try', 'tick', 'fly', 'join', 'join2', 'split', 'split_tick', 'split_go', 'split2'):
        if not (D/f"data/ms/function/combo/{c['id']}/{f}.mcfunction").exists(): bad.append(f"합체 함수 없음 {c['id']}/{f}")

nsnd = json.loads((R/'assets/nu/sounds.json').read_text())
for t in ('load', 'tick'):
    v = json.loads((D/f'data/minecraft/tags/function/{t}.json').read_text())['values']; want = [f'{n}:{t}' for n in ['nu', 'sz']+CL]+(['ms:load'] if t == 'load' else ['ms:tick'])
    if v != want: bad.append(f'{t} 태그 {v}')
allf = {}
for n in CL+['ms', 'nu', 'sz']:
    F = D/f'data/{n}/function'
    for p in F.rglob('*.mcfunction'): allf[f'{n}:'+p.relative_to(F).as_posix()[:-11]] = p.read_text('utf8')
def item_ok(at, x):
    ns, n = x.split(':', 1)
    if '$(' in n:      # 매크로: 그 등급의 모든 기체에 있어야 한다
        cls = at.split(':')[0]
        for u in [*units.values(), *forms.values()]:
            if u['cls'] != cls: continue
            m = n.replace('$(m)', u['id'])
            if '$(' not in m and m not in items: bad.append(f'{at} 없는 아이템 {m}')
    elif ns == 'ms':
        if n not in items: bad.append(f'{at} 없는 아이템 {x}')
    elif ns in ('nu', 'sz') and not (R/f'assets/{ns}/items/{n}.json').exists(): bad.append(f'{at} 없는 아이템 {x}')
ncmd = 0
for n in CL+['ms']:
    fs = {k: t for k, t in allf.items() if k.startswith(n+':')}; us = [u['id'] for u in [*units.values(), *forms.values()] if u['cls'] == n]
    objs = set(re.findall(r'scoreboard objectives add (\S+)', fs.get(f'{n}:load', ''))); base = D/f'data/{n}'
    preds = {p.stem for p in (base/'predicate').glob('*')} if (base/'predicate').is_dir() else set(); tags = {p.stem for p in (base/'tags').rglob('*.json')} if (base/'tags').is_dir() else set()
    if n != 'ms' and not us: bad.append(f'{n}: 기체 없음')
    for name, t in fs.items():
        mac = False
        for i, l in enumerate(t.splitlines(), 1):
            at = f'{name}:{i}'; ncmd += 1
            if re.search(r'\{[^}"]*:\.\df\}', l): bad.append(f'{at} 숫자가 채워지지 않음 {l[-40:]}')      # 생성기에서 f 문자열 표시가 빠진 경우
            if '$(' in l:
                mac = True
                if l[0] != '$': bad.append(f'{at} 매크로 줄에 $ 없음')
            elif l.startswith('$'): bad.append(f'{at} 변수 없는 매크로 줄')
            if len(l) > 2000000: bad.append(f'{at} 너무 긴 줄')
            s = re.sub(r'"(?:\\.|[^"\\])*"', '""', l)
            for a, b in ('()', '[]', '{}'):
                if s.count(a) != s.count(b): bad.append(f'{at} 괄호 {a}{b}')
            if s.count('"') % 2: bad.append(f'{at} 따옴표')
            if re.search(r'\b(nan|inf|None)\b', s): bad.append(f'{at} 잘못된 값: {l[:90]}')
            for x in re.findall(r'\bfunction ([a-z]+:[\w/$()]+)(.*)', l):
                f, rest = x; tg = [f.replace('$(m)', u) for u in us] if '$(m)' in f else [f]
                for g in tg:
                    if '$(' in g: continue
                    if f.endswith(('$(m)/change', '$(m)/rekit')) and g.split('/')[1] not in mates: continue      # nu_fm 태그가 있는 기체만 부른다
                    if re.search(r'\$\(m\)/(st\d+|scr_ntd|aw)$', f) and not any(u.get('stages') and g.split('/')[1] in ((k_,) if f.endswith(('ntd', 'aw')) else (k_, u['form_of'])) for k_, u in forms.items()): continue      # nu_stg, nu_ntd 태그가 있는 기체만
                    if g not in allf: bad.append(f'{at} 없는 함수 {g}'); continue
                    need = set(re.findall(r'\$\((\w+)\)', allf[g])); rest_ = rest.strip()
                    if need and not (rest_.startswith('with ') or rest_.startswith('{')) and 'suggest_command' not in l: bad.append(f'{at} 인자 없이 매크로 호출 {g} {need}')
                    if rest_.startswith('{') and not need <= set(re.findall(r'(\w+):', rest_)): bad.append(f'{at} 인자 부족 {g} {need}')
            if n != 'ms':
                for x in re.findall(rf'scoreboard players (?:set|add|remove|get|operation) \S+ ({n}_\w+)', l)+re.findall(rf'score \S+ ({n}_\w+)', l)+re.findall(rf'[<=] \S+ ({n}_\w+)', l):
                    if x not in objs: bad.append(f'{at} 없는 점수판 {x}')
                for x in re.findall(rf'predicate={n}:(\w+)', l):
                    if x not in preds: bad.append(f'{at} predicate {x}')
                for x in re.findall(rf'#{n}:(\w+)', l):
                    if x not in tags: bad.append(f'{at} tag {x}')
                o = [c for c in CL+['nu', 'sz'] if c != n]
                for x in re.findall(r'(?<!playsound )(?<![\w.])(%s)[_:]([\w/]*)' % '|'.join(o), l):
                    if x[0] == 'nu' and x[1].startswith('misc/'): continue      # 화면 덮개 그림은 공용
                    if x[0] == 'nu' and f'assets/nu' and (R/f'assets/nu/items/{x[1]}.json').exists(): continue
                    bad.append(f'{at} 이름공간 섞임 {x}')
            for x in re.findall(r'item_model\\?"?[:=]\s*\\?"([a-z]+:[^"\\]+)', l)+re.findall(r'item_model" set value "([^"]+)', l): item_ok(at, x)
            for x in re.findall(r'playsound nu:(\S+)', l):
                if x not in nsnd: bad.append(f'{at} 없는 소리 {x}')
    parts = {'fire', 'hud', 'kit', 'kit_shield', 'mark', 'spawn', 'title', *('scr_'+w for w in ('none', 'saber', 'rifle', 'bazooka', 'funnel', 'vulcan'))}
    for u in us:
        miss = [q for q in parts if f'{n}:m/{u}/{q}' not in allf]
        if miss: bad.append(f'{u} 함수 빠짐 {miss}')
        if (u in tf) != ('tf/start' in allf.get(f'{n}:m/{u}/fire', '')) or (u in tf) != (f'{n}_tf,{n}_tf_' in allf.get(f'{n}:m/{u}/spawn', '')): bad.append(f'{u} 변신 연결')
        if (u in mates) != ('form/start' in allf.get(f'{n}:m/{u}/fire', '')) or (u in mates) != (f'{n}:m/{u}/change' in allf): bad.append(f'{u} 형태 변신 연결')
        if u in forms: continue
        if f'ms:summon/{u}' not in allf: bad.append(f'{u} 소환 함수 없음')
        elif f'{n}:summon {{m:"{u}"}}' not in allf[f'ms:summon/{u}']: bad.append(f'{u} 소환 함수 내용')
        if allf.get(f"ms:list_{units[u]['uni']}", '').count(f'/function ms:summon/{u}"') != 1: bad.append(f'{u} 목록에 없음')
def refs(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == 'model' and isinstance(v, str): yield v
            else: yield from refs(v)
    elif isinstance(o, list):
        for v in o: yield from refs(v)
for p in (A/'items').rglob('*.json'):
    for x in refs(json.loads(p.read_text('utf8'))):
        if x.startswith('ms:item/') and x[8:] not in models: bad.append(f'{p.stem} 없는 모델 {x}')
faces = 0
for p in (A/'models/item').rglob('*.json'):
    m = json.loads(p.read_text()); nm = p.relative_to(A/'models/item').as_posix()
    for v in m.get('textures', {}).values():
        ns, x = v.split(':') if ':' in v else ('minecraft', v)
        if not (R/f'assets/{ns}/textures/{x}.png').exists(): bad.append(f'{nm} 텍스처 {v}')
    for e in m.get('elements', []):
        if min(e['from']+e['to']) < -16 or max(e['from']+e['to']) > 32: bad.append(f'{nm} 범위 초과')
        if sum(a >= b for a, b in zip(e['from'], e['to'])) > 1: bad.append(f'{nm} 크기 0')
        for f in e['faces'].values():
            faces += 1
            if min(f['uv']) < 0 or max(f['uv']) > 16: bad.append(f'{nm} uv')
            if f['texture'][1:] not in m['textures']: bad.append(f'{nm} 텍스처 변수 {f["texture"]}')
for r in (D, R):
    for p in r.rglob('*'):
        if re.search(r'[^a-z0-9_.-]', p.name): bad.append(f'파일명 {p.name}')
    for p in [*r.rglob('*.json'), r/'pack.mcmeta']:
        try: json.loads(p.read_text('utf8'))
        except Exception as e: bad.append(f'json {p}: {e}')
print('변신', len(tf), '+ 모습', len(forms), end=' / ')
print('기체', len(units), dict(Counter(u['cls'] for u in units.values())), '/ 함수', sum(k.split(':')[0] in CL+['ms'] for k in allf), '/ 명령', ncmd, '/ 아이템', len(items), '/ 면', faces)
for f in glob.glob(f'{HERE}/../nu_gundam_datapack/data/*/function/pilot/*.mcfunction'):      # 조종석 화면 덮개 그림
    for n_, t_ in set(re.findall(r'camera_overlay:"(\w+):([\w/]+)"', open(f, encoding='utf8').read())):
        if not os.path.exists(f'{HERE}/../nu_gundam_resourcepack/assets/{n_}/textures/{t_}.png'): bad.append(f'{f}:0 덮개 그림 없음 {n_}:{t_}')
c = Counter(re.sub(r':\d+ ', ' ', b) for b in bad); print('오류', len(bad)); print('\n'.join(f'{n}x {b}' for b, n in c.most_common(40))); sys.exit(bool(bad))
