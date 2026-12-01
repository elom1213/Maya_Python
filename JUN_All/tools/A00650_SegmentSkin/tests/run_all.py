# -*- coding: utf-8 -*-
# A00650 시험 전체 실행 - test_*.py 를 하나씩 mayapy 서브프로세스로 돌리고 요약한다 (계획서 '재개 방법' 4)
#   "C:\Program Files\Autodesk\Maya2024\bin\mayapy.exe" -u run_all.py [이름 일부 ...]
# 인자를 주면 파일 이름에 그 글자가 든 시험만. 스파이크(spike_*)와 벤치(bench_*)는 돌리지 않는다.
import glob
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def main(filters):
    files = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    if filters:
        files = [f for f in files if any(x in os.path.basename(f) for x in filters)]
    total_pass = total = 0
    failed = []
    for path in files:
        name = os.path.basename(path)
        t = time.time()
        proc = subprocess.run([sys.executable, "-u", path], cwd=HERE, capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
        out = proc.stdout + proc.stderr
        m = re.findall(r"RESULT: (\d+)/(\d+) passed", out)
        if m:
            p, n = int(m[-1][0]), int(m[-1][1])
        else:
            p, n = 0, 1
        total_pass += p
        total += n
        ok = proc.returncode == 0 and m and p == n
        print("{0:<34} {1:>4}/{2:<4} {3:5.1f}s  {4}".format(name, p, n, time.time() - t, "OK" if ok else "FAIL"))
        if not ok:
            failed.append(name)
            for line in out.splitlines():
                if line.startswith("FAIL") or "Error" in line or "Traceback" in line:
                    print("    " + line)
    print("\nALL: {0}/{1} passed{2}".format(total_pass, total, ("  | failed: " + ", ".join(failed)) if failed else ""))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
