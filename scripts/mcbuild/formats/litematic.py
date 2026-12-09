"""Litematica .litematic (schema version 6)."""
import time

from ..blockstate import AIR
from ..build import Build
from ..nbt import Int, List, Long, LongArray, TAG_COMPOUND, read_nbt, write_nbt
from ..versions import data_version
from ._common import entry_state, grid, palette_entry, prepare

MASK64 = (1 << 64) - 1


def _bits(palette_len: int) -> int:
    return max(2, (palette_len - 1).bit_length())


def save_litematic(build: Build, path: str, version=None, finalize: bool = True) -> None:
    build = prepare(build, finalize)
    (w, h, l), palette, at = grid(build)
    bits = _bits(len(palette))
    volume = w * h * l
    longs = [0] * ((volume * bits + 63) // 64)
    i = 0
    for y in range(h):
        for z in range(l):
            for x in range(w):
                v = at(x, y, z)
                pos = i * bits
                idx, off = pos >> 6, pos & 63
                longs[idx] = (longs[idx] | (v << off)) & MASK64
                if off + bits > 64:
                    longs[idx + 1] |= v >> (64 - off)
                i += 1
    signed = [n - (1 << 64) if n >= (1 << 63) else n for n in longs]
    now = Long(int(time.time() * 1000))

    def xyz(a, b, c):
        return {"x": Int(a), "y": Int(b), "z": Int(c)}

    non_air = sum(1 for _ in build)
    root = {
        "Version": Int(6),
        "SubVersion": Int(1),
        "MinecraftDataVersion": Int(data_version(version)),
        "Metadata": {
            "Name": build.name, "Author": build.author, "Description": "",
            "RegionCount": Int(1), "TotalBlocks": Int(non_air), "TotalVolume": Int(volume),
            "TimeCreated": now, "TimeModified": now, "EnclosingSize": xyz(w, h, l),
        },
        "Regions": {
            build.name: {
                "Position": xyz(0, 0, 0),
                "Size": xyz(w, h, l),
                "BlockStatePalette": List(TAG_COMPOUND, [palette_entry(s) for s in palette]),
                "BlockStates": LongArray(signed),
                "TileEntities": List(TAG_COMPOUND),
                "Entities": List(TAG_COMPOUND),
                "PendingBlockTicks": List(TAG_COMPOUND),
                "PendingFluidTicks": List(TAG_COMPOUND),
            }
        },
    }
    write_nbt(path, root)


def load_litematic(path: str) -> Build:
    _, root = read_nbt(path)
    meta = root.get("Metadata", {})
    b = Build(str(meta.get("Name", "litematic")), str(meta.get("Author", "")))
    for region in root["Regions"].values():
        px, py, pz = (int(region["Position"][k]) for k in "xyz")
        sx, sy, sz = (int(region["Size"][k]) for k in "xyz")
        # A negative size means the region extends towards negative axes.
        ox = px + sx + 1 if sx < 0 else px
        oy = py + sy + 1 if sy < 0 else py
        oz = pz + sz + 1 if sz < 0 else pz
        w, h, l = abs(sx), abs(sy), abs(sz)
        states = [entry_state(e) for e in region["BlockStatePalette"]]
        bits = _bits(len(states))
        mask = (1 << bits) - 1
        longs = [n & MASK64 for n in region["BlockStates"]]
        i = 0
        for y in range(h):
            for z in range(l):
                for x in range(w):
                    pos = i * bits
                    idx, off = pos >> 6, pos & 63
                    v = longs[idx] >> off
                    if off + bits > 64:
                        v |= longs[idx + 1] << (64 - off)
                    s = states[v & mask]
                    if s != AIR:
                        b.blocks[(ox + x, oy + y, oz + z)] = s
                    i += 1
    return b
