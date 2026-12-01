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

# 01.02  S2 Planes 탭 - Plane Group 콤보 · Joints 리스트(Add Hierarchy) · Exclude Joints 리스트(세트 Add = 멤버 펼침,
#        그룹에 저장) · 옵션(Skip origin root / Recreate / U / V / Size / Normal, optionVar) · Create Planes /
#        Add Planes to Selected · plane 트리(조인트 계층, Priority 스핀 · Normal 콤보 = Re-aim · CV · Verts) ·
#        Select Joint / Select Plane / Rebuild / Reset Shape / Flip Normal / Select Empty Planes / Refresh.
#        Delete 키로 지우면 노드 삭제 콜백이 트리를 다시 읽는다.

# 01.03  S3 core/segment_classify.py - read_planes(평면 SVD 판정 · 휜 plane 샘플) · side(근사 + 경계 띠만 closestPoint) ·
#        classify Auto(가까운 뼈 + plane 경계) / Kangaroo(원본 중첩, leftover = 가까운 뼈 · Original leftover).
#        Auto 법선: plane 받는 자식이 없으면 실제 자식 조인트 쪽 (원본 +X/`_r_` 규칙과 일치 - 골든 시험).
#        원본 대조 test_golden_kangaroo 7/7 (모든 버텍스 같음, 이름 · skeleton 그룹 없애도 같음).

# 01.04  S4 Skin - core/skin_writer.py (분할 → 원-핫 → 이웃 평균 스무딩 → Joint Locks · Blend → Max Influences →
#        undo 되는 일괄 쓰기 명령 segSkinSetWeights(app/plugin/jun_seg_skin_weights.py)) · core/bind_pose.py (bindPreMatrix 로
#        바인드 포즈 검사 · 복귀) · ui/skin_tab.py · ui/mesh_list.py. 실씬 Body 19,709 vtx 바인드 1.02 s (setAttr 방식 5.62 s).

# 01.05  S5 Mirror - core/plane_mirror.py (짝: 경로 조각별 mirror_tokens → 같은 루트 조인트 안 위치 → 가운데 · 수동,
#        사이드 = 월드 CV 반전 + V 반전 → 대상 로컬, 가운데 = 위치 기반 CV 짝 대칭, 없는 plane 은 Create 규칙으로 생성,
#        priority · Normal 복사) · ui/mirror_tab.py (짝 표 · Set Target · Axis · Direction · Create missing · Mirror Selected / All).

# 01.06  S6 P1 - core/preview.py (임시 색 복제본, 원본 숨김, undo 큐 밖, 저장 · 새 씬 · 창 닫기 전에 자동 끔) ·
#        core/plane_io.py (JSON Export / Import - CV 조인트 공간, 풀패스 → 네임스페이스 뗀 경로 → 유일한 짧은 이름 · Skin Joint) ·
#        Set / Clear Skin Joint · Select Unassigned(Kangaroo leftover) · 툴 문서 docs/A00650_SegmentSkin.md · 런처 RIG 프로파일.

# 01.07  S7 Place Between Chains - core/between.py (두 체인 사이 휜 판 U = n, V = 3, 원본 공식 + 행별 길이, 법선 = B 쪽,
#        segBetween ← A) · 분할: Auto = 판 반대편 버텍스만 상대 체인으로(체인 안 Auto 재판정), Kangaroo = 판이 B 의 plane ·
#        Mirror · Export/Import 에 짝 포함 · Planes 탭 Place Between Chains / Clear Between.

# 01.08  S8 Proxy - core/proxy.py (분할 → 면 주인 다수결 → 조인트별 메시, 여러 메시 합치기, Skin Joint 따름,
#        opm 직결 + 로컬 = 바인드 조인트 역행렬로 따라감) · undo/redo = 기록 밖에서 만들고 플러그인 명령 segRecordCreated
#        (app/plugin/jun_seg_record_created.py, MDagModifier) 로 등록 · ui/proxy_tab.py (Cut at planes 는 S9).

# 01.09  S9 Proxy `Cut at planes` - core/proxy_cut.py (주인이 다른 에지를 자식 plane · Between 판 교점에서 자르기:
#        polySubdivideEdge → 점 이동 → polyConnectComponents, 새 점은 면 투표에서 제외) · Proxy 탭 Cut 사용 가능.
#        계획서 S0~S9 완료. 전체 시험 279/279.

VERSION = "01.09"
LAST_UPDATE = "2026-12-01"
