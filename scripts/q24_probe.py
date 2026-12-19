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
from quadrone.core.geometry import geometry
from quadrone.export import write_tiff
from quadrone.imaging.render import render


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("RGB", "BN"), required=True)
    parser.add_argument("--mm", nargs=2, type=float, default=(1080, 1580))
    args = parser.parse_args()
    if any(not 80 < value <= 1580 for value in args.mm):
        parser.error("Dimensioni finite maggiori di 80 mm, massimo 1580 mm")
    size = tuple(round(value * 300 / 25.4) for value in args.mm)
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
        rendered = render(
            image,
            Transform(25.4 / 300, 0, 0, 0),
            geometry(Canvas(args.mm[0] - 80, args.mm[1] - 80)),
        )
        image.close()
        image = rendered
        if args.mode == "BN":
            gray = to_gray(image)
            image.close()
            image = gray
        prepared = time.perf_counter()
        destination = Path(folder) / "sintetico.tif"
        temporary_peak = [0]
        stop = threading.Event()

        def monitor():
            while not stop.is_set():
                for path in Path(folder).glob(".quadrone-*"):
                    try:
                        temporary_peak[0] = max(temporary_peak[0], path.stat().st_size)
                    except FileNotFoundError:
                        pass
                stop.wait(0.01)

        observer = threading.Thread(target=monitor)
        observer.start()
        try:
            write_tiff(image, destination)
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
                "cgroup_memory_max": Path("/sys/fs/cgroup/memory.max")
                .read_text()
                .strip(),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
