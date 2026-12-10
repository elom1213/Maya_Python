# Anim Key Tool
# 02.22  Pin 켜짐(Pinned) = 연한 빨강 - 공용 Framework/qt/pin_style (A00240_PathTool 과 같은 색).

# 02.23  Follow 탭 `Point` 체크박스 - Maintain Offset 의 위치를 pointConstraint 처럼(target 이 돌아도 공전 안 함).
#        끄면 예전 그대로 parentConstraint 처럼. Maintain Offset + Translate 일 때만 켤 수 있다.

# 02.24  Follow 탭 `Maintain Offset` 기본 켜짐(예전엔 꺼짐).

# 02.25  View > Graph Focus `Layer curves` 콤보 - 애니메이션 레이어가 있을 때 그래프 에디터의 레이어 필터
#        (View > Animation Layer Filter)를 Selected / Active / Active+Selected / All 로 걸고, 세로(Fit value)
#        맞춤도 **그 필터로 보이는 커브만** 잰다. 예전엔 `keyframe -q -name` 이 활성 레이어 커브만 돌려줘
#        Layer1 선택 시 ±200 에 맞추는데 화면엔 베이스 ±400 도 겹쳐 보였다. 기본 Selected(없으면 활성 → 전부),
#        `Keep` 은 GE 설정을 건드리지 않고 그대로 따른다. 레이어 없는 씬은 영향 없음.

# 02.26  Bake > Counter Layer 탭 신설 - global_ctl 만 든 레이어(lyr_glo)가 바꾼 자식(발)의 **월드** 위치·회전을
#        lyr_glo 뮤트 상태와 같게 되돌리는 보정 additive 레이어를 만든다. 레이어를 뮤트해 worldMatrix 를 스냅샷
#        -> xform -ws -m 으로 로컬 T/R -> setKeyframe -animLayer -value 역산(누적 모드 · 가중치 · override 는 마야가).
#        긴 구간(1000+ 프레임)은 200 프레임 청크로 스냅샷해 메모리가 구간 길이와 무관. 잠긴 · 컨스트레인트 채널은
#        건너뛰고 경고, 구간 밖은 identity 키, 바뀌지 않은 오브젝트는 키 없음. 계획서
#        docs/plans/A00110_animTool_V02_counter_layer_plan.md, 회귀 tests/test_counter_layer.py.

# 02.27  Bake > Merge Layers 탭 신설 - 애니메이션 레이어를 **프레임 구간 [Start, End] 안에서만** 병합
#        (`a + b => b` 기존 레이어 / `=> 새 레이어` / `a + Base => Base`). 마야 Merge Layers 의 본체인
#        `bakeResults -destinationLayer X -resolveWithoutLayer a b` 를 그대로 쓰되 `-time s:e -preserveOutsideKeys` 로 구간만 굽고,
#        마야가 소스를 지우던 자리에서 소스의 구간 안 기여를 중화한다(additive = 구간 키 삭제 + identity 키 step,
#        override = weight 를 구간에서 0 으로 계단 키). 경계 s-1 / e+1 은 `setKeyframe -insert` + `keyTangent fixed`.
#        Base 가 대상이면 임시 additive 레이어를 맨 아래에 굽고 base 커브에 접는다(`-destinationLayer BaseAnimation` 은
#        소스 커브를 지운다). 정수 프레임은 전부 동일(1e-15), 구간 밖은 반 프레임까지 동일, 구간 안 프레임 사이는 bake
#        보간(마야 자체 병합도 같다). 대상 weight≠1 · lock · mute · solo · 자식 레이어 · Base→새 레이어 · override 대상에
#        없던 채널은 거부. Verify(병합 전후 채널 값 비교) · Smart bake(근사, 경고) · Selected objects only · 진행 팝업.
#        계획서 docs/plans/A00110_animTool_V02_layer_range_merge_plan.md, 회귀 tests/test_layer_range_merge.py.

# 02.28  Transfer > Layer `Cut Keys to Layer (Move)` 가 **최종 평가값(월드 위치·회전)을 보존**한다(`Keep Result` 체크, 기본 ON).
#        사용자 관찰대로 Base 에만 키가 있는 ctl 을 Base -> a 로 옮기면 월드가 달라졌다(a -> b 도 실측으로는 어긋남).
#        원인 ① 커브를 다 지우면 blend 노드 입력(Base 는 맨 아래 `inputA`, 레이어는 그 노드 `inputB`)에 지우던 순간의
#        값이 정적으로 남아 계속 더해진다 -> identity(0 · multiply 스케일 1) 로 되돌린다(override 소스는 멤버에서 뺌).
#        ② 대상이 커브 없이 들고 있던 정적값(Base 정적값 · additive 멤버 정적값)을 붙여넣기가 덮는다 -> 붙여넣은 키에
#        합성(`keyframe -r -vc` / `scaleKey -vs`). 구간 이동은 Merge Layers 와 같은 경계 규칙(소스 `s-1`·`s`·`e`·`e+1`
#        insert fixed + identity step 키, 대상 바깥 정적값 키) - 정수 프레임 전부 동일, 구간 안팎 반 프레임 동일.
#        정확히 안 되는 경우는 로그 `Not exact:` 에 이유(대상에 이미 키 · weight≠1 · by-layer 회전에 0 아닌 회전 합성 ·
#        override 소스 구간 · 비수치 채널). Copy 는 예전처럼 값 그대로. 회귀 tests/test_layer_key_move.py 68/68.

# 02.29  Bake > Counter Layer `Hold` 모드 - Everywhere(기존) / **Stationary spans only**. 글로벌 레이어가 이동할 때
#        발이 **땅을 짚어 정지하던 구간만** 월드 고정하고, 움직이는 구간이 그 차이를 흡수해 최종 위치(End)는 레이어 결과대로.
#        레이어 뮤트 스트리밍으로 정지 구간(포즈 변화 < Still tolerance, Min span) -> 앵커(Touchdown/Middle/Lift-off) 포즈를
#        구간 목표로 -> 사이는 By travel(이동량 비례)/Ease/Linear 로 델타 보간(위치 더하기 · 회전 월드 후곱 slerp) ->
#        Start·End 델타 0(걸친 구간은 앵커 경계 강제, 전구간 정지는 제외 경고) -> 기존 청크 쓰기(보정 레이어만 뮤트).
#        `Preview Spans` 는 레이어 없이 구간만 로그. Step 은 이 모드에서 무시. 채널 일부만 키를 찍을 때 xform 이 건드린
#        나머지 채널을 되돌림(정적 채널 보호). 실제 씬(ZIHAN 두 발) 구간 오차 1.7e-6 · 범위 밖 0 · 1000f 10.5 s.
#        계획서 docs/plans/A00110_animTool_V02_counter_layer_stationary_plan.md, 회귀 tests/test_counter_layer.py.

# 02.30  View > Graph Focus `Frame margin (±)` 기본값 80 -> **30**(사용자 요청). 코어 상수
#        graph_view_manager.DEFAULT_FRAME_MARGIN 하나로 스핀박스 초기값 · GraphFocusManager 폴백을 맞춤. 범위 · 동작은 그대로.

# 02.31  View > **Layers** - 씬의 애니메이션 레이어 목록(에디터 순서 · 자식은 부모 아래 · BaseAnimation 맨 아래).
#        행을 고르면 그 레이어가 선택(하나면 활성)되어 그래프 에디터(필터 Selected)가 그 커브를 보인다.
#        Mute / Solo / Lock 체크, `Graph Editor: Selected Only / All Layers` 버튼, 보이는 동안 1.5 s 마다 마야 쪽
#        변화 따라가기(레이어 변경 이벤트가 없어 QTimer 비교). Curve > Filters 처럼 **Expand** 로 별도 창.
#        core/anim_layer_manager.py (LayerMergeManager.layer_info 재사용), tests/test_anim_layers.py.

# 02.32  Pin(Always on Top)이 켜져 있으면 Expand 로 뺀 창(View > Layers · Curve > Filters)도 다른 창 위에 머문다
#        (공용 MOD_expand_qt_v01.set_stay_on_top - 떠 있는 창에 바로, 다음에 띄우는 창에도). 사용자 요청.

# 02.33  Expand 창(View > Layers · Curve > Filters)은 **Pin 과 무관하게 늘 다른 창 위에**(생성 때 WindowStaysOnTopHint).
#        v02.32 의 "Pin 을 따라가기" 는 그래프 에디터를 클릭하면 뒤로 숨는다는 보고 → 창을 만들 때 플래그를 준다.

# 02.34  View > Graph Focus `Auto-Focus on Selection` 토글이 ON 이면 연한 빨강(공용 pin_style, Pin 과 같은 색). 사용자 요청.

# 02.35  Hot Key > Main 에 `Animation Layers > Delete BaseAnimation` - MEL `delete BaseAnimation;` 과 같은 결과.
#        A00030_quickTool_V02 v02.09 에 넣었던 것을 사용자 요청으로 옮겼다(A00030 에서는 v02.10 에 뺐다).
#        AnimLayerManager.delete_root() : 루트(animLayer -q -root)를 cmds.delete - 자식 레이어 · blend 노드 ·
#        레이어 커브 삭제, Base 커브 재연결. undo 로 레이어가 안 돌아와서(mayapy 실측) 확인 팝업, 지운 뒤 View > Layers 갱신.

# 02.36  Bake > Locator (새 하위 탭) - `LOC + Anim`: 리스트(TSL)의 오브젝트마다 로케이터 `<이름>_LOC` 를 월드에 만들고
#        Start ~ End 동안 월드 위치 · 회전(+ 선택 Scale)을 베이크. 마야에서 쓰던 `_SmartLayer` 의 LOC + Anim 을 새로 만든 것.
#        구간 = 공용 timeRange(Get Current · Get Sel Range) + Get Timeline. 진행 팝업(공용 progress) - bakeResults 한 번 +
#        MDGMessage 시간 변경 콜백으로 프레임마다 게이지. 임시 컨스트레인트 삭제 · 오일러 필터 · 실패 시 정리 · undo 한 번.

# 02.37  Bake > Locator - `Constrain Objects to Locators` 그룹(기본 끔): 베이크 뒤 각 로케이터 -> 원본 오브젝트 컨스트레인트.
#        Parent(기본) · Point · Orient · Scale, Parent 와 Point/Orient 는 서로 배타. 오프셋 없음(구간 안 월드 그대로, 실측 1e-15).
#        잠긴 축 · 키 아닌 구동 축은 그 축만 skip, scale 은 pairBlend 가 없어 키 있는 축도 skip(마야 Constrain > Scale 과 같음).

# 02.38  View > Layers - 공용 확대 / 축소(Framework MOD_viewZoom_qt_v01) 적용: 기본 150%, 글자 · 행 높이 · 체크박스가 함께 커진다.
#        `Zoom [-] 150% [+]` + Ctrl + 휠, 배율 기억. Mute / Solo / Lock 은 칸 어디를 눌러도 토글(행 선택은 안 바뀜). Expand 창 440x600.

# 02.39  Hot Key > Main > Hold 에 `Layer Blend Key` 옵션(기본 끔) - Shift+A 가 Hold 에 더해 고른 레이어에
#        (현재 - N) 레이어 멤버 keyable 채널 전부 = 그 시점 레이어 값(커브 평가 / blend inputB 정적값, 커브에 직접 써서 덮어쓰기),
#        현재 프레임 = Pose Key 탭 체크 축(Pose Key 와 같은 setKeyframe -animLayer -> 최종 값이 Pose 값) 키.
#        레이어를 만들거나 멤버로 넣지 않는다(없음 · 잠김 · 비멤버는 경고 후 건너뜀). Hold 와 독립, undo 한 번.
#        UI 값은 HoldLayerManager.settings 로 push(핫키는 UI 를 못 읽는다) + optionVar 복원.
#        core/hold_layer_manager.py, 계획서 docs/plans/a00110_hold_layer_blend_plan.md,
#        회귀 tests/test_hold_layer_blend.py 29/29 · test_hold_layer_blend_ui.py 11/11.

# 02.40  Layer Blend Key 버그 수정 - 컨트롤러가 레이어에 있어도 Shift+A 가 레이어 키를 **조용히** 안 찍던 문제.
#        원인: DEV 리로드는 같은 깊이 모듈을 sys.modules 등록 순서로 reload 한다. v02.38 이 로드된 세션에서 툴을 다시 열면
#        hotkey_manager 가 hold_layer_manager 보다 먼저 reload 되어 옛 HoldLayerManager 를 붙잡음 -> UI 는 새 클래스에 설정,
#        핫키는 옛 클래스(enabled=False)를 읽어 아무 메시지 없이 건너뜀(mayapy 재현). 수정: 설정 원본을 optionVar 로
#        (update 가 쓰고 apply 가 읽음), run_hold 는 호출 때 모듈 속성으로 클래스 조회, Layer Blend 예외는 뷰포트에 에러 한 줄,
#        레이어 미선택은 'no layer chosen' 경고, 레이어 콤보는 펼칠 때 목록 새로 읽기(창을 연 뒤 만든 레이어).
#        회귀 test_hold_layer_blend 33/33(RL1 리로드 순서) · _ui 12/12.

# 02.41  Key > Pose Key `Use current values` 체크박스(기본 끔) - 체크된 축에 입력 값 대신 **지금 프레임의 현재 값**으로 키
#        (키 없이 움직여 둔 값도 그대로 키, 켜면 값 칸 비활성). 켜져 있으면 Shift+A Layer Blend Key 의 현재 프레임 키도
#        Pose 값 대신 현재 값(최종 값이 그대로 남게 setKeyframe -animLayer). 값은 run_hold 가 **Hold 전에** 읽는다
#        (Hold 가 커브를 바꾸면 움직여 둔 값이 사라지므로). 설정은 optionVar use_current 로 기억.
#        회귀 test_hold_layer_blend 41/41 · _ui 16/16.

# 02.42  Layer Blend Key 대상 = **마야에서 지금 선택한 오브젝트만** 명시(사용자 요구 - 레이어에 든 다른 오브젝트엔 키 금지).
#        HoldLayerManager.selected_objects(): ls -sl -objectsOnly 에서 animLayer · objectSet · character 노드 제외
#        (세트 · 캐릭터에 setKeyframe 하면 멤버 전체로 퍼진다). run_hold 는 누른 순간 선택을 한 번 읽어 capture / apply 에 같은 목록.
#        뷰포트 메시지에 키를 찍은 오브젝트 이름. mayapy 에서는 v02.41 도 선택 오브젝트에만 찍혔다(재현 안 됨) - 방어 + 확인용.
#        회귀 test_hold_layer_blend 51/51(SEL: 멤버 3개 중 A 만 선택 x 레이어 · 세트 · 캐릭터 섞임) · _ui 16/16.

# 02.43  Layer Blend Key 보기 게이트 `Run only when viewing`(기본 BaseAnimation) - 지금 보고 있는 레이어가 정확히 그 레이어
#        하나일 때만 Layer Blend 가 돈다. AnimLayer1 을 보며 그 커브 구간 키를 골라 Shift+A(= AnimLayer1 Hold) 할 때 끼어들지
#        않게(사용자 요구). 보고 있는 레이어 = 레이어 에디터 선택 -> 없으면 preferred -> 없으면 루트. 여럿 보면 건너뜀.
#        Hold 는 그대로, Layer Blend 는 `skipped - viewing '...'` 한 줄. 저장값 "" = 루트, optionVar view_layer.
#        회귀 test_hold_layer_blend 63/63(VG) · _ui 19/19.

# 02.44  Pose Key `Use current values` 를 **축마다** (사용자 요구) - 전역 체크박스 대신 행마다 `Current` 체크박스.
#        켠 축만 지금 값, 나머지 축은 입력 값(켠 행은 값 칸 비활성). Layer Blend Key 도 축마다 따른다(capture 도 그 축만).
#        설정 use_current(bool) -> current_axes(축 목록, optionVar JSON). 옛 use_current=1 은 체크된 축 전부 current 로 옮겨 읽음.
#        회귀 test_hold_layer_blend 69/69(UC1b · UC-ADD/OVR 3 · UC6~8) · _ui 19/19.

# 02.45  Pose Key `Current` 기본 켜짐 = rotate Y · translate X · translate Z (사용자 요구, 저장값이 없을 때).
#        hold_layer_manager.DEFAULT_CURRENT_AXES 하나로 UI 초기값 · load_settings 기본을 맞춤. 회귀 70/70 · _ui 19/19.

# 02.46  ① Pose Key `Current` 를 켠 축은 **축 체크가 꺼져 있어도 키를 찍는다**(키 축 = 체크 ∪ Current). 사용자 보고:
#        Layer Blend Key 로 AnimLayer1 에 찍힌 키를 보면 Current 축에 키가 없다 - v02.44~45 는 체크 ∩ Current 만 current 로
#        다뤄 기본값(체크 rx rz ty / Current ry tx tz)에서 Current 축이 대상에서 빠졌다. Pose Key 버튼 · capture · apply 모두.
#        ② 툴을 열면 View > Graph Focus `Auto-Focus on Selection` 기본 ON(사용자 요청).
#        회귀 test_hold_layer_blend 73/73(UC6 · UC10~12) · _ui 21/21(U20 · U21), 창 띄우는 기존 시험 5개 통과.

# 02.47  Layer Blend Key 기준 프레임 = **그래프 에디터에서 고른 키 구간 [a, b] 의 a** (사용자 요구). 키는 a(Pose / Current) 와
#        a - N(레이어 값). a 는 Hold 전에 읽는다(range_start - Hold 가 (a, b] 를 지우므로), 고른 키가 없으면 현재 프레임.
#        Current 값 = a 시점 값: 현재 시간이 a 가 아니면 undo 기록을 끈 채 시간을 a 로 옮겨 읽고 되돌린다(values_at).
#        mayapy 실측 - 레이어가 있으면 getAttr -time · MDGContext 는 Base 값만, currentTime -update false 는 옛 값.
#        setKeyframe -animLayer -v 의 additive 역산은 키 시간 기준이라 그대로 a 에 찍는다. 회귀 81/81(RA0~7) · _ui 21/21.

# 02.48  Bake > Fix Sliding 탭 신설 - 리스트 오브젝트마다 월드 속도(선택 축) -> 스무딩 -> Threshold(최대 속도의 %) 아래 연속 프레임 =
#        정지 구간 [a, b]. 이웃 구간 틈 <= G(기본 4) 면 합치고(대안 B), 길이 > M 인 구간만, 구간마다 시간순으로 "그 구간 T/R 키를 고르고
#        Layer Blend Key 켠 채 Shift+A" 를 한다(Hold = 보기 레이어 커브, Layer Blend = Hot Key > Main 설정, force). 블렌드 시작은 앞 구간 끝에서
#        자르고(대안 A), 구간 끝 b 에도 같은 레이어 값 + flat(대안 D). 셋 다 끄면 순수 Shift+A 재현(시험으로 1e-9 대조).
#        `_debug_speed` 노드에 speed / smooth / threshold / result(적용 뒤 재샘플) 커브, undo 밖. Preview Spans, 진행 팝업, optionVar 기억.
#        KeyframeManager._hold_curve / hold_range, HoldLayerManager.apply(force, ramp_start, hold_end). _SmartLayer 는 툴팁만 참고.
#        실측: KANA 씬(6830 f) 발 IK 둘, 191 구간, 34 s, 구간 안 월드 속도 0. 계획서 docs/plans/a00110_fix_sliding_plan.md,
#        회귀 tests/test_fix_sliding.py 30/30 · test_fix_sliding_ui.py 11/11.

# 02.49  Bake > Fix Sliding 업데이트(사용자 요청 4건) - ① 디버그 노드를 TSL 오브젝트마다 하나 `<이름>_debug_speed`
#        (어트리뷰트 speed / smooth / threshold / result + source / info, v02.48 단일 `_debug_speed` 는 지움) ② 그래프 에디터 커브 색
#        흰 / 밝은 하늘 / 빨강 / 초록 (animCurve.useCurveColor + curveColor) ③ [a-N, a] 키를 찍을 Layer 콤보 + Frames before (N) 를
#        탭에서 고른다(처음 값 = Hot Key > Main, 펼칠 때 목록 갱신, Hot Key 설정은 안 바뀜) ④ 공용 Expand 로 별도 창(늘 위).
#        FixSlidingManager.run(layer=, offset=), HoldLayerManager.apply(layer=, offset=). 회귀 test_fix_sliding 36/36 · _ui 15/15.

# 02.50  Fix Sliding 크래시 수정 (MayaCrashLog261104.1716 / .1749 - 두 번째 이후 실행, 디버그 커브가 그래프 에디터에 떠 있음):
#        AnimUISlice.dll TanimCurveCallbackManager::uiPainter ACCESS_VIOLATION. 진행 팝업의 processEvents 로 그래프 에디터가
#        다시 그릴 때, undo 를 끈 채 지운 디버그 노드의 해제된 커브를 읽었다. ① 디버그 노드 · 커브를 지우지 않고 재사용(MFnAnimCurve.remove
#        로 키만 비우고 addKeys - cutKey -clear 는 커브 노드까지 지워서 안 씀) · 옛 `_debug_speed` / 리스트에 없는 노드는 안내만
#        ② 커브를 고치는 단계에선 게이지를 단계 끝에만(이벤트 루프 안 돌림) ③ 그 동안 그래프 에디터 setUpdatesEnabled(False)
#        ④ 시작할 때 키 선택 비우기. 회귀 test_fix_sliding 40/40 · _ui 15/15, KANA 두 번 연속 실행 노드 · 커브 재사용 확인.

# 02.51  Bake > Bake 를 구간 [s, e] 만 구울 때 **구간 밖 기존 키 보존** (사용자 보고: 컨스트레인트를 걸고 [10, 50] 만 구우면 그 밖의 키가 지워짐,
#        오브젝트는 BaseAnimation + 다른 레이어에 키). 실측 - 레이어 멤버 채널에서 bakeResults -time -preserveOutsideKeys 는 Base 커브를
#        [s, e] 키만 남기고 바꾸고(구간 밖 소실) 합성값을 Base 에 써 위 레이어를 이중 계산. -> 레이어 오브젝트는 bake_layered:
#        컨스트레인트 켠 채 매 프레임 샘플 -> 채널마다 대상 레이어(덮는 맨 위 override, 없으면 Base) 커브의 [s, e] 안 키만 지우고
#        (s-1 / e+1 모양 보존 키 + 이웃 탄젠트 fixed) setKeyframe -animLayer 대상 -value (마야 역산). 다른 레이어 커브 그대로.
#        또 bakeResults -smart 는 레이어 없이도 구간 밖 값을 바꿨다 -> smart = dense bake + 구간 안만 Douglas-Peucker 로 키 줄이기
#        (Tolerance = 채널 단위 절댓값, linear 탄젠트). filterCurve -simplify 는 허용오차를 안 지켜 안 씀. 키가 없던 채널은 마야 기본대로
#        구간 밖에서 구운 끝값을 잇는다(컨스트레인트를 거는 순간 pairBlend 입력이 0 이라 원래 값을 되살릴 수 없음).
#        회귀 tests/test_bake_layers.py 19/19.

# 02.52  Hot Key > Main Layer Blend Key - [a, b] 를 고르고 Shift+A 하면 고른 레이어의 **b 에도 키** (사용자 요청). 값 = a - N, a 를 찍은 뒤
#        정해진 a 의 레이어 값(모든 키 찍은 레이어 채널), a out / b in flat -> [a, b] 동안 레이어 값 상수. b 는 Hold 전에 range_end
#        (고른 키의 최대 시간), 고른 키가 없으면 b 키 없음. 구간 안에 원래 레이어 키가 있는 채널은 지우지 않고 메시지로 알림(Fix Sliding D 와 같은
#        apply(hold_end=b)). 그래서 Fix Sliding 의 "순수 Shift+A" = G 0 · Clamp 끔 · Lock 켬. 회귀 test_hold_layer_blend 86/86 · fix_sliding 40/40.

# 02.53  트리 펼치기 - 화살표로 펼치면 한 단계만, Shift + 펼치기/접기 = 아래 전부 (View > Layers 레이어 트리).
#        공용 Framework/qt/MOD_treeExpand_qt_v01

# 02.54  Transfer > Follow `Match Follow` 진행 팝업 - 공용 Framework/qt/MOD_progress_qt_v01. 게이지 단위 = 페어 x 프레임
#        (Blend < 1 이면 원본 읽기 패스까지 x2), 세부 줄 "Follower k/N : 이름", 끝나면 로그에 경과 시간 "(3.4s)".
#        core FollowMatchManager.match_follow(progress=None) 콜백만 받는다(없으면 예전 그대로). 시험 tests/test_follow_progress.py 13/13.

# 02.55  Transfer > Copy Key - 복사할 짝의 rotate order 가 다르면 경고 팝업 (사용자 요청). 짝마다 Base (xyz) -> Target (zyx),
#        Continue / Cancel(기본). 회전 채널을 복사할 때만 묻는다. core build_pairs · rotate_order_mismatches · copies_rotation.
#        시험 tests/test_copykey_rotate_order.py 15/15.

# 02.56  Bake > Locator `Fast - parents don't move` (기본 끔, 사용자 요청) - 씬을 재생하지 않고 굽는다: 부모 쪽 행렬은 Start 에서 한 번,
#        프레임마다 오브젝트 자기 matrix 만 getAttr -time -> 매 프레임 키를 임시 커브 + copyKey/pasteKey 로(undo 됨). 부모가 안 움직인다는
#        것은 사용자가 고른다(연결이 있어도 안 움직이는 그룹이 있다). 무거운 씬 0.87 s -> 0.14 s.
#        수정: 일반 경로가 원본 rotateAxis 를 무시해 로케이터가 일정 각도 어긋났다(23.26 도) -> 원본 자세로 놓고 maintainOffset.
#        시험 test_locator_bake_fast 18/18 · 기존 25/25 · 34/34 · UI 36/36.

# 02.57  Transfer > Copy Key - Target 에 잠긴(Lock) 채널이 있어도 안 잠긴 채널끼리는 복사 (사용자 제보).
#        mayapy 확인: 노드 단위 pasteKey 는 잠긴 채널에 커브가 없으면 건너뛰지만 **이미 커브가 있으면 잠금을 무시하고
#        붙여넣는다**, 전부 잠겨도 에러 없이 "성공". -> Target 에 잠긴 채널이 있으면 채널 단위 경로로 돌린다.
#        명시 경로도 잠긴 Target 채널을 미리 거른다. 로그 "Locked on Target (skipped): ...". Target 회전이 전부 잠긴
#        짝은 rotate order 경고에서 뺀다. 제보된 AttributeError(copies_rotation) 는 잠금과 무관 - DEV 리로드 순서로
#        main_window 가 옛 CopyKeyManager 를 잡은 것(A00500_reloader v01.01 에서 수정).
#        시험 tests/test_copykey_locked.py 23/23 · test_copykey_rotate_order 15/15.

# 02.58  Bake > Locator > Constrain Objects to Locators - 애니메이션 레이어(BaseAnimation + 다른 레이어)에 키가 있는
#        컨트롤러에도 컨스트레인트가 걸린다(사용자 제보: 체크해도 안 걸림). 원인: 레이어 채널은 animBlendNode 가 구동하는데
#        `_blocked_axes` 가 "키가 아닌 구동" 으로 보고 전 축을 건너뜀(컨스트레인트 0 개). 해법: 새 override 레이어
#        `LOC_Constraint` 에 축을 넣고 `-layer` 로 건다(키 있는 scale 도 된다).
#        신규 `Blend only in Frame Range`(기본 켬) - 레이어 weight 를 Start ~ End 만 1, 밖 0(step 키) -> 구간 안은 로케이터,
#        밖은 원래 움직임. 켜면 레이어 없는 오브젝트도 같은 레이어 경로. 끄면 레이어 오브젝트만 레이어(weight 1), 나머지는 pairBlend.
#        시험 tests/test_locator_bake_layers.py 26/26 · 기존 25/25 · 34/34 · 18/18 · UI 38/38.

# 02.59  Bake > Locator > `Bake to Keys` 버튼(+ Delete Locators 기본 켬) - 로케이터 컨스트레인트 결과를 오브젝트 자기 키로 굽고
#        컨스트레인트 · LOC_Constraint 레이어(· 로케이터)를 지운다(사용자: 레이어 없이 키로만 움직이게, Bake 탭으로는 안 됨).
#        ★ Bake 탭이 안 되는 이유: 레이어 오브젝트는 "채널을 덮는 맨 위 override 레이어" 에 키를 찍는데 그게 LOC_Constraint 자신
#        -> 레이어를 지우면 구운 키도 사라진다. 해법: 값을 먼저 읽고 -> 정리 -> 그 아래 레이어에 역산 키
#        (BakeManager.bake_layered 에 before_write · unwrap_rotation · edge_keys 옵션, 기본값이면 Bake 탭 동작 그대로).
#        ★ addSelectedObjects 로 만든 override 레이어는 모든 채널이 멤버인데 커브가 없다 -> 구간 안만 키를 찍으면 구간 밖이
#        끝 키 값으로 늘어난다(실측) -> edge_keys = 바깥 키가 없는 쪽 Start-1 / End+1 에 원래 값 키.
#        구간 = LOC_Constraint weight 키(값 > 0) 첫 ~ 끝, 없으면 Start / End. 회전은 Start-1 부터 ±360 이어 붙임.
#        시험 tests/test_locator_bake_to_keys.py 18/18 · UI 41/41 · bake_layers 19/19 · 기존 Locator 시험 전부.

# 02.60  View > Layers - 씬에서 고른 오브젝트가 들어 있는 레이어 옆에 타원 표시(주황, 그 레이어가 선택돼 있으면 초록) - 마야
#        Animation Layer Editor 와 같은 모양 (사용자 요청). 판정 = `animLayer -q -affectedLayers`(현재 선택 기준, BaseAnimation 포함).
#        라이브: SelectionChanged scriptJob(목록이 보일 때만, 창 닫을 때 정리) + 1.5 s 폴링이 레이어 멤버 변경 · 숨어 있던 동안의 선택을 따라감.
#        표시 칸 = 논리 열 4 를 화면에서 Layer 옆으로(moveSection) - Mute / Solo / Lock 열 번호 그대로, 크기는 viewZoom 배율을 따름.
#        시험 tests/test_anim_layers.py 57/57(M0~M10, 실제 렌더 픽셀 색 확인).

# 02.61  Locator > Constrain 을 **레이어 없이** (사용자 제안): v02.58 의 LOC_Constraint override 레이어 · v02.59 Bake to Keys 를 뺐다.
#        - 레이어 채널(animBlendNode 구동)에도 그냥 건다 - 마야가 레이어 결과 뒤에 pairBlend 를 끼운다(실측, v02.57 판정이 틀렸다).
#        - Blend only in Frame Range = 컨스트레인트가 만든 blendParent1 / blendPoint1 / blendOrient1 에 step 키 0/1/1/0.
#          ★ 컨스트레인트 타깃 웨이트 0 은 원래 움직임이 아니라 rest 자세 -> 웨이트가 아니라 pairBlend 블렌드 attr.
#          키 없는 오브젝트는 지금 값 키 먼저(pairBlend 가 안 생긴다). scale 은 블렌드 attr 이 없어 전 프레임 + 경고.
#        - Bake > Bake: 블렌드 attr 에 키가 있는 오브젝트는 레이어가 없어도 bake_layered(edge_keys · unwrap) 경로 -> 구운 뒤
#          로케이터를 지워도 키만으로 같은 움직임. bakeResults 는 듬성한 auto 탄젠트 커브의 구간 밖 모양을 바꿨다(2~7 f, 실측).
#          pairBlend 뒤 원래 커브는 `pairblend_curve` 로 찾는다(직결 커브가 없다).
#        시험 test_locator_bake_layers 28/28 · UI 39/39 · bake_layers 19/19 · 기존 Locator 시험 전부 · counter 92 · merge 111.

# 02.62  Locator > Constrain 버그 수정 (사용자 제보): Parent + Blend only in Frame Range 로 구우면 어떤 컨트롤러는 구간 안에서
#        원래 월드 위치 · 회전에서 어긋났다. 원인 = 로케이터 -> 오브젝트 컨스트레인트가 mo=False 였다 - parentConstraint 는
#        오브젝트의 **회전 피벗**을 로케이터에 붙이고 **rotateAxis** 를 무시한다. Freeze Transformations 한 컨트롤러(피벗 ≠ 원점)는
#        6.06, 옮긴 피벗 5.20, rotateAxis 0.36 어긋났다(레이어 · 움직이는 부모는 원인이 아니었다 - 그것만으론 0).
#        - 컨스트레인트를 **Start 프레임에서 maintainOffset=True** 로 (Start 에선 로케이터 = 오브젝트 월드). 구간 밖에서 실행해도 같다.
#        - 로케이터 위치 = 컨트롤러의 **회전 피벗**(예전엔 worldMatrix 원점 = Freeze 한 자리, 보통 월드 원점). 회전은 그대로 월드 회전.
#          Fast 경로도 같은 자리(피벗을 오브젝트 공간 점으로 한 번 읽어 프레임마다 행렬 앞에 곱함, 씬 단위 m 에서도 cm 로 환산).
#        - 남는 한계: 부모 그룹이 **비균일 스케일**(예 1, 2, 0.5)이면 월드 행렬에 shear 가 생겨 로케이터(직교)로 다 못 옮긴다(0.3 정도).
#        시험 test_locator_bake_layers 43/43(+15: frozen · pivot · rotaxis · joint · all × 2단 부모 키 + 레이어 2개 + 구간 밖 실행) ·
#        locator_bake 25 · constrain 34 · fast 18 · UI 39 · bake_layers 19.

# 02.63  Bake > Bake 의 `Bake List` 에 **진행 팝업**(사용자 요청) - Locator 탭과 같은 공용 progress 게이지.
#        단계는 실제로 도는 것만 core 가 정한다(progress.set_phases): Baking(레이어 없는 오브젝트, bakeResults 의 프레임마다
#        시간 변경 콜백) · Baking layered objects · Baking range blend objects(프레임 샘플링 + 채널별 키 쓰기) · Simplifying(Smart).
#        로그 끝에 걸린 시간. 굽는 결과는 그대로(팝업 없이 core 로 구운 것과 1e-6 동일). 시험 tests/test_bake_progress_ui.py 12/12 ·
#        bake_layers 19 · locator_bake_layers 43 · locator UI 39.

# 02.64  Bake > Counter Layer 의 `Create Counter Layer` 를 누르면 **늘 진행 팝업**(사용자 요청). 예전엔 오브젝트 x 프레임 > 2000
#        일 때만 떠서 작은 작업은 표시 없이 멈춘 듯 보였다(`CounterLayerManager.PROGRESS_THRESHOLD` 제거). 게이지 + core 메시지
#        (Detecting still spans / Sampling / Keying frame) + 로그에 걸린 시간. 결과는 그대로.
#        시험 tests/test_counter_layer_progress_ui.py 11/11(Everywhere · Stationary 팝업 1회 · 100% · 결과 동일 · 입력 오류면 팝업 없음) ·
#        test_counter_layer 92/92.

# 02.65  하단 `Force Refresh (Fix Viewport)` - 진단 + 단계적 복구(사용자 제보: 그래프 에디터 커브를 끌어도 뷰포트가 안 따라오고
#        프레임을 옮겨야 보임, 예전 Force Refresh 로 안 풀림). suspend 해제만 하던 것을 - 진단 로그 → suspend · Pause 해제 →
#        DG 컨텍스트 normal → 선택 컨트롤 상류 커브 · 레이어 blend dgdirty(선택 없으면 씬 blend 전부) → EM 켜짐이면
#        evaluationManager -invalidate → 캐시 켜짐이면 flush → 옆 프레임 갔다 와 현재 프레임 재평가(MAnimControl, undo 밖) →
#        강제 그리기 → 재진단 로그. Shift+Click = 진단만. undo 기록 끔(직전 편집 Ctrl+Z 유지). 원인은 아직 확정 전
#        (EM parallel 그래프 낡음 추정, 같은 세션 A00630 의 API 커브 편집이 유력 출처) - 로그에 A00630 플러그인 · 노드 수도 남긴다.
#        공용 Framework/core/maya_refresh.py fix_viewport / diagnose_viewport / format_viewport_report (force_refresh 는 그대로).
#        계획서 docs/plans/A00110_animTool_V02_viewport_live_update_plan.md, 시험 tests/test_fix_viewport.py 35/35.

# 02.66  View > Graph Focus `Range` 콤보(사용자 요청) - **Playback range**(기본) / Current frame +/- margin.
#        애니메이션 구간 [0, 100] · 재생 구간 [10, 20] 일 때 예전엔 현재 프레임 ± margin 으로 가로 구간 · 세로 값 범위를 재서
#        재생 구간 밖 값까지 Value margin 계산에 들어갔다 → 이제 가로 구간 = 재생 구간(playbackOptions -minTime ~ -maxTime),
#        세로(Fit value · Value margin)도 그 구간 값만. Playback 모드에선 Frame margin 칸이 꺼지고, Auto-Focus 가 켜져 있으면
#        재생 구간을 바꿀 때(playbackRangeChanged scriptJob)도 다시 프레이밍. core GraphViewManager.focus_window ·
#        frame_around_current(range_mode) · GraphFocusManager(range_getter). 시험 tests/test_graph_focus_range.py 21/21 ·
#        test_graph_focus_layers 37/37.

# 02.67  하단 `Force Refresh (Fix Viewport)` 에 R0 단계 - **새어 나간 undo chunk 닫기 · 꺼진 undo 기록 켜기**.
#        사용자 GUI 확인(2026-12-01): v02.65 버튼도, Evaluation mode DG <-> Parallel 전환도 증상(그래프 에디터 드래그가
#        뷰포트에 안 따라오고 프레임을 옮겨야 보임)을 못 풀었다 → EM 그래프 낡음 가설 탈락. 버튼의 재평가는 그 순간만 고치고
#        다음 드래그부터 다시 끊기므로, "매 편집 뒤 재그리기" 를 끊는 세션 전역 상태를 의심 - 툴이 openChunk 뒤 예외로
#        closeChunk 를 건너뛴 열린 undo chunk(EM 과 무관). 클릭마다 closeChunk 를 64 번(남는 닫기는 무해, mayapy 실측),
#        닫힌 chunk 는 Ctrl+Z 한 번짜리 항목. 진단 로그에 `Undo recording` · `open undo chunk` 줄 추가(이름 없는 chunk 는
#        질의로 안 보임). 공용 Framework/core/maya_refresh.py close_leaked_undo_chunks. 시험 tests/test_fix_viewport.py 43/43.
#        GUI 에서 실제로 풀리는지는 미확인.

# 02.68  View > Graph Focus `Range` 기본값을 **Current frame +/- margin** 으로(사용자 요청) - v02.66 · 02.67 은 Playback range 가
#        기본이었다. 코어 상수 graph_view_manager.DEFAULT_RANGE_MODE 하나로 콤보 초기값 · GraphFocusManager 폴백을 맞추고,
#        콤보도 기본이 첫 줄에 오게 순서를 바꿨다(Current / Playback). 두 모드의 동작은 그대로 - 툴을 열면 Frame margin 칸이
#        켜진 채로 시작한다. 선택은 저장하지 않으므로 창을 열 때마다 이 기본값. 시험 tests/test_graph_focus_range.py 22/22.

VERSION = "02.68"
LAST_UPDATE = "2026-12-10"
