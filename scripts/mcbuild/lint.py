"""Automatic critique: the problems that make a build look like an "AI build" or break
in game, found without looking at a picture.

    for issue in lint(build): print(issue.kind, issue.message)

Kinds: flat_wall, flat_roof, floating, unknown_block. Issues are advice: a modern
house may have a flat roof on purpose.
"""
from collections import deque
from typing import List, NamedTuple, Tuple

from .blockstate import AIR, block_id
from .build import Build

FLAT_WALL_MIN = 30
FLAT_ROOF_MIN = 49
DOMINANT_SHARE = 0.98          # "one material": local noise can reach ~95% on small walls
NATURAL_PARTS = ("dirt", "grass", "sand", "gravel", "water", "lava", "leaves", "_log", "moss",
                 "snow", "ice", "clay", "mud", "podzol", "mycelium", "netherrack", "end_stone")
NATURAL_IDS = {"minecraft:stone", "minecraft:deepslate", "minecraft:tuff", "minecraft:andesite",
               "minecraft:diorite", "minecraft:granite", "minecraft:calcite", "minecraft:bedrock",
               }
_N6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


class Issue(NamedTuple):
    kind: str
    message: str
    where: Tuple[int, int, int]


def _natural(bid: str) -> bool:
    return bid in NATURAL_IDS or any(p in bid for p in NATURAL_PARTS)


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


def _flat_walls(blocks, is_full) -> List[Issue]:
    """A face of >= FLAT_WALL_MIN exposed full cells in one vertical plane where a single
    block makes >= DOMINANT_SHARE of the cells: no texture, no depth."""
    issues = []
    for axis in (0, 2):
        for side in (-1, 1):
            planes = {}
            for p, s in blocks.items():
                bid = block_id(s)
                if _natural(bid) or not is_full(s):
                    continue
                q = list(p)
                q[axis] += side
                if blocks.get(tuple(q), AIR) == AIR:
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


def _flat_roofs(blocks, is_full, min_y) -> List[Issue]:
    groups = {}
    for p, s in blocks.items():
        bid = block_id(s)
        if p[1] < min_y + 3 or _natural(bid) or not is_full(s):
            continue
        if blocks.get((p[0], p[1] + 1, p[2]), AIR) == AIR:
            groups.setdefault((p[1], bid), set()).add(p)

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
        return ((x + dx, y + dy, z + dz) for dx, dy, dz in _N6)
    issues = []
    for region in _regions(solid, nb):
        if min(p[1] for p in region) > min_y:
            where = min(region, key=lambda p: (p[1], p))
            n = len(region)
            issues.append(Issue("floating", f"{n} block{'s' if n != 1 else ''} not connected to the ground, "
                                f"lowest at {where}", where))
    return issues


def _unknown(blocks) -> List[Issue]:
    from .render.models import model_for
    from .render.textures import TextureChain
    chain = TextureChain()
    seen = {}
    for p, s in sorted(blocks.items()):
        bid = block_id(s)
        if s == AIR or not bid.startswith("minecraft:") or bid in seen:
            continue
        seen[bid] = p
    issues = []
    for bid, p in sorted(seen.items()):
        if bid not in chain.fallback and model_for(bid, chain) is None:
            issues.append(Issue("unknown_block", f"{bid} is not a known block (typo?), first at {p}", p))
    return issues


def lint(build: Build) -> List[Issue]:
    """All issues, sorted by kind then position."""
    from .connect import is_full
    blocks = {p: s for p, s in build.blocks.items() if s != AIR}
    if not blocks:
        return []
    min_y = min(p[1] for p in blocks)
    issues = (_flat_walls(blocks, is_full) + _flat_roofs(blocks, is_full, min_y)
              + _floating(blocks, min_y) + _unknown(blocks))
    return sorted(issues, key=lambda i: (i.kind, i.where))
