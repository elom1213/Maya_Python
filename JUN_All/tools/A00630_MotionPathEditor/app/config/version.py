# -*- coding: utf-8 -*-
# Motion Path Editor (A00630)
# 01.00  첫 버전 (계획서 docs/plans/A00630_MotionPathEditor_plan.md 1단계) — 고른 오브젝트 · 조인트의 프레임별 회전 피벗
#        월드 위치를 뷰포트에 경로(선 · 프레임 점 · 키 점 · 현재 프레임)로 그리고, Edit Path 에서 키를 클릭 · 박스 선택 ·
#        드래그(View / Ground / X / Y / Z)하면 translate 키 값이 바뀌어 애니메이션이 고쳐진다. 드래그 한 번 = undo 한 번.
#        부모 공간(parentMatrix)만 시간 문맥으로 한 번 굽고 자기 translate 는 애님 커브를 직접 평가 - 편집 때 씬을 다시 평가하지 않는다
#        (1,000 프레임: 키 하나 바꾼 뒤 갱신 0.002초 대 마야 Motion Trail 0.15초). 그리기 노드는 씬에 저장되지 않는다.
#        블렌더 애드온 Editable Motion Paths(GPL-3.0)의 아이디어를 독자 구현 - 코드는 쓰지 않았다.

# 01.01  드래그 에러 수정 - 키를 끌면 "[FAIL] Drag : function takes exactly 4 arguments (2 given)". 마야 2024 API 2.0 의
#        M3dView.viewToWorld 는 결과를 돌려주지 않고 넘긴 MPoint / MVector 를 채운다(OUT 인자) - 인자 2개로 불렀다.
#        편집 컨텍스트 흐름 시험 추가(가짜 뷰가 마야와 같은 모양이라 이런 호출 실수를 잡는다).
#        Range > Custom 에 A00110 과 같은 공용 범위 위젯(Get Current x2 · Get Sel Range), 실제 범위가 바뀔 때만 다시 굽기.
#        Edit Path 가 켜져 있으면 연한 빨강(공용 pin_style), Q · 다른 툴로 바꾸면 버튼도 꺼진다(ToolChanged).

# 01.02  Edit Path 를 켜면 편집은 되는데 버튼이 연한 빨강이 안 되던 것. 켜는 순간 마야가 "툴이 바뀌었다" 를 알릴 때
#        currentCtx() 가 아직 이전 툴이라, 그 즉시 판단한 v01.01 이 방금 켠 버튼을 다시 껐다(GUI 에서만).
#        이제 알림은 확인을 idle 로 미루기만 하고(evalDeferred), 컨텍스트 이름은 마야가 실제로 붙인 이름으로 비교한다.

# 01.03  애니메이션 레이어 - 툴 창 `Animation Layer` 목록(Base + 씬 레이어)에서 편집 레이어를 고르면 그 레이어의 키를 보여 주고
#        끌면 그 레이어 커브만 바뀐다. 경로는 늘 모든 레이어를 합친 실제 움직임. 블렌드 = weightA·아래 + weightB·레이어(실측) →
#        최종 translate 는 편집 레이어 값에 1차식 → 정확한 역산. 레이어 가중치(뮤트 · 솔로 · 가중치 애니)는 parentMatrix 와 함께 굽는다.
#        잠금: 레이어에 없음 · 레이어 lock · 효과 없음(뮤트 · 가중치 0 · 위 override). 레이어에 커브 없던 축은 상수로 커브를 만든다.
#        레이어 커브를 만든 편집을 undo 하면 마야가 블렌드 체인을 다시 계산하지 않아 낡은 위치가 남았다 → 표시 명령
#        junMotionPathDirty 를 묶음 맨 앞에 넣어 undo · redo 끝에 대상 + 블렌드 노드를 dgdirty.

# 01.04  Speed 탭 (계획서 docs/plans/A00630_MotionPathEditor_speed_graph_plan.md G0~G5) - 경로의 속도 그래프
#        (Speed / Position / Acceleration, 범위 Whole Path / Selected Keys / Around Current) 와 그 위 조작:
#        오른쪽 드래그 = Smooth 브러시(Speed: 경로 모양 · 키 프레임 유지, 타이밍만 / Shape: 경로 모양의 울퉁불퉁함),
#        곡선 끌기 = 그곳 빠르게 · 느리게, 키 선 끌기 = 키 시간 이동(포즈 전체), 빈 곳 = 스크럽. 획 하나 = undo 하나.
#        목표 움직임 → 애님 커브 refit(마야 Bezier 골든 1e-11, 기울기 최소제곱 + 필요한 곳만 키 추가, 가중 탄젠트 정확 분할).
#        Whole Pose = 같은 시간 왜곡을 rotate · scale 에도. 칠하는 동안 뷰포트에 원래 경로 회색 점선 + 새 프레임 점.
#        툴 창을 Path / Speed 탭으로 (tabFit).

# 01.05  그래프에서 획 · 끌기 뒤 Ctrl+Z / Z 를 눌러도 그래프가 되돌아가지 않던 것. 그래프 빈 곳 스크럽이 cmds.currentTime 을
#        마우스 이동마다 불렀는데, 스크립트의 currentTime 은 **부를 때마다 undo 하나**가 쌓인다(실측) - 획 뒤에 그래프를 조금만 훑어도
#        Ctrl+Z 가 획이 아니라 시간 변경만 한 프레임씩 되돌렸다. 스크럽을 API MAnimControl.setCurrentTime 으로(undo 큐 밖, timeChanged 는
#        그대로). 같은 프레임이면 부르지 않는다. 획 · 곡선 끌기 · Smooth Range 자체는 원래 undo 하나씩이었다(진단 시험).
#        그래프 키 선 끌기(키 시간 이동, 포즈 전체)를 없앴다 - 필요 없는 조작(사용자). 키 선 위 왼쪽 드래그도 스크럽.

# 01.06  Speed 탭 Frames 에 Custom - 공용 Start / End / Get Current / Get Sel Range(Path 탭 Range 와 같은 위젯)로
#        [Start, End] 구간만 그래프로 본다. 경로 범위로 자르고, 안 겹치면 그래프 자리에 안내. 값은 optionVar(graph_start · graph_end).

# 01.07  키를 끌면 "[FAIL] Drag : module 'maya.cmds' has no attribute 'junMotionPathDirty'". 마야를 켠 채 툴만 새 버전이 되면
#        (DEV 리로드 · 새 버전 복사) 처음 읽힌 v01.00~02 플러그인이 그대로 남는다 - ensure_plugin 이 "이미 읽힘" 이면 손대지 않았다.
#        플러그인에 PLUGIN_VERSION("1.4") · COMMANDS 를 두고, 툴 창을 열 때 읽힌 버전 · 명령을 비교해 다르면 그리기 노드를 지우고 다시 읽는다.
#        undo 큐에 옛 플러그인 명령이 있으면 마야가 내려놓기를 거부한다(실측 "still in use") → 그때만 undo 큐를 비우고 로그로 알린다.
#        **플러그인 파일을 고치면 PLUGIN_VERSION 을 올릴 것.**
#        (같은 날 보충) 첫 판은 마야 GUI 에서 "Could not load the plugin" 으로 창이 안 열렸다: 같은 경로에서 다시 읽으면 새 코드가 도는데도
#        `pluginInfo -version` 은 처음 값 "1.0" 을 계속 돌려준다(실측) → 교체 뒤에도 옛것으로 판정. 이제 읽힌 코드에 묻는 명령
#        junMotionPathVersion 으로 비교한다(PLUGIN_VERSION "1.5"). 중간에 실패한 창을 닫을 때 'speed_panel' 없음 에러도 막았다.

# 01.08  Acceleration 그래프도 스무딩 - 브러시 Smooth Acceleration (retime.AccelSmoother): 점들을 시간 축 가우스 평균 쪽으로 당긴다
#        (가속도 = 위치의 2차 차분을 직접 줄인다, 되밀지 않음 - 모양 · 타이밍이 함께). refit 허용 오차 1/5(위치 오차의 2차 차분이 가속도 잡음).
#        Show 를 Acceleration 으로 바꾸면 브러시도 저절로 이것, 나오면 그 전 브러시로. 실측(칠한 구간): 최대 0.057 → 0.017, 평균 −67%.
#        그 전에는 Acceleration 그래프를 칠하면 Speed/Shape 브러시가 돌았다 - Smooth Speed 는 꺾인 곳을 빨리 지나가게 해 최대 가속도를
#        0.057 → 0.197 로 키웠고, Smooth Shape 는 큰 호를 지켜 10% 밖에 못 줄였다.

# 01.09  프레임 점 고르기 + 폴오프 (매니퓰레이터 · 폴오프 계획서 docs/plans/A00630_MotionPathEditor_manipulator_falloff_plan.md G1) -
#        Edit Path 에서 키뿐 아니라 프레임 점도 클릭 · 박스로 고른다(같은 자리면 키 먼저, Frame dots 를 끄면 안 고른다).
#        Edit 줄 `Falloff` · Radius(프레임, 경로를 따라 잰 거리) · Curve...(공용 falloff 커브 팝업, 기본 Smooth). 범위의 점 · 선이
#        가중치 색(노랑 1 → 주황 → 빨강 0)으로 칠해진다. 뷰포트에서 b 톡 = 켜기 / 끄기, b + 좌우 끌기 = 반경(Ctrl+Shift + 끌기도 같다).
#        b 는 마야 핫키(소프트 셀렉션 반경)로 가지 않게 편집 툴이 켜져 있을 때만 앱 이벤트 필터가 먹는다(G0-2 GUI 실측).
#        폴오프 선은 색 단계마다 lineStrip (G0-1: mesh(kLineStrip) 은 x-ray 가 안 먹어 메시에 가려진다). 플러그인 1.6.
#        고른 점을 폴오프로 끌기 · 프레임 점 끌기는 다음 버전(G2) - 지금은 로그로 안내만.

# 01.10  프레임 점 · 폴오프 끌기 (계획서 G2) - 프레임 점을 골랐거나 폴오프가 켜져 있으면 끌기가 deform: 고른 점 = 1, 둘레는 가중치만큼.
#        끄는 동안 미리보기(원래 경로 회색 점선 + 새 경로), 놓을 때 Speed 탭과 같은 refit 으로 키에 쓴다(키 프레임 유지 · 필요한 곳만 키 추가,
#        범위 밖 불변, 레이어는 편집 레이어만). 경로 여럿이어도 Ctrl+Z 한 번. 키만 고르고 폴오프를 끄면 예전 키 끌기(끄는 동안 바로 따라옴).
#        끄는 기준 = 누른 픽셀 광선과 끌기 평면의 교점(점 자체로 하면 안 움직인 클릭도 0.02 cm 튀어 키를 썼다).
#        [Fix] v01.09 폴오프 색 선 · 경로 선이 메시에 가려졌다(사용자 GUI) - VP2 x-ray 는 점에만 먹고 3D 선은 전부 가린다 →
#        선(경로 · 폴오프 · 원래 경로)을 그릴 때마다 화면 픽셀로 투영해 2D 로(screen_strips, 7,000 점 약 6 ms). 플러그인 1.7.

# 01.11  매니퓰레이터 (계획서 G3) - Edit Path 에서 고른 점들의 무게중심에 이동 · 회전 기즈모(화면 크기 고정, 화면 2D 로 그려 메시에 안 가림).
#        Move: 축 화살표 · 평면 사각형 · 가운데(= Drag in 평면/축), Rotate: 축 고리 · 바깥 화면 고리. 고른 점 = 1, 폴오프 범위는 가중치만큼
#        (회전은 각도 x 가중치). 축 World / Path(접선 · 위 · 옆). 뷰포트 w / e = Move / Rotate (이 툴일 때만 먹는다). Shift / Ctrl 클릭은 늘 점.
#        키만 + 폴오프 끔 + 이동 = 예전 키 끌기(끄는 동안 오브젝트가 따라옴), 그 밖은 deform(미리보기 → 놓을 때 refit, undo 한 번).
#        refit 커브 평가를 벡터화 - 매 프레임 키 6,000 개 커브에서 놓기 986 → 240 ms (구간마다 Python 루프였다). 플러그인 1.8.

# 01.12  Speed 탭 + 폴오프 (계획서 G4) - Speed 탭에도 Edit Path(Path 탭 버튼과 같은 편집 툴 하나, 늘 같은 상태). 뷰포트에서 끄는 동안
#        그래프가 라이브로 따라온다(관리자 미리보기). 고른 점의 폴오프 [a, b] 를 그래프 배경에 가중치 색 띠로, Frames > Falloff = [a, b] ± 반경.
#        고른 점이 있으면 Smooth Range = 그 폴오프 범위만 가중치만큼 위치 스무딩(Smooth Shape / Acceleration 결과를 w 로 섞음, 범위 밖 그대로,
#        Smooth Speed 브러시면 Shape 로 대신). 기즈모 굵기 1.5 배(사용자 요청). 플러그인 1.9.

# 01.13  Path 탭 `Drag in` 줄을 숨김(사용자: 필요 없다 - 매니퓰레이터 축 · 평면이 대신). 코드 · 설정은 그대로(main_window.SHOW_DRAG_IN),
#        숨긴 동안은 View 로 움직인다(예전에 고른 Y · Ground 가 안 보이게 계속 먹지 않도록, 저장값은 지우지 않음).

# 01.14  기즈모 호버 - 버튼 없이 마우스가 축 · 평면 · 고리 위에 오면 그 부분이 굵어진다(5 px). draggerContext 는 버튼 없는 움직임을
#        알려 주지 않아 b / w / e 와 같은 앱 이벤트 필터가 MouseMove 를 보고(먹지 않음) 활성 3D 뷰 픽셀로 바꿔 고른다. 바뀔 때만 다시 그린다. 플러그인 2.0.

# 01.15  Path 탭의 Edit 묶음(Edit Path · Refresh · Manipulator · Falloff · 선택 표시)을 Speed 탭 맨 아래로(사용자 요청) - 그래프를 보면서
#        뷰포트에서 고친다. 같은 탭에 Edit Path 가 둘이 되어 v01.12 의 Speed 탭 위쪽 버튼은 숨김(동기화 코드는 그대로).

# 01.16  위쪽 컨트롤러 편집에 경로가 따라온다 (계획서 docs/plans/A00630_MotionPathEditor_live_upstream_plan.md G1 = L1).
#        자기 키가 아니라 부모 · 컨스트레인트 대상 · 드라이버가 움직이는 오브젝트(예: 무기 컨트롤 아래 knifEnd_loc)는 그 컨트롤 키를
#        고쳐도 경로가 그대로였다 - 부모 공간(parentMatrix)을 한 번만 굽고 갱신 때 자기 translate 커브만 다시 평가했기 때문.
#        이제 경로마다 PM 의 상류 애님 커브(DAG 부모 + 입력 연결, 메시지 · 레이어 멤버 제외)와 그 샘플을 기억하고, 바뀐 커브의
#        **값이 달라진 프레임만** 다시 굽는다. undo / redo 는 상류 전부 비교, 정적 채널에 처음 키를 찍으면 다시 걷고 전부 굽기.
#        상관없는 커브 편집은 아무것도 굽지 않는다. 창 Edit 묶음에 `Follow upstream edits`(기본 켬, 다시 켜면 밀린 편집을 따라잡음).
#        실제 씬 74 프레임: 키 하나 → 28 프레임만 0.32 s (전부 굽기 = 마야 Motion Trail 재계산 0.80 s). ms 단위는 다음 G2(체인 분할).

# 01.17  사용자 GUI 확인(2026-11-30): 위쪽 컨트롤을 옮기면 경로가 따라오지만 **Ctrl+Z 뒤에는 안 따라오고 Refresh 해야 맞았다.**
#        헤드리스(EM off · parallel, GUI 순서 idle 큐)에서는 undo 뒤 감지 · 굽기가 다 맞아 재현이 안 됨 → undo 직후 시간 문맥 평가가
#        낡은 값을 주는 마야 동작(v01.03 레이어 undo 와 같은 종류)으로 보고 세 겹으로 막았다:
#        undo / redo 갱신을 idle 한 번 더 미룬다 · 값이 바뀐 상류 커브를 굽기 전에 dgdirty · 굽고 나서 현재 프레임을 다시 구워 맞춰 보고
#        어긋나면 그 경로를 전부 다시 굽고 [WARN] (진단). 따라갔으면 로그 [Info] Undo / redo 한 줄.
#        현재 프레임 확인을 처음엔 일반 문맥(뷰포트 값)과 했다가, 키 없이 옮겨 둔 컨트롤(커브 ≠ 속성 값)마다 헛경고가 나서 시간 문맥으로 바꿈.
#        시험 tests/test_undo_upstream.py (GUI 순서 큐, 키 편집 · 이동 + 키 · undo · redo).

# 01.18  체인 분할 (계획서 G2 = L2). 대상 위로 **키로만 움직이는 조상**(TRS = 시간 커브 또는 상수, 피벗 · shear · rotateAxis ·
#        jointOrient · SSC 포함)은 커브를 직접 평가해 numpy 로 합성하고, 처음 만나는 다른 것이 구동하는 조상(컨스트레인트 · 레이어 ·
#        드리븐 키 · IK …, 경계)의 worldMatrix 만 굽는다:  PM = OPM(대상) · Π(L_i · OPM_i) · W_경계. 골든 = 마야 parentMatrix 5e-15.
#        체인 컨트롤 키 편집 = **굽지 않고 재합성**(실제 씬 spear_xx_ctl translate 키 0.002 s, 마야 Motion Trail 0.88 s).
#        경계 상류(손목 · 공간 전환 가중치) 편집은 v01.16 처럼 그 행만 경계를 다시 굽는다. 같은 경계를 쓰는 경로는 한 번만 굽는다.
#        체인에 새 컨스트레인트 · 레이어를 걸면 Refresh 로 다시 분류. 체인 컨트롤 정적 채널에 처음 키 = 자동으로 다시 분류.

# 01.19  진단 메뉴 `Debug > Undo probe (log)` (계획서 §10-3 U0). 사용자 정정: 팔 컨트롤 편집은 따라오고 **Ctrl+Z 뒤 복구만 안 된다** -
#        undo 뒤 굽기가 필요한 경로(경계 상류)만 실패하고 굽지 않는 체인 경로(spear_xx_ctl)는 된다 → undo 직후 시간 문맥 굽기가 낡은 값으로 본다.
#        켜 두면 undo / redo 뒤 툴 갱신이 끝날 때마다 현재 프레임 + 이번에 다시 구운 행 둘에서 대상 parentMatrix 를
#        tool(그려진 값) · ctx(시간 문맥 굽기) · move(시간 이동 = 정답) · normal(뷰포트)으로 읽어 차이를 로그에, idle · +100 ms · +500 ms ·
#        +700 ms(상류 노드 전부 dgdirty -allPlugs 뒤) 네 번. 씬 · 시간 · undo/redo 는 그대로. 결과로 U1 방법(지연 · dgdirty · 시간 이동)을 고른다.

# 01.20  Undo probe 보강 (계획서 §10-6 U0b). 첫 GUI 로그: undo 뒤 ctx(시간 문맥)만 8.71 어긋나고 기다려도 · 상류 dgdirty -allPlugs 로도 안 풀림,
#        캐시 재생은 꺼져 있었음(사용자). 첫 판의 move 는 현재 프레임에서 바로 읽어 normal 과 같았다(독립 정답 아님) →
#        move = 다른 프레임(f+7)에 먼저 갔다가 f 로. 열 추가: getAttr(getAttr -time) · ctx2(그 프레임에 다녀온 뒤 시간 문맥 다시).
#        이웃 프레임(다시 구운 첫 행 ±2) 도 본다. 머리 줄에 EM 모드 · 캐시 재생 · 시간 단위.

# 01.21  Ctrl+Z 뒤 복구 수정 (계획서 §10-8 U1 · U2). U0b GUI 로그: undo 직후 MDGContext 로 읽은 첫 값만 undo 전 값(28.4 cm), 같은 순간
#        getAttr -time 은 맞음, 이웃 프레임은 다 맞음, 그 뒤 getAttr · 시간 이동을 한 다음엔 MDGContext 도 맞아짐(기다림 · dgdirty 로는 안 풀렸다).
#        → undo / redo 직후 다시 굽는 행(부분 · 전부)은 getAttr -time 으로 굽는다. 평소 편집은 그대로 MDGContext(편집 직후엔 맞다 - 빠르다).
#        v01.17 안전판(현재 프레임 확인)도 getAttr -time 으로 (전엔 같은 낡은 값끼리 비교해 못 잡았다). Undo probe 요약 줄에 굽기 방법.

# 01.22  v01.21 로도 Ctrl+Z 뒤 복구 안 됨(사용자 GUI 로그: bake method = getattr 인데 tool-move 13.7). 읽은 순서를 맞춰 보니 **방법과 무관하게
#        바로 전에 평가한 시간(프레임 20)을 다시 읽으면 undo 전 값, 다른 시간(18 · 22)을 한 번 평가한 뒤부터 맞음**이었다.
#        v01.21 판독(getAttr 이 맞다)은 진단이 18 · 22 를 먼저 읽은 덕이었다. 매 프레임 키라 undo 가 한 프레임만 바꾸면 툴은 늘 그 시간만 다시 읽었다.
#        → undo / redo 직후 굽기 전에 **굽는 시간에 없는 다른 시간에서 한 번 평가해 버린다(prime)**. 굽기는 다시 MDGContext. 안전판도 prime 뒤 읽기.

# 01.23  보기 전용(View) 모드 (계획서 §9 V1). 경로마다 Edit / View - Paths 목록 아래 `Mode` 줄(고른 경로, 없으면 전부) · `New paths: View`.
#        View 경로는 그대로 계산 · 갱신되지만 키 점이 없고 고르기 · 끌기 · 매니퓰레이터 · Speed 획을 받지 않는다(목록에서 기울임).
#        **자기 translate 가 구동되는 대상(컨스트레인트 · 표현식 …)의 경로가 틀렸던 것 수정** - translate 를 현재 값 상수로 그렸다
#        (pointConstraint 대상 6.42 어긋남). 이제 translate 를 parentMatrix 와 같은 평가 루프에서 굽고(추가 평가 없음), 상류 걷기에
#        그 translate 의 입력을 넣어 구동하는 쪽 편집 · undo 를 따라간다. 이런 대상은 늘 View(회색 아님). 키 부모(체인) + 구동 translate 면
#        체인 커브 편집에도 translate 를 그 행만 다시 굽는다(컨스트레인트가 부모 역행렬로 보정하므로 - 안 하면 1.58 어긋남).

# 01.24  Mode 줄 (사용자 요청): **새 경로는 기본 View**(`New paths: View` 기본 체크 - 툴 창 기본값, 코어 PathManager 기본은 Edit 그대로),
#        View / Edit 버튼을 토글로 바꿔 **지금 대상(고른 경로, 없으면 전부)의 모드가 연한 빨강**(공용 pin_style, 섞이면 둘 다 끔,
#        목록 선택이 바뀌면 따라감). 경로가 없을 때 누르면 새 경로의 모드를 바꾼다.

# 01.25  키가 아닌 수정 감지 (계획서 §9 V2). 키 없는 정적 값 setAttr · 컨스트레인트 오프셋 / 가중치 · 새 연결 · IK/FK 전환처럼
#        커브 편집 알림이 오지 않는 수정도 경로가 따라온다. 경로 대상과 **그 DAG 조상 전부**에 dirty 콜백(조상의 정적 값을 바꾸면
#        자식 쪽 콜백은 오지 않는다 - 실측) → idle 에 확인: 현재 프레임 실제 회전 피벗 = 경로 점이면 끝(시간 이동 · 스크럽),
#        다르면 먼 프레임 3개를 prime 뒤 대상 parentMatrix 를 직접 굽어 비교(체인 상수는 낡을 수 있어 쓰지 않는다) →
#        다르면 영구 변화 = 다시 분류 + 전부 굽기 · 로그, 같으면 키 없는 포즈 = View 경로만 현재 점을 실제 위치로(시간이 바뀌면 지움).
#        재생 중 · 우리 편집 중엔 보지 않고, 밀린 커브 갱신을 먼저 한다. 배치(mayapy)는 dirty 전파 도중 평가를 피해 표시만.

# 01.26  나눠 굽기 (계획서 §9 V3). 무거운 다시 굽기가 화면을 막지 않는다 - 바뀐 행이 6 개보다 많으면 현재 프레임에서 가까운 3 행만 바로,
#        나머지는 idle 에 약 30 ms 씩(가까운 순). 아직 안 구운 구간은 회색 선. 전부 다시 굽기(V2 영구 변화 · 새 상류 커브)는 그림자 캐시로
#        나눠 굽고 다 되면 바꿔 끼운다(View · 선택 유지). 편집(끌기 · 매니퓰레이터 · Speed 획)을 시작하면 그 큐를 먼저 끝낸다. Refresh 는 늘 바로.
#        undo 뒤 큐는 prime. 툴 창에서만 켠다(코어 기본은 바로 굽기). 실제 씬 가중치 키: 막는 시간 0.31 → 0.037 s, 조각 9 개 최대 0.035 s.

# 01.27  끄는 동안 따라오기 (계획서 §9 V4). 그래프 에디터에서 키를 끄는 동안은 마야가 커브 편집을 알리지 않는다(놓을 때만) →
#        dirty 확인(idle) 때 먼저 **커브 패스**: 상류 커브 지문 전부 · 자기 커브 · 체인을 직접 비교해 바뀐 행을 고친다(진행형이면 가까운 행만 바로).
#        체인 컨트롤은 재합성이라 끄는 동안 경로 전체가 따라온다. 시간만 바뀐 틱 · 방금 알림을 처리한 틱은 건너뛴다(스크럽 무게 그대로).
#        전부 비교 때도 체인 커브는 경계 비교에서 뺀다(노드 단위 걷기라 가중치 속성을 가진 체인 컨트롤의 TRS 커브가 경계 상류로 잡혀 28 행을 구웠다).
#        실제 씬 끄는 중 idle 한 번: spear_xx_ctl 0.015 s(굽기 0) · 팔 컨트롤 0.072 s(5 행) · 바뀐 것 없음 0.014 s.

# 01.28  경로 `Range`(Playback / Scene / Custom + Start · End) 묶음을 Path 탭에서 **탭 밖**(모드 줄 아래 · 탭 위)으로 옮겼다
#        (사용자 요청: Path · Speed 어느 탭에서든 보이게). 동작 · 설정 저장은 그대로. Speed 탭 안의 그래프 Range 는 별개라 그대로.

# 01.29  메시 고스트 (어니언 스킨) - 계획서 docs/plans/A00630_MotionPathEditor_mesh_ghost_plan.md.
#        Ghost 탭: 현재 프레임 앞 · 뒤(Before / After / Step, Clip to Range) 메시를 고스트로. Style = Shaded(반투명, 앞 파랑 · 뒤 주황,
#        멀수록 옅게) / Wireframe (template)(T 레이어처럼 회색 선, Tint 선택). 페이스(버텍스 · 엣지)를 골라 Set Selected / Add 하면
#        **그 부분만** 고스팅(메시당 한 줄, Whole Mesh · Select Faces). 탭 밖 Show 줄: Paths + Ghosts / Paths only / Ghosts only
#        (Ghosts only = Edit Path 막힘). **경로와 독립**(사용자 결정): 고스트 전용 감시 core/ghost_watcher · 캐시 · idle 30 ms 나눠 굽기,
#        경로 갱신이 고스트를 굽지 않고 그 반대도 없다. 경로 정리(clear)가 고스트 노드를 지우던 것 → delete_all(keep=).
#        굽기 = MDGContext 로 outMesh + worldMatrix (정답 대비 오차 0). 재생 중 숨김, 커브 편집 · undo(prime) · 뷰포트 조작 놓기 ·
#        시간 변경에 갱신, 채널 박스 직접 입력은 Refresh. 스크럽 중엔 굽지 않고 시간이 0.25 초 멈추면 굽는다(Vivian 씬 실측
#        리그 평가 236 ms/프레임 - 끄는 중에 구우면 타임 슬라이더가 끊긴다). 플러그인 2.1 (_draw_mesh_ghost). 시험 test_mesh_ghost 41/41 ·
#        test_mesh_ghost_ui 18/18. GUI 확인 OK(2026-12-01, tests/g0_ghost_gui_probe.py).

# 01.30  탭(Path / Speed / Ghost)을 바꿔도 맨 위 Paths 리스트 높이가 그대로 (사용자 요청). tabFit 이 탭마다 창 높이를 맞추고
#        화면보다 길면 잘리는데, Paths 리스트가 레이아웃 stretch 1 이라 그 차이를 나눠 가져 194 / 240 / 210 px 로 바뀌었다.
#        → 리스트 세로 정책 Fixed(자기 sizeHint) + stretch 0, 차이는 탭 영역 · 로그창이 받는다. 시험 tests/test_tab_heights.py 6/6
#        (화면 높이 5000 / 1200 / 700 을 흉내 - 오프스크린 기본 화면은 작아서 모든 탭이 최소로 눌려 재현이 안 됐다).

# 01.31  메시 고스트 - 카메라를 돌리고 놓을 때마다 고스트가 사라졌다 다시 생기며 뷰포트가 느려지던 문제 (사용자 보고, Maya 2023 ·
#        Win10 · Parallel, Vivian 0020_vivian_attack_0120.mb). DragRelease 는 카메라 조작에도 온다 → 캐시 전부 버림 → 다시 굽기
#        (실측 Maya 2024 mayapy: 메시 3 개 41,766 점, 약 200 ms/프레임 x 6 + 그리기 데이터 0.4 s = 놓을 때마다 약 1.6 s 막힘).
#        수정 1: 놓을 때 고스트 메시의 현재 프레임 자세(이미 평가된 값)를 기준과 비교해 같으면 굽지 않는다 (같은 씬 20 ~ 40 ms).
#                기준은 굽기를 마친 뒤 · 시간이 바뀐 뒤 idle 에 둔다. 키 없는 컨트롤러 이동은 예전처럼 다시 굽는다.
#        수정 2: 다시 굽는 동안 버린 캐시를 예전 그림(stale)으로 그대로 그리고, 새로 구운 프레임이 하나씩 바꿔 끼운다.
#        시험 tests/test_ghost_camera_release.py 12/12 · test_mesh_ghost 41/41 · test_mesh_ghost_ui 18/18.

# 01.32  Paths 리스트 행 잠금 (사용자 요청). 행마다 작은 박스, 켜면 자물쇠 아이콘 = 잠김. 잠긴 행은 Set Selected · Add · Del · Up · Down 에도
#        그 자리(행 번호)에 그대로 있고 빠지지 않는다 - 잠기지 않은 행만 바뀌고 잠긴 행 사이 빈 자리를 채운다(Up / Down 은 잠긴 행을 건너뜀).
#        Set Selected 에 잠긴 오브젝트를 또 고르면 두 번 넣지 않는다. 다중 체크 = 공용 JUN_mod_checkList_qt (고른 행 전부).
#        공용 TSL 은 그대로 - 하위 클래스 app/ui/path_list.py (PathList). 시험 tests/test_path_lock.py 27/27, 창 시험 8 개 그대로 통과.

# 01.33  Paths 리스트 눈 아이콘 (사용자 요청). 행마다 눈 = 그 오브젝트의 경로를 뷰포트에 그릴지 - 누르면 토글(고른 행 위에서 누르면 고른 행 전부),
#        닫힌 눈 = 회색 + 빗금. 리스트 제목 줄 `Show All` = 모든 경로 한 번에 보이기 / 숨기기(일부만 숨김 = 반쯤 체크).
#        숨긴 경로는 그리지도 고르지도 않는다(키 · 프레임 점 선택 불가, 고른 점은 버림, 기즈모 · HUD 는 보이는 첫 경로에).
#        캐시 · 따라가기는 그대로라 다시 켜면 바로 보인다. 숨김은 UUID 로 기억 - 줄을 뺐다 넣어도 · Up/Down 에도 그대로.
#        아이콘 칸 = [눈 | 자물쇠] (v01.32 잠금 박스는 그대로). 눈 자리 = 스타일이 정한 아이콘 칸(qss 를 따라감).
#        시험 tests/test_path_eye.py 28/28, path_lock 27 · ui 58 · view_mode 21 · tab_heights 6 · edit_context 19 · gizmo 56 ·
#        mesh_ghost_ui 18 · deform_drag 30 그대로 통과.

# 01.34  Paths 리스트(사용자 요청으로 확인 - A00210 File Date 와 같은 증상): 행을 하나 고른 뒤 다른 행의 **눈 아이콘**을 누르는 동안
#        마우스가 1~2px 움직이면 그 사이 행이 전부 골라지고, 다음 눈 · 잠금 박스 클릭이 "고른 행 전부" 로 범위를 통째로 바꾸던 것 수정.
#        원인 = 눈 위 누르기는 먹고 이동은 리스트로 넘겨, 리스트가 지난번 누른 행부터 드래그 선택. 누르는 동안의 이동 · 놓기를 먹는다.
#        잠금 박스 쪽은 공용 Framework checkList 수정으로 함께. 시험 tests/test_path_eye_drag.py 19/19 (수정 전 8/19),
#        path_eye 28 · path_lock 27 · ui 58 그대로 통과.

VERSION = "01.34"
LAST_UPDATE = "2026-12-09"
