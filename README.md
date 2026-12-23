# 탑승형 거대 기체 (마인크래프트 Java 26.3)

모드 없이 데이터팩 + 리소스팩으로 동작합니다. 원작 기체 226기(ν건담, 사자비, 대형 기체 6기 포함), 함선 24척, 오리지널 기체 80기와 외부 팩 예제 5기 (모두 335), 우주시설 30곳이 들어 있습니다.

모든 기체는 덧댄 장갑판, 관절 축, 손가락, 추진구 같은 세부 모양이 들어간 고세밀 모델입니다 (자바·베드락 같음).

## 설치
**가장 쉬운 방법 (모드 하나):** Fabric Loader 0.20.1 이상 (26.3) + Fabric API 를 깔고, `완성본/자바/gundam-java-1.4.0.jar` 하나만 `mods` 폴더에 넣습니다. 데이터팩·리소스팩·장갑 블록·탭이 모두 jar 안에 들어 있어 아래 1~3 단계가 필요 없습니다 (데이터팩 폴더 방식과 같이 쓰지 마세요).
베드락은 `완성본/베드락/gundam-bedrock-0.16.1.mcaddon`, Create 애드온(NeoForge 1.21.1)은 `완성본/create 애드온/` (설명: `완성본/설치법.txt`). 결과물은 빌드 스크립트로 만들어지며 GitHub Release 에 올립니다.

모드 없이 쓰려면:
1. `nu_gundam_resourcepack` 폴더 → `%APPDATA%\.minecraft\resourcepacks\` 에 복사 → 게임 설정 > 리소스 팩에서 켜기
2. `nu_gundam_datapack` 폴더 → `%APPDATA%\.minecraft\saves\<월드>\datapacks\` 에 복사
3. 월드를 나갔다가 다시 열기 (우주 차원 때문에 처음 한 번은 `/reload` 로 안 됩니다)

업데이트했을 때: 게임을 다시 시작하거나 `/reload` 후 F3+T. 이미 소환된 기체는 자동으로 새 버전으로 교체됩니다.

### 건담 장갑 블록 (선택)
블록 추가는 모드로만 가능해서 Fabric 이 필요합니다. 건담 자체는 이 모드 없이도 동작합니다.
- Fabric Loader 0.20.1 이상 (26.3), Fabric API, `gundarium_mod/gundarium-blocks-1.3.0.jar` 를 `mods` 폴더에 넣습니다.
- 장갑 24색, 방열 장갑 24색, 빛나는 사이코 프레임 3색. 크리에이티브의 "건담 장갑 블록" 탭에 있습니다.
- 경도 7 (철 블록 5), 폭발 저항 60 (철 블록 6). 철 곡괭이 이상으로 캐야 나옵니다.
- 제작: 철 주괴 8개로 구리 주괴 1개를 둘러싸면 흰색 장갑 4개. 다른 색은 석재 절단기에서 바꿉니다.

### 크리에이티브 탭 "건담 기체"
같은 모드에 335기 전부가 머리 아이콘으로 들어 있습니다. 아이템을 우클릭하면 앞쪽에 소환되고, 설명에 무장별 대미지와 체력이 나옵니다. 탭은 모드라서 Fabric 이 필요합니다(탭 화면의 2쪽).

## 서바이벌 제작법
- 기체마다 작업대 제작법이 하나씩 있고, 결과물은 **기체 키트**입니다. 땅에 우클릭하면 소환되고 키트는 사라집니다. 모드 없이 데이터팩과 리소스팩만으로 됩니다.
- 철이나 구리를 처음 얻으면 제작법 책에 전부 나타납니다. 전체 표: [제작법.md](제작법.md)
- **모드가 있으면** 키트 제작법이 전용 재료를 쓰는 판으로 바뀌고, 완성품은 "건담 기체" 탭의 소환 아이템입니다. 재료는 크리에이티브 "건담 재료" 탭에 있습니다.
  - 건다리움 합금: 철 주괴 4 + 구리 주괴 4 + 레드스톤 1 → 4개
  - 건다리움 장갑판: 합금 4 → 3개 / 무버블 프레임: 합금 4 + 피스톤 1
  - 미노프스키 핵융합로 Mk.I~V: 합금 4 + 등급 재료 2(구리 블록, 철 블록, 금 블록, 다이아몬드, 네더라이트 주괴) + 레드스톤 블록. 강한 기체일수록 높은 등급
  - 키트: [장갑판][머리 부품][장갑판] / [1번 무장][핵융합로][2번 무장] / [프레임][세계관][프레임]

## 도색
- 새로 만든 기체는 회색(도색 전)입니다. 기체를 **염료를 들고 우클릭**하면 지금 고른 도색 부위가 그 색이 됩니다(염료 1개 소모, 크리에이티브는 그대로).
- 도색 부위는 기체마다 많이 쓰인 장갑 색 3가지(주 색, 보조 색, 포인트 색)입니다. **웅크리고 염료로 우클릭**하면 다음 부위로 넘어갑니다. 뼈대, 관절, 빛나는 부분은 칠해지지 않습니다.
- 반딧불 먹물 주머니: 원작 색으로 / 점토 덩이: 다시 회색으로
- ν건담·사자비도 같은 방법으로 칠합니다. 합체 기체는 앞장선 기체의 칠을 이어받고, 분리하면 되돌려 받습니다.
- 베드락은 기체 전체에 한 가지 색을 덧입힙니다(부위 구분 없음). 염료, 반딧불 먹물 주머니, 점토 덩이 쓰는 법은 같습니다.
- 배치: 윗줄 = 기체 색 염료 / 머리 부품 / 염료, 가운뎃줄 = 격투 무장 / 동력 / 사격 무장, 아랫줄 = 뼈대 / 세계관 재료 / 뼈대
- 셀수록 비쌉니다: 구리 블록 < 철 블록 < 금 블록 < 다이아몬드 < 네더라이트 주괴 + 네더의 별

## 오리지널 기체 80기
이름·외형·색·무장을 모두 새로 만든 기체입니다. 네 진영에 20기씩 있고 키는 14~27m 입니다.

| 명령 | 기능 |
|---|---|
| `/function ms:list` | 진영별 목록 (채팅에서 이름을 누르고 Enter 를 치면 소환) |
| `/function ms:summon/<id>` | 바로 소환 (예: `ms:summon/ae_halcyon`) |
| `/function ms:remove` | 가장 가까운 기체 제거 (ν건담, 사자비 제외) |
| `/function ms:terrain_on` / `ms:terrain_off` | 폭발 무기의 지형 파괴 켜기 / 끄기 (기본: 끔) |

조종법과 핫바 1~5번은 아래 "조종"과 같습니다. 무기가 4개인 기체는 빈 번호 없이 앞에서부터 채워집니다.

### 변신 (29기)
변신 기체는 핫바 6번에 "변신" 아이템이 들어옵니다. 들고 우클릭하면 약 1.2초 동안 팔다리를 접으며 변신하고, 다시 우클릭하면 인간형으로 돌아옵니다. 변신 중에는 공격할 수 없습니다.

| 형태 | 움직임 |
|---|---|
| 비행 | 공중에 떠서 빠르게 이동, 좌우 이동 때 기체가 기울어짐. 스페이스 상승, 위/아래를 보며 전진하면 상승/하강 |
| 잠항 | 비행과 같은 조작. 물속에서 빠르고 물 밖에서는 느림 |
| 전차 | 무릎을 접어 낮게 앉고 궤도로 주행, 포를 앞으로 겨눔 |
| 맹수 | 네 발로 달림 |

변신한 상태에서도 무기를 그대로 쓸 수 있고, 1번 근접 무기는 몸으로 들이받는 동작이 됩니다.

### 바이가르 공업연맹: 공장과 공성 기계에서 따온 중장갑
| 기체 | id | 키 | 변신 |
|---|---|---|---|
| 케틀로어 | `vg_kettle` | 17m | - |
| 안빌로드 | `vg_anvil` | 20m | 전차 |
| 스멜터 | `vg_smelter` | 18.4m | - |
| 롱배로우 | `vg_longbarrow` | 19m | 전차 |
| 모르타크 | `vg_mortarch` | 21.5m | - |
| 벌와크 | `vg_bulwark` | 22.5m | 전차 |
| 스프로켓 | `vg_sprocket` | 14.6m | - |
| 데릭 | `vg_derrick` | 20.4m | 전차 |
| 신더잭 | `vg_cinder` | 16.2m | - |
| 발라스트 | `vg_ballast` | 23.5m | - |
| 갠트리 | `vg_gantry` | 25.5m | 전차 |
| 틴더박스 | `vg_tinderbox` | 15.4m | - |
| 퍼로우 | `vg_furrow` | 17.6m | - |
| 가벨 | `vg_gavel` | 19.6m | - |
| 러스트킹 | `vg_rustking` | 24.5m | - |
| 파일런 | `vg_pylon` | 18.8m | - |
| 쿼리맨 | `vg_quarry` | 16.8m | 전차 |
| 클라리온 | `vg_clarion` | 20.8m | - |
| 파운들링 | `vg_foundling` | 14.4m | 전차 |
| 콜 그라눔 | `vg_colossus` | 27m | 전차 |

### 에테리온 비행단: 곤충·새·연에서 따온 고속 비행
| 기체 | id | 키 | 변신 |
|---|---|---|---|
| 제피리아 | `ae_zephyr` | 17.2m | 비행 |
| 만티스카 | `ae_mantis` | 18.2m | - |
| 할시온 | `ae_halcyon` | 17.8m | 비행 |
| 랜턴모스 | `ae_lantern` | 16.4m | - |
| 케스트럴 안 | `ae_kestrel` | 18.6m | 비행 |
| 카이트 세라 | `ae_kite` | 19.2m | - |
| 에어롤드 | `ae_valkyr` | 20.2m | - |
| 허니컴 | `ae_drone` | 15.6m | - |
| 아로우헤드 | `ae_arrowhead` | 17.6m | 비행 |
| 큐뮬로 | `ae_cumulus` | 21.4m | - |
| 자이로나 | `ae_gyre` | 18m | 비행 |
| 페탈리스 | `ae_petal` | 16.8m | - |
| 스트라토폴드 | `ae_stratos` | 22.4m | 비행 |
| 윌로위스프 | `ae_wisp` | 15m | - |
| 코르세어 벨 | `ae_corsair` | 19m | 비행 |
| 스위프트폴 | `ae_swift` | 16m | 비행 |
| 몬순 라자 | `ae_monsoon` | 23m | - |
| 고서머 | `ae_gossamer` | 17m | - |
| 윙드 크레스트 | `ae_paladin` | 21m | - |
| 엠피레아 | `ae_empyrea` | 26m | - |

### 카르낙 투기회: 투기장과 짐승에서 따온 근접 격투
| 기체 | id | 키 | 변신 |
|---|---|---|---|
| 레티아르 | `kr_retiar` | 17.8m | - |
| 무르밀로 강 | `kr_murmil` | 19.8m | - |
| 래비린토스 | `kr_minotaur` | 22.6m | 맹수 |
| 자칼 세트 | `kr_jackal` | 18.4m | 맹수 |
| 홍련 나찰 | `kr_oni` | 20.6m | - |
| 매미장군 | `kr_cicada` | 19.4m | - |
| 엘 코메타 | `kr_lucha` | 18.8m | - |
| 스콜피라 | `kr_scorpio` | 17.4m | 맹수 |
| 할리퀸 노트 | `kr_harlequin` | 16.6m | - |
| 테라코트 | `kr_golem` | 21.8m | - |
| 늑대왕 파르 | `kr_lupine` | 19m | 맹수 |
| 파로스 검투기 | `kr_pharos` | 23.4m | - |
| 나가리스 | `kr_serpent` | 18.2m | - |
| 북극성 타고 | `kr_drum` | 17m | - |
| 라이노그라드 | `kr_rhino` | 21m | 맹수 |
| 에스파다 루 | `kr_duelist` | 17.6m | - |
| 삼면 아수 | `kr_idol` | 22m | - |
| 벽호 사냥꾼 | `kr_gecko` | 15.2m | 맹수 |
| 묘지기 모른 | `kr_gravedigger` | 20m | - |
| 카르나크 대왕 | `kr_champion` | 26.8m | 맹수 |

### 탈라스 심해함대: 잠수복·배·바다 생물에서 따온 수륙 양용
| 기체 | id | 키 | 변신 |
|---|---|---|---|
| 배티스 | `th_bathy` | 18m | - |
| 아비살 | `th_abyssal` | 21m | 잠항 |
| 만타라 | `th_mantara` | 19.2m | 잠항 |
| 노틸레온 | `th_nautil` | 20m | - |
| 크러스토어 | `th_crustac` | 22.2m | - |
| 메두셀 | `th_medusal` | 18.8m | - |
| 킬홀 | `th_keelhaul` | 21.6m | - |
| 코랄리스 | `th_coralis` | 17.4m | - |
| 오르칸 | `th_orcan` | 20.8m | 잠항 |
| 등대지기 | `th_sentinel` | 23.6m | - |
| 퍼퍼돔 | `th_puffer` | 16m | - |
| 트리톤 코르 | `th_triton` | 22.8m | - |
| 다이버벨 | `th_diverbell` | 14.8m | - |
| 레비아손 | `th_leviath` | 25.2m | 잠항 |
| 세일마스터 | `th_sailmaster` | 19.6m | - |
| 글레이시어 | `th_glacier` | 22m | - |
| 일렉시온 | `th_eelion` | 17.8m | 잠항 |
| 버블러 | `th_bubbler` | 15.2m | - |
| 타이드콜러 | `th_tidecaller` | 20.4m | - |
| 크라케노르 | `th_krakenor` | 27m | 잠항 |

## 원작 기체 218기
건담 시리즈에 나온 기체를 이 팩의 부품으로 다시 만든 것입니다 (공식 모델이 아니며, 모양과 무장은 단순화했습니다). ν건담과 사자비를 더하면 220기입니다.

- 소환: `/function ms:list` 에서 세계관을 고르거나 `/function ms:summon/<id>` (예: `ms:summon/unicorn`)
- 조종법은 아래 "조종"과 같고, 56기는 변신합니다(아래).
- 게임 속 키는 6단계 크기 중 가장 가까운 것으로 맞춥니다 (약 14~26m). 그래서 워돔(원작 40m)은 작게, 월터 건담(11m)은 크게 나옵니다.

### 원작 기체의 변신 (56기)
핫바 6번 "변신"으로 바꿉니다. 비행 형태는 스페이스로 상승하고, 아래를 보며 전진하면 하강합니다. 원작의 변형 과정을 그대로 재현한 것이 아니라 형태별 변신 동작을 만들어 쓴 것입니다.

| 형태 | 기체 id |
|---|---|
| 비행 | zeta, zz, penelope, xi_gundam, wing_gundam, wing_zero, epyon, airmaster, airmaster_burst, ashtaron, ashtaron_hc, heavens_sword, aegis, rising_freedom, kyrios, arios, union_flag, flag_custom2, brave, age2_normal, age2_double_bullet, age2_dark_hound, gafran, baqto, zedas, zeydra, mack_knife, g_arcane, elf_bullock, aries, wing_zero_ew(네오 버드), muttowoooo(MA), flat(대기권 재돌입) |
| 잠항 | mermaid_gundam, kapool |
| 네발 포격 | flauros |
| 고속 보행 | eagail |
| 트루퍼 (미끄러지듯 달림) | kimaris_trooper |
| 방어 구형 (껍질로 몸을 감쌈) | walter_gundam |
| 분리해서 비행 | turn_x(온몸 분리), force_impulse(체스트·레그 플라이어), legilis(코어), age3_normal, age3_orbital, age3_fortress(코어 파이터) |

#### 모습이 바뀌는 변신 (11기)
같은 변신 아이템을 우클릭하면 약 1초 동안 힘을 모은 뒤 모델과 무장, 체력이 통째로 바뀝니다. 다시 우클릭하면 돌아옵니다. 남은 체력은 비율 그대로 옮겨 갑니다.

| 기체 id | 변신 | 달라지는 점 |
|---|---|---|
| unicorn, banshee | 디스트로이 모드 | 장갑이 열리고 사이코 프레임이 빛남. 대미지 +25%, 체력 +15% |
| god_gundam | 하이퍼 모드 | 금빛, 등의 빛 고리, 석파천경권. +25%, +15% |
| shining_gundam | 슈퍼 모드 | 금빛, 전개된 장갑, 샤이닝 핑거 소드. +25%, +15% |
| nobel_gundam | 버서커 모드 | 머리카락이 부채처럼 펼쳐짐. +25%, +15% |
| devil_gundam | 최종 진화 | 촉수와 가시, 초거대 빔포. +25%, +15% |
| master_gundam | 노멀 모드 (망토) | 붉은 망토로 온몸을 감쌈. 대미지 -10%, 체력 +20% |
| virtue | 장갑 분리 (나드레) | 겉장갑을 벗은 날씬한 몸. 체력 -15% |
| seravee | 분리 (세라핌) | 등의 세라핌이 되어 싸움. 체력 -15% |
| oo_raiser | 오라이저 분리 | 오라이저가 머리 위에서 따라옴. 대미지와 체력 -10% |
| raphael | 세라비 II 분리 | 등의 큰 장비가 떨어져 따라옴. 체력 -15% |

### 우주세기 18기
유니콘 건담 `unicorn`, 밴시 `banshee`, 크시 건담 `xi_gundam`, Z 건담 `zeta`, ZZ 건담 `zz`, 하이뉴 건담 `hinu`, 나이팅게일 `nightingale`, 시난주 `sinanju`, 크샤트리아 `kshatriya`, 큐베레이 `qubeley`, 백식 `hyaku_shiki`, 건담 Mk-II `gundam_mk2`, 퍼스트 건담 `rx78`, 샤아 전용 자쿠 II `char_zaku`, 자쿠 II `zaku2`, 구프 `gouf`, 페넬로페 `penelope`, 건담 F91 `f91`

### 미래세기 20기
갓 건담 `god_gundam`, 샤이닝 건담 `shining_gundam`, 마스터 건담 `master_gundam`, 데빌 건담 `devil_gundam`, 드래곤 건담 `dragon_gundam`, 건담 맥스터 `gundam_maxter`, 건담 로즈 `gundam_rose`, 볼트 건담 `bolt_gundam`, 노벨 건담 `nobel_gundam`, 라이징 건담 `rising_gundam`, 건담 슈피겔 `gundam_spiegel`, 구룡 건담 `kowloon_gundam`, 데스 아미 `death_army`, 제우스 건담 `zeus_gundam`, 존 불 건담 `john_bull_gundam`, 월터 건담 `walter_gundam`, 건담 헤븐즈 소드 `heavens_sword`, 머메이드 건담 `mermaid_gundam`, 네로스 건담 `neros_gundam`, 아수라 건담 `ashura_gundam`

### 애프터 워 20기
건담 X `gundam_x`, 건담 더블 X `gundam_dx`, 건담 X 디바이더 `gundam_x_divider`, 건담 레오파드 `leopard`, 건담 레오파드 디스트로이 `leopard_destroy`, 건담 에어마스터 `airmaster`, 건담 에어마스터 버스트 `airmaster_burst`, 건담 버사고 `virsago`, 건담 버사고 체스트 브레이크 `virsago_cb`, 건담 아슈타론 `ashtaron`, 건담 아슈타론 허밋 크랩 `ashtaron_hc`, 베르티고 `bertigo`, 건담 벨페고르 `belphagor`, GX 비트 `gx_bit`, 도트리스 `daughtress`, 제니스 카이 `jenice_kai`, 크라우다 `crouda`, 라스베트 `rasveht`, 도트리스 네오 `daughtress_neo`, 페브랄 `febral`

### 애프터 콜로니 20기
윙 건담 제로 `wing_zero`, 윙 건담 제로 EW `wing_zero_ew`, 윙 건담 `wing_gundam`, 건담 에피온 `epyon`, 건담 데스사이즈 헬 `deathscythe_hell`, 건담 데스사이즈 `deathscythe`, 건담 샌드록 `sandrock`, 건담 샌드록 커스텀 `sandrock_custom`, 셴롱 건담 `shenlong`, 알트론 건담 `altron`, 건담 헤비암즈 `heavyarms`, 건담 헤비암즈 커스텀 `heavyarms_custom`, 톨기스 `tallgeese`, 톨기스 II `tallgeese_ii`, 톨기스 III `tallgeese_iii`, 리오 `leo`, 에어리즈 `aries`, 서펜트 `serpent`, 건담 제미나스 01 `geminass_01`, 바이에이트 `vayeate`

### 정력(턴에이) 20기
턴에이 건담 `turn_a`, 턴 X `turn_x`, 카풀 `kapool`, 코린 전용 카풀 `kapool_corin`, 볼자논 `borjarnon`, 가반 군니 전용 볼자논 `borjarnon_gavane`, 스모 `sumo`, 플랫 `flat`, 워돔 `wodom`, 밴디트 `bandit`, 마히로 `mahiroo`, 즈산 `zssan`, 이게일 `eagail`, 무토우 `muttowoooo`, 곳조 `gozzo`, 갓윈 `godwin`, 캐논 일레후트 `cannon_illefuto`, 워킹 덤플링 `walking_dumpling`, 벨로나 `bellona`, 제트 스트림 `jet_stream`

### 코즈믹 이라 20기
프리덤 건담 `freedom`, 스트라이크 프리덤 건담 `strike_freedom`, 마이티 스트라이크 프리덤 건담 `mighty_sf`, 스트라이크 건담 `strike`, 에일 스트라이크 건담 `aile_strike`, 데스티니 건담 `destiny`, 데스티니 건담 Spec II `destiny_spec2`, 저스티스 건담 `justice`, 인피니트 저스티스 건담 `infinite_justice`, 아카츠키 건담 `akatsuki`, 포스 임펄스 건담 `force_impulse`, 건담 아스트레이 레드 프레임 `astray_red`, 블리츠 건담 `blitz`, 듀얼 건담 `duel`, 이지스 건담 `aegis`, 버스터 건담 `buster`, 프로비던스 건담 `providence`, 스트라이크 느와르 `strike_noir`, 라이징 프리덤 건담 `rising_freedom`, 자쿠 워리어 `zaku_warrior`

### 서기(더블오) 20기
건담 엑시아 `exia`, 더블오 건담 `oo_gundam`, 더블오 라이저 `oo_raiser`, 더블오 퀀터 `oo_quanta`, 건담 듀나메스 `dynames`, 건담 큐리오스 `kyrios`, 건담 버체 `virtue`, 세라비 건담 `seravee`, 켈딤 건담 `cherudim`, 아리오스 건담 `arios`, 라파엘 건담 `raphael`, 아르케 건담 `arche`, 오 건담 `o_gundam`, 건담 아스트레아 `astraea`, 건담 어발란체 엑시아 `avalanche_exia`, 건담 엑시아 리페어 II `exia_repair2`, 유니온 플래그 커스텀 II `flag_custom2`, GN-X IV `gnx_iv`, 브레이브 지휘관용 `brave`, 유니온 플래그 `union_flag`

### 어드밴스드 제너레이션(AGE) 20기
건담 AGE-1 노멀 `age1_normal`, 건담 AGE-1 타이터스 `age1_titus`, 건담 AGE-1 스패로 `age1_spallow`, 건담 AGE-1 그란사 `age1_glansa`, 건담 AGE-2 노멀 `age2_normal`, 건담 AGE-2 더블 불릿 `age2_double_bullet`, 건담 AGE-2 다크 하운드 `age2_dark_hound`, 건담 AGE-3 노멀 `age3_normal`, 건담 AGE-3 포트리스 `age3_fortress`, 건담 AGE-3 오비탈 `age3_orbital`, 건담 AGE-FX `age_fx`, 가프란 `gafran`, 바크토 `baqto`, 제다스 `zedas`, 제이드라 `zeydra`, 파르시아 `farsia`, 베이간기어 `vagan_gear`, 건담 레기르스 `legilis`, 제노아스 `genoace`, 아델 `adele`

### 포스트 디재스터(철혈) 20기
건담 발바토스 `barbatos`, 건담 발바토스 루프스 `barbatos_lupus`, 건담 발바토스 루프스 렉스 `barbatos_lupus_rex`, 건담 구시온 `gusion`, 건담 구시온 리베이크 `gusion_rebake`, 건담 구시온 리베이크 풀 시티 `gusion_fullcity`, 건담 키마리스 `kimaris`, 건담 키마리스 트루퍼 `kimaris_trooper`, 건담 키마리스 비다르 `kimaris_vidar`, 건담 비다르 `gundam_vidar`, 건담 바엘 `bael`, 건담 플라우로스 `flauros`, 건담 아스타로트 `astaroth`, 그레이즈 `graze`, 그레이즈 아인 `graze_ein`, 슈발베 그레이즈 `schwalbe_graze`, 그림게르데 `grimgerde`, 레긴레이즈 줄리아 `reginlaze_julia`, 백련 `hyakuren`, 헬름비게 린카 `helmwige_reincar`

### 애드 스텔라(수성의 마녀) 20기
건담 에어리얼 `aerial`, 건담 에어리얼 개수형 `aerial_rebuild`, 건담 캘리번 `calibarn`, 건담 르브리스 `lfrith`, 건담 르브리스 울 `lfrith_ur`, 건담 르브리스 손 `lfrith_thorn`, 건담 파렉트 `pharact`, 건담 슈바르제테 `schwarzette`, 다릴발데 `darilbalde`, 디란자 `dilanza`, 구엘 전용 디란자 `dilanza_guel`, 디란자 솔 `dilanza_sol`, 미카엘리스 `michaelis`, 베길베우 `beguir_beu`, 베길펜데 `beguir_pente`, 하인드리 슈투름 `heindree_sturm`, 조워트 `zowort`, 츄츄 전용 데미 트레이너 `demi_trainer`, 데미 바딩 `demi_barding`, 건드 노드 `gundnode`

### 리길드 센추리(G레코) 20기
G-셀프 `g_self`, G-셀프 우주용 팩 `g_self_space`, G-셀프 어설트 팩 `g_self_assault`, G-셀프 퍼펙트 팩 `g_self_perfect`, G-아르케인 `g_arcane`, G-루시퍼 `g_lucifer`, 몬테로 `montero`, 그리모어 `grimoire`, 헤카테 `hecate`, 스페이스 자하남 `space_jahannam`, 엘프 불럭 `elf_bullock`, 우샤 `wuxia`, 맥 나이프 `mack_knife`, 카바칼리 `kabakali`, 다하크 `dahack`, G-라흐 `g_rach`, 렉텐 `recten`, 캐트시 `catsith`, 가이트라슈 `ghaitrash`, 모란 `moran`

## 외부 기체 팩 (직접 만든 모델 추가)
직접 만들었거나 사용 권한이 있는 모델을 `mechpacks/` 에 넣으면 빌드할 때 자동으로 들어갑니다. 소스 코드는 고치지 않습니다.

- **불러올 수 있는 모델:** Blockbench `.bbmodel`, Blockbench Java `.json`, `.obj`. OBJ 는 복셀 블록으로 바뀝니다.
- **기체별 설정:** 이름, 텍스처, 뼈 → 파트 대응(자동 추측), 관절, 애니메이션, 조종석 위치, 무장 5칸, 능력(속도·부스터·발판 높이·공격력·비행), 변신, 합체
- **GUI:** `python source/mech_studio.py`. 팩 만들기, 모델 불러오기, 모든 설정 편집, 설정·모델 검사, 미리보기 렌더, 전체 빌드, 테스트 인스턴스 동기화를 할 수 있습니다.
- **예제:** `python source/make_sample_pack.py` 를 실행하면 오리지널 예제 팩 "테라 구조대" 5기가 생깁니다.
  - 3기가 합체하면 그랜드 테라가 됩니다.
  - 플라이어는 직접 만든 비행 변신을 씁니다.
  - 바스티온은 OBJ 를 자동으로 나눈 기체입니다.
- 소환은 `/function ms:list` 의 팩 이름 아래, 또는 `/function ms:summon/<id>`.
- 형식, 파트 이름, 애니메이션 이름, 한도: [mechpacks/README.md](mechpacks/README.md)
- 게임 중에 팩을 읽는 방식이 아니라 **빌드할 때** 변환합니다. 팩을 바꾼 뒤에는 빌드하고 `/reload` 하세요.

## ν건담 / 사자비 명령어
| 명령 | 기능 |
|---|---|
| `/function nu:summon` | 앞쪽 16블록에 소환 |
| `/function nu:remove` | 가장 가까운 ν건담 제거 |
| `/function sz:summon` / `sz:remove` | 사자비 소환 / 제거 |
| `/function nu:terrain_on` / `terrain_off` | 바주카 지형 파괴 켜기 / 끄기 (기본: 끔). 사자비 미사일은 `sz:` |

## 조종
발 근처를 우클릭하면 무릎을 굽히고, 가슴에서 내려온 와이어를 타고 올라가 탑승합니다. 내릴 때도 와이어로 내려옵니다(공중이거나 변신 상태면 바로 내림). 1인칭은 모니터로 보는 듯한 조종석 화면이고 탑승할 때 화면이 켜지는 연출이 있습니다. 1인칭에서는 조종석이, 3인칭(F5)에서는 건담이 보입니다.

| 키 | 동작 |
|---|---|
| WASD / 마우스 | 이동 / 방향 전환 (높이 7블록까지는 자동으로 넘어감) |
| 스페이스 | 상승 |
| Ctrl + 이동 | 부스트 |
| 1~5 | 무기 전환 |
| 우클릭 | 공격 |
| F | 방패 들어올리기 |
| Shift | 하차 |

- 무기를 든 팔과 머리가 바라보는 방향을 자동으로 따라갑니다(위아래 60도까지).
- 걸을 때 발밑의 대상은 밟기 대미지, 높은 곳에서 내려앉으면 착지 대미지를 받습니다.
- 대미지는 기체마다 다릅니다. 무장 아이템 설명에서 볼 수 있고, 표는 `source/stats.py` 에 있습니다.

## 장비
탑승하면 핫바 1~5번과 보조손에 들어오고, 내리면 원래 있던 아이템으로 돌아옵니다.

| 칸 | 무기 | 공격력 | 특징 |
|---|---|---|---|
| 1 | 빔 사벨 | 84 | 전방 반경 11블록, 2연격 |
| 2 | 빔 라이플 | 56 | 0.5초 간격 |
| 3 | 뉴 하이퍼 바주카 | 98 | 반경 8블록 폭발, 1.5초 간격 |
| 4 | 핀 판넬 | 36 | 6기가 14초간 분리되어 64블록 안의 적대적 몹을 자동 공격, 투사체 제거 |
| 5 | 60mm 발칸 | 8 | 연사 |
| 보조손 | 실드 | - | 날아오는 투사체를 자동으로 막음 |

### 사자비
| 칸 | 무기 | 공격력 | 특징 |
|---|---|---|---|
| 1 | 빔 토마호크 | 84 | 전방 반경 11블록, 2연격 |
| 2 | 빔 샷 라이플 | 78 | 0.8초 간격 |
| 3 | 확산 메가입자포 | 133 | 복부에서 발사, 2.5초 간격 |
| 4 | 판넬 | 36 | 6기가 14초간 자동 공격, 투사체 제거 |
| 5 | 실드 미사일 | 91 | 반경 8블록 폭발, 3초 간격 |
| 보조손 | 실드 | - | 날아오는 투사체를 자동으로 막음 |

근접 무기와 직접 쏘는 무기는 동물과 주민도 맞습니다. 여러 발을 동시에 맞으면 피해는 한 번만 들어갈 수 있습니다.

## 체력
- 기체마다 체력이 다릅니다. 위력이 센 기체, 큰 기체, 근접 기체일수록 튼튼합니다. ν건담과 사자비를 포함한 표는 `source/stats.py` 의 `hp`, 크리에이티브 탭 설명에도 나옵니다.
- 조종 중에는 화면 아래에 `내구 현재 / 최대` 가 나옵니다. 화살, 폭발, 몹, 다른 기체의 공격이 모두 기체에 들어가고 조종사는 다치지 않습니다.
- F 로 방패를 들면 피해가 절반입니다. 15초 동안 안 맞으면 1초에 1%씩 회복합니다. 30% 아래면 경고가 뜹니다.
- 0이 되면 폭발하고 조종사는 자동으로 탈출합니다. 빈 기체도 부서집니다.

## 함선 24척
목록의 "함선" 세계관 (`/function ms:list`). 타는 법은 기체와 같고(와이어 없이 바로 탑승), 걷지 않고 떠서 움직입니다. 스페이스로 오르고, 아래를 보며 나아가면 내려갑니다. 무장은 주포, 부포, 미사일, 대공 기관포입니다.

화이트 베이스 `white_base`, 아가마 `argama`, 넬 아가마 `nahel_argama`, 라 카이람 `ra_cailum`, 레우루라 `rewloola`, 무사이 `musai`, 사라미스 `salamis`, 마젤란 `magellan`, 가란시엘 `garencieres`, 라비앙 로즈 `la_vie_en_rose`, 가루다 `garuda`, 프리덴 `freeden`, 솔레이유 `soleil`, 아크엔젤 `archangel`, 이터널 `eternal`, 미네르바 `minerva`, 프톨레마이오스 `ptolemaios`, 프톨레마이오스 2 `ptolemaios2`, 디바 `diva`, 메가파우나 `megafauna`, 이사리비 `isaribi`, 해머헤드 `hammerhead`, 피스밀리온 `peacemillion`, 리브라 `libra`

## 대형 기체 6기
사이코 건담 `psycho_gundam`, 네오 지옹 `neo_zeong`, 알파 아질 `alpha_azieru`, 덴드로비움 `dendrobium`, 디스트로이 건담 `destroy_gundam`, 하슈말 `hashmal`. 다른 기체보다 1.5~1.8배 크고 튼튼합니다.

## 디스트로이 모드, 사이코 필드
- 유니콘과 밴시는 핫바 7번(변신)으로 디스트로이 모드가 됩니다. 정면 카메라 앞에서 발·정강이 → 허벅지·허리 → 팔 → 어깨·몸통 → 머리 순서로 하얀 장갑이 차례로 서서히 벌어지고(자바·베드락 모두) 안쪽 사이코 프레임이 빛나며 키가 7등신에서 8등신으로 늘어납니다.
- 5분 뒤 저절로 풀리고(30초, 10초 전에 알림) 6초 동안 앞이 안 보입니다. 이때는 조종석 디스플레이도 꺼졌다가 다시 켜집니다. 1인칭 모니터에는 NT-D 표시가 뜹니다.
- 디스트로이 모드에서는 핫바 8번 아이템(사이코 필드)이 생깁니다. 사용하면 반지름 16블록 방어막이 펴지고, 밖에서 쏜 탄을 막고 기체 대신 피해를 받습니다. 감응과 에너지는 화면 아래에 나옵니다.
- 방어막을 켠 유니콘과 밴시가 48블록 안에 함께 있으면 공명해 반지름 30블록의 큰 방어막이 됩니다. "각성 준비"가 뜨면 한 번 더 사용해 15초 동안 각성합니다(초록으로 빛나고 회복).

## 변신, 분리, 합체 연출
- 변신, 모습이 바뀌는 변신, 합체, 분리 때는 잠시 기체 정면에서 보는 카메라로 바뀝니다. 끄기: `/function ms:cine_off` (켜기 `ms:cine_on`). 베드락은 `/scriptevent gundam:cine off`
- 분리하는 기체(턴 X, 포스 임펄스, 레길리스, AGE-3, 더블오 라이저, 라파엘, 세라비)는 핫바 8번의 유닛 아이템을 들고 있으면 이동키가 떨어져 나간 유닛을 움직이고 우클릭이 유닛의 사격입니다. 모드가 있으면 방향키로도 움직입니다.
- 구름(높이 192) 위에서 빠르게 오르내리면 화면이 떨립니다.
- 무기를 식히는 중에 누른 우클릭은 기억했다가 준비되면 쏩니다.

## 손상과 잔해
- 내구가 80, 65, 45, 25, 12% 아래로 내려갈 때마다 한 단계씩 망가집니다. 처음에는 그을음과 금이 생기고, 이어서 방패, 팔, 어깨, 마지막에 머리가 떨어져 나가며, 3단계부터 연기와 불꽃이 납니다.
- 회복하면 모습이 되돌아옵니다. 떨어진 부위와 파괴된 기체의 잔해는 땅에 그대로 남습니다.
- 잔해 치우기: `/function ms:debris/clear` (베드락 `/scriptevent gundam:clear`)

## 우주
- 기체를 타고 높이 300 까지 올라가면 우주로 넘어갑니다. 조종은 그대로 이어집니다.
- 우주에는 중력이 없습니다. 스페이스로 상승, 앞으로 가면서 위나 아래를 보면 그쪽으로 오르내립니다. 바닥 가까이(높이 10 아래)까지 내려가면 지상으로 돌아옵니다.
- 행성 8개(달, 화성, 구름이 있는 지구형 행성, 금성, 줄무늬 목성, 고리가 있는 토성, 얼음 행성, 용암 행성)가 1260블록마다 되풀이되고, 사이에 광석이 든 소행성이 떠 있습니다. 착륙할 수 있습니다.
- 행성 찾기: 우주에서 `/locate biome ms:mars` (moon, earth, venus, jupiter, saturn, ice, lava). 걸어서 가 보려면 `/function ms:space/go`
- 내려서 걸으면 중력이 약합니다. 아래로 떨어지면 지상으로 돌아가고 낙하 피해는 없습니다.
- **새 차원은 `/reload` 로는 생기지 않습니다. 월드를 나갔다가 다시 열어야 합니다.** 이때부터 월드를 열 때마다 게임이 "실험적 설정" 경고를 띄웁니다. "알겠으니까 그냥 시작해요!" 를 누르면 됩니다.
- 베드락은 새 차원을 만들 수 없어서 엔드의 하늘을 우주로 씁니다 (아래 "베드락 애드온").

### 우주시설 30곳
우주에서 가까이 가면 처음 한 번 저절로 지어집니다(몇 초). 목록과 이동: `/function ms:site/list` (누르면 이동 명령이 채워짐), `/function ms:site/go/<id>`

그리프스 2 `gryps2`, 메가라니카 `megalanica`, 인더스트리얼 7 `industrial7`, 팔라우 `palau`, 라플라스 `laplace`, 액시즈 `axis`, 아 바오아 쿠 `abaoaqu`, 솔로몬 `solomon`, 루나 II `luna2`, 자브로 `jaburo`, 솔라 시스템 `solar_system`, 솔라 레이 `solar_ray`, 네오 재팬 콜로니 `neo_japan`, 바지 `barge`, D.O.M.E. `dome`, 제네시스 `genesis`, 레퀴엠 `requiem`, 메사이어 `messiah`, 헬리오폴리스 `heliopolis`, 플랜트 `plant`, 유니우스 7 `junius7`, 아르테미스 `artemis`, 메멘토 모리 `memento_mori`, 궤도 엘리베이터 `orbital_elevator`, 라 그라미스 `la_gramis`, 캐피털 타워 `capital_tower`, 비너스 글로브 `venus_globe`, 플랜트 쿠에타 `plant_quetta`, 콰이어트 제로 `quiet_zero`, 아스티카시아 학원 `asticassia`

모양은 원작을 참고해 블록으로 새로 만든 것이며 크기와 세부는 단순화했습니다.

## 베드락 애드온
`bedrock/gundam.mcaddon` (104MB) 을 열면 베드락 에디션에 설치됩니다. 자바와 같은 335기가 모두 들어 있습니다.
- 월드 설정에서 행동 팩과 리소스 팩을 둘 다 켭니다. 크리에이티브의 장비 탭에 세계관별 "건담 기체" 묶음(머리 아이콘 생성 알)이 있고, 아이템 탭에 "건담 재료" 묶음이 있습니다. `/summon gundam:zeta` 로도 부릅니다. id 는 자바의 `ms:summon/<id>` 와 같습니다.
- 서바이벌 제작법은 자바에서 모드가 있을 때와 같습니다(전용 재료 사용). 철 사슬 자리만 끈(목줄)으로 바뀝니다.
- 건담 장갑 블록 51종(자바 모드와 같은 그림)이 크리에이티브 건축 탭에 있습니다. 철 주괴 8 + 구리 주괴 1 → 흰 장갑 4개, 다른 색은 석재 절단기로 바꿉니다.
- 상호작용하면 와이어로 탑승합니다. 이동키 이동, 점프 상승, 아이템 사용 공격, 핫바 1~5 무장, 6 방패, 7 변신, 8 합체/분리 · 분리 유닛 · 사이코 필드, 9 시점 전환(조종석 / 추적 카메라), 웅크리기 하차
- 변신 형태는 보는 쪽으로 날아가고, 점프가 부스트입니다.
- 자동 조준, 기체별 대미지와 체력(회복, 손상 경고, 파괴 폭발과 탈출), 밟기, 착지 충격, 변신 86기, 합체 1조, 모니터 느낌의 조종석이 들어 있습니다.
- 1인칭(조종석)에서도 손에 든 무기가 보입니다.
- 기체끼리는 서로 뚫고 지나가지 못하고, 부서진 파편과 잔해는 발이나 탄에 차여 밀려납니다.
- 쏠 때 총구 섬광(기체의 빔 색), 불꽃, 연기가 나오고, 빔과 실탄은 빛나는 꼬리를, 로켓은 연기 궤적을 남깁니다.
- 폭발은 기본으로 지형을 부수지 않습니다. `/scriptevent gundam:terrain on` 으로 켭니다.
- 손상과 잔해, 디스트로이 모드(5분, 실명, NT-D 화면), 사이코 필드, 정면 카메라, 분리 유닛 조종, 함선, 구름 위 떨림도 자바와 같습니다.
- 우주: 높이 300 위로 올라가면 엔드의 하늘로 갑니다(무중력, 아래를 보며 나아가면 내려감). 엔드에서 높이 5 아래로 내려가면 지상 높이 288 로 돌아옵니다. 가운데 드래곤 섬은 피해서 도착합니다.
- 엔드의 하늘에 우주시설 30곳과 작은 행성 8개가 있고 가까이 가면 기둥마다 지어집니다. 목록 `/scriptevent gundam:sites`, 이동 `/scriptevent gundam:site <id>`
- **아직 실제 베드락 게임에서 실행해 보지 않았습니다.** 확인한 것은 Mojang 검사 도구(오류 0), 스크립트 형식 검사, 파일 참조 점검, 모델·조종석 렌더까지입니다.
- 기체 텍스처를 모두 합치면 약 320MB 라 Mojang 의 권장 메모리를 넘습니다. 휴대폰처럼 메모리가 적은 기기에서는 `bash source/build_bedrock.sh zeta rx78 ...` 처럼 원하는 기체만 넣어 작게 만들 수 있습니다.

## 알아둘 점
- 1인칭에서 건담을 숨기는 기능은 26.3 전용 셰이더입니다. 다른 버전에서는 자동으로 꺼집니다.
- 건담은 탑승자의 1인칭에서만 사라집니다. 다른 사람도 조종석과 같은 높이에서 가까이 붙으면 일부가 투명하게 보일 수 있습니다.
- 효과음은 공개 음원(CC0)을 잘라 섞은 것입니다. 모터·유압·금속음·비프는 쓰지 않습니다. 출처는 `source/snd_src/LICENSE.txt`, 소리별 크기와 들리는 거리는 `source/sounds.py` 의 `LV` 표에서 바꿉니다.

## 폴더
- `blender/` : 원본 모델(`.blend`, `.glb`), 텍스처, 렌더
- `screenshots/` : 마인크래프트용 모델 파일을 블렌더에서 재현한 이미지 (게임 화면 캡처가 아님). 단 `screenshots/game/` 은 실제 게임 화면
- `bedrock/` : 베드락 애드온 → `source/build_bedrock.sh`, 점검 `check_bedrock.py`, 미리보기 `bedrock_preview.py`
- `gundarium_mod/` : 블록 모드와 소스 → `source/build_mod.sh`
- `source/` : 생성 스크립트. 기체별 형상 `mech_nu.py` `mech_sazabi.py`, 공용 포즈 `model.py`, 조종석 화면 `screens.py`, 동작 `datapack.py` → `bash source/build.sh` (ν건담·사자비, 이어서 오리지널까지)
- 원작 기체: 설계 `source/units/{uc,fc,aw,ac,cc,ce,ad,ag,pd,as_,rc}.py`. 세계관 목록은 `classes.py` 의 `BUILTIN`
- 오리지널 기체: 설계 `source/units/{vg,ae,kr,th}.py`, 부품 `orig.py` `frame.py`, 변신 `transform.py`, 동작 `ms_engine.py` → `bash source/build_ms.sh`, 점검 `python source/check.py`
- 외부 기체 팩: 팩 `mechpacks/`, GUI `source/mech_studio.py`, 가져오기 `ms_import.py`(Blender), 형식·검사 `mechpack.py`, 크기 등급 `classes.py`, 예제 `make_sample_pack.py`
- `test_instance/` : 런처의 "NU Gundam Test" 전용 게임 폴더

## Create 애드온 (NeoForge 1.21.1)
`create_addon/` (빌드: `bash source/build_create.sh`). 건다리움 장갑 블록 52종과 기체 제작 재료 8종을 넣고, Create 가 있으면 기계 제작법이 켜집니다.
- 섞기 (블레이즈 버너 가열): 철 주괴 2 + 구리 주괴 2 + 레드스톤 1 → 건다리움 합금 3
- 압착: 합금 1 → 장갑판 1
- 기계 제작대: 무버블 프레임 (축 + 장갑판 + 정밀 기계 장치 → 2), 핵융합로 Mk.I~V (5x5, 장갑판 + 전자관 + 등급 재료 + 레드스톤 블록 → 2)
- 분쇄: 장갑 블록 → 합금 2 (+50% 1)
- 1.21.1 에는 기체 모델에 필요한 아이템 칠 기능이 없어 탑승 기체는 들어 있지 않습니다.
