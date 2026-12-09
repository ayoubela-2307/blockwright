"""Sponge Schematic: write v2, read v2 and v3 (WorldEdit, FAWE, Axiom)."""
from ..blockstate import AIR, normalize
from ..build import Build
from ..nbt import ByteArray, Int, IntArray, List, Short, TAG_COMPOUND, read_nbt, write_nbt
from ..versions import data_version
from ._common import grid, prepare

MAX_DIM = 0xFFFF


def _ushort(v: int) -> Short:
    """Sponge dimensions are unsigned 16-bit values stored in a signed short."""
    if not 0 < v <= MAX_DIM:
        raise ValueError(f"schematic dimension {v} out of range 1..{MAX_DIM}")
    return Short(v - 0x10000 if v > 0x7FFF else v)


def save_schem(build: Build, path: str, version=None, finalize: bool = True) -> None:
    build = prepare(build, finalize)
    (w, h, l), palette, at = grid(build)
    data = bytearray()
    for y in range(h):
        for z in range(l):
            for x in range(w):
                v = at(x, y, z)
                while v >= 0x80:
                    data.append((v & 0x7F) | 0x80)
                    v >>= 7
                data.append(v)
    root = {
        "Version": Int(2),
        "DataVersion": Int(data_version(version)),
        "Metadata": {"Name": build.name, "Author": build.author},
        "Width": _ushort(w), "Height": _ushort(h), "Length": _ushort(l),
        "Offset": IntArray([0, 0, 0]),
        "PaletteMax": Int(len(palette)),
        "Palette": {s: Int(i) for i, s in enumerate(palette)},
        "BlockData": ByteArray([b - 256 if b > 127 else b for b in data]),
        "BlockEntities": List(TAG_COMPOUND),
    }
    write_nbt(path, root, "Schematic")


def load_schem(path: str) -> Build:
    _, root = read_nbt(path)
    if "Schematic" in root and isinstance(root["Schematic"], dict):
        root = root["Schematic"]                     # v3 wraps everything
    meta = root.get("Metadata", {})
    b = Build(str(meta.get("Name", "schematic")), str(meta.get("Author", "")))
    if int(root.get("Version", 2)) >= 3:
        blocks = root.get("Blocks")
        if not blocks:                               # biome-only or empty clip
            return b
        palette, raw = blocks["Palette"], blocks["Data"]
    else:
        palette, raw = root["Palette"], root["BlockData"]
    w, h, l = (int(root[k]) & 0xFFFF for k in ("Width", "Height", "Length"))
    inv = {int(i): normalize(s) for s, i in palette.items()}
    data = bytes(x & 0xFF for x in raw)
    pos = i = 0
    n = len(data)
    while pos < n and i < w * h * l:
        v = shift = 0
        while True:
            if pos >= n:
                raise ValueError("truncated BlockData in schematic")
            byte = data[pos]
            pos += 1
            v |= (byte & 0x7F) << shift
            shift += 7
            if not byte & 0x80:
                break
        state = inv.get(v, AIR)
        if state != AIR:
            x = i % w
            z = (i // w) % l
            y = i // (w * l)
            b.blocks[(x, y, z)] = state
        i += 1
    return b
