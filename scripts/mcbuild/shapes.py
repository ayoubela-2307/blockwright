"""Shapes. Every function writes into a Build, overwrites what is there (like /fill)
and returns how many cells it set.

Round shapes include a cell when its centre is within radius + 0.5 of the shape's
centre, so radius 0 on an integer centre gives exactly one block.
`hollow=True` keeps only cells that touch the outside.
"""
import math
from typing import Iterable, List, Sequence, Set, Tuple

from .build import Build
from .material import resolve

Cell = Tuple[int, int, int]
_N6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
_N4 = ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))


def _rnd(v: float) -> int:
    return int(math.floor(v + 0.5))


def _place(b: Build, cells: Iterable[Cell], spec) -> int:
    fn = resolve(spec)
    count = 0
    for x, y, z in set(cells):
        b.blocks[(x, y, z)] = fn(x, y, z)
        count += 1
    return count


def _shell(cells: Set[Cell], neighbours=_N6) -> Set[Cell]:
    return {c for c in cells
            if any((c[0] + dx, c[1] + dy, c[2] + dz) not in cells for dx, dy, dz in neighbours)}


def _check_radius(*radii):
    if any(r < 0 for r in radii):
        raise ValueError("radius must be >= 0")


# --------------------------------------------------------------------------
def line_cells(p0, p1) -> List[Cell]:
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    steps = max(abs(_rnd(x1) - _rnd(x0)), abs(_rnd(y1) - _rnd(y0)), abs(_rnd(z1) - _rnd(z0)), 0)
    if steps == 0:
        return [(_rnd(x0), _rnd(y0), _rnd(z0))]
    out = []
    for i in range(steps + 1):
        t = i / steps
        out.append((_rnd(x0 + (x1 - x0) * t), _rnd(y0 + (y1 - y0) * t), _rnd(z0 + (z1 - z0) * t)))
    return out


def _thicken(cells: Iterable[Cell], radius: float) -> Set[Cell]:
    if radius <= 0:
        return set(cells)
    r = int(math.ceil(radius))
    lim = (radius + 0.5) ** 2
    ball = [(dx, dy, dz) for dx in range(-r, r + 1) for dy in range(-r, r + 1)
            for dz in range(-r, r + 1) if dx * dx + dy * dy + dz * dz <= lim]
    return {(x + dx, y + dy, z + dz) for x, y, z in cells for dx, dy, dz in ball}


def line(b: Build, p0, p1, spec, radius: float = 0.0) -> int:
    """Straight line from p0 to p1 (both included); radius > 0 makes it round and thick."""
    _check_radius(radius)
    return _place(b, _thicken(line_cells(p0, p1), radius), spec)


def bezier(b: Build, points: Sequence, spec, radius: float = 0.0, steps=None) -> int:
    """Bezier curve through the control points (any degree), without gaps."""
    pts = [tuple(map(float, p)) for p in points]
    if len(pts) < 2:
        raise ValueError("bezier needs at least 2 points")
    _check_radius(radius)
    if steps is None:
        length = sum(math.dist(a, c) for a, c in zip(pts, pts[1:]))
        steps = max(2, int(length * 2))

    def at(t):
        cur = pts
        while len(cur) > 1:
            cur = [tuple(a[i] + (c[i] - a[i]) * t for i in range(3)) for a, c in zip(cur, cur[1:])]
        return cur[0]

    samples = [at(i / steps) for i in range(steps + 1)]
    cells: List[Cell] = []
    for a, c in zip(samples, samples[1:]):
        cells.extend(line_cells(a, c))
    return _place(b, _thicken(cells, radius), spec)


# --------------------------------------------------------------------------
def _disc(cx: float, cz: float, r: float) -> List[Tuple[int, int]]:
    lim = (r + 0.5) ** 2
    return [(x, z) for x in range(math.floor(cx - r - 1), math.ceil(cx + r + 1) + 1)
            for z in range(math.floor(cz - r - 1), math.ceil(cz + r + 1) + 1)
            if (x - cx) ** 2 + (z - cz) ** 2 <= lim]


def cylinder(b: Build, cx: float, cz: float, y0: int, y1: int, r: float, spec, hollow=False) -> int:
    """Vertical cylinder from y0 to y1. hollow=True: walls only (open top and bottom)."""
    _check_radius(r)
    disc = set(_disc(cx, cz, r))
    if hollow:
        disc = {(x, z) for x, z in disc
                if any((x + dx, z + dz) not in disc for dx, _, dz in _N4)}
    ylo, yhi = min(y0, y1), max(y0, y1)
    return _place(b, [(x, y, z) for y in range(ylo, yhi + 1) for x, z in disc], spec)


def cone(b: Build, cx: float, cz: float, y0: int, height: int, r: float, spec, hollow=False) -> int:
    """Cone from radius r at y0 to a point at y0 + height - 1."""
    _check_radius(r)
    if height < 1:
        raise ValueError("cone height must be >= 1")
    cells = set()
    for k in range(height):
        rk = r * (1 - k / (height - 1)) if height > 1 else r
        cells.update((x, y0 + k, z) for x, z in _disc(cx, cz, rk))
    return _place(b, _shell(cells) if hollow else cells, spec)


def ellipsoid(b: Build, cx, cy, cz, rx, ry, rz, spec, hollow=False, part="all") -> int:
    """part: 'all', 'upper' (y >= cy) or 'lower' (y <= cy)."""
    _check_radius(rx, ry, rz)
    if part not in ("all", "upper", "lower"):
        raise ValueError("part must be 'all', 'upper' or 'lower'")
    ax, ay, az = rx + 0.5, ry + 0.5, rz + 0.5
    cells = set()
    for x in range(math.floor(cx - ax), math.ceil(cx + ax) + 1):
        for y in range(math.floor(cy - ay), math.ceil(cy + ay) + 1):
            for z in range(math.floor(cz - az), math.ceil(cz + az) + 1):
                if ((x - cx) / ax) ** 2 + ((y - cy) / ay) ** 2 + ((z - cz) / az) ** 2 <= 1:
                    cells.add((x, y, z))
    if hollow:
        cells = _shell(cells)
    if part == "upper":
        cells = {c for c in cells if c[1] >= cy}
    elif part == "lower":
        cells = {c for c in cells if c[1] <= cy}
    return _place(b, cells, spec)


def sphere(b: Build, cx, cy, cz, r, spec, hollow=False) -> int:
    return ellipsoid(b, cx, cy, cz, r, r, r, spec, hollow=hollow)


def dome(b: Build, cx, cy, cz, r, spec, hollow=True) -> int:
    """Upper half sphere sitting on y = cy."""
    return ellipsoid(b, cx, cy, cz, r, r, r, spec, hollow=hollow, part="upper")


def torus(b: Build, cx, cy, cz, R: float, r: float, spec) -> int:
    """Horizontal ring: major radius R, tube radius r."""
    _check_radius(R, r)
    lim = (r + 0.5) ** 2
    span = R + r + 1
    cells = []
    for x in range(math.floor(cx - span), math.ceil(cx + span) + 1):
        for z in range(math.floor(cz - span), math.ceil(cz + span) + 1):
            d = math.hypot(x - cx, z - cz) - R
            for y in range(math.floor(cy - r - 1), math.ceil(cy + r + 1) + 1):
                if d * d + (y - cy) ** 2 <= lim:
                    cells.append((x, y, z))
    return _place(b, cells, spec)


def arch(b: Build, x0: int, z0: int, x1: int, z1: int, y: int, height: float, thickness: float,
         spec, depth: int = 1) -> int:
    """Arch between two feet on the same y (span along x or along z), `height` blocks
    high at the keystone, `thickness` thick, extruded `depth` blocks towards +z
    (span along x) or +x (span along z)."""
    if x0 != x1 and z0 != z1:
        raise ValueError("arch feet must be aligned on x or on z")
    along_x = z0 == z1
    s0, s1 = (min(x0, x1), max(x0, x1)) if along_x else (min(z0, z1), max(z0, z1))
    mid = (s0 + s1) / 2
    a = (s1 - s0) / 2
    oa, oh = a + 0.5, height + 0.5
    ia, ih = a - thickness + 0.5, height - thickness + 0.5
    cells = []
    for s in range(s0, s1 + 1):
        for t in range(0, int(math.ceil(height)) + 1):
            ds = s - mid
            if (ds / oa) ** 2 + (t / oh) ** 2 > 1:
                continue
            if ia > 0 and ih > 0 and (ds / ia) ** 2 + (t / ih) ** 2 <= 1:
                continue
            for d in range(depth):
                cells.append((s, y + t, z0 + d) if along_x else (x0 + d, y + t, s))
    return _place(b, cells, spec)


def _on_edge(px: float, pz: float, poly) -> bool:
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        cross = (bx - ax) * (pz - az) - (bz - az) * (px - ax)
        if abs(cross) < 1e-9 and min(ax, bx) - 1e-9 <= px <= max(ax, bx) + 1e-9                 and min(az, bz) - 1e-9 <= pz <= max(az, bz) + 1e-9:
            return True
    return False


def _inside(px: float, pz: float, poly) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        if (az > pz) != (bz > pz):
            cross = ax + (pz - az) * (bx - ax) / (bz - az)
            if px < cross:
                inside = not inside
    return inside


def prism(b: Build, points_xz: Sequence, y0: int, y1: int, spec, hollow=False) -> int:
    """Extruded polygon (x, z points) from y0 to y1. hollow=True: walls only."""
    if len(points_xz) < 3:
        raise ValueError("prism needs at least 3 points")
    xs = [p[0] for p in points_xz]
    zs = [p[1] for p in points_xz]
    area = {(x, z) for x in range(math.floor(min(xs)), math.ceil(max(xs)) + 1)
            for z in range(math.floor(min(zs)), math.ceil(max(zs)) + 1)
            if _on_edge(x, z, points_xz) or _inside(x, z, points_xz)}
    if hollow:
        area = {(x, z) for x, z in area if any((x + dx, z + dz) not in area for dx, _, dz in _N4)}
    ylo, yhi = min(y0, y1), max(y0, y1)
    return _place(b, [(x, y, z) for y in range(ylo, yhi + 1) for x, z in area], spec)
