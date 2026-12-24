#!/bin/bash
# 베드락 애드온: bash source/build_bedrock.sh [기체 id...]   (없으면 전 기체. ν건담은 늘 들어간다. 자바 팩을 먼저 빌드해 둘 것) -> bedrock/gundam.mcaddon        동시 실행 수: JOBS=6
set -e -o pipefail; cd "$(dirname "$0")"; O=../bedrock; L=$(mktemp -d); T=$(cygpath -m "$L" 2>/dev/null || echo "$L"); IDS="$*"
BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"; export PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf8 PYTHONUTF8=1
b(){ local n=$1 m=$2; shift 2; MECH=$m "$BL" -b --factory-startup --python-exit-code 1 --python bedrock_export.py -- $O/gundam_rp "$T/meta" "$@" > $L/$n.log 2>&1 || { echo "실패 $n"; tail -20 $L/$n.log; return 1; }; grep -c "^BE gundam" $L/$n.log | sed "s/^/$n 모델 /"; }
[ -n "$IDS" ] || IDS="sazabi $(python -c "
import json, glob
print(*[k for f in sorted(glob.glob('meta_orig/[a-z]*.json')+glob.glob('meta_orig/_forms_*.json')) for k, v in json.load(open(f, encoding='utf8')).items() if v.get('cls')])")"
rm -rf $O/gundam_rp; mkdir -p $O $L/meta; J="${JOBS:-6}"
python - $J $IDS > $L/jobs <<'P'
import json, glob, sys      # 공용 골격은 나눠서, 전용 골격(mx_)은 하나씩
n = int(sys.argv[1]); C = {k: v['cls'] for f in glob.glob('meta_orig/[a-z]*.json')+glob.glob('meta_orig/_forms_*.json') for k, v in json.load(open(f, encoding='utf8')).items() if v.get('cls')}; ids = sys.argv[2:]
bad = [i for i in ids if i not in C and i not in ('nu', 'sazabi')]; assert not bad, bad
std = [i for i in ids if i in C and C[i][:3] != 'mx_' and C[i] != 'msh']; ship = [i for i in ids if C.get(i) == 'msh']; print('nu nu nu')
if 'sazabi' in ids: print('sazabi sazabi sazabi')
for i in ids:
    if C.get(i, '')[:3] == 'mx_': print(i, 'base', i)
if ship: print('ships', 'base', *ship)
for k in range(2*n):
    if std[k::2*n]: print(f'base{k}', 'base', *std[k::2*n])
P
"$BL" -b --factory-startup --python-exit-code 1 --python sites.py -- bedrock "$T/meta/_sites.js" > $L/sites.log 2>&1 & pids=($!)      # 우주시설 블록 자료
"$BL" -b --factory-startup --python-exit-code 1 --python bedrock_gear.py -- "$T/meta/_gear" > $L/gear.log 2>&1 & pids+=($!)      # 소형 무장 아이콘
while read -r l; do while [ "$(jobs -rp | wc -l)" -ge "$J" ]; do sleep .2; done; b $l < /dev/null & pids+=($!); done < <(tr -d '\r' < $L/jobs); for p in "${pids[@]}"; do wait $p; done
python bedrock_pack.py "$T/meta" $O; rm -rf "$L"
