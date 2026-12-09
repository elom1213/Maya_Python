---
name: wip-a00480-filetool
description: "A00480_FileTool v01.00 (2026-09-17) — A00040_file_exporter_V02 + quickTool File/Import option 을 Export/Import/Path 탭으로 통합. 원본은 보존, 앞으로 파일 입출력·경로 기능은 여기에 더한다"
metadata: 
  node_type: memory
  type: project
  originSessionId: 5782f0ec-e7f6-4339-aa79-6790d10548f6
  modified: 2026-12-09T23:59:27.094Z
---

**A00480_FileTool** = 파일 임포트 · 익스포트 · 경로 설정/조작을 모아 **계속 늘려 갈** in-Maya PySide 툴(slate_dark).
탭 `Export`(A00040_V02 화면 그대로 + `Scene` 버튼) · `Import`(Import FBX normal) · `Path`(Copy/Open Scene Folder).

**사용자 결정(2026-09-17)**: 이름 `FileTool`, **`A00040_file_exporter_V02` 와 `A00030_quickTool_V02` 의 버튼은 보존**
(지우거나 "옮겨짐" 처리하지 말 것), 탭 이름 `Export / Import / Path`.

**Why:** 두 툴이 이미 짝으로 쓰였다(quickTool Copy Scene Folder → exporter Paste). 한 창으로 모으고 확장 지점을 만들려는 것.

**How to apply:**
- 새 파일 입출력 · 경로 기능 요청은 이 툴에 더한다. Import/Path 탭은 `SECTIONS` 표 한 줄 + 핸들러,
  로직은 `app/core/*_ops.py`(로그 리스트 반환). 섹션이 3~4개 넘으면 하위 탭 → [[prefer-subtabs-over-stacked-collapsibles]].
- FBX 명령 전에는 `core/fbx_plugin.ensure_fbx_plugin()`.
- Export 로직을 고칠 때 원본 A00040_V02 와 갈라지게 되는 것은 괜찮다(원본은 보존만). 동등성 검증 스크립트 방식:
  같은 씬을 두 core 로 내보내고 **FBX 를 재임포트한 계층**을 비교했다 → [[fbx-export-selected-scope]].
- **창 크기는 A00040_V02 와 같게(960 x 853)** — 사용자 요청(v01.01). 테마 qss 는 show() 뒤 polish 때 자식에 입혀져서,
  그 전(테마 직후 · show 직전)에 재거나 resize 하면 글자 큰 상태의 최소 크기(~1290)로 창이 커진다.
  launch 가 `QTimer.singleShot(0, fit_to_content)` 로 show 다음 루프에서 `resize(minimumSizeHint())`.
  탭 테두리만큼(+4 x +6)은 Export 페이지 여백 0 · 창 좌우 여백 -2 · Pin 높이 22 로 상쇄. → [[offscreen-size-needs-theme]]
  Pin 을 22px 로 줄이면 테마 `QPushButton { padding: 8px }` 에 글자가 잘린다 → 버튼 stylesheet `padding: 0px 4px`(v01.02).
  오프스크린은 폰트가 안 그려져 캡처로 확인 불가 — `style().subElementRect(SE_PushButtonContents)` 높이로 확인.
- 마야 GUI 육안 확인은 아직.

**Export 규칙 (v01.03, 2026-09-18)** — `app/core/export_rules.py` 의 `EXPORT_RULES` 한 줄 = 규칙
(`ExportRule(key, label, tooltip, check(ctx)->RuleResult, default)`). UI 는 `Rules (n/m)` 드롭다운(`ui/rules_button.py`)이
목록을 읽어 만든다 — **규칙마다 UI 를 고치지 않는다.** 첫 규칙 `Check Hide Mesh`(기본 꺼짐).
**사용자 요구: 규칙에 걸리면 "도중에 멈춤" 이 아니라 파일을 단 한 개도 쓰지 않는다** → 모든 세트를 먼저 검사, 실패면
`export_sets` 를 아예 안 부른다. 켠 규칙은 첫 실패에서 멈추지 않고 전부 돈다(문제를 한 번에).
숨김 판정 = **메시 자신(쉐입 + 트랜스폼)만**의 visibility/lodVisibility/디스플레이 레이어/드로잉 오버라이드, Orig 제외.
**사용자 결정(v01.04)**: "메시가 아닌 오브젝트는 hide 돼 있어도 좋다" → 조상은 안 본다(v01.03 은 모든 조상). 숨긴 그룹 안의 켜진 메시도 통과.
`listRelatives(allDescendents)` 순서는 아웃라이너와 다르다(뒤집어도 안 맞음) → 자식을 직접 따라 내려간다.
창 크기 확인은 mayapy 에서 **HEAD 코드와 나란히** — `git archive` 를 스크래치에 풀고 `sys.modules` 의 tools/Framework 를
지운 뒤 import 해야 한다(mayapy 가 시작 때 tools 를 먼저 불러 옛 코드가 안 잡힌다). `tar` 는 `C:` 를 원격으로 오해 → `--force-local`.

**선택 (v01.05)** — `RuleResult.nodes`(문제 노드 전체 경로) → `run_rules` 는 **`(passed, logs, nodes)`** 3개를 돌려준다.
UI 가 Check 와 규칙에 막힌 Export 뒤에 `select(replace)`. 통과면 선택을 건드리지 않는다. 새 규칙은 nodes 만 채우면 된다.

**Import 하위 탭 CSV / FBX (v01.10, 2026-10-13, 사용자 요청)** — `A00200_CSV_tool`(ARKit Facial Import) 을 **CSV 하위 탭으로 이식, 원본 보존**.
사용자 요구 둘: UI 전부 영어 · **블렌드셰이프뿐 아니라 ARKit 52 어트리뷰트를 가진 노드에도** 키 임포트.
- `core/csv_ops.py`: `node_targets(node)`(블렌드셰이프 = aliasAttr weight 별칭, 그 밖 = `listAttr(scalar)` 소문자 키) · `list_candidate_nodes()`
  = `ls(type="blendShape")` + `ls("*.jawOpen", recursive=True)` 류 대표 5개(`PROBE_ATTRS`) — 씬 전체 listAttr 보다 싸고 네임스페이스도 잡힌다.
- **undo 함정 (mayapy 실측)**: `playbackOptions` 는 undo 항목이다. 원본처럼 키만 청크로 묶고 타임라인 확장을 밖에 두면 **첫 undo 가 타임라인만** 되돌린다
  → 키 · 타임라인 · 사운드를 한 청크에. standalone 은 undo 큐가 꺼져 있어 테스트에서 `undoInfo(state=True, infinity=True)` 필요.
- UI: `ui/import_csv_page.CsvImportPage`(Node 콤보 글자 `node   (n ARKit, 타입)`, `Detect` / `Selected`), `ui/import_tab.ImportTab` = `QTabWidget(CSV, FBX)`,
  FBX 는 옛 SECTIONS 표(`FbxImportPage`). `ImportTab.buttons` · `on_import_fbx_normal` 이름은 호환 유지.
- ffmpeg 추출 · 마야 GUI 는 미확인.

**Import > CSV Value Scale (v01.11, 2026-10-16, 사용자 요청)** — 키 값 = CSV 값 x 배율(`import_facial(value_scale=)`, UI 스핀 + `x1`/`x10`).
이유: CSV 는 [0, 1], **AdvancedSkeleton 페이셜 컨트롤은 [0, 10]** 을 받는다. 기본 1 은 블렌드셰이프 weight 용으로 유지.

**Reference 탭 > Default (v01.12, 2026-10-26, 사용자 요청)** — 열려 있는 씬의 레퍼런스를 중첩까지 트리로, 고른 파일 탐색기 열기 · 경로 복사.
- `core/reference_ops.scene_references()` → 트리 순 행 dict(node · parent · depth · namespace · path · copy `{n}` · loaded · exists · status · nested_hidden).
  mayapy 실측: `ls(type="reference")` 가 중첩 노드까지 준다, 부모는 `referenceQuery -parent -referenceNode`, **부모 언로드면 중첩 노드가 없다**, 복사 번호는 `withoutCopyNumber`,
  없는 파일은 `isLoaded` False 이므로 `os.path.isfile` 로 Missing 구분. `sharedReferenceNode` · `_UNKNOWN_REF_NODE_` 제외.
- 열기 = 파일마다 `file_opener.open_path`(선택된 채), 같은 파일 한 번, Missing 은 폴더. `open_reference_files(paths, opener=None)` 의 opener 는 **호출 시점**에 잡는다(기본 인자로 박으면 시험에서 못 바꾼다).
- UI 는 `ReferenceTab`(QTabWidget) 안 `ReferenceDefaultPage`; **showEvent 마다 refresh**; 우클릭 메뉴는 `build_context_menu()`(만들기) 와 `_on_context_menu`(exec_) 분리 —
  **오프스크린 시험에서 `QMenu.exec_` 는 영원히 멈추고, PySide2 는 클래스 속성 패치로도 못 막는다.** 새 하위 탭은 `ReferenceTab.build_ui` 에 addTab.
- `tests/test_reference.py` 35항목. 마야 GUI 눈 확인 아직. 마야 밖 디스크 파일 스캔은 A00210 Maya > Reference([[wip-a00210-maya-reference-tab]]).
- **v01.21 (2026-11-06) `Replace...`** — 고른 레퍼런스를 다른 .ma/.mb 로(`file new -loadReference rn`). mayapy 실측: 네임스페이스 · 씬 쪽 컨스트레인트 유지,
  **언로드 레퍼런스를 그냥 부르면 로드돼 버린다 → `loadReferenceDepth="none"` 이면 언로드 그대로**, **중첩 레퍼런스 교체는 임시(저장해도 안 남음, 마야 경고)**,
  undo 안 됨(확인 창). 부모 + 중첩 같이 고르면 부모만. 파일 창 · 확인 창은 `_ask_file` / `_confirm` 메서드로 시험에서 교체. `test_reference_replace.py` 20.
- **v01.24 (2026-12-10) `Replace...` 가 마야 파일이 아닌 것으로도**(사용자 요청, 예전엔 `.ma/.mb` 만). mayapy 실측: FBX · OBJ · Alembic 도 같은 명령으로 됨,
  **플러그인 없이 부르면 레퍼런스가 깨진 채 남는다(타입 Unknown, 저장하면 사라짐) → 먼저 loadPlugin**, **언로드(depth none)는 `.txt` 여도 에러 없음 → translator 확장자로 미리 차단**,
  에러면 원래 파일로 다시 불러 복구, **깨진 .fbx/.obj/.abc 는 임포터가 에러 없이 노드 0개**(경고만, 되돌리지 않음). `test_reference_replace.py` 36.
- **v01.22 (2026-11-25) `Import`** — 고른 레퍼런스를 씬으로(`file(referenceNode=rn, importReference=True)`, 복사 번호 무관). mayapy 실측: **중첩은 혼자 임포트 불가**
  ("parent file is not the top-level scene file") → 부모 먼저, 그러면 최상위로 올라와 그 뒤 가능 · 언로드는 먼저 load · **undo 안 됨**(확인 창, `_confirm(text, title=)`).
  `Include nested` = 아래로 전부. `import_plan` / `import_references`. `test_reference_import.py` 20.
