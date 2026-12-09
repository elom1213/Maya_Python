---
title: 저장소 푸시 현황 — 2026-12-08
aliases: [Repo Push Status, 푸시 현황, 저장소 현황]
tags: [git, push, repo-status]
updated: 2026-12-09
---

# 저장소 푸시 현황 — 2026-12-08

2026-12-08 에 "푸시 할 수 있는 거 푸시해" 요청으로 네 저장소를 점검하고 푸시한 결과를 정리한 기록이다.
**실제로 푸시가 나간 곳은 `JUN_Study` 하나**이고, 나머지 세 저장소는 읽기만 했다.

> 이 문서는 그 시점의 **스냅샷**이다. 이후 상태는 각 저장소에서 `git status -sb` 로 다시 확인한다.

---

## 1. 한눈에

| 저장소 | 푸시 대상 | 푸시할 커밋 | 미커밋 변경 | 한 일 |
|--------|-----------|-------------|-------------|-------|
| `JUN_Study` | `origin` / `master` | **3개** | 없음 | **푸시함** (`e86534c..ada921c`) |
| `JUN_Claude` | `origin` / `main` | 없음 | 없음 | 없음 |
| `JUN_UE` | `origin` / `main` | 없음 | 2건 | 건드리지 않음 |
| `Maya_Python` | `Dnable_repo` / `dev` | 없음 | 3건 | 건드리지 않음 |

- `JUN_Study` 는 푸시 전에 `git fetch` 를 해서 원격보다 뒤처진 커밋이 없음을 확인했다.
- 나머지 세 저장소는 **새로 fetch 하지 않고 마지막 fetch 기준**으로 비교했다.
  원격에 그 뒤로 올라온 커밋이 있는지는 확인하지 않았다.

---

## 2. `JUN_Study` — 푸시한 커밋 3개

이 점검 세션에서 새로 만든 작업은 없었다. 나간 것은 **이전 세션들이 로컬에 커밋해 두고 푸시하지 않은 것**이다.
푸시 후 로컬 `master` 는 `origin/master` 와 같다.

| 커밋 | 내용 |
|------|------|
| `6b3aeb9` | `Graphics/008100` 마야식 3D DCC 직접 만들기 계획서 (기능 목록 · 구현 난이도 · 단계) |
| `f1a5f5e` | 위 문서를 `Graphics/README.md` 표와 `UPDATELOG.md` 에 등록 |
| `ada921c` | `PortFolio/Intro/001400` RBF 세팅 소개 문서 + 폴더 README · `UPDATELOG.md` |

나간 파일은 5개, 648줄 추가다.

| 파일 | 추가 줄 |
|------|---------|
| `Graphics/008100_maya_like_dcc_feasibility_plan.md` | 385 |
| `PortFolio/Intro/001400_RBF_Setup_MetaHuman_to_Avatar_intro.md` | 259 |
| `UPDATELOG.md` | 2 |
| `Graphics/README.md` | 1 |
| `PortFolio/Intro/README.md` | 1 |

---

## 3. 건드리지 않은 미커밋 변경

두 저장소에 미커밋 변경이 있었지만 **점검 세션이 만든 것이 아니라서 커밋도 푸시도 하지 않았다.**
아래 파일 목록은 2026-12-09 에 다시 확인한 것이다.

### `Maya_Python` — 3건

| 상태 | 경로 |
|------|------|
| 수정 | `JUN_All/tools/A00230_StartupTool/config/startup.json` |
| 수정 | `JUN_All/tools/A00340_SelectionTool/shared/profiles/Vivian.json` |
| 추적 안 됨 | `JUN_All/docs/plans/JUN_Release_Pyc_plan.md` |

### `JUN_UE` — 2건

| 상태 | 경로 |
|------|------|
| 추적 안 됨 | `.obsidian/` |
| 추적 안 됨 | `.ref/` |

---

## 4. 남은 일

- `Maya_Python` 의 3건과 `JUN_UE` 의 2건은 **커밋할지 · 버릴지 · gitignore 에 넣을지**가 정해지지 않았다.
- `JUN_UE` · `Maya_Python` · `JUN_Claude` 는 fetch 를 하지 않았으므로, 다른 PC 에서 올린 커밋이 있으면
  작업 시작 전에 `git pull --rebase` 가 필요할 수 있다.
