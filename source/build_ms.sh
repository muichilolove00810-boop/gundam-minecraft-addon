#!/bin/bash
# 내장 기체 298기 (오리지널 80 + 원작 218) 다시 만들기 (nu/sz 결과물은 그대로 둔다): bash source/build_ms.sh        데이터팩만: bash source/build_ms.sh dp
# 일부 세계관의 모델만 다시 만들고 나머지는 그대로: bash source/build_ms.sh uc fc ...        동시 실행 수: JOBS=6
set -e -o pipefail; cd "$(dirname "$0")"; RP=../nu_gundam_resourcepack; DP=../nu_gundam_datapack; L=$(mktemp -d)
BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"; export PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf8
b(){ "$BL" -b --factory-startup --python-exit-code 1 --python "$@"; }
run(){ local n=$1; shift; b "$@" > $L/$n.log 2>&1 || { echo "실패 $n"; tail -20 $L/$n.log; return 1; }; grep -E "MSDONE|MSERR|DP ok|SITES|잘림" $L/$n.log || true; }
mkdir -p ../mechpacks
if [ "$1" != dp ]; then
  US="$*"
  if [ -z "$US" ]; then US=$(python -c "import classes; print(' '.join(classes.BUILTIN))"); rm -rf $RP/assets/ms meta_orig; run common ms_export.py -- $RP meta_orig common; fi
  pids=(); for u in $US; do while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-6}" ]; do sleep .2; done; run $u ms_export.py -- $RP meta_orig $u & pids+=($!); done; for p in "${pids[@]}"; do wait $p; done
fi
rm -f meta_orig/x_*.json meta_orig/_classes.json; run import ms_import.py -- $RP meta_orig --report "$L/import.json"; grep -E "MPERR|MPWARN|MPDONE" $L/import.log || true; cp "$L/import.json" ../mechpacks/_import_report.json 2>/dev/null || true
CL=$(python -c "import classes; print(' '.join(classes.order('meta_orig')))")
for d in $DP/data/ms*; do rm -rf "$d"; done; for c in $CL ms; do rm -rf $DP/data/$c; done; rm -f meta_orig/_hide_*.json
run sites sites.py -- $DP & ps_=$!; pids=($ps_); for c in $CL; do run $c ms_engine.py -- meta_orig $DP $c & pids+=($!); done; for p in "${pids[@]}"; do wait $p; done
python ms_list.py $DP; python pack.py $RP meta_nu.json meta_sazabi.json
python kits.py $DP $RP ../제작법.md
