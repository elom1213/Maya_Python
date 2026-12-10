---
title: B00010_License_Test 사용법 - 릴리즈본의 라이선스 차단을 직접 확인
aliases: [License Test, B00010, 라이선스 시험 툴]
tags: [tool, maya-python, licensing, pyside]
updated: 2026-12-10
---

# B00010_License_Test

**라이선스가 유효하면 열리고, 아니면 막히는 것만 하는 시험용 툴.**
릴리즈본(V02)에 실어 두고, 발급 · 만료 · 해지가 실제 툴에 어떻게 걸리는지 **개발 PC 에서도** 확인할 때 쓴다.

- 버전: v01.00 (2026-12-10)
- 형태: PySide 창 하나, 파일 하나(`launch.py`). 진입점 = 마야 셸프 `run()` / `python launch.py` 의 `main()`
- 검사 로직: `Framework/license/` — 릴리즈 빌더가 `run()` 맨 앞에 넣는 검사 블록이 다른 릴리즈 툴과 **같은 블록**이다
- 관련: [`B00000_License_Checker.md`](B00000_License_Checker.md) · [`A00510_release_builder.md`](A00510_release_builder.md) 8장

---

## 1. 왜 필요한가 — 개발 PC 에서는 릴리즈 툴이 막히지 않는다

2026-12-10 에 겪은 일: 라이선스를 해지했는데 릴리즈본 `A00330_NamingTool` 셸프 버튼은 계속 열렸다.

- 개발 PC 의 `Documents\maya\scripts\userSetup.py` 가 **dev 트리(`JUN_All`)를 `sys.path` 에 먼저** 올린다.
- 릴리즈본 셸프 버튼은 릴리즈 경로를 그 **뒤에** 덧붙이고 `import tools.A00330_NamingTool` 을 한다.
- `tools` 는 두 폴더에 걸친 패키지라 같은 이름은 **앞에 있는 dev 사본**이 잡힌다 — dev 소스에는 검사 블록이 없다.

즉 해지는 정상이었고(릴리즈 코드로 판정하면 `REVOKED`), 마야가 릴리즈 코드를 실행하지 않았을 뿐이다.
dev 소스가 없는 사용자 PC 에서는 일어나지 않는다. 마야를 거치지 않는 `A00240_PathTool` 은 처음부터 의도대로 막혔다.

이 툴은 그 영향을 받지 않는다.

| | 다른 릴리즈 툴 | `B00010_License_Test` |
|---|---|---|
| 셸프 버튼 | `import tools.<이름>` — 경로 순서에 따라 dev 사본이 잡힐 수 있다 | **드롭한 폴더의 `launch.py` 를 경로로 직접** 불러온다 |
| 창 코드 | `tools.<이름>.app.ui...` 를 import | `launch.py` 하나에 전부 (다시 `tools.` 를 찾지 않는다) |

## 2. 쓰는 법

1. **릴리즈 폴더의** `tools/B00010_License_Test/__dragDrop_B00010.py` 를 마야 뷰포트로 드래그&드롭 → 셸프에 `LicTest` 버튼.
2. 버튼을 누른다.

| 라이선스 상태 | 결과 |
|---|---|
| 유효 | 창이 열리고 초록 띠 `LICENSE CHECK PASSED` |
| 없음 · 만료 · 해지 · 다른 PC 용 · 이 툴이 빠짐 · 서명 불일치 | 창은 안 열리고 `This tool is not licensed on this computer.` 안내창 + 이유 코드 |

- 창의 `This copy` 칸이 **어느 파일이 실행됐는지**(`Loaded from`)와 **검사 블록이 들어 있는지**(`Build`)를 보여 준다.
- `Check Again` — 지금 다시 검사한다. 창이 열린 뒤에 해지되면 빨간 띠 `LICENSE IS NO LONGER VALID` 로 바뀌고, 다음에 누를 때 막힌다.
- 해지는 GitHub raw 캐시 때문에 **푸시 뒤 최대 5분쯤** 걸릴 수 있다.
- 라이선스의 `tools` 가 `*` 이거나 `B00010_License_Test` 를 포함해야 열린다 (특정 툴만 적은 라이선스는 `TOOL_NOT_COVERED`).

> dev 트리의 `JUN_All/tools/B00010_License_Test` 를 드롭하면 검사 블록이 없는 사본이 깔린다 — 항상 열리고,
> 노란 띠 `NOT A LICENSE TEST - THIS COPY HAS NO LICENSE CHECK` 로 그 사실을 말한다. 그래도 `Result` 칸에는
> 지금 이 PC 의 실제 판정이 나온다 ("릴리즈 툴이라면 OPEN / BLOCKED").

마야 없이: `python tools/B00010_License_Test/launch.py` (PySide 가 있는 파이썬 또는 `mayapy`).

## 3. 구조

```
tools/B00010_License_Test/
├── launch.py                 run() · main() + 창 (파일 하나 - 1장의 이유로 app/ 분리를 하지 않는다)
├── __dragDrop_B00010.py      셸프 버튼 설치 - launch.py 를 경로로 부르는 명령
├── __init__.py
├── icon/                     B00010_License_Test.svg · .png
└── tests/test_release_block.py
```

- `launch.py` 안에 검사 블록의 마커 글자(`# --- JUN license` + ` guard`)를 **한 덩어리로 적지 말 것** — 적으면 빌더가
  "이미 넣었다" 고 보고 주입을 건너뛴다 (`license_inject.GUARD_MARKER`).
- 릴리즈 빌드는 집행으로: `ReleaseBuilder().release(["B00010_License_Test"], <V02>/tools, enforce_license=True)`.

## 4. 시험

```
python tools/B00010_License_Test/tests/test_release_block.py        # 16 항목 (mayapy 로도)
```

임시 폴더에 집행 빌드를 만들고, **dev 트리를 경로 앞에 둔 채** 릴리즈본의 셸프 명령을 그대로 실행한다.
라이선스 없음 · 유효 · 해지 · 만료 · 다른 PC · 툴 범위 밖 · 위조, 그리고 dev 사본의 안내를 본다.
임시 키쌍 · 가짜 해지 목록만 쓴다 (실제 개인키 · 실제 문서 폴더 · 실제 해지 목록을 건드리지 않는다).
