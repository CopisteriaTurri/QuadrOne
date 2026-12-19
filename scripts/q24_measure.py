import json
import os
import subprocess
import sys
import time
from pathlib import Path


def rss(pid):
    d = Path("/proc") / str(pid)
    try:
        n = int((d / "statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")
        kids = set()
        for f in (d / "task").glob("*/children"):
            try:
                kids.update(f.read_text().split())
            except OSError:
                pass
        return n + sum(map(rss, kids))
    except OSError:
        return 0


for w, h in [("480", "680"), ("1080", "1580")]:
    for mode in ["RGB", "BN"]:
        p = subprocess.Popen(
            [
                sys.executable,
                "scripts/q24_probe.py",
                "--mode",
                mode,
                "--mm",
                w,
                h,
                *sys.argv[1:],
            ],
            stdout=subprocess.PIPE,
        )
        peak = 0
        while p.poll() is None:
            peak = max(peak, rss(p.pid))
            time.sleep(0.01)
        if p.returncode:
            sys.exit(p.returncode)
        print(
            json.dumps(dict(json.load(p.stdout), tree_mib=round(peak / 2**20, 2))),
            flush=True,
        )
