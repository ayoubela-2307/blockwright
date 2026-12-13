"""Automatic critique: the problems that make a build look like an "AI build" or break
in game, found without looking at a picture.

    for issue in lint(build): print(issue.kind, issue.message)

Kinds: flat_wall, flat_roof, floating, unknown_block, log_infill, door_step, door_blocked, unreachable, would_drop. Issues are advice: a modern
house may have a flat roof on purpose.
"""
from collections import deque
from typing import List, NamedTuple, Tuple

from .blockstate import AIR, block_id
from .build import Build

FLAT_WALL_MIN = 30
FLAT_ROOF_MIN = 49
DOMINANT_SHARE = 0.98          # "one material": local noise can reach ~95% on small walls
# Terrain and plants: never reported as flat walls or roofs.
NATURAL_IDS = {"minecraft:" + n for n in (
    "stone", "deepslate", "tuff", "andesite", "diorite", "granite", "calcite", "bedrock", "dripstone_block",
    "grass_block", "dirt", "coarse_dirt", "rooted_dirt", "podzol", "mycelium", "dirt_path", "farmland",
    "mud", "sand", "red_sand", "gravel", "clay", "water", "lava", "snow", "powder_snow", "ice",
    "packed_ice", "blue_ice", "netherrack", "end_stone", "moss_block", "moss_carpet", "short_grass",
    "tall_grass", "mangrove_roots", "muddy_mangrove_roots", "soul_sand", "soul_soil")}
NATURAL_SUFFIXES = ("_leaves", "_log", "_wood", "_stem", "_hyphae", "_ore")
# Real blocks drawn as block entities (no render model): never "unknown".
ENTITY_SUFFIXES = ("chest", "_sign", "_hanging_sign", "_banner", "_skull", "_head", "shulker_box",
                   "_bed", "fire", "portal", "_spawner", "_pot", "dripstone", "_gateway")
ENTITY_IDS = {"minecraft:" + n for n in (
    "iron_chain", "bell", "conduit", "vault", "barrier", "light", "structure_void",
    "moving_piston", "piston_head", "spawner", "lectern", "enchanting_table", "end_portal_frame",
    "cave_air", "void_air", "bubble_column", "heavy_core", "creaking_heart", "copper_chest")}
# Blocks touching by a face, an edge or a corner hold together (roof courses touch by edges).
_N26 = tuple((dx, dy, dz) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) if (dx, dy, dz) != (0, 0, 0))


class Issue(NamedTuple):
    kind: str
    message: str
    where: Tuple[int, int, int]


def _natural(bid: str) -> bool:
    return bid in NATURAL_IDS or bid.endswith(NATURAL_SUFFIXES)


class _Kind:
    """Per-state cache: a build has few distinct states but many blocks."""

    def __init__(self):
        from .connect import is_full
        self._is_full = is_full
        self.cache = {}

    def __call__(self, state):
        k = self.cache.get(state)
        if k is None:
            bid = block_id(state)
            k = self.cache[state] = (bid, (not _natural(bid)) and self._is_full(state))
        return k


def _regions(cells, neighbours):
    """Connected regions of a set of cells (BFS, deterministic order)."""
    left = set(cells)
    for start in sorted(cells):
        if start not in left:
            continue
        left.discard(start)
        region = [start]
        queue = deque([start])
        while queue:
            c = queue.popleft()
            for n in neighbours(c):
                if n in left:
                    left.discard(n)
                    region.append(n)
                    queue.append(n)
        yield region


def _flat_walls(blocks, kind) -> List[Issue]:
    """A face of >= FLAT_WALL_MIN exposed full cells in one vertical plane where a single
    block makes >= DOMINANT_SHARE of the cells: no texture, no depth."""
    issues = []
    for axis in (0, 2):
        for side in (-1, 1):
            planes = {}
            for p, s in blocks.items():
                if not kind(s)[1]:
                    continue
                q = (p[0] + side, p[1], p[2]) if axis == 0 else (p[0], p[1], p[2] + side)
                if q not in blocks:
                    planes.setdefault(p[axis], set()).add(p)
            other = 2 - axis

            def nb(c, other=other):
                for dy, do in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = list(c)
                    q[1] += dy
                    q[other] += do
                    yield tuple(q)
            for _, cells in sorted(planes.items()):
                if len(cells) < FLAT_WALL_MIN:
                    continue
                for region in _regions(cells, nb):
                    if len(region) < FLAT_WALL_MIN:
                        continue
                    counts = {}
                    for c in region:
                        bid = block_id(blocks[c])
                        counts[bid] = counts.get(bid, 0) + 1
                    bid, top = max(sorted(counts.items()), key=lambda kv: kv[1])
                    if top / len(region) >= DOMINANT_SHARE:
                        face = {(0, -1): "west", (0, 1): "east", (2, -1): "north", (2, 1): "south"}[(axis, side)]
                        where = min(region)
                        issues.append(Issue("flat_wall", f"{len(region)}-cell {face}-facing wall at {where} is "
                                            f"{round(100 * top / len(region))}% {bid}: mix materials or add depth",
                                            where))
    return issues


LOG_INFILL_MIN = 12


def _bark_log(state: str) -> bool:
    bid = block_id(state)
    if "stripped_" in bid or not bid.endswith(("_log", "_stem")):
        return False
    return "axis=x" in state or "axis=z" in state


def _log_infill(blocks) -> List[Issue]:
    """Walls made of horizontal bark logs: logs read well as a frame (posts and beams),
    never as a whole panel. A region of exposed horizontal logs with a solid interior."""
    issues = []
    for axis in (0, 2):
        for side in (-1, 1):
            cells = set()
            for p, s in blocks.items():
                if not _bark_log(s):
                    continue
                q = (p[0] + side, p[1], p[2]) if axis == 0 else (p[0], p[1], p[2] + side)
                if q not in blocks:
                    cells.add(p)
            other = 2 - axis

            def nb(c, other=other):
                for dy, do in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = list(c)
                    q[1] += dy
                    q[other] += do
                    yield tuple(q)
            for region in _regions(cells, nb):
                if len(region) < LOG_INFILL_MIN:
                    continue
                rs = set(region)
                inner = sum(1 for c in region if all(n in rs for n in nb(c)))
                if inner >= 4:
                    where = min(region)
                    issues.append(Issue("log_infill", f"{len(region)} horizontal {block_id(blocks[where])} cells "
                                        f"fill a wall panel at {where}: use logs only for the frame (posts, "
                                        f"beams) and planks or a Material as infill", where))
    return issues


_DOOR_DIRS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


def _doors(blocks, kind) -> List[Issue]:
    """Doors you cannot walk through: blocked at head or foot height, or a one-block jump."""
    issues = []
    for (x, y, z), s in blocks.items():
        bid = block_id(s)
        if not bid.endswith("_door") or "half=lower" not in s:
            continue
        facing = next((f for f in _DOOR_DIRS if f"facing={f}" in s), None)
        if facing is None:
            continue
        fx, fz = _DOOR_DIRS[facing]
        for sign, side in ((-1, "outside"), (1, "inside")):
            cx, cz = x + sign * fx, z + sign * fz
            here, head = blocks.get((cx, y, cz)), blocks.get((cx, y + 1, cz))
            if any(c is not None and kind(c)[1] or (c is not None and _natural(block_id(c))
                                                     and block_id(c) not in ("minecraft:short_grass",
                                                                             "minecraft:tall_grass"))
                   for c in (here, head)):
                issues.append(Issue("door_blocked", f"door at {(x, y, z)} is blocked on the {side}", (x, y, z)))
            elif (cx, y - 1, cz) not in blocks and (cx, y - 2, cz) in blocks:
                issues.append(Issue("door_step", f"door at {(x, y, z)} is a block above the ground on the "
                                    f"{side}: add a stair (elements.door(..., step=...))", (x, y, z)))
    return issues


def _unreachable(blocks, kind) -> List[Issue]:
    """Doors that nobody can get to on foot from outside: no stairs, furniture in the way..."""
    doors = [(p, s) for p, s in blocks.items() if block_id(s).endswith("_door") and "half=lower" in s and s.find("iron") < 0]
    if not doors:
        return []
    from .connect import is_full
    thin = ("_carpet", "_button", "_sign", "torch", "_door", "_pressure_plate", "_banner", "ladder", "vine", "rail", "_fence_gate", "_petals",
            "flower", "fern", "short_grass", "tall_grass", "_tulip", "daisy", "poppy", "snow", "leaf_litter", "cornflower", "lever", "bluet",
            "allium", "lantern", "chain", "_sapling", "wheat", "bush", "scaffolding", "lily_of_the_valley", "dandelion", "orchid", "lilac", "peony")
    cache = {}

    def free(p):                                     # a body goes through
        s = blocks.get(p)
        if s is None:
            return True
        if s not in cache:
            short = block_id(s)[10:]
            cache[s] = short.endswith(thin) or short.startswith("snow[") or "_trapdoor" in short and "open=true" in s or "potted" in short
        return cache[s]

    def holds(p):                                    # feet rest on it, or climb it
        s = blocks.get(p)
        return s is not None and not free(p) and not block_id(s).endswith(("_fence", "_wall", "_pane", "water"))

    def climbs(p):
        s = blocks.get(p)
        return s is not None and block_id(s).endswith(("ladder", "scaffolding", "vine"))

    def stands(p):
        x, y, z = p
        s = blocks.get(p)
        low = s is not None and not is_full(s) and block_id(s).endswith(("_slab", "_stairs", "_bed", "farmland", "dirt_path"))
        return (free(p) or low and "type=double" not in s) and free((x, y + 1, z)) and (low or climbs(p) or holds((x, y - 1, z)))
    tops = {}                                        # people arrive on open ground, under the sky
    for x, y, z in blocks:
        if (x, z) not in tops or y > tops[(x, z)]:
            tops[(x, z)] = y
    low_door = min(p[1] for p, _ in doors)
    soil = {"grass_block", "dirt", "coarse_dirt", "rooted_dirt", "podzol", "mycelium", "dirt_path", "mud", "sand", "red_sand", "gravel",
            "snow_block", "moss_block", "pale_moss_block", "netherrack", "crimson_nylium", "warped_nylium", "soul_sand", "soul_soil", "end_stone"}
    start = []
    for (x, z), y in tops.items():
        while y > -64 and free((x, y, z)) and (x, y, z) in blocks:
            y -= 1                                   # through grass and flowers
        s = blocks.get((x, y, z))
        if s is not None and (block_id(s)[10:] in soil or y < low_door):
            start += [c for c in ((x, y + 1, z), (x, y, z)) if stands(c)]
    if not start:
        return []
    seen, todo = set(start), deque(start)
    while todo:
        x, y, z = todo.popleft()
        near = [(x + dx, y + dy, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)) for dy in (0, 1, -1, -2, -3)]
        near += [(x, y + 1, z), (x, y - 1, z)]
        for q in near:
            if q in seen or not stands(q):
                continue
            if q[1] > y and not free((x, y + 2, z)):   # no room to jump
                continue
            if q[1] < y and (q[0], q[2]) != (x, z) and not all(free((q[0], yy, q[2])) for yy in range(q[1] + 1, y + 2)):
                continue
            if (q[0], q[2]) == (x, z) and not (climbs(q) or climbs((x, y, z)) or q[1] < y):
                continue
            seen.add(q)
            todo.append(q)
    issues = []
    for (x, y, z), s in doors:
        if (x, y, z) not in seen:
            issues.append(Issue("unreachable", f"nobody can walk to the door at {(x, y, z)} from outside: check the stairs, the "
                                "landing and the furniture on the way", (x, y, z)))
    return issues


def _would_drop(blocks, kind) -> List[Issue]:
    """Blocks that the game breaks or changes as soon as something moves next to them."""
    issues = []
    for (x, y, z), s in blocks.items():
        short = block_id(s)[10:]
        why = None
        if short.endswith("lantern") and short not in ("sea_lantern", "jack_o_lantern"):
            hung = "hanging=true" in s
            rest = blocks.get((x, y + 1 if hung else y - 1, z))
            if rest is None or hung and "_slab[type=top" in rest or not hung and "_slab[type=bottom" in rest:
                why = "has nothing to hang from" if hung else "stands on nothing"
        elif short.startswith(("dirt_path", "farmland")) and kind(blocks.get((x, y + 1, z), AIR))[1]:
            why = "turns into dirt under a full block"
        if why:
            issues.append(Issue("would_drop", f"{short.partition('[')[0]} at {(x, y, z)} {why}", (x, y, z)))
    return issues


def _flat_roofs(blocks, kind, min_y) -> List[Issue]:
    """Flat tops open to the sky (nothing above them in their column)."""
    top = {}
    for (x, y, z) in blocks:
        if y > top.get((x, z), y - 1):
            top[(x, z)] = y
    groups = {}
    for (x, z), y in top.items():
        s = blocks[(x, y, z)]
        bid, counted = kind(s)
        if y >= min_y + 3 and counted:
            groups.setdefault((y, bid), set()).add((x, y, z))

    def nb(c):
        x, y, z = c
        return ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1))
    issues = []
    for (_, bid), cells in sorted(groups.items()):
        if len(cells) < FLAT_ROOF_MIN:
            continue
        for region in _regions(cells, nb):
            if len(region) >= FLAT_ROOF_MIN:
                where = min(region)
                issues.append(Issue("flat_roof", f"{len(region)} cells of {bid} form a flat top at y={where[1]}: "
                                    "use a pitched roof unless the style wants it flat", where))
    return issues


def _floating(blocks, min_y) -> List[Issue]:
    solid = {p for p, s in blocks.items() if s != AIR}

    def nb(c):
        x, y, z = c
        return ((x + dx, y + dy, z + dz) for dx, dy, dz in _N26)
    issues = []
    for region in _regions(solid, nb):
        if min(p[1] for p in region) > min_y:
            where = min(region, key=lambda p: (p[1], p))
            n = len(region)
            issues.append(Issue("floating", f"{n} block{'s' if n != 1 else ''} not connected to the ground, "
                                f"lowest at {where}", where))
    return issues


def _unknown(blocks, pack=None) -> List[Issue]:
    from .render.models import model_for
    from .render.textures import TextureChain
    from .versions import block_names
    names = set(block_names())
    chain = TextureChain(pack)
    seen = {}
    for p, s in sorted(blocks.items()):
        bid = block_id(s)
        if s == AIR or not bid.startswith("minecraft:") or bid in seen:
            continue
        seen[bid] = p
    issues = []
    for bid, p in sorted(seen.items()):
        if bid.partition(":")[2] in names or bid in ENTITY_IDS or bid.endswith(ENTITY_SUFFIXES):
            continue
        if bid not in chain.fallback and model_for(bid, chain) is None:
            issues.append(Issue("unknown_block", f"{bid} is not a known block (typo?), first at {p}", p))
    return issues


def lint(build: Build, pack=None) -> List[Issue]:
    """All issues, sorted by kind then position. `pack` (a resource pack folder, zip or
    client jar) also counts its blocks as known: blocks newer than the bundled pack."""
    blocks = {p: s for p, s in build.blocks.items() if s != AIR}
    if not blocks:
        return []
    kind = _Kind()
    min_y = min(p[1] for p in blocks)
    issues = (_flat_walls(blocks, kind) + _flat_roofs(blocks, kind, min_y)
              + _floating(blocks, min_y) + _unknown(blocks, pack)
              + _log_infill(blocks) + _doors(blocks, kind) + _unreachable(blocks, kind) + _would_drop(blocks, kind))
    return sorted(issues, key=lambda i: (i.kind, i.where))
