#!/bin/bash
# 변신 사진: 몸을 접는 변신 기체는 변신 형태 전체 (1200x960), 모습이 바뀌는 형태(디스트로이 등)는 머리 쪽 사진 (960x1200) -> <출력 폴더>/<id>.png
# 자바 팩을 먼저 빌드해 둘 것: bash source/build_tfshots.sh <출력 폴더>
set -e -o pipefail; cd "$(dirname "$0")"; BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"; export PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf8; L=$(mktemp -d); O=$(cygpath -m "$(realpath -m "$1")"); mkdir -p "$O"
b(){ local n=$1; shift; "$BL" -b --factory-startup --python-exit-code 1 --python "$@" > $L/$n.log 2>&1 || { echo "실패 $n"; tail -20 $L/$n.log; return 1; }; }
pids=()
for u in $(cd meta_orig; ls [a-z]*.json | sed 's/.json//' | grep -v '^common$'); do while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-2}" ]; do sleep .2; done; b tf_$u ms_preview.py -- ../nu_gundam_resourcepack meta_orig "$O" $u --bust --pose tf & pids+=($!); done
for f in meta_orig/_forms_*.json; do u=${f#meta_orig/_forms_}; u=${u%.json}; ids=$(python -I -c "import json,sys; print(' '.join(json.load(open(sys.argv[1],encoding='utf8'))))" $f)
  while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-2}" ]; do sleep .2; done; b fm_$u ms_preview.py -- ../nu_gundam_resourcepack meta_orig "$O" $u $ids --bust & pids+=($!); done
for p in "${pids[@]}"; do wait $p; done; echo "변신 사진 $(ls "$O"/*.png | wc -l)장"; rm -rf $L
