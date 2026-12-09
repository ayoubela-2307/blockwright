import os
import struct
import tempfile
import unittest
import zlib

import _paths  # noqa: F401
from mcbuild.render.png import read_png, write_png

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def fixture(name):
    with open(os.path.join(FIX, name), "rb") as f:
        return read_png(f.read())


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def paeth_png(w, h, pixels):
    """RGB PNG whose every row uses filter 4 (Paeth), encoded independently."""
    def pred(a, b, c):
        p = a + b - c
        pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
        return a if pa <= pb and pa <= pc else (b if pb <= pc else c)
    raw, prev = bytearray(), bytes(w * 3)
    for y in range(h):
        row = bytes(c for px in pixels[y * w:(y + 1) * w] for c in px)
        out = bytearray([4])
        for i, v in enumerate(row):
            a = row[i - 3] if i >= 3 else 0
            c = prev[i - 3] if i >= 3 else 0
            out.append((v - pred(a, prev[i], c)) & 0xFF)
        raw += out
        prev = row
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b"")


class PngTests(unittest.TestCase):
    def test_write_read_roundtrip(self):
        rgba = bytes(range(24))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.png")
            write_png(p, 3, 2, rgba)
            with open(p, "rb") as f:
                data = f.read()
        self.assertTrue(data.startswith(b"\x89PNG"))
        self.assertEqual(read_png(data), (3, 2, bytearray(rgba)))

    def test_palette_with_trns(self):
        w, h, px = fixture("pal_trns.png")
        self.assertEqual((w, h), (3, 2))
        self.assertEqual(tuple(px[0:4]), (255, 0, 0, 255))
        self.assertEqual(px[7], 0)                      # entry 1 is transparent
        self.assertEqual(tuple(px[8:12]), (0, 0, 255, 255))

    def test_palette_2bit(self):
        w, h, px = fixture("pal_2bit.png")
        self.assertEqual((w, h), (5, 1))
        got = [tuple(px[i * 4:i * 4 + 4]) for i in range(5)]
        self.assertEqual(got, [(0, 0, 0, 255), (255, 255, 255, 255), (128, 0, 0, 255),
                               (0, 0, 128, 255), (255, 255, 255, 255)])

    def test_greyscale(self):
        _, _, px = fixture("grey.png")
        self.assertEqual([px[i * 4] for i in range(4)], [0, 85, 170, 255])
        self.assertEqual(px[3], 255)

    def test_grey_alpha(self):
        _, _, px = fixture("la.png")
        self.assertEqual(tuple(px[0:4]), (10, 10, 10, 20))
        self.assertEqual(tuple(px[4:8]), (200, 200, 200, 255))

    def test_rgb(self):
        w, h, px = fixture("rgb.png")
        x, y = 3, 2
        i = (y * w + x) * 4
        self.assertEqual(tuple(px[i:i + 4]), (180, 160, 150, 255))

    def test_rgba_adaptive_filters(self):
        w, h, px = fixture("rgba16.png")
        for x, y in ((0, 0), (5, 9), (15, 15)):
            i = (y * w + x) * 4
            want = ((x * 16) % 256, (y * 16) % 256, ((x ^ y) * 16) % 256, 255 if (x + y) % 3 else 128)
            self.assertEqual(tuple(px[i:i + 4]), want)

    def test_paeth_filter(self):
        pixels = [((x * 37 + y * 11) % 256, (x * 5) % 256, (y * 90) % 256) for y in range(4) for x in range(5)]
        w, h, px = read_png(paeth_png(5, 4, pixels))
        got = [tuple(px[i * 4:i * 4 + 3]) for i in range(20)]
        self.assertEqual(got, pixels)

    def test_interlaced_rejected(self):
        ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 1)
        data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IEND", b"")
        with self.assertRaisesRegex(ValueError, "interlaced"):
            read_png(data)

    def test_not_png(self):
        with self.assertRaises(ValueError):
            read_png(b"GIF89a....")


if __name__ == "__main__":
    unittest.main()
