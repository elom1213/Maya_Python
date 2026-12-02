---
name: wip-a00210-log-replay-anim
description: A00210 v01.62 Shrink 애니메이션 "Log Replay"(로그 재생 = Event Sourcing, 바퀴 없음) + View > Shrink Animation(Log Replay / Folder), 선택은 ~/.jun_filemanager/ui_state.json
metadata:
  type: project
---

A00210_FileManager **v01.62** (2026-12-02) — `app/ui/log_replay_anim.py` `LogReplayAnimWidget`, 메뉴 `View > Shrink Animation`.

**Why:** 사용자가 A00240 Path Search([[wip-a00240-shrink-anim]])를 마음에 들어 하며 A00210 에도 "예쁘고 복잡한 알고리즘" 을 요청 →
후보 다섯(Merkle 동기화 · Git 그래프 · 힘 기반 계보 · 정렬 네트워크 · 가십) 뒤 "로그를 보고 파일을 미리 이해한다" 강조로 다시 넷(로그 재생 · 역색인 · 스캐너 요약 · 돋보기) →
**A. 로그 재생** 선택, "끝없이 재생되는 듯" 요청.

**How to apply:**
- 바퀴(cycle) 없음 — 카드 k 는 `k * CARD_PERIOD`(3.2초)에 들어오고 `Card(seed, k)` 로 결정적. 앞 카드가 떠나는 순간 다음 카드가 읽힘.
- 카드 교대 겹침 해결: 새 카드는 `ENTER_DELAY` 0.15초 뒤 읽기 선 쪽에서 작게 나오고(`_current_pose`), 떠나는 카드는 ease_out 으로 먼저 빨리 비켜남.
- 172 x 133 설계 좌표에 그리고 painter.scale 로 비율 유지(위젯 크기 무관).
- 선택 저장은 새 `core/ui_state.py`(경로는 **호출 시점** prefs.PREFS_DIR 아래 - 기존 시험이 PREFS_DIR 만 바꿔도 실제 파일을 안 건드림). A00240 의 data/ui_state.json 과 다른 자리.
- 검증 스크립트는 스크래치 `verify_a00210_log_anim.py`. 기존 test_data_folders 는 콘솔 cp949 에서 `—` 출력이 깨지므로 PYTHONIOENCODING=utf-8 로 돌릴 것. GUI 확인 아직.
- **v01.63**: 바탕 남색 → 짙은 자두색(사용자: A00240 과 같다). 툴마다 바탕색을 다르게 둔다 — A00240 남색 · A00210 자두색 · A00220 숲 녹색. 전체 정리는 `docs/Shrink_Animations.md`.
