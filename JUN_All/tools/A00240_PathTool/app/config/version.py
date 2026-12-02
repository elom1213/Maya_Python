# Python Script by Ji Hun Park
# last Update date : 2026-12-02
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

VERSION = "01.36"
LAST_UPDATE = "2026-12-02"
