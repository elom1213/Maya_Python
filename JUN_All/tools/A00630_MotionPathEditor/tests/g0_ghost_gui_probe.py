# -*- coding: utf-8 -*-
# A00630_MotionPathEditor v01.29 - 메시 고스트 GUI 눈 확인 (mesh ghost 계획서 §5 G0-b)
# 마야 창의 Script Editor (Python) 에서 실행 - **새 씬을 만든다** (지금 씬은 저장해 둘 것).
#   import runpy; runpy.run_path(r"<이 파일 경로>")
#
# 만드는 것: 스킨 실린더(body) 애니메이션 + 옆에 같은 모양 복제본을 T(Template) 디스플레이 레이어에 둔 것(templateRef).
# 툴 창을 열고 body 를 Ghost Meshes 에 넣는다. 아래 "볼 것" 을 확인해 알려 주면 된다.
#
# 볼 것:
#  1. Shaded: 앞(파랑) · 뒤(주황) 고스트가 반투명인가, 조명(밝고 어두운 면)이 보이는가, 실제 메시에 가려지는 게 자연스러운가.
#  2. Wireframe: Ghost 탭 Style = Wireframe (template) 로 바꾸고 templateRef(T 레이어) 와 선 색 · 굵기가 같아 보이는가.
#     Script Editor 에 찍힌 `template color` 값도 알려 줄 것.
#  3. 타임 슬라이더를 끌 때(스크럽) 고스트가 따라오는가 · 느려지지 않는가. 재생하면 고스트가 숨고 멈추면 다시 나오는가.
#  4. 그래프 에디터에서 j1 rotateZ 키를 고치고 놓으면 고스트가 바뀌는가 → Ctrl+Z 하면 원래대로 돌아오는가.
#  5. body 의 위쪽 페이스만 골라 Set Selected → 그 부분만 고스트가 되는가.
#  6. Show 를 Paths only / Ghosts only 로 바꿔 각각 경로만 / 고스트만 보이는가 (경로는 j1 을 Paths 에 넣어 확인).
import maya.cmds as cmds

cmds.file(new=True, force=True)
body = cmds.polyCylinder(r=1, h=10, sx=24, sy=30, n="body")[0]
cmds.move(0, 5, 0, body)
cmds.select(clear=True)
j0 = cmds.joint(p=(0, 0, 0), n="j0")
j1 = cmds.joint(p=(0, 5, 0), n="j1")
j2 = cmds.joint(p=(0, 10, 0), n="j2")
cmds.skinCluster([j0, j1, j2], body, tsb=True)
for f, r in ((1, 0), (20, 70), (40, -30)):
    cmds.setKeyframe(j1, at="rotateZ", t=f, v=r)
for f, x in ((1, -6), (40, 6)):
    cmds.setKeyframe(j0, at="translateX", t=f, v=x)
ref = cmds.polyCylinder(r=1, h=10, sx=24, sy=30, n="templateRef")[0]
cmds.move(4, 5, -4, ref)
layer = cmds.createDisplayLayer(ref, name="templateLayer", noRecurse=True)
cmds.setAttr(layer + ".displayType", 1)          # 1 = Template (T)
cmds.playbackOptions(minTime=1, maxTime=40)
cmds.currentTime(20)
print("template color (displayRGBColor):", cmds.displayRGBColor("template", q=True))

import tools.A00630_MotionPathEditor as tool        # noqa: E402
tool.run(True)
from tools.A00630_MotionPathEditor.app.ui import main_window as mw   # noqa: E402
from Framework.qt.qt import QApplication   # noqa: E402
win = [w for w in QApplication.topLevelWidgets() if w.objectName() == mw.WINDOW_OBJECT_NAME][0]
cmds.select(body)
win.tsl_ghost.btn_select.click()
win.tabs.setCurrentIndex(2)
cmds.select(clear=True)
print("A00630 ghost probe ready - see the list at the top of this file.")
