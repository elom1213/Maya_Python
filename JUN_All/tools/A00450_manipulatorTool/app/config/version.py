# -*- coding: utf-8 -*-
# A00450_manipulatorTool - version info
#
# 01.00  이동/회전/스케일 매니퓰레이터 축 굵기를 슬라이더로 라이브 조절 + Reset
# 01.01  로그창을 공용 위젯 `JUN_mod_log_qt_v01` 로 교체 (Expand / Clear / Copy)

# 01.03  Pin 켜짐(Pinned) = 연한 빨강 - 공용 Framework/qt/pin_style (A00240_PathTool 과 같은 색).
# 01.04  Move(등 도구별) 슬라이더 값이 매니퓰레이터에 안 들어가던 것 - ToolChanged 순간 currentCtx() 가 아직 이전 도구라
#        W 로 바꿔도 이전 도구 굵기를 밀어 넣었다. 판단을 idle(evalDeferred)로 미룬다. 비활성 도구 슬라이더는 로그로 한 번 안내.

VERSION = "01.04"
LAST_UPDATE = "2026-12-03"
