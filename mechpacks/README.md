# 외부 기체 팩 (mechpacks)

직접 만들었거나 사용 권한이 있는 모델을 이 폴더에 넣으면, 다음 빌드 때 데이터팩과 리소스팩에 자동으로 들어갑니다. 기체를 추가할 때 소스 코드는 고치지 않습니다.

- **GUI:** `python source/mech_studio.py` (기체 스튜디오)
- **명령줄:** `bash source/build_ms.sh` (팩을 읽고 내장 기체 298기와 함께 다시 빌드)
- **예제 팩:** `python source/make_sample_pack.py` 를 실행하면 `mechpacks/sample_terra/` 가 생깁니다. 예제 기체는 모두 오리지널 디자인이며, 이 형식 그대로 따라 하면 됩니다.

> 이 시스템은 **빌드할 때** 모델을 변환합니다. 게임 실행 중에 새 팩을 읽는 방식이 아닙니다.
> 팩을 넣거나 고친 뒤에는 빌드하고, 게임에서 `/reload` 를 해야 반영됩니다.

## 폴더 구조
```
mechpacks/
  my_pack/                    팩 폴더 (영어 소문자). 같은 구조의 my_pack.zip 도 자동 인식 (읽기 전용)
    pack.json                 {"name": "my_pack", "faction": "목록에 보이는 소속 이름", "author": "", "license": "", "format": 1}
    mechs/
      my_mech/                기체 폴더 = 기체 id
        mech.json             설정 (아래)
        my_mech.bbmodel       모델: .bbmodel / Blockbench Java .json / .obj (+ .mtl, 텍스처 .png)
  _import_report.json         마지막 검사 결과 (자동 생성)
```

## mech.json
비워 둔 항목은 기본값을 씁니다. GUI 에서 모든 항목을 편집할 수 있습니다.

| 키 | 뜻 | 기본값 |
|---|---|---|
| `id` | 영어 소문자·숫자·`_` (2~24자). 모든 팩과 내장 기체를 통틀어 하나뿐이어야 함 | 폴더 이름 |
| `ko`, `en` | 한글 / 영문 이름 | |
| `height` | 게임 속 키 (m, 6~60). 모델은 이 키에 맞춰 크기가 다시 맞춰짐 | 20 |
| `model` | 모델 파일 이름 | |
| `units_per_meter` | 모델 좌표 단위 (Blockbench 16, OBJ 보통 1). `joints`·`cockpit` 좌표를 해석할 때만 씀 | 16 (OBJ 1) |
| `front` | 모델의 앞쪽: `north`(−z, Blockbench 기본) / `south` / `east` / `west` | north |
| `skeleton` | `custom` = 전용 골격 (관절·조종석·능력·애니메이션이 모두 반영됨, **최대 11기**) / `standard` = 가장 가까운 공용 골격에 맞춤 (개수 제한 없음, 관절이 표준 위치로 옮겨짐) | custom |
| `bones` | `{"모델 뼈 이름": "파트"}`. 비워 두면 이름으로 자동 대응 | |
| `joints` | `{"파트": [x, y, z]}` 관절 위치 직접 지정 (모델 좌표) | 뼈 원점 |
| `cockpit` | `[x, y, z]` 조종석 (모델 좌표). 없으면 이름이 `cockpit` 인 로케이터, 그것도 없으면 머리 바로 위 | |
| `textures` | `{"모델 속 텍스처 이름": "파일.png"}` 텍스처 바꾸기 | |
| `glow_bones` | 빛나게 할 뼈 이름 목록 | |
| `voxel` | OBJ 를 복셀로 바꿀 때 한 칸 크기 (m). 크게 하면 요소 수가 줄어듦 | 0.4 |
| `melee_stance` | 근접 자세로 서기 | false |
| `beam_color` | 빔·발광 색 `RRGGBB` | FF6FC4 |
| `weapons` | `{"1"~"5": ["종류", "표시 이름", {"src": "발사 위치"}]}` | |
| `abilities` | `{"speed", "boost", "step", "damage", "fly"}` (custom 골격만) | 1, 1, 7.4, 1, true |
| `poses` | `{"자세 이름": {"파트": [rx, ry, rz]}}` 자세 직접 지정 (도, 모델 축) | |
| `anim_sign` | 애니메이션 회전이 반대로 보일 때 축별 부호 `[1, 1, 1]` | |
| `transform` | 변신 (아래) | 없음 |
| `combine` | 합체 (아래) | 없음 |

### 파트 이름
`torso` 몸통, `waist` 허리, `head` 머리, `hoodL/R` 어깨 장갑, `uarmL/R` 위팔, `farmL/R` 아래팔, `thighL/R` 허벅지, `shinL/R` 정강이, `footL/R` 발, `rifle` 소총, `saber` 근접 무기 (`blade` 날), `bazooka` 중화기, `shield` 방패, `funnel0~5` 원격 비행체, `wingL/R` 날개, `jet` 추진 화염.

- **L 은 기체의 왼쪽**입니다. 앞이 north 인 모델에서는 −x 쪽입니다.
- 필수 파트는 몸통, 머리, 팔 4개, 다리 6개입니다. 빠진 파트는 그 자리가 비어 보입니다.
- 자동 대응은 뼈 이름의 영어나 한글 단어로 추측합니다. 예: `left_forearm` → farmL, `RightThigh` → thighR, `왼팔` → uarmL.
- 대응되지 않은 뼈의 요소는 가장 가까운 파트에 붙습니다.
- OBJ 에 뼈(o/g)가 없으면 키에 맞춘 사람형 골격으로 자동으로 나눕니다.

### 무장 종류
| 종류 | 무기 |
|---|---|
| `beam` | 빔 |
| `beam2` | 빔 2연발 |
| `beam3` | 빔 3연발 |
| `rapid` | 속사 빔 |
| `mega` | 확산 대구경 빔 |
| `sat` | 초대형 포 |
| `mg` | 기관총 |
| `gat` | 개틀링 |
| `vulcan` | 발칸 |
| `bz` | 바주카 |
| `grenade` | 유탄 |
| `missile` | 미사일 |
| `fist` | 강타 / 돌진 |
| `whip` | 채찍 / 와이어 |
| `flame` | 화염 |
| `funnel` | 원격 비행체. 4번 칸에만, `funnel*` 파트가 있어야 함 |
| `melee` | 근접 무기 휘두르기. 1번 칸에만 |

- 발사 위치(`src`)는 `rifle`, `hand`, `bazooka`, `chest`, `arm`, `head`, `hood`, `leg`, `back` 중에서 고릅니다.
- 핫바 6번은 방패, 7번은 변신, 8번은 합체 아이템입니다. 셋 다 자동으로 들어갑니다.

### 애니메이션 (Blockbench)
| 모델 속 애니메이션 이름 | 게임 속 동작 |
|---|---|
| `walk` | 걷기 (0, ¼, ½, ¾ 지점에서 4장면) |
| `fly` | 비행 |
| `attack`, `attack2` | 근접 공격 |
| `idle` | 대기 |
| `climb` | 오르기 |
| `transform` | custom 변신. 마지막 프레임이 변신 형태이고, ¼·½·¾ 지점이 중간 장면 |
| `transform_walk`, `transform_idle` | 변신 상태에서의 이동 / 대기 |

- 그 밖의 이름은 같은 이름의 엔진 자세로 들어갑니다 (`stand`, `aim` 등).
- 회전 키프레임과 위치 키프레임을 읽습니다.
- 회전 방향이 반대로 보이면 `anim_sign` 으로 축별 부호를 바꿉니다.

## 변신 `transform`
```json
"transform": {"kind": "jet", "name": "비행 형태"}
"transform": {"kind": "custom", "name": "제트기", "move": "fly", "body": [1.5, 82], "speed": [2.0, 1.1]}
```

**`kind` 값**

| 값 | 형태 |
|---|---|
| `jet` | 비행기 |
| `pod` | 어깨 포드를 앞으로 내민 비행기 |
| `tank` | 전차 |
| `sub` | 잠수함 |
| `beast` | 네발짐승 |
| `brute` | 앞몸이 낮은 네발짐승 |
| `custom` | 모델의 `transform` 애니메이션이나 `pose` 를 그대로 씀 |

**custom 전용 옵션**
- `move`: `fly` / `swim` / `ground`
- `gait`: 지상 이동 동작 `roll` / `gallop`
- `body`: [몸통 높이 m, 앞숙임 각도]
- `speed`: [부스트 배율, 순항 배율]

## 합체 `combine`
합체 형태 기체의 mech.json 에 적습니다.
```json
"combine": {"members": ["tr_digger", "tr_hauler", "tr_flyer"], "range": 48, "name": "그랜드 테라"}
```

- `members` 는 2~5기입니다. 첫 번째가 리더입니다.
- 리더에 탑승해 핫바 8번 [합체] 를 쓰면, `range` 블록 안의 구성 기체가 날아와 합쳐집니다. 그 뒤 리더 조종사가 합체 기체에 탑승합니다. 구성 기체의 조종사는 내립니다.
- 합체 기체에서 [분리] 를 쓰면 구성 기체로 돌아갑니다.
- 구성 기체는 다른 팩에 있어도 되지만 같은 빌드에 들어 있어야 합니다. 한 기체는 하나의 합체에만 들어갈 수 있습니다.

## 자동 검사
빌드할 때와 GUI 의 [설정 검사] / [모델 검사] 에서 다음을 확인합니다. 오류가 있는 기체는 빌드에서 빠지고, 나머지 기체는 정상적으로 빌드됩니다.

- **설정:** id 형식과 중복, 이름, 키, 모델 파일, 무장 종류와 칸, 능력 범위, 변신 종류, 합체 구성
- **모델:** 텍스처를 찾을 수 없음, PNG 가 아닌 텍스처, 큐브가 아닌 요소, 크기가 0 인 요소, 빠진 필수 파트, 뼈 대응이 없는 요소
- **크기와 위치:** 관절에서 너무 먼 요소, 표준 골격과의 관절 차이, 조종석 높이
- **한도:** 파트당 요소 수 (1500개 초과는 오류, 600개 초과는 경고), OBJ 밀도, 색 수

결과는 `mechpacks/_import_report.json` 과 GUI 로그에 나옵니다.

## 한도
| 항목 | 한도 |
|---|---|
| 전용 골격(custom) 기체 | 최대 11기. 셰이더가 구분할 수 있는 크기 등급이 17개이고, 그중 6개는 내장 기체가 씀. 넘으면 `standard` 로 바꾸세요 |
| 파트 하나의 요소 | 1500개 |
| 관절에서 요소까지 거리 | 표준 키 22m 기준 약 16칸. 넘으면 custom 은 자동으로 줄여서 표시하고, standard 는 오류 |
| Blockbench 요소 종류 | 큐브만 읽음. 메시는 OBJ 로 내보내서 쓰세요 |
| 골격 형태 | 사람형 골격만 됨 (파트 이름이 위 목록으로 고정) |

## 저작권
남이 만든 모델·텍스처나 원작 디자인을 뽑아 온 파일은 넣지 마세요. 직접 만들었거나 사용을 허락받은 것만 넣으세요. `pack.json` 의 `license` 에 출처를 적어 두세요.
