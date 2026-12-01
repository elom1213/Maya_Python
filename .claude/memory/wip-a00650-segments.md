---
name: wip-a00650-segments
description: A00650 Segments(Kangaroo Segments 재구현) 계획 상태 — 이름 · 링크 설계 · 원본 버그(B1 다중 메시 np.copy 실측)
metadata:
  type: project
---

2026-12-01 계획서만 작성(구현 전): `JUN_All/docs/plans/A00650_Segments_plan.md`.
원본 `0020_maya_plugin/0010_kangaroo/scripts/kangarooTabTools/segments.py` (읽기 전용, [[kangaroo-plugin-external-readonly]]).

- 사용자 결정 대기: 툴 이름(추천 `A00650_SegmentSkin`, 폴더 `A00650_Segments` 는 비어 있고 git 밖) · leftover 기본 · P2.
- 핵심 사실: 원본 분할 = 계층형 반공간(plane 법선 쪽을 그 조인트가, 자식 plane 이 덮어씀, 형제는 priority 내림차순, 나머지는 최저 priority 루트).
  `nurbsPlane` 기본 법선 +X(실측), `_r_` 이름이면 `reverseSurface`. 평평한 plane 은 무한 평면 판정이라 크기 무관.
- 원본 B1(실측): `createSkinCluster` 의 `np.copy(list of ragged arrays)` → numpy 2.2.6 ValueError — 메시 2개 이상이면 죽는다.
- 설계: plane.segJoint message 링크 · offsetParentMatrix = multMatrix(오프셋, joint.worldMatrix, plane.parentInverseMatrix) (재부모 안전) ·
  미러 짝은 [[framework-mirror-tokens]] → 위치 매칭. 골든 대조는 [[kangaroo-headless-golden-test]].
