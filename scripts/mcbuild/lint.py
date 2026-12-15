"""Automatic critique: the problems that make a build look like an "AI build" or break
in game, found without looking at a picture.

    for issue in lint(build): print(issue.kind, issue.message)

Kinds: flat_wall, flat_roof, floating, unknown_block, log_infill, door_step, door_blocked, door_gap, bad_steps, zigzag_steps, unreachable, dark, would_drop, would_flow,
would_melt, contrast. Issues are advice: a modern
house may have a flat roof on purpose.
"""
from collections import deque
import re
from typing import List, NamedTuple, Tuple

from .blockstate import AIR, block_id
from .build import Build
from .physics import troubles

# What the player will meet as a bug in the game; the other kinds are advice about looks.
BUGS = ("unknown_block", "unreachable", "door_blocked", "would_drop", "dark", "floating", "door_step", "would_melt", "bad_steps", "door_gap")
_STATE = re.compile(r"[a-z0-9_.:/-]+\[[a-z0-9_]+=[a-z0-9_]+(,[a-z0-9_]+=[a-z0-9_]+)*\]")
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
            edge = (min if side < 0 else max)(p[axis] for p in blocks)
            soil = {p for p in planes.get(edge, ()) if any(k in blocks[p] for k in ("sandstone", "stone", "dirt", "deepslate", "snow", "terracotta"))}
            if soil and _is_cut(blocks, soil, axis, side):
                planes[edge] = planes[edge] - soil       # the cut side of the plot, not a wall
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


def _is_cut(blocks, cells, axis, side) -> bool:
    """Is this side of the build the edge of its terrain: solid for several blocks behind?"""
    deep = 0
    for p in cells:
        q = list(p)
        q[axis] -= 3 * side
        deep += tuple(q) in blocks and all(tuple(p[i] - (d * side if i == axis else 0) for i in range(3)) in blocks for d in (1, 2))
    return deep >= 0.8 * len(cells)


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


_EARTH = {"grass_block", "dirt", "coarse_dirt", "rooted_dirt", "podzol", "mycelium", "dirt_path", "mud", "sand", "red_sand", "gravel",
          "snow_block", "moss_block", "pale_moss_block", "netherrack", "crimson_nylium", "warped_nylium", "soul_sand", "soul_soil", "end_stone"}
_INSIDE = ("bookshelf", "barrel", "furnace", "smoker", "crafting_table", "_table", "loom", "hay_block", "jukebox", "note_block", "sea_lantern",
           "glowstone", "shroomlight", "froglight", "redstone_lamp", "copper_bulb", "_shelf", "leaves")    # what may stand behind a window
_DOOR_DIRS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


def _soft_plant(state) -> bool:
    """A flower or some grass: it hides a missing step, it does not replace it."""
    from .connect import is_full
    from .physics import passable
    from .study import _plant
    bid = block_id(state)
    return _plant(bid[10:]) and passable(state) and not is_full(state) and not bid.endswith(("carpet", "snow"))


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
            elif ((cx, y - 1, cz) not in blocks or _soft_plant(blocks[(cx, y - 1, cz)])) and (cx, y - 2, cz) in blocks:
                issues.append(Issue("door_step", f"door at {(x, y, z)} is a block above the ground on the "
                                    f"{side}: add a stair (elements.door(..., step=...))", (x, y, z)))
    return issues


def _door_gaps(blocks) -> List[Issue]:
    """Panes in a window that touches a door: they stand in the middle of their block, the door on the edge, with a gap between."""
    from .elements import _door_window
    found = set()
    for (x, y, z), s in blocks.items():
        if block_id(s).endswith("_door") and "half=lower" in s:
            ax, az = (1, 0) if "facing=north" in s or "facing=south" in s else (0, 1)
            found |= {c for c in _door_window(blocks, x, y, z, ax, az) if block_id(blocks[c]).endswith("glass_pane")}
    return [Issue("door_gap", f"{len(found)} panes in windows that touch a door, first at {min(found)}: they leave a gap beside it; the "
                  "whole window in glass blocks (elements.flush_doors)", min(found))] if found else []


def _steps(blocks) -> List[Issue]:
    """Flights of stairs that trip people up: a foot with no way onto it, or a turn at every other block."""
    from .connect import is_full
    from .physics import passable

    def free(x, y, z):
        return passable(blocks.get((x, y, z), AIR))

    def stair(x, y, z):
        """Where a bottom stair with room to stand on it faces, else None."""
        s = blocks.get((x, y, z), AIR)
        if not block_id(s).endswith("_stairs") or "half=top" in s or not (free(x, y + 1, z) and free(x, y + 2, z)):
            return None
        return next((f for f in _DOOR_DIRS if f"facing={f}" in s), None)

    def row(x, y, z, f):
        """How many of these stairs lie side by side: the row of a roof is long, a step is not."""
        ax, az, n = abs(_DOOR_DIRS[f][1]), abs(_DOOR_DIRS[f][0]), 1
        for s in (-1, 1):
            k = 1
            while k < 9 and f"facing={f}" in blocks.get((x + ax * s * k, y, z + az * s * k), AIR):
                k += 1
            n += k - 1
        return n
    issues, high = [], []
    for (x, y, z), s in blocks.items():
        f = stair(x, y, z)
        if f is None:
            continue
        dx, dz = _DOOR_DIRS[f]
        above, low = stair(x + dx, y + 1, z + dz), (x - dx, y, z - dz)
        if above and is_full(blocks.get(low, AIR)) and free(low[0], y + 1, low[2]) and free(low[0], y + 2, low[2]) \
                and row(x, y, z, f) <= 6:
            high.append((x, y, z))                         # the ground before the first step is as high as its top
        if above and above != f:
            ex, ez = _DOOR_DIRS[above]
            if stair(x + dx + ex, y + 2, z + dz + ez) == f:
                issues.append((x, y, z))
    out = []
    if high:
        out.append(Issue("bad_steps", f"{len(high)} steps start behind a block as high as they are, first at {high[0]}: the ground or landing "
                         "at the foot of a flight is one block lower than its first stair (elements.flight)", high[0]))
    if len(issues) >= 2:
        out.append(Issue("zigzag_steps", f"a stair turns at every block near {issues[0]}: its corners cut into each other; use straight "
                         "flights with flat landings (elements.flight); fine in a narrow round tower", issues[0]))
    return out


def _unreachable(blocks, kind) -> List[Issue]:
    """Doors that nobody can get to on foot from outside: no stairs, furniture in the way..."""
    doors = [(p, s) for p, s in blocks.items() if block_id(s).endswith("_door") and "half=lower" in s and s.find("iron") < 0]
    if not doors:
        return []
    from .connect import is_full
    from .physics import passable

    def free(p):                                     # a body goes through
        return passable(blocks.get(p, AIR))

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
    start = []
    for (x, z), y in tops.items():
        while y > -64 and free((x, y, z)) and (x, y, z) in blocks:
            y -= 1                                   # through grass and flowers
        s = blocks.get((x, y, z))
        if s is not None and (block_id(s)[10:] in _EARTH or y < low_door):
            start += [c for c in ((x, y + 1, z), (x, y, z)) if stands(c)]
    if not start:
        return []
    lo_x, hi_x = min(c[0] for c in tops), max(c[0] for c in tops)
    lo_z, hi_z = min(c[1] for c in tops), max(c[1] for c in tops)
    edge = [p for p in start if min(p[0] - lo_x, hi_x - p[0], p[2] - lo_z, hi_z - p[2]) <= 1]
    start = edge or start                            # from the edge of the plot: a closed courtyard is not outside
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


def _dark(build) -> List[Issue]:
    """Indoor floor at light 0, as one line."""
    from .light import dark, rooms
    cells = dark(build)
    if not cells:
        return []
    groups = rooms(cells)
    shown = ", ".join(f"{g[len(g) // 2]} ({len(g)})" for g in groups[:4]) + (f" and {len(groups) - 4} more" if len(groups) > 4 else "")
    return [Issue("dark", f"{len(cells)} indoor cells without any light, where monsters appear: around {shown}. "
                  "light.brighten(b) hangs the missing lanterns", groups[0][0])]


def _contrast(build, pack) -> List[Issue]:
    """A roof that melts into its walls."""
    from .study import contrast
    c = contrast(build, pack)
    if c is None or c["enough"]:
        return []
    return [Issue("contrast", f"the roof ({c['roof'][0]}, lightness {c['roof'][1]}) and the walls ({c['walls'][0]}, {c['walls'][1]}) have nearly "
                  "the same colour: from afar they merge. Make one at least 40 lighter or darker, or change its hue", c["where"])]


def _flat_roofs(blocks, kind, min_y) -> List[Issue]:
    """Flat tops open to the sky (nothing above them in their column)."""
    top, soil = {}, {}
    for (x, y, z), s in blocks.items():
        if y > top.get((x, z), y - 1):
            top[(x, z)] = y
        if block_id(s)[10:] in _EARTH and y > soil.get((x, z), y - 1):
            soil[(x, z)] = y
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
            if len(region) >= FLAT_ROOF_MIN and not _on_the_ground(region, soil, nb):
                where = min(region)
                issues.append(Issue("flat_roof", f"{len(region)} cells of {bid} form a flat top at y={where[1]}: "
                                    "use a pitched roof unless the style wants it flat", where))
    return issues


def _on_the_ground(region, soil, nb) -> bool:
    """A deck, a yard or a quay: the ground around it is about as high as it is."""
    cells = set(region)
    edge = {(n[0], n[2]) for c in region for n in nb(c) if n not in cells}
    y = region[0][1]
    return sum(abs(soil.get(c, y - 9) - y) <= 1 for c in edge) >= 0.3 * len(edge)


def _blind_windows(blocks, kind) -> List[Issue]:
    """Glass with a solid wall right behind it: the opening was never cut through."""
    def full(p):
        s = blocks.get(p)
        return s is not None and kind(s)[1] and "glass" not in s and not any(f in s for f in _INSIDE)

    def open_(p):
        s = blocks.get(p)
        return s is None or not kind(s)[1] and "glass" not in s
    blind = set()
    for (x, y, z), s in blocks.items():
        if "glass" not in s:
            continue
        for dx, dz in ((1, 0), (0, 1)):
            if (x + dz, y, z + dx) not in blocks or (x - dz, y, z - dx) not in blocks:
                continue                             # the wall runs the other way
            a, b = (x + dx, y, z + dz), (x - dx, y, z - dz)
            if full(a) and open_(b) or full(b) and open_(a):
                blind.add((x, y, z))

    def nb(c):
        x, y, z = c
        return ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y + 1, z), (x, y - 1, z))
    return [Issue("blind_window", f"{len(r)} pane{'s' if len(r) > 1 else ''} at {min(r)} in front of a solid wall: cut the wall behind, or "
                  "recess the window", min(r)) for r in _regions(blind, nb)]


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
    issues, broken = [], {}
    for p, s in sorted(blocks.items()):
        if "[" in s and not _STATE.fullmatch(s):
            broken.setdefault(s, p)
    for s, p in broken.items():
        issues.append(Issue("unknown_block", f"{s} has a state the game cannot read, first at {p}", p))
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
              + _log_infill(blocks) + _doors(blocks, kind) + _unreachable(blocks, kind) + _steps(blocks) + _door_gaps(blocks) + _blind_windows(blocks, kind) + _dark(build)
              + [Issue(*t) for t in troubles(build)] + _contrast(build, pack))
    return sorted(issues, key=lambda i: (i.kind, i.where))


# `from mcbuild import lint` gives the function: let lint.lint(b) and lint.BUGS work on it as on the module
lint.lint, lint.BUGS, lint.Issue = lint, BUGS, Issue
