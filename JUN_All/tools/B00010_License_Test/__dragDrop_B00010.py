# Python Script by Ji Hun Park
# last Update date : 2026-12-10
# B00010_License_Test - 셸프 버튼 설치 + 드래그&드롭 진입점
#
# 이 파일을 Maya 뷰포트로 드래그&드롭하면 현재 셸프에 버튼이 설치된다.
#
# ★ 다른 툴과 달리 버튼이 `import tools.B00010_License_Test` 를 쓰지 않고, **이 폴더의 launch.py 를
#   경로로 직접** 불러온다. 개발 PC 의 마야는 dev 트리(JUN_All)가 경로 앞에 있어서 `import tools.X` 가
#   릴리즈본이 아니라 dev 사본을 부른다 - 그러면 라이선스 검사가 없는 코드가 돌아 시험이 되지 않는다.
#   경로로 부르면 드롭한 그 폴더의 파일이 실행된다.

import maya.cmds as cmds
import maya.mel as mel
import os
import sys


# =========================
# PATH
# =========================

TOOL_ROOT = os.path.dirname(os.path.abspath(__file__))     # .../tools/B00010_License_Test


# =========================
# TOOL INFO
# =========================

TOOL_LABEL = "LicTest"
BUTTON_KEY = "B00010_License_Test"          # 셸프에서 이 툴의 버튼을 알아보는 글자

_ICON_PATH = os.path.join(TOOL_ROOT, "icon", "B00010_License_Test.png")
ICON_NAME = _ICON_PATH if os.path.exists(_ICON_PATH) else "pythonFamily.png"

# 셸프 버튼이 실행할 명령 - launch.py 를 경로로 불러 run() 을 부른다 (누를 때마다 새로 읽는다).
SHELF_COMMAND = r'''
import importlib.util
import sys

LAUNCH = r"{launch}"   # B00010_License_Test

_spec = importlib.util.spec_from_file_location("jun_B00010_License_Test_launch", LAUNCH)
_jun_license_test = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _jun_license_test
_spec.loader.exec_module(_jun_license_test)

_jun_license_test.run(True)
'''.format(
    launch=os.path.join(TOOL_ROOT, "launch.py").replace("\\", "/")
)


# =========================
# SHELF CREATE
# =========================

def install_shelf_button():

    current_shelf = mel.eval('$temp=$gShelfTopLevel')
    current_tab = cmds.tabLayout(current_shelf, q=True, selectTab=True)

    # 중복 버튼 제거
    shelf_buttons = cmds.shelfLayout(current_tab, q=True, childArray=True) or []

    for btn in shelf_buttons:

        # childArray 는 버튼 말고 구분선(separator) 등도 준다.
        # shelfButton 이 아닌 것에 shelfButton 질의를 하면 RuntimeError 가 난다.
        try:
            cmd = cmds.shelfButton(btn, q=True, command=True)
        except RuntimeError:
            continue

        if BUTTON_KEY in str(cmd):

            cmds.deleteUI(btn)

    # 새 버튼 생성
    cmds.shelfButton(
        parent=current_tab,
        label=TOOL_LABEL,
        annotation="License Test - opens only with a valid license ({0})".format(TOOL_ROOT),
        imageOverlayLabel=TOOL_LABEL,
        image1=ICON_NAME,
        style="iconAndTextVertical",
        command=SHELF_COMMAND,
        sourceType="python"
    )

    cmds.inViewMessage(
        amg="<hl>{0}</hl> shelf button installed.".format(TOOL_LABEL),
        pos="midCenter",
        fade=True
    )

    print("Shelf Installed")


# =========================
# DRAG & DROP ENTRY
# =========================

def onMayaDroppedPythonFile(*args):

    try:
        install_shelf_button()
    finally:
        # 이 파일은 베이스네임으로 import 되어 sys.modules 에 캐시된다.
        # 같은 이름이 다시 드롭될 때 캐시된(이전) 모듈이 실행되는 것을 막기 위해
        # 자기 자신을 캐시에서 제거한다.
        sys.modules.pop(__name__, None)
