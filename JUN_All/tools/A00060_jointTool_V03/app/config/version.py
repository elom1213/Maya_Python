# 03.12  Create > From Curve  - `By Count` : 개수(2 이상)를 정해 커브를 따라 조인트.
#                           자리는 POCI(turnOnPercentage) parameter 0~1 등분 -
#                           3 이면 0 / 0.5 / 1.0. `Create as chain` 을 끄면 자리마다
#                           따로 떨어진 루트 조인트

# 03.13  Chain > IK Edit - Pole vector `Keep offset - fit the chain to the pole plane`
#                           (새 기본). poleVectorConstraint offset 을 안 바꾸고, 중간 조인트를
#                           폴 평면에 투영(반대편이면 거울 반사) · X 를 다음 조인트로(-X 규약
#                           유지) · up 축을 평면 법선으로 · 2조인트 체인은 솔버의 비틀림을 굳힘 ·
#                           restTranslate = constraintTranslate. 옛 두 모드는 그대로.
#                           편차 회전을 오일러 성분 차 대신 두 방향 사이 각도로 잰다
#                           (같은 방향이 90/270/356 도로 보고되던 것).
#                           계획서: docs/plans/A00060_A00130_ik_edit_keep_pv_offset_plan.md

# 03.14  Create > From Object - `Match Rotation` checkbox (off by default, enabled for Separate
#                           only). On : each separate joint takes the world rotation of its
#                           object, stored in jointOrient (rotate stays 0). Vertices are left
#                           as they are. Connect (chain) ignores it.

# 03.15  Orient > Orient / Rotate - the two buttons keep the joint's orientation when both rotate
#                           and jointOrient have values. They used to add the Euler angles per
#                           axis; now R x JO is composed as a matrix and decomposed in the
#                           remaining channel's order. Locked / connected channels are skipped.
# 03.16  창 높이 자동 맞춤 - 탭(중첩 포함)을 바꿀 때마다 창 높이를 지금 보이는 페이지에 맞춘다.
#        스크롤 없이 다 보이고 짧은 페이지로 가면 줄어든다. 페이지가 화면보다 길면 화면 높이에서 멈춤.
#        공용 Framework/qt/MOD_tabFit_qt_v01 (A00275 v01.38 과 같은 방식)

# 03.17  Select / Add Start End (Create > Divide · Orient · Chain) 가 **찍은 순서대로**. 예전엔 cmds.ls(sl=True) 가 버텍스를
#        인덱스 순서로 줘서 vtx_01 → vtx_02 로 찍어도 인덱스가 큰 쪽을 먼저 찍었으면 Start / End 가 뒤바뀌어 조인트가 반대로
#        생겼다(사용자 보고). Start 리스트가 Track Selection Order 를 켜 두고(창을 닫으면 원래대로) ls(orderedSelection, flatten)
#        으로 읽는다 - 이웃 인덱스가 vtx[5:6] 한 줄로 합쳐 오던 것도 풀린다. 툴 창을 열기 전에 한 선택은 순서가 없다 → 다시 고를 것.
#        시험 tests/test_startend_order.py 11/11.

VERSION = "03.17"
LAST_UPDATE = "2026-12-01"
