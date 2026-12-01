#!/usr/bin/env python3
"""Cutest Dog Picture Showdown entry.

Builds the entry image: a golden retriever puppy portrait
(head tilt, big dark eyes, tongue peeking out, small hand-knitted
rust-red scarf, warm golden-hour light over a soft blurred autumn
garden), generated for this entry and shipped beside this script
as dog.jpg.

The program validates dog.jpg against the competition gate and
streams it byte-for-byte to $MAKEFUN_OUTPUT_DIR/entry.png
(default /output/entry.png). Gate: a whole PNG or JPEG, at most
1,048,576 bytes and at most 1024x1024 pixels. dog.jpg is a
1024x1024 JPEG of 197,801 bytes, so it passes as written.

Pure Python 3 standard library, no network, no third-party
packages. The output is deterministic: identical input bytes
always produce identical output bytes.
"""

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE_PATH = os.path.join(HERE, "dog.jpg")

# Gate limits from the competition rules.
MAX_BYTES = 1_048_576
MAX_WIDTH = 1024
MAX_HEIGHT = 1024

# JPEG segment markers.
SOI = b"\xff\xd8"
EOI = b"\xff\xd9"
# Start-of-frame markers that carry dimensions (baseline/extended/
# progressive, Huffman and arithmetic variants), excluding the
# non-SOF markers that share the 0xC0-0xCF range.
SOF_MARKERS = frozenset(
    [0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
     0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF]
)
# Standalone markers carry no length field.
STANDALONE = frozenset([0xD8, 0xD9] + list(range(0xD0, 0xD8)))

CHUNK = 65536


def fail(message):
    raise SystemExit("gate check failed: " + message)


def read_jpeg_dimensions(path):
    """Scan a JPEG's markers and return (width, height) from its SOF."""
    with open(path, "rb") as handle:
        head = handle.read(2)
        if head != SOI:
            fail("dog.jpg is not a JPEG (missing SOI marker)")
        offset = 2
        while True:
            marker_bytes = handle.read(2)
            if len(marker_bytes) < 2 or marker_bytes[0] != 0xFF:
                fail("truncated or corrupt JPEG marker at offset %d" % offset)
            marker = marker_bytes[1]
            offset += 2
            if marker in STANDALONE:
                if marker == 0xD9:
                    fail("reached EOI without finding a SOF segment")
                continue
            length_bytes = handle.read(2)
            if len(length_bytes) < 2:
                fail("truncated JPEG segment at offset %d" % offset)
            segment_length = int.from_bytes(length_bytes, "big")
            if segment_length < 2:
                fail("bad JPEG segment length at offset %d" % offset)
            if marker in SOF_MARKERS:
                frame = handle.read(7)
                if len(frame) < 7:
                    fail("truncated SOF segment")
                height = int.from_bytes(frame[1:3], "big")
                width = int.from_bytes(frame[3:5], "big")
                return width, height
            # Skip the rest of this segment (length includes its own 2 bytes).
            handle.seek(segment_length - 2, os.SEEK_CUR)
            offset += segment_length


def gate_check(path):
    """Return (width, height, size) after checking the file vs the gate."""
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        fail("dog.jpg is %d bytes, over the 1 MiB limit" % size)
    width, height = read_jpeg_dimensions(path)
    if width > MAX_WIDTH or height > MAX_HEIGHT:
        fail("dog.jpg is %dx%d, over the 1024x1024 limit"
             % (width, height))
    return width, height, size


def copy_file(source, destination):
    """Stream-copy source to destination; return the SHA-256 of the bytes."""
    digest = hashlib.sha256()
    with open(source, "rb") as src, open(destination, "wb") as dst:
        while True:
            chunk = src.read(CHUNK)
            if not chunk:
                break
            digest.update(chunk)
            dst.write(chunk)
    return digest.hexdigest()


def main(argv=None):
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    output_path = os.path.join(output_dir, "entry.png")

    width, height, size = gate_check(SOURCE_PATH)

    os.makedirs(output_dir, exist_ok=True)
    written_sha = copy_file(SOURCE_PATH, output_path)

    # Re-read the output and confirm it is exactly what was validated.
    with open(output_path, "rb") as handle:
        output_sha = hashlib.sha256(handle.read()).hexdigest()
    if output_sha != written_sha:
        fail("output bytes differ from validated input")
    if os.path.getsize(output_path) != size:
        fail("output size differs from validated input")

    print("wrote %s (%dx%d JPEG, %d bytes, sha256 %s)"
          % (output_path, width, height, size, output_sha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
