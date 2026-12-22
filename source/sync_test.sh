#!/bin/bash
# 빌드한 팩을 테스트 인스턴스에 반영 -> 게임에서 F3+T, /reload
set -e; cd "$(dirname "$0")/../"; T=test_instance
for d in "nu_gundam_datapack:$T/saves/nu_test/datapacks" "nu_gundam_resourcepack:$T/resourcepacks"; do n=${d%%:*}; t=${d#*:}; rm -rf "$t/$n"; cp -r "$n" "$t/"; done; echo synced
mkdir -p $T/mods; rm -f $T/mods/gundarium-blocks-*.jar; cp gundarium_mod/gundarium-blocks-*.jar $T/mods/; echo mods synced
