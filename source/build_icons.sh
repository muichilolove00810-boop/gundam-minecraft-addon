#!/bin/bash
# 아이템 아이콘(64px) -> source/icons/<id>.png. 자바 팩을 먼저 빌드해 둘 것: bash source/build_icons.sh [세계관 키...]
set -e -o pipefail; cd "$(dirname "$0")"; BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"; export PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf8; L=$(mktemp -d); mkdir -p icons
b(){ local n=$1; shift; "$BL" -b --factory-startup --python-exit-code 1 --python "$@" > $L/$n.log 2>&1 || { echo "실패 $n"; tail -20 $L/$n.log; return 1; }; }
US="$*"; pids=(); if [ -z "$US" ]; then US=$(cd meta_orig; ls [a-z]*.json | sed 's/.json//' | grep -v '^common$'); for m in nu sazabi; do MECH=$m b $m preview.py -- "$(cygpath -m "$PWD/..")" "$(cygpath -m "$PWD/icons")" icon & pids+=($!); done; fi
for u in $US; do while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-6}" ]; do sleep .2; done; b $u ms_preview.py -- ../nu_gundam_resourcepack meta_orig icons $u --icon & pids+=($!); done
for p in "${pids[@]}"; do wait $p; done; echo "아이콘 $(ls icons | wc -l)개"; rm -rf $L
