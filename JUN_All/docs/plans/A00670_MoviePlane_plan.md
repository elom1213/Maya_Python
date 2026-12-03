---
title: A00670_MoviePlane 계획서 - mp4 를 마야 프레임마다 한 장면씩 보기
aliases: [MoviePlane, A00670, 무비 플레인, mp4 이미지 플레인, Movie Plane]
tags: [plan, maya-python, imageplane, ffmpeg, video, pyside]
updated: 2026-12-03
---

# A00670_MoviePlane 계획서

**mp4 파일 하나를 고르면, 마야 타임라인의 프레임마다 영상의 한 장면이 뷰포트에 보이게** 하는 툴.
마야의 `file1.useFrameExtension` / 이미지 플레인 `Use Image Sequence` 와 결과는 같지만,
**사용자는 mp4 만 고르고 `Create` 한 번** 누르면 끝나야 한다.

- **작성일**: 2026-12-03
- **상태**: **v01.00 구현** (2026-12-03, P1 ~ P5) — 시험 순수 29 · mayapy 22 · 오프스크린 UI 16 모두 통과. **마야 GUI 확인(P0 · 8-3 S1 ~ S4) 대기**. 사용법 [`../A00670_MoviePlane.md`](../A00670_MoviePlane.md)
- **형태**: arch B (in-Maya PySide), `tools/A00670_MoviePlane/`
- **대상**: Maya 2024 (PySide2) 기준. `Framework.qt.qt` 래퍼를 써서 PySide6 마야에서도 돌게
- **이 문서만으로 구현할 수 있도록** 모든 결정 · 함수 · 시험 · 완료 기준을 적는다.
  구현자가 새로 정해야 하는 것은 9장 "열린 결정" 뿐이다(기본값도 정해 둠).

---

## 0. 구현 결과 (2026-12-03) — 계획과 달라진 점 · 새로 실측한 것

사용자 결정 (2026-12-03): D1 · D3 · D4 · D5 · D6 = 기본값, **D2 = 영상이 있는 폴더 아래 `movie_cache/`** (9장 표에 반영).
D6 에 따라 **다른 툴은 건드리지 않았다** (`find_ffmpeg` 는 툴 안에 따로).

| 항목 | 계획 | 실제 | 이유 |
|------|------|------|------|
| ffmpeg 실행 | `ui/extract_job.py` 의 `QProcess` | `core/ffmpeg_tools.run_ffmpeg` = `subprocess` + 읽기 스레드, 호출 스레드는 0.05 초마다 콜백 | Qt 없이 python 으로 시험(취소 포함)하려고. UI 는 콜백 안에서 `processEvents` + 진행 팝업 `check_cancel` → 마야 응답 유지 · `Cancel` 동작은 같다 |
| 추출 순서 묶음 | (4-2 흐름만) | `core/pipeline.py` — `extract` / `from_cache` / `ensure_audio` | 실패 · 취소(BaseException 포함) 때 폴더 삭제를 한 곳에서. 재사용 캐시에 wav 가 없는데 소리를 원하면 wav 만 보충 |
| 캐시 위치 | `<workspace>/sourceimages/movie_cache` + Settings `cacheRoot` | `<영상 폴더>/movie_cache` 고정 (D2). `hash8` 은 **파일 이름** + 크기 + mtime (폴더 경로 제외) | 영상 폴더째 옮겨도 재사용되게 |
| 설정 다이얼로그 | File > Settings (ffmpegPath · cacheRoot · jpgQuality) | File 메뉴 `Set ffmpeg Path...` / `Use ffmpeg from PATH` 만. jpg 품질은 `pipeline.JPG_QUALITY = 3` 고정 | cacheRoot 는 D2 로 불필요, 품질은 노출할 이유가 아직 없음 |
| 노드 이름 | `<slug>_moviePlane` | `node_base(slug)` — 숫자로 시작하면 `mov_` 접두사 | **마야는 숫자로 시작하는 이름의 앞 숫자를 떼어 버린다** (`30fps_audio` → `fps_audio_moviePlane`, 실측) |
| 범위 밖 hide | expression 이 항상 visibility 를 씀 | **hide 일 때만** visibility 줄을 넣고, 모드를 바꾸면 expression 을 다시 만든다 | hold 에서는 사용자가 트랜스폼을 자유롭게 숨길 수 있게. Manage `Show / Hide` 는 셰이프 visibility |
| Rebuild 옵션 | — | 캐시 메타의 `extract` 그대로 (`plane_registry.rebuild_plan`) | |

새로 실측한 것 (2-1 표에 이어서):

| # | 실험 | 결과 | 반영 |
|---|------|------|------|
| M11 | `MAYA_UNITS` 42 개 단위를 `currentUnit` 후 `currentTimeUnitToFPS` | **전부 일치** (`game` = 15) | 5-3 표 확정 (E0) |
| M12 | `currentTime(36.9999)` (film) | **37 로 반올림** — 마야 시간 해상도 | expression 의 `floor(frame + 0.0001)` 은 그대로. 시험은 36.5 / 36.75 로 (E6) |
| M13 | 24 fps 48 프레임 키 → `currentUnit 29.97fps` | 키가 **59.94** 로 — 초 단위 시간 유지 | `Set scene fps to video` 확인 문구 (6-2) |
| M14 | 오프스크린 창 폭 | 체크박스 긴 문구가 폭을 정함(731 px) → 문구를 줄이고 설명은 툴팁 → 533 px | |
| M15 | mayapy 종료 | `os._exit` 때 마야 노드 정리(`DynSlice` / `DependEngine`) 단계에서 크래시 스택이 찍힘 | 시험 결과 출력 뒤의 일이라 무관. 툴 코드 아님 |

---

## 목차

1. 목표와 "더 쉬움" 의 정의
2. 진단 — 실측한 마야 동작과 함정
3. 방식 결정
4. 툴 설계 (구조 · 데이터 흐름 · 노드 규약)
5. core 모듈 명세 (함수 단위)
6. UI 명세
7. 단계별 작업 (P0 ~ P5) 과 완료 기준
8. 시험 계획
9. 열린 결정 (기본값 포함)
10. 부록 — 탐침 스니펫 · ffmpeg 명령 모음

---

## 1. 목표와 "더 쉬움" 의 정의

### 1-1. 마야 기본 방식 (지금 사용자가 하는 일)

| # | 단계 | 어디서 | 실수 포인트 |
|---|------|--------|-------------|
| 1 | mp4 → 이미지 시퀀스 변환 | 마야 밖 (ffmpeg / Premiere / AE) | 번호 자릿수 · 시작 번호 · fps 지정 |
| 2 | 카메라에 Image Plane 생성 | View > Camera Attribute Editor | |
| 3 | 첫 이미지 선택 | Attribute Editor | |
| 4 | `Use Image Sequence` 체크 | Attribute Editor | |
| 5 | 시작 프레임 맞추기 | `Frame Offset` 계산 | 부호 · 1 시작 vs 0 시작 헷갈림 |
| 6 | 영상 fps ≠ 씬 fps 대처 | 1단계로 돌아가 다시 변환 | 소리와 그림이 점점 어긋남 |
| 7 | 소리 | wav 를 따로 뽑아 Import + 오프셋 | |
| 8 | 재생 범위 | Time Slider 직접 입력 | |

### 1-2. 이 툴 방식 (목표)

```
mp4 를 창에 드래그(또는 Browse) → 정보 자동 표시 → [Create]   ← 끝
```

**완료 기준 "쉬움"**:
- 기본 옵션 그대로 `Create` 한 번이면, 현재 뷰포트 카메라에 플레인이 붙고, 씬 프레임 = 영상 시간으로 맞고,
  소리가 붙고, 재생 범위가 영상 길이로 잡힌다.
- **시작 프레임 변경은 숫자 하나** (재변환 없음, 즉시 반영).
- 씬 fps 를 나중에 바꿔도 **프레임이 어긋나지 않는다** (2장 T2).
- 같은 mp4 를 다시 넣으면 **변환을 건너뛰고** 캐시를 재사용한다.
- 만든 플레인들을 툴 안 목록에서 보고 · 고치고 · 지운다.

### 1-3. 범위 밖 (하지 않음)

- 영상 편집(자르기 · 색 보정). 단, 시작/끝 구간 지정(트림)은 9장 D5 로 보류.
- mp4 외 포맷 정식 지원 — ffmpeg 가 읽으면 mov/avi/mkv 도 **그냥 된다**(막지 않음, 시험은 mp4 만).
- 렌더 결과에 영상 넣기 (이미지 플레인은 뷰포트 레퍼런스 용도).

---

## 2. 진단 — 실측한 마야 동작과 함정

### 2-1. 실측 결과 (2026-12-03, Maya 2024 mayapy standalone)

시험 영상: `ffmpeg -f lavfi -i testsrc=size=320x240:rate=30 -f lavfi -i sine -t 2` 로 만든 mp4.

| # | 실험 | 결과 | 의미 |
|---|------|------|------|
| M1 | `cmds.imagePlane(camera=cam)` | `['imagePlane1', 'imagePlaneShape1']` (트랜스폼, 셰이프) | 반환 순서 고정 — 셰이프는 `[1]` |
| M2 | 셰이프에서 `setAttr .useFrameExtension 1` | **`time1.outTime → timeToUnitConversion1 → .frameExtension` 이 자동 연결됨** | 이미지 플레인은 체크만으로 시간 연결. `file` 노드는 **자동 연결 없음**(`listConnections` = None) |
| M3 | film(24) 에서 생성 후 `currentUnit ntsc`(30) 로 바꿈, t=37 | **`frameExtension = 30`** (틀림) | 자동 unitConversion 의 `conversionFactor` 가 **생성 때 fps 로 굳는다** → T2 |
| M4 | ntsc 에서 생성, t=37 | `frameExtension = 37` | 생성 시점 fps 에선 맞음 |
| M5 | 자동 연결을 `disconnectAttr` 후 expression `ip.frameExtension = frame;` | film t37 → 37, ntsc t37 → 37 | **expression 은 fps 변경에 안전** → 채택 |
| M6 | 자동 연결이 있는 채로 `cmds.expression(...)` | `RuntimeError: Attribute already controlled ...` | **반드시 먼저 disconnectAttr** (unitConversion 노드 `delete` 만으로는 실패했다) |
| M7 | `frameOffset` 10 으로 바꿔도 | `frameExtension` 값은 그대로 (t37 → 37) | frameOffset 은 **이미지 읽을 때 내부에서** 더해짐(값엔 안 보임). 의미를 headless 로 확인 못 함 → **쓰지 않는다** (T3) |
| M8 | `cmds.imagePlane(camera=cam, fileName=x.mp4)` | `type = 0 (Image File)`, `useFrameExtension = False` | mp4 를 넣어도 Movie 타입이 되지 않는다 |
| M9 | `cmds.sound(file=x.mp4)` | `RuntimeError: cannot find file` | **소리는 wav 로 뽑아서** 넣어야 한다 |
| M10 | 이미지 플레인 기본값 | `type` enum = `Image File:Texture:Movie`, `frameCache 197`, `colorSpace sRGB`, `displayOnlyIfCurrent False`, `lockedToCamera True`, `depth 100`, `fit 1` | 4-4 에서 이 어트리뷰트들을 그대로 쓴다 |

환경:
- **ffmpeg 는 이 PC 의 PATH 에 없다.** 저장소의 기존 툴(`A00200_CSV_tool/arkit_facial_import.py:126`,
  `A00480_FileTool/app/core/csv_ops.py:182`)은 `shutil.which("ffmpeg")` 로 PATH 에서만 찾는다.
- mayapy 2024 에 `imageio` · `av` · `cv2` 없음, `numpy` · `PySide2` 있음 → **파이썬 디코딩 라이브러리는 기대하지 말 것**.
- `Framework/qt/qt.py` 는 `QtCore` 를 `*` 로 내보낸다 → `QProcess` 사용 가능.
  `Framework/qt/MOD_mayapyProcess_qt_v01.py` 가 QProcess + 줄 단위 출력 파싱 선례.

### 2-2. 함정과 대책

| # | 함정 | 결과 | 대책 |
|---|------|------|------|
| T1 | 마야 Movie 타입 이미지 플레인으로 mp4 직접 재생 | Windows 코덱 의존 · 스크럽 느림 · 프레임 정확도 불확실 (M8: 자동으로 Movie 가 되지도 않음) | **쓰지 않는다.** ffmpeg 로 이미지 시퀀스 캐시를 만든다 (3장) |
| T2 | 자동 시간 연결이 fps 를 굳힘 (M3) | 씬 fps 를 바꾸면 그림이 틀린 프레임을 보여 줌. 사용자는 눈치채기 어렵다 | 자동 연결을 끊고 **expression 으로 교체** (M5, M6) |
| T3 | `frameOffset` 의미 불명확 (M7) | 부호 · 기준 헷갈림 | 쓰지 않는다. 시작 프레임은 **expression 안의 커스텀 어트리뷰트** `jun_startFrame` 으로 처리 → 숫자 하나로 즉시 반영 |
| T4 | 영상 fps ≠ 씬 fps | 1:1 로 깔면 소리와 그림이 점점 어긋남 | 기본 = **씬 fps 로 리타임 추출** (`-vf fps=<씬fps>`): 마야 프레임 하나 = 영상의 그 시각 한 장. 3-3 참고 |
| T5 | 소수 프레임 (서브프레임 재생 · 스크럽) | `frameExtension` 은 정수 — 반올림 규칙이 모호 | expression 에서 `floor(frame + 0.0001)` 처럼 **명시적으로 내림**(시험 E6 으로 확정) |
| T6 | **cp949 밖 글자가 든 경로** | 메모 `maya-codepage-nonascii-traps`: 마야가 cp949 밖 글자 경로의 텍스처를 못 읽음 | **캐시 폴더 이름은 ASCII 로 만든다** (원본 이름을 ASCII 슬러그 + 해시 8자). 원본 mp4 경로는 ffmpeg 가 읽으니 무관 |
| T7 | 큰 영상 → 디스크 · 메모리 | 1080p 1분 30fps = 1800장 | 기본 **JPG q=3 + 해상도 1/2**. 생성 전에 예상 용량 표시. `frameCache` 는 기본 유지 |
| T8 | 변환이 길면 마야가 멈춤 | | ffmpeg 를 **`QProcess` 비동기**로 돌리고 `-progress pipe:1` 를 파싱해 진행률 + `Cancel` |
| T9 | 같은 영상 반복 변환 | 시간 낭비 | 캐시 폴더에 `_movie_meta.json` (원본 경로 · 크기 · mtime · 추출 옵션). 일치하면 재사용 |
| T10 | 씬을 다른 PC 로 옮김 | 절대 경로 이미지가 깨짐 | 캐시는 기본 **워크스페이스 `sourceimages/movie_cache/`** 아래. P4 에서 `Relink` 버튼(캐시 폴더 다시 지정) |
| T11 | 색이 탁하거나 진함 | 컬러 매니지먼트 규칙이 jpg 를 다른 공간으로 해석 | `colorSpace = sRGB`, `ignoreColorSpaceFileRules = 1` 로 고정 |
| T12 | undo | 생성 중 여러 명령 → undo 여러 번 | 마야 쪽 생성은 **undo chunk 하나** (메모 `undo-chunk-by-default`). ffmpeg 추출은 undo 대상 아님 |
| T13 | 리로드 후 기존 플레인 인식 | 모듈 전역에 목록을 두면 리로드에 날아감 | 목록은 **씬에서 태그 어트리뷰트로 다시 찾는다** (4-4). 상태는 씬에만 둔다 |

---

## 3. 방식 결정

### 3-1. 채택: ffmpeg 이미지 시퀀스 캐시 + 이미지 플레인 + expression

```
mp4 ──ffprobe──▶ 정보(fps, 크기, 길이, 오디오 유무)
    ──ffmpeg───▶ <cache>/<slug>.0001.jpg ... <slug>.NNNN.jpg  (+ <slug>.wav)
                     │
                     ▼
imagePlaneShape ── imageName = <slug>.0001.jpg, useFrameExtension = 1
                ── 자동 time 연결 끊음 → expression:
                   frameExtension = clamp(1, count, floor(frame - jun_startFrame + 1))
sound 노드      ── wav, offset = jun_startFrame
```

### 3-2. 기각한 대안

| 대안 | 기각 이유 |
|------|-----------|
| Movie 타입 이미지 플레인 | T1. 그리고 "프레임마다 한 장" 정확성을 보장 못 함 |
| file 노드 + polyPlane 텍스처 | 자동 시간 연결이 없고(M2) 셰이더 · UV · 뷰포트 텍스처 표시 설정까지 필요 — 오히려 더 복잡. 씬 안에 떠 있는 판이 필요하면 **카메라 없는 자유 이미지 플레인**(Camera = `Free`)으로 충족 |
| 파이썬에서 직접 디코딩 | mayapy 에 라이브러리 없음(2-1), 설치 요구는 "쉬움" 에 반함 |
| ffmpeg 동봉 | 9장 D1 — 기본은 동봉하지 않고 Settings 에서 경로 지정 |

### 3-3. 시간 매핑 모드 (Timing)

영상 fps = `vf`, 씬 fps = `sf`, 영상 길이 = `dur` 초.

| 모드 (UI 라벨) | ffmpeg | 장수 N | 뜻 | 기본 |
|----------------|--------|--------|----|------|
| `Retime to scene fps` | `-vf fps=sf` | `round(dur * sf)` | 마야 프레임 k = 영상 시각 `(k - start) / sf`. 소리와 항상 맞음 | **기본** |
| `Set scene fps to video` | 씬 `currentUnit` 를 `vf` 로 바꾼 뒤 위와 같음 | `round(dur * vf)` | 영상 원본 프레임 그대로. **확인 다이얼로그 필수**(씬 키가 있으면 경고) | |
| `Every video frame (1:1)` | fps 필터 없음 | 영상 프레임 수 | 영상 한 프레임 = 마야 한 프레임. fps 가 다르면 소리 어긋남 → 소리 옵션을 끄고 경고 | |

- `vf` 가 마야 표준 단위에 없으면(예: 12.5) `Set scene fps to video` 는 비활성 + 툴팁.
  fps → 마야 단위 매핑은 5-3 `fps_to_maya_unit()` 표.
- `vf == sf` 이면 세 모드가 같은 결과 — UI 에 `Video fps matches scene (XX fps)` 초록 표시.

---

## 4. 툴 설계

### 4-1. 폴더 구조 (A00660 과 같은 모양)

```
tools/A00670_MoviePlane/
├── __init__.py                 # from .launch import run
├── launch.py                   # A00660/launch.py 복제 후 이름만 바꿈 (dev/릴리즈 경로 판별 · 리로드 · 창 중복 닫기)
├── __dragDrop_A00670.py        # 셸프 설치 (고유 이름 규칙, 끝에서 sys.modules.pop(__name__))
├── icon/A00670_MoviePlane.png (+ .svg)
├── app/
│   ├── __init__.py
│   ├── config/__init__.py, version.py      # VERSION = "v01.00", LAST_UPDATE
│   ├── core/                               # UI 비의존. maya 의존은 plane_builder · plane_registry 만
│   │   ├── __init__.py
│   │   ├── ffmpeg_tools.py     # 찾기 · probe · 추출 명령 만들기 · progress 파싱 (maya/Qt 비의존)
│   │   ├── cache.py            # 캐시 폴더 이름 · meta json · 재사용 판정 (maya/Qt 비의존)
│   │   ├── timing.py           # fps ↔ 마야 단위, N 계산, expression 문자열 (순수 함수)
│   │   ├── plane_builder.py    # 이미지 플레인 · expression · sound · 범위 (maya.cmds)
│   │   └── plane_registry.py   # 씬의 무비 플레인 찾기 · 수정 · 삭제 (maya.cmds)
│   └── ui/
│       ├── __init__.py
│       ├── main_window.py      # 탭 2개: Create / Manage + 로그
│       └── extract_job.py      # QProcess 로 ffmpeg 실행 · 진행 · 취소 (Qt, maya 비의존)
└── tests/
    ├── make_test_media.py      # ffmpeg lavfi 로 시험 mp4 생성
    ├── test_core_pure.py       # timing · cache · ffmpeg 명령 문자열 (일반 python)
    └── test_maya_builder.py    # mayapy standalone 시험 (8장)
```

### 4-2. 데이터 흐름 (Create 버튼)

```
UI: 파일 선택
 └─ ffmpeg_tools.probe(path)            → MovieInfo  (UI 정보 칸 채움)
UI: [Create]
 ├─ timing.plan_extract(info, scene_fps, mode, scale) → ExtractPlan (N, out_fps, 예상 용량)
 ├─ cache.resolve(info, plan, root)     → CacheDir (경로, reusable?)
 ├─ reusable 가 아니면:
 │    extract_job.run(ffmpeg_tools.build_frames_cmd(...))   # QProcess 비동기, 진행 팝업
 │    (오디오 옵션) extract_job.run(ffmpeg_tools.build_audio_cmd(...))
 │    cache.write_meta(...)              # 끝까지 성공했을 때만
 │    cache.verify(cache_dir, N)         # 실제 장수 다시 셈 → 실제 N 으로 확정
 └─ plane_builder.build(BuildSpec)      # undo chunk 하나
      ├─ 카메라 결정 · imagePlane 생성
      ├─ 어트리뷰트 설정 · 태그 어트리뷰트 추가
      ├─ 자동 time 연결 끊고 expression
      ├─ (옵션) sound + timeSlider 연결
      └─ (옵션) playbackOptions 범위
```

**순서 이유**: 추출이 실패 · 취소되면 마야 씬은 건드리지 않는다. 메타는 성공 뒤에만 써서 반쯤 만든 캐시를 재사용하지 않는다.

### 4-3. 캐시 폴더 규약

```
<root>/                                   # 기본: <workspace>/sourceimages/movie_cache
└── <slug>_<hash8>_<fpsTag>_<scaleTag>/   # 예: shot010_ref_3fa91c2e_30fps_half
    ├── _movie_meta.json
    ├── <slug>.0001.jpg ... <slug>.NNNN.jpg   # 4자리, N ≥ 10000 이면 5자리
    └── <slug>.wav                            # 오디오 옵션 켜고 스트림이 있을 때만
```

- `slug` = 원본 파일 stem 에서 `[A-Za-z0-9_-]` 만 남기고 나머지는 `_`, 비면 `movie`, 최대 40자 (T6).
- `hash8` = `sha1(원본 절대경로 소문자 + 크기 + mtime)` 앞 8자 — 같은 이름 다른 영상 충돌 방지.
- `fpsTag` = `30fps`, `29.97fps` → `29_97fps`, 1:1 모드는 `src`.
- `scaleTag` = `full` / `half` / `quarter`.
- **루트 경로 자체에 cp949 밖 글자가 있으면** Create 전에 경고하고 Settings 에서 루트를 바꾸게 한다.

`_movie_meta.json`:

```json
{
  "tool": "A00670_MoviePlane",
  "version": 1,
  "source": {"path": "D:/ref/shot010 ref.mp4", "size": 12345678, "mtime": 1764744000.0},
  "probe":  {"width": 1920, "height": 1080, "fps": 29.97, "duration": 12.5, "frames": 375, "has_audio": true},
  "extract":{"mode": "retime", "out_fps": 24.0, "scale": "half", "format": "jpg", "quality": 3},
  "result": {"count": 300, "pattern": "shot010_ref.%04d.jpg", "audio": "shot010_ref.wav"},
  "created": "2026-12-03T17:00:00"
}
```

재사용 판정: `source.size`, `source.mtime`, `extract` 전체가 같고, `result.count` 만큼 파일이 실제로 있으면 재사용.

### 4-4. 마야 노드 규약

**이미지 플레인 셰이프에 붙이는 태그 어트리뷰트** (모두 `keyable=False`, 채널박스 숨김):

| 어트리뷰트 | 타입 | 용도 |
|------------|------|------|
| `jun_movieSource` | string | 원본 mp4 절대 경로. **이 어트리뷰트가 있으면 이 툴의 플레인** (registry 검색 키) |
| `jun_movieCache` | string | 캐시 폴더 |
| `jun_startFrame` | double | 영상 1번 장이 보일 마야 프레임. expression 이 읽음 |
| `jun_frameCount` | long | N |
| `jun_outFps` | double | 추출 fps (1:1 이면 영상 fps) |
| `jun_outside` | enum `Hold:Hide` | 범위 밖 동작 |
| `jun_sound` | message | 연결된 sound 노드 (`sound.message → jun_sound`) |

**설정하는 기본 어트리뷰트**:

| 어트리뷰트 | 값 |
|------------|----|
| `type` | 0 (Image File) |
| `imageName` | `<cache>/<slug>.0001.jpg` |
| `useFrameExtension` | 1 → 직후 자동 연결 끊기 (M2, M6) |
| `colorSpace` / `ignoreColorSpaceFileRules` | `sRGB` / 1 (T11) |
| `displayOnlyIfCurrent` | UI 옵션 (기본 1 — 그 카메라로 볼 때만) |
| `alphaGain` | UI Opacity (기본 1.0) |
| `depth` | 기본 유지 (100) |
| `fit` | 기본 유지 (1 = Best) |

**expression** (이름 `<imagePlaneShape>_A00670_expr`, `alwaysEvaluate=1`, `unitConversion="all"`):

```
// A00670_MoviePlane - do not edit by hand
float $k = floor(frame + 0.0001) - <shape>.jun_startFrame + 1;
<shape>.frameExtension = clamp(1, <shape>.jun_frameCount, $k);
<transform>.visibility = (<shape>.jun_outside == 0) || ($k >= 1 && $k <= <shape>.jun_frameCount);
```

- 문자열은 `timing.build_expression(shape, transform)` 이 만든다(순수 함수 → 일반 python 으로 시험).
- `<transform>` 은 `imagePlane` 트랜스폼. 카메라 아래 붙은 플레인도 자기 트랜스폼을 가진다(M1).
- `jun_startFrame` 를 바꾸면 **다음 평가 때 즉시 반영** — 재추출 없음.

**sound 노드**: `cmds.sound(file=wav, offset=start, name="<slug>_A00670_snd")`. `jun_startFrame` 바꿀 때
registry 가 `sound.offset` 도 같이 바꾼다. 타임 슬라이더 표시는 `cmds.timeControl("<gPlayBackSlider>", e=True, sound=snd, displaySound=True)`
(GUI 일 때만, `mel.eval("$t=$gPlayBackSlider")` 로 이름 얻기).

---

## 5. core 모듈 명세

함수 시그니처는 그대로 구현한다. 모든 반환 메시지는 **영어** (UI 로그에 붙음).

### 5-1. `ffmpeg_tools.py` (maya · Qt 비의존)

```python
def find_ffmpeg(user_path=None):
    """(ffmpeg, ffprobe) 경로. 순서: user_path(파일이거나 폴더) → 같은 폴더의 ffprobe → shutil.which.
    못 찾으면 (None, None)."""

class MovieInfo(object):   # 단순 데이터
    path, width, height, fps, duration, frames, has_audio, codec

def probe(path, ffprobe):
    """ffprobe -v error -print_format json -show_streams -show_format <path> 를 돌려 MovieInfo.
    fps 는 video stream 의 avg_frame_rate("30000/1001") 를 분수로 계산, 0 이면 r_frame_rate.
    frames 는 nb_frames, 없으면 round(duration * fps).
    실패하면 ValueError("Not a readable video: ...")."""

def build_frames_cmd(ffmpeg, info, out_dir, slug, out_fps=None, scale="half", quality=3, pad=4):
    """이미지 추출 명령 리스트 (shell=False 용).
    [ffmpeg, -hide_banner, -nostdin, -y, -i, src,
     -vf, "<filters>", -start_number, 1, -q:v, quality, -progress, pipe:1, -nostats,
     <out_dir>/<slug>.%0{pad}d.jpg]
    filters: out_fps 가 있으면 'fps=<out_fps>' , scale 은 half='scale=trunc(iw/4)*2:-2' quarter='scale=trunc(iw/8)*2:-2'.
    out_fps 는 분수 문자열로 넘긴다 (29.97 → '30000/1001') - 반올림 누적 방지."""

def build_audio_cmd(ffmpeg, info, out_wav):
    """[ffmpeg, -hide_banner, -nostdin, -y, -i, src, -vn, -acodec, pcm_s16le, -ar, 48000, -ac, 2, out_wav]
    (A00480 csv_ops._extract_wav 와 같은 계열)."""

def parse_progress_line(line):
    """-progress 출력 'frame=123' → ('frame', 123), 'progress=end' → ('end', None), 나머지 None."""
```

### 5-2. `cache.py` (maya · Qt 비의존)

```python
def make_slug(path): ...                 # 4-3 규칙
def make_dir_name(info, plan): ...       # <slug>_<hash8>_<fpsTag>_<scaleTag>
def resolve(info, plan, root):           # → dict(path, slug, reusable(bool), meta(dict|None))
def write_meta(cache_dir, info, plan, count, audio_name): ...
def count_frames(cache_dir, slug):       # 실제 jpg 장수 (연속 번호 검사, 빈 번호 있으면 ValueError)
def is_ascii_safe(path):                 # cp949 인코딩 가능 + ASCII 권장 판정 (T6)
def estimate_bytes(info, plan):          # 장당 대략 (w*h*0.12 바이트 @q3) * N - 표시용
```

### 5-3. `timing.py` (순수 함수)

```python
MAYA_UNITS = {  # fps → currentUnit 이름 (Maya 2024)
    15: "game",  # ← 실측 확정 필요
    24: "film", 25: "pal", 30: "ntsc", 48: "show", 50: "palf", 60: "ntscf",
    23.976: "23.976fps", 29.97: "29.97fps", 47.952: "47.952fps", 59.94: "59.94fps",
    12: "12fps", 16: "16fps", 20: "20fps", 40: "40fps", 75: "75fps", 80: "80fps",
    100: "100fps", 120: "120fps", 240: "240fps",
}
```
> **구현 첫 단계에서 실측으로 표를 확정한다**: mayapy 에서 각 이름으로 `currentUnit(time=..)` 후
> `mel.eval("currentTimeUnitToFPS")` 를 찍어 맞는지. (`game` = 15 인지 등 "실측 확정 필요" 표시한 항목.)
> 비교는 `abs(a - b) < 0.01`.

```python
def scene_fps():                         # mel currentTimeUnitToFPS (maya 필요 - plane_builder 쪽에 둬도 됨)
def fps_to_maya_unit(fps):               # 표 조회, 없으면 None
def fps_fraction(fps):                   # 29.97 → "30000/1001", 23.976 → "24000/1001", 정수 → "30"
def plan_extract(info, scene_fps, mode, scale):
    """mode: 'retime' | 'set_scene' | 'one_to_one' → ExtractPlan(out_fps, expected_count, mode, scale).
    expected_count 는 표시용 - 최종 N 은 cache.count_frames 로 확정한다 (ffmpeg fps 필터가 ±1 장 다를 수 있음)."""
def build_expression(shape, transform):  # 4-4 문자열
def frame_for_time(k, start, count, outside):   # 시험용 기준 구현: 마야 프레임 k → (장 번호, 보임 여부)
```

### 5-4. `plane_builder.py` (maya.cmds)

```python
class BuildSpec(object):
    cache_dir, slug, count, out_fps, source_path,
    camera_mode,   # 'current' | 'selected' | 'new' | 'free'
    start_frame, outside ('hold'|'hide'), opacity, only_if_current,
    sound_wav (None 이면 소리 없음), set_range (bool)

def build(spec, log=None):
    """undo chunk 하나 (`cmds.undoInfo(openChunk=True, chunkName="A00670 Create")` … finally closeChunk).
    1) 카메라 결정
       current : 활성 모델 패널의 카메라 (`cmds.getPanel(withFocus)` 가 modelPanel 아니면
                 `cmds.getPanel(type='modelPanel')` 중 보이는 첫 패널, 그래도 없으면 persp)
       selected: 선택된 트랜스폼/셰이프 중 camera 셰이프를 가진 첫 것, 없으면 ValueError("Select a camera.")
       new     : cmds.camera(name="<slug>_cam") + 패널 전환은 하지 않음
       free    : cmds.imagePlane() (camera 인자 없음)
       ※ 카메라 셰이프가 startup 카메라(persp 등)여도 허용. 단 로그에 'Attached to persp' 남김.
    2) tr, shape = cmds.imagePlane(camera=cam) ; rename → '<slug>_moviePlane'
    3) 4-4 표의 어트리뷰트 · 태그 추가
    4) useFrameExtension=1 → frameExtension 소스 플러그 disconnectAttr (M6) → expression 생성
    5) sound_wav 가 있으면 sound 생성 · message 연결 · (GUI 면) 타임슬라이더 연결
    6) set_range 면 playbackOptions(min=start, max=start+count-1, ast/aet 도 넓히기만 - 좁히지 않음)
    반환: shape 이름"""
```

### 5-5. `plane_registry.py` (maya.cmds)

```python
def list_planes():          # ls(type='imagePlane') 중 jun_movieSource 가진 것 → [PlaneEntry]
                            # PlaneEntry: shape, transform, camera(or None), source, cache, start, count, fps,
                            #             sound, cache_ok(이미지 첫·끝 장 존재)
def set_start(shape, frame) # jun_startFrame + 연결된 sound.offset 함께 (undo 하나)
def set_opacity(shape, v)   # alphaGain
def set_outside(shape, mode)
def set_only_if_current(shape, on)
def set_visible(shape, on)  # 트랜스폼이 아니라 셰이프 displayMode? → 아님. expression 이 visibility 를 쓰므로
                            # 대신 셰이프의 'visibility' 를 쓴다 (트랜스폼 visibility 와 독립) - E9 로 확인
def delete(shape, delete_cache=False)  # expression · sound · 플레인 삭제 (+ 캐시 폴더 shutil.rmtree, 확인은 UI 가)
def relink(shape, new_cache_dir)       # 새 폴더에서 같은 slug 패턴 찾고 count 검사 후 imageName · jun_movieCache 교체
def select(shape)
```

---

## 6. UI 명세

모든 문자열 영어 (전역 규칙 6장). 창 테마는 `ThemeManager.load_theme_to_widget(win, "slate_dark")`
(마야 전역에 `setStyleSheet` 금지 — A00660 계획서 1장 사고). 창 부모 = `Framework.qt.maya_window.maya_main_window()`.

### 6-1. 창 구성

```
┌ A00670 Movie Plane  v01.00 ───────────────────────────────┐
│ File  Help                                    (공용 메뉴바)  │
│ [ Create ] [ Manage ]                                       │
│ ┌─ Create ────────────────────────────────────────────────┐ │
│ │ ┌───────────────────────────────────────────────┐       │ │
│ │ │   Drop an mp4 here  or  [Browse...]           │       │ │
│ │ └───────────────────────────────────────────────┘       │ │
│ │ File      D:/ref/shot010 ref.mp4                        │ │
│ │ Video     1920 x 1080 · 29.97 fps · 12.50 s · 375 fr    │ │
│ │ Audio     Yes (aac)                                     │ │
│ │ Scene     24 fps   ⚠ Video fps differs from scene       │ │
│ │                                                         │ │
│ │ Timing    (•) Retime to scene fps   → 300 frames        │ │
│ │           ( ) Set scene fps to video (29.97 fps)        │ │
│ │           ( ) Every video frame (1:1) → 375 frames      │ │
│ │ Start frame [   1 ]   [Use current]                     │ │
│ │ Camera    [Current view camera ▼]  (Current/Selected/New/Free) │
│ │ Size      [Half ▼]  (Full/Half/Quarter)   ~ 46 MB       │ │
│ │ [x] Import audio   [x] Set playback range               │ │
│ │ [x] Show only when looking through camera               │ │
│ │ Outside range [Hold first/last ▼]                       │ │
│ │                                                         │ │
│ │ [            Create Movie Plane              ]          │ │
│ └─────────────────────────────────────────────────────────┘ │
│ Log ─────────────────────────────────────── (공용 로그)     │
└─────────────────────────────────────────────────────────────┘
```

Manage 탭:

```
│ [Refresh]                                           │
│ Name              Camera   Start  Frames  fps  Cache│
│ shot010_ref_...   persp    1      300     24   OK   │
│ walk_ref_...      (free)   101    48      24   MISSING │
│ ── 선택한 항목 ──                                     │
│ Start frame [ 1 ]  Opacity [====|----] 0.60          │
│ Outside [Hold ▼]  [x] Only when looking through      │
│ [Select] [Show/Hide] [Open Cache Folder] [Relink...] │
│ [Rebuild]  [Delete]  ( [ ] also delete cached images)│
```

### 6-2. 동작 규칙

| 항목 | 규칙 |
|------|------|
| 드롭 | 창 전체가 `dragEnterEvent` 로 파일 URL 하나 받음. 여러 개면 첫 번째만 + 로그 `Only the first file is used.` |
| 파일 선택 직후 | `probe` → 정보 칸 채움. 실패하면 정보 칸 비우고 `Create` 비활성, 로그 에러 |
| ffmpeg 없음 | 드롭존 아래 빨간 줄 `ffmpeg not found. Set it in File > Settings.` + `Create` 비활성 |
| Timing 라디오 | 선택 즉시 예상 장수 · 용량 갱신. `Set scene fps to video` 는 단위 없으면 비활성 |
| `Use current` | `cmds.currentTime(q=True)` 를 Start frame 에 |
| Create | 4-2 순서. 추출 중 진행 팝업(`JUN_mod_progress_qt_v01`, phases = `Extracting frames 85`, `Extracting audio 10`, `Building plane 5`; 재사용이면 앞 두 단계 빼서 재정규화). `Cancel` → `QProcess.kill()` + 그 캐시 폴더 삭제 + 로그 `Cancelled.` |
| 완료 | 로그 `Created <shape> on <camera>: <N> frames from frame <start>.` + Manage 탭 목록 갱신 |
| 재사용 | 로그 `Reusing cached frames: <dir>` |
| Set scene fps | `QMessageBox` 확인 `Change scene time unit from 24 fps to 29.97 fps? Existing keys keep their time in seconds.` (실제 동작은 E8 로 확인 후 문구 확정) |
| Manage 편집 | 위젯 값 바꾸면 즉시 registry 호출 (스핀박스는 `editingFinished`, 슬라이더는 놓을 때 — 메모 `qdoublespinbox-keyboard-tracking`) |
| Delete | 확인 다이얼로그. `also delete cached images` 체크 시 같은 캐시를 쓰는 다른 플레인이 있으면 캐시 삭제는 건너뛰고 로그 |

### 6-3. 설정 (File > Settings 다이얼로그)

`optionVar` 저장 (A00640 · A00620 선례). 키 접두사 `JUN_A00670_`.

| 키 | 기본 |
|----|------|
| `ffmpegPath` | `""` (= PATH 검색) |
| `cacheRoot` | `""` (= `<workspace>/sourceimages/movie_cache`) |
| `jpgQuality` | 3 (ffmpeg `-q:v` 2~10, 낮을수록 고화질) |
| `lastDir` | Browse 시작 폴더 |
| 마지막 옵션들 | Timing · Size · Camera · 체크박스 상태 기억 |

---

## 7. 단계별 작업과 완료 기준

각 단계 끝에 **로컬 커밋** (푸시는 사용자가 그 턴에 요청할 때만 — 전역 규칙 2장).
커밋 메시지 예: `feat(A00670_MoviePlane): P1 core - ffmpeg probe/extract and cache`.

### P0 — 마야 GUI 탐침 (사용자, 10분)

headless 로 못 보는 것을 GUI 에서 확인한다. 부록 10-1 스니펫을 Script Editor 에 붙여 실행.

- [ ] G1 expression 방식 시퀀스가 뷰포트에 프레임마다 바뀌어 보이는가
- [ ] G2 30fps 1080p jpg (q3, half) 재생이 실시간에 가까운가 — `Playback speed = Real-time` 에서 fps 표시(HUD) 기록
- [ ] G3 (참고용) `frameOffset` 의 실제 의미 — 10 을 넣으면 1 프레임에 11번 장이 보이나 / -9 번 장인가
- [ ] G4 (참고용) Movie 타입에 mp4 를 넣으면 보이는가
- 결과를 이 문서 2-1 표에 `G1~G4` 행으로 추가. **G1 이 실패하면 3장 결정을 다시 본다** (그 외는 진행).

### P1 — 순수 core (`ffmpeg_tools`, `cache`, `timing`)

- [x] 4-1 폴더 생성 (A00660 에서 `launch.py`, `__init__.py`, `__dragDrop_A00660.py`, `app/config` 복제 후 이름 치환)
- [x] 5-1, 5-2, 5-3 구현
- [x] `tests/make_test_media.py` — 부록 10-2 명령으로 `30fps_audio.mp4`, `23976_noaudio.mp4`, `25fps_odd_size.mp4`(321x241) 생성 → 스크래치/임시 폴더
- [x] `tests/test_core_pure.py` 의 C1~C8 통과 (8장)
- **완료 기준**: 일반 python 으로 시험 전부 통과, maya import 없음

### P2 — 마야 core (`plane_builder`, `plane_registry`)

- [x] 5-3 MAYA_UNITS 표 실측 확정 ("실측 확정 필요" 주석 제거)
- [x] 5-4, 5-5 구현
- [x] `tests/test_maya_builder.py` 의 E1~E10 통과 (mayapy standalone)
- **완료 기준**: mayapy 시험 통과. 특히 E3(fps 변경 후에도 맞는 장), E5(start 변경 즉시 반영), E7(undo 한 번에 전부 사라짐)

### P3 — UI

- [x] `extract_job.py` — `QProcess` 실행, stdout 줄 파싱(`parse_progress_line`) → 진행 콜백, stderr 마지막 20줄 보관(실패 로그용), `kill()` 취소. `MOD_mayapyProcess_qt_v01.run_job` 구조 참고 → **실제: `core/ffmpeg_tools.run_ffmpeg`(subprocess + 스레드)로 대체** (0장)
- [x] `main_window.py` — 6장 전부. 공용 위젯: `JUN_mod_menuBar_qt_v01`, `JUN_mod_log_qt_v01`, `JUN_mod_tabFit_qt_v01`, `JUN_mod_progress_qt_v01`, `JUN_mod_sliderStyle_qt_v01`(Opacity), Manage 목록은 `QTreeWidget` + `JUN_mod_treeExpand_qt_v01` 불필요(평면 목록)
- [x] 오프스크린 UI 시험 U1~U4 (8장)
- **완료 기준**: 마야 GUI 에서 시나리오 S1~S4 (8-3) 사용자 확인

### P4 — 마무리 기능

- [x] Manage `Relink...` / `Rebuild` / `Open Cache Folder`
- [x] 캐시 루트 cp949 경고 (T6)
- [x] 씬 열 때 캐시 MISSING 표시 (Manage 탭 Refresh 시)

### P5 — 배포 · 문서

- [x] `__dragDrop_A00670.py` + `icon/` (메모 `new-tool-needs-icon`, 기존 `A00520 icon_builder` 로 생성) → 실제: SVG 를 손으로 그리고 mayapy `QSvgRenderer` 로 32 px PNG
- [x] 사용법 `docs/A00670_MoviePlane.md` (스크린샷 자리, ffmpeg 설치 안내 포함)
- [x] `app/config/version.py` · `docs/WORKLOG.md` (최신이 위) · `docs/portfolio` EN/KR (메모 `update-portfolio-on-tool-work`)
- [x] 메모 `wip-a00670-movieplane.md` + `index-tools.md` 한 줄 + `MEMORY.md` 툴 줄
- [ ] (선택) A00370 ToolLauncher 버튼 추가 — **이번엔 안 함** (D6: 다른 툴은 건드리지 않음)

---

## 8. 시험 계획

### 8-1. 순수 시험 (`test_core_pure.py`, 일반 python + ffmpeg)

| # | 내용 | 기대 |
|---|------|------|
| C1 | `fps_fraction(29.97)`, `(23.976)`, `(30)` | `30000/1001`, `24000/1001`, `30` |
| C2 | `probe(30fps_audio.mp4)` | fps 30, 2.0 s, frames 60, has_audio True |
| C3 | `probe(23976_noaudio.mp4)` | fps ≈ 23.976, has_audio False |
| C4 | `build_frames_cmd` half · retime 24 | `-vf fps=24,scale=trunc(iw/4)*2:-2`, `-start_number 1`, 패턴 `%04d` |
| C5 | 실제 추출 30fps 2s → retime 24 | `count_frames` = 48 (±1 허용 시 원인 기록) |
| C6 | `make_slug("샷 010 (ref).mp4")` | ASCII 만, 비지 않음 |
| C7 | 같은 입력 두 번 `resolve` | 두 번째 `reusable=True`. mtime 바꾸면 False |
| C8 | `frame_for_time(k, start=101, count=48, 'hold'/'hide')` | k=100 → (1, hold 보임 / hide 안 보임), k=101 → 1, k=148 → 48, k=149 → (48, hold 보임/hide 안 보임) |

### 8-2. 마야 시험 (`test_maya_builder.py`, mayapy standalone)

| # | 내용 | 기대 |
|---|------|------|
| E1 | `build` (free 카메라) | 태그 7개 존재, `imageName` 첫 장, `type` 0 |
| E2 | `frameExtension` 입력 | 연결 소스가 expression 노드 (unitConversion 아님) |
| E3 | film 에서 생성 → ntsc 로 바꿈 → t=37 | `frameExtension = 37 - start + 1` (M3 재발 없음) |
| E4 | start=101, t=100 / 101 / 148 / 149 | `frame_for_time` 과 일치 (hold · hide 둘 다, hide 는 트랜스폼 visibility 확인) |
| E5 | `set_start(shape, 11)` 후 t=11 | `frameExtension = 1`, sound offset = 11 |
| E6 | t=36.5 / 36.9999 | `frameExtension` = 36 기준 장 (내림 확인) |
| E7 | build 후 `cmds.undo()` 한 번 | 플레인 · expression · sound 모두 없음 |
| E8 | `Set scene fps to video` 경로 — 키가 있는 씬에서 currentUnit 변경 | 키의 시간 동작 기록 → 6-2 문구 확정 |
| E9 | `set_visible(False)` 후 hide 모드 expression 평가 | 셰이프가 안 보임이 유지되고 expression 과 충돌 없음 |
| E10 | `delete(shape, delete_cache=True)` | 노드 · 캐시 폴더 없음, 다른 플레인 캐시 공유 시 폴더 남음 |

### 8-3. GUI 시나리오 (사용자 확인)

| # | 시나리오 | 기대 |
|---|----------|------|
| S1 | 24fps 씬에 30fps 소리 있는 mp4 드롭 → Create | 영상 길이만큼 범위 · 재생 시 소리와 입 모양이 끝까지 맞음 |
| S2 | 같은 mp4 다시 Create | 변환 팝업 없이 즉시 (`Reusing cached frames`) |
| S3 | Manage 에서 Start 1 → 101 | 즉시 101 부터 시작, 소리도 이동 |
| S4 | 큰 영상 변환 중 Cancel | 마야 응답 유지, 캐시 폴더 없음, 씬에 노드 없음 |

### 8-4. 오프스크린 UI 시험 (QT_QPA_PLATFORM=offscreen, 메모 `offscreen-size-needs-theme`)

| # | 내용 |
|---|------|
| U1 | 창 생성 · 테마 적용 · 탭 전환 에러 없음 |
| U2 | ffmpeg 경로 없음 → Create 비활성 + 경고 줄 표시 |
| U3 | probe 결과 주입 → 예상 장수 라벨 (retime/1:1) 값 |
| U4 | fps 표에 없는 영상 → `Set scene fps to video` 비활성 |

---

## 9. 열린 결정 → 2026-12-03 사용자 결정

| # | 질문 | 결정 |
|---|------|----------------------------------------|
| D1 | ffmpeg 동봉 여부 | **동봉하지 않음**. Settings 에서 경로 지정 + 사용법 문서에 설치 안내. (동봉하면 릴리즈 크기 +수십 MB, LGPL/GPL 빌드 고지 필요) |
| D2 | 기본 캐시 위치 | **영상이 있는 폴더 아래 `movie_cache/`** (사용자 지정 — 기본값에서 변경) |
| D3 | 기본 해상도 | Half |
| D4 | 기본 카메라 | 현재 뷰포트 카메라 |
| D5 | 구간(트림) 추출 | v01 에서 제외. 필요하면 `-ss/-to` 추가로 쉽게 확장 (사용자: 나중에 필요하면 말함) |
| D6 | 공용화 | `find_ffmpeg` 가 A00200 · A00480 · A00670 세 곳 → 나중에 `Framework/core/ffmpeg_tools.py` 로 승격 후보. **이번 범위에서는 다른 툴을 건드리지 않는다** |

---

## 10. 부록

### 10-1. P0 GUI 탐침 스니펫 (Script Editor · Python)

시험 시퀀스를 먼저 만든다 (PowerShell, ffmpeg 경로는 실제 위치로):

```powershell
$o = "$env:TEMP\A00670_probe"; New-Item -ItemType Directory -Force $o | Out-Null
ffmpeg -v error -y -f lavfi -i testsrc=size=1920x1080:rate=30 -t 10 -vf "scale=trunc(iw/4)*2:-2" -q:v 3 -start_number 1 "$o\probe.%04d.jpg"
```

```python
import os, maya.cmds as cmds
d = os.path.join(os.environ["TEMP"], "A00670_probe").replace("\\", "/")
tr, sh = cmds.imagePlane(camera="persp")
cmds.setAttr(sh + ".imageName", d + "/probe.0001.jpg", type="string")
cmds.setAttr(sh + ".useFrameExtension", 1)
src = cmds.listConnections(sh + ".frameExtension", s=True, d=False, plugs=True)
if src:
    cmds.disconnectAttr(src[0], sh + ".frameExtension")
cmds.expression(s="{0}.frameExtension = floor(frame + 0.0001);".format(sh), o=sh, ae=1, uc="all")
cmds.playbackOptions(min=1, max=300)
print("G1: scrub the timeline - the frame counter in the picture must match the Maya frame.")
# G3: cmds.setAttr(sh + ".frameOffset", 10) 를 하고 1 프레임에 보이는 그림 번호 기록
```

### 10-2. ffmpeg 명령 모음

```text
# 시험 영상
ffmpeg -v error -y -f lavfi -i testsrc=size=320x240:rate=30 -f lavfi -i sine=frequency=440 -t 2 -c:v libx264 -pix_fmt yuv420p -c:a aac 30fps_audio.mp4
ffmpeg -v error -y -f lavfi -i testsrc=size=320x240:rate=24000/1001 -t 2 -c:v libx264 -pix_fmt yuv420p 23976_noaudio.mp4
ffmpeg -v error -y -f lavfi -i testsrc=size=321x241:rate=25 -t 2 -c:v libx264 -pix_fmt yuv420p -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" 25fps_odd_size.mp4

# probe
ffprobe -v error -print_format json -show_streams -show_format in.mp4

# 프레임 추출 (retime 24, half, 진행 출력)
ffmpeg -hide_banner -nostdin -y -i in.mp4 -vf "fps=24,scale=trunc(iw/4)*2:-2" -start_number 1 -q:v 3 -progress pipe:1 -nostats out/slug.%04d.jpg

# 오디오
ffmpeg -hide_banner -nostdin -y -i in.mp4 -vn -acodec pcm_s16le -ar 48000 -ac 2 out/slug.wav
```

### 10-3. 참고 파일

| 파일 | 참고할 점 |
|------|-----------|
| `tools/A00660_MayaUITheme/launch.py` | dev/릴리즈 경로 판별 · 리로드 · 창 중복 닫기 — 그대로 복제 |
| `tools/A00660_MayaUITheme/__dragDrop_A00660.py` | 드롭 설치 파일 규칙 |
| `tools/A00480_FileTool/app/core/csv_ops.py` | `find_ffmpeg` · wav 추출 · 씬 sound 생성 선례 |
| `Framework/qt/MOD_mayapyProcess_qt_v01.py` | QProcess + 줄 파싱 + 강제 종료 선례 |
| `Framework/qt/MOD_progress_qt_v01.py` | 단계 가중치 진행 팝업 |
| `tools/A00640_AttrSlider/app/ui/main_window.py` | optionVar 저장 선례 |
