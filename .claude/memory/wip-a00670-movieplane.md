---
name: wip-a00670-movieplane
description: "A00670_MoviePlane v01.00 (2026-12-03) - mp4 -> ffmpeg jpg 캐시(영상 폴더/movie_cache) + 이미지 플레인 frame expression, 자동 time 연결은 fps 로 굳음, 마야 GUI 확인 대기"
metadata:
  node_type: memory
  type: project
  originSessionId: dcf7a48c-3885-4bed-9a22-83fee747ed82
  modified: 2026-12-03T08:26:11.966Z
---

`tools/A00670_MoviePlane` v01.00, 사용법 `JUN_All/docs/A00670_MoviePlane.md`, 계획서 `docs/plans/A00670_MoviePlane_plan.md`(0장 = 계획과 달라진 점).

- 사용자 결정 (2026-12-03): **캐시 = 영상이 있는 폴더 아래 `movie_cache/`** (워크스페이스 아님), ffmpeg 미동봉(File 메뉴로 경로, optionVar `JUN_A00670_ffmpegPath`),
  Half · 현재 뷰포트 카메라 기본, 트림 없음(나중에 사용자가 말함), **이 작업에서 다른 툴은 건드리지 않음**(`find_ffmpeg` 공용화 보류 — A00200 · A00480 에도 있음).
- ★ 이미지 플레인 `useFrameExtension` = time1 → unitConversion 자동 연결, **비율이 만들 때 fps 로 굳어** fps 바꾸면 틀린 장(24→30, t37 → 30번).
  `disconnectAttr` 후 `frame` expression(delete 만으론 "already controlled" 에러). file 노드는 자동 연결 자체가 없음. `frameOffset` 은 값에 안 보여 안 씀.
- ★ `cmds.sound` 는 mp4 를 못 읽음("cannot find file") → wav 추출. 마야는 숫자로 시작하는 이름의 앞 숫자를 뗌 → `node_base()` `mov_` 접두사.
- 시험 `tests/` 순수 29 · mayapy 22 · 오프스크린 UI 16 (시험 영상은 ffmpeg lavfi, ffmpeg 는 `A00670_FFMPEG` / PATH / `%TEMP%\ffmpeg.exe`).
- 런처(A00370) 버튼은 안 넣음(다른 툴 안 건드림 결정).

**Why:** 애니메이터 레퍼런스 영상을 마야 기본 이미지 시퀀스 방식(8단계)보다 쉽게 — 사용자 요청.
**How to apply:** 재개 시 계획서 P0 (부록 10-1 스니펫) · 8-3 S1~S4 GUI 확인 결과부터. 트림 · 런처 버튼 · ffmpeg 공용화는 사용자가 요청할 때.
관련: [[maya-codepage-nonascii-traps]], [[maya-time-context-traps]], [[undo-chunk-by-default]]
