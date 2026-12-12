"""Measure a build the way a viewer sees it: facade relief, small detail, glazing, roof,
materials by role, interior. Use it on schematics you admire (or the user's own, to match
their style) and on your own build, then compare the numbers.

    print(report(study(load("house.litematic"))))
"""
import collections
from typing import Dict

from .blockstate import AIR, block_id
from .build import Build

_SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))
_SKIP = {"air", "cave_air", "void_air", "structure_void", "structure_block", "jigsaw", "barrier", "light"}
_GROUND = {"grass_block", "dirt", "coarse_dirt", "rooted_dirt", "podzol", "dirt_path", "farmland", "sand", "red_sand",
           "gravel", "water", "lava", "mud", "snow_block", "mycelium"}
_PLANT = ("_leaves", "grass", "fern", "flower", "tulip", "daisy", "bluet", "poppy", "dandelion", "cornflower",
          "orchid", "allium", "bush", "sapling", "vine", "azalea", "petals", "leaf_litter", "wheat", "carrots",
          "potatoes", "beetroots", "sugar_cane", "kelp", "moss_carpet", "lily", "lilac", "peony", "snow")
_LIGHT = ("lantern", "torch", "campfire", "glowstone", "shroomlight", "froglight", "candle", "end_rod", "sea_lantern",
          "redstone_lamp", "jack_o_lantern", "copper_bulb")
_FURNITURE = ("_bed", "chest", "barrel", "crafting_table", "furnace", "smoker", "bookshelf", "lectern", "_table",
              "loom", "composter", "cauldron", "brewing_stand", "anvil", "grindstone", "stonecutter", "flower_pot",
              "potted_", "carpet", "pressure_plate", "decorated_pot", "shelf", "bell", "banner", "jukebox",
              "note_block", "item_frame", "candle", "hay_block")


def _short(state: str) -> str:
    return block_id(state).partition(":")[2]


def _plant(s: str) -> bool:
    return s not in _GROUND and any(k in s for k in _PLANT)


def _family(s: str) -> str:
    """spruce_stairs, spruce_slab, spruce_planks -> spruce; logs stay apart."""
    for tail in ("_stairs", "_slab", "_planks", "_wall", "_fence_gate", "_fence", "_trapdoor", "_door", "_button",
                 "_pressure_plate", "s"):
        if s.endswith(tail) and s not in ("glass", "moss"):
            return s[:-len(tail)]
    return s


def _top(counter, n=5):
    total = sum(counter.values()) or 1
    return [(k, round(100 * v / total)) for k, v in counter.most_common(n)]


def study(build: Build) -> Dict:
    """The measures, as a dict (shares are percentages). See report()."""
    from .connect import is_full
    full_of: Dict[str, bool] = {}
    cells, plants, ground = {}, 0, set()
    for p, state in build.blocks.items():
        s = _short(state)
        if state == AIR or s in _SKIP:
            continue
        if _plant(s):
            plants += 1
            continue
        if s in _GROUND:
            ground.add(p)
            continue
        if state not in full_of:
            full_of[state] = is_full(state)
        cells[p] = (s, full_of[state])
    if not cells:
        raise ValueError("nothing built here: only air, ground and plants")
    xs, ys, zs = zip(*cells)
    lo, hi = (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))
    everything = set(cells) | ground

    # facades: the first block met from each side, above any ground in front
    walls, glass, partial, seen = collections.Counter(), 0, 0, 0
    steps = pairs = 0
    for axis in (0, 2):
        other = 2 - axis
        for sign in (1, -1):
            hit = {}
            for p in everything:
                key = (p[other], p[1])
                d = p[axis] * sign
                if key not in hit or d < hit[key][0]:
                    hit[key] = (d, p)
            face = {k: v for k, v in hit.items() if v[1] in cells}
            for (a, y), (d, p) in face.items():
                s, full = cells[p]
                seen += 1
                if "glass" in s:
                    glass += 1
                else:
                    walls[_family(s)] += 1
                    partial += not full
                for k in ((a + 1, y), (a, y + 1)):
                    if k in face and abs(face[k][0] - d) <= 4:
                        pairs += 1
                        steps += face[k][0] != d
    # roof: the highest block of each column, when it is above the middle of the build
    roof, tops = collections.Counter(), {}
    for (x, y, z) in cells:
        if y > tops.get((x, z), lo[1] - 1):
            tops[(x, z)] = y
    middle = (lo[1] + hi[1]) / 2
    roof_cells = {k: y for k, y in tops.items() if y >= middle}
    detail_roof = 0
    for (x, z), y in roof_cells.items():
        s, full = cells[(x, y, z)]
        roof[_family(s)] += 1
        detail_roof += not full
    # interior: air cells with a block above them somewhere and floor right below
    floor = furniture = lights = 0
    for (x, y, z), (s, full) in cells.items():
        if any(k in s for k in _LIGHT):
            lights += 1
        covered = tops[(x, z)] > y + 1
        if covered and any(k in s for k in _FURNITURE):
            furniture += 1
        if covered and full and (x, y + 1, z) not in everything and (x, y + 2, z) not in everything:
            floor += 1
    w, h, l = (hi[i] - lo[i] + 1 for i in range(3))
    states = collections.Counter(s for s, _ in cells.values())

    def pct(a, b):
        return round(100 * a / b) if b else 0
    return {
        "size": (w, h, l), "blocks": len(cells), "kinds": len(states),
        "relief": pct(steps, pairs), "detail": pct(partial, seen), "glass": pct(glass, seen),
        "roof_detail": pct(detail_roof, len(roof_cells)), "walls": _top(walls), "roof": _top(roof, 4),
        "furniture": pct(furniture, floor), "floor": floor,
        "lights": round(1000 * lights / max(1, w * l), 1), "plants": round(100 * plants / max(1, w * l)),
    }


def section(build: Build, axis: str, at: int) -> str:
    """One slice of a build as text, to read how a wall, a roof or an eave is made: one line per
    layer, the top first. axis "x" shows the plane x = at (z runs to the right), "z" the plane
    z = at (x runs to the right). `oak/s`: oak stairs facing south (`^` upside down), `oak_`: slab
    (`'` upper half, `=` double), `oak-`: trapdoor (`|` open), `oak#`: planks, `oakO`: log."""
    if axis not in ("x", "z"):
        raise ValueError("axis must be 'x' or 'z'")
    (x0, y0, z0), (w, h, l) = build.bounds()
    along = range(z0, z0 + l) if axis == "x" else range(x0, x0 + w)
    out = []
    for y in range(y0 + h - 1, y0 - 1, -1):
        row = [_sign(build.get(at, y, a) if axis == "x" else build.get(a, y, at)) for a in along]
        out.append(f"{y:4d} " + " ".join(c.ljust(6) for c in row).rstrip())
    return "\n".join(out)


def _sign(state: str) -> str:
    from .blockstate import parse_state
    if state == AIR:
        return "."
    s, props = _short(state), parse_state(state)[1]
    for tail, mark in (("_stairs", "^" if props.get("half") == "top" else "/"),
                       ("_slab", {"top": "'", "double": "="}.get(props.get("type"), "_")),
                       ("_trapdoor", "|" if props.get("open") == "true" else "-"), ("_planks", "#"), ("_log", "O")):
        if s.endswith(tail):
            words = s[:-len(tail)].split("_")
            name = words[0][:4] if len(words) == 1 else "".join(p[0] for p in words)
            return name + mark + (props.get("facing", "")[:1] if tail == "_stairs" else "")
    return s[:6]


def report(m: Dict) -> str:
    """study() as readable lines."""
    def mats(v):
        return ", ".join(f"{k} {p}%" for k, p in v)
    w, h, l = m["size"]
    return "\n".join((
        f"size {w}x{h}x{l}, {m['blocks']} blocks, {m['kinds']} kinds of block",
        f"facade relief {m['relief']}% (neighbouring cells at different depths)",
        f"small detail {m['detail']}% of facades, {m['roof_detail']}% of the roof (stairs, slabs, trapdoors, fences...)",
        f"glass {m['glass']}% of facades",
        f"facades: {mats(m['walls'])}",
        f"roof: {mats(m['roof'])}",
        f"interior: {m['floor']} walkable cells, {m['furniture']} furnishings per 100",
        f"lights {m['lights']} per 1000 ground cells, plants {m['plants']} per 100"))
