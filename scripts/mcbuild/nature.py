"""Nature: trees, woods, rocks, bushes, terrain, trails, ponds and overgrowth (all deterministic by seed)."""
import math
from typing import Dict, List, Optional, Tuple

from .build import Build
from .families import family
from .material import Material, resolve
from .noise import fbm2, hash01, value_noise3
from .shapes import line_cells
from .trees import KINDS, tree  # noqa: F401

LEAF_KINDS = ("oak", "birch", "spruce", "dark_oak", "pale_oak", "cherry", "jungle", "acacia", "mangrove", "azalea",
              "flowering_azalea", "orange_poplar", "yellow_poplar", "red_poplar")
# Darker leaves for the shaded underside of a bush or a crown.
SHADE = {"oak": "spruce", "birch": "oak", "azalea": "oak", "flowering_azalea": "azalea", "jungle": "dark_oak", "acacia": "dark_oak",
         "dark_oak": "spruce", "mangrove": "jungle"}

WOOD_MARKERS = ("_log", "_wood", "_stem", "_hyphae", "mangrove_roots")


def _is_wood(state: str) -> bool:
    return any(m in state for m in WOOD_MARKERS)


def _free(b: Build, pos) -> bool:
    """Leaves and branches only grow into air or other leaves, never into a build."""
    s = b.blocks.get(pos)
    return s is None or s == "minecraft:air" or "leaves" in s


class _Rng:
    """Deterministic stream of numbers in [0, 1) for one tree/rock."""

    def __init__(self, *key):
        self.key = [int(k) for k in key]
        self.i = 0

    def __call__(self) -> float:
        self.i += 1
        k = self.key
        return hash01(self.i, k[0] if k else 0, k[1] if len(k) > 1 else 0,
                      (k[2] if len(k) > 2 else 0) * 7919 + 17)

    def between(self, lo: float, hi: float) -> float:
        return lo + (hi - lo) * self()


def _leaf(kind: str) -> str:
    return f"minecraft:{kind}_leaves[persistent=true]"


def _blob(b: Build, cx, cy, cz, rx, ry, rz, leaf: str, seed: int, y_min: int) -> int:
    count = 0
    for x in range(math.floor(cx - rx - 1), math.ceil(cx + rx + 1) + 1):
        for y in range(max(y_min, math.floor(cy - ry - 1)), math.ceil(cy + ry + 1) + 1):
            for z in range(math.floor(cz - rz - 1), math.ceil(cz + rz + 1) + 1):
                d = ((x - cx) / (rx + 0.5)) ** 2 + ((y - cy) / (ry + 0.5)) ** 2 + ((z - cz) / (rz + 0.5)) ** 2
                wobble = (value_noise3(x, y, z, 2.5, seed) - 0.5) * 0.7
                if d <= 1 + wobble and _free(b, (x, y, z)):
                    b.blocks[(x, y, z)] = leaf
                    count += 1
    return count


def bush(b: Build, x: int, y: int, z: int, size: int = 1, seed: int = 0, kind: str = "oak", shade: bool = True) -> int:
    """A bush sitting on (x, y - 1, z): two or three uneven lobes, darker leaves underneath
    (shade=False for one kind of leaves)."""
    if kind not in LEAF_KINDS:
        raise ValueError(f"unknown leaves kind {kind!r} (use {', '.join(LEAF_KINDS)})")
    rng, part = _Rng(seed, 41, size), Build()
    _blob(part, x, y, z, size * 0.75 + 0.3, max(size, 1) * 0.8, size * 0.75 + 0.3, _leaf(kind), seed, y)
    for i in range(1 + (size > 1)):
        a, d = rng() * 2 * math.pi, size * rng.between(0.6, 1.0)
        r = size * rng.between(0.45, 0.7) + 0.2
        _blob(part, x + math.cos(a) * d, y, z + math.sin(a) * d, r, r * rng.between(0.6, 1.0), r, _leaf(kind), seed + i + 1, y)
    under = _leaf(SHADE[kind]) if shade and kind in SHADE else None
    count = 0
    for pos, state in part.blocks.items():
        if not _free(b, pos):
            continue
        covered = (pos[0], pos[1] + 1, pos[2]) in part.blocks
        b.blocks[pos] = under if under and covered and pos[1] <= y + size * 0.5 else state
        count += 1
    return count


def canopy(b: Build, cx: float, cy: float, cz: float, r: float, kind: str = "oak", seed: int = 0,
           flat: float = 0.7) -> int:
    """A noisy blob of leaves centred on (cx, cy, cz), `r` blocks in radius and `flat`
    times as tall: crowns of big custom trees. Grows only into air."""
    if kind not in LEAF_KINDS:
        raise ValueError(f"unknown leaves kind {kind!r} (use {', '.join(LEAF_KINDS)})")
    return _blob(b, cx, cy, cz, r, r * flat, r, _leaf(kind), seed, math.floor(cy - r - 2))


def _default_rock(seed: int, cy: float, ry: float):
    base = Material([("stone", 3), ("andesite", 2), ("cobblestone", 1), ("tuff", 1)], seed=seed)

    def fn(x, y, z):
        if y >= cy + ry * 0.4:
            v = hash01(x, y, z, seed + 5)
            if v < 0.35:
                return "minecraft:mossy_cobblestone"
            if v < 0.55:
                return "minecraft:moss_block"
        return base(x, y, z)
    return fn


def rock(b: Build, cx: float, cy: float, cz: float, size: float, seed: int = 0, palette=None) -> int:
    """A boulder about `size` blocks in radius: broken faces and edges rather than a ball, moss on
    its upper side. Centre it at ground level, so that it looks half buried."""
    rng = _Rng(seed, 77)
    rx, ry, rz = size * rng.between(0.85, 1.25), size * rng.between(0.75, 1.0), size * rng.between(0.85, 1.25)
    faces = []
    for i in range(7):                                   # planes that cut the round shape
        a, tilt = i * 2.4 + rng.between(-0.5, 0.5), rng.between(-0.15, 0.9)
        n = (math.cos(a) * math.cos(tilt), math.sin(tilt), math.sin(a) * math.cos(tilt))
        faces.append((n, rng.between(0.62, 0.95)))
    fn = resolve(palette) if palette is not None else _default_rock(seed, cy, ry)
    count = 0
    for x in range(math.floor(cx - rx - 1), math.ceil(cx + rx + 1) + 1):
        for y in range(math.floor(cy - ry - 1), math.ceil(cy + ry + 1) + 1):
            for z in range(math.floor(cz - rz - 1), math.ceil(cz + rz + 1) + 1):
                u, v, w = (x - cx) / (rx + 0.5), (y - cy) / (ry + 0.5), (z - cz) / (rz + 0.5)
                rough = (value_noise3(x, y, z, 2.0, seed) - 0.5) * 0.3
                if u * u + v * v + w * w <= 1 + rough and all(n[0] * u + n[1] * v + n[2] * w <= d + rough * 0.6 for n, d in faces):
                    b.blocks[(x, y, z)] = fn(x, y, z)
                    count += 1
    return count


def boulders(b: Build, x: int, z: int, ground: Dict, size: float = 2.0, n: int = 3, seed: int = 0, palette=None) -> int:
    """A group of rocks as nature leaves them: a big one half buried, smaller ones beside it, pebbles
    and ferns at the foot. Rocks of one scene should share the same palette."""
    rng, count = _Rng(seed, 78), 0
    spots = [(x, z, size)]
    turn = rng() * 2 * math.pi
    for i in range(max(0, n - 1)):
        r = size * rng.between(0.3, 0.6)
        d = size + r * rng.between(0.6, 1.4)
        a = turn + rng.between(-0.9, 0.9) + (math.pi if i % 3 == 2 else 0)
        spots.append((round(x + math.cos(a) * d), round(z + math.sin(a) * d), r))
    for i, (cx, cz, r) in enumerate(spots):
        if (cx, cz) in ground:
            count += rock(b, cx, ground[(cx, cz)] + r * 0.25, cz, r, seed + i, palette)
    near = [(cx, cz) for cx in range(int(x - size * 2.5) - 1, int(x + size * 2.5) + 2) for cz in range(int(z - size * 2.5) - 1, int(z + size * 2.5) + 2)]
    for cx, cz in near:
        y = ground.get((cx, cz))
        if y is None or not _is_air(b, cx, y + 1, cz) or _is_air(b, cx, y, cz):
            continue
        touching = any(b.get(cx + dx, y + 1, cz + dz) != "minecraft:air" and not _is_plant(b.get(cx + dx, y + 1, cz + dz))
                       for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        v = hash01(cx, 8, cz, seed)
        if touching and v < 0.5:
            soft = b.get(cx, y, cz).partition("[")[0][10:] in _SOIL
            b.set(cx, y + 1, cz, "stone_button[face=floor,facing=north]" if v < 0.18 else "fern" if soft and v < 0.4 else
                  "short_grass" if soft else "stone_button[face=floor,facing=east]")
            count += 1
    return count


def stump(b: Build, x: int, y: int, z: int, kind: str = "oak", height: int = 1, seed: int = 0) -> int:
    """What is left of a felled tree: rings on top, a root or two, moss or mushrooms."""
    fam, count = family(KINDS[kind]["wood"] if kind in KINDS else kind), 0
    for k in range(height):
        b.set(x, y + k, z, f"{fam.get('log')}[axis=y]")
        count += 1
    for i, (dx, dz) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        if hash01(x + i, 1, z, seed) < 0.45 and _is_air(b, x + dx, y, z + dz) and not _is_air(b, x + dx, y - 1, z + dz):
            b.set(x + dx, y, z + dz, f"{fam.get('wood') or fam.get('log')}[axis={'x' if dx else 'z'}]")
            count += 1
            if hash01(x + i, 2, z, seed) < 0.5:
                b.set(x + dx, y + 1, z + dz, "moss_carpet")
    if hash01(x, 3, z, seed) < 0.35:
        b.set(x, y + height, z, ("brown_mushroom", "red_mushroom", "moss_carpet")[int(hash01(x, 4, z, seed) * 3)])
    return count


def fallen_log(b: Build, x: int, y: int, z: int, kind: str = "oak", length: Optional[int] = None, facing: str = "east", seed: int = 0,
               with_stump: bool = True) -> int:
    """A fallen tree: the stump at (x, y, z), then the trunk lying a block or two away, with moss,
    mushrooms and ferns. It stops where the ground stops carrying it."""
    from .elements import DIRS
    if facing not in ("north", "south", "east", "west"):
        raise ValueError("facing must be north, south, east or west")
    dx, dz = DIRS[facing]
    long = {"spruce": (6, 10), "pine": (6, 10), "birch": (5, 8), "jungle": (4, 11)}.get(kind, (4, 7))
    n = length if length is not None else long[0] + int(hash01(x, 5, z, seed) * (long[1] - long[0] + 1))
    fam = family(KINDS[kind]["wood"] if kind in KINDS else kind)
    count = stump(b, x, y, z, kind, 1 + (hash01(x, 6, z, seed) < 0.4), seed) if with_stump else 0
    start = (2 + (hash01(x, 7, z, seed) < 0.5)) if with_stump else 0
    side = 1 if hash01(x, 8, z, seed) < 0.5 else -1     # it did not fall quite in line
    ox, oz = (dz * side, dx * side) if with_stump else (0, 0)
    cells, gap = [], 0
    for i in range(start, start + n):
        c = (x + dx * i + ox, y, z + dz * i + oz)
        if not _free(b, c) and not _is_plant(b.get(*c)):
            break
        gap = gap + 1 if _is_air(b, c[0], y - 1, c[2]) else 0
        if gap > 2:
            break
        cells.append(c)
    while cells and _is_air(b, cells[-1][0], y - 1, cells[-1][2]):
        cells.pop()
    for c in cells:
        b.set(*c, f"{fam.get('log')}[axis={'x' if dx else 'z'}]")
        count += 1
        v = hash01(*c, seed + 1)
        if _is_air(b, c[0], y + 1, c[2]) and v < 0.5:
            b.set(c[0], y + 1, c[2], "moss_carpet" if v < 0.36 else "brown_mushroom" if v < 0.45 else "red_mushroom")
            count += 1
        for s_ in (-1, 1):
            q = (c[0] + dz * s_, y, c[2] + dx * s_)
            if hash01(*q, seed + 2) < 0.3 and _is_air(b, *q) and b.get(q[0], y - 1, q[2]).partition("[")[0][10:] in _SOIL:
                b.set(*q, "fern" if hash01(*q, seed + 3) < 0.6 else "short_grass")
                count += 1
    return count


def terrain(b: Build, x0, z0, x1, z1, base_y: int, amplitude: float, scale: float = 24.0, seed: int = 0,
            surface="grass_block", under="dirt", depth: int = 3, fill="stone",
            heightmap=None) -> Dict[Tuple[int, int], int]:
    """Ground from fractal noise (or heightmap(x, z) -> y). Returns {(x, z): surface y}."""
    top_fn, under_fn, fill_fn = resolve(surface), resolve(under), resolve(fill)
    ground = {}
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for z in range(min(z0, z1), max(z0, z1) + 1):
            if heightmap is not None:
                h = int(heightmap(x, z))
            else:
                h = base_y + int(round((fbm2(x, z, scale, seed=seed) - 0.5) * 2 * amplitude))
                h = max(base_y - int(amplitude), min(base_y + int(amplitude), h))
            bottom = min(base_y - int(math.ceil(amplitude)), h - depth - 1)
            for yy in range(bottom, h - depth):
                b.blocks[(x, yy, z)] = fill_fn(x, yy, z)
            for yy in range(max(bottom, h - depth), h):
                b.blocks[(x, yy, z)] = under_fn(x, yy, z)
            b.blocks[(x, h, z)] = top_fn(x, h, z)
            ground[(x, z)] = h
    return ground


def path(b: Build, points_xz, width: int, spec=None, ground=None, y: Optional[int] = None) -> int:
    """Path along a polyline, replacing the ground surface (needs `ground` or a fixed y): for paving, with
    its own `spec` and an exact width. Without a spec on natural ground it is a `trail`."""
    if ground is None and y is None:
        raise ValueError("path needs ground (from terrain) or a fixed y")
    if spec is None and ground is not None and width >= 1:
        return trail(b, points_xz, ground, width)
    fn = resolve(spec if spec is not None else
                 Material([("dirt_path", 4), ("coarse_dirt", 1)], scale=4.0, grain=0.1))
    if width < 1:
        raise ValueError("path width must be >= 1")
    c = 0.0 if width % 2 else 0.5               # even widths: brush centred between cells
    lim = (width / 2) ** 2
    span = range(math.floor(c - width / 2), math.ceil(c + width / 2) + 1)
    disk = [(dx, dz) for dx in span for dz in span if (dx - c) ** 2 + (dz - c) ** 2 <= lim]
    cells = set()
    for (ax, az), (bx, bz) in zip(points_xz, points_xz[1:]):
        for cx, _, cz in line_cells((ax, 0, az), (bx, 0, bz)):
            cells.update((cx + dx, cz + dz) for dx, dz in disk)
    count = 0
    for cx, cz in cells:
        gy = ground.get((cx, cz)) if ground is not None else y
        if gy is None:
            continue
        b.blocks[(cx, gy, cz)] = fn(cx, gy, cz)
        count += 1
    return count


def pond(b: Build, cx: int, cz: int, r: float, ground: Dict, depth: int = 2, seed: int = 0, decor: bool = True) -> int:
    """Carve a noisy round pond into terrain and fill it with water (never above the
    original ground). Updates `ground` to the new surface. decor: reeds in clumps, lily pads, weeds under
    water and a few stones on the bank."""
    def in_pond(x, z):
        return math.hypot(x - cx, z - cz) <= r + (value_noise3(x, 0, z, 4.0, seed) - 0.5) * 2

    span = int(r) + 4
    area = [(x, z) for x in range(cx - span, cx + span + 1) for z in range(cz - span, cz + span + 1)]
    pond_cells = [(x, z) for x, z in area if in_pond(x, z) and all(
        (x + dx, z + dz) in ground for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    pond_set = set(pond_cells)
    shore = [(x, z) for x, z in area if (x, z) not in pond_set and (x, z) in ground and any(
        (x + dx, z + dz) in pond_set for dx in (-1, 0, 1) for dz in (-1, 0, 1))]
    if not pond_cells:
        return 0
    wl = min(ground[c] for c in pond_cells + shore)
    bed = Material([("sand", 3), ("clay", 1), ("gravel", 1)], seed=seed)
    shore_mat = Material([("grass_block", 4), ("coarse_dirt", 2), ("sand", 1), ("gravel", 1)], scale=2.5, seed=seed + 1)
    count = 0
    for x, z in pond_cells:
        d = math.hypot(x - cx, z - cz)
        dh = max(1, int(round(depth * (1 - d / (r + 1)))))
        for yy in range(wl + 1, ground[(x, z)] + 1):
            b.blocks[(x, yy, z)] = "minecraft:air"
        for yy in range(wl - dh + 1, wl + 1):
            b.blocks[(x, yy, z)] = "minecraft:water"
            count += 1
        b.blocks[(x, wl - dh, z)] = bed(x, wl - dh, z)
        ground[(x, z)] = wl - dh
    for x, z in shore:
        s = ground[(x, z)]
        b.blocks[(x, s, z)] = shore_mat(x, s, z)
        count += 1
    if decor:
        count += _pond_life(b, pond_cells, shore, ground, wl, seed)
    return count


def _pond_life(b: Build, pond_cells, shore, ground: Dict, wl: int, seed: int) -> int:
    count = 0
    for x, z in pond_cells:
        v, patch = hash01(x, 1, z, seed), value_noise3(x, 1, z, 4.0, seed + 3)
        if v < 0.34 * (patch > 0.55) and _is_air(b, x, wl + 1, z):
            b.set(x, wl + 1, z, "lily_pad")
            count += 1
        elif v > 0.62 and wl - ground[(x, z)] >= 2:
            b.set(x, ground[(x, z)] + 1, z, "seagrass")
            count += 1
    for x, z in shore:
        y, v, patch = ground[(x, z)], hash01(x, 2, z, seed), value_noise3(x, 2, z, 5.0, seed + 4)
        if not _is_air(b, x, y + 1, z):
            continue
        wet = y == wl and any(b.get(x + dx, wl, z + dz) == "minecraft:water" for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if wet and patch > 0.56 and v < 0.7:
            if b.get(x, y, z).partition("[")[0][10:] == "gravel":
                b.set(x, y, z, "sand")
            for k in range(1 + int(hash01(x, 3, z, seed) * 3)):
                b.set(x, y + 1 + k, z, "sugar_cane")
                count += 1
        elif v > 0.93:
            b.set(x, y + 1, z, "mossy_cobblestone" if v > 0.965 else "stone_button[face=floor,facing=north]")
            count += 1
    return count


def crag(cx: float, cz: float, r: float, height: int, reach: float = 14.0, ledges: int = 3, seed: int = 0):
    """A heightmap for terrain(): a rocky hill with a flat top of radius r, falling to 0 over
    about `reach` blocks in cliffs and ledges with an irregular outline."""
    if height < 1 or reach <= 0 or ledges < 1:
        raise ValueError("crag needs height >= 1, reach > 0 and ledges >= 1")

    def at(x, z):
        spurs = value_noise3(x, 0, z, 9.0, seed) * 0.45 * reach
        t = (math.hypot(x - cx, z - cz) - r - spurs) / reach
        if t <= 0:
            return height
        if t >= 1:
            return 0
        u = (1 - t) ** 1.3 * ledges + 0.35 * (value_noise3(x, 0, z, 5.0, seed + 9) - 0.5)
        u = min(ledges, max(0.0, u))
        k = math.floor(u)
        f = u - k
        return int(round(height * (k + f * f * f * (f * (6 * f - 15) + 10)) / ledges))
    return at


def rock_slopes(b: Build, ground: Dict, rock=None, steep: int = 2, seed: int = 0) -> int:
    """Bare rock where terrain is steep, untouched soil where it is flat. A cell is steep
    when a neighbour is `steep` or more blocks lower. The default rock lies in gently tilted
    strata; pass any block spec to change it."""
    if rock is None:
        bands = ("stone", "andesite", "stone", "tuff", "stone", "cobblestone")

        def rock(x, y, z):
            lift = 7 * value_noise3(x, 0, z, 14.0, seed) + 1.5 * value_noise3(x, y, z, 3.0, seed + 1)
            return bands[int((y + lift) // 2) % len(bands)]
    fn = resolve(rock)
    count = 0
    for (x, z), y in ground.items():
        low = min(ground.get((x + dx, z + dz), y) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if y - low < steep:
            continue
        for yy in range(low, y + 1):
            if (x, yy, z) in b.blocks:
                b.blocks[(x, yy, z)] = fn(x, yy, z)
                count += 1
    return count


def cascade(b: Build, ground: Dict, points_xz, width: float = 3, rock=None, gully: int = 4, seed: int = 0) -> set:
    """A mountain stream that falls from ledge to ledge down the terrain, from its spring (first point) to its foot (last
    point, beside the pool or the river it feeds). The ground decides: it runs on the flat parts and falls where the slope is
    steep, so shape cliffs and ledges in the heightmap first. It cuts a gully `gully` blocks wide on each side, stays inside
    rock banks (nothing spills when the game updates the water) and leaves boulders where it lands.
    Updates ground (to the stream bed) and returns the wet cells. Call it before planting."""
    if width < 1 or len(points_xz) < 2:
        raise ValueError("cascade needs a width of 1 or more and at least two points")
    stone = resolve(rock or Material([("stone", 3), ("andesite", 3), ("cobblestone", 1), ("mossy_cobblestone", 1)], scale=2.0, seed=seed))
    mid = []
    for (ax, az), (bx, bz) in zip(points_xz, points_xz[1:]):
        n = max(1, int(2 * math.hypot(bx - ax, bz - az)))
        for i in range(n):
            t = i / n
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            sway = 1.6 * (value_noise3(x, 0, z, 5.0, seed + 1) - 0.5)
            px, pz = -(bz - az), bx - ax
            size = math.hypot(px, pz) or 1
            mid.append((x + px / size * sway, z + pz / size * sway))
    level, lev = None, []
    for x, z in mid:
        here = ground.get((round(x), round(z)))
        level = here if level is None else level if here is None else min(level, here)
        lev.append(level)
    if level is None:
        raise ValueError("cascade starts outside the ground")
    near = {}
    reach = width / 2 + gully + 1
    for i, (x, z) in enumerate(mid):
        for cx in range(math.floor(x - reach), math.ceil(x + reach) + 1):
            for cz in range(math.floor(z - reach), math.ceil(z + reach) + 1):
                d = math.hypot(cx - x, cz - z)
                if (cx, cz) in ground and d <= reach and d < near.get((cx, cz), (99, 0))[0]:
                    near[(cx, cz)] = (d, i)
    wet = {c: lev[i] for c, (d, i) in near.items() if d <= width / 2 + 0.9 * (value_noise3(c[0], 3, c[1], 3.0, seed + 2) - 0.5)}

    def surface(c, y):
        """Move the ground of a cell to y, in rock."""
        old = ground[c]
        for yy in range(min(old, y) - 1, y + 1):
            b.set(c[0], yy, c[1], stone(c[0], yy, c[1]))
        for yy in range(y + 1, max(old, y) + 3):
            b.blocks.pop((c[0], yy, c[1]), None)
        ground[c] = y
    for c, (d, i) in near.items():                           # the sides of the gully slope back, with ragged steps
        if c in wet:
            continue
        out = max(0.0, d - width / 2)
        top = lev[i] + 1 + int(out * 1.6 + 2.2 * value_noise3(c[0], 5, c[1], 2.5, seed + 3))
        if ground[c] > top:
            surface(c, top)
    for c, y in wet.items():                                 # banks: never lower than the water beside them
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + dx, c[1] + dz)
            if n in ground and n not in wet and ground[n] < y:
                surface(n, y + (hash01(n[0], 0, n[1], seed + 4) < 0.35))
    for c, y in wet.items():
        surface(c, y - 1)
        b.set(c[0], y, c[1], "water")
    for (x, z), y in wet.items():                            # the falls, against the rock of the higher cells
        high = max(wet.get((x + dx, z + dz), y) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        for yy in range(y + 1, high + 1):
            b.set(x, yy, z, "water[level=1]" if yy == high else "water[level=8]")
        if high - y < 3:
            continue
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):    # what the water has brought down
            n = (x + dx, z + dz)
            if n in ground and n not in wet and ground[n] <= y + 1 and hash01(n[0], 1, n[1], seed + 5) < 0.7:
                for yy in range(ground[n] + 1, y + 2 + int(2 * hash01(n[0], 2, n[1], seed + 5))):
                    b.set(n[0], yy, n[1], "mossy_cobblestone" if hash01(n[0], yy, n[1], seed + 6) < 0.5 else stone(n[0], yy, n[1]))
    return set(wet)


_SOIL = ("grass_block", "podzol", "moss_block", "mycelium")


def undergrowth(b: Build, ground: Dict, density: float = 0.25, flowers=("oxeye_daisy", "cornflower", "poppy"),
                seed: int = 0, keep=()) -> int:
    """Planting in drifts, not confetti: grass and ferns grow in patches, each flower kind in
    its own patch, and everything gathers at the foot of walls, trunks and rocks. Plants only
    grow into air on grass. density: rough share of the open grass that gets a plant. keep: (x, z)
    cells left bare."""
    count, keep = 0, set(keep)
    for (x, z), y in ground.items():
        soil = b.blocks.get((x, y, z), "")
        if soil.partition("[")[0].replace("minecraft:", "") not in _SOIL or not _is_air(b, x, y + 1, z) or (x, z) in keep or _covered(b, x, y + 1, z):
            continue
        beside = [b.get(x + dx, y + 1, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        if any("_stairs" in s and f"facing={side}" in s and "half=bottom" in s for s, side in zip(beside, ("east", "west", "south", "north"))):
            continue                                 # the foot of the steps stays free
        hides = any("_fence" in s or "_door" in s or "lantern" in s or "barrel" in s for s in beside)
        foot = any(not _is_air(b, x + dx, y + 1, z + dz) and not _is_plant(b.blocks[(x + dx, y + 1, z + dz)])
                   for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        drift = value_noise3(x, 0, z, 6.0, seed)
        chance = min(0.9, max(0.0, density + 2.2 * (drift - 0.5)) + (0.6 if foot else 0.0))
        if hash01(x, y, z, seed + 3) >= chance:
            continue
        v = hash01(x, y, z, seed + 4)
        if flowers and value_noise3(x, 0, z, 4.0, seed + 5) > 0.68:
            patch = int(value_noise3(x, 0, z, 18.0, seed + 6) * len(flowers))
            plant = flowers[min(patch, len(flowers) - 1)]
        elif foot and v < 0.3 and not hides:
            plant = "oak_leaves[persistent=true]"
        elif v < 0.2:
            plant = "fern"
        elif v < 0.3 and _is_air(b, x, y + 2, z):
            b.set(x, y + 1, z, "tall_grass[half=lower]")
            b.set(x, y + 2, z, "tall_grass[half=upper]")
            count += 2
            continue
        else:
            plant = "short_grass"
        b.set(x, y + 1, z, plant)
        count += 1
    return count


def _covered(b: Build, x, y, z, reach: int = 16) -> bool:
    """Under a roof, a floor or rock; the crown of a tree does not count."""
    from .connect import is_full
    for yy in range(y + 1, y + reach + 1):
        s = b.blocks.get((x, yy, z))
        if s is not None and s != "minecraft:air" and not s.partition("[")[0].endswith(("_log", "_wood", "_leaves")) and \
                (is_full(s) or "_stairs" in s or "_slab" in s):
            return True
    return False


def _is_air(b: Build, x, y, z) -> bool:
    return b.blocks.get((x, y, z), "minecraft:air") == "minecraft:air"


def _is_plant(state: str) -> bool:
    from .render.models import CROSS_PLANTS
    return "leaves" in state or any(k in state for k in CROSS_PLANTS)


def icicles(b: Build, x, y, z, length: int, up: bool = False, kind: str = "icicle") -> int:
    """One icicle of `length` blocks from (x, y, z), hanging (or standing with up=True), with the
    right shape at each level. It stops at the first block in its way. kind: "icicle" (26.4),
    "pointed_dripstone" (any version) or "sulfur_spike" (26.2)."""
    if length < 1:
        raise ValueError("length must be >= 1")
    if kind not in ("icicle", "pointed_dripstone", "sulfur_spike"):
        raise ValueError("kind must be icicle, pointed_dripstone or sulfur_spike")
    step = 1 if up else -1
    n = 0
    while n < length and b.get(x, y + step * n, z) == "minecraft:air":
        n += 1
    for i in range(n):
        left = n - 1 - i
        thick = "tip" if left == 0 else "frustum" if left == 1 else "base" if i == 0 else "middle"
        b.set(x, y + step * i, z, f"{kind}[thickness={thick},vertical_direction={'up' if up else 'down'}]")
    return n


# --- trails, woods and overgrowth --------------------------------------------------------------------
def _door_near(b: Build, x: int, y: int, z: int) -> bool:
    return any("_door[" in b.get(x + i, y + j, z + k) for i in (-2, -1, 0, 1, 2) for j in (0, 1) for k in (-2, -1, 0, 1, 2))


def trail(b: Build, points_xz, ground: Dict, width: int = 3, mix=("dirt_path", "dirt_path", "coarse_dirt", "rooted_dirt"),
          stones="gravel", edge: bool = True, seed: int = 0) -> int:
    """A path worn by feet: it curves through the points, its width wavers and its rim frays into
    the grass. mix: from the trodden middle to the rim, in soft patches; stones: a few spots of
    another block (None for none). edge: pebbles, tufts and low stones along it."""
    if width < 1 or len(points_xz) < 2:
        raise ValueError("a trail needs a width >= 1 and two points or more")
    pts = [points_xz[0], *points_xz, points_xz[-1]]
    line = []
    for p0, p1, p2, p3 in zip(pts, pts[1:], pts[2:], pts[3:]):
        n = max(2, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) * 2))
        for i in range(n):                               # Catmull-Rom: through every point
            t = i / n
            line.append(tuple(0.5 * (2 * q1 + (q2 - q0) * t + (2 * q0 - 5 * q1 + 4 * q2 - q3) * t * t + (3 * q1 - q0 - 3 * q2 + q3) * t ** 3)
                              for q0, q1, q2, q3 in zip(p0, p1, p2, p3)))
    near: Dict[Tuple[int, int], float] = {}
    for px, pz in line:
        half = width / 2 * (0.82 + 0.4 * value_noise3(px, 0, pz, 5.0, seed))
        for x in range(math.floor(px - half - 1), math.ceil(px + half + 1) + 1):
            for z in range(math.floor(pz - half - 1), math.ceil(pz + half + 1) + 1):
                d = math.hypot(x - px, z - pz) / max(0.5, half)
                near[(x, z)] = min(d, near.get((x, z), 9.0))
    count = 0
    for (x, z), d in sorted(near.items()):
        y = ground.get((x, z))
        if y is None or d > 1.5 or b.get(x, y, z).partition("[")[0][10:] not in _SOIL + ("dirt", "coarse_dirt", "sand", "gravel", "rooted_dirt", "dirt_path", "snow_block"):
            continue
        v = hash01(x, y, z, seed)
        if d <= 1 and not (d > 0.72 and v < 0.35):
            wear = d * 0.75 + 0.75 * (value_noise3(x, 3, z, 2.4, seed + 1) - 0.4) + 0.12 * (v - 0.5)
            spot = stones and value_noise3(x, 4, z, 1.8, seed + 2) > 0.86
            b.set(x, y, z, stones if spot else mix[min(len(mix) - 1, max(0, int(wear * len(mix))))])
            if _is_plant(b.get(x, y + 1, z)) and "leaves" not in b.get(x, y + 1, z):
                b.set(x, y + 1, z, "air")
            count += 1
        elif edge and d > 0.9 and not _door_near(b, x, y + 1, z) and _is_air(b, x, y + 1, z) and v < 0.24 and b.get(x, y, z).partition("[")[0][10:] in _SOIL:
            b.set(x, y + 1, z, "short_grass" if v < 0.12 else "stone_button[face=floor,facing=north]" if v < 0.17 else "fern" if v < 0.22 else "mossy_cobblestone_slab[type=bottom]")
            count += 1
    return count


_ROOM = {"small": 3.0, "medium": 5.0, "large": 8.0, "huge": 12.0}


def woods(b: Build, ground: Dict, kinds=("oak", "birch"), density: float = 0.6, sizes=("small", "medium", "medium", "large"), keep=(),
          clearings: float = 0.3, floor: bool = True, litter: Optional[bool] = None, seed: int = 0) -> List[tuple]:
    """Plant a wood on `ground`: mixed ages, uneven spacing, clearings, and what lies under it (bare
    earth, podzol under conifers, leaf litter, ferns, mushrooms, a fallen trunk or a rock). Trees keep
    away from anything built, from slopes and from the (x, z) cells of `keep` (a path, a view).
    density: 0.2 a park, 0.6 a wood, 1 a thicket. Returns [(x, y, z, kind, size), ...]."""
    if litter is None:
        from . import settings, versions
        litter = not versions.newer("1.21.5", settings.get("version") or versions.DEFAULT_VERSION)
    keep, placed = set(map(tuple, keep)), []
    spots = sorted(ground, key=lambda c: hash01(c[0], 11, c[1], seed))
    blocked = {c for c in ground if not _open(b, c, ground)}
    for x, z in spots:
        if density <= 0 or value_noise3(x, 5, z, 13.0, seed + 1) < clearings * 0.95:
            continue
        v = hash01(x, 12, z, seed)
        size = sizes[int(v * len(sizes))]
        room = _ROOM[size] / max(0.25, density) ** 0.5 * 0.8
        y = ground[(x, z)]
        m = {"small": 2, "medium": 2, "large": 4, "huge": 6}[size]             # roots need ground all round
        near = [(x + dx, z + dz) for dx in (-1, 0, 1, 2) for dz in (-1, 0, 1, 2)]
        if any((x + dx, z + dz) not in ground for dx in (-m, m) for dz in (-m, m)) or \
                any(c not in ground or abs(ground[c] - y) > 1 for c in near) or b.get(x, y, z).partition("[")[0][10:] not in _SOIL + ("dirt", "coarse_dirt", "sand", "mud"):
            continue
        r = int(room * 0.45) + 1
        if any((x + dx, z + dz) in blocked or (x + dx, z + dz) in keep for dx in range(-r, r + 1) for dz in range(-r, r + 1)):
            continue
        if any(math.hypot(x - q[0], z - q[2]) < (room + _ROOM[q[4]] * 0.8 / max(0.25, density) ** 0.5) / 2 for q in placed):
            continue
        grove = value_noise3(x, 6, z, 16.0, seed + 2)    # each kind keeps to its own groves
        kind = kinds[min(len(kinds) - 1, int((0.75 * grove + 0.25 * hash01(x, 13, z, seed)) * len(kinds)))]
        tree(b, x, y + 1, z, kind, size=size, seed=seed * 131 + len(placed))
        placed.append((x, y + 1, z, kind, size))
    if floor:
        _under_trees(b, ground, placed, litter, seed)
    return placed


def _open(b: Build, cell, ground: Dict) -> bool:
    x, z = cell
    y = ground[cell]
    return all(_is_air(b, x, y + k, z) or _is_plant(b.get(x, y + k, z)) for k in (1, 2, 3))


def _under_trees(b: Build, ground: Dict, placed, litter: bool, seed: int) -> None:
    conifer = ("spruce", "pine", "cypress")
    for i, (tx, ty, tz, kind, size) in enumerate(placed):
        reach = {"small": 1.5, "medium": 2.6, "large": 4.5, "huge": 6.0}[size]
        for x in range(math.floor(tx - reach - 1), math.ceil(tx + reach + 1) + 1):
            for z in range(math.floor(tz - reach - 1), math.ceil(tz + reach + 1) + 1):
                y = ground.get((x, z))
                if y is None or b.get(x, y, z).partition("[")[0][10:] != "grass_block":
                    continue
                d = math.hypot(x - tx, z - tz) / reach + 0.7 * (value_noise3(x, 7, z, 2.5, seed) - 0.5)
                v, up = hash01(x, 14, z, seed), _is_air(b, x, y + 1, z)
                if d < 1:
                    if kind in conifer:
                        b.set(x, y, z, "podzol" if v < 0.75 else "coarse_dirt")
                    elif v < 0.4:
                        b.set(x, y, z, "coarse_dirt" if v < 0.15 else "podzol" if v < 0.3 else "rooted_dirt")
                if not up or d > 1.5:
                    continue
                w = hash01(x, 15, z, seed)
                if litter and kind not in conifer and kind not in ("palm", "acacia", "cherry") and w < 0.3:
                    b.set(x, y + 1, z, f"leaf_litter[facing={('north', 'south', 'east', 'west')[int(w * 40) % 4]},segment_amount={1 + int(w * 400) % 4}]")
                elif kind == "cherry" and w < 0.35:
                    b.set(x, y + 1, z, f"pink_petals[facing={('north', 'south', 'east', 'west')[int(w * 40) % 4]},flower_amount={1 + int(w * 400) % 4}]")
                elif b.get(x, y, z).partition("[")[0][10:] in _SOIL and w < 0.46:
                    b.set(x, y + 1, z, "fern" if w < 0.4 else "short_grass" if w < 0.445 else "brown_mushroom")
        if i % 9 == 4:                                   # an old trunk on the ground now and then
            for facing, (dx, dz) in (("east", (1, 0)), ("south", (0, 1)), ("west", (-1, 0)), ("north", (0, -1))):
                a = (tx + dx * 2 + dz * 2, tz + dz * 2 + dx * 2)
                run = [(a[0] + dx * k, a[1] + dz * k) for k in range(8)]
                if all(c in ground and ground[c] == ground.get(a) and _open(b, c, ground) for c in run):
                    fallen_log(b, a[0], ground[a] + 1, a[1], kind if kind not in ("palm", "dead") else "oak", facing=facing, seed=seed + i)
                    break


def _outside(b: Build, cells) -> set:
    """The free cells around `cells` that the open air reaches: not those inside a closed building."""
    if not cells:
        return set()
    lo = [min(p[i] for p in cells) - 1 for i in range(3)]
    hi = [max(p[i] for p in cells) + 1 for i in range(3)]

    def through(p):
        s = b.blocks.get(p, "minecraft:air")
        return s == "minecraft:air" or _is_plant(s) or "_fence" in s or "trapdoor" in s or "lantern" in s
    todo = [(x, hi[1], z) for x in range(lo[0], hi[0] + 1) for z in range(lo[2], hi[2] + 1)]
    seen = set(todo)
    for x, y, z in todo:
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            p = (x + dx, y + dy, z + dz)
            if p not in seen and all(lo[i] <= p[i] <= hi[i] for i in range(3)) and through(p):
                seen.add(p)
                todo.append(p)
    return seen


def overgrow(b: Build, box=None, amount: float = 0.35, seed: int = 0) -> int:
    """Let nature take a wall back: vines hang from ledges and roofs in patches, leaves gather at the
    foot and in corners, moss lies on sills. Only on built blocks, never over doors or glass.
    box: ((x0, y0, z0), (x1, y1, z1)) to stay in one part. amount: 0.1 a hint, 0.35 old, 0.8 a ruin."""
    from .connect import is_full
    from .lint import _natural
    full, count = {}, 0
    if box is not None and len(box) == 6:
        box = (box[:3], box[3:])

    def solid(pos):
        state = b.blocks.get(pos)
        if state is None or state == "minecraft:air":
            return False
        if state not in full:
            full[state] = is_full(state) and not _natural(state.partition("[")[0]) and "glass" not in state
        return full[state]
    cells = [p for p in b.blocks if solid(p) and (box is None or all(min(box[0][i], box[1][i]) <= p[i] <= max(box[0][i], box[1][i]) for i in range(3)))]
    sides = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    sky = {}
    for x, y, z in b.blocks:
        if b.blocks[(x, y, z)] != "minecraft:air":
            sky[(x, z)] = max(y, sky.get((x, z), y))
    outside = _outside(b, cells)
    for x, y, z in sorted(cells):
        for side, (dx, dz) in sides.items():
            pos = (x + dx, y, z + dz)
            if pos not in outside:
                continue                                 # a room, a stair tower
            if not _is_air(b, *pos) or sky.get((pos[0], pos[2]), y - 99) > y + 3 and not _is_air(b, pos[0], y + 1, pos[2]):
                continue
            face = {"north": "south", "south": "north", "east": "west", "west": "east"}[side]
            patch = value_noise3(x, y * 0.4, z, 4.5, seed + 1)
            ledge = not solid((x, y + 1, z)) or not _is_air(b, pos[0], y + 1, pos[2])
            wall = solid((x, y - 1, z)) and solid((x, y - 2, z)) and _is_air(b, pos[0], y - 1, pos[2])      # not a roof
            if ledge and wall and patch < amount * 0.95 + 0.12 and hash01(*pos, seed) < 0.3 + amount * 0.6:
                for k in range(1 + int(hash01(*pos, seed + 2) * (2 + amount * 9))):
                    q = (pos[0], y - k, pos[2])
                    if not _is_air(b, *q) or not solid((x, y - k, z)):
                        break
                    b.set(*q, f"vine[{face}=true]")
                    count += 1
            floor = is_full(b.get(pos[0], y - 1, pos[2]))
            if floor and patch < amount + 0.05 and _is_air(b, *pos):
                v = hash01(*pos, seed + 3)
                door = any("door" in b.get(x + a, y + e, z + c) for a in (-1, 0, 1) for c in (-1, 0, 1) for e in (0, 1))
                if v < amount * 0.5 and not door and not all(_covered(b, pos[0] + a, y, pos[2] + c) or not _is_air(b, pos[0] + a, y, pos[2] + c)
                                                             for a in (-1, 0, 1) for c in (-1, 0, 1)):
                    b.set(*pos, _leaf("oak" if v < amount * 0.35 else "flowering_azalea"))
                    count += 1
        if _is_air(b, x, y + 1, z) and value_noise3(x, y, z, 3.0, seed + 4) < amount * 0.8 and sky.get((x, z)) == y and hash01(x, y, z, seed + 5) < 0.5:
            b.set(x, y + 1, z, "moss_carpet")
            count += 1
    return count
