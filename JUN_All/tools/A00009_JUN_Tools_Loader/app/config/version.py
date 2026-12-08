# -*- coding: utf-8 -*-
# A00009_JUN_Tools_Loader - version info
#
# 01.00  첫 버전 (계획서 docs/plans/A00009_JUN_Tools_Loader_plan.md).
#        체크한 마야 셸프를 프로파일로 저장 · 프로파일을 골라 마야에 불러오기(Overwrite / Create 확인) ·
#        Default 프로파일(마야 공장 셸프) · 프로파일 저장소 Pull / Push / Open Folder.
#        저장소 = ~/Documents/maya/JUN_Tools_Loader/repo, 원격 기본값 elom1213/JUN_Tools_Loader_repo.
# 01.01  이번 세션에 안 연 탭이 빈 셸프(버튼 0)로 저장되던 것 - '로드됨' 판정이 prefs 에 남은 shelfLoad<i>(지난 세션 값)을 믿었다.
#        이제 실제 버튼 수만 보고, 마야에서 얻은 셸프가 비었는데 셸프 파일에 버튼이 있으면 파일을 저장한다.
#        다른 PC 절대 경로 아이콘이 없으면 같은 파일 이름을 이 PC 아이콘 폴더에서 찾아 동봉한다.

VERSION = "01.01"
LAST_UPDATE = "2026-12-07"
