#!/usr/bin/env python3
"""Cutest Dog Picture Showdown entry.

Writes one AI-generated cute dog picture to /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png).

The picture itself is the file dog.jpg shipped beside this script:
a golden retriever puppy portrait generated for this entry (head tilt,
big dark eyes, tongue peeking out, a small hand-knitted rust-red scarf,
warm golden-hour light over a soft blurred autumn garden). It is a
1024x1024 JPEG, 197,801 bytes, so it passes the gate (a whole PNG or
JPEG, at most 1 MiB and 1024 by 1024 pixels) as written.

Pure Python 3 standard library only: no Pillow, no fonts, no network.
The program reads dog.jpg, validates it (JPEG magic, size, and the
width/height parsed out of its SOF segment), then copies the bytes
unchanged to the output path, so the same code writes the same bytes
on every run.
"""
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "dog.jpg")
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
OUT = os.path.join(OUT_DIR, "entry.png")

MAX_BYTES = 1048576
MAX_SIDE = 1024


def jpeg_dimensions(data):
    """Return (width, height) parsed from a JPEG's SOF segment."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG: missing SOI marker")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("bad JPEG marker at offset %d" % pos)
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        size = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(
                ">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + size
    raise ValueError("no SOF segment found in JPEG")


def main():
    with open(SRC, "rb") as fh:
        data = fh.read()
    if len(data) > MAX_BYTES:
        raise SystemExit(
            "dog.jpg is %d bytes, over the 1 MiB gate" % len(data))
    width, height = jpeg_dimensions(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise SystemExit(
            "dog.jpg is %dx%d, over the 1024x1024 gate" % (width, height))
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT, "wb") as fh:
        fh.write(data)
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s (%dx%d JPEG, %d bytes, sha256 %s)"
          % (OUT, width, height, len(data), digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
