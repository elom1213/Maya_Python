# A00110_animTool_V02 사용법

> **V01(`A00110_animTool`, v01.41) 에서 갈라져 나온 버전이다.** 폴더가 V02 이므로 버전도 **02.xx** 로 센다
> (`A00010_humanIKTool_V02` = 02.00 과 같은 규칙). 기능은 V01 v01.41 과 **완전히 같고**,
> **탭 분류만** 다시 했다(상위 탭을 전부 카테고리로). V01 은 재분류 전 상태 그대로 남아 있다.
> 옛↔새 위치 대응은 §5 표, 설계 근거는 [계획서](plans/A00110_animTool_tab_reorg_plan.md).

## 1. 개요

애니메이션 키 작업을 돕는 PySide(Qt) 툴이다. **일곱 개의 상위 탭**과 **공유 로그창**으로 구성된다.
**상위 탭은 전부 카테고리**(Key / Timing / Curve / **Create** / Transfer / Bake / View)이고,
**기능은 그 아래 하위 탭**에 하나씩 들어간다(전체 14개).

1. **Key** — 키의 **존재**를 다룬다.
   **Pose Key**: 선택 오브젝트(들)의 **현재 프레임**에 6축(rotate X/Y/Z, translate X/Y/Z) 값을
   키프레임으로 설정한다(축마다 체크박스). **Fill Keys**(v01.40~): 지정 구간의 **모든 프레임**에
   키를 채운다(기존 키는 그대로, 애니메이션 레이어 지정 가능). **from Selection**
   버튼(v02.02~)은 **그래프 에디터에서 고른 키**만으로 대상·채널·구간을 다 정한다. **Delete All Keys**(v01.18~):
   **리스트업한 오브젝트의 모든 키프레임을 일괄 삭제**.
2. **Timing** — 키의 **시점**을 다룬다(값은 그대로 두고 언제 일어나는지를 바꾼다).
   **Move**: 키를 시간 범위로 **이동(앞/뒤 offset)·삭제**. Start / End 를 비우면 **그래프 에디터에서 고른 키만**
   이동(v02.17~). (옛 **Hold** 는 v02.19 에 **Hot Key > Main** 으로 옮겼다.) **Offset**(Offset & Hold, v01.13~):
   **리스트업한 컨트롤러**의 키를 **포즈 유지(hold) + 보간(offset)** 구조로 재배치.
   **Stagger**(Stagger Offset, v01.31~): 구간 키를 **리스트 순서 × Offset** 만큼 **계단식으로 밀어**
   팔로우스루·웨이브를 만든다(**슬라이더 + 스핀박스** 실시간 조절, 조작이 멎으면 자동 기록되어
   **Ctrl+Z 한 번**으로 복귀).
3. **Curve** — 커브의 **값·형태**를 다듬는다.
   **Filters**(v02.01~): **Smooth / Intensity / Interp** 를 한 화면에 담았다. 요철 줄이기·키우기
   (가우시안), 구간 평균 기준 진폭 조절, 양 끝 키를 잇는 이징 곡선으로 끌어당기기.
   대상은 **그래프 에디터에서 고른 키**(없으면 타임 슬라이더 구간 + 씬 선택)라 리스트업 단계가 없다.
   셋 다 **가운데가 0 인 양방향 슬라이더**로 실시간 조절하고 놓으면 **undo 한 항목**으로 확정되며,
   **Use Quaternions**(기본 ON)로 회전 3축을 한 묶음으로 처리해 짐벌 점프를 막는다.
   **Euler**(Euler Filter, v01.37~): **리스트업한 컨트롤러**의 회전 키에 **[Start, End] 구간만**
   오일러 필터를 적용한다. 마야 그래프 에디터의 `Curves > Euler Filter` 는 선택한 컨트롤러의
   **키가 찍힌 전 구간**을 한꺼번에 처리해서, 뒤집힌 한 구간만 고치고 나머지는 그대로 두고 싶을 때
   쓸 수 없었다. **Anchor** 옵션(기본 ON)으로 Start **직전 키**를 기준 삼아 앞쪽 애니메이션과
   매끄럽게 잇는다. **Euler Filter from Selection**(v01.38~)은 **씬 선택(대상)** 과 **그래프
   에디터에서 선택한 키(구간)** 를 스스로 감지해 **버튼 하나로** 실행한다.
   → SmartLayer 의 **Curve Filters**(Smooth / Intensity / Interpolate)를 이식하면 여기로 들어온다.
4. **Create** — 없던 애니메이션 소스를 씬에 **새로 만든다**.
   **Noise**(v02.09~): 프레임이 흐르면 **결정론적 · 심리스(seamless) 실수 노이즈**를 내보내는
   노드를 만든다. 그 노드의 `output` 을 리그 어트리뷰트에 연결하면 손떨림·깜빡임·불규칙한
   잡음을 키 없이 얻는다. **종류**(Value / Perlin / Simplex / Worley / Ridged)와
   **Smoothness · Offset · Min/Max** 를 한 노드에 모아 라이브로 조절하고, 결과는
   **그래프 에디터에서 그대로 보인다**(진짜 animCurve 니까). 노드는 몇 개든 만들 수 있고
   각자 설정이 다를 수 있다.
5. **Transfer** — 애니메이션을 **다른 오브젝트로** 옮긴다.
   **Copy Key**(v01.03~): **Base → Target** 으로 시간 범위 키를 복사하고 축별로 값을
   **반전(Reverse)** 한다(`cmds.pasteKey` 붙여넣기 모드 선택). **1 → n**(v02.06~, 기본 ON)
   을 켜면 Base 가 **하나일 때** 그 키가 **모든** Target 으로 간다. **Attributes**(v02.08~,
   기본 모두 ON)로 **Translate / Rotate / Scale × X/Y/Z 9축** 중 복사할 채널만 골라낼 수 있고,
   그 아래 **Custom Channels**(v02.12~)로 `ikBlend` · 페이셜 슬라이더 같은 **사용자 어트리뷰트**를
   **9축과 함께** 골라 복사한다(`List Attributes` 가 Base 의 채널박스 채널을 나열).
   **Layer**(v02.13~): 리스트업한 오브젝트의 키를 **한 애니메이션 레이어에서 다른
   레이어로** 복사(Copy)하거나 옮긴다(Cut). 마야의 Ctrl+C / Ctrl+V 는 붙여넣기가 **지금
   선택된 레이어**로 가 버려서 오브젝트 여러 개의 레이어 간 복사가 온전히 되지 않는다.
   **From / To 레이어를 명시**하고, 옮길 채널을 **9축 체크박스 + Custom Channels**(소스
   레이어에 키가 있는 채널만 나열) 또는 **All Keyed Channels** 로 정한다. 시간 구간은
   선택 사항(기본 = 그 커브의 모든 키)이다. **Move 는 v02.28 부터 월드 위치·회전을 보존**한다
   (`Keep Result`, §5.6 Layer).
   **Mirror Key**(v01.04~): 한쪽 컨트롤러의 키를 **반대쪽 컨트롤러로 좌우 미러**한다(언리얼
   *Mirror Data Table* 과 동일한 결과). 좌/우 토큰(`_l/_r` 등, **JSON 으로 확장 가능**)으로 자동
   페어링하거나 수동 리스트로 짝짓는다. **소스/타겟의 rotateOrder 가 달라도 정확**하다.
   채널은 **Translate / Rotate / Scale**(v02.16~) 중 고르며, **Scale 은 미러하지 않고 값 그대로**
   복사한다(기본 OFF).
   **Follow**(v01.11~): 좌(**Target**)/우(**Follower**) 리스트로, follower 가 target 의 **월드
   위치·회전(·스케일)** 에 맞도록 구간 키를 굽는다(컨스트레인트 노드 없이 `parentConstraint` 와
   동등한 행렬 연산, **rotateOrder 무관**). **Maintain Offset**(v01.15) 으로 start 프레임의
   상대 거리·회전 유지(**Point**(v02.23) 를 켜면 위치는 `pointConstraint` 처럼 — target 이 돌아도 공전하지 않는다),
   **1<-n**(v01.15) 으로 target 1개를 **모든 follower 가 추종**, **blend(0~1)**
   로 원본과 매치 결과를 섞으며(0=원본, 1=덮어쓰기) 선택된 **애니메이션 레이어**에 키가 들어간다.
   **Target 에는 메시 버텍스(`mesh.vtx[i]`) 같은 컴포넌트도 넣을 수 있다**(v01.41~) — 디폼되는
   메시의 정점도 프레임마다 따라간다(아래 §Follow: 컴포넌트 타겟).
6. **Bake** — 결과를 **키로 굽는다**.
   **Bake**(v01.05~): **리스트업한 컨트롤러/오브젝트**의 키를 구간 전체에 **정수 프레임 단위로**
   굽는다. 구간은 **현재 타임라인(플레이백)** 또는 **직접 입력(Custom)** 중 선택. Maya 네이티브
   `bakeResults`(C++)를 써서 **6000+프레임 × 50~100 컨트롤러** 같은 대규모도 빠르다.
   **Locator**(v02.36~, `LOC + Anim`): 리스트의 오브젝트마다 **로케이터 `<이름>_LOC`** 를 월드에 만들어 Start ~ End
   동안 그 오브젝트의 **월드 위치 · 회전**(선택 Scale)을 굽는다. 마야에서 쓰던 `_SmartLayer` 의 같은 버튼을 새로 만든 것 —
   대상은 리스트, 구간은 Start / End(`Get Current` · `Get Sel Range` · `Get Timeline`), 베이크 중 **진행 팝업(게이지)**.
   **Counter Layer**(v02.26~): `global_ctl > foot_l/r_ctl` 에서 **`global_ctl` 만 든 레이어**(예: `lyr_glo`)에
   키를 찍어 발의 **월드** 위치·회전이 바뀌었을 때, 그 레이어는 그대로 두고 발의 월드가 **그 레이어가 없을 때와
   같아지도록** 키를 찍은 **보정 additive 레이어**를 새로 만든다. 레이어를 뮤트해 `worldMatrix` 를 재고
   `setKeyframe -animLayer` 의 역산에 맡기므로 누적 모드·가중치·override·`jointOrient`·회전 순서를 다 존중한다.
   긴 구간(1000+ 프레임)은 **200 프레임 청크**로 재서 메모리가 구간 길이와 무관하다. **Hold = Stationary spans only**
   (v02.29~)는 글로벌 이동은 살리고 **발이 땅을 짚어 정지하던 구간만** 월드 고정 — 움직이는 구간이 차이를 흡수해
   최종 위치는 레이어 결과대로(발 미끄럼 제거).
   **Merge Layers**(v02.27~): 마야 **Merge Layers 를 프레임 구간 `[Start, End]` 안에서만** 수행한다 — 레이어
   `a`, `b` 가 `[0, 1000]` 에 키를 갖고 있어도 `[50, 300]` 만 `a + b => b`(기존 레이어) / `=> 새 레이어` /
   `a + Base => Base` 로 합치고 **구간 밖은 손대지 않는다.** 마야 병합의 본체인 `bakeResults -resolveWithoutLayer`
   를 그대로 쓰므로 모드·누적 모드·가중치·다른 레이어의 가림을 마야가 풀고, 소스의 구간 안 기여는 이 툴이 중화한다.
   정수 프레임의 월드 움직임은 **전후가 완전히 같다**(1e-15).
7. **View** — **보기**를 돕는다(씬을 바꾸지 않는 유일한 카테고리).
   **Layers**(v02.31~): 씬의 애니메이션 레이어 목록. 행을 고르면 그 레이어가 **선택 / 활성**되어 그래프 에디터가
   그 레이어의 커브를 보이고, Mute / Solo / Lock 을 체크로 켜고 끈다. Curve > Filters 처럼 **Expand** 로 별도 창.
   **Graph Focus**(v01.25~): 컨트롤러를 선택하면 그 컨트롤러의 **전체 키 구간**(예: 0~6000f)을
   다 보여주는 대신, **현재 프레임 기준 ± margin 프레임**만 그래프 에디터에 확대해서 보여준다
   (예: 현재 500f, margin 30 → `470f~530f`). **Auto-Focus 토글**을 켜면 **컨트롤러(오브젝트)를
   새로 선택할 때만** 자동으로 프레이밍하고(v01.30~), margin 값은 **스핀박스로 사용자가 지정**한다.
   애니메이션 레이어가 있으면 **`Layer curves`**(v02.25~)로 선택/활성 레이어의 커브만 보이고 그 범위에 맞춘다.
   **`Range`**(v02.66~, 기본 `Current frame +/- margin` — v02.68~): 가로 구간 겸 세로 값 계산 구간. `Playback range` 를 고르면
   **타임 슬라이더의 재생 구간**(playbackOptions min/max)으로 — 예) 애니메이션 구간 0~100 · 재생 구간 10~20 → `10f~20f` 만
   보이고 그 값에 맞춘다.
8. **Hot Key** (v02.19~) — 툴이 **열려 있는 동안만** 거는 키보드 단축키. 창을 닫으면 원래 바인딩으로 돌아간다.
   **Main**: **Hold**(옛 Timing > Hold — 그래프 에디터에서 고른 키 구간을 평평하게, `Shift+A`.
   v02.39~ 옵션 **Layer Blend Key** — Shift+A 가 고른 레이어에 (현재 − N) 레이어 값 키 + 현재 프레임 Pose Key 키도 찍는다) +
   **Manipulator Space**(`Tab` 또는 버튼으로 Move / Rotate / Scale 매니퓰레이터 공간을 **Object ↔ World** 토글) +
   **Animation Layers**(v02.35~, `Delete BaseAnimation` — MEL `delete BaseAnimation;` 과 같은 결과, 단축키 없이 버튼만).

하위 탭이나 상위 탭을 바꾸면 **창 크기가 지금 보이는 페이지에 맞춰 자동 조정**된다.

> **V02 v02.18 — Timing > Move: `Offset` 기본값 1**: 창을 열면 Offset 칸에 `1` 이 들어 있다
> (예전엔 비어 있어 `Enter Offset.` 경고부터 났다). 선택 키를 한 프레임씩 미는 용도에 맞췄다.

> **V02 v02.17 — Timing > Move: Start / End 를 비우면 그래프 에디터에서 고른 키만 이동**:
> 구간 방식은 한 번 옮긴 키가 `[Start, End]` 밖으로 나가면 다음 클릭에서 **더는 잡히지 않았다**.
> 이제 **Start / End 를 둘 다 비워 두고** `◀ Earlier (-)` / `Later (+) ▶` 를 누르면 그래프 에디터에서
> **선택한 키만** Offset 만큼 옮긴다. 키 선택이 이동을 따라가므로 **몇 번이든 계속 밀린다**.
> 오브젝트 선택 · 채널박스 선택은 보지 않는다(선택한 키가 대상·채널을 다 정한다). 선택 안 된 이웃 키는
> **넘어갈 수 있다**(`option="over"`). 단 **도착 프레임에 선택 안 된 키가 이미 있는 커브는 통째로
> 건너뛰고** `[WARN]` 로 이름을 알린다 — 마야는 그 경우 거부하지 않고 키를 `19.9999f` 처럼 바로 앞에
> 밀어 넣기 때문이다(mayapy 로 확인). Start / End 중 하나만 채우면 예전처럼 `Enter Start / End.` 경고.
> 검증(mayapy 2024): 여러 커브의 선택 키 반복 이동(+3 두 번), 이웃 키 넘기, 겹침 커브만 건너뜀,
> Ctrl+Z 한 번으로 전부 복원, 선택 키 없음 경고.

> **V02 v02.16 — Transfer > Mirror Key: `Scale` 채널 추가(값 그대로 복사)**:
> `Channels` 에 **Scale** 체크박스를 뒀다(기본 OFF). 켜면 소스의 `scaleX/Y/Z` 가 타겟에
> **미러 없이, 부호도 뒤집지 않고 그대로** 들어간다 — 크기는 좌우가 같아야 하는 값이고,
> 반사 행렬을 거쳐 다시 분해하면 축 순서에 따라 **음수 스케일이나 셰어**가 섞여 들어오기
> 때문이다. 그래서 `Behavior` 를 켜든 끄든(=월드 반사 모드에서도) 스케일 경로는 하나다.
> 구간 미러(`Mirror Selected`) · 현재 프레임 미러(`Mirror Current Frame`) 둘 다 적용되고,
> 셋 다 끄면 `Enable Translate, Rotate and/or Scale.` 로 막는다. **Scale 만 켜고도 실행**된다.
> 검증(mayapy 2024) 30항목: 두 모드 모두 값이 소수점까지 일치, **음수 스케일도 그대로**,
> 스위치를 끄면 스케일 키가 전혀 안 생김, 스케일만 켠 실행, 스케일만 애니된 소스도
> `Source keys` 가 시점을 잡음, Bake 모드, 잠긴 스케일 채널 건너뜀, 현재 프레임의
> per-channel 키잉 규칙(커브 있으면 키 · 없으면 포즈만), 센터 self-mirror, undo 한 스텝,
> 오프스크린 Qt 배선(창 최소 폭 586 그대로).
>
> **V02 v02.13 — Transfer > Layer: 애니메이션 레이어 사이 키 복사 · 잘라내기**:
> 마야에서 여러 컨트롤러의 키를 **레이어 A → 레이어 B** 로 옮기는 방법이 사실상 없다.
> Ctrl+C / Ctrl+V 는 붙여넣기가 **지금 선택된 레이어**로 가 버리고, 오브젝트가 여러 개면
> 어떤 채널이 어디로 갔는지도 확인할 수 없다. 그래서 **From / To 를 명시하는** 탭을 뒀다.
>
> 구현이 기대는 사실은 mayapy(2024)로 확인했다. ① `copyKey(plug, animLayer=L)` /
> `pasteKey(plug, animLayer=L)` 는 **레이어를 지정한 복사·붙여넣기가 되고**, 붙여넣기는
> 클립보드의 **원래 시간**에 들어가며 **대상 레이어에 커브가 없으면 만들어 준다**.
> ② 단 대상이 `BaseAnimation` 이 아닌데 그 plug 가 **레이어 멤버가 아니면**
> `RuntimeError: Nothing to paste to` 로 실패하므로 `animLayer(L, e=True, attribute=plug)`
> 로 먼저 넣어 줘야 한다(BaseAnimation 은 멤버가 아니어도 그냥 붙는다).
> ③ **`cutKey` 에는 `animLayer` 플래그가 없다** — 그래서 잘라내기는 소스 **커브 노드**를
> 찾아 거기서 지운다. ④ `findCurveForPlug` 는 **어느 레이어에도 안 든 오브젝트**에
> 대해서는 `BaseAnimation` 을 물어도 `None` 을 주므로, 그때는 plug 직결 애님 커브가 곧
> base 커브다.
>
> **값은 커브 그대로 옮긴다** — 레이어 기여분을 다시 계산하지 않는다. 즉 Base(절대값)
> → additive 레이어처럼 성격이 다른 레이어로 옮기면 **최종 결과는 달라진다**(그 값의
> 커브가 그 레이어에 생기는 것뿐이다). 마야 복사/붙여넣기와 같은 규칙이며, 최종 포즈를
> 유지한 채 레이어를 바꾸고 싶으면 `Bake` 탭을 쓴다.
> 변경: `app/core/layer_key_manager.py`(신규) · `app/ui/main_window.py`
> (`_build_layer_key_tab` + `on_lk_*` 핸들러) · `app/core/__init__.py`.
>
> **V02 v02.12 — Copy Key: 커스텀(채널박스) 어트리뷰트도 복사**:
> `Transfer > Copy Key` 가 **위치·회전·스케일만** 복사하는 것 같다는 제보를 받고 짚어 보니,
> 원인은 v02.08 에서 넣은 **Attributes 9축 체크박스**였다. 9축이 **전부 켜져 있을 때만**
> `cmds.copyKey` 에 `attribute` 필터를 **아예 걸지 않아** `ikBlend` · 페이셜 슬라이더 같은
> 커스텀 채널까지 통째로 따라왔고, **하나라도 체크를 풀면** 필터가 `translateX ... scaleZ`
> 9개로 좁혀져 **커스텀 채널이 조용히 빠졌다.** 즉 "회전 + `ikBlend`" 처럼 **TRS 일부와
> 커스텀을 함께** 고를 방법이 아예 없었다.
>
> **Attributes 그룹 안에 `Custom Channels` 목록을 붙였다.** `List Attributes` 를 누르면
> Base 오브젝트들의 **채널박스에 노출된 키 가능 채널**(9축 제외 — `visibility` 와 사용자 정의
> 어트리뷰트)을 합집합으로 나열하고, 거기서 고른 채널이 **체크된 9축과 합쳐져** 복사 대상이
> 된다. 공용 Filter 위젯으로 검색하고 `Select All` / `Clear` 로 한 번에 다룬다. 채널 판정은
> Fill Keys 와 **같은 규칙**(`listAttr(keyable, visible, unlocked)`)이라 툴 안에서 "채널박스에서
> 키 찍을 수 있는 것" 의 뜻이 하나로 통한다. **아무것도 안 고르면 예전과 완전히 같다** —
> 9축 전부 + 커스텀 미선택이면 필터 없는 옛 경로로 그대로 간다.
>
> **붙여넣기는 채널(plug) 단위로 돌린다.** 노드 단위로 `pasteKey(attribute=[...])` 를 쓰는 게
> 짧지만, 마야가 클립보드 커브를 **이름이 아니라 순서로** 맞춰 버린다 — 클립보드에 `myFloat`
> 커브 하나만 있는데 `attribute=["translateY", "myFloat"]` 을 주면 그 커브가 **`translateY` 에
> 들어간다**(mayapy 2024 확인). 키가 없는 채널이 목록에 섞이는 건 흔한 일이라 이 뒤섞임은
> 실제로 터진다. 채널 하나씩 `copyKey`/`pasteKey` 하면 그 일이 없고, **일부 채널이 없거나
> 잠겨 있어도 나머지는 그대로 붙는다**(로그에 `No key in range` / `Channel missing or locked`
> 로 따로 적는다 — 이름이 8개를 넘으면 나머지는 개수로만). Reverse 도 **실제로 붙여넣은
> 채널에만** 걸리므로, 복사하지 않은 축에 타깃이 원래 갖고 있던 키가 뒤집히지 않는다.
> 변경: `app/core/copykey_manager.py`(`list_custom_attrs()` · `resolve_attrs(custom_attrs)` ·
> plug 단위 `_copy_pair_attrs()` · `_apply_reverse()` · `_brief()`),
> `app/ui/main_window.py`(Custom Channels 목록 + `on_copy_list_custom_attrs()`).
> 검증(mayapy 2024): 채널 나열 규칙 10 · `resolve_attrs` 8 · 기본 경로 회귀 6 · 부분 축+커스텀 6 ·
> 커스텀만 2 · 순서 뒤섞임 방지 3 · 없는/잠긴 채널 3 · Reverse 범위 3 · 1->n 2 · 경고 2 ·
> undo 2 · 구 시그니처 1 = **48항목**. UI 스모크(창 생성 → 목록 → 필터 → 버튼 클릭) **14항목**
> 별도 통과.
>
> **V02 v02.11 — Noise: Loop Length 를 자유 입력으로**:
> `Create > Noise` 의 Loop Length 가 `200 / 500 / 1000 / 2000` **미리 정해진 값 4개**뿐이라
> 원하는 길이를 쓸 수 없었다. **콤보를 스핀박스로 바꿔 프레임 수를 직접 입력**하게 했다.
> 옆에 **씬 fps 기준 초**가 함께 표시된다(fps 는 `currentUnit` 이 주는 "film"/"ntsc" 같은
> **이름**이 아니라 실제 1프레임 길이에서 구한다 — 이름을 표로 매핑하면 23.976 같은 커스텀
> 타임 유닛에서 틀린다).
>
> **범위는 2 ~ 10000.** 상한은 감으로 정하지 않고 재서 정했다 — 비용이 길이에 선형으로 붙고,
> 슬라이더 1틱이 `1000f 3.6ms(279fps) / 2000f 6.1ms(164fps) / 5000f 15.5ms(64fps) /
> 10000f 30.1ms(33fps) / 20000f 64.3ms(16fps)` 라 **10000 이 슬라이더가 아직 따라오는 마지막
> 지점**이다(그 위는 눈에 띄게 끊긴다). 30fps 기준 5.5분이라 어떤 샷보다도 길다.
> 하한 2 는 1프레임짜리로는 파형을 만들 수 없어서다.
>
> **길이만 미리보기 경로를 타지 않는다.** 다른 값들과 달리 길이가 바뀌면 **키 개수가 달라져
> 커브를 새로 만들어야** 하는데, 미리보기는 **undo 를 끈 채** 돌기 때문에 그 경로로 커브를
> 지웠다 만들면 **되돌릴 수 없는 변경**이 남는다. 그래서 `NoiseSession.preview()` 가
> `PREVIEW_KEYS`(smoothness/offset/min/max) 밖의 항목을 **조용히 무시**하도록 하고
> (호출측은 위젯 값을 통째로 넘긴다), 길이는 확정 경로로만 간다. 화살표 연타나 타이핑으로
> undo 항목이 우수수 쌓이지 않게 슬라이더와 같은 디바운스를 태웠고, Enter/포커스 이동은 즉시 확정한다.
>
> **함께 고친 것**: `create()` 가 길이를 `addAttr` 의 `defaultValue` 로 곧장 넣느라
> **클램프를 건너뛰고 있었다.** 생성기는 제 몫을 자르므로 `length=50000` 으로 만들면
> **어트리뷰트는 50000 인데 커브는 10001키** 인 어긋난 노드가 생겼다. 이제 `create()` 도 자른다.
> 씬에서 `loopLength` 를 직접 고치거나 옛 파일을 여는 경우를 위해 **코어(`clamp_length`)에서도
> 한 번 더** 자른다.
>
> 변경: `app/core/noise_generator.py`(`MIN/MAX_LOOP_LENGTH` · `clamp_length()`, `LOOP_LENGTHS` 제거),
> `app/core/noise_node_manager.py`(`create` 클램프 · `preview` 필터 · `scene_fps`/`frames_to_seconds`),
> `app/ui/main_window.py`(스핀박스 + 초 라벨 + 디바운스 확정).
> 검증(mayapy 2024) **34항목**: 클램프(정상/하한/상한/쓰레기 입력) · 임의 길이 6종(3·47·313·777·
> 1234·4001)이 전부 심리스 · 범위 밖 입력이 잘림 · 씬에서 직접 고친 값도 안전 ·
> **미리보기가 길이를 안 건드림** · 확정은 되고 undo 1회로 커브까지 복귀 · UI 배선(범위·디바운스·
> 초 라벨·재선택 유지·Reset). 기존 Noise 회귀 64항목도 그대로 통과.
>
> **V02 v02.10 — Noise: 리스트에서 고른 노드를 씬에서도 선택**:
> `Create > Noise` 의 노드 리스트에서 행을 클릭해도 **씬 선택이 그대로였다.** 노드가 둘 이상일 때
> 어느 것을 편집 중인지 씬에서 확인하려면 매번 `Select` 버튼을 눌러야 했다.
> 이제 행을 고르면 **씬에서도 그 노드가 선택된다**(다중 선택도 그대로 따라간다).
> 이 툴의 공용 TSL 위젯이 이미 그렇게 동작하므로, 리스트를 다루는 감각이 일관된다.
> **`Refresh` 나 노드 생성처럼 프로그램이 리스트를 다시 채울 때는 선택을 건드리지 않는다** —
> 작업 중이던 씬 선택을 말없이 빼앗지 않기 위해서다(그래서 `Select` 버튼도 남겨 두었다).
> `app/ui/main_window.py` 의 `_noise_selection_changed` 만 변경.
> 검증(mayapy 2024) 7항목: 행 클릭 선택 · 행 이동 추종 · 다중 선택 · **Refresh 가 선택을 안 뺏음** ·
> 노드 삭제 후에도 동작 · 설정 편집 정상. 기존 Noise 회귀 64항목도 그대로 통과.
>
> **V02 v02.09 — `Create > Noise`: 결정론적 · 심리스 노이즈 노드 (상위 탭 신설)**:
> 상위 탭 **Create** 를 더하고 그 아래 **Noise** 하위 탭을 만들었다. 프레임이 흐르면
> 실수 노이즈를 내보내는 `output` 을 가진 노드를 만들고, 종류·Smoothness·Offset·Min/Max 를
> **한 노드에 모아** 라이브로 조절한다. 노드는 몇 개든 만들 수 있고 각자 설정이 다를 수 있다.
> 설계서: [Create > Noise 탭 계획서](plans/A00110_animTool_V02_noise_tab_plan.md).
>
> **설계를 지배한 것은 "그래프 에디터에서 보이게" 라는 요구 하나다.** 마야 그래프 에디터는
> **`animCurve` 노드만 그린다.** 표현식이나 유틸리티 노드, 커스텀 플러그인 노드(`MPxNode`)로
> 계산하면 채널은 보여도 **곡선이 없다** — 가장 먼저 떠오르는 설계가 요구의 절반을 못 지키는 셈이다.
> 그래서 **animCurve 를 노이즈로 채우고, 설정이 바뀌면 즉시 다시 채우는** 방식을 택했다.
> 성립 조건은 "다시 채우는 게 충분히 빠른가" 하나였고, 실측 결과 **슬라이더 1틱 3.4ms(약 295fps)** 로
> 문제가 없었다. 타협이 아니라 **가장 좋은 답**이다 — 재생 중 평가 비용이 0이고(커브 조회),
> 플러그인 배포가 필요 없으며, 애니메이터가 결과 커브를 직접 손볼 수도 있다.
>
> **Smoothness 는 스펙트럼 지수 β** 로 구현했다. 옥타브를 `(2^o)^(-β)` 로 가중합하므로
> β>0 은 부드럽고 β<0 은 거칠다 — 노이즈의 '색'(white 0 / pink +1 / brown +2 / blue −1)과 같은
> 정의라 "프레임 간 미분값" 이라는 요구와 정확히 대응한다(실측 평균 절대 프레임 변화량:
> β −2→0.490 / −1→0.390 / 0→0.166 / +1→0.011 / +2→0.005, 단조 감소).
> **기저(종류)와 스펙트럼(Smoothness)이 직교**해서 종류를 추가해도 Smoothness 코드는 그대로다.
>
> **LUT 파일은 두지 않았다.** 요청은 "더 빠르면 그렇게" 였는데 재어 보니 아니었다 — 옥타브
> 뱅크 생성이 **5ms 짜리 1회성**이라 86KB 를 디스크에서 읽어 파싱하는 것보다 빠르거나 비슷하고,
> 파일을 두면 배포·경로·버전 관리 부담만 생긴다. 대신 결정론은 **자체 정수 해시**로 보장한다
> (`random` 은 파이썬 구현에 따라 달라질 여지가 있어 쓰지 않는다). 뱅크는 `(종류, 시드, 길이)` 로
> 메모리 캐시해, 슬라이더를 흔드는 동안에는 β 가중치만 바뀐다.
>
> **실측으로 잡은 함정 3개** (전부 계획 단계에서 mayapy 로 미리 때려본 것들이다):
> 1. **`cutKey(clear=True)` 는 animCurve 노드를 지운다.** 키가 0개가 된 커브를 마야가 노드째로
>    지워버려 `output` 연결이 끊긴다. "지우고 다시 채우자" 는 **첫 슬라이더 조작에서 노드를 깨뜨린다.**
> 2. **cycle 주기는 `마지막키 − 첫키`** 다. 1000프레임 루프에 키를 1000개 깔면 주기가 999가 돼
>    **한 바퀴마다 1프레임씩 밀린다** — 눈에 잘 안 띄어 더 나쁜 종류의 버그다. **키 1001개**에
>    `value[L] == value[0]` 이어야 `f=5 ≡ f=1005 ≡ f=-995` 가 소수점 9자리까지 맞는다.
> 3. **`MFnAnimCurve.setValue()` 는 undo 를 남기지 않는다**(MAnimCurveChange 없이 부르면).
>    파이썬에서는 그걸 마야 undo 큐에 걸 방법이 없다(MPxCommand 플러그인 필요). 그래서
>    **미리보기는 setValue(2ms, undo 미기록), 확정은 `delete`+`createNode`+`connectAttr`** 로 나눠
>    둘 다 제 역할을 하게 했다. 덕분에 **드래그 한 번 = Ctrl+Z 한 번**이 성립한다.
>
> 그 밖: **탄젠트는 linear** 여야 한다(spline/auto 는 키 사이에서 튀어 사용자가 지정한 Min/Max 를
> 넘어간다 — 서브프레임 800점으로 확인), 최저 옥타브는 1셀이 아니라 **2셀**이어야 한다
> (1셀은 보간해도 상수라 Smoothness 를 올리면 노이즈가 통째로 사라진다), 각도 채널에 연결하면
> 마야가 `unitConversion` 을 끼워 넣으므로 **대상 목록은 그걸 통과해서** 보여줘야 한다
> (값은 도(degree) 단위로 그대로 들어간다).
>
> **`Key > Delete All` 이 노이즈 노드를 건너뛰게** 막아 두었다 — 이 노드의 '키' 는 애니메이션이
> 아니라 **노이즈 그 자체**라, 거기서 지우면 커브가 날아가고 연결까지 끊긴다.
>
> 신규: `app/core/noise_generator.py`(DCC 비의존), `app/core/noise_node_manager.py`(+`NoiseSession`).
> 변경: `app/ui/main_window.py`(`CREATE_PAGES` · `_build_noise_tab` · Delete All 보호 · closeEvent 확정).
> 검증(mayapy 2024) **64항목 전수 통과**: 결정론(비트 단위 동일) · 경계 집중 심리스 · Min/Max
> (뒤집힘·동일값·서브프레임) · Smoothness 단조성과 ±1000 에서의 유한성 · offset 회전·랩 ·
> 5종 파형 상이 · 노드 10개 독립성 · T1/T2 회귀 · undo 1회 복귀(키 개수가 바뀌는 경로 포함) ·
> 연결·해제·잠긴 채널 · 파일 왕복 · 성능 · UI 배선 · Delete All 보호.
>
> ⚠️ **GUI 에서 한 가지는 직접 봐야 한다** — 그래프 에디터에 실제로 **그려지는지**는 헤드리스로
> 확인할 수 없다. `keyframe`·`findKeyframe`·`copyKey`·`listAnimatable` 이 전부 정상 애니메이션
> 채널로 취급하는 것까지는 확인했지만, 그건 정황이지 증명이 아니다.
>
> **V02 v02.08 — Copy Key: 복사할 어트리뷰트 선택(Attributes 9개, 기본 모두 ON)**:
> `Transfer > Copy Key` 에 **Attributes** 그룹을 더해 **Translate / Rotate / Scale × X/Y/Z**
> 총 **9개 체크박스**로 복사할 채널을 골라낸다. 예전에는 `cmds.copyKey` 가 Base 의
> 애니메이션된 어트리뷰트를 **무조건 전부** 복사해서, 회전만 가져오고 싶어도 이동이
> 따라오는 것을 막을 수 없었다.
> **기본값(9개 모두 ON)은 예전과 완전히 같다** — 전부 켜져 있으면 `attribute` 필터를
> **아예 걸지 않기 때문**이다. 이게 중요한 것이, 9축을 일일이 넘기는 식으로 만들었다면
> `ikBlend` · 페이셜 슬라이더 같은 **커스텀 어트리뷰트의 키가 조용히 빠졌을** 것이다.
> 하나라도 체크를 풀었을 때만 `cmds.copyKey(attribute=[...])` 로 좌혀진다.
> 결들머로 **Reverse 는 복사한 축에만** 적용된다(복사도 안 한 축의 타깃 기존 키를
> 뒤집어 버리던 경우를 막는다), 고른 어트리뷰트에 Base 키가 없어 클립보드가 비면
> 예외로 흘리지 않고 **skipped 로 세서 로그에 적는다**. 로그에 복사한 어트리뷰트
> (`all attrs` 또는 이름 목록)도 함께 찍는다.
> 변경: `app/core/copykey_manager.py`(`COPY_ATTRS` · `resolve_attrs()` · `attr_flags` 인자),
> `app/ui/main_window.py`(Attributes 그룹). 검증(mayapy 2024): 전체 체크 시 커스텀 어트리뷰트까지
> 복사, 일부만 체크 시 나머지 채널 무변, 복사 안 한 축은 Reverse 에서 제외, 키 없는
> 축만 고르면 skipped, 아무것도 안 고르면 경고, 인자 생략 시 기존 동작 유지 — 6항목.
>
> **V02 v02.07 — [Fix] Stagger: 확정한 offset 이 리스트를 다시 담으면 사라지던 문제**:
> 슬라이더로 `Value per Item` (또는 `Offset per Item`) 을 준 뒤, 다른 오브젝트를 골라
> **List Selected Objects** 를 누르면 **방금 준 offset 이 통째로 원위치로 돌아갔다.**
> 원인은 리스트 모델 변경 훅 `_stagger_invalidate` 가 세션을 버리기 전에 `restore()` 를
> 불러 키를 offset 0 으로 되돌린 것이다. `restore()` 는 시간·값을 **함께** 0 으로 돌리므로
> **두 슬라이더 모두 같은 증상**이었다(진단 결과 `Offset per Item` 도 동일). 구간(Start/End)
> 을 고쳐도 같은 일이 벌어졌다.
> **수정**: 슬라이더에서 손을 떼는 순간 값은 이미 undo 큐에 기록된 **확정 결과**이므로,
> 리스트·구간이 바뀌어도 **씬은 건드리지 않고 세션만 닫는다**. 아직 기록되지 않은 미리보기가
> 남아 있으면 닫기 전에 `settle()` 로 확정해, 씬에 남는 변경이 **Ctrl+Z 로 되돌릴 수 없는
> 상태로 남지 않게** 했다. 슬라이더는 0 에서 다시 시작하고 다음 조작은 남은 offset **위에
> 쌓인다**. 되돌리려면 **Reset** 이나 **Ctrl+Z**(둘 다 그대로 동작).
> 덤으로 `closeEvent` 의 `session.settle(self.sb_stagger.value())` 가 **값 인자를 빼먹어**,
> 창을 닫을 때 기록되지 않은 `Value per Item` 미리보기가 조용히 되돌아가던 것도 고쳤다
> (`settle` 이 빠진 인자를 `settled_value` 로 채우기 때문). `app/ui/main_window.py` 만 변경.
> 검증(mayapy 2024) 17항목: 두 슬라이더 각각 리스트 교체 후 유지, 둘 동시 유지, 구간 변경 후
> 유지, 슬라이더 0 복귀 + 두 번째 조작이 위에 쌓임, Reset·Ctrl+Z 유지, 미기록 미리보기가
> 리스트 교체·창 닫기에서 확정되고 undo 큐에도 들어가는지.
>
> **V02 v02.06 — Copy Key: `1 -> n` 옵션(기본 ON)**: `Transfer > Copy Key` 에 체크박스를
> 하나 더했다. Base 에 오브젝트가 **정확히 하나**면 그 키를 **Target 전부**에 복사한다.
> 예전에는 `Base[i] → Target[i]` 뿐이라 Base 가 1개면 **Target 첫 항목 하나만** 받고 나머지는
> 조용히 남았다(개수 불일치 경고만 떴다) — 컨트롤러 하나의 애니메이션을 여러 개에 뿌리는
> 흔한 작업이 한 번에 안 됐다.
> **켜져 있어도 Base 가 2개 이상이면 평소대로 `n→n`** 이라 늘 켜 둬도 기존 작업이 달라지지
> 않는다(그래서 기본 ON). Follow 탭의 `1<-n` 은 개수가 안 맞으면 **에러**를 내지만, 여기는
> **조용히 폴백**하는 것이 요구 사항이라 동작이 다르다. 로그에 `1->n` / `n->n` 중 무엇으로
> 처리했는지 찍고, 개수 불일치 경고는 **`n→n` 일 때만** 띄운다(1→n 은 개수가 달라도 정상).
> `copykey_manager.copy_keys(..., one_to_many=True)` + `app/ui/main_window.py`.
> 검증(mayapy 2024) 38항목(코어 30 + UI 8): 1→n 로 전 타깃이 같은 키를 받는지, 옵션 OFF 면 옛 동작 그대로,
> Base 3개면 켜져 있어도 인덱스 매칭, Reverse 축이 1→n 에서도 먹는지, **undo 한 번에 전 타깃
> 복귀**, 빈 리스트·잘못된 paste option 가드 유지.
>
> **V02 v02.05 — Stagger 가 값(value)도 계단식으로**: `Timing > Stagger` 에 `Value per Item`
> 을 더했다. 시간 offset 과 **정확히 같은 배수 규칙**(리스트 순서 × 값)이라 0번은 제자리,
> 1번 +1배, 2번 +2배로 키 값이 올라간다. 시간과 **독립**이라 한쪽만 써도 된다(값만 계단식).
> 누적되지 않고(왕복해도 원본 기준 재계산) 조작이 멎으면 시간과 함께 **undo 한 항목**으로
> 기록되며, Reset 은 둘 다 되돌린다. 시간·값을 **한 번의 `keyframe` 호출**로 옮긴다 —
> 나눠 부르면 첫 호출이 키를 옮겨 두 번째 호출의 시간 구간이 어긋난다.
> 검증(mayapy) 17항목: 값만/시간+값 동시, 배수 규칙, 비누적, undo 한 번, Reset, 여러 채널, UI 경로.
>
> **V02 v02.04 — Expand 를 공용 위젯으로**: v02.03 에서 이 툴 안에 만들었던 확장 창 코드를
> `Framework/qt/MOD_expand_qt_v01.py` 로 올렸다(`JUN_mod_expand_qt_v01`). 다른 툴도 세 줄로
> 같은 기능을 붙일 수 있다. 툴에서는 창 클래스·상태 변수·`closeEvent` 정리 코드가 사라지고,
> 공용 위젯이 **툴 창의 Close 를 스스로 감시해** 자동으로 접는다. 동작은 v02.03 과 동일하다
> (검증 23항목 그대로 통과 + 위젯 단독 28항목).
>
> **V02 v02.03 — Curve Filters `Expand` (별도 창)**: `Curve > Filters` 를 독립 창으로 띄운다.
> 그래프 에디터를 크게 놓고 필터를 옆에 두는 배치가 가능하다. `A00290_BSTool` 의 Shape Editor
> Expand 와 같은 방식으로, **위젯을 복제하지 않고 통째로 옮긴다** — 슬라이더·세션·undo 규칙이
> 그대로 살아 있고 두 벌을 동기화할 일이 없다. 창을 닫으면 탭의 원래 자리(원래 순서)로 돌아오고,
> 본 창을 닫으면 확장 창도 함께 닫힌다. 검증(mayapy) 23항목: 이동(복제 아님) 확인, 확장 상태에서
> 필터·슬라이더 settle·undo 동작, 중복 생성 없음, 닫으면 제자리 복귀, 본 창 닫힘 시 정리.
>
> **V02 v02.02 — `Fill Keys from Selection` 원버튼**: `Key > Fill Keys` 에 실행 버튼을 두 개로
> 나눴다(`Curve > Euler` 와 같은 구성). 새 버튼은 **그래프 에디터에서 고른 키**만으로 대상
> 오브젝트 · 채널 · 구간을 모두 정한다 — 커브가 구동하는 플러그를 역추적해 오브젝트/채널을 얻고
> (애님 레이어가 껴 있으면 `animBlendNode` 를 건너뛴다), 고른 키의 첫/마지막 프레임이 구간이 된다.
> 리스트업 네 단계가 사라진다. 감지 결과는 위젯에 되채워 눈으로 확인되고, **고른 키가 없으면
> 실행하지 않는다**(전 구간을 조용히 찍는 쪽이 위험하다). 기존 `Fill Keys in Range` 는 그대로다.
> 검증(mayapy) 21항목: 대상/채널/구간 감지, 고르지 않은 채널·오브젝트·구간 불변, 위젯 되채우기,
> undo 한 스텝, 여러 오브젝트 × 여러 채널, 미선택 시 실행 거부, 기존 버튼 회귀.
>
> **V02 v02.01 — Curve Filters 이식 (Smooth / Intensity / Interp)**: SmartLayer 의 Curve
> Filters 와 같은 세 필터를 **직접 구현**해 `Curve` 탭에 더했다(원본 코드는 보지 않았다 —
> 컴파일 배포본이고 라이선스가 금지한다. 화면의 파라미터 구성만 참고).
> - **대상**: **그래프 에디터에서 고른 키**가 1순위, 없으면 타임 슬라이더 구간 + 씬 선택
>   (채널박스 선택이 있으면 그 채널만). 리스트업 단계가 없다. 아무것도 안 골랐으면 **실행하지
>   않고 경고**만. 고르지 않은 키 불변, 키 **시점**도 불변(값만 바뀐다).
> - **UI**: 세 필터를 `Filters` 한 화면에 접이식 섹션으로(원본 구성과 같음, `ref/ref_01.png`).
> - **조작**: 가운데가 0 인 양방향 슬라이더. 드래그 중 undo 기록 없이 **원본에서 매번 재계산**,
>   놓으면 **undo 한 항목**으로 확정하고 슬라이더는 0 으로 복귀(→ 한 번 더 밀면 한 번 더 적용).
>   퀵 버튼(-100/-50/50/100, 이징 4종)은 한 클릭 = 한 undo.
> - **보존**: 키를 재생성하지 않고 `keyframe -e -valueChange` 로 값만 바꿔 **탄젠트·인피니티·
>   애님 레이어 소속이 그대로**다.
> - **Use Quaternions**(기본 ON): 회전 3축을 한 묶음으로 필터링하고, 오일러로 되돌릴 때 원래 값에
>   가장 가까운 해를 골라 **±360 점프가 없다**. 축별 키 시간이 다르면 그 오브젝트만 채널별로 폴백.
> - 검증(mayapy) 63항목: 코어 41(양 끝 고정·누적 없음·평균 유지·이징 항등·탄젠트 보존·
>   undo 한 스텝·쿼터니언 점프 없음·폴백), 선택 기반 UI 22.
>
> **V02 v02.00 — 탭 재분류(기능 변경 없음)**: 상위 탭을 전부 **카테고리**로 통일했다 —
> **Key / Timing / Curve / Transfer / Bake / View**. V01 에서는 `Key Edit` 만 하위 탭 8개를 가진
> 카테고리이고 나머지 5개(Copy Key / Mirror Key / Bake / Follow / Graph Focus)는 기능 하나짜리
> 상위 탭이라, 새 기능이 전부 `Key Edit` 로 들어가 비대해지고(Euler·Pose Key 가 실제로 그렇게
> 내려왔다) 정작 같은 개념인 Copy/Mirror/Follow 는 흩어져 있었다. 분류 기준은 **"사용자가 무엇을
> 바꾸려 하는가"** 하나다(키의 존재 / 키의 시점 / 커브의 값 / 오브젝트 간 이동 / 굽기 / 보기).
> **기능·단축키·위젯은 그대로**이고 자리만 옮겼다 — 옛↔새 위치 대응은 §5 표 참고.
> 페이지 빌더는 손대지 않았고(이미 전부 `JUN_mod_fit_tab_page_v01` 반환), 바뀐 것은 분류 표와
> 상위 탭 구성뿐이다. 검증: 재분류 전후 **위젯 속성 109/110 보존**(사라진 것은 옛 하위 탭 컨테이너
> `key_edit_tabs` 뿐), 기능 13개 전부 존재, 대표 동작 실행 결과 동일 — headless 20항목.
>
> **아래는 V01 에서 물려받은 이력이다.**
>
> **v01.41 — Follow 탭: Target 에 메시 버텍스(컴포넌트)를 넣어도 동작**: 예전에는 Target 에
> `mesh.vtx[5]` 를 넣으면 `getAttr("mesh.vtx[5].worldMatrix[0]")` 가 **ValueError** 로 죽어
> 베이크 자체가 실패했다(오브젝트일 때와 결과가 달랐다). 이제 컴포넌트면 **위치·방향으로 월드
> 행렬을 만들어** 오브젝트와 동일하게 처리한다. **메시 버텍스**는 위치 = 정점 월드 좌표, 회전 =
> **정점 노말을 +Y 로 삼는 직교 프레임**(A00145 Match 탭과 같은 규약), 스케일 = 1. **커브 CV 등**
> 다른 컴포넌트는 위치만 컴포넌트에서 가져오고 회전/스케일은 소유 오브젝트를 따른다.
> 컴포넌트 위치는 `getAttr(time=)` 로 시점 조회가 안 되므로 **프레임을 옮겨가며 읽고**(디폼되는
> 메시의 정점도 정확히 추종) 원래 시간은 복원한다. 범위를 벗어난 인덱스(`vtx[99999]`)는
> **그 페어만 건너뛴다** — `cmds.ls` 가 조용히 마지막 정점으로 클램프하는 것을 이름 비교로 걸러낸다.
>
> **v01.38 — `Euler Filter from Selection` 원버튼**: 실제 작업은 "컨트롤러 몇 개를 고르고 그래프
> 에디터에서 문제 구간을 드래그로 선택" 으로 끝나는데, 기존 버튼은 그걸 다시 `List Selected Objects`
> + `Get Sel Range` 로 옮겨 담아야 했다. 새 버튼은 **씬 선택 = 대상**, **선택한 키의 앞/뒤 프레임 =
> 구간**으로 **두 감지를 한 번에** 해서 바로 필터한다(Anchor 체크박스는 그대로 적용). 감지한 값은
> **리스트와 Start/End 칸에도 채워 넣어**, 무엇을 어느 구간으로 처리했는지 눈으로 확인되고 이어서
> Anchor 만 바꿔 아래 버튼으로 다시 돌려볼 수 있다. **선택한 키가 없으면 실행하지 않고 경고**만
> 남긴다 — 전 구간을 조용히 처리하는 건 이 탭의 '구간 한정' 약속을 깨기 때문이다(씬 선택이 비어
> 있을 때는 리스트 항목으로 폴백). 감지는 `EulerFilterManager.selected_objects()` /
> `selected_key_range()`(= `cmds.keyframe(q=True, selected=True)` 의 min/max).
>
> **v01.37 — `Euler Filter` 탭(구간 한정 오일러 필터)**: 마야 그래프 에디터의 `Curves > Euler Filter`
> 는 선택한 컨트롤러의 **키가 찍힌 전 구간**을 한꺼번에 처리해서, **뒤집힌 한 구간만** 펴고 나머지는
> 그대로 두는 게 불가능했다. 새 탭에서 **TSL 로 대상**을, **공용 timeRange 위젯(Start/End)** 으로
> **구간**을 지정해 **그 구간 안의 회전 키만** 편다. 필터 자체는 마야 네이티브
> `cmds.filterCurve(filter="euler", startTime=, endTime=)` 를 쓴다 — Maya 2024 headless 로 **구간 밖
> 키가 바뀌지 않음**을 확인했고, `rotateOrder` 가 `xyz` 가 아니어도(예: `zxy`) 마야가 알아서 처리한다.
> **Anchor to the key before Start**(기본 ON) 는 필터 구간을 **Start 직전 키까지 넓혀** 그 키를 기준으로
> 삼는다 — 앵커 키는 값이 안 바뀌므로 "구간 밖은 그대로"를 지키면서 **앞쪽 애니메이션과 매끄럽게
> 이어진다**(이게 없으면 플립이 Start 직전에서 시작할 때 아무것도 안 고쳐진다). 필터 전/후 값 스냅샷을
> 비교해 **실제로 바뀐 키 수**를 세고, **End 경계 이음매**와 구간 밖 변경(방어 검사)을 경고로 알린다.
> 로직은 `app/core/euler_filter_manager.py` 의 `EulerFilterManager.filter_range()`.

> **v01.36 — Start/End 구간 입력 UI 를 공용 위젯으로 승격(모듈화)**: `Start [값][Get Current]  End
> [값][Get Current]  [Get Sel Range]` 묶음을 `Framework/qt/MOD_timeRange_qt_v01.py`
> (`JUN_mod_timeRange_qt`)로 승격했다 — MOD_tsl_qt 처럼 여러 툴이 공용으로 쓴다. A00110 의 6개 탭
> (Move Keys · Stagger · Copy · Mirror · Bake · Follow)이 이제 이 위젯을 쓴다. 내부 `start_edit` /
> `end_edit` 를 노출하므로 기존 `le_*_start/end` 참조(.text() 등)는 그대로 동작한다. 값은 `start()` /
> `end()` / `values()`, 설정은 `set_range()`. 툴 안의 중복 헬퍼(`_make_get_current_btn` 등 5개)는 제거.

> **v01.35 — `Get Sel Range` 버튼(선택 키 구간으로 Start/End 한 번에 채우기)**: Start/End 가 있는 모든
> 탭(Move Keys · Stagger · Copy · Mirror · Bake · Follow)에 `Get Sel Range` 버튼을 추가했다. `Get Current`
> (현재 프레임 1칸)와 달리, **지금 선택한 키프레임들 중 제일 앞/뒤 프레임**을 찾아 **Start·End 두 칸을
> 함께** 채운다(예: 어떤 커브의 6~15f 키를 선택하고 누르면 Start=6, End=15). 여러 커브에 걸쳐 선택해도
> 전체의 앞/뒤를 잡는다(`cmds.keyframe(q=True, sl=True)` 의 min/max). 선택된 키가 없으면 경고 로그.
> Bake 탭에서는 Custom range 모드에서만 활성.

> **v01.34 — Stagger Offset: 슬라이더 홈(groove) 스타일**: 슬라이더의 가로 구간(홈)이 어두운 배경에
> 묻혀 범위가 안 보이던 문제를 고쳤다(테마 qss 가 QSlider 를 스타일링하지 않음). A00290_BSTool Shape
> Editor 슬라이더처럼 홈을 직접 그린다 — 중앙 0 양방향이라 sub/add-page 를 같은 색으로 덮어 좌우 균일한
> 한 줄로만 그리고(0 은 중앙 눈금이 표시), blue_dark 테마 accent(#7f9ec8)에 맞췄다. `STAGGER_SLIDER_STYLE`.

> **v01.33 — Stagger Offset: Apply 버튼 제거(값이 곧 결과)**: "Apply Stagger Offset" 버튼을 없앴다.
> 이제 **슬라이더/스핀박스로 맞춘 값이 그대로 최종 결과**다. 값을 조절하고 손을 떼면(sliderReleased /
> 스핀박스 editingFinished / 350ms 디바운스 / 창 닫기) 그 값이 자동으로 undo 큐에 기록되므로, 따로
> 확정할 필요가 없다. settle 모델(v01.32)이 이미 값을 커밋하고 있었으므로 동작은 그대로이고 버튼만
> 사라진 것이다. Reset(원위치)은 유지.

> **v01.32 — Stagger Offset: Ctrl+Z 로 되돌아가게 + 슬라이더 추가**: v01.31 은 미리보기를 undo 큐에
> 전혀 올리지 않아, 값을 조절한 뒤 **Ctrl+Z 를 눌러도 되돌아가지 않았다**(엉뚱한 이전 작업이 취소됨).
> 이제 조작이 **멎으면**(`STAGGER_SETTLE_MS` = 350ms, 슬라이더를 놓거나 스핀박스 편집을 끝내면 즉시)
> 그때까지의 결과를 **undo 큐에 한 항목으로 기록(settle)** 한다 → **Ctrl+Z 한 번이면 조작 직전 상태**로
> 돌아간다(첫 조작이면 원위치 = **Reset 과 같은 결과**). 드래그 중에는 기록하지 않아 undo 항목이
> 쌓이지 않는다. 기록 직전 항상 **마지막 기록 상태로 되돌린 뒤** 기록하므로 Ctrl+Z 가 정확히 그 지점으로
> 온다. 사용자가 Ctrl+Z 를 눌러 씬이 세션의 가정과 어긋나면 **탐침 키로 감지해 세션을 버린다**
> (되돌리려 들지 않는다 — 그래야 키가 엉뚱한 곳으로 밀리지 않는다).
> 또 **Offset per Item 을 슬라이더 + 스핀박스**로 바꿨다(A00290_BSTool Shape Editor 패턴 — 같은 값의
> 두 얼굴, 어느 쪽을 움직이든 즉시 반영하고 반대쪽을 맞춘다). 슬라이더는 ±60f, 그보다 큰 값은 스핀박스로.

> **v01.40 — Key Edit 하위 탭 재편 + Fill Keys 추가**: 최상위였던 **Pose Key / Euler Filter** 를
> Key Edit 하위 탭으로 내리고(최상위 8→6탭), **Fill Keys** 하위 탭을 새로 추가했다.
> Fill Keys 는 고른 채널의 `[Start, End]` **모든 프레임**에 키를 채우되 **이미 있는 키는 방치**하고
> 빈 프레임만 현재 값으로 채운다(애니메이션 불변). 어트리뷰트 목록 UI 는 A00145_RigConnect 의
> Connect 탭 구성을 따랐고, 구간은 공용 `MOD_timeRange_qt_v01`, **키를 찍을 애니메이션 레이어**를
> 콤보로 고를 수 있다. 하위 탭이 8개가 되어 창 기본 폭을 520 → 620 으로 늘렸다.

> **v01.39 — Key Edit 탭을 하위 탭 5개로**: 접이식 섹션 5개(Move Keys / Graph Editor /
> Offset & Hold / Stagger Offset / Delete All Keys)를 **중첩 `QTabWidget`** 으로 바꿨다
> (A00145_RigConnect Constrain 탭과 같은 구성). 탭 하나에 기능 하나만 보이고, 라벨은 짧게 두되
> **전체 이름은 탭 툴팁**에 싣는다. **창 크기 자동 조정은 그대로** — 상위/하위 페이지를 모두
> `JUN_mod_fit_tab_page_v01` 로 두어 숨은 페이지가 sizeHint 0 을 보고하게 했다(스크롤 영역을
> 쓰지 않는 이유이기도 하다). 위젯 이름과 시그널은 그대로라 동작은 이전과 같다.

> **v01.31 — Key Edit: Stagger Offset 섹션 추가**: 리스트업한 컨트롤러들의 `[Start, End]` 구간 키를
> **리스트 순서대로 Offset 배수만큼** 밀어 순차 지연(팔로우스루·웨이브)을 만든다. 0번은 제자리, 1번은
> +1×Offset, 2번은 +2×Offset … 예) ctl_01/02/03 이 모두 0~5f 에 키가 있고 구간 0~5f, Offset 3 →
> `[0,5] / [3,8] / [6,11]`. **스핀박스로 실시간 반영**되며 값이 **누적되지 않는다**(항상 원래 위치 기준
> 재계산). 미리보기는 undo 큐에 올리지 않고, **Apply** 로 확정하면 **Ctrl+Z 한 번**에 전부 되돌아간다.
> 키 이동은 `cmds.keyframe(relative=True)` **상대 이동만** 쓰므로 커브를 재생성하지 않아
> **탄젠트·인피니티·애님 레이어가 보존**된다. `app/core/stagger_offset_manager.py` 신규.

> **v01.30 — Graph Focus: 자동 확대를 오브젝트 선택에만 엄격히 한정**: Auto-Focus 가 켜진 상태에서
> 그래프 에디터의 **키프레임을 찍었다 풀거나** undo(`z`) 를 해도 `SelectionChanged` 가 발생해 자동 확대가
> 걸리던 문제를 고쳤다. 마야의 `SelectionChanged` 는 씬 오브젝트 선택뿐 아니라 **키 선택/해제·undo** 로도
> 발생하는데, v01.27 의 "선택된 키가 있으면 건너뛰기"는 키를 **해제한** 순간(선택 키가 0개)을 막지 못했다.
> 이제 **직전에 프레이밍한 오브젝트 선택 목록을 캐시**해두고, `cmds.ls(sl=True, long=True)` 가 실제로
> **달라졌을 때만** 프레이밍한다(선택이 비면 무시). 키 선택/해제·undo 는 오브젝트 선택이 그대로라 무시되고,
> 컨트롤러를 새로 선택했을 때만 확대된다. `app/core/graph_focus_manager.py` 만 변경.

> **v01.29 — Graph Focus: 세로 여백(Value margin %)을 UI 로 조절**: v01.28 에서 여백을 아예 없앴더니
> 최댓값/최솟값이 뷰 위아래 가장자리에 딱 붙었는데, 살짝 여백을 두고 싶다는 요청에 따라 **`Value margin (%)`
> 스핀박스**(기본 10%, 0~100)를 추가했다. 세로 값 범위에 이 퍼센트만큼 위/아래 여백을 두고 프레이밍한다
> (5~10% 권장). `frame_around_current(..., value_pad_pct)` 로 전달되며, Auto-Focus·Focus Now 공통. 평평한
> 구간은 값 크기에 비례한(또는 1.0) 여백을 유지. `graph_view_manager.py` · `graph_focus_manager.py` ·
> `main_window.py` 변경.

> **v01.28 — Graph Focus: Fit value 를 여백 없이 꽉 채우도록**: 세로 값 범위에 위아래 10% 여백을
> 주던 것을 없애, 구간 내 **최댓값이 뷰 맨 위·최솟값이 맨 아래에 닿도록**(`animView` minValue/maxValue =
> vmin/vmax) 값을 최대한 크게 보여준다(값이 줄어들어 잘 안 보이던 문제 해소). 평평한 구간(min==max)만
> `animView` 가 범위를 만들 수 없어 예외로 최소 여백을 유지한다. `app/core/graph_view_manager.py` 만 변경.

> **v01.27 — Graph Focus: 키 선택 후 `f`(Frame Selection)를 존중**: Auto-Focus 가 켜진 상태에서
> 그래프 에디터의 **특정 키를 선택해 `f` 로 그 범위만 보려 하면**, 키 선택으로 발생한 `SelectionChanged`
> 의 지연 콜백이 뒤늦게 **현재 프레임으로 덮어써** 원하는 프레임(예: 300f)이 아니라 현재 프레임(400f)으로
> 튀던 문제를 고쳤다. 이제 자동 프레이밍 콜백은 **그래프 에디터에 선택된 키가 있으면 건너뛴다**
> (`cmds.keyframe(q, selected, name)` 로 감지). 컨트롤러만 새로 선택했을 땐 선택 키가 없어 정상 동작하고,
> `Focus Now`·토글 ON 같은 명시적 조작은 영향받지 않는다. `app/core/graph_focus_manager.py` 만 변경.

> **v01.26 — Graph Focus: Fit value 세로축이 항상 맞도록 수정**: 이전(v01.25)에는 세로 값 범위를
> **구간 안에 있는 키 값**만으로 구해서, 현재 프레임 ±margin 구간 **안에 키가 없으면**(멀리 떨어진
> 두 키 사이를 볼 때) 세로축을 못 맞췄다 — Focus Now 가 프레임 위치에 따라 "맞을 때/안 맞을 때"로 갈렸다.
> 이제 애니메이션 커브의 `.output` 을 **구간에 걸쳐 시간별로 평가**해(탄젠트 오버슛 포함) min/max 를 구하고
> 구간 내 키 값도 함께 반영하므로, 키 유무와 무관하게 세로축이 구간의 실제 상/하한에 맞는다. 커브가 많으면
> 커브당 샘플 수를 줄여 총 평가 횟수를 상한(4000) 이내로 유지한다. `app/core/graph_view_manager.py` 만 변경.

> **v01.25 — Graph Focus 탭 신설**: 선택 시 그래프 에디터를 현재 프레임 ± margin 구간으로 프레이밍하는
> 탭을 추가했다. **Auto-Focus 토글**(체크형 버튼)이 켜지면 `SelectionChanged` scriptJob 으로 선택 변경을
> 감시하다가, 마야 자체 프레이밍 뒤(`evalDeferred`)에 `animView` 로 `[현재-margin, 현재+margin]` 을
> 덮어쓴다. **Frame margin(±)** 스핀박스로 프레임 수를 정하고(기본 80 → v02.30 부터 30), **Fit value** 체크 시 세로(값)
> 축도 구간 내 키 값 범위에 맞춘다. **Focus Now** 버튼은 토글과 무관하게 즉시 1회 프레이밍. 창을 닫으면
> `closeEvent` 에서 scriptJob 을 정리한다. 새 매니저 `graph_view_manager.py`(프레이밍 로직) +
> `graph_focus_manager.py`(scriptJob 라이프사이클), `app/ui/main_window.py` 변경.

> **v01.24 — Always on Top(Pin) 토글 버튼 추가**: 상단 헤더 행 오른쪽에 체크형 `Pin` 버튼을 두었다.
> 켜면 이 창이 다른 마야 창들보다 **항상 위**에 유지되고(`Qt.WindowStaysOnTopHint`) 라벨이 `Pinned`
> 로 바뀐다. 다시 누르면 해제. 이 툴은 기본적으로 정상 Z-order(밑 창을 클릭하면 위로 올라옴)를 쓰므로,
> 필요할 때만 켜는 방식이다. 버튼은 고정 크기라 토글해도 위치·크기가 변하지 않는다(A00340_SelectionTool
> 과 동일 패턴). 플래그 변경 후 창이 숨는 Qt 특성을 피하려 내부에서 `show()` 를 재호출한다.
> `app/ui/main_window.py` 만 변경.

> **v01.23 — 확장된 `Get Current` 버튼이 동작하지 않던 버그 수정**: v01.22 에서 추가한 (Follow 외)
> 모든 `Get Current` 버튼이 눌러도 입력이 갱신되지 않았다. 원인은 `_make_get_current_btn` 의 슬롯이
> `lambda le=line_edit:` 로 **위치 인자 1개를 받는** 형태였던 것 — PySide 의 `clicked` 시그널이 슬롯에
> `checked`(bool) 인자를 넘기는데, 그 값이 `le` 기본값을 덮어써 `_set_current_frame(False)` 로 호출돼
> 실패했다. `lambda *_a, le=line_edit:` 로 checked 인자를 흡수해 해결. Follow 탭 버튼은 무인자 람다라
> 영향 없었다. `app/ui/main_window.py` 만 변경.

> **v01.22 — `Get Current` 버튼을 시간범위가 있는 모든 탭으로 확장**: 기존에 **Follow 탭에만** 있던
> `Get Current`(클릭 시 현재 Maya 프레임으로 Start/End 입력을 채움) 버튼을 **Key Edit(Move Keys) ·
> Copy Key · Mirror Key · Bake** 탭의 Start/End 입력 옆에도 추가했다. Bake 탭은 **Custom range 모드일 때만**
> 버튼이 활성화된다(입력 필드와 동일 토글). 구현은 공용 헬퍼 `_make_get_current_btn(line_edit)` 로 일원화하고,
> 핸들러를 `_follow_set_current_frame` → `_set_current_frame`(범용)으로 바꿨다. `app/ui/main_window.py` 만 변경.

> **v01.21 — Follow 탭: 비-베이스 레이어 베이크가 베이스와 동일한 월드 결과를 내도록 수정**: 비-베이스
> 애니메이션 레이어(특히 **additive**)에 구울 때 ① 구간 안에서 위치가 어긋나고, ② 회전이 베이스와
> 다르며, ③ **구간 밖 원본 애니메이션이 상수만큼 평행이동**하던 버그를 한 번에 고쳤다. 근본 원인은
> `setKeyframe(animLayer=L, value=V)` 가 레이어 커브에 V 를 **그대로 쓰는 게 아니라 '평가 결과 = V'
> 가 되도록 레이어 기여를 역산**한다는 점이다. 그래서 override 는 절대값 `V=F` 를 넘겨 정상이었지만,
> additive 는 **델타 `V=F−base`** 를 넘겨 평가값이 `F−base` 만큼 어긋났다(중립 0 키도 `additive=−base`
> 로 역산돼 구간 밖 오프셋으로 유지). **수정**: override/additive 구분 없이 항상 **절대 로컬값 F** 만
> 기록 → Maya 가 레이어 종류에 맞는 기여(additive 회전 합성 포함)를 자동 계산. 델타 계산·base 읽기·
> 회전 합성 캘리브레이션·base-pin 을 **모두 제거**(코드 단순화). 구간 밖은 경계(`start-1`/`end+1`)에
> **원본 절대값**을 키 → 그 프레임 레이어 기여 0, 레이어 커브 **Infinity=constant** 로 고정해 구간
> 밖에서 0 기여를 유지(원본 애니메이션이 위치 변화 없이 그대로 재생). `follow_match_manager.py` 만 변경.

> **v01.17 — 리스트업 후 창/리스트가 작아지던 문제 수정**: select 로 오브젝트를 리스트에 채운 뒤
> **탭을 전환하는 순간 창 세로가 갑자기 작아지던** 버그를 고쳤다. 원인은 `_fit_window` 가 탭 전환
> 시에도 창을 현재 탭 콘텐츠 높이로 **줄이기까지** 했기 때문(콘텐츠가 짧은 탭을 누르면 급격히 축소).
> 이제 **탭 전환은 grow_only**(필요할 때만 늘리고 줄이지 않음)로, **섹션 접기/펴기만 콘텐츠 높이로
> 축소**한다. 더불어 공유 리스트 위젯(`MOD_tsl_qt_v01`)에 **최소 높이 바닥값 100px**(명시값 없는
> 리스트), 공유 로그창에 **최대 높이 160px**(창을 다시 키울 때 로그가 빈 공간을 독식하지 않게)를
> 추가했다.

> **v02.67 — Force Refresh: 새어 나간 undo chunk 닫기**: v02.65 버튼도, Evaluation mode DG ↔ Parallel 전환도
> 증상을 못 풀었다는 제보 → EM 그래프가 아니라 **매 편집 뒤 재그리기를 끊는 세션 전역 상태**로 본다.
> 어떤 툴이 `undoInfo -openChunk` 뒤 예외로 닫기를 건너뛰면 chunk 가 열린 채 남는다(EM 모드와 무관).
> 이제 클릭 첫 단계(R0)에서 열린 chunk 를 전부 닫고(남는 닫기는 무해), undo 기록이 꺼져 있으면 다시 켠다.
> 닫힌 chunk 는 그동안의 편집을 묶은 undo 항목 하나가 된다. 로그에 `[Viewport] Undo recording: on | open undo chunk: ...` 줄.

> **v02.65 — Force Refresh (Fix Viewport): 진단 + 단계적 복구**: suspend 해제만으로는 안 풀리는
> "그래프 에디터 커브를 끌어도 뷰포트가 안 따라오고 프레임을 옮겨야 보이는" 경우(EM Parallel 평가 그래프 낡음 추정)까지 다룬다.
> 클릭 = 진단 로그 → refresh suspend · Pause 해제 → DG 컨텍스트 normal → 선택 컨트롤의 상류 커브 · 레이어 blend 노드
> `dgdirty`(선택 없으면 씬 blend 노드 전부) → EM 이 켜져 있으면 `evaluationManager -invalidate` → 캐시가 켜져 있으면 비움
> → 옆 프레임 갔다 와서 현재 프레임 재평가(`MAnimControl` - undo 큐 밖) → 강제 그리기 → 결과 로그.
> **Shift+Click = 진단만**(씬 변경 없음). 전 과정 undo 기록 끔 → 직전 편집 Ctrl+Z 그대로. 로그에 A00630 플러그인 · 노드 수도 남긴다.
> 공용 `Framework/core/maya_refresh.py` 의 `fix_viewport` / `diagnose_viewport` / `format_viewport_report`(기존 `force_refresh` 는 그대로).
> 계획서 `docs/plans/A00110_animTool_V02_viewport_live_update_plan.md`, 시험 `tests/test_fix_viewport.py`.

> **v01.16 — 뷰포트 프리즈(refresh suspend 누수) 수정 + Force Refresh 버튼**: Bake/Follow 가
> 쓰는 `cmds.refresh(suspend=True)` 는 **씬 전역 토글**이라, 복원(`suspend=False`)이 어떤 예외에도
> 반드시 실행돼야 한다. A00120_FKIK `bake()` 의 `finally` 가 임시 컨스트레인트 `cmds.delete()` 를
> `suspend=False` **보다 먼저** 실행해, delete 가 실패하면 복원이 건너뛰어져 **세션 전체가 프리즈**
> (Graph Editor 커브 편집이 프레임 이동 전까지 반영 안 됨)되는 버그가 있었다. refresh suspend 가
> 전역이라 한 번 누수되면 A00110 을 써도 멈춘 것처럼 보였다. 공용 컨텍스트 매니저
> `Framework/core/maya_refresh.py` 의 **`suspend_refresh()`**(복원을 항상 먼저/무조건 보장)로 A00110
> (`bake_manager`, `follow_match_manager`)·A00120(`fkik_matcher`)의 모든 suspend 사용처를 통일하고,
> A00110·A00120 UI 에 **Force Refresh (Unfreeze Viewport)** 버튼(`force_refresh()` =
> `refresh(suspend=False)` + `refresh()`)을 추가해 사용자가 멈춘 세션을 즉시 풀 수 있게 했다.

> **v01.15 — Follow 탭: Maintain Offset · 1<-n · Get Current**: ① **Maintain Offset** 체크 시
> start(구간 시작) 프레임에서 측정한 target↔follower 상대 행렬 `offset = worldMatrix(flw) ·
> worldInverseMatrix(tgt)` 을 매 프레임 유지한다(`follower_world(t) = offset · worldMatrix(tgt,t)`).
> 컨스트레인트 노드 없이 행렬 연산만 쓰므로 사이클/평가순서 오류가 없다(레거시
> `JUN_PY_MatrixCon_01_01` 의 offsetMat 로직과 동일). 끄면 offset 0(정확히 일치, 기존 동작).
> ② **1<-n** 체크 시 target 1개를 모든 follower 가 추종(target 이 1개가 아니면 경고 후 중단), 끄면
> n<-n(인덱스 1:1, 개수 불일치 시 중단). ③ Start/End 옆 **Get Current** 버튼으로 현재 Maya 프레임을
> 각 입력란에 채운다. 로그에 `mode`(1<-n/n<-n)·`offset`(offset/no-offset) 가 함께 표기된다.
> `match_follow(..., maintain_offset, one_to_many)` 로 확장.

> **v01.14 — Key Edit 탭을 접이식 섹션 3개로 분리**: Key Edit 탭을 **Move Keys / Graph Editor /
> Offset & Hold** 세 개의 접이식(collapsible) 섹션으로 나눴다(레거시 `JUN_PY_SelectionTool` 의
> `frameLayout(collapsable=True)` 패턴을 Qt 로 이식). 각 섹션 헤더를 클릭하면 접고/펼치며,
> **Offset & Hold 는 기본 접힘**이다. 접고 펼칠 때(및 탭 전환 시) **창 크기가 현재 탭 콘텐츠에 맞춰
> 자동으로 줄고 늘어난다**. 접이식 위젯은 재사용 모듈 `Framework/qt/MOD_collapsible_qt_v01.py`
> (`JUN_mod_collapsible_qt_v01` 헤더형 섹션 + `JUN_mod_fit_tab_page_v01` 숨김 시 sizeHint 0 인 탭
> 페이지)로 분리했고, 창 크기 조정은 `main_window` 의 `_fit_window`(한 틱 뒤 `resize`)가 담당한다.
> 섹션 `toggled` 는 콘텐츠 높이로 **줄이고 늘리며**, `QTabWidget.currentChanged` 는 **grow_only**
> (늘리기만, v01.17)라 리스트업 후 탭을 눌러도 창이 작아지지 않는다.

> **v01.13 — Offset & Hold 를 Key Edit 탭으로 통합**: 별도 탭이던 Offset & Hold 를 없애고 **Key Edit
> 탭의 "Offset && Hold" 그룹**으로 옮겼다(기능·로직 동일, UI 위치만 변경). 리스트의 각 오브젝트에서
> **대상 커브들의 키 시점 합집합**을 '포즈 프레임'으로 삼아, 포즈마다 `[start+i·P, start+i·P+hold]`
> (P=hold+offset) plateau 를 만들고 그 사이를 offset 길이로 보간한다. 포즈 프레임 값은 어트리뷰트를
> 시점별로 평가(`getAttr time=`)해 샘플링하므로 그 시점에 키가 없던 커브도 보간값으로 잡힌다. plateau
> 양 끝 안쪽 탄젠트는 **flat**, 보간 구간 바깥은 **spline** 이라 유지→가속→감속→유지가 된다. 로직은
> `app/core/offset_hold_manager.py`, 리스트 UI 는 재사용 위젯 `JUN_mod_tsl_qt_v01`.

> **v01.11 — Follow 탭 신설**: follower 들을 인덱스로 매칭된 target 의 월드 transform 에 맞춰 구간
> 키 베이크한다. target `worldMatrix` 를 follower `parentInverseMatrix` 로 로컬화한 뒤 **follower
> 자신의 rotateOrder 로 재분해**(Mirror Key 의 검증된 경로 재사용)하므로 rotateOrder 무관이다.
> **blend(0~1)** 는 위치/스케일 선형 lerp + 회전 쿼터니언 slerp 로 **키 값에 직접 베이크**(레이어
> weight 는 1 유지)하고, 현재 선택된 애니 레이어가 override 면 `V=F`, additive 면 `V=F−base` 로
> 기록한다. 로직은 `app/core/follow_match_manager.py`, 리스트 UI 는 재사용 위젯 `JUN_mod_tsl_qt_v01` 2개.

> **v01.09 — Mirror Key 동작 기준/Behavior 수식 정리**: ① Mirror 실행(Mirror Selected·Mirror
> Current Frame)이 **씬 선택과 무관하게 Source/Target 리스트의 오브젝트만** 대상으로 한다(선택 →
> `Resolve Pairs`/`Select Source` 로 리스트 채우기 → 실행으로 단계 분리). ② Behavior 모드 수식에서
> **반사를 제거**해 소스의 **로컬 채널 값이 타겟에 그대로 복사**되도록 했다(예: zxy `(-10,-3,-50)` →
> 타겟도 `(-10,-3,-50)`). Behavior 는 반사축에 무관하므로 ON 이면 **Mirror Axis 라디오가 비활성**.

> **v01.08 — Mirror Key 에 "Behavior" 모드 추가**: 반대쪽 컨트롤러의 **고유 forward/up 축 방향을
> 보존**하며 미러한다(Maya `mirror joints` 의 **Behavior** 세팅처럼 좌우 축이 반전된 리그용). 각
> 컨트롤의 **레스트(기준) 포즈**(채널 기본값 상태의 월드 행렬)를 기준으로 상대 미러하므로, 소스가
> 레스트면 타겟도 자기 레스트가 된다. **Behavior 체크박스(기본 ON)** 로 켜고, 끄면 기존 **순수 월드
> 반사(orientation)** 가 된다. 구간 미러(Mirror Selected)·현재 프레임(Mirror Current Frame) 모두 적용.

> **v01.06 — Mirror Key 에 "Mirror Current Frame" 추가**: 구간이 아니라 **현재 프레임 1곳만** 미러한다.
> 키잉은 autoKeyframe 를 재현해 **키가 있던 채널만** 현재 프레임에 키를 갱신하고, **키가 없던 채널은
> 포즈만(`setAttr`)** 미러한다(전역 autoKeyframe 상태는 건드리지 않음). Keying 옵션으로 **Per-channel**
> (기본) / **Per-object**(애니 있는 오브젝트는 선택 채널 전부 키) 중 선택.

> **v01.05 — Bake 탭 신설**: `A00120_FKIK` 의 native `bakeResults` 베이크(Python 프레임 루프 대체)를
> 범용 bake 로 이식했다. 컨스트레인트로 묶지 않고 **리스트의 노드 자체**를 굽는다. 로직은
> `app/core/bake_manager.py`, 대상 리스트는 재사용 위젯 `JUN_mod_tsl_qt_v01`. **Keep constraints**
> 옵션(기본 ON)으로 컨스트레인트를 유지(`pairBlend` 공존)할지 정리(bake down)할지 고른다.

> **v01.04 — Mirror Key 탭 신설**: 컨트롤 키를 좌우 대칭으로 반대쪽에 복사한다. 채널 부호 반전이
> 아니라 **월드 매트릭스 반사 → 타겟 rotateOrder 재분해** 방식이라 rotateOrder/축 정렬에 무관하다.
> 로직은 `app/core/mirror_key_manager.py`. 토큰 JSON 입출력은 **공용**
> [`Framework.core.mirror_tokens`](Framework_mirror_tokens.md)
> (`Framework/rules/mirror_tokens.json`)로 옮겼다 — 미러가 필요한 툴이 늘면서 툴마다 토큰
> 목록이 갈라졌기 때문이다(`A00145_RigConnect` 의 Mirror 탭과 **같은 파일**을 읽고 쓴다).
> `app/core/mirror_token_store.py` 는 기존 import 경로를 살리는 얇은 재노출만 남았다.
> 리스트 UI 는 재사용 위젯 `JUN_mod_tsl_qt_v01` 2개.

> **v01.03 — Copy Key 탭 신설**: 레거시 단일 파일 툴
> `01_Modules/JUN_PY_CopyPasteKey_V03_01.py`(maya.cmds 기반 "Copy Key Tool V03.01")의
> "키 복사 + 축 Reverse" 기능을 현행 Qt 툴의 세 번째 탭으로 이식했다. 리스트 UI 는 직접
> 만들지 않고 재사용 위젯 `JUN_mod_tsl_qt_v01` 2개로 구성하고, 복사 로직은
> `app/core/copykey_manager.py` 로 분리했다. 레거시의 Match Name(접두/접미 제거)은 생략했다.

- DCC: Autodesk Maya (PySide UI). 키 조작은 `maya.cmds`(`keyframe`/`cutKey`/`copyKey`/
  `pasteKey`/`scaleKey`/`setKeyframe`/`keyTangent`) 표준 명령만 사용 → Maya 2023 호환.
  Mirror Key / Follow 만 행렬·회전 연산에 `maya.api.OpenMaya`(2.0) 의 `MMatrix`/
  `MTransformationMatrix`/`MEulerRotation`/`MQuaternion` 사용.
- 복사 알고리즘 원본: 레거시 `JUN_cmd_copyKey_V02`. Pose Key 는 `A00030_quickTool` 의
  `JUN_cmd_anim_rot_x_z_to_zero`(3축)를 6축으로 일반화한 것.

---

## 2. 폴더 구조

```
A00110_animTool_V02/
├── __init__.py            # from .launch import run
├── launch.py              # run(): MainWindow 생성 → 테마 적용 → show()
├── __dragDrop_A00110_V02.py              # 셸프 버튼 설치 + 드래그&드롭 진입점
├── requirements.txt
└── app/
    ├── config/
    │   └── version.py            # VERSION / LAST_UPDATE
    │                             # (좌/우 토큰 쌍은 Framework/rules/mirror_tokens.json 으로 이전)
    ├── core/              # 로직 (UI 비의존, maya.cmds)
    │   ├── keyframe_manager.py   # 키 이동 / 구간삭제 / 전체삭제 / Hold (Timing · Key 탭)
    │   ├── hotkey_manager.py     # 툴 전용 핫키 설치 / 복원 (Shift+A → Hold, Tab → 공간 토글)
    │   ├── hold_layer_manager.py # Shift+A Layer Blend Key (레이어에 현재-N 레이어 값 + 현재 Pose 키, v02.39)
    │   ├── manip_space_manager.py # 매니퓰레이터 공간 Object ↔ World 토글 (Hot Key > Main)
    │   ├── pose_key_manager.py   # 현재 프레임 6축 pose 키 (Pose Key 탭)
    │   ├── copykey_manager.py    # Base→Target 키 복사 + 축 Reverse (Copy Key 탭)
    │   ├── layer_key_manager.py  # 애님 레이어 사이 키 복사 / 잘라내기 (Transfer > Layer)
    │   ├── mirror_key_manager.py # 컨트롤 키 좌우 미러 (Mirror Key 탭, OpenMaya)
    │   ├── mirror_token_store.py # Framework.core.mirror_tokens 재노출(경로 호환용)
    │   ├── bake_manager.py       # 리스트 노드 구간 bake (Bake 탭, native bakeResults)
    │   ├── counter_layer_manager.py # 상위 레이어가 바꾼 자식의 월드 T/R 을 되돌리는 보정 레이어 (Bake > Counter Layer)
    │   ├── fix_sliding_manager.py # 정지 구간마다 Hold + Layer Blend Key, _debug_speed (Bake > Fix Sliding, v02.48)
    │   ├── locator_bake_manager.py  # 오브젝트마다 로케이터를 만들어 구간 월드 베이크 (Bake > Locator, v02.36)
    │   ├── layer_merge_manager.py # 애님 레이어 구간 한정 병합 = bakeResults -rwl + 소스 중화 (Bake > Merge Layers)
    │   ├── follow_match_manager.py # follower→target 월드 매치 베이크 (Follow 탭, OpenMaya + blend, maintain offset, 1<-n)
    │   ├── offset_hold_manager.py # 키를 hold+offset 구조로 재배치 (Timing > Offset)
    │   ├── stagger_offset_manager.py # 리스트 순서대로 구간 키를 계단식 오프셋 (Timing > Stagger)
    │   ├── euler_filter_manager.py # 구간 한정 오일러 필터 (Euler Filter 탭, native filterCurve)
    │   ├── graph_view_manager.py  # 그래프 에디터 현재±margin 프레이밍 로직 (Graph Focus 탭)
    │   ├── graph_focus_manager.py # SelectionChanged scriptJob 라이프사이클 (Graph Focus 탭)
    │   ├── noise_generator.py    # 결정론적 · 심리스 1D 노이즈 (Create > Noise, **DCC 비의존**)
    │   └── noise_node_manager.py # 노이즈 노드 생성·발견·커브 재계산 + NoiseSession (Create > Noise)
    └── ui/main_window.py  # 전체 UI (7개 카테고리 탭 + 공유 로그창 + 메뉴 바)
```

- 각 manager 는 **UI 비의존 정적 메서드**(`@staticmethod`)로 작성되고 `(count, msg)` 를 반환한다.
  작업 전체를 `cmds.undoInfo(openChunk/closeChunk)` 로 묶어 **Ctrl+Z 한 번**에 취소된다.
- UI(`main_window.py`)는 manager 를 호출하고 결과 메시지를 **모든 탭 공유 로그창**에 출력한다.

---

## 3. 설치

`A00110_animTool_V02/__dragDrop_A00110_V02.py` 를 Maya 뷰포트로 **드래그&드롭** → 셸프에 버튼 생성.

---

## 4. 실행

- 셸프 버튼 클릭, 또는 Script Editor에서:

```python
import tools.A00110_animTool_V02 as A00110_animTool_V02
A00110_animTool_V02.run(True)   # True = reload
```

- 창은 항상 위(`WindowStaysOnTopHint`)로 뜨고, 재실행 시 기존 창을 닫고 다시 연다.

---

## 5. UI 구성

```
┌ Help ────────────────────────────────────────────────────────┐  ← 메뉴 바 (Help > About)
│ [Key][Timing][Curve][Transfer][Bake][View]                    │  ← 상위 탭 = 카테고리 (6개)
│  ├ [Pose Key][Fill Keys][Delete All]                          │  ← 하위 탭 = 기능 (Key 선택 시)
├───────────────────────────────────────────────────────────────┤
│  (선택된 기능 내용)                                           │
├ Log (모든 탭 공유) ───────────────────────────────────────────┤
│ ┌ read-only 로그창 (영어 출력) ┐                             │
│ └─────────────────────────────────┘                          │
│      Copyright (c) Park Ji Hun. ...                          │
└───────────────────────────────────────────────────────────────┘
```

| 상위 탭 | 무엇을 바꾸나 | 하위 탭 (기능) |
|---------|--------------|----------------|
| **Key** | 키의 **존재** | Pose Key · Fill Keys · Delete All |
| **Timing** | 키의 **시점** | Move · Offset · Stagger |
| **Curve** | 커브의 **값·형태** | Euler · Filters(Smooth · Intensity · Interp) |
| **Transfer** | **다른 오브젝트로** 옮기기 | Copy Key · Mirror Key · Follow |
| **Bake** | 결과를 **키로 굽기** | Bake · **Locator**(v02.36~, LOC + Anim) · Counter Layer(v02.26~, Stationary 모드 v02.29~) · **Fix Sliding**(v02.48~) · Merge Layers(v02.27~) |
| **View** | **보기**(씬 불변) | Graph Focus · **Layers**(v02.31~, Expand 가능) |
| **Hot Key** (v02.19~) | 툴이 열린 동안의 **단축키** | Main(Hold · Manipulator Space · Animation Layers v02.35~) |

- **Help > About**: 작성자·업데이트 날짜 팝업.
- 하단 **로그창**과 저작권 라벨은 **모든 탭이 공유**한다(모든 결과/경고가 여기 출력).

> **V01 v01.41 → V02 v02.00 에서 탭을 재분류했다.** 기능은 하나도 바뀌지 않았고 **자리만** 옮겼다.
> 설계 근거는 [계획서](plans/A00110_animTool_tab_reorg_plan.md).

| V01 v01.41 (옛 위치) | V02 v02.00 (새 위치) |
|---|---|
| Key Edit > Pose Key | **Key > Pose Key** |
| Key Edit > Fill Keys | **Key > Fill Keys** |
| Key Edit > Delete All | **Key > Delete All** |
| Key Edit > Move Keys | **Timing > Move** |
| Key Edit > **Graph** | **Timing > Hold** (라벨 변경 — 하는 일이 Hold 이고 `Graph Focus` 와 헷갈렸다) → v02.19 에 **Hot Key > Main** |
| Key Edit > Offset & Hold | **Timing > Offset** |
| Key Edit > Stagger | **Timing > Stagger** |
| Key Edit > Euler | **Curve > Euler** |
| **Copy Key** (상위 탭) | **Transfer > Copy Key** |
| **Mirror Key** (상위 탭) | **Transfer > Mirror Key** |
| **Follow** (상위 탭) | **Transfer > Follow** |
| **Bake** (상위 탭) | **Bake > Bake** |
| **Graph Focus** (상위 탭) | **View > Graph Focus** |

기능·단축키(`Shift+A`)·위젯 배치는 그대로다.

### 5.1 탭 구성 규칙

- **상위 탭 = 카테고리 / 하위 탭 = 기능**. 예외를 두지 않는다 — 하위가 하나뿐인 카테고리
  (Curve · Bake · View)도 하위 탭 바를 그대로 둔다. 그래야 기능 이름이 화면에 남고
  (Euler · Bake 페이지에는 제목 그룹박스가 없다), 나중에 기능이 늘어도 구조가 그대로다.
- **한 화면 = 한 기능**. 접이식 섹션을 쌓지 않는다.
- 탭 라벨은 창 폭(기본 520)에 맞춰 줄이고 **전체 이름은 탭 툴팁**에 싣는다
  (예: `Stagger` → "Stagger Offset - shift each listed controller by 'list order x offset'").
  폭이 모자라면 라벨이 말줄임(`ElideRight`)된다.
- 각 카테고리의 **첫 하위 탭이 대표 기능**이다(Key→Pose Key, Timing→Move, Transfer→Copy Key).
- **창 크기 자동 조정**: 하위 탭을 바꾸거나 상위 탭을 바꾸면 창 높이가 **지금 보이는 페이지**에
  맞춰 조정된다. 이를 위해 상위 카테고리 페이지도, 하위 기능 페이지도 모두
  `JUN_mod_fit_tab_page_v01` 이다 — 숨은 페이지가 sizeHint 를 0 으로 보고해야 `QStackedLayout`
  의 "모든 페이지 중 최댓값" 규칙에 걸리지 않는다.
  (그래서 A00145_RigConnect 의 하위 탭과 달리 **스크롤 영역은 쓰지 않는다**. 스크롤 영역은
  콘텐츠와 무관한 sizeHint 를 가져 이 자동 맞춤을 깨뜨린다.)

> **이력**: V01 의 v01.39 에서 접이식 섹션을 하위 탭으로 바꿨고(A00145_RigConnect Constrain 탭과
> 같은 구성), **V02 에서 상위 탭 전체를 카테고리로** 재분류했다. 그전에는 `Key Edit` 만 하위 탭
> 8개를 가진 카테고리이고 나머지 5개(Copy Key / Mirror Key / Bake / Follow / Graph Focus)는
> 기능 하나짜리 상위 탭이라, 새 기능이 전부 `Key Edit` 로 들어가 비대해졌다.

### 5.2 Key 탭 — 키를 만들고 지운다

키의 **존재**를 다루는 카테고리다. 무엇을 언제 찍고 지울지가 여기에 모여 있다.

#### Pose Key — 현재 프레임 6축 포즈 키

```
┌ Set Pose Key (current frame) ─────────────────────┐
│ [v] rotate X     [ 0 ]  [ ] Current               │
│ [ ] rotate Y     [ 0 ]  [v] Current               │
│ [v] rotate Z     [ 0 ]  [ ] Current               │  ← Current : v02.44 축마다, v02.45 기본 ry · tx · tz
│ [ ] translate X  [ 0 ]  [v] Current               │
│ [v] translate Y  [ 0 ]  [ ] Current               │
│ [ ] translate Z  [ 0 ]  [v] Current               │
└───────────────────────────────────────────────────┘
[ Set Pose Key ]
```

- 6축(rotate X/Y/Z, translate X/Y/Z)마다 **체크박스 + 값 입력**.
- **기본 체크 축**: rotate X / rotate Z / translate Y (원본 A00030 의 3축).
- **Set Pose Key**: 선택 오브젝트(들)의 **현재 타임라인 프레임**에 **체크된 축만** 입력값으로
  `setKeyframe`. 체크됐는데 값이 비어 있으면 경고 후 중단.
- **Current**(축마다, v02.44~ · v02.41~43 은 전역 `Use current values` 하나. **기본 켜짐 = rotate Y · translate X · translate Z**(v02.45~), 나머지 끔): 그 행을 켜면 **그 축만** 입력 값 대신
  **지금 프레임의 현재 값**으로 키를 찍는다(키 없이 움직여 둔 값도 그대로 키). 켠 행의 값 칸은 비활성이고 비어 있어도 된다.
  나머지 축은 입력 값 그대로. 활성 애니메이션 레이어에서는 최종 값이 지금 값 그대로 남는다.
  v02.46~ **Current 를 켠 축은 앞쪽 축 체크가 꺼져 있어도 키를 찍는다** — 키를 찍는 축 = 축 체크 ∪ Current
  (기본값이면 rx · rz · ty 는 입력 값, ry · tx · tz 는 현재 값 = 6축 전부).
  **Hot Key > Main > Layer Blend Key** 의 현재 프레임 키도 축마다 같은 방식이다. 체크 상태는 창을 다시 열어도 기억된다
  (v02.41 의 전역 설정을 쓰던 경우 처음 열 때 체크된 축 전부가 Current 로 옮겨진다).

#### Fill Keys — 구간의 모든 프레임에 키 채우기 (v01.40~)

##### 두 개의 실행 버튼 (v02.02~)

`Curve > Euler` 탭과 같은 구성이다.

| 버튼 | 대상 · 채널 · 구간을 어디서 가져오나 |
|------|--------------------------------------|
| **Fill Keys from Selection** (v02.02~) | **그래프 에디터에서 고른 키** 하나로 전부 정해진다 — 그 키가 놓인 커브가 구동하는 **오브젝트와 채널**, 고른 키의 **첫/마지막 프레임**이 구간 |
| **Fill Keys in Range** | 리스트업한 오브젝트 + 목록에서 고른 채널 + `Start` / `End` (기존 동작) |

- 원버튼은 **List Selected Objects → List Attributes → 채널 고르기 → Start/End 입력** 네 단계를
  대신한다. 애니메이터의 실제 조작은 "채울 구간의 키를 그래프 에디터에서 드래그로 고른다" 로
  끝나기 때문이다.
- 감지한 값은 **위젯에 되채운다**(리스트 · 채널 선택 · Start/End). 무엇을 어떻게 처리했는지 눈으로
  확인되고, 이어서 채널이나 레이어만 바꿔 아래 버튼으로 다시 돌릴 수 있다.
  채널 목록의 **필터는 비운다** — 필터에 가려진 채널이 조용히 빠지지 않도록.
- **고른 키가 없으면 실행하지 않고 경고만** 남긴다. 대상을 못 정한 채 전 구간을 찍는 쪽이
  위험하기 때문이다(Euler 탭에서 세운 것과 같은 규칙).
- 로그: `[From Selection] 2 object(s) x 3 channel(s), range [0-20f] from the selected keys.`



`[Start, End]` 의 **모든 프레임**에 키가 있게 만든다. **이미 키가 있는 프레임은 그대로 두고**,
비어 있는 프레임만 **지금 보이는 값 그대로** 키를 찍는다 — 즉 **애니메이션은 전혀 바뀌지 않고**
키만 촘촘해진다.

```
┌ Fill Keys ────────────────────────────────────────┐
│ [Objects]            │ Attributes      Number: 12 │
│  (List Selected...)  │ [ translateX             ] │
│  ...                 │ [ translateY             ] │
│ [List Attributes]    │ [ rotateZ  ...           ] │
│                      │ [Filter ................] │
│                      │ [Select All]              │
│ Start [ 1 ][Get Current] End [ 24 ][Get Current]  │
│ Anim Layer [ (current) ▾ ]            [ Refresh ] │
│ [           Fill Keys in Range           ]        │
└───────────────────────────────────────────────────┘
```

어트리뷰트 목록 UI 는 [A00145_RigConnect](A00145_RigConnect.md) 의 **Connect 탭과 같은 구성**이다
(왼쪽 오브젝트 리스트 + `List Attributes`, 오른쪽 목록 + `Filter` + `Select All`).

**사용 순서**

1. 오브젝트를 선택하고 `List Selected Objects` → **`List Attributes`**.
2. 채울 채널을 목록에서 **다중 선택**(`Filter` 로 좁히고 `Select All` 가능).
3. **Start / End** 입력(`Get Current` 로 현재 프레임 채우기).
4. **Anim Layer** 선택 → **`Fill Keys in Range`**. 전체가 **한 번의 Ctrl+Z** 로 되돌아간다.

**나열되는 어트리뷰트**

**키를 찍을 수 있고 · 채널박스에 노출되고 · 잠기지 않은** 채널만 나열한다
(`listAttr -keyable -visible -unlocked`). 채널박스에만 보이고 키는 못 찍는 채널
(`setAttr -k false -cb true`)은 제외된다. 여러 오브젝트를 넣으면 **합집합**을 첫 등장 순서로
보여 주고, 실행할 때 그 채널이 없는 오브젝트는 조용히 건너뛴다(개수만 알림).

**애니메이션 레이어**

| 선택 | 동작 |
|------|------|
| **`(current)`**(기본) | 레이어 인자를 넘기지 않는다 → 마야가 평소대로(애니메이션 레이어 에디터에서 **선택된 레이어**) 처리 |
| 레이어 이름 | 그 레이어에 키를 찍는다. 그 채널이 아직 레이어에 없으면 **자동으로 넣어 준다** |

`Refresh` 로 씬의 레이어 목록을 다시 읽는다(처음 열 때는 **선택된 레이어**가 기본값).

**동작 원리 (mayapy 실측으로 갈랐다)**

- 대상 커브가 **이미 있으면** `setKeyframe(insert=True)` — 커브 모양을 그대로 보존한 채 키만 꽂는다.
  값을 계산할 필요도 없고 오차도 없다(실측 1.8e-15).
- 대상 커브가 **없으면**(아직 애니메이션이 없거나, 고른 레이어에 그 채널 커브가 없으면)
  `insert` 는 **조용히 아무것도 하지 않는다**(실측: 반환 0, 커브 미생성). 그래서 이 경우엔
  `getAttr(plug, time=f)` 로 프레임별 평가값을 읽어 값으로 키를 찍는다.
  **값은 반드시 쓰기 전에 전부 미리 구한다** — 레이어 커브에 키가 하나라도 생기면 그 레이어의
  기여가 달라져 이후 프레임의 평가값이 흔들릴 수 있기 때문이다.
- `setKeyframe(animLayer=L, value=V)` 는 레이어 커브에 V 를 그대로 쓰는 게 아니라 **최종 평가값이
  V 가 되도록** 레이어 기여분을 역산해 넣는다. 그래서 평가값을 그대로 넘기면 레이어에서도 모양이 유지된다.

**로그 예시**

```
Fill Keys: 18 key(s) added, 2 frame(s) already keyed (left alone)  [1-10f, 1 channel(s) x 2 object(s), layer: (current)]
```

잠긴 채널, 없는 채널은 건너뛰고 로그로 알린다.

#### Delete All — Delete All Keys (v01.18~)

리스트업한 오브젝트의 **모든 키프레임을 일괄 삭제**한다. 구간 삭제(`Delete Keys in Range`)와 달리
**시간 범위·채널박스 스코프를 적용하지 않고** 대상 오브젝트에 연결된 애니메이션 커브의 키를 전부 지운다.
대상은 씬 선택이 아니라 **그룹 안 리스트의 항목**이다.

- **Delete-All List** (재사용 위젯 `JUN_mod_tsl_qt_v01`): `List Selected Objects` 로 현재 씬 선택을
  리스트에 채운다(Add/Del/Up/Down/Sort, "Number: N", 항목 클릭 시 씬 자동 선택 내장).
- **Delete All Keyframes of Listed**: 클릭하면 **확인 다이얼로그** 후 리스트 전 항목의 키를 삭제한다
  (`cmds.cutKey(clear=True)`, 전 구간·전 채널). 이미 씬에서 사라진(삭제/리네임) 항목은 건너뛴다.
  **Undo 가능**(한 번의 Ctrl+Z). 리스트가 비면 경고만 남기고 아무것도 하지 않는다.

### 5.3 Timing 탭 — 키를 시간축에서 재배치한다

키의 **시점**을 다루는 카테고리다. 값은 그대로 두고 언제 일어나는지를 바꾼다.

#### Move — 키 위치 이동 / 구간 삭제

- **Start / End**: 작업할 시간 범위(프레임). **Offset**: 이동량(양수 입력, 부호는 버튼이 결정, **기본값 1** — v02.18~).
- **◀ Earlier (-)** / **Later (+) ▶**: `[Start, End]` 구간의 키를 Offset 만큼 **앞/뒤로 상대 이동**.
  - **Start / End 를 둘 다 비우면**(v02.17~) 그래프 에디터에서 **선택한 키만** 옮긴다. 키 선택이 따라가므로
    반복 클릭해도 계속 움직인다. 선택 안 된 이웃 키는 넘어가고, 도착 프레임에 이미 키가 있는 커브는 건너뛴다.
- **Delete Keys in Range**: `[Start, End]` 구간의 키를 **삭제**(클립보드 미사용).
- **채널 스코프**: 채널박스(`mainChannelBox`)에서 **어트리뷰트를 선택해 두면 그 채널만**,
  선택이 없으면 **오브젝트의 모든 애니메이션 커브**가 대상이 된다(이동/삭제 공통).

> **Hold 는 v02.19 에 [Hot Key > Main](#59-hot-key-탭--툴이-열린-동안의-단축키-v0219) 으로 옮겼다.**

#### Offset — Offset & Hold (v01.13~)

리스트업한 컨트롤러의 키를 **포즈 유지(hold) + 보간(offset)** 구조로 재배치한다(위의 이동용 Offset 과는
무관한 별도 기능). 대상은 씬 선택이 아니라 **그룹 안 리스트의 항목**이다.

- **Offset/Hold List** (재사용 위젯 `JUN_mod_tsl_qt_v01`): `Select Objects` 로 현재 씬 선택을 리스트에
  채운다(Add/Del/Up/Down/Sort, "Number: N", 항목 클릭 시 씬 자동 선택 내장). 리스트가 비면 아무것도 안 한다.
- **Hold**: 각 포즈를 평평하게 유지할 구간 길이(프레임, ≥0).
- **Offset**: 인접 포즈 사이 보간 구간 길이(프레임, ≥0). Hold + Offset 은 0보다 커야 한다.
- **Start**: 첫 plateau 시작 프레임. **비우면 오브젝트별 첫 키 프레임**을 앵커로 쓴다(`0` 을 넣으면 0부터).
- **채널 스코프**: 채널박스 선택 어트리뷰트가 있으면 그 채널만, 없으면 모든 (시간 기반) 커브.
- **Apply Offset & Hold**: 재배치 실행. 결과(오브젝트 수 / hold·offset / 스코프 / skip)가 로그에 출력.

**배치 공식** (P = Hold + Offset, start = 앵커, i = 0…n−1, n = 포즈 개수):

```
plateau_start_i = start + i·P          (유지 시작)
plateau_end_i   = start + i·P + Hold    (유지 끝)
사이 구간 [plateau_end_i, plateau_start_{i+1}] = 길이 Offset 보간
```

예) Hold=10, Offset=30, 포즈 3개, Start=0 → `0~10 유지 / 10~40 보간 / 40~50 유지 / 50~80 보간 / 80~90 유지`.

#### Stagger — Stagger Offset (v01.31~)

##### 값(Value)도 계단식으로 (v02.05~)

시간만이 아니라 **키 값**도 같은 배수 규칙으로 계단식이 된다. `Value per Item` 슬라이더/스핀박스.

```
Value per Item = 1 일 때 (구간 키 값이 모두 0 인 컨트롤러 3개)

  ctl_01 (0번)   0.0  0.0  0.0      <- 0번은 언제나 제자리
  ctl_02 (1번)   1.0  1.0  1.0
  ctl_03 (2번)   2.0  2.0  2.0
```

- **시간 offset 과 정확히 같은 규칙**이다 — `리스트 순서 × 값`. 리스트 순서를 Up/Down 으로
  바꾸면 값 계단도 같이 바뀐다.
- **둘은 독립**이다. 시간을 0 으로 두고 값만 주면 **타이밍은 그대로 두고 값만** 계단식으로
  올린다(그 반대도 된다).
- 채널 범위는 시간과 같다 — 채널박스에서 어트리뷰트를 골라 두면 그 채널만, 아니면 키가 있는
  모든 커브.
- **누적되지 않는다.** 값을 왕복해도 항상 원래 값 기준으로 다시 계산하고, 0 으로 되돌리면
  원본이다. 조작이 멎으면 시간과 **함께 undo 한 항목**으로 기록된다.
- **Reset** 은 시간과 값을 **둘 다** 원위치로 돌린다(지금 세션 몫만 — v02.07 참고).

> 구현 메모: 시간과 값을 **한 번의 `keyframe` 호출**로 함께 옮긴다. 두 번 나눠 부르면 첫
> 호출이 키를 옮긴 뒤 두 번째 호출의 시간 구간이 어긋난다.


리스트업한 컨트롤러의 `[Start, End]` 구간 키를 **리스트 순서 × Offset** 만큼 계단식으로 민다.
캐릭터의 꼬리·촉수·머리카락·천처럼 **앞 요소를 뒤 요소가 지연해서 따라오는 움직임**(팔로우스루/웨이브)을
만들 때 쓴다. 대상은 씬 선택이 아니라 **그룹 안 리스트의 항목**이다.

- **Stagger List (order = offset step)** (재사용 위젯 `JUN_mod_tsl_qt_v01`): `List Selected Objects` 로
  현재 씬 선택을 채운다. **리스트 순서가 곧 오프셋 배수**이므로 Up/Down/Sort/**Reverse** 로 순서를 잡는다
  (0번 = 제자리, 1번 = +1×Offset, 2번 = +2×Offset …).
- **Start / End** (+ **Get Current**): 밀어낼 키가 들어 있는 구간. `Get Current` 는 현재 마야 프레임을 넣는다.
  **이 구간 안의 키만** 움직이고, 구간 밖의 키는 제자리에 있는다.
- **Offset per Item** (v01.32~ **슬라이더 + 스핀박스**): 항목당 오프셋 프레임. 둘은 **같은 값의 두 얼굴**로,
  어느 쪽을 움직이든 **즉시 씬에 반영**되고 반대쪽이 따라온다(A00290_BSTool Shape Editor 와 같은 방식).
  슬라이더는 **±60f** 를 담당하고, 그보다 큰 값은 스핀박스로 넣는다(슬라이더는 끝에 붙는다).
  값은 **누적되지 않는다**(3 → 5 로 바꾸면 8이 아니라 5 기준으로 다시 계산). 음수도 된다.
- **값이 곧 최종 결과 (v01.33~, 별도 Apply 없음)**: 슬라이더/스핀박스로 맞춘 값이 그대로 씬에 남는 결과다.
  조작이 **멎은 시점**(약 350ms, 슬라이더를 놓거나 스핀박스 편집을 끝내면 즉시, 창을 닫아도)에 그 값이
  **undo 큐에 한 항목으로 기록**된다. 그래서 슬라이더를 아무리 흔들어도 **Ctrl+Z 한 번이면 조작 직전
  상태**로 돌아간다 — 첫 조작이라면 **Reset 을 누른 것과 같은 결과**. 두 번 조절했다면 Ctrl+Z 는 한 번에
  한 단계씩 되짚는다.
- **손을 뗀 값은 확정된다 (v02.07~)**: 기록된 뒤에는 **리스트를 다시 담거나**(`List Selected Objects`)
  **Start/End 를 고쳐도** 되돌아가지 않는다. 그때는 세션만 닫히고 **씬은 그대로** 남으며, 슬라이더가
  0 으로 리셋되어 다음 조작은 **남아 있는 offset 위에 쌓인다**(예: 값 2 를 주고 리스트를 다시 담은 뒤
  1 을 더 주면 3). 되돌리고 싶으면 **Reset** 이나 **Ctrl+Z**.
  - v02.06 까지는 리스트/구간이 바뀌면 **키를 원위치로 되돌렸다.** 시간·값 슬라이더 **둘 다** 그랬다.
  - 아직 기록되지 않은 미리보기(조작 후 350ms 가 지나기 전)가 있으면 세션을 닫기 전에 **먼저
    기록**한다 — 안 그러면 씬에는 남았는데 Ctrl+Z 로는 못 되돌리는 변경이 생긴다.
- **Reset**: 키를 **원위치(0)** 로 되돌리고 세션 종료. (이 되돌리기 자체도 undo 가능)
  **지금 세션이 준 offset 만** 되돌린다 — 리스트/구간이 바뀌기 전에 확정된 offset 은 이미 최종이라
  그건 **Ctrl+Z** 로 되짚어야 한다.

> 툴 밖에서 씬이 바뀌면(주로 **사용자가 Ctrl+Z**) 세션의 가정이 깨진다. 이때는 **탐침 키로 감지해 세션을
> 버리고** 로그에 알린다(키를 되돌리려 들지 않는다 — 잘못 알고 되돌리면 오히려 엉뚱한 곳으로 밀린다).
> 이어서 슬라이더를 움직이면 **현재 상태를 기준으로 새 세션**이 시작된다.

예) `ctl_01 / ctl_02 / ctl_03` 이 모두 0~5f 에 키, 구간 `0~5`, Offset `3`
→ `ctl_01 [0, 5]` / `ctl_02 [3, 8]` / `ctl_03 [6, 11]`

> **주의**: 구간 **밖에도 키가 있는** 오브젝트는, 밀려온 키가 그 위에 얹히면서 원래 키를 **덮어쓸 수 있다**
> (마야의 키 이동 기본 동작). 세션 시작 시 그런 오브젝트가 있으면 로그에 `WARNING ...` 으로 알린다.
> **기록된 결과는 Ctrl+Z 로 전부 복구**되지만, **Reset** 으로 되돌릴 때는 덮어써 사라진 키까지는
> 복구되지 않는다.

### 5.4 Curve 탭 — 커브의 값·형태를 다듬는다

커브의 **값**을 다루는 카테고리다. 하위 탭 2개 — **Euler**(구간 한정 오일러 필터) 와
**Filters**(Smooth · Intensity · Interp 를 한 화면에, v02.01~).

#### Filters — Smooth · Intensity · Interp 한 화면 (v02.01~)

세 필터가 **하위 탭 하나(`Filters`)** 에 접이식 섹션으로 함께 있다. 원본 SmartLayer 의
Curve Filters 탭과 같은 구성이다(`ref/ref_01.png`).

```
┌───────────────────────────────────────────────────┐
│                                        [ Expand ] │  ← 별도 창으로 (v02.03~)
│ Works on the keys selected in the Graph Editor.   │  ← 대상 안내
│ [v] Use Quaternions                               │  ← 세 필터 공용, 기본 ON
│ ▼ Smooth                                          │  ← 접이식 섹션
│    Iterations [ 3 ]   Strength [ 100 % ]          │
│    Rough  [=====|=====]  Smooth                   │  ← 가운데 0 = 변화 없음
│    [ -100 ][ -50 ][ 50 ][ 100 ]                   │  ← 원클릭(=한 번의 undo)
│ ▼ Intensity                                       │
│    Minus  [=====|=====]  Plus                     │
│    [ -50 ][ -25 ][ 25 ][ 50 ]                     │
│ ▼ Interpolate                                     │
│    Ease-In [=====|=====] Ease-Out                 │
│    Linear  [=====|=====] Ease-In-Out              │
│    [Ease-In][Ease-Out][Linear][Ease-In-Out]       │
└───────────────────────────────────────────────────┘
```

> 이 툴은 보통 기능 섹션이 3개를 넘으면 접이식 대신 하위 탭을 쓴다(§5.1). 여기서는 섹션 하나가
> **슬라이더 한 줄 + 버튼 한 줄**로 작고, 셋을 **번갈아 눌러 가며** 다듬는 작업이라 탭을 오가는
> 편이 오히려 번거로워 한 화면에 뒀다.

##### Expand — 별도 창으로 띄우기 (v02.03~)

**Expand** 를 누르면 이 필터 묶음이 **독립된 창**으로 나온다. 그래프 에디터를 크게 띄워 놓고
필터 창을 그 옆에 두는 식으로 쓸 수 있다. 창을 닫으면(또는 Expand 를 다시 누르면) 탭 제자리로
돌아온다.

v02.04~ 이 동작은 **공용 위젯** `Framework.qt` 의 `JUN_mod_expand_qt_v01` 이 담당한다
(설명서: [Framework_MOD_expand_qt](Framework_MOD_expand_qt.md)). 다른 툴도 같은 한 줄로
붙일 수 있다.

- **복제가 아니라 이동이다.** 패널 위젯을 그대로 새 창으로 옮긴다. 그래서 슬라이더·세션·undo
  규칙이 **완전히 동일하게** 동작하고, 두 벌을 동기화할 일이 없다(값이 어긋날 여지가 없다).
- 본문이 나가 있는 동안 탭에는 `Curve Filters are shown in the expanded window.` 안내가 남는다.
- 로그는 **본 창 아래 공용 로그창**에 그대로 쌓인다.
- Expand 를 다시 누르면 새 창을 만들지 않고 **떠 있는 창을 앞으로** 가져온다.
- **본 창을 닫으면 확장 창도 함께 닫힌다**(본문을 제자리로 돌려놓은 뒤 닫는다). 창이 미아로
  남지 않는다. v02.04~ 공용 위젯이 툴 창의 Close 를 스스로 감시하므로 툴 쪽 정리 코드가 없다.

- **대상은 리스트도 Start/End 도 아니다 — 지금 고른 것이다** (v02.01~):
  1. **그래프 에디터에서 선택한 키** — 그 키들만 정확히 필터한다(1순위).
  2. 키를 안 골랐으면 **타임 슬라이더에서 드래그한 구간 + 씬에서 선택한 오브젝트**.
     이때는 채널박스에서 어트리뷰트를 골라 두면 그 채널만 대상이 된다.
  - **둘 다 없으면 아무것도 하지 않고 경고만** 남긴다. 선택이 없다고 전 구간을 조용히
    건드리는 쪽이 훨씬 위험하다(§Euler 에서 세운 것과 같은 규칙).
  - 로그가 무엇을 대상으로 잡았는지 밝힌다 — `... from selected keys` / `... from time slider range`.
- **고르지 않은 키는 절대 건드리지 않는다.** 고른 키만 **값**이 바뀐다(키 시점은 그대로 —
  시점을 옮기는 건 Timing 탭이다).
- **키를 지웠다 다시 만들지 않는다.** `keyframe -e -valueChange` 로 값만 바꿔
  **탄젠트 · 인피니티 · 애님 레이어 소속이 보존**된다(검증 항목).
- **조작 모델**(Stagger Offset · A00380 Peak 과 같은 settle 커밋):
  드래그 중에는 undo 를 기록하지 않고 **원본 스냅샷에서 매번 다시 계산**해 미리보기 →
  놓는 순간 **undo 한 항목**으로 확정 → **슬라이더가 가운데(0)로 복귀**한다.
  그래서 좌우로 흔들어도 값이 누적되지 않고, **한 번 더 밀면 한 번 더 적용**된다.
  0 인 채로 놓으면 아무것도 커밋하지 않는다.
- **Use Quaternions**(기본 ON): `rotateX/Y/Z` 를 **한 묶음(쿼터니언)** 으로 필터링해 짐벌락
  근처에서 축끼리 어긋나는 것을 막는다. 오일러로 되돌릴 때 **원래 값에 가장 가까운 해**를 골라
  ±360 점프를 만들지 않는다. 세 축의 **키 시간이 서로 다른** 오브젝트는 묶을 수 없으므로
  **그 오브젝트만** 채널별 처리로 물러나고 로그로 보고한다.

#### Smooth (v02.01~)

이웃 키와 평균을 내 요철을 줄인다. 반대로 밀면(**Rough**) 요철을 키운다.

| 컨트롤 | 뜻 |
|--------|-----|
| **Iterations** (1~20, 기본 3) | 가우시안 `[1 2 1]/4` 패스 수. 클수록 넓게 뭉갠다 |
| **Strength** (0~100 %, 기본 100) | 슬라이더 값에 곱하는 전체 세기 |
| **Rough ↔ Smooth** (-100~100) | 부호가 방향, 절댓값이 세기. `결과 = 원본 + t·(스무딩 - 원본)`, `t = amount/100 × strength/100` |

- **구간의 첫 키와 마지막 키는 값이 고정**된다 — 구간 밖 애니메이션과 이어지는 지점이라
  움직이면 경계에 이음매가 생긴다.

#### Intensity (v02.01~)

구간 **평균**을 기준으로 진폭을 키우거나 줄인다. `결과 = 평균 + (원본 - 평균) × (1 + amount/100)`.

- `+100` = 진폭 2배(과장), `-100` = 완전히 평평, `0` = 원본.
- **평균이 기준이라 전체가 위/아래로 밀리지 않는다**(오프셋이 생기지 않는다).
- 회전은 쿼터니언 모드에서 평균 회전(nlerp 평균)을 기준으로 `slerp` 확장한다.

#### Interp — Interpolate (v02.01~)

구간 **양 끝 키를 잇는 이징 곡선**으로 중간 키를 끌어당긴다.

- 슬라이더 2개: **Ease-In ↔ Ease-Out**, **Linear ↔ Ease-In-Out**.
  가운데가 0(변화 없음)이고, **민 방향이 이징 종류**, **절댓값이 세기**다.
- 버튼 4개(`Ease-In` `Ease-Out` `Linear` `Ease-In-Out`)는 그 곡선을 **100%로 한 번에** 적용한다.
- 이징: `Ease-In = u²` · `Ease-Out = 1-(1-u)²` · `Linear = u` · `Ease-In-Out = 3u²-2u³`.
  100% 면 중간 키가 그 곡선 위에 정확히 놓이고, **양 끝 키는 어떤 값에서도 움직이지 않는다**.

> **SmartLayer 와의 관계**: 같은 이름의 세 필터를 **직접 구현**한 것이다. 원본은 컴파일된
> 배포본이라 코드를 보지 않았고(라이선스상 디컴파일하지 않았다), 화면에 있는 파라미터 구성
> (Iterations / Strength / 양방향 슬라이더 / 프리셋 4개 / Use Quaternions)만 참고했다.
> 수식은 위에 적힌 그대로이며 원본과 수치가 같지는 않을 수 있다.

#### Euler — Euler Filter, 구간 한정 (v01.37~)

```
┌───────────────────────────────────────────────────┐
│ [Euler Filter List]                               │  ← 재사용 위젯 (JUN_mod_tsl_qt_v01)
│ List Selected Objects                             │
│ ┌ QListWidget ┐                                   │
│ │  ctl objs   │                                   │
│ └─────────────┘                                   │
│ Add|Del|Up|Down|Sort                              │
│ Start [ 1 ][Get Current] End [ 24 ][Get Current]  │  ← 공용 timeRange 위젯
│                              [Get Sel Range]      │
│ [x] Anchor to the key before Start (seamless)     │  ← 기본 ON
│ Filters rotateX / Y / Z keys inside [Start, End]  │  ← 안내 라벨
│ only. Keys outside the range keep their values... │
│ [ Euler Filter from Selection ]                   │  ← v01.38~ 원버튼 (감지 후 실행)
│ [ Euler Filter in Range ]                         │  ← 리스트 + Start/End 로 실행
└───────────────────────────────────────────────────┘
```

마야 그래프 에디터의 `Curves > Euler Filter` 는 **선택한 컨트롤러의 키가 찍힌 전 구간**을 한꺼번에
처리한다. 뒤집힌(짐벌 점프) 구간 **하나만** 펴고 나머지 구간은 손대고 싶지 않을 때 쓸 수 없었다.
이 탭은 **대상(TSL) + 구간(Start/End)** 을 지정해 **그 구간 안의 회전 키만** 편다.

- **Euler Filter List** (재사용 위젯 `JUN_mod_tsl_qt_v01`): `List Selected Objects` 로 현재 Maya
  선택을 담는다. **씬 선택이 아니라 리스트에 담긴 항목만** 필터된다. 항목은 **UUID 로 추적**되므로
  담은 뒤 리네임/리페어런트해도 같은 노드를 찾아간다.
- **Start / End**: 필터할 구간(**양 끝 포함**). 기본값 = 현재 playback 범위. `Get Current` 로 한 칸씩,
  `Get Sel Range` 로 **그래프 에디터에서 선택한 키의 앞/뒤 프레임**을 두 칸에 함께 채운다 —
  구간을 눈으로 고르고 그대로 가져오는 게 가장 빠르다.
- **Anchor to the key before Start** (기본 **ON**): 마야의 오일러 필터는 **구간 안 첫 키를 기준(앵커)**
  으로 그 뒤 키들을 맞추고, 앵커 키 자체는 절대 바꾸지 않는다. 그래서 **플립 지점이 Start 바로 앞**에
  있으면(예: 20f 에서 뒤집혔는데 구간을 `[20-40]` 으로 잡으면) 구간 안 키들끼리는 이미 일관돼 있어
  **아무것도 고쳐지지 않는다**. 이 옵션은 필터 구간을 **Start 직전 키까지 뒤로 넓혀** 그 키를 앵커로
  삼는다. 앵커 키는 값이 바뀌지 않으므로 **"구간 밖은 그대로"** 라는 약속을 지키면서 **구간 앞쪽이
  기존 애니메이션과 매끄럽게 이어진다**. 끄면 구간 안 첫 키가 기준이 된다.
- **Euler Filter from Selection** (v01.38~): **한 번에 실행**. 대상은 **지금 씬에서 선택한 오브젝트**,
  구간은 **지금 선택한 키의 앞/뒤 프레임**이다. 즉 컨트롤러 3개를 고르고 그래프 에디터에서 문제
  구간의 키를 박스 드래그로 선택한 뒤 이 버튼만 누르면 된다(리스트에 담고 `Get Sel Range` 를 누르는
  두 단계를 대신한다). 감지한 대상·구간은 **리스트와 Start/End 칸에도 채워지므로** 무엇이 처리됐는지
  바로 보이고, 이어서 Anchor 만 바꿔 아래 버튼으로 다시 돌릴 수 있다.
  - 키를 하나도 선택하지 않았으면 **실행하지 않고 경고**한다(전 구간을 조용히 처리하지 않는다).
  - 씬 선택이 비어 있으면 **리스트에 담긴 항목**으로 폴백한다(이때 리스트는 덮어쓰지 않는다).
  - 그래프 에디터의 키 선택은 오브젝트 선택과 별개라, 키를 드래그로 골라도 컨트롤러 선택은 유지된다.
- **Euler Filter in Range**: 실행. 처리한 오브젝트 수 / 값이 바뀐 키 수 / 구간 / 앵커 적용 수와
  건너뛴 항목·경고가 로그에 출력된다.

> **End 쪽 이음매(seam)**: 구간 뒤쪽 키는 요청대로 그대로 두므로, 구간 안 키가 ±360° 만큼 펴졌다면
> **End 와 그 다음 키 사이에 점프가 생긴다**. 이건 "일부 구간만 필터" 의 필연적 결과라 막지 않고
> 로그로 알린다(`... now step at the End boundary`). 이음매가 싫으면 **End 를 다음 플립 지점 이후로
> 넓히거나**, 마지막 키까지 포함시키면 된다.

### 5.5 Create 탭 — 없던 애니메이션 소스를 새로 만든다

기존 여섯 카테고리는 전부 **이미 있는 애니메이션을 손보는** 곳이다. `Create` 만 성격이 다르다 —
**씬에 새 노드를 만들어 애니메이션 소스를 공급한다.**

> [!warning] **입주 기준을 좁게 못 박아 둔다.**
> [탭 재분류 계획서](plans/A00110_animTool_tab_reorg_plan.md) §1 이 지적한 문제가
> *"`Key Edit` 만 카테고리라 새 기능이 전부 거기로 들어가 비대해진다"* 였다.
> `Create` 도 "새로 만드는 건 다 여기" 라는 잡동사니 서랍이 되기 쉽다. 그래서 기준은 하나다 —
> **"씬에 새 노드를 만들어 애니메이션 소스를 공급하는 기능"**. 여기 안 맞으면 다른 카테고리를
> 찾거나 새 카테고리를 판다.

#### Noise

```
┌───────────────────────────────────────────────────────────┐
│ ┌ Noise Nodes ────────────────────────────────────────┐  │
│ │ JUN_noise1  Value (fBm)  smooth 1  [-1, 1]  1000f   │  │
│ │ JUN_noise2  Worley       smooth -0.5  [0, 10]  200f │  │
│ └─────────────────────────────────────────────────────┘  │
│ [Create Noise Node] [Delete] [Refresh] [Select]          │
│ ┌ Settings ───────────────────────────────────────────┐  │
│ │ Type        [ Value (fBm)          ▼ ]              │  │
│ │ Smoothness  [------o--------]  [  1.000 ]           │  │
│ │ Offset      [------o--------]  [  0.000 ]           │  │
│ │ Min / Max   [ -1.000 ] [ 1.000 ]                    │  │
│ │ Seed [7919] [Randomize]  Loop Length [1000 f] =33.3s│  │
│ │                                          [ Reset ]  │  │
│ └─────────────────────────────────────────────────────┘  │
│ [ Show in Graph Editor ]                                 │
│ ┌ Output ─────────────────────────────────────────────┐  │
│ │ Driving 2: ctrl.rotateZ, ctrl.translateY            │  │
│ │ [Connect output -> selected channel(s)] [Disconnect]│  │
│ └─────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────┘
```

**무엇을 만드나 — 노이즈 유닛 하나 = 노드 2개**

| 노드 | 타입 | 역할 |
|---|---|---|
| `JUN_noise1` | `transform` | **설정을 모아 둔 곳** + `output` |
| `JUN_noise1_crv` | `animCurveTU` | `output` 을 구동하는 **진짜 애니메이션 커브** |

설정은 전부 `JUN_noise1` 하나에 있으므로 애니메이터는 이 노드만 선택하면 된다.
`_crv` 는 구현 부산물이라 UI 에 노출하지 않는다.

> [!important] **왜 animCurve 인가 — 이게 설계의 전부다**
> **마야 그래프 에디터는 `animCurve` 노드만 그린다.** 표현식(expression)이나 유틸리티 노드,
> 커스텀 플러그인 노드(`MPxNode`)로 값을 계산하면 채널이 목록에 뜰지는 몰라도 **곡선이 없다.**
> "노이즈를 그래프 에디터에서 보고 싶다" 는 요구를 지키려면 노이즈가 **animCurve 여야만** 한다.
>
> 그래서 설정이 바뀌면 커브를 **다시 채운다**. 성립 조건은 "충분히 빠른가" 하나였고,
> 실측 결과 **슬라이더 1틱 = 3.4ms(약 295fps)** 라 문제가 없었다.
> 타협이 아니라 **가장 좋은 답**이다 — 덤으로 재생 중 평가 비용이 0(그냥 커브 조회)이고,
> 플러그인을 배포할 필요가 없으며, **애니메이터가 결과 커브를 직접 손볼 수 있다.**

**노드 목록**

- **Create Noise Node**: 새 노드를 만든다. 시드는 노드마다 자동으로 달라져 **파형이 겹치지 않는다.**
- **리스트에서 행을 고르면 씬에서도 그 노드가 선택된다**(v02.10~). 여러 행을 고르면 여러 개가
  선택된다. 공용 TSL 위젯이 하는 것과 같은 동작이라 이 툴 안에서 리스트를 다루는 감각이 일관된다.
  단 **`Refresh` 나 노드 생성처럼 프로그램이 리스트를 다시 채울 때는 씬 선택을 건드리지 않는다** —
  작업 중이던 선택을 말없이 빼앗지 않기 위해서다. 그럴 때 쓰라고 `Select` 버튼을 남겨 두었다.
- **Delete / Refresh / Select**: 선택 노드 삭제(커브까지) / 씬 다시 읽기 / 씬에서 선택.
  `Refresh` 는 파일을 연 뒤나 **채널박스에서 값을 직접 고친 뒤**에 쓴다.
- 리스트는 이름이 아니라 **UUID 로 노드를 들고 있어** 리네임·동명 노드에도 안전하다.

**Settings — 전부 라이브**

- **Type**: 노이즈 종류 5종.

  | 이름 | 성격 |
  |---|---|
  | **Value (fBm)** | 셀마다 난수값 + 부드러운 보간. **기본값**, 가장 무난하다 |
  | **Perlin** | 기울기 노이즈. 셀 경계에서 0을 지나 출렁임이 고르다 |
  | **Simplex** | Perlin 과 비슷하되 격자 아티팩트가 덜하다 |
  | **Worley (Cellular)** | 특징점까지의 거리. 톱니·계곡 모양이라 **툭툭 끊기는 맥동** |
  | **Ridged** | Value 를 접은 것. **뾰족한 봉우리** |

- **Smoothness**: **한 프레임에서 다음 프레임까지 값이 얼마나 변하는가**(= 미분값). 실수, **최소/최대 없음**.
  양수면 부드러워지고 음수면 거칠어진다. 정체는 **스펙트럼 지수 β** 로,
  신호처리에서 말하는 노이즈의 '색' 과 같은 정의다 — `0 = white`, `+1 = pink`, `+2 = brown`, `-1 = blue`.
  - 실측(1000프레임, 평균 |Δframe|): `β −2 → 0.490 / −1 → 0.390 / 0 → 0.166 / +1 → 0.011 / +2 → 0.005`.
  - ⚠️ **β ≥ 2 부터는 거의 안 변한다.** 최저 옥타브만 남아 사실상 한 번 출렁이는 파형이 되기 때문이다.
    요청대로 한계를 두지 않았으니 **−1 ~ +2 가 실질 구간**이라는 것만 알아 두면 된다(툴팁에도 적어 뒀다).
- **Offset**: 노이즈를 시간축으로 민다(프레임). 실수, **최소/최대 없음**.
  파형이 주기적이라 **어떤 offset 을 넣어도 심리스가 깨지지 않는다.**
  노드 둘에 같은 설정을 주고 offset 만 다르게 하면 **성격은 같고 박자만 다른** 흔들림이 된다.
- **Min / Max**: 출력의 하한·상한. **관측된 최소·최대 기준으로 정규화**해서 지정 범위를
  **정확히 꽉 채운다**(Max=5 라면 어딘가에서 정확히 5를 찍는다).
  - `Min > Max` 는 에러가 아니라 **뒤집힌 노이즈**다. `Min == Max` 면 상수.
  - 회전 채널에 걸면 **도(degree) 단위**로 그대로 들어간다(마야가 끼우는 `unitConversion` 이
    `deg↔rad` 를 알아서 처리한다).
- **Seed / Randomize**: 파형을 고른다. **같은 시드는 언제 어느 PC에서도 같은 노이즈**다
  (난수 모듈이 아니라 자체 정수 해시를 쓰기 때문에 파이썬 버전에도 흔들리지 않는다).
- **Loop Length**(v02.11~ 자유 입력): 반복 주기를 **프레임 수로 직접 입력**한다(**2 ~ 10000**).
  기본 1000f. 옆에 **씬 fps 기준 초**가 같이 표시돼 얼마나 긴 루프인지 바로 보인다
  (fps 는 타임 유닛 이름이 아니라 실제 1프레임 길이에서 구하므로 23.976 같은 값에서도 맞다).
  - **상한 10000 의 근거**: 비용이 길이에 선형으로 붙는다. 슬라이더 1틱 실측이
    `1000f 3.6ms(279fps) / 2000f 6.1ms(164fps) / 5000f 15.5ms(64fps) / 10000f 30.1ms(33fps) /
    20000f 64.3ms(16fps)` 라, **10000 이 슬라이더가 아직 따라오는 마지막 지점**이다.
    30fps 기준 5.5분이니 어떤 샷보다도 길다.
  - 길이를 바꾸면 **키 개수가 달라져 커브를 새로 만들어야** 한다. 그래서 다른 값들과 달리
    **미리보기 경로를 타지 않고** 조작이 멎으면 바로 확정된다(화살표를 연타해도 undo 항목이
    우수수 쌓이지 않게 슬라이더와 같은 디바운스를 태웠고, Enter 를 치면 즉시 확정된다).
- **Reset**: **이 노드를 고른 순간**의 설정으로 되돌린다(undo 가능). Stagger 의 Reset 과 같은 의미다.

> **조작 모델은 Stagger · Curve Filters 와 같다.** 드래그 중에는 undo 큐에 쌓지 않고,
> 손을 떼거나 조작이 멎으면 그때까지의 결과를 **한 항목으로 확정**한다. **드래그 한 번 = Ctrl+Z 한 번.**

**보기 · 출력**

- **Show in Graph Editor**: 노드를 선택하고 그래프 에디터를 열어 **루프 전체 구간**으로 프레이밍한다.
- **Connect output → selected channel(s)**: 씬에서 오브젝트를 고르고 **채널박스에서 어트리뷰트를
  하이라이트**한 뒤 누르면, 고른 채널 **전부**에 `output` 이 연결된다.
  이미 연결된 채널은 갈아끼운다. 잠긴 어트리뷰트는 건너뛰고 로그에 이유를 남긴다.
- **Disconnect**: 이 노드가 구동 중인 연결을 전부 끊는다(각도 채널에 딸려 왔던 `unitConversion`
  찌꺼기도 함께 지운다).
- 상단 라벨이 **지금 무엇을 구동 중인지** 보여준다.

**여러 개 쓰기**

노드는 몇 개든 만들 수 있고 서로 완전히 독립이다. 손가락 5개를 각각 다르게 떨거나,
같은 컨트롤러의 `rotateX/Y/Z` 에 **offset 만 다른 노드 3개**를 물려 자연스러운 흔들림을 만드는
식으로 쓴다.

### 5.6 Transfer 탭 — 애니메이션을 다른 오브젝트로 옮긴다

애니메이션을 **지금 있는 자리에서 다른 자리로** 옮기는 카테고리다. `Copy Key` · `Mirror Key` ·
`Follow` 는 **오브젝트 사이**를 옮기므로 "어느 것을 어느 것에" 라는 같은 형태(소스 리스트 /
타깃 리스트)를 쓰고, `Layer` 만 **같은 오브젝트의 레이어 사이**를 옮기므로 리스트가 하나다.

#### Copy Key

```
┌───────────────────────────────────────────────────┐
│ [Base]                    [Target]                │  ← 재사용 위젯 2개 (가로 2분할)
│ Select Base               Select Targets          │
│ ┌ QListWidget ┐           ┌ QListWidget ┐         │
│ │  src objs   │           │  tgt objs   │         │
│ └─────────────┘           └─────────────┘         │
│ Add|Del|Up|Down|Sort      Add|Del|Up|Down|Sort    │
│ Start [ 1 ]   End [ 24 ]                           │  ← 기본값 = 현재 playback 범위
│ Paste Option [ insert ▼ ]   [x] 1 -> n            │  ← insert / 1→n 기본 ON
│ ┌ Attributes ──────────────────────────────────┐ │
│ │ T [X][Y][Z]  R [X][Y][Z]  S [X][Y][Z]        │ │  ← v02.08~, T/R/S · 기본 모두 on
│ └──────────────────────────────────────────────┘ │
│ ┌ Reverse ─────────────────────────────────────┐ │
│ │ Translate [X][Y][Z]   Rotate [X][Y][Z]       │ │  ← 기본 모두 off
│ └──────────────────────────────────────────────┘ │
│ [ Copy Key ]                                      │
└───────────────────────────────────────────────────┘
```

- **Base / Target** (재사용 위젯 `JUN_mod_tsl_qt_v01`): `Select Base`/`Select Targets` 로 현재
  Maya 선택을 리스트에 채운다. Add/Del/Up/Down/Sort 와 "Number: N" 카운트, 리스트 항목 클릭 시
  씬 자동 선택까지 위젯이 내장한다. **Base[i] → Target[i]** 로 같은 인덱스끼리 복사하므로
  **두 리스트의 순서를 맞춰야** 한다(Up/Down/Sort 로 정렬). 단, 아래 **1 → n** 이 켜져 있고
  Base 가 하나면 순서를 맞출 필요가 없다.
- **Start / End**: 복사할 시간 범위(`cmds.copyKey time=(start,end)`). 빌드 시 현재 playback
  범위(`minTime`/`maxTime`)로 채워진다.
- **Rotate order 경고**(v02.55~): 복사할 짝 중 **rotate order 가 서로 다른** 것이 있으면 `Copy Key` 를
  누를 때 경고 팝업(`Rotate Order Mismatch`)에 짝마다 `Base (xyz) -> Target (zyx)` 를 보여 주고
  **Continue**(그대로 복사) / **Cancel**(중단, 기본 버튼 · Esc) 중에서 고른다. 같은 목록이 로그에도 남는다.
  회전 채널을 복사할 때만 묻는다(Attributes 에서 Rotate 를 다 끄면 묻지 않음).
- **Paste Option**: `cmds.pasteKey` 의 `option` 인자. **기본 `insert`**. 선택 가능값(10개):
  `insert`, `replace`, `replaceCompletely`, `merge`, `scaleInsert`, `scaleReplace`,
  `scaleMerge`, `fitInsert`, `fitReplace`, `fitMerge`.
- **1 → n** (v02.06~, **기본 ON**): Base 에 오브젝트가 **정확히 하나**일 때 그 키를
  **모든 Target** 에 복사한다. 컨트롤러 하나의 애니메이션을 여러 개에 뿌릴 때 쓴다.
  - **Base 가 2개 이상이면 켜져 있어도 아무 일도 하지 않는다** — 평소대로 `Base[i] → Target[i]`
    (`n→n`). 그래서 늘 켜 둬도 기존 작업 방식이 달라지지 않는다.
  - `1→n` 에서는 Base/Target **개수가 달라도 정상**이라 불일치 경고를 띄우지 않는다.
  - Reverse 축은 `1→n` 에서도 타깃마다 그대로 적용된다.
- **Attributes** (v02.08~, **기본 모두 ON**): 복사할 어트리뷰트를 축 단위로 고른다.
  Translate X/Y/Z · Rotate X/Y/Z · Scale X/Y/Z **9개**.
  - **9개가 모두 켜져 있으면 필터를 아예 걸지 않는다** — 예전처럼 Base 의 **애니메이션된
    어트리뷰트를 전부**(커스텀 어트리뷰트 포함) 복사한다. 그래서 기본값은 이전 동작 그대로다.
  - 하나라도 체크를 풀면 **체크한 어트리뷰트만** `cmds.copyKey(attribute=[...])` 로 복사한다
    (커스텀 어트리뷰트는 빠진다). 타깃의 **나머지 채널은 손대지 않는다**.
  - 고른 어트리뷰트에 Base 키가 하나도 없으면 클립보드가 비어 붙여넣기가 실패하므로
    그 쌍은 **건너뛰고** 로그에 skipped 로 적는다. 하나도 체크하지 않으면 경고만 띄운다.
- **Reverse**: 체크한 축은 붙여넣은 뒤 `timePivot=Start` 기준으로 값을 반전(`valueScale=-1`).
  Translate X/Y/Z, Rotate X/Y/Z 6개, 기본 모두 off.
  **위 Attributes 에서 체크를 푸른 축은 반전에서도 빠진다** — 복사하지도 않은 타깃의 기존 키를
  뒤집어 버리지 않도록.
- **Copy Key**: 복사 실행. 결과(처리한 쌍 수 / **매칭 모드(`1->n` · `n->n`)** / 사용한 옵션 /
  **복사한 어트리뷰트(`all attrs` 또는 이름 목록)** / 건너뛴 쌍 / 개수 불일치 경고)가 로그에 출력.
- **잠긴(Lock) 채널**(v02.57~): Target 에서 잠긴 채널은 **건너뛰고 안 잠긴 채널끼리만** 복사한다.
  로그에 `Locked on Target (skipped): translateY, ...` 로 남는다. `translate` 처럼 compound 를 잠근 것도 같다.
  Base 쪽 잠금은 상관없다(잠금은 값 쓰기만 막고 커브 복사는 된다). Target 채널이 전부 잠긴 짝은 skipped.
  Target 회전이 전부 잠긴 짝은 rotate order 경고에서 뺀다.
  - 이유: 마야의 노드 단위 `pasteKey` 는 잠금을 일관되게 지키지 않는다 — 잠긴 채널에 커브가 없으면 건너뛰지만
    **이미 커브가 있으면 잠금을 무시하고 그 커브에 붙여넣는다**(mayapy 2024 확인). 그래서 Target 에 잠긴 채널이
    하나라도 있으면 9축 전부 ON 이어도 채널 단위로 돌린다.

#### Layer — 애니메이션 레이어 사이 키 복사 · 잘라내기 (v02.13~)

```
┌───────────────────────────────────────────────────┐
│ [Objects]                                          │  ← 재사용 위젯 1개 (레이어만 바뀐다)
│ List Selected Objects                              │
│ ┌ QListWidget ┐                                    │
│ └─────────────┘  Add|Del|Up|Down|Sort              │
│ ┌ Anim Layers ─────────────────────────────────┐  │
│ │ From [ BaseAnimation ▼ ] <-> To [ LayerA ▼ ] │  │  ← <-> = 소스/대상 맞바꾸기
│ │                                    [Refresh] │  │
│ └──────────────────────────────────────────────┘  │
│ [ ] Limit to Time Range                            │  ← 기본 OFF = 모든 키
│ Start [ 1 ]   End [ 24 ]                           │  ← 위 체크가 꺼져 있으면 비활성
│ Paste Option [ replace ▼ ]   [ ] All Keyed Channels│
│ ┌ Channels ────────────────────────────────────┐  │
│ │ T [X][Y][Z]  R [X][Y][Z]  S [X][Y][Z]        │  │  ← 기본 모두 ON
│ │ Custom Channels                    Number: 0 │  │
│ │ ┌ QListWidget ┐  [List Attributes]           │  │
│ │ │  ikBlend    │  [Select All]                │  │
│ │ └─────────────┘  [Clear]                     │  │
│ │ Filter [                                   ] │  │
│ └──────────────────────────────────────────────┘  │
│ [ Copy Keys to Layer ]                             │
│ [ Cut Keys to Layer (Move) ]       [v] Keep Result │  ← v02.28~ Move 는 월드 결과 보존(기본 ON)
└───────────────────────────────────────────────────┘
```

- **왜 필요한가**: 마야의 `Ctrl+C` / `Ctrl+V` 는 붙여넣기가 **지금 선택된 레이어**로 간다.
  오브젝트가 여러 개면 어떤 채널이 어느 레이어로 갔는지 확인할 방법도 없어서, 레이어 사이
  키 이동이 사실상 손으로 하나씩 하는 작업이 된다. 이 탭은 **From / To 를 명시**하고
  **채널을 골라** 한 번에 처리한다.
- **Objects** (재사용 위젯 `JUN_mod_tsl_qt_v01`): `List Selected Objects` 로 현재 선택을 담는다.
  **오브젝트는 그대로이고 레이어만 바뀌므로 리스트가 하나**다(Copy Key 의 Base/Target 과 다르다).
- **From / To**: 씬의 애니메이션 레이어 목록. `BaseAnimation`(루트)이 맨 앞에 온다.
  처음 열면 **From = 애님 레이어 에디터에서 선택된 레이어**, **To = 그와 다른 첫 레이어**로
  맞춰진다. `<->` 로 둘을 맞바꾸고, `Refresh` 로 다시 훑는다.
  **`(current)` 항목은 없다** — 어디서 어디로 가는지가 이 기능의 전부라 "마야가 알아서" 가
  성립하지 않는다(Fill Keys 탭과 다른 점).
- **Limit to Time Range** (기본 OFF): 꺼져 있으면 그 채널 커브의 **모든 키**가 대상이다.
  켜면 `[Start, End]` 안의 키만 옮기고, **Cut 일 때 지워지는 것도 그 구간뿐**이다.
- **Paste Option**: `cmds.pasteKey` 의 `option`. **기본 `replace`** — Copy Key 탭의 기본값
  (`insert`, 마야 기본)과 **일부러 다르다.** 레이어를 옮길 때 원하는 것은 "그 구간을 이 커브로
  바꿔라" 이지, 대상 레이어에 이미 있던 키를 시간축으로 **밀어내는** 게 아니기 때문이다.
- **Channels** (기본 9개 모두 ON): Translate / Rotate / Scale × X/Y/Z.
  **Copy Key 와 달리 9개를 다 켜도 "전부" 라는 뜻이 아니다** — TRS 만 간다. 레이어 이동은
  채널(plug) 하나씩 처리해야 해서 "필터 없음" 경로가 없기 때문이다(아래 §7).
- **Custom Channels**: `List Attributes` 를 누르면 리스트업한 오브젝트 중 **소스 레이어에
  커브가 있는** 채널(9축 제외)만 나열한다. 옮길 게 없는 채널을 목록에 올려 봐야 고를 이유가
  없다. **From 을 바꾸면 목록이 지워진다** — 다른 레이어의 채널 목록을 그대로 두면 지금 소스에는
  없는 채널을 고른 채로 실행하게 되기 때문이다(로그에 다시 누르라고 적는다).
- **All Keyed Channels** (기본 OFF): 켜면 위 체크박스와 목록을 **무시하고**, 오브젝트마다
  **소스 레이어에 커브가 있는 채널 전부**를 옮긴다. 컨트롤러의 레이어 애니메이션을 통째로
  옮길 때 쓴다(켜면 Channels 그룹이 비활성화된다).
- **Copy Keys to Layer**: 소스 레이어의 키는 **그대로 두고** 대상 레이어에 붙여넣는다.
- **Cut Keys to Layer (Move)**: 붙여넣기에 **성공한 채널만** 소스 레이어에서 지운다.
  붙여넣기가 실패한 채널의 원본은 남는다 — 실패한 자리에서 키가 사라지지 않도록.
- **Keep Result**(v02.28~, 기본 ON, Move 전용): 옮긴 뒤에도 **최종 평가값(월드 위치·회전)이 같도록**
  한다. 끄면 예전처럼(마야 cut/paste 와 같이) 커브 값만 옮긴다 — 아래 상자 참고.
- 둘 다 **undo 한 항목**(`Ctrl+Z` 한 번)으로 되돌아간다.

> **Copy 는 값이 커브 그대로 간다.** 레이어 기여분을 다시 계산하지 않으므로 `BaseAnimation`(절대값)
> → additive 레이어로 **복사**하면 두 번 더해진다(마야의 복사/붙여넣기와 같은 규칙).
>
> **Move 는 v02.28 부터 결과를 보존한다.** 커브를 그대로 옮기고 잘라내기만 하면 월드가 달라지는데,
> 원인은 두 가지였다(mayapy 2024 실측, `tests/test_layer_key_move.py` 68/68).
> ① **커브를 다 지우면 blend 노드 입력에 지우던 순간의 값이 정적으로 남는다** — Base 커브는 맨 아래
> `animBlendNode*.inputA` 에, 레이어 커브는 그 레이어 노드의 `inputB` 에. 그래서 "Base 에만 키가 있는
> ctl 을 Base → a 로" 옮기면 **남은 정적값 + a 의 커브**가 돼 어긋난다(a → b 도 실측으로는 같은 이유로
> 어긋난다 — 잘라낸 순간의 값이 0 에 가까우면 눈에 안 띌 뿐). 마야 자체 `animLayer -extractAnimation`
> 도 같은 상태를 만든다. Keep Result 는 그 입력을 **identity**(0, Multiply 스케일은 1)로 되돌린다
> (override 소스는 identity 가 없으므로 `removeAttribute` 로 멤버에서 뺀다).
> ② **대상이 커브 없이 들고 있던 정적값을 붙여넣기가 덮는다** — a → Base 면 Base 정적값, Base → a 면
> a 멤버의 정적값. 그 값을 붙여넣은 키에 **합성**한다(`keyframe -r -vc`, Multiply 스케일은 `scaleKey -vs`).
> **Limit to Time Range** 이동은 `Bake > Merge Layers` 와 같은 경계 규칙 — 소스에 `s-1`·`s`·`e`·`e+1` 모양 보존
> 키(`setKeyframe -insert` + 탄젠트 fixed, 바로 바깥 이웃 키도 fixed) → 잘라낸 자리는 identity 키(`s` step · `e`),
> 대상에는 바깥 정적값 키(`s-1`·`e+1`). **정수 프레임은 전부 같고 구간 안팎 반 프레임도 같다** — `(s-1, s)` ·
> `(e, e+1)` 사이만 보간이 다르다. 부작용: 구간 경계에 키가 몇 개 생기고 경계 키 탄젠트가 fixed 가 된다.
>
> **정확히 안 되는 경우**는 로그 `Not exact:` 에 이유와 채널을 적는다 — 대상에 **이미 키가 있는 채널**
> (`replace` 로 덮인다 — 합치려면 `Bake > Merge Layers`), 레이어 **weight ≠ 1**, **by-layer 회전**에 0 아닌 회전을
> 합성해야 할 때(회전 합성은 축별 덧셈이 아니다 — 보통 Base 정적 회전이 0 이라 해당 없음), **override 소스를 구간으로**
> 자르기, 키 없는 **override 멤버**로 옮기기(이미 정적값으로 덮고 있었다), **visibility** 같은 Boolean/Enum 채널,
> 아래 레이어가 애니메이션된 override 소스.

#### Mirror Key

```
┌───────────────────────────────────────────────────┐
│ Mode  (•) Auto pair from selection  ( ) Manual list│
│ [Source]                  [Target]                │  ← 재사용 위젯 2개
│ ┌ QListWidget ┐           ┌ QListWidget ┐         │
│ └─────────────┘           └─────────────┘         │
│ [ Resolve Pairs from Selection ]                  │  ← Auto 모드에서 미리보기
│ Mirror Axis (•)X ( )Y ( )Z  Channels [v]T [v]R [ ]S│  ← Scale 은 기본 OFF
│ [v] Behavior (keep target local axes)             │  ← 기본 ON (새 방식)
│ Start [ 1 ] End [ 24 ]   Time (•)Source keys ( )Bake│
│ ┌ L / R Tokens (mirror_tokens.json) [접이식] ────┐│
│ │ ┌ Left │ Right ┐                                ││
│ │ │ _l   │ _r    │  ...                           ││
│ │ └──────┴───────┘                                ││
│ │ [Add Row][Remove Row][Save][Reload]             ││
│ └──────────────────────────────────────────────────┘│
│ [ Mirror Selected ]                               │  ← 구간 미러 (Start/End/Time 사용)
│ ┌ Current Frame ─────────────────────────────────┐ │
│ │ Keying (•) Per-channel (auto-key) ( ) Per-object│ │  ← 기본 Per-channel
│ │ [ Mirror Current Frame ]                        │ │  ← 현재 프레임만 미러
│ └─────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────┘
```

- **실행 대상은 항상 Source/Target 리스트** (v01.09~): Mirror 실행은 **씬 선택을 읽지 않고**
  리스트에 담긴 오브젝트만 처리한다. 먼저 **Select Source** 또는 **Resolve Pairs** 로 리스트를
  채운 뒤 실행한다.
- **Mode**:
  - **Auto pair from selection**(기본): **Source 리스트**의 컨트롤을 토큰으로 자동 페어링한다
    (Source 가 소스, 토큰으로 찾은 반대쪽이 타겟). Target 리스트가 이미 채워져(Resolve 등) 개수가
    맞으면 그 페어를 그대로 쓴다. **Resolve Pairs** 버튼은 현재 씬 선택을 토큰 페어링해 리스트를
    채워주는 보조 기능(선택 → 리스트).
  - **Manual list**: `Source[i] → Target[i]` 로 같은 인덱스끼리 직접 매칭(Copy Key 방식).
- **Source / Target** (재사용 위젯 `JUN_mod_tsl_qt_v01`): 실행 대상 리스트. **Select Source/Targets**
  로 씬 선택을 담거나, **Resolve Pairs** 로 자동 페어 결과를 채워 미리보기/수정할 수 있다.
- **Mirror Axis**: 월드 반사축(기본 **X** = YZ 평면, 좌우 대칭). 보통 캐릭터 좌우축이 월드 X.
  **Behavior 가 ON 이면 비활성**(behavior 모드는 반사축을 쓰지 않음).
- **Channels**: **Translate / Rotate / Scale** 그룹 토글(기본 T·R on, **S off**).
  회전만 미러하려면 Translate off.
  - **Scale (v02.16~) 은 미러하지 않고 값 그대로 복사한다.** 부호도 뒤집지 않는다 —
    크기는 좌우가 같아야 하는 값이고, 반사 행렬을 거쳐 다시 분해하면 축 순서에 따라
    **음수 스케일이나 셰어**가 섞여 들어온다. 그래서 `Behavior` 를 켜든 끄든 **소스의
    `scaleX/Y/Z` 채널 값이 그대로** 타겟에 들어간다(구간 미러 · 현재 프레임 미러 모두).
  - 셋 다 끄면 실행하지 않고 `[Warning] Enable Translate, Rotate and/or Scale.` 을 남긴다.
  - **Scale 만 켜고도 실행된다** — 스케일 애니메이션만 반대쪽에 옮기고 싶을 때 쓴다.
  - 잠긴 스케일 채널은 다른 채널과 똑같이 건너뛴다.
- **Behavior (keep target local axes)** (기본 **ON**, v01.08~): 반대쪽 컨트롤러의 **고유 forward/up
  축 방향을 보존**하며 미러한다(예: 왼쪽 위팔 up=+Y → 오른쪽 위팔이 자기 고유 up=−Y 를 유지).
  소스의 **로컬 채널 값을 타겟에 그대로 전달**하므로(반사축 무관) Maya `mirror joints` 의
  **Behavior** 세팅으로 만든 좌우 축 반전 리그에 맞는 결과다. **OFF** 면 기존 **순수 월드
  반사(orientation)** — 타겟도 월드 기준으로 정렬된다(up=+Y). 구간·현재 프레임 미러 둘 다 적용.
- **Start / End**: (구간 미러 전용) 미러 대상 시간 범위(기본 = 현재 playback 범위).
- **Time**: (구간 미러 전용) **Source keys**(기본, 소스의 실제 키 시점에만 기록 → 곡선·타이밍 보존) /
  **Bake**(범위 내 정수 프레임 전수 기록).
- **L / R Tokens**: 공용 `Framework/rules/mirror_tokens.json` 의 좌/우 토큰 쌍 편집 테이블.
  **다른 툴(`A00145_RigConnect` Mirror 탭)과 같은 파일**이라 여기서 고치면 그쪽에도 적용된다.
  **Add/Remove Row** 로 행 추가·삭제, **Save** 로 JSON 기록, **Reload** 로 다시 읽기.
  기본 4쌍(`_l/_r`, `_L/_R`, `_lf/_rt`, `Left/Right`). 새 네이밍은 행 추가만으로 지원.
- **Mirror Selected**: **구간 미러** 실행(Start/End/Time 사용). 결과(처리한 페어 수 / 반사축 /
  건너뛴 페어)가 로그에 출력.
- **Current Frame (v01.06~)**: **현재 타임라인 프레임 1곳**만 미러하는 별도 동작
  (Start/End/Time **미사용**). Mode·Mirror Axis·Channels 는 위 설정을 공유한다.
  - **Keying**:
    - **Per-channel (auto-key)**(기본): autoKeyframe 처럼 **키(애니메이션 커브)가 있는 채널만**
      현재 프레임에 키를 갱신하고, **키가 없던 채널은 `setAttr` 로 포즈만**(키 생성 안 함).
    - **Per-object**: 타겟의 대상 채널 중 **하나라도 애니가 있으면 선택 채널 전부** 현재 프레임에
      키(없던 채널엔 커브 신규 생성). 애니가 전혀 없으면 전부 포즈만.
  - **Mirror Current Frame**: 실행. 결과(`... at frame N (axis: X; keyed K, posed P).`)가 로그에 출력.

#### Follow

```
┌───────────────────────────────────────────────────┐
│ [Target]                  [Follower]              │  ← 재사용 위젯 2개 (가로 2분할)
│ Select Targets            Select Followers        │
│ ┌ QListWidget ┐           ┌ QListWidget ┐         │
│ │  tgt objs   │           │  flw objs   │         │
│ └─────────────┘           └─────────────┘         │
│ Add|Del|Up|Down|Sort      Add|Del|Up|Down|Sort    │
│ Start [ 1 ] [Get Current]  End [ 24 ] [Get Current]│  ← 기본값 = 현재 playback 범위
│ Channels [v] Translate [v] Rotate [ ] Scale       │  ← 기본 T·R (Scale off)
│ Options [v] Maintain Offset [ ] Point [ ] 1 <- n  │  ← 기본 Offset on(v02.24~), 나머지 off (Point 는 Offset+Translate 일 때만)
│ Blend (0..1) [ 1.0 ]  [====슬라이더 0..100====]   │  ← LineEdit ↔ Slider 동기화, 기본 1.0
│ [ Match Follow ]                                  │
└───────────────────────────────────────────────────┘
```

- **Target / Follower** (재사용 위젯 `JUN_mod_tsl_qt_v01`): `Select Targets`/`Select Followers` 로
  현재 Maya 선택을 리스트에 채운다. **n<-n(기본)** 은 **Target[i] → Follower[i]** 로 같은 인덱스끼리
  매칭하므로 **두 리스트의 개수와 순서를 맞춰야** 한다(개수가 다르면 경고 후 중단). Add/Del/Up/Down/Sort
  와 "Number: N" 카운트, 항목 클릭 시 씬 자동 선택은 위젯이 내장한다.
- **Start / End**: 매치 키를 구울 시간 범위(정수 프레임 전수). 기본값 = 현재 playback 범위. 옆의
  **Get Current** 버튼을 누르면 **현재 Maya 프레임**(`currentTime`)으로 해당 입력란을 갱신한다.
- **Channels**: 매치/블렌드할 채널 그룹(**Translate / Rotate / Scale**). 기본 **T·R on, Scale off**.
- **Maintain Offset**: 체크 시 **start 프레임에서 측정한 target↔follower 상대 거리·회전을 매 프레임
  유지**한다(`parentConstraint maintainOffset=True` 와 동등, 컨스트레인트 노드 없는 행렬 연산). **기본 켜짐**
  (v02.24~, 그 전엔 꺼짐). 끄면 offset 0 으로 target 과 정확히 일치한다.
- **Point**(v02.23~): Maintain Offset 의 **위치**를 `pointConstraint maintainOffset=True` 처럼 맞춘다.
  끄면(기본, 예전 동작) offset 이 `parentConstraint` 처럼 target 회전을 따라 돌아서, Translate 만 켜도
  follower 가 **target 둘레를 공전**한다. 켜면 start 프레임의 위치 차이를 follower 부모 공간에서 그대로
  더하므로 target 이 돌아도 거리 방향이 바뀌지 않는다.
  - **Maintain Offset + Translate** 가 켜져 있을 때만 켤 수 있다(그 밖에는 결과가 같다 — offset 이 없으면
    둘 다 target 위치 그대로).
  - Rotate 를 같이 켜면 회전은 예전과 같다 = `orientConstraint maintainOffset=True`. 즉 Point + Rotate =
    point + orient 컨스트레인트 두 개를 건 것과 같다.
  - 로그에 `offset, point translate` 로 표기된다.
- **1 <- n**: 체크 시 **target 1개를 모든 follower 가 추종**한다(target 이 정확히 1개가 아니면 경고 후
  중단). 끄면 **n<-n**(인덱스 1:1, 기본). 체크하면 두 리스트 개수가 달라도 된다.
- **Blend (0..1)**: 원본 follower 애니메이션과 매치 결과의 혼합 비율. **0 = 원본 유지(아무것도 안 함)**,
  **1 = 매치로 완전히 덮어쓰기**(기본), **0.5 = 반반**. LineEdit 와 0~100 슬라이더가 동기화된다.
  위치/스케일은 선형 보간, 회전은 쿼터니언 **slerp**(최단호)로 섞는다.
- **애니메이션 레이어**: 현재 **선택된 애니 레이어**가 있으면 그 레이어에 키가 들어간다(override/additive
  자동 판별). 선택된 레이어가 없거나 BaseAnimation 이면 베이스 커브에 키를 굽는다. blend 는 항상 **키
  값에 베이크**되며(레이어 weight 는 1 유지), follower/프레임마다 독립적이다.
- **Match Follow**: 실행. 도는 동안 **진행 팝업**(v02.54)이 뜬다 — 게이지(follower × 프레임) + 세부 줄
  `Follower k/N : 이름` + 경과 시간. 닫기 버튼이 없고 끝나면 저절로 닫힌다. 결과(매치한 follower 수 / 구간 /
  프레임 수 / blend / 사용 레이어 / skip)와 걸린 시간 `(3.4s)` 가 로그에 출력.

### 5.7 Bake 탭 — 결과를 키로 굽는다

구동(컨스트레인트·리그)을 **키로 확정**하는 카테고리다.

#### Bake

```
┌───────────────────────────────────────────────────┐
│ [Bake List]                                       │  ← 재사용 위젯 JUN_mod_tsl_qt_v01
│ Select Objects                                    │     (Select/Add/Del/Up/Down/Sort 내장)
│ ┌ QListWidget ┐                                   │
│ │  ctrl objs  │                                   │
│ └─────────────┘                                   │
│ Range (•) Current timeline  ( ) Custom range      │  ← 라디오 2택 (기본 = Current timeline)
│ Start [ 1 ]   End [ 24 ]                           │  ← Custom 일 때만 활성 (기본 playback 범위)
│ Channels [v] Translate [v] Rotate [ ] Scale       │  ← 기본 T·R
│ [v] Keep constraints (insert blend)               │  ← 기본 ON → 컨스트레인트 유지
│ [v] Simulation                                    │  ← 기본 ON
│ [ Bake List ]                                     │
└───────────────────────────────────────────────────┘
```

- **Bake List** (재사용 위젯 `JUN_mod_tsl_qt_v01`): `Select Objects` 로 현재 씬 선택을 리스트에
  채운다. **베이크 대상은 이 리스트의 항목**이며 씬 선택이 아니다(리스트가 비면 아무것도 안 굽힌다).
  Add/Del/Up/Down/Sort 와 "Number: N" 카운트, 항목 클릭 시 씬 자동 선택은 위젯이 내장한다.
- **Range**: 베이크 구간 소스.
  - **Current timeline**(기본): 현재 타임라인 플레이백 범위(`playbackOptions` min/maxTime)로 굽는다.
    이때 Start/End 입력칸은 비활성.
  - **Custom range**: Start/End 입력칸이 활성되고, 직접 입력한 구간으로 굽는다(기본값 = 현재 playback 범위).
- **Channels**: 베이크할 채널 그룹(**Translate / Rotate / Scale**). 기본 T·R on, Scale off.
- **Keep constraints (insert blend)** (기본 **ON**): 베이크 대상이 컨스트레인트로 구동 중일 때
  동작을 정한다. **ON = 컨스트레인트 유지**(Maya 가 `pairBlend` 삽입 → `blendParent1` 로 컨스트레인트↔키
  전환). **OFF = bake down**(구동을 끊고 키만 남김). 내부적으로 `bakeResults` 의
  `disableImplicitControl` 에 반대로 매핑된다(ON → `False`).
- **Simulation** (기본 ON): `bakeResults(simulation=True)` — 프레임 순차 평가(컨스트레인트/익스프레션
  의존 리그에 안전). 순수 FK 라면 꺼서 가속할 수 있다.
- **Bake List**: 베이크 실행. 결과(개수 / 구간 / 프레임 수 / 컨스트레인트 kept·baked down · 걸린 시간)가 로그에 출력.
  - **진행 팝업**(v02.63~): 굽는 동안 게이지가 프레임마다 움직인다. 단계는 실제로 도는 것만 보인다 —
    `Baking`(레이어 없는 오브젝트) · `Baking layered objects`(애니메이션 레이어 오브젝트) · `Baking range blend objects`
    (Locator 구간 블렌드 오브젝트) · `Simplifying`(Smart bake).
- **구간 밖 키 보존**(v02.51~): [Start, End] 만 구워도 **그 밖의 기존 키는 그대로**다 — 애니메이션 레이어에 든 오브젝트도.
  - 레이어에 든 오브젝트는 `bakeResults` 를 쓰지 않는다(마야가 Base 커브를 구간 키만 남기고 바꾸고, 합성값을 Base 에 써서 위 레이어를
    이중 계산했다). 대신 컨스트레인트가 켜진 채 매 프레임 값을 재고, 채널마다 **그 채널을 정하는 레이어**(덮는 맨 위 override 레이어,
    없으면 BaseAnimation)에 구간 안만 다시 키를 찍는다(마야가 위 레이어를 빼서 역산). 다른 레이어 커브 · 구간 밖 키는 건드리지 않는다.
    로그에 `N in animation layers: baked through the layers, keys outside [s-e] kept.`
  - 잠긴 레이어가 정하는 채널은 건너뛰고 경고한다.
  - **Smart bake** 는 매 프레임 구운 뒤 **구간 안 키만** 직선으로 대신할 수 있는 만큼 지운다(Tolerance = 채널 단위 — 이동은 씬 단위,
    회전은 도). 예전(마야 `-smart`)은 구간 밖 값까지 바꿨다.
  - **키가 없던 채널**은 마야 기본대로 구간 안에만 키가 생기고, 구간 밖에서는 구운 끝값을 잇는다(컨스트레인트를 거는 순간 원래 값이
    pairBlend 에서 0 이 되어 되살릴 수 없다). 원래 값을 지키려면 컨스트레인트 전에 그 채널에 키를 하나 찍어 둔다.
  - 시험 `tests/test_bake_layers.py` 19/19.

#### Locator — LOC + Anim, 오브젝트를 따라가는 로케이터 베이크 (v02.36~)

마야에서 `_SmartLayer` 패키지로 쓰던 **`LOC + Anim`** 버튼(선택한 오브젝트마다 로케이터를 만들어 현재 타임라인 구간을
베이크)을 새로 만든 것이다. 원래 버튼이 가끔 답답하거나 오류가 나서 다시 만들었다(사용자 요청 2026-11-03).

```
┌──────────────────────────────────────────────────────────┐
│ [Locator List]  Select Objects / Add / Del / Up / Down / Sort │  ← 공용 TSL. 대상은 이 리스트(씬 선택 아님)
│ ┌ Frame Range ──────────────────────────────────────────┐│
│ │ Start [ 1 ][Get Current]  End [ 120 ][Get Current] [Get Sel Range] ││  ← 공용 timeRange, 처음 값 = 타임라인
│ │ [Get Timeline]                                        ││  ← Start / End = 재생 구간
│ └───────────────────────────────────────────────────────┘│
│ Channels [v] Translate [v] Rotate [ ] Scale               │
│ [v] Euler Filter  [v] Select Locators                     │
│ [ ] Fast - parents don't move                             │  ← v02.56, 기본 끔
│ [ ] Constrain Objects to Locators ────────────────────────┐│  ← v02.37, 그룹 체크 = 켜기(기본 끔)
│ │ [v] Parent  [ ] Point  [ ] Orient  [ ] Scale            ││
│ │ [v] Blend only in Frame Range                           ││  ← v02.58 · v02.61, 기본 켬
│ └─────────────────────────────────────────────────────────┘│
│ [ LOC + Anim ]                                            │
└──────────────────────────────────────────────────────────┘
```

- **Locator List**: `Select Objects` 로 씬 선택을 담는다. 셰이프가 담겨 있으면 그 부모 트랜스폼, 같은 노드는 한 번만,
  씬에 없는 항목은 건너뛰고 로그에 적는다. 담은 뒤 리네임돼도 UUID 로 맞는 노드를 찾는다.
- **Frame Range**: `Get Current` = 그 칸에 현재 프레임, `Get Sel Range` = 그래프 에디터 등에서 **고른 키의 첫 · 마지막 프레임**을
  두 칸에, `Get Timeline` = 재생 구간. 처음 열 때 값은 타임라인.
- **Channels**: Translate · Rotate(기본) · Scale. Scale 은 월드 스케일을 따라간다(부모 스케일 포함).
- **LOC + Anim**: 오브젝트마다 로케이터 **`<이름>_LOC`**(네임스페이스 · 경로를 뺀 이름, 이미 있으면 마야가 끝 숫자) 를
  **월드 최상위**에 만들고 회전 순서를 원본과 맞춘 뒤 구간을 굽는다. 베이크 동안 **진행 팝업** — `Creating locators` →
  `Baking`(프레임마다 `Frame n / End`) → `Cleaning up`. 끝나면 로그에 개수 · 구간 · 걸린 시간. **Undo 한 번**에 전부 사라진다.
- **Fast - parents don't move**(v02.56~, 기본 끔): **씬을 재생하지 않고** 굽는다. 오브젝트의 부모 쪽 행렬은 Start 에서
  **한 번만** 읽고, 프레임마다는 오브젝트 **자기 행렬만** 읽어 곱한다 — 장면의 나머지(다른 캐릭터 · 디포머 등)는 평가하지 않는다.
  키는 여전히 **매 프레임** 찍으므로 정수 프레임 값은 일반 베이크와 같다.
  - **부모가 움직이지 않는다는 것은 사용자가 정한다.** 그룹에 컨스트레인트나 다른 노드가 연결돼 있어도 실제로는 안 움직이는
    경우가 있어서, 툴은 연결을 보고 막지 않는다. 부모가 구간 안에서 움직이면 결과는 **Start 프레임에서만** 맞다 — 그때는 끈다.
  - 무거운 씬일수록 차이가 크다(마야는 기본 병렬 평가라 일반 베이크가 프레임마다 장면 전체를 평가한다).
    헤드리스 측정: 변형 메시 4개 씬, 컨트롤 5개 × 300f — 일반 0.87 s / Fast 0.14 s. Fast 는 장면 무게와 무관하다.
  - 씬 시간을 옮기지 않는다(시간 변경 콜백 0 회). Undo · Redo 한 번.
- **Constrain Objects to Locators**(v02.37~, 기본 끔): 베이크가 끝나면 거꾸로 **각 로케이터가 자기 오브젝트를 구동**하도록
  컨스트레인트를 건다(`Constraining` 단계가 팝업에 추가). 로케이터를 움직여 원본을 조종하는 용도.
  - 종류: **Parent**(기본) · Point · Orient · Scale. Parent 와 Point / Orient 는 같은 채널을 다투므로 하나를 켜면 다른 쪽이 꺼진다. Scale 은 함께 쓸 수 있다.
  - **Start 에서 오프셋 유지**(v02.62~) — 구간 안에서 오브젝트 월드 위치 · 회전이 그대로다. 오브젝트의 원래 키는 지우지 않는다(translate · rotate 는 pairBlend 를 거쳐 컨스트레인트가 덮는다).
    v02.61 까지는 오프셋 없음(`mo=False`)이라 **Freeze 한 컨트롤러(피벗 ≠ 원점) · 옮긴 피벗 · rotateAxis** 가 있으면 구간 안에서 어긋났다
    (parentConstraint 는 오브젝트의 회전 피벗을 로케이터에 붙이고 rotateAxis 를 무시한다). 레이어 · 움직이는 부모 그룹만으로는 어긋나지 않는다.
  - **로케이터 위치 = 컨트롤러의 회전 피벗**(v02.62~, Fast 포함). 예전엔 worldMatrix 원점이라 Freeze 한 컨트롤러는 로케이터가 월드 원점 쪽에 생겼다.
  - 한계: 부모 그룹이 **비균일 스케일**이면 월드 행렬의 shear 를 로케이터로 옮길 수 없어 약간(0.3 정도) 어긋난다.
  - 굽지 않은 채널의 종류는 실행 전에 막는다(Point = Translate, Orient = Rotate, Scale = Scale 을 Channels 에서 켜야 한다).
  - **축 단위 건너뛰기**: 잠긴 축, 키가 아닌 것(다른 컨스트레인트 · 연결)이 구동하는 축은 그 축만 빼고 걸고 로그에 `[Warning]`.
    ★ **Scale 은 키가 있는 축도 건너뛴다** — scale 에는 pairBlend 가 없어 키 있는 채널에 scaleConstraint 가 실패한다(마야 Constrain > Scale 도 같다).
  - **애니메이션 레이어**(v02.58~ · v02.61): BaseAnimation 말고 다른 레이어에도 키가 있는 컨트롤러도 걸린다 — 마야가 레이어 결과 뒤에
    pairBlend 를 끼운다. v02.57 까지는 레이어 채널을 "키가 아닌 구동" 으로 보고 전 축을 건너뛰어 컨스트레인트가 0 개였다. **새 레이어는 만들지 않는다.**
  - **Blend only in Frame Range**(v02.58~, **기본 켬**): 컨스트레인트가 **Start ~ End 에만** 영향(blend 1), 밖은 **원래 움직임**.
    컨스트레인트가 오브젝트에 만든 블렌드 attr(`blendParent1` · Point 는 `blendPoint1` · Orient 는 `blendOrient1`)에 step 키
    `Start-1 = 0 · Start = 1 · End = 1 · End+1 = 0`.
    - 컨스트레인트 **타깃 웨이트**가 아니라 이 attr 이다 — 타깃 웨이트 0 은 원래 움직임이 아니라 rest 자세로 간다(실측).
    - 키가 하나도 없는 오브젝트는 pairBlend 가 안 생기므로, 먼저 **지금 값으로 키를 하나** 넣는다(움직임은 그대로).
    - **Scale** 은 블렌드 attr 이 없어 구간을 못 나눈다 — 전 프레임 + `[Warning]`.
    - 끄면 전 프레임에서 컨스트레인트(블렌드 키 없음).
  - **로케이터 움직임을 키로 남기기**: 구간 블렌드 상태로 **Bake > Bake** 에서 같은 Start / End 를 굽고 → **로케이터를 지운다**(컨스트레인트도 같이 지워진다).
    키만으로 같은 움직임이 남고, 구간 밖 키 · 다른 애니메이션 레이어는 그대로다(v02.61, 아래 Bake 의 "구간 블렌드 오브젝트").
    (v02.58 의 `LOC_Constraint` override 레이어 방식과 v02.59 `Bake to Keys` 버튼은 이 방식으로 바꾸며 뺐다 — 레이어 오브젝트는
    Bake 탭이 맨 위 override 레이어 = `LOC_Constraint` 에 키를 찍어, 레이어를 지우면 키도 사라졌다.)

#### Counter Layer — 상위 레이어가 바꾼 월드 위치·회전 되돌리기 (v02.26~)

```
┌──────────────────────────────────────────────────────────┐
│ [Counter List]                                           │  ← JUN_mod_tsl_qt_v01 — 월드를 유지시킬 오브젝트(발)
│ Select Objects                                           │
│ ┌ Counter These Layers ──────────────── [Refresh] ┐      │  ← 체크 목록(JUN_mod_checkList_qt_v01, 다중 체크)
│ │ [ ] lyr_01  [ ] lyr_02  [v] lyr_glo              │      │     기본 체크 = 에디터에서 선택된 레이어. Base 제외
│ └──────────────────────────────────────────────────┘      │
│ Range (•) Current timeline  ( ) Custom range             │
│ Start [ 0 ]  End [ 200 ]                                  │  ← Custom 일 때만 활성
│ Channels [v] Translate [v] Rotate          Step [ 1 ]    │  ← Stationary 모드에선 Step 비활성(매 프레임)
│ Hold (•) Everywhere  ( ) Stationary spans only           │  ← v02.29~ 모드 라디오
│   Still tolerance [0.100] units [0.50] deg  Min span [2] f│  ← Stationary 일 때만 활성
│   Anchor [Touchdown ▾]  Blend [By travel ▾] [Preview Spans]│
│ New layer [ lyr_glo_counter               ]              │  ← 비우면 `<layer>_counter`(Stationary 는 `_plant`)
│ [v] Zero outside range [v] Skip unchanged objects [v] Select new layer │
│ [ Create Counter Layer ]                                 │
└──────────────────────────────────────────────────────────┘
```

**상황**: `global_ctl > foot_l_ctl, foot_r_ctl`. 발은 additive 레이어 `lyr_01…n` 에 키가 있고, 나중에
`global_ctl` 만 든 `lyr_glo` 에 위치·회전 키를 찍었다 → 발의 **월드**가 `lyr_glo` 이전과 달라진다.
**하는 일**: `lyr_glo` 는 그대로 두고, 발의 월드 위치·회전이 **`lyr_glo` 를 뮤트한 상태와 같아지도록**
발에 키를 찍은 **새 additive 레이어 하나**를 스택 맨 위에 만든다. 마야 `bakeResults -resolveWithoutLayer` 는
**어트리뷰트 단위**라 부모가 바뀐 이 문제엔 쓸 수 없다(발의 로컬 값은 전후가 같다).

- **Counter List**: 월드를 유지시킬 오브젝트(발). **글로벌 컨트롤이 아니다.**
- **Counter These Layers**: 되돌릴 레이어들(부모를 움직인 레이어). 처음엔 **에디터에서 선택된 레이어**가 체크된다.
  여러 개를 체크하면 그 레이어들을 전부 뮤트한 상태가 "이전" 이다. BaseAnimation 은 목록에 없다(뮤트 불가).
  `Refresh` 는 체크를 유지한다.
- **Range**: Bake 와 같다. **구간은 애니메이션 전체를 덮는 것이 보통**이다(아래 Zero outside range).
- **Channels**: Translate / Rotate(기본 둘 다). 스케일은 v1 미지원 — 글로벌이 스케일을 바꾸면 로그에
  `the world SCALE also changed` 를 적는다(위치·회전만 복원).
- **Step**(기본 1): N 프레임마다 키. **1 이 아니면 키 사이 프레임이 어긋난다**(실측: 2 프레임마다 2.5e-3,
  드라이버 키에만 찍으면 0.95 유닛). 가속 수단이 아니라 "의도적으로 거친 키" 옵션이다.
- **New layer**: 새 레이어 이름. 이미 있으면 마야가 번호를 붙이고 로그가 실제 이름을 알려 준다.
- **Zero outside range**(기본 ON): Start−1 / End+1 에 **0 키**를 둬 구간 밖에 영향이 없게 한다.
  끄면 보정 커브가 끝값을 유지해 구간 밖에서 발이 어긋난다.
- **Skip unchanged objects**(기본 ON): 글로벌이 월드를 바꾸지 않은 오브젝트(움직인 부모 아래가 아닌 것)는
  키를 남기지 않고 레이어 멤버에서도 뺀다.
- **Select new layer**(기본 ON): 끝나면 새 레이어만 선택(마야 Merge Layers 관례).
- **Hold**(v02.29~): **Everywhere**(기본) = 모든 프레임에서 월드를 "레이어 없을 때" 로 되돌린다(발이 처음 자리로).
  **Stationary spans only** = 체크한 레이어를 뮤트했을 때 오브젝트가 **정지하던 구간(땅을 짚은 발)에서만** 월드를 한
  포즈로 고정하고, 움직이는 구간이 그 차이를 흡수한다 — 발은 사이사이 글로벌을 따라가고 **End 에서는 레이어 결과와
  정확히 같다**(최종 위치 유지, 미끄럼만 제거). Step 은 이 모드에서 무시(매 프레임 키). 기본 이름 `<layer>_plant`.
  - **Still tolerance**(0.1 유닛 / 0.5°): 이전 프레임 대비 월드 위치·회전 변화가 둘 다 이보다 작으면 "정지". 체크한
    채널만 본다(Rotate 끄면 회전 무시). **Min span**(2f): 이보다 짧은 정지는 이동으로 친다.
  - **Anchor**: 정지 구간 안에서 발이 서 있을 자리 = 레이어 켠 상태의 **Touchdown**(첫 프레임, 기본 — 닿은 자리에
    그대로) / **Middle**(가운데 — 앞뒤가 반씩 흡수, 변형 최소) / **Lift-off**(끝 프레임) 월드 포즈. 구간이 Start/End 에
    걸치면 앵커는 그 경계로 강제된다(경계에서 델타 0 이어야 범위 밖과 이어진다).
  - **Blend**: 정지 구간 사이(그리고 Start → 첫 구간, 마지막 구간 → End)의 델타 분배. **By travel**(기본) = 레이어
    없을 때 오브젝트 자신의 이동량 비례 — 원래 멈춰 있던 프레임은 보정도 멈춘다 / **Ease**(smoothstep) / **Linear**.
  - **Preview Spans**: 레이어를 만들지 않고 지금 톨러런스로 찾은 구간을 로그에(`foot_l_ctl: 4277-4282 (6f), …`).
    톨러런스 조정은 이걸 보고 한다.
  - 정지 구간이 없는 오브젝트(`No stationary span`) · 범위 전체가 정지인 오브젝트(`Stationary for the whole range`)는
    경고와 함께 건너뛴다(멤버에서 제외).
- **Create Counter Layer**: 실행. **진행 팝업**이 늘 뜬다(v02.64~, 예전엔 오브젝트 × 프레임 > 2000 일 때만) — 게이지와
  지금 하는 일(`Detecting still spans` · `Sampling` · `Keying frame`), 끝나면 로그에 걸린 시간(실측 0.9 ms/단위 → 50 컨트롤 ×
  1000 프레임 ≈ 44 s). **단일 Undo.** 실행 중 Auto Keyframe 을 잠깐 끈다(`xform` 이 setAttr 라 자체 키가 생기는 것을 막음).

**정확도(Everywhere)**: 정수 프레임은 **모든 프레임에서 월드가 완전히 같다**(mayapy 실측 1e-14). 프레임 사이는 보간이라 1e-3
정도 다르다(베이크와 같은 성질). 회전은 `xform` 이 돌려준 오일러의 **동치해 중 지금 로컬 회전에 가까운 것**을 골라
커브가 연속이다(270° 회전 드라이버에서 프레임 사이 점프 23°). 발이 되돌릴 레이어의 멤버이기도 하면 그 기여까지
되돌아간다(로그에 노트).

**정확도(Stationary)**: 정지 구간 안은 앵커 포즈와 **≤ 2e-6**(쿼터니언 왕복), **Start · End · 범위 밖은 레이어 결과와
완전히 같다(0)**. 움직이는 구간은 레이어 결과에서 최대 \|델타\|(앵커 Touchdown/Lift-off 는 구간 미끄럼량, Middle 은 그
절반)만큼 벗어나되 프레임 간 이동량 분포는 보정 전과 같다(실제 씬 두 발: 스파이크 없음). 글로벌이 **회전**해도 같다
(회전 델타는 발 자신의 위치 기준으로 적용).

**건너뛰는 것 · 거부**: 잠긴 채널 / 컨스트레인트·익스프레션으로 구동되는 채널은 **건너뛰고 경고**(키가 결과에 안 나타난다).
되돌릴 레이어가 **뮤트** 상태(되돌릴 게 없다) · **solo** 레이어 존재 · BaseAnimation 체크는 거부.

**메모리**: 스냅샷을 구간 전체로 들고 있지 않고 **200 프레임 청크**로 "뮤트 → 스냅샷 → 뮤트 해제 → 키 → 버림" 을
반복한다. 메모리 상한 = 청크 × 오브젝트 × 16 double 로 **구간 길이와 무관**하다(청크마다 보정 레이어도 함께 뮤트해
앞 청크 키의 외삽이 스냅샷을 오염시키지 않게 한다).

> 계획서: [`plans/A00110_animTool_V02_counter_layer_plan.md`](plans/A00110_animTool_V02_counter_layer_plan.md) ·
> Stationary 모드 [`plans/A00110_animTool_V02_counter_layer_stationary_plan.md`](plans/A00110_animTool_V02_counter_layer_stationary_plan.md)
> (실제 씬 실측) · 회귀 시험 `tests/test_counter_layer.py`(mayapy, 92 항목). `_SmartLayer` 는 코어가 컴파일 `.pyc` 라 디컴파일 없이
> 사용자 노출 설명문만 참고했다 — "레이어 켜고/끄고 비교" 원리와 World Space 개념.

#### Fix Sliding — 정지 구간마다 Shift+A (Hold + Layer Blend Key) (v02.48~)

발 IK 처럼 모캡이 구워진 컨트롤에서 **땅을 짚는 동안의 미끄러짐**을 없앤다. 구간을 손으로 고르고 Shift+A 를 누르던 일을
정지 구간마다 자동으로 한다. 계획서 [a00110_fix_sliding_plan.md](plans/a00110_fix_sliding_plan.md).

```
                                                  [ Expand ]   ← v02.49 별도 창 (늘 위)
[Fix Sliding List  (TSL)                    ]
Frame Range  [Start][End]  Get Current · Get Sel Range · [Get Timeline]
Speed   Components [x]X [x]Y [x]Z   Smooth interval [5 f]   Threshold [2.00 % of max speed]
Spans   Merge gap (G) [4 f]   Min span (M) [3 f]
Keys    [x]Translate [x]Rotate
        [x] Layer Blend Key
            Layer [AnimLayer1  v] [Refresh]            ← v02.49 이 탭에서 고른다
            Frames before (N) [5 f]
            Axes / values: Key > Pose Key (incl. Current).
            [x] Clamp blend start to the previous span
            [x] Lock the layer through each span (key at b)
        [x] Debug speed curves (<object>_debug_speed)
[ Preview Spans ]  [ Fix Sliding ]
```

1. **속도** — 오브젝트마다 [Start, End] 의 **월드 위치** 프레임당 이동 거리(체크한 축만, 세로축을 끄면 수평 속도). 시간을 실제로 옮기며 잰다
   (레이어가 있으면 `getAttr -time` 은 Base 값만 준다).
2. **스무딩** — Smooth interval 프레임 중심 이동 평균(1 = 안 함).
3. **정지** — 스무딩 속도 < **Threshold % × 그 오브젝트의 최대 스무딩 속도** 인 연속 프레임 = 구간 [a, b]. 좋은 모캡 1~2 %, 나쁜 데이터 15 %+.
4. **Merge gap (G)** — 이웃 구간 사이 움직인 프레임이 G 이하면 한 구간(노이즈로 접지가 잠깐 끊긴 경우). 0 = 안 합침.
5. **Min span (M)** — 길이 `b − a + 1` 이 **M 보다 긴** 구간만 고친다. 짧은 건 노이즈로 보고 둔다.
6. **구간마다 (시간순)** — "그 구간의 translate / rotate 키를 고르고 Layer Blend Key 를 켠 채 Shift+A" 와 같다:
   - **Hold**: Hot Key > Main `Run only when viewing` 레이어(기본 BaseAnimation)의 T/R 커브에서 [a, b] 안 키를 첫 키 값으로 평평하게.
   - **Layer Blend Key**: 이 탭의 **Layer · Frames before (N)**(v02.49~, 처음 값 = Hot Key > Main, 콤보를 펼치면 목록 갱신 —
     여기서 바꿔도 Hot Key > Main 설정은 그대로), 축 · 값은 **Key > Pose Key(Current 포함)**, 기준 a = 구간 안 첫 키.
     Hot Key > Main 의 `Layer Blend Key` 체크와 보기 조건은 **필요 없다**(이 탭의 체크가 정한다).
   - **Clamp**(대안 A): 블렌드 시작(a − N)을 **앞 구간 끝보다 앞으로 가지 않게** — 고정된 앞 구간 안에서 레이어가 움직이기 시작하지 않는다.
   - **Lock**(대안 D): 구간 끝 b 에도 a 와 **같은 레이어 값** + flat 탄젠트 — 구간 내내 레이어 값이 상수. 구간 안에 원래 레이어 키가 있으면
     지우지 않고 메시지로 알린다.
   - G=0 · Clamp 끔 · **Lock 켬**이면 **순수 Shift+A** 결과와 같다(시험으로 키 값 1e-9 대조). v02.52 부터 Shift+A 도 b 에 키를 찍으므로(= Lock).
7. **Debug** — v02.49~ **리스트의 오브젝트마다 노드 하나** `<이름>_debug_speed`(이름의 `:` 등은 `_`, 예: `origin_KANA_Cage_CH_l_foot_xx_ctl_debug_speed`)를
   새로 만들고 커브 넷: `speed`(원래, **흰색**) · `smooth`(스무딩, **밝은 하늘색**) · `threshold`(**빨간색**) · `result`(결과, **초록색**).
   노드를 선택하면 그래프 에디터에 그 색으로 보인다(`source` 어트리뷰트 = 원본 오브젝트, `info` = 설정).
   `result` 는 Fix Sliding 뒤 **다시 잰 실제 속도**(Preview 는 예측). 노드는 undo 에 안 들어간다(Ctrl+Z 뒤에도 비교용으로 남음).
   v02.50~ 노드 · 커브는 **지우지 않고 재사용**한다(키만 갈아 끼움). 예전 버전은 지우고 새로 만들었는데, 그 커브가 그래프 에디터에 떠 있는 채로
   두 번째 실행을 하면 마야가 죽었다(아래 주의). v02.48 의 단일 `_debug_speed` 와 리스트에서 뺀 오브젝트의 노드는 자동으로 지우지 않고 로그로 알린다 —
   그래프 에디터에서 내린 뒤 손으로 지운다.
8. **Expand**(v02.49~) — 탭 오른쪽 위 `Expand` 로 본문 전체를 별도 창으로 뺀다(View > Layers 와 같은 공용 위젯, 늘 위). 창을 닫으면 탭으로 돌아온다.
- **Preview Spans** 는 키를 바꾸지 않고 오브젝트마다 최대 속도 · Threshold · 합친 구간 · 고칠 구간 · 건너뛸 짧은 구간을 로그에 쓴다.
- **Fix Sliding** 은 진행 팝업(Sampling → Applying → Debug), **Ctrl+Z 한 번**에 전부 되돌아간다.
- 설정은 창을 다시 열어도 기억된다.
- **크래시 수정**(v02.50): v02.48~49 에서 디버그 커브를 그래프 에디터에 띄워 둔 채 다시 실행하면 `AnimUISlice.dll` 에서 마야가 죽었다
  (MayaCrashLog261104.1716 / .1749). 원인 = undo 를 끈 채 지운 디버그 커브를 그래프 에디터가 다시 그림. 지금은 노드 · 커브를 재사용하고,
  커브를 고치는 동안 이벤트 루프를 돌리지 않으며 그래프 에디터 다시 그리기를 멈춘다. 시작할 때 그래프 에디터 키 선택을 비운다.
- **주의**: 오브젝트 **자기 채널**의 키를 고정한다. 부모(글로벌 컨트롤)가 그 구간에 움직이면 월드는 여전히 움직인다 → 그 경우는 Counter Layer(Stationary).
- 실측: KANA 씬(6830 f) 발 IK 두 개, 기본값으로 191 구간 · 34 초, 고친 구간 안 월드 속도 0(전: 최대 0.69 / 0.82 per frame).
  기본 M=3 은 4~5 프레임짜리 접지도 잡는다 — 너무 많으면 M 을 키운다.
- 시험 `tests/test_fix_sliding.py` 40/40(v02.50 노드 · 커브 재사용 · 옛 노드 안내 · 키 선택 비움) · `tests/test_fix_sliding_ui.py` 15/15(v02.49 노드 개수 · 색 · 레이어 콤보 · Expand). **마야 GUI 확인 아직.**

#### Merge Layers — 마야 Merge Layers 를 프레임 구간 안에서만 (v02.27~)

```
┌──────────────────────────────────────────────────────────────┐
│ ┌ Layers to Merge (stack order, top first) ──── [Refresh] ┐  │  ← 체크 목록(JUN_mod_checkList_qt_v01)
│ │ [ ] lyrTop     additive  w 0.70                          │  │     모드 · weight · [locked] [muted] [solo] 태그
│ │ [v] a          override  w 1.00                          │  │     기본 체크 = 에디터에서 선택된 레이어
│ │ [v] b          additive  w 1.00                          │  │
│ │ [ ] BaseAnimation    base                                │  │
│ └──────────────────────────────────────────────────────────┘  │
│ ┌ Result ────────────────────────────────────────────────┐    │
│ │ (•) Into existing layer  [ b              ▼ ]           │    │  ← 체크한 레이어 중에서(기본 = 가장 아래)
│ │ ( ) New layer            [ Merged_Layer     ] mode: auto│    │  ← 마야 Auto 규칙 결과를 미리 표시
│ └────────────────────────────────────────────────────────┘    │
│ Range  Start [ 50 ][Get Current]  End [ 300 ][Get Current] [Get Sel Range]   ← 둘 다 비우면 소스 전체 키 범위
│ Sample by [ 1.00 ]  [ ] Smart bake (approximate)  Tolerance [0.5]            │
│ [v] Verify result  [ ] Selected objects only  [v] Select result layer        │
│ [ Merge Range ]                                                              │
└──────────────────────────────────────────────────────────────┘
```

**상황**: 레이어 `a`, `b` 에 `[0, 1000]` 키가 있는데 **`[50, 300]` 만** 합치고 싶다. 마야의 Merge Layers 는 전 구간을
굽고 소스를 지운다. **하는 일**: 마야 병합의 본체인
`bakeResults -destinationLayer X -resolveWithoutLayer a -resolveWithoutLayer b` 를 **`-time 50:300 -preserveOutsideKeys`**
로 돌려 "a, b 를 뺀 스택에서 같은 결과가 나오는 값" 을 대상에 굽고, 마야가 소스를 지우던 자리에서 **소스의 구간 안
기여만 없앤다**(additive = 구간 키 삭제 + identity 키 step, override = `weight` 를 구간에서 0 으로 계단 키).
경계 `Start-1` / `End+1` 에는 모양 보존 키(`setKeyframe -insert` + `keyTangent fixed`)를 먼저 박는다.

- **Layers to Merge**: 마야에서 Merge Layers 하려고 고르듯 체크한다(스택 순서, 맨 위가 위). 모드·weight·태그가 보인다.
- **Result**: **Into existing layer** = `a + b => b`(체크한 것 중 하나, 기본 가장 아래. 대상은 weight 1 · 애니메이션 없음).
  **New layer** = `a + b => c` — 마야 Auto 규칙(소스에 override 가 하나라도 있으면 override, 누적 모드는 과반)으로
  **가장 위 소스 바로 위**에 만든다. `mode:` 라벨이 결과 모드를 미리 보여 준다. BaseAnimation 을 체크하면 결과는
  BaseAnimation 뿐이다(임시 additive 레이어를 맨 아래에 굽고 base 커브에 접는다 — `-destinationLayer BaseAnimation`
  은 소스 커브를 통째로 지운다).
- **Range**: 정수 프레임, 양 끝 포함. **둘 다 비우면 소스 커브의 전체 키 범위**(= 마야 전체 병합과 같은 동작, 소스엔
  identity 키만 남는다). `Get Sel Range` 는 그래프 에디터 선택 키의 앞/뒤.
- **Sample by**(기본 1.0): `bakeResults -sampleBy`. **Smart bake**(기본 OFF): 키를 솎는 대신 **근사**(실측 정수 프레임
  0.05~7.9 차이) — 켜면 로그에 경고. **Verify result**(기본 ON): 병합 전후 채널 값을 `Start-5..End+5` 정수 프레임에서
  비교해 최대 편차를 로그에(1e-4 넘으면 경고, 되돌리진 않는다). **Selected objects only**: 씬 선택 오브젝트의 채널만
  (override 소스와는 불가 — weight 는 레이어 전체). **Select result layer**: 끝나면 결과 레이어만 선택(마야 관례).
- **Merge Range**: 실행. **채널 × 샘플 > 4000** 이면 진행 팝업(실측 0.22 ms/키). **단일 Undo.**

**정확도 계약**: 정수 프레임은 **구간 안팎 전부** 월드가 완전히 같다(mayapy 실측 1e-15). 구간 밖은 반 프레임까지 같다.
구간 안의 **프레임 사이**(0.5 등)는 매 프레임 키의 보간이라 달라진다 — **마야 Merge Layers 도 같은 씬에서 반 프레임이
7.9e-4 다르다**(전 구간을 `Sample by 1` 로 굽기 때문). `Start-1 ~ Start`, `End ~ End+1` 의 프레임 사이도 전이 구간이다.

**거부(로그 `[Merge Layers] Skipped : ...`)**: 소스/대상 lock(편집이 조용히 무시됨) · mute · 씬에 solo · 레퍼런스 ·
자식 레이어 / 자식을 가진 레이어 · 대상 기존 레이어의 **weight ≠ 1 또는 애니메이션**(bakeResults 가 되돌려 나누지
않는다 — 새 레이어로) · BaseAnimation → 새 레이어 / 다른 레이어 · `Selected objects only` + override 소스 · **override
기존 대상에 없던 채널**(override 는 구간 밖에 identity 가 없다 — 새 레이어로). **경고(진행은 함)**: 결과 위에서 같은 채널을
덮는 비병합 override 레이어(bake 해가 임의 — 마야도 같은 빈틈), Smart bake, override 소스의 키 없는 멤버(정적 값으로
굽는다, 마야와 같음), additive 소스의 **키 없이 0 이 아닌 정적 값**(레이어가 활성일 때 setAttr 로 넣은 값 — 함께 병합하고
구간 밖은 커브로 그 값을 유지), 잠긴 채널(bakeResults 가 조용히 건너뛴다 → 제외).

> 계획서: [`plans/A00110_animTool_V02_layer_range_merge_plan.md`](plans/A00110_animTool_V02_layer_range_merge_plan.md)
> (마야 `performAnimLayerMerge.mel` 분석 · 사전 실측 13/13 · 깨진 가정 11개) · 회귀 시험 `tests/test_layer_range_merge.py`
> (mayapy, 111 항목: additive/override × 기존/새/Base · by-layer 회전 · 가중치 · 경계 밖 구간 · 소스 3개 · 거부 15종 ·
> smart · 연속 병합 · 마야 자체 병합 대조 · undo · 정적 멤버 · UI 스모크).

### 5.8 View 탭 — 보기 보조 (씬을 바꾸지 않는다)

**씬을 전혀 바꾸지 않는** 유일한 카테고리다. 그래서 다른 탭과 섞지 않았다.

#### Layers (v02.31~) — 씬의 애니메이션 레이어, 어느 레이어를 볼지

```
┌ Animation Layers ──────────────────────────── [Expand] ┐
│ Animation layers of the current scene, top first ...    │
│ Layer               Mute  Solo  Lock                    │
│ L2                  [ ]   [ ]   [ ]                     │  ← 맨 위 = 가장 위 레이어(마지막에 만든 것)
│ ▾ L1           (●)  [ ]   [ ]   [ ]     (굵게 = 활성)    │  ← (●) 고른 오브젝트가 이 레이어에 있다(주황 / 선택 레이어면 초록, v02.60)
│     L3              [x]   [ ]   [ ]                     │  ← 자식 레이어는 부모 아래 들여쓰기
│ BaseAnimation  (●)              [ ]                     │  ← Lock 만
│                                    Zoom [-] 150% [+]    │  ← v02.38 확대 / 축소 (Ctrl + 휠)
│ [Refresh] [Graph Editor: Selected Only] [Graph Editor: All Layers] │
│ [x] Auto refresh while visible                          │
└─────────────────────────────────────────────────────────┘
```

마야 **Animation Layer Editor 와 같은 목록**을 툴 안에서 다룬다 — 레이어 에디터를 따로 열지 않고, 또 **Expand** 로 이 목록만
작은 창으로 빼서 그래프 에디터 옆에 둘 수 있다(Curve > Filters 와 같은 공용 Expand 패널, 복제가 아니라 이동이라 한 벌).

- **목록** — 에디터 순서(맨 위부터, 마지막에 만든 레이어가 위), 자식 레이어는 부모 아래 들여쓰기, `BaseAnimation` 은 맨 아래.
  **굵게** = 활성(preferred) 레이어, **하이라이트** = 에디터에서 선택된 레이어. 툴팁에 additive/override · weight · active · selected.
- **행 클릭 = 어느 레이어를 볼지** — 그 레이어를 에디터에서 **선택**하고, 하나만 고르면 **활성** 레이어로도 만든다(에디터의 클릭과
  같다; 마야의 `preferred` 는 다른 레이어의 것을 끄지 않아 툴이 직접 하나로 맞춘다). Shift / Ctrl 로 여러 개. Graph Focus 가 켜져
  있으면 바뀐 레이어로 즉시 다시 프레이밍된다. 그래프 에디터가 그 레이어의 커브만 보이게 하려면 필터가 `Selected` 여야 한다 →
  **`Graph Editor: Selected Only`** 가 열린 그래프 에디터 전부의 `View > Animation Layer Filter` 를 그렇게 바꾼다,
  **`Graph Editor: All Layers`** 는 되돌린다(그래프 에디터가 없으면 `[WARN] No Graph Editor is open.`).
- **고른 오브젝트가 든 레이어 표시**(v02.60~) — 씬에서 오브젝트를 고르면 그 오브젝트가 멤버인 레이어 이름 옆에 **주황 타원**,
  그 레이어가 선택(하이라이트)돼 있으면 **초록** — 마야 Animation Layer Editor 와 같은 모양. 레이어 멤버면 `BaseAnimation` 에도 붙는다
  (마야와 같다). 셰이프 · 컴포넌트만 고르면 표시 없음(마야 질의 `animLayer -q -affectedLayers` 그대로). **라이브** — 씬 선택이 바뀌면
  바로(SelectionChanged scriptJob, 목록이 보일 때만), 레이어에 넣고 빼는 것은 아래 Auto refresh 주기(1.5 초)로 따라간다.
- **Mute / Solo / Lock** 체크 = `animLayer -e -mute/-solo/-lock`. `BaseAnimation` 은 Lock 만(체크박스가 Lock 열에만 있다).
  v02.38~ **칸 어디를 눌러도** 체크가 바뀐다(체크박스를 정확히 노리지 않아도 됨), 이 누름은 행 선택(= 활성 레이어)을 바꾸지 않는다.
- **확대 / 축소**(v02.38~) — 목록 아래 **`Zoom [-] 150% [+]`**, 또는 목록 위에서 **Ctrl + 마우스 휠**. 글자 · 행 높이 · 체크박스 ·
  들여쓰기가 함께 커진다. 기본 **150%**(예전 크기 = 100%), 퍼센트 글자를 누르면 150% 로. 고른 배율은 다음 실행 때도 그대로.
  공용 위젯 [`MOD_viewZoom_qt`](Framework_MOD_viewZoom_qt.md) — 다른 툴의 리스트에도 같은 한 줄로 붙는다.
- **Auto refresh while visible**(기본 ON) — 마야에는 레이어 변경 이벤트가 없어, 목록이 보이는 동안 1.5 초마다 상태를 비교해
  레이어 에디터에서 바꾼 것(새 레이어 · 삭제 · 선택 · Mute 등)을 따라간다. `Refresh` 는 지금 바로.
- **Expand 창은 늘 다른 창 위에**(v02.33) — Expand 로 뺀 이 창(과 Curve > Filters 의 Expand 창)은 툴의 `Pin` 과 무관하게 항상 다른
  마야 창 위에 머문다. 그래프 에디터를 클릭해도 그 뒤로 숨지 않는다(v02.32 에서 Pin 을 따라가게 했을 때 뒤로 숨는다는 보고로 바꿈).
- 로그: `Animation layers : 4 (selected : L2).` · `Layer selected : L1 (active)` · `L2 : mute on` · `Graph Editor filter : selected layers only (1 editor(s)).`

> 구현: `app/core/anim_layer_manager.py` (`AnimLayerManager.tree / rows / set_selected / set_flag / graph_editor_filter / snapshot /
> affected_layers`(v02.60)), 표시 칸은 `main_window._LayerMarkDelegate`(논리 열 4 를 `moveSection` 으로 Layer 옆에),
> 상태는 Merge Layers 의 `LayerMergeManager.layer_info` 를 재사용. 선택 질의는 전역 플래그가 없어 레이어마다 묻는다.
> 시험 `tests/test_anim_layers.py` **33 항목**(순서 · 트리 · 선택/활성 하나만 · 플래그 · Base 제한 · 스냅샷 · UI 트리 · 행 클릭 →
> 마야 선택 · 체크 → 플래그 · 폴링 따라가기 · Auto off · Expand 창 이동 / 복귀) → v02.60 **57 항목**(표시 M0~M10: 열 위치 · 멤버 판정 ·
> 폴링 · 실제 렌더 주황 / 초록 픽셀 · 닫을 때 scriptJob 정리). **마야 GUI 확인 아직.**

#### Graph Focus (v01.25~)

```
┌ Focus Graph Editor ───────────────────────────────┐
│ [ Auto-Focus on Selection : ON ]                  │  ← 체크형 토글 버튼 (ON 이면 연한 빨강, v02.34 · 툴을 열면 ON, v02.46)
│ Range [ Current frame +/- margin      v ]         │  ← 구간 모드 (v02.66~, 기본 Current frame +/- margin · v02.68~)
│ Frame margin (±) [ 30 f ]                         │  ← 스핀박스 (기본 30, v02.30~) - Current 모드에서만 켜짐
│ [x] Fit value (vertical) axis too                 │
│ Value margin (%) [ 10 % ]                         │  ← 세로 위/아래 여백 (v01.29~)
│ Layer curves [ Selected layers        v ]         │  ← 애니메이션 레이어 필터 (v02.25~)
│ [ Focus Now ]                                     │
└───────────────────────────────────────────────────┘
```

컨트롤러를 선택했을 때, 그 컨트롤러에 걸린 **전체 키 구간**(예: 0~6000f)을 다 보여주는 마야 기본
동작 대신 **현재 프레임 ± margin 프레임**만 그래프 에디터에 확대해서 보여준다.

- **Auto-Focus on Selection**(토글, v02.46~ **툴을 열면 기본 ON**): 켜면 `SelectionChanged` 를 감시하다가 **컨트롤러(오브젝트)
  선택이 실제로 바뀔 때마다** 그래프 에디터를 `[현재프레임 - margin, 현재프레임 + margin]` 구간으로
  프레이밍한다. 켠 순간의 현재 선택에도 즉시 1회 적용된다. 끄면 감시(scriptJob)를 중단한다. 창을
  닫으면 자동 정리된다. (v01.30~) 그래프 에디터의 **키프레임 선택/해제나 undo(`z`)** 로도
  `SelectionChanged` 가 발생하지만, 이때는 씬 오브젝트 선택이 그대로라 **자동 확대되지 않는다**.
- **Range**(v02.66~, 기본 `Current frame +/- margin`): 가로(시간) 구간 — 그리고 `Fit value` · `Value margin` 이 값을 재는 구간 — 을 정한다.
  기본값은 v02.68 에서 바뀌었다(v02.66 · 02.67 은 `Playback range`). 고른 값은 저장하지 않아 창을 열 때마다 기본값으로 시작한다.
  - `Playback range` — **타임 슬라이더의 재생 구간**(안쪽 구간, `playbackOptions -minTime ~ -maxTime`). 바깥 애니메이션 구간은 보지 않는다.
    예) 애니메이션 구간 `[0, 100]` · 재생 구간 `[10, 20]` → 그래프 에디터 `[10f ~ 20f]`, 세로도 그 안의 값으로 맞춘다
    (구간 밖 50f 의 큰 키는 세로 범위에 안 들어간다). `Frame margin` 은 쓰지 않아 꺼진다.
    Auto-Focus 가 켜져 있으면 **재생 구간을 바꿀 때도**(선택이 그대로여도) 다시 프레이밍한다(그래프 에디터에서 키를 고른 중이면 건너뜀).
  - `Current frame +/- margin` — **기본.** 현재 프레임 ± `Frame margin`.
- **Frame margin (±)**: (`Current frame +/- margin` 모드) 현재 프레임 앞/뒤로 몇 프레임을 보여줄지. 기본 **30**(v02.30~, 그 전엔 80).
  예) 현재 500f, margin 30 → `470f ~ 530f`. 토글이 켜진 상태에서 값을 바꾸면 **즉시 다시 프레이밍**된다.
- **Fit value (vertical) axis too**(기본 ON): 가로(시간) 구간에서 선택 오브젝트의 애니메이션 커브를
  실제로 평가한 값 범위에 맞춰 **세로(값) 축**도 자동으로 프레이밍한다(v01.26~ 구간에 키가 없어도
  맞는다). 끄면 세로 줌은 건드리지 않고 가로만 바꾼다.
- **Value margin (%)**(v01.29~, 기본 10%): 세로 값 범위에 위/아래로 이 퍼센트만큼 여백을 두고
  프레이밍한다. 최댓값/최솟값이 뷰 위아래 가장자리에 딱 붙지 않게 하는 값으로 **5~10% 정도 권장**.
  `Fit value` 가 켜져 있을 때만 의미가 있다.
- **Layer curves**(v02.25~, 기본 `Selected layers`): 씬에 **애니메이션 레이어**가 있을 때 그래프 에디터에
  **어느 레이어의 커브를 보이고, 세로 맞춤을 어느 커브로 잴지**. 그래프 에디터의 `View > Animation Layer
  Filter` 를 고른 값으로 바꾸고(`outlinerEditor -animLayerFilterOptions`), `Fit value` 는 **그 필터로 보이는
  커브만** 잰다.
  - `Selected layers` — 레이어 에디터에서 **선택한** 레이어(베이스 포함)의 커브만. 예) 베이스 ±400 · Layer1 ±200 인
    컨트롤러에서 **Layer1 을 선택하고 컨트롤러를 고르면 Layer1 커브만 보이고 ±200 에 맞춰진다.** 베이스를 선택하면
    베이스 커브만 ±400 에. 선택한 레이어가 없으면 활성 레이어로, 그것도 없으면 전부로 되돌린다(로그에 표시) —
    그래프 에디터가 빈 화면이 되지 않게.
  - `Active layer` — 활성(preferred) 레이어만. `Active + selected layers` — 둘 다. `All affecting layers` — 영향을 주는
    모든 레이어(서로 겹쳐 보인다, 마야 기본).
  - `Keep Graph Editor setting` — 그래프 에디터의 필터를 **건드리지 않고** 지금 값을 읽어 그 커브만 잰다
    (`animLayerEditor` 면 레이어 에디터의 필터 옵션을 따른다).
  - 레이어가 없는 씬은 영향이 없다. 콤보를 바꾸면 토글이 켜진 상태에서 즉시 다시 프레이밍된다.
- **Focus Now**: 토글과 무관하게 **지금 한 번만** 현재 프레임 ± margin 으로 프레이밍한다.

> 구현: 마야가 (Auto Frame 등으로) 선택 시 자체 프레이밍을 하므로, scriptJob 콜백은
> `evalDeferred` 로 한 틱 미뤄 **마야 처리 뒤에 우리 `animView` 프레이밍이 마지막으로 적용**되게
> 한다. 그래프 에디터가 열려 있지 않으면(패널 없음) 조용히 무시된다. (v01.30~) 콜백은 직전에
> 프레이밍한 **오브젝트 선택 목록**(`cmds.ls(sl=True, long=True)`)을 캐시해두고, 목록이 실제로
> 달라졌을 때만 프레이밍한다 — 키 선택/해제·undo 로 온 `SelectionChanged` 는 목록이 그대로라 무시된다.
>
> (v02.25) **왜 레이어에서 "너무 확대"됐나**: 세로 범위를 `cmds.keyframe(obj, q=True, name=True)` 로 모은 커브에서
> 쟀는데, 이 질의는 **활성(preferred) 레이어의 커브만** 돌려준다(mayapy 실측 — Base 활성이면 베이스 커브, Layer1
> 활성이면 Layer1 커브). 그래서 Layer1 을 고르면 ±200 에 맞추는데, 그래프 에디터는 기본 필터(모든 레이어)라 베이스
> ±400 커브도 겹쳐 그려 위아래가 잘려 보였다. 지금은 `listHistory` 로 블렌드 노드 위쪽까지 모든 커브를 모은 뒤
> `animLayer -q -animCurves` 로 레이어별로 거르고(어느 레이어에도 없는 것이 베이스 커브), 그래프 에디터 필터와
> 같은 레이어 집합만 잰다. `tests/test_graph_focus_layers.py` 37 항목(레이어 없음 · 둘 · 선택/활성/전부/되돌림 ·
> 옛 질의가 활성 레이어만 주는 것 재현). **그래프 에디터 필터가 실제로 커브를 가리는 것은 마야 GUI 확인 아직.**

### 5.9 Hot Key 탭 — 툴이 열린 동안의 단축키 (v02.19~)

단축키는 **현재 핫키 세트에만(메모리)** 걸고 `.mhk` 파일은 건드리지 않는다. 걸기 전 바인딩을 저장해 두었다가
체크를 끄거나 **창을 닫으면 그대로 복원**한다. 활성 세트가 잠겨 있으면(Maya Default) 라벨이 `unavailable` 이 되고
버튼은 그대로 쓸 수 있다 — 단축키를 쓰려면 사용자 핫키 세트로 바꾼다.

#### Main > Hold (옛 Timing > Hold)

- **Hold Selected Range**: 그래프 에디터에서 **선택한 키들**을 커브별로, 선택 구간의 시작 값으로
  **평평하게(flat) 유지**한다(아래 7장 규칙 참고).
- **Shift+A hotkey** 체크박스(기본 켬): 켜면 Shift+A 를 Hold 에 바인딩, 끄면 원래 바인딩으로 복원.
  옆 라벨에 `Shift+A : ON / OFF / unavailable` 상태를 표시한다.

#### Main > Hold > Layer Blend Key (v02.39~)

Shift+A 를 누르면 Hold 에 더해, **고른 애니메이션 레이어 안에서 N 프레임 동안 원래 값 → Pose 값으로 바뀌게** 키 두 줄을 찍는다.

```
[x] Shift+A hotkey   Shift+A : ON
[x] Layer Blend Key
    Layer          [Layer_01        v] [Refresh]
    Frames before  [ 10 ]
    Run only when viewing [BaseAnimation  v]      ← v02.43
    Uses Key > Pose Key axes/values (or current values).
```

- **Layer Blend Key** 체크(기본 끔)로 켜고 끈다. 끄면 아래 칸이 비활성, Shift+A 는 예전처럼 Hold 만.
- **Layer**: BaseAnimation 을 뺀 씬의 레이어. `Refresh` 로 다시 읽고, v02.40~ **콤보를 펼칠 때도** 다시 읽는다(창을 연 뒤 만든 레이어).
  고르지 않았으면 Shift+A 때 `no layer chosen` 경고. 저장된 레이어가 씬에 없으면 `<이름> (missing)` 으로 남고,
  실행 때 경고 후 건너뛴다.
- **Frames before** = N (1~1000).
- **기준 프레임 a**(v02.47~): 그래프 에디터에서 고른 키 구간 **[a, b] 의 a**(고른 키의 최소 시간). Shift+A 는 Hold 와 함께
  **a**(Pose / Current)와 **a − N**(레이어 값)에 키를 찍는다 — 시간 슬라이더가 어디 있든 상관없다. 고른 키가 없으면 예전처럼 현재 프레임.
  a 는 Hold 가 (a, b] 키를 지우기 **전에** 읽는다. `Current` 값도 a 시점의 값이며, 현재 시간이 a 가 아니면 잠깐 a 로 옮겨 읽고
  되돌린다(undo 에 남지 않음). 이때 지금 프레임에서 키 없이 움직여 둔 값은 시간 이동으로 사라진다.
- **구간 끝 b 에도 키**(v02.52~): 고른 구간의 **b**(고른 키의 최대 시간)에도 레이어 키를 찍는다. 값은 a − N · a 를 찍은 **뒤** 정해진
  **a 의 레이어 값과 같다**(키를 찍은 모든 레이어 채널), a 의 out · b 의 in 탄젠트는 flat → [a, b] 동안 레이어 값이 일정하다.
  메시지 `(f<a−N> -> f<a> -> f<b>)`. 구간 안에 레이어 키가 원래 있던 채널은 지우지 않고 `not locked flat` 으로 알린다.
  고른 키가 없으면(현재 프레임 기준) b 키는 없다.
- **Run only when viewing**(v02.43~, 기본 **BaseAnimation**): 지금 **보고 있는 레이어**가 정확히 이 레이어 하나일 때만 Layer Blend 가 돈다.
  예: AnimLayer1 을 보면서 그 커브의 구간 키를 골라 Shift+A 를 누르면 **AnimLayer1 Hold 만** 되고 Layer Blend 는
  `Layer Blend: skipped - viewing 'AnimLayer1' (runs only when viewing 'BaseAnimation').` 한 줄과 함께 건너뛴다.
  보고 있는 레이어 = Animation Layer Editor 에서 **선택된** 레이어 → 선택이 없으면 활성(preferred) 레이어 → 그것도 없으면 BaseAnimation.
  여러 레이어를 같이 고르고 있으면 건너뛴다. 콤보는 펼칠 때 목록을 다시 읽고, 첫 항목은 씬의 루트 레이어(이름이 달라도 루트를 뜻한다).
- 대상 = **마야에서 지금 선택한 오브젝트만**(Pose Key 와 같다. 그래프 에디터 키 선택과 무관). 레이어에 다른 오브젝트가 들어 있어도
  그 오브젝트들에는 키를 찍지 않는다. v02.42~ 선택에 섞인 animLayer · 세트 · 캐릭터 세트 노드는 대상에서 뺀다(세트에 키를 찍으면
  멤버 전체로 퍼지므로). 뷰포트 메시지 끝에 키를 찍은 오브젝트 이름이 나온다(`... (f90 -> f100): ctl_A.`).
- **(현재 − N)**: 오브젝트의 keyable 채널 중 **그 레이어 멤버인 것 전부**에, 그 시점의 **레이어 값 그대로** 키
  (레이어 커브 평가값, 커브가 없으면 그 레이어 blend 입력의 정적값 — additive 는 보통 0). 이미 키가 있으면 덮어쓴다.
- **(현재 프레임)**: Key > **Pose Key** 탭에서 체크된 축에 그 값으로 키. Pose Key 버튼과 **같은 호출**이라 그 프레임의
  **최종 값이 Pose 값**이 된다(additive 레이어면 마야가 레이어 값을 역산). Pose 축이 아닌 채널은 현재 프레임에 키를 찍지 않는다.
  Pose Key 행의 **Current** 가 켜진 축(v02.44~ 축마다)은 Pose 값 대신 **지금 값**(최종 값이 그대로 남는다). 값은 **Hold 전에** 읽으므로
  Hold 가 커브를 바꿔도 Shift+A 를 누르던 순간의 값이 키가 된다. 메시지에 `current: tx, ...` 처럼 그 축이 붙는다.
- **레이어를 만들거나 멤버로 넣지 않는다** — 레이어가 없거나 잠겼으면 경고 후 건너뜀, 멤버 채널이 없는 오브젝트는
  `Skipped: ...`, 멤버가 아닌 Pose 축은 `Pose axes not in layer: ...`. 뮤트된 레이어는 키는 찍고 `(layer muted)` 를 붙인다.
- Hold 와 **독립**(Hold 할 키 선택이 없어도 레이어 키는 찍는다). 뷰포트 메시지는 두 줄, **Ctrl+Z 한 번에 둘 다** 되돌아간다.
- 값은 바뀔 때마다 `optionVar`(`JUN_A00110_holdLayer_*`)에 저장되고 핫키는 **그 optionVar 를 읽는다**(v02.40~). 창을 다시 열어도 복원된다.
  v02.39 는 클래스 변수에 두어, DEV 리로드 순서에 따라 핫키가 옛 클래스(꺼짐)를 읽고 **레이어 키를 조용히 건너뛰는** 버그가 있었다.
  Layer Blend 에서 에러가 나면 Hold 메시지 아래에 `[Error] Layer Blend: ...` 한 줄.
- **Hold Selected Range 버튼**은 예전처럼 Hold 만 한다 — Layer Blend 는 Shift+A 전용.
- 시험 `tests/test_hold_layer_blend.py` 70/70(v02.45 기본 Current UC9, v02.44 축마다 Current UC1b · UC-ADD/OVR 3 · 옛 설정 옮기기 UC7~8, v02.43 보기 게이트 VG0~11, v02.42 SEL: 멤버 셋 중 하나만 선택 · 레이어/세트/캐릭터 섞임, v02.41 Use current values UC1~5, v02.40 optionVar · 리로드 순서 회귀 RL1 포함, Additive · Override, 덮어쓰기, 최종값 = Pose, Base 불변, 비멤버 · 없는 레이어 · 잠김 · 뮤트,
  run_hold 한 번 undo), `tests/test_hold_layer_blend_ui.py` 19/19(보기 게이트 콤보 기본 · push · 복원, 행마다 Current · 그 행 값 칸만 비활성 · 축마다 키 · 복원, 콤보 · 펼칠 때 갱신 · push · Pose 행 · optionVar 복원 · missing). **마야 GUI 확인 아직.**
  계획서 [a00110_hold_layer_blend_plan.md](plans/a00110_hold_layer_blend_plan.md).

#### Main > Manipulator Space

- **Toggle Manipulator Space (Object / World)**: Move / Rotate / Scale 매니퓰레이터의 공간을 토글한다.
  기준은 **지금 쓰는 툴**의 공간 — World 면 **Object** 로, 그 밖(Object · Gimbal · Parent …)이면 **World** 로.
  결과 공간은 **세 툴 모두에** 맞춘다(툴을 바꿔도 같은 공간). Move / Rotate / Scale 이 아닌 툴(선택 툴 등)에서는 Move 기준.
- **Tab hotkey** 체크박스(기본 켬): 켜면 `Tab` 이 같은 토글을 한다. 결과는 뷰포트 상단 메시지로 뜬다.
  누르고 있어도(키 자동 반복) **한 번 누름 = 한 번 토글**.
- **뷰포트의 Tab 은 마야 핫키가 아니다**(v02.20) — Modeling Toolkit 이 선택 · Move · Rotate · Scale 툴에서 Tab 을 먼저
  가로채 `nexOpt` 의 `mayaTabPressCmd` / `mayaTabReleaseCmd`(기본 `dR_paintPress` / `dR_paintRelease` = 페인트 선택)를
  실행한다. 그래서 툴은 핫키 대신 **이 두 명령을 잠시 바꿔 끼우고**, 체크를 끄거나 창을 닫으면 원래 값으로 되돌린다
  (`nexOpt -e` 는 메모리 값이라 마야가 죽어도 다음 세션은 원래 Tab). Modeling Toolkit 이 로드되지 않았으면 일반 핫키로 건다.
  툴이 켜져 있는 동안 **Tab 페인트 선택은 쓸 수 없다** — 필요하면 체크를 끈다.
- 마야 mode 값: Move / Scale 은 Object `0` · World `2`, **Rotate 는 Object `0` · World `1`**(`2` 는 Gimbal) — 번호가 다르다.

#### Main > Animation Layers — Delete BaseAnimation (v02.35~, A00030_quickTool_V02 에서 이식)

- **Delete BaseAnimation**: MEL `delete BaseAnimation;` 을 친 것과 **같은 결과** — 씬의 애니메이션 레이어가 **전부** 없어진다.
  루트를 `animLayer -q -root` 로 찾아(이름을 박지 않는다) `cmds.delete` 한다(`AnimLayerManager.delete_root`).
- 마야가 자식 레이어 · blend 노드 · 레이어 커브를 함께 지우고, Base 레이어 커브는 어트리뷰트에 **직접 다시 연결**한다.
  레이어에만 키가 있던 채널은 커브 없이 정적 값만 남는다(그 값도 mel 과 같다).
- **누르면 먼저 묻는다**(`Yes` / `No`, 기본 `No`). mayapy 실측에서 이 삭제는 **undo 로 레이어가 돌아오지 않았다.**
  레이어가 없으면 묻지 않고 경고 한 줄. 지운 뒤 **View > Layers** 목록도 바로 갱신한다.
- 되돌릴 수 없는 작업이라 **단축키는 걸지 않았다** — 이 페이지의 다른 두 기능과 달리 버튼만 있다.
- 시험 `tests/test_anim_layers.py` D1~D6: 레이어 3단(Base · LA · 자식 LB)에서 **mel 과 남은 노드 · 프레임 1/5/10 값 · tx 입력이
  같다** · 레이어 없으면 `("", [])` · 버튼 존재 · 팝업 No → 그대로 · Yes → 전부 삭제 + Layers 목록 비움 · 레이어 없으면 묻지 않음.
  **마야 GUI 확인 아직** — 팝업 · GUI 에서의 undo.

---

## 6. 사용 순서

### Timing > Move — 키 이동 / 삭제
1. 대상 오브젝트(들)를 씬에서 선택. (특정 채널만 작업하려면 채널박스에서 어트리뷰트 선택)
2. **Start / End** 입력(이동이면 **Offset** 도).
3. **◀ Earlier (-)** / **Later (+) ▶** 로 이동, 또는 **Delete Keys in Range** 로 삭제.

선택한 키만 옮기려면(v02.17~): 그래프 에디터에서 키를 선택 → **Start / End 를 비우고** Offset 만 입력 →
**◀ Earlier (-)** / **Later (+) ▶**.

### Hot Key > Main — Hold
1. 그래프 에디터에서 평평하게 만들 **키 구간을 선택**(커브마다 2개 이상).
2. **Hold Selected Range** 클릭(또는 Shift+A) → 각 커브가 시작 값으로 평평하게 유지된다.
3. (v02.39~, 선택) **Layer Blend Key** 를 켜고 레이어 · N 을 고른 뒤, 오브젝트를 선택하고 Shift+A →
   그 레이어에 (현재 − N) 레이어 값 키 + 현재 프레임 Pose Key 키.

### Key > Delete All — 모든 키 삭제
1. **Delete All Keys** 섹션을 펼친다(기본 접힘).
2. 키를 지울 오브젝트(들)를 씬에서 선택 → **List Selected Objects** 로 리스트에 채운다.
3. **Delete All Keyframes of Listed** → 확인 후 리스트 항목의 **모든 키프레임**이 삭제된다(Ctrl+Z 가능).

### Key > Pose Key
1. 대상 오브젝트(들) 선택 → 타임라인을 키를 찍을 프레임으로 이동.
2. 적용할 축 체크 + 값 입력 → **Set Pose Key**.
   (어떤 축을 지금 값 그대로 찍으려면 그 행의 **Current** 를 켠다 — 축마다 따로. → **Set Pose Key**.)

### Transfer > Copy Key
1. 복사 **원본** 오브젝트들을 선택 → Base 의 **Select Base**.
2. 복사 **대상** 오브젝트들을 선택 → Target 의 **Select Targets**.
   (Base[i] ↔ Target[i] 가 맞도록 **Sort/Up/Down 으로 순서 정렬**)
3. **Start / End** 확인(기본 = 현재 playback 범위) → **Paste Option** 선택(기본 `insert`).
4. 특정 채널만 옮기려면 **Attributes** 에서 필요 없는 축의 체크를 푸다(기본은 9개 모두 ON = 전부 복사).
5. 필요하면 **Reverse** 축 체크(예: 좌/우 대칭 복사 시 Rotate Y/Z 등) → **Copy Key**.

> **원본 하나를 여러 대상에 뿌릴 때**: Base 에 오브젝트를 **하나만** 담고 **1 → n**(기본 ON)을
> 켠 채로 Copy Key. 순서를 맞출 필요도, Base 를 대상 수만큼 복제할 필요도 없다.

### Transfer > Layer — 레이어 사이 키 복사 / 이동
1. 옮길 컨트롤러들을 선택 → **List Selected Objects**.
2. **From** 에 지금 키가 있는 레이어, **To** 에 넣을 레이어를 고른다(`<->` 로 맞바꿈).
3. 구간을 한정하려면 **Limit to Time Range** 체크 후 Start / End 입력(기본은 모든 키).
4. 옮길 채널을 정한다.
   - TRS 만이면 그대로 두고(9개 기본 ON),
   - `ikBlend` 같은 커스텀 채널도 함께면 **List Attributes → 골라서 선택**,
   - 채널을 따지지 않고 통째로 옮길 거면 **All Keyed Channels** 체크.
5. **Copy Keys to Layer**(원본 유지) 또는 **Cut Keys to Layer (Move)**(원본 삭제).

> **레이어 하나를 통째로 다른 레이어로 옮길 때**: 컨트롤러를 전부 리스트업하고
> **All Keyed Channels** 를 켠 뒤 **Cut**. 채널 이름을 하나도 몰라도 된다.

### Transfer > Mirror Key — 자동(Auto)
1. 미러할 **소스 컨트롤(들)을 선택**(예: 왼팔 FK 컨트롤). 한쪽만 선택하면 된다.
2. **Mirror Axis**(보통 X) / **Channels**(T·R, 스케일도 옮기려면 **S**) / **Start·End** / **Time** 확인.
3. (선택) **Resolve Pairs** 로 페어 결과를 Source/Target 리스트에 미리보기.
4. **Mirror Selected** → 토큰으로 찾은 반대쪽 컨트롤에 좌우 대칭 키가 기록된다.

### Transfer > Mirror Key — 수동(Manual)
1. **Mode = Manual list** 선택.
2. 소스들을 선택 → **Select Source**, 타겟들을 선택 → **Select Targets**
   (`Source[i] ↔ Target[i]` 가 맞도록 Sort/Up/Down 으로 정렬).
3. 옵션 확인 후 **Mirror Selected**.

### Transfer > Mirror Key — 현재 프레임만 미러
1. 타임라인을 미러할 프레임으로 이동.
2. 소스 컨트롤(들) 선택(Auto) 또는 Source/Target 리스트 구성(Manual). Mirror Axis·Channels 확인.
3. **Current Frame > Keying** 선택: **Per-channel**(기본, 키 있는 채널만 키) / **Per-object**(애니
   있는 오브젝트는 선택 채널 전부 키).
4. **Mirror Current Frame** → 현재 프레임의 포즈가 반대쪽으로 미러된다. 키가 있던 채널만 그 프레임에
   키가 갱신되고, 키가 없던 채널은 포즈만 적용(키 생성 안 함).

### Transfer > Mirror Key — 토큰 확장
1. **L / R Tokens** 그룹을 펼친다.
2. **Add Row** → 새 좌/우 토큰 입력(예: `:left` / `:right`).
3. **Save** → `mirror_tokens.json` 에 기록(다음 실행에도 유지). 파일을 직접 편집해도 된다.

### Bake > Bake
1. 베이크할 컨트롤러(들)를 씬에서 선택 → **Select Objects** 로 **Bake List** 에 채운다(Add 로 추가도 가능).
2. **Range** 선택: **Current timeline**(기본, 현재 재생 구간) 또는 **Custom range**(Start/End 직접 입력).
3. **Channels**(기본 T·R) / **Keep constraints**(기본 ON=유지) / **Simulation**(기본 ON) 확인.
4. **Bake List** → 리스트의 노드만 해당 구간에 정수 프레임 키로 구워진다(단일 Undo).

### Bake > Locator (v02.36~)
1. 따라갈 오브젝트(컨트롤러 · 조인트 등)를 씬에서 선택 → **Select Objects** 로 **Locator List** 에 채운다.
2. **Frame Range**: 기본은 타임라인. 키 구간만 굽고 싶으면 그래프 에디터에서 키를 고르고 **Get Sel Range**.
3. **LOC + Anim** → 진행 팝업이 끝나면 `<이름>_LOC` 로케이터들이 선택된 채로 남는다.
   (v02.56~) 오브젝트 위의 그룹들이 구간 안에서 **움직이지 않는다면** `Fast - parents don't move` 를 켜고 굽는다 — 훨씬 빠르다.
4. (v02.37~) 로케이터로 원본을 조종하려면 굽기 전에 **Constrain Objects to Locators** 를 켜고 종류(기본 Parent)를 고른다.

### Bake > Counter Layer (v02.26~)
1. 글로벌 컨트롤만 든 레이어(예: `lyr_glo`)에 키를 찍은 뒤, 월드를 유지시킬 컨트롤(발 IK 등)을 선택 →
   **Select Objects** 로 **Counter List** 에 채운다(글로벌 컨트롤은 넣지 않는다).
2. **Counter These Layers** 에서 되돌릴 레이어를 체크한다(처음엔 에디터에서 선택된 레이어가 체크돼 있다).
3. **Range**(기본 현재 타임라인 — 보통 애니메이션 전체) / **Channels**(기본 T·R) / 옵션 확인.
4. **Create Counter Layer** → 맨 위에 `lyr_glo_counter` 가 생기고 발의 월드가 `lyr_glo` 이전과 같아진다(단일 Undo).
   로그에 개수·구간·건너뛴 채널·노트가 출력된다. 결과가 마음에 안 들면 Ctrl+Z 한 번.
5. **발 미끄럼만 없애고 글로벌 이동은 살리려면**(v02.29~): **Hold → Stationary spans only**. `Preview Spans` 로 정지
   구간이 뜻대로 잡혔는지 보고(안 잡히면 Still tolerance 를 키운다) → **Create Counter Layer** → `lyr_glo_plant`.
   정지 구간에서는 발이 서 있고, 사이에서 글로벌을 따라가며, End 에서는 글로벌 결과와 같다.

### Bake > Fix Sliding (v02.48~)
1. 탭의 **Layer** · **Frames before (N)** 를 고르고(v02.49~), Key > Pose Key 에서 축 / Current 를 정한다.
2. 발 IK 등을 선택 → **Select Objects** 로 Fix Sliding List 에 채우고 Frame Range 를 정한다.
3. **Preview Spans** 로 구간을 본다(`<오브젝트>_debug_speed` 노드를 선택하면 그래프 에디터에 색 커브).
   그래프 에디터를 크게 쓰려면 **Expand** 로 탭을 별도 창으로. 구간이 너무 많으면 Threshold ↓ 또는 M ↑, 끊기면 G ↑.
4. **Fix Sliding** → 구간마다 Hold + Layer Blend Key. `_debug_speed` 의 `_result` 가 구간에서 0 인지 본다. 마음에 안 들면 Ctrl+Z 한 번.

### Bake > Merge Layers (v02.27~)
1. 레이어 에디터에서 합칠 레이어를 선택(또는 탭에서 체크)하고 **Refresh** — 선택된 레이어가 체크돼 있다.
2. **Result**: 기존 레이어로(`a + b => b`)면 콤보에서 대상을, 새 레이어면 이름을. Base 가 섞이면 결과는 Base.
3. **Start / End** 를 넣는다(비우면 소스 전체 키 범위). 그래프 에디터에서 키를 골랐다면 **Get Sel Range**.
4. **Merge Range** → 구간 안만 대상에 구워지고 소스는 구간 안에서 기여가 0 이 된다. 로그의 `Verified: max deviation`
   이 1e-10 수준이면 정수 프레임에서 전후가 같다. 아니면 경고와 원인 후보(위 override · smart)가 적힌다. Ctrl+Z 한 번.

### Transfer > Follow
1. 따라갈 대상(**target**)들을 선택 → Target 의 **Select Targets**.
2. 따라가는 컨트롤(**follower**)들을 선택 → Follower 의 **Select Followers**.
   - **n<-n(기본)**: `Target[i] ↔ Follower[i]` 가 맞도록 **개수·순서를 Sort/Up/Down 으로 정렬**.
   - **1<-n**: **1 <- n** 체크. Target 에는 **1개만** 두고 Follower 에 여럿을 넣으면 모두 그 하나를 추종.
3. **Start / End**(기본 = 현재 playback 범위, 옆 **Get Current** 로 현재 프레임 채움) /
   **Channels**(기본 T·R) / **Blend**(기본 1.0) 확인.
4. **Maintain Offset**(기본 켜짐) → start 프레임의 target↔follower 거리·회전을 유지한 채 따라간다
   (끄면 target 과 정확히 겹친다).
5. (선택) 키를 특정 **애니 레이어**에 굽고 싶으면 Channel Box / Anim Layer 에디터에서 **그 레이어를
   선택**해 둔다.
6. **Match Follow** → 각 follower 가 구간 내 매 프레임에서 target 의 월드 위치/회전(/스케일)에 맞춰
   키가 구워진다(단일 Undo). blend < 1 이면 원본과 섞인다.

### Timing > Offset (Offset & Hold)
1. 재배치할 컨트롤러(들)를 씬에서 선택 → **Select Objects** 로 **Offset/Hold List** 에 채운다.
   (특정 채널만 작업하려면 채널박스에서 어트리뷰트 선택)
2. **Hold**(포즈 유지 길이) / **Offset**(보간 길이)를 입력하고, 필요하면 **Start**(시작 프레임, 비우면
   각 오브젝트의 첫 키) 입력.
3. **Apply Offset & Hold** → 각 오브젝트의 포즈가 hold 만큼 유지되고 사이가 offset 으로 보간되도록
   키가 재배치된다(단일 Undo).

### Timing > Stagger (Stagger Offset)
1. 지연시킬 컨트롤러들을 **선두부터 순서대로** 씬에서 선택 → **List Selected Objects** 로
   **Stagger List** 에 채운다. 순서가 반대면 **Reverse**, 개별 조정은 **Up/Down**.
   (특정 채널만 작업하려면 채널박스에서 어트리뷰트 선택 — 세션 시작 시점의 선택이 고정된다)
2. **Start / End** 로 밀어낼 키 구간을 정한다(**Get Current** 로 현재 프레임 입력).
3. **Offset per Item** 슬라이더를 끌거나 스핀박스를 돌린다 → **즉시 씬에 반영**되고, 그 값이 곧
   최종 결과다. **별도의 Apply 는 없다** — 조작을 멈추면 자동으로 undo 큐에 기록된다(Ctrl+Z 한 번에 복구).
   마음에 안 들면 값을 다시 바꾸거나, **Ctrl+Z**(조작 직전으로) 또는 **Reset**(원위치).

> 리스트나 Start/End 를 바꾸면 세션이 원위치되고 새로 시작된다. 창을 닫을 때는 마지막 값이 기록된다.

### Curve > Euler (구간 한정 오일러 필터)

**빠른 방법 (v01.38~)**
1. 대상 컨트롤러(예: 3개)를 **씬에서 선택**한다.
2. 그래프 에디터에서 **회전이 뒤집힌(짐벌 점프) 구간**의 키를 **박스 드래그로 선택**한다.
3. **Euler Filter from Selection** → 선택한 키의 **최소~최대 프레임** 구간에 대해, **선택한
   컨트롤러들**의 회전 키가 펴진다. 사용한 대상·구간은 리스트와 Start/End 칸에 채워져 남는다.

**직접 지정 (리스트 + Start/End)**
1. 그래프 에디터에서 **회전이 뒤집힌(짐벌 점프) 구간**을 찾는다.
2. 그 구간의 키를 **선택**하고 **Get Sel Range** 를 누르면 Start/End 가 한 번에 채워진다
   (또는 직접 입력 / **Get Current**).
3. 대상 컨트롤러를 씬에서 선택 → **List Selected Objects** 로 **Euler Filter List** 에 채운다.
4. **Anchor to the key before Start** 는 켠 채로 둔다(구간 앞쪽과 매끄럽게 이어진다).
5. **Euler Filter in Range** → 구간 안 회전 키만 펴진다. 구간 밖 키는 값이 그대로다.

> 결과가 `0 key(s) changed` 면 구간 안 키들끼리는 이미 일관돼 있다는 뜻이다. 플립 지점이 Start
> 앞쪽이라면 **Anchor 를 켜거나 Start 를 플립 앞 키까지 당겨** 다시 실행한다.

---

## 7. 동작 규칙

### 공통
- 각 작업은 **단일 Undo 청크** — Ctrl+Z 한 번으로 취소된다.
- manager 는 결과를 `(개수, 메시지)` 로 돌려주고 메시지는 로그창에 영어로 출력된다.

### Timing / Key (키 이동 · 채우기 · 삭제)
- **이동**(`move_keys`): `cmds.keyframe(..., relative=True, timeChange=offset)`. Offset 은 **절댓값**으로
  입력하고 버튼이 부호를 정한다(Earlier = `-`, Later = `+`). Offset 이 0이면 `Offset is 0.`.
- **선택 키 이동**(`move_selected_keys`, v02.17~): Start / End 가 둘 다 비었을 때. 커브마다 선택 키의
  `indexValue` 를 모아 `cmds.keyframe(crv, index=..., relative=True, option="over")` 한 번. 옮기기 전에
  도착 시각이 **선택 안 된 키와 겹치는지** 검사해 겹치면 그 커브를 건너뛴다(`over` 는 겹침을 거부하지 않고
  키를 바로 앞 소수 프레임에 밀어 넣는다).
- **삭제**(`delete_keys`): `cmds.cutKey(..., clear=True)` 로 구간 키 제거.
- **채널 스코프**(이동/삭제 공통): 채널박스 선택 어트리뷰트가 있으면 **그 채널만**(`attribute` 플래그),
  없으면 **모든 커브**(`all curves`). 선택 리스트 전체를 한 번에 넘겨 Maya 네이티브로 일괄 처리(100+ 대응).
- **Hold**(`hold_selected_keys`): 오브젝트가 아니라 **그래프 에디터에서 선택된 키** 기준.
  커브마다 `start`(선택 최소 프레임) 값을 읽어 `(start, end]` 구간을 삭제하고 `end` 에 start 값을
  재삽입, start out / end in 탄젠트를 **flat** 으로 만들어 구간을 평평하게 유지한다. 선택 키가
  2개 미만이거나 값이 없는 커브는 건너뛴다.
- **Shift+A 핫키**(`hotkey_manager`): 툴이 열려 있는 동안만 Shift+A 를 Hold 에 바인딩하고, 창을
  닫으면(`closeEvent`) 원래 바인딩으로 복원한다. **현재 핫키 세트(메모리)만** 수정하며 `.mhk`
  원본은 건드리지 않는다. 활성 세트가 잠긴 경우(예: Maya Default)에는 **경고만** 하고 전역 상태를
  바꾸지 않는다(이때도 Hold 버튼은 동작).

### Key > Pose Key
- `cmds.setKeyframe(obj, at=attr, v=value)` 를 선택 오브젝트 전체 × 체크된 축에 적용.
- 선택이 없으면 `No objects selected.`, 체크 축이 없으면 `No axis checked.`.

### Transfer > Copy Key
- **인덱스 매칭**: `Base[i] → Target[i]`. 개수가 다르면 **짧은 쪽 기준**으로만 복사하고
  로그에 `count mismatch` 경고를 남긴다.
- 각 쌍: `cmds.copyKey(base, time=(start,end))` → `cmds.pasteKey(tgt, option=<선택값>)`.
- **Attributes** (v02.08~): `CopyKeyManager.resolve_attrs(attr_flags)` 가 체크 상태를 해석한다.
  - **9개 모두 ON → `None`(필터 없음)**. `copyKey` 가 예전처럼 애니메이션된 어트리뷰트를 전부
    복사한다. **일부러 이렇게 했다** — 9축을 명시적으로 넘기면 `ikBlend` 같은 커스텀
    어트리뷰트의 키가 조용히 빠져 기본 동작이 바뀜다.
  - **일부만 ON → `cmds.copyKey(base, time=..., attribute=[...])`**. 타깃의 나머지 채널은 그대로 둔다.
  - **모두 OFF → 경고 후 중단**(`[Warning] No attribute checked ...`).
  - `copyKey` 반환값이 0 이면(고른 축에 Base 키가 없음) 빈 클립보드로 `pasteKey` 를 부르지 않고
    **skipped 로 세고** 다음 쌍으로 넘어간다.
- **Reverse**: 체크된 축만 `cmds.scaleKey(tgt.attr, timeScale=0, timePivot=start, valueScale=-1, valuePivot=0)`.
  체크 안 한 축은 scaleKey 자체를 건너뛴다(원본값 그대로).
  **Attributes 에서 빠진 축도 건너뛴다** — 복사하지도 않은 타깃의 기존 키를 뒤집지 않도록.
- 키가 없거나 붙여넣기에 실패한 쌍은 **건너뛰고**(skip) 집계해 로그에 표시한다 → 일부 실패해도 중단되지 않는다.
- **Paste Option** 이 유효값 목록 밖이면 `insert` 로 폴백(방어).
- **Rotate order 확인**(v02.55~): 복사 전에 UI 가 `CopyKeyManager.rotate_order_mismatches(base, tgt, one_to_many)`
  로 짝(`build_pairs` = `copy_keys` 와 같은 1→n / n→n 규칙)마다 `rotateOrder` 를 비교한다. 다르면 팝업 →
  Cancel 이면 아무것도 바꾸지 않는다. `rotateOrder` 가 없는 노드 · 없는 노드는 비교하지 않는다.
  `copies_rotation(resolve_attrs(...))` 가 False(회전 채널을 복사하지 않음)면 확인을 건너뛴다.
  오일러 회전 값은 rotate order 에 따라 다른 자세가 되므로, 다르면 값은 그대로 복사돼도 자세는 달라진다.
  시험 `tests/test_copykey_rotate_order.py` 15/15.

### Transfer > Layer (`layer_key_manager.LayerKeyManager.transfer_keys`)
- **채널(plug) 하나씩** `cmds.copyKey(plug, animLayer=<From>)` → `cmds.pasteKey(plug,
  animLayer=<To>, option=<선택값>)`. 붙여넣기는 클립보드의 **원래 시간**에 들어간다.
  노드 단위 `pasteKey(attribute=[...])` 를 쓰지 않는 이유는 Copy Key 와 같다 — 마야가
  클립보드 커브를 **이름이 아니라 순서로** 맞춘다. 그래서 이 탭에는 Copy Key 의
  "9축 전부 ON = 필터 없음" 같은 경로가 **없다**(대신 `All Keyed Channels` 가 그 역할).
- **대상 레이어 편입**: `To` 가 `BaseAnimation` 이 아닌데 그 plug 가 레이어 멤버가 아니면
  `pasteKey` 가 `RuntimeError: Nothing to paste to` 로 실패한다. 그래서 붙여넣기 전에
  `findCurveForPlug` 로 확인하고 없으면 `animLayer(<To>, e=True, attribute=plug)` 로 넣는다.
  **`BaseAnimation` 은 멤버가 아니어도 그냥 붙는다**(커브까지 만들어 준다) — 그래서 건드리지 않는다.
- **커브 찾기**: `animLayer(L, q=True, findCurveForPlug=plug)`. 단 **어느 레이어에도 안 든
  오브젝트**는 `BaseAnimation` 을 물어도 `None` 이 오므로, 그때는 plug 에 **직접 연결된**
  `animCurve`(`listConnections(type="animCurve", skipConversionNodes=True)`)가 base 커브다.
  레이어에 든 plug 는 앞단이 `animBlendNode*` 라 이 조회에 걸리지 않으므로 판정이 겹치지 않는다.
- **잘라내기(Cut)**: **`cutKey` 에는 `animLayer` 플래그가 없다**(`TypeError: Invalid flag`).
  그래서 위 규칙으로 **소스 커브 노드**를 찾아 `cutKey(curve, time=(start,end), clear=True)`
  로 지운다(구간을 안 쓰면 `clear=True` 만 — 그 커브의 모든 키). `clear=True` 라 클립보드는
  건드리지 않는다. **붙여넣기에 성공한 채널만** 지우므로 실패한 자리의 원본은 남는다.
  구간의 키를 다 지우면 마야가 **커브 노드까지 지운다**(그 뒤 그 이름을 다시 쓰지 않는다).
- **채널 목록**(`list_layer_attrs`): 후보는 다른 탭과 같은
  `listAttr(keyable=True, visible=True, unlocked=True)` 이고, 거기서 **소스 레이어에 커브가
  있는 것**만 남긴다. `All Keyed Channels` 는 이 목록을 오브젝트마다 `skip_trs=False` 로 구한다.
- **집계·로그**: `copyKey` 반환이 0 이면(그 레이어·구간에 키 없음) 붙여넣기를 부르지 않고
  넘어간다. 9축은 기본이 전부 켜져 있어 키 없는 축 이름이 줄줄이 붙으므로 **개수로만**
  적고(`N axis channel(s) not keyed in ...`), 사용자가 직접 고른 커스텀 채널은 **이름으로**
  적는다. 붙여넣기 실패(잠긴 채널 등)는 `Paste failed` 로 따로 센다 — 하나가 실패해도 나머지는 계속 간다.
- **막는 경우**: 리스트 비었음 / 레이어가 없음 / **From 과 To 가 같음** / 레이어가 씬에서
  사라짐(목록 갱신 후 중단) / 채널을 하나도 안 골랐는데 `All Keyed Channels` 도 꺼져 있음.
- `Paste Option` 이 유효값 목록 밖이면 `replace` 로 폴백(방어).

### Transfer > Mirror Key
- **두 가지 미러 모드** (Behavior 체크박스, v01.08~). 둘 다 프레임 `t` 마다 `_mirrored_values` 가
  타겟 로컬 TRS(dict)를 계산하고, `getAttr(..., time=t)` 로 타임라인을 옮기지 않고 평가한다:
  - **Behavior (기본, ON)** (v01.09~): 소스의 **로컬 채널 값**(translate/rotate)을
    `getAttr(src.attr, time=t)` 로 읽어 타겟에 **그대로 복사**한다(행렬·반사 연산 없음). Maya
    `mirror joints` 의 **Behavior** 세팅으로 만든 좌우 축 반전 리그는 컨트롤러 자체가 거울상으로
    정렬돼 있어, 로컬 채널 값 복사만으로 대칭 포즈가 된다. **반사축(Mirror Axis)에 무관**하므로
    Behavior ON 이면 Axis 라디오가 비활성. 예: rotateOrder zxy `(-10,-3,-50)` → 타겟도
    `(-10,-3,-50)`(소스 order 그대로). 값 자체를 복사하므로 rotateOrder 변환도 일어나지 않는다.
  - **Orientation (OFF)**: 순수 월드 반사(반사축 사용). 소스를 `worldMatrix`(오일러 무관)로 읽고
    `world = refl · Ms · refl` 후 `local = world · targetParentInverse` 로 타겟 로컬화,
    `MEulerRotation.reorderIt(타겟 rotateOrder)` 로 **타겟 order 에 맞춰** 기록한다. `refl` 은
    반사축 대각 행렬(예: X → `diag(-1,1,1,1)`)이라 위치를 반사하고 회전을 켤레(conjugate)하므로
    **det +1(정상 회전)** 을 유지한다. 부모가 애니메이션돼도 `parentInverseMatrix` 를 t 시점으로
    읽어 정확하고, 채널 부호 반전을 쓰지 않아 양쪽 order 가 무엇이든 결과 월드 포즈가 동일하다.
- **페어링**(`resolve_pairs`): 이름의 토큰을 양방향 치환해 후보를 만들고 **씬에 존재하는 첫 후보**를
  페어로 삼는다(`objExists` 로 거르므로 `_l` 이 `arm_lower` 에 잘못 걸려도 무시됨).
  토큰이 없으면 **센터 컨트롤**로 보고 self-mirror(같은 컨트롤 제자리 좌우 반전). 토큰은 있는데
  반대쪽 노드가 없으면 **unpaired** 로 분류해 건너뛰고 로그에 표시한다.
- **스왑 방지**: 좌·우를 모두 선택해도 한 방향만 처리한다(먼저 본 쪽이 소스). L→R 기록이 R→L
  읽기를 오염시키는 문제를 피한다.
- **채널 스킵**: 잠긴 채널(`getAttr lock`)은 제외하고, 연결/잠금으로 `setKeyframe` 이 실패하면
  해당 키만 건너뛴다. 키를 하나도 못 넣은 페어는 skip 으로 집계.
- **단일 Undo 청크** — Ctrl+Z 한 번으로 전체 취소.

### Transfer > Mirror Key — 현재 프레임만 미러(`mirror_current_frame`)
- **대상 시점 = 현재 프레임 1곳**(`currentTime`). Start/End/Time(Source keys/Bake) 컨트롤은 미사용.
  미러 수학·페어링·반사축은 구간 미러와 동일(`_mirrored_values` 공유).
- **autoKeyframe 재현(전역 autoKeyframe 상태 미변경)** — 채널의 time 애니 커브 유무로 분기한다.
  애니 판정은 `cmds.keyframe(... name=True)` 로 연결 커브를 받아 **`animCurveT*`(시간 기반)** 만
  인정한다(set-driven-key 의 `animCurveU*` 는 "키 없음"으로 취급).
  - **Per-channel (auto-key, 기본)**: 채널에 time 커브가 **있고 값이 바뀌면**(`|old-new| > tol`,
    `tol=1e-6`) 현재 프레임에 `setKeyframe`. 커브가 **없던 채널은 `setAttr` 로 포즈만**(키 생성 안 함).
    값이 안 바뀐 키 채널은 no-op.
  - **Per-object**: 타겟의 대상 채널 중 **하나라도** time 커브가 있으면 **대상 채널 전부**
    현재 프레임에 `setKeyframe`(없던 채널엔 커브 신규 생성). 전혀 없으면 전부 `setAttr`(포즈만).
- **채널 스킵**: 잠긴/연결로 실패한 채널은 건너뛰고, 아무것도 못 건드린 페어는 skip 으로 집계.
- **단일 Undo 청크** — 키+`setAttr` 가 Ctrl+Z 한 번으로 복원.

### Bake > Bake
- **대상 = Bake List 항목**(`get_all_items()`). **씬 선택이 아니라 리스트업된 노드만** 굽는다.
  선택만 하고 리스트가 비어 있으면 `Add controllers to the Bake List first.` 경고 후 중단.
- **구간**: **Current timeline** = `playbackOptions` 의 min/maxTime(재생 슬라이더 범위, 애니메이션 전체
  범위가 아님). **Custom range** = Start/End 입력값(빈값/`Start>End` 면 경고).
- **엔진**(`bake_manager.BakeManager.bake`): 프레임 루프 없이 `cmds.bakeResults` 단일 호출
  (`sampleBy=1`, `preserveOutsideKeys=True`, `sparseAnimCurveBake=False`). 베이크 동안
  `refresh(suspend=True)` 로 뷰포트 갱신을 막고, 끝나면 **현재 프레임 복원 + 뷰포트 해제**.
  → currentTime/xform 반복이 없어 6000+프레임 × 50~100 컨트롤러에서 수십 배 빠르다.
- **Keep constraints**(기본 ON) → `disableImplicitControl=False`: 컨스트레인트 구동 노드는
  `pairBlend` 가 삽입되어 **컨스트레인트가 남고 키와 공존**한다(`blendParent1` 로 전환). OFF → `True`:
  구동을 끊고 키만 남기는 **bake down**. (이 툴은 컨스트레인트를 만들거나 `delete` 하지 않는다.)
- **Channels**: 체크한 그룹만(T=tx/ty/tz, R=rx/ry/rz, S=sx/sy/sz). 모두 끄면 경고.

### Bake > Locator (`locator_bake_manager.LocatorBakeManager.bake`)
- **방식**: 로케이터 + 임시 `parentConstraint`(끈 채널은 skip) (+ Scale 이면 `scaleConstraint`) →
  **`bakeResults` 한 번**(`simulation=True`, 전 로케이터 · 전 구간, `disableImplicitControl=True`) → 임시 컨스트레인트 삭제 →
  (옵션) 회전 커브 `filterCurve -f euler`. 리프레시 정지 · undo 한 덩어리 · 현재 시간 복원.
- **게이지**: `bakeResults` 한 번은 진행률을 알려 주지 않는다. `simulation` 베이크가 프레임마다 시간을 옮길 때
  `MDGMessage.addTimeChangeCallback` 이 불리는 것을 쓴다(mayapy 2024 실측: 1 ~ 200 → 201 회).
  ★ 구간을 쪼개 여러 번 부르지 않는 이유: 첫 호출의 `disableImplicitControl` 이 컨스트레인트를 끊어 다음 구간이 안 따라온다.
  그래서 **Cancel 은 없다**(C++ 베이크 한 번을 중간에 끊을 수 없다).
- ★ **rotateAxis 수정**(v02.56): `parentConstraint` 는 원본의 **rotateAxis 를 반영하지 않는다** — rotateAxis (10, -20, 5) 인
  원본에서 로케이터가 **매 프레임 23.26° 어긋났다**(예전 시험 씬엔 rotateAxis 가 없어 드러나지 않았다). 이제 로케이터를 원본의
  현재 월드 자세에 먼저 놓고(`_snap_to`, 스케일은 1) **`maintainOffset=True`** 로 건다 — 일정한 rotateAxis 차이가 오프셋으로 흡수된다.
  수정 뒤 원본과 7e-15.
- **Fast**(v02.56, `fast=True`): 로케이터만 만들고 컨스트레인트 · `bakeResults` 없이 `sample_world` → `decompose` → `write_curves`.
  - `sample_world`: `Pm = inverse(matrix) * worldMatrix` 를 Start 에서 한 번, 프레임마다 `getAttr node.matrix -time f`
    (DG 컨텍스트 평가 — 그 노드의 상류만) 로 `W = matrix * Pm`.
  - `decompose`: 로케이터 회전 순서로 오일러, 직전 프레임에 `closestCut`(같은 회전, ±360 만 이음). 이동은 내부 단위(cm) 그대로 커브에.
  - `write_curves`: ★ `animCurve.ktv` 는 `setAttr` 로 못 쓴다("should be set with the keyframe or setKeyframe command").
    임시 커브를 `createNode`(undo 됨) → API `addKeys` → `copyKey` / `pasteKey -option replaceCompletely`(undo 됨) → 임시 커브 삭제.
    undo · redo 모두 정확, 1000 키 0.006 s.
  - 부모가 움직이는 경우를 프레임마다 `worldMatrix -time` 으로 읽는 방식도 재 봤지만, 깊은 계층(30 단계 × 5 × 300f)에서
    호출마다 부모 체인을 다시 평가해 **0.91 s**(일반 0.17 s)라 넣지 않았다 — 부모가 움직이면 일반 경로.
  - 시험 `tests/test_locator_bake_fast.py` **18/18**: 정지 부모 · 컨스트레인트가 걸렸지만 안 움직이는 부모 · 조인트(jointOrient) ·
    씬 단위 m 모두 원본과 1e-6 이내(실측 7e-15), 움직이는 부모는 Start 프레임만 맞음(의도), 매 프레임 키 · 회전 커브 연속 ·
    임시 커브 없음 · undo / redo · 시간 변경 0 회 · 무거운 씬 속도. UI 시험 36/36.
- **실패 정리**: 중간에 예외가 나면 이번에 만든 로케이터 · 컨스트레인트를 지우고 `[Error]` 를 로그에 — 반쯤 만든 결과를 남기지 않는다.
- **정확도**(시험 `tests/test_locator_bake.py` 25/25): 네임스페이스 + 키 있는 부모(회전 · 이동 · 스케일 2) 아래 zxy 컨트롤,
  jointOrient 있는 조인트 모두 **월드 T/R 오차 1e-13**, Scale 켜면 월드 행렬 전체 1e-13. UI 시험 `tests/test_locator_bake_ui.py` 20/20
  (탭 · Get Current / Get Sel Range / Get Timeline · 진행 팝업 3단계 · 게이지 100% · 리네임 뒤 UUID).
- **Constrain Objects**(v02.37, `LocatorBakeManager.constrain_objects`): 베이크 · 정리 뒤 같은 undo 덩어리 안에서 `mo=False` 로
  로케이터 -> 오브젝트(**v02.62 부터 Start 로 시간을 옮겨 `mo=True`** — 피벗 · rotateAxis 차이를 오프셋이 흡수. 로케이터는 `pivot_local` 로 회전 피벗에). 막힌 축 판정 `_blocked_axes` = 잠김 · 부모 compound 연결 · animCurve 아닌 소스(scale 은 animCurve 도).
  종류 하나가 실패해도 경고만 남기고 나머지는 계속. 시험 `tests/test_locator_bake_constrain.py` **34/34**: Parent · Point+Orient ·
  Parent+Scale(스케일 2 부모) 모두 **오브젝트 월드 오차 1e-15**, 로케이터 이동 → 오브젝트 따라옴, 잠김 tz · multiplyDivide 가 구동하는 ry 축 skip,
  키 있는 sx skip, undo, 부분 실패. UI 시험 31/31(기본 끔 · Parent 기본 · 배타 · 굽지 않은 채널 거부 · 4단계 팝업).
- **구간 블렌드**(v02.61, `constrain_objects(blend_range=)`): `_blocked_axes` 는 animBlendNode(`animBlendNodeBase`) 구동도 키로 본다(scale 은 여전히 막힘).
  컨스트레인트 뒤 `blend_plugs(con)` = 그 컨스트레인트가 끼운 pairBlend 의 `weight` 를 구동하는 plug(`obj.blendParent1` 등) → `key_blend_range` step 키.
  키 없는 채널 묶음은 `_ensure_keyed` 로 지금 값 키 먼저. Bake 탭은 `BakeManager.range_blended_objects`(pairBlend 웨이트에 키) 오브젝트를
  `bake_layered(unwrap_rotation=True, edge_keys=True)` 로 굽는다(레이어가 없어도). 대상 커브는 `pairblend_curve`(pairBlend 입력 1) 로도 찾는다.
  시험 `tests/test_locator_bake_layers.py` **28/28**: 레이어 채널 판정 · Base + additive + override(weight 0.5) 컨트롤 → 걸림 · 새 레이어 없음 ·
  blendParent1 0/1/1/0 step · 로케이터를 옮기면 구간 안 따라옴 / 밖 원래 월드 · **Bake 탭 → 로케이터 삭제 = 전 프레임 같은 움직임(1e-3)** · 레이어 그대로 ·
  레이어 없는 / 키 없는 오브젝트 · 구간 끔 · Point + Orient(blendPoint1 / blendOrient1) · Scale 경고 · 큰 회전 경계 · 잠긴 축 · undo.
  ★ mayapy 에선 `currentTime` 도 undo 대기열에 쌓인다 — 시험에서 시간을 옮긴 뒤 undo 하면 그것만 되돌아간다.

### Bake > Counter Layer
- **엔진**(`counter_layer_manager.CounterLayerManager.create`): 두 번 훑기. ① 체크한 레이어(+ 새 보정 레이어)를
  `mute` 하고 `currentTime` 루프로 `worldMatrix[0]` 스냅샷(`getAttr(time=)` 은 값은 같지만 3 배 느리다) → 뮤트 복원.
  ② 프레임마다 `xform -ws -m <스냅샷>` → `xform -q -t` · `getAttr rotate` 로 로컬 목표값 →
  `setKeyframe(obj, at=a, t=f, v=val, animLayer=L)` — 이 명령이 **"최종 평가값이 val 이 되도록"** 레이어 기여를 역산한다
  (누적 모드 by-layer/by-component · weight · 아래 override · `jointOrient` · 회전 순서 · 피벗을 우리가 계산하지 않는다).
- **회전 동치해**: `MEulerRotation.alternateSolution` + `setToClosestCut(지금 로컬 회전)` + `asMatrix().isEquivalent`
  확인. `setToClosestSolution` 은 짐벌 근처에서 다른 회전을 돌려줘 쓰지 않는다.
- **청크**: `CHUNK_FRAMES = 200`. 청크마다 뮤트 토글 2회(싸다). 쓰기 비용 0.9 ms/(오브젝트·프레임) 이 지배적.
- **검사**(`validate`): 레이어 존재·뮤트 아님·Base 아님·solo 없음 → 거부. 채널 `lock` / 입력이 `animCurve*`·`animBlendNode*`
  가 아닌 것(부모 compound 포함) → 건너뛰고 경고. 잠긴 채널은 `animLayer -at`·`xform`·`setKeyframe`(반환 0) 이
  **전부 조용히 지나가므로** 반드시 사전 검사.
- **Zero outside**: 보정 레이어의 **커브 노드에 직접** `setKeyframe(curve, t=s-1 / e+1, v=0)`. `animLayer` 경로로 0 을
  찍으면 "최종값 0" 으로 역산되어 identity 가 아니다.
- **Skip unchanged**: 쓰기 루프에서 글로벌 켜진 월드와 스냅샷을 비교해 **어느 프레임에서도** 안 바뀐 오브젝트는 끝에서
  커브 삭제 + `removeAttribute`.
- **Auto Keyframe**: 실행 중 `autoKeyframe -state false` → 복원. 현재 프레임도 복원. `undo_chunk` + `suspend_refresh`.
- **새 레이어 위치**: 마야가 `children[-1]`(맨 위)에 만든다. 사용자가 뒤에 다른 레이어 아래로 옮기면 by-layer 회전 누적에서는
  결과가 달라질 수 있다.
- **단일 Undo 청크** — Ctrl+Z 한 번으로 전체 취소.
- **Hold = Stationary**(`hold=HOLD_STATIONARY`, v02.29~): ① `detect_spans` — 체크한 레이어를 뮤트하고 `start-1..end`
  를 `currentTime` 루프로 돌며 이전 프레임 대비 월드 위치/쿼터니언 변화를 재서 정지 프레임(bytearray)과 누적 이동량
  (`array('d')` 거리·각도)만 남긴다 → 연속 정지 프레임 묶음 = 구간(`min_span` 미만 버림). ② `_stationary_plan` — 레이어
  켠 채 구간마다 앵커 프레임 포즈(위치 + 쿼터니언)와 구간 시작/끝 델타(앵커 − 그 프레임), 사이 구간 표
  `(g0, g1, D0, D1)`. 첫 구간 앞은 `g0 = start, D0 = 0`, 마지막 구간 뒤는 `g1 = end, D1 = 0`(`zero_outside=False` 면
  경계 델타 유지). 구간이 Start/End 에 걸치면 앵커 = 경계, 전구간 정지 · 구간 없음은 제외 + 경고. ③ 쓰기는 같은 청크
  루프인데 스냅샷 뮤트 목록이 **보정 레이어만**이고, 목표 = `_stationary_target`(구간 안 = 앵커 포즈, 사이 = 스냅샷
  위치 + 보간 델타 · 스냅샷 회전 × slerp 델타 — 월드 원점 기준 행렬 보간은 금지, 회전 델타가 큰 호를 그린다).
  분배 비율 `_frac`: By travel = 누적 이동량 차 / 구간 총 이동량(0 이면 각도, 그것도 0 이면 선형).
- **채널 일부만 키를 찍을 때**(Translate only 등, `len(usable) < 6`): `xform -m` 이 건드린 나머지 채널을
  `xform -m <현재 월드>` 로 되돌린 뒤 키를 찍는다 — 키 없는 정적 채널이면 setAttr 가 그대로 남기 때문(회귀 T28b).
- **프레임마다 뮤트 토글 금지**: 실제 씬에서 16 ms/프레임(청크 스냅샷 5배). 정지 판정은 반드시 레이어 뮤트 상태에서
  (켜진 채로는 어떤 프레임도 정지가 아니다).

### Bake > Merge Layers (`layer_merge_manager.LayerMergeManager.merge_range`)
- **엔진 = 마야 그대로**: `bakeResults(plugs, time=(s, e), sampleBy, simulation=False, disableImplicitControl=False,
  preserveOutsideKeys=True, destinationLayer=X, resolveWithoutLayer=[소스들 (+ 기존 대상 자신)])`. 마야 `animLayerMerge`
  와 다른 점은 `-time`, `-preserveOutsideKeys`, 기존 레이어가 대상이면 **mute 하지 않는 것**, `-removeBakedAttributeFromLayer`
  를 쓰지 않는 것뿐이다. 32 채널씩 나눠 호출해 진행률을 낸다(채널은 독립 — 한 번에 부르는 것과 시간이 같다, 실측 15.8s vs 15.1s).
- **plug 집합** = 중화되는 소스들의 합집합(대상 자신의 채널은 다시 굽지 않는다). additive 소스는 커브 있는 멤버 +
  **정적 값이 identity 가 아닌 멤버**(blend 노드 `inputB`), override 소스는 **모든 멤버**(키 없이도 정적 값으로 덮는다).
  by-layer(쿼터니언) 회전이 끼면 그 노드의 `rotateX/Y/Z` 를 **셋 다** 넣는다(하나가 빠지면 bake 가 맞출 수 없다 — 실측 2.0 차이).
- **세 경로**: 기존 레이어(대상 커브에 경계 키 → bake → 대상에 없던 채널은 경계에 identity / 정적 값 키) · 새 레이어(모드 ·
  누적 모드 = 마야 Auto 규칙, `moveLayerAfter <가장 위 소스>`, `addRelatedKG false` 로 멤버 추가, **mute 한 채** bake,
  additive 면 경계 identity 키 / override 면 weight 를 밖 0 안 1) · BaseAnimation(임시 additive · by-component · additive
  scale 레이어를 `children[0]` 앞 = 맨 아래에 굽고 `base'(f) = base(f) + c(f)` 로 접은 뒤 삭제. base 에 커브가 없던 plug 는
  `setKeyframe(plug, animLayer=root)` 로 커브만 만들고 값은 **커브 노드에** 쓴다 — `animLayer` 경로는 역산한다).
- **소스 중화**: additive = 커브마다 `s-1` / `e+1` insert + `keyTangent fixed` → `cutKey (s, e)` → `s` identity `-ott step`,
  `e` identity(identity = 0, 스케일이고 `scaleAccumulationMode` 가 Multiply(1) 면 1). 커브 없는 정적 멤버는 커브를 만들어
  밖은 그 값, 안은 identity. override = `weight` 계단(`s-1` 현재 step · `s` 0 step · `e` 0 step · `e+1` 현재; weight 가
  애니메이션이면 insert + fixed 뒤 구간을 지우고 0 키).
- **왜 step 인가**: `s` 와 `e` 사이에 identity 두 키만 남으면 auto 탄젠트가 이웃(`s-1`) 값 때문에 기울어 구간 안이 0 이
  아니게 된다. `s` 의 out-tangent 가 step 이면 `[s, e)` 가 정확히 identity 다.
- **검사**(`validate`): 위 거부 조건 전부 → `(0, "[Merge Layers] Skipped : ...")`, 씬 불변. 잠긴 plug 는 제외 + 경고.
- **Verify**: `currentTime` 루프로 `Start-5..End+5` 정수 프레임의 채널 값을 전후 비교(월드가 아니라 채널 — 채널이 같으면
  월드도 같다). 허용치 1e-4.
- `undo_chunk` + `suspend_refresh`, 현재 프레임 복원, 결과 레이어만 `selected` + `preferred`.

### Transfer > Follow (`follow_match_manager.FollowMatchManager.match_follow`)
- **매칭 모드**:
  - **n<-n**(`one_to_many=False`, 기본): `Target[i] → Follower[i]`. 개수가 다르면 **경고 후 중단**
    (Copy/Mirror 와 달리 짧은 쪽 처리 없이 막는다 — 추종 대상이 어긋나면 결과가 무의미하므로).
  - **1<-n**(`one_to_many=True`): target 이 **정확히 1개**여야 하며(아니면 경고 후 중단),
    `pairs = [(target, flw) for flw in followers]` 로 모든 follower 가 그 하나를 추종.
- **매치 수학(rotateOrder 무관)**: 프레임 `t` 마다
  `local = worldMatrix(target) · parentInverseMatrix(follower)` 를 `MTransformationMatrix` 로 분해해
  위치(`translation`)·회전(`rotation` 쿼터니언)·스케일(`scale`)을 얻고, 회전은 **follower 자신의
  rotateOrder** 로 재분해한다(`MEulerRotation.reorderIt`). `getAttr(..., time=t)` 로 타임라인을 옮기지
  않고 평가하므로 부모가 애니메이션돼도 정확하다.
- **Maintain Offset**(`maintain_offset`, 행렬 연산으로 구현 — 컨스트레인트 노드 없음): 끄면 **offset 0**
  (target 과 정확히 일치). 켜면 **start(구간 시작) 프레임**에서 페어마다 1회
  `offset = worldMatrix(flw) · worldInverseMatrix(tgt)` 를 측정하고, 이후 매 프레임
  `local = offset · worldMatrix(tgt) · parentInverseMatrix(flw)` 로 분해한다. `parentConstraint
  maintainOffset=True` 와 동등하되 노드/사이클/평가순서 오류가 없다(레거시 `JUN_PY_MatrixCon_01_01`
  의 offsetMat 로직과 동일).
- **Point**(`point_translate`, v02.23): Maintain Offset 과 함께일 때 위치만 바꾼다. start 프레임에서
  `point_offset = (worldMatrix(flw) · parentInverse(flw)).t − (worldMatrix(tgt) · parentInverse(flw)).t`
  (follower 부모 공간 벡터)를 재고, 매 프레임 `t = (worldMatrix(tgt) · parentInverse(flw)).t + point_offset`.
  pointConstraint 의 offset 정의와 같다. 회전 · 스케일은 위 offset 행렬 그대로.
  검증 `tests/test_follow_point.py` 13항목: 실제 `pointConstraint` / `parentConstraint(skipRotate)` /
  `orientConstraint` (모두 maintainOffset) 로 구운 값과 오차 1e-15 (부모가 돌아간 follower 포함).
- **blend(0~1) 는 키 값에 베이크**(레이어 weight=1 유지): 원본 평가값 `O` 와 매치값 `M` 을 섞어 최종
  `F` 를 만든다 — 위치/스케일 선형 lerp `F = O + (M−O)·b`, 회전 쿼터니언 **slerp**(최단호). `blend==0`
  이면 아무것도 안 쓰고 반환(원본 유지), `blend==1` 이고 override(/베이스)면 `F=M` 단축 경로.
- **2-pass(원본 오염 방지)**: 먼저 구간 전체의 원본 `O`(additive 면 레이어 뮤트로 base `B` 도)를
  **모두 읽은 뒤** 키를 쓴다. 먼저 쓴 키가 이후 `O` 읽기를 오염시키는 문제를 피한다.
- **애니메이션 레이어**: **선택된 레이어**의 첫 레이어에 키를 굽는다(여러 개면 첫 번째, 로그 표시).
  `animLayer` 에는 선택 레이어 목록을 주는 전역 쿼리가 없으므로 `cmds.ls(type="animLayer")` 로 전체를
  나열한 뒤 레이어마다 `animLayer(lyr, q=True, selected=True)` 로 검사한다. 채널을 레이어 멤버로
  등록(`animLayer edit attribute`) 후
  `setKeyframe(..., animLayer=layer)`. 모드별 기록값:
  - **override**(weight 1): 평가값 = 레이어 값 → **`V = F`**(최종값 그대로).
  - **additive**(weight 1): 평가값 = base + 레이어 값 → 위치/스케일 **`V = F − B`**(스케일은 `F / B`),
    회전 **`V = B⁻¹ · F`**(회전 합성). base `B` 는 레이어를 잠시 뮤트해 읽고 끝나면 복원.
  - 선택 레이어 없음 / **BaseAnimation** → 레이어 인자 없이 베이스 커브에 `V = F`.
- **채널 스킵**: 잠긴 채널(`getAttr lock`)은 제외하고, 연결/잠금으로 `setKeyframe` 이 실패하면 해당
  키만 건너뛴다. 키를 하나도 못 넣은 follower 는 skip 으로 집계.
- **성능**: 베이크 동안 `refresh(suspend=True)` 로 뷰포트 갱신을 막고, 끝나면 현재 프레임 복원 +
  뷰포트 해제. **단일 Undo 청크** — Ctrl+Z 한 번으로 전체 취소.

### Timing > Offset (`offset_hold_manager.OffsetHoldManager.apply_offset_hold`)
- **대상 = Offset/Hold List 항목**. 씬 선택이 아니라 리스트업된 노드만 처리한다(리스트가 비면 경고).
- **채널 스코프**: 채널박스 선택 어트리뷰트가 있으면 그 채널만(`attribute`), 없으면 오브젝트의 모든
  애니메이션 플러그(`listAnimatable` 중 키가 1개 이상인 것). 시간 기반 키만 대상.
- **포즈 프레임**: 오브젝트별로 **대상 플러그들의 키 시점 합집합**을 정렬·중복제거해 '포즈'로 삼는다.
  모든 대상 채널이 같은 포즈 인덱스를 공유하므로 동일한 plateau 구조로 동기화된다.
- **값 샘플링**: 각 포즈 프레임에서 `getAttr(plug, time=f)` 로 평가해 값을 확보한다(그 시점에 키가
  없던 커브도 보간값으로 잡힘). **수정 전에 먼저 읽어** 재배치가 이후 읽기를 오염시키지 않는다.
- **재배치**: 플러그별로 `cutKey(clear=True)` 로 기존 키를 지운 뒤, 포즈 i 마다
  `start + i·P`(유지 시작)와 `start + i·P + Hold`(유지 끝, Hold>0 일 때)에 같은 값으로 키를 찍는다
  (P = Hold + Offset). **앵커 start** 는 입력값, 비우면 포즈 프레임의 최솟값(첫 키).
- **탄젠트**: plateau 시작 키 `in=spline, out=flat`, 끝 키 `in=flat, out=spline` → 유지 구간은 평평,
  보간 구간은 spline 가속·감속(첫 키 in / 마지막 키 out 은 무의미하므로 영향 없음). Hold=0 이면
  포즈당 키 1개(spline)로 순수 리타이밍.
- **단일 Undo 청크** — Ctrl+Z 한 번으로 전체 취소.

### Timing > Stagger (`stagger_offset_manager.StaggerOffsetSession`)

- **배치 공식**: 리스트 i 번째 오브젝트의 `[Start, End]` 구간 키를 `i × Offset` 만큼 민다
  (i = 0 은 제자리). 결과 구간은 `[Start + i·Offset, End + i·Offset]`.
- **이동 방식**: `cmds.keyframe(..., time=(s, e), relative=True, timeChange=i·delta)` **상대 이동만**
  쓴다. 커브를 `cutKey` 로 지웠다 `setKeyframe` 으로 재생성하지 않으므로 **탄젠트(타입/각도/weight)·
  인피니티·애님 레이어 소속이 그대로 보존**된다. (재생성 방식은 커브 노드가 새로 만들어져 애님 레이어
  소속이 바뀔 수 있어 쓰지 않는다.)
- **세션 / 비누적**: 세션은 (리스트 순서 + 구간 + 채널 스코프)를 **시작 시점에 고정**하고, 지금 적용된
  offset(`applied`)을 들고 있는다. 스핀박스가 바뀌면 **차이(delta)만** 이동시킨다 — i 번째 키는 항상
  `[Start + i·applied, End + i·applied]` 에 있으므로 그 구간을 `i·delta` 만큼 밀면 정확히
  `[Start + i·new, End + i·new]` 가 된다. 그래서 값을 왕복해도 **누적되지 않는다**.
  리스트/구간이 바뀌면 세션을 버리고(미리보기는 원위치) 새로 만든다.
- **인덱스 보존**: 리스트 항목 중 **씬에 없거나 키가 없는** 것은 제외되지만, 나머지 항목은
  **리스트에서의 원래 위치**를 배수로 그대로 쓴다(제외된 항목 때문에 뒤 항목의 배수가 당겨지지 않음).
  제외 개수는 로그에 `(N skipped: missing or no keys)` 로 표시.
- **채널 스코프**: 세션 시작 시점의 채널박스 선택 어트리뷰트가 있으면 그 채널만, 없으면 모든 커브.
  (도중에 채널박스 선택이 바뀌어도 진행 중인 세션은 흔들리지 않는다.)
- **Undo (v01.32~, settle 모델)**: 세션은 두 값을 들고 있다 — `applied`(지금 씬에 보이는 값)와
  `settled`(undo 큐에 기록까지 끝난 값).
  - `preview()` 는 `cmds.undoInfo(stateWithoutFlush=False)` 로 **undo 큐에 올리지 않고** 즉시 반영만 한다
    (드래그 중 undo 항목이 수백 개 쌓이는 걸 막는다). `state=False` 는 히스토리를 통째로 날리므로 쓰지 않는다.
  - 조작이 멎으면 UI 가 `settle(v)` 를 부른다: **undo 를 끈 채 `settled` 로 되돌린 뒤**, undo 청크 안에서
    `settled → v` 를 한 번에 이동시키고 `settled = v` 로 갱신한다. undo 는 '그 명령의 역연산' 을 현재
    상태에 적용하므로, 이렇게 해야 **Ctrl+Z 가 정확히 이전 `settled` 로** 돌아온다
    (restore-before-commit — A00380_MeshTool 에서 검증한 패턴).
  - 그 결과 **슬라이더를 아무리 흔들어도 조작 한 번 = undo 항목 한 개**이고, 첫 조작이면
    Ctrl+Z = 원위치 = **Reset 과 동일**하다.
  - `restore()` = `settle(0)`. 이미 기록된 게 있으면 되돌리기도 **기록해야** 큐가 어긋나지 않기 때문이다
    (기록된 적이 없으면 undo 항목을 만들지 않는다).
- **씬 동기화 탐침(`scene_in_sync`)**: 사용자가 Ctrl+Z 를 누르면 씬은 이전 상태인데 세션은 그걸 모른다.
  그 상태로 계속 밀면 엉뚱한 구간을 건드리므로, **첫 움직이는 항목(index>0)의 구간 내 첫 키**를 탐침으로
  잡아 두고 "있어야 할 자리(`probe_base + index*applied`)에 키가 있는가" 를 확인한다. 어긋나면 UI 가
  **세션을 버리고**(되돌리기 시도 없이) 로그로 알린 뒤, 다음 조작에서 현재 상태 기준으로 새 세션을 만든다.
- **덮어쓰기 주의**: 구간 밖에 키가 있는 오브젝트는 밀려온 키가 그 위를 덮을 수 있다. 세션 생성 시
  이를 검사해 로그에 `WARNING ... may overwrite` 로 알린다. 기록된 결과는 Ctrl+Z 로 복구되지만,
  **Reset** 은 덮여 사라진 키까지 되살리지 못한다.

### Curve > Euler (`euler_filter_manager.EulerFilterManager.filter_range`)
- **원버튼 감지(v01.38)**: `selected_objects()` = `cmds.ls(selection=True)`(그래프 에디터의 키 선택은
  오브젝트 선택과 별개라 드래그 후에도 유지된다), `selected_key_range()` =
  `cmds.keyframe(q=True, selected=True)` 의 **min/max**(선택된 모든 키의 시간을 오브젝트·어트리뷰트에
  무관하게 전역으로 돌려주므로 여러 커브에 걸친 박스 선택도 한 번에 잡힌다). 둘 다 순수 조회라
  UI 없이도 쓸 수 있고, 씬 변경은 하지 않는다.
- **마야 네이티브 필터를 그대로 쓴다**: `cmds.filterCurve(curves, filter="euler",
  startTime=..., endTime=...)`. 오일러 언와인딩(±360°)과 플립 표현
  `(θ1+180, 180-θ2, θ3+180)` 선택은 마야가 하므로 **결과가 마야의 `Curves > Euler Filter` 와
  정확히 일치**하고, `rotateOrder` 가 `xyz` 가 아니어도(예: `zxy`) 올바르게 처리된다.
  Maya 2024 headless 로 확인 — **`startTime`/`endTime` 은 실제로 존중되어 구간 밖 키는 값이 바뀌지
  않는다**. 메뉴 명령이 전 구간을 처리하는 건 필터에 구간 개념이 없어서가 아니라 **MEL 이 구간을
  안 넘겨서**다.
- **대상 커브**: 오브젝트마다 `rotateX / rotateY / rotateZ` 애님 커브 **3개를 한 묶음**으로 넘긴다
  (오일러 필터는 회전 3축을 함께 봐야 의미가 있다). 세 축 중 하나라도 커브가 없으면 그 오브젝트는
  건너뛰고 사유를 로그에 남긴다(`no animation curve on rotateX`). 씬에 없는 항목, 구간 안에 회전
  키가 하나도 없는 항목도 마찬가지로 건너뛴다.
- **앵커(`anchor_previous`, 기본 True)**: `filterCurve` 는 **구간 안 첫 키를 기준**으로 뒤 키들을
  맞추고 그 키 자체는 바꾸지 않는다. 그래서 Start **직전 키**를 찾아(3축 중 Start 에 가장 가까운 것)
  필터 구간을 그 프레임까지 뒤로 넓힌다. 넓힌 구간 안에는 그 앵커 키 하나뿐이고 앵커는 값이 바뀌지
  않으므로, **구간 밖 키는 여전히 그대로**이면서 구간 앞쪽 이음매가 사라진다. Start 앞에 키가 없으면
  넓히지 않는다.
- **애니메이션 레이어**: `cmds.keyframe(plug, q=True, name=True)` 는 **현재 선택된 레이어의 커브
  하나**만 돌려주므로(headless 확인), 마야의 오일러 필터와 같이 **작업 중인 레이어에만** 적용된다.
  (혹시 커브가 여러 개 잡히면 첫 번째만 쓰고 `[Warning] ... animation layers` 로 알린다.)
- **변화 집계**: 필터 전/후로 각 커브의 값 스냅샷을 떠서 **실제로 바뀐 키 수**를 센다. 이 비교로
  ① 구간 밖 키가 바뀌었는지(마야 버전이 달라 동작이 바뀌는 경우를 대비한 방어 검사),
  ② **End 경계에 이음매가 생겼는지**(구간 안 마지막 키가 바뀌었고 End 뒤에 키가 있으면) 를 함께
  판정해 경고로 알린다.
- 전체 작업은 **단일 undo 청크** — Ctrl+Z 한 번으로 모든 오브젝트가 복구된다.

---

## 8. 로그 · 문제 해결

### 정상 로그 예시
```
# Timing / Key
5 objects : keys in [4-10f] moved +5f  (all curves)
3 objects : keys in [4-10f] deleted  (channels: translateX, translateY)
2 curve(s) held flat at start value.
Shift+A bound to Hold Selected Range.  (set: MyHotkeys)

# Pose Key
4 objects : pose key set on current frame  (rx, rz, ty)

# Copy Key
5 pairs copied (n->n, option: insert, attrs: all attrs).
4 pairs copied (1->n, option: insert, attrs: rotateX+rotateY+rotateZ).
3 pairs copied (n->n, option: replace, attrs: all attrs). 2 skipped (no keys / paste failed). [Warning] Base(5) / Target(3) count mismatch.
[Warning] No attribute checked (Translate / Rotate / Scale).

# Mirror Key
4 token pair(s) loaded.
3 pair(s) resolved. 1 center (self-mirror). 1 unpaired: arm_l_ctrl
4 pair(s) mirrored (axis: X).
2 pair(s) mirrored (axis: X). 1 skipped (no keys / not settable).
4 token pair(s) saved.
3 pair(s) mirrored at frame 12 (axis: X; keyed 12, posed 6).

# Bake
60 object(s) baked over [1-6000] (6000 frames, constraints kept).
60 object(s) baked over [1-6000] (6000 frames, constraints baked down).

# Merge Layers
[Merge Layers] a -> 'b' (additive) : 4 channel(s) on 1 object(s), frames 50-300 (251 samples), 0.1s. Verified: max deviation 3.6e-15 @ f46 (ctl.rotateY). One undo step.
[Merge Layers] b + a -> new layer 'Merged_Layer' (override) : 10 channel(s) on 1 object(s), frames 50-300 (251 samples), 0.2s. Placed just above 'a'. Verified: max deviation 0.0e+00 @ f45 (ctl.translateX). 'a' (override) : 7 member channel(s) without keys baked as static override values (same as Maya): ctl.rotateX, ... One undo step.
[Merge Layers] a -> BaseAnimation : 4 channel(s) on 1 object(s), frames 50-300 (251 samples), 0.1s. Verified: max deviation 7.1e-15 @ f47 (ctl.rotateY). One undo step.
[Merge Layers] Skipped : target layer 'b' weight is 0.6 - it must be 1.0 and not animated (bakeResults does not divide the weight back out; Maya always bakes into a fresh weight-1 layer). Merge into a new layer instead.
[Merge Layers] b + a -> new layer 'Merged_Layer' (additive) : 6 channel(s) ... [Warning] Verified: max deviation 0.0545 @ f53 (ctl.scaleX) - the result does NOT match the original on integer frames (masked by an override above? smart bake?). Undo if that is not what you want. Warning : Smart bake is on (tol 0.5) - the result matches the original only within that tolerance.

# Follow
4 follower(s) matched over [1-24] (24 frames, blend 1.0, n<-n, no-offset). No anim layer selected; keys on base curves.
4 follower(s) matched over [1-24] (24 frames, blend 0.5, n<-n, offset). Layer 'AnimLayer1' (override).
5 follower(s) matched over [1-24] (24 frames, blend 1.0, 1<-n, offset). No anim layers; keys on base curves.
3 follower(s) matched over [1-24] (24 frames, blend 1.0, n<-n, no-offset). Layer 'AnimLayer2' (additive). 1 skipped (no settable channels / no node).

# Offset & Hold
3 object(s) re-timed (hold 10f / offset 30f)  (all curves)
2 object(s) re-timed (hold 10f / offset 30f)  (channels: translateY)  (1 skipped: no keys)

# Euler Filter
Euler filter: 1 object(s), 9 key(s) changed in [20-40f].  Anchored to the key before Start on 1 object(s).
Euler filter: 2 object(s), 18 key(s) changed in [20-40f].  Anchored to the key before Start on 2 object(s).  Skipped 2: noAnim_loc (no animation curve on rotateX), ghost_ctrl (missing in scene)
Euler filter: 1 object(s), 3 key(s) changed in [0-20f].  [Warning] 1 object(s) now step at the End boundary (keys after End were left untouched, as requested): arm_l_ctrl
Euler filter: 1 object(s), 0 key(s) changed in [20-40f].  Rotations were already continuous inside the range (nothing to unwind).
Euler filter: nothing to do. (1 skipped: arm_l_ctrl (no rotation keys in range))

# Euler Filter from Selection (v01.38~)
[From Selection] 3 target(s) from scene selection, range [20-40f] from the selected keys.
Euler filter: 3 object(s), 27 key(s) changed in [20-40f].  Anchored to the key before Start on 3 object(s).
```

### 경고 메시지
- `No objects selected.` — (Timing > Move / Key > Pose Key) 선택된 오브젝트 없음.
- `Offset is 0.` — (Timing > Move) Offset 이 0.
- `No keys selected in Graph Editor.` — (Hot Key > Main 의 Hold / Timing > Move 의 선택 키 모드) 그래프 에디터에 선택된 키 없음.
- `[WARN] ... curve(s) not moved - a key already exists at the destination: <curves>` — (Timing > Move 선택 키 모드) 도착 프레임에 키가 있어 건너뛴 커브.
- `Shift+A not bound: active hotkey set is locked. ...` — 핫키 세트가 잠김(커스텀 세트로 전환 필요).
- `No axis checked.` / `[Warning] <attr> is checked but empty.` — (Key > Pose Key) 축 미체크 / 값 비어 있음.
- `[Warning] Fill both Base and Target lists.` — (Transfer > Copy Key) Base/Target 비어 있음.
- `[Warning] No attribute checked (Translate / Rotate / Scale).` — (Transfer > Copy Key)
  Attributes 9개를 모두 꺼 둔 채 실행.
- `[Warning] Enter Start / End.` / `[Warning] Start (n) is greater than End (m).` — (Copy Key) 시간 범위 오류.
- `[Warning] Base(n) / Target(m) count mismatch.` — (Copy Key) 두 리스트 개수 불일치(짧은 쪽만 복사).
- `[Warning] Select source controllers first.` — (Mirror Key Auto) 선택된 컨트롤 없음.
- `[Warning] No pairs resolved.` — (Mirror Key Auto) 토큰으로 페어를 못 찾음(unpaired 만 있음).
- `[Warning] Enable Translate and/or Rotate.` — (Mirror Key) 채널 토글이 모두 off.
- `[Warning] Source(n) / Target(m) count mismatch.` — (Mirror Key Manual) 두 리스트 개수 불일치.
- `[Info] mirror_tokens.json not found. Using built-in defaults.` — JSON 없음(기본 토큰 사용).
- `[Warning] Add controllers to the Bake List first.` — (Bake) Bake List 가 비어 있음(씬 선택만으론 안 됨).
- `[Warning] Enter Start / End.` / `[Warning] Start (n) is greater than End (m).` — (Bake Custom) 시간 범위 오류.
- `[Warning] Enable at least one channel group.` — (Bake/Follow) Translate/Rotate/Scale 모두 off.
- `[Warning] Fill both Target and Follower lists.` — (Follow) Target/Follower 비어 있음.
- `[Warning] Target(n) / Follower(m) count mismatch.` — (Follow, n<-n) 두 리스트 개수 불일치(중단).
- `[Warning] 1<-n mode needs exactly 1 target (got n).` — (Follow, 1<-n) Target 이 1개가 아님(중단).
- `[Warning] Invalid Blend value.` — (Follow) Blend 입력이 숫자가 아님.
- `[Info] Blend is 0; follower animation unchanged.` — (Follow) blend=0 이라 아무것도 안 함.
- `[Warning] Add objects to the Offset/Hold List first.` — (Offset & Hold) 리스트가 비어 있음.
- `[Warning] Enter Hold and Offset.` — (Offset & Hold) Hold/Offset 입력 누락.
- `[Warning] Hold + Offset must be greater than 0.` — (Offset & Hold) 둘 다 0(주기 0).
- `No animated objects to process. (n skipped: no keys)` — (Offset & Hold) 리스트 항목에 키가 없음.
- `[Warning] Add controllers to the Euler Filter List first.` — (Euler Filter) 리스트가 비어 있음.
- `[Warning] Select controllers in the scene (or add them to the Euler Filter List) first.` —
  (Euler Filter from Selection) 씬 선택도 리스트도 비어 있음.
- `[Warning] No keyframes selected. Drag-select the keys of the range in the Graph Editor / Time Slider first.`
  — (Euler Filter from Selection) 선택한 키가 없어 구간을 알 수 없음(전 구간을 처리하지 않는다).
- `End must be greater than or equal to Start.` — (Euler Filter) End < Start.
- `Euler filter: nothing to do. (n skipped: ...)` — (Euler Filter) 대상이 전부 제외됨(회전 커브 없음 /
  씬에 없음 / 구간 안에 회전 키 없음).
- `... now step at the End boundary ...` — (Euler Filter) 구간 안 키가 펴지면서 End 뒤 키와 사이에
  점프가 생김. 구간 한정 필터의 정상적인 결과다(End 를 넓히면 사라진다).
- `... changed keys OUTSIDE the range - unexpected for this Maya version` — (Euler Filter) 방어 검사.
  `filterCurve` 의 `startTime`/`endTime` 이 이 마야 버전에서 다르게 동작한다는 뜻이니 결과를 확인하고
  필요하면 Ctrl+Z 한다.

### 자주 겪는 문제
- **이동/삭제가 일부 채널에만 적용됨** → 채널박스에서 어트리뷰트가 선택돼 있으면 그 채널만 대상이 된다.
  전체 커브에 적용하려면 채널박스 선택을 해제한다.
- **Shift+A 가 안 먹힘** → 활성 핫키 세트가 잠겨 있을 수 있다. 커스텀 핫키 세트로 전환하면 된다(Hold 버튼은 항상 동작).
- **Hold 가 커브를 건너뜀** → 해당 커브에 선택된 키가 2개 미만이다(구간을 만들려면 2개 이상 선택).
- **Pose Key 가 안 찍힘** → 오브젝트 선택 여부와 축 체크/값 입력을 확인.
- **(Copy Key) 타겟에 키가 안 붙음** → 로그의 `skipped` 확인. 원본에 해당 범위 키가 없거나 타겟 이름이 씬에 없을 수 있음.
- **(Copy Key) 엉뚱한 오브젝트끼리 복사됨** → Base/Target **순서**가 어긋남. Sort 또는 Up/Down 으로 인덱스를 맞춘다.
- **(Copy Key) 붙여넣기 모드가 예상과 다름** → Paste Option 콤보 확인(기본 `insert`). `replace`/`replaceCompletely`
  는 타겟 기존 키를 덮어쓰고, `merge` 는 병합한다.
- **(Mirror Key) 반대쪽을 못 찾음(unpaired)** → 컨트롤 네이밍이 토큰 테이블에 없을 수 있다.
  L/R Tokens 에 해당 토큰 쌍을 추가(Save)하거나, Manual 모드로 직접 매칭한다.
- **(Mirror Key) 미러 결과가 안 맞음** → ① Mirror Axis 가 캐릭터 좌우축인지(보통 X) 확인.
  ② 리그가 좌우 대칭(타겟 부모가 소스 부모의 거울상)인지 확인. ③ 비대칭/오프셋 리그면 결과가
  어긋날 수 있다.
- **(Mirror Key) 반대쪽 컨트롤러의 축 방향(up/forward)이 뒤집혀 보임** → **Behavior** 체크박스를
  확인한다. **ON**(기본)이면 타겟 고유 축을 보존(예: 오른쪽 up=−Y 유지), **OFF**면 월드 기준으로
  정렬(up=+Y)된다. 좌우 축이 반전된(behavior 미러) 리그는 ON, 양쪽 축이 동일한 리그는 OFF 가 맞다.
- **(Mirror Key) 일부 컨트롤이 skip 됨** → 소스에 해당 범위 키가 없거나 타겟 채널이 잠김/연결됨.
  로그의 `skipped` 수를 확인.
- **(Mirror Key) 센터 컨트롤이 미러 안 됨** → 좌/우 토큰이 이름에 없으면 self-mirror(제자리 반전)로
  처리된다. 의도와 다르면 Manual 모드로 지정한다.
- **(Mirror Current Frame) 키가 안 찍히는데 포즈만 바뀜** → 정상이다. 그 채널에 **기존 키(time 커브)가
  없으면** Per-channel 모드는 포즈만 적용한다(autoKeyframe 동일). 키를 강제로 찍으려면 **Per-object**
  로 바꾸거나, 먼저 해당 채널에 키를 하나 만든다.
- **(Mirror Current Frame) set-driven-key 채널이 "키 없음"으로 처리됨** → time 커브(`animCurveT*`)만
  인정하므로 드리븐키(`animCurveU*`)는 포즈만(`setAttr`) 시도된다(드리븐 입력이 있으면 skip).
- **(Bake) 아무것도 안 구워짐** → 씬에서 선택만 하고 **Bake List 에 안 넣었을** 수 있다. `Select Objects`
  로 리스트에 채운다(대상은 리스트 항목이지 씬 선택이 아니다).
- **(Bake) 굽는 구간이 예상과 다름** → Range 가 **Current timeline**(재생 슬라이더 범위)인지
  **Custom range**(입력값)인지 확인. Current 는 애니메이션 전체 범위가 아니라 현재 재생 구간이다.
- **(Bake) 키를 구웠는데 컨트롤이 안 움직임처럼 보임** → **Keep constraints**(기본 ON)면 `pairBlend`
  가 끼어 컨스트레인트가 우세할 수 있다. 컨트롤의 `blendParent1` 을 키 쪽으로 바꾸거나, 순수 키만
  원하면 **Keep constraints 를 끄고**(bake down) 다시 굽는다.
- **(Follow) follower 가 target 과 정확히 안 겹침** → ① Channels 에 필요한 그룹(보통 T·R)이 켜져
  있는지 확인. ② **Blend 가 1.0** 인지 확인(1 미만이면 원본과 섞여 덜 따라간다). ③ **Maintain Offset
  이 켜져 있으면**(v02.24~ 기본 켜짐) 정확히 겹치지 않고 start 프레임의 거리·회전을 유지하는 것이 정상(정확히 겹치려면
  끈다). ④ follower 채널이 잠겨/연결돼 있으면 그 채널은 skip 된다(로그의 `skipped` 확인).
- **(Follow, 1<-n) 실행이 막힘** → `1 <- n` 을 켰는데 Target 이 1개가 아니다(로그 `needs exactly 1
  target`). Target 리스트에 정확히 1개만 남기거나, 인덱스 1:1 로 쓰려면 `1 <- n` 을 끈다.
- **(Follow) Maintain Offset 의 기준이 헷갈림** → offset 은 **Start 프레임**에서 측정한다. 원하는
  거리·회전이 되는 프레임을 Start 로 두고(필요하면 **Get Current**) 실행한다.
- **뷰포트가 멈춤 — 커브를 편집해도 프레임을 옮겨야 반영됨** → 과거 베이크에서 `cmds.refresh(suspend)`
  가 풀리지 않고 남은 것이다(전역 상태라 다른 툴을 써도 멈춰 보인다). 하단 **Force Refresh (Unfreeze
  Viewport)** 버튼을 누르면 즉시 풀린다. 버튼이 없는 환경이면 Script Editor 에서
  `import maya.cmds as cmds; cmds.refresh(suspend=False); cmds.refresh()`. (v01.16 에서 원인 수정,
  공용 `suspend_refresh()` 로 재발 방지.)
  **v02.65~** 버튼 이름은 **Force Refresh (Fix Viewport)** — suspend 말고도 평가 그래프 재구축 · blend dgdirty ·
  현재 프레임 재평가까지 한다. 증상이 났을 때 **컨트롤러를 선택하고** 누르면 로그의 `[Viewport]` 줄에 상태와 한 일이 남는다.
  Shift+Click 은 진단만.
  **v02.67~** Evaluation mode 전환으로도 안 풀리는 경우를 위해 **열린 채 남은 undo chunk 를 닫고 꺼진 undo 기록을 켠다**.
  누른 뒤 그래프 에디터 키를 끌어 보고, 그래도 안 따라오면 `[Viewport]` 로그 전체를 알려 준다.
- **(Follow) 키가 엉뚱한 레이어/베이스에 들어감** → 실행 전에 원하는 **애니 레이어를 선택**해 둔다.
  선택된 레이어가 없으면 베이스 커브에 들어간다. 로그 끝의 `Layer '...'` / `keys on base curves` 로
  실제 대상 레이어를 확인할 수 있다.
- **(Follow) 비-베이스 레이어 결과가 베이스와 다르거나 구간 밖이 평행이동함** → v01.21 에서 수정됨.
  과거엔 additive 레이어에 델타를 넘겨 평가값이 `F−base` 만큼 어긋났다(`setKeyframe(animLayer)` 는
  값을 역산해 평가값을 맞추므로 항상 **절대값**을 넘겨야 함). 이제 어느 레이어에 구워도 베이스와 같은
  월드 결과가 나오고, 구간 밖은 원본이 그대로 유지된다. 단 **레이어 weight 는 1** 로 두고 쓴다(가정).
- **(Follow) rotateOrder 가 다른데도 회전이 맞는다** → 정상이다. target 의 월드 회전을 follower
  rotateOrder 로 재분해해 기록하므로 채널 값은 서로 달라도 월드 방향은 동일하다.
- **(Follow) Blend=0 인데 아무 일도 안 일어남** → 의도된 동작이다(원본 유지). 효과를 보려면 Blend 를
  0 보다 크게 올린다.
- **(Offset & Hold) 아무것도 안 바뀜** → 씬에서 선택만 하고 **Offset/Hold List 에 안 넣었을** 수 있다.
  `Select Objects` 로 리스트에 채운다(대상은 리스트 항목이지 씬 선택이 아니다).
- **(Offset & Hold) 일부 오브젝트가 skip 됨** → 그 오브젝트(또는 채널박스로 좁힌 채널)에 키가 없다.
  로그의 `skipped` 수를 확인한다.
- **(Offset & Hold) 일부 채널만 재배치됨** → 채널박스에서 어트리뷰트가 선택돼 있으면 그 채널만
  대상이 된다. 전체 커브에 적용하려면 채널박스 선택을 해제한다.
- **(Offset & Hold) 시작 프레임이 예상과 다름** → **Start** 가 비어 있으면 각 오브젝트의 **첫 키
  프레임**을 앵커로 쓴다(오브젝트마다 다를 수 있음). 모두 같은 지점에서 시작하려면 Start 에 값을
  입력한다(예: `0`).
- **(Offset & Hold) 유지 구간이 평평하지 않고 미끄러짐** → Offset 이 0 이면 plateau 끝과 다음 plateau
  시작이 같은 프레임이 되어 유지가 깨질 수 있다. 보간 구간을 주려면 Offset 을 1 이상으로 둔다.
- **(Euler Filter) `0 key(s) changed` 로 아무것도 안 고쳐짐** → 구간 안 키들끼리는 이미 일관돼 있다는
  뜻이다. 플립이 **Start 직전**에서 시작했다면 **Anchor** 를 켜거나, Start 를 **플립 앞 키까지** 당긴다.
- **(Euler Filter) 오브젝트가 skip 됨** → `rotateX/Y/Z` 중 하나라도 애님 커브가 없으면 건너뛴다
  (오일러 필터는 3축을 한 묶음으로 봐야 한다). 회전을 한 축만 키했다면 나머지 축에도 키를 하나 찍고
  다시 실행한다. 구간 안에 회전 키가 없어도 건너뛴다.
- **(Euler Filter) End 지점에서 회전이 툭 튐** → 구간 밖 키를 그대로 두라는 요청의 정상적인 결과다
  (`now step at the End boundary` 경고). 이음매를 없애려면 **End 를 다음 플립 지점 이후 또는 마지막
  키까지** 넓혀 다시 실행한다.
- **(Euler Filter) 애니 레이어를 쓰는데 베이스가 안 고쳐짐** → 필터는 **현재 선택된 애니 레이어의
  커브**에만 적용된다(마야 기본 오일러 필터와 동일). 베이스를 고치려면 BaseAnimation 을 선택하고
  실행한다.

---

## 로그창 (v02.14)

로그창은 **공용 위젯 `JUN_mod_log_qt_v01`** 이다. 오른쪽 위에 작은 버튼 셋이 붙어 있다.

| 버튼 | 동작 |
|------|------|
| `Expand` | 로그를 **별도 창으로 옮겨** 크게 본다. 확장 중에 들어온 로그도 같은 곳에 쌓이고, 창을 닫으면 제자리로 돌아온다 |
| `Clear` | 로그를 비운다 |
| `Copy` | 로그 **전문**을 클립보드로 |

자세한 것은 [`Framework_MOD_log_qt.md`](Framework_MOD_log_qt.md).
