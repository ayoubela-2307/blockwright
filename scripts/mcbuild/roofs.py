"""Roofs. The rectangle x0..x1, z0..z1 (inclusive) is the wall footprint and y is the
first layer above the wall tops. Roofs never place anything below y and overwrite
what is in their way. Each function returns how many cells it set.
"""
import math

from .blockstate import AIR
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


PITCHES = ("low", "classic", "steep", "swept", "gambrel")


def _rises(pitch: str, n: int):
    """Rise of each of the n columns from the eaves to the ridge, in half blocks."""
    if pitch == "low":
        return [1] * n
    if pitch == "classic":
        return [2] * n
    if pitch == "steep":
        return [4] * n
    if pitch == "gambrel":                           # barns: nearly upright, then nearly flat
        low = max(1, round(n * 0.45))
        return ([2] + [4] * (low - 1) if n > 2 else [4] * low) + [1 if n > 4 else 2] * (n - low)
    foot = 2 if n >= 4 else 0                        # two slab courses at the eaves
    top = max(1, round((n - foot) * 0.45)) if n > foot else 0
    return [1] * foot + [2] * (n - foot - top) + [4] * top


def _slopes(b: Build, ridge, A0, A1, C0, C1, y, bands, pitch, trim, under) -> int:
    """The two slopes over the rectangle (A along the ridge, C across it). `under`: cells of A
    whose verge gets a finished underside. Returns the number of cells set."""
    low_face, high_face = ("south", "north") if ridge == "x" else ("east", "west")
    span = C1 - C0 + 1
    n = span // 2
    rises = _rises(pitch, n)
    total = sum(rises) or 1

    def put(a, yy, c, state):
        b.set(*((a, yy, c) if ridge == "x" else (c, yy, a)), state)
        return 1

    def slab(fam, s):
        return f"{fam.get('slab')}[type={'top' if s % 2 else 'bottom'}]"

    count, s = 0, 0
    for k in range(n + span % 2):
        centre = k == n                              # the single middle row of odd spans
        rise = 1 if centre else rises[k]
        cell = y + (s // 2 if rise == 1 else (s + rise - 2) // 2)
        foot = y + s // 2
        field = bands[min(len(bands) - 1, int(len(bands) * s / total))]
        rows = [(C0 + k, low_face, high_face)] if centre else [(C0 + k, low_face, high_face), (C1 - k, high_face, low_face)]
        for c, face, back in rows:
            for a in range(A0, A1 + 1):
                crest = centre or k == n - 1 and span % 2 == 0
                fam = trim if trim is not None and (a in (A0, A1) or crest) else field
                if rise == 1:
                    count += put(a, cell, c, slab(fam, s))
                else:
                    for yy in range(foot, cell):
                        count += put(a, yy, c, fam.block)
                    count += put(a, cell, c, _stairs(fam, face))
                if a in under and trim is not None and foot - 1 >= y and not centre:
                    count += put(a, foot - 1, c, _stairs(trim, back, "top"))
        s += rise
    return count


def _bands(material):
    return [family(m) for m in ([material] if isinstance(material, str) else material)]


def pitched(b: Build, x0, z0, x1, z1, y, material, ridge: str = "x", pitch: str = "classic", overhang: int = 1,
            trim=None, gable_fill=None, gable_frame=None) -> int:
    """Gable roof with a choice of slope and a finished edge. pitch: "low" (slabs, 1 in 2),
    "classic" (45 degrees), "steep" (2 in 1) "swept" (flat eaves curving up to a steep ridge) or "gambrel" (a barn: steep, then flat).
    `material`: a family name, or a list of them from the eaves to the ridge. `trim`: a second
    family for the verges (with their underside) and the ridge. gable_frame: a wood family that
    draws posts and a tie beam in the filled gables."""
    if ridge not in ("x", "z"):
        raise ValueError("ridge must be 'x' or 'z'")
    if pitch not in PITCHES:
        raise ValueError(f"pitch must be one of {', '.join(PITCHES)}")
    xa, xb, za, zb = min(x0, x1), max(x0, x1), min(z0, z1), max(z0, z1)
    a0, a1, c0, c1 = (xa, xb, za, zb) if ridge == "x" else (za, zb, xa, xb)
    A0, A1 = a0 - overhang, a1 + overhang
    under = {A0, A1} if overhang else set()
    count = _slopes(b, ridge, A0, A1, c0 - overhang, c1 + overhang, y, _bands(material), pitch,
                    family(trim) if trim is not None else None, under)
    if gable_fill is not None:
        fill = resolve(gable_fill)
        if gable_frame is not None:
            fill = _gable_timber(fill, gable_frame, ridge, c0, c1, y, sum(_rises(pitch, (c1 - c0 + 1) // 2)) // 2)
        count += _gable_ends(b, ridge, (a0, a1), c0, c1, y, fill)
        count += _close(b, ridge, a0, a1, c0, c1, y, resolve(gable_fill))
    return count


def _close(b: Build, ridge, a0, a1, c0, c1, y, fill) -> int:
    """No daylight between the walls and the roof: fill under the roof along the eaves, and make a raised
    slab over a wall a double one."""
    count = 0
    rim = {(a, c) for a in range(a0, a1 + 1) for c in (c0, c1)} | {(a, c) for a in (a0, a1) for c in range(c0, c1 + 1)}
    for a, c in sorted(rim):
        x, z = (a, c) if ridge == "x" else (c, a)
        top = next((yy for yy in range(y, y + 4) if b.get(x, yy, z) != AIR), None) if c in (c0, c1) else None
        for yy in range(y, top if top is not None else y):
            b.blocks[(x, yy, z)] = fill(x, yy, z)
            count += 1
        for yy in range(y, y + 256):
            s = b.get(x, yy, z)
            if s == AIR:
                break
            if "_slab[" in s:
                if "type=top" in s:
                    b.blocks[(x, yy, z)] = s.replace("type=top", "type=double")
                break
    return count


def _gable_timber(fill, wood, ridge, c0, c1, y, height):
    """`fill` with a timber pattern: a tie beam at about a third, posts below it, a king post above."""
    stripped = wood.startswith("stripped_")
    log = family(wood[9:] if stripped else wood).get("stripped_log" if stripped else "log")
    across = "z" if ridge == "x" else "x"
    tie = y + max(2, round(height * 0.4))
    mids = {(c0 + c1) // 2, (c0 + c1 + 1) // 2}
    posts = {c for m in mids for c in range(c0, c1 + 1) if abs(c - m) % 3 == 0 and c != m and (c < m) == (m == min(mids))
             or len(mids) == 1 and c != m and abs(c - m) % 3 == 0}

    def timber(x, yy, z):
        c = z if ridge == "x" else x
        if yy == tie and height >= 4:
            return f"{log}[axis={across}]"
        if c in posts and yy < tie or c in mids and yy > tie and height >= 4:
            return f"{log}[axis=y]"
        return fill(x, yy, z)
    return timber


def _gable_ends(b: Build, ridge, planes, c0, c1, y, fill) -> int:
    """Fill the wall planes from y up to the roof above them."""
    count = 0
    for a in planes:
        for c in range(c0, c1 + 1):
            yy = y
            cells = []
            while yy < y + 256:
                p = (a, yy, c) if ridge == "x" else (c, yy, a)
                if b.get(*p) != AIR:
                    break
                cells.append(p)
                yy += 1
            else:
                cells = []                           # no roof above: leave it open
            for p in cells:
                b.blocks[p] = fill(*p)
                count += 1
    return count


def irimoya(b: Build, x0, z0, x1, z1, y, material, ridge: str = "x", overhang: int = 2, skirt: int = 4,
            trim=None, gable_fill=None) -> int:
    """Japanese hip-and-gable roof: a wide hipped skirt with flat eaves and lifted corners,
    carrying a smaller gable roof. `skirt`: how many rows are hipped (3 or more)."""
    if ridge not in ("x", "z"):
        raise ValueError("ridge must be 'x' or 'z'")
    if skirt < 3:
        raise ValueError("skirt must be >= 3")
    bands = _bands(material)
    fam, edge = bands[0], family(trim) if trim is not None else None
    X0, X1 = min(x0, x1) - overhang, max(x0, x1) + overhang
    Z0, Z1 = min(z0, z1) - overhang, max(z0, z1) + overhang
    skirt = min(skirt, (min(X1 - X0, Z1 - Z0) + 1) // 2 - 1)
    count = 0
    for k in range(skirt):
        ring = (X0 + k, X1 - k, Z0 + k, Z1 - k)
        if k < 2:
            state = f"{fam.get('slab')}[type={'top' if k else 'bottom'}]"
            count += _ring(b, *ring, y, lambda side, state=state: state)
        else:
            count += _ring(b, *ring, y + k - 1, lambda side: _stairs(fam, _FACE_IN[side]))
    lift = edge or fam
    for x, dx in ((X0, 1), (X1, -1)):                # eaves curve up towards each corner
        for z, dz in ((Z0, 1), (Z1, -1)):
            for cx, cz in ((x + dx, z), (x, z + dz)):
                b.set(cx, y, cz, f"{fam.get('slab')}[type=double]")
            b.set(x, y, z, f"{fam.get('slab')}[type=top]")
            b.set(x, y + 1, z, f"{lift.get('slab')}[type=bottom]")
            count += 1
    up = y + skirt - 1
    if ridge == "x":
        a0, a1, c0, c1 = X0 + skirt, X1 - skirt, Z0 + skirt, Z1 - skirt
    else:
        a0, a1, c0, c1 = Z0 + skirt, Z1 - skirt, X0 + skirt, X1 - skirt
    count += _slopes(b, ridge, a0 - 1, a1 + 1, c0, c1, up, bands, "classic", edge, {a0 - 1, a1 + 1})
    return count + _gable_ends(b, ridge, (a0, a1), c0, c1, up, resolve(gable_fill or fam.block))


def dormer(b: Build, x, y, z, facing: str, material: str, wall, glass: str = "glass_pane", trim=None) -> int:
    """A small gabled window, 3 wide, on a roof slope that falls towards `facing`. (x, y, z) is
    the middle of its front wall at the lowest pane; y is raised when the slope is higher there.
    It runs back until the roof swallows it, and the roof behind the window is opened."""
    if facing not in _FACE_IN:
        raise ValueError("facing must be north, south, east or west")
    fam, edge, fill = family(material), family(trim or material), resolve(wall)
    fx, fz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[facing]
    ax, az = (1, 0) if fz else (0, 1)
    faces = ("east", "west") if ax else ("south", "north")
    tops = {}
    for (bx, by, bz), s in b.blocks.items():         # an explicit "air" is no roof
        if s != AIR and ((bx, bz) not in tops or by > tops[(bx, bz)]):
            tops[(bx, bz)] = by
    y = max([y] + [tops[c] + 1 for c in ((x - ax, z - az), (x, z), (x + ax, z + az)) if c in tops])
    count = 0
    ahead = [tops.get((x - fx * k, z - fz * k), -10 ** 6) for k in range(1, 24)]
    if max(ahead) < y + 3:                           # it would stick out of the other side
        raise ValueError(f"the roof does not close behind a dormer at {(x, y, z)}: put it nearer to the eaves, away from any turret "
                         "or chimney that stands over the slope there, or leave it out")

    def cell(side, up, back):
        return x + ax * side - fx * back, y + up, z + az * side - fz * back

    def above(p):
        return tops.get((p[0], p[2]), p[1]) < p[1]

    for back in range(-1, 24):
        roof = [(-2, 1, 0), (-1, 2, 0), (0, 3, None), (1, 2, 1), (2, 1, 1)]
        if back >= 1 and not any(above(cell(s, u, back)) for s, u, _ in roof):
            break
        for side, up, face in roof:
            p = cell(side, up, back)
            if back < 1 or above(p):
                f = edge if back == -1 or side == 0 else fam
                b.set(*p, f"{f.get('slab')}[type=bottom]" if face is None else _stairs(f, faces[face]))
                count += 1
        if back < 0:
            continue
        for side in (-1, 1):                         # cheeks stand on the roof
            for up in (-1, 0, 1):
                p = cell(side, up, back)
                if above(p) or back == 0:
                    b.blocks[p] = fill(*p)
                    count += 1
        if back == 0:
            for up in (-1, 2):
                p = cell(0, up, 0)
                b.blocks[p] = fill(*p)
            for up in (0, 1):
                b.set(*cell(0, up, 0), glass)
            count += 4
        else:
            for up in (0, 1, 2):
                p = cell(0, up, back)
                if p in b.blocks and up < 2 or p in b.blocks and not above(p) and back < 3:
                    del b.blocks[p]
    return count
