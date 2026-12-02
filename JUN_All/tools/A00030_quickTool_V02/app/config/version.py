# -*- coding: utf-8 -*-
# A00030_quickTool_V02 - version info
#
# 02.00  레거시 maya.cmds 툴 A00030_quickTool(V01.16) 을 PySide(Qt) 로 재작성.
#        기능은 그대로 10개 버튼 6섹션. 로직을 app/core 로 분리하고, 결과는
#        print/warning 대신 공용 로그창(JUN_mod_log_qt_v01)에 쌓는다.
# 02.01  Shelf > Update Shelves 추가 : 지금 셸프 상태를 prefs/shelves 에 즉시 쓴다.
#        마야는 종료할 때만 저장해서, 켜 둔 채 새 마야를 띄우면 옛 셸프가 보였다.
# 02.02  공용 메뉴 바(JUN_mod_menuBar_qt_v01) 적용 — Help 에 Copy Tool Name.
# 02.03  File > Open Scene Folder 추가 : 씬이 저장된 폴더를 탐색기로 연다
#        (씬 파일이 있으면 그 파일을 선택한 채로).
# 02.04  Print > Print Hierarchy -> Copy Hierarchy : 로그 출력은 그대로 두고
#        같은 트리 텍스트를 클립보드에도 복사한다.

# 02.05  Select > Select Shapes 추가 : 선택한 오브젝트 대신 그 셰이프를 선택한다
#        (커브 -> nurbsCurve, 메시 -> mesh, 트랜스폼 아래 셰이프 전부, Orig 는 제외).

# 02.06  Attribute > Attribute Lock 추가 : 채널박스에서 고른 어트리뷰트를 선택한 오브젝트
#        전부에 대해 lock/unlock 토글(전부 잠겨 있으면 풀고, 아니면 잠근다. undo 한 번).
#        부모 복합이 잠겨 있으면 자식 unlock 이 조용히 무시되므로 부모를 풀고 형제를 다시 잠근다.

# 02.07  File 섹션(Copy Scene Folder · Open Scene Folder)을 UI 에서 숨김 - HIDDEN_SECTIONS.
#        코어 함수 · 핸들러 · SECTIONS 표의 줄은 그대로(A00480_FileTool 의 Path 탭과 겹쳐서).

# 02.08  Pin 켜짐(Pinned) = 연한 빨강 - 공용 Framework/qt/pin_style (A00240_PathTool 과 같은 색).

# 02.09  Animation > Delete BaseAnimation 추가 : MEL `delete BaseAnimation;` 과 같은 결과.
#        루트 레이어(animLayer -q -root)를 지워 레이어 전부 삭제, Base 커브는 다시 직접 연결.
#        undo 로 레이어가 안 돌아와서(mayapy 실측) 확인 팝업을 먼저 띄운다.

# 02.10  Animation > Delete BaseAnimation 제거 - A00110_animTool_V02 v02.35 Hot Key > Main 으로 옮겼다(사용자 요청).
#        코드는 v02.08 과 같다.

# 02.11  탭 구성 - 기존 섹션은 Quick 탭, 새 **Select Loop** 탭 추가(사용자 요청):
#        리스트(TSL)의 오브젝트를 순서대로 선택 → 해제를 반복한다. Select Time · Deselect Time(0 = 해제 없이 다음),
#        Repeat(끄면 한 바퀴), 리스트에서 고른 행부터 시작, 씬에 없는 항목은 한 번 알리고 건너뜀.
#        선택은 OpenMaya MGlobal 로 - cmds.select 는 매 단계 undo 가 쌓여 이전 작업 undo 를 밀어낸다.

VERSION = "02.11"
LAST_UPDATE = "2026-12-02"
