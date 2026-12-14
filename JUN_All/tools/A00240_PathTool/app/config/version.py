# Python Script by Ji Hun Park
# last Update date : 2026-12-14
# A00240_PathTool - version info
# 01.31  창 높이 자동 맞춤 - 탭(중첩 포함)을 바꿀 때마다 창 높이를 지금 보이는 페이지에 맞춘다.
#        스크롤 없이 다 보이고 짧은 페이지로 가면 줄어든다. 페이지가 화면보다 길면 화면 높이에서 멈춤.
#        공용 Framework/qt/MOD_tabFit_qt_v01 (A00275 v01.38 과 같은 방식) · 처음 여는 폭은 예전 fit_to_content 그대로

# 01.32  ShortCut 탭의 Profile · Create · Color 를 접이식으로 - 헤더를 누르면 접히고, 접힘 상태는 data/ui_state.json 에 기억.
#        공용 Framework/qt/MOD_collapsible_qt_v01. 접거나 펴면 창 높이를 다시 맞춘다(tab_fit).

# 01.33  Profile · Create · Color 를 따로 접지 않고 접이식 섹션 하나(`Option`)에 담아 함께 접는다.
#        세 그룹은 원래 상자(QGroupBox) 모양 그대로. 상태 키 shortcut_settings_expanded (v01.32 의 키 3개는 안 읽음).

# 01.34  Tree 탭 글자 확대 / 축소 - 공용 viewZoom(A00110 View > Layers 와 같은 것). Ctrl + 휠 또는 Filter 줄 끝 [-] 100% [+],
#        글자 · 행 높이 · 들여쓰기가 함께 커지고 배율은 기억한다(Expand 창도 같은 배율). Framework fileTree 에 zoom_key 인자(기본 끔).

# 01.35  Shrink 애니메이션 "Path Search" - 짙은 남색 화면 안에서 폴더 그래프(노드 24 ~ 36 개)를 DFS 로 탐색, 탐색 중인 노드 · 선이
#        청록으로 빛나고 막다른 가지는 식으며, 목표를 찾으면 별 + 금색 경로. 바퀴(5.6 초)마다 다른 트리.
#        View > Shrink Animation 에서 Path Search(기본) / File Tree(기존) 선택, data/ui_state.json 에 기억.

# 01.36  Path Search 튜닝 - 탐색 갈래 3 개가 동시에(청록 · 보라 · 민트). 0.5 ~ 1 초 간격으로 엇갈려 출발하고,
#        목표를 찾으면(별 + 금색 경로) 잠깐 머문 뒤 곧바로 다음 목표로 - 화면이 쉬지 않는다. 한 바퀴 9 초, 그래프는 바퀴마다 바뀜.

# 01.37  Path Search - 그래프를 통째로 바꾸지 않고 깊이 1 가지를 하나씩 갈아 끼운다(약 3.5 초마다) - 탐색이 끊기지 않는다.
#        바꿀 가지는 새 탐색에서 빼고(은퇴), 지나던 탐색이 끝나면 잎부터 사라지고 같은 자리에 새 가지가 자람, 나머지는 미끄러져 재배치.
#        바퀴 끝 전체 페이드 없음. 노드(드라이브 · 폴더 · 파일 · 별) 크기 2 배.

# 01.38  줄인 창 크기 기억 - Shrink 한 뒤 사용자가 바꾼 창 크기를 기억해 다음 Shrink 도 그 크기(전엔 늘 272 x 155 로 돌아감, 사용자 요청).
#        data/ui_state.json 의 shrunk_size 에 남아 다시 켜도 그대로. 펼 때는 예전처럼 줄이기 전 크기.

# 01.39  Tree 탭에서 바꾼 창 크기 유지 - Tree 에서 창 크기를 바꾸고 다른 탭을 봤다가 돌아오면 그 크기 그대로(사용자 요청).
#        전엔 탭을 바꿀 때마다 tabFit 이 높이를 페이지에 다시 맞춰 Tree 창이 원래 높이로 돌아갔다. 다른 탭은 예전대로 자동 높이.

# 01.40  Junction > `Tree...` 팝업(폴더 체크): 폴더 a 를 고르고 체크한 뒤 다른 폴더 r 의 체크박스를 누르면 가끔 a ~ r 이 전부 체크되던 것 수정
#        (사용자 요청으로 확인 - A00210 File Date 와 같은 증상). 원인 · 수정은 공용 Framework checkTree(누르는 동안의 마우스 이동을 먹는다) -
#        이 툴의 코드는 바뀌지 않았다. 체크박스가 있는 곳은 이 팝업뿐(Tree 탭 · 리스트 · Junctions 표에는 없다).

# 01.41  Copy Names 탭 - 트리에서 체크한 폴더들의 이름으로 목적지에 빈 폴더를 만든다(파일은 복사 안 함, 사용자 요청).
#        이름 규칙은 A00330_NamingTool Quick Rename 처럼 Replace -> Trim(-1 Front / -1 Rear) -> Insert(Position) 순서,
#        미리보기 표에 새 이름 · 상태(ready / exists / duplicate / invalid name), Keep hierarchy 옵션. 로직은 core/name_copy.py.

# 01.42  Copy Names - Path Tree 와 Preview 사이 선을 끌면 트리가 컨트롤 줄 최소 폭(약 830px)에서 멈추지 않고 끝까지 줄어든다(사용자 요청).
#        좁아지면 트리 내용은 오른쪽부터 잘리고 Preview 가 덮는다.

# 01.43  ShortCut > Create > Path 다이얼로그의 Path 줄에 [Paste] - 클립보드 텍스트(첫 줄)를 경로로 붙여넣기(사용자 요청).
#        탐색기 '경로로 복사' 의 앞뒤 따옴표는 떼고 normpath. 클립보드가 비면 안내만.

# 01.44  Copy Names 탭 -> `Copy Folders` 탭. Structure 콤보(Flat / Keep hierarchy / Same as source) - `Same as source` 는 트리 루트 아래
#        구조를 목적지에 그대로 만든다(사용자 요청: 같은 이름 Animation x3 이 duplicate 로 빠지고 첫 폴더만 목적지 바로 아래 생김).
#        Flat 에서 이름이 겹치면 요약 줄에 경고 + Create 때 묻는다(Same as Source / Create Flat / Cancel). Keep hierarchy 체크박스는 콤보로.

VERSION = "01.44"
LAST_UPDATE = "2026-12-14"
