# -*- coding: utf-8 -*-
# A00670_MoviePlane - 오프스크린 UI 시험 (계획서 8-4 U1 ~ U4 + Create / Manage 핸들러 구동). mayapy.
#   mayapy test_ui_offscreen.py <work_dir>
# QApplication 은 maya.standalone 보다 먼저 (메모 qapplication-before-maya-standalone).

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide2.QtWidgets import QApplication, QMessageBox                # noqa: E402
app = QApplication.instance() or QApplication([])

import maya.standalone                                                # noqa: E402
maya.standalone.initialize(name="python")
import maya.cmds as cmds                                              # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_test_media as MK                                         # noqa: E402

from Framework.themes.theme_manager import ThemeManager             # noqa: E402
from tools.A00670_MoviePlane.app.core import plane_registry as PR   # noqa: E402
from tools.A00670_MoviePlane.app.core import timing as TM           # noqa: E402
from tools.A00670_MoviePlane.app.ui import main_window as MW        # noqa: E402

RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print("{0} {1} {2}".format("PASS" if cond else "FAIL", name, detail))


def main(work):
    media = MK.make(work)
    ffmpeg, _ = MK.find_tools()
    QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.Yes)     # 확인 창 자동 Yes

    # U2 : ffmpeg 없음
    cmds.optionVar(stringValue=(MW.OPT + "ffmpegPath", os.path.join(work, "nowhere", "ffmpeg.exe")))
    w = MW.MainWindow()
    ThemeManager.load_theme_to_widget(w, "slate_dark")
    w.show()
    app.processEvents()
    check("U1 window", w.isVisible(), "size {0} x {1}".format(w.width(), w.height()))
    check("U2 no ffmpeg -> warning, Create off", w.lbl_tool_warning.isVisible() and not w.btn_create.isEnabled(),
          w.lbl_tool_warning.text())
    w.close()

    cmds.optionVar(stringValue=(MW.OPT + "ffmpegPath", ffmpeg))
    w = MW.MainWindow()
    ThemeManager.load_theme_to_widget(w, "slate_dark")
    w.show()
    app.processEvents()
    hint = w.sizeHint()
    print("info: sizeHint with theme {0} x {1}".format(hint.width(), hint.height()))
    check("U2b ffmpeg found", not w.lbl_tool_warning.isVisible())

    # U3 : 영상 넣기 -> 예상 장수
    cmds.currentUnit(time="film")
    w.load_video(media["30fps_audio.mp4"])
    check("U3 info + counts", w.info and "~48 fr" in w.rb_timing[TM.MODE_RETIME].text()
          and "(60 fr)" in w.rb_timing[TM.MODE_ONE_TO_ONE].text() and w.btn_create.isEnabled(),
          w.rb_timing[TM.MODE_RETIME].text() + " | " + w.lbl_estimate.text())

    # U4 : Maya 단위 없는 fps
    from tools.A00670_MoviePlane.app.core import ffmpeg_tools as FT
    odd = os.path.join(work, "12_5fps.mp4")
    if not os.path.isfile(odd):
        import subprocess
        subprocess.check_call([ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=12.5",
                               "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p", odd])
    w.load_video(odd)
    check("U4 no unit -> Set scene fps disabled", not w.rb_timing[TM.MODE_SET_SCENE].isEnabled(),
          w.rb_timing[TM.MODE_SET_SCENE].text())

    # Create (retime, free, start 101, audio)
    w.load_video(media["30fps_audio.mp4"])
    w.rb_timing[TM.MODE_RETIME].setChecked(True)
    MW._set_combo(w.cmb_camera, "free")
    w.spn_start.setValue(101)
    w.chk_audio.setChecked(True)
    w.on_create()
    planes = PR.list_planes()
    check("U5 create", len(planes) == 1 and planes[0].start == 101 and planes[0].count == 48 and planes[0].sound,
          w.log_view.toPlainText().strip().splitlines()[-1])
    w.on_create()
    check("U5b second create reuses cache", "Reusing cached frames" in w.log_view.toPlainText()
          and len(PR.list_planes()) == 2)

    # Set scene fps to video
    cmds.file(new=True, force=True)
    cmds.currentUnit(time="film")
    w.load_video(media["23976_noaudio.mp4"])
    w.rb_timing[TM.MODE_SET_SCENE].setChecked(True)
    w.update_info()
    w.spn_start.setValue(1)
    w.on_create()
    check("U6 set scene fps", cmds.currentUnit(q=True, time=True) == "23.976fps" and len(PR.list_planes()) == 1,
          cmds.currentUnit(q=True, time=True))
    cmds.currentUnit(time="film")

    # Manage
    w.tabs.setCurrentIndex(1)
    app.processEvents()
    check("U7 manage list", w.tree.topLevelItemCount() == 1)
    w.tree.topLevelItem(0).setSelected(True)
    check("U7b edit enabled", w.manage_edit.isEnabled())
    w.spn_m_start.setValue(21)
    shape = w.selected_shape()
    check("U7c start edit", cmds.getAttr(shape + ".jun_startFrame") == 21
          and w.tree.topLevelItem(0).text(MW.COL_START) == "21")
    w.sld_opacity.setValue(40)
    check("U7d opacity", abs(cmds.getAttr(shape + ".alphaGain") - 0.4) < 1e-6)
    MW._set_combo(w.cmb_m_outside, TM.OUTSIDE_HIDE)
    w.on_m_outside()
    check("U7e outside hide", cmds.getAttr(shape + ".jun_outside") == 1)
    w.on_toggle_visible()
    check("U7f hidden", not cmds.getAttr(shape + ".visibility"))
    w.tree.topLevelItem(0).setSelected(True)
    cache_dir = PR.PlaneEntry(shape).cache
    w.on_rebuild()
    check("U7g rebuild", "Rebuilt" in w.log_view.toPlainText() and PR.list_planes()[0].cache_ok)
    w.tree.topLevelItem(0).setSelected(True)
    w.chk_m_delete_cache.setChecked(True)
    w.on_delete()
    check("U7h delete", not PR.list_planes() and not os.path.isdir(cache_dir) and w.tree.topLevelItemCount() == 0)

    print("\n--- log ---\n" + w.log_view.toPlainText())
    w.close()
    fails = [n for n, ok in RESULTS if not ok]
    print("\n{0}/{1} passed".format(len(RESULTS) - len(fails), len(RESULTS)))
    return 1 if fails else 0


if __name__ == "__main__":
    code = main(sys.argv[1])
    os._exit(code)
