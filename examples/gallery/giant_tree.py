"""Request (vague): "A giant tree." Direct mode, after the giant-tree recipe and references/nature.md.
Choices: one very old oak, 66 blocks high with a crown about 75 wide, on a low knoll that comes down to flat ground.
At that size it is drawn here instead of with `nature.tree`: a furrowed trunk that twists into buttresses, roots that
crawl and dive, boughs set by hand (long and low to the sides of the sw and ne views, high towards the camera) and a
crown in many flat clouds, pale above, dark below. For scale: a hollow between the roots with a bench and a lantern,
a swing on the longest bough, a pool where a root drinks, a trail, and a few ordinary trees."""
import math

from _common import run

from mcbuild import Build, light, nature, physics, props
from mcbuild.noise import hash01, value_noise3

SEED = 7
R = 44                                                   # radius of the ground
KNOLL = 4                                                # height of the knoll the tree stands on
TOP = 62                                                 # length of the trunk, the crown goes a little higher
AIR = "minecraft:air"

# The great roots: (angle in degrees, 0 = east and 90 = south, length, height of its buttress, height of its arch)
ROOTS = [(10, 31, 7, 0), (46, 22, 9, 0), (133, 25, 8, 0), (177, 35, 6, 0), (210, 24, 10, 2.6), (243, 30, 6, 0), (274, 23, 9, 0), (305, 30, 6, 0),
         (338, 21, 8, 0)]
# The boughs: (angle, height where it leaves the trunk, length, rise, radius). The long low ones go south-east and
# north-west, across the line of sight of the sw and ne views; towards the camera the crown stays high and open.
BOUGHS = [(38, 17, 36, 8, 2.4), (222, 21, 33, 13, 2.4), (345, 25, 29, 15, 2.0), (172, 28, 28, 14, 2.0), (274, 30, 26, 17, 1.9),
          (80, 34, 22, 14, 1.8), (312, 39, 21, 13, 1.6), (205, 41, 22, 13, 1.6), (125, 44, 18, 11, 1.5), (15, 47, 18, 8, 1.4),
          (250, 52, 12, 6, 1.2), (140, 54, 11, 4, 1.0), (305, 56, 9, 4, 0.9)]


def rnd(*key):
    k = list(key) + [0, 0]
    return hash01(k[0], k[1], k[2], SEED)


def cell(p):
    return tuple(math.floor(c + 0.5) for c in p)


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def curve(points, n):
    """n + 1 points on a Bezier curve."""
    out = []
    for i in range(n + 1):
        t, ps = i / n, points
        while len(ps) > 1:
            ps = [tuple(a + (b - a) * t for a, b in zip(p, q)) for p, q in zip(ps, ps[1:])]
        out.append(ps[0])
    return out


class Oak:
    """The tree on paper, before it meets the build: cells of wood with the way their bark runs and how much light it
    gets, and cells of leaves."""

    def __init__(self, y0):
        self.y0, self.wood, self.leaf, self.limbs = y0, {}, set(), []

    # --- wood -----------------------------------------------------------------------------------------
    def centre(self, h):
        """The trunk bends one way, then back."""
        return 2.6 * math.sin(h / 17), -2.2 * math.sin(h / 23) + 0.05 * max(0, h - 30)

    def girth(self, h):
        return 4.3 * max(0.02, 1 - max(0, h - 14) / (TOP - 14)) ** 0.8 + 1.5 * math.exp(-max(0, h) / 4)

    def trunk(self):
        for h in range(-3, TOP + 1):
            (cx, cz), g = self.centre(max(0, h)), self.girth(h)
            for x in range(math.floor(cx) - 9, math.ceil(cx) + 10):
                for z in range(math.floor(cz) - 9, math.ceil(cz) + 10):
                    d, a = math.hypot(x - cx, z - cz), math.degrees(math.atan2(z - cz, x - cx))
                    # every great root is a ridge that turns slowly round the trunk, all the way up
                    ridge = max(math.exp(-(((a - r[0] - 1.5 * max(0, h) + 180) % 360 - 180) / 13) ** 2) for r in ROOTS)
                    rib = value_noise3(math.cos(math.radians(a - 1.5 * h)) * 9, h * 0.16, math.sin(math.radians(a - 1.5 * h)) * 9, 2.0, SEED)
                    edge = g * (0.84 + 0.24 * ridge + 0.16 * (rib - 0.5))
                    if d <= edge:
                        self.wood[(x, self.y0 + h, z)] = ("y", 0.1 + 0.7 * ridge + 0.5 * (rib - 0.3) if d > edge - 1.6 else 0.3)

    def stamp(self, p, r, axis, shade=0.0):
        n = math.ceil(r)
        for x in range(math.floor(p[0] - n), math.ceil(p[0] + n) + 1):
            for y in range(math.floor(p[1] - n), math.ceil(p[1] + n) + 1):
                for z in range(math.floor(p[2] - n), math.ceil(p[2] + n) + 1):
                    if math.dist((x, y, z), p) <= r + 0.3:
                        self.wood.setdefault((x, y, z), (axis, 0.6 + 0.4 * (y - p[1]) / max(0.8, r) - shade))
        self.wood.setdefault(cell(p), (axis, 0.6 - shade))

    def limb(self, points, r0, r1=0.3, collar=0.0):
        """A round branch along a curve, from radius r0 to r1, wider where it leaves the trunk."""
        length = sum(math.dist(a, c) for a, c in zip(points, points[1:]))
        pts = curve(points, max(3, int(length * 1.7)))
        for i, p in enumerate(pts):
            q, t = pts[min(i + 1, len(pts) - 1)], i / (len(pts) - 1)
            o = pts[max(i - 1, 0)]
            run = [abs(q[k] - o[k]) for k in range(3)]
            r = r0 + (r1 - r0) * t ** 0.85 + collar * math.exp(-t * length / 2.2)
            self.stamp(p, r, "xyz"[run.index(max(run))])
        return pts

    def bough(self, i, angle, h, length, rise, r):
        """A bough leaves almost level, sinks under its weight, then turns up; smaller ones leave it on both sides."""
        a, (cx, cz) = math.radians(angle), self.centre(h)
        y, turn = self.y0 + h, math.radians(16 * (rnd(i, 1) - 0.5) * 2)
        start = (cx, y, cz)
        end = (cx + math.cos(a + turn) * length, y + rise, cz + math.sin(a + turn) * length)
        mid = [(cx + math.cos(a - turn) * length * f, y + rise * g, cz + math.sin(a - turn) * length * f) for f, g in ((0.35, 0.22), (0.7, 0.18))]
        pts = self.limb([start, *mid, end], r, 0.4, collar=0.9)
        self.limbs.append(pts)
        self.cloud(end, 4.6 + 0.05 * length)
        n = max(2, round(length / 6))
        for k in range(n):
            t = 0.36 + 0.52 * (k + 0.5 * rnd(i, k, 2)) / n
            s = pts[int(t * (len(pts) - 1))]
            b = a + (1 if (k + i) % 2 else -1) * math.radians(38 + 30 * rnd(i, k, 3))
            far = length * (0.5 - 0.25 * t) * (0.8 + 0.5 * rnd(i, k, 4))
            up = far * (0.35 + 0.45 * rnd(i, k, 5))
            e = (s[0] + math.cos(b) * far, s[1] + up, s[2] + math.sin(b) * far)
            sub = self.limb([s, (s[0] + math.cos(b) * far * 0.6, s[1] + up * 0.25, s[2] + math.sin(b) * far * 0.6), e], r * (1 - t) * 0.75 + 0.2)
            self.cloud(e, 3.9 + 1.5 * rnd(i, k, 6))
            if far > 7:                                  # and a last fork
                f, c = sub[len(sub) // 2], b + (1 if k % 2 else -1) * 0.9
                w = (f[0] + math.cos(c) * far * 0.45, f[1] + up * 0.7, f[2] + math.sin(c) * far * 0.45)
                self.limb([f, w], 0.4)
                self.cloud(w, 3.3 + rnd(i, k, 7))

    def root(self, i, angle, length, fin, arch, ground):
        """A root leaves the trunk as a high thin buttress, winds over the ground, forks and dives into it."""
        a = math.radians(angle)
        self.crawl(i, math.cos(a) * 3.2, math.sin(a) * 3.2, a, length, 0.7 + 0.015 * length, fin, arch, ground)

    def crawl(self, i, x, z, a, length, r0, fin, arch, ground):
        phase, sway, forked, step = 6.28 * rnd(i, 9), 0.35 + 0.35 * rnd(i, 8), 0, 0.5
        for k in range(int(length / step)):
            t, d = k * step / length, k * step
            heading = a + sway * (math.sin(phase + t * 6) - math.sin(phase)) * smooth(t * 4)
            x, z = x + math.cos(heading) * step, z + math.sin(heading) * step
            floor = ground.get(cell((x, 0, z))[::2])
            if floor is None:
                return
            axis, r = "x" if abs(math.cos(heading)) > 0.7 else "z", r0 * (1 - t) ** 0.6 + 0.15
            waves = 0.35 * math.sin(t * 17 + phase) if t > 0.3 else 0
            lift = 0.25 * r + waves + arch * math.sin(math.pi * smooth((t - 0.25) / 0.5)) - 2.0 * smooth((t - 0.8) / 0.2)
            self.stamp((x, floor + 0.5 + lift, z), r, axis)
            for up in range(1, int(fin * math.exp(-d / 3.4)) + 1):       # the buttress thins out as it climbs
                self.stamp((x, floor + 0.5 + up, z), max(0.35, 0.95 - 0.08 * up), "y")
            if fin and forked < 2 and t > 0.34 + 0.24 * forked:
                side = 1 if (i + forked) % 2 else -1
                self.crawl(i + 20 + 9 * forked, x, z, heading + side * 1.0, length * (0.5 - 0.15 * forked), r * 0.7, 0, 0, ground)
                forked += 1

    # --- leaves ---------------------------------------------------------------------------------------
    def cloud(self, p, r):
        """One cloud of leaves: a flat main lobe and smaller ones around it, rounded above, level below."""
        i = len(self.leaf)
        lobes = [(p[0], p[1] + 0.6, p[2], r)]
        for k in range(4):
            a, d = 1.57 * k + 6 * rnd(i, 11), r * (0.55 + 0.35 * rnd(i, k, 12))
            lobes.append((p[0] + math.cos(a) * d, p[1] + 1.6 * rnd(i, k, 13) - 0.4, p[2] + math.sin(a) * d, r * (0.5 + 0.2 * rnd(i, k, 14))))
        for cx, cy, cz, w in lobes:
            up, down = w * 0.55, w * 0.28
            for x in range(math.floor(cx - w - 1), math.ceil(cx + w + 1) + 1):
                for z in range(math.floor(cz - w - 1), math.ceil(cz + w + 1) + 1):
                    for y in range(math.floor(cy - down - 1), math.ceil(cy + up + 1) + 1):
                        dy = (y - cy) / ((up if y > cy else down) + 0.35)
                        d = math.hypot((x - cx) / (w + 0.35), (z - cz) / (w + 0.35), dy)
                        if d <= 1 + 0.55 * (value_noise3(x, y, z, 2.4, SEED) - 0.5) + 0.25 * (hash01(x, y, z, SEED + 1) - 0.5):
                            self.leaf.add((x, y, z))

    # --- into the build -------------------------------------------------------------------------------
    def plant(self, b):
        for (x, y, z), (axis, lit) in self.wood.items():
            v = lit + 0.5 * (value_noise3(x, y * 0.4, z, 2.0, SEED + 2) - 0.5)
            b.blocks[(x, y, z)] = f"minecraft:{'oak' if v > 0.42 else 'dark_oak'}_wood[axis={axis}]"
        todo, seen = list(self.wood), set()              # leaves hold on to the wood, one to the next
        for x, y, z in todo:
            for n in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
                if n in self.leaf and n not in seen and n not in self.wood:
                    seen.add(n)
                    todo.append(n)
        for x, y, z in sorted(seen):
            above = sum((x, y + k, z) in seen for k in (1, 2, 3, 4))
            below = (x, y - 1, z) in seen
            v = above + 1.6 * (value_noise3(x, y, z, 3.0, SEED + 3) - 0.5) + (0 if below else 1.2)
            b.blocks[(x, y, z)] = f"minecraft:{'azalea' if v < 0.1 else 'oak' if v < 3.1 else 'spruce'}_leaves[persistent=true]"


def lay_ground(b):
    """A round patch with a low knoll, level with the surroundings at its edge."""
    def height(x, z):
        d = math.hypot(x, z)
        worn = d + 15 * (value_noise3(x, 0, z, 15.0, SEED) - 0.5) + 5 * (value_noise3(x, 1, z, 6.0, SEED) - 0.5)
        return math.floor(0.45 + KNOLL * (1 - smooth(((worn if d > 12 else d) - 10) / 25)) * (1 - smooth((d - 33) / 8)))
    ground = nature.terrain(b, -R, -R, R, R, 0, 2, heightmap=height)
    gone = {c for c in ground if math.hypot(*c) > R - 3 + 3 * value_noise3(c[0], 5, c[1], 7.0, SEED)}
    for p in [p for p in b.blocks if (p[0], p[2]) in gone]:
        del b.blocks[p]
    return {c: y for c, y in ground.items() if c not in gone}


def carve_hollow(b, tree):
    """A cave between two roots, on the south side: pale heartwood, a bench, a barrel and a lantern."""
    y0 = tree.y0
    cx, cz = (round(c) for c in tree.centre(2))

    def inside(x, y, z):
        h = y - y0
        if h < 0:
            return False
        room = math.hypot((x - cx) / 3.6, (h + 0.5) / 7.2, (z - cz) / 3.6) <= 1
        door = cz <= z <= cz + 12 and h < 6 and abs(x - cx) <= (2 if h < 2 else 1 if h < 5 else 0)
        return room or door
    box = [(x, y, z) for x in range(cx - 5, cx + 6) for y in range(y0 - 1, y0 + 9) for z in range(cz - 5, cz + 13)]
    hole = {p for p in box if inside(*p) and (p in tree.wood or p[2] <= cz + 4)}
    for p in hole:
        b.blocks[p] = AIR
    for x, y, z in hole:
        for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y, z + 1), (x, y, z - 1)):
            if q in tree.wood and q not in hole and q[2] <= cz + 3:
                b.set(*q, f"stripped_{'spruce' if value_noise3(q[0], q[1] * 0.4, q[2], 2.0, SEED) < 0.6 else 'dark_oak'}_wood[axis=y]")
        if y == y0:
            b.set(x, y - 1, z, "moss_block" if value_noise3(x, 0, z, 2.5, SEED) < 0.55 else "rooted_dirt")
    b.set(cx - 1, y0, cz - 3, "spruce_stairs[facing=north]")
    b.set(cx, y0, cz - 3, "spruce_stairs[facing=north]")
    b.set(cx + 1, y0, cz - 3, "spruce_stairs[facing=north]")
    b.set(cx + 3, y0, cz - 1, "barrel[facing=up]")
    b.set(cx + 3, y0 + 1, cz - 1, "candle[candles=3,lit=true]")
    b.set(cx - 3, y0, cz - 1, "flowering_azalea")
    b.set(cx - 2, y0, cz + 1, "brown_mushroom")
    roof = max(y for x, y, z in hole if (x, z) == (cx, cz))
    b.set(cx, roof, cz, "iron_chain[axis=y]")
    b.set(cx, roof - 1, cz, "lantern[hanging=true]")
    return {(x, z) for x, _, z in hole}


def under(b, x, z, lo, hi):
    """The free cell right below the lowest wood over (x, z), between two heights."""
    for y in range(lo, hi):
        if "_wood" in b.get(x, y + 1, z):
            return y if b.get(x, y, z) == AIR else None
    return None


def hang(b, tree, ground):
    """Lanterns on long chains, and a swing on the longest bough."""
    for i, t, drop in ((0, 0.3, 3), (0, 0.86, 5), (1, 0.4, 6), (1, 0.8, 4), (2, 0.5, 8), (3, 0.45, 6), (3, 0.8, 9), (5, 0.6, 10), (4, 0.6, 7)):
        pts = tree.limbs[i]
        x, _, z = cell(pts[int(t * (len(pts) - 1))])
        y = under(b, x, z, tree.y0 + 8, tree.y0 + 60)
        if y is None or any(b.get(x, y - k, z) != AIR for k in range(drop + 1)):
            continue
        for k in range(drop):
            b.set(x, y - k, z, "iron_chain[axis=y]")
        b.set(x, y - drop, z, "lantern[hanging=true]")
    pts = tree.limbs[0]
    for k in range(int(len(pts) * 0.5), int(len(pts) * 0.8)):
        x, _, z = cell(pts[k])
        ropes = [(x, under(b, x, z, tree.y0 + 5, tree.y0 + 40), z), (x + 2, under(b, x + 2, z, tree.y0 + 5, tree.y0 + 40), z)]
        seat = max(ground[(x + i, z)] for i in range(3)) + 2
        if all(y and all(b.get(rx, yy, rz) == AIR for yy in range(seat, y + 1)) for rx, y, rz in ropes):
            for rx, y, rz in ropes:
                for yy in range(seat + 1, y + 1):
                    b.set(rx, yy, rz, "iron_chain[axis=y]")
            for i in range(3):
                b.set(x + i, seat, z, "spruce_slab[type=top]")
                for j in (-1, 0, 1):                     # bare earth where feet brake
                    if hash01(x + i, 1, z + j, SEED) < 0.8:
                        b.set(x + i, ground[(x + i, z + j)], z + j, "coarse_dirt")
            return


def make_giant_tree():
    b = Build("giant_tree")
    ground = lay_ground(b)
    nature.pond(b, -28, 14, 6.5, ground, depth=3, seed=3)
    for (x, z), y in ground.items():                     # sand only at the water line, not up the bank
        if b.get(x, y, z) == "minecraft:sand" and not any("water" in b.get(x + i, y, z + j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))) \
                and "water" not in b.get(x, y + 1, z):
            b.set(x, y, z, "grass_block")

    tree = Oak(KNOLL + 1)
    tree.trunk()
    for i, root in enumerate(ROOTS):
        tree.root(i, *root, ground)
    for i, bough in enumerate(BOUGHS):
        tree.bough(i, *bough)
    cx, cz = tree.centre(TOP)
    tree.cloud((cx, KNOLL + TOP, cz), 5.4)
    tree.plant(b)
    floor = carve_hollow(b, tree)

    # the shade has its own soil, in wide soft patches
    for (x, z), y in ground.items():
        d = math.hypot(x, z) / 26 + 0.9 * (value_noise3(x, 0, z, 7.0, SEED + 5) - 0.5)
        if d < 0.8 and b.get(x, y, z) == "minecraft:grass_block":
            v = value_noise3(x, 1, z, 5.0, SEED + 6)
            b.set(x, y, z, "moss_block" if v < 0.42 else "podzol" if v > 0.7 and d < 0.6 else "grass_block")
    nature.trail(b, [(5, 43), (-4, 32), (4, 21), (1, 12), (cell((*tree.centre(2), 0))[0], 7)], ground, 3, seed=2)
    worn = {c for c in ground if any(k in b.get(c[0], ground[c], c[1]) for k in ("path", "coarse", "gravel"))}

    for x, z in sorted(worn):                            # a flat stone wherever the trail climbs
        y = ground[(x, z)]
        if b.get(x, y + 1, z) == AIR and any((x + i, z + j) in worn and ground[(x + i, z + j)] == y + 1 for i, j in ((0, -1), (1, 0), (-1, 0))):
            b.set(x, y, z, "coarse_dirt")
            b.set(x, y + 1, z, "mossy_cobblestone_slab[type=bottom]" if hash01(x, y, z, SEED) < 0.5 else "cobblestone_slab[type=bottom]")

    # moss on the roots, vines on the shady side of the trunk
    for x, y, z in sorted(tree.wood):
        patch = value_noise3(x, y, z, 4.0, SEED + 8) + (0.12 if z < 0 else 0)
        if y < KNOLL + 9 and patch > 0.64 and b.get(x, y, z).endswith(("_wood[axis=x]", "_wood[axis=y]", "_wood[axis=z]")) and b.get(x, y + 1, z) == AIR:
            b.set(x, y + 1, z, "moss_carpet")
        if KNOLL + 4 < y < KNOLL + 26 and value_noise3(x, y * 0.3, z, 4.5, SEED + 9) > 0.7:
            for side, dx, dz in (("east", -1, 0), ("south", 0, -1), ("west", 1, 0)):
                if (x + dx, y, z + dz) not in tree.wood and b.get(x + dx, y, z + dz) == AIR:
                    b.set(x + dx, y, z + dz, f"vine[{side}=true]")

    hang(b, tree, ground)
    props.bench(b, -19, ground[(-19, 21)] + 1, 21, facing="west")
    props.lamp_post(b, -7, ground[(-7, 34)] + 1, 34, facing="east")
    props.lamp_post(b, 7, ground[(7, 19)] + 1, 19, facing="west")
    nature.boulders(b, 15, 24, ground, 1.8, 4, seed=4)
    nature.boulders(b, -9, -22, ground, 2.4, 4, seed=6)
    nature.boulders(b, -20, 4, ground, 1.5, 3, seed=8)

    # ordinary trees, to measure the giant by
    for x, z, kind, h in ((-30, -20, "birch", 13), (-34, -14, "birch", 10), (-25, -27, "birch", 15), (6, -35, "oak", 12), (14, -33, "birch", 11),
                          (33, -15, "oak", 11), (35, 8, "birch", 12), (30, 23, "oak", 9), (-35, 3, "oak", 7)):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind, height=h, seed=x * 7 + z)
    nature.fallen_log(b, 20, ground[(20, -24)] + 1, -24, "oak", length=7, facing="east", seed=3)
    nature.undergrowth(b, ground, 0.2, flowers=("lily_of_the_valley", "azure_bluet", "oxeye_daisy"), seed=SEED, keep=worn | floor)
    light.brighten(b)
    physics.mend(b)
    return b


if __name__ == "__main__":
    run(make_giant_tree, "giant_tree")
