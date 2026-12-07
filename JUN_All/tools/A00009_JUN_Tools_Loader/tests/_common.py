# -*- coding: utf-8 -*-
# A00009 시험 공용: 경로 설정 · check · finish
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
JUN_ALL = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for p in (JUN_ALL, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

for stream in (sys.stdout, sys.stderr):           # 한국어 Windows 콘솔(cp949)에서 print 가 죽지 않게
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

R = []


def check(name, cond, extra=""):
    R.append(bool(cond))
    tail = str(extra) if extra not in (None, "") else ""
    print(("PASS " if cond else "FAIL ") + name + ("  | " + tail if tail else ""))


def finish():
    print("\nRESULT: {0}/{1} passed".format(sum(R), len(R)))
    sys.stdout.flush()
    os._exit(0 if all(R) else 1)


def shelf_text(proc, buttons, separators=0, images=None, commands=None):
    """마야가 쓰는 모양의 셸프 파일 (계획서 13-2)."""
    images = images or []
    commands = commands or []
    out = ["global proc {0} () {{".format(proc), "    global string $gBuffStr;", ""]
    for i in range(buttons):
        img = images[i] if i < len(images) else "commandButton.png"
        cmd = commands[i] if i < len(commands) else 'print(\\"b{0}\\")'.format(i)
        out += ["    shelfButton",
                "        -enableCommandRepeat 1",
                '        -label "b{0}" '.format(i),
                '        -imageOverlayLabel "B{0}" '.format(i),
                '        -image "{0}" '.format(img),
                '        -image1 "{0}" '.format(img),
                '        -command "{0}" '.format(cmd),
                '        -sourceType "python" ',
                "    ;"]
    for i in range(separators):
        out += ["    separator", "        -enable 1", "        -style \"shelf\" ", "    ;"]
    out.append("}")
    return "\n".join(out) + "\n"
