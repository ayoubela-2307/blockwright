"""
mcbuild — génère des structures Minecraft en Python et les exporte en
  .schem      (Sponge Schematic v2 : WorldEdit, FAWE, Axiom…)
  .litematic  (Litematica)
  .nbt        (structure vanilla : bloc de structure, /place template)

Aucune dépendance : Python 3.8+ suffit.

Exemple :
    from mcbuild import Build
    b = Build("ma_tour")
    b.fill(0, 0, 0, 4, 0, 4, "stone_bricks")
    b.set(2, 1, 2, "oak_stairs[facing=north]")
    b.save_all("sortie/ma_tour")   # écrit .schem, .litematic et .nbt
"""
from __future__ import annotations

import gzip
import io
import os
import struct
import time

# DataVersion par défaut : Minecraft 1.21.1. Une version plus récente du jeu
# convertit automatiquement les données plus anciennes ; l'inverse est faux.
DEFAULT_DATA_VERSION = 3955
AIR = "minecraft:air"


# ---------------------------------------------------------------------------
# Écriture NBT (big-endian, compressé gzip)
# ---------------------------------------------------------------------------
class Byte(int): pass
class Short(int): pass
class Int(int): pass
class Long(int): pass
class ByteArray(list): pass
class IntArray(list): pass
class LongArray(list): pass


class List(list):
    """Liste NBT typée. `tag` = type des éléments (1..12), 0 si vide."""
    def __init__(self, tag: int, items=()):
        super().__init__(items)
        self.tag = tag if items else (tag or 0)


TAG_END, TAG_BYTE, TAG_SHORT, TAG_INT, TAG_LONG = 0, 1, 2, 3, 4
TAG_BYTE_ARRAY, TAG_STRING, TAG_LIST, TAG_COMPOUND = 7, 8, 9, 10
TAG_INT_ARRAY, TAG_LONG_ARRAY = 11, 12


def _tag_id(v) -> int:
    if isinstance(v, Byte): return TAG_BYTE
    if isinstance(v, Short): return TAG_SHORT
    if isinstance(v, Long): return TAG_LONG
    if isinstance(v, bool): return TAG_BYTE
    if isinstance(v, (Int, int)): return TAG_INT
    if isinstance(v, str): return TAG_STRING
    if isinstance(v, ByteArray): return TAG_BYTE_ARRAY
    if isinstance(v, IntArray): return TAG_INT_ARRAY
    if isinstance(v, LongArray): return TAG_LONG_ARRAY
    if isinstance(v, List): return TAG_LIST
    if isinstance(v, dict): return TAG_COMPOUND
    raise TypeError(f"type NBT inconnu : {type(v)!r}")


def _w_str(out, s: str):
    b = s.encode("utf-8")
    out.write(struct.pack(">H", len(b)))
    out.write(b)


def _w_payload(out, tag: int, v):
    if tag == TAG_BYTE: out.write(struct.pack(">b", int(v)))
    elif tag == TAG_SHORT: out.write(struct.pack(">h", v))
    elif tag == TAG_INT: out.write(struct.pack(">i", v))
    elif tag == TAG_LONG: out.write(struct.pack(">q", v))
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
        out.write(struct.pack(">bi", v.tag if len(v) else 0, len(v)))
        for item in v:
            _w_payload(out, v.tag, item)
    elif tag == TAG_COMPOUND:
        for k, item in v.items():
            t = _tag_id(item)
            out.write(struct.pack(">b", t))
            _w_str(out, k)
            _w_payload(out, t, item)
        out.write(b"\x00")
    else:
        raise ValueError(tag)


def write_nbt(path: str, root: dict, root_name: str = ""):
    buf = io.BytesIO()
    buf.write(struct.pack(">b", TAG_COMPOUND))
    _w_str(buf, root_name)
    _w_payload(buf, TAG_COMPOUND, root)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with gzip.open(path, "wb") as f:
        f.write(buf.getvalue())


# ---------------------------------------------------------------------------
# États de blocs
# ---------------------------------------------------------------------------
def normalize(state: str) -> str:
    """'oak_stairs[half=bottom,facing=north]' -> 'minecraft:oak_stairs[facing=north,half=bottom]'"""
    state = state.strip()
    name, _, rest = state.partition("[")
    if ":" not in name:
        name = "minecraft:" + name
    if not rest:
        return name
    props = sorted(p.strip() for p in rest.rstrip("]").split(",") if p.strip())
    return f"{name}[{','.join(props)}]"


def split_state(state: str):
    name, _, rest = state.partition("[")
    props = {}
    if rest:
        for p in rest.rstrip("]").split(","):
            k, _, val = p.partition("=")
            props[k] = val
    return name, props


def _palette_entry(state: str) -> dict:
    name, props = split_state(state)
    entry = {"Name": name}
    if props:
        entry["Properties"] = dict(props)
    return entry


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------
class Build:
    def __init__(self, name: str = "build", author: str = "mcbuild",
                 data_version: int = DEFAULT_DATA_VERSION):
        self.name = name
        self.author = author
        self.data_version = data_version
        self.blocks: dict[tuple[int, int, int], str] = {}

    # --- édition ---------------------------------------------------------
    def set(self, x: int, y: int, z: int, state: str):
        self.blocks[(x, y, z)] = normalize(state)

    def get(self, x: int, y: int, z: int) -> str:
        return self.blocks.get((x, y, z), AIR)

    def fill(self, x1, y1, z1, x2, y2, z2, state: str):
        s = normalize(state)
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.blocks[(x, y, z)] = s

    def walls(self, x1, y1, z1, x2, y2, z2, state: str):
        """Les 4 murs d'une boîte (sans sol ni plafond)."""
        xa, xb, za, zb = min(x1, x2), max(x1, x2), min(z1, z2), max(z1, z2)
        self.fill(xa, y1, za, xb, y2, za, state)
        self.fill(xa, y1, zb, xb, y2, zb, state)
        self.fill(xa, y1, za, xa, y2, zb, state)
        self.fill(xb, y1, za, xb, y2, zb, state)

    def hollow(self, x1, y1, z1, x2, y2, z2, state: str):
        """Boîte creuse : murs, sol et plafond."""
        self.walls(x1, y1, z1, x2, y2, z2, state)
        self.fill(x1, y1, z1, x2, y1, z2, state)
        self.fill(x1, y2, z1, x2, y2, z2, state)

    def clear(self, x1, y1, z1, x2, y2, z2):
        self.fill(x1, y1, z1, x2, y2, z2, AIR)

    # --- géométrie -------------------------------------------------------
    def _bounds(self):
        if not self.blocks:
            raise ValueError("le build est vide")
        xs, ys, zs = zip(*self.blocks)
        lo = (min(xs), min(ys), min(zs))
        size = (max(xs) - lo[0] + 1, max(ys) - lo[1] + 1, max(zs) - lo[2] + 1)
        return lo, size

    def _grid(self):
        """(taille, palette, fonction d'accès) avec l'air en index 0."""
        lo, size = self._bounds()
        palette = [AIR] + sorted({s for s in self.blocks.values() if s != AIR})
        index = {s: i for i, s in enumerate(palette)}

        def at(x, y, z):
            return index[self.blocks.get((x + lo[0], y + lo[1], z + lo[2]), AIR)]
        return size, palette, at

    # --- .schem (Sponge v2) ----------------------------------------------
    def save_schem(self, path: str):
        (w, h, l), palette, at = self._grid()
        data = bytearray()
        for y in range(h):
            for z in range(l):
                for x in range(w):
                    v = at(x, y, z)
                    while True:                       # varint
                        b = v & 0x7F
                        v >>= 7
                        if v:
                            data.append(b | 0x80)
                        else:
                            data.append(b)
                            break
        root = {
            "Version": Int(2),
            "DataVersion": Int(self.data_version),
            "Metadata": {"Name": self.name, "Author": self.author},
            "Width": Short(w), "Height": Short(h), "Length": Short(l),
            "Offset": IntArray([0, 0, 0]),
            "PaletteMax": Int(len(palette)),
            "Palette": {s: Int(i) for i, s in enumerate(palette)},
            "BlockData": ByteArray([b - 256 if b > 127 else b for b in data]),
            "BlockEntities": List(TAG_COMPOUND),
        }
        write_nbt(path, root, "Schematic")

    # --- .nbt (structure vanilla) ----------------------------------------
    def save_nbt(self, path: str, include_air: bool = True):
        """include_air=False : l'air devient du « vide de structure »
        (les blocs existants ne sont pas effacés au chargement)."""
        (w, h, l), palette, at = self._grid()
        blocks = List(TAG_COMPOUND)
        for y in range(h):
            for z in range(l):
                for x in range(w):
                    i = at(x, y, z)
                    if i == 0 and not include_air:
                        continue
                    blocks.append({"pos": List(TAG_INT, [Int(x), Int(y), Int(z)]),
                                   "state": Int(i)})
        if max(w, h, l) > 48:
            print(f"  attention : {path} dépasse 48 blocs, le bloc de structure "
                  "ne le chargera pas (utilise /place template).")
        root = {
            "DataVersion": Int(self.data_version),
            "size": List(TAG_INT, [Int(w), Int(h), Int(l)]),
            "palette": List(TAG_COMPOUND, [_palette_entry(s) for s in palette]),
            "blocks": blocks,
            "entities": List(TAG_COMPOUND),
        }
        write_nbt(path, root)

    # --- .litematic --------------------------------------------------------
    def save_litematic(self, path: str):
        (w, h, l), palette, at = self._grid()
        bits = max(2, (len(palette) - 1).bit_length())
        volume = w * h * l
        longs = [0] * ((volume * bits + 63) // 64)
        mask = (1 << 64) - 1
        i = 0
        for y in range(h):
            for z in range(l):
                for x in range(w):
                    v = at(x, y, z)
                    pos = i * bits
                    idx, off = pos >> 6, pos & 63
                    longs[idx] = (longs[idx] | (v << off)) & mask
                    if off + bits > 64:
                        longs[idx + 1] |= v >> (64 - off)
                    i += 1
        signed = [n - (1 << 64) if n >= (1 << 63) else n for n in longs]
        now = Long(int(time.time() * 1000))
        non_air = sum(1 for s in self.blocks.values() if s != AIR)
        xyz = lambda a, b, c: {"x": Int(a), "y": Int(b), "z": Int(c)}
        root = {
            "Version": Int(6),
            "SubVersion": Int(1),
            "MinecraftDataVersion": Int(self.data_version),
            "Metadata": {
                "Name": self.name, "Author": self.author, "Description": "",
                "RegionCount": Int(1), "TotalBlocks": Int(non_air),
                "TotalVolume": Int(volume),
                "TimeCreated": now, "TimeModified": now,
                "EnclosingSize": xyz(w, h, l),
            },
            "Regions": {
                self.name: {
                    "Position": xyz(0, 0, 0),
                    "Size": xyz(w, h, l),
                    "BlockStatePalette": List(TAG_COMPOUND,
                                              [_palette_entry(s) for s in palette]),
                    "BlockStates": LongArray(signed),
                    "TileEntities": List(TAG_COMPOUND),
                    "Entities": List(TAG_COMPOUND),
                    "PendingBlockTicks": List(TAG_COMPOUND),
                    "PendingFluidTicks": List(TAG_COMPOUND),
                }
            },
        }
        write_nbt(path, root)

    # --- tout d'un coup ----------------------------------------------------
    def save_all(self, base_path: str):
        """Écrit base_path.schem, base_path.litematic et base_path.nbt."""
        paths = [base_path + ext for ext in (".schem", ".litematic", ".nbt")]
        self.save_schem(paths[0])
        self.save_litematic(paths[1])
        self.save_nbt(paths[2])
        (w, h, l) = self._bounds()[1]
        print(f"{self.name} : {w}x{h}x{l}, {len(self._grid()[1])} états de blocs")
        for p in paths:
            print("  ->", p)
        return paths
