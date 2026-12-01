---
name: wip-a00650-segments
description: A00650_SegmentSkin(Kangaroo Segments 재구현) — 계획 확정 · 재개는 계획서 맨 위 진행표, Auto 분할 · opm 직결 plane · TBM 테스트 씬
metadata:
  type: project
---

2026-12-01 계획 확정(구현 전): `JUN_All/docs/plans/A00650_SegmentSkin_plan.md` — **재개 = 그 문서 맨 위 '재개 방법' · §0 진행표**.
원본 `0020_maya_plugin/0010_kangaroo/scripts/kangarooTabTools/segments.py` (읽기 전용, [[kangaroo-plugin-external-readonly]]).

- 결정: 이름 `A00650_SegmentSkin` · leftover = 가까운 뼈 조인트 · P2(Between Chains · Proxy) 포함 · 삭제 = Delete 키 ·
  제외는 **`Exclude Joints` 리스트**(세트 이름 칸 아님, 세트 Add = 멤버 펼침, 그룹 `segExclude` 저장).
- 진행: S0~S9 ✅ v01.09 (2026-12-01, 계획 전부 구현, 279/279, 로컬 커밋 · 푸시 안 함 · 마야 GUI 확인 대기). 시험 `tests/run_all.py`.
- 트랩: 같은 부모 밑 plane 이름이 겹치면 마야가 번호를 붙인다(링크는 message 라 무관). CV 는 cmds.xform os 로만 쓴다(setCVPositions 는 undo 안 됨).
- 테스트 씬 `D:\D__02.Art\D__Asset\D__Character\D__TBM\D__Rig\D__Revision\JP__TBM_Basic_1050.mb`(**저장 금지**): Root_Body − auxJnt = 68,
  Root_Hair 와 같은 이름 84 → 풀패스 전용. 원본 중첩 방식 17/68 · 좌우 교차 280 → Auto(가까운 뼈 + plane 경계) 62/68 · 교차 0 · 0.12 s.
- plane 구속 = `joint.worldMatrix[0] → plane.offsetParentMatrix` 직결 + 조인트 로컬 CV(유틸 노드 없음 → Delete 후 잔여 0, 실측). 계층은 씬에 저장 안 하고 매번 계산.
- 핵심 사실: 원본 분할 = 계층형 반공간(plane 법선 쪽을 그 조인트가, 자식 plane 이 덮어씀, 형제는 priority 내림차순, 나머지는 최저 priority 루트).
  `nurbsPlane` 기본 법선 +X(실측), `_r_` 이름이면 `reverseSurface`. 평평한 plane 은 무한 평면 판정이라 크기 무관.
- 원본 B1(실측): `createSkinCluster` 의 `np.copy(list of ragged arrays)` → numpy 2.2.6 ValueError — 메시 2개 이상이면 죽는다.
- 미러 짝은 경로 조각별 [[framework-mirror-tokens]] → 위치 매칭. 골든 대조는 [[kangaroo-headless-golden-test]].
- 골든 트랩(S3): 원본 segments 를 헤드리스로 import 하면 settings 모듈이 Qt 메인 창을 찾다 죽는다 → 오프스크린 QApplication + `utilFunctionsQt.getMayaWindow = lambda: None`(프로세스 안에서만). 원본 실행 전 `_planes` 행렬을 한 번 읽어야 B15(미평가 plane 복제 = 원점 plane)를 피한다.
- S4: 웨이트 쓰기는 `segSkinSetWeights` 플러그인 명령(app/plugin, weights_bridge 로 데이터) — 버텍스별 setAttr 는 실씬 5.6 s. 플러그인 첫 로드가 undo 항목을 남기므로 undo_chunk 밖에서 ensure_plugin. 새 skinCluster 의 초기 웨이트 칸까지 덮어야 합이 1.
- 마야 redo 트랩(S8 실측): 한 undo 묶음에서 duplicate + 면 delete 를 두 번 이상 하면 redo 가 두 번째부터 재현 안 됨(undo 는 됨). 해결 = undo 끄고 만들고 `segRecordCreated`(MDagModifier.deleteNode → DAG 는 즉시 삭제되므로 바로 undoIt, undo=doIt / redo=undoIt) 로 등록.
