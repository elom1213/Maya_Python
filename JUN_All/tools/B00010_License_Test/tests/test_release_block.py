# -*- coding: utf-8 -*-
# B00010_License_Test - 릴리즈 빌드가 실제로 막는지 보는 시험. PySide 가 있는 python 또는 mayapy.
#   python tools/B00010_License_Test/tests/test_release_block.py
#
# 개발 PC 의 마야와 같은 조건을 만든다 - dev 트리(JUN_All)가 sys.path 앞에 있고, 그 뒤에
# 릴리즈본의 셸프 버튼 명령(__dragDrop_B00010.SHELF_COMMAND)을 그대로 실행한다.
# 임시 폴더 · 임시 키쌍만 쓴다 (실제 Documents · 실제 개인키 · 실제 해지 목록을 건드리지 않는다).

import datetime
import importlib.util
import os
import shutil
import sys
import tempfile
import types

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.abspath(os.path.join(HERE, ".."))
JUN_ALL = os.path.abspath(os.path.join(TOOL, "..", ".."))
for p in (JUN_ALL, os.path.join(JUN_ALL, "dev", "license_issuer"), os.path.join(JUN_ALL, "dev", "A00510_release_builder")):
    if p not in sys.path:
        sys.path.append(p)

NAME = "B00010_License_Test"
WINDOW = "JUN_B00010_License_Test_window"
RESULTS = []
BLOCKS = []
REV = {"revoked": [], "server_date": datetime.date.today().isoformat(), "format": 1}


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print("{0} {1} {2}".format("PASS" if cond else "FAIL", name, detail))


def main(tmp):
    os.environ["MAYA_APP_DIR"] = os.path.join(tmp, "maya_app")
    os.environ["APPDATA"] = os.path.join(tmp, "appdata")
    lic_dir = os.path.join(tmp, "lic")
    os.makedirs(lic_dir)
    os.environ["JUN_LICENSE_DIR"] = lic_dir

    from Framework.qt.qt import QApplication
    app = QApplication.instance() or QApplication([])

    import issue_license as ISS
    from Framework.license import ed25519, machine_id
    from Framework.license import jun_license as JL
    from Framework.license import online as ONLINE
    from app.core import release_builder as RB

    # 시험용 신뢰 키 · 해지 목록 · 차단 안내창 (오프스크린에서 QMessageBox 를 띄우면 죽는다)
    seed = os.urandom(32)
    JL.TRUSTED_PUBLIC_KEYS = [ed25519.public_key_from_seed(seed).hex()]
    ONLINE.fetch_revocation = lambda *a, **k: dict(REV)
    JL.show_block_dialog = lambda reason: BLOCKS.append(reason)
    machine = machine_id.machine_id()

    def issue(name, **kw):
        for old in os.listdir(lic_dir):
            os.remove(os.path.join(lic_dir, old))
        args = dict(licensee="studio-A", machine=machine, expires="2099-01-01", tools=["*"], grace_days=0,
                    license_id="JLIC-TEST-" + name)
        args.update(kw)
        ISS.write_license(ISS.build_license(seed, issued="2026-12-10", **args), os.path.join(lic_dir, name + ".jlic"))

    def windows():
        return [w for w in QApplication.topLevelWidgets() if w.objectName() == WINDOW and w.isVisible()]

    def close_all():
        for w in windows():
            w.close()
        app.processEvents()

    # ---- 릴리즈 빌드 (집행)
    rel_tools = os.path.join(tmp, "release", "tools")
    RB.ReleaseBuilder().release([NAME], rel_tools, include_docs=False, enforce_license=True, log=lambda m: None)
    rel = os.path.join(rel_tools, NAME)
    rel_launch = os.path.join(rel, "launch.py")
    marker = "# --- JUN license " + "guard"
    check("T1 release launch has the guard, dev source does not",
          marker in open(rel_launch, encoding="utf-8").read()
          and marker not in open(os.path.join(TOOL, "launch.py"), encoding="utf-8").read())

    # ---- 릴리즈본의 셸프 명령을 그대로 꺼낸다 (드롭 파일은 maya 를 import 하므로 가짜 모듈을 둔다)
    for mod in ("maya", "maya.cmds", "maya.mel"):
        sys.modules.setdefault(mod, types.ModuleType(mod))
    spec = importlib.util.spec_from_file_location("dd_B00010_test", os.path.join(rel, "__dragDrop_B00010.py"))
    dd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dd)
    for mod in ("maya", "maya.cmds", "maya.mel"):
        sys.modules.pop(mod, None)
    command = dd.SHELF_COMMAND
    check("T2 shelf command loads launch.py by path, not `import tools.`",
          rel_launch.replace("\\", "/") in command and "import tools" not in command, command.strip()[:90])

    def press():
        """셸프 버튼을 누른 것. -> (열린 창 수, 마지막 차단 이유 또는 None)"""
        del BLOCKS[:]
        exec(command, {"__name__": "__main__"})
        app.processEvents()
        return len(windows()), (BLOCKS[-1] if BLOCKS else None)

    # dev 트리가 경로 앞에 있다 = 이 PC 의 마야와 같은 조건
    import tools
    check("T3 dev tree is first on the path (the trap this tool avoids)",
          os.path.normcase(os.path.join(JUN_ALL, "tools")) == os.path.normcase(list(tools.__path__)[0]))

    # ---- 라이선스 없음
    n, why = press()
    check("T4 no license -> blocked", n == 0 and why and "NOT_FOUND" in why, why)

    # ---- 유효
    issue("good")
    n, why = press()
    w = windows()[0] if windows() else None
    check("T5 valid license -> window opens", n == 1 and why is None, why)
    loaded = sys.modules["jun_B00010_License_Test_launch"].__file__
    check("T6 the release copy ran (not the dev source)",
          os.path.normcase(os.path.abspath(loaded)) == os.path.normcase(rel_launch), loaded)
    check("T7 banner = LICENSE CHECK PASSED, build = release",
          w is not None and w.lbl_banner.text().startswith("LICENSE CHECK PASSED")
          and w.lbl_build.text().startswith("Release build") and w.lbl_id.text() == "JLIC-TEST-good",
          w.lbl_banner.text() if w else "")

    # ---- 해지 : 열려 있는 창은 Check Again 으로 알게 되고, 다시 누르면 막힌다
    REV["revoked"] = ["JLIC-TEST-good"]
    w.btn_check.click()
    app.processEvents()
    check("T8 revoked while open -> Check Again says NO LONGER VALID",
          w.lbl_banner.text().startswith("LICENSE IS NO LONGER VALID") and "REVOKED" in w.lbl_status.text(),
          w.lbl_status.text())
    close_all()
    n, why = press()
    check("T9 revoked license -> blocked", n == 0 and why and "REVOKED" in why, why)
    REV["revoked"] = []

    # ---- 만료 · 다른 PC · 이 툴이 빠진 라이선스 · 위조
    issue("old", expires="2026-01-01")
    n, why = press()
    check("T10 expired -> blocked", n == 0 and why and "EXPIRED" in why, why)

    issue("otherpc", machine="1111-2222-3333-4444-5555-6666-7777-8888")
    n, why = press()
    check("T11 license for another PC -> blocked", n == 0 and why and "WRONG_MACHINE" in why, why)

    issue("onetool", tools=["A00330_NamingTool"])
    n, why = press()
    check("T12 license without this tool -> blocked", n == 0 and why and "TOOL_NOT_COVERED" in why, why)

    issue("withtool", tools=["A00330_NamingTool", NAME])
    n, why = press()
    check("T13 license listing this tool -> opens", n == 1 and why is None, why)
    close_all()

    for old in os.listdir(lic_dir):
        os.remove(os.path.join(lic_dir, old))
    ISS.write_license(ISS.build_license(os.urandom(32), "forger", machine, "2099-01-01", ["*"], 0, "X"),
                      os.path.join(lic_dir, "forged.jlic"))
    n, why = press()
    check("T14 forged license -> blocked", n == 0 and why and "BAD_SIGNATURE" in why, why)

    # ---- dev 사본은 검사가 없다 : 항상 열리고, 그 사실을 창이 말한다

    dev_tool = importlib.import_module("tools." + NAME)
    win = dev_tool.run(True)
    app.processEvents()
    check("T15 dev source opens without a license and says so",
          win is not None and win.lbl_banner.text().startswith("NOT A LICENSE TEST")
          and "be BLOCKED" in win.lbl_banner.text() and win.lbl_build.text().startswith("Development source"),
          win.lbl_banner.text() if win else "")
    issue("good2")
    win.btn_check.click()
    check("T16 dev source still reports the real verdict", "would OPEN" in win.lbl_banner.text(),
          win.lbl_banner.text())
    close_all()


if __name__ == "__main__":
    tmp = tempfile.mkdtemp(prefix="jun_license_test_")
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
