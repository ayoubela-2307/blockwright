"""Blocks as textured quads, for the 3D page.

When the pack holds Minecraft's own block models (a client .jar does), their exact shapes are
used; otherwise the simplified boxes of models.py. Sides are numbered as in FACES.
"""
import math
from typing import Dict, List, Optional

from ..blockstate import AIR, parse_state
from .models import GRASS_TINT, Box, _tint_for, model_for
from .raster import _face_geometry
from .textures import TextureChain

FACES = ("up", "down", "north", "south", "east", "west")
_NORMAL = ((0, 1, 0), (0, -1, 0), (0, 0, -1), (0, 0, 1), (1, 0, 0), (-1, 0, 0))
# What the game assumes when a state leaves a property out.
_USUAL = {"open": ("false",), "powered": ("false",), "lit": ("false",), "half": ("bottom", "lower"),
          "shape": ("straight", "north_south"), "waterlogged": ("false",), "hinge": ("left",),
          "type": ("bottom", "single"), "part": ("foot",), "axis": ("y",), "facing": ("north",), "face": ("floor",),
          "hanging": ("false",), "snowy": ("false",), "up": ("true",), "age": ("0",), "north": ("none", "false"),
          "south": ("none", "false"), "east": ("none", "false"), "west": ("none", "false"), "level": ("0",),
          "candles": ("1",), "leaves": ("none",), "attachment": ("floor",), "occupied": ("false",), "layers": ("1",),
          "flower_amount": ("1",), "segment_amount": ("1",), "side_chain": ("unconnected",),
          "thickness": ("tip",), "vertical_direction": ("up",), "attached": ("false",)}


def quads_for(state: str, chain: TextureChain) -> Dict:
    """{"quads": [{"pos": 4 corners as 12 numbers in 0..1, "uv": 8 numbers, "tex", "tint",
    "face": the side it is lit as, "cull": the side of the cell it lies on (-1: none)}],
    "solid": bit mask of the sides that fully hide the neighbour}."""
    if state == AIR:
        return {"quads": [], "solid": 0}
    quads = _official(state, chain) or _simple(state, chain)
    solid = 0
    for q in quads:
        if q["cull"] >= 0 and not solid >> q["cull"] & 1 and _covers(q) and _opaque(q["tex"], chain):
            solid |= 1 << q["cull"]
    return {"quads": quads, "solid": solid}


def _opaque(name: str, chain: TextureChain) -> bool:
    tex = chain.get(name) if name else None
    return tex is None or min(tex.rgba[3::4]) >= 250


def _axis(side: int) -> int:
    return next(i for i, v in enumerate(_NORMAL[side]) if v)


def _covers(q) -> bool:
    return all(min(q["pos"][i::3]) <= 0.001 and max(q["pos"][i::3]) >= 0.999
               for i in range(3) if i != _axis(q["cull"]))


def _on_side(pos, side: int) -> int:
    """`side` when the quad lies flat on that side of the cell, else -1."""
    axis = _axis(side)
    want = 1.0 if _NORMAL[side][axis] > 0 else 0.0
    return side if all(abs(v - want) < 0.001 for v in pos[axis::3]) else -1


def _corners(box: Box, face: str):
    (x, y, z), a, b, (u0, v0, u1, v1) = _face_geometry(box, face)
    pos = []
    for s, t in ((0, 0), (1, 0), (1, 1), (0, 1)):
        pos += [(x + s * a[0] + t * b[0]) / 16, (y + s * a[1] + t * b[1]) / 16, (z + s * a[2] + t * b[2]) / 16]
    return pos, [u0, v0, u1, v0, u1, v1, u0, v1]


def _turn_uv(uv, quarter_turns: int):
    pairs = [uv[i:i + 2] for i in range(0, 8, 2)]
    return [c for i in range(4) for c in pairs[(i - quarter_turns) % 4]]


def _simple(state: str, chain: TextureChain) -> List[dict]:
    boxes = model_for(state, chain)
    if boxes is None:                                # no texture anywhere: a flat colour
        flat = chain.color_for_block(state.partition("[")[0])
        boxes = [Box((0, 0, 0), (16, 16, 16), {f: "" for f in FACES}, {f: flat for f in FACES})]
    out = []
    for box in boxes:
        for side, face in enumerate(FACES):
            if face not in box.faces:
                continue
            pos, uv = _corners(box, face)
            if box.rot.get(face):
                uv = _turn_uv(uv, box.rot[face])
            tex, tint = box.faces[face], (box.tint or {}).get(face)
            if tex and chain.get(tex) is None:
                tint, tex = chain.color_for_block(tex.replace("block/", "minecraft:")), ""
            out.append({"pos": pos, "uv": [c / 16 for c in uv], "tex": tex, "tint": list(tint or (255, 255, 255)),
                        "face": side, "cull": _on_side(pos, side)})
    return out


# --- Minecraft's own models ---------------------------------------------------------------------
def _official(state: str, chain: TextureChain) -> Optional[List[dict]]:
    name, props = parse_state(state)
    space, _, short = name.partition(":")
    data = chain.json(f"blockstates/{short}.json") if space == "minecraft" else None
    if data is None:
        return None
    out: List[dict] = []
    for part in _parts(data, props):
        out += _model_quads(part, chain)
    return out or None


def _parts(data: dict, props: Dict[str, str]) -> List[dict]:
    """The models (with their rotation) that the block state file gives to these properties."""
    def first(v):
        return v[0] if isinstance(v, list) else v
    if "variants" not in data:
        return [first(p["apply"]) for p in data.get("multipart", []) if _when(p.get("when"), props)]
    best, score = None, -1
    for key, value in data["variants"].items():
        want = dict(p.split("=", 1) for p in key.split(",") if "=" in p)
        if any(k in props and props[k] != v for k, v in want.items()):
            continue
        usual = sum(v in _USUAL.get(k, ()) for k, v in want.items() if k not in props)
        if usual > score:
            best, score = value, usual
    return [first(best)] if best else []


def _when(cond, props) -> bool:
    if not cond:
        return True
    if "OR" in cond:
        return any(_when(c, props) for c in cond["OR"])
    if "AND" in cond:
        return all(_when(c, props) for c in cond["AND"])
    for key, value in cond.items():
        have = (props[key],) if key in props else _USUAL.get(key, ("false",))
        if not any(h in str(value).lower().split("|") for h in have):
            return False
    return True


def _resolve(model: str, chain: TextureChain):
    """(elements, textures) of a model, parents included."""
    textures, elements = {}, None
    for _ in range(12):
        data = chain.json(f"models/{model.partition(':')[2] or model}.json")
        if data is None:
            break
        for k, v in (data.get("textures") or {}).items():
            textures.setdefault(k, v.get("sprite") if isinstance(v, dict) else v)
        if elements is None and data.get("elements"):
            elements = data["elements"]
        if "parent" not in data:
            break
        model = data["parent"]
    return elements or [], textures


def _texture(ref, textures) -> Optional[str]:
    for _ in range(12):
        if not isinstance(ref, str):
            return None
        if not ref.startswith("#"):
            return ref.partition(":")[2] or ref
        ref = textures.get(ref[1:])
    return None


def _spin(p, axis: int, degrees: float, origin, rescale: bool):
    i, j = ((1, 2), (2, 0), (0, 1))[axis]
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    a, b = p[i] - origin[i], p[j] - origin[j]
    k = 1 / max(abs(c), abs(s)) if rescale else 1
    q = list(p)
    q[i], q[j] = origin[i] + (a * c - b * s) * k, origin[j] + (a * s + b * c) * k
    return q


def _quarter(p, x: int, y: int, z: int = 0):
    """Turn a direction around the middle of the cell: z, then x, then y quarter turns."""
    a, b, c = p
    for _ in range(z):
        a, b = b, -a
    for _ in range(x):
        b, c = c, -b
    for _ in range(y):
        a, c = -c, a
    return a, b, c


def _model_quads(part: dict, chain: TextureChain) -> List[dict]:
    elements, textures = _resolve(part.get("model", ""), chain)
    qx, qy, qz = (int(part.get(k, 0)) // 90 % 4 for k in "xyz")
    out = []
    for el in elements:
        box, rot = Box(el["from"], el["to"], {}), el.get("rotation")
        for face, f in el.get("faces", {}).items():
            tex = _texture(f.get("texture"), textures)
            if face not in FACES or tex is None or chain.get(tex) is None:
                continue
            pos, uv = _corners(box, face)
            if "uv" in f:
                u0, v0, u1, v1 = f["uv"]
                uv = [u0, v0, u1, v0, u1, v1, u0, v1]
            uv = _turn_uv(uv, int(f.get("rotation", 0)) // 90)
            points = [pos[i:i + 3] for i in range(0, 12, 3)]
            if rot:
                origin = [o / 16 for o in rot.get("origin", (8, 8, 8))]
                spins = [("xyz".index(rot["axis"]), rot.get("angle", 0))] if "axis" in rot else \
                        [(i, rot[k]) for i, k in enumerate("xyz") if rot.get(k)]
                for axis, angle in spins:
                    points = [_spin(p, axis, angle, origin, bool(rot.get("rescale"))) for p in points]
            side = FACES.index(face)
            if qx or qy or qz:
                points = [[v + 0.5 for v in _quarter([v - 0.5 for v in p], qx, qy, qz)] for p in points]
                side = _NORMAL.index(_quarter(_NORMAL[side], qx, qy, qz))
                if part.get("uvlock") and not rot:
                    uv = [16 * c for p in points for c in _flat_uv(p, side)]
            pos = [round(v, 5) for p in points for v in p]
            tint = _tint_for(tex.split("/", 1)[-1], chain)
            if tint is None and "tintindex" in f and _grey(tex, chain):
                tint = GRASS_TINT
            lit = side if el.get("shade", True) and "shade_direction_override" not in el else 0
            out.append({"pos": pos, "uv": [c / 16 for c in uv], "tex": tex, "tint": list(tint or (255, 255, 255)),
                        "face": lit, "cull": -1 if rot else _on_side(pos, side)})
    return out


def _flat_uv(p, side: int):
    x, y, z = p
    return ((x, z), (x, 1 - z), (1 - x, 1 - y), (x, 1 - y), (1 - z, 1 - y), (z, 1 - y))[side]


def _grey(tex: str, chain: TextureChain) -> bool:
    r, g, b, _ = chain.get(tex).average()
    return max(r, g, b) - min(r, g, b) < 25
