"""Roofs. The rectangle x0..x1, z0..z1 (inclusive) is the wall footprint and y is the
first layer above the wall tops. Roofs never place anything below y and overwrite
what is in their way. Each function returns how many cells it set.
"""
import math

from .build import Build
from .families import family
from .material import resolve
from .shapes import _disc

_FACE_IN = {"north": "south", "south": "north", "west": "east", "east": "west"}


def _stairs(fam, facing: str, half: str = "bottom") -> str:
    return f"{fam.get('stairs')}[facing={facing},half={half},shape=straight]"


def _slab(fam) -> str:
    return f"{fam.get('slab')}[type=bottom]"


def gable(b: Build, x0, z0, x1, z1, y, material: str, ridge: str = "x", overhang: int = 1,
          gable_fill=None) -> int:
    """Two slopes meeting at a ridge along `ridge` ('x' or 'z'); 45 degrees.
    Odd spans end in a slab ridge. gable_fill fills the end triangles in the wall planes."""
    if ridge not in ("x", "z"):
        raise ValueError("ridge must be 'x' or 'z'")
    fam = family(material)
    xa, xb, za, zb = min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1)
    if ridge == "x":
        a0, a1, c0, c1 = xa, xb, za, zb
        low_face, high_face = "south", "north"

        def put(a, yy, c, state):
            b.set(a, yy, c, state)
    else:
        a0, a1, c0, c1 = za, zb, xa, xb
        low_face, high_face = "east", "west"

        def put(a, yy, c, state):
            b.set(c, yy, a, state)

    A0, A1, C0, C1 = a0 - overhang, a1 + overhang, c0 - overhang, c1 + overhang
    fill = resolve(gable_fill) if gable_fill is not None else None
    count = 0
    k = 0
    while C0 + k <= C1 - k:
        yy = y + k
        lo, hi = C0 + k, C1 - k
        for a in range(A0, A1 + 1):
            if lo == hi:
                put(a, yy, lo, _slab(fam))
                count += 1
            else:
                put(a, yy, lo, _stairs(fam, low_face))
                put(a, yy, hi, _stairs(fam, high_face))
                count += 2
        if fill is not None:
            for c in range(max(lo + 1, c0), min(hi - 1, c1) + 1):
                for a in (a0, a1):
                    if ridge == "x":
                        b.blocks[(a, yy, c)] = fill(a, yy, c)
                    else:
                        b.blocks[(c, yy, a)] = fill(c, yy, a)
                    count += 1
        k += 1
    return count


def hip(b: Build, x0, z0, x1, z1, y, material: str, overhang: int = 1) -> int:
    """Four slopes. Corners become outer stair corners after finalize(); the top is a
    slab ridge (rectangle) or a single slab (square)."""
    fam = family(material)
    X0, X1 = min(x0, x1) - overhang, max(x0, x1) + overhang
    Z0, Z1 = min(z0, z1) - overhang, max(z0, z1) + overhang
    count = 0
    k = 0
    while True:
        xa, xb, za, zb = X0 + k, X1 - k, Z0 + k, Z1 - k
        if xa > xb or za > zb:
            break
        yy = y + k
        if xb - xa <= 1 or zb - za <= 1:              # ridge: one or two rows left
            for x in range(xa, xb + 1):
                for z in range(za, zb + 1):
                    b.set(x, yy, z, _slab(fam))
                    count += 1
            break
        for x in range(xa, xb + 1):
            b.set(x, yy, za, _stairs(fam, "south"))
            b.set(x, yy, zb, _stairs(fam, "north"))
            count += 2
        for z in range(za + 1, zb):
            b.set(xa, yy, z, _stairs(fam, "east"))
            b.set(xb, yy, z, _stairs(fam, "west"))
            count += 2
        k += 1
    return count


def _ring(b: Build, xa, xb, za, zb, yy, state_for_side) -> int:
    count = 0
    for x in range(xa, xb + 1):
        for z in range(za, zb + 1):
            if xa < x < xb and za < z < zb:
                continue
            side = "north" if z == za else "south" if z == zb else "west" if x == xa else "east"
            b.set(x, yy, z, state_for_side(side))
            count += 1
    return count


def mansard(b: Build, x0, z0, x1, z1, y, material: str, steep_height: int = 3,
            top: str = "hip") -> int:
    """Steep lower part (steps in by 1 every 2 layers, stairs on the step layers),
    then a hip or flat ('flat') top."""
    if top not in ("hip", "flat"):
        raise ValueError("mansard top must be 'hip' or 'flat'")
    fam = family(material)
    xa, xb, za, zb = min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1)
    count = 0
    for i in range(steep_height):
        inset = i // 2
        ring = (xa + inset, xb - inset, za + inset, zb - inset)
        if ring[0] > ring[1] or ring[2] > ring[3]:
            break
        if i % 2 == 1 and fam.stairs:
            count += _ring(b, *ring, y + i, lambda side: _stairs(fam, _FACE_IN[side]))
        else:
            count += _ring(b, *ring, y + i, lambda side: fam.block)
    inset = (steep_height + 1) // 2
    ta, tb, tc, td = xa + inset, xb - inset, za + inset, zb - inset
    if ta <= tb and tc <= td:
        ty = y + steep_height
        if top == "flat":
            for x in range(ta, tb + 1):
                for z in range(tc, td + 1):
                    b.set(x, ty, z, _slab(fam) if fam.slab else fam.block)
                    count += 1
        else:
            count += hip(b, ta, tc, tb, td, ty, material, overhang=0)
    return count


def cone_roof(b: Build, cx, cz, y, r, spec, overhang: int = 1, tip=None, rise: int = 1) -> int:
    """Round tower roof: rings shrinking by 1 every `rise` layers, from r + overhang to a
    point. rise=2 or 3 gives the steep spires of fantasy and medieval towers."""
    if rise < 1:
        raise ValueError("rise must be >= 1")
    fn = resolve(spec)
    R = r + overhang
    count = 0
    yy = y
    k = 0
    last = None
    while R - k >= 0:
        rk = R - k
        outer = set(_disc(cx, cz, rk))
        if not outer:                            # even-width tower: no 0-radius apex
            break
        # two cells thick, so each ring sits on the one below (no see-through gaps)
        inner = set(_disc(cx, cz, rk - 2)) if rk >= 2 else set()
        ring = (outer - inner) or outer
        last = ring
        for _ in range(rise if rk > 0 and _disc(cx, cz, rk - 1) else 1):
            for x, z in ring:
                b.blocks[(x, yy, z)] = fn(x, yy, z)
                count += 1
            yy += 1
        k += 1
    if tip is not None and last:
        tx, tz = min(last, key=lambda c: ((c[0] - cx) ** 2 + (c[1] - cz) ** 2, c))
        b.set(tx, yy, tz, tip)
        count += 1
    return count


def spire(b: Build, cx, cz, y, r, spec, height=None, overhang: int = 1, flare: float = 0.25, tip=None,
          square: bool = False) -> int:
    """Slender tower roof with a bell-cast foot: wide eaves that curve quickly into a steep
    point. height defaults to about 3.5 x the tower radius. square=True for square towers
    (r = half the width). The layers are y .. y + height - 1, the tip sits on top."""
    if height is None:
        height = max(4, round(3.5 * (r + 0.5)))
    if height < 2 or r < 0:
        raise ValueError("spire needs height >= 2 and r >= 0")
    fn = resolve(spec)
    lowest = 0.0 if float(cx).is_integer() and float(cz).is_integer() else 0.5

    def radius(k):
        t = k / (height - 1)
        bell = (overhang + 0.12 * r) * max(0.0, 1 - t / flare) ** 2 if flare > 0 else 0.0
        return max(lowest, 0.88 * r * (1 - t) + bell)

    def layer(rad):
        if not square:
            return set(_disc(cx, cz, rad))
        lim = rad + 0.25                         # half-widths round to whole cells
        return {(x, z) for x in range(math.floor(cx - lim), math.ceil(cx + lim) + 1)
                for z in range(math.floor(cz - lim), math.ceil(cz + lim) + 1)
                if abs(x - cx) <= lim and abs(z - cz) <= lim}

    count, top = 0, set()
    for k in range(height):
        top = layer(radius(k))
        # hollow, but thick enough that the next layer rests on this one
        inside = layer(radius(k + 1) - 2) if k + 1 < height and radius(k + 1) >= 2 else set()
        for x, z in top - inside:
            b.blocks[(x, y + k, z)] = fn(x, y + k, z)
            count += 1
    if tip is not None:
        tx, tz = min(top, key=lambda c: ((c[0] - cx) ** 2 + (c[1] - cz) ** 2, c))
        b.set(tx, y + height, tz, tip)
        count += 1
    return count
