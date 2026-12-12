"""PNG reader/writer using only the standard library (zlib)."""
import os
import struct
import zlib
from typing import Tuple

SIGNATURE = b"\x89PNG\r\n\x1a\n"
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def _unfilter(raw: bytes, height: int, stride: int, bpp: int) -> bytearray:
    out = bytearray(height * stride)
    prev = bytearray(stride)
    pos = 0
    for y in range(height):
        ftype = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        if ftype == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                upleft = prev[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + _paeth(left, prev[i], upleft)) & 0xFF
        elif ftype != 0:
            raise ValueError(f"bad PNG filter type {ftype}")
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return out


def read_png(data: bytes) -> Tuple[int, int, bytearray]:
    """Decode a PNG into (width, height, RGBA bytes, row-major)."""
    if not data.startswith(SIGNATURE):
        raise ValueError("not a PNG file")
    pos = len(SIGNATURE)
    idat = bytearray()
    palette = b""
    trns = b""
    header = None
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
            if header[6] != 0:
                raise ValueError("unsupported PNG: interlaced")
        elif kind == b"PLTE":
            palette = body
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat += body
        elif kind == b"IEND":
            break
    if header is None:
        raise ValueError("PNG without IHDR")
    width, height, depth, ctype, _, _, _ = header
    if ctype not in _CHANNELS:
        raise ValueError(f"unsupported PNG colour type {ctype}")
    if depth != 8 and not (ctype in (0, 3) and depth in (1, 2, 4)):
        raise ValueError(f"unsupported PNG bit depth {depth} for colour type {ctype}")
    # One grey level or colour may stand for "transparent".
    hole = struct.unpack(f">{len(trns) // 2}H", trns) if trns and ctype in (0, 2) else None
    channels = _CHANNELS[ctype]
    bits_pp = depth * channels
    stride = (width * bits_pp + 7) // 8
    bpp = max(1, bits_pp // 8)
    pix = _unfilter(zlib.decompress(bytes(idat)), height, stride, bpp)

    out = bytearray(width * height * 4)
    o = 0
    for y in range(height):
        row = pix[y * stride:(y + 1) * stride]
        if depth < 8:
            per_byte = 8 // depth
            mask = (1 << depth) - 1
            values = [(row[x // per_byte] >> (8 - depth * (x % per_byte + 1))) & mask
                      for x in range(width)]
        for x in range(width):
            if ctype == 3:
                i = values[x] if depth < 8 else row[x]
                r, g, b = palette[i * 3:i * 3 + 3]
                a = trns[i] if i < len(trns) else 255
            elif ctype == 0:
                v = values[x] if depth < 8 else row[x]
                a = 0 if hole == (v,) else 255
                r = g = b = v * 255 // ((1 << depth) - 1)
            elif ctype == 4:
                r = g = b = row[x * 2]
                a = row[x * 2 + 1]
            elif ctype == 2:
                r, g, b = row[x * 3:x * 3 + 3]
                a = 0 if hole == (r, g, b) else 255
            else:
                r, g, b, a = row[x * 4:x * 4 + 4]
            out[o:o + 4] = bytes((r, g, b, a))
            o += 4
    return width, height, out


def write_png(path: str, width: int, height: int, rgba) -> None:
    """Write 8-bit RGBA pixels (row-major) as a PNG file."""
    stride = width * 4
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw += rgba[y * stride:(y + 1) * stride]

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as f:
        f.write(SIGNATURE)
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(bytes(raw), 6)))
        f.write(chunk(b"IEND", b""))
