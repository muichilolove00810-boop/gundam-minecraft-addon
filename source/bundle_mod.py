# 배포용 자바 모드 하나 만들기: 블록 모드 jar + 데이터팩(data/) + 리소스팩(assets/, 1인칭 셰이더 오버레이 포함)
# python bundle_mod.py <블록 모드 jar> <데이터팩 폴더> <리소스팩 폴더> <나갈 jar> <버전>
# 26.3 의 리소스 형식은 97.1 이라 오버레이(firstperson, 97.0~97.99)는 언제나 켜진다 -> assets 에 바로 합친다
import sys, os, json, zipfile
src, dp, rp, out, ver = sys.argv[1:]
files = {}      # jar 안 경로 -> 내용(bytes)
with zipfile.ZipFile(src) as z:
    for n in z.namelist():
        if not n.endswith('/'): files[n] = z.read(n)
meta = json.loads(files['fabric.mod.json']); meta['version'] = ver; meta['name'] = 'Gundam Mobile Suits'
meta['description'] = '탑승형 거대 기체 335기 + 우주 시설 30곳 (데이터팩·리소스팩이 들어 있어 따로 넣지 않아도 됨) / 건다리움 블록, 제작 재료, 크리에이티브 탭, 분리 유닛 조종 키'
files['fabric.mod.json'] = json.dumps(meta, ensure_ascii=False, indent=1).encode()
merged = []
def add(root, sub, pre):
    for d, _, fs in os.walk(os.path.join(root, sub)):
        for f in fs:
            p = os.path.join(d, f); n = pre+os.path.relpath(p, os.path.join(root, sub)).replace('\\', '/'); b = open(p, 'rb').read()
            if n in files and files[n] != b:
                assert '/tags/' in n and n.endswith('.json'), f'겹치는 파일: {n}'      # 태그는 합친다 (블록 모드의 곡괭이 태그 등)
                a, c = json.loads(files[n]), json.loads(b); a['values'] = a['values']+[v for v in c['values'] if v not in a['values']]; b = json.dumps(a, ensure_ascii=False).encode(); merged.append(n)
            files[n] = b
add(dp, 'data', 'data/'); add(rp, 'assets', 'assets/'); add(rp, 'firstperson/assets', 'assets/')
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
with zipfile.ZipFile(out+'.tmp', 'w') as z:
    for n in sorted(files): z.writestr(zipfile.ZipInfo(n, (2026, 12, 23, 0, 0, 0)), files[n], zipfile.ZIP_STORED if n.endswith(('.png', '.ogg')) else zipfile.ZIP_DEFLATED, 6)
os.replace(out+'.tmp', out)
print('BUNDLE', out, len(files), 'files', round(os.path.getsize(out)/2**20, 1), 'MiB, 합친 태그', merged)
