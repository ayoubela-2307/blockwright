"""Measure a build the way a viewer sees it: facade relief, small detail, glazing, roof,
materials by role, interior. Use it on schematics you admire (or the user's own, to match
their style) and on your own build, then compare the numbers.

    print(report(study(load("house.litematic"))))
"""
import collections
from typing import Dict, Optional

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


def _trunks(build: Build) -> set:
    """The logs of the trees of a garden: pieces of bark wood with leaves all around, apart from any house."""
    wood = {p for p, s in build.blocks.items() if _short(s).endswith(("_wood", "_log")) and not _short(s).startswith("stripped_")}
    near = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if (i, j, k) != (0, 0, 0)]
    found = set()
    while wood:
        piece, leafy = [wood.pop()], 0
        for x, y, z in piece:
            around = [(x + i, y + j, z + k) for i, j, k in near]
            leafy += any(build.blocks.get(c, AIR).partition("[")[0].endswith("_leaves") for c in around)
            for c in around:
                if c in wood:
                    wood.remove(c)
                    piece.append(c)
        if leafy >= 0.25 * len(piece):
            found.update(piece)
    return found


def study(build: Build) -> Dict:
    """The measures, as a dict (shares are percentages). See report()."""
    from .connect import is_full
    full_of: Dict[str, bool] = {}
    cells, plants, ground, trunks = {}, 0, set(), _trunks(build)
    for p, state in build.blocks.items():
        s = _short(state)
        if state == AIR or s in _SKIP or p in trunks:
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


def contrast(build: Build, pack=None, area=None) -> Optional[dict]:
    """Does the roof stand out from the walls? {"roof": (main material, lightness), "walls": (...),
    "gap": difference in lightness, "hue": difference in colour, "enough": gap of 40 or clearly another
    colour, "light": share of light blocks on each side, "where"}. None without a pitched roof.
    area=(x0, z0, x1, z1): one building of a scene."""
    from .paint import _rgb
    cells, tops = {}, {}
    for (x, y, z), state in build.blocks.items():
        s = _short(state)
        if state == AIR or s in _SKIP or s in _GROUND or _plant(s) or s.endswith("_wood") and not s.startswith("stripped_"):
            continue
        if area is not None and not (min(area[0], area[2]) <= x <= max(area[0], area[2]) and min(area[1], area[3]) <= z <= max(area[1], area[3])):
            continue
        cells[(x, y, z)] = state
        if y > tops.get((x, z), -10 ** 6):
            tops[(x, z)] = y
    slope = {p for p in cells if tops[(p[0], p[2])] == p[1] and _short(cells[p]).endswith(("_stairs", "_slab"))}
    slope = {p for p in slope if sum((p[0] + i, p[1] + j, p[2] + k) in slope for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)) >= 5}
    if len(slope) < 30:
        return None
    families = {_family(_short(cells[p])) for p in slope}
    eaves = sorted(p[1] for p in slope)[len(slope) // 10]
    under = {(p[0], p[2]) for p in slope}            # the house alone, from the ground up: no plot, no rocks
    level: Dict[tuple, int] = {}
    for (x, y, z), state in build.blocks.items():
        if _short(state) in _GROUND and y < eaves and y > level.get((x, z), -10 ** 6):
            level[(x, z)] = y
    around = sorted(level[c] for c in {(x + i, z + k) for x, z in under for i in (-2, 0, 2) for k in (-2, 0, 2)} if c in level)
    ground = around[len(around) // 2] if around else min(p[1] for p in cells) - 1
    sides, walls = {}, collections.Counter()
    for facing, axis, sign in (("west", 0, 1), ("east", 0, -1), ("north", 2, 1), ("south", 2, -1)):
        hit = {}
        for p in cells:
            if p[1] <= ground or (p[0], p[2]) not in under:
                continue
            k, d = (p[2 - axis], p[1]), p[axis] * sign
            if k not in hit or d < hit[k][0]:
                hit[k] = (d, p)
        face = [cells[p] for _, p in hit.values() if p not in slope and _family(_short(cells[p])) not in families and "glass" not in cells[p]
                and not _short(cells[p]).endswith(("_fence", "_trapdoor", "_door", "_button", "_sign", "_banner", "lantern", "_fence_gate"))]
        sides[facing] = face
        walls.update(block_id(s) for s in face)
    if sum(walls.values()) < 30:
        return None

    def mean(counter):
        total, rgb = 0, [0.0, 0.0, 0.0]
        for s, n in counter.items():
            try:
                c = _rgb(s, pack)
            except ValueError:
                continue
            total += n
            rgb = [a + n * b for a, b in zip(rgb, c)]
        return [v / total for v in rgb] if total else None
    roof = collections.Counter(block_id(cells[p]) for p in slope)
    a, b = mean(roof), mean(walls)
    if a is None or b is None:
        return None

    def light(c):
        return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

    def tint(c):
        m = sum(c) / 3 or 1
        return [v / m for v in c]
    gap = abs(light(a) - light(b))
    hue = round(100 * sum(abs(p - q) for p, q in zip(tint(a), tint(b))) / 2)
    share = {}
    for facing, face in sides.items():
        pale = sum(1 for s in face if (lambda m: m is not None and light(m) >= 150)(mean({block_id(s): 1})))
        share[facing] = round(100 * pale / len(face)) if face else 0
    by_family = collections.Counter()
    for s, n in roof.items():
        by_family[_family(_short(s))] += n
    main = collections.Counter()
    for s, n in walls.items():
        main[_family(_short(s))] += n
    where = min(p for p in slope if p[1] >= eaves)
    return {"roof": (by_family.most_common(1)[0][0], round(light(a))), "walls": (main.most_common(1)[0][0], round(light(b))), "gap": round(gap), "hue": hue,
            "enough": gap >= 40 or hue >= 25, "light": share, "where": where}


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
