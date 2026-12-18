"""Verifica il pacchetto installato senza dipendenze grafiche."""

import subprocess
import sys


def test_import_senza_qt(tmp_path):
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import quadrone; "
            "assert not any(n.startswith(('PySide6', 'PyQt')) for n in sys.modules)",
        ],
        cwd=tmp_path,
        check=True,
    )
