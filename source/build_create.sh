#!/bin/bash
# Create 애드온 (NeoForge 1.21.1) 빌드: bash source/build_create.sh   (블록 모드 jar 를 먼저: build_mod.sh. JDK 21 필요: JAVA_HOME)
set -e -o pipefail
cd "$(dirname "$0")/.."; export JAVA_HOME="${JAVA_HOME:-/c/Program Files/Microsoft/jdk-21.0.13.103-hotspot}"
python source/create_addon.py gundarium_mod/gundarium-blocks-1.3.0.jar create_addon
(cd create_addon && ./gradlew build --console=plain -q)
mkdir -p "완성본/create 애드온"; cp create_addon/build/libs/gundam-create-1.0.0.jar "완성본/create 애드온/"; ls -la "완성본/create 애드온"
