---
title: JUN 릴리즈 pyc 변환 계획서 - 기존 릴리즈 변환 + 릴리즈 빌더 자동 변환
aliases: [Release pyc, pyc 변환, bytecode, sourceless, 소스 숨김]
tags: [plan, maya-python, release, pyc, bytecode, packaging, security]
updated: 2026-12-07
---

# JUN 릴리즈 pyc 변환 계획서

**릴리즈한 툴의 `.py` 소스를 바이트코드 `.pyc` 로 바꿔 배포한다.** 두 가지를 한다.

1. **기존 릴리즈** [`0030_maya_python_Release`](https://github.com/elom1213/Maya_Tool_Release) 에서 바꿀 수 있는 파일을 한 번 변환한다.
2. **앞으로** [`A00510_release_builder`](https://github.com/elom1213/JUN_Dnable/tree/dev/JUN_All/dev/A00510_release_builder) 로 릴리즈하면 변환 가능한 파일이 **모두 자동으로** `.pyc` 가 되게 한다.

- **작성일**: 2026-12-07
- **상태**: 계획 (구현 전). 6장 열린 결정(특히 **D1 파이썬 버전**)을 정하면 P0 부터 시작한다.
- **관계**: [`JUN_Tool_Licensing_plan.md`](JUN_Tool_Licensing_plan.md) 의 **D5(소스 보호 수준)** 를 먼저 처리하는 작업이다. 라이선싱(C안) 작업 **전에** 한다.
- **근거 조사(2026-12-07)**: 릴리즈본 `.py` 325개 · 떠도는 `.pyc` 25개(추적 안 됨, cpython-310 22 + 311 3 **혼재**) ·
  `.gitignore` 가 `*.pyc` 무시 중 · 배포 = git clone + `scripts/update.py` · 빌더 복사 로직 `IGNORE_PATTERNS` 에 `*.pyc`.

---

## 0. ★ 먼저 알아야 할 두 가지 (이걸 모르면 배포가 깨진다)

### ★ (1) pyc 는 소스를 "숨기지" 못한다 — "조금 귀찮게" 할 뿐

`.pyc` 는 암호화가 아니라 **컴파일된 바이트코드**다. `uncompyle6` · `decompyle3` 같은 도구로 **되돌릴 수 있다**(3.9 는 거의 완전, 3.10/3.11 은 부분적).
즉 pyc 는 **결심한 사람을 못 막고**, 메모장으로 열어 보거나 무심코 고치는 것을 막는 수준이다.

> 이는 라이선싱 계획서 0장에서 이미 못 박은 한계와 같다. **pyc 의 값어치 = "검사 코드를 지우려면 디컴파일부터 해야 하게" 만들어 T5(소스 뜯기)를 늦추는 것.**
> 진짜 중단력은 pyc 가 아니라 라이선싱 계획서의 서명·만료·원격 해지에서 나온다. pyc 는 그 보조다. 이 기대치로 진행한다.

### ★ (2) pyc 는 파이썬 버전마다 다르다 — 이게 이 작업의 핵심 제약

`.pyc` 첫머리에는 **매직 넘버**가 박히고, CPython 버전이 다르면 인터프리터가 **로드를 거부**한다.

| Maya | 번들 Python | pyc 호환 |
|------|-------------|----------|
| 2023 | 3.9  | 3.9 로 빌드한 pyc 만 |
| 2024 | 3.10 | 3.10 로 빌드한 pyc 만 |
| 2025 · 2026 | 3.11 | 3.11 로 빌드한 pyc 만 |

- **이 PC 에는 Maya 2024(3.10)만 있다.** 여기서 만든 pyc 는 **2024 전용**이다 — 2023 · 2025 에서는 안 열린다.
- 실제로 지금 떠도는 25개가 310 과 311 이 **섞여 있다** = 이 함정이 이미 현실로 나타난 증거다.
- `__pycache__` 는 `module.cpython-310.pyc` 처럼 버전을 이름에 넣어 **여러 버전을 공존**시키지만, 그건 **옆에 `.py` 원본이 있을 때만** 동작한다.
  소스를 지우고 pyc 만 배포("sourceless")하려면 `module.pyc`(버전 표기 없는 이름)를 폴더에 직접 둬야 하고, 그러면 **버전 공존이 안 된다.**

> **★ 그래서 D1 을 먼저 정해야 한다**: 어느 Maya(=어느 Python) 를 지원할 것인가. 선택지는 6장. 이 결정이 전체 방식을 가른다.

---

## 1. 변환 대상 — 무엇을 pyc 로 바꾸고 무엇을 .py 로 남기나

| 종류 | 예 | 변환? | 이유 |
|------|----|-------|------|
| 일반 모듈 | `app/core/*.py` · `app/ui/*.py` · `app/config/*.py` · `Framework/**/*.py` | **O** | import 로만 쓰인다 → pyc 로 대체 가능 |
| 패키지 `__init__.py` | 각 `__init__.py` | O (단, P0 검증) | sourceless 패키지 init 은 `__init__.pyc` 를 폴더에 직접 둬야 한다 — 동작 확인 필요 |
| 진입 `launch.py` · `launcher.py` | 툴 루트 | O | import/`run()` 으로 호출된다. 단 **가장 디버깅이 잦은 파일**이라 주의 |
| **드롭 파일** `__dragDrop_*.py` | 툴 루트 | **X (반드시 .py)** | 사용자가 **이 .py 를 마야 뷰포트에 드래그** 한다. 마야 `executeDroppedPythonFile` 은 `.py` 를 베이스네임으로 import — `.pyc` 는 드롭 대상이 될 수 없다 |
| 부트스트랩 | `scripts/update.py` · `scripts/setup_app_dir.py` | **X (반드시 .py)** | 사용자 PC 의 **시스템 `py` 런처**(버전 미상)로 돈다. pyc 버전을 맞출 수 없다. [[release-install-scripts]] 의 ASCII·인코딩 제약도 있음 |
| 설치 배치 | `install.bat` · `update.bat` | X | 파이썬 아님 |
| 문서·아이콘·기타 | `*.md` · `icon/*` · `requirements.txt` · `LICENSE` | X | 파이썬 아님 |

- `__main__` 처럼 **직접 실행**(`python file.py`)되는 파일이 있으면 .py 로 남긴다(현재 없음 — 모두 import/run).
- **원칙**: "마야가 import 하는 파일" = 변환 / "사용자·OS 가 파일로 직접 집는 파일" = .py.

---

## 2. sourceless 배포가 실제로 어떻게 동작하나 (P0 에서 검증할 핵심)

파이썬은 **`foo.py` 가 없고 `foo.pyc` 가 폴더에 직접 있으면** 그 pyc 를 import 한다(sourceless import). 따라서 변환 = 두 단계다.

```
변환 전:  app/core/engine.py
컴파일:   py_compile.compile("engine.py", cfile="engine.pyc", optimize=2)   # 같은 폴더에 engine.pyc
삭제:     engine.py 를 지운다                                               # 소스 제거
변환 후:  app/core/engine.pyc   (engine.py 없음)   → import 가 이걸 쓴다
```

- `__pycache__/engine.cpython-310.pyc` **가 아니라** `engine.pyc`(버전 표기 없는 이름)로 폴더에 **직접** 둔다. 이게 sourceless 의 규칙이다.
- `optimize=2` = docstring·assert 제거(약간 더 작고 덜 읽힘). 단 assert 로 동작하는 코드가 없는지 확인(현재 툴은 UI 라 영향 적음).
- **P0 에서 반드시 실측**: ① 일반 모듈 sourceless import ② `__init__.pyc` 만으로 패키지 import ③ 마야 안에서 셸프 버튼 → `import tools.A00290_BSTool` → 창까지. (헤드리스 + 실제 마야 둘 다)

> `.gitignore` 가 `*.pyc` 를 무시하므로, **배포용 pyc 는 예외로 추적**해야 한다(5장). 안 그러면 git clone 배포에 pyc 가 안 담긴다.

---

## 3. 요청 1 — 기존 릴리즈를 한 번 변환

대상: `C:\Users\USER\Desktop\JP\0030_maya_python_Release` (= `Maya_Tool_Release` 클론).

| 단계 | 내용 |
|------|------|
| R-1 | **백업** — 변환은 .py 를 지우므로, 현재 상태를 git 태그/브랜치로 고정(`pre-pyc` 태그). 원본은 dev 트리에 그대로 있으니 소스 유실 위험은 없다 |
| R-2 | **떠도는 25개 정리** — 추적 안 되는 혼재 `__pycache__`/`*.pyc` 를 먼저 싹 지운다(오염 제거) |
| R-3 | **D1 버전으로 컴파일** — 정한 Python(들)으로 1장 "O" 파일을 `*.pyc` 생성 |
| R-4 | **소스 삭제** — 변환된 `.py` 만 삭제. 1장 "X"(dragDrop·scripts·bat·문서)는 절대 건드리지 않음 |
| R-5 | **`.gitignore` 예외** — 배포 pyc 가 추적되게(5장). dragDrop 등은 .py 그대로 |
| R-6 | **검증** — 클린 경로 import(([[release-layout-launch-py]] 검증법) + 실제 마야에서 툴별 실행. 실패 시 R-1 로 롤백 |
| R-7 | 커밋. 단 **릴리즈 저장소 커밋 제목은 ASCII**([[release-install-scripts]] — `update.py` 가 옛 스크립트로 reset 하므로) |

> **주의**: 변환 스크립트는 한 번 쓰고 버리는 게 아니라 **요청 2 의 빌더 로직과 같은 함수**를 쓴다(아래). 따로 짜면 두 곳이 갈린다.

---

## 4. 요청 2 — 릴리즈 빌더가 자동 변환

`A00510_release_builder/app/core/release_builder.py` 를 고친다.

### 4-1. 지금 흐름 (조사됨)
`release()` 가 `shutil.copytree(..., ignore=ignore_patterns("__pycache__","*.pyc","dev",".git",".vs"))` 로 툴·Framework 를 복사할 뿐이다. pyc 개념 없음.

### 4-2. 바꿀 것
```
복사 (지금)  →  복사 (지금)  →  ★ compile_to_pyc(dst)  (신규, 복사 뒤 산출물에만 적용)
```
- 복사가 끝난 **릴리즈 산출물 폴더**를 훑어, 1장 "O" `.py` 를 `.pyc` 로 컴파일하고 소스를 지운다.
  **dev 트리(원본)는 절대 안 건드린다** — 산출물에서만.
- **제외 목록**(1장 "X")을 코드 상수로: `KEEP_AS_SOURCE = {"__dragDrop_*.py", "scripts/*", ...}` + "툴 루트의 `__dragDrop_*.py`" 규칙.
- 공용 순수 함수 `pyc_convert.convert_tree(root, py_versions, keep_globs, optimize)` 로 분리 → **요청 1(R-3·R-4)과 같은 함수**를 재사용.
- **UI 옵션**(PySide, 영어): `Compile to .pyc [v]` 체크 + (D1 이 멀티 버전이면) 버전 선택. 로그에 변환/보존 개수.
- **멀티 버전일 때**(D1 = 여러 Maya 지원): 이 PC 한 대로는 모든 버전 pyc 를 못 만든다. 각 Maya 의 `mayapy` 를 호출해 그 버전으로 컴파일해야 한다 → 빌더가 **mayapy 경로들**을 받아 각각 돌린다(4-3).

### 4-3. 멀티 버전 컴파일(D1 가 "여러 버전 지원"일 때만)
- sourceless 는 `foo.pyc` 한 이름뿐이라 **한 폴더에 3.9·3.10·3.11 을 같이 못 둔다.**
- 해결: **버전별 하위 배포를 따로** 두거나(`pyc39/` `pyc310/` `pyc311/` + 로더가 `sys.version_info` 로 선택), 혹은 **D1 을 단일 버전으로** 정해 이 문제를 없앤다.
- 로더 선택 방식은 복잡도가 커서, **기본 권장은 D1 단일 버전**(아래).

---

## 5. git·배포 정합성

- `.gitignore`: 현재 `*.pyc` 전역 무시. 배포 pyc 만 **negate 패턴**(`!tools/**/*.pyc` 등)으로 추적 예외. `__pycache__/` 는 계속 무시.
- `scripts/update.py` 는 `git reset --hard` 로 갱신 → pyc 가 추적돼 있어야 사용자 PC 에 내려간다. 추적 안 되면 **조용히 빠진다**(설치 함정의 전형 — [[release-install-scripts]]).
- 사용자 PC 가 **툴을 돌리면 다시 `__pycache__` 가 생긴다** — 그건 무시된 채로 두면 된다(배포 pyc 는 폴더 직하, 런타임 캐시는 `__pycache__`, 서로 안 겹침).

---

## 6. 열린 결정 (사용자가 정할 것, 괄호 = 기본값)

| ID | 질문 | 기본값 |
|----|------|--------|
| **D1** | **지원 Python(Maya) 버전** — ① 이 PC 기준 단일(3.10/Maya2024만) ② 2023+2024+2025 멀티 ③ 2025+ 단일(3.11) | (★ 먼저 답. **②가 필요하면 4-3 로 커지고, 아니면 단일로 단순하게**. 권장: 실제 배포 대상 Maya 를 알려주면 거기 맞춤) |
| D2 | 멀티(D1-②)일 때 각 버전 `mayapy` 경로 | (알려주면 빌더가 사용) |
| D3 | `optimize` 수준 — 0/1/2(docstring·assert 제거) | (2) |
| D4 | 기존 릴리즈(요청 1) 변환 시점 — 지금 / D1 확정 후 | (D1 확정 후) |
| D5 | 빌더 자동 변환을 **기본 켬**인가 체크 옵션인가 | (체크 옵션, 기본 켬) |
| D6 | pyc 로 소스를 못 숨긴다는 한계(0장) 수용? 아니면 라이선싱(서명)에 더 기댈지 | (수용 — pyc 는 보조, 중단력은 라이선싱) |

---

## 7. 단계 요약

| 단계 | 내용 | 산출물 |
|------|------|--------|
| **P0** | D1 확정 · **sourceless import 실측**(2장, 헤드리스+마야) · 공용 `pyc_convert` 골격 | 동작 확인 메모 |
| **P1** | `pyc_convert.convert_tree` + 시험(변환/보존 목록, 매직넘버, 재import) | 순수 함수 + 시험 |
| **P2** | 요청 2 — 빌더에 연동(UI 옵션·로그), dev 트리 불변 보장 | A00510 v+1 |
| **P3** | 요청 1 — 기존 릴리즈 변환(R-1~R-7) + `.gitignore` 예외 | 변환된 릴리즈 |
| **P4** | (라이선싱으로 이어짐) `jun_license.check` 를 pyc 로 함께 배포 | — |

---

## 8. 관련
- 라이선싱: [`JUN_Tool_Licensing_plan.md`](JUN_Tool_Licensing_plan.md) (이 작업은 그 D5)
- 릴리즈 배치·진입 파일: [`../Release_Layout.md`](../Release_Layout.md) · [[release-layout-launch-py]]
- 설치 스크립트 함정(ASCII·인코딩·reset): [[release-install-scripts]]
- 빌더: `dev/A00510_release_builder` · [[wip-release-builder-qt]]
