"""Trees that grow: roots, a trunk that bends and tapers, branches that fork, and a small tuft of
leaves at the end of each, so that the sky shows between them. The proportions come from about 190
hand-made trees (see references/nature.md).

    tree(b, x, y, z, "oak", size="large", seed=4)      # stands on the block (x, y - 1, z)
"""
import math
from typing import Dict, List, Optional, Sequence, Tuple, Union

from .build import Build
from .noise import hash01, value_noise3

Pos = Tuple[int, int, int]
GOLDEN = math.pi * (3 - math.sqrt(5))
SIZES = ("small", "medium", "large", "huge")

# form: how it grows. heights: range for each size. thick: trunk radius at the foot for each size.
# boughs: number of main branches. reach: longest branch / height. tuft: radius of a leaf cluster.
# flat: height of a tuft / its width. bare: where the first branch starts. lean: drift of the top / height.
_BROAD = dict(form="broad", heights=((6, 8), (10, 13), (18, 23), (27, 33)), thick=(0.2, 0.5, 1.0, 1.75),
              boughs=(2, 4, 8, 13), reach=0.33, tuft=(1.6, 2.2, 2.7, 3.3), flat=0.75, bare=0.34, lean=0.13, roots=(1, 3, 5, 6))
KINDS: Dict[str, dict] = {
    "oak": dict(_BROAD, wood="oak", leaves=("oak",)),
    "dark_oak": dict(_BROAD, wood="dark_oak", leaves=("dark_oak",), heights=((6, 7), (9, 12), (17, 22), (24, 30)),
                     thick=(0.5, 0.9, 1.5, 2.2), reach=0.36, tuft=(1.8, 2.4, 2.9, 3.3), flat=0.7, lean=0.1, roots=(2, 4, 6, 7)),
    "pale_oak": dict(_BROAD, wood="pale_oak", leaves=("pale_oak",), heights=((6, 7), (10, 13), (16, 21), (23, 28)),
                     thick=(0.5, 0.8, 1.3, 2.0), tuft=(1.7, 2.2, 2.7, 3.1), hang=(0.18, 1, 3), hanging="pale_hanging_moss[tip=true]",
                     roots=(2, 4, 5, 6)),
    "cherry": dict(_BROAD, wood="cherry", leaves=("cherry",), heights=((6, 8), (10, 13), (16, 21), (23, 28)), reach=0.42, bare=0.24,
                   tuft=(1.7, 2.2, 2.7, 3.0), flat=0.55, lean=0.22, hang=(0.16, 1, 2), roots=(2, 3, 5, 6)),
    "azalea": dict(_BROAD, wood="oak", leaves=("azalea", "azalea", "flowering_azalea"), heights=((4, 6), (7, 10), (12, 16), (18, 22)),
                   reach=0.4, flat=0.7, lean=0.2, hang=(0.08, 1, 2), roots=(2, 3, 5, 6)),
    "birch": dict(form="slender", wood="birch", leaves=("birch",), heights=((8, 10), (13, 16), (18, 23), (25, 30)),
                  thick=(0.2, 0.2, 0.2, 0.6), boughs=(3, 6, 10, 14), reach=0.15, tuft=(1.6, 1.6, 1.8, 2.1), flat=0.85, bare=0.3,
                  lean=0.07, roots=(0, 1, 2, 4), root_rise=0.5),
    "poplar": dict(form="column", wood="poplar", leaves=("orange_poplar", "yellow_poplar", "red_poplar"), one_colour=True,
                   heights=((8, 11), (14, 18), (21, 27), (30, 36)), thick=(0.2, 0.2, 0.5, 0.9), width=0.15, bare=0.15, lean=0.04,
                   roots=(0, 1, 3, 4)),
    "cypress": dict(form="column", wood="spruce", leaves=("spruce",), heights=((6, 9), (11, 15), (18, 23), (26, 32)),
                    thick=(0.2, 0.2, 0.5, 0.8), width=0.1, bare=0.07, lean=0.02, roots=(0, 1, 2, 3)),
    "spruce": dict(form="tiers", wood="spruce", leaves=("spruce",), heights=((8, 11), (14, 19), (23, 29), (32, 40)),
                   thick=(0.2, 0.2, 0.5, 0.95), spread=(2.2, 3.1, 4.4, 6.0), bare=0.14, lean=0.03, roots=(0, 1, 3, 5)),
    "pine": dict(form="scots", wood="spruce", leaves=("spruce",), heights=((8, 10), (14, 18), (22, 28), (31, 38)),
                 thick=(0.2, 0.2, 0.6, 1.0), boughs=(3, 5, 8, 11), reach=0.2, tuft=(1.5, 1.9, 2.4, 2.9), flat=0.42, bare=0.55,
                 lean=0.1, roots=(0, 1, 3, 4)),
    "acacia": dict(form="umbrella", wood="acacia", leaves=("acacia",), heights=((6, 8), (9, 13), (14, 19), (20, 25)),
                   thick=(0.2, 0.5, 0.8, 1.3), boughs=(2, 3, 5, 7), reach=0.5, tuft=(2.2, 2.9, 3.4, 4.0), flat=0.3, bare=0.3, lean=0.15,
                   roots=(0, 2, 3, 4)),
    "jungle": dict(form="broad", wood="jungle", leaves=("jungle",), heights=((7, 9), (12, 16), (22, 29), (33, 42)),
                   thick=(0.2, 0.5, 1.1, 1.8), boughs=(2, 4, 7, 10), reach=0.36, tuft=(1.6, 2.1, 2.7, 3.2), flat=0.5, bare=0.52,
                   lean=0.12, hang=(0.14, 1, 4), vines=0.3, roots=(1, 3, 6, 8), root_rise=1.8),
    "mangrove": dict(form="broad", wood="mangrove", leaves=("mangrove",), heights=((7, 9), (12, 15), (18, 23), (25, 30)),
                     thick=(0.2, 0.2, 0.6, 1.0), boughs=(2, 4, 6, 9), reach=0.3, tuft=(1.6, 2.1, 2.5, 2.9), flat=0.7, bare=0.45, lean=0.2,
                     hang=(0.12, 1, 3), vines=0.1, stilts=(3, 5, 7, 9), roots=(0, 0, 0, 0)),
    "willow": dict(form="broad", wood="oak", leaves=("mangrove",), heights=((7, 8), (10, 13), (15, 20), (22, 27)),
                   thick=(0.5, 0.8, 1.3, 1.9), boughs=(4, 6, 9, 13), reach=0.4, tuft=(1.6, 2.0, 2.4, 2.8), flat=0.6, bare=0.4, lean=0.16,
                   hang=(0.4, 1, 99), vines=0.15, roots=(2, 4, 6, 7)),
    "palm": dict(form="palm", wood="jungle", leaves=("jungle",), heights=((6, 8), (9, 12), (13, 17), (18, 23)),
                 thick=(0.2, 0.2, 0.2, 0.5), boughs=(7, 8, 9, 11), reach=0.4, lean=0.26, roots=(0, 0, 1, 2)),
    "dead": dict(_BROAD, wood="spruce", leaves=(), fence="spruce_fence", heights=((5, 7), (9, 13), (15, 20), (22, 28)),
                 boughs=(3, 5, 8, 11), reach=0.3, lean=0.18, bare=0.35, roots=(1, 3, 5, 6)),
}


def _leaves(name: str) -> str:
    return f"minecraft:{name}_leaves[persistent=true]"


class _Rng:
    def __init__(self, *key):
        self.key, self.i = [int(k) for k in key] + [0, 0, 0], 0

    def __call__(self) -> float:
        self.i += 1
        return hash01(self.i, self.key[0], self.key[1], self.key[2] * 7919 + 17)

    def between(self, lo: float, hi: float) -> float:
        return lo + (hi - lo) * self()

    def whole(self, lo: int, hi: int) -> int:
        return min(hi, int(self.between(lo, hi + 1)))


def _curve(points, n: int):
    """n + 1 points along a Bezier curve."""
    out = []
    for i in range(n + 1):
        t, ps = i / n, [list(p) for p in points]
        while len(ps) > 1:
            ps = [[a + (b - a) * t for a, b in zip(p, q)] for p, q in zip(ps, ps[1:])]
        out.append(tuple(ps[0]))
    return out


class _Growth:
    """One tree on paper: wood and leaf cells, before they meet the build."""

    def __init__(self, kind: str, size: str, height: Optional[int], seed: int, lean: Optional[float]):
        p = self.p = KINDS[kind]
        self.s, self.seed = SIZES.index(size), seed
        self.rng = r = _Rng(seed, list(KINDS).index(kind), self.s)
        lo, hi = p["heights"][self.s]
        self.h = height if height is not None else r.whole(lo, hi)
        # a tree made much shorter or taller than its size keeps its proportions
        self.k = min(1.6, max(0.45, self.h / ((lo + hi) / 2)))
        self.thick = p["thick"][self.s] * self.k
        self.lean = p["lean"] if lean is None else lean
        self.wood: Dict[Pos, str] = {}
        self.leaf: Dict[Pos, float] = {}                 # cell -> how deep in its tuft (0 centre, 1 edge)
        self.extra: Dict[Pos, str] = {}
        self.trunk: List[tuple] = []
        # an even-width trunk is centred between blocks
        self.o = 0.5 if 0.45 <= self.thick < 0.75 or 1.2 <= self.thick < 1.5 else 0.0
        self.heading = r() * 2 * math.pi

    # --- wood ----------------------------------------------------------------------------------
    def stamp(self, x: float, y: float, z: float, radius: float, axis: str = "y") -> None:
        lim = (radius + 0.26) ** 2
        yy = math.floor(y + 0.5)
        if radius < 0.45 and not self.o:
            self.wood.setdefault((math.floor(x + 0.5), yy, math.floor(z + 0.5)), axis)
            return
        hit = False
        for xx in range(math.floor(x - radius - 1), math.ceil(x + radius + 1) + 1):
            for zz in range(math.floor(z - radius - 1), math.ceil(z + radius + 1) + 1):
                if (xx - x) ** 2 + (zz - z) ** 2 <= lim:
                    self.wood.setdefault((xx, yy, zz), axis)
                    hit = True
        if not hit:
            self.wood.setdefault((math.floor(x + 0.5), yy, math.floor(z + 0.5)), axis)

    def stem(self, top: float, taper: float = 0.75) -> None:
        """The trunk, up to height `top`: it leans one way and bends back a little."""
        r, a, drift = self.rng, self.heading, self.lean * self.h * self.rng.between(0.6, 1.4)
        bend = drift * r.between(0.2, 0.7) * (1 if r() < 0.5 else -1)
        side = (math.cos(a + math.pi / 2) * bend, math.sin(a + math.pi / 2) * bend)
        to = (math.cos(a) * drift, math.sin(a) * drift)
        o = self.o
        self.trunk = _curve([(o, 0, o), (o + side[0] * 0.2 - to[0] * 0.12, top * 0.33, o + side[1] * 0.2 - to[1] * 0.12),
                             (o + side[0] + to[0] * 0.6, top * 0.68, o + side[1] + to[1] * 0.6), (o + to[0], top, o + to[1])],
                            max(2, int(top * 2)))
        for i, (x, y, z) in enumerate(self.trunk):
            t = i / (len(self.trunk) - 1)
            self.stamp(x, y, z, self.thick * (1 - t) ** taper)

    def at(self, t: float):
        return self.trunk[min(len(self.trunk) - 1, max(0, round(t * (len(self.trunk) - 1))))]

    def limb(self, start, angle: float, length: float, rise: float, radius: float = 0.0, sag: float = 0.0):
        """A branch: it leaves almost level and turns up towards its end. Returns its points."""
        ex, ez = start[0] + math.cos(angle) * length, start[2] + math.sin(angle) * length
        ey = start[1] + length * rise
        mid = (start[0] + (ex - start[0]) * 0.55, start[1] + length * (rise * 0.2 - sag), start[2] + (ez - start[2]) * 0.55)
        pts = _curve([start, mid, (ex, ey, ez)], max(2, int(length * 2.2)))
        axis = "x" if abs(math.cos(angle)) > abs(math.sin(angle)) else "z"
        for i, (x, y, z) in enumerate(pts):
            t = i / len(pts)
            steep = i and abs(y - pts[i - 1][1]) > 0.75 * math.hypot(x - pts[i - 1][0], z - pts[i - 1][2])
            if radius * (1 - t) >= 0.45:
                self.stamp(x, y, z, radius * (1 - t), "y" if steep else axis)
            else:
                self.wood.setdefault((math.floor(x + 0.5), math.floor(y + 0.5), math.floor(z + 0.5)), "y" if steep else axis)
        return pts

    def roots(self) -> None:
        """Uneven roots: some climb the trunk, some only show a block."""
        n = self.p["roots"][self.s]
        r, start = self.rng, self.rng() * 2 * math.pi
        for i in range(n):
            a = start + i * 2 * math.pi / n + r.between(-0.35, 0.35)
            out = self.thick + r.between(0.7, 1.2 + 0.55 * self.s) * max(1.0, self.k) ** 2
            top = max(0.6, r.between(0.4, 1.0) * (0.8 + self.s * 0.75) * self.p.get("root_rise", 1.0))
            steps = max(2, int(out * 2))
            for k in range(steps + 1):
                d = self.thick * 0.6 + (out - self.thick * 0.6) * k / steps
                x, z = math.floor(self.o + math.cos(a) * d + 0.5), math.floor(self.o + math.sin(a) * d + 0.5)
                for y in range(0, max(1, round(top * (1 - k / steps) ** 1.5) + (1 if k < steps else 0))):
                    self.wood.setdefault((x, y, z), "y")
        self.feet = {(x, z) for (x, y, z) in self.wood if y == 0}

    def stilts(self) -> None:
        """Mangrove: arching roots that lift the trunk off the ground."""
        n = self.p["stilts"][self.s]
        lift = 1.5 + self.s * 0.9
        for pos in [p for p in self.wood if p[1] < lift - 0.5]:
            del self.wood[pos]
        for i in range(n):
            a = i * 2 * math.pi / n + self.rng.between(-0.3, 0.3)
            out = self.rng.between(1.4, 2.2 + self.s * 0.8)
            p = self.at(lift / self.h)
            for x, y, z in _curve([(p[0], lift + self.rng.between(0, 1.5), p[2]), (p[0] + math.cos(a) * out, lift + 0.6, p[2] + math.sin(a) * out),
                                   (p[0] + math.cos(a) * out * 1.15, 0, p[2] + math.sin(a) * out * 1.15)], 14 + 4 * self.s):
                self.extra.setdefault((math.floor(x + 0.5), max(0, math.floor(y + 0.5)), math.floor(z + 0.5)), "minecraft:mangrove_roots")

    # --- leaves --------------------------------------------------------------------------------
    def tuft(self, x: float, y: float, z: float, r: float, flat: Optional[float] = None) -> None:
        """A cluster of leaves: rounded on top, flatter below, with a ragged edge."""
        flat = self.p.get("flat", 0.75) if flat is None else flat
        up, down = max(0.8, r * flat), max(0.6, r * flat * 0.6)
        for xx in range(math.floor(x - r - 1), math.ceil(x + r + 1) + 1):
            for zz in range(math.floor(z - r - 1), math.ceil(z + r + 1) + 1):
                for yy in range(math.floor(y - down - 1), math.ceil(y + up + 1) + 1):
                    dy = yy - y
                    d = math.sqrt(((xx - x) ** 2 + (zz - z) ** 2) / (r + 0.35) ** 2 + (dy / ((up if dy > 0 else down) + 0.35)) ** 2)
                    edge = 1 + 0.5 * (value_noise3(xx, yy, zz, 2.0, self.seed + 5) - 0.5) + 0.34 * (hash01(xx, yy, zz, self.seed + 9) - 0.5)
                    if d <= edge:
                        self.leaf[(xx, yy, zz)] = min(d, self.leaf.get((xx, yy, zz), 9))

    def curtains(self, chance: float, lo: int, hi: int, with_=None) -> None:
        """Strands of leaves (or moss) hanging from the rim of the crown."""
        low: Dict[Tuple[int, int], int] = {}
        for x, y, z in self.leaf:
            low[(x, z)] = min(y, low.get((x, z), y))
        for (x, z), y in sorted(low.items()):
            rim = sum((x + dx, z + dz) not in low for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if hash01(x, 3, z, self.seed) > chance * (1.35 if rim else 0.55) or (x, y - 1, z) in self.wood:
                continue
            most = min(hi, max(lo, (y - 1) * 0.85))
            length = min(y - 1, round(lo + (most - lo) * (0.65 * hash01(x, 4, z, self.seed) + 0.35 * value_noise3(x, 0, z, 3.0, self.seed + 2))))
            for k in range(1, length + 1):
                if (x, y - k, z) in self.wood:
                    break
                if with_:
                    self.extra[(x, y - k, z)] = with_ if k == length else with_.replace("tip=true", "tip=false")
                else:
                    self.leaf[(x, y - k, z)] = 0.9

    # --- ways of growing -----------------------------------------------------------------------
    def broad(self) -> None:
        p, r, s = self.p, self.rng, self.s
        top = self.h - max(1.5, p["tuft"][s] * self.k * p["flat"] + 0.5)
        self.stem(top)
        n = max(2, round(p["boughs"][s] * min(1.2, self.k)))
        reach, size = p["reach"] * self.h, p["tuft"][s] * (0.75 + 0.25 * self.k)
        ends = []
        for i in range(n):
            t = p["bare"] + (0.97 - p["bare"]) * ((i + r.between(0.1, 0.9)) / n)
            a = self.heading + i * GOLDEN + r.between(-0.45, 0.45)
            up = (t - p["bare"]) / max(0.01, 1 - p["bare"])
            length = max(1.6, reach * (1.12 - 0.62 * up) * r.between(0.75, 1.2))
            start = self.at(t)
            room = max(0.5, self.h - size * p["flat"] - 1 - start[1])
            rise = min(r.between(0.25, 0.55) + 0.4 * up, room / length)
            pts = self.limb(start, a, length, rise, self.thick * (1 - t) ** 0.75 * 0.62)
            ends.append((pts[-1], size * r.between(0.8, 1.15)))
            if length > 4.2:                             # it forks, and carries leaves half-way
                fork = pts[int(len(pts) * r.between(0.45, 0.65))]
                sub = self.limb(fork, a + r.between(0.6, 1.0) * (1 if i % 2 else -1), length * r.between(0.4, 0.6), min(rise + r.between(0.0, 0.3), room / length))
                ends.append((sub[-1], size * r.between(0.7, 0.95)))
        ends.append((self.trunk[-1], size * 1.05))
        self.ends = ends
        if not p["leaves"]:
            return
        for (x, y, z), w in ends:
            self.tuft(x, y + 0.4, z, w)
        if s and len(ends) > 3:                          # a few tufts inside, so that no branch looks bare
            for (x, y, z), w in ends[::2]:
                c = self.at(0.92)
                self.tuft((x + c[0]) / 2, min(self.h - w, (y + c[1]) / 2 + 1), (z + c[2]) / 2, w * 0.85)

    def slender(self) -> None:
        p, r, s = self.p, self.rng, self.s
        self.stem(self.h - 2, 0.9)
        n, size = round(p["boughs"][s] * self.k), p["tuft"][s]
        for i in range(n):
            t = p["bare"] + (0.95 - p["bare"]) * (i + r.between(0.2, 0.8)) / n
            a = self.heading + i * GOLDEN + r.between(-0.3, 0.3)
            length = max(1.0, p["reach"] * self.h * (1.1 - 0.75 * t) * r.between(0.6, 1.2))
            end = self.limb(self.at(t), a, length, r.between(0.5, 0.9))[-1]
            self.tuft(end[0], end[1], end[2], size * (1.12 - 0.4 * t) * r.between(0.85, 1.1))
        x, y, z = self.trunk[-1]
        self.tuft(x, y, z, size * 0.85, 1.3)
        x, y, z = self.at(0.82)
        self.tuft(x, y, z, size * 0.95, 1.1)

    def column(self) -> None:
        p, r = self.p, self.rng
        self.stem(self.h * 0.7, 0.8)
        y0, w = self.h * p["bare"], max(1.35, p["width"] * self.h)
        for y in range(math.ceil(y0), self.h):
            t = (y - y0) / max(1.0, self.h - 1 - y0)
            rad = w * (math.sin(math.pi * min(1.0, 0.16 + t * 0.84) ** 0.75) ** 0.8 if t < 0.97 else 0.0)
            rad = max(rad, 0.8 if t < 0.8 else 0.0)
            cx, _, cz = self.at(min(1.0, y / (self.h * 0.7)))
            for xx in range(math.floor(cx - rad - 1), math.ceil(cx + rad + 1) + 1):
                for zz in range(math.floor(cz - rad - 1), math.ceil(cz + rad + 1) + 1):
                    d = math.hypot(xx - cx, zz - cz)
                    if d <= rad + 0.3 + 0.9 * (value_noise3(xx, y * 0.55, zz, 1.8, self.seed + 5) - 0.5):
                        self.leaf[(xx, y, zz)] = d / (rad + 0.5)
        x, _, z = self.at(1.0)
        self.leaf[(math.floor(x + 0.5), self.h - 1, math.floor(z + 0.5))] = 0.5
        del r

    def tiers(self) -> None:
        """Spruce: whorls of drooping boughs, shorter and shorter, with gaps between them."""
        p, r, s = self.p, self.rng, self.s
        self.stem(self.h - 2.5, 0.85)
        spread, y = p["spread"][s] * (0.6 + 0.4 * self.k), self.h * p["bare"] + (1 if s else 0.5)
        turn = self.heading
        while y < self.h - 2.5:
            t = (y - self.h * p["bare"]) / (self.h * (1 - p["bare"]))
            rad = spread * (1 - t) ** 0.85 * r.between(0.82, 1.12) + 0.5
            n = 5 + (rad > 2.4) + 2 * (rad > 3.6)
            cx, _, cz = self.at(min(1.0, y / (self.h - 2.5)))
            for i in range(n):
                a = turn + i * 2 * math.pi / n + r.between(-0.22, 0.22)
                long = rad * r.between(0.78, 1.14)
                for k in range(0, int(long * 2) + 1):
                    d = k / 2
                    x, z = cx + math.cos(a) * d, cz + math.sin(a) * d
                    yy = y + 0.5 - 0.42 * d ** 1.15 * (0.6 + 0.4 * (1 - t))
                    self.leaf.setdefault((math.floor(x + 0.5), math.floor(yy + 0.5), math.floor(z + 0.5)), d / (long + 0.5))
                    if d <= long * 0.8:                  # needles close to the trunk fill the bough
                        for da in ((-0.34, 0.34) if rad > 3 else (-0.45, 0.45)):
                            w = (math.floor(cx + math.cos(a + da) * d + 0.5), math.floor(yy + 0.5), math.floor(cz + math.sin(a + da) * d + 0.5))
                            self.leaf.setdefault(w, d / (long + 0.5))
                if rad > 3.4 and i % 2:                  # a strong bough shows its wood here and there
                    for d in (1,):
                        self.wood.setdefault((math.floor(cx + math.cos(a) * (d + self.thick) + 0.5), math.floor(y + 0.5 - 0.4 * d),
                                              math.floor(cz + math.sin(a) * (d + self.thick) + 0.5)), "x" if abs(math.cos(a)) > 0.7 else "z")
            turn += 0.6
            y += 1.5 + 0.2 * s * (1 - t) + r.between(-0.1, 0.3)
        x, yt, z = self.trunk[-1]
        c = (math.floor(x + 0.5), math.floor(z + 0.5))
        for k, ring in enumerate((True, True, False, False)):
            yy = math.floor(yt + 0.5) + k - 1
            cells = [c] + ([(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)] if ring else [])
            for xx, zz in cells:
                self.leaf.setdefault((xx, yy, zz), 0.5)

    def scots(self) -> None:
        """Pine: a long bare trunk, then flat clouds of needles at the top."""
        p, r, s = self.p, self.rng, self.s
        self.stem(self.h - 2, 0.7)
        n, size = round(p["boughs"][s] * self.k), p["tuft"][s]
        for i in range(n):
            t = p["bare"] + (0.95 - p["bare"]) * (i + r.between(0.2, 0.8)) / n
            a = self.heading + i * GOLDEN + r.between(-0.4, 0.4)
            length = max(1.5, p["reach"] * self.h * (1.35 - 0.8 * t) * r.between(0.7, 1.2))
            end = self.limb(self.at(t), a, length, r.between(0.1, 0.35))[-1]
            self.tuft(end[0], end[1] + 0.4, end[2], size * (1.25 - 0.5 * t) * r.between(0.85, 1.1))
        x, y, z = self.trunk[-1]
        self.tuft(x, y + 0.5, z, size * 0.95, 0.6)
        for k in range(1 + s):                           # dead stubs below the crown
            t, a = r.between(0.25, p["bare"]), r() * 6.28
            self.limb(self.at(t), a, 1.3 + self.thick, 0.1)

    def umbrella(self) -> None:
        """Acacia: the trunk splits low into leaning limbs, each under its own flat roof of leaves."""
        p, r, s = self.p, self.rng, self.s
        split = self.h * p["bare"] * r.between(0.8, 1.3)
        self.stem(split, 0.25)
        n, base = max(2, round(p["boughs"][s] * min(1.2, self.k))), self.trunk[-1]
        for i in range(n):
            a = self.heading + i * 2 * math.pi / n + r.between(-0.5, 0.5)
            rise = self.h * r.between(0.72, 0.97) - split - 0.5
            length = p["reach"] * self.h * r.between(0.45, 0.95) * (0.55 if i == 0 else 1)
            pts = self.limb(base, a, max(1.5, length), rise / max(1.5, length), self.thick * 0.62, sag=0.12)
            x, y, z = pts[-1]
            self.tuft(x, y + 0.5, z, p["tuft"][s] * r.between(0.75, 1.1) * (0.8 + 0.2 * self.k))
            if s >= 2:
                q = pts[int(len(pts) * 0.6)]
                end = self.limb(q, a + r.between(0.7, 1.1), length * 0.45, 0.45)[-1]
                self.tuft(end[0], end[1] + 0.5, end[2], p["tuft"][s] * 0.65)

    def palm(self) -> None:
        p, r, s = self.p, self.rng, self.s
        self.stem(self.h - 1.5, 0.3)
        x, y, z = self.trunk[-1]
        n, long = p["boughs"][s], 3.2 + 0.9 * s
        for i in range(n):
            a = self.heading + i * 2 * math.pi / n + r.between(-0.2, 0.2)
            length = long * r.between(0.85, 1.15)
            lift = r.between(0.4, 1.0) + 0.8 * (i % 2)
            for k in range(0, int(length * 2.5) + 1):
                d = k / 2.5
                u = d / length
                yy = y + 1 + lift * math.sin(math.pi * min(1, u * 1.25)) - 0.62 * length * u ** 2.6
                cell = (math.floor(x + math.cos(a) * d + 0.5), math.floor(yy + 0.5), math.floor(z + math.sin(a) * d + 0.5))
                self.leaf.setdefault(cell, u)
                if 0.15 < u < 0.6:
                    self.leaf.setdefault((cell[0], cell[1] - 1, cell[2]) if i % 2 else (cell[0] + (abs(math.sin(a)) > 0.7), cell[1], cell[2] + (abs(math.sin(a)) <= 0.7)), u)
        self.leaf.setdefault((math.floor(x + 0.5), math.floor(y + 1.5), math.floor(z + 0.5)), 0)

    # --- into the build ------------------------------------------------------------------------
    def grow(self) -> None:
        getattr(self, self.p["form"])()
        self.roots()
        if "stilts" in self.p:
            self.stilts()
        if self.leaf and "hang" in self.p:
            self.curtains(*self.p["hang"], with_=self.p.get("hanging"))


def _soft(state: Optional[str]) -> bool:
    """What a tree may take the place of: air, plants, other leaves."""
    if state is None or state == "minecraft:air" or "leaves" in state:
        return True
    from .render.models import CROSS_PLANTS
    s = state.partition("[")[0]
    return any(k in s for k in CROSS_PLANTS) or s in ("minecraft:leaf_litter", "minecraft:snow", "minecraft:vine")


_EARTH = ("dirt", "grass_block", "podzol", "mud", "moss_block", "sand", "gravel", "mycelium", "clay", "snow_block", "farmland")


def tree(b: Build, x: int, y: int, z: int, kind: str = "oak", height: Optional[int] = None, seed: int = 0, size: str = "medium",
         leaves: Union[str, Sequence[str], None] = None, lean: Optional[float] = None, details: bool = True) -> int:
    """A tree standing on (x, y - 1, z). Returns the number of blocks set. It never grows through
    a build: leaves stop at walls. height: in blocks, otherwise drawn from the size. leaves: other leaf
    blocks, e.g. "cherry" or ["orange_poplar", "red_poplar"]. lean: how far the top drifts, as a share of
    the height. details: moss, vines and a root or two, where the kind has some."""
    if kind not in KINDS:
        raise ValueError(f"unknown tree kind {kind!r} (use {', '.join(KINDS)})")
    if size not in SIZES:
        raise ValueError(f"size must be one of {', '.join(SIZES)}")
    if height is not None and height < 4:
        raise ValueError("tree height must be >= 4")
    g = _Growth(kind, size, height, seed, lean)
    g.grow()
    p = g.p
    names = [leaves] if isinstance(leaves, str) else list(leaves) if leaves else list(p["leaves"])
    if p.get("one_colour") and not leaves:
        names = [names[int(hash01(seed, 5, 7) * len(names))]]
    blocks = [_leaves(n[:-7] if n.endswith("_leaves") else n) for n in names]
    wood = f"minecraft:{p['wood']}_wood"
    count = 0

    # wood grows from the foot outwards: a wall stops a bough instead of letting it through
    free = {p: axis for p, axis in g.wood.items() if _soft(b.blocks.get((x + p[0], y + p[1], z + p[2])))}
    foot = min((p[1] for p in g.wood), default=0)
    todo = [p for p in free if p[1] == foot]
    grown = set(todo)
    for a, e, c in todo:
        for n in ((a + i, e + j, c + k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)):
            if n in free and n not in grown:
                grown.add(n)
                todo.append(n)
    placed = set()
    for p_ in grown:
        pos = (x + p_[0], y + p_[1], z + p_[2])
        b.blocks[pos] = f"{wood}[axis={free[p_]}]"
        placed.add(pos)
        count += 1
    for dx, dz in getattr(g, "feet", ()):                # roots reach the ground on a slope
        for dy in range(1, 5):
            pos = (x + dx, y - dy, z + dz)
            if not _soft(b.blocks.get(pos)) or (x + dx, y, z + dz) not in placed or b.blocks.get((x, y - 1, z)) is None:
                break
            b.blocks[pos] = f"{wood}[axis=y]"
            count += 1
    # leaves spread from the wood through free cells only: a wall stops them
    crown = {(x + dx, y + dy, z + dz): d for (dx, dy, dz), d in g.leaf.items() if dy >= 0}
    todo, reached = list(placed), set()
    for a, e, c in todo:
        for n in ((a + 1, e, c), (a - 1, e, c), (a, e + 1, c), (a, e - 1, c), (a, e, c + 1), (a, e, c - 1)):
            if n in crown and n not in reached and n not in placed and _soft(b.blocks.get(n)):
                reached.add(n)
                todo.append(n)
    for pos in sorted(reached):
        i = int(value_noise3(*pos, 2.2, seed + 21) * 1.7 * len(blocks)) % len(blocks) if len(blocks) > 1 else 0
        b.blocks[pos] = blocks[i]
        count += 1
    for (dx, dy, dz), state in g.extra.items():
        pos = (x + dx, y + dy, z + dz)
        if _soft(b.blocks.get(pos)) and pos not in reached and pos not in placed and \
                (state == "minecraft:mangrove_roots" or (pos[0], pos[1] + 1, pos[2]) in reached or "moss" in b.get(pos[0], pos[1] + 1, pos[2])):
            b.set(*pos, state)
            placed.add(pos)
            count += 1
    if p.get("fence"):
        count += _twigs(b, g, (x, y, z), p["fence"], placed)
    if details:
        count += _details(b, p, placed, reached, y, seed)
    return count


def _twigs(b: Build, g: _Growth, at, fence: str, wood) -> int:
    """Thin bare ends: fences past the tip of each dead branch."""
    count = 0
    for (tx, ty, tz), _ in g.ends:
        pos = [at[0] + math.floor(tx + 0.5), at[1] + math.floor(ty + 0.5), at[2] + math.floor(tz + 0.5)]
        if tuple(pos) not in wood:
            continue
        for k in range(1, 2 + (hash01(*pos, g.seed) > 0.4)):
            if b.get(pos[0], pos[1] + k, pos[2]) != "minecraft:air":
                break
            b.set(pos[0], pos[1] + k, pos[2], fence)
            count += 1
    return count


def _details(b: Build, p: dict, wood, leaf, y: int, seed: int) -> int:
    count = 0
    sides = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    if p.get("vines"):
        for x, yy, z in sorted(wood):
            for face, (dx, dz) in sides.items():
                pos = (x - dx, yy, z - dz)
                if hash01(*pos, seed + 31) < p["vines"] * 0.5 and b.get(*pos) == "minecraft:air" and yy > y:
                    for k in range(1 + int(hash01(*pos, seed + 32) * 3)):
                        low = (pos[0], yy - k, pos[2])
                        if b.get(*low) != "minecraft:air" or low[1] < y:
                            break
                        b.set(*low, f"vine[{face}=true]")
                        count += 1
    if p["wood"] in ("dark_oak", "pale_oak", "jungle", "mangrove") and p["form"] != "palm":
        moss = "pale_moss_carpet" if p["wood"] == "pale_oak" else "moss_carpet"
        for x, yy, z in sorted(wood):
            if yy <= y + 2 and b.get(x, yy + 1, z) == "minecraft:air" and hash01(x, yy, z, seed + 33) < 0.5:
                b.set(x, yy + 1, z, moss)
                count += 1
    return count
