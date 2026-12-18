"""Prova sintetica delle dipendenze native Q03, senza display né file reali."""

import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pyvips
import tifffile
from PIL import ImageCms, features
from PySide6 import QtCore
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine


def main():
    app = QGuiApplication([])
    engine = QQmlEngine()
    component = QQmlComponent(engine)
    component.setData(b"import QtQuick\nItem { width: 16; height: 16 }", QtCore.QUrl())
    item = component.create()
    if item is None:
        raise RuntimeError(component.errorString())
    assert item.property("width") == 16
    profile = ImageCms.createProfile("sRGB")
    transform = ImageCms.buildTransform(profile, profile, "RGB", "RGB")
    assert transform is not None
    pixels = np.arange(64 * 64 * 3, dtype=np.uint8).reshape(64, 64, 3)
    with tempfile.TemporaryDirectory() as directory:
        vips_path = Path(directory) / "vips.tif"
        blocks_path = Path(directory) / "blocks.tif"
        image = pyvips.Image.new_from_memory(pixels.tobytes(), 64, 64, 3, "uchar")
        image.tiffsave(str(vips_path), compression="deflate", tile=True)
        blocks = (
            pixels[y : y + 16, x : x + 16]
            for y in range(0, 64, 16)
            for x in range(0, 64, 16)
        )
        tifffile.imwrite(
            blocks_path,
            blocks,
            shape=pixels.shape,
            dtype=np.uint8,
            tile=(16, 16),
            photometric="rgb",
            compression="deflate",
        )
        for path in (vips_path, blocks_path):
            with tifffile.TiffFile(path) as tiff:
                assert np.array_equal(tiff.asarray(), pixels)
                assert int(tiff.pages[0].compression) in (8, 32946)
                assert tiff.pages[0].samplesperpixel == 3
    print(f"Qt {QtCore.qVersion()}, PySide {QtCore.__version__}")
    print(f"libvips {pyvips.version(0)}.{pyvips.version(1)}.{pyvips.version(2)}")
    print(f"LittleCMS {features.version('littlecms2')}, NumPy {np.__version__}")
    print(f"tifffile {tifffile.__version__}")
    del item, component, engine, app


if __name__ == "__main__":
    main()
