# 추가장비 자료집(전체_추가장비_목록.csv)을 기체별 장비 요약으로: python -I -X utf8 equip_import.py <자료집 폴더>  -> equip_data.json
# 자료의 '게임 추천' 값은 설계 제안이라 그대로 쓰지 않고, 분류·개수만 골라 기체마다 하나의 장비 묶음으로 만든다 (equip.py 가 모델과 기능을 만든다)
import csv, json, glob, re, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1]
rows = list(csv.DictReader(open(os.path.join(src, '전체_추가장비_목록.csv'), encoding='utf-8-sig')))
U = {}
for f in glob.glob(HERE+'/meta_orig/[a-z]*.json')+glob.glob(HERE+'/meta_orig/_forms_*.json'):
    for k, v in json.load(open(f, encoding='utf8')).items():
        if v and not v.get('form_of'): U[k] = v
U['nu'] = {'ko': '뉴 건담'}; U['sazabi'] = {'ko': '사자비'}
norm = lambda s: re.sub(r'[\s·\-()]', '', s)
BYKO = {norm(v['ko']): k for k, v in U.items()}
ALIAS = {'풀아머 유니콘 건담': 'unicorn', 'G-셀프 대기권 팩': 'g_self', 'G-아케인': 'g_arcane', '엘프 불록': 'elf_bullock', '캣시': 'catsith', '가이트래시': 'ghaitrash',
         '다릴 바르데': 'darilbalde', '구엘 전용 딜란자': 'dilanza_guel', '딜란자': 'dilanza', '데미 트레이너': 'demi_trainer', '베귀르 베우': 'beguir_beu', '건담 AGE-1 글랜서': 'age1_glansa',
         '건담 AGE-2 더블 불렛': 'age2_double_bullet', '건담 레기루스': 'legilis', '키마리스 트루퍼': 'kimaris_trooper', '딜란자 솔': 'dilanza_sol', '건담 바알': 'bael'}
def uid(name):
    k = ALIAS.get(name) or BYKO.get(norm(name))
    return k if k in U else None
LEG = re.compile(r'다리|정강|무릎|허벅|leg|Leg|knee|Knee|thigh|Thigh|shin|Shin')
def num(*ts):
    n = [int(x) for t in ts for x in re.findall(r'\d+', t) if 0 < int(x) <= 120]
    return max(n) if n else 0
D = {}; skip = set()
for r in rows:
    k = uid(r['기체명'])
    if not k: skip.add(r['기체명']); continue
    d = D.setdefault(k, {'missile': 0, 'leg': 0, 'booster': 0, 'shield': 0, 'armor': 0, 'names': []})
    cat, ko, en = r['장비 분류'], r['장비 검색용 한글명'].strip(), r['장비 원어명'].strip(); hand = r['장착 여부 판정'].startswith('휴대')
    used = False
    if cat == '유탄·미사일 장착부' and not hand:
        d['missile'] += num(r['장착 개수'], r['원작 장탄수']) or 4; used = True
        if LEG.search(r['원작 장착 위치/방식']+r['특징·기능']+en+ko): d['leg'] = 1
    elif cat in ('추진·연료', '비행·이동 지원', '교체형 무장 백팩'): d['booster'] = max(d['booster'], 1); used = True
    elif cat == '대형 결합 지원 장비': d['booster'] = 2; used = True
    elif cat == '실드·복합장비' and re.search(r'[Ss]hield|실드|방패', en+ko): d['shield'] += 1; used = True
    elif cat.startswith('증설 장갑'): d['armor'] = 1; used = True
    if used and ko and ko not in d['names']: d['names'].append(ko)
for k, d in D.items():
    d['missile'] = min(32, d['missile']) and max(4, min(32, d['missile']))
    d['shield'] = max(0, d['shield']-1)      # 하나는 원래 들고 있는 방패
    d['names'] = d['names'][:6]
D = {k: d for k, d in D.items() if d['missile'] or d['booster'] or d['shield'] or d['armor']}
json.dump(dict(sorted(D.items())), open(HERE+'/equip_data.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
print('EQ', len(D), '기체', '건너뜀(모드에 없는 기체)', len(skip))
print('미사일', sum(1 for d in D.values() if d['missile']), '다리', sum(d['leg'] for d in D.values()), '부스터', sum(1 for d in D.values() if d['booster']), '추가 실드', sum(1 for d in D.values() if d['shield']), '증설 장갑', sum(d['armor'] for d in D.values()))
