"""Buildings on any right-angled plan: L, T, U, courtyards, jetties, with roofs that meet in valleys.

    plan = plans.Plan((0, 0, 14, 8), (9, 0, 17, 15))             # two wings make an L
    bays = plans.storey(b, plan, 2, 6, "dark_oak", plaster)      # framed walls; one Bay per panel
    for bay in bays:
        plans.window(b, bay, 4)
    plans.roof(b, [(0, 0, 14, 8, "x"), (9, 0, 17, 15, "z")], 7, "spruce", gable_fill=plaster)
"""
from typing import Dict, List, NamedTuple, Optional

from . import elements, roofs
from .blockstate import AIR
from .build import Build
from .families import family
from .material import resolve

SIDES = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
AROUND = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]


class Bay(NamedTuple):
    """A panel of wall between two posts, seen from outside: `facing`, the first cell (x, z) of the
    inner wall plane (lowest coordinate), its width, its first and last free layers."""
    facing: str
    x: int
    z: int
    width: int
    y0: int
    y1: int
    thick: int = 0                                   # 1 in masonry: the wall goes on outside this plane

    @property
    def middle(self):
        """(x, z) of the middle column of the wall plane."""
        k = (self.width - 1) // 2
        return (self.x + k, self.z) if SIDES[self.facing][1] else (self.x, self.z + k)

    @property
    def outside(self):
        """(x, z) just outside the frame, in front of the middle."""
        dx, dz = SIDES[self.facing]
        return self.middle[0] + 2 * dx, self.middle[1] + 2 * dz


class Plan:
    """The union of rectangles (x0, z0, x1, z1), corners included. Each should be 5 or more wide."""

    def __init__(self, *rects):
        if not rects:
            raise ValueError("a plan needs at least one rectangle")
        self.rects = [(min(a, c), min(b, d), max(a, c), max(b, d)) for a, b, c, d in rects]
        if any(min(c - a, d - b) < 4 for a, b, c, d in self.rects):
            raise ValueError("a wing must be at least 5 blocks wide")
        self.cells = {(x, z) for a, b, c, d in self.rects for x in range(a, c + 1) for z in range(b, d + 1)}

    def __contains__(self, cell) -> bool:
        return cell in self.cells

    def grown(self, north: int = 0, south: int = 0, west: int = 0, east: int = 0) -> "Plan":
        """The same plan with its outer sides moved out: a jetty (1), or a smaller storey (-1). Only
        the sides that look outside move, not those inside another wing."""
        out = []
        for a, b, c, d in self.rects:
            free = {"north": all((x, b - 1) not in self.cells for x in range(a, c + 1)),
                    "south": all((x, d + 1) not in self.cells for x in range(a, c + 1)),
                    "west": all((a - 1, z) not in self.cells for z in range(b, d + 1)),
                    "east": all((c + 1, z) not in self.cells for z in range(b, d + 1))}
            out.append((a - west * free["west"], b - north * free["north"], c + east * free["east"], d + south * free["south"]))
        return Plan(*out)

    @property
    def ring(self):
        """The outer layer of cells: the frame."""
        return {(x, z) for x, z in self.cells if any((x + i, z + j) not in self.cells for i, j in AROUND)}

    @property
    def inner(self):
        """The layer behind it: the wall of a framed storey."""
        ring = self.ring
        return {(x, z) for x, z in self.cells - ring if any((x + i, z + j) in ring for i, j in AROUND)}

    @property
    def room(self):
        """What is left inside a framed storey."""
        return self.cells - self.ring - self.inner

    def walls(self):
        """Straight stretches of outer wall: (facing, first, last, fixed, sharp first, sharp last).
        A sharp end is a corner that sticks out; the other ends meet another wing."""
        out = []
        for facing, (dx, dz) in SIDES.items():
            lines: Dict[int, List[int]] = {}
            for x, z in self.cells:
                if (x + dx, z + dz) not in self.cells:
                    lines.setdefault(z if dz else x, []).append(x if dz else z)
            for fixed, run in sorted(lines.items()):
                run.sort()
                start = run[0]
                for i, v in enumerate(run):
                    if i + 1 == len(run) or run[i + 1] != v + 1:
                        ends = [(e, fixed) if dz else (fixed, e) for e in (start - 1, v + 1)]
                        out.append((facing, start, v, fixed, ends[0] not in self.cells, ends[1] not in self.cells))
                        if i + 1 < len(run):
                            start = run[i + 1]
        return out


def storey(b: Build, plan: Plan, y0: int, y1: int, frame: Optional[str], infill, step=4) -> List[Bay]:
    """The walls of one storey, from its first layer y0 to the beam y1. `frame`: a wood family; posts at
    the corners and every `step` blocks on the outer layer
    (a number, or one per side: step={"south": 5}; the other sides keep 4), a beam at y1, `infill` one block behind,
    so that every panel has depth. frame=None: thick masonry of `infill`. The inside is emptied.
    Returns the bays, where windows and doors go (see `window`, `door`)."""
    if y1 - y0 < 3:
        raise ValueError("a storey needs at least 4 layers, its beam included")
    ring, inner, fill = plan.ring, plan.inner, resolve(infill)
    for x, z in plan.cells:
        for y in range(y0, y1 + 1):
            b.blocks[(x, y, z)] = AIR
    for x, z in inner:
        for y in range(y0, y1 + 1):
            b.blocks[(x, y, z)] = fill(x, y, z)
    log = None
    if frame is None:
        for x, z in ring:
            for y in range(y0, y1 + 1):
                b.blocks[(x, y, z)] = fill(x, y, z)
    else:
        stripped = frame.startswith("stripped_")
        log = family(frame[9:] if stripped else frame).get("stripped_log" if stripped else "log")
    posts, bays = set(), []
    for facing, first, last, fixed, sharp0, sharp1 in plan.walls():
        dx, dz = SIDES[facing]
        lo, hi = (first if sharp0 else first - 1), (last if sharp1 else last + 1)
        n = max(1, round((hi - lo) / (step.get(facing, 4) if isinstance(step, dict) else step)))
        at = sorted({round(lo + i * (hi - lo) / n) for i in range(n + 1)})
        posts.update((p, fixed) if dz else (fixed, p) for p in at)
        for p, q in zip(at, at[1:]):
            # the first two cells from a sharp corner belong to the wall around it
            start, end = p + (2 if p == first and sharp0 else 1), q - (2 if q == last and sharp1 else 1)
            if end >= start:
                inside = fixed - (dz or dx)
                bays.append(Bay(facing, *((start, inside) if dz else (inside, start)), end - start + 1, y0, y1 - 1, int(frame is None)))
    if log:
        for x, z in ring:
            along = (x - 1, z) in ring or (x + 1, z) in ring
            b.set(x, y1, z, f"{log}[axis={'x' if along else 'z'}]")
        for x, z in posts:
            b.fill(x, y0, z, x, y1 - 1, z, f"{log}[axis=y]")
    return bays


def floor(b: Build, plan: Plan, y: int, spec) -> None:
    """Floorboards inside the walls at layer y (the beam layer of the storey below)."""
    fill = resolve(spec)
    for x, z in plan.room:
        b.blocks[(x, y, z)] = fill(x, y, z)


def base(b: Build, plan: Plan, y0: int, y1: int, spec) -> None:
    """Solid foundation under the whole plan; its top layer y1 carries the first storey."""
    fill = resolve(spec)
    for x, z in plan.cells:
        for y in range(y0, y1 + 1):
            b.blocks[(x, y, z)] = fill(x, y, z)


def brackets(b: Build, below: Plan, above: Plan, y: int, wood: str, every: int = 2) -> int:
    """Upside-down stairs under a jetty: y = the layer just below the upper storey."""
    stairs, n = family(wood).get("stairs"), 0
    for x, z in sorted(above.cells - below.cells):
        for facing, (dx, dz) in SIDES.items():
            if (x - dx, z - dz) in below.cells and b.get(x, y, z) == AIR:
                if (x if dz else z) % every == 0:
                    back = next(f for f, d in SIDES.items() if d == (-dx, -dz))
                    b.set(x, y, z, f"{stairs}[facing={back},half=top]")
                    n += 1
                break
    return n


def window(b: Build, bay: Bay, y: int, width: int = 0, height: int = 2, wood: str = "spruce", shutters: bool = False,
           flowers: bool = False, glass: str = "glass_pane") -> bool:
    """A window in the middle of a bay, as wide as fits (at most 3). False when the bay is too small."""
    room = bay.width - (2 if shutters and bay.width >= 3 else 0)
    width = min(width or (2 if room == 4 or room == 2 else 3 if room >= 5 else 1), room)
    if width < 1 or y + height - 1 > bay.y1:
        return False
    start = (bay.width - width) // 2 + (width - 1) // 2
    x, z = (bay.x + start, bay.z) if SIDES[bay.facing][1] else (bay.x, bay.z + start)
    if bay.thick:                                    # cut the outer layer too: a deep opening
        x, z = x + SIDES[bay.facing][0], z + SIDES[bay.facing][1]
    elements.window(b, x, y, z, bay.facing, width=width, height=height, glass=glass, sill=wood, recess=bay.thick,
                    shutters=wood if shutters and bay.width - width >= 2 else None)
    if flowers:
        elements.flower_box(b, x, y, z, bay.facing, width=width, wood=wood)
    return True


def door(b: Build, bay: Bay, wood: str = "dark_oak", step: Optional[str] = "stone_brick", light: bool = True) -> tuple:
    """A door in the middle of a bay, on its first layer, with a step and a lantern under the beam.
    Returns (x, z) of the ground in front of it, for the path."""
    x, z = bay.middle
    dx, dz = SIDES[bay.facing]
    if bay.thick:
        for yy in range(bay.y0, bay.y0 + 3):
            b.set(x + dx, yy, z + dz, "air")
    elements.door(b, x, bay.y0, z, bay.facing, wood=wood)
    if light and bay.y1 >= bay.y0 + 2 and (bay.thick or b.get(x + dx, bay.y1, z + dz) == AIR):
        b.set(x + dx, bay.y0 + 2 if bay.thick else bay.y1, z + dz, "lantern[hanging=true]")
    if step is not None and b.get(x + 2 * dx, bay.y0 - 1, z + 2 * dz) == AIR:
        back = next(f for f, d in SIDES.items() if d == (-dx, -dz))
        b.set(x + 2 * dx, bay.y0 - 1, z + 2 * dz, f"{family(step).get('stairs')}[facing={back},half=bottom]")
    return bay.outside


def roof(b: Build, wings, y: int, material, trim=None, pitch: str = "classic", overhang: int = 1, gable_fill=None,
         gable_frame=None) -> int:
    """One roof over several wings: (x0, z0, x1, z1, ridge) or (x0, z0, x1, z1, ridge, y) when a wing is
    higher or lower. Each is a `roofs.pitched`; where two meet they form a valley, and nothing of one
    shows inside the other. Returns the highest layer."""
    parts = []
    for wing in wings:
        x0, z0, x1, z1, ridge = wing[:5]
        at = wing[5] if len(wing) > 5 else y
        part = Build("wing")
        roofs.pitched(part, x0, z0, x1, z1, at, material, ridge=ridge, pitch=pitch, overhang=overhang, trim=trim)
        under: Dict[tuple, int] = {}                 # lowest roof cell of each column
        for x, yy, z in part.blocks:
            under[(x, z)] = min(yy, under.get((x, z), yy))
        roofs.pitched(part, x0, z0, x1, z1, at, material, ridge=ridge, pitch=pitch, overhang=overhang, trim=trim,
                      gable_fill=gable_fill, gable_frame=gable_frame)
        box = (min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1))
        parts.append((part, under, box))
    top = y
    done: Dict[tuple, str] = {}
    for i, (part, _, _) in enumerate(parts):
        for p, s in part.blocks.items():
            if s == AIR or p in done:
                continue
            hidden = False
            for j, (_, under, (a, c, e, f)) in enumerate(parts):
                if j != i and a <= p[0] <= e and c <= p[2] <= f and p[1] < under.get((p[0], p[2]), -10 ** 6):
                    hidden = True
                    break
            if not hidden:
                done[p] = s
                top = max(top, p[1])
    if gable_fill is not None:                       # where one wing's eaves pass in front of another's gable
        fill, at = resolve(gable_fill), {}
        for wing, (_, _, (a, c, e, f)) in zip(wings, parts):
            for x in range(a, e + 1):
                for z in range(c, f + 1):
                    low = wing[5] if len(wing) > 5 else y
                    at[(x, z)] = max(low, at.get((x, z), low))
        for (x, z), low in at.items():
            if all((x + i, z + k) in at for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                continue
            first = next((yy for yy in range(low, low + 4) if (x, yy, z) in done), low)
            done.update({(x, yy, z): fill(x, yy, z) for yy in range(low, first)})
    b.blocks.update(done)
    return top
