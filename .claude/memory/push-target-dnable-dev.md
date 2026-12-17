---
name: push-target-dnable-dev
description: "Default git push target for this repo — Dnable_rpo remote (URL elom1213/JUN_Dnable.git), dev branch"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 67ba8ba1-3d8e-4ba5-9cc0-f842b752b6e2
---

When pushing this repo, push to the `Dnable_rpo` remote (https://github.com/elom1213/JUN_Dnable.git), `dev` branch. Do NOT push to `origin` (Maya_Python.git) unless explicitly asked.

**원격 이름은 모든 PC 에서 `Dnable_rpo` 다** (2026-12-17 사용자 지정 — 예전에는 PC 마다 `Dnable_repo` / `Dnable_rpo` 로 달랐다).
원격 이름은 `.git/config` 에만 있어 git 으로 퍼지지 않으므로 `JUN_Claude` 의 `setup.ps1` 이 PC 마다 맞춘다(`$RemoteNameRules`).
`git remote -v` 에서 그 URL 의 원격이 다른 이름이면 그 PC 는 셋업이 아직 안 돈 것 — `setup.ps1`(원격 이름만이면 `-RemotesOnly`)을
실행하라고 알리고, 그 상태에서 푸시를 요청받으면 URL 이 `elom1213/JUN_Dnable.git` 인 원격으로 푸시한다. 규칙 원본은 `JUN_Claude/CLAUDE.md` 5.3.

The `Dnable` branch is the main/master-role branch on `Dnable_rpo`. **Do NOT merge into or push to `Dnable` until the user explicitly says so.** All routine work goes through `dev`.

**Why:** The user confirmed Dnable_rpo/dev is their working push target across all sessions, not just one task. They reserve `Dnable` (the master-role branch) for deliberate, user-initiated releases.

**"master 최신화" / "배포 브랜치 최신화" = `Dnable` 최신화다** (2026-09-18 확인: master 로 가려다 사용자가 "Dnable 최신화해" 로 바로잡았다).
`origin/master`(public Maya_Python) 가 아니다. 절차: 작업 트리 깨끗한지 확인 → `git checkout Dnable` → `git merge --no-edit dev`
(Dnable 쪽 고유 커밋은 옛 병합뿐이라 충돌 없음) → `git diff dev Dnable` 가 비었는지 확인 → `git push Dnable_rpo Dnable` → `git checkout dev`.

**How to apply:** Default to `git push Dnable_rpo dev` (the local `dev` branch already tracks `Dnable_rpo/dev`). Never run `git merge dev` on `Dnable`, `git checkout Dnable` to push, or `git push Dnable_rpo Dnable` on your own initiative — only when the user explicitly requests it. Use `origin` only when explicitly asked.

다른 메모 · 옛 계획서 · 워크로그에 남은 `Dnable_repo` 는 이름을 통일하기 전의 기록이다 — 같은 원격을 가리킨다.
