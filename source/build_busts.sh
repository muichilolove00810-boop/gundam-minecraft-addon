#!/bin/bash
# 기체마다 머리 쪽 사진 (상체까지, 960x1200) -> <출력 폴더>/<id>.png. 자바 팩을 먼저 빌드해 둘 것: bash source/build_busts.sh <출력 폴더> [세계관 키...]
set -e -o pipefail; cd "$(dirname "$0")"; BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"; export PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf8; L=$(mktemp -d); O=$(cygpath -m "$(realpath -m "$1")"); shift; mkdir -p "$O"
b(){ local n=$1; shift; "$BL" -b --factory-startup --python-exit-code 1 --python "$@" > $L/$n.log 2>&1 || { echo "실패 $n"; tail -20 $L/$n.log; return 1; }; }
US="$*"; pids=(); if [ -z "$US" ]; then US=$(cd meta_orig; ls [a-z]*.json | sed 's/.json//' | grep -v '^common$'); for m in nu sazabi; do MECH=$m b $m preview.py -- "$(cygpath -m "$PWD/..")" "$O" bust & pids+=($!); done; fi
for u in $US; do while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-4}" ]; do sleep .2; done; b $u ms_preview.py -- ../nu_gundam_resourcepack meta_orig "$O" $u --bust & pids+=($!); done
for p in "${pids[@]}"; do wait $p; done; echo "사진 $(ls "$O" | wc -l)장"; rm -rf $L
