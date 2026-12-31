"""QA Q37 crocini: finestra reale con foto sintetica, scale 100% e 150%.

Avvio (dalla radice del worktree):

    QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1 \
        uv run --locked --group q03 python scripts/q37_qa.py docs/q37
    QT_QPA_PLATFORM=offscreen QT_SCALE_FACTOR=1.5 \
        uv run --locked --group q03 python scripts/q37_qa.py docs/q37

Guida i controlli veri della finestra (dialogo colore mockato), scorre il
pannello Impostazioni a fondo e verifica i pixel della tinta nelle
schermate. Nessun dispositivo, servizio esterno o file reale.
"""

import argparse
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QApplication, QColorDialog, QScrollArea

from quadrone.core import MarkMode
from quadrone.ui.__main__ import Window

INK = (170, 40, 90)


def fail(message):
    raise RuntimeError(f"QA Q37 fallita: {message}")


def ink_pixels(path):
    data = Image.open(path).convert("RGB").tobytes()
    return sum(
        1
        for i in range(0, len(data), 3)
        if all(abs(data[i + j] - INK[j]) < 10 for j in range(3))
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory per le schermate")
    args = parser.parse_args()
    scale = os.getenv("QT_SCALE_FACTOR", "1")
    args.output.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    window = Window()
    window.show()
    app.processEvents()

    with TemporaryDirectory() as temporary:
        sample = Path(temporary) / "campione.jpg"
        image = Image.new("RGB", (600, 800), "#1d3557")
        for y in range(800):
            for x in range(300, 600):
                image.putpixel((x, y), (240, 230, 200))
        image.save(sample)
        if not window.open_source(str(sample)):
            fail("apertura foto sintetica")
        app.processEvents()

        # Pannello Impostazioni (destra).scroll a fondo: controlli e avviso visi.
        scroll = window.docks[1].findChild(QScrollArea)
        scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())

        def shot(name):
            app.processEvents()
            path = args.output / f"{name}-{scale}.png"
            if not window.grab().save(str(path)):
                fail(f"salvataggio {path}")
            return path

        # Valori iniziali: automatici attivi, distanza 10 mm, spessore 0,5 pt.
        if not window.marks_enabled.isChecked():
            fail("crocini non attivi all'apertura")
        if window.document.marks.distance_mm != 10.0:
            fail("distanza iniziale non 10 mm")
        if window.document.marks.width_pt != 0.5:
            fail("spessore iniziale non 0,5 pt")
        shot("auto")

        # Controlli raggiungibili da tastiera.
        for control in (
            window.marks_enabled,
            window.marks_mode,
            window.marks_distance,
            window.marks_width,
        ):
            if not control.focusPolicy() & Qt.FocusPolicy.TabFocus:
                fail(f"focus Policy senza TabFocus: {control}")
            control.setFocus()
            app.processEvents()
            if not control.hasFocus():
                fail(f"controllo non raggiungibile: {control}")

        # Disattivazione e riattivazione mantenendo i valori.
        window.marks_distance.setValue(6)
        window.marks_enabled.setChecked(False)
        if window.document.output.marks:
            fail("output.marks non disattivato")
        if window.document.marks.distance_mm != 6.0:
            fail("valori non conservati dopo disattivazione")
        shot("disattivati")
        window.marks_enabled.setChecked(True)
        if not window.document.output.marks:
            fail("output.marks non riattivato")
        if window.document.marks.distance_mm != 6.0:
            fail("valori non conservati dopo riattivazione")

        # Contrasto automatico su fondo chiaro: nuova pixmap chiara (solo vista).
        window.preview.pixmap = QPixmap(600, 800)
        window.preview.pixmap.fill(QColor("#f2e9d8"))
        window.preview.update()
        shot("auto-fondo-chiaro")

        # Colore personalizzato tramite il controllo e dialogo mockato.
        window.marks_mode.setCurrentIndex(window.marks_mode.findData(MarkMode.CUSTOM))
        window.marks_width.setValue(2.0)
        with patch.object(QColorDialog, "getColor", return_value=QColor(*INK)):
            window.marks_color.click()
        if window.document.marks.mode != MarkMode.CUSTOM:
            fail("modo non Personalizzato dopo il dialogo")
        if window.document.marks.color != INK:
            fail("tinta non applicata")
        if window.preview.document is not window.document:
            fail("anteprima con documento non allineato")
        path = shot("personalizzati")
        if ink_pixels(path) == 0:
            fail("nessun pixel della tinta personalizzata nella schermata")

        # Geometria incompatibile segnalata nel pannello.
        window.marks_distance.setValue(100)
        if "incompatibile" not in window.marks_warning.text():
            fail("avviso geometria incompatibile mancante")
        shot("incompatibile")

    window.set_document(None)
    app.processEvents()
    if window.marks_enabled.isEnabled():
        fail("controlli attivi senza documento")
    window.close()
    print(f"PASS: crocini Q37; scala {scale}; schermate in {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
