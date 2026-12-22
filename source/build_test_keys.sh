#!/bin/bash
# 자동 점검 전용 모드 test_keys.jar 만 다시 만들기 (배포하지 않음): JDK25=... FAB=... bash source/build_test_keys.sh
set -e -o pipefail; cd "$(dirname "$0")/.."; J="$APPDATA/.minecraft/versions/26.3/26.3.jar"; T=$(mktemp -d); T=$(cygpath -m "$T")
LIB=$(find "$APPDATA/.minecraft/libraries" -name '*.jar' | while read -r f; do cygpath -m "$f"; done | tr '\n' ';')
echo '{"schemaVersion":1,"id":"nu_test_keys","version":"1","environment":"client","entrypoints":{"client":["nutest.TestKeys"]}}' > $T/fabric.mod.json
A=$(mktemp); printf -- '-cp "%s"\n' "$(cygpath -m "$J");$(ls "$FAB"/fabric-loader*.jar "$FAB"/mods/*.jar | tr '\n' ';')$LIB" > $A      # 명령줄 길이 제한 때문에 파일로 넘긴다
"$JDK25/bin/javac" --release 25 -encoding UTF-8 -proc:none -nowarn "@$(cygpath -m $A)" -d $T gundarium_mod/src_test/nutest/*.java; rm -f $A
"$JDK25/bin/jar" --create --file source/test_keys.jar -C $T .; rm -rf $T; ls -la source/test_keys.jar
