# -*- coding: utf-8 -*-
# A00600_SceneCleanup - version info
#
# 01.00  첫 버전 (계획서 docs/plans/A00600_SceneCleanup_plan.md). 체크한 항목대로 열린 씬 정리, undo 한 번.
#        항목: Display layers(defaultLayer 제외) · Animation layers(루트 BaseAnimation 까지 - Layer Editor 에 안 보이게)
#        · Unused nodes(Hypershade Delete Unused Nodes = MEL MLdeleteUnused). 창을 열 때 전부 체크.
#        정리 함수는 공용 Framework/core/maya_cleanup.py, 항목 = cleanup_items.ITEMS 에 클래스 하나씩.

# 01.01  항목 추가: Delete all namespaces - 네임스페이스 전부, 노드는 루트로 옮겨 남긴다(이름 겹치면 마야가 box1).
#        깊은 것부터 지운다(부모부터면 자식 네임스페이스가 루트로 올라와 남음 - 실측). 레퍼런스 네임스페이스와
#        그 부모는 남기고 경고(부모를 지우면 레퍼런스 네임스페이스가 옮겨짐 - 실측). Done 줄 "node(s)" 빼기.

# 01.02  항목 추가: Delete all keyframes on joints (사용자 요청) - 씬의 모든 조인트에서 키프레임 전부(키가 하나뿐이어도).
#        조인트를 움직이는 시간 키 커브(animCurveT*)를 지운다 - 애니 레이어 blend · pairBlend 뒤의 것까지 연결을 거슬러 찾는다.
#        조인트는 지금 자세로 남고, 드리븐 키 · 조인트가 아닌 노드의 키는 그대로. 레퍼런스 파일 안의 커브는 남기고 경고.
#        실행 순서는 Namespaces 다음 · Unused nodes 앞. maya_cleanup.delete_joint_keys. 시험 58/58.

VERSION = "01.02"
LAST_UPDATE = "2026-12-10"
