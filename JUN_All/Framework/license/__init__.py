# -*- coding: utf-8 -*-
# Framework.license - 릴리즈 툴 라이선스 (계획서 docs/plans/JUN_Tool_Licensing_plan.md)
#
#   from Framework.license import jun_license
#   ok, reason = jun_license.check("A00410_SecondaryMotion")
#
#   jun_license : .jlic 찾기 + 검사 (서명 · PC 지문 · 만료 · 툴 범위)
#   machine_id  : 이 PC 의 지문
#   ed25519     : 순수 파이썬 서명 검증
#
# Framework 아래라 릴리즈 빌더가 툴마다 자동으로 동봉한다. 개인키는 여기에 없다.
