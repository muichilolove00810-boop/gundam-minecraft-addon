#!/bin/bash
# 전체 다시 만들기 (Git Bash): bash source/build.sh        팩만: bash source/build.sh packs
set -e -o pipefail
cd "$(dirname "$0")/.."; MECHS="nu sazabi"; RP=nu_gundam_resourcepack; DP=nu_gundam_datapack
BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
b(){ PYTHONDONTWRITEBYTECODE=1 "$BL" -b --factory-startup --python-exit-code 1 --python "source/$1" -- "${@:2}"; }
rm -rf $RP $DP; mkdir -p $RP
pids=(); for m in $MECHS; do (MECH=$m b export_mc.py $RP source/meta_$m.json | grep -E 'total|Error') & pids+=($!); done
(b sounds.py $RP | grep -E '^SND|Error') & pids+=($!)
for p in "${pids[@]}"; do wait $p; done
b display.py $RP | grep -E 'DISPLAY|Error'      # 기체 내보내기가 textures 를 비운 뒤에
python source/pack.py $RP $(for m in $MECHS; do echo source/meta_$m.json; done)
for m in $MECHS; do MECH=$m b datapack.py source/meta_$m.json $DP | grep -E 'DP ok|Error'; done
[ "$1" = packs ] || for m in $MECHS; do MECH=$m b blender_build.py blender | grep -E 'Saved|Error'; done
bash source/build_ms.sh
