# -*- coding: utf-8 -*-
# B00000_License_Checker - version info
#
# 01.00  첫 버전 (계획서 docs/plans/B00000_License_Checker_plan.md).
#        이 PC 에서 라이선스 파일(*.jlic)을 찾아 유효한지와 그 이유를 알려 준다.
#        - 찾는 곳 : JUN_LICENSE_DIR · <Documents>/maya/JUN_License · %APPDATA%/JUN/license + Browse
#        - 검사   : 서명(Ed25519) -> PC 지문 -> 만료(+유예) -> 툴 범위 (Framework/license/jun_license)
#        - PC 지문(Machine ID) 표시 + 복사 (발급 요청용)
#        - 진입점 두 개 : 마야 셸프 run() / 윈도우 스탠드얼론 main() (run_standalone.bat)

VERSION = "01.00"
LAST_UPDATE = "2026-12-08"
