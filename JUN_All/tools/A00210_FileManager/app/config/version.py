# Python Script by Ji Hun Park
# last Update date : 2026-12-17
# A00210_FileManager - version info

# 01.41  Maya > Export sub tab: set rule (json) -> Check Sets (set · playback range · fps · version per file) -> Bake & Export / Export Only
#        (mayapy worker: import references + remove namespaces, bakeResults, top bones to scene root, FBX). Naming Find/Replace + Insert,
#        Overwrite/Cancel popup, report json. mayapy box + file picker shared by the sub tabs. FBX helpers -> Framework/core/maya_fbx.
# 01.40  Maya tab: mayapy_runner / mayapy_process promoted to Framework (Framework/core/mayapy_runner.py,
#        Framework/qt/MOD_mayapyProcess_qt_v01.py) so other standalone tools (A00560_JaliBatch) share the mayapy worker
#        protocol. The two modules here re-export them (no behaviour change).
# 01.42  창 높이 자동 맞춤 - 탭(중첩 포함)을 바꿀 때마다 창 높이를 지금 보이는 페이지에 맞춘다.
#        스크롤 없이 다 보이고 짧은 페이지로 가면 줄어든다. 페이지가 화면보다 길면 화면 높이에서 멈춤.
#        공용 Framework/qt/MOD_tabFit_qt_v01 (A00275 v01.38 과 같은 방식) · 처음 여는 폭은 예전 fit_to_content 그대로

# 01.43  Maya > Reference: Delete Display Layers / Delete Anim Layers 체크박스(기본 ON) - 임포트 뒤 씬의 레이어 · 애니메이션 레이어 삭제.
#        탭 높이: PySide6 에서 tabFit 이 enum int() 로 매번 'fit skipped' 였던 것 수정(Framework) + 스크롤 칸 안 탭의 hfw 경로 보정,
#        리스트 · 트리 sizeHint 축소(picker 트리 110 · Maya File 90 · Reference 100 · Export 표 120 · Log history 100), Settings 줄 합침.

# 01.44  File Manager > Settings: Store Repo / Shared Folder 칸 읽기 전용 - 붙여넣기 · 타이핑으로 경로가 바뀌지 않게,
#        Browse... 로만 바꾼다(실수 방지). 선택 · 복사는 된다.

# 01.45  데이터 저장소: 프로파일마다 브랜치 -> 브랜치 main 하나 + 저장소 안 profiles/<Data Folder>/ (비공개 저장소 폐지, MUE 도 같은 저장소).
#        Settings 에 Data Folder(편집 콤보 = profiles/ 하위 폴더). 데이터 폴더 = <Store Repo>/profiles/<folder> (prefs.data_dir_of, A00211 공유).
#        Push = 내 폴더만 add -> pull --rebase --autostash -> push(거절되면 한 번 더). 클론 브랜치가 설정과 다르면 Pull/Push 거부 + `Switch to main`.
#        옛 프로파일 자동 변환(branch -> data_folder, 저장 폴더 이름으로 soundAliance=SA 교정, 비공개 URL -> 공개 URL). 기본 브랜치 master -> main.

# 01.46  화면 경로 표기 통일 - 같은 경로가 C:\... 와 C:/... 로 섞여 보이던 것을 슬래시(/) 하나로(NAS = //서버/...).
#        새 app/core/paths.py(ui_path · ui_text): 프로파일 읽기(경로 키 8개) · 입력 칸(입력 마침 · Browse) · 로그(모든 탭) · 툴팁 · 안내창,
#        Maya 탭(mayapy · Export Folder 는 예전엔 normpath 로 \ 였다).

# 01.47  Sync 탭 (Sync Tracker) - PC 간 작업 파일 동기화 추적. PC 마다 가진 파일 목록(매니페스트: 경로 · 크기 · 시각 · SHA-256 · 해시 이력)을
#        <데이터 폴더>/manifests/<root>/<PC>.json 으로 주고받아 Missing / Outdated / Ahead / Only here / Conflict 판정.
#        하위 탭 Status · Roots(추적 루트 여러 개, PC 별 경로) · Excluded(루트별 제외 경로 - 공유 / 이 PC 만, 무시 패턴).
#        새 app/core/sync_settings · sync_manifest · sync_compare, app/ui/sync_tab. 계획 docs/plans/A00210_FileManager_sync_tracker_plan.md

# 01.48  트리 펼치기 - 화살표로 펼치면 한 단계만, Shift + 펼치기/접기 = 아래 전부 (Sync > Status · File Manager 파일 목록 · Path Structure 미리보기 · Maya > Reference 트리).
#        공용 Framework/qt/MOD_treeExpand_qt_v01
#        Sync: PCs 줄을 한 줄로 - 줄바꿈 라벨 때문에 탭 높이 맞춤이 Status 페이지를 16px 잘랐다.

# 01.49  Sync > Status: Show 기본 전부 체크(OK · Excluded, 키 sync_show_filters / sync_show_excluded) · 처음엔 전부 접힘(펼친 상태는 다시 그려도 유지) · Status 열을 경로 바로 옆으로 · 폴더 줄 = 아래 모든 파일의 상태
#        (Missing (1) · Ahead (2), 다 같으면 OK) · 색 Missing 연한 빨강 / Outdated 노랑 / Conflict 하늘 / OK 초록 · 창 세로 2.2 배(트리 힌트 1075).
#        Sync > Excluded: 왼쪽에 이 PC 루트 폴더 트리(체크박스, 게으른 읽기) - Exclude Checked (All PCs / This PC).
#        Framework tabFit: 스크롤 칸 안의 중첩 탭도 hfw 경로 - 긴 Status 페이지를 두 번 빼 창이 246px 로 쪼그라들던 것.

# 01.50  Sync: PC 표시 이름 - 위쪽 `PC Names...` 창에서 PC 마다 툴 안 이름(예: Office / Home)을 붙인다. 빈 칸 = 컴퓨터 이름(COMPUTERNAME).
#        _sync_settings.json 의 pc_names 로 모든 PC 공유(푸시하면 다른 PC 에도). This PC 라벨 · PCs 줄 · PC 열 머리 · 상태 글자(get from / send to) ·
#        요약 열 · 툴팁 · Export List 에 이름. 매니페스트 파일 이름은 컴퓨터 이름 그대로(이름을 바꿔도 이력이 끊기지 않는다).

# 01.51  Sync > Status: 빈 폴더도 트리에(예: scenes/1999_=== - 복사본). 스캔이 가장 안쪽 빈 폴더를 매니페스트 empty_dirs 에 적고,
#        PC 마다 있음 / 없음으로 Empty folder(OK) · Missing · Only here. 위 폴더 줄 상태에도 센다. 옛 매니페스트(키 없음)는 판정에서 뺀다 - 다시 스캔하면 들어간다.

# 01.52  Sync > Status: File Types - File Manager 탭과 같은 확장자 체크 메뉴(눌러도 닫히지 않음, All, 확장자별 개수). 끈 확장자는 prefs sync_types_off
#        (새 확장자는 켜진 채). 고르는 중엔 빈 폴더 숨김, 폴더 줄 상태는 아래 모든 파일로. 메뉴 클래스는 app/ui/checkable_menu.py 로 옮겨 두 탭이 같이 쓴다.

# 01.53  Sync > Status: 트리 이름 순 - 단계마다 추적 폴더 -> 추적 파일 -> 제외 폴더 -> 제외 파일, 각 무리 안은 이름(대소문자 무시) 순.
#        예전엔 비교 결과 순서 · 폴더가 처음 생긴 순서라 섞여 보였다. 제외 항목(흐린 색)은 그대로 추적 항목 아래.

# 01.54  Maya > File Date: 새 하위탭 - 트리에서 체크한 .ma / .mb / .fbx 의 수정한 날짜만 바꾼다(내용 그대로, os.utime). 기본 오늘,
#        시각은 각 파일 원래 시각 유지(기본) / 지정. 표에 지금 · 바뀔 날짜 미리보기, Undo Last. 코어 app/maya/core/file_dates.py.

# 01.55  Sync: 루트 안 정션을 **기본으로 따라 들어간다**(C:/JUN 처럼 하위가 정션인 구조에서 정션 폴더 · 그 안 파일이 Status 에 안 나왔다 - 사용자).
#        같은 실제 폴더(장치 + 파일 ID)는 한 번만 - 순환 정션 · 같은 대상 두 경로를 막고, 얕은 경로 · 이름 순이 이긴다(PC 마다 같은 경로).
#        옵션은 반대로 `Skip junctions inside this root`(skip_junctions, 기본 끔) - 옛 follow_junctions 값은 읽지 않는다.
#        정션 표시: Status · Excluded 트리의 정션 폴더를 A00240 Tree 와 같은 연한 빨강(아이콘 · 글자) + 'Junction -> 대상' 툴팁.

# 01.56  Sync: 스캔 깊이 - Roots 의 `Scan depth`(All = 전부, 1 = 루트 + 바로 아래 폴더의 파일, ...). 루트마다 · 모든 PC 공유(scan_depth).
#        비교도 지금 깊이로 거른다(다른 PC 가 깊게 스캔해 두었어도 거짓 Missing 없음). 깊이 때문에 안 본 하위가 있는 폴더는 빈 폴더로 안 적는다.
#        매니페스트에 "depth" 기록.

# 01.57  Sync > Status `Preview` - 스캔 전에 루트 아래 폴더 · 파일이 있는지만 빠르게(A00240 Tree 와 같은 공용 fileTree, Adaptive,
#        정션 연한 빨강 · Filter · File Types · Reveal). 해시 · 비교 없음 - 200 MB 시험 루트에서 0.01 s vs 스캔 0.94 s.

# 01.58  Sync > Status 에도 `Scan depth` 칸 - Roots 의 칸과 같은 설정(루트의 공유 scan_depth), 한쪽을 바꾸면 다른 쪽도 바로.

# 01.59  Path Structure - 체크 해제한 폴더는 그 **하위 경로 전부**도 Recreate 하지 않는다(아래가 체크돼 있어도).
#        예전엔 해제한 경로 자신만 빠져서 하위가 체크돼 있으면 부모째 다시 생겼다(사용자 보고).
#        core.path_structure.prune_excluded, 미리보기는 막힌 하위를 회색 + 툴팁(체크 상태는 유지 - 상위를 켜면 복귀).

# 01.60  Path Structure - Saved Structures 를 File Manager 프로파일에서 독립. 저장 위치 <Store Repo>/profiles/<folder>/path_structures
#        -> 저장소 루트 path_structures/ (모든 프로파일 · PC 가 같은 목록). 사용자 카테고리(New Category · Rename · Delete · Move To...,
#        카테고리 하나 = _categories/<id>.json, 구조는 category id). 탭 전용 Pull / Push(path_structures/ 만 커밋).
#        라이브러리 경로 · Recreate To 는 PC 단위 ~/.jun_filemanager/structure_library.json(첫 실행 때 활성 프로파일 값으로).
#        GitSync: scope_rel, pull --rebase 충돌 시 rebase --abort. 일회성 이전 dev/migrate_structure_library.py.
#        계획 docs/plans/A00210_FileManager_structure_library_plan.md

# 01.61  Path Structure (사용자 요청): 'Recreate To' 줄에 **Paste** 버튼 - 클립보드의 경로를 붙여넣기(첫 줄 · 따옴표 제거 · 역슬래시 → 슬래시 ·
#        file:/// URL · UNC, 파일 경로면 그 폴더, 없는 폴더도 넣되 경고 - Recreate 가 만들지 묻는다). 판정은 core/paths.path_from_text.
#        **Create files** 체크는 기본 끔(폴더만 만드는 일이 보통). 시험 tests/test_recreate_paste.py 17/17.

# 01.62  Shrink 애니메이션 "Log Replay"(사용자 요청 - 파일에 기록된 로그를 보고 열기 전에 이해한다). 로그 재생(Event Sourcing):
#        왼쪽 로그 테이프가 끝없이 위로 흐르고, 읽기 선을 지나는 줄마다 빛이 파일 카드로 날아가 썸네일 타일 · 제목 · 작업자 점을 채운다.
#        다 되살아나면 빛이 훑고 ✓ -> 오른쪽 기둥으로 작아져 들어가 위로 흐른다. 바퀴 없이 끝없이(카드 3.2 초마다).
#        View > Shrink Animation 에서 Log Replay(기본) / Folder(기존), PC 단위 ~/.jun_filemanager/ui_state.json (core/ui_state.py).

# 01.63  Log Replay 바탕색을 짙은 남색 -> 짙은 자두색(plum) - A00240 Path Search 와 구분(사용자 요청). 잉크 · 테두리 · 카드 바탕도 맞춤.

# 01.64  줄인 창 크기 기억 - Shrink 한 뒤 사용자가 바꾼 창 크기를 기억해 다음 Shrink 도 그 크기(전엔 늘 272 x 155 로 돌아감, 사용자 요청).
#        ~/.jun_filemanager/ui_state.json 의 shrunk_size 에 남아 다시 켜도 그대로. 펼 때는 예전처럼 줄이기 전 크기.

# 01.65  File Date: Maya 하위탭 -> **최상위 탭**(Maya 다음, Sync 앞) + 언리얼 **.uasset** 도 대상(사용자 요청). fbx 와 같은 os.utime -
#        내용 · 크기 · 만든 날짜 그대로, 읽기 전용 · 읽기로 잡힌 파일도 된다(시험). 트리 File Types 기본에 uasset.
#        파일 이동 app/maya/core/file_dates.py -> app/core/, app/maya/ui/file_date_tab.py -> app/ui/. 시험 test_file_date 41/41.

# 01.66  File Date 등 체크 트리(사용자 보고): 행 a 를 고르고 체크한 뒤 다른 행 r 의 체크박스를 누르면 가끔 a ~ r 이 전부 체크되던 것 수정.
#        원인 = 공용 Framework checkTree / checkList 가 체크박스 누르기는 먹고 **이동은 뷰로 넘겨**, 뷰가 지난번 누른 자리(a)부터
#        드래그 선택 -> 놓을 때 "고른 행 전부" 규칙이 그 범위를 체크(누르는 동안 1px 만 움직여도). 누르는 동안의 이동을 먹는다.
#        시험 Framework/tests/test_check_drag.py 22/22 (수정 전 5/22).

# 01.67  Pull / Push 알림(사용자 요청, E:/101_20_JUN_DeathCalendar 방식). 백그라운드 git fetch 로 원격과 비교해
#        Pull ● (원격에만 있는 커밋) / Push ● (커밋 안 된 내 폴더 기록 · 안 올라간 커밋) + Git 그룹 알림 줄(Pull now / Push now / Later).
#        시작 · 20 초마다 로컬, 5 분마다 · 창 활성화(1 분+) 때 fetch. core/git_sync.remote_status, ui/git_check.py(QThread).
#        시험 tests/test_git_status.py 36/36.

# 01.68  공유 프로파일(사용자 요청, A00340_SelectionTool v01.17 방식). 프로파일 = (scope, 이름) - Local(이 PC 만, ~/.jun_filemanager/profiles) /
#        Shared(모든 PC 같은 값, <데이터 저장소>/shared_profiles - Push 에 함께, Pull 로 받는다). 콤보 '[Shared]', New 에서 종류 선택,
#        Make Shared(옮김) / Make Local(옮김 또는 복사), 공유 Delete 경고. PC 전용 값(Store Repo · mayapy · Sync 경로 · 화면 상태)은
#        ~/.jun_filemanager/shared_local/<이름>.json. File > Shared Profiles Repo... · Show Shared Profiles Folder.
#        화면에서 바꾼 게 없으면 저장 안 함 + Pull 뒤 공유 프로파일 다시 읽기(받은 값을 옛 값이 덮지 않게). 시험 test_shared_profiles 47/47.

# 01.69  Profile 콤보 순서: 공유 프로파일('[Shared]')이 맨 위, 그 아래 로컬(각각 이름순) - 사용자 요청. prefs.list_all_profiles.

# 01.70  Path Structure (사용자 보고 · 요청): **Save 가 Preview 에서 체크 해제한 항목을 저장하지 않는다** - 예전엔 Capture 한 전부를 저장했다
#        (체크는 Recreate 에만 쓰였다). Recreate 와 같은 규칙(prune_excluded) - 해제한 폴더 아래도 전부 빠진다. 캡처 뒤 다른 구조를
#        눌러 봐도 해제가 유지되고, 덮어쓰기 확인을 취소하면 캡처가 그대로 남는다.
#        **Skip junction contents** 체크(Save Structure, 기본 끔, PC 단위 설정 skip_junctions) - 정션 폴더 자신만 기록하고 그 아래
#        폴더 · 파일은 기록하지 않는다. core.path_structure.is_junction / capture(skip_junctions=). 시험 test_path_structure_save_checks 27/27.

VERSION = "01.70"
LAST_UPDATE = "2026-12-17"
