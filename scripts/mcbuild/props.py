"""Small outdoor things that tell that somebody lives here: wells, lamps, benches, carts, fences,
gardens, woodpiles. A few, placed where they are used, do more for a scene than another house.

(x, y, z) is always the first free block above the ground. `ground` is the dict terrain() returns.
"""
from typing import Dict, Optional

from .build import Build
from .elements import DIRS, OPPOSITE
from .families import family
from .material import Material, resolve
from .noise import hash01
from .shapes import line_cells

_LEFT = {"north": "west", "west": "south", "south": "east", "east": "north"}
LAMPS = ("lantern", "hanging", "double", "stone")
LOADS = ("hay", "barrels", "pumpkins", "logs", "flowers", "empty")
CROPS = ("wheat", "carrots", "potatoes", "beetroots")


def _check(value, allowed, what):
    if value not in allowed:
        raise ValueError(f"unknown {what} {value!r} (use {', '.join(allowed)})")


def _face(facing: str):
    if facing not in ("north", "south", "east", "west"):
        raise ValueError("facing must be north, south, east or west")
    return DIRS[facing], DIRS[_LEFT[facing]]


def _air(b: Build, x, y, z) -> bool:
    return b.get(x, y, z) == "minecraft:air"


def well(b: Build, x: int, y: int, z: int, wood: str = "spruce", stone="cobblestone", seed: int = 0) -> int:
    """A village well, 5 wide with its roof: worn kerb, water below, a bucket on a chain."""
    n0 = len(b.blocks)
    fam, kerb = family(wood), family(stone)
    worn = Material([(kerb.block, 3), ("mossy_cobblestone" if stone == "cobblestone" else kerb.block, 2)], seed=seed)
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            rim = dx or dz
            for dy in range(-4, 0):
                b.set(x + dx, y + dy, z + dz, worn if rim else ("water" if dy < -1 else "air") if dy > -4 else worn)
            if rim:
                corner = dx and dz
                b.set(x + dx, y, z + dz, worn if corner else f"{kerb.get('slab')}[type={'double' if hash01(x + dx, y, z + dz, seed) < 0.3 else 'top'}]")
            else:
                b.set(x, y, z, "air")
    for dx in (-1, 1):
        for dy in (1, 2):
            b.set(x + dx, y + dy, z, fam.get("fence"))
    for dz in (-2, -1, 0, 1, 2):                         # a little gable roof along x
        for dx in range(-2, 3):
            if abs(dz) == 2:
                b.set(x + dx, y + 3, z + dz, f"{fam.get('stairs')}[facing={'south' if dz < 0 else 'north'},half=bottom,shape=straight]")
            elif abs(dz) == 1:
                b.set(x + dx, y + 4, z + dz, f"{fam.get('stairs')}[facing={'south' if dz < 0 else 'north'},half=bottom,shape=straight]")
            else:
                b.set(x + dx, y + 5, z, f"{fam.get('slab')}[type=bottom]")
    for dx in (-1, 0, 1):
        b.set(x + dx, y + 3, z, f"{fam.get('stripped_log')}[axis=x]")
    b.set(x, y + 2, z, "iron_chain[axis=y]")
    b.set(x, y + 1, z, "cauldron")
    return len(b.blocks) - n0


def lamp_post(b: Build, x: int, y: int, z: int, style: str = "hanging", wood: str = "spruce", height: int = 4, facing: str = "south",
              light: str = "lantern") -> int:
    """A lamp post. style: "lantern" (on a post), "hanging" (from an arm), "double", "stone"."""
    _check(style, LAMPS, "lamp")
    if height < 2:
        raise ValueError("height must be >= 2")
    (fx, fz), _ = _face(facing)
    n0, fam = len(b.blocks), family(wood)
    foot = "cobblestone_wall" if style != "stone" else "stone_bricks"
    post = fam.get("fence") if style != "stone" else "stone_brick_wall"
    b.set(x, y, z, foot)
    b.fill(x, y + 1, z, x, y + height - 1, z, post)
    if style in ("lantern", "stone"):
        b.set(x, y + height, z, f"{light}[hanging=false]")
        if style == "stone":
            b.set(x, y + height + 1, z, "stone_brick_slab[type=bottom]")
    else:
        for side in ((1,) if style == "hanging" else (1, -1)):
            b.set(x + fx * side, y + height - 1, z + fz * side, post)
            b.set(x + fx * side, y + height - 2, z + fz * side, f"{light}[hanging=true]")
        b.set(x, y + height, z, f"{fam.get('slab')}[type=bottom]")
    return len(b.blocks) - n0


def bench(b: Build, x: int, y: int, z: int, facing: str = "south", wood: str = "spruce", length: int = 2) -> int:
    """A bench looking towards `facing`, `length` seats long, with arm rests."""
    if length < 1:
        raise ValueError("length must be >= 1")
    _, (lx, lz) = _face(facing)
    n0, fam = len(b.blocks), family(wood)
    for i in range(length):
        b.set(x + lx * i, y, z + lz * i, f"{fam.get('stairs')}[facing={OPPOSITE[facing]},half=bottom,shape=straight]")
        for d in (1, 2):                                 # legs where the ground falls away
            if not _air(b, x + lx * i, y - d, z + lz * i):
                break
            b.set(x + lx * i, y - d, z + lz * i, fam.get("fence"))
    for i, side in ((-1, OPPOSITE[_LEFT[facing]]), (length, _LEFT[facing])):
        if _air(b, x + lx * i, y, z + lz * i):
            b.set(x + lx * i, y, z + lz * i, f"{fam.get('trapdoor')}[facing={side},half=bottom,open=true]")
    return len(b.blocks) - n0


def cart(b: Build, x: int, y: int, z: int, facing: str = "south", wood: str = "spruce", load: str = "hay", seed: int = 0) -> int:
    """A two-wheeled cart, its shafts towards `facing`: 2 wide, 3 long plus the shafts."""
    _check(load, LOADS, "load")
    (fx, fz), (lx, lz) = _face(facing)
    n0, fam = len(b.blocks), family(wood)

    def at(along, across, up):
        return x + fx * along + lx * across, y + up, z + fz * along + lz * across
    for a in range(3):
        for c in (0, 1):
            b.set(*at(a, c, 0), f"{fam.get('slab')}[type=top]")
    side = {0: OPPOSITE[_LEFT[facing]], 1: _LEFT[facing]}
    for c in (0, 1):
        out = -1 if c == 0 else 2
        b.set(*at(1, out, 0), f"grindstone[face=wall,facing={side[c]}]")       # the wheels
        for a in (0, 2):
            b.set(*at(a, out, 0), f"{fam.get('trapdoor')}[facing={side[c]},half=top,open=true]")
        b.set(*at(3, c, 0), f"{fam.get('fence')}")
    goods = {"hay": ("hay_block[axis=y]",), "barrels": ("barrel[facing=up]", "barrel[facing=up]", "chest[facing=south]"),
             "pumpkins": ("pumpkin", "pumpkin", "melon", "carved_pumpkin[facing=south]"), "logs": (f"{fam.get('log')}[axis={'z' if fz else 'x'}]",),
             "flowers": ("flowering_azalea", "azalea", "potted_poppy"), "empty": ()}[load]
    if goods:
        for a in range(3):
            for c in (0, 1):
                v = hash01(*at(a, c, 0), seed)
                if v < 0.85:
                    b.set(*at(a, c, 1), goods[int(v * 97) % len(goods)])
                    if load in ("hay", "logs") and a < 2 and hash01(*at(a, c, 1), seed) < 0.45:
                        b.set(*at(a, c, 2), goods[0])
    return len(b.blocks) - n0


def woodpile(b: Build, x: int, y: int, z: int, facing: str = "south", kind: str = "spruce", length: int = 4, height: int = 2, seed: int = 0) -> int:
    """Split logs stacked with their ends towards `facing`, uneven on top, held by two stakes."""
    if length < 1 or height < 1:
        raise ValueError("length and height must be >= 1")
    (fx, fz), (lx, lz) = _face(facing)
    n0, fam = len(b.blocks), family(kind)
    axis = "z" if fz else "x"
    for i in range(length):
        top = height - (hash01(x + i, y, z, seed) < 0.35 and height > 1)
        for j in range(top):
            log = fam.get("stripped_log") if hash01(x + i, y + j, z, seed + 1) < 0.25 else fam.get("log")
            b.set(x + lx * i, y + j, z + lz * i, f"{log}[axis={axis}]")
        if hash01(x + i, 1, z, seed + 2) < 0.3:
            b.set(x + lx * i, y + top, z + lz * i, f"{fam.get('slab')}[type=bottom]")
    for i in (-1, length):
        if _air(b, x + lx * i, y, z + lz * i):
            b.fill(x + lx * i, y, z + lz * i, x + lx * i, y + height - 1, z + lz * i, fam.get("fence"))
    return len(b.blocks) - n0


def crates(b: Build, x: int, y: int, z: int, n: int = 5, seed: int = 0) -> int:
    """A heap of barrels, crates and sacks, for walls, docks and market corners."""
    if n < 1:
        raise ValueError("n must be >= 1")
    n0 = len(b.blocks)
    goods = ("barrel[facing=up]", "barrel[facing=north]", "barrel[facing=east]", "composter", "hay_block[axis=y]", "chest[facing=south]")
    spots = sorted(((dx, dz) for dx in range(-1, 3) for dz in range(-1, 3)), key=lambda c: (abs(c[0]) + abs(c[1]) + hash01(*c, 3, seed), c))
    placed = []
    for dx, dz in spots:
        if len(placed) < max(1, round(n * 0.7)) and _air(b, x + dx, y, z + dz) and not _air(b, x + dx, y - 1, z + dz):
            b.set(x + dx, y, z + dz, goods[int(hash01(x + dx, y, z + dz, seed) * len(goods))])
            placed.append((dx, dz))
    for dx, dz in placed[:n - len(placed)]:
        if "composter" not in b.get(x + dx, y, z + dz):
            b.set(x + dx, y + 1, z + dz, ("barrel[facing=up]", "lantern[hanging=false]", "potted_fern")[int(hash01(dx, 9, dz, seed) * 3)])
    return len(b.blocks) - n0


def garden_bed(b: Build, x0: int, z0: int, x1: int, z1: int, y: int, crops=CROPS, wood: str = "spruce", seed: int = 0) -> int:
    """A vegetable plot edged with logs: rows of crops of uneven age, a ditch of water in the
    middle row. y is the layer of the soil; the plants stand on y + 1."""
    xa, xb, za, zb = min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1)
    if xb - xa < 3 or zb - za < 3:
        raise ValueError("a garden bed needs at least 4x4 blocks")
    n0, log = len(b.blocks), family(wood).get("stripped_log")
    along_x = xb - xa >= zb - za
    middle = (za + zb) // 2 if along_x else (xa + xb) // 2
    for x in range(xa, xb + 1):
        for z in range(za, zb + 1):
            on_x, on_z = z in (za, zb), x in (xa, xb)
            if on_x or on_z:
                b.set(x, y, z, f"{log}[axis={'y' if on_x and on_z else 'x' if on_x else 'z'}]")
                continue
            row = z if along_x else x
            if row == middle:
                b.set(x, y, z, "water")
                continue
            b.set(x, y, z, "farmland[moisture=7]")
            crop = crops[(row - (za if along_x else xa)) % len(crops)]
            full = 3 if crop == "beetroots" else 7
            v = hash01(x, y, z, seed)
            if v > 0.06:                                 # a gap here and there
                b.set(x, y + 1, z, f"{crop}[age={max(1, round(full * (0.55 + 0.45 * hash01(x, 2, z, seed))))}]")
    return len(b.blocks) - n0


def scarecrow(b: Build, x: int, y: int, z: int, facing: str = "south") -> int:
    """A scarecrow, 3 high."""
    _, (lx, lz) = _face(facing)
    b.set(x, y, z, "spruce_fence")
    b.set(x, y + 1, z, "hay_block[axis=y]")
    for s in (-1, 1):
        b.set(x + lx * s, y + 1, z + lz * s, "spruce_fence")
    b.set(x, y + 2, z, f"carved_pumpkin[facing={facing}]")
    return 5


def fence_line(b: Build, points_xz, ground: Dict, wood: str = "spruce", posts: int = 5, worn: float = 0.08, gates=(), seed: int = 0) -> int:
    """A fence along a polyline that follows the ground, with log posts every `posts` blocks.
    worn: share of it that is missing or overgrown. gates: (x, z) cells left as gates."""
    n0, fam, gates = len(b.blocks), family(wood), {tuple(g) for g in gates}
    cells = []
    for (ax, az), (bx, bz) in zip(points_xz, points_xz[1:]):
        for cx, _, cz in line_cells((ax, 0, az), (bx, 0, bz)):
            if cells and cells[-1][0] != cx and cells[-1][1] != cz:
                cells.append((cells[-1][0], cz))         # fences only join along the axes
            if not cells or cells[-1] != (cx, cz):
                cells.append((cx, cz))
    for i, (x, z) in enumerate(cells):
        if (x, z) not in ground:
            continue
        y = ground[(x, z)] + 1
        if not _air(b, x, y, z) and "grass" not in b.get(x, y, z) and "fern" not in b.get(x, y, z):
            continue
        prev = cells[i - 1] if i else cells[min(1, len(cells) - 1)]
        step = max(0, max(ground.get(c, y - 1) for c in (prev, cells[min(i + 1, len(cells) - 1)])) + 1 - y)
        v = hash01(x, y, z, seed)
        if (x, z) in gates:
            b.set(x, y, z, f"{fam.get('fence_gate')}[facing={'north' if prev[0] != x else 'east'},open={'true' if v < 0.5 else 'false'}]")
        elif posts and i % posts == 0:
            b.set(x, y, z, f"{fam.get('log')}[axis=y]")
            if v < 0.35:
                b.set(x, y + 1, z, f"{fam.get('slab')}[type=bottom]")
        elif v < worn:
            b.set(x, y, z, "oak_leaves[persistent=true]" if v < worn * 0.5 else "air")
        else:
            for k in range(min(2, step) + 1):            # no hole where the ground steps up
                b.set(x, y + k, z, fam.get("fence"))
    return len(b.blocks) - n0


def campfire_ring(b: Build, x: int, y: int, z: int, wood: str = "spruce", seed: int = 0) -> int:
    """A fire in a ring of stones sunk in trodden earth, with log seats around it."""
    n0, fam = len(b.blocks), family(wood)
    soil = Material([("coarse_dirt", 3), ("gravel", 1), ("dirt_path", 2)], seed=seed)
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            if dx * dx + dz * dz <= 8 + 3 * hash01(x + dx, 0, z + dz, seed) and not _air(b, x + dx, y - 1, z + dz):
                b.set(x + dx, y - 1, z + dz, soil)
                if not _air(b, x + dx, y, z + dz):
                    b.set(x + dx, y, z + dz, "air")
    b.set(x, y, z, "campfire[facing=north,lit=true]")
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        b.set(x + dx, y - 1, z + dz, "cobblestone")
        if hash01(x + dx, 4, z + dz, seed) < 0.75:
            b.set(x + dx, y, z + dz, "cobblestone_slab[type=bottom]" if hash01(dx, 5, dz, seed) < 0.5 else "stone_button[face=floor,facing=north]")
    for i, (dx, dz, axis) in enumerate(((0, -3, "x"), (-3, 0, "z"), (3, 1, "z"))):
        if hash01(i, 6, x + z, seed) < 0.85:
            for k in (0, 1):
                b.set(x + dx + (k if axis == "x" else 0), y, z + dz + (k if axis == "z" else 0), f"{fam.get('stripped_log')}[axis={axis}]")
    return len(b.blocks) - n0


def flower_bed(b: Build, x0: int, z0: int, x1: int, z1: int, y: int, back: str = "north", edge: Optional[str] = None, seed: int = 0,
               tall=("rose_bush", "peony", "lilac"), middle=("allium", "cornflower", "oxeye_daisy", "fern"),
               low=("azure_bluet", "poppy", "pink_petals[flower_amount=4,facing=north]")) -> int:
    """A planted border: tall plants at the back, low ones in front, each kind in its own drift.
    y is the layer of the soil. back: the side of the wall or hedge behind it. edge: a block for the rim."""
    xa, xb, za, zb = min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1)
    (bx, bz), _ = _face(back)
    depth = (zb - za if bz else xb - xa) + 1
    soil = Material([("grass_block", 3), ("coarse_dirt", 1), ("rooted_dirt", 1)], seed=seed)
    rim = resolve(edge) if edge else None
    n0 = len(b.blocks)
    for x in range(xa, xb + 1):
        for z in range(za, zb + 1):
            d = {"north": z - za, "south": zb - z, "west": x - xa, "east": xb - x}[back]      # 0: at the back
            along = x if bz else z
            if rim is not None and d == depth - 1:
                b.blocks[(x, y, z)] = rim(x, y, z)
                continue
            b.set(x, y, z, soil)
            if not _air(b, x, y + 1, z) or hash01(x, 1, z, seed) < 0.1:
                continue
            drift = int((along + 1.5 * hash01(x, 2, z, seed)) / 2.6 + 7 * hash01(seed, 3, 0))
            share = d / max(1, depth - (2 if rim else 1))
            if share < 0.34 and _air(b, x, y + 2, z):
                name = tall[drift % len(tall)]
                b.set(x, y + 1, z, f"{name}[half=lower]")
                b.set(x, y + 2, z, f"{name}[half=upper]")
            else:
                group = middle if share < 0.7 else low
                b.set(x, y + 1, z, group[drift % len(group)])
    return len(b.blocks) - n0
