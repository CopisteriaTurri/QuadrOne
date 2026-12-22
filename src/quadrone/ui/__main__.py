"""Finestra Q30; stato documento separato dalla navigazione."""

import argparse
import os
from dataclasses import replace
from pathlib import Path

from PIL.ImageQt import ImageQt
from PySide6.QtCore import QPointF, QRectF, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDockWidget,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSpinBox,
    QTabBar,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from quadrone.core import Canvas, Preset, Recipe, Source
from quadrone.core.geometry import geometry
from quadrone.core.quality import quality
from quadrone.core.transform import fill, to_sheet
from quadrone.imaging import ImageReadError, open_image


class Preview(QWidget):
    moved = Signal(float, float)
    mode = 0
    document = None
    pixmap = None

    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.guides_visible = True
        self.zoom = 1.0
        self.pan = QPointF()
        self.space = False
        self.drag = None

    def fit_view(self):
        self.zoom = 1.0
        self.pan = QPointF()
        self.update()

    def zoom_at(self, position, factor):
        if self.document is None:
            return
        previous = self.zoom
        self.zoom = max(0.1, min(20.0, previous * factor))
        center = QPointF(self.rect().center())
        self.pan = (
            position - center - (position - center - self.pan) * (self.zoom / previous)
        )
        self.update()

    def wheelEvent(self, event):
        self.zoom_at(event.position(), 1.2 ** (event.angleDelta().y() / 120))
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Space:
            self.space = True
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            event.accept()
        else:
            super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self.space = False
            self.drag = None
            self.unsetCursor()
        else:
            super().keyReleaseEvent(event)

    def focusOutEvent(self, event):
        self.space = False
        self.drag = None
        self.unsetCursor()
        super().focusOutEvent(event)

    def mousePressEvent(self, event):
        if self.document is not None and event.button() == Qt.MouseButton.LeftButton:
            self.drag = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag is not None:
            delta = event.position() - self.drag
            if self.space:
                self.pan += delta
            elif self.pixmap is not None:
                factor = self.sheet_scale() * self.zoom
                self.moved.emit(delta.x() / factor, delta.y() / factor)
            self.drag = event.position()
            self.update()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.drag = None
        self.setCursor(
            Qt.CursorShape.OpenHandCursor if self.space else Qt.CursorShape.ArrowCursor
        )
        super().mouseReleaseEvent(event)

    def sheet_scale(self):
        canvas = self.document.canvas
        return min(
            self.width() / (canvas.width_mm + 80),
            self.height() / (canvas.height_mm + 80),
        )

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#181a1d"))
        if self.document is None:
            painter.setPen(QColor("#f2f3f5"))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "Nessun documento\nApri o trascina una immagine JPEG, PNG o TIFF",
            )
            painter.end()
            return
        center = QPointF(self.rect().center())
        painter.translate(center + self.pan)
        painter.scale(self.zoom, self.zoom)
        painter.translate(-center)
        if self.pixmap is not None:
            front = geometry(self.document.canvas, self.document.sides).front
            factor = self.sheet_scale()
            painter.translate(self.width() / 2, self.height() / 2)
            painter.scale(factor, factor)
            painter.translate(-(front.x0 + front.x1) / 2, -(front.y0 + front.y1) / 2)
            painter.save()
            transform = self.document.transform
            painter.translate(transform.x_mm, transform.y_mm)
            painter.rotate(transform.rotation_deg)
            painter.scale(transform.scale_mm_per_px, transform.scale_mm_per_px)
            painter.drawPixmap(0, 0, self.pixmap)
            painter.restore()
            if self.guides_visible:
                guides = geometry(self.document.canvas, self.document.sides)
                for rect, color in (
                    (guides.graphic, "#dda06b"),
                    (guides.sides, "#f2f3f5"),
                    (guides.front, "#67d6ce"),
                    (guides.safety, "#ffcf66"),
                ):
                    pen = QPen(QColor(color))
                    pen.setCosmetic(True)
                    painter.setPen(pen)
                    if rect is not None:
                        painter.drawRect(
                            QRectF(rect.x0, rect.y0, rect.width, rect.height)
                        )
                for part in (1, 2):
                    x = front.x0 + front.width * part / 3
                    y = front.y0 + front.height * part / 3
                    painter.drawLine(QPointF(x, front.y0), QPointF(x, front.y1))
                    painter.drawLine(QPointF(front.x0, y), QPointF(front.x1, y))
            painter.end()
            return
        area = self.rect().adjusted(65, 50, -65, -50)
        width = min(area.width(), int(area.height() * 0.72))
        area.setLeft((self.width() - width) // 2)
        area.setWidth(width)
        if self.mode == 2:
            painter.fillRect(area, QColor("#f2f3f5"))
            area.adjust(18, 18, -18, -18)
        painter.fillRect(area, QColor("#466e79"))
        painter.setBrush(QColor("#dda06b"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(area.center(), width // 4, width // 4)
        painter.setPen(QColor("#181a1d"))
        painter.drawText(
            area, Qt.AlignmentFlag.AlignCenter, "STUDIO 01\nCampione sintetico"
        )
        if self.mode == 0:
            painter.setPen(QColor("#67d6ce"))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(area.adjusted(20, 20, -20, -20))
        if self.mode == 2:
            painter.setPen(QColor("#181a1d"))
            for x in (area.left(), area.right()):
                for y in (area.top(), area.bottom()):
                    painter.drawLine(x - 12, y, x + 12, y)
                    painter.drawLine(x, y - 12, x, y + 12)
        painter.end()


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QuadrOne · Studio di stampa")
        self.document = None
        self.setAcceptDrops(True)
        self.resize(1200, 800)
        self.setMinimumSize(900, 600)
        toolbar = QToolBar("Progetto")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        toolbar.addWidget(QLabel("  QUADRONE    /    Documento     "))
        for name in ("Apri", "Salva progetto", "Annulla", "Ripristina", "Esporta TIFF"):
            button = QPushButton(name)
            button.setEnabled(name == "Apri")
            if name == "Apri":
                button.clicked.connect(self.choose_image)
                button.setShortcut("Ctrl+O")
            button.setToolTip(
                "Apri una immagine"
                if name == "Apri"
                else "Funzione prevista nelle milestone successive"
            )
            toolbar.addWidget(button)
        guides = toolbar.addAction("Guide")
        guides.setToolTip("Griglia, sicurezza, fianchi e risvolto")
        self.addAction(guides)
        guides.setShortcut("Ctrl+G")
        guides.setCheckable(True)
        guides.setChecked(True)
        guides.toggled.connect(self.toggle_guides)
        center = QWidget()
        layout = QVBoxLayout(center)
        self.tabs = QTabBar()
        for name in ("Ritaglio", "Fronte", "Stampa"):
            self.tabs.addTab(name)
        layout.addWidget(self.tabs)
        self.preview = Preview()
        self.preview.moved.connect(self.move_photo)
        layout.addWidget(self.preview, 1)
        fit = QPushButton("Adatta vista")
        fit.clicked.connect(self.preview.fit_view)
        layout.addWidget(fit)
        layout.addWidget(
            QLabel(
                "Anteprima sorgente · Ritaglio e simulazione stampa "
                "nelle issue successive"
            )
        )
        self.setCentralWidget(center)
        self.tabs.currentChanged.connect(self.change_mode)
        self.docks = []
        self.document_controls = []
        for title, side in (
            ("Strumenti", Qt.DockWidgetArea.LeftDockWidgetArea),
            ("Impostazioni", Qt.DockWidgetArea.RightDockWidgetArea),
        ):
            dock = QDockWidget(title, self)
            dock.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetClosable)
            content = QWidget()
            form = QFormLayout(content)
            if title == "Strumenti":
                self.photo_zoom = QDoubleSpinBox()
                self.photo_zoom.setRange(1, 20)
                self.photo_zoom.setSingleStep(0.1)
                self.photo_zoom.setPrefix("× ")
                self.rotation = QDoubleSpinBox()
                self.rotation.setRange(-180, 180)
                self.rotation.setSuffix(" °")
                self.rotation.setSingleStep(1)
                self.reset_crop = QPushButton("Reset ritaglio")
                self.reset_crop.clicked.connect(self.reset_photo)
                self.photo_zoom.valueChanged.connect(self.edit_photo)
                self.rotation.valueChanged.connect(self.edit_photo)
                form.addRow("Scala foto", self.photo_zoom)
                form.addRow("Rotazione", self.rotation)
                form.addRow(self.reset_crop)

                for name in (
                    "Foto / ritaglio",
                    "Navigazione vista",
                    "Ruota",
                    "Contagocce",
                ):
                    button = QPushButton(name)
                    button.setCheckable(True)
                    button.setEnabled(False)
                    form.addRow(button)
                form.addRow(QLabel("Spazio + trascina: vista\nStrumenti dimostrativi"))
            else:
                self.presets = QComboBox()
                self.presets.addItem("Personalizzato", None)
                for preset in Preset:
                    self.presets.addItem(
                        preset.value.replace("x", " × ") + " cm", preset
                    )
                self.presets.currentIndexChanged.connect(self.select_format)
                self.width_mm = QSpinBox()
                self.height_mm = QSpinBox()
                self.pending_format = {}
                for control in (self.width_mm, self.height_mm):
                    control.setRange(1, 100000)
                    control.setSuffix(" mm")
                    control.setKeyboardTracking(False)
                    control.lineEdit().textEdited.connect(
                        lambda text, axis=control: self.format_typed(axis, text)
                    )
                    control.editingFinished.connect(
                        lambda axis=control: self.confirm_format(axis)
                    )
                    control.valueChanged.connect(
                        lambda value, axis=control: self.edit_format(axis, value)
                    )
                self.swap_format = QPushButton("Inverti lati")
                self.swap_format.clicked.connect(self.invert_format)
                self.format_controls = [
                    self.presets,
                    self.width_mm,
                    self.height_mm,
                    self.swap_format,
                ]
                form.addRow("Formato", self.presets)
                form.addRow("Larghezza", self.width_mm)
                form.addRow("Altezza", self.height_mm)
                form.addRow(self.swap_format)
                for name, value, suffix in (("Spessore", 20, " mm"),):
                    control = QSpinBox()
                    control.setRange(1, 2000)
                    control.setValue(value)
                    control.setSuffix(suffix)
                    control.setEnabled(False)
                    self.document_controls.append(control)
                    form.addRow(name, control)
                for name, values in (
                    ("Bordi", ["Specchio", "Tinta"]),
                    ("Qualità", ["Lanczos"]),
                    ("Colore", ["RGB", "Grigio"]),
                    ("Crocini", ["Automatico", "Nero", "Bianco"]),
                ):
                    control = QComboBox()
                    control.addItems(values)
                    control.setEnabled(False)
                    self.document_controls.append(control)
                    form.addRow(name, control)
                form.addRow(QLabel("Valori dimostrativi\nAnteprima non produttiva"))
            dock.setWidget(content)
            self.addDockWidget(side, dock)
            self.docks.append(dock)
            action = dock.toggleViewAction()
            action.setShortcut("Ctrl+1" if len(self.docks) == 1 else "Ctrl+2")
            toolbar.addAction(action)
        self.set_document(None)
        self.setStyleSheet("""
            QWidget { background: #25282d; color: #f2f3f5; font-size: 13px; }
            QMainWindow { background: #181a1d; }
            QPushButton, QComboBox, QSpinBox, QTabBar::tab {
                padding: 9px; border: 1px solid #59616b; border-radius: 4px; }
            QTabBar::tab:selected, QPushButton:checked { color: #67d6ce; }
            QWidget:focus { border: 2px solid #67d6ce; }
            QPushButton:disabled { color: #9299a3; }
            QToolBar { spacing: 6px; padding: 8px; }
            QDockWidget { padding: 8px; }
        """)

    def reset_photo(self):
        for control in (self.photo_zoom, self.rotation):
            blocker = QSignalBlocker(control)
            control.setValue(1 if control is self.photo_zoom else 0)
            del blocker
        if self.document is not None:
            front = geometry(self.document.canvas, self.document.sides).front
            self.document = replace(
                self.document, transform=fill(self.document.source, front)
            )
            self.preview.document = self.document
            self.update_status()

    def move_photo(self, dx, dy):
        if self.document is None:
            return
        doc = self.document
        old = doc.transform
        front = geometry(doc.canvas, doc.sides).front
        minimum = fill(doc.source, front, rotation_deg=old.rotation_deg)
        cx, cy = to_sheet(old, doc.source.width_px / 2, doc.source.height_px / 2)
        bounded = fill(
            doc.source,
            front,
            rotation_deg=old.rotation_deg,
            zoom=max(1, old.scale_mm_per_px / minimum.scale_mm_per_px),
            offset_x_mm=cx - (front.x0 + front.x1) / 2 + dx,
            offset_y_mm=cy - (front.y0 + front.y1) / 2 + dy,
        )
        bx, by = to_sheet(bounded, doc.source.width_px / 2, doc.source.height_px / 2)
        self.document = replace(
            doc,
            transform=replace(old, x_mm=old.x_mm + bx - cx, y_mm=old.y_mm + by - cy),
        )
        self.preview.document = self.document
        self.update_status()

    def edit_photo(self, value=None, *, dx=0, dy=0):
        if self.document is None:
            return
        doc = self.document
        front = geometry(doc.canvas, doc.sides).front
        cx, cy = to_sheet(
            doc.transform, doc.source.width_px / 2, doc.source.height_px / 2
        )
        old = doc.transform
        minimum = fill(doc.source, front, rotation_deg=old.rotation_deg)
        zoom = old.scale_mm_per_px / minimum.scale_mm_per_px
        angle = old.rotation_deg
        if self.sender() is self.photo_zoom:
            zoom = self.photo_zoom.value()
        elif self.sender() is self.rotation:
            angle = self.rotation.value()
        transform = fill(
            doc.source,
            front,
            rotation_deg=angle,
            zoom=max(1, zoom),
            offset_x_mm=cx - (front.x0 + front.x1) / 2 + dx,
            offset_y_mm=cy - (front.y0 + front.y1) / 2 + dy,
        )
        if zoom < 1:
            x, y = to_sheet(
                transform, doc.source.width_px / 2, doc.source.height_px / 2
            )
            transform = replace(
                transform,
                scale_mm_per_px=transform.scale_mm_per_px * zoom,
                x_mm=x + (transform.x_mm - x) * zoom,
                y_mm=y + (transform.y_mm - y) * zoom,
            )
        self.document = replace(doc, transform=transform)
        self.preview.document = self.document
        self.update_status()

    def sync_format(self):
        for control in self.format_controls:
            control.setEnabled(self.document is not None)
        if self.document is None:
            return
        canvas = self.document.canvas
        blockers = [QSignalBlocker(c) for c in self.format_controls]
        self.width_mm.setValue(round(canvas.width_mm))
        self.height_mm.setValue(round(canvas.height_mm))
        selected = 0
        for index, preset in enumerate(Preset, 1):
            target = Canvas.from_preset(preset)
            if sorted((canvas.width_mm, canvas.height_mm)) == sorted(
                (target.width_mm, target.height_mm)
            ):
                selected = index
        self.presets.setCurrentIndex(selected)
        del blockers

    def apply_format(self, canvas):
        if self.document is None:
            return
        self.document = replace(self.document, canvas=canvas)
        self.preview.document = self.document
        self.sync_format()
        minimum = fill(
            self.document.source,
            geometry(canvas, self.document.sides).front,
            rotation_deg=self.document.transform.rotation_deg,
        )
        blocker = QSignalBlocker(self.photo_zoom)
        self.photo_zoom.setValue(
            self.document.transform.scale_mm_per_px / minimum.scale_mm_per_px
        )
        del blocker
        self.update_status()
        self.preview.update()

    def select_format(self, index):
        preset = self.presets.itemData(index)
        if preset is not None:
            self.apply_format(Canvas.from_preset(preset))

    def format_typed(self, control, text):
        # Ricordare l'input esplicito anche se coincide con il valore mostrato.
        try:
            value = int(text.removesuffix(control.suffix()).strip())
        except ValueError:
            value = 0
        self.pending_format[control] = (
            value if control.minimum() <= value <= control.maximum() else None
        )

    def confirm_format(self, control):
        value = self.pending_format.pop(control, None)
        if value is not None:
            self.edit_format(control, value)

    def edit_format(self, control, value):
        if self.document is None:
            return
        canvas = self.document.canvas
        self.apply_format(
            replace(
                canvas,
                **{"width_mm" if control is self.width_mm else "height_mm": value},
            )
        )

    def invert_format(self):
        if self.document is not None:
            canvas = self.document.canvas
            self.apply_format(Canvas(canvas.height_mm, canvas.width_mm))

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Apri immagine", "", "Immagini (*.jpg *.jpeg *.png *.tif *.tiff)"
        )
        if path:
            self.open_source(path)

    def open_source(self, path):
        """Pubblica il nuovo documento soltanto dopo decodifica e anteprima."""
        self.statusBar().showMessage("Apertura immagine…")
        try:
            opened = open_image(path, working_srgb=True)
            try:
                width, height = opened.image.size
                pixmap = QPixmap.fromImage(ImageQt(opened.image))
                if pixmap.isNull():
                    raise ValueError("Anteprima non disponibile")
                document = Recipe(Source(str(path), width, height), Canvas(400, 600))
                warnings = opened.warnings
            finally:
                opened.image.close()
        except (ImageReadError, OSError, ValueError):
            self.statusBar().showMessage(
                "Impossibile aprire l'immagine: file non leggibile o non supportato. "
                "Il documento precedente è conservato."
            )
            return False
        document = replace(
            document,
            transform=fill(
                document.source, geometry(document.canvas, document.sides).front
            ),
        )
        self.set_document(document)
        self.preview.pixmap = pixmap
        self.preview.update()
        if warnings:
            self.statusBar().showMessage(
                self.statusBar().currentMessage() + " | " + "; ".join(warnings)
            )
        return True

    @staticmethod
    def drop_path(mime):
        urls = mime.urls()
        if len(urls) != 1 or not urls[0].isLocalFile() or urls[0].host():
            return None
        path = urls[0].toLocalFile()
        if path.replace("\\", "/").startswith("//"):
            return None
        return path

    def dragEnterEvent(self, event):
        event.ignore()
        if event.possibleActions() & Qt.DropAction.CopyAction and self.drop_path(
            event.mimeData()
        ):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()

    def dropEvent(self, event):
        event.ignore()
        if not (event.possibleActions() & Qt.DropAction.CopyAction):
            return
        path = self.drop_path(event.mimeData())
        if path and self.open_source(path):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()

    def set_document(self, document: Recipe | None):
        """Riceve una revisione immutabile; nessun I/O o modifica implicita."""
        self.document = document
        self.sync_format()
        self.preview.document = document
        self.preview.pixmap = None
        for control in (self.photo_zoom, self.rotation, self.reset_crop):
            control.setEnabled(document is not None)
        if document is not None:
            front = geometry(document.canvas, document.sides).front
            minimum = fill(
                document.source, front, rotation_deg=document.transform.rotation_deg
            )
            for control, value in (
                (
                    self.photo_zoom,
                    document.transform.scale_mm_per_px / minimum.scale_mm_per_px,
                ),
                (self.rotation, document.transform.rotation_deg),
            ):
                blocker = QSignalBlocker(control)
                control.setValue(value)
                del blocker
        self.preview.fit_view()
        self.tabs.setEnabled(True)
        self.pending_format.clear()
        self.update_status()
        self.preview.update()

    def toggle_guides(self, visible):
        self.preview.guides_visible = visible
        self.preview.update()

    def update_status(self):
        message = "Nessun documento"
        if self.document is not None:
            document = self.document
            source, canvas = document.source, document.canvas
            metrics = quality(document.transform)
            message = (
                f"{source.width_px} × {source.height_px} px | "
                f"{canvas.width_mm:g} × {canvas.height_mm:g} mm | "
                f"{metrics.effective_ppi:.1f} PPI effettivi | "
                f"× {metrics.enlargement:.2f} ingrandimento | "
                f"{document.output.color.value} · 300 PPI uscita"
            )
        self.statusBar().showMessage(message)
        self.preview.update()

    def change_mode(self, index):
        self.preview.mode = index
        self.preview.update()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--qa", type=Path, help="Verifica interazioni e salva schermate"
    )
    args = parser.parse_args()
    app = QApplication([])
    window = Window()
    window.show()
    if args.qa:
        from PySide6.QtTest import QTest

        args.qa.mkdir(parents=True, exist_ok=True)
        QTest.qWait(150)
        if window.document is not None:
            raise RuntimeError("QA fallita: window.document is None")
        if not (window.tabs.isEnabled()):
            raise RuntimeError("QA fallita: window.tabs.isEnabled()")
        if not (all(not c.isEnabled() for c in window.document_controls)):
            raise RuntimeError(
                "QA fallita: all(not c.isEnabled() for c in window.document_controls)"
            )
        from PySide6.QtCore import QPointF

        from quadrone.core import Canvas, Recipe, Source

        window.set_document(Recipe(Source("sintetico", 4000, 6000), Canvas(400, 600)))
        original = window.document
        window.toggle_guides(False)
        if window.document != original or window.preview.guides_visible:
            raise RuntimeError("QA: guide separate dalla ricetta")
        window.toggle_guides(True)
        window.photo_zoom.setValue(2)
        expected = quality(window.document.transform)
        if (
            f"{expected.effective_ppi:.1f} PPI effettivi"
            not in window.statusBar().currentMessage()
        ):
            raise RuntimeError("QA: qualità aggiornata durante il gesto")
        if (
            f"× {expected.enlargement:.2f} ingrandimento"
            not in window.statusBar().currentMessage()
        ):
            raise RuntimeError("QA: fattore aggiornato durante gesto")
        window.reset_photo()
        reset_metrics = quality(window.document.transform)
        reset_status = window.statusBar().currentMessage()
        if reset_metrics == expected or any(
            value not in reset_status
            for value in (
                f"{reset_metrics.effective_ppi:.1f} PPI effettivi",
                f"× {reset_metrics.enlargement:.2f} ingrandimento",
            )
        ):
            raise RuntimeError("QA: reset aggiorna entrambe le metriche")
        status = window.statusBar().currentMessage()
        window.preview.zoom_at(QPointF(100, 100), 1.2)
        if status != window.statusBar().currentMessage():
            raise RuntimeError("QA: navigazione indipendente dalla qualità")
        window.preview.fit_view()
        for index, name in enumerate(("ritaglio", "fronte", "stampa")):
            QTest.mouseClick(
                window.tabs,
                Qt.MouseButton.LeftButton,
                pos=window.tabs.tabRect(index).center(),
            )
            if not (window.preview.mode == index):
                raise RuntimeError("QA fallita: window.preview.mode == index")
            window.tabs.setFocus()
            if not (window.tabs.hasFocus()):
                raise RuntimeError("QA fallita: window.tabs.hasFocus()")
            QTest.qWait(50)
            if not (window.grab().save(str(args.qa / f"{name}.png"))):
                raise RuntimeError(
                    'QA fallita: window.grab().save(str(args.qa / f"{name}.png"))'
                )
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from PIL import Image
        from PySide6.QtCore import QMimeData, QPointF, QUrl
        from PySide6.QtGui import QDragEnterEvent, QDropEvent

        with TemporaryDirectory() as temporary:
            sample = Path(temporary) / "campione.jpg"
            image = Image.new("RGB", (120, 80), "#dda06b")
            image.paste("#466e79", (0, 0, 60, 40))
            exif = Image.Exif()
            exif[274] = 6
            image.save(sample, exif=exif)
            with patch.object(
                QFileDialog, "getOpenFileName", return_value=(str(sample), "")
            ):
                window.choose_image()
            if not (window.document.source.width_px == 80):
                raise RuntimeError("QA Q31 fallita")
            if not (window.document.source.height_px == 120):
                raise RuntimeError("QA Q31 fallita")
            if not (window.preview.pixmap.size().width() == 80):
                raise RuntimeError("QA Q31 fallita")
            # La navigazione modifica soltanto coordinate locali alla vista.
            from PySide6.QtCore import QPoint

            original = window.document
            anchor = QPointF(35, 45)
            center = QPointF(window.preview.rect().center())
            window.preview.zoom_at(anchor, 2)
            mapped = center + window.preview.pan + (anchor - center) * 2
            if (mapped - anchor).manhattanLength() > 0.001:
                raise RuntimeError("QA Q32: ancoraggio cursore")
            window.preview.setFocus()
            QTest.keyPress(window.preview, Qt.Key.Key_Space)
            QTest.mousePress(
                window.preview, Qt.MouseButton.LeftButton, pos=QPoint(40, 40)
            )
            QTest.mouseMove(window.preview, QPoint(70, 60))
            QTest.mouseRelease(
                window.preview, Qt.MouseButton.LeftButton, pos=QPoint(70, 60)
            )
            QTest.keyRelease(window.preview, Qt.Key.Key_Space)
            if window.preview.pan == anchor - center - (anchor - center) * 2:
                raise RuntimeError("QA Q32: pan")
            window.grab().save(str(args.qa / "navigata.png"))
            window.preview.fit_view()
            if window.preview.zoom != 1 or not window.preview.pan.isNull():
                raise RuntimeError("QA Q32: Adatta")
            if (
                window.document is not original
                or window.preview.document is not original
            ):
                raise RuntimeError("QA Q32: ricetta alterata")
            document = window.document
            pixmap = window.preview.pixmap
            broken = Path(temporary) / "corrotto.jpg"
            broken.write_bytes(b"non immagine")
            if not (not window.open_source(broken)):
                raise RuntimeError("QA Q31 fallita")
            if window.document is not document:
                raise RuntimeError("QA Q31 fallita")
            if window.preview.pixmap is not pixmap:
                raise RuntimeError("QA Q31 fallita")
            with patch.object(QFileDialog, "getOpenFileName", return_value=("", "")):
                window.choose_image()
            if window.document is not document:
                raise RuntimeError("QA Q31 fallita")
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(str(sample))])
            drag = QDragEnterEvent(
                window.rect().center(),
                Qt.DropAction.CopyAction,
                mime,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            QApplication.sendEvent(window, drag)
            if not (drag.isAccepted()):
                raise RuntimeError("QA Q31 fallita")
            drop = QDropEvent(
                QPointF(window.rect().center()),
                Qt.DropAction.CopyAction,
                mime,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            QApplication.sendEvent(window, drop)
            if not (drop.isAccepted()):
                raise RuntimeError("QA Q31 fallita")
            if not (window.document is not document):
                raise RuntimeError("QA Q31 fallita")
            QTest.qWait(50)
            if not (window.grab().save(str(args.qa / "aperta.png"))):
                raise RuntimeError("QA Q31 fallita")
            mime.setUrls([QUrl("https://example.invalid/campione.jpg")])
            if window.drop_path(mime) is not None:
                raise RuntimeError("QA Q31 fallita")
            mime.setUrls([QUrl.fromLocalFile(str(sample))] * 2)
            if window.drop_path(mime) is not None:
                raise RuntimeError("QA Q31 fallita")
        # Una proposta Move non deve mai autorizzare la rimozione dell'originale.
        for actions, accepted in (
            (Qt.DropAction.CopyAction | Qt.DropAction.MoveAction, True),
            (Qt.DropAction.MoveAction, False),
        ):
            mime.setUrls([QUrl.fromLocalFile("/campione-sintetico.png")])
            drag = QDragEnterEvent(
                window.rect().center(),
                actions,
                mime,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            drop = QDropEvent(
                QPointF(window.rect().center()),
                actions,
                mime,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            for event, handler in (
                (drag, window.dragEnterEvent),
                (drop, window.dropEvent),
            ):
                event.setDropAction(Qt.DropAction.MoveAction)
                with patch.object(window, "open_source", return_value=True) as reader:
                    handler(event)
                    if event.isAccepted() != accepted:
                        raise RuntimeError("QA: negoziazione azione drop")
                    if accepted and event.dropAction() != Qt.DropAction.CopyAction:
                        raise RuntimeError("QA: drop deve essere CopyAction")
                    if not accepted and reader.called:
                        raise RuntimeError("QA: Move senza Copy non deve leggere")
        for url in (
            QUrl("file://server.example.invalid/share/sample.png"),
            QUrl.fromLocalFile("//server.example.invalid/share/sample.png"),
            QUrl.fromLocalFile(r"\\server.example.invalid\share\sample.png"),
        ):
            mime.setUrls([url])
            drop = QDropEvent(
                QPointF(window.rect().center()),
                Qt.DropAction.CopyAction,
                mime,
                Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier,
            )
            with patch.object(window, "open_source") as reader:
                window.dropEvent(drop)
                if drop.isAccepted() or reader.called:
                    raise RuntimeError(
                        "QA: URL host/UNC deve essere rifiutato prima di I/O"
                    )
        for dock in window.docks:
            dock.toggleViewAction().trigger()
            if not (dock.isHidden()):
                raise RuntimeError("QA fallita: dock.isHidden()")
            dock.toggleViewAction().trigger()
            if not (not dock.isHidden()):
                raise RuntimeError("QA fallita: not dock.isHidden()")
        window.tabs.setFocus()
        window.tabs.setCurrentIndex(0)
        before = window.tabs.currentIndex()
        QTest.keyClick(window.tabs, Qt.Key.Key_Right)
        if not (app.focusWidget() is not None):
            raise RuntimeError("QA fallita: app.focusWidget() is not None")
        if not (window.tabs.currentIndex() != before):
            raise RuntimeError("QA fallita: window.tabs.currentIndex() != before")
        window.resize(900, 600)
        QTest.qWait(50)
        if not (window.centralWidget().width() > 200):
            raise RuntimeError("QA fallita: window.centralWidget().width() > 200")
        if not (window.grab().save(str(args.qa / "ridotta.png"))):
            raise RuntimeError(
                'QA fallita: window.grab().save(str(args.qa / "ridotta.png"))'
            )
        window.set_document(None)
        if not ("Nessun documento" == window.statusBar().currentMessage()):
            raise RuntimeError(
                'QA fallita: "Nessun documento" == window.statusBar().currentMessage()'
            )
        if not (window.grab().save(str(args.qa / "vuota.png"))):
            raise RuntimeError(
                'QA fallita: window.grab().save(str(args.qa / "vuota.png"))'
            )
        if not (window.close()):
            raise RuntimeError("QA fallita: window.close()")
        print(
            f"PASS: viste, pannelli, focus; scala {os.getenv('QT_SCALE_FACTOR', '1')}"
        )
    else:
        app.exec()


if __name__ == "__main__":
    main()
