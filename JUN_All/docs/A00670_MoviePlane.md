---
title: A00670_MoviePlane 사용법
aliases: [Movie Plane, MoviePlane, A00670, 무비 플레인, mp4 이미지 플레인]
tags: [maya-python, tool-guide, imageplane, ffmpeg, video, pyside]
updated: 2026-12-03
---

# A00670_MoviePlane 사용법

**mp4 하나를 고르면 마야 프레임마다 영상의 한 장면이 뷰포트에 보이게** 한다.
마야 이미지 플레인의 `Use Image Sequence` 와 결과는 같지만, 변환 · 첫 이미지 지정 · 오프셋 계산 · fps 맞추기 · 소리를
**`Create` 한 번**으로 끝낸다. in-Maya PySide 툴(arch B). 계획 · 진단은 [`plans/A00670_MoviePlane_plan.md`](plans/A00670_MoviePlane_plan.md).

- **버전**: `app/config/version.py` (v01.00 — 첫 버전)
- **설치**: `__dragDrop_A00670.py` 를 Maya 뷰포트로 드래그&드롭 → 셸프 버튼 **Movie** → `tools.A00670_MoviePlane.run(True)`.
- **필요한 것**: **ffmpeg 와 ffprobe** (툴에 들어 있지 않다 — 아래 0장).

---

## 0. ffmpeg 준비 (처음 한 번)

1. ffmpeg Windows 빌드(예: gyan.dev 의 `ffmpeg-release-essentials.zip`)를 받아 아무 폴더에 푼다.
   `bin` 폴더에 `ffmpeg.exe` 와 `ffprobe.exe` 가 **함께** 있어야 한다.
2. 툴 창 **File > Set ffmpeg Path...** 에서 `ffmpeg.exe` 를 고른다 (같은 폴더의 `ffprobe.exe` 도 자동으로 쓴다).
   - 시스템 PATH 에 이미 ffmpeg 가 있으면 이 단계는 필요 없다 (**File > Use ffmpeg from PATH** 가 기본).
3. 못 찾으면 드롭 칸 아래에 빨간 줄 `ffmpeg ... not found` 가 뜨고 `Create` 가 꺼진다.

경로는 마야 `optionVar`(`JUN_A00670_ffmpegPath`) 에 저장된다.

---

## 1. 쓰는 법 (Create 탭)

```
┌ Movie Plane v01.00 ─────────────────────────────┐
│ [ Create ] [ Manage ]                           │
│ ┌──────────────────────────────────────────┐    │
│ │   Drop an mp4 here  or        [Browse...]│    │
│ └──────────────────────────────────────────┘    │
│ Video  File   shot010 ref.mp4                   │
│        Video  1920 x 1080 · 29.97 fps · 12.50 s │
│        Audio  Yes (aac)                         │
│        Scene  24 fps - the video is 29.97 fps   │
│ Options Timing (•) Retime to scene fps (~300 fr)│
│               ( ) Set scene fps to video        │
│               ( ) Every video frame (1:1)       │
│        Start frame [ 1 ] [Use current]          │
│        Camera  [Current view camera ▼]          │
│        Size    [Half ▼]  960 x 540 · ~56 MB     │
│        Outside range [Hold first / last frame ▼]│
│        [x] Import audio                         │
│        [x] Set playback range                   │
│        [x] Only in its camera view              │
│ [          Create Movie Plane          ]        │
│ ┌ log ─────────────────────────────────┐        │
└─────────────────────────────────────────────────┘
```

1. 탐색기에서 mp4 를 **창에 끌어다 놓거나** `Browse...`. 해상도 · fps · 길이 · 소리 유무가 바로 보인다.
2. 옵션은 그대로 두어도 된다 (아래 표). 고른 옵션은 다음에 열 때도 기억된다.
3. **Create Movie Plane** — 처음엔 진행 팝업에서 그림을 뽑는다(`Cancel` 가능). 끝나면 현재 뷰포트 카메라에 플레인이 붙는다.
4. 타임라인을 움직이면 프레임마다 그 시각의 그림이 보이고, 소리가 타임 슬라이더에 붙는다.

### 옵션

| 옵션 | 기본 | 뜻 |
|------|------|----|
| **Retime to scene fps** | ✔ | 마야 프레임 하나 = 그 프레임 시각의 영상 한 장. **영상 fps 가 달라도 그림과 소리가 끝까지 맞는다** |
| Set scene fps to video | | 씬 시간 단위를 영상 fps 로 바꾸고 영상 프레임을 그대로 쓴다. 확인 창이 뜬다 — **기존 키는 초 단위 시간을 유지**하므로 프레임 번호가 바뀐다(24 fps 의 48 → 29.97 fps 의 59.94). 마야에 그 fps 단위가 없으면(예: 12.5) 꺼진다 |
| Every video frame (1:1) | | 영상 한 프레임 = 마야 한 프레임. fps 가 다르면 빠르거나 느리게 재생되므로 소리는 넣지 않는다 |
| Start frame | 1 | 영상 첫 장이 보일 마야 프레임. `Use current` = 지금 프레임 |
| Camera | Current view camera | 마지막으로 클릭한 뷰포트의 카메라. `Selected camera` = 선택한 카메라, `New camera` = 새 카메라, `Free (in the scene)` = 카메라 없이 씬에 서 있는 판(영상 비율 그대로) |
| Size | Half | 캐시 그림 크기. 작을수록 재생이 가볍다. 옆에 예상 크기 · 용량 |
| Outside range | Hold first / last frame | 영상 길이 밖에서 첫 / 끝 장을 그대로 보여 준다. `Hide` = 플레인을 숨긴다 |
| Import audio | ✔ | 소리를 wav 로 뽑아 타임 슬라이더에 붙인다 (영상에 소리가 있을 때만) |
| Set playback range | ✔ | 재생 범위를 영상 길이로 (전체 애니메이션 범위는 넓히기만 한다) |
| Only in its camera view | ✔ | 그 카메라로 볼 때만 보인다 (다른 뷰포트에는 안 보임). Free 에는 해당 없음 |

---

## 2. 캐시 — 영상 옆 `movie_cache/`

뽑은 그림은 **영상이 있는 폴더 아래 `movie_cache/`** 에 저장된다.

```
D:/ref/shot010 ref.mp4
D:/ref/movie_cache/shot010_ref_3fa91c2e_24fps_half/
    _movie_meta.json            ← 원본 크기 · 수정 시각 · 추출 옵션 · 장수
    shot010_ref.0001.jpg ... shot010_ref.0300.jpg
    shot010_ref.wav
```

- **같은 영상 · 같은 옵션이면 다시 뽑지 않는다** — 로그 `Reusing cached frames: ...`. 영상 파일이 바뀌었거나(크기 · 수정 시각) 장이 빠져 있으면 새로 뽑는다.
- 폴더 이름은 영어 · 숫자만으로 만든다(영상 이름의 한글 등은 빠지고 해시로 구분). 마야는 일부 글자가 든 경로의 텍스처를 못 읽기 때문이다.
  영상 폴더 경로 자체에 마야가 못 읽는 글자가 있으면 `Create` 가 멈추고 다른 폴더로 옮기라고 알린다(한글은 괜찮다).
- **영상 폴더째 다른 PC 로 옮기면** 캐시도 같이 간다. 씬이 옛 경로를 가리키면 Manage 탭에서 `MISSING` 으로 보이고 `Relink...` 로 다시 잇는다.
- 지우려면 Manage 탭 `Delete` + `Also delete cached images`, 또는 폴더를 그냥 지워도 된다(다음 Create 때 다시 뽑는다).

---

## 3. Manage 탭 — 씬의 무비 플레인

| 칸 | 뜻 |
|----|----|
| Name / Camera | 플레인 이름, 붙은 카메라(`(free)` = 카메라 없음) |
| Start / Frames / fps | 시작 프레임 · 장수 · 뽑은 fps |
| Cache | `OK` = 첫 장 · 끝 장이 디스크에 있음, `MISSING` = 없음 (빨강) |

목록에서 하나를 고르면 아래에서 바로 고친다 (바뀌는 즉시 마야에 반영, 각각 Ctrl+Z 가능).

- **Start frame** — 숫자만 바꾸면 그림 · 소리가 함께 옮겨진다. 다시 뽑지 않는다.
- **Opacity** — 플레인 투명도(`alphaGain`). 놓을 때 한 번 적용된다.
- **Outside range** / **Only in its camera view** — Create 옵션과 같다.
- `Select` (목록 더블클릭도 같음) · `Show / Hide` · `Open Folder`(캐시 폴더 탐색기)
- `Relink...` — 같은 그림이 있는 다른 폴더를 가리키게 한다 (씬 · 영상을 옮긴 뒤).
- `Rebuild` — 원본 영상에서 같은 옵션으로 다시 뽑는다 (영상을 고쳤을 때).
- `Delete` — 플레인 · expression · 소리를 지운다. `Also delete cached images` 를 켜면 캐시 폴더도 (다른 플레인이 쓰면 남긴다).

목록은 탭을 열 때와 `Refresh` 때 씬에서 다시 찾는다.

---

## 4. 알아 둘 것

- **씬 fps 를 나중에 바꿔도 프레임이 어긋나지 않는다.** 마야가 `Use Image Sequence` 를 켤 때 만드는 자동 시간 연결은
  **만들 때 fps 로 굳어서**, 24 → 30 fps 로 바꾸면 37 프레임에 30 번째 그림을 보여 준다(mayapy 실측). 이 툴은 그 연결을 끊고
  `frame` 을 읽는 expression(`<플레인>Shape_A00670_expr`)으로 바꿨다. **이 expression 은 손으로 고치지 말 것** — Manage 탭에서 바꾼다.
- **Ctrl+Z 한 번**이면 Create 로 만든 플레인 · expression · 소리 · 카메라가 모두 사라진다(그림 캐시는 남는다).
- 플레인 셰이프에 `jun_` 어트리뷰트(원본 경로 · 캐시 · 시작 프레임 · 장수 · fps)가 붙는다. Manage 탭은 이것으로 플레인을 찾는다.
  `jun_startFrame` 은 Attribute Editor 에서 직접 바꿔도 된다(소리 offset 은 따로 맞춰야 하니 Manage 탭 권장).
- 재생이 끊기면 `Size` 를 Quarter 로, 또는 Playback speed 를 `Play every frame` 으로.
- mp4 외에 mov · avi · mkv · webm 도 ffmpeg 가 읽으면 그대로 된다(시험은 mp4 만).

## 5. 시험

`tools/A00670_MoviePlane/tests/` — 시험 영상은 ffmpeg lavfi 로 만든다 (`A00670_FFMPEG` 환경변수 또는 PATH).

| 파일 | 실행 | 내용 |
|------|------|------|
| `test_core_pure.py` | `python test_core_pure.py <work_dir>` | 순수 로직 29 (probe · 추출 장수 · 캐시 재사용 · 취소 · 한글 이름 · 프레임 매핑) |
| `test_maya_builder.py` | `mayapy test_maya_builder.py <work_dir>` | 마야 22 (시간 단위 표 · fps 변경 · hold/hide · 서브프레임 · undo · Relink · 삭제) |
| `test_ui_offscreen.py` | `mayapy test_ui_offscreen.py <work_dir>` | 오프스크린 UI 16 (ffmpeg 없음 · 예상 장수 · Create · 재사용 · Manage 편집 · Rebuild · Delete) |
