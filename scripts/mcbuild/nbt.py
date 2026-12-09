"""Minimal NBT (Named Binary Tag) writer and reader, big-endian, gzip."""
import gzip
import io
import os
import struct
from typing import Tuple

TAG_END, TAG_BYTE, TAG_SHORT, TAG_INT, TAG_LONG = 0, 1, 2, 3, 4
TAG_FLOAT, TAG_DOUBLE = 5, 6
TAG_BYTE_ARRAY, TAG_STRING, TAG_LIST, TAG_COMPOUND = 7, 8, 9, 10
TAG_INT_ARRAY, TAG_LONG_ARRAY = 11, 12


class Byte(int): pass
class Short(int): pass
class Int(int): pass
class Long(int): pass
class Float(float): pass
class Double(float): pass
class ByteArray(list): pass
class IntArray(list): pass
class LongArray(list): pass


class List(list):
    """Typed NBT list; `tag` is the element type (0 when empty)."""

    def __init__(self, tag: int = TAG_END, items=()):
        super().__init__(items)
        self.tag = tag


def _tag_id(v) -> int:
    if isinstance(v, bool): return TAG_BYTE
    if isinstance(v, Byte): return TAG_BYTE
    if isinstance(v, Short): return TAG_SHORT
    if isinstance(v, Long): return TAG_LONG
    if isinstance(v, int): return TAG_INT
    if isinstance(v, Float): return TAG_FLOAT
    if isinstance(v, float): return TAG_DOUBLE
    if isinstance(v, str): return TAG_STRING
    if isinstance(v, ByteArray): return TAG_BYTE_ARRAY
    if isinstance(v, IntArray): return TAG_INT_ARRAY
    if isinstance(v, LongArray): return TAG_LONG_ARRAY
    if isinstance(v, List): return TAG_LIST
    if isinstance(v, dict): return TAG_COMPOUND
    raise TypeError(f"no NBT type for {type(v)!r}")


def _w_str(out, s: str) -> None:
    b = s.encode("utf-8")
    out.write(struct.pack(">H", len(b)))
    out.write(b)


def _w_payload(out, tag: int, v) -> None:
    if tag == TAG_BYTE: out.write(struct.pack(">b", int(v)))
    elif tag == TAG_SHORT: out.write(struct.pack(">h", v))
    elif tag == TAG_INT: out.write(struct.pack(">i", v))
    elif tag == TAG_LONG: out.write(struct.pack(">q", v))
    elif tag == TAG_FLOAT: out.write(struct.pack(">f", v))
    elif tag == TAG_DOUBLE: out.write(struct.pack(">d", v))
    elif tag == TAG_STRING: _w_str(out, v)
    elif tag == TAG_BYTE_ARRAY:
        out.write(struct.pack(">i", len(v)))
        out.write(struct.pack(f">{len(v)}b", *v))
    elif tag == TAG_INT_ARRAY:
        out.write(struct.pack(">i", len(v)))
        out.write(struct.pack(f">{len(v)}i", *v))
    elif tag == TAG_LONG_ARRAY:
        out.write(struct.pack(">i", len(v)))
        out.write(struct.pack(f">{len(v)}q", *v))
    elif tag == TAG_LIST:
        elem = v.tag if len(v) else TAG_END
        out.write(struct.pack(">bi", elem, len(v)))
        for item in v:
            _w_payload(out, elem, item)
    elif tag == TAG_COMPOUND:
        for key, item in v.items():
            t = _tag_id(item)
            out.write(struct.pack(">b", t))
            _w_str(out, key)
            _w_payload(out, t, item)
        out.write(b"\x00")
    else:
        raise ValueError(f"bad tag {tag}")


def write_nbt(path: str, root: dict, root_name: str = "") -> None:
    """Write a gzip-compressed NBT file whose root is a compound."""
    buf = io.BytesIO()
    buf.write(struct.pack(">b", TAG_COMPOUND))
    _w_str(buf, root_name)
    _w_payload(buf, TAG_COMPOUND, root)
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with gzip.open(path, "wb") as f:
        f.write(buf.getvalue())


# ---------------------------------------------------------------------------
# Reader
# ---------------------------------------------------------------------------
class _Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    def take(self, n: int) -> bytes:
        chunk = self.data[self.pos:self.pos + n]
        if len(chunk) != n:
            raise ValueError("truncated NBT data")
        self.pos += n
        return chunk

    def unpack(self, fmt: str):
        size = struct.calcsize(fmt)
        return struct.unpack(fmt, self.take(size))

    def string(self) -> str:
        (n,) = self.unpack(">H")
        return self.take(n).decode("utf-8", errors="replace")

    def payload(self, tag: int):
        if tag == TAG_BYTE: return Byte(self.unpack(">b")[0])
        if tag == TAG_SHORT: return Short(self.unpack(">h")[0])
        if tag == TAG_INT: return Int(self.unpack(">i")[0])
        if tag == TAG_LONG: return Long(self.unpack(">q")[0])
        if tag == TAG_FLOAT: return Float(self.unpack(">f")[0])
        if tag == TAG_DOUBLE: return Double(self.unpack(">d")[0])
        if tag == TAG_STRING: return self.string()
        if tag in (TAG_BYTE_ARRAY, TAG_INT_ARRAY, TAG_LONG_ARRAY):
            (n,) = self.unpack(">i")
            code, cls = {TAG_BYTE_ARRAY: ("b", ByteArray),
                         TAG_INT_ARRAY: ("i", IntArray),
                         TAG_LONG_ARRAY: ("q", LongArray)}[tag]
            return cls(self.unpack(f">{n}{code}"))
        if tag == TAG_LIST:
            elem, n = self.unpack(">bi")
            return List(elem, [self.payload(elem) for _ in range(max(n, 0))])
        if tag == TAG_COMPOUND:
            out = {}
            while True:
                (t,) = self.unpack(">b")
                if t == TAG_END:
                    return out
                key = self.string()
                out[key] = self.payload(t)
        raise ValueError(f"bad NBT tag {tag}")


def read_nbt(path: str) -> Tuple[str, dict]:
    """Read an NBT file (gzip or uncompressed). Returns (root name, root)."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    r = _Reader(data)
    (tag,) = r.unpack(">b")
    if tag != TAG_COMPOUND:
        raise ValueError("NBT root is not a compound")
    name = r.string()
    return name, r.payload(TAG_COMPOUND)
