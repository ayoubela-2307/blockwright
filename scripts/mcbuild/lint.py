"""Automatic critique: the problems that make a build look like an "AI build" or break
in game, found without looking at a picture.

    for issue in lint(build): print(issue.kind, issue.message)

Kinds: flat_wall, flat_roof, floating, unknown_block, log_infill, door_step, door_blocked. Issues are advice: a modern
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
              + _log_infill(blocks) + _doors(blocks, kind))
    return sorted(issues, key=lambda i: (i.kind, i.where))
