#!/bin/bash
# 빠른 확인: bash ms_test.sh <세계관> [id...] : 내보내기 + 시트
cd "$(dirname "$0")"; BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"; RP=../nu_gundam_resourcepack
export PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf8; b(){ "$BL" -b --factory-startup --python-exit-code 1 --python "$@"; }
[ -f $RP/assets/ms/textures/item/r0.png ] || b ms_export.py -- $RP meta_orig common 2>&1 | grep -E "^MS|Error|line"
b ms_export.py -- $RP meta_orig "$@" > /tmp/ms_$1.log 2>&1 || { tail -25 /tmp/ms_$1.log; exit 1; }; grep -E "MSDONE|범위" /tmp/ms_$1.log
mkdir -p ../screenshots/orig; b ms_preview.py -- $RP meta_orig ../screenshots/orig "$@" 2>&1 | grep -E "^PV|Error|line" 
