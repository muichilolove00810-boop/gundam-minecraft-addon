#!/bin/bash
# 데이터팩만 전부 다시 만들기 (모델은 그대로): bash source/build_dp.sh
set -e -o pipefail; cd "$(dirname "$0")"; BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"; export PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf8; D=../nu_gundam_datapack
rm -rf $D/data/nu $D/data/sz $D/data/minecraft/tags/function
for m in nu sazabi; do MECH=$m "$BL" -b --factory-startup --python-exit-code 1 --python datapack.py -- meta_$m.json $D 2>&1 | grep -E "DP ok|Error|line"; done
bash build_ms.sh dp
