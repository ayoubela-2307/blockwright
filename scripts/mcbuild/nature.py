"""Nature: trees, rocks, bushes, terrain, paths and ponds (all deterministic by seed)."""
import math
from typing import Dict, Optional, Tuple

from .build import Build
from .families import family
from .material import Material, resolve
from .noise import fbm2, hash01, value_noise3
from .shapes import bezier, line_cells

SIZES = {"small": (5, 6), "medium": (7, 9), "large": (11, 14), "huge": (16, 22)}
BLOB_SCALE = {"small": 0.75, "medium": 1.0, "large": 1.3, "huge": 1.7}
KINDS = {
    "oak": dict(branches=(2, 4), spread=0.45, blob=(2.0, 3.0), flat=0.75),
    "birch": dict(branches=(1, 2), spread=0.25, blob=(1.6, 2.2), flat=0.85, height_mul=1.15),
    "spruce": dict(cone=True),
    "dark_oak": dict(branches=(3, 5), spread=0.5, blob=(2.5, 3.4), flat=0.7, trunk2=True, height_mul=0.8),
    "pale_oak": dict(branches=(3, 5), spread=0.5, blob=(2.5, 3.4), flat=0.7, trunk2=True, height_mul=0.85),
    "cherry": dict(branches=(3, 5), spread=0.6, blob=(2.4, 3.2), flat=0.65, height_mul=0.85),
    "jungle": dict(branches=(2, 4), spread=0.4, blob=(2.5, 3.4), flat=0.7, height_mul=1.4),
    "acacia": dict(branches=(2, 3), spread=0.65, blob=(2.6, 3.4), flat=0.4, height_mul=0.9),
    "mangrove": dict(branches=(2, 4), spread=0.45, blob=(2.0, 3.0), flat=0.75, roots=True),
}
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


def tree(b: Build, x: int, y: int, z: int, kind: str = "oak", height: Optional[int] = None,
         seed: int = 0, size: str = "medium") -> int:
    """An organic tree standing on (x, y - 1, z). Returns cells set."""
    if kind not in KINDS:
        raise ValueError(f"unknown tree kind {kind!r} (use {', '.join(KINDS)})")
    if size not in SIZES:
        raise ValueError(f"size must be one of {', '.join(SIZES)}")
    p = KINDS[kind]
    rng = _Rng(seed, list(KINDS).index(kind), list(SIZES).index(size))
    lo, hi = SIZES[size]
    if height is not None and height < 1:
        raise ValueError("tree height must be >= 1")
    h = height if height is not None else int(round(rng.between(lo, hi + 0.99) * p.get("height_mul", 1.0)))
    two = p.get("trunk2", False) or size in ("large", "huge")
    log = family(kind).get("log")
    leaf = _leaf(kind)
    cx = x + 0.5 if two else x
    cz = z + 0.5 if two else z
    count = 0

    trunk_h = h - max(2, h // 5) if p.get("cone") else max(3, int(h * 0.75))
    for dy in range(trunk_h):
        for dx in ((0, 1) if two else (0,)):
            for dz in ((0, 1) if two else (0,)):
                b.blocks[(x + dx, y + dy, z + dz)] = f"{log}[axis=y]"
                count += 1

    if p.get("cone"):
        base = y + max(2, int(h * 0.25))
        top = y + h
        r0 = {"small": 2, "medium": 3, "large": 4, "huge": 5}[size]
        for ly in range(base, top + 1):
            t = (ly - base) / max(1, top - base)
            R = r0 * (1 - t) + 0.4
            if (ly - base) % 2 == 1:
                R -= 0.9
            R = max(R, 1.0 if two and ly <= top - 1 else 0.0)   # 2x2 trunk stays wrapped
            if two:
                R = max(R, 0.3)                                  # never an empty layer under the tip
            if two and ly >= top - 2 and ly >= y + trunk_h:       # a one-block point, off the 2x2 trunk
                cells = [(x, z)] if ly > top - 1 else [(x, z), (x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)]
                if ly == top - 2:
                    cells = [(x + i, z + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
                for lx, lz in cells:
                    if _free(b, (lx, ly, lz)):
                        b.blocks[(lx, ly, lz)] = leaf
                        count += 1
                continue
            for lx in range(math.floor(cx - R - 1), math.ceil(cx + R + 1) + 1):
                for lz in range(math.floor(cz - R - 1), math.ceil(cz + R + 1) + 1):
                    if (lx - cx) ** 2 + (lz - cz) ** 2 <= (R + 0.5) ** 2 and \
                            _free(b, (lx, ly, lz)):
                        b.blocks[(lx, ly, lz)] = leaf
                        count += 1
        if _free(b, (x, top + 1, z)):
            b.blocks[(x, top + 1, z)] = leaf
            count += 1
        return count

    scale = BLOB_SCALE[size]
    ends = []
    n = int(rng.between(p["branches"][0], p["branches"][1] + 0.99))
    for i in range(n):
        ang = 2 * math.pi * (i / n + rng() * 0.3)
        hs = y + trunk_h * rng.between(0.55, 0.9)
        L = h * p["spread"] * rng.between(0.7, 1.3)
        ex, ez = cx + math.cos(ang) * L, cz + math.sin(ang) * L
        ey = hs + L * rng.between(0.4, 0.8)
        mid = (cx + math.cos(ang) * L * 0.5, hs + L * 0.15, cz + math.sin(ang) * L * 0.5)
        dxh, dyv = math.hypot(ex - cx, ez - cz), ey - hs
        axis = "y" if dyv > dxh else ("x" if abs(math.cos(ang)) >= abs(math.sin(ang)) else "z")
        branch = Build()
        bezier(branch, [(cx, hs, cz), mid, (ex, ey, ez)], f"{log}[axis={axis}]")
        for pos, state in branch.blocks.items():
            if _free(b, pos):
                b.blocks[pos] = state
                count += 1
        ends.append((ex, ey, ez))
    ends.append((cx, y + trunk_h + 0.5, cz))
    for i, (ex, ey, ez) in enumerate(ends):
        r = rng.between(*p["blob"]) * scale
        count += _blob(b, ex, ey, ez, r, r * p["flat"], r, leaf, seed * 31 + i, y)
    if p.get("roots"):
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            b.blocks[(x + dx, y, z + dz)] = "minecraft:mangrove_roots"
            b.blocks[(x + dx, y + 1, z + dz)] = "minecraft:mangrove_roots"
            b.blocks[(x + 2 * dx, y, z + 2 * dz)] = "minecraft:mangrove_roots"
            count += 3
    return count


def bush(b: Build, x: int, y: int, z: int, size: int = 1, seed: int = 0, kind: str = "oak") -> int:
    """Low, noisy blob of leaves sitting on (x, y - 1, z)."""
    if kind not in KINDS and kind not in ("azalea", "flowering_azalea"):
        raise ValueError(f"unknown leaves kind {kind!r} (use a tree kind, azalea or flowering_azalea)")
    r = size + 0.5
    return _blob(b, x, y, z, r, max(size, 1) * 0.8, r, _leaf(kind), seed, y)


def canopy(b: Build, cx: float, cy: float, cz: float, r: float, kind: str = "oak", seed: int = 0,
           flat: float = 0.7) -> int:
    """A noisy blob of leaves centred on (cx, cy, cz), `r` blocks in radius and `flat`
    times as tall: crowns of big custom trees. Grows only into air."""
    if kind not in KINDS and kind not in ("azalea", "flowering_azalea"):
        raise ValueError(f"unknown leaves kind {kind!r} (use a tree kind, azalea or flowering_azalea)")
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
    """Noisy boulder about `size` blocks in radius."""
    rng = _Rng(seed, 77)
    rx, ry, rz = size * rng.between(0.8, 1.2), size * rng.between(0.7, 1.0), size * rng.between(0.8, 1.2)
    fn = resolve(palette) if palette is not None else _default_rock(seed, cy, ry)
    count = 0
    for x in range(math.floor(cx - rx - 1), math.ceil(cx + rx + 1) + 1):
        for y in range(math.floor(cy - ry - 1), math.ceil(cy + ry + 1) + 1):
            for z in range(math.floor(cz - rz - 1), math.ceil(cz + rz + 1) + 1):
                d = ((x - cx) / (rx + 0.5)) ** 2 + ((y - cy) / (ry + 0.5)) ** 2 + ((z - cz) / (rz + 0.5)) ** 2
                if d <= 1 + (value_noise3(x, y, z, 2.0, seed) - 0.5) * 0.5:
                    b.blocks[(x, y, z)] = fn(x, y, z)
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
    """Path along a polyline, replacing the ground surface (needs `ground` or a fixed y)."""
    if ground is None and y is None:
        raise ValueError("path needs ground (from terrain) or a fixed y")
    fn = resolve(spec if spec is not None else
                 Material([("dirt_path", 3), ("coarse_dirt", 1), ("gravel", 1)], scale=2.0))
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


def pond(b: Build, cx: int, cz: int, r: float, ground: Dict, depth: int = 2, seed: int = 0) -> int:
    """Carve a noisy round pond into terrain and fill it with water (never above the
    original ground). Updates `ground` to the new surface."""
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
    shore_mat = Material([("sand", 2), ("gravel", 1), ("grass_block", 2)], seed=seed + 1)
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


_SOIL = ("grass_block", "podzol", "moss_block", "mycelium")


def undergrowth(b: Build, ground: Dict, density: float = 0.25, flowers=("oxeye_daisy", "cornflower", "poppy"),
                seed: int = 0) -> int:
    """Planting in drifts, not confetti: grass and ferns grow in patches, each flower kind in
    its own patch, and everything gathers at the foot of walls, trunks and rocks. Plants only
    grow into air on grass. density: rough share of the open grass that gets a plant."""
    count = 0
    for (x, z), y in ground.items():
        soil = b.blocks.get((x, y, z), "")
        if soil.partition("[")[0].replace("minecraft:", "") not in _SOIL or not _is_air(b, x, y + 1, z):
            continue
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
        elif foot and v < 0.3:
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
