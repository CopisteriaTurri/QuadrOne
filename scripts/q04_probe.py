"""Misura libvips streaming con gradiente sintetico, senza Qt."""

import argparse
import json
import platform
import resource
import tempfile
import time
from pathlib import Path

import pyvips


def probe(width_mm, height_mm, block):
    width = round(width_mm * 300 / 25.4)
    height = round(height_mm * 300 / 25.4)
    pyvips.cache_set_max_mem(32 * 1024 * 1024)
    xy = pyvips.Image.xyz(width, height)
    gradient = ((xy[0] + xy[1]) * (255 / (width + height - 2))).cast("uchar")
    rgb = gradient.bandjoin([gradient, gradient]).copy(interpretation="srgb")
    with tempfile.TemporaryDirectory(prefix="quadrone-sintetico-") as folder:
        path = Path(folder) / "gradiente.tif"
        start = time.perf_counter()
        rgb.tiffsave(
            str(path),
            tile=True,
            tile_width=block,
            tile_height=block,
            compression="deflate",
            xres=300 / 25.4,
            yres=300 / 25.4,
        )
        duration = time.perf_counter() - start
        result = pyvips.Image.new_from_file(str(path), access="random")
        # Confronto di TUTTI i pixel, incluse tutte le giunzioni dei tasselli.
        difference = (result - rgb).abs().max()
        if difference != 0:
            raise AssertionError(f"Discontinuità: scarto massimo {difference}")
        return {
            "mm": [width_mm, height_mm],
            "px": [width, height],
            "block_px": block,
            "seconds_export": duration,
            "peak_rss_mib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
            "max_pixel_error": difference,
            "tiff_bytes": path.stat().st_size,
            "platform": platform.system(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "vips": ".".join(str(pyvips.version(i)) for i in range(3)),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mm", nargs=2, type=int, required=True)
    parser.add_argument("--block", type=int, default=256)
    args = parser.parse_args()
    if min(*args.mm, args.block) <= 0 or args.block % 16:
        parser.error("Misure positive e tassello multiplo di 16 richiesti")
    print(json.dumps(probe(*args.mm, args.block), indent=2))
