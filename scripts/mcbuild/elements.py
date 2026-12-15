"""Architectural elements.

Wall convention: elements on a wall take the wall cell (x, y, z) and `facing`, the
direction the outside of the wall faces (north, south, east or west).
Every function overwrites what is in its way and returns how many cells it set.
"""
from typing import Dict, Optional, Tuple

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


def _log(wood: str) -> str:
    """The log of a wood family; 'stripped_spruce' gives the stripped log."""
    if wood.startswith("stripped_") and wood[len("stripped_"):] in WOODS:
        return family(wood[len("stripped_"):]).get("stripped_log")
    return family(wood).get("log") if _family_or_none(wood) is not None else wood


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
    log = _log(wood) if wood.startswith("stripped_") else family(wood).get("log")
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


def flower_box(b: Build, x, y, z, facing: str, width: int = 1, wood: str = "spruce",
               flowers=("poppy", "dandelion", "azure_bluet", "oxeye_daisy")) -> int:
    """Potted flowers on a wooden ledge outside a window whose lowest pane is at y: same
    position, facing and width as window(). Replaces the window's own sill."""
    fx, fz = _dir(facing)
    ax, az = _along(facing)
    stairs = family(wood).get("stairs")
    start = -((width - 1) // 2)
    for i in range(width):
        cx, cz = x + ax * (start + i) + fx, z + az * (start + i) + fz
        b.set(cx, y - 1, cz, f"{stairs}[facing={OPPOSITE[facing]},half=top,shape=straight]")
        b.set(cx, y, cz, f"potted_{flowers[(cx + cz + i) % len(flowers)]}")
    return 2 * width


def _full_glass(state: str):
    """The whole block that replaces a pane ("glass_pane" -> "minecraft:glass"), None for anything else."""
    bid = state.partition("[")[0]
    return bid[:-5] if bid.endswith("glass_pane") else None


def flight(points, top: int, foot: int, width: int = 2, side: str = "left") -> Dict[Tuple[int, int], Tuple[int, Optional[str]]]:
    """Plan of an outdoor stair that can be climbed without jumping: {(x, z): (y, facing or None for flat)}.
    points: its corners from the top, one straight leg along x or z between two; top: y of the ground block it starts from
    (its surface is level with the first step); foot: y of the ground block it ends on. Straight flights, a flat landing at
    each turn, spare length spread as flat rows. width: extra lanes lie on `side` ("left" or "right" of who goes down).
    Build it with lay_flight. Follow a curve with short legs, never with steps that turn at every block."""
    if side not in ("left", "right") or width < 1 or len(points) < 2 or top < foot:
        raise ValueError("flight needs two points or more, top >= foot, width >= 1 and side left or right")
    turn = 1 if side == "right" else -1
    legs = []
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        if (ax != bx) == (az != bz):
            raise ValueError(f"the leg {(ax, az)} -> {(bx, bz)} must follow x or z")
        n = abs(bx - ax) + abs(bz - az)
        d = ((bx > ax) - (bx < ax), (bz > az) - (bz < az))
        legs.append((ax, az, d, (-d[1] * turn, d[0] * turn), n))
    rows, lanes = [], range(width)                       # (cells, facing up or None)
    for k, (ax, az, d, o, n) in enumerate(legs):
        if k == 0:
            rows.append(([(ax + o[0] * i, az + o[1] * i) for i in lanes], None, True))
        corner = k + 1 < len(legs) and legs[k + 1][2] != d
        if corner:
            d2, o2 = legs[k + 1][2], legs[k + 1][3]
            x, z = points[k + 1]
            square = {(x + o[0] * i + o2[0] * j, z + o[1] * i + o2[1] * j) for i in lanes for j in lanes}
        else:
            square = set()
        before = {c for r in rows for c in r[0]}
        up = next(f for f, v in DIRS.items() if v == (-d[0], -d[1]))
        for i in range(1, n + 1):
            row = [(ax + d[0] * i + o[0] * j, az + d[1] * i + o[1] * j) for j in lanes]
            if not any(c in square or c in before for c in row):
                rows.append((row, up, False))
        if square:
            rows.append((sorted(square), None, True))
    free = [i for i, r in enumerate(rows) if not r[2]]
    need = top - foot
    if len(free) < need:
        raise ValueError(f"the flight goes down {need} blocks but has room for {len(free)} steps: make its legs longer")
    spare = len(free) - need
    flat = {free[min(len(free) - 1, (2 * i + 1) * len(free) // (2 * spare))] for i in range(spare)} if spare else set()
    out, y = {}, top
    for i, (cells, up, landing) in enumerate(rows):
        step = not landing and i not in flat
        for c in cells:
            out[c] = (y, up if step else None)
        if step:
            y -= 1
    return out


def lay_flight(b: Build, plan, spec, landing=None, under=None, deep: int = 2, headroom: int = 3) -> int:
    """Lay a flight(): stairs of family `spec`, flat rows in `landing` (default: the block of the family), `deep` blocks of
    `under` (default: the same as landing) below each, and `headroom` blocks of air above."""
    f = family(spec)
    flat = landing or f.get("block")
    for (x, z), (y, up) in plan.items():
        if deep > 0:
            b.fill(x, y - deep, z, x, y - 1, z, under or flat)
        b.set(x, y, z, f"{f.get('stairs')}[facing={up},half=bottom,shape=straight]" if up else flat)
    for (x, z), (y, up) in plan.items():
        b.fill(x, y + 1, z, x, y + headroom, z, "air")
    return len(plan)


def _door_window(blocks, x, y, z, ax, az) -> list:
    """Every glass cell, pane or block, of the windows that touch the door whose lower half is at (x, y, z); (ax, az) runs
    along its wall."""
    todo = [(x + ax * s, y + h, z + az * s) for s in (-1, 1) for h in (0, 1)] + [(x, y + 2, z)]
    seen = set()
    while todo:
        c = todo.pop()
        bid = blocks.get(c, "").partition("[")[0]
        if c in seen or not bid.endswith(("glass_pane", ":glass", "_glass")):
            continue
        seen.add(c)
        todo += [(c[0] + i, c[1] + j, c[2] + k) for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    return sorted(seen)


def _flush(b: Build, x, y, z, ax, az) -> int:
    count = 0
    for c in _door_window(b.blocks, x, y, z, ax, az):
        whole = _full_glass(b.get(*c))
        if whole:
            b.set(*c, whole)
            count += 1
    return count


def flush_doors(b: Build) -> int:
    """Whole glass in every window that touches a door: a pane stands in the middle of its block and a door on the edge, which
    leaves a gap, and panes mixed with blocks in one window look patched. door() does it for the glass already there; call this
    at the end when windows come after the doors."""
    count = 0
    for (x, y, z), s in list(b.blocks.items()):
        if "_door[" in s and "half=lower" in s:
            ax, az = _along("north" if "facing=north" in s or "facing=south" in s else "east")
            count += _flush(b, x, y, z, ax, az)
    return count


def door(b: Build, x, y, z, facing: str, wood: str = "oak", hinge: str = "left",
         step=None, frame=None) -> int:
    """Two-block door in the wall cell (x, y, z); `facing` is the wall's outside.
    `step`: a family name; puts a stair outside at y - 1 when that cell is empty (the floor
    is above the ground), so nobody has to jump. `frame`: a wood family; log posts on both
    sides and a lintel above, so the door sits in a finished frame."""
    fx, fz = _dir(facing)
    d = family(wood).get("door")
    inward = OPPOSITE[facing]
    count = 0
    ax, az = _along(facing)
    _flush(b, x, y, z, ax, az)
    if frame is not None:
        log = _log(frame)
        for side in (-1, 1):
            b.fill(x + ax * side, y, z + az * side, x + ax * side, y + 2, z + az * side, f"{log}[axis=y]")
            count += 3
        b.set(x, y + 2, z, f"{log}[axis={'x' if ax else 'z'}]")
        count += 1
    for half, yy in (("lower", y), ("upper", y + 1)):
        b.set(x, yy, z, f"{d}[facing={inward},half={half},hinge={hinge},open=false,powered=false]")
        count += 1
    if step is not None and b.get(x + fx, y - 1, z + fz) == "minecraft:air":
        b.set(x + fx, y - 1, z + fz, f"{family(step).get('stairs')}[facing={inward},half=bottom]")
        count += 1
    return count


def timber_frame(b: Build, x0, z0, x1, z1, y0, y1, frame: str, infill, step: int = 4) -> int:
    """The four walls of a storey as a closed timber frame: log posts at the corners and
    every `step` blocks running the full height y0..y1, log beams along the bottom (y0)
    and top (y1), and `infill` in the panels. Logs only for the frame, never as infill.
    A post that would leave a one-block bay next to a corner is skipped."""
    log = _log(frame)
    fill = resolve(infill)

    def posts(a, c):
        ps = [p for p in range(a, c, step) if c - p >= 2]
        return set(ps) | {a, c}
    px, pz = posts(x0, x1), posts(z0, z1)
    count = 0
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if x not in (x0, x1) and z not in (z0, z1):
                    continue
                on_x_wall = z in (z0, z1)
                post = (x in px) if on_x_wall else (z in pz)
                if x in (x0, x1) and z in (z0, z1):
                    post = True
                if post:
                    state = f"{log}[axis=y]"
                elif y in (y0, y1):
                    state = f"{log}[axis={'x' if on_x_wall else 'z'}]"
                else:
                    state = fill(x, y, z)
                b.set(x, y, z, state)
                count += 1
    return count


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


def chimney(b: Build, x, z, y0=None, y1=None, spec="bricks", cap="auto", smoke: bool = False) -> int:
    """Chimney stack. smoke=True ends it with a signal campfire, hidden by open trapdoors around it; otherwise
    a cobblestone wall tops it. `cap`: another block on top, or None.

    y0=None: it comes out of the roof at (x, z), so build the roof first. y1=None: one block above
    the highest roof within 5 blocks. A y0 on the ground gives a stack along the whole wall:
    only when the user asks for one."""
    def top(i, k):
        ys = [y for (a, y, c), s in b if a == i and c == k and "leaves" not in s and "vine" not in s]
        return max(ys, default=None)

    if y0 is None:
        y0 = top(x, z)
        if y0 is None:
            raise ValueError(f"no roof at x={x}, z={z}: build the roof before its chimney")
    if y1 is None:
        near = {(a, c) for a in range(x - 5, x + 6) for c in range(z - 5, z + 6)}
        y1 = max([y for (a, y, c), s in b if (a, c) in near and "leaves" not in s and "vine" not in s] + [y0 + 1]) + 1
    b.fill(x, y0, z, x, y1, z, spec)
    if smoke:
        b.set(x, y1, z, "campfire[facing=north,lit=true,signal_fire=true,waterlogged=false]")
    n = y1 - y0 + 1
    if smoke and cap == "auto":
        for dx, dz, facing in ((0, -1, "north"), (0, 1, "south"), (1, 0, "east"), (-1, 0, "west")):
            if b.get(x + dx, y1, z + dz) == "minecraft:air":
                b.set(x + dx, y1, z + dz, f"spruce_trapdoor[facing={facing},half=bottom,open=true]")
                n += 1
    elif cap is not None:
        b.set(x, y1 + 1, z, "cobblestone_wall" if cap == "auto" else cap)
        n += 1
    return n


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


# --------------------------------------------------------------------------
def _side_cells(x0, z0, x1, z1):
    """Rectangle ring as four sides, each listed from its starting corner."""
    xa, xb, za, zb = min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1)
    return [[(x, za) for x in range(xa, xb + 1)], [(xb, z) for z in range(za, zb + 1)],
            [(x, zb) for x in range(xb, xa - 1, -1)], [(xa, z) for z in range(zb, za - 1, -1)]]


def _solid(i: int, merlon: int, gap: int) -> bool:
    return i % (merlon + gap) < merlon


def battlements(b: Build, x0, z0, x1, z1, y, spec, merlon: int = 1, gap: int = 1) -> int:
    """Merlons on the rectangle ring at height y: `merlon` solid then `gap` empty cells
    along each side; corners are always solid."""
    if merlon < 1 or gap < 0:
        raise ValueError("merlon must be >= 1 and gap >= 0")
    fn = resolve(spec)
    cells = set()
    for side in _side_cells(x0, z0, x1, z1):
        for i, (x, z) in enumerate(side):
            if i == 0 or i == len(side) - 1 or _solid(i, merlon, gap):
                cells.add((x, z))
    for x, z in cells:
        b.blocks[(x, y, z)] = fn(x, y, z)
    return len(cells)


def _ring_cells(cx: float, cz: float, r: float, clockwise: bool = True):
    """Outer ring of a disc (same rule as shapes.cylinder), ordered by angle clockwise
    seen from above (east -> south -> west -> north), starting east. Consecutive cells
    touch by a side or a corner."""
    import math
    from .shapes import _disc
    disc = set(_disc(cx, cz, r))
    ring = [(x, z) for x, z in disc
            if any((x + dx, z + dz) not in disc for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    sign = 1 if clockwise else -1

    def key(c):
        a = math.atan2((c[1] - cz) * sign, c[0] - cx)
        return (a if a >= -1e-9 else a + 2 * math.pi, math.hypot(c[0] - cx, c[1] - cz))
    return sorted(ring, key=key)


def _walk_path(cells, cx, cz):
    """Close the ordered ring into a loop where consecutive cells share a side, by adding
    the inner cell between two diagonal neighbours."""
    import math
    out = []
    used = set(cells)
    n = len(cells)
    for i, c in enumerate(cells):
        out.append(c)
        d = cells[(i + 1) % n]
        if abs(d[0] - c[0]) == 1 and abs(d[1] - c[1]) == 1:
            options = sorted([(d[0], c[1]), (c[0], d[1])], key=lambda p: math.hypot(p[0] - cx, p[1] - cz))
            free = [p for p in options if p not in used]
            if free:
                out.append(free[0])
                used.add(free[0])
    return out


def battlements_ring(b: Build, cx, cz, y, r, spec, merlon: int = 1, gap: int = 1) -> int:
    """Merlons on the outer ring of a disc (same inclusion rule as shapes.cylinder)."""
    if merlon < 1 or gap < 0:
        raise ValueError("merlon must be >= 1 and gap >= 0")
    fn = resolve(spec)
    count = 0
    for i, (x, z) in enumerate(_ring_cells(cx, cz, r)):
        if _solid(i, merlon, gap):
            b.blocks[(x, y, z)] = fn(x, y, z)
            count += 1
    return count


def _corbelled(b: Build, ring, wall, y, spec, corbel: str, battlement: bool) -> int:
    """ring: (x, z, corbel facing or None, merlon?) one block outside the wall cells."""
    fn = resolve(spec)
    stairs = family(corbel).get("stairs")
    solid = [(x, yy, z) for x, z in wall for yy in (y, y + 1)]
    count = 0
    for x, z, face, merlon in ring:
        if face is not None:
            b.set(x, y, z, f"{stairs}[facing={face},half=top,shape=straight]")
            count += 1
        solid += [(x, yy, z) for yy in ((y + 1, y + 2, y + 3) if battlement and merlon else (y + 1, y + 2))]
    for p in solid:
        b.blocks[p] = fn(*p)
    return count + len(solid)


def machicolation(b: Build, x0, z0, x1, z1, y, spec, corbel: str = "stone_brick", spacing: int = 2,
                  battlement: bool = True) -> int:
    """Corbelled head of a square tower: a parapet one block out, carried by upside-down
    stairs with shadow gaps between them. The rectangle is the wall footprint, y the first
    layer above the wall. Uses y .. y + 2, plus merlons at y + 3."""
    if spacing < 1:
        raise ValueError("spacing must be >= 1")
    xa, xb, za, zb = min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1)
    ring = {}
    for side, face in zip(_side_cells(xa - 1, za - 1, xb + 1, zb + 1), ("south", "west", "north", "east")):
        last = len(side) - 1
        for i, (x, z) in enumerate(side):
            near = min(i, last - i)
            ring[(x, z)] = (x, z, face if near > 0 and (near - 1) % spacing == 0 else None, near % 2 == 0)
    wall = {c for side in _side_cells(xa, za, xb, zb) for c in side}
    return _corbelled(b, ring.values(), sorted(wall), y, spec, corbel, battlement)


def machicolation_ring(b: Build, cx, cz, r, y, spec, corbel: str = "stone_brick", spacing: int = 2,
                       battlement: bool = True) -> int:
    """machicolation for a round tower of radius r (same rule as shapes.cylinder)."""
    if spacing < 1:
        raise ValueError("spacing must be >= 1")
    ring = []
    for i, (x, z) in enumerate(_ring_cells(cx, cz, r + 1)):
        dx, dz = x - cx, z - cz
        face = ("west" if dx > 0 else "east") if abs(dx) >= abs(dz) else ("north" if dz > 0 else "south")
        ring.append((x, z, face if i % spacing == 0 else None, i % 2 == 0))
    from .shapes import _disc
    outside = {(x, z) for x, z, _, _ in ring}
    wall = sorted(set(_disc(cx, cz, r + 1)) - outside - set(_disc(cx, cz, r - 1)))
    return _corbelled(b, ring, wall, y, spec, corbel, battlement)


_STEP_FACING = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}


def spiral_stairs(b: Build, cx: int, cz: int, y0: int, y1: int, r: int, material: str,
                  core=None, clockwise: bool = True, arrive=None, landings=()) -> int:
    """Spiral staircase around a centre column: one step per layer from y0 to y1 on the
    ring of radius r, each step facing the next one (the climb). Put it inside a hollow
    tower of radius r + 1 so the steps rest on the wall. arrive: the side ("north"...) where the last
    step ends, in front of the upper door. landings: floor layers in between where one can also step
    out on that side."""
    if r < 1:
        raise ValueError("spiral stairs need r >= 1")
    if cx != int(cx) or cz != int(cz):
        raise ValueError("spiral stairs need an integer centre (cx, cz); use an odd-width tower")
    cx, cz = int(cx), int(cz)
    fam = family(material)
    stairs = fam.get("stairs")
    path = _walk_path(_ring_cells(cx, cz, r, clockwise), cx, cz)
    n = len(path)
    if n < 4 or any(abs(path[i][0] - path[(i + 1) % n][0]) + abs(path[i][1] - path[(i + 1) % n][1]) != 1
                    for i in range(n)):
        raise ValueError(f"cannot lay a spiral of radius {r} here")
    end = 0
    if arrive is not None:
        dx, dz = _dir(arrive)
        end = min(range(n), key=lambda i: (path[i][0] - cx - dx * r) ** 2 + (path[i][1] - cz - dz * r) ** 2)
    elif landings:
        raise ValueError("landings need a side: pass arrive")
    b.fill(cx, y0, cz, cx, y1, cz, core if core is not None else fam.block)
    count = y1 - y0 + 1
    start = y0
    for stop in [*sorted(landings), y1]:
        if not start <= stop <= y1:
            raise ValueError("landings must lie between y0 and y1")
        first = (end - (stop - start)) % n if arrive is not None else 0
        if start > y0:                               # from the door to the foot of the next flight
            k = (end + 1) % n
            while k != first:
                b.set(path[k][0], start - 1, path[k][1], fam.block)
                count += 1
                k = (k + 1) % n
        for k in range(stop - start + 1):
            x, z = path[(first + k) % n]
            nx, nz = path[(first + k + 1) % n]
            facing = _STEP_FACING[(nx - x, nz - z)]
            b.set(x, start + k, z, f"{stairs}[facing={facing},half=bottom,shape=straight]")
            count += 1
        start = stop + 1
    return count
