#!/bin/bash
# 모드 빌드 (장갑 블록 탭 + 기체 탭. 기체가 바뀌면 build_icons.sh 먼저): JDK25=<JDK 25 폴더> FAB=<fabric-loader jar 와 mods/*.jar 이 있는 폴더> bash source/build_mod.sh
set -e -o pipefail
cd "$(dirname "$0")/.."; BL="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"; J="$APPDATA/.minecraft/versions/26.3/26.3.jar"; O=gundarium_mod/build
PYTHONDONTWRITEBYTECODE=1 "$BL" -b --factory-startup --python-exit-code 1 --python source/blocks.py -- $O screenshots/blocks.png | grep -E 'BLK|UNITS|Error'
LIB=$(find "$APPDATA/.minecraft/libraries" -name '*.jar' \( -path '*gson*' -o -path '*datafixerupper*' -o -path '*brigadier*' -o -path '*slf4j*' -o -path '*guava*' -o -path '*netty-buffer*' -o -path '*netty-common*' -o -path '*joml*' -o -path '*fastutil*' -o -path '*jspecify*' -o -path '*authlib*' -o -path '*sponge-mixin/0.17*' \) | while read -r f; do cygpath -m "$f"; done | tr '\n' ';')
"$JDK25/bin/javac" --release 25 -encoding UTF-8 -proc:none -cp "$(cygpath -m "$J");$(ls "$FAB"/fabric-loader*.jar "$FAB"/mods/*.jar | tr '\n' ';')$LIB" -d $O gundarium_mod/src/nu/blocks/*.java gundarium_mod/src/nu/blocks/mixin/*.java
"$JDK25/bin/jar" --create --file gundarium_mod/gundarium-blocks-1.3.0.jar -C $O .
# 자동 점검 전용 모드 (game_test.py --keys 가 쓴다. 배포하지 않음)
T=gundarium_mod/build_test; mkdir -p $T; echo '{"schemaVersion":1,"id":"nu_test_keys","version":"1","environment":"client","entrypoints":{"client":["nutest.TestKeys"]}}' > $T/fabric.mod.json
"$JDK25/bin/javac" --release 25 -encoding UTF-8 -proc:none -cp "$(cygpath -m "$J");$O;$(ls "$FAB"/fabric-loader*.jar "$FAB"/mods/*.jar | tr '\n' ';')$LIB" -d $T gundarium_mod/src_test/nutest/*.java; "$JDK25/bin/jar" --create --file source/test_keys.jar -C $T .; rm -rf $T
rm -rf $O gundarium_mod/gundarium-blocks-1.2.0.jar; ls -la gundarium_mod
# 배포용 자바 모드 하나 (블록 모드 + 데이터팩 + 리소스팩). 팩을 먼저 빌드해 둘 것 (build_ms.sh)
python source/bundle_mod.py gundarium_mod/gundarium-blocks-1.3.0.jar nu_gundam_datapack nu_gundam_resourcepack "완성본/자바/gundam-java-1.4.0.jar" 1.4.0
