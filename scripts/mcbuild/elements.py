"""Architectural elements.

Wall convention: elements on a wall take the wall cell (x, y, z) and `facing`, the
direction the outside of the wall faces (north, south, east or west).
Every function overwrites what is in its way and returns how many cells it set.
"""
from typing import Tuple

from .blockstate import parse_state, format_state
from .build import Build
from .families import STONES, WOODS, family
from .material import resolve

FAMILY_NAMES = set(WOODS) | set(STONES)
DIRS = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east"}


def _dir(facing: str) -> Tuple[int, int]:
    if facing not in DIRS:
        raise ValueError("facing must be north, south, east or west")
    return DIRS[facing]


def _along(facing: str) -> Tuple[int, int]:
    """Unit step along the wall (x for north/south walls, z for east/west walls)."""
    return (1, 0) if facing in ("north", "south") else (0, 1)


def _with(state: str, **props) -> str:
    name, p = parse_state(state)
    p.update({k: str(v) for k, v in props.items()})
    return format_state(name, p)


def _family_or_none(spec):
    """A Family when spec is exactly a family name ('oak', 'stone_brick'); block ids
    such as 'oak_planks' or 'stone_bricks' are used as plain blocks."""
    if isinstance(spec, str) and spec.split(":", 1)[-1] in FAMILY_NAMES:
        return family(spec)
    return None


def column(b: Build, x, y, z, height: int, spec, base=None, capital=None) -> int:
    """Vertical column; optional base (bottom cell) and capital (top cell)."""
    if height < 1:
        raise ValueError("height must be >= 1")
    b.fill(x, y, z, x, y + height - 1, z, spec)
    if base is not None:
        b.set(x, y, z, base)
    if capital is not None and height > 1:
        b.set(x, y + height - 1, z, capital)
    return height


def beam(b: Build, p0, p1, wood: str) -> int:
    """Axis-aligned log beam with the right `axis`. wood: 'oak', 'stripped_spruce'..."""
    diffs = [i for i in range(3) if p0[i] != p1[i]]
    if len(diffs) > 1:
        raise ValueError("beam must be straight along x, y or z")
    axis = "xyz"[diffs[0]] if diffs else "y"
    if wood.startswith("stripped_"):
        log = family(wood[len("stripped_"):]).get("stripped_log")
    else:
        log = family(wood).get("log")
    state = f"{log}[axis={axis}]"
    lo = [min(p0[i], p1[i]) for i in range(3)]
    hi = [max(p0[i], p1[i]) for i in range(3)]
    b.fill(lo[0], lo[1], lo[2], hi[0], hi[1], hi[2], state)
    return (hi[0] - lo[0] + 1) * (hi[1] - lo[1] + 1) * (hi[2] - lo[2] + 1)


def window(b: Build, x, y, z, facing: str, width: int = 1, height: int = 2,
           glass: str = "glass_pane", sill=None, shutters=None, lintel=None, recess: int = 1) -> int:
    """Window opening of width x height whose first column is (x, z) shifted so the
    window is centred (width 2 starts at x). Panes sit `recess` blocks inside the wall."""
    if width < 1 or height < 1:
        raise ValueError("window width and height must be >= 1")
    fx, fz = _dir(facing)
    ax, az = _along(facing)
    start = -((width - 1) // 2)
    count = 0
    cols = [(x + ax * (start + i), z + az * (start + i)) for i in range(width)]
    if all(b.get(cx, yy, cz) == "minecraft:air" for cx, cz in cols for yy in range(y, y + height)):
        raise ValueError(f"no wall at ({x}, {y}, {z}) for this window: build the wall first")
    if shutters is not None:
        fam = _family_or_none(shutters)
        shutters = fam.get("trapdoor") if fam is not None else shutters
    # Recess only as deep as the wall is thick: a pane must stay inside the wall.
    depth = 0
    while depth < recess and all(b.get(cx - fx * (depth + 1), yy, cz - fz * (depth + 1)) != "minecraft:air"
                                 for cx, cz in cols for yy in range(y, y + height)):
        depth += 1
    for cx, cz in cols:
        for yy in range(y, y + height):
            for d in range(depth):
                b.set(cx - fx * d, yy, cz - fz * d, "air")
            b.set(cx - fx * depth, yy, cz - fz * depth, glass)
            count += 1
    if sill is not None:
        fam = _family_or_none(sill)
        for cx, cz in cols:
            if fam is not None and fam.stairs:
                state = f"{fam.stairs}[facing={OPPOSITE[facing]},half=top,shape=straight]"
            elif fam is not None:
                state = fam.block
            else:
                state = sill
            b.set(cx + fx, y - 1, cz + fz, state)
            count += 1
    if lintel is not None:
        fn = resolve(lintel)
        for cx, cz in cols:
            b.blocks[(cx, y + height, cz)] = fn(cx, y + height, cz)
            count += 1
    if shutters is not None:
        sides = [(cols[0][0] - ax, cols[0][1] - az), (cols[-1][0] + ax, cols[-1][1] + az)]
        for sx, sz in sides:
            for yy in range(y, y + height):
                b.set(sx + fx, yy, sz + fz, _with(shutters, facing=facing, open="true", half="bottom"))
                count += 1
    return count


def door(b: Build, x, y, z, facing: str, wood: str = "oak", hinge: str = "left") -> int:
    """Two-block door in the wall cell (x, y, z); `facing` is the wall's outside."""
    _dir(facing)
    d = family(wood).get("door")
    inward = OPPOSITE[facing]
    for half, yy in (("lower", y), ("upper", y + 1)):
        b.set(x, yy, z, f"{d}[facing={inward},half={half},hinge={hinge},open=false,powered=false]")
    return 2


def balcony(b: Build, x, y, z, facing: str, width: int, depth: int, floor, railing) -> int:
    """Floor sticking out of the wall at height y, railing on the three free edges (y + 1)."""
    fx, fz = _dir(facing)
    ax, az = _along(facing)
    start = -((width - 1) // 2)
    count = 0
    for i in range(width):
        for d in range(1, depth + 1):
            cx = x + ax * (start + i) + fx * d
            cz = z + az * (start + i) + fz * d
            b.set(cx, y, cz, floor)
            count += 1
            if d == depth or i in (0, width - 1):
                b.set(cx, y + 1, cz, railing)
                count += 1
    return count


def chimney(b: Build, x, z, y0, y1, spec, cap="cobblestone_wall", smoke: bool = False) -> int:
    """Column from y0 to y1 with a cap on top; smoke=True hides a signal campfire under the cap."""
    b.fill(x, y0, z, x, y1, z, spec)
    if smoke:
        b.set(x, y1, z, "campfire[facing=north,lit=true,signal_fire=true,waterlogged=false]")
    if cap is not None:
        b.set(x, y1 + 1, z, cap)
    return y1 - y0 + 1 + (1 if cap is not None else 0)


def trim(b: Build, x0, z0, x1, z1, y, spec, outward: int = 1) -> int:
    """Cornice ring around the rectangle, `outward` blocks outside it. A family name
    with stairs gives upside-down stairs facing inward; anything else is used as is."""
    xa, xb = min(x0, x1) - outward, max(x0, x1) + outward
    za, zb = min(z0, z1) - outward, max(z0, z1) + outward
    fam = _family_or_none(spec)
    use_stairs = fam is not None and fam.stairs is not None
    fn = None if use_stairs else resolve(fam.block if fam is not None else spec)
    count = 0
    for xx in range(xa, xb + 1):
        for zz in range(za, zb + 1):
            if xa < xx < xb and za < zz < zb:
                continue
            if use_stairs:
                side = "north" if zz == za else "south" if zz == zb else "west" if xx == xa else "east"
                b.set(xx, y, zz, f"{fam.stairs}[facing={OPPOSITE[side]},half=top,shape=straight]")
            else:
                b.blocks[(xx, y, zz)] = fn(xx, y, zz)
            count += 1
    return count
