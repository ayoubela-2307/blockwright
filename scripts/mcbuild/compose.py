"""Composition: repeat a part, place it along a path, mirror it.

A part is a small Build drawn around its anchor (0, 0, 0). For place_along, draw the
part as if the path ran east (+x); copies are turned to follow the path.
"""
from typing import Dict, Optional, Tuple

from .build import Build
from .shapes import line_cells
from .transform import mirror_state, rotate_state

_TURNS = {(1, 0): 0, (0, 1): 1, (-1, 0): 2, (0, -1): 3}      # east, south, west, north


def _paste(b: Build, part: Build, ox: int, oy: int, oz: int, q: int = 0) -> int:
    for (x, y, z), s in part.blocks.items():
        dx, dz = x, z
        for _ in range(q % 4):
            dx, dz = -dz, dx                     # clockwise seen from above
        b.blocks[(ox + dx, oy + y, oz + dz)] = rotate_state(s, q) if q % 4 else s
    return len(part.blocks)


def repeat(b: Build, part: Build, count: int, dx: int = 0, dy: int = 0, dz: int = 0,
           origin: Tuple[int, int, int] = (0, 0, 0)) -> int:
    """Paste `part` `count` times, the i-th copy at origin + i * (dx, dy, dz)."""
    ox, oy, oz = origin
    return sum(_paste(b, part, ox + i * dx, oy + i * dy, oz + i * dz) for i in range(count))


def _direction(ax, az, bx, bz) -> int:
    vx, vz = bx - ax, bz - az
    if abs(vx) >= abs(vz):
        return _TURNS[(1 if vx >= 0 else -1, 0)]
    return _TURNS[(0, 1 if vz > 0 else -1)]


def place_along(b: Build, part: Build, points_xz, spacing: int, y: Optional[int] = None,
                face_path: bool = True, ground: Optional[Dict] = None) -> int:
    """Copies every `spacing` blocks along the polyline (first point included).
    With `ground` (from terrain) each copy stands on the surface; otherwise at y."""
    if spacing < 1:
        raise ValueError("spacing must be >= 1")
    if y is None and ground is None:
        raise ValueError("place_along needs y or ground")
    if len(points_xz) < 2:
        raise ValueError("place_along needs at least 2 points")
    count = 0
    walked = 0
    for seg, ((ax, az), (bx, bz)) in enumerate(zip(points_xz, points_xz[1:])):
        q = _direction(ax, az, bx, bz) if face_path else 0
        cells = line_cells((ax, 0, az), (bx, 0, bz))
        if seg > 0:
            cells = cells[1:]                    # the corner belongs to the previous leg
        for cx, _, cz in cells:
            if walked % spacing == 0:
                if ground is not None:
                    if (cx, cz) not in ground:
                        walked += 1
                        continue
                    cy = ground[(cx, cz)] + 1
                else:
                    cy = y
                count += _paste(b, part, cx, cy, cz, q)
            walked += 1
    return count


def symmetric(b: Build, part: Build, axis: str, centre: float) -> int:
    """Paste `part` and its mirror image across the plane axis = centre
    ('x' or 'z'; centre may be a half-integer)."""
    if axis not in ("x", "z"):
        raise ValueError("axis must be 'x' or 'z'")
    twice = centre * 2
    if twice != int(twice):
        raise ValueError("centre must be a whole or half-integer number")
    twice = int(twice)
    count = 0
    for (x, y, z), s in part.blocks.items():
        b.blocks[(x, y, z)] = s
        pos = (twice - x, y, z) if axis == "x" else (x, y, twice - z)
        if pos != (x, y, z):
            b.blocks[pos] = mirror_state(s, axis)
            count += 1
        count += 1
    return count
