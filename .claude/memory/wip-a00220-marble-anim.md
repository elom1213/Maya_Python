---
name: wip-a00220-marble-anim
description: A00220 v01.22 상태 애니메이션 "Marble"(옵저버 + 디바운스 마블 다이어그램) — 공룡과 같은 신호, QStackedWidget 로 평소 · Shrink 두 자리, View > Status Animation, prefs.json status_anim
metadata:
  type: project
---

A00220_BackupTool **v01.22** (2026-12-02) — `app/ui/marble_widget.py` `MarbleWidget`.

**Why:** 사용자 요청 — "파일을 관찰하다 저장 이벤트 발동 시 반응" 을 표현하고, 기능상으로도(공룡처럼) 저장 순간 눈에 띄게.
추천 넷(마블+디바운스 · 옵저버 레이더 · 메멘토 스택 · 심전도) 중 **1. 마블 다이어그램 + 디바운스** 선택. 툴의 Save Delay 가 곧 디바운스다.

**How to apply:**
- 공룡은 Shrink 전용이 아니라 **평소에도 상태 표시** — 그래서 메뉴 이름이 `Status Animation`(A00240/A00210 은 `Shrink Animation`).
  `status_anim`(QStackedWidget)에 공룡 · 마블을 담아 자리 이동은 묶음으로, 신호(`set_running` · `notify_save(path)` · `spin(paths)`)는 **둘 다에** 보낸다.
- 마블은 가상 시각(달리는 동안만 흐름). 숨어 있어도 달리는 중이면 시간이 흐르게(showEvent 에서 _last_ms 를 리셋하지 않음) — 안 그러면 디바운스 링이 실제보다 늦다.
- 공급 함수(set_sources)는 **람다로** — Control 그룹이 Settings(chk_auto · spn_delay)보다 먼저 만들어진다(바운드 메서드를 바로 넘기면 AttributeError).
- 시험 함정: `_on_save_detected` 는 같은 mtime 이면 무시(중복 발화 방지) → 시험에서 mtime 을 바꾸고 불러야 한다. Start 직후 첫 사이클이 전 파일을 백업한다(별이 이미 생김).
- 툴팁 문자열의 줄바꿈 이스케이프를 bash heredoc 패치로 넣으면 진짜 줄바꿈이 된다([[bash-heredoc-backslash-collapse]]) — 패치는 Write 로 만든 스크립트 파일로.
- 전체 정리: `docs/Shrink_Animations.md`. 관련 [[wip-a00240-shrink-anim]] · [[wip-a00210-log-replay-anim]]. GUI 확인 아직.
- **v01.24**: 줄인 창을 넓혀도 애니가 220px 에서 멈추던 것 = 헤더 행 `addStretch(1)` 이 남는 폭을 가져가고 애니는 비율 0 으로 들어감 →
  Shrink 때 `insertWidget(0, status_anim, 1)` + `setStretch(1, 0)`, 펼 때 `setStretch(0, 1)`. 저장 순간 화면 반짝 = `screen_flash()`(SCREEN_FLASH 0.45초).
  다른 Shrink 툴에 애니를 넣을 때도 애니 쪽 stretch 를 1 로 둘 것.
- **v01.25 관찰 파형**: 눈의 빛 자취 = 사인 곡선(`_samples` 를 `_wave_step` 이 SAMPLE_DT 마다 기록, `advance` 도 작은 단계로). 빠르기는 **화면 위 파장** 기준
  (`_wave_hz` = 판 흐름 속도 / 파장, paint 에서 갱신) — 시간 기준 Hz 는 Shrink 에서 빗살처럼 촘촘했다. 관찰 점 = 곡선과 레인의 교차.
  평소 색은 경로 하나, 붉은 · 금빛 조각만 따로(조각마다 펜 바꾸면 느림).
