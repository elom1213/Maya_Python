# A00060_jointTool_V03 — Joint Tool (사용 안내)

`A00060_jointTool_V02` 의 **탭 재분류판**이다. 기능은 하나도 빼거나 더하지 않았고,
평평하던 상위 탭 5개(그 안에 접이식 6섹션)를 **상위 탭 = 카테고리 / 하위 탭 = 기능**
의 2단 구조로 다시 나눠 담았다.

- 버전: `v03.15` (`app/config/version.py`) — `Orient > Orient / Rotate` 가 rotate 와 jointOrient 가
  **둘 다 값이 있어도 회전을 바꾸지 않는다**(축별 덧셈 → 행렬 합성) (§Orient / Rotate)
- `v03.13` — `Chain > IK Edit` 의 새 기본 **`Keep offset`**: 폴 벡터 offset 을
  안 바꾸고 체인을 폴 평면에 맞춘다(중간 조인트 투영 · 뼈 축 재정렬) (§8.3b)
- `v03.12` — `Create > From Curve` 에 **`By Count`**:
  개수(2 이상)를 정해 **POCI parameter 0~1 등분** 자리에 조인트, 체크박스로 체인/분리 (§From Curve)
  · v03.11 은 `Orient > Aim` 에 **Mode `Chain` / `Root`** — `Orient > Aim` 에 **Mode `Chain` / `Root`**: Root 는 루트 하나로
  그 아래 **모든 최하위 자식까지** 정렬한다. 두 모드 모두 이제 **움직인 자식을 원위치**시킨다 (§Aim)
  · v03.08 은 `Chain > Pole Target` 에 **`Slide`**:
  타깃을 **양 끝 사이로** 옮긴다(양수 = 첫 오브젝트 쪽, 음수 = 마지막 쪽).
  v03.08 에서 값에 **0.1 배율**을 곱해 한 칸이 10배 섬세해졌다 (§Pole Target)
  · v03.05 는 **`Fixed distance`**: 체인이 굽어도 **가운데 오브젝트와의 거리가 그대로**다 (§Pole Target)
  · v03.04 는 `Chain > Pole Target` 에 **`Create Selected`**:
  `Create` 와 같은 배선을 **씬에서 고른 오브젝트**에 건다(새 노드를 만들지 않는다) (§Pole Target)
  · v03.03 은 **`Chain > Pole Target` 하위 탭 신규** · v03.02 는 **레퍼런스 ikHandle 수정** (§8.8)
- 위치: `JUN_All/tools/A00060_jointTool_V03`
- 형태: 아키텍처 (B) — Maya 내 PySide 툴 (상위 5 × 하위 12 중첩 `QTabWidget`)
- 계획서: [A00060_jointTool_V02 탭 재분류 계획서](plans/A00060_jointTool_V02_tab_reorg_plan.md)
- **`A00060_jointTool_V02` 는 재분류 전 상태로 그대로 둔다**(저장소 관례: 새 버전은 새 폴더).
  앞으로의 작업은 **V03 에서** 한다.

> 버전 번호는 폴더명(`_V03`)에 맞춰 **`03.xx`** 로 센다. V02 는 폴더가 `_V02` 인데
> 버전은 `01.05` 에서 멈춰 있던 저장소 유일한 예외였고, 구조가 바뀌는 이번에 바로잡았다
> (`A00010_humanIKTool_V02`=02.01, `A00110_animTool_V02`=02.12 와 같은 규칙).

---

## 1. 설치 / 실행

### 드래그&드롭 설치
`__dragDrop_A00060_V03.py` 를 Maya 뷰포트로 드래그&드롭 → 현재 셸프에 **`JointTool3`** 버튼 설치.
이후 셸프 버튼 클릭으로 실행된다.

### 코드로 실행
```python
import tools.A00060_jointTool_V03 as A00060_jointTool_V03
A00060_jointTool_V03.run(True)   # True 면 DEV_MODE 에서 reload 후 실행
```

> 창은 `objectName`(`JUN_A00060_jointTool_V03_window`)으로 식별되어 재실행 시 기존 창을 닫고
> 새로 띄운다. V02 와 objectName 이 달라 **두 툴을 동시에 띄워 놓아도 서로를 닫지 않는다.**

---

## 2. 공통 UI

- 상단 **Help > About** 메뉴: 버전/작성자/업데이트 일자.
- 하단 **로그창**: 모든 작업 결과가 `[OK]` / `[ERR]` 로 표시된다. **모든 탭이 공유**한다.
- 모든 작업은 **undo chunk** 로 감싸져 한 번의 Ctrl+Z 로 되돌릴 수 있다.
- 각 리스트는 재사용 위젯 `JUN_mod_tsl_qt_v01`:
  - **Select** : 현재 씬 선택으로 리스트 교체
  - **Add / Del** : 현재 선택 추가(중복 무시) / 선택 항목 제거
  - **Up / Down** : 선택 항목 순서 이동
  - 리스트 항목 클릭 시 해당 노드를 씬에서 선택
  - 우측 상단 `Number:` 에 항목 수 표시
- **하위 탭마다 자기 리스트를 갖는다.** 리스트 제목이 곧 무엇을 담아야 하는지다
  (`Curves` / `Objects` / `Joints` / `Root Joints` / `Start` / `End` / `pole tgt`).
  V02 는 리스트 하나를 다섯 기능이 나눠 써서 같은 자리에 커브·오브젝트·조인트가
  번갈아 담겼다.
- 접이식 프레임(`CollapsibleBox`)은 **사라졌다** — 전부 하위 탭이 됐다.
- 탭 라벨은 짧게 두고 **전체 이름은 탭 툴팁**에 있다. 폭이 모자라면 말줄임(`ElideRight`).

---

## 3. 탭 구조 — 상위 = 카테고리, 하위 = 기능

분류 기준은 하나다 — **"무엇이 바뀌는가"**. 입력이 아니라 결과물로 나눈다.

| 상위 탭 | 무엇이 바뀌나 | 하위 탭 |
|---|---|---|
| **Create** | 씬에 **조인트가 생긴다** | `From Curve` · `From Object` · `Divide` |
| **Orient** | 있는 조인트의 **방향만** 바뀐다 (위치·개수 불변) | `Aim` · `Set Orient` · `Orient / Rotate` |
| **Chain** | 있는 체인의 **구조·연결**을 고친다 | `Reverse` · `Pole Target` · `Create IK` · `IK Edit` |
| **Curve** | 조인트가 아니라 **커브·디포머**를 다룬다 (조인트를 만들기 전 준비) | `Edit Curve` · `Clusters` |
| **Select** | **씬을 바꾸지 않는다** — 고르기만 한다 | `Unused Joints` |

### V02 에서 어디로 갔나

| V02 위치 | V03 위치 |
|---|---|
| Curve > joint to Crv > `Joints to Crv` | **Create > From Curve** |
| Curve > joint to Crv > `Clusters` | **Curve > Clusters** |
| Curve > joint to obj > `Match to Obj` / `Match to Sel` | **Create > From Object** |
| Curve > joint orient and rotate | **Orient > Orient / Rotate** |
| Curve > Set Orient | **Orient > Set Orient** (접힘 해제) |
| Divide | **Create > Divide** |
| Aim | **Orient > Aim** |
| Hair > Sub Tool : Curve (Separate / Remove / Rebuild) | **Curve > Edit Curve** |
| Hair > Tool : Edit > `Reverse joint chain` | **Chain > Reverse** |
| Hair > Tool : Edit > `Select Unused Joints` | **Select > Unused Joints** |
| IK Edit | **Chain > IK Edit** |
| *(MEL V05.03 의 `Make Joint Aim` = ikHandle 생성)* | **Chain > Create IK** (v03.01 에서 되살림) |

**빠지는 기능 없음. 합쳐지는 기능 없음. 버튼 이름 바뀌는 것 없음.**
사라진 것은 상위 탭 이름 `Hair` 와 접이식 섹션 제목들뿐이다
— 헤어 리깅에 쓰던 기능은 **`Curve > Edit Curve`** 와 **`Chain > Reverse`** 에 있다.

---

## 4. 탭별 사용법

### 4.1 Create — 조인트가 생긴다

#### Create > From Curve
`Curves` 리스트의 **NURBS 커브**를 따라 조인트 체인을 만든다.

- 포인트 종류 라디오:
  - `Control Vertex (Omit [1], [-2])` : CV 사용하되 두 번째·끝에서 두 번째 CV 생략
  - `Control Vertex` : 모든 CV
  - `Edit Point` : 에디트 포인트
- `Joints to Crv` : 위 옵션으로 조인트 생성 (월드 절대 좌표 — §6)
- 커브가 아닌 것이 들어 있으면 `is not a nurbsCurve` 경고를 내고 건너뛴다.

**`By Count` (v03.12~) — 개수를 정해 만든다**

커브의 포인트(CV / EP)가 아니라 **개수**로 자리를 정하는 칸이다.

| 칸 | 뜻 |
|----|-----|
| `Joint Count` | 커브마다 만들 조인트 수. **2 이상**(기본 3). 첫 개는 parameter 0, 마지막은 1, 나머지는 그 사이를 고르게 |
| `Create as chain` | **켬(기본)** = 조인트 **체인**(앞 조인트의 자식, 체인 orient aim x / up y, 마지막은 월드 정렬) · **끔** = 자리마다 **따로 떨어진 루트 조인트**(부모 없음 · 조준 없음) |
| `Joints by Count` | 리스트의 커브 전부에 실행. **한 번 누르면 undo 한 스텝** |

- 자리는 **`pointOnCurveInfo`(POCI) 의 `parameter` 를 `turnOnPercentage` 로 켠 0~1** 을
  등분한 곳이다. `3` 을 넣으면 POCI 입력 **0 · 0.5 · 1.0** 자리와 같다.
- ★ **길이 등분이 아니다.** 파라미터 등분이라 CV 간격이 불규칙한 커브에서는 조인트 간격도
  불규칙해진다. 길이로 고르게 놓고 싶으면 [`A00400_CurveTool`](A00400_CurveTool.md) 의
  `Edit > Joints` 탭을 쓴다(그쪽은 균일 배치 + 바인드까지 한다).
- **닫힌(주기) 커브**는 parameter 0 과 1 이 **같은 점**이라 마지막 조인트가 첫 조인트에 겹친다.
  자리를 임의로 옮기지 않고(그러면 POCI 와 같은 자리라는 규칙이 깨진다) 로그로 알린다.
- 커브가 부모 아래에서 이동·회전·스케일된 상태여도 자리가 맞는다(월드 좌표로 확정).

#### Create > From Object
`Objects` 리스트의 오브젝트/버텍스 위치마다 조인트를 만든다.

- `Connect` : 조인트들을 체인으로 연결 / `Separate` : 각각 분리(루트)
- `Match Rotation` (v03.14, 기본 **꺼짐**, `Separate` 에서만 활성) : 켜면 분리 조인트가 **오브젝트의 월드 회전**을
  받는다 — 값은 `jointOrient` 에 들어가고 `rotate` 는 0 (루트 조인트라 월드 오일러가 그대로). 회전·이동된 그룹
  아래의 오브젝트도 월드 기준으로 맞는다. 버텍스는 회전이 없으니 그대로 둔다. `Connect` 는 체인 방향으로
  orient 되므로 이 옵션을 무시한다.
- `Foward axis` / `Secondary axis` / `Secondary axis orient` : orient 축 옵션
- `Match to Obj` : **리스트에 담긴 항목**으로 실행
- `Match to Sel` : **지금 씬에서 선택한** 오브젝트/버텍스로 바로 실행 (리스트 불필요, §7).
  이때 읽는 것은 리스트 내용이 아니라 **이 탭 리스트의 `Order` 체크박스**다.

#### Create > Divide
시작/끝 오브젝트 쌍 사이를 직선 커브로 잇고, 그 길이를 균등 분할해 조인트를 만든다.

- `Start` / `End` 리스트(좌우)
- `Select Start End` : 현재 선택 순서로 (sel[0]~sel[n-2]) = Start, (sel[1]~sel[n-1]) = End 자동 구성.
  **v03.17~ 찍은 순서 그대로** — 버텍스도 클릭한 순서(예전엔 인덱스 순서라 Start / End 가 뒤바뀌기도 했다). 툴 창이 열려 있는 동안
  Maya Track Selection Order 를 켜 둔다(닫으면 원래대로). 창을 열기 전에 고른 것은 다시 고른다. `Add Start End` 도 같다.
- `Add Start End` : **정확히 2개** 선택 → 첫째를 Start, 둘째를 End 리스트에 추가
- `Joints Number` : 쌍마다 생성할 조인트 수 → `Make Joint Divided`
- Start/End 리스트의 항목 수는 같아야 한다.

### 4.2 Orient — 방향만 바뀐다

#### Orient > Aim
조인트를 **IK+pole 식으로 정렬**한다 — 방향만 바꾸고 **모든 joint 의 월드 위치는 보존**. 각 조인트의 +X 는
자식을 향하고, 선택한 **Aim axis** 가 폴 타깃을 향하도록 X 둘레 트위스트를 정한다.

**Mode (v03.11)** — 위쪽 `Mode` 박스의 라디오로 고른다(A00145_RigConnect Mirror 탭의 Mode 와 같은 모양).

```
┌ Mode ─────────────────────┐
│ (•) Chain   ( ) Root      │
└───────────────────────────┘
Chain :  [ Start ] [ End ] [ pole tgt ]   + Select Start End / Add Start End
Root  :  [ Root        ] [ pole tgt ]
```

- **Chain** — `Start` / `End` 쌍마다 그 사이 체인을 정렬한다(예전 그대로).
- **Root** — `Start` / `End` 대신 **`Root` 리스트 하나**. 각 루트부터 **모든 최하위 자식까지** 정렬하고,
  한 루트의 계층 전체가 **같은 줄의 `pole tgt` 하나**(모자라면 마지막 것)를 향한다.
  - 갈라지는 곳(예: 척추에서 팔)은 **첫 번째 자식**을 조준한다 — 마야 `Orient Joint` 와 같은 규칙.
    나머지 가지도 각자 끝까지 정렬된다.
  - 최하위 조인트는 조준할 곳이 없어 그대로 둔다(Chain 의 End 와 같다).
  - 조인트가 아닌 루트 · 없는 루트 · 자식 없는 루트는 건너뛰고 `[WARN]` 으로 알린다.
  - 결과 로그: `Make Joint Aim (Root) : N joint(s) under M root(s)`.

- `Select Start End` / `Add Start End` : Start·End 채우기(`Create > Divide` 와 동일 규칙, Chain 모드만)
- `Aim axis` (X/Y/Z, 기본 Y) : 폴 타깃을 향할 보조축. X 는 트위스트 축이라 보통 Y/Z.
- `Make Joint Aim` : 각 쌍의 체인을 root→leaf(부모→자식) 순으로 처리. 부모 X 를 **자식의 원본
  위치로 조준**(조준된 체인이면 X 불변=swing 보존)하고, 보조축이 pole 을 향하도록 X 둘레 트위스트를
  부모 **jointOrient 에 기록**(rotate=0). 자식이 이미 부모 X 축 위에 있으면 자식은 고정 거리만큼
  새 X 위에 놓여 **월드 위치가 그대로 유지**된다. `aimConstraint`/reparent 미사용 → 평가 cycle 없음,
  **레퍼런스 조인트에서도 동작**.
- **움직인 자식은 원위치 (v03.11)** — 위 설명은 **자식이 부모 X 축 위에 있을 때만** 맞다(mayapy 실측).
  분기점의 다른 가지(Root 모드)나 X 로 정렬되지 않은 체인은 자식이 옮겨졌다(실측 1.49). 이제 돌린 직후
  **움직인 자식만** translate 를 고쳐 원래 월드 위치로 되돌린다. 정렬된 체인은 아무것도 쓰지 않아 예전과
  결과가 똑같다. translate 가 잠겼거나 연결돼 되돌리지 못하면 `[WARN] ... could not put it back`.

#### Orient > Set Orient
`Joints` 리스트 조인트의 선택 축 `jointOrient` 를 입력 각도로 설정한다.

- `Orient axis` / `Orient degree` → `Set joints orientation`
- 내부적으로 체인을 역순 unparent → 설정 → 정순 reparent 한다(리스트는 root→end 순서여야 함).

#### Orient > Orient / Rotate
`Joints` 리스트 조인트에 대해

- `joint orient to rotate` : jointOrient 를 0 으로, 그 회전을 rotate 에 합친다
- `rotate to joint orient` : 반대로 rotate 를 0 으로, jointOrient 에 합친다

**버튼 전후로 조인트(와 자식)의 방향은 바뀌지 않는다** — 둘 다 값이 있어도 (v03.15).
오일러 각은 축별로 더해지지 않으므로(rotate `0,90,0` + jointOrient `45,0,0` 은 `45,90,0` 이 아니다)
`rotate x jointOrient` 를 행렬로 합성해 남는 쪽 순서(jointOrient = XYZ, rotate = 조인트의 rotateOrder)로
나눈다. 한쪽만 값이 있던 경우 숫자는 예전처럼 그대로 옮겨진다. rotateAxis 는 건드리지 않는다.
rotate · jointOrient 채널이 잠겼거나 연결된 조인트는 건너뛰고 로그에 `[Warning]` 을 남긴다.

### 4.3 Chain — 체인 구조를 고친다

#### Chain > Reverse
`Root Joints` 리스트의 root 조인트 체인을 위치/radius 유지하며 역순 재생성한다.

- `Remove origin` 체크 : 켜면 원본 체인 삭제 + `_rev` 접미사 제거
- 리스트 순서가 체인 순서(root→end)와 일치해야 한다.

#### Chain > Pole Target (v03.03)
세 오브젝트 `[끝, 가운데, 끝]` 의 **굽은 쪽 바깥**에 늘 붙어 있는 오브젝트를 만든다.
IK 의 폴 벡터 타깃으로 쓰라고 만든 것이고, 체인이 움직이면 따라온다.

```
A  = (p1 + p3) / 2     <- 양 끝의 중점        v  = p2 - A
A' = A + n*v           <- 여기에 오브젝트를 둔다 (n = Distance)
       + (s*0.1/2)*(p1-p3) <- 양 끝 사이를 오가는 슬라이드 (s = Slide, v03.08)
```

- `Objects (end - middle - end)` 리스트에 **정확히 3개**를 체인 순서로 담는다.
- `Distance` : 얼마나 바깥으로 밀어낼지. **뜻은 `Fixed distance` 가 정한다**(아래).
  만든 오브젝트에 `poleDistance` 어트리뷰트로 남아 **살아 있다** — 나중에 값만 바꿔도
  즉시 움직인다. 음수는 어느 모드에서나 반대쪽이다.
- **`Fixed distance` (v03.05, 기본 ON)** : 켜면 `Distance` 가 **가운데 오브젝트에서의 씬 거리**고,
  **체인을 어떻게 굽혀도 그 거리가 유지된다.** 끄면 v03.04 까지의 동작 — 굽은 정도의
  **배수**(`0` 은 중점, `1` 은 가운데 오브젝트 자신, `2` 는 두 배 바깥)라 팔을 펴면 타깃이
  팔꿈치로 빨려 들어온다.
- **`Slide` (v03.07, 배율은 v03.08, 기본 0)** : 타깃을 **양 끝 사이로** 옮긴다.
  **양수 → 리스트의 첫 오브젝트(A)와 가까워지고, 음수 → 마지막 오브젝트(C)와
  가까워진다.** `0` 은 한가운데, `+10` 은 첫 오브젝트 자리까지, `-10` 은 마지막
  오브젝트 자리까지다(한 칸 `0.1` 은 양 끝 거리의 **1/200**). 단위가 씬 거리가 아니라
  **양 끝 거리에 비례**하므로 리그 크기가 달라져도 값의 뜻이 같다.
  `poleSlide` 어트리뷰트로 남아 **살아 있다** — 씬에서 값만 바꿔도 바로 움직인다.
  `Fixed distance` 를 켜든 꺼든 둘 다 돌아간다.
  - 단, `Fixed distance` 와 같이 쓰면 가운데 오브젝트까지의 거리가 더 이상 정확히
    `Distance` 가 아니다 — 슬라이드는 마지막에 더해지는 평행이동이라 직각삼각형으로
    조금 늘어난다.
- `Type` : `locator`(기본) / `joint` / `group`, `Name` : 비우면 `<가운데 이름>_polTgt`.
- `Check` : 어디에 놓일지와 무엇이 막고 있는지만 말한다. **씬을 안 바꾼다.**
- `Create` : 오브젝트를 만들고 배선한다. **undo 한 스텝.**
- **`Create Selected` (v03.04)** : `Create` 와 **같은 배선**을 새 노드가 아니라 **지금 씬에서
  고른 오브젝트들**에 건다. 리스트에 세 오브젝트를 담아 두고 대상을 고른 뒤 누르면 된다.
  이름 · 부모 · 셰이프 · 이미 걸려 있던 다른 연결은 **하나도 건드리지 않는다** — 이미 만들어 둔
  컨트롤러를 그대로 폴 타깃으로 쓰고 싶을 때 쓴다. 여러 개를 골라도 **undo 한 스텝.**
  - **리스트에 담긴 세 오브젝트 자신은 건너뛴다.** 자기 자신을 타깃으로 삼는 컨스트레인트가
    되어 순환이 되기 때문이다. 마야는 사이클 경고만 내고 씬은 망가진 채 남으므로 걸기 전에 막는다.
  - **이미 폴 타깃인 것은 그대로 둔다**(`kept`). `poleDistance` 는 실시간으로 맞춰 두는 값이라
    누를 때마다 `Distance` 값으로 되돌리지 않는다 — 바꾸려면 `Update Selected`.
  - 남이 건 컨스트레인트가 이미 있는 오브젝트도 **조용히 지우지 않고** 건너뛰고 로그로 알린다.
- `Update Selected` : 고른 폴 타깃의 `Distance` 와 `Slide` 를 바꾼다(다시 만들지 않는다).
  예전에 만든 타깃이라 `poleSlide` 가 없으면 거리만 바꾸고 **다시 지으라고 알려 준다**
  — `Update` 는 노드를 안 건드리는 것이 약속이라 여기서 몰래 배선을 고치지 않는다.
- `Bake Selected` : 컨스트레인트와 보조 노드를 지우고 **그 자리에 굳힌다**. undo 로 되돌아온다.

> **일직선이면 경고한다.** 세 점이 한 줄에 있으면 `v = 0` 이라 밀어낼 방향이 없다
> (T 포즈에서 흔하다). 막지는 않고 알려 준다 — 관절을 먼저 굽혀 두면 된다.
> 거리 고정 모드에서는 타깃이 **가운데 오브젝트 자리**에 머물고, 굽히는 순간 제자리를 찾는다.

##### 거리가 고정되는 원리 (v03.05)

예전 배선에서 타깃과 가운데 오브젝트의 거리는 `|A' - p2| = |n-1| * |v|` 라 **굽은 정도에
딸려 변했다.** 거리를 상수 `d` 로 두려면 방향만 남기고 길이를 정규화해야 한다:

```
A' = p2 + d * v / |v|        <-->        A' = A + n*v   에서   n = 1 + d / |v|
```

**두 식이 같다.** 그래서 `pointConstraint` 구성은 그대로 두고 거기에 먹이는 `n` 만 상수에서
**계산된 값**으로 바꾸면 끝난다 — 월드/부모 공간 변환은 여전히 컨스트레인트가 공짜로 해 준다.
`|v|` 는 `decomposeMatrix` 둘 + `plusMinusAverage`(average) + `distanceBetween` 으로 잰다.

- **`multiplyDivide` 의 0 나누기는 `100000` 을 돌려준다**(실측, 경고만 낸다). 더 위험한 것은
  `|v|` 가 0 이 아니라 **아주 작을 때** — `n` 이 1e9 쯤으로 뛰면 가중 평균이 큰 수끼리의
  뺄셈이 되어 자릿수가 날아간다. 그래서 나누기 앞에 `clamp` 로 하한을 잡는다.
- **모드를 바꾸고 `Create Selected` 를 다시 누르면 다시 짓는다.** 체인이 같아도 배선 모드가
  다르면 `kept` 가 아니다 — 안 그러면 체크박스를 켜도 아무 일이 없는 것처럼 보인다.
  이때 컨스트레인트만 지우면 계산 노드가 떠돌이로 남으므로, 가중치에서 거슬러 올라가
  **우리가 만든 유틸리티 노드만** 골라 함께 지운다(`Bake Selected` 도 같은 경로).
- **`A00130_ControlRig_V02` 의 템플릿 폴 타깃은 영향을 받지 않는다** — 그쪽이 쓰는
  `ensure()` 의 기본값은 **배수**다.

##### 양 끝 사이로 미끄러뜨리는 원리 — `Slide` (v03.07)

폴 타깃은 방향만 맞으면 된 것이 아니라 **체인을 따라 앞뒤로도** 놓고 싶다
(무릎 타깃은 골반 쪽으로, 팔꿈치 타깃은 어깨 쪽으로). 그래서 현(chord) 방향으로
평행이동하는 두 번째 어트리뷰트를 둔다:

```
A' = A + n*v + (s/2)*(p1 - p3)
   = ((1-n)/2 + s/2)*p1  +  n*p2  +  ((1-n)/2 - s/2)*p3
     \________________/            \________________/
        w0                             w2          (합 = (1-n) + n = 1)
```

**가중치 합이 여전히 1 이라 컨스트레인트 구성이 그대로다.** `s/2` 는 새 노드 없이
이미 있던 `_side`(multiplyDivide) 의 **Y 채널**로 계산한다 — 한 노드가 세 채널을 갖고
`operation`(divide) 은 세 채널에 같이 걸리므로, 늘어난 노드는 가중치를 더하고 빼는
`plusMinusAverage` 둘뿐이다(`_weightA` · `_weightC`).

- ★ **슬라이드를 `n` 에 섞지 않는 것이 핵심이다.** 기준점 `A` 를 먼저 움직인 뒤
  거기서 `n*v` 를 가면(즉 `A_s + n(p2 - A_s)`) 가중치가 `(1-n)*s/2` 가 되어
  **`n > 1` 에서 부호가 뒤집힌다.** 폴 타깃은 보통 `n > 1` 이므로
  "양수를 넣었는데 C 쪽으로 간다" 가 된다. 슬라이드는 **마지막에 더하는 평행이동**이어야 한다.
- 단위를 **반현에 비례**하게 잡은 이유: 씬 거리로 두면 리그 크기마다 값을 다시 잡아야 한다.
- **거기에 배율 `0.1` 을 곱한다 (v03.08).** 반현을 그대로 단위로 쓰면 스핀박스 한 칸(0.1)이
  반현의 10% 라 **살짝 돌려도 크게 움직인다.** 곱하고 나면 한 칸은 반현의 1%,
  `±10` 이 "끝까지" 다. 노드는 늘지 않는다 — `_side` 의 Y 채널 **나눗수를 `2` 에서 `20`
  으로** 바꾸면 반으로 나누기와 배율이 한 번에 처리된다.
  - **예전 배율로 배선된 타깃은 `Create Selected` 가 한 번 다시 짓는다.** 그냥 두면
    **같은 씬 안에서 타깃마다 감도가 달라져** 찾기 어려운 어깋남이 된다. 버전이나 이름이
    아니라 **살아 있는 나눗수 값**을 읽어 판정한다(`slide_scale_of()`).
- **예전에 만들어 둔 타깃은 `Create Selected` 를 한 번 누를 때 다시 짓는다.**
  `poleSlide` 가 없으면 구성이 달라서 `kept` 로 둘 수 없기 때문이다 — 그대로 두면
  버튼을 눌러도 슬라이드가 생기지 않는다. 재배선은 한 번이고 그 뒤로는 `kept` 다.

#### Chain > Create IK (v03.01)
시작/끝 조인트 쌍마다 **ikHandle** 을 만들고, **폴 타깃이 주어진 체인에만** 폴 벡터
컨스트레인트를 건다. 레이아웃은 MEL `JointTool V05.03` 의 Aim 탭(Start / End / pole tgt
3분할)을 그대로 따랐다 — 손이 기억하는 자리를 지키기 위해서다.

- `Start` / `End` / `pole tgt` 리스트(3분할). **`pole tgt` 는 비워 둬도 된다.**
- `Select Start End` / `Add Start End` : `Create > Divide` 와 같은 규칙
- `Add with Pole` : **정확히 3개**(시작 조인트 · 끝 조인트 · 폴 타깃)를 골라 세 리스트에
  한 줄씩 동시에 넣는다. 세 리스트를 따로 채우다 순서가 어긋나면 엉뚱한 체인에 폴이
  걸리기 때문에 둔 경로다(MEL 원본에는 없다).
- **Options**
  - `Solver` : `ikRPsolver`(기본) / `ikSCsolver` / `ikSpringSolver`
  - `Handle suffix` : 핸들 이름은 `<시작 조인트><suffix>`. 기본 `_ikHandle`
  - `Rename the effector to match the handle` : 이펙터를 `<시작 조인트>_effector` 로
    (마야는 `effector1` 로 남긴다). 기본 ON
  - `Sticky` / `Select the new handles when done`
- `Create IK Handle` : 전부 **한 번의 undo** 로 묶인다.

##### MEL 원본에서 고친 것

원본은 이게 전부였다.

```mel
for($i=0; $i < $all_size; $i++) {
    string $ik[] = `ikHandle -sj $str[$i] -ee $end[$i]`;
    poleVectorConstraint $pole[$i] $ik[0];
}
```

| # | 원본 | V03 |
|---|---|---|
| 1 | 폴 리스트가 짧으면 **빈 문자열을 넘겨 에러** | **폴이 없으면 컨스트레인트를 안 만든다**(요청 사항). 로그로 알린다 |
| 2 | 개수가 안 맞으면 `min()` 으로 **조용히 자름** | 몇 쌍만 쓰는지 로그로 알린다 |
| 3 | 솔버 고정(`ikRPsolver`) | 솔버 선택. `ikSCsolver` 는 폴 벡터가 없어 타깃을 무시하고 경고 |
| 4 | 이름은 `ikHandle1` / `effector1` | 시작 조인트에서 이름을 짓는다(이펙터는 옵션) |
| 5 | 검증 없음 | 조인트인가 · 끝이 시작의 자손인가 · **이미 핸들이 걸려 있지 않은가** |
| 6 | 한 쌍이 실패하면 거기서 멈춤 | 그 쌍만 건너뛰고 나머지는 계속 |
| 7 | undo 가 쌍마다 흩어짐 | 전체가 undo 한 스텝 |

##### 알아 둘 것 (전부 Maya 2024 실측)

- **`ikSCsolver` 핸들에도 `poleVector` 어트리뷰트는 있다** — `attributeQuery` 가 `True` 를
  돌려준다. 그런데 `poleVectorConstraint` 를 걸면
  `RuntimeError: Handle must be valid and use rotate plane solver` 다.
  **판정은 어트리뷰트가 아니라 솔버 이름으로 해야 한다.**
- **`ikSpringSolver` 는 플러그인 로드만으로는 부족하다.** 로드해도 솔버 *노드*가 없어
  `The ikSolver does not exist.` 로 죽는다. 노드는 같은 이름의 MEL 프로시저
  (`ikSpringSolver;`)가 만든다 — 툴이 로드 뒤 한 번 호출한다.
- **같은 체인에 두 번째 핸들을 만드는 것을 마야는 에러도 경고도 없이 해 준다.**
  그래서 툴이 대신 경고한다(막지는 않는다 — 의도한 셋업일 수 있다).
- **일직선 체인**은 팔꿈치 방향이 없어 폴 벡터 평면이 임의가 된다. 다만
  `poleVectorConstraint` 자체는 **에러 없이 성공**하므로 경고만 내고 진행한다.
- `ikHandle -e -sticky "off"` 는 `The sticky value supplied was invalid.` 경고를 낸다
  (값은 들어간다). 새 핸들은 어차피 off 라 **켤 때만** 건드린다.
- 이름이 겹치면 마야가 조용히 `_ikHandle1` 로 늘린다(에러 아님).

> **`Orient > Aim` 과 헷갈리지 말 것.** 이름이 비슷하지만 하는 일이 다르다.
> `Create IK` 는 **ikHandle 을 만든다**. `Aim` 은 IK 를 전혀 쓰지 않고
> **jointOrient 만 고쳐** 체인을 정렬한다(월드 위치 완전 보존). MEL V05.03 에서는
> 이 둘이 `Make Joint Aim` 버튼 하나였고, V02 포팅 때 Aim 이 회전 전용으로 다시
> 설계되면서 ikHandle 경로가 사라졌다 — v03.01 이 그 자리를 되살린 것이다.

#### Chain > IK Edit
이미 설치된 `ikHandle` 과 폴 벡터 컨스트레인트를 **그대로 둔 채** 본 체인을 고친다.
토글 버튼 `EDIT IK CHAIN` 으로 IK 를 내리고, 다시 눌러 확정하면 핸들과 폴 벡터가 편집된
체인에 맞춰진다. 이 탭만 리스트를 쓰지 않고 `Load Selection` 으로 대상을 잡는다.
**자세한 설명은 §8.**

> 편집 상태는 UI 가 아니라 **ikHandle 노드**에 있다(§8.6). V03 은 여기에 더해,
> **`Chain > IK Edit` 탭을 다시 열 때마다 씬을 다시 읽어** 버튼 상태를 맞춰 둔다
> (V02 는 창을 만들 때 한 번만 읽었다).

### 4.4 Curve — 커브·디포머를 다룬다 (조인트는 건드리지 않는다)

#### Curve > Edit Curve
`Curves` 리스트의 커브 자체를 손본다 (헤어 커브 정리 — 예전 `Hair` 탭).

- `Separate Curve` : 각 커브 shape 를 개별 transform(`hairCrv`)으로 분리
- `Max Length` + `Remove Curve` : 길이가 값 이하인 커브 삭제
- `Interval` + `Max joints` + `Rebuild Curve` : 길이/간격 기반 span 산정해 rebuild(최대 span = Max joints − 1)

#### Curve > Clusters
`Curves` 리스트의 커브 CV 마다 **클러스터 디포머**를 달아 커브를 손으로 잡을 수 있게 한다.
**조인트를 만들지 않는다** — 그래서 `Create` 가 아니라 여기에 있다.

> 이 기능은 타입 검사가 없어 커브 아닌 것을 주면 예외로 종료된다(V02 와 동일).
> V02 에서는 조인트와 같은 리스트를 쓴 탓에 쉽게 밟는 함정이었고,
> V03 은 리스트가 갈려 실수 자체가 어려워졌다.

### 4.5 Select — 씬을 바꾸지 않는다

#### Select > Unused Joints
`Joints` 리스트 조인트 중 **어느 skinCluster 에도 쓰이지 않는 것**을 리스트에서 하이라이트하고
씬에서 선택한다. **지우지는 않는다** — 지우는 것은 사용자가 판단한다.
이 툴에서 **씬을 전혀 바꾸지 않는 유일한 기능**이라 카테고리를 따로 두었다.

---

## 5. 구조 (개발자용)

```
A00060_jointTool_V03/
├── __init__.py                     # run 노출
├── launch.py                       # run(): reload → MainWindow → coral_dark 테마 → show
├── __dragDrop_A00060_V03.py        # 셸프 버튼 설치 (고유 파일명)
├── CHANGELOG.md
├── icon/A00060_jointTool_V03.svg|.png
├── requirements.txt
└── app/
    ├── config/version.py           # VERSION / LAST_UPDATE
    ├── core/                       # UI 비의존 maya.cmds 로직 (V02 에서 그대로)
    │   ├── curve_joint_manager.py  # Create > From Curve / Curve > Clusters
    │   ├── obj_joint_manager.py    # Create > From Object / Orient > Set Orient · Orient / Rotate
    │   ├── divide_manager.py       # Create > Divide
    │   ├── aim_manager.py          # Orient > Aim
    │   ├── hair_manager.py         # Curve > Edit Curve / Chain > Reverse / Select > Unused Joints
    │   ├── ik_edit_manager.py      # Chain > IK Edit (ikHandle / 폴 벡터 갱신)
    │   ├── ik_create_manager.py    # Chain > Create IK (ikHandle 생성 + 폴 벡터)
    │   └── pole_target_manager.py  # Chain > Pole Target (A'=A+n*v, create / create_on / update / bake)
    └── ui/
        └── main_window.py          # 중첩 QTabWidget (5 × 12) + 공유 로그 + Help>About
```

- `app/core/*` 는 **V02 에서 한 줄도 고치지 않았다.** 바뀐 것은 UI 뿐이다.
  (`hair_manager` 는 이제 세 카테고리에 흩어져 있지만, 모듈명을 바꾸면 로직 diff 가 불필요하게 커진다.)
- `app/ui/collapsible.py` 는 **삭제됐다** — 접이식이 전부 하위 탭이 되어 쓰이지 않는다.
  다시 필요하면 공용 `Framework.qt.JUN_mod_collapsible_qt` 를 쓴다(툴 로컬 사본을 다시 만들지 않는다).

### 탭을 더할 때

`main_window.py` 상단의 **분류표에 줄만 넣는다.**

```python
CREATE_PAGES = (
    ("From Curve", "From Curve - ...", "_build_create_from_curve_tab"),
    ...
)
CATEGORIES = (
    ("Create", "Create new joints.", CREATE_PAGES, "create_tabs"),
    ...
)
```

- 페이지 빌더는 평범한 `QWidget` 을 돌려주면 된다 — `_build_sub_tabs` 가 `_scrolled()` 로
  감싸 하위 탭에 꽂는다. **상위에는 스크롤을 씌우지 않는다**(이중 스크롤).
- **상위 탭에 기능 하나를 직접 올리지 않는다.** 그 예외가 다시 불균형을 만든다.
- 하위가 하나뿐인 카테고리(`Select`)도 **하위 탭 바를 남긴다** — 없으면 기능 이름이 화면에서 사라진다.
- 탭 전환을 감지해야 한다면 **상위 탭 인덱스로 비교하지 말 것** — 탭이 늘고 줄면 뜻이 조용히 변한다.
  지금은 상위가 위젯 동일성(`self.chain_page`), 하위가 `IKE_SUB_INDEX` 다 — 그 값은
  **숫자를 박지 않고 `CHAIN_PAGES` 에서 찾는다.** v03.01 에서 `Create IK` 를 앞에 끼우며
  실제로 1 → 2 로 밀렸고, 박아 뒀다면 조용히 어긋났을 자리다.
  `chain_tabs.widget(i)` 는 페이지가 아니라 **`QScrollArea` 래퍼**를 돌려준다.

### MEL → Python 포팅 매핑(요약)

| MEL proc | 이식 위치 |
|----------|-----------|
| `JUN_cmd_create_joints_toCrv` / `JUN_cmd_create_clusters_toCrv` | `curve_joint_manager` |
| `JUN_cmd_create_joints_toObj` / `JUN_cmd_joint_swap_rotate` / `JUN_cmd_set_jntOri` | `obj_joint_manager` |
| `JUN_cmd_makeJnt_divide` / `JUN_cmd_selStrEnd` / `JUN_cmd_addStrEnd` | `divide_manager` |
| `JUN_cmd_make_jntAim` | `aim_manager` |
| 리스트 Select/Add/Del/Up/Down (`JUN_cmd_*` TSL 군) | `JUN_mod_tsl_qt_v01` 내장 |

---

### 참고 / 주의

- 작업 대상은 **씬 선택이 아니라 각 하위 탭의 리스트에 담긴 항목**이다.
  **예외**: `Create > From Object` 의 `Match to Sel` 만 리스트를 거치지 않고 현재 씬 선택으로 동작한다(§7).
- `Set Orient` / `Reverse` 는 리스트 순서가 체인 순서(root→end)와 일치해야 한다.
- **리스트는 탭마다 따로다.** V02 처럼 한 번 담아 여러 기능에 돌려 쓸 수 없다 — 대신
  엉뚱한 타입을 담은 채 다른 버튼을 누를 일도 없다.

---

## 6. 월드 절대 위치로 조인트 생성 (v01.03)

**증상**: 오브젝트/커브가 이동·회전·스케일된 **그룹 계층 아래**에 있으면 **Match to Obj**(`Create > From Object`)·
**Make Joint Divided**(`Create > Divide`)·**Joints to Crv** 로 만든 조인트가 **엉뚱한 위치**에 생겼다.
원인은 대상 좌표를 **월드 기준 절대값**으로 받지 않은 것.

세 곳을 수정했다(모두 `app/core`):

| 위치 | 문제 | 수정 |
|------|------|------|
| `divide_manager.curves_from_pairs` | `xform(q, translation)` = **오브젝트 로컬 좌표**로 커브 생성 | `ws=True` 추가 → 월드 좌표 |
| `curve_joint_manager._joint_at_curve_point` | `pointPosition`(이미 월드)에 커브 world translation 을 **한 번 더 가산** → 커브가 원점이 아니면 위치 2배 오차 | 이중 가산 제거, 월드값 직접 사용 + `xform(ws)` 로 확정 |
| `obj_joint_manager._joint_at_obj` (Match to Obj) | 월드값을 받지만 `joint -p` 가 부모 체인 아래로 들어갈 때 위치 미확정 | 생성 직후 `xform(jnt, ws=True, translation=pos)` 로 월드 위치 확정 |

- `aim_manager` 는 원래부터 전 구간 `ws=True`(위치 보존형) 라 변경 없음.
- 세 수정 모두 **원점/무계층 케이스는 동작 불변**(하위 호환), 계층 아래 오브젝트만 올바르게 교정된다.

---

## 7. Match to Sel — 리스트 없이 현재 선택으로 바로 실행 (v01.04)

`Create > From Object` 의 `Match to Obj` **오른쪽에 `Match to Sel` 버튼**이 있다.

| 버튼 | 대상 | 순서 |
|------|------|------|
| `Match to Obj` | 그 탭의 **`Objects` 리스트**에 담긴 항목 | 리스트 순서 (Up/Down 으로 조정) |
| `Match to Sel` | **지금 씬에서 선택한** 오브젝트/버텍스 | Maya 선택 순서 (아래 Order 참고) |

축 옵션(`Connect`/`Separate`, Foward / Secondary axis, Secondary axis orient)은 **두 버튼이 공유**한다.
버텍스 몇 개를 찍고 바로 조인트를 놓는 흐름에서 리스트에 올리는 단계를 생략할 수 있다.

### 버텍스 선택 순서 (Order 체크박스)

`cmds.ls(sl=True)` 는 **컴포넌트를 고른 순서가 아니라 인덱스 순서**로 돌려준다. 버텍스를
5 → 0 → 3 → 1 로 찍어도 그냥 읽으면 0, 1, 3, 5 다. 그래서 `Match to Sel` 은 같은 탭 리스트(`Objects`)
헤더의 **`Order` 체크박스**를 그대로 따른다:

- **Order ON** — Maya 의 `Track Selection Order` 프리퍼런스가 켜지고
  `ls(orderedSelection=True, flatten=True)` 로 읽는다 → **찍은 순서대로** 체인이 생긴다.
  pref 는 **켠 시점부터** 기록하므로 **체크한 뒤에 다시 선택**해야 순서가 잡힌다.
- **Order OFF** — Maya 기본 순서(컴포넌트는 인덱스 순서). 2개 이상 선택 시 로그에
  `[INFO] ... 'Order' is off` 로 알려준다.

> **함정**: pref 가 꺼져 있으면 `ls(orderedSelection=True)` 는 **에러 없이 조용히 인덱스 순서**를
> 돌려준다. "순서가 되는지"는 반환값이 아니라 pref 를 조회해서 판단해야 한다 —
> 그 판정은 공용 위젯(`JUN_mod_tsl_qt_v01`)이 이미 하고 있어서, 이 버튼은 위젯의
> **`maya_selection()`** (v01.04 에서 public 으로 노출) 을 호출만 한다. Select/Add 버튼과 정확히
> 같은 규칙이라 두 경로가 어긋날 일이 없다.

- 선택이 비어 있으면 아무것도 만들지 않고 `[ERR] Match to Sel : nothing selected in the scene`.
- 전체 작업은 기존과 같이 **undo chunk** 로 묶인다(Ctrl+Z 한 번).
- headless(mayapy) 검증: pref ON/OFF 순서 거동, 찍은 순서(5,0,3,1)대로 생기는 체인,
  `Separate` 모드의 전원 루트 여부, 오프셋 그룹 아래 오브젝트의 월드 위치 보존.

---

## 8. IK Edit — 설치된 ikHandle 을 그대로 둔 채 본 체인 고치기 (v01.05 / V03 에서는 `Chain > IK Edit`)

본 체인에 ikHandle 을 걸어 둔 뒤 "조인트 위치를 조금 손보고 싶다" 는 상황을 위한 탭이다.
**IK 도 폴 벡터 컨스트레인트도 지우지 않고**, 체인만 고친 뒤 리그를 편집 결과에 맞춰 준다.

### 8.1 마야에는 이 기능이 없다

마야 2024 의 컨스트레인트에는 어트리뷰트 에디터에 **`Update Offset`** 버튼이 있다. 드리븐을
손으로 옮긴 뒤 그 자리를 새 오프셋으로 굳히는 버튼이고, 실체는
`parentConstraint -e -maintainOffset <targets> <constraint>` 다
(`scripts/AETemplates/AEparentConstraintTemplate.mel`).

**ikHandle 에는 그 버튼이 없다.** `AEikHandleTemplate.mel` 을 다 뒤져도 없고,
`ikHandle` 명령에도 대응 플래그가 없다(`-enable` 같은 플래그는 아예 존재하지 않는다).
그래서 이 기능을 만들었다.

### 8.2 왜 그냥은 안 되는가 — 실측

| | 실측 결과 |
|---|---|
| IK 가 켜진 채 중간 조인트를 `(2, 5, 1)` 로 이동 | 솔버가 **`(0.00068, 5.2, 1.72)` 로 되돌린다** |
| IK 를 끄고 고친 뒤, **핸들만** 이펙터로 스냅 | 최대 편차 **1.615** — 체인이 옛 평면으로 비틀린다 |
| 핸들 스냅 **+ 폴 벡터 재계산** | 최대 편차 **0.00000000** (위치·회전 모두) |

두 번째 줄이 이 기능의 핵심이다. 폴 벡터는 "IK 루트에서 뻗은 벡터" 이고 **체인이 놓일 평면**을
정한다. 체인을 고치면 그 평면이 바뀌는데 폴 벡터는 옛 평면을 계속 가리키므로, 핸들 위치만
맞춰서는 체인이 축을 중심으로 돌아가 버린다.

### 8.3 어떻게 고치는가

편집이 끝난 체인에서 **원하는 폴 벡터를 역산**해 넣는다.

```
poleVectorConstraint 의 식 (Maya 2024 실측)
    pv = (target_world - ikRoot_world) * handle.parentInverseMatrix(3x3) + offset
```

`offset` 은 출력(핸들 부모) 공간에서 그대로 더해지므로 역산이 선형이다.

```
    new_offset = desired_pv - (current_pv - current_offset)
```

즉 **컨스트레인트도 타깃도 건드리지 않고 offset 만** 갱신한다 — 마야의 `Update Offset` 과
정확히 같은 발상이다.

`desired_pv` 는 편집된 체인의 팔꿈치 방향이다. 루트→중간 벡터에서 체인 축(루트→끝) 성분을 뺀
**수직 성분**을 쓴다. 축과 평행해질 수 없어서 평면 정의가 안정적이다.

> **twist 보정** — `ikHandle.twist` 가 0 이 아니면 솔버가 폴 벡터 평면 위에 그 각을 **더** 얹는다
> (보정 없이는 편차 1.06). 그래서 원하는 폴 벡터를 체인 축 기준 **−twist** 만큼 미리 돌려 상쇄한다.
> **twist 값 자체는 애니메이션 채널이라 건드리지 않는다.** (`roll` 은 `ikRPsolver` 가 쓰지 않는다 — 실측.)

### 8.3b Keep offset — offset 은 그대로, 체인이 폴 평면으로 간다 (v03.13, **기본**)

8.3 은 "체인이 먼저, 폴 벡터가 따라간다" 다 — 그래서 offset 이 바뀐다. 이 모드는 반대로
**"폴 타깃이 먼저, 체인이 따라간다"** — poleVectorConstraint 의 **offset 을 한 글자도 안 바꾼다.**
계획서: [`plans/A00060_A00130_ik_edit_keep_pv_offset_plan.md`](plans/A00060_A00130_ik_edit_keep_pv_offset_plan.md)

| 단계 | 하는 일 |
|---|---|
| 1. 폴 평면 | 체인 축(루트→끝) + poleVector(월드, twist 만큼 더 돌린 것) |
| 2. 중간 조인트 | 전부 그 평면에 **수직 투영**. 폴 **반대편**에 떨어지면 축에 대해 **거울 반사**해 폴 쪽으로 (그대로 두면 솔버가 체인을 뒤집는다 — 실측 편차 6.39) |
| 3. 뼈 축 재정렬 | X → 다음 조인트. Y · Z 중 **지금 월드 +Y 를 더 향한 축**을 **평면 법선** 쪽으로 (`Re-orient joints to the new bones`, 기본 ON) |
| 4. 끝 조인트 · 체인 밖 자식 | 월드 자리 · 회전 그대로 |
| 5. 정리 | `restTranslate` ← `constraintTranslate` |

- **뼈 길이가 바뀐다.** 끝 조인트는 옮긴 자리에 있고 중간 조인트만 평면으로 간다.
- **`Rest Translate` 를 맞추는 것으로는 IK 가 안 고쳐진다** — 타깃 weight 가 1 이면 출력에 영향이 없다
  (weight 합 0 일 때만 쓰인다, 실측). 5 는 나중에 누가 weight 를 0 으로 내려도 옛 평면으로 튀지 않게 하는 정리다.
- **−X 규약은 지킨다.** 미러된 오른팔처럼 자식 `translateX` 가 음수인 체인은 −X 가 뼈를 따라간다 — +X 로
  강제하면 리그 규약이 조용히 뒤집힌다.
- **뼈가 거의 수직이면**(다리 등) Y · Z 둘 다 수평이라 "+Y 를 더 향한 축" 이 동률이다(둘 다 월드 +Y 와의
  내적이 0.5 미만). 그때는 **지금 법선에 더 가까운 축**을 쓴다 — 리그의 굽힘 축이 그대로 남는다.
- **2조인트 체인**(중간 조인트 없음)은 X 만 뼈에 맞추고, 뼈 둘레 회전은 **솔버에게 받는다** — IK 를 잠깐
  켜 읽은 뒤 rest 로 굳힌다. 이런 체인은 어느 축이 폴을 볼지 솔버가 스스로 정하므로 up 규칙으로 정하면
  90° 어긋났다(실측 ankle · foot). 읽기 전에 preferred angle 을 현재 포즈로 맞춘다 — 안 맞추면 옛 pa 로 풀어
  또 90° 달랐다(실측 `Wrist_xx_hdl`).
- **회전이 parentConstraint 로 구동되는 조인트**(케이지의 팔·다리 루트)는 그 타깃 offset 을 다시 굳힌다.
  offset 회전은 드리븐의 rotate order(`constraintRotateOrder`)로 풀어야 한다 — 타깃의 것으로 풀면 0.03~1.4° 어긋난다.
- **끝 조인트 translate 가 구동되면**(케이지 왼쪽 Drv 체인: 거리 노드 → `WristDrv.tx`) 그 축은 리그에 맡긴다.
- **여러 핸들을 함께 확정하면 부모 체인부터** 맞춘다. 안쪽 체인(Drv)의 폴 타깃이 바깥 체인의 중간 조인트를
  따라가기 때문이다. IK 는 전부 맞춘 **뒤** 한꺼번에 켠다.

실측(케이지 `Cage_v002_0060`, D01 핸들 16개 + 자동 발견 2개): offset **전부 불변**, 위치·회전 편차 **0**
(최대 3.4e-6°), 레퍼런스(`CAGE:`) · 저장 후 재오픈 · 폴 반대편 · undo 한 번 모두 같다.

> **편차 보고도 고쳤다(v03.13).** 회전 편차를 오일러 세 값의 차로 쟀더니 같은 방향이
> `(180, a, 180)` / `(0, 180−a, 0)` 처럼 표기만 달라 **90 · 270 · 356°** 로 보고됐다. 이제 두 방향 사이
> **각도**로 잰다. (옛 모드 결과가 틀린 게 아니라 숫자가 틀렸던 것 — 단, 옛 모드의 2조인트 체인 몇 개는
> 각도로 재도 **진짜 90°** 가 남는다. 새 모드는 0.)

### 8.4 쓰는 법

1. IK 핸들을 고르고 `Load Selection`. **핸들 자체 / 체인 안의 아무 조인트 / 핸들을 구동하는
   컨트롤러** 중 무엇을 골라도 된다. 로드 직후 로그에 무엇이 되고 무엇이 막히는지 미리 나온다.
2. **`EDIT IK CHAIN`** — IK 가 내려가고 체인이 자유로워진다. 버튼이 주황색으로 바뀐다.
3. 조인트를 옮기거나 돌린다. 원하는 만큼.
4. **버튼을 다시 누른다** — 핸들이 새 체인 끝으로, 폴 벡터가 새 평면으로 맞춰지고 IK 가 돌아온다.
   로그에 **편집한 포즈와 얼마나 다른지 실측치**가 찍힌다.

`Cancel Edit` 은 `EDIT IK CHAIN` 을 누른 시점으로 전부 되돌린다(조인트 · 핸들 · 폴 벡터 오프셋 ·
폴 벡터 타깃 위치 · `ikBlend`).

`Update Now (no edit session)` 는 **편집 세션 없이 지금 상태로 한 번만 맞춘다.** 이미 다른
방법으로 IK 를 끄고 체인을 고쳐 둔 경우에 쓴다 — 마야 컨스트레인트의 `Update` 버튼에 가장
가까운 것이 이 버튼이다.

### 8.5 On Finish 옵션

| 옵션 | 뜻 |
|---|---|
| `Pole vector` → **Keep offset - fit the chain to the pole plane** | **기본값(v03.13).** offset 을 안 바꾸고 체인을 폴 평면에 맞춘다(8.3b). 뼈 길이가 바뀐다 |
| `Re-orient joints to the new bones` | 기본 ON. Keep offset 일 때만 켜진다. X → 다음 조인트, up 축 → 평면 법선(8.3b) |
| `Pole vector` → Constraint offset | v03.12 까지의 기본. 컨스트레인트와 타깃은 있던 자리 그대로, offset 만 갱신 |
| `Pole vector` → Move the pole vector target | 타깃 오브젝트를 새 평면 위로 옮기고 offset 은 0 으로. 오프셋이 굳는 걸 싫어하는 리그용이지만 **애니메이터의 컨트롤을 움직인다** |
| `Snap` → **IK handle** | **기본값.** 핸들 자신을 옮긴다 |
| `Snap` → Handle's parent | 부모를 옮긴다. 핸들이 IK 컨트롤 밑에서 로컬 0 으로 있어야 하는 리그용 |
| `Set preferred angles from the edited pose` | 기본 ON. 체인 조인트마다 Set Preferred Angle |

### 8.6 상태는 씬에 있다

`A00275_skinTool_V01` 의 `Edit Mesh` 와 같은 규칙이다. 편집 중이라는 사실과 되돌릴 스냅샷은
UI 가 아니라 **ikHandle 노드의 어트리뷰트**(`JUN_ikEdit` / `JUN_ikEditData`)에 있다.
툴을 껐다 켜도, 씬을 저장했다 열어도 이어서 확정하거나 취소할 수 있고, 툴을 열면 진행 중인
편집을 알아서 되찾는다.

### 8.7 알아 둘 것

- **`ikBlend` 가 FK/IK 스위치에 연결돼 있으면** `setAttr` 이 거부된다(실측 `RuntimeError`).
  그럴 때만 마야의 `Enable IK Solvers` 토글(`ikSystem -e -solve 0`)로 물러선다 — **씬 전체의 IK 가
  꺼지므로** 로그에 그렇게 썼다고 남긴다. 이 플래그는 씬이 아니라 세션 상태라 마야를 다시 켜면
  살아나는데, 툴을 열 때 진행 중인 편집을 찾으면 다시 꺼 준다.
- **`snapEnable`(기본 ON) 은 IK 가 꺼진 동안 핸들을 이펙터에 자동으로 붙여 준다.** 그래서 자유로운
  핸들에서는 스냅 단계가 사실상 무동작이다. `snapEnable` 을 꺼 둔 리그에서는 핸들이 뒤에 남으므로
  이 툴의 명시적 스냅이 실제로 일한다(둘 다 테스트로 덮었다).
- **핸들이 pointConstraint 로 구동되면** 핸들을 직접 못 옮기므로 그 컨스트레인트의 `offset` 을
  갱신한다. 이때 델타를 핸들의 트랜스폼에서 내면 안 된다 — 위 `snapEnable` 때문에 이미 이펙터에
  붙어 있어서 델타가 0 으로 나온다. **컨스트레인트의 출력 플러그(`constraintTranslate`)를 직접 본다.**
  parentConstraint 등 그 밖의 구동은 막힌 이유를 로그로 알리고 건너뛴다.
- **`ikSplineSolver` 는 거부한다.** 체인을 커브가 구동하므로 "핸들 스냅" 이라는 개념이 성립하지
  않는다. 조용히 망가뜨리는 대신 무엇이 문제인지 로그로 알린다.
- **체인이 일직선이면** 팔꿈치 방향을 읽을 수 없다. 폴 벡터를 손대지 않고 그 사실을 경고한다.
- `ikSCsolver` 는 폴 벡터가 없어서 핸들 스냅만으로 편차 0 이다.

### 8.8 레퍼런스로 불러온 ikHandle (v03.02)

케이지 파일을 **레퍼런스로 불러와** 그 안의 조인트를 고치는 워크플로(`A00130_ControlRig_V02`)를
확인하다 **조용한 버그**를 찾아 고쳤다.

**증상** — 레퍼런스된 핸들에서 조인트를 옮기고 확정하면 **제자리에 남지 않았다.**
실측 편차 **위치 2.036 / 회전 45.77도**(로컬 씬은 0.000000). 경고가 없어 알아채기 어려웠다.

**원인** — `ikHandle -q -solver` 는 솔버의 **노드 이름**을 주는데, 파일을 레퍼런스하면
**솔버 노드까지 함께 레퍼런스되어** `CAGE:ikRPsolver` 로 온다.

```python
cmds.ikHandle(h, q=True, solver=True)                    # 'CAGE:ikRPsolver'
'CAGE:ikRPsolver' in ("ikRPsolver", "ikSpringSolver")    # False (!)
```

폴 벡터를 다루는 코드가 맨 앞에서 이 비교로 빠져나가면서 **폴 벡터 갱신이 통째로
건너뛰어졌다** — 핸들만 이펙터로 스냅되고 폴 벡터는 옛 평면을 가리키니, §8.2 에서 측정했던
**"핸들 스냅만 하면 편차 1.615"** 그 실패 모드다.

**수정** — `handle_solver()` 가 이름이 아니라 **노드 타입**(`cmds.nodeType`)을 돌려준다.
네임스페이스에도 솔버 노드 리네임에도 흔들리지 않는다.

#### 레퍼런스에서 되는 것 / 안 되는 것 (실측)

| | |
|---|---|
| 조인트 · 핸들 · 컨스트레인트에 `setAttr` | O — **reference edit 으로 저장되어 씬을 다시 열어도 남는다** |
| 핸들에 `addAttr` / `deleteAttr` (편집 상태) | O — 확정 후 지워지므로 **케이지 원본 파일은 안 더럽혀진다** |
| `preferredAngle` 쓰기 | O |
| `rename` | X (`Cannot rename a read only node`) — 이 툴은 rename 을 쓰지 않는다 |

> **케이지에 FK/IK 스위치가 있으면** `ikBlend` 가 구동되므로 `EDIT IK CHAIN` 은
> **씬 전역 IK 정지**(`ikSystem -solve 0`)로 물러선다(§8.7). 레퍼런스든 아니든 같다 —
> 씬의 **다른 리그 IK 도 함께 멈추므로** 편집을 끝내고 반드시 확정/취소할 것.

---

### 8.9 검증

mayapy(Maya 2024) 헤드리스로 **core 87항목 + UI 스모크 56항목**.

편차 0 은 정적으로만 확인한 것이 아니라 — **핸들을 멀리 끌었다 되돌려도, 씬을 저장했다 다시
열어도** 편집한 포즈가 그대로 재현되는지까지 확인했다. 그 밖에 3·4 조인트 체인, 부모가 변환된
그룹 아래의 핸들(폴 벡터가 핸들 부모 공간에 산다), `twist` +35/−50/0, 폴 벡터 컨스트레인트가
없는 경우, `ikSCsolver`, `ikSplineSolver` 거부, `ikBlend` 가 연결된 리그, `snapEnable` ON/OFF,
pointConstraint 로 구동되는 핸들, 두 핸들 동시 편집, `Cancel` 복원, 일직선 체인 경고.

---

## 로그창 (v03.09)

로그창은 **공용 위젯 `JUN_mod_log_qt_v01`** 이다. 오른쪽 위에 작은 버튼 셋이 붙어 있다.

| 버튼 | 동작 |
|------|------|
| `Expand` | 로그를 **별도 창으로 옮겨** 크게 본다. 확장 중에 들어온 로그도 같은 곳에 쌓이고, 창을 닫으면 제자리로 돌아온다 |
| `Clear` | 로그를 비운다 |
| `Copy` | 로그 **전문**을 클립보드로 |

자세한 것은 [`Framework_MOD_log_qt.md`](Framework_MOD_log_qt.md).

## 창 높이 자동 맞춤 (v03.16~)

탭(중첩 포함)을 바꾸면 창 높이가 **지금 보이는 페이지**에 맞게 늘거나 줄어 스크롤 없이 다 보인다. 페이지가 모니터 작업 영역보다
길면 화면 높이에서 멈추고(스크롤 영역이 있는 페이지는 그 페이지만 스크롤), 창 아래가 화면 밖이면 위로 올린다. 폭은 건드리지 않는다.
공용 [`JUN_mod_tabFit_qt_v01`](Framework_MOD_tabFit_qt.md) — A00275 v01.38 과 같은 방식. **마야 GUI 확인 아직.**
