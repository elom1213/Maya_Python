# -*- coding: utf-8 -*-
# A00650_SegmentSkin - version info
# 계획서 docs/plans/A00650_SegmentSkin_plan.md (§0 진행표 · 재개 방법)
#
# 01.00  S0 툴 뼈대 - 창 · 탭 4개(Planes / Mirror / Skin / Proxy, 아직 빈 페이지) · 로그 · tabFit ·
#        드롭 설치 · 아이콘. 기능은 S1~ 에서 채운다.

# 01.01  S1 core - app/core/segment_data.py (그룹 · plane↔조인트 message 링크 · 계층 계산 · Exclude Joints 저장 ·
#        세트 펼치기 · 원점 root) + plane_builder.py (Create / Add · Auto/±XYZ 법선 · 크기 · 자동 priority ·
#        Rebuild / Reset / Re-aim / Flip). plane = joint.worldMatrix[0] → offsetParentMatrix 직결(유틸 노드 없음).
#        시험 test_planes 48/48 · test_tbm_scene 20/20 (TBM: 68 조인트 → plane 67, 0.18 s).

VERSION = "01.01"
LAST_UPDATE = "2026-12-01"
