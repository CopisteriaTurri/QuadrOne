"""Validazione isolata dei TIFF di grande formato."""

import sys

from PIL import Image

from quadrone.export import _MAX_EXPORT_PIXELS, validate_tiff

if __name__ == "__main__":
    path, width, height, mode = sys.argv[1:]
    size = int(width), int(height)
    if min(size) <= 0 or size[0] * size[1] > _MAX_EXPORT_PIXELS:
        sys.exit(1)
    Image.MAX_IMAGE_PIXELS = size[0] * size[1]
    validate_tiff(path, size=size, mode=mode, profile=sys.stdin.buffer.read())
