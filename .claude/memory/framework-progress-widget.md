---
name: framework-progress-widget
description: Framework 공용 진행률 팝업(MOD_progress_qt_v01) — 오래 걸리는 작업에 게이지 창이 필요하면 새로 만들지 말고 이걸 쓴다
metadata: 
  node_type: memory
  type: project
  originSessionId: fb4a8dc4-f323-4f72-8ea8-9bbb59d15251
  modified: 2026-09-09T00:45:54.985Z
---

**`Framework/qt/MOD_progress_qt_v01.py` → `JUN_mod_progress_qt_v01`** (2026-09-09 승격,
`A00410_SecondaryMotion` Apply 에 처음 적용). 0~100% 게이지 + 단계 이름 + 세부 메시지 + 경과 시간을
띄우는 **모달 팝업**. 문서: `docs/Framework_MOD_progress_qt.md`.

```python
from Framework.qt import JUN_mod_progress_qt
dlg = JUN_mod_progress_qt.JUN_mod_progress_qt_v01(
    self, title="... - Apply",
    phases=[("Sampling scene", 30), ("Solving chains", 5), ("Baking keys", 65)])
dlg.start()
try:
    dlg.begin_phase(); core.sample(..., progress=dlg.callback())
    dlg.begin_phase(); core.write(...,  progress=dlg.callback())
finally:
    dlg.finish()                     # 예외로 빠져나가도 닫히게 finally 에
```

**Why:** 툴마다 진행 표시가 제각각이었다(A00430 은 창 내장 `QProgressBar`, A00420 은 로그 줄).
"작업 도는 동안 뜨는 팝업" 은 어느 툴에서나 같은 모양이라 위젯 하나로 모았다.

**How to apply:**
- **core 는 위젯을 모른다** — `progress(done, total, message=None)` **콜백만** 받는다.
  `None` 이면 아무 일도 안 하므로 **빠른 경로(프리뷰 등)에는 그냥 안 넘기면** 예전 코드 그대로다.
  core 함수 시그니처에 `progress=None` 하나만 추가하는 식으로 붙인다.
- **돌지 않는 단계는 목록에서 빼라.** 가중치가 자동 재정규화되어 0~100% 를 채운다.
  자리를 남겨 두면 게이지가 중간에서 멈추거나 건너뛰는 것처럼 보인다(`skip_phase()` 도 있다).
  가중치는 **실측 비용**으로 정한다 — 노드×프레임 `setKeyframe` 같은 기록 단계가 압도적으로 무겁다.
- **★ 값 갱신과 화면 갱신을 같이 스로틀하면 안 된다.** 비싼 건 `setValue` 가 아니라
  `QApplication.processEvents()` 다. 둘 다 30ms 로 묶었더니 **갱신이 뚝 끊긴 순간의 퍼센트가 화면에
  영영 안 올라갔다**(마지막 보고가 스로틀 창에 묻힌다 — 헤드리스 테스트가 잡았다).
  → 값은 늘 반영, `processEvents` 만 간격으로 묶는다.
- **닫기 버튼 없음 · Esc 무시 · ApplicationModal** 이 기본이다. 창만 닫히고 작업은 계속 도는 상태를
  만들지 않고, 도는 중에 버튼을 다시 못 누르게 한다. `cancellable=True` 는 **중단해도 안전한 작업에만**.
- 끝나면 `dlg.elapsed()` 로 로그에 `(3.4s)` 를 붙여 주면 다음번 대기 감각이 생긴다.
- 쓰는 툴: `A00410` Apply · `A00380` Apply Match(v01.11 — 미리보기 세션이 있으면 읽기 단계를 빼고 한 단계) ·
  `A00110_V02` LOC + Anim · Fix Sliding · Counter/Merge Layer · **Match Follow(v02.54, 단계 없이 한 게이지)**.
- 아직 안 옮긴 후보: `A00420_Wrapper`(로그 줄), `A00430_DemBone`(창 내장 게이지).

관련: [[wip-a00410-secondarymotion]], [[framework-timerange-widget]], [[framework-expand-widget]],
[[prefer-pyside-for-new-tools]], [[mayapy-headless-verify]]

- **2026-11-16 Cancel = 실행 전으로 자동 되돌리기**(사용자 요청): `cancellable=True` + `dlg.run_undoable(fn, ...)` → `(결과, cancelled)`, `dlg.reverted`.
  취소 뒤 다음 진행 보고가 `ProgressCancelled`(**BaseException** — core 의 `except Exception` 통과)를 던지고, run_undoable 이 덩어리를 undo.
  ★ 마야는 **빈 undo 덩어리를 큐에 안 남긴다** → 첫 변경 전 취소 시 `undo` 가 사용자의 이전 작업을 되돌림 → 덩어리 맨 앞에 표식 노드 생성 · 삭제.
  ★ `bakeResults` 등 C++ 한 번 호출은 못 끊는다(시간 콜백 예외를 마야가 삼킴) → 끝난 뒤 멈춤. 마야 콜백 안 progress 는 `BaseException` 까지 잡을 것.
  ★ mayapy 에선 currentTime 도 undo 큐에 쌓인다 → 시간 복원은 다를 때만. 적용: A00120 Bake IK/FK(v01.13). 나머지 툴은 아직(한 줄씩 붙이면 됨).
  시험 `Framework/tests/test_progress_cancel.py` 21/21.

- **2026-12-09 `callback(force=True)` · `step(force=)`**(A00275 v01.53 Transfer): 보고 **직후에 중간 진행을 안 주는 긴 호출 하나**(`copySkinWeights` 등)가
  오면, 그 보고가 30ms 간격에 걸려 호출이 끝날 때까지 화면에 안 올라간다 → 보고가 드문 작업은 `dlg.callback(force=True)`. 촘촘한 루프에는 쓰지 말고
  core 가 보고 횟수를 줄일 것(2% 마다). `done` 은 소수 가능 → 메시 하나 안쪽 단계는 `index + fraction` 으로(`weight_transfer_manager._stage`).
  ★ 팝업이 "이미 있는데 진행을 모르겠다" 는 요청은 **보고 단위가 굵은 것**(메시 1개 = 0% → 닫힘)부터 의심.

- **2026-12-09 A00275 v01.55 Weights > Move**: `move_weights(progress=)` — 메시 번호 + 안쪽 단계(From 조인트마다, 그 안에서도 스무딩 · 더하기).
  ★ 팝업이 떠 있는 동안 core 가 `confirm` 으로 **질문창을 띄우면 팝업(ApplicationModal)을 부모로** — 툴 창을 부모로 두면 팝업 뒤에 깔릴 수 있다
  (`move_tab._confirm` 이 `self._progress_dlg or self`). 시험은 `QMessageBox.question` 을 바꿔 끼워 부모를 확인.
