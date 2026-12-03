---
name: feedback-intro-doc-request
description: "\"소개\" · \"소개 문구\" · \"소개 문서\" (또는 비슷한 말) 요청 = 처음 쓰는 작업자용 사용 안내 + 게임 · 애니메이션 회사 채용 담당자용 어필을 함께 담은 문서. JUN_Study/PortFolio/003NNN_<툴>_intro.md (2026-12-03 이주)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 9603bbae-223a-47ea-9f50-d6bc0360157a
  modified: 2026-12-03T00:18:21.343Z
---

사용자가 툴에 대해 **"소개", "소개 문구", "소개 문서"** 또는 비슷한 말로 문구 · 문서를 요청하면, 다음 두 가지를 **반드시 함께** 담는다.

1. **처음 보는 작업자(3D 애니메이터 등)가 툴을 쓸 수 있게 하는 안내** — 설치, 따라하기(단계 · 보이는 것 표), 조작 한눈에 보기, 탭 구성, 주의할 점.
2. **게임 회사 · 애니메이션 회사 채용 담당자(헤드헌터)에게 어필할 내용** — 툴의 강점과 사용자의 역량
   (문제 → 한 일 → 결과, 실측 수치, 기술 키워드).

그 툴을 만들 때 사용자가 특별히 요구한 목표(예: A00630 = "마야 기본 Motion Trail 보다 좋게")가 있으면 그것을 **헤드라인과 비교 표로 강조**한다.

**Why:** 2026-12-03 A00630_MotionPathEditor 소개 문구를 요청하며 사용자가 "앞으로 이런 키워드로 요청하면 지금과 같은 요청대로 만들 것" 을 지시함.

**How to apply:**
- 위치: **`JUN_Study/PortFolio/Intro/NNNNNN_<툴이름>_intro.md`** (Maya_Python 이 아님). 예: `001100_A00630_MotionPathEditor_intro.md`, `001000_JALI_LipSync_intro.md`. (12-03 `PortFolio/003NNN_` 에서 하위 폴더로 분리)
  JUN_Study 규칙(`JUN_Study/CLAUDE.md` · 6자리 번호 · `PortFolio/Intro/README.md` 목록 · `UPDATELOG.md` 한 줄 · 커밋은 JUN_Study 에서)을 따른다.
- **형식 원본은 `JUN_Study/CLAUDE.md` 7장 "소개 문서" 요청 레시피**, 배경 메모는 JUN_Study `.claude/memory/tool-intro-doc-request.md`
  (2026-12-03 JUN_Study 세션도 알도록 옮김). 형식을 바꾸면 그쪽과 이 메모를 함께 고친다. 예: `003200_A00410_SecondaryMotion_intro.md`.
- 구성: 1 소개 문구(헤드라인 콜아웃 · 한 줄 · 메인 · 기본 기능 대비 표) → 2 처음 쓰는 사람 안내 → 3 쓰임새 → 4 채용 담당자용 강점 → 5 영상 캡션 → English version → 확인할 점.
- 근거는 사용 안내 `docs/A000XX_*.md` 의 실측 표 · 시험 표에서 가져온다. Maya_Python 파일을 가리키는 링크는 **GitHub URL**
  (`https://github.com/elom1213/JUN_Dnable/blob/dev/JUN_All/...`)로 쓴다 — 저장소가 달라 상대 링크는 깨진다. 과장 금지, GUI 확인 대기 항목은 "확인할 점" 에 적는다.
- 포트폴리오 EN/KR 갱신과는 별개 요청이다 → [[update-portfolio-on-tool-work]]. 위치 규칙 → [[docs-go-in-jun-all-docs]].
- **2026-12-03 사용자 지시(두 번)**: 처음엔 `JUN_All/docs/intro/` 전용 폴더를 만들었다가, 같은 날 "JUN_Study 로 이주" 로 바꿨다
  (커리어 자산은 근무지를 따라다니는 개인 저장소에). `docs/intro/` 는 폐지됨 — 다시 만들지 말 것.
  사용자가 고른 건 **사용 안내 · 어필을 쪼개지 않고 통째로** 옮기는 쪽이다(쪼개기 제안은 채택 안 됨).
