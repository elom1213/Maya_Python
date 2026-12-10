---
title: LinkedIn 프로필 정리안
aliases: [LinkedIn profile]
tags: [portfolio, linkedin, technical-artist]
updated: 2026-12-10
---

# LinkedIn 프로필 정리안

> 2026-11-30 작성. 근거 자료: `portfolio_EN.md` · `portfolio_KR.md` · `application_AI_experience_KR.md` · `JALI_LipSync_notion_intro.md`(2026-12-03 `JUN_Study/PortFolio/003000_JALI_LipSync_intro.md` 로 이동).
> 각 섹션의 EN 문구를 LinkedIn 해당 칸에 그대로 붙여 넣는다.

---

## Headline

헤드라인은 220자 제한이고, 검색에 걸리는 직함과 도메인 키워드를 앞에 둔다. 아래 안 중 하나를 고른다 (영문 권장, 국내 지원이 주면 KR 병기).

| 안 | 문구 | 쓰는 경우 |
| --- | --- | --- |
| A (기본) | Technical Artist · Pipeline TD \| Maya · Unreal · MetaHuman rigging & facial pipeline \| Python / PySide tool development | TA · 리깅 TD 포지션 전반 |
| B (리깅 강조) | Technical Artist (Rigging & Facial) \| MetaHuman RBF correctives · Control Rig · JALI lip-sync \| 50+ in-house Maya tools | 페이셜 · 리깅 팀 지원 |
| C (애니메이션 강조) | 3D Animator & Technical Artist \| Animation tooling, secondary motion, Maya → Unreal \| Fine Arts + Computer Engineering | 애니메이터 직무 지원 |

KR 병기안: `Technical Artist · 파이프라인 TD | Maya · 언리얼 · MetaHuman 리깅/페이셜 파이프라인 | Python 툴 개발`

---

## About

About 은 2,600자 제한이고, 펼치기 전에 보이는 첫 3줄에 핵심을 둔다. 아래 EN 본문은 약 1,700자다.
맨 끝 문단은 프리랜서 의뢰 안내다 (2026-12-10 추가) — 연락을 유도하는 문장이라 본문 마지막에 둔다.

### EN

I'm a Technical Artist who builds the rigging and facial pipeline that connects Maya, Unreal Engine and MetaHuman. I hold degrees in both Fine Arts and Computer Engineering, so I look at every rig as an artist and as an engineer.

Since May 2026 I have designed and shipped 50+ in-house Maya tools and the shared framework behind them (Python, maya.cmds / OpenMaya, PySide2/6).

What I focus on:

- Removing artist repetition. Per-pose cloth-wrinkle correctives matched against a Houdini sim cache, per-bone physics setup and hundreds of RBF attribute connections became one-click batches.
- Bridging Maya and Unreal. My converters turn Maya joints, constraints and object arrays into Control Rig and KawaiiPhysics node text you paste into the graph with Ctrl+V. Chained together, they carried a Maya splineIK rig into Unreal and drove it with runtime physics.
- MetaHuman-grade deformation on any avatar. I patched Epic's PoseWrangler plugin source so RBF presets import onto partial, non-MetaHuman skeletons, and reused the same pose-driven correctives on realistic and cartoon characters.
- Speech to lip-sync. A VisemeNet-based pipeline bakes JALI visemes from Korean, Japanese and English audio straight onto rig controllers as editable keys.
- Building tools as a pipeline. Shared widgets, themes, undo, drag-and-drop install and a release builder let a new tool ship in half a day.

I use AI as a coding partner, and I verify every Maya behaviour by measuring it headlessly in mayapy rather than trusting a plausible answer.

I also have freelance experience and I'm currently taking on freelance work — rigging, facial setup, and Maya / Unreal tool development. If you have a project in mind, feel free to message me.

### KR

Maya·언리얼·MetaHuman 을 잇는 리깅/페이셜 파이프라인을 만드는 Technical Artist 입니다. 순수예술과 컴퓨터공학을 함께 전공해, 리그를 아티스트와 엔지니어의 눈으로 동시에 봅니다.

2026년 5월부터 사내 툴 50여 종과 이를 지탱하는 공용 프레임워크를 설계·개발해 실제 작업에 쓰고 있습니다.

- 반복 제거 — 포즈별 옷주름 코렉티브, 본 단위 물리 세팅, 수백 개 RBF 어트리뷰트 결선을 버튼 한 번으로.
- Maya → 언리얼 브릿지 — 조인트·컨스트레인트·오브젝트 배열을 Control Rig·KawaiiPhysics 노드 텍스트로 생성, splineIK 리그를 언리얼 런타임 물리로 구동.
- 어느 아바타에나 MetaHuman 급 RBF 변형 — Epic PoseWrangler 플러그인 소스를 패치해 비 MetaHuman 스켈레톤에 프리셋 적용.
- 음성 → 립싱크 — 한·일·영 음성에서 JALI 비짐을 리그 컨트롤러 키로 베이크.
- 파이프라인으로서의 툴 — 공용 위젯·테마·언두·드래그&드롭 설치·릴리스 빌더로 신규 툴을 반나절에.

AI 를 코딩 파트너로 쓰되, 모든 마야 동작은 mayapy 헤드리스로 직접 재서 검증합니다.

프리랜서로 일한 경력이 있고, 지금도 프리랜서 의뢰를 받고 있습니다 — 리깅, 페이셜 세팅, Maya · 언리얼 툴 개발. 맡기고 싶은 작업이 있으면 편하게 메시지 주세요.

---

## Experience

경력 항목 하나에 성과 불릿 6개를 넣는다 (설명란 2,000자 제한). 회사명 · 직함 · 고용 형태는 portfolio 문서에 없어 빈칸으로 두었다.

| 항목 | 값 |
| --- | --- |
| Title | Technical Artist / Pipeline TD |
| Company | (회사명 입력) |
| Period | May 2026 – Present |
| Location | (지역 입력) |

### Description (EN)

Built the rigging, facial and animation pipeline connecting Maya, Unreal Engine and MetaHuman: 50+ in-house tools plus the shared framework behind them.

- Cloth-wrinkle correctives: read a Houdini Alembic cloth cache, computed bind-space deltas per RBF pose and auto-wired them to the PoseWrangler solver — a (poses × joints) manual grind became one batch with a single undo.
- Maya → Unreal converters: generated Control Rig, KawaiiPhysics and Item Array node text from Maya rig data, pasted into the graph with Ctrl+V. Used them to run a Maya splineIK rig as live physics in Unreal with both ends pinned.
- Patched Epic's PoseWrangler (PoseDriverConnect) plugin source so RBF presets import onto partial, non-MetaHuman skeletons; reused MetaHuman-grade pose-driven deformation on realistic and cartoon avatars.
- Speech-to-lip-sync: forked VisemeNet, made its inference deterministic, corrected lip closure with Montreal Forced Aligner transcripts, and baked JALI visemes as keys on rig controllers for Korean, Japanese and English.
- Animation tooling: secondary motion baked from a KawaiiPhysics-style inertia model onto override layers, a viewport motion-path editor (~70–90× faster redraw than Maya's Editable Motion Trail), and Update Bind Pose / IK Edit features Maya lacks.
- Shared framework adopted by 47 PySide tools: UUID-backed lists, one-undo convention, shared log and menu widgets, 14 qss themes, drag-and-drop shelf install and an automated release builder.

### Description (KR)

Maya·언리얼·MetaHuman 을 잇는 리깅·페이셜·애니메이션 파이프라인 구축: 사내 툴 50여 종과 공용 프레임워크.

- 옷주름 코렉티브 — Houdini Alembic 천 캐시에서 RBF 포즈별 바인드 공간 델타를 계산해 PoseWrangler 솔버에 자동 결선, (포즈 × 조인트) 수작업을 배치 한 번으로.
- Maya → 언리얼 변환기 — Control Rig·KawaiiPhysics·Item Array 노드 텍스트 생성, splineIK 리그를 양끝 고정한 채 런타임 물리로 구동.
- Epic PoseWrangler 플러그인 소스 패치 — 부분 · 비 MetaHuman 스켈레톤에 RBF 프리셋 적용, 실사형·카툰 아바타에 재사용.
- 음성 → 립싱크 — VisemeNet 포크(추론 결정적화), MFA 대본 정렬로 입술 닫힘 보정, 한·일·영 JALI 비짐을 컨트롤러 키로 베이크.
- 애니메이션 툴 — 관성 모델 2차 모션 베이크, 뷰포트 모션 패스 에디터(마야 기본 대비 약 70~90배), Update Bind Pose · IK Edit.
- 공용 프레임워크 — PySide 툴 47종 적용: UUID 리스트, 단일 언두, 공용 로그·메뉴, 테마 14종, 드래그&드롭 설치, 릴리스 빌더.

---

## Projects / Featured

Projects 에 5개를 올리고, Featured 에는 영상이 있는 1번(JALI)과 2번(splineIK)을 고정한다. 각 설명은 그대로 붙여 넣을 수 있는 EN 문구다.

| # | Project | Description (EN) | Skills 태그 | 미디어 |
| --- | --- | --- | --- | --- |
| 1 | Speech → JALI Lip-Sync Pipeline | One voice file in, lip-sync keys baked onto rig controllers out — Korean, Japanese and English, on MetaHuman and a custom ARKit 52 character from the same key data. VisemeNet fork with deterministic inference and MFA-based lip-closure correction; 23 channels keyed every frame, editable in the Graph Editor. | Facial Animation, Python, Machine Learning, Maya | 두 캐릭터 영상 + 파이프라인 그림 |
| 2 | Maya splineIK → Unreal Runtime Physics | A Maya splineIK rig ported into Unreal and driven by KawaiiPhysics while both ends stay pinned. Physics moves a few CV joints, Control Rig splineIK bends the chain; three self-built converters moved the data with no manual rebuild. | Unreal Engine, Control Rig, Rigging | 엔진 내 흔들림 영상 |
| 3 | RBF Correctives from Cloth Sim Cache | Garment wrinkle correctives per joint and per RBF pose, computed from a Houdini Alembic cache through PoseWrangler's invertShape path and auto-wired to the solver. Mirroring, no-wrinkle threshold filter, one undo. | MetaHuman, RBF, Houdini, Rigging | 포즈별 전후 비교 GIF |
| 4 | PoseWrangler Plugin Patch for Non-MetaHuman Avatars | Read and patched the serializer of Epic's official PoseWrangler Maya plugin so RBF presets import onto partial skeletons, then reused MetaHuman-grade pose-driven deformation on realistic and cartoon avatars. | Unreal Engine, Python, Rigging | 아바타 포즈 비교 |
| 5 | Shared Maya Tool Framework | The tool that makes tools: shared widgets, 14 themes, UUID-backed lists, one-undo convention, shared log/menu, drag-and-drop install and release builder — adopted by 47 PySide tools, so a new tool ships in half a day. | PySide, Pipeline Development, Python | 툴 UI 스크린샷 모음 |

대체 후보: Secondary Motion Baker(관성을 키로 굽기), Motion Path Editor(뷰포트에서 키 드래그), Dem Bones 재구현(애니메이션 캐시에서 스킨 웨이트 역산, 오차 0.19%).

---

## Skills

프로필 상단에 고정되는 Top skills 5개는 굵게 표시했다. 나머지는 분류별로 추가한다.

| 분류 | 스킬 |
| --- | --- |
| Top 5 | **Technical Art**, **Autodesk Maya**, **Unreal Engine**, **Python**, **Rigging** |
| DCC · 엔진 | Maya API (OpenMaya), maya.cmds, Control Rig, KawaiiPhysics, Houdini (Alembic) |
| 리깅 · 페이셜 | Facial Rigging, MetaHuman, RBF / Pose Driver (PoseWrangler), Corrective Blendshapes, Skinning, JALI Lip-Sync |
| 애니메이션 | Animation Tools, Secondary Motion, Animation Layers, Motion Path |
| 개발 | PySide / Qt, Tool Development, Pipeline Development, PyInstaller, Git, NumPy |
| 기반 | Linear Algebra, Signal Processing, C++, AI-assisted Development |

---

## 올리기 전 체크리스트

- [ ] Experience 의 회사명 · 지역 · 고용 형태를 채운다 (portfolio 문서에 없음).
- [ ] Education 에 순수예술 학사 · 컴퓨터공학 학사를 넣는다 — 학교명 · 연도는 직접 입력.
- [ ] 사내 툴이므로 회사에 공개 범위(툴 이름 · 영상 · 캐릭터 에셋)를 확인한다.
- [ ] 수치를 하나로 맞춘다. 이 문서는 "50+ tools, since May 2026" 기준이다. portfolio 의 한 줄 소개는 아직 "40+ tools, 14 weeks", 커밋 수는 299건(07-15 기준)과 526건(09-04 기준)이 섞여 있어 커밋 수는 빼 두었다.
- [ ] Featured 용 영상 2개(JALI 두 캐릭터, splineIK 물리)를 준비한다.
- [ ] Contact info 에 포트폴리오 노션 링크를 넣는다.
- [ ] 프리랜서 의뢰를 받는다면 프로필의 `Open to` > `Providing services` 도 켠다 — About 문장만으로는 서비스 검색에 걸리지 않는다.
- [ ] About 끝 문단의 의뢰 분야(리깅 · 페이셜 세팅 · 툴 개발)가 실제로 받을 일과 맞는지 확인한다.
