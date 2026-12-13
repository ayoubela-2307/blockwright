"""Block light, as the game spreads it: find the dark corners where monsters appear, and light them.

    light.dark(b)                    # indoor cells at light 0
    light.brighten(b)                # lanterns where they are missing
"""
from collections import deque
from typing import Dict, List, Optional, Tuple

from .blockstate import AIR, normalize, parse_state
from .build import Build
from .connect import is_full
from .physics import OPPOSITE, SIDES, full_faces, holds, name, passable

Pos = Tuple[int, int, int]
LEVELS = {
    "lantern": 15, "campfire": 15, "glowstone": 15, "sea_lantern": 15, "shroomlight": 15, "jack_o_lantern": 15, "lava": 15, "fire": 15,
    "beacon": 15, "conduit": 15, "ochre_froglight": 15, "verdant_froglight": 15, "pearlescent_froglight": 15, "end_rod": 14, "torch": 14,
    "wall_torch": 14, "copper_torch": 14, "copper_wall_torch": 14, "soul_lantern": 10, "soul_torch": 10, "soul_wall_torch": 10,
    "soul_campfire": 10, "soul_fire": 10, "crying_obsidian": 10, "redstone_torch": 7, "redstone_wall_torch": 7, "glow_lichen": 7,
    "enchanting_table": 7, "ender_chest": 7, "amethyst_cluster": 5, "large_amethyst_bud": 4, "magma_block": 3, "medium_amethyst_bud": 2,
    "firefly_bush": 2, "brewing_stand": 1, "small_amethyst_bud": 1}
_SEES = ("_leaves", "water")                         # one level lost, no more


def level(state: str) -> int:
    """The light a block gives, 0 to 15."""
    n, props = name(state), parse_state(state)[1]
    if n.endswith("candle"):
        return 3 * int(props.get("candles", "1")) if props.get("lit") == "true" else 0
    if n.endswith("candle_cake"):
        return 3 if props.get("lit") == "true" else 0
    if n.endswith("copper_bulb"):
        if props.get("lit") != "true":
            return 0
        return 12 if "exposed" in n else 8 if "weathered" in n else 4 if "oxidized" in n else 15
    if n in ("furnace", "smoker", "blast_furnace", "redstone_lamp"):
        return (15 if n == "redstone_lamp" else 13) if props.get("lit") == "true" else 0
    if n.endswith("copper_lantern"):
        return 15
    if n.startswith("cave_vines"):
        return 14 if props.get("berries") == "true" else 0
    if n == "light":
        return int(props.get("level", "15"))
    return 0 if props.get("lit") == "false" else LEVELS.get(n, 0)


def _spread(blocks, light: Dict[Pos, int], sources) -> None:
    """Add the light of `sources` {cell: level} to `light`."""
    rings: List[list] = [[] for _ in range(16)]
    for p, v in sources.items():
        if v > light.get(p, 0):
            light[p] = v
            rings[v].append(p)
    for v in range(15, 1, -1):
        for p in rings[v]:
            if light.get(p) != v:
                continue
            here = blocks.get(p, AIR)
            closed = full_faces(here) if len(full_faces(here)) < 6 else ()      # a glowing block lets its own light out
            for side, (dx, dy, dz) in SIDES.items():
                if side in closed:
                    continue
                q = (p[0] + dx, p[1] + dy, p[2] + dz)
                if light.get(q, 0) >= v - 1:
                    continue
                s = blocks.get(q, AIR)
                if s != AIR and OPPOSITE[side] in full_faces(s) and not _clear(s):
                    continue
                light[q] = v - 1
                rings[v - 1].append(q)


def _clear(state: str) -> bool:
    n = name(state)
    return "glass" in n and n != "tinted_glass" or n.endswith(_SEES) or n in ("ice", "frosted_ice", "slime_block", "honey_block", "barrier")


def levels(build: Build) -> Dict[Pos, int]:
    """Block light of every lit cell (daylight left out: it goes at night)."""
    blocks = {p: s for p, s in build.blocks.items() if s != AIR}
    out: Dict[Pos, int] = {}
    cache: Dict[str, int] = {}
    sources = {}
    for p, s in blocks.items():
        if s not in cache:
            cache[s] = level(s)
        if cache[s]:
            sources[p] = cache[s]
    _spread(blocks, out, sources)
    return out


def _tree(state: str) -> bool:
    n = name(state)
    return n.endswith(("_leaves", "_wood")) and not n.startswith("stripped_") or n.endswith("_log") and "axis=y" in state and not n.startswith("stripped_") \
        or n in ("mangrove_roots", "muddy_mangrove_roots", "azalea", "flowering_azalea")


def _indoor_floor(blocks) -> List[Pos]:
    """The cells where a monster could stand inside a building or a cellar: a solid floor, two free
    cells, a ceiling, and walls on three sides at least."""
    out = []
    top: Dict[Tuple[int, int], int] = {}
    for x, y, z in blocks:
        if y > top.get((x, z), -10 ** 6):
            top[(x, z)] = y
    for (x, y, z), s in blocks.items():
        if "up" not in full_faces(s) or name(s).endswith(("_trapdoor", "glass", "grass_block")):
            continue
        p = (x, y + 1, z)
        own = name(blocks.get(p, AIR))
        if not passable(blocks.get(p, AIR)) or not passable(blocks.get((x, y + 2, z), AIR)) or own.endswith(("_trapdoor", "vine", "_door", "ladder")):
            continue
        yy = y + 3
        while yy <= min(top[(x, z)], y + 40) and passable(blocks.get((x, yy, z), AIR)):
            yy += 1
        roof = blocks.get((x, yy, z), AIR)
        if yy > top[(x, z)] or passable(roof) or _tree(roof):
            continue
        walls, open_air = 0, False
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for k in range(1, 28):
                if k <= 3 and top.get((x + dx * k, z + dz * k), -10 ** 6) < y + 3:
                    open_air = True                  # a recess in an outer wall, a porch
                    break
                c = blocks.get((x + dx * k, y + 2, z + dz * k))
                if c is not None and (not passable(c) or "_door" in c) and not _tree(c):
                    walls += 1
                    break
        if walls >= 3 and not open_air:
            out.append(p)
    return out


def dark(build: Build, light: Optional[Dict[Pos, int]] = None) -> List[Pos]:
    """Indoor cells at light 0: at night, and in closed rooms by day too, monsters appear there."""
    blocks = {p: s for p, s in build.blocks.items() if s != AIR}
    light = levels(build) if light is None else light
    return sorted(p for p in _indoor_floor(blocks) if not light.get(p))


def rooms(cells) -> List[List[Pos]]:
    """Cells that touch, on the same layer or a step apart, biggest group first."""
    left, out = set(cells), []
    while left:
        start = left.pop()
        group, todo = [start], deque([start])
        while todo:
            x, y, z = todo.popleft()
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for dy in (0, 1, -1):
                    q = (x + dx, y + dy, z + dz)
                    if q in left:
                        left.discard(q)
                        group.append(q)
                        todo.append(q)
        out.append(sorted(group))
    return sorted(out, key=lambda g: (-len(g), g[0]))


def brighten(build: Build, lamp: str = "lantern", area=None, limit: int = 400) -> int:
    """Hang a lamp in every dark indoor place until none is left: from the ceiling (on a chain when it is
    high), else on the floor in a corner. lamp: lantern, soul_lantern (keeps ice), a copper lantern, or a
    torch. area=((x0, y0, z0), (x1, y1, z1)): only there. Call it last, after the furniture. Returns
    the number of lamps added."""
    blocks = build.blocks
    solid = {p: s for p, s in blocks.items() if s != AIR}
    light = levels(build)
    hangs, added, tried = lamp.endswith("lantern"), 0, set()
    floor = _indoor_floor(solid)
    if area is not None:
        lo, hi = [min(a, b) for a, b in zip(*area)], [max(a, b) for a, b in zip(*area)]
        floor = [p for p in floor if all(lo[i] <= p[i] <= hi[i] for i in range(3))]

    def put(p, state):
        build.blocks[p] = solid[p] = normalize(state)

    def near_door(p):
        return any("_door" in solid.get((p[0] + i, p[1] + j, p[2] + k), "") for i in (-1, 0, 1) for j in (0, 1) for k in (-1, 0, 1))

    def hang(p) -> Optional[Pos]:
        x, y, z = p
        yy = y + 2
        while yy < y + 24 and solid.get((x, yy, z), AIR) == AIR:
            yy += 1
        if yy - 1 < y + 2 or not holds(solid.get((x, yy, z), AIR), "down"):
            return None
        at = min(yy - 1, y + 3)
        for k in range(at + 1, yy):
            put((x, k, z), "iron_chain[axis=y]")
        put((x, at, z), f"{lamp}[hanging=true]")
        return x, at, z

    def _passage(p):
        x, y, z = p
        shut = [not passable(solid.get((x + dx, y, z + dz), AIR)) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        return shut[0] and shut[1] or shut[2] and shut[3]

    def stand(p) -> Optional[Pos]:
        x, y, z = p
        if solid.get(p, AIR) != AIR or near_door(p) or not holds(solid.get((x, y - 1, z), AIR), "up"):
            return None
        sides = sum(not passable(solid.get((x + dx, y, z + dz), AIR)) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if not sides or sides == 2 and _passage(p):  # never in the way: against a wall or in a dead end
            return None
        put(p, f"{lamp}[hanging=false]" if hangs else lamp)
        return p
    while added < limit:
        black = [p for p in floor if not light.get(p) and p not in tried]
        if not black:
            break
        for group in rooms(black):
            if all(light.get(p) for p in group):
                continue
            mid = [sum(p[i] for p in group) / len(group) for i in range(3)]
            order = sorted(group, key=lambda p: (sum((p[i] - mid[i]) ** 2 for i in range(3)), p))
            at = next(filter(None, map(hang, order[:60])), None) if hangs else None
            at = at or next(filter(None, map(stand, sorted(order[:200], key=lambda p: -sum(
                not passable(solid.get((p[0] + dx, p[1], p[2] + dz), AIR)) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))))), None)
            if at is None:                           # no room for a lamp: lichen on the floor glows and is walked over
                at = next((p for p in order if solid.get(p, AIR) == AIR and is_full(solid.get((p[0], p[1] - 1, p[2]), AIR))), None)
                if at is None:
                    tried.update(group)
                    continue
                put(at, "glow_lichen[down=true]")
            added += 1
            _spread(solid, light, {at: level(solid[at])})
            if added >= limit:
                break
    return added
