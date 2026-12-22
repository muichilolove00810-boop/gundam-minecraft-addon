# 정적 점검 (게임 실행 없음): python source/check.py [26.3.jar 경로]
import re, json, sys, zipfile
from pathlib import Path
import subprocess, os
NS = os.environ.get('NS')
if not NS:      # 기체별로 한 번씩
    r = [subprocess.run([sys.executable, __file__, *sys.argv[1:]], env={**os.environ, 'NS': n, 'PYTHONIOENCODING': 'utf8'}).returncode for n in ('nu', 'sz')]; r.append(subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check_ms.py')], env={**os.environ, 'PYTHONIOENCODING': 'utf8'}).returncode); sys.exit(any(r))
print('==', NS)
P = Path(__file__).resolve().parent.parent; D = P/'nu_gundam_datapack'; R = P/'nu_gundam_resourcepack'; bad = []
F = D/f'data/{NS}/function'; fs = {str(p.relative_to(F)).replace('\\', '/')[:-11]: p.read_text('utf8') for p in F.rglob('*.mcfunction')}
for p in [*D.rglob('*.json'), *R.rglob('*.json'), D/'pack.mcmeta', R/'pack.mcmeta']:
    try: json.loads(p.read_text('utf8'))
    except Exception as e: bad.append(f'json {p}: {e}')
objs = set(re.findall(r'scoreboard objectives add (\S+)', fs['load'])); preds = {p.stem for p in (D/f'data/{NS}/predicate').glob('*')}
tags = {p.stem for p in (D/f'data/{NS}/tags').rglob('*.json')}; items = {p.stem for p in (R/f'assets/{NS}/items').glob('*')}
nsnd = json.loads((R/'assets/nu/sounds.json').read_text()); 
for t in ('load', 'tick'):
    v = json.loads((D/f'data/minecraft/tags/function/{t}.json').read_text())['values']
    if v.count(f'{NS}:{t}') != 1: bad.append(f'{t} 태그에 {NS} 가 한 번이 아님: {v}')
used = set(); snd = set(); part = set(); attr = set(); eff = set(); types = set()
for n, t in fs.items():
    for i, l in enumerate(t.splitlines(), 1):
        at = f'{n}:{i}'
        s = re.sub(r'"(?:\\.|[^"\\])*"', '""', l)
        for a, b in ('()', '[]', '{}'):
            if s.count(a) != s.count(b): bad.append(f'{at} 괄호 {a}{b}')
        if l.count('"') % 2: bad.append(f'{at} 따옴표')
        for x in re.findall(rf'function {NS}:([\w/]+)', l):
            used.add(x)
            if x not in fs: bad.append(f'{at} 없는 함수 {x}')
        for x in re.findall(r'scoreboard players (?:set|add|remove|get|operation) \S+ ((?:nu|sz)_\w+)', l)+re.findall(r'score \S+ ((?:nu|sz)_\w+)', l)+re.findall(r'[<=] \S+ ((?:nu|sz)_\w+)', l):
            if x not in objs: bad.append(f'{at} 없는 점수판 {x}')
        for x in re.findall(rf'predicate={NS}:(\w+)', l):
            if x not in preds: bad.append(f'{at} predicate {x}')
        for x in re.findall(rf'#{NS}:(\w+)', l):
            if x not in tags: bad.append(f'{at} tag {x}')
        for x in re.findall(rf'item_model"?[:=]"{NS}:(\w+)"', l):
            if x not in items: bad.append(f'{at} item_model {x}')
        if NS != 'nu' and re.search(r'(?<!playsound )\bnu(?!:misc/)[:_]', l): bad.append(f'{at} 이름공간 섞임: {l[:80]}')
        for x in re.findall(r'playsound nu:(\S+)', l):
            if x not in nsnd: bad.append(f'{at} 없는 소리 {x}')
        snd |= set(re.findall(r'playsound minecraft:(\S+)', l)); part |= set(re.findall(r'particle minecraft:(\w+)', l))
        attr |= set(re.findall(r'attribute @s minecraft:(\w+)', l)); eff |= set(re.findall(r'effect (?:give|clear) @s minecraft:(\w+)', l))
        types |= set(re.findall(r'type=!?(?:minecraft:)?([a-z]\w+)', l))
        if len(l) > 2000000: bad.append(at+' 너무 긴 줄')
for p in [*D.rglob('*'), *R.rglob('*')]:
    if re.search(r'[^a-z0-9_.-]', p.name): bad.append(f'파일명은 소문자만 가능: {p.name}')
for n, t in fs.items():
    for x in re.findall(r'"((?:nu|sz|minecraft):[^"]*)"', t):
        if re.search(r'[^a-z0-9_./:-]', x): bad.append(f'{n} 잘못된 식별자 {x}')
faces = 0
for p in (R/f'assets/{NS}/models/item').glob('*.json'):
    m = json.loads(p.read_text())
    for e in m['elements']:
        if min(e['from']+e['to']) < -16 or max(e['from']+e['to']) > 32: bad.append(f'{p.stem} 범위 초과')
        if sum(a >= b for a, b in zip(e['from'], e['to'])) > 1: bad.append(f'{p.stem} 크기 0')
        for k, f in e['faces'].items():
            faces += 1
            if min(f['uv']) < 0 or max(f['uv']) > 16: bad.append(f'{p.stem} uv')
            if not (R/f"assets/{NS}/textures/item/{f['texture'][1:]}.png").exists(): bad.append(f'{p.stem} 텍스처')
if len(sys.argv) > 1:
    z = zipfile.ZipFile(sys.argv[1]); names = set(z.namelist()); lang = json.loads(z.read('assets/minecraft/lang/en_us.json'))
    for x in part:
        if f'assets/minecraft/particles/{x}.json' not in names: print('  파티클 정의 확인 필요:', x)
    for x in eff:
        if f'effect.minecraft.{x}' not in lang: bad.append('effect '+x)
    for x in types:
        if f'entity.minecraft.{x}' not in lang: bad.append('entity '+x)
    for x in attr:
        if f'attribute.name.{x}' not in lang: bad.append('attribute '+x)
    se = z.read('net/minecraft/sounds/SoundEvents.class')
    for x in snd:
        if x.encode() not in se: print('  사운드 확인 필요:', x)
    for p in (D/f'data/{NS}/tags').rglob('*.json'):
        kind = p.parent.name
        for v in json.loads(p.read_text())['values']:
            x = v['id']
            if x.startswith('#minecraft:'): ok = f'data/minecraft/tags/{kind}/{x[11:]}.json' in names
            elif x.startswith('minecraft:'): ok = f"{'entity' if kind == 'entity_type' else 'block'}.minecraft.{x[10:]}" in lang
            else: ok = True
            if not ok: print('  태그 항목 없음(선택 항목이라 무시됨):', x)
print('함수', len(fs), '/ 명령', sum(t.count('\n') for t in fs.values()), '/ 모델 면', faces)
print('호출되지 않는 함수(직접 실행용):', sorted(set(fs)-used)); print('오류', len(bad)); print('\n'.join(bad[:40])); sys.exit(bool(bad))
