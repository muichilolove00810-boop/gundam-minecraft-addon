# 베드락 애드온 정적 점검 (게임 없이): python source/check_bedrock.py    파일끼리의 이름 참조, 개수, 제작법, 스크립트 표
import json, os, re, glob, sys
sys.stdout.reconfigure(encoding='utf8'); H = os.path.dirname(os.path.abspath(__file__)); B, R = f'{H}/../bedrock/gundam_bp', f'{H}/../bedrock/gundam_rp'; bad = []; J = lambda p: json.load(open(p, encoding='utf8'))
geo, bones = {}, {}
for f in glob.glob(R+'/models/entity/*.json'):
    for g in J(f)['minecraft:geometry']:
        i = g['description']['identifier']; geo[i] = f; bones[i] = {b['name'] for b in g['bones']}; tw = g['description']['texture_width']; th = g['description']['texture_height']
        for b in g['bones']:
            if b.get('parent') and b['parent'] not in bones[i]: bad.append(f'{i} 부모 뼈 없음 {b["parent"]}')
            for c in b.get('cubes', []):
                for s, u in c['uv'].items():
                    x, y = u['uv']; w, h = u['uv_size']
                    if min(x, x+w) < 0 or min(y, y+h) < 0 or max(x, x+w) > tw or max(y, y+h) > th: bad.append(f'{i} {b["name"]} 텍스처 밖 좌표')
an = {k: v for f in glob.glob(R+'/animations/*.json') for k, v in J(f)['animations'].items()}; ac = {k: v for f in glob.glob(R+'/animation_controllers/*.json') for k, v in J(f)['animation_controllers'].items()}; rc = {k: v for f in glob.glob(R+'/render_controllers/*.json') for k, v in J(f)['render_controllers'].items()}; it = J(R+'/textures/item_texture.json')['texture_data']
props = {}
for f in glob.glob(B+'/entities/*.json'): d = J(f)['minecraft:entity']['description']; props[d['identifier']] = d.get('properties', {}); (len(d.get('properties', {})) > 32) and bad.append(d['identifier']+' 속성이 32개 넘음'); ('properties' in d and not d['properties']) and bad.append(d['identifier']+' 빈 properties (1.26 오류)')
USE = lambda s: set(re.findall(r"q\.property\('([\w:]+)'\)", s)); n = 0
for f in glob.glob(R+'/entity/*.json'):
    d = J(f)['minecraft:client_entity']['description']; i = d['identifier']; n += 1; A = d.get('animations', {}); txt = json.dumps(d)
    if i not in props: bad.append(i+' 서버 쪽 정의 없음'); continue
    for g in d['geometry'].values():
        if g not in geo: bad.append(f'{i} 지오메트리 없음 {g}')
    for t in d['textures'].values():
        if not os.path.exists(f'{R}/{t}.png'): bad.append(f'{i} 텍스처 없음 {t}')
    names = {k if isinstance(k, str) else next(iter(k)) for k in d.get('scripts', {}).get('animate', [])}
    for k in names:
        if k not in A: bad.append(f'{i} 애니메이션 별명 없음 {k}')
    for k, v in A.items():
        if v not in an and v not in ac: bad.append(f'{i} 애니메이션 없음 {v}')
        if v in ac:
            C = ac[v]; txt += json.dumps(C)
            for s, q in C['states'].items():
                for a in q['animations']:
                    if a not in A: bad.append(f'{i} {v}/{s} 별명 없음 {a}')
                for t in q.get('transitions', []):
                    if next(iter(t)) not in C['states']: bad.append(f'{v}/{s} 상태 없음 {t}')
        elif v in an:
            txt += json.dumps(an[v]); miss = set(an[v]['bones'])-set().union(*(bones.get(g, set()) for g in d['geometry'].values()))
            if miss: bad.append(f'{i} {v} 없는 뼈 {miss}')
    for r in d['render_controllers']:
        r = r if isinstance(r, str) else next(iter(r)); txt += json.dumps(rc.get(r, ''))
        if r not in rc: bad.append(f'{i} 렌더 컨트롤러 없음 {r}'); continue
        for a, m in (('geometry', 'geometry'), ('textures', 'texture'), ('materials', 'material')):
            for q in re.findall(rf'\b{m}\.(\w+)', json.dumps(rc[r]), re.I):
                if q not in d[a if a != 'geometry' else 'geometry']: bad.append(f'{i} {r}: {m}.{q} 없음')
    for p in USE(txt)-set(props[i]): bad.append(f'{i} 속성 없음 {p}')
    e = d.get('spawn_egg')
    if e and (e['texture'] not in it or not os.path.exists(f"{R}/{it[e['texture']]['textures'][0]}.png")): bad.append(f'{i} 생성 알 그림 없음')
for i in props:
    if not os.path.exists(f"{R}/entity/{i.split(':')[1]}.entity.json"): bad.append(i+' 보이는 쪽 정의 없음')
s = open(B+'/scripts/main.js', encoding='utf8').read(); a = s.index('const MECHS = ')+14; M = json.JSONDecoder().raw_decode(s, a)[0]; items = {J(f)['minecraft:item']['description']['identifier'] for f in glob.glob(B+'/items/*.json')}
beams = len(rc['controller.render.gundam_beam']['arrays']['textures']['Array.beams'])
for i, m in M.items():
    if 'gundam:'+i not in props: bad.append(i+' 스크립트 표에만 있음')
    if not 0 <= m['beam'] < beams: bad.append(i+' 빔 색')
    for k, w in m['w'].items():
        if w['k'] not in ('melee', 'fist', 'whip', 'flame', 'funnel') and not w.get('m'): bad.append(f'{i} {k}번 총구 없음')
        if m.get('tf') and w.get('m') and len(w.get('mt', [])) != len(w['m']): bad.append(f'{i} {k}번 변신 총구')
        for p in w.get('m', []):
            if not (abs(p[0]) < 14*max(1, m['K']) and 2 < p[1] < 40*max(1, m['K']) and -(36 if m.get('ship') else 12)*max(1, m['K']) < p[2] < (36 if m.get('ship') else 24)*max(1, m['K'])): bad.append(f'{i} {k}번 총구 위치가 이상함 {p}')
    c = m.get('combo')
    if c and c['role'] != 'member' and not all(x in M for x in M[c['cid']]['combo']['members']): bad.append(i+' 합체 구성')
forms = {k for f in glob.glob(H+'/meta_orig/_forms_*.json') for k in J(f)}
for i, m in M.items():
    if (i in forms) and 'form' not in m or 'form' in m and M.get(m['form']['to'], {}).get('form', {}).get('to') != i: bad.append(i+' 모습 변신 연결')
for x in re.findall(r'gundam:(shot_\w+|lift)"', s):
    if 'gundam:'+x not in props: bad.append('스크립트의 엔티티 없음 '+x)
if len(M) != len([i for i in props if i.startswith('gundam:wreck_')]): bad.append('잔해 엔티티 개수')
W_ = json.loads('['+re.search(r'const WRECK = \[(.*?)\]', s).group(1)+']'); import damage; (tuple(W_) != tuple(damage.WRECK)) and bad.append('WRECK 순서가 damage.py 와 다름')
for i, m in M.items():
    if m.get('dr') and 'gundam:dr_'+i not in props: bad.append(i+' 분리 유닛 엔티티 없음')
    if not set(sum(m['ls'], [])) <= set(m['j'])|{'footL', 'footR'}: bad.append(i+' 떨어지는 부위의 관절 없음')
for r, v in rc.items():
    if len(v['part_visibility']) < 1: bad.append(r+' 빈 렌더 컨트롤러')
snd = J(R+'/sounds/sound_definitions.json')['sound_definitions']
for x in re.findall(r'sound\([^,]+(?:\.dimension)?, "(\w+)"', s):
    if 'gundam.'+x not in snd: bad.append('소리 없음 '+x)
rec = {}; van = f'{H}/bedrock_items.json'; van = set(J(van)) if os.path.exists(van) else None
blk = {J(f)['minecraft:block']['description']['identifier'] for f in glob.glob(B+'/blocks/*.json')}; cus = {J(f)['minecraft:item']['description']['identifier'] for f in glob.glob(B+'/items/*.json')}      # 우리 아이템(제작 재료)
td = J(R+'/textures/terrain_texture.json')['texture_data']; lng = open(R+'/texts/ko_KR.lang', encoding='utf8').read(); nb = 0      # 건다리움 블록
for f in glob.glob(B+'/blocks/*.json'):
    d = J(f)['minecraft:block']; i = d['description']['identifier']; ('minecraft:geometry' in d['components']) or bad.append(i+' geometry 없음 (1.26 에서 블록이 안 불러와짐)'); t = d['components']['minecraft:material_instances']['*']['texture']
    if t not in td or not os.path.exists(R+'/'+td[t]['textures']+'.png'): bad.append(f'블록 텍스처 없음 {i}')
    if f'tile.{i}.name=' not in lng: bad.append(f'블록 이름 없음 {i}')
for f in glob.glob(B+'/recipes/*.json'):
    if 'minecraft:recipe_furnace' in J(f):      # 굽기 (건다리움 원석·광석 -> 주괴)
        d = J(f)['minecraft:recipe_furnace']; nb += 1
        for it in (d['input'], d['output']):
            if it.startswith('gundam:') and it not in blk | cus: bad.append(f'굽기 제작법 재료 {it}')
        continue
    if 'minecraft:recipe_shapeless' in J(f) or not J(f)['minecraft:recipe_shaped']['result']['item'].endswith('_spawn_egg'):      # 블록 제작법: 재료와 결과가 있는 블록인지
        d = J(f).get('minecraft:recipe_shapeless') or J(f)['minecraft:recipe_shaped']; nb += 1
        for it in [d['result']['item']]+[x['item'] for x in d.get('ingredients', [])+list(d.get('key', {}).values())]:
            if it.startswith('gundam:') and it not in blk | cus or not it.startswith('gundam:') and van and it not in van: bad.append(f'블록 제작법 재료 {it}')
        continue
    d = J(f)['minecraft:recipe_shaped']; q = [''.join(d['key'].get(c, {}).get('item', '-')+',' for c in r) for r in d['pattern']]; o = d['result']['item']
    if o[:-10] not in props: bad.append(f'{o} 제작 결과 없음')
    if tuple(q) in rec: bad.append(f'제작법 겹침 {o} {rec[tuple(q)]}')
    rec[tuple(q)] = o
    if van:
        for v in d['key'].values():
            if v['item'] not in van | cus: bad.append(f"{o} 재료 이름 {v['item']}")
cat = [x for c in J(B+'/item_catalog/crafting_item_catalog.json')['minecraft:crafting_items_catalog']['categories'] for g in c['groups'] for x in g['items']]
if len(cat) != len(set(cat)) or len([x for x in cat if x.endswith('_spawn_egg')]) != len(M)-len(forms) or len([x for x in cat if x in blk]) != len(blk): bad.append('크리에이티브 묶음 개수')
b = sorted(set(bad)); print(f'기체 {len(M)-len(forms)} + 모습 {len(forms)} / 엔티티 {n} / 애니메이션 {len(an)} / 제작법 {len(rec)} / 블록 {len(blk)} (제작법 {nb}) / 재료 이름 확인 {bool(van)} / 오류 {len(b)}'); print('\n'.join(b[:40])); sys.exit(bool(b))
