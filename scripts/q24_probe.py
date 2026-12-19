"""Profilo Linux del percorso TIFF applicativo, con composito sintetico."""

import argparse
import json
import resource
import tempfile
import threading
import time
from pathlib import Path

from PIL import Image

from quadrone.color import to_gray, to_srgb
from quadrone.core import Canvas, Transform
from quadrone.core.geometry import geometry, mm_to_px
from quadrone.export import _MAX_EXPORT_PIXELS, write_tiff
from quadrone.export.blocks import export_sheet
from quadrone.imaging.render import render


def memory_limit():
    try:
        return Path("/sys/fs/cgroup/memory.max").read_text().strip()
    except OSError:
        return "indisponibile"


def probe_geometry(mm):
    if any(not 80 < value <= 1580 for value in mm):
        raise ValueError("Dimensioni finite maggiori di 80 mm, massimo 1580 mm")
    layout = geometry(Canvas(mm[0] - 80, mm[1] - 80))
    size = (mm_to_px(layout.sheet.width), mm_to_px(layout.sheet.height))
    if size[0] * size[1] > _MAX_EXPORT_PIXELS:
        raise ValueError("Dimensioni oltre il formato massimo Q24")
    return layout, size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("RGB", "BN"), required=True)
    parser.add_argument("--mm", nargs=2, type=float, default=(1080, 1580))
    parser.add_argument("--reference", action="store_true")
    args = parser.parse_args()
    try:
        layout, size = probe_geometry(args.mm)
    except ValueError as exc:
        parser.error(str(exc))
    start = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="quadrone-q24-") as folder:
        image = Image.new("RGB", size)
        # Motivo deterministico non uniforme, generato senza array completo.
        for y in range(0, size[1], 256):
            height = min(256, size[1] - y)
            row = bytes((x * 37 + y * 13 + x // 251) % 256 for x in range(size[0] * 3))
            with Image.frombytes("RGB", (size[0], height), row * height) as block:
                image.paste(block, (0, y))
        with Image.new("RGB", (1, 1)) as sample:
            profiled, _ = to_srgb(sample)
            image.info["icc_profile"] = profiled.info["icc_profile"]
            profiled.close()
        destination = Path(folder) / "sintetico.tif"
        temporary_peak = [0]
        stop = threading.Event()

        def monitor():
            while not stop.is_set():
                total = 0
                for path in Path(folder).glob(".quadrone-*"):
                    try:
                        total += path.stat().st_size
                    except FileNotFoundError:
                        pass
                temporary_peak[0] = max(temporary_peak[0], total)
                stop.wait(0.01)

        observer = threading.Thread(target=monitor)
        observer.start()
        try:
            if args.reference:
                rendered = render(image, Transform(25.4 / 300), layout)
                image.close()
                image = rendered
                if args.mode == "BN":
                    gray = to_gray(image)
                    image.close()
                    image = gray
                prepared = time.perf_counter()
                write_tiff(image, destination)
            else:
                prepared = time.perf_counter()
                export_sheet(
                    image,
                    Transform(25.4 / 300),
                    layout,
                    destination,
                    gray=args.mode == "BN",
                )
        finally:
            stop.set()
            observer.join()
        exported = time.perf_counter()
        image.close()
        size_bytes = destination.stat().st_size
        if list(Path(folder).glob(".quadrone-*")):
            raise AssertionError("Temporanei residui")
    print(
        json.dumps(
            {
                "mode": args.mode,
                "mm": args.mm,
                "px": size,
                "seconds_prepare": prepared - start,
                "seconds_write_validate_publish": exported - prepared,
                "seconds_total_cleanup": time.perf_counter() - start,
                "peak_rss_mib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                / 1024,
                "tiff_bytes": size_bytes,
                "temporary_peak_sampled_bytes": temporary_peak[0],
                "validation_child_peak_rss_mib": resource.getrusage(
                    resource.RUSAGE_CHILDREN
                ).ru_maxrss
                / 1024,
                "cgroup_memory_max": memory_limit(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
