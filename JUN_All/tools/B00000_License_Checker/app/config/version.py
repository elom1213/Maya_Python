# -*- coding: utf-8 -*-
# B00000_License_Checker - version info
#
# 01.00  첫 버전 (계획서 docs/plans/B00000_License_Checker_plan.md).
#        이 PC 에서 라이선스 파일(*.jlic)을 찾아 유효한지와 그 이유를 알려 준다.
#        - 찾는 곳 : JUN_LICENSE_DIR · <Documents>/maya/JUN_License · %APPDATA%/JUN/license + Browse
#        - 검사   : 서명(Ed25519) -> PC 지문 -> 만료(+유예) -> 툴 범위 (Framework/license/jun_license)
#        - PC 지문(Machine ID) 표시 + 복사 (발급 요청용)
#        - 진입점 두 개 : 마야 셸프 run() / 윈도우 스탠드얼론 main() (run_standalone.bat)
#
# 01.01  온라인 해지 검사 추가. 01.00 은 오프라인 검사(evaluate_file)만 해서, 해지 목록에 오른 라이선스도
#        VALID 로 보였다 (릴리즈 툴의 guard 는 REVOKED 로 막는데 Checker 만 달랐다).
#        - 오프라인 통과분에 evaluate_online 을 더한다 = guard 와 같은 순서 · 같은 결과
#        - 새 상태 표시 : REVOKED · OFFLINE_STALE (NOT VALID) / OK_OFFLINE = "VALID (OFFLINE)"
#        - 해지 목록은 Search 한 번에 한 번만 받는다. 통과한 파일이 없으면 네트워크를 쓰지 않는다.

#
# 01.02  라이선스 **등록** - 파일을 창에 드래그 & 드롭하면 검사한 뒤 라이선스 폴더로 복사한다.
#        예전에는 Browse 로 고른 파일이 VALID 로 보여도 툴은 열리지 않았다 (Browse 는 검사만 하고,
#        릴리즈 툴의 guard 는 라이선스 폴더만 본다). 한 번 등록하면 유효한 동안 다시 할 필요가 없다.
#        - 드롭 = 등록. 유효하지 않은 파일(다른 PC · 만료 · 위조)은 복사하지 않고 이유만 보여 준다
#        - `Register` 버튼 (File > Register Selected) = 목록에서 고른 파일을 등록
#        - 목록에 `Registered` 열 (Yes = 툴이 찾는 폴더에 있음), 등록 전 유효 파일은 띠가
#          `VALID - NOT REGISTERED` (노랑)
#        - 같은 이름 · 다른 내용은 덮어쓴다 (갱신 받은 라이선스). 복사 로직 = app/core/register.py

VERSION = "01.02"
LAST_UPDATE = "2026-12-10"
