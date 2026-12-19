"""Prototipo Q05 con dati esclusivamente sintetici."""

import argparse
import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDockWidget,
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


class Preview(QWidget):
    mode = 0

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#181a1d"))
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
        self.setWindowTitle("QuadrOne · Studio di stampa / Prototipo Q05")
        self.resize(1200, 800)
        toolbar = QToolBar("Progetto")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        toolbar.addWidget(QLabel("  QUADRONE    /    Studio 01     "))
        for name in ("Apri", "Salva progetto", "Annulla", "Ripristina", "Esporta TIFF"):
            button = QPushButton(name)
            button.setEnabled(False)
            button.setToolTip("Funzione prevista nelle milestone successive")
            toolbar.addWidget(button)
        center = QWidget()
        layout = QVBoxLayout(center)
        self.tabs = QTabBar()
        for name in ("Ritaglio", "Fronte", "Stampa"):
            self.tabs.addTab(name)
        layout.addWidget(self.tabs)
        self.preview = Preview()
        layout.addWidget(self.preview, 1)
        layout.addWidget(
            QLabel("DEMO SINTETICA  ·  Nessun file o dispositivo collegato")
        )
        self.setCentralWidget(center)
        self.tabs.currentChanged.connect(self.change_mode)
        self.docks = []
        for title, side in (
            ("Strumenti", Qt.DockWidgetArea.LeftDockWidgetArea),
            ("Impostazioni", Qt.DockWidgetArea.RightDockWidgetArea),
        ):
            dock = QDockWidget(title, self)
            dock.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetClosable)
            content = QWidget()
            form = QFormLayout(content)
            if title == "Strumenti":
                for name in (
                    "Foto / ritaglio",
                    "Navigazione vista",
                    "Ruota",
                    "Contagocce",
                ):
                    button = QPushButton(name)
                    button.setCheckable(True)
                    form.addRow(button)
                form.addRow(QLabel("Spazio + trascina: vista\nStrumenti dimostrativi"))
            else:
                for name, value, suffix in (
                    ("Larghezza", 400, " mm"),
                    ("Altezza", 600, " mm"),
                    ("Spessore", 20, " mm"),
                    ("Zoom vista", 75, " %"),
                ):
                    control = QSpinBox()
                    control.setRange(1, 2000)
                    control.setValue(value)
                    control.setSuffix(suffix)
                    form.addRow(name, control)
                for name, values in (
                    ("Bordi", ["Specchio", "Tinta"]),
                    ("Qualità", ["Lanczos"]),
                    ("Colore", ["RGB", "Grigio"]),
                    ("Crocini", ["Automatico", "Nero", "Bianco"]),
                ):
                    control = QComboBox()
                    control.addItems(values)
                    form.addRow(name, control)
                form.addRow(QLabel("Valori dimostrativi\nAnteprima non produttiva"))
            dock.setWidget(content)
            self.addDockWidget(side, dock)
            self.docks.append(dock)
            toolbar.addAction(dock.toggleViewAction())
        self.statusBar().showMessage(
            "4000 × 6000 px  •  254 PPI  •  1,18×  |  400 × 600 mm  •  RGB"
        )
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
        for index, name in enumerate(("ritaglio", "fronte", "stampa")):
            QTest.mouseClick(
                window.tabs,
                Qt.MouseButton.LeftButton,
                pos=window.tabs.tabRect(index).center(),
            )
            assert window.preview.mode == index
            window.tabs.setFocus()
            assert window.tabs.hasFocus()
            QTest.qWait(50)
            assert window.grab().save(str(args.qa / f"{name}.png"))
        for dock in window.docks:
            dock.toggleViewAction().trigger()
            assert dock.isHidden()
            dock.toggleViewAction().trigger()
            assert not dock.isHidden()
        window.tabs.setFocus()
        before = app.focusWidget()
        QTest.keyClick(window.tabs, Qt.Key.Key_Tab)
        assert app.focusWidget() is not None
        assert app.focusWidget() is not before
        print(
            f"PASS: viste, pannelli, focus; scala {os.getenv('QT_SCALE_FACTOR', '1')}"
        )
        window.close()
    else:
        app.exec()


if __name__ == "__main__":
    main()
