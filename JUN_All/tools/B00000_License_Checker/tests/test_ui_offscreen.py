# -*- coding: utf-8 -*-
# B00000_License_Checker - 오프스크린 UI 시험 (계획서 7장). mayapy 또는 PySide 가 있는 python.
#   mayapy test_ui_offscreen.py
# 임시 폴더를 라이선스 폴더로 주고 임시 키쌍으로 서명한다 - 실제 Documents · 실제 개인키를 건드리지 않는다.
# maya.standalone 을 띄우지 않는다 (이 툴은 maya 를 쓰지 않는다 = 스탠드얼론 진입점과 같은 조건).

import datetime
import os
import shutil
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HERE = os.path.dirname(os.path.abspath(__file__))
JUN_ALL = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, JUN_ALL)
sys.path.insert(0, os.path.join(JUN_ALL, "dev", "license_issuer"))

from Framework.qt.qt import QApplication, QFileDialog                 # noqa: E402
app = QApplication.instance() or QApplication([])

import issue_license as ISS                                           # noqa: E402
from Framework.license import ed25519                                 # noqa: E402
from Framework.license import jun_license as JL                       # noqa: E402
from Framework.themes.theme_manager import ThemeManager              # noqa: E402
from tools.B00000_License_Checker import launch as LA                 # noqa: E402
from tools.B00000_License_Checker.app.ui import main_window as MW     # noqa: E402

RESULTS = []
SEED = os.urandom(32)
PUBLIC = ed25519.public_key_from_seed(SEED)
MACHINE = "AAAA-BBBB-CCCC-DDDD-EEEE-FFFF-0000-1111"
TODAY = datetime.date(2027, 1, 10)
# 온라인 주입 - 실제 해지 목록 · 실제 상태 파일을 건드리지 않는다. REV = None 이면 오프라인.
REV = {"payload": {"revoked": [], "server_date": TODAY.isoformat(), "format": 1}}
STATE = {}


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print("{0} {1} {2}".format("PASS" if cond else "FAIL", name, detail))


def make(folder, name, **kw):
    args = dict(licensee="studio-A", machine=MACHINE, expires="2027-03-07", tools=["*"], grace_days=7,
                license_id="JLIC-TEST-" + name)
    args.update(kw)
    path = os.path.join(folder, name)
    ISS.write_license(ISS.build_license(SEED, issued="2026-12-08", **args), path)
    return path


def window():
    # 창을 만들 때 한 번 찾으므로 주입값은 만든 뒤에 넣고 다시 찾는다.
    w = MW.MainWindow(None)
    w.eval_kwargs = dict(today=TODAY, machine=MACHINE, public_key=PUBLIC)
    w.online_deps = dict(fetcher=lambda: REV["payload"],
                         state_io=(lambda: dict(STATE), lambda rec: (STATE.clear(), STATE.update(rec))))
    ThemeManager.load_theme_to_widget(w, LA.THEME)
    w.show()
    w.refresh()
    app.processEvents()
    return w


def statuses(w):
    return [w.tree.topLevelItem(i).text(MW.COL_STATUS) for i in range(w.tree.topLevelItemCount())]


def main(tmp):
    lic_dir = os.path.join(tmp, "lic")
    other = os.path.join(tmp, "other")
    os.makedirs(lic_dir)
    os.makedirs(other)
    os.environ["MAYA_APP_DIR"] = os.path.join(tmp, "maya_app")
    os.environ["APPDATA"] = os.path.join(tmp, "appdata")
    os.environ[JL.ENV_DIR] = lic_dir

    # U1 : 파일 없음
    w = window()
    check("U1 window shows", w.isVisible(), "size {0} x {1}".format(w.width(), w.height()))
    check("U2 no file -> empty list + NO LICENSE banner",
          w.tree.topLevelItemCount() == 0 and "NO LICENSE FILE" in w.lbl_banner.text(), w.lbl_banner.text())
    check("U3 machine id shown", len(w.le_machine.text()) == 39 and w.le_machine.isReadOnly(), w.le_machine.text())

    w.on_copy_machine()
    check("U4 Copy puts machine id on clipboard", QApplication.clipboard().text() == w.le_machine.text())

    # U5 : 만료 하나 + 유효 하나 -> 유효한 쪽이 대표
    make(lic_dir, "a_old.jlic", expires="2026-06-01")
    make(lic_dir, "b_good.jlic", tools=["A00410_SecondaryMotion"])
    w.on_search()
    app.processEvents()
    check("U5 two rows with statuses", statuses(w) == [JL.EXPIRED, JL.OK], statuses(w))
    check("U6 best row selected + VALID banner",
          w.tree.indexOfTopLevelItem(w.tree.currentItem()) == 1 and w.lbl_banner.text().startswith("VALID\n"),
          w.lbl_banner.text())
    check("U7 details filled", w.detail_labels["licensee"].text() == "studio-A"
          and w.detail_labels["expires"].text() == "2027-03-07"
          and w.detail_labels["machine"].text() == "This PC"
          and w.detail_labels["tools"].text() == "A00410_SecondaryMotion",
          {k: v.text() for k, v in w.detail_labels.items()})

    # U8 : 행을 바꾸면 그 파일 결과
    w.tree.setCurrentItem(w.tree.topLevelItem(0))
    app.processEvents()
    check("U8 selecting the expired row -> NOT VALID banner",
          w.lbl_banner.text().startswith("NOT VALID  [EXPIRED]"), w.lbl_banner.text())

    # U9 : Tool 칸
    w.le_tool.setText("A00110_animTool")
    w.refresh()
    check("U9 tool not covered", statuses(w) == [JL.EXPIRED, JL.TOOL_NOT_COVERED], statuses(w))
    w.le_tool.setText("A00410_SecondaryMotion")
    w.refresh()
    check("U10 tool covered", statuses(w) == [JL.EXPIRED, JL.OK], statuses(w))
    w.le_tool.setText("")

    # U11 : Browse (다이얼로그는 가짜)
    outside = make(other, "c_other_pc.jlic", machine="9999-8888")
    QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (outside, ""))
    w.on_browse()
    app.processEvents()
    check("U11 Browse adds a row and selects it",
          statuses(w) == [JL.EXPIRED, JL.OK, JL.WRONG_MACHINE]
          and w.tree.indexOfTopLevelItem(w.tree.currentItem()) == 2
          and "WRONG_MACHINE" in w.lbl_banner.text()
          and w.detail_labels["machine"].text().startswith("A different PC"), statuses(w))
    w.on_browse()
    check("U12 same file twice -> no duplicate row", w.tree.topLevelItemCount() == 3)

    # U13 : 유예
    make(lic_dir, "d_grace.jlic", expires="2027-01-08")
    w.on_search()
    grace_row = statuses(w).index(JL.OK_GRACE)
    w.tree.setCurrentItem(w.tree.topLevelItem(grace_row))
    check("U13 grace banner", w.lbl_banner.text().startswith("VALID (GRACE PERIOD)"), w.lbl_banner.text())

    # U14 : 깨진 파일 · 위조 파일이 창을 죽이지 않는다
    with open(os.path.join(lic_dir, "e_broken.jlic"), "wb") as f:
        f.write(os.urandom(200))
    ISS.write_license(ISS.build_license(os.urandom(32), "forger", MACHINE, "2099-01-01", ["*"], 0, "X"),
                      os.path.join(lic_dir, "f_forged.jlic"))
    w.on_search()
    st = statuses(w)
    check("U14 broken + forged files listed, not crashing",
          JL.BAD_FORMAT in st and JL.BAD_SIGNATURE in st and len(st) == 6, st)
    forged = st.index(JL.BAD_SIGNATURE)
    check("U15 forged file content not shown", w.tree.topLevelItem(forged).text(MW.COL_LICENSEE) == "")

    # U21 : 해지 목록에 오른 라이선스 -> REVOKED (다른 파일은 그대로)
    good = st.index(JL.OK)
    REV["payload"]["revoked"] = ["JLIC-TEST-b_good.jlic"]
    w.on_search()
    st2 = statuses(w)
    w.tree.setCurrentItem(w.tree.topLevelItem(good))
    check("U21 revoked license -> REVOKED banner, others unchanged",
          st2[good] == JL.REVOKED and [s for i, s in enumerate(st2) if i != good]
          == [s for i, s in enumerate(st) if i != good]
          and w.lbl_banner.text().startswith("NOT VALID  [REVOKED]"), st2)
    REV["payload"]["revoked"] = []

    # U22 : 오프라인 + 최근 온라인 기록 있음 -> OK_OFFLINE
    saved = REV["payload"]
    REV["payload"] = None
    w.on_search()
    w.tree.setCurrentItem(w.tree.topLevelItem(good))
    check("U22 offline with a recent check -> VALID (OFFLINE)",
          statuses(w)[good] == JL.OK_OFFLINE and w.lbl_banner.text().startswith("VALID (OFFLINE)"), statuses(w))

    # U23 : 오프라인 + 기록 없음 -> OFFLINE_STALE
    STATE.clear()
    w.on_search()
    check("U23 offline with no record -> OFFLINE_STALE", statuses(w)[good] == JL.OFFLINE_STALE, statuses(w))
    REV["payload"] = saved
    w.on_search()
    check("U24 back online -> OK again", statuses(w) == st, statuses(w))

    # U16 : 내장 공개키로 보면 임시 키 파일은 전부 실패 (주입이 빠졌을 때의 기본 동작)
    w.eval_kwargs = {}
    w.refresh()
    check("U16 built-in key rejects test-key licenses", not any(s in (JL.OK, JL.OK_GRACE) for s in statuses(w)),
          statuses(w))

    # U17 : 로그 · 버튼 글자
    text = w.log_view.toPlainText()
    check("U17 log has folders and results", "[found]" in text and "b_good.jlic" in text and "[missing]" in text)
    check("U18 window fits a small screen", w.minimumSizeHint().height() <= 760,
          "min hint {0} x {1}".format(w.minimumSizeHint().width(), w.minimumSizeHint().height()))

    # U19 : 스탠드얼론 진입점이 있는지 · 아이콘
    check("U19 launch has run + main, icon exists", callable(LA.run) and callable(LA.main)
          and os.path.exists(LA._icon_path()), LA._icon_path())
    check("U20 no maya module imported", not any(m == "maya" or m.startswith("maya.") for m in sys.modules))

    w.close()


if __name__ == "__main__":
    tmp = tempfile.mkdtemp(prefix="jun_license_ui_")
    old_env = dict(os.environ)
    try:
        main(tmp)
    finally:
        os.environ.clear()
        os.environ.update(old_env)
        shutil.rmtree(tmp, ignore_errors=True)

    failed = [n for n, ok in RESULTS if not ok]
    print("\n{0} passed, {1} failed".format(len(RESULTS) - len(failed), len(failed)))
    sys.stdout.flush()
    os._exit(1 if failed else 0)
