# Maya Python Tools — Rigging · Facial · Pipeline Automation

**Autodesk Maya / 게임 파이프라인용 Python 툴 모음** — 리깅 · 모델링 · 페이셜 작업 자동화 스크립트와
독립 실행(standalone) Qt 앱을 직접 설계·개발한 포트폴리오 저장소입니다.

> 작성자: **Ji Hun Park (Junny)** · Technical Artist / Rigging & Pipeline Tools Developer
> 최근 갱신: 2026-12-17 · 툴 폴더 **83개**(템플릿·구버전 포함, **현행 68종**) · 공용 프레임워크 1개

---

## 🇬🇧 At a glance (English summary)

A portfolio of **production-grade Python tooling for Autodesk Maya and game pipelines**, written and
maintained by **Ji Hun Park (Junny)**, a Technical Artist focused on rigging, facial, and pipeline automation.

It contains **72 tool folders (57 actively maintained)** spanning two architectures — **in-Maya
`maya.cmds` / PySide UIs** and **standalone PySide (Qt) desktop apps** — built on a **shared framework**
(reusable widgets, theming, path management, undo handling, drag-&-drop installers).

Domains include character **rigging** (FKIK, control rigs, skin weight transfer & geodesic binding,
constraint conversion, curve-driven lip/eyelid setups, **whole-hierarchy rig mirroring** that rebuilds
skin weights, constraints, clusters and arbitrary node graphs on the opposite side), **facial / MetaHuman** (RBF solver → blendshape
auto-connection, PoseWrangler corrective extraction from Houdini cloth caches, blendshape authoring),
**deformation R&D** (skinning decomposition ported from EA's *Dem Bones* paper, TPS/RBF mesh wrapping
across different topologies, baked secondary motion), **animation tooling** (key transfer/mirror/bake,
curve filters, deterministic seamless noise nodes, staggered follow-through), **modeling & mesh**
(blendshape editor, mesh diagnostics/repair, normal-space inflate), **Maya → Unreal Engine bridging**
(KawaiiPhysics, Control Rig constraint & item-array node text generation), and **standalone pipeline utilities** (file/version
manager with reference-lineage graphs, auto-backup, path launcher, startup automation).

Every Maya-side behaviour is verified **headlessly with `mayapy`** before it ships, and each tool carries
its own usage guide in [`JUN_All/docs/`](JUN_All/docs/) alongside a dated [`WORKLOG.md`](JUN_All/docs/WORKLOG.md).

👉 **New here? Start in [`JUN_All/`](JUN_All/)** — the active framework and all current tools.
A narrative work summary lives in
[`JUN_All/docs/portfolio/portfolio_EN.md`](JUN_All/docs/portfolio/portfolio_EN.md).

---

## 💡 이런 문제를 풉니다 (What these tools solve)

| 아티스트의 반복 작업 | 툴이 만든 결과 |
|---|---|
| RBF 포즈마다 의상 주름 코렉티브를 손으로 맞추기 **(포즈 × 관절)** | 후디니 캐시에서 **일괄 추출 + RBF 자동 연결** (`A00280`) |
| 마야 리그를 언리얼로 옮기려 노드를 하나씩 만들기 | 리그 데이터를 읽어 **UE 노드 텍스트 생성 → 그래프에 `Ctrl+V`** (`A00080` · `A00260` · `A00350`) |
| 본마다 물리 세팅을 반복 입력 | KawaiiPhysics 노드 · 데이터 에셋 **대량 생성** (`A00080`) |
| 입술·눈꺼풀을 프레임마다 손으로 다물리기 | 어트리뷰트 두 개로 **끝에서 중앙으로 지퍼처럼** 다무는 셋업 (`A00170` Seal) |
| 애니메이션 메시(알렘빅)를 보고 스킨 웨이트를 손으로 추정 | 논문 알고리즘을 이식해 **웨이트·본 애니메이션을 수치로 분해** (`A00430`) |
| 토폴로지가 다른 메시에 형태를 옮기려 정점을 수동 이동 | 커브 가이드 기반 **TPS 래핑 + 표면 투영** (`A00420`) |
| 찰랑임을 잡으려 시뮬레이션 세팅·캐시·리타게팅 | 솔버 없이 **관성을 키로 굽기**(게임 에셋 친화) (`A00410`) |
| 조인트마다 `zro > con > ctl > tgt` 컨트롤러 계층을 손으로 쌓기 | 체인을 리스트업하면 **계층 + 컨스트레인트를 한 번에** (`A00460`) |
| 디포머가 붙은 메시에서 페이스를 지우면 타겟들과 어긋남 | 지우기를 **중립 셰이프로 옮겨** 타겟·웨이트·멤버십까지 반영 (`A00290` Bake Delete) |
| 바람 셋업을 걸면 체인 30개부터 재생이 30fps 아래로 | 표현식 적분을 걷어내 **재생 144~202배**(결과 회전값은 동일) (`A00390_V03`) |

---

## ✨ 주요 툴 (Highlights)

> 스크린샷/데모는 순차적으로 추가할 예정입니다. (이미지 자리: `JUN_All/docs/assets/`)

### 페이셜 / MetaHuman
- **`A00090_ConnectionBuilder`** — MetaHuman 페이셜 리그의 **RBF 솔버 → 드라이버 → 블렌드셰이프**
  어트리뷰트 연결을 규칙(JSON) 기반으로 자동화. PySide 앱, core/ui 분리 설계.
- **`A00280_correctiveFromCache`** — MetaHuman **RBF(PoseWrangler) 의상 주름 코렉티브**를 후디니
  Alembic 캐시에서 **일괄 추출**. (타겟수 × 관절수) 수동 반복을 버튼 하나로 대체.
- **`A00290_BSTool`** — blendShape 편집(**마야 기본 Shape Editor 대체**). 소스 가중합을 다른 타겟과
  최종 리깅 메시에 일괄 반영하는 **Mix Targets**, 디포머 뒤에 남은 `deleteComponent` 를 중립 셰이프로
  옮겨 **리그 전체(타겟 · 스킨 웨이트 · 디포머 멤버십)에 반영**하는 **Bake Delete** 탭.
- **`A00100_jsonEditor_MH`** — MetaHuman용 JSON 정렬·편집 도구.
- **`A00540_JaliLipSync`** — **음성 → JALI 립싱크**. 짝 저장소 [`JUN_JALI`](https://github.com/elom1213/JUN_JALI)(VisemeNet 포크,
  더블클릭 설치 + 스탠드얼론 wav → 비짐 변환기)가 만든 커브를 JALI 리그(`CNT_JaLi` · `CNT_PHONEMES` · `CNT_COARTIC`)에 키로.
  씬 fps 샘플 · 매핑 json · 오디오 노드. 원본 모델의 **추론 무작위성(dropout 상수)** 을 찾아 결정적 모드로.
- **`A00550_PoseMapper`** — 음소 어트리뷰트(예: JALI `JALI_IN`) → **블렌드셰이프 포즈** 관계를 슬라이더로 만들고(Solo preview · 지금 결과 Capture)
  json 으로 저장해 **아무 노드 쌍에 다시 연결**. 둘째 탭은 `blendWeighted` 의 **weight 원소가 빠진 input**(계산은 1.0, UI 엔 안 보임)을 찾아 고친다.
- **`A00560_JaliBatch`** (standalone) — 변환 결과 폴더(대사 N 개) → 대사마다 **JALI 컨트롤러를 레퍼런스하고 키를 베이크한 클립 `.mb`**.
  mayapy 워커 한 프로세스(실패 클립은 건너뛰고 계속 · 취소는 클립 경계), 도장 + 매니페스트, Validate(`failedEdits` · 도장 mtime) · Repath. 코어는 공용 `Framework/jali`.
- **`A00570_JaliReview`** — 아바타 + 클립 **레퍼런스** 검수 씬. 다음 대사는 레퍼런스 교체뿐, 레퍼런스 커브 편집은 **Save Clip Edits**(`saveReference`)로 클립에.
  미저장 편집을 들고 교체하면 마야가 시각을 24 fps 기준으로 다시 환산하는 버그를 실측으로 잡아 교체를 막는다. `ARKIT_OUT` → 블렌드셰이프 별칭 연결.

<!-- ![ConnectionBuilder](JUN_All/docs/assets/A00090_ConnectionBuilder.png) -->

### Unreal Engine 연동 (Maya → UE 브릿지)
> 언리얼 노드는 **텍스트로 붙여넣기가 가능**하다는 점을 이용해, 마야 씬의 리그 데이터를 읽어
> **UE 노드 텍스트를 생성 → 클립보드 복사 → 그래프에 `Ctrl+V`** 하는 변환기 3종.

- **`A00080_KWI_creator_V03`** — Unreal **KawaiiPhysics** AnimGraph 노드(base·세팅·LOD)를 템플릿 치환으로
  대량 생성. 마야에서 선택한 타깃 본 목록을 읽어 노드를 자동 배치하고, **Bone Constraints Data Asset**
  텍스트도 생성(Constraints 탭).
- **`A00260_ConstraintConverter`** — 마야 **컨스트레인트 세팅 → 언리얼 Control Rig Parent/Position/Rotation
  Constraint** 노드로 변환. 축별 필터 · 자동 가로 배치 · 노드 간 ExecutePin(RigVMLink) 연결까지 생성.
- **`A00350_ArrayCreator`** — 마야 오브젝트 리스트 → Control Rig **Item Array 노드**(`TArray<FRigElementKey>`)
  텍스트로 변환. Element Type 지정, 순서 조정(Up/Down/Reverse).
- **`A00320_ARKitCurveTool`** — Unreal `Add ARKit Curves to Skeleton` 동작을 분석해 마야 측에서 재현.

### 리깅 (Rigging)
- **`A00145_RigConnect`** — 리깅 연결 통합 툴(Match · Matrix Constraint · Connect Closest ·
  스킨 웨이트→컨스트레인트 · 오프셋 그룹 생성 · **Constraint Transfer / Target Edit** ·
  이름이 비슷한 어트리뷰트를 찾아 잇는 **Match from Source**).
  **Mirror** 탭은 계층을 통째로 반대쪽으로 미러하면서 **스킨 웨이트 · 컨스트레인트 · 클러스터 ·
  컨스트레인트가 아닌 임의의 노드망**까지 다시 세운다(YZ/XY/XZ · Behavior / Orientation /
  **Reflect**).
- **`A00170_driverTool`** — 드라이버 셋업 통합 툴. **Remap Value · Spherical Eye · AttachCrv · Stretch ·
  Seal** 탭. 엣지 루프에서 커브·널·컨트롤러·조인트를 한 번에 만드는 **Edge Loop 드라이버 셋업**,
  함수(선형/시그모이드) 기반 **Stretch**, 입술을 끝에서 중앙으로 다무는 **Seal(지퍼)** 를 포함.
- **`A00275_skinTool_V01`** — 스킨 범용 툴(**Weights / Bind / Edit / Select** 4카테고리 · 기능 12).
  **Expand Bind**(엣지 루프 기준 측지 거리 균등 바인드) · **Move Joints** ·
  **Edit Mesh**(웨이트를 그대로 둔 채 바인드된 메시를 수정) · **Transfer**(Target mode 에 예전 Classic 2버튼 UI 포함) · **Update Bind Pose** ·
  **Copy Weights**(같은 메시 안에서 버텍스 → 버텍스, `Blend` 0~1 로 실리는 정도 조절) ·
  **Smooth**(Kangaroo SkinCluster>Smooth 를 플러그인 없이 이식) ·
  **Flood**(Kangaroo SkinCluster>Flood 이식, 같은 이름 조인트가 있어도 동작, Get Bound Joints · Add Influence).
- **`A00650_SegmentSkin`** — 조인트마다 **plane** 을 두고 메시를 조인트별 구역으로 나눠 **바인딩**(Kangaroo Segments 의 Create · Mirror · SkinCluster 를
  원본 코드 없이 재구현). 원본의 `skeleton` 그룹 · `jnt_` 접두사 조건 없이 **리스트한 조인트만**, 같은 이름 조인트가 여러 계층에 있어도 동작.
  원본과 같은 `Kangaroo` 분할(대조 시험 모든 버텍스 일치) + 손보지 않은 plane 으로도 맞는 **`Auto`**(가까운 뼈 + plane 경계, 실씬 바디 0.13 초) ·
  Exclude Joints · Mirror · Preview · undo 되는 웨이트 쓰기(19,709 vtx 1.0 초).
- **`A00460_ControllerTool`** — 조인트 체인에서 `zro > con > ctl > tgt` **FK 컨트롤러 계층**을 만들고
  조인트를 그 계층에 컨스트레인트(Bone Chain / Bone Root 모드).
- **`A00270_skinMigrate` / `A00020_move_skineWeightTool`** — 스킨 웨이트 이동·전이(토폴로지 다른 메시).
- **`A00130_ControlRig`** — 컨트롤 리그 생성. **V02 는 씬에 템플릿 조인트를 놓고 굽는 방식으로 재설계 중**
  ([계획서](JUN_All/docs/plans/A00130_ControlRig_V02_plan.md)). ·
  **`A00120_FKIK` / `A00190_FKIK_General_Tool`** — FK/IK 스위칭·베이크.
- **`A00060_jointTool_V03`** — 조인트 작업 통합(카테고리 5 × 기능 12). 커브/분할 생성 · 트위스트 Aim ·
  **IK Edit**(ikHandle·폴 벡터 컨스트레인트를 **설치한 채로** 본 체인 수정) ·
  **Create IK**(체인 다수에 ikHandle + 폴 벡터 컨스트레인트 일괄 생성).
- **`A00010_humanIKTool_V02`** — HumanIK 캐릭터라이제이션. **Mirror** 탭이 한쪽 슬롯을 읽어
  반대쪽 조인트와 **Custom Rig 컨트롤러**까지 자동 할당.

### 디폼 R&D (알고리즘 이식)
- **`A00430_DemBone`** — EA SEED 의 **Dem Bones**(*Smooth Skinning Decomposition with Rigid Bones*,
  Le & Deng 2012) 를 마야로 이식. 애니메이션 메시와 조인트를 비교해 **스킨 웨이트 / 본 애니메이션**을
  풀어 준다(Solve Weights · Solve Transforms · Refine · Decompose 4모드, numpy 솔버).
  **원본 코드에 의존하지 않고 논문·알고리즘만 읽어 새로 작성.**
- **`A00420_Wrapper`** — 토폴로지가 다른 두 메시를, **커브 쌍 가이드**를 근거로 래핑(Wrap3D 대응).
  **TPS 워프 + 표면 투영** 2단계.
- **`A00410_SecondaryMotion`** — FK 체인의 **관성(찰랑임)** 을 언리얼 KawaiiPhysics 방식으로 계산해
  **키 애니메이션으로 굽는다**. 마야 시뮬레이션 솔버(nucleus/nHair)를 쓰지 않아 게임 에셋에 그대로 사용.

### 애니메이션 · 모델링 · 메시
- **`A00110_animTool_V02`** — 애니메이션 키 통합 툴(카테고리 8 × 기능 14+). 키 복사/미러/베이크 ·
  Follow · Fill Keys · 구간 한정 Euler Filter · **Stagger Offset**(팔로우스루) ·
  **Curve Filters**(Smooth / Intensity / Interp, 쿼터니언 처리로 짐벌 점프 방지) ·
  **Noise**(결정론적 · 심리스 노이즈를 내보내는 노드) · Graph Focus ·
  애니메이션 레이어 작업 — **Merge Layers**(프레임 구간 안에서만 병합, 월드 보존) ·
  **Counter Layer**(글로벌 레이어가 바꾼 자식의 월드 위치·회전을 되돌리는 보정 레이어,
  **Stationary spans only** = 발이 땅을 짚어 정지하던 구간만 고정) · Cut Keys to Layer 의 **Keep Result**.
- **`A00630_MotionPathEditor`** — 오브젝트 · 조인트의 프레임별 위치를 **뷰포트에 경로로 그리고, 경로 위 키를 끌어 애니메이션을 고친다**
  (블렌더 Editable Motion Paths 의 아이디어를 코드 없이 독자 구현). 부모 공간만 한 번 굽고 자기 키는 커브를 직접 계산해,
  편집 갱신이 **마야 Editable Motion Trail 보다 약 70~90배 빠르다**(1,000 프레임 0.002초 대 0.15초). 드래그 한 번 = Ctrl+Z 한 번.
- **`A00640_AttrSlider`** — 고른 노드의 **채널박스 어트리뷰트를 슬라이더로** 조절한다(blendShape 는 타겟 웨이트). FBX 에서 온 일본어 이름(`FBXASC…`)은
  풀어서 보이고, 범위가 없는 어트리뷰트(예: WindTool liteDriver)는 저장한 범위 > 소프트 > 하드 > 자동 순서로 슬라이더 끝을 정한다. 드래그 한 번 = Ctrl+Z 한 번.
- **`A00660_MayaUITheme`** — **마야 전체 UI 색을 툴 테마(qss)로 바꾸고 원래대로 되돌린다**. 원본 스타일시트를 앱 프로퍼티에 보관해
  리로드 · 테마 바꿔 끼우기 뒤에도 정확히 복원하고, `Colors only` 로 크기 선언을 빼 마야 배치를 지킨다. 마야를 켜면 늘 기본 UI.
- **`A00670_MoviePlane`** — **mp4 를 끌어다 놓고 Create 한 번이면 마야 프레임마다 영상 한 장면이 보인다**(이미지 플레인). ffmpeg 로 씬 fps 에 맞춘
  jpg 시퀀스를 영상 옆 `movie_cache/` 에 뽑아 재사용하고, 시작 프레임은 숫자 하나 · 소리 · 재생 범위까지. 씬 fps 를 바꿔도 프레임이 어긋나지 않는다.
- **`A00180_abSymMesh`** — 메쉬 대칭/블렌드셰이프(OpenMaya 재구현).
- **`A00300_meshDoctor`** — 메시 **읽기전용 진단 + 안전 원클릭 수정**(배치 진단 요약 테이블, JSON/TXT 로그).
- **`A00380_MeshTool`** — **MeshDoctor**(A00300 이식) · **Peak**(노말 방향 팽창/수축, 후디니 peak 노드 개념) ·
  **Match**(좌 Source / 우 Targets · **By Weight** 스킨 웨이트 마스크) · **Quad Patch**(구멍을 쿼드 그리드로) · **LOD**(재생용 저폴리 프록시, polyReduce 대비 ~12배) 탭.
- **`A00400_CurveTool`** — 커브 생성·편집·표시(**Create / Edit / Display**). 엣지 덩어리마다 커브 ·
  월드 위치를 순서대로 잇는 **From Points** · 커브를 따라 납작한 NURBS 서피스를 만드는 **Ribbon** ·
  CV 수가 달라도 모양을 따라가는 **Wrap** · 고른 CV 실시간 **Smooth** · 컨트롤 셰이프 편집(피벗 기준
  Scale/Move/Rotate · **Line Width** · 메시에 묻힌 컨트롤러를 늘 위에 그리는 **Always Draw On Top**).
- **`A00390_WindTool_V03`** — 본 체인에 위상이 어긋난 싸인 파형을 넣어 **바람에 일렁이는** 애니메이션 생성
  (Sine · Chain Wave · Chain Wave Lite). V03 은 드라이버마다 붙던 표현식 적분을 걷어내
  **재생이 V02 대비 144~202배**(결과 회전값은 실측 동일).
- **`A00480_FileTool`** — 파일 입출력 · 경로 · 레퍼런스 툴(**Export / Import / Path / Reference** 탭). `A00040_file_exporter_V02` 화면과
  quickTool 의 File · Import option 버튼을 한 창에 모으고, 씬 폴더를 Export Path 에 바로 채우는 `Scene` 버튼, ARKit **CSV** ·
  모캡 FBX **Exact Rotation** 임포트, 현재 씬의 레퍼런스를 **중첩 트리**(파일 이름 / 전체 경로 보기)와 **노드 그래프**(A00211 데이터 ·
  A00210 Lineage 노드 그대로, Export 로 A00210 에)로 보는 **Reference** 탭을 더했다.
- **`A00040_file_exporter_V02`** — 타입 필터 기반 익스포트 자동화. · **`A00050_uvTool_V02`**(PySide 이식, 규칙 위반을 사유와 함께 로그), **`A00030_quickTool_V02`**(레거시 퀵툴의 PySide 재작성), **`A00200_CSV_tool`**.

### 씬 / 선택 · 네이밍 유틸
- **`A00310_SearchTool`** — 오브젝트를 **타입 · 이름 · 씬에서의 상태**로 골라 선택(Type / Token / Rules 탭).
  규칙은 레지스트리에 데이터로 모여 있어 **함수 하나 + 등록 한 줄**이면 늘어난다. · **`A00340_SelectionTool`** — 자주 쓰는 선택 세트를 버튼·프로파일로 재선택(버튼별 색 지정).
- **`A00360_SortTool`** — 월드 X/Y/Z·이름·타입 기준 정렬 + 아웃라이너 재정렬. · **`A00330_NamingTool`** — 토큰 규칙 리네임 · Set Rename · Copy Name ·
  Quick Rename(**Insert**: n 번째 자리에 글자 삽입 + 미리보기).
- **`A00440_SetTool`** — 컴포넌트 세트끼리의 **집합 연산**(합집합 · 교집합 · 차집합 + 씬 선택 기준 분할). ·
  **`A00450_manipulatorTool`** — 이동/회전/스케일 **매니퓰레이터 축 굵기**를 슬라이더로 라이브 조절.
- **`A00470_MaterialTool`** — 메시에 붙은 **머티리얼 이름이 명명 규칙(JSON 프로파일)에 맞는지 진단** +
  틀린 토큰마다 고칠 이름 제안(리포트는 클립보드로).
- **`A00250_SceneMemo`** — 오브젝트별 메모를 씬에 저장.

### 독립 실행(Standalone) / in-Maya PySide 앱
- **`A00210_FileManager`** — 파일/버전 매니저(파일 참조관계 **Lineage 그래프 시각화**, Remote Git ↔ Local/NAS Source Mode, 폴더 구조 캡처·재생성, **Maya > Reference**(레퍼런스 일괄 임포트) · **Maya > Export**(세트 규칙으로 솎아 **베이크 → FBX**, mayapy 워커)). · **`A00211_RefLineage`** — 씬 reference → Lineage 내보내기(같은 스캐너로 `A00480` Reference > Lineage 가 그래프를 툴 안에서 바로 보여 준다).
- **`A00220_BackupTool`** — 지정 파일 **주기적/저장 시점 자동 백업**(크래시 대비). · **`A00240_PathTool`** — 자주 쓰는 폴더를 버튼/프로파일로 빠르게 열기 + **경로 트리**(이름·경로 필터, Shift 로 한꺼번에 펼치기, 경로 복사).
- **`A00009_JUN_Tools_Loader`** — 마야 **셸프 구성을 프로파일로 저장**하고 다른 PC 에서 골라 불러오기(셸프마다 Overwrite / Create 확인, 읽기 전용 Default = 공장 셸프) + 프로파일 전용 git 저장소 **Pull / Push**. 아이콘 동봉 · JUN 툴 경로 토큰으로 다른 PC 에서도 같은 버튼. Maya 2023+.
- **`B00000_License_Checker`** — 릴리즈 툴 라이선싱의 첫 조각. 이 PC 에서 **서명된 라이선스 파일(`*.jlic`)을 찾아 유효한지**(서명 · PC 지문 · 만료 · 유예 · 툴 범위)와 그 이유를 알려 준다. 검증은 **순수 파이썬 Ed25519**(마야 파이썬에 설치 불필요), 창 하나에 **진입점 두 개**(마야 셸프 / `mayapy` 스탠드얼론).
- **`B00010_License_Test`** — 릴리즈본의 라이선스 차단을 직접 확인하는 시험 툴. 유효하면 열리고 아니면 막힌다. 셸프 버튼이 드롭한 폴더의 `launch.py` 를 **경로로** 불러, dev 트리가 경로 앞에 있는 개발 PC 에서도 릴리즈 코드가 실행된다.
- **`A00370_ToolLauncher`** — 툴 폴더 경로를 버튼에 담아 JUN 툴을 즉시 실행(PC가 바뀌어도 경로 자동 재매핑).
- **`A00230_StartupTool`** — Windows 로그인 시 폴더 팝업 + standalone 툴 자동 실행.
- PySide 앱은 **PyInstaller로 `.exe` 빌드** 가능.

📖 각 툴의 상세 사용법·구조 문서: **[`JUN_All/docs/`](JUN_All/docs/)** (예: [driverTool](JUN_All/docs/A00170_driverTool.md),
[skinTool](JUN_All/docs/A00275_skinTool_V01.md), [SegmentSkin](JUN_All/docs/A00650_SegmentSkin.md), [DemBone](JUN_All/docs/A00430_DemBone.md),
[Wrapper](JUN_All/docs/A00420_Wrapper.md), [RigConnect](JUN_All/docs/A00145_RigConnect.md),
[animTool V02](JUN_All/docs/A00110_animTool_V02.md), [jointTool V03](JUN_All/docs/A00060_jointTool_V03.md),
[BSTool V02](JUN_All/docs/A00290_BSTool_V02.md), [FileManager](JUN_All/docs/A00210_FileManager.md))
📝 작업 내역 요약(포트폴리오 문구): **[국문](JUN_All/docs/portfolio/portfolio_KR.md)** · **[English](JUN_All/docs/portfolio/portfolio_EN.md)**

---

## 🕒 최근 작업 (Recent highlights)

날짜별 상세 내역은 **[`JUN_All/docs/WORKLOG.md`](JUN_All/docs/WORKLOG.md)** 에 있습니다.

| 시기 | 내용 |
|------|------|
| 2026-12-17 | **`A00210_FileManager` v01.70** — Path Structure 의 `Save` 가 Preview 에서 **체크 해제한 경로(와 그 하위)를 저장하지 않는다**(예전엔 캡처한 전부를 저장), `Skip junction contents` 옵션 — 캡처 중 만난 정션은 폴더 자신만 기록하고 그 아래는 기록하지 않는다. |
| 2026-12-16 | **`A00275_skinTool_V01` v01.60** — Weights > Transfer 가 **고른 버텍스만 계산**(예전엔 `copySkinWeights` 를 메시 전체에 돌린 뒤 선택 밖을 되돌려 써서 선택이 작아도 메시 전체만큼 걸림 — 16 만 버텍스에서 100 개 선택 5.9s → 0.27s), 소프트 셀렉션은 falloff 가 닿는 버텍스만, 결과 웨이트 · undo 는 그대로. |
| 2026-12-15 | **`A00275_skinTool_V01` v01.59** — Migrate A -> B 로그를 초록 `[OK]`(옮긴 쌍 수) / 노랑 `[Warning]`(건너뛴 쌍)으로 나누고 Transfer 에 진행률 팝업, 건너뛴 쌍이 있어도 Remove unused 실행. · **v01.58** — Weights > Migrate A -> B (Native) 에서 A 본과 B 본의 끝 이름이 같으면(다른 그룹 · 네임스페이스만 다른 이름) mesh_b 가 A 본에 남던 것 수정 — 본을 풀패스로 구별, 못 옮긴 쌍은 에러로 알림. |
| 2026-12-14 | **`A00210_FileManager` v01.69** — Profile 콤보에서 공유 프로파일(`[Shared]`)이 맨 위, 그 아래 로컬(각각 이름순). · **`A00240_PathTool` v01.44** — `Copy Names` 탭 → **`Copy Folders`**, Structure `Same as source`(트리 루트 아래 폴더 구조를 목적지에 그대로 — 같은 이름이 `duplicate` 로 빠지지 않음), Flat 에서 이름이 겹치면 만들기 전에 묻기. · **`A00275_skinTool_V01` v01.56** — Weights > Copy Weights 의 `PASTE` 가 Ctrl+Z 한 번에 되돌아간다(`MFnSkinCluster.setWeights` 는 undo 에 안 남아 구간 `setAttr` 로 교체, 붙여넣는 값은 그대로) · **v01.57** — Weights > Transfer 에 **`Blend`**(0 ~ 1, 기본 1): 얼마나 전이할지(`새 = (1 - Blend) x 원래 + Blend x 전이`, 소프트 falloff 와 곱, Native · Kangaroo 모두) + 부분 전이 redo 수정. |
| 2026-12-10 | **`B00010_License_Test` v01.00** · **`B00000_License_Checker` v01.02** — 라이선스 파일을 검사기 창에 **드래그 & 드롭으로 등록**(검사 후 라이선스 폴더로 복사), 릴리즈본의 차단을 개발 PC 에서 확인하는 시험 툴. |
| 2026-12-09 | **`A00210_FileManager` v01.65** — `File Date` 를 Maya 하위탭에서 **최상위 탭**으로 올리고 언리얼 **`.uasset`** 의 수정한 날짜도 바꾼다(FBX 와 같은 `os.utime` — 내용 · 크기 · 만든 날짜 그대로, 읽기 전용 · 읽기로 잡힌 파일도). 시험 41/41. |
| 2026-12-08 | **`B00000_License_Checker` v01.00** — 라이선스 파일 검사기 + 검사 로직 `Framework/license/`(순수 파이썬 Ed25519 서명 검증 · PC 지문 · 만료 · 유예 · 툴 범위) + 발급 CLI `dev/license_issuer`. 마야 셸프 / 윈도우 스탠드얼론 두 진입점. 시험 순수 66 · UI 20. |
| 2026-12-07 | **`A00630_MotionPathEditor` v01.33** — Paths 리스트 행마다 **눈 아이콘**(누르면 그 오브젝트의 경로 보이기 / 숨기기, 고른 행 위면 고른 행 전부) · 제목 줄 `Show All`(전부 토글, 일부 숨김 = 반쯤 체크) · 숨긴 경로는 그리기 · 고르기에서 빠지고 다시 켜면 바로(다시 굽지 않음), 시험 28 · **`A00275_skinTool_V01` v01.50** — Weights > Transfer 의 Mode 에 **Vertex Index**(같은 번호 버텍스끼리, 토폴로지가 같은 메시 · 인플루언스 이름 매칭 · 선택 버텍스 · 소프트 · 1:1 · Kangaroo 도 같은 Mode, Ctrl+Z 한 번), 시험 14 · **`A00009_JUN_Tools_Loader` v01.00 (새 툴)** — 체크한 마야 셸프를 **프로파일로 저장**(New / Rename / Delete, 읽기 전용 Default) · 다른 PC 에서 **불러오기**(셸프마다 Overwrite / Create 팝업, 덮어써도 탭 위치 유지) · 프로파일 저장소 **Pull / Push / Open Folder**, 안 연 탭(버튼 0 개)도 빈 셸프로 저장되지 않게, 시험 59 |
| 2026-12-03 | **소개 문서 → `JUN_Study/PortFolio/003000~` 로 이주**(`docs/intro/` 폐지 · JALI 소개 문구 포함, 저장소 링크는 GitHub URL) · 처음 만든 소개 문서 폴더 `JUN_All/docs/intro/` — 툴마다 처음 쓰는 작업자 안내 + 게임 · 애니메이션 회사 채용 담당자용 강점을 한 문서에 · 첫 문서 `A00630_MotionPathEditor_intro.md`(마야 Motion Trail 대비: 편집 반응 0.15 s → 0.002 s, 속도 그래프 · 스무딩 브러시 · 폴오프 · 매니퓰레이터, English version 포함) · **`A00450_manipulatorTool` v01.04** — Move 슬라이더 굵기가 이동 매니퓰레이터에 안 들어가던 것 수정(툴 전환 알림 순간엔 아직 이전 툴 → 판단을 idle 로) · **`A00670_MoviePlane` 신규 v01.00** — mp4 → 프레임마다 한 장면(ffmpeg 캐시 + 이미지 플레인 expression), 시험 67 |
| 2026-12-02 | **`A00630_MotionPathEditor` v01.31** — 메시 고스트: 카메라를 돌리고 놓을 때마다 고스트를 다시 굽던 것 수정(놓을 때 현재 프레임 모양이 같으면 안 굽기, Vivian 씬 약 1.6 s → 20 ~ 40 ms) · 다시 굽는 동안 예전 고스트 유지 · **v01.32** — Paths 리스트 행 잠금(박스 → 자물쇠, 잠긴 행은 Set Selected · Add · Del · Up · Down 에도 제자리) · **`A00240_PathTool` v01.35 ~ 37** — Shrink 애니메이션 **Path Search**(짙은 남색 화면의 폴더 그래프를 탐색 갈래 3 개가 0.5 ~ 1초 엇갈려 DFS, 찾으면 별 + 금색 경로, 깊이 1 가지를 하나씩 갈아 끼워 탐색이 끊기지 않음) · `View > Shrink Animation` 으로 기존 File Tree 와 선택 · **`A00210_FileManager` v01.62** — Shrink 애니메이션 **Log Replay**(로그 테이프가 끝없이 흐르고 읽힌 줄마다 빛이 파일 카드로 날아가 썸네일 · 제목 · 작업자를 되살림 → ✓ → 카드 기둥, 바퀴 없이 끝없이) · `View > Shrink Animation` 으로 기존 Folder 와 선택 · v01.63 바탕 자두색 · **`A00220_BackupTool` v01.22** — 상태 애니메이션 **Marble**(옵저버 + 디바운스 마블 다이어그램: 저장 구슬 번쩍 → debounce 시계 링, 재저장 = ✕ 취소 → 백업 금색 별) · `View > Status Animation` 으로 공룡과 선택 · 애니메이션별 알고리즘 정리 `docs/Shrink_Animations.md` · **줄인 창 크기 기억** `A00240` v01.38 · `A00210` v01.64 · `A00220` v01.23 — Shrink 뒤 바꾼 창 크기로 다음 Shrink(다시 켜도) · `A00220` v01.24 줄인 창을 넓히면 애니메이션도 끝까지 커짐 · 저장 순간 화면 반짝 · v01.25 Marble 관찰 파형(눈의 빛 자취가 사인 곡선, 저장 = 붉게 튐 · 대기 = 빨라짐 · 백업 = 금빛 펄스) · **`A00030_quickTool_V02` v02.11** — **Select Loop** 탭(리스트의 오브젝트를 차례로 선택 → 해제 반복, Select / Deselect Time · Repeat, undo 큐에 안 쌓음) |
| 2026-12-01 | **`A00110_animTool_V02` v02.67** — 하단 Force Refresh (Fix Viewport) 가 열린 채 남은 undo chunk 를 닫고 꺼진 undo 기록을 켠다(그래프 에디터 드래그가 뷰포트에 안 따라오는 증상, EM 모드 전환으로도 안 풀린 경우 대응 · GUI 확인 대기) · **`A00630_MotionPathEditor` v01.28** — 경로 Range 묶음을 탭 밖으로(Path · Speed 어느 탭에서든 보임) · **v01.29** — 메시 고스트(어니언 스킨): 앞 · 뒤 프레임 메시를 Shaded / Wireframe(템플릿)으로, 페이스 일부만 고스팅, Show 경로/고스트 전환, 경로와 독립 · **v01.30** — 탭을 바꿔도 Paths 리스트 높이 고정 · **`A00060_jointTool_V03` v03.17** — Select / Add Start End 가 버텍스를 찍은 순서대로 · **`A00440_SetTool` v01.08** — Add Objects to Sets 에 Mode `n -> n` / `1 -> n` · **`A00480_FileTool` v01.23** — Export 때 File name 이 비었으면(Set Name 안 누름) 경고 팝업, 아무것도 안 내보냄 · **`A00650_SegmentSkin` 신규 v01.00~09** — Kangaroo Segments(Create · Mirror · SkinCluster) 를 조건 없이 재구현: 조인트마다 plane(유틸 노드 없이 따라감, Delete 키로 삭제) · Exclude Joints · 같은 이름 조인트 안전 · 분할 Auto(가까운 뼈 + plane 경계, 실씬 바디 62/67 · 0.13 s) / Kangaroo(원본과 모든 버텍스 일치) · Mirror · Bind(undo 되는 웨이트 쓰기 19,709 vtx 1.0 s) · Preview · Export/Import · Between Chains · Proxy(면 / plane 에서 자르기), 시험 279 · WORKLOG 2026-11 롤링 |
| 2026-11-30 | **`A00630_MotionPathEditor` v01.16** — 위쪽 컨트롤러(부모 · 컨스트레인트 대상 · 드라이버 · 레이어 가중치)의 키를 고치면 경로가 따라온다: 상류 애님 커브를 기억해 값이 달라진 프레임만 다시 굽기(실제 씬 공간 전환 키 0.34 s / translate 키 0.014 s, 마야 Motion Trail 재계산 0.83 s) · `Follow upstream edits` · 계획서에 재개 진행표 · **v01.18** 체인 분할(키로만 움직이는 위쪽 컨트롤은 커브로 직접 합성, `spear_xx_ctl` 키 0.002 s) · **v01.19~22** Ctrl+Z 뒤 경로 복구(`Debug > Undo probe` 로 GUI 진단 → undo 뒤 마지막 평가 시간이 낡는 마야 동작, 다른 시간 한 번 먼저 평가) · **v01.23~24** 보기 전용(View) 모드(경로마다 View / Edit, 새 경로 기본 View, 지금 모드 버튼 연한 빨강) · 컨스트레인트 · 표현식으로 움직이는 대상 경로가 틀렸던 것 수정 · **v01.25** 키가 아닌 수정(키 없는 값 · 오프셋 · 연결 · IK/FK 전환)도 경로가 따라온다 · **v01.26** 무거운 다시 굽기를 나눠서(편집 직후 멈춤 0.31 → 0.037 s) · **v01.27** 그래프 에디터에서 키를 끄는 동안에도 경로가 따라온다 · **`A00110_animTool_V02` v02.65** — 하단 `Force Refresh (Fix Viewport)`: 그래프 에디터 편집이 프레임을 옮겨야 보이는 상태를 진단 + 단계적 복구(평가 그래프 재구축 · blend dgdirty · 현재 프레임 재평가, undo 큐 밖, Shift+Click = 진단만) · **v02.66** View > Graph Focus `Range` = 재생 구간(playbackOptions)으로 보기 · 값 맞추기 |
| 2026-11-27 | **`A00210_FileManager` v01.60** — Path Structure 의 저장된 구조를 File Manager 프로파일에서 독립(저장소 루트 `path_structures/`, 모든 프로파일 · PC 가 같은 목록) · 사용자 카테고리(New Category · Rename · Delete · Move To) · 그 폴더만 올리는 탭 전용 Pull / Push · 일회성 이전 스크립트 |
| 2026-11-26 | **`A00540_JaliLipSync` v01.04** — Options 를 `Default` / `Smooth` 탭으로, Smooth 탭 = Apply 로 거는 Phonemes · Coartic · JaLi 키를 A00110 Curve > Filters > Smooth 와 같은 수식으로 다듬어 건다(기본 켜짐 · 50, Amount · Iterations · Strength 조절) — 수식은 공용 `Framework/core/curve_smooth.py` 로 승격 · **`A00275_skinTool_V01` v01.49** — Weights > Flood 의 `Add Influence` 뒤 그 조인트들을 리스트에서 선택(바로 Flood 하면 그 조인트만) |
| 2026-11-25 | **`A00275_skinTool_V01` v01.48** — Weights > Flood 의 Joints 리스트를 계층으로(아웃라이너 순서 + `└` 들여쓰기) · `Select in List`(씬에서 고른 조인트를 리스트에서 선택 → 그 조인트만 Flood, 같은 이름 구별) — 공용 TSL 에 select_by_nodes · arrange(depths) 추가 · **`A00480_FileTool` v01.22** — Reference > Default `Import`(고른 레퍼런스를 씬으로 임포트, 언로드는 로드 후, `Include nested` 로 중첩까지, undo 안 됨 확인 창) · **`A00210_FileManager` v01.59** — Path Structure 에서 체크 해제한 폴더는 하위까지 Recreate 제외(막힌 하위는 미리보기에서 회색) · **`A00600_SceneCleanup` v01.01** — 항목 `Delete all namespaces`(노드는 루트로 옮겨 남김, 레퍼런스 네임스페이스와 그 부모는 남김) |
| 2026-11-23 | **`A00240_PathTool` v01.34** — Tree 탭 글자 확대 / 축소(Ctrl + 휠 · `[-] 100% [+]`, 배율 기억, Expand 창도 같은 배율) — A00110 View > Layers 의 공용 viewZoom 을 Framework fileTree `zoom_key` 옵션으로 · **`A00210_FileManager` v01.55** Sync 가 정션 폴더 · 그 안 파일도 스캔(같은 실제 폴더는 한 번만 · 얕은 경로 우선) + 정션을 A00240 Tree 처럼 연한 빨강 · v01.56 Sync 스캔 깊이(루트마다 · 모든 PC 공유) · v01.57 Sync `Preview`(스캔 전 존재만 빠르게 보는 트리) · v01.58 Status 탭에도 Scan depth |
| 2026-11-20 | **`A00640_AttrSlider` 신규 v01.00** — 고른 노드의 채널박스 어트리뷰트를 슬라이더로(blendShape = envelope + 타겟 웨이트, 노드 · 어트리뷰트 · 타겟 · enum 의 FBXASC 이름을 풀어서), 범위 = 사용자(어트리뷰트 이름 기준 저장) > 소프트 > 하드 > 최소만 > 자동, Keyed / Driven / Locked 색 · Auto Key · 드래그 한 번 = undo 한 번 · 선택 · 시간 따라 갱신 · **`A00630_MotionPathEditor` v01.03** 애니메이션 레이어 — 고른 레이어의 키만 끌어 고치기 · **v01.04 Speed 탭** — 속도 그래프 + Smooth 브러시 · v01.05 그래프 스크럽이 undo 큐를 채워 Ctrl+Z 가 획을 못 되돌리던 것 수정 · 그래프 키 선 끌기(키 시간 이동) 없앰 · v01.06 Speed 그래프 Frames > Custom(Start / End / Get Sel Range 구간만) · v01.07 마야에 남은 옛 플러그인을 버전 명령으로 판정해 다시 읽기(`junMotionPathDirty` 에러 수정) · v01.08 Acceleration 그래프 스무딩(브러시 Smooth Acceleration) · v01.09 프레임 점 고르기 + 폴오프(뷰포트 b 톡 / b 끌기 반경, 가중치 색) · v01.10 프레임 점 · 폴오프 끌기(미리보기 → 놓을 때 refit, undo 한 번) · 경로 선을 화면 2D 로(메시에 안 가림) · v01.11 이동 · 회전 매니퓰레이터(w / e, Axes World / Path) · 놓기 4배 빠름 · v01.12 Speed 탭 Edit Path · 그래프 폴오프 [a, b] 색 띠 · Frames > Falloff · 폴오프 범위 위치 Smooth · 기즈모 1.5배 굵게 · v01.13 Path 탭 Drag in 줄 숨김 · v01.14 매니퓰레이터 호버(마우스를 올린 부분이 굵게) · v01.15 Edit 묶음을 Speed 탭 맨 아래로 · **`A00210_FileManager` v01.54** Maya > File Date — 체크한 ma/mb/fbx 의 수정한 날짜만 바꾸기(내용 그대로) · **`A00410_SecondaryMotion` v01.13** — Physics Asset 이 처음에 크게 튀던 것 수정(FTL 구속이 에너지를 만들던 것 → DFTL 속도 보정, Substeps 를 올리면 더 오래 찰랑임) · **`A00240_PathTool` v01.32~33** — ShortCut 탭의 Profile · Create · Color 를 접이식 `Option` 하나로 함께 접기(접힘 상태 기억) |
| 2026-11-19 | **`A00380_MeshTool` v01.21 Quad Patch 탭** — 구멍을 쿼드 그리드로 메운다(블렌더 Grid Fill 류, 라이선스 때문에 참고 스크립트 코드 없이 독자 구현): Edge Border(보더 엣지 하나로 구멍 전체) · Faces(고른 면을 원래 면 위 그리드로 다시 짜고 UV 유지) · Extrude(보더 일부에서 Rows 줄), Coons 패치 + Relax · Auto Corners, `polyAppendVertex` 로 원본 메시에 직접(노드 · UUID 유지, Ctrl+Z 한 번) · **`A00275_skinTool_V01` v01.40 Weights > Flood** — Kangaroo `SkinCluster > Flood` 이식(조인트에 웨이트 채우기, 뼈 기준 최근접 · 소프트 셀렉션 · 여러 조인트 동시), 원본이 **같은 이름 조인트에서 죽던 것**을 풀패스로 해결 + 원본 버그 2개(Blend 무시 · Scale All) 수정, Kangaroo 대조 19 케이스 일치 → v01.41 `Get Bound Joints`(메시의 바인드 조인트로 리스트) · v01.42 `Add Influence`(고른 조인트를 그 skinCluster 에 웨이트 0 으로) · **v01.43 Weights > Classic 탭을 Transfer 의 Target mode `Classic` 으로 합침** · **공용 TSL 이름 표시 모드**(A00275 v01.44 첫 적용) — 같은 이름 노드가 리스트에 `A|dup` 대신 아웃라이너처럼 `dup` 으로, 마우스를 올리면 전체 경로 툴팁, 우클릭 `Show Names` 로 Outliner Name / Full Path(툴이 쓰는 이름은 그대로, 나중에 전 툴) · **공용 슬라이더 색 위젯 `JUN_mod_sliderStyle_qt_v01`**(A00275 v01.45 Flood 첫 적용) — 테마에 슬라이더 규칙이 없어 어두운 배경에서 손잡이만 보이던 것을, 보일 때 테마 색으로 홈 · 찬 쪽 · 손잡이를 칠한다(한 줄, 앞으로 새 슬라이더 공통) · A00275 v01.46 Transfer 의 Target mode 를 바꿔도 라디오 버튼이 제자리(설명은 위 한 자리에서 글만 바뀜) · v01.47 Move · Smooth 탭 슬라이더도 테마 색으로 · **`A00630_MotionPathEditor` 신규 v01.00** — 오브젝트 · 조인트의 모션 경로를 뷰포트에 그리고 경로 위 키를 끌어 애니메이션 수정(블렌더 Editable Motion Paths 독자 구현, GPL 코드 미사용), parentMatrix 만 굽고 커브 직접 계산 → 편집 갱신 마야 Motion Trail 대비 약 70~90배, 드래그 한 번 = undo 한 번 → v01.01 키 드래그 에러 수정 · Custom 범위 Get Current / Get Sel Range · Edit Path 켜짐 연한 빨강 |
| 2026-11-17 | **`A00110_animTool_V02` v02.64** Bake > Counter Layer — Create Counter Layer 를 누르면 작업 크기와 상관없이 늘 진행 팝업(게이지 + 지금 단계, 로그에 걸린 시간) |
| 2026-11-16 | **`A00380_MeshTool` v01.20 LOD 탭** — 모캡 클린업 재생 끊김 대응용 저폴리 프록시(LOD1~5)를 한 번에, numpy 그리드 클러스터링 + QEM 대표점으로 실제 아바타(27.6만 삼각형) LOD 3개 1.6초(`polyReduce` 18.9초), 스킨 메시는 바인드 포즈에서 · 원본 재질 · 대략 UV · 원본 UUID 기록 · **`A00110_animTool_V02` v02.62** Bake > Locator > Constrain 이 Freeze 한 컨트롤러 · 옮긴 피벗 · rotateAxis 에서 구간 안 월드가 어긋나던 문제 수정(Start 에서 오프셋 유지, 로케이터는 회전 피벗에) · **v02.63** Bake > Bake 의 Bake List 에 진행 팝업(실제로 도는 단계만, 프레임마다 게이지) · **공용 진행 팝업 Cancel** = 실행 전으로 자동 되돌리기(`run_undoable`), `A00120_FKIK` v01.13 Bake IK / FK 에 적용 |
| 2026-11-13 | **`A00590_SwingTwistNative` 신규 v01.00 → v01.01** — MetaHuman `SwingTwistEvaluatorNode`(Epic 플러그인)를 마야 동봉 `quatNodes` 망으로 생성(공용 `Framework/core/maya_swing_twist.py`, `create_swing_twist_evaluator` 와 같은 인자), 원본과 나란히 놓은 골든 시험에서 오일러 값까지 최대 2e-13° · Build / Rigs 탭 · **v01.01** 기존 원본 노드 Convert(무작위 포즈 대조 후 교체, 블렌드 키 이동) · Restore(DNA export 용) · 원본 이름으로 공개한 black box container |
| 2026-11-12 | **`A00110_animTool_V02` v02.58~61 Bake > Locator > Constrain** — 애니메이션 레이어(BaseAnimation + 다른 레이어)에 키가 있는 컨트롤러에도 컨스트레인트, **Blend only in Frame Range**(기본 켬) — `blendParent1` step 키로 Start ~ End 만 로케이터 · 밖은 원래 움직임, 레이어 없이 → Bake > Bake 로 굽고 로케이터를 지우면 키만으로 같은 움직임(Bake 탭이 구간 밖 키 모양 보존) · v02.60 View > Layers — 고른 오브젝트가 든 레이어에 타원 표시 |
| 2026-11-11 | **`A00620_NameDecoder` v01.02~06 Outliner 탭** — 마야 아웃라이너가 못 그리는 일본어 · 중국어(FBXASC) 이름을 노드 타입 아이콘 + DAG 계층으로, Scope · Shapes · blendShape 타겟 자식 행 · 계층 필터(맞는 행 + 조상) · Sync, Alt + 가운데 버튼 드래그로 위아래 이동(공용 `maya_icons` · `MOD_altPan`), Raw 칸 접기 · 창 가로 크기 자유 조절 · Sync 는 부모를 펼치지 않고 부모 행을 옅게(마야처럼) · `A00110_animTool_V02` v02.57 Copy Key — Target 잠긴 채널은 건너뛰기 · `A00500_reloader` v01.01 패키지 재노출 옛 클래스 다시 잡기(첫 셸프 클릭 AttributeError) |
| 2026-11-10 | **`A00410_SecondaryMotion` v01.12 Solver: Physics Asset** — 언리얼 Physics Asset 흉내: 체인 루트만 애니메이션을 따르고 나머지는 중력 · 관성 · Swing 1/2 한계로만 움직인다(자식 회전 키 무시 — KawaiiPhysics 와 반대), Start From animation / Settled · Collision None / Ground · `A00110_animTool_V02` v02.56 Bake > Locator `Fast - parents don't move` — 씬 재생 없이 굽기(무거운 씬 0.87 s → 0.14 s), 일반 경로 rotateAxis 어긋남 수정 |
| 2026-11-09 | **`A00400_CurveTool` v01.32 Create > From Hair** — 헤어 메시 가닥마다 중심선 커브(열린 끝에서 링 BFS → 링 중심점, cv[0] = 뿌리), Houdini hairShrink(Labs 스켈레톤, 149 가닥 71.5 초)를 **약 1 초**로 대체 · 크기 · 길이 필터 · `Send to Joints` 로 조인트 = CV · **`A00145_RigConnect` v01.70** — Constraint `Swap` + Targets / Followers **`Rules`**(세트 멤버를 네임스페이스와 무관하게, 세트 안 원본 순서로) = **Framework 공용 TSL `show_rules`** · **`A00610_PmxImporter` 신규 → v01.01** — PMX(MMD) 직접 임포트(스킨 메시 · 조인트 · blendShape · 텍스처), v01.01 부여(付与) 본 · IK(근사) · 로컬축 · 표시 프레임(Blender mmd_tools 대조) · **`A00620_NameDecoder` 신규** — FBXASC 이름을 원래 글자로 읽기(v01.01 Blend Shapes 게이지) · `A00290_BSTool_V02` v02.06 타겟 이름 Decoded / Raw · `A00210_FileManager` v01.53 Sync Status 이름 순 · **`A00130_ControlRig_V02` v02.33 Orient & Place** — 팔 A2 는 `-Z` 가 폴 타깃(늘 팔 뒤)을 향한다(다리는 `+Z`) - 팔이 180° 구르던 것 수정, v02.32 `Keep the left arm as it is` 옵션 · `A00110_animTool_V02` v02.55 Copy Key — Base / Target rotate order 가 다르면 경고 팝업(Continue / Cancel) |
| 2026-11-06 | **`A00600_SceneCleanup` 신규**(11-05) — 체크박스로 씬 정리: Display Layer 전부 · Animation Layer 전부(BaseAnimation 까지 안 보이게) · Hypershade `Delete Unused Nodes` 와 같은 안 쓰는 노드, undo 한 번 · 항목은 계속 늘릴 수 있는 목록 구조 · **`A00390_WindTool_V03` v03.06 Chain Wave Lite `Tip Follow`** — Flow 탭의 끝 따라가기를 같은 함수로 이식, Tip 로케이터를 옮기면 체인이 쫓아오고 바람은 그 위에서 계속 흔든다 · **`A00110_animTool_V02` v02.54 Match Follow 진행 팝업** — follower × 프레임 게이지 · `Follower k/N` · 걸린 시간 · **`A00480_FileTool` v01.21 Reference > Default `Replace...`** — 고른 레퍼런스를 다른 .ma / .mb 로 교체(Reference Editor 의 Replace Reference, 로드 상태 유지 · 중첩은 임시라 경고) |
| 2026-11-04 | **`A00110_animTool_V02` Bake > Locator `Constrain Objects to Locators`** — 베이크 뒤 로케이터 → 오브젝트 컨스트레인트(Parent 기본 · Point · Orient · Scale, 오프셋 없음 · 잠김/구동 축 skip) · **Framework `MOD_viewZoom_qt_v01`** — 리스트 · 트리 확대/축소 공용(글자 · 행 · 체크박스 · Ctrl + 휠 · 체크 칸 전체 클릭), `A00110` View > Layers 에 150% 적용 · **`A00220_BackupTool` Save Cache 계획서**(SSD 캐시 저장 → HDD 지연 복사, 실측상 로컬 HDD 는 마야 저장 이득 없음 → NAS 실측 게이트) · **`A00210_FileManager` v01.45 데이터 저장소 구조** — 프로파일마다 브랜치 → 브랜치 `main` 하나 + `profiles/<Data Folder>/`(비공개 저장소 폐지, 저장소 Private), 내 폴더만 Push · 브랜치 확인 · `Switch to main` · 옛 프로파일 자동 변환 · **`A00210_FileManager` v01.46 경로 표기 통일** — 화면의 경로를 슬래시(`/`) 하나로(프로파일 · 입력 칸 · Browse · 로그 · 툴팁) · **`A00110_animTool_V02` v02.39~47 Shift+A Layer Blend Key** — Hold 와 함께 고른 레이어에 (현재 − N) 레이어 값 키 + 현재 프레임 Pose Key 키(옵션, 레이어 없음 · 비멤버는 경고 후 건너뜀, undo 한 번), 설정은 optionVar 원본(DEV 리로드 뒤 핫키가 옛 설정을 읽던 버그 수정) · v02.41~45 Pose Key 축마다 `Current`(지금 값으로 키, 기본 ry · tx · tz) · Layer Blend 는 선택한 오브젝트만 · 고른 레이어(기본 BaseAnimation)를 볼 때만 동작 · v02.46 Current 축도 키 대상 · Graph Focus Auto-Focus 기본 ON · v02.47 기준 프레임 = 그래프 에디터에서 고른 구간 [a, b] 의 a (a 와 a − N 에 키) · **v02.48 Bake > Fix Sliding** — 스무딩 월드 속도가 Threshold(최대 속도 %) 아래인 정지 구간마다 Shift+A(Hold + Layer Blend Key) 자동 재현, 짧은 틈 합치기 · 블렌드 시작 클램프 · 구간 끝 잠금, `_debug_speed` 커브 · v02.49 오브젝트마다 디버그 노드(흰 · 하늘 · 빨강 · 초록 커브) · 탭에서 레이어 / N 고르기 · Expand · v02.50 실행 중 그래프 에디터 크래시 수정(디버그 커브 재사용) · **`A00340_SelectionTool` v01.20 Share 덮어쓰기** — 공유에 같은 이름이 있으면 덮어쓸지 묻기 |
| 2026-11-03 | **`A00110_animTool_V02` Hot Key > Main `Delete BaseAnimation`** — MEL `delete BaseAnimation;` 과 같은 결과, 처음 `A00030_quickTool_V02` v02.09 에 만들었다가 애니메이션 툴로 옮김 · **`A00130_ControlRig_V02` Match 표 체크박스** — 체크된 행만 Match, 나머지 케이지 세트는 그대로(기본 전부 체크, `Check All` / `Uncheck All`) · **`A00510_release_builder` 마야 UI 테마 오염 수정** — 마야 안에서는 qss 를 툴 창에만, `Run_ReleaseBuilder.bat` 더블클릭 실행 + 툴 아이콘 바로가기 · **`A00210_FileManager` Maya > Reference `Delete Display Layers` · `Delete Anim Layers`**(기본 ON, 임포트 뒤 저장 전) + **탭 스크롤 제거** — Framework tabFit 이 PySide6 enum `int()` 오류로 한 번도 안 돌던 것 수정(31툴 전수 시험) · **`A00400_CurveTool` Display > Replace 두 리스트에 `Sort`** · **`A00110_animTool_V02` Bake > Locator `LOC + Anim`** — 리스트의 오브젝트마다 `<이름>_LOC` 로케이터를 만들어 Start ~ End 월드 베이크(`Get Current` · `Get Sel Range` · 진행 팝업 게이지, `bakeResults` 한 번 + 시간 변경 콜백) · **`A00210_FileManager` Store Repo 칸 읽기 전용** — 붙여넣기 · 타이핑 실수 방지, `Browse...` 로만 변경 · **`SwingTwistEvaluatorNode` 대체 검토 + 계획서**(`docs/plans/A00590_SwingTwistNative_plan.md`) — MetaHuman 플러그인 노드를 마야 동봉 `quatNodes` 망으로 완벽 재현 가능(실측 1e-13) |
| 2026-10-30 | **`A00480_FileTool` Reference 탭** — `Default` 트리에 **`Show` 콤보**(File Name 기본 / Full Path) · 새 하위 탭 **`Lineage`** = 현재 씬의 레퍼런스 관계를 **노드 그래프**로(`A00211_RefLineage` 데이터 + `A00210` Lineage 탭의 노드 · 화살표 그대로, 깊은 레퍼런스가 위 · 씬이 맨 아래, `Export to Lineage` 로 A00210 에) · **`A00400` Shape Edit `Always Draw On Top`**(On / Off / Toggle — 메시에 묻힌 컨트롤러를 늘 위에 그리기, A00145 Set Value 로 매번 하던 일) · **Framework tabFit 보정** — Qt 5.15 `QTabWidget.sizeHint` 가 숨은 페이지의 Ignored 정책을 안 봐 페이지가 맨 위젯인 툴은 모든 탭이 가장 긴 페이지 높이로 열렸다 → 현재 페이지 기준 보정(31툴 전수 시험) · 공용 TSL `list_hint_height`(리스트가 짧게 열림: `A00170` 세 탭 · `A00400` 8 탭) · **`A00110_V02`** Graph Focus Frame margin 기본 30 |
| 2026-10-29 | **`A00110_V02` Bake > Counter Layer** — 글로벌 컨트롤만 든 레이어가 바꾼 자식(발)의 **월드 위치·회전을 되돌리는 보정 레이어**(뮤트 스냅샷 → `xform -m` → `setKeyframe -animLayer` 역산, 200 프레임 청크), 같은 날 **Hold = Stationary spans only** — 글로벌 이동은 살리고 **발이 땅을 짚어 정지하던 구간만 월드 고정**, 허공 구간이 이동량 비례로 차이를 흡수(실제 ZIHAN 씬 실측 계획서 → 구현, 회귀 92) · **Transfer > Layer `Cut Keys to Layer (Move)` Keep Result** — Base 에만 키가 있는 컨트롤을 레이어로 옮겨도 월드 결과 보존(blend 입력 identity + 정적값 합성) · Follow `Maintain Offset` 기본 ON |
| 2026-10 하순 | **`A00400_CurveTool` Create > Ribbon** — 커브를 따라 납작한 NURBS 서피스(리본), 커브 CV·노트를 U 로 그대로 + `Width` 만큼 벌린 줄이 V(마야 loft 와 CV 동일), Direction Auto(커브 평면 노멀)/X/Y/Z · U 0..1 · Reverse U, 리깅용(Edit > Joints · A00170 AttachCrv 로 이어짐) · **`A00110_V02` Bake > Merge Layers** — 마야 Merge Layers 를 프레임 구간 안에서만(`a + b => b` / 새 레이어 / Base), `bakeResults -resolveWithoutLayer` 그대로 + 소스 중화, 정수 프레임 월드 1e-15 동일 · **탭마다 창 높이 자동 맞춤**(공용 `JUN_mod_tabFit_qt_v01`) — 탭을 바꾸면 창 높이가 지금 보이는 페이지에 맞춰 스크롤 없이 다 보인다, 탭 있는 PySide 툴 31곳에 툴당 한 줄 · **`A00110_V02` Graph Focus `Layer curves`** — 애니메이션 레이어가 있으면 선택한 레이어의 커브만 보이고 그 범위에 맞춤 · **공용 메뉴 `Help > Copy Tool Name + Tabs`** — 툴 이름 + 지금 보고 있는 탭 경로(`A00110_animTool_V02 / Transfer / Follow`)를 클립보드로, 메뉴 바를 쓰는 PySide 52곳 · cmds 7곳에 자동 반영 · **Pin 켜짐 = 연한 빨강** 공용 `pin_style` 을 Pin 버튼이 있는 9툴에 · **`A00340_SelectionTool` 네임스페이스 교체**(`Namespace` 콤보 · `Map...` 으로 다른 아바타 선택, 버튼 드래그 정렬) · **`A00470`** Copy Material 좌/우 리스트(1 → n · n 쌍) · **`A00275`** Weights > Move(조인트 n → k, Kangaroo 이식) · **`A00480`** Mocap FBX Import (Exact Rotation) · **`A00110_V02`** Follow `Point` 체크박스 |
| 2026-10 하순 | **`A00210_FileManager` Maya > Export 하위탭** — 마야 파일 N 개에서 세트 규칙(`Bake`, json 하나 = 규칙 하나)에 맞는 파일을 솎아 재생 범위 · fps · 버전을 보이고 `bakeResults` → **FBX**(최상위 본은 월드로, 레퍼런스 임포트 · 네임스페이스 제거, 이름 Find/Replace + Insert, Overwrite 팝업) / FBX 만 · **`Framework/core/maya_fbx`** 승격(A00480 재노출) · **`A00490_KeyboardTool`** 더블클릭 실행 `Run_KeyboardTool.bat`(PySide6 있는 파이썬이면 바로, 없으면 전용 venv 한 번) |
| 2026-10 하순 | **`A00560_JaliBatch` · `A00570_JaliReview` 신규** — 변환 결과 폴더 → JALI 클립 `.mb` N 개(mayapy 워커) → 레퍼런스 검수(Swap · Save Clip Edits · ARKIT_OUT 연결), **`Framework/jali`** · mayapy 러너 승격(A00540 v01.03 · A00210 v01.40 재노출) |
| 2026-10 하순 | **`A00370_ToolLauncher` Shrink + 로켓 발사 애니메이션**(줄였을 때 272 x 155, `A00220` · `A00240` 도 같은 모양으로) · **`A00210_FileManager` Shrink · Pin + 폴더 · 기록 카드 애니메이션** · **`A00240` · `A00220` · `A00210`** `File > Add to Start Menu` + Pinned 동안 Pin 버튼 연한 빨강 · **`A00240`** Path 버튼 드래그 정렬 + 창 자유 크기 · **`A00360`** Sort By > Selection · **`A00540`** 클립 여러 개를 순서대로 한 씬에 · **`A00145`** Connect by Rule 겹치는 이름 보호 + `JALI 22 Viseme` 규칙 |
| 2026-10 중순 | **`A00550_PoseMapper` 신규** — 음소 → ARKit 블렌드셰이프 포즈를 슬라이더로 다듬고 json 으로 저장 · 다른 노드 쌍에 연결, `blendWeighted` weight 편집 탭 |
| 2026-10 중순 | **`A00540_JaliLipSync` 신규 + `JUN_JALI`(VisemeNet 포크)** — 다국어 음성을 오디오만으로 JALI 리그 립싱크: 더블클릭 설치 · 스탠드얼론 변환기(사전 검사, 오류 시 중단) · 마야 셸프 툴, JALI ↔ ARKit 52 매칭(리그 실측) |
| 2026-10 중순 | **`A00480` Import > CSV** — `A00200` ARKit 페이셜 CSV 임포트를 이식, 블렌드셰이프뿐 아니라 **ARKit 어트리뷰트를 가진 아무 노드**에 키 · **`Value Scale`**(AdvancedSkeleton 페이셜 컨트롤은 `x10`) · **`A00145`** 연결을 규칙 json 으로 저장 · **`A00240`** Junction 탭 · **`A00110_V02` Hot Key 탭**(Shift+A Hold + Tab 으로 매니퓰레이터 Object / World 토글) · **`A00400`** Controls 셰이프 Filter · **`A00145`** Constraint `All Targets -> Each Follower`(follower 하나에 타깃 여러 개) · **`A00340`** `View > Show Profile`(프로파일 json 을 탐색기로) |
| 2026-10 초 | **`A00490_KeyboardTool` 신규**(키 시퀀스 자동 입력 + 대상 창) · 토큰 이름 규칙 **`Enum`** 공용화(`A00330` · `A00480`) · Framework **`Dev Mode` 메뉴 위젯** · **`A00170`** Seal Free 모드 · dev 스크립트를 A 번호 툴(`A00500`~`A00530`)로 |
| 2026-09 하순 | **`A00275` Weights > Smooth 신규** — Kangaroo `SkinCluster > Smooth` 를 플러그인 없이 이식 · **Transfer `Target mode`**(타겟 리스트와 행 순서 1:1) + 진행률 팝업 |
| 2026-09 하순 | **`A00380` MeshDoctor 탭** — `A00300_meshDoctor` 를 통째로 이식 · **Match > By Weight**(스킨 웨이트를 마스크로 메시를 타깃 쪽으로) · Match 좌(Source) / 우(Targets) 리스트 |
| 2026-09 하순 | **`A00330` Quick Rename > Insert** — 리스트 이름의 **n 번째 자리**(음수는 끝에서부터)에 글자를 넣고, 넣은 글자를 초록으로 **미리보기** 후 Apply · **`A00060_V03` From Curve `By Count`** · **`A00440`** 전부를 담은 세트 하나 + Find 탭 |
| 2026-09 하순 | **`A00145` Match `Keep Children in Place`** · Attribute 가 만든 어트리뷰트는 레퍼런스로 불러와도 **채널 박스에 보이게** · **`A00110_V02`** Mirror Key Scale · 그래프 에디터 선택 키만 Move · **`A00170`** AttachCrv `Maintain offset` 이 translate/rotate 를 구동 |
| 2026-09 하순 | **Framework 로그 표식 색**(`[WARN]` 노랑 · `[OK]` 초록, 47툴 공용) · TSL `(Null)` 자리는 빨간 글씨 · **릴리즈본이 남의 PC 에서 열리지 않던 문제** 해결(진입 파일 61개가 배치를 스스로 구분 · 셸프 구분선 · userSetup 이름 · git 출력 인코딩) |
| 2026-09 중순 | **공용 로그창을 Framework 로 승격해 PySide 툴 47곳에 일괄 적용** — `Expand`(별도 창으로 옮겨 크게 보기) · `Clear` · `Copy`. 호출 메서드를 전수 집계해 **드롭인**으로 설계, 툴당 생성부 2~3줄로 교체 |
| 2026-09 중순 | **`A00290_BSTool_V02` 신규** — 넘치던 상위 탭 6개를 **Shape / Target / Node 3 카테고리 × 기능 7** 의 2단으로. **`A00030_quickTool_V02` 신규** — 레거시 maya.cmds 퀵툴을 PySide 로 재작성 |
| 2026-09 중순 | **`A00310_SearchTool` Rules 탭** — 씬에서의 상태(연결·히스토리·디포머)로 고르는 **규칙 레지스트리**(규칙 추가 = 함수 하나 + 등록 한 줄) · **`A00240_PathTool`** Pin · 경로 트리 필터 · Shift 펼치기 |
| 2026-09 초 | **`A00145` Mirror 탭 신규** — 계층을 통째로 반대쪽으로: 스킨 웨이트 · 컨스트레인트 · 클러스터에 더해 **컨스트레인트가 아닌 임의의 노드망**까지 복제·재배선. 컨트롤러용 **Reflect**(월드 `scaleX -1` 과 같은 상태) · 좌/우 토큰 규칙을 **`Framework/rules` 공용 파일**로 |
| 2026-09 초 | **`A00275` Copy Weights 신규** — 같은 메시 안 버텍스 → 버텍스 웨이트 복사(Surface / Topology / Volume, 균일 격자로 20배) + **`Blend` 0~1** · **Expand Bind `Even distribution`** |
| 2026-09 초 | **`A00290` Target Order 탭** — blendShape 타겟 순서를 리스트에서 바꿔 노드에 적용(마야에 없는 기능) · **`A00400` Edit > Joints** · **`A00460` FK & IK** |
| 2026-09 초 | **`A00145` Pair / Update** — 오브젝트를 이름으로 짝짓기 · AE 의 constraint `Update` 버튼을 리스트 전체에 · **`A00090`** Pose Wrangler export 를 규칙으로 그대로 |
| 2026-08 하순 | **`A00060_jointTool_V03` 신규** — 탭 재분류(카테고리 5 → 기능 12) + **IK Edit**(ikHandle·폴 벡터를 설치한 채 본 체인 수정) · **Create IK** |
| 2026-08 하순 | **`A00290` Bake Delete** — 디포머 뒤에 남은 `deleteComponent` 를 중립 셰이프로 옮겨 타겟 · 스킨 웨이트 · 디포머 멤버십까지 **리그 전체에 반영**(9만 정점 46s → 2.5s) |
| 2026-08 하순 | **`A00275` 탭 재분류 + Edit Mesh**(웨이트 불변으로 바인드된 메시 수정) · **`A00010_V02` Mirror**(반대쪽 슬롯 자동 할당) |
| 2026-08 하순 | **`A00390_WindTool_V03` 신규** — 드라이버마다 붙던 표현식 적분 제거로 **재생 144~202배**, 결과 회전값은 동일 |
| 2026-08 중순 | **`A00460_ControllerTool` · `A00440_SetTool` · `A00450_manipulatorTool` 신규** — FK 컨트롤러 계층 · 컴포넌트 세트 집합 연산 · 매니퓰레이터 축 굵기 |
| 2026-08 중순 | **`A00110_animTool_V02` 신규** — 탭 카테고리 재편 + **Curve Filters** · **Noise**(결정론적 심리스 노이즈 노드) · Stagger 값 계단 |
| 2026-08 중순 | **`A00400_CurveTool`** — Create / Edit / Display 재편 + **From Points · Wrap · Smooth** 탭 |
| 2026-08 초 | **`A00170` Seal** — 입술을 끝에서 중앙으로 다무는 지퍼 셋업. 다물린 자리를 **머리 공간에 저장한 rest 포즈**로 잡아 머리가 회전·이동해도 접촉 위치가 유지된다 |
| 2026-08 초 | **`A00430_DemBone` 신규**(스키닝 분해, 논문 이식) · **`A00275` Expand Bind / Move Joints** · **Framework** 셰이프 확정 헬퍼(`maya_shape`)로 툴 6종 일괄 정리 |
| 2026-07 | **`A00410_SecondaryMotion` · `A00400_CurveTool` · `A00390_WindTool` · `A00380_MeshTool` 신규** |

> **2026-08 을 가로지른 흐름 — 탭 재분류.** 기능이 쌓이면서 찾기 어려워진 툴 5종
> (`A00110` · `A00275` · `A00400` · `A00060` · `A00145`)에 **"상위 탭 = 카테고리 / 하위 탭 = 기능"**
> 2단 규칙을 일괄 적용했다. 기능은 그대로 두고 **찾는 경로만** 바꾼 작업이라, 구조가 바뀌는 툴은
> 새 버전 폴더(`_V02` / `_V03`)로 갈라 이전 버전을 손대지 않고 보존한다.

---

## 🛠 기술 스택 (Tech Stack)

| 분류 | 내용 |
|------|------|
| 언어 | Python 3 (+ **numpy** — 수치 솔버) |
| DCC API | Autodesk Maya `maya.cmds` · **OpenMaya**, Unreal Engine 노드 텍스트 생성, Houdini Alembic 캐시 연동 |
| UI | `maya.cmds` 네이티브 위젯, **PySide2 & PySide6** (Qt), qss 컬러 테마 **22종**(툴 성격에 맞춰 배정) |
| 빌드/배포 | **PyInstaller** (`.exe`), 드래그&드롭 셸프 설치 시스템, 릴리스 빌더(툴+Framework+문서 패키징) |
| 아키텍처 | 공용 **Framework**(재사용 위젯 · 테마 · `PathManager` · 공용 `undo_chunk` · **UUID 기반 오브젝트 리스트** · 검색 필터 · **Expand(별도 창)** · TimeRange), **core/ui 분리**, 모듈 리로더 |
| 알고리즘 | **Dem Bones**(스키닝 분해) · **TPS/RBF** 워프 · 측지 거리 기반 웨이트 · KawaiiPhysics 관성 모델 — 논문·레퍼런스를 읽고 파이썬으로 재구현 |
| 품질 | 마야 동작은 **`mayapy` 헤드리스 검증** 후 반영 · 툴마다 사용 가이드 문서 · 날짜별 `WORKLOG` · 변경마다 버전 기록 |
| 도메인 | 캐릭터 리깅, 페이셜/MetaHuman(RBF·PoseWrangler 코렉티브), 스킨 웨이트·바인딩, 블렌드셰이프·메시 진단, UE KawaiiPhysics·Control Rig 연동, 파이프라인 유틸 |

---

## 📁 저장소 구조 (Repository map)

| 경로 | 설명 |
|------|------|
| **[`JUN_All/`](JUN_All/)** | **현행 (active)** — 공용 프레임워크 + 모든 신규 툴. **여기부터 보세요.** |
| [`JUN_All/tools/`](JUN_All/tools/) | 개별 툴 (번호 접두사 `A000XX`로 정렬) |
| [`JUN_All/Framework/`](JUN_All/Framework/) | 모든 툴이 공유하는 공용 인프라(위젯·테마·경로 관리) |
| [`JUN_All/docs/`](JUN_All/docs/) | 툴별 상세 사용법·설계 문서 + 작업 로그(`WORKLOG.md` — 현재 월, 지난 달은 `worklog/`) + 설계 계획서(`plans/`) |
| [`JUN_All/docs/portfolio/`](JUN_All/docs/portfolio/) | 작업 내역 요약 (국문 · English) |
| [`_archive/`](_archive/) | 동결된 옛 세대 코드와 학습 메모 — **성장 과정·리팩터링 이력** (참고용) |
| `JUN_memo/` | 개인 메모 (저장소 추적 제외) |

> 툴과 무관한 **작업 방법론 · 기법 학습 노트**는 2026-08-21 에 별도 저장소
> [`elom1213/JUN_Study`](https://github.com/elom1213/JUN_Study) 로 옮겼습니다 —
> 이 저장소(`JUN_All/docs/`)에는 **툴을 설명하는 문서**만 남깁니다.

> `_archive/`는 초기 단일 파일 스크립트(`01_Modules`)부터 현재의 모듈화된 프레임워크(`JUN_All`)까지의
> **발전 과정**을 보존한 영역입니다. 레거시 → 현행으로의 리팩터링 매핑은 [`_archive/README.md`](_archive/README.md) 참고.

---

## 🧩 아키텍처 개요

툴은 두 가지 형태 중 하나이며, 공통 **Framework**(재사용 위젯 · qss 테마 · `PathManager`)를 공유합니다.
위젯을 고치면 **전 툴이 함께 고쳐집니다** — 예: `Expand` / `Clear` / `Copy` 를 갖춘 공용 로그창을
만들어 **PySide 툴 47곳의 로그창을 한 번에** 갈아끼웠습니다.

```
(A) in-Maya 툴      — maya.cmds UI. 드래그&드롭으로 셸프 버튼 설치 → run() 실행
(B) PySide(Qt) 앱   — app/core(로직)와 app/ui(화면)를 분리. Maya 내 실행 또는 독립 실행(.exe 빌드) 지원
```

```
JUN_All/
├── Framework/        # 공용 위젯 · 테마 · 경로 관리 (모든 툴이 import)
├── tools/A000XX_*/   # 개별 툴 (위 (A)/(B) 두 아키텍처)
├── dev/              # 리로더 · 릴리스 빌더 (배포 제외)
└── docs/             # 툴별 문서 · 설계 계획서 · WORKLOG
```

새 툴은 템플릿(`A00000_base` / `A00004_base_QT` / `A00008_base_QT_maya`)을 복제해 시작하므로,
**공용 인프라 위에서 반나절이면 새 툴이 배포 가능한 형태로 올라옵니다.**

---

## 🚀 실행 / 설치 (Quick start)

- **Maya 툴 (A)**: 해당 툴의 `__dragDrop_<번호>.py`를 Maya 뷰포트로 **드래그&드롭** → 셸프 버튼 생성 →
  버튼 클릭 또는 `tools.A000XX_name.run(True)` 실행.
- **Qt 앱 (B)**: 툴 폴더의 `launch.py` → `run()` 호출.
- **exe 빌드**: 툴 폴더의 `build_exe.bat` (PyInstaller).

자세한 설치/실행은 각 툴의 [`JUN_All/docs/`](JUN_All/docs/) 문서를 참고하세요.

---

## 📬 Contact

- **Email**: [junny.park1213@gmail.com](mailto:junny.park1213@gmail.com)
- **GitHub**: [github.com/elom1213](https://github.com/elom1213)
- **Portfolio — 리깅 (Rigging)**: [Notion](https://early-aletopelta-1fe.notion.site/2d8c7945011c805f85f7de708797b440)
- **Portfolio — 애니메이션 (Animation)**: [Notion](https://early-aletopelta-1fe.notion.site/2d8c7945011c808da505d821605f8ed7)
- **Portfolio (Web)**: [Notion](https://early-aletopelta-1fe.notion.site/JUNNY-PARK-125c7945011c8310a004018da042623b?pvs=74)

---

<sub>© Ji Hun Park (Junny). 개인 제작 툴 모음입니다. 코드 인용 시 출처를 밝혀 주세요.</sub>
