---
name: wip-a00600-scenecleanup
description: A00600_SceneCleanup - 체크한 항목대로 씬 정리(레이어 · 애니 레이어 루트까지 · 네임스페이스 · Hypershade Delete Unused), 항목 레지스트리
metadata:
  type: project
---

2026-11-05 v01.00 새 툴. 항목 = `app/core/cleanup_items.ITEMS` 에 클래스 하나씩(UI 는 ITEMS 를 읽는다), 정리 함수는
공용 `Framework/core/maya_cleanup.py`. 창을 열 때마다 전부 체크(기억 안 함 - 사용자 요구 "모두 체크").

- 사용자 결정: 머티리얼 정리 = **Hypershade Delete Unused Nodes 와 똑같이** → MEL `MLdeleteUnused` 그대로(mayapy 는 `source "MLdeleteUnused.mel"` 필요).
- 사용자 결정: **BaseAnimation 이 마야에 안 보이게** → `animLayer -q -root` 를 delete. 자식만 지우면 BaseAnimation 이 홀로 남는다.
  레퍼런스 애니 레이어가 있으면 루트를 못 지움 → 경고. 지운 뒤 Layer Editor 는 `updateAnimLayerEditor("AnimLayerTab")`.
- A00210 `ref_importer` 의 같은 규칙 코드는 아직 공용 모듈로 안 옮김(다른 툴 수정이라 요청 시).
- 2026-11-25 v01.01 `Delete all namespaces` - 노드는 루트로(merge). **깊은 것부터**(부모 먼저면 자식 ns 가 루트로 올라와 남음),
  레퍼런스 ns 는 read-only, **레퍼런스를 담은 부모 ns 도 남김**(지우면 레퍼런스 ns 가 루트로 옮겨져 이름이 바뀜) - 전부 mayapy 실측.
- 2026-12-10 v01.02 `Delete all keyframes on joints`(사용자 요청) - 모든 조인트의 시간 키 커브(animCurveT*)를 연결로 거슬러 찾아 삭제(애니 레이어 blend · pairBlend 뒤까지, `keyframe -q -name` 은 활성 레이어만이라 안 씀). 내 판단: 드리븐 키는 남김 · removed = 조인트 이름 · 순서는 Namespaces 다음. 레퍼런스 파일 안 커브는 경고.
- 시험 58/58, **GUI 확인 아직**. 새 항목 후보는 사용자가 계속 추가 예정.

**Why:** 사용자가 정리 항목이 계속 늘어난다고 함 → 항목 추가가 UI 수정 없이 되도록.
**How to apply:** 새 항목 요청 = 클래스 + ITEMS 한 줄 + maya_cleanup 함수 + 시험. 관련 [[wip-a00110-layer-range-merge]] (애니 레이어 합치기는 A00110).
