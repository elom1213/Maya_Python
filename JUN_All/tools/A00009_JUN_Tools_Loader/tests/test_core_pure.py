# -*- coding: utf-8 -*-
# A00009_JUN_Tools_Loader - 순수 시험 (계획서 11-1 S-P1~5 · M1~7, 11-3 O1~O5). 아무 python 3 / mayapy.
#   python test_core_pure.py
import os
import shutil
import stat
import tempfile

from _common import check, finish, shelf_text
from fake_backend import FakeShelfBackend
from tools.A00009_JUN_Tools_Loader.app.core import mel_shelf as MS
from tools.A00009_JUN_Tools_Loader.app.core import profile_store as PS
from tools.A00009_JUN_Tools_Loader.app.core import settings as ST
from tools.A00009_JUN_Tools_Loader.app.core import shelf_ops as OPS

WORK = tempfile.mkdtemp(prefix="jtl_pure_")

# ================================================================ profile_store
store = PS.ProfileStore(os.path.join(WORK, "repo"))
bad = ["", "   ", "a/b", "CON", "default", "Name.", "x" * 65, "tab\tname"]
check("S-P1 bad names rejected", all(not store.validate_name(n)[0] for n in bad),
      [(n[:10], store.validate_name(n)[1]) for n in bad if store.validate_name(n)[0]])
check("S-P1 Korean name allowed", store.validate_name("애니_메인")[0])
ok, msg = store.create("anim")
check("S-P1 duplicate ignoring case rejected", ok and not store.validate_name("Anim")[0], store.validate_name("Anim")[1])

ok1, _ = store.rename("anim", "Anim")
ok2, _ = store.rename("Anim", "Animator")
check("S-P2 rename (case only, then new name)", ok1 and ok2 and store.list_names() == ["Animator"] and
      store.read("Animator")["name"] == "Animator", store.list_names())
store.create("Temp")
ok, _ = store.delete("temp")
check("S-P2 delete (case-insensitive lookup)", ok and store.list_names() == ["Animator"])

icon_a = os.path.join(WORK, "a.png")
with open(icon_a, "wb") as f:
    f.write(b"PNGA")
sh = [{"name": "Custom", "text": shelf_text("shelf_Custom", 2), "buttons": 2, "separators": 0},
      {"name": "Old", "text": shelf_text("shelf_Old", 1), "buttons": 1, "separators": 0}]
store.write_snapshot("Animator", sh, {"a.png": icon_a}, {"JUN_ALL"}, "2024")
created = store.read("Animator")["created"]
ok, _ = store.write_snapshot("Animator", sh[:1], {}, set(), "2024")
files = os.listdir(store.path("Animator", "shelves"))
check("S-P3 snapshot replaces (Old gone, icons gone, created kept)",
      ok and files == ["shelf_Custom.mel"] and not os.listdir(store.path("Animator", "icons")) and
      store.read("Animator")["created"] == created and store.shelf_names("Animator") == ["Custom"], files)

ok, msg = store.write_snapshot("Animator", sh, {"missing.png": os.path.join(WORK, "nope.png")}, set(), "2024")
check("S-P4 failed snapshot keeps the old content, no temp folder",
      not ok and store.shelf_names("Animator") == ["Custom"] and
      not os.path.exists(store.path("Animator", PS.TMP_DIR)), msg)

added, updated, removed = store.diff_snapshot("Animator", ["New", "custom"])
check("S-P5 diff", added == ["New"] and updated == ["custom"] and removed == [], (added, updated, removed))

# ================================================================ settings
st = ST.Settings(os.path.join(WORK, "app"))
st.set("remote_url", "https://example.com/x.git")
st.set("path_remap", [["D:/a", "C:/b"]])
st.save()
st2 = ST.Settings(os.path.join(WORK, "app"))
with open(st2.path, "w") as f:
    f.write("{broken")
st3 = ST.Settings(os.path.join(WORK, "app"))
check("settings round trip + broken file -> defaults (.bad kept)",
      ST.Settings is not None and st2.get("remote_url") == "https://example.com/x.git" and
      st3.get("remote_url") == ST.DEFAULT_REMOTE_URL and os.path.isfile(st3.path + ".bad") and
      st3.repo_dir.endswith(os.path.join("JUN_Tools_Loader", "repo")) or st3.repo_dir.endswith("repo"),
      st3.repo_dir)

# ================================================================ mel_shelf
fixture = shelf_text("shelf_Custom", 3, separators=2,
                     images=["C:/Users/admin/Documents/maya/2022/prefs/icons/JUN_ICON_CUBE.jpg", "x.png"],
                     commands=['import sys; ROOT = r\\"C:/x/JUN_All\\"; sys.path.append(ROOT)',
                               'print(\\"shelfButton in a string\\")'])
info = MS.summarize(fixture)
check("M1 counts buttons / separators / labels / images",
      info["buttons"] == 3 and info["separators"] == 2 and info["labels"] == ["b0", "b1", "b2"] and
      len(info["images"]) == 6, info)
check("M2/M3 escaped quotes and 'shelfButton' inside a command do not break the count", info["buttons"] == 3)

samples = ['r\\"C:/x/JUN_All\\"', "C:\\\\x\\\\JUN_All\\\\tools", "c:/X/jun_all/tools", "C:\\x\\JUN_All\\tools"]
tok = [MS.tokenize(s, {"JUN_ALL": "C:/x/JUN_All"}) for s in samples]
back = [MS.detokenize(t, {"JUN_ALL": "E:/new/JUN_All"})[0] for t, _u in tok]
check("M4 three separator styles -> token, back in the same style",
      [t for t, _u in tok] == ['r\\"{{JUN_ALL}}\\"', "{{JUN_ALL}}\\\\tools", "{{JUN_ALL}}/tools", "{{JUN_ALL}}\\tools"] and
      back == ['r\\"E:/new/JUN_All\\"', "E:\\\\new\\\\JUN_All\\\\tools", "E:/new/JUN_All/tools", "E:\\new\\JUN_All\\tools"],
      back)
t5, used5 = MS.tokenize("C:/x/JUN_All2/a C:/x/JUN_All", {"JUN_ALL": "C:/x/JUN_All"})
check("M5 path boundary (JUN_All2 untouched)", t5 == "C:/x/JUN_All2/a {{JUN_ALL}}" and used5 == {"JUN_ALL"}, t5)
t6 = MS.rewrite_images(fixture, {"C:/Users/admin/Documents/maya/2022/prefs/icons/JUN_ICON_CUBE.jpg": "JUN_ICON_CUBE.jpg"})
check("M6 rewrite_images: absolute -> file name, others kept",
      MS.summarize(t6)["images"][:2] == ["JUN_ICON_CUBE.jpg", "JUN_ICON_CUBE.jpg"] and
      MS.summarize(t6)["images"][2] == "x.png" and MS.rewrite_images('-image ":/a.png"', {}) == '-image ":/a.png"')
check("M7 proc name check / set", MS.proc_name_matches(fixture, "Custom") and not MS.proc_name_matches(fixture, "Other")
      and MS.proc_name_matches(MS.set_proc_name(fixture, "Other"), "Other"))
_, miss = MS.detokenize("{{JUN_ALL}}/a {{NOPE}}", {"JUN_ALL": "C:/j"})
check("M8 missing token reported, remap keeps style",
      miss == {"NOPE"} and MS.apply_remap("D:\\\\old\\\\x", [["D:/old", "C:/new"]]) == "C:\\\\new\\\\x")

# ================================================================ shelf_ops (fake backend)
be = FakeShelfBackend(os.path.join(WORK, "maya"))
roots = {"JUN_ALL": "C:/x/JUN_All", "MAYA_APP": os.path.join(WORK, "maya").replace("\\", "/")}
abs_icon = os.path.join(WORK, "other_pc_icon.jpg")
with open(abs_icon, "wb") as f:
    f.write(b"ICON-ABS")
with open(os.path.join(be.icon_dir, "user.png"), "wb") as f:
    f.write(b"ICON-USER")
be.add_tab("Custom", fixture.replace("C:/Users/admin/Documents/maya/2022/prefs/icons/JUN_ICON_CUBE.jpg",
                                     abs_icon.replace("\\", "/")).replace('"x.png"', '"user.png"'))
be.add_tab("Lazy", shelf_text("shelf_Lazy", 4), loaded=False)
be.add_tab("Gone", shelf_text("shelf_Gone", 1), loaded=False, write_file=False)
with open(os.path.join(be.factory_dir, "shelf_Gone.mel"), "w") as f:
    f.write(shelf_text("shelf_Gone", 5))
with open(os.path.join(be.factory_dir, "shelf_Shelf1.mel"), "w") as f:
    f.write(shelf_text("shelf_Shelf1", 0))
rows = OPS.list_maya_shelves(be)
check("list_maya_shelves (lazy tab counted from its file)",
      [(r["name"], r["loaded"], r["buttons"]) for r in rows] == [("Custom", True, 3), ("Lazy", False, 4), ("Gone", False, 5)],
      rows)

store.create("PC_A")
logs = []
ok, msg, warns = OPS.save_profile(be, store, "PC_A", ["Custom", "Lazy", "Gone"], roots, log=logs.append)
saved = open(store.path("PC_A", "shelves", "shelf_Custom.mel"), encoding="utf-8").read()
check("O1 never-opened tab is loaded first, not saved empty",
      ok and ("ensure_loaded", "Lazy") in be.calls and
      MS.summarize(open(store.path("PC_A", "shelves", "shelf_Lazy.mel"), encoding="utf-8").read())["buttons"] == 4, logs)
check("O2 no user file -> factory file", MS.summarize(open(store.path("PC_A", "shelves", "shelf_Gone.mel"),
                                                       encoding="utf-8").read())["buttons"] == 5)
check("save: icons bundled (absolute + user dir), path rewritten, JUN_All tokenized",
      sorted(os.listdir(store.path("PC_A", "icons"))) == ["other_pc_icon.jpg", "user.png"] and
      '-image "other_pc_icon.jpg"' in saved and "{{JUN_ALL}}" in saved and "C:/x/JUN_All" not in saved and
      store.read("PC_A")["tokens"] == ["JUN_ALL"], msg)

# ---- v01.01 회귀: 버튼이 안 만들어진 탭을 빈 셸프로 저장하던 것 (실제 JUN_01_Def_01 50 개 -> 0 개)
beR = FakeShelfBackend(os.path.join(WORK, "mayaR"))
other_pc = "C:/Users/admin/Documents/maya/2023/prefs/icons/AriUVFit.png"        # 이 PC 에 없는 경로
with open(os.path.join(beR.icon_dir, "AriUVFit.png"), "wb") as f:
    f.write(b"ARI")                                                             # 같은 이름은 이 PC 아이콘 폴더에
beR.add_tab("Stale", shelf_text("shelf_Stale", 50, images=[other_pc]), loaded=False, load_fails=True)
beR.add_tab("Empty", shelf_text("shelf_Empty", 0), loaded=False, load_fails=True)
check("R0 fake reproduces the bug shape: tab not loaded even after loadShelf, saveShelf would give 0 buttons",
      not beR.ensure_loaded("Stale") and not beR.is_loaded("Stale") and
      MS.summarize(beR.save_shelf_text("Stale"))["buttons"] == 0)
beR.add_tab("Liar", shelf_text("shelf_Liar", 50), loaded=False, load_fails=True)
beR.tab("Liar")["lies_loaded"] = True            # v01.00 의 실제 원인: backend 가 '로드됨' 이라 답함
store.create("PC_R")
ok_l, _m, _w = OPS.save_profile(beR, store, "PC_R", ["Liar"], roots)
check("R1b even if the backend wrongly says 'loaded', an empty capture falls back to the 50-button shelf file",
      ok_l and store.read("PC_R")["shelves"][0]["buttons"] == 50, store.read("PC_R")["shelves"])
logs = []
ok, msg, warns = OPS.save_profile(beR, store, "PC_R", ["Stale", "Empty"], roots, log=logs.append)
saved_r = open(store.path("PC_R", "shelves", "shelf_Stale.mel"), encoding="utf-8").read()
check("R1 buttons not created in Maya but the shelf file has 50 -> the file is saved (not an empty shelf)",
      ok and MS.summarize(saved_r)["buttons"] == 50 and any("read its shelf file" in m for m in logs), logs)
check("R2 a really empty shelf stays empty (0 buttons, still saved)",
      store.read("PC_R")["shelves"][1]["buttons"] == 0, store.read("PC_R")["shelves"])
check("R3 other PC's absolute icon path: same file name found in this PC's icon folder -> bundled, path -> file name",
      os.listdir(store.path("PC_R", "icons")) == ["AriUVFit.png"] and '-image "AriUVFit.png"' in saved_r and
      other_pc not in saved_r and not any("AriUVFit" in w for w in warns), warns)

# ---- 다른 PC 로 불러오기
be2 = FakeShelfBackend(os.path.join(WORK, "maya2"))
be2.add_tab("Custom", shelf_text("shelf_Custom", 1))
with open(os.path.join(be2.icon_dir, "user.png"), "wb") as f:
    f.write(b"DIFFERENT")                                        # 같은 이름 다른 내용
with open(os.path.join(be2.icon_dir, "other_pc_icon.jpg"), "wb") as f:
    f.write(b"ICON-ABS")                                         # 같은 내용
steps = OPS.plan_load(be2, OPS.profile_shelves(store, "PC_A"))
check("O3 plan: existing = overwrite, missing = create, profile order",
      [(s["name"], s["action"]) for s in steps] == [("Custom", "overwrite"), ("Lazy", "create"), ("Gone", "create")] and
      steps[0]["current"] == 1, steps)
icon_map, copied = OPS.install_icons(store.path("PC_A"), be2.icon_dir)
check("O4 icons: same content skipped, different content -> _JTL1",
      icon_map == {"user.png": "user_JTL1.png"} and copied == 1 and
      open(os.path.join(be2.icon_dir, "user.png"), "rb").read() == b"DIFFERENT", icon_map)
stage = OPS.new_staging_dir()
results = []
for s in steps:
    path, missing = OPS.stage_shelf(s["path"], stage, s["name"], {"JUN_ALL": "E:/pc2/JUN_All"}, [], icon_map)
    results.append(OPS.apply_step(be2, s, path))
loaded = be2.tab("Custom")["text"]
check("load: overwrite in place (tab order kept), create appended, tokens restored, icon renamed",
      all(r[0] for r in results) and be2.tab_names() == ["Custom", "Lazy", "Gone"] and
      'E:/pc2/JUN_All' in loaded and '-image "user_JTL1.png"' in loaded and
      be2.button_count("Custom") == 3 and ("persist", "Gone") in be2.calls, results)
p5, miss5 = OPS.stage_shelf(store.path("PC_A", "shelves", "shelf_Custom.mel"), stage, "Custom", {}, [], {})
be2.fail_on.add("Lazy")
r_fail = OPS.apply_step(be2, {"name": "Lazy", "action": "overwrite"}, p5)
check("O5 missing token reported; a failing shelf returns an error (no exception)",
      miss5 == {"JUN_ALL"} and not r_fail[0] and "failed" in r_fail[1], (miss5, r_fail))

dflt = OPS.default_shelves(be)
check("Default profile = factory folder minus Shelf1/Shelf2", [d["name"] for d in dflt] == ["Gone"], dflt)

shutil.rmtree(WORK, ignore_errors=True)
shutil.rmtree(stage, ignore_errors=True)
finish()
