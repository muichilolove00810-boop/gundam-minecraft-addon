# 기체들을 하나의 리소스팩으로 묶기: 1인칭 숨김 셰이더 + pack.mcmeta : python pack.py <리소스팩 폴더> <meta.json...>  (기체 순서 = model.py 의 MECHS)
import sys, os, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); rp, *metas = sys.argv[1:]; N = 30
tb = []
import re
def order(f): return eval(re.search(r'(?m)^ORDER=(.*)$', open(f'{HERE}/{f}', encoding='utf8').read()).group(1))      # 부품 순서 (numpy 없이 읽기)
ARM = {'farmL': 3.2, 'farmR': 3.2, 'uarmL': 4.2, 'uarmR': 4.2}      # 기체 팔: 무기를 든 팔이 조종석에서 보이게, 눈 가까이(반지름 m, 크기 배율 곱함)만 숨김
def arms(h, names, K):
    return [[-round(ARM[n]*K, 1), 0, 0] if n in ARM and i < len(h) and h[i][0] > 0 else h[i] for i, n in enumerate(names[:len(h)])]
for m in metas: h = arms(json.load(open(m))['_hide'], order('mech_'+os.path.basename(m)[5:-5]+'.py'), 1.); assert len(h) <= N; tb += h+[[0, 0, 0]]*(N-len(h))
sd = f'{rp}/firstperson/assets/minecraft/shaders/core'; shutil.rmtree(f'{rp}/firstperson', ignore_errors=True); shutil.copytree(f'{HERE}/shaders', sd)
ms = []      # 공용 엔진 기체: 등급별 파트 범위 (ms_engine.py 가 쓴 _hide_*.json)
sys.path.insert(0, HERE); import classes as CLX
for c in CLX.order(f'{HERE}/meta_orig'):
    h = arms(json.load(open(f'{HERE}/meta_orig/_hide_{c}.json')), order('mech_base.py'), CLX.info(f'{HERE}/meta_orig', c)[0]) if os.path.exists(f'{HERE}/meta_orig/_hide_{c}.json') else []; assert len(h) <= N; ms += h+[[0, 0, 0]]*(N-len(h))
ms += tb; assert len(ms) <= 511      # ν건담·사자비도 공용 표식(색 아래 3비트) 방식: 코드 = 등급 수*30 + 기체*30 + 부품 (datapack.py NUCODE)
s = open(sd+'/item.vsh').read(); assert '/*NU_TABLE*/' in s
open(sd+'/item.vsh', 'w', newline='\n').write(s.replace('/*NU_TABLE*/', f'const int NU_MECHS = {len(metas)};\nconst vec3 NU_BOX[{len(tb)}] = vec3[{len(tb)}](' + ', '.join('vec3(%.1f, %.1f, %.1f)' % tuple(t) for t in tb)+f');\nconst int MS_PARTS = {len(ms)};\nconst vec3 MS_BOX[{len(ms)}] = vec3[{len(ms)}](' + ', '.join('vec3(%.1f, %.1f, %.1f)' % tuple(t) for t in ms)+');'))
json.dump({'pack': {'description': '탑승형 거대 기체 모델(외부 팩 포함), 무광 금속 텍스처, 조종석, 효과음', 'min_format': [97, 0], 'max_format': 999},
           'overlays': {'entries': [{'directory': 'firstperson', 'min_format': [97, 0], 'max_format': [97, 99]}]}}, open(f'{rp}/pack.mcmeta', 'w', encoding='utf8'), ensure_ascii=False); print('PACK', len(metas), 'mechs')
