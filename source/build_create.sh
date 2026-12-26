#!/bin/bash
# 건담 통합 모드 (NeoForge 1.21.1, Create 선택) 빌드: bash source/build_create.sh   (블록 모드 jar 와 팩을 먼저: build_mod.sh, build_ms.sh. JDK 21 필요: JAVA_HOME)
set -e -o pipefail
cd "$(dirname "$0")/.."; export JAVA_HOME="${JAVA_HOME:-/c/Program Files/Microsoft/jdk-21.0.13.103-hotspot}"
python source/create_addon.py gundarium_mod/gundarium-blocks-1.3.0.jar create_addon nu_gundam_datapack nu_gundam_resourcepack
(cd create_addon && ./gradlew build --console=plain -q)
mkdir -p "완성본/네오포지 1.21.1"; cp create_addon/build/libs/gundam-neoforge-2.0.0.jar "완성본/네오포지 1.21.1/"; ls -la "완성본/네오포지 1.21.1"
