"""Esegui Black sui file Python preparati per il commit."""

import os
import subprocess
import sys
from pathlib import Path


def git(*args):
    return subprocess.check_output(["git", *args])


failed = False
for raw in git(
    "diff", "--cached", "--name-only", "--no-renames", "--diff-filter=AMT", "-z"
).split(b"\0"):
    if not raw.endswith((b".py", b".pyi")):
        continue
    name = os.fsdecode(raw)
    entry = git("ls-files", "-s", "-z", "--", ":(literal)" + name)
    if not entry.startswith(b"100"):
        continue
    data = git("cat-file", "blob", entry.split(b" ")[1])
    cmd = [sys.executable, "-m", "black", "--quiet", "--stdin-filename", name]
    result = subprocess.run([*cmd, "--check", "-"], input=data)
    if result.returncode == 0:
        continue
    failed = True
    path = Path(name)
    if (
        result.returncode == 1
        and not path.is_symlink()
        and path.is_file()
        and path.read_bytes() == data
    ):
        subprocess.run([*cmd[:3], "--", name], check=True)
        print(f"{name}: verifica il formato e ripeti git add.", file=sys.stderr)
    else:
        print(
            f"{name}: controlla Black sulla versione in indice. File lasciato intatto.",
            file=sys.stderr,
        )
sys.exit(int(failed))
