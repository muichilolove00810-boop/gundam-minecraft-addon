#!/bin/bash
# 빌드한 팩을 테스트 인스턴스에 반영 -> 게임에서 F3+T, /reload
set -e; cd "$(dirname "$0")/../"; T=test_instance
for d in "nu_gundam_datapack:$T/saves/nu_test/datapacks" "nu_gundam_resourcepack:$T/resourcepacks"; do n=${d%%:*}; t=${d#*:}; rm -rf "$t/$n"; cp -r "$n" "$t/"; done; echo synced
mkdir -p $T/mods; rm -f $T/mods/gundarium-blocks-*.jar $T/mods/gundam-java-*.jar
if [ "$1" = bundle ]; then      # 배포용 한 덩어리 모드만으로 시험: 따로 넣던 팩을 빼고 완성본 jar 를 넣는다 (다시 그냥 sync_test.sh 를 돌리면 되돌아감)
  rm -rf $T/saves/nu_test/datapacks/nu_gundam_datapack $T/resourcepacks/nu_gundam_resourcepack; cp 완성본/자바/gundam-java-*.jar $T/mods/; echo bundle synced
else cp gundarium_mod/gundarium-blocks-*.jar $T/mods/; echo mods synced; fi
