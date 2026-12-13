"""Request (vague): "A wizard's tower at the edge of a cliff with a river below, something impressive." Built by
a Claude that only had the skill. Choices: a 40-block crag above a bend of the river, a white tower with a
twisted violet hat, a stair turret that rises beside it, a bridge to a pavilion on a lone needle of rock, a
waterfall, stairs cut into the cliff and a cave at the water's edge."""
import math

from _common import run
from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, props, roofs, shapes
from mcbuild.elements import OPPOSITE, _ring_cells, _walk_path
from mcbuild.noise import hash01, value_noise3 as vn

G, WATER, BOT = 43, 2, -4
X0, X1, Z0, Z1 = -32, 54, -36, 42
CX, CZ = 12, 8                      # main tower
PX, PZ = 44, 8                      # rock needle
L = [G + 1, G + 8, G + 15, G + 22, G + 29, G + 38]      # floor layers of the tower
M = "minecraft:"
STONE, BASE, ROOF, CLIFF = M + "white_wool", M + "gray_wool", M + "magenta_wool", M + "red_wool"
AIR, WET = M + "air", M + "water"
FLOOR = Material([("spruce_planks", 4), ("stripped_spruce_wood[axis=x]", 1)], scale=2.0, seed=3)
PALE = ["calcite", "calcite", "white_concrete", "smooth_stone", "polished_andesite", "stone_bricks"]
ROUGH = ["andesite", "stone_bricks", "tuff_bricks", "deepslate_bricks"]
GLASS = "yellow_stained_glass_pane"
DIRS = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}


def curve(pts, step=0.4):
    """Catmull-Rom samples (x, z, length so far)."""
    p = [pts[0], *pts, pts[-1]]
    out, s = [], 0.0
    for a, q1, c, d in zip(p, p[1:], p[2:], p[3:]):
        n = max(2, int(math.dist(q1, c) / step))
        for i in range(n):
            t = i / n
            q = tuple(0.5 * (2 * q1[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * q1[k] + 4 * c[k] - d[k]) * t * t
                             + (3 * q1[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1))
            if out:
                s += math.dist(q, out[-1][:2])
            out.append((q[0], q[1], s))
    return out


RIVER = curve([(33, -42), (30, -24), (29, -6), (28, 9), (22, 23), (9, 29), (-10, 29), (-24, 28), (-38, 32)])
PATH = curve([(-8, -38), (-11, -28), (-3, -20), (5, -14), (11, -8), (12, -2)])
STREAM = curve([(-19, -7), (-18, 2), (-16, 10), (-16, 24)])


def near(line, x, z):
    i = min(range(len(line)), key=lambda k: (line[k][0] - x) ** 2 + (line[k][1] - z) ** 2)
    return math.hypot(line[i][0] - x, line[i][1] - z), i


def river_d(x, z):
    """Distance to the river axis, positive on the cliff side."""
    d, i = near(RIVER, x, z)
    a, c = RIVER[max(0, i - 1)], RIVER[min(len(RIVER) - 1, i + 1)]
    cross = (c[0] - a[0]) * (z - RIVER[i][1]) - (c[1] - a[1]) * (x - RIVER[i][0])
    return d if cross > 0 else -d


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def raw_top(x, z):
    q = math.hypot(x - 5, z - 4) - 20 - 6 * (vn(x, 0, z, 12, 5) - 0.5)
    h = G - 0.95 * max(0.0, q)
    if h >= G:
        return G
    k, f = divmod(h, 5)
    return 5 * k + 5 * (0.35 * f / 5 + 0.65 * smooth((f / 5 - 0.5) * 2.2 + 0.5))


SL = G - 3                                                   # level of the stream


def plateau(x, z):
    h = raw_top(x, z)
    d, i = near(STREAM, x, z)
    if d < 6:
        h = SL + (h - SL) * smooth((d - 2.4) / 3.6)
    d, i = near(PATH, x, z)
    if d < 7:
        t = PATH[i][2] / PATH[-1][2]
        p = G - 16 + 16 * min(1.0, t / 0.8)
        h = p + (h - p) * smooth((d - 2) / 5)
    return int(round(h))


ROCKS = [M + n for n in ("andesite", "stone", "tuff", "cobbled_deepslate", "deepslate")]


def rock(x, y, z):
    """Strata, darker and wetter towards the river."""
    lift = 5 * vn(x, 0, z, 16, 41)
    band = vn(0, y + lift, 0, 2.6, 42)                       # one value per layer: coherent beds
    dark = max(0.0, 1 - (y - WATER) / 30)
    v = 0.16 + 0.52 * dark ** 1.3 + 0.42 * (band - 0.5) + 0.35 * (vn(x, y, z, 4, 43) - 0.5)
    return ROCKS[min(4, max(0, int(v * 5)))]


def face(x, y, z):
    """How far from the river axis the rock starts, at this height."""
    flute = 4.6 * (vn(x, y * 0.25, z, 8, 11) - 0.5) + 1.8 * (vn(x, y * 0.6, z, 3.5, 12) - 0.5)
    p = ((y + 4 * vn(x, 0, z, 12, 13)) % 7) / 7
    bed = 0.9 - 1.9 * p ** 2                                 # each bed sticks out at its top
    foot = -0.6 * max(0, WATER + 4 - y) * (vn(x, 0, z, 5, 14) > 0.45)
    return 8.0 + flute + bed + foot + 0.03 * (y - WATER)


def land(b):
    ground = {}
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            d = river_d(x, z)
            ad = abs(d)
            bed = WATER - 1 - int(round(3 * max(0, 1 - (ad / 8) ** 2)))
            if d > 0:
                top, wet = None, False
                for y in range(BOT, plateau(x, z) + 1):
                    if y <= bed or d >= face(x, y, z):
                        b.blocks[(x, y, z)] = CLIFF
                        top = y
                    elif y <= WATER:
                        b.blocks[(x, y, z)] = WET
                        wet = True
                if wet:
                    b.set(x, bed, z, "gravel" if hash01(x, 0, z, 3) < 0.6 else "stone")
                ground[(x, z)] = top
            else:
                bank = 6.3 + 1.8 * (vn(x, 0, z, 7, 21) - 0.5)
                top = bed if ad < bank else WATER + int(round(min(5, (ad - bank) * 0.45) * (0.6 + 0.8 * vn(x, 0, z, 10, 22))))
                for y in range(BOT, top):
                    b.set(x, y, z, CLIFF if y < top - 2 else "dirt")
                if ad < bank:
                    for y in range(top + 1, WATER + 1):
                        b.blocks[(x, y, z)] = WET
                    b.set(x, top, z, ("gravel", "sand", "clay", "gravel")[int(vn(x, 0, z, 3, 23) * 3.99)])
                else:
                    b.set(x, top, z, "grass_block" if top > WATER or vn(x, 0, z, 3, 24) > 0.5 else "coarse_dirt")
                ground[(x, z)] = top
            rr = math.hypot(x - PX, z - PZ)                  # the needle
            if rr < 12:
                for y in range(BOT, L[1] + 1):
                    ox, oz = 2.2 * math.sin(y / 9) * (1 - y / L[1]), 1.8 * math.cos(y / 7) * (1 - y / L[1])
                    rr = math.hypot(x - PX - ox, z - PZ - oz)
                    r = 4.2 + 3.6 * ((y - 33) / 32) ** 2 + 6.0 * (vn(x, y * 0.2, z, 5, 31) - 0.5) + 2.2 * (vn(x, y * 0.8, z, 3, 32) - 0.5)
                    if y >= L[1] - 6:
                        r = max(r, 5.8 - 0.35 * (L[1] - y))
                    if rr <= r:
                        b.blocks[(x, y, z)] = CLIFF
                        ground[(x, z)] = max(ground[(x, z)], y)
    for p in [p for p, s in b.blocks.items() if s == CLIFF and p[1] > WATER + 1]:     # lone crumbs
        x, y, z = p
        if sum((x + a, y + c, z + e) in b.blocks for a, c, e in
               ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))) <= 1:
            del b.blocks[p]
    return ground


def top_of(b, x, z, y):
    while y > BOT and (x, y, z) not in b.blocks:
        y -= 1
    return y


def free(b, x, y, z):
    return b.blocks.get((x, y, z), AIR) == AIR


LIP = 19


def waterfall(b, ground):
    for (x, z) in list(ground):
        d, _ = near(STREAM, x, z)
        if river_d(x, z) > 2 and d < 1.5 + 0.5 * vn(x, 0, z, 4, 51) and -10 < z <= LIP:
            for yy in range(SL + 1, G + 4):
                b.blocks.pop((x, yy, z), None)
            b.blocks[(x, SL, z)] = WET
            b.set(x, SL - 1, z, "gravel")
            b.blocks[(x, SL - 2, z)] = CLIFF
            ground[(x, z)] = SL - 1
    for x in range(-19, -12):                                # the water has worn the face flat
        side = abs(x + 16)
        for z in range(13, 26):
            for y in range(WATER + 1, SL + 4):
                if z > LIP and side <= 2:
                    b.blocks.pop((x, y, z), None)
                elif z <= LIP and y < SL and free(b, x, y, z):
                    b.blocks[(x, y, z)] = CLIFF
            if z > LIP and side <= 2:
                for y in range(-1, WATER + 1):
                    b.blocks[(x, y, z)] = WET
                ground[(x, z)] = -2
        for z in range(12, LIP + 1):
            if side <= 1:
                for yy in range(SL + 1, SL + 4):
                    b.blocks.pop((x, yy, z), None)
                b.blocks[(x, SL, z)] = WET
                b.blocks[(x, SL - 1, z)] = CLIFF
            elif side == 2:
                b.blocks[(x, SL, z)] = CLIFF
                if z >= LIP - 1:
                    b.blocks[(x, SL + 1, z)] = CLIFF
        if side <= 1:
            for y in range(WATER + 1, SL + 1):
                b.set(x, y, LIP + 1, "water[level=8]" if y < SL else "water[level=1]")
    for x, z, r in ((-20, 22, 1.8), (-12, 21, 1.5), (-18, 25, 1.1)):
        nature.rock(b, x, WATER, z, r, seed=x + z, palette=CLIFF)


def cliff_stairs(b, ground):
    """Three flights cut into the south face, from the landing stage to the plateau."""
    step = Material([("cobblestone", 3), ("mossy_cobblestone", 1)], seed=9)
    pave = Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=8)

    def cell(x, y, z, state):
        for k in range(1, 5):
            b.blocks.pop((x, y + k, z), None)
        b.set(x, y, z, state)
        yy = y - 1
        while yy >= BOT and b.blocks.get((x, yy, z), WET) in (WET, AIR):
            b.blocks[(x, yy, z)] = CLIFF
            yy -= 1

    zt = 17
    marks = []
    for i in (3, 2, 1, 0):                                   # from the top down: each flight clears its way
        east, y0, z = i % 2 == 1, 4 + 10 * i, zt + 2 * (3 - i)
        ends = (2, 4) if east else (-12, -9)
        for x in range(ends[0], ends[1] + 1):
            for zz in range(z - 2 if i < 3 else z - 1, z + 2):
                cell(x, y0 + 9, zz, pave(x, y0 + 9, zz))
        marks.append((ends[0] if not east else ends[1], y0 + 10, z + 1))
        for k in range(10):
            x = -8 + k if east else 1 - k
            for zz in (z, z + 1):
                fam = step(x, y0 + k, zz)[len(M):]
                cell(x, y0 + k, zz, f"{fam}_stairs[facing={'east' if east else 'west'},half=bottom]")
    for x in range(2, 6):
        for z in range(zt + 5, zt + 9):
            cell(x, 3, z, pave(x, 3, z))
    for i in range(4):
        z = zt + 2 * (3 - i) + 2
        for x in range(-12, 5):
            k = x + 8 if i % 2 else 1 - x
            top = 3 + 10 * i + max(0, min(10, k + 1))
            kk = 1 - x if i % 2 else x + 8                   # the flight below, whose way must stay clear
            low = 3 + 10 * (i - 1) + max(0, min(10, kk + 1)) + 5 if i else BOT
            for out in (0, 1):
                for y in range(low, top - 1 - 2 * out):
                    if vn(x, y * 0.6, z, 3.2, 91) > 0.42 + 0.16 * out and free(b, x, y, z + out) and not free(b, x, y, z + out - 1) or \
                            i == 0 and y <= WATER and b.get(x, y, z + out) == WET and vn(x, y * 0.6, z, 3.2, 91) > 0.42 + 0.16 * out:
                        b.blocks[(x, y, z + out)] = CLIFF
    for x, y, z in marks + [(5, 4, zt + 5)]:
        b.set(x, y, z, "cobblestone_wall")
        b.set(x, y + 1, z, "spruce_fence")
        b.set(x, y + 2, z, "lantern[hanging=false]")


def jetty(b):
    for z in range(26, 33):
        for x in (2, 3, 4):
            b.set(x, WATER + 1, z, "spruce_slab[type=top]")
        if z % 3 == 2:
            for x in (1, 5):
                for y in range(-2, WATER + 2):
                    b.set(x, y, z, "spruce_log[axis=y]")
                b.set(x, WATER + 2, z, "spruce_fence")
    b.set(1, WATER + 3, 32, "lantern[hanging=false]")
    b.set(5, WATER + 3, 29, "lantern[hanging=false]")
    b.set(4, WATER + 2, 26, "barrel[facing=up]")
    bx, bz = -2, 30                                          # a rowing boat beside the stage
    for i in range(-2, 3):
        b.set(bx, WATER + 1, bz + i, "dark_oak_slab[type=bottom]")
        if abs(i) < 2:
            b.set(bx - 1, WATER + 1, bz + i, "dark_oak_stairs[facing=west,half=top]")
            b.set(bx + 1, WATER + 1, bz + i, "dark_oak_stairs[facing=east,half=top]")
    b.set(bx, WATER + 1, bz - 2, "dark_oak_stairs[facing=north,half=top]")
    b.set(bx, WATER + 1, bz + 2, "dark_oak_stairs[facing=south,half=top]")
    b.set(bx, WATER + 2, bz + 2, "lantern[hanging=false]")


def annex(b):
    x0, x1, z0, z1 = -8, 4, 4, 13
    b.fill(x0 - 1, G - 5, z0, x1, G + 1, z1 + 1, BASE)
    b.fill(x0, G + 2, z0 + 1, x1, G + 5, z1, STONE)
    b.fill(x0 + 1, G + 2, z0 + 2, x1 - 1, G + 4, z1 - 1, "air")
    b.fill(x0 + 1, G + 1, z0 + 2, x1 - 1, G + 1, z1 - 1, FLOOR)
    plaster = Material([("calcite", 4), ("white_concrete", 1)], scale=3.0, seed=4)
    elements.timber_frame(b, x0, z0, x1, z1 + 1, G + 5, G + 9, "dark_oak", plaster, step=4)
    b.fill(x0 + 1, G + 5, z0 + 1, x1 - 1, G + 5, z1, FLOOR)
    b.fill(x0 + 1, G + 6, z0 + 1, x1 - 1, G + 9, z1, "air")
    for x in (-8, -4, 0, 4):                                  # brackets under the jetty
        b.set(x, G + 4, z1 + 1, "dark_oak_stairs[facing=north,half=top]")
        b.set(x, G + 4, z0, "dark_oak_stairs[facing=south,half=top]")
    roofs.pitched(b, x0, z0, x1, z1 + 1, G + 10, ["purple_concrete", "purple_wool"], ridge="x", pitch="steep",
                  trim="dark_oak", gable_fill=plaster, gable_frame="dark_oak")
    for x in (-6, -2, 2):
        elements.window(b, x, G + 3, z1, "south", height=2, glass=GLASS, sill="dark_oak")
        elements.window(b, x, G + 7, z1 + 1, "south", height=2, glass=GLASS, shutters="dark_oak")
    for x in (-6, -2):
        elements.window(b, x, G + 7, z0, "north", height=2, glass=GLASS, shutters="dark_oak")
    elements.window(b, -2, G + 3, z0 + 1, "north", height=1, glass=GLASS)
    for z in (6, 12):
        elements.window(b, x0, G + 7, z, "west", height=2, glass=GLASS)
    elements.window(b, x0, G + 3, 9, "west", width=2, height=2, glass=GLASS, sill="dark_oak")
    elements.flower_box(b, -2, G + 7, z1 + 1, "south", wood="dark_oak", flowers=("allium", "azure_bluet", "cornflower"))
    elements.chimney(b, -5, 7, None, G + 24, Material(["stone_bricks", "cobblestone"]), smoke=True)


RING = _walk_path(_ring_cells(CX, CZ, 5, True), CX, CZ)
START = max(i for i, (x, z) in enumerate(RING) if z > CZ and math.atan2(z - CZ, x - CX) < math.radians(25))


def disc(b, r, y0, y1, s, **k):
    shapes.cylinder(b, CX, CZ, y0, y1, r, s, **k)


def ring_stairs(b, cx, cz, r, y, fam, half):
    for x, z in _ring_cells(cx, cz, r):
        dx, dz = x - cx, z - cz
        f = ("west" if dx > 0 else "east") if abs(dx) >= abs(dz) else ("north" if dz > 0 else "south")
        b.set(x, y, z, f"{fam}_stairs[facing={f},half={half}]")


def tower(b):
    for k in range(12):                                      # footing: tapers down into the cliff
        disc(b, 8.4 - 0.45 * k, G - 11 - k, G - 11 - k, BASE)
    disc(b, 8.4, G - 10, G - 2, BASE)
    disc(b, 8, G - 1, G + 1, BASE)
    disc(b, 7, G + 2, G + 15, STONE)
    for a in (45, 135, 225, 315):                            # round buttresses
        x, z = CX + round(6.2 * math.cos(math.radians(a))), CZ + round(6.2 * math.sin(math.radians(a)))
        shapes.cylinder(b, x, z, G - 9, G + 12, 1.2, STONE)
        shapes.cylinder(b, x, z, G - 9, G + 2, 1.9, BASE)
        shapes.cylinder(b, x, z, G + 13, G + 13, 0.8, STONE)
    ring_stairs(b, CX, CZ, 7, G + 16, "stone_brick", "bottom")   # set-back
    disc(b, 6, G + 16, G + 26, STONE)
    elements.machicolation_ring(b, CX, CZ, 6, G + 24, STONE, battlement=False)
    elements.machicolation_ring(b, CX, CZ, 7, G + 27, STONE, battlement=False)
    disc(b, 8, G + 29, G + 38, STONE)
    ring_stairs(b, CX, CZ, 9, G + 31, "stone_brick", "bottom")
    ring_stairs(b, CX, CZ, 9, G + 38, "dark_oak", "top")


def tower_inside(b):
    disc(b, 5, L[0] + 1, L[4], "air")
    disc(b, 6, L[4] + 1, L[5], "air")
    for i, y in enumerate(L[:5]):
        disc(b, 6 if i == 4 else 5, y, y, FLOOR)
    disc(b, 7, L[5], L[5], FLOOR)
    for k in range(28):                                      # 4 flights of 7
        x, z = RING[(START + k) % len(RING)]
        nx, nz = RING[(START + k + 1) % len(RING)]
        f = DIRS[(nx - x, nz - z)]
        y = L[0] + 1 + k
        for u in (1, 2, 3):
            b.set(x, y + u, z, "air")
        b.set(x, y, z, f"spruce_stairs[facing={f},half=bottom]")
        if k % 7 and free(b, x, y - 1, z):
            b.set(x, y - 1, z, f"spruce_stairs[facing={OPPOSITE[f]},half=top]")
    for y in range(L[4] + 1, L[5] + 1):                      # ladder to the loft under the hat
        b.set(12, y, 14, "ladder[facing=north]") if False else None


def opening(b, cx, cz, r0, r1, ang, half, y0, y1, glass=None):
    """A window or archway in a round wall: cells between radii r0 (inner) and r1 (outer)."""
    ux, uz = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for x in range(cx - 11, cx + 12):
        for z in range(cz - 11, cz + 12):
            dx, dz = x - cx, z - cz
            d, along, off = math.hypot(dx, dz), dx * ux + dz * uz, abs(-dx * uz + dz * ux)
            if along > 0 and off <= half + 0.01 and r0 + 0.5 < d <= r1 + 0.5:
                for y in range(y0, y1 + 1):
                    if half >= 1 and off > half - 0.9 and y == y1:
                        continue                              # rounded top
                    b.set(x, y, z, glass if glass and d <= r0 + 1.5 else "air")


def hat(b):
    """The great roof: a wizard's hat whose point bends over and carries a lantern."""
    y0, H = G + 39, 27

    def prof(t):
        return 8.6 * (1 - t) ** 1.12 + 1.9 * max(0, 1 - t / 0.2) ** 2 + 1.5 * t

    def centre(k):
        t = k / H
        return CX + 2.6 * t ** 2.4, CZ + 0.6 * t ** 2
    layers = []
    for k in range(H + 1):
        (cx, cz), r = centre(k), prof(k / H)
        layers.append({(x, z) for x in range(int(cx - r - 2), int(cx + r + 3)) for z in range(int(cz - r - 2), int(cz + r + 3))
                       if math.hypot(x - cx, z - cz) <= r + 0.4})
    near_ = [(a, e) for a in range(-2, 3) for e in range(-2, 3) if a * a + e * e <= 5]
    for k, cells in enumerate(layers):
        up = layers[k + 1] if k + 1 < len(layers) else set()
        for x, z in cells:
            inner = all((x + a, z + e) in up for a, e in near_)
            b.blocks[(x, y0 + k, z)] = AIR if inner else ROOF
    for d, (x, z) in {"south": (CX, CZ + 7), "north": (CX, CZ - 7)}.items():
        roofs.dormer(b, x, y0 + 3, z, d, "purple_concrete", STONE, glass=GLASS, trim="dark_oak")
    cx, cz = centre(H)
    y = y0 + H
    p = [(cx, y, cz), (cx + 1.2, y + 5, cz + 0.3), (cx + 3.5, y + 9, cz + 0.8), (cx + 8, y + 8, cz + 1.4), (cx + 9.5, y + 4.5, cz + 1.7)]
    n, last = 60, None
    for i in range(n + 1):
        t = i / n
        q = [sum(math.comb(4, j) * (1 - t) ** (4 - j) * t ** j * p[j][a] for j in range(5)) for a in range(3)]
        r = 1.9 * (1 - t) ** 0.8
        for x in range(int(q[0]) - 3, int(q[0]) + 4):
            for yy in range(int(q[1]) - 3, int(q[1]) + 4):
                for z in range(int(q[2]) - 3, int(q[2]) + 4):
                    if math.dist((x, yy, z), q) <= r + 0.55:
                        b.blocks[(x, yy, z)] = ROOF
                        last = (x, yy, z)
    b.set(*last, "gold_block")
    b.set(last[0], last[1] - 1, last[2], "iron_chain[axis=y]")
    b.set(last[0], last[1] - 2, last[2], "lantern[hanging=true]")


def turret(b, x, z, r, foot, top, height, corbel=0):
    """A round turret; corbel > 0 carries it on an upturned cone."""
    for k in range(corbel):
        shapes.cylinder(b, x, z, foot - 1 - k, foot - 1 - k, max(0, r + 0.4 - (r + 0.6) * (k + 1) / corbel), STONE)
    shapes.cylinder(b, x, z, foot, top, r, STONE)
    elements.machicolation_ring(b, x, z, r, top + 1, STONE, battlement=False)
    shapes.cylinder(b, x, z, top + 1, top + 3, r, STONE)
    roofs.spire(b, x, z, top + 4, r + 1, ROOF, height=height, tip="gold_block")
    b.set(x, top + 4 + height + 1, z, "lightning_rod")


def bridge(b):
    D = L[1]
    xa, xb = 19, PX - 5
    pave = Material([("stone_bricks", 2), ("cobblestone", 1), ("polished_andesite", 1)], seed=12)
    for x in range(xa, xb + 1):
        u = 2 * (x - xa) / (xb - xa) - 1
        under = D - 2 - round(11 * (1 - math.sqrt(max(0, 1 - abs(u) ** 2.2))))      # rounded arch
        for z in range(6, 11):
            b.fill(x, under + (z in (6, 10)), z, x, D, z, STONE)
            for y in (D + 1, D + 2, D + 3, D + 4):
                b.blocks.pop((x, y, z), None)
        b.fill(x, D, 7, x, D, 9, pave)
        if x > xa:
            for z, f in ((5, "south"), (11, "north")):
                post = (x - xa) % 5 == 3
                b.set(x, D, z, f"stone_brick_stairs[facing={f},half=top]")
                b.set(x, D + 1, z, "chiseled_stone_bricks" if post else "stone_brick_wall")
                if post:
                    b.set(x, D + 2, z, "lantern[hanging=false]")


def pavilion(b):
    y = L[1]
    shapes.cylinder(b, PX, PZ, y, y, 5, Material([("polished_andesite", 2), ("stone_bricks", 2), ("cobblestone", 1)], seed=2))
    for a in range(0, 360, 45):
        x, z = PX + round(4.2 * math.cos(math.radians(a + 22.5))), PZ + round(4.2 * math.sin(math.radians(a + 22.5)))
        b.fill(x, y + 1, z, x, y + 5, z, STONE)
    for x, z in _ring_cells(PX, PZ, 4):
        b.blocks[(x, y + 6, z)] = STONE
        if free(b, x, y + 5, z):
            dx, dz = x - PX, z - PZ
            f = ("east" if dx > 0 else "west") if abs(dx) >= abs(dz) else ("south" if dz > 0 else "north")
            b.set(x, y + 5, z, f"stone_brick_stairs[facing={f},half=top]")
    roofs.spire(b, PX, PZ, y + 7, 4.5, ROOF, height=13, tip="gold_block")
    b.set(PX, y + 21, PZ, "lightning_rod")
    shapes.cylinder(b, PX, PZ, y + 1, y + 1, 1, "polished_deepslate")      # the crystal, on a plinth
    for k in range(4):
        b.set(PX, y + 2 + k, PZ, "amethyst_block" if k != 1 else "sea_lantern")
    for (dx, dz), f in DIRS.items():
        b.set(PX + dx, y + 2, PZ + dz, "amethyst_block")
        b.set(PX + dx, y + 3, PZ + dz, "amethyst_cluster[facing=up]")
        b.set(PX + dx, y + 4, PZ + dz, f"amethyst_cluster[facing={f}]")
    b.set(PX, y + 6, PZ, "amethyst_cluster[facing=up]")


def cave(b):
    """A water gate under the tower: crystals, a quay and a ladder up to the hall."""
    for x in range(5, 20):
        for z in range(4, 24):
            for y in range(0, 11):
                e = ((x - 12) / (4.8 - 0.14 * max(0, z - 12))) ** 2 + ((y - 2) / 6.4) ** 2 + (max(0, 11 - z) / 5.5) ** 2
                if e < 1 + 0.5 * (vn(x, y, z, 3, 61) - 0.5):
                    if y <= WATER:
                        b.blocks[(x, y, z)] = WET
                    else:
                        b.blocks.pop((x, y, z), None)
    for (x, y, z) in [p for p, s in b.blocks.items() if s == CLIFF and 4 < p[0] < 20 and 3 < p[2] < 18 and 0 < p[1] < 11]:
        hits = [c for c in ((1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1)) if free(b, x + c[0], y + c[1], z + c[2])]
        if not hits or (x - 12) ** 2 + (z - 11) ** 2 > 60:
            continue
        v = vn(x, y, z, 2.5, 62)
        if v > 0.52:
            b.set(x, y, z, "shroomlight" if v > 0.7 and hash01(x, y, z, 1) < 0.5 else "amethyst_block")
            a, c, e = hits[0]
            if hash01(x, y, z, 2) < 0.4:
                f = {(1, 0, 0): "east", (-1, 0, 0): "west", (0, -1, 0): "down", (0, 0, 1): "south"}[(a, c, e)]
                b.set(x + a, y + c, z + e, f"amethyst_cluster[facing={f}]")
        else:
            b.set(x, y, z, "smooth_basalt" if v > 0.4 else "deepslate")
    for x in range(8, 17):                                   # quay at the back
        for z in range(5, 9):
            if b.get(x, WATER, z) == WET:
                b.set(x, WATER, z, "stone_bricks" if hash01(x, 0, z, 4) < 0.6 else "mossy_stone_bricks")
    for y in range(WATER + 1, L[0]):
        b.set(12, y, 6, "ladder[facing=south]")
        b.set(12, y, 5, "stone_bricks")
    b.set(12, WATER, 6, "stone_bricks")
    b.set(12, L[0], 6, "spruce_trapdoor[facing=south,half=top,open=false]")
    for x, s in ((10, "barrel[facing=up]"), (14, "chest[facing=south]"), (15, "lantern[hanging=false]")):
        if free(b, x, WATER + 1, 7) and not free(b, x, WATER, 7):
            b.set(x, WATER + 1, 7, s)


def turret_inside(b):
    """The stair turret climbs from its own door to the loft under the hat, then to a lookout."""
    tx, tz = 5, 1
    shapes.cylinder(b, tx, tz, G + 2, G + 47, 2, "air")
    shapes.cylinder(b, tx, tz, G + 1, G + 1, 2, "stone_bricks")
    ring = _walk_path(_ring_cells(tx, tz, 2, True), tx, tz)
    n, j = len(ring), max(range(len(_walk_path(_ring_cells(tx, tz, 2, True), tx, tz))), key=lambda i: ring[i][0] + ring[i][1])
    b.fill(tx, G + 2, tz, tx, G + 45, tz, "polished_andesite")
    for y in range(G + 2, G + 45):
        (x, z), (nx, nz) = ring[(y - L[5] + j) % n], ring[(y - L[5] + j + 1) % n]
        f = DIRS[(nx - x, nz - z)]
        b.set(x, y, z, f"stone_brick_stairs[facing={f},half=bottom]")
        if y > G + 2 and free(b, x, y - 1, z):
            b.set(x, y - 1, z, f"stone_brick_stairs[facing={OPPOSITE[f]},half=top]")
    for y in range(G + 7, G + 44, 8):                        # a light at every turn
        b.set(tx, y, tz, "shroomlight")
    b.set(tx, G + 46, tz, "lantern[hanging=false]")
    elements.door(b, tx, G + 2, tz - 3, "north", wood="dark_oak", step="stone_brick")
    b.set(tx, G + 4, tz - 4, "stone_brick_stairs[facing=south,half=top]")
    ex, ez = ring[j]                                         # passage to the loft
    for x in range(ex, 12):
        for z in range(ez, 8):
            if abs((x - ex) - (z - ez)) <= 1 and (x, z) not in ring:
                for y in range(L[5] + 1, L[5] + 4):
                    b.blocks.pop((x, y, z), None)
                b.set(x, L[5], z, "spruce_planks")
    for x, z, h in ((7, 13, "chest[facing=east]"), (8, 13, "barrel[facing=up]"), (16, 12, "amethyst_block"), (14, 13, "bookshelf")):
        if free(b, x, L[5] + 1, z) and not free(b, x, L[5], z):
            b.set(x, L[5] + 1, z, h)
    b.set(12, L[5] + 1, 8, "brewing_stand")
    b.set(16, L[5] + 2, 12, "amethyst_cluster[facing=up]")
    b.set(14, L[5] + 2, 13, "lantern[hanging=false]")
    # the hanging turret: a reading nook off the workshop
    shapes.cylinder(b, 18, 14, L[2] + 1, G + 22, 1, "air")
    shapes.cylinder(b, 18, 14, L[2], L[2], 1, "spruce_planks")
    for x, z in ((15, 11), (16, 11), (15, 12), (16, 12), (17, 12), (16, 13), (17, 13)):
        b.set(x, L[2], z, "spruce_planks")
        for y in (1, 2, 3):
            b.blocks.pop((x, L[2] + y, z), None)
    b.set(18, G + 21, 14, "lantern[hanging=true]")
    b.set(18, G + 22, 14, "iron_chain[axis=y]")
    b.set(18, G + 23, 14, STONE)


def windows(b):
    opening(b, CX, CZ, 5, 8, 270, 1, L[0] + 1, L[0] + 4)     # entrance, north: a deep arch
    b.fill(11, L[0] + 1, 2, 13, L[0] + 4, 2, "dark_oak_planks")
    elements.door(b, 12, L[0] + 1, 2, "north", wood="dark_oak")
    b.set(12, L[0] + 3, 2, GLASS)
    for x in (10, 14):
        b.set(x, L[0] + 4, 0, "stone_brick_stairs[facing=south,half=top]")
        b.set(x, L[0] + 3, 0, "lantern[hanging=true]")
    for x in (11, 12, 13):
        b.set(x, L[0], -1, "stone_brick_stairs[facing=south,half=bottom]")
    b.fill(4, L[0] + 1, 8, 6, L[0] + 2, 8, "air")            # to the annex
    b.fill(4, L[0], 8, 6, L[0], 8, "spruce_planks")
    opening(b, CX, CZ, 5, 8, 0, 1, L[1] + 1, L[1] + 4)       # to the bridge
    b.fill(18, L[1] + 1, 7, 18, L[1] + 4, 9, "dark_oak_planks")
    elements.door(b, 18, L[1] + 1, 8, "east", wood="dark_oak")
    b.set(18, L[1] + 3, 8, GLASS)
    b.fill(19, L[1], 7, 19, L[1], 9, "stone_bricks")
    for k, r in enumerate((3.2, 2.4, 1.6, 0.6)):             # south balcony, on a corbel
        for x in range(8, 17):
            for z in range(CZ + 6, CZ + 12):
                d = math.hypot(x - CX, z - (CZ + 6))
                if d <= r + 0.5 and free(b, x, L[3] - k, z):
                    b.set(x, L[3] - k, z, STONE if k else "dark_oak_planks")
                if k == 0 and 2.7 < d <= 3.7 and free(b, x, L[3] + 1, z) and not free(b, x, L[3], z):
                    b.set(x, L[3] + 1, z, "dark_oak_fence")
    for x in (10, 14):
        if "fence" in b.get(x, L[3] + 1, CZ + 9):
            b.set(x, L[3] + 2, CZ + 9, "lantern[hanging=false]")
    opening(b, CX, CZ, 5, 6, 90, 0, L[3] + 1, L[3] + 3)
    elements.door(b, CX, L[3] + 1, CZ + 6, "south", wood="dark_oak")
    b.set(CX, L[3] + 3, CZ + 6, GLASS)

    def w(a, h, y0, y1, r1=7):
        opening(b, CX, CZ, 5 if r1 < 8 else 6, r1, a, h, y0, y1, GLASS)
    for a, y in ((90, L[0] + 3), (90, L[1] + 3), (270, L[1] + 2)):
        w(a, 0, y, y + 2)
    for a, y in ((90, L[2] + 2), (0, L[2] + 2), (270, L[2] + 2), (0, L[3] + 2)):
        w(a, 0, y, y + 2, 6)
    for a in (0, 90, 180, 270):                              # the great lit windows of the head
        w(a, 1, L[4] + 2, L[4] + 7, 8)
    for a in (45, 135, 315):
        w(a, 0.8, L[4] + 3, L[4] + 6, 8)
    for y in (G + 8, G + 16, G + 24, G + 33, G + 41):        # slits of the turrets
        elements.window(b, 2, y, 1, "west", height=2, glass=GLASS)
        elements.window(b, 5, y + 3, -2, "north", height=2, glass=GLASS)
    for y in (G + 13, G + 19):
        elements.window(b, 18, y, 16, "south", height=2, glass=GLASS)
        elements.window(b, 20, y + 1, 14, "east", height=2, glass=GLASS)


def paint_all(b):
    paint.weather(b, STONE, PALE, reach=5, strength=0.75, scale=5.0, seed=5)
    paint.weather(b, BASE, ROUGH, reach=7, seed=6)
    for p, s in list(b.blocks.items()):
        if s == CLIFF:
            b.blocks[p] = rock(*p)
        elif s == ROOF:
            eaves = next((e for e in EAVES if (p[0] - e[0]) ** 2 + (p[2] - e[1]) ** 2 <= e[4] ** 2 and e[2] - 1 <= p[1] <= e[2] + e[3] + 2), EAVES[-1])
            t = (p[1] - eaves[2]) / eaves[3]                 # dusk at the eaves, violet above
            v = t + 0.5 * (vn(p[0], p[1], p[2], 4, 71) - 0.5) + 0.2 * (hash01(*p, 72) - 0.5)
            b.set(*p, "blue_terracotta" if v < 0.14 else "purple_concrete" if v < 0.62 else "purple_wool")


# x, z, first roof layer, height, reach of every spire
EAVES = [(5, 1, G + 48, 16, 5.3), (18, 14, G + 26, 9.9, 4.5), (PX, PZ, L[1] + 7, 13, 8), (CX, CZ, G + 39, 36, 30)]


def rooms(b):
    def inner(r):
        return CX - r, CZ - r, CX + r, CZ + r

    def keep(i):                                             # start and end of the flights
        out = {(12, 6), (12, 7)} if i == 0 else set()
        for k in (7 * i - 2, 7 * i - 1, 7 * i, 7 * i + 1):
            x, z = RING[(START + k) % len(RING)]
            out |= {(x, z), (x + (CX > x) - (CX < x), z + (CZ > z) - (CZ < z))}
        return out
    for i, room in enumerate(("living", "kitchen", "workshop", "bedroom")):
        interiors.furnish(b, *inner(5), L[i] + 1, room, wood="dark_oak", accent="purple",
                          hearth="stone_brick" if i == 0 else None, keep=keep(i), seed=i)
    b.set(12, L[4] + 1, 8, "enchanting_table")
    interiors.furnish(b, *inner(6), L[4] + 1, "library", wood="dark_oak", accent="purple", keep=keep(4), seed=8)
    st = interiors.staircase(b, -6, G + 2, 6, "east", 4, wood="dark_oak")
    interiors.furnish(b, -7, 6, 3, 12, G + 2, "tavern", wood="dark_oak", accent="purple", hearth="stone_brick", keep=st, seed=3)
    interiors.furnish(b, -7, 5, 3, 13, G + 6, "library", wood="dark_oak", accent="purple", keep=st, seed=4)


SOFT = ("grass_block", "podzol", "coarse_dirt")


def surroundings(b, ground):
    nbs = ((1, 0), (-1, 0), (0, 1), (0, -1))
    # soil on every flat place of the rock, ledges included; the faces stay bare
    for (x, z) in ground:
        if river_d(x, z) <= 0 and math.hypot(x - PX, z - PZ) > 11:
            continue
        for y in range(WATER + 2, L[1] + 1):
            if b.blocks.get((x, y, z)) not in ROCKS or not free(b, x, y + 1, z):
                continue
            open_ = sum(free(b, x + a, y, z + c) and (x + a, z + c) in ground for a, c in nbs)
            if y == top_of(b, x, z, L[1] + 1):
                low = min((top_of(b, x + a, z + c, L[1] + 1) for a, c in nbs if (x + a, z + c) in ground), default=y)
                if y - low < 2:
                    b.set(x, y, z, "grass_block")
                    for k in (1, 2):
                        if b.blocks.get((x, y - k, z)) in ROCKS:
                            b.set(x, y - k, z, "dirt")
                elif vn(x, y, z, 3, 81) > 0.5 and open_ < 2:
                    b.set(x, y, z, "grass_block")
            elif open_ < 2 and vn(x, y, z, 3.5, 82) > 0.5 and all(free(b, x, y + k, z) for k in (1, 2, 3)):
                b.set(x, y, z, "moss_block" if y < 14 else "grass_block")
                v = hash01(x, y, z, 83)
                if v < 0.35:
                    b.set(x, y + 1, z, "fern" if v < 0.12 else "short_grass" if v < 0.26 else "azalea" if v < 0.3 else "moss_carpet")
    # creepers in curtains on the rock
    for (x, y, z), s in list(b.blocks.items()):
        if s in ROCKS and WATER + 6 < y < G + 1:
            for (a, c), f in DIRS.items():
                if free(b, x + a, y, z + c) and (x + a, z + c) in ground and vn(x, y * 0.25, z, 4, 84) > 0.7 and hash01(x, 0, z, 85) < 0.6 \
                        and (river_d(x, z) > 0 or x > 30) and abs(x + 16) > 3:
                    b.set(x + a, y, z + c, f"vine[{OPPOSITE[f]}=true]")
    for (x, z) in ground:
        ground[(x, z)] = top_of(b, x, z, G + 2) if river_d(x, z) > 0 and math.hypot(x - CX, z - CZ) > 9 else ground[(x, z)]
    # the road from the north, with a low step wherever it climbs
    nature.trail(b, [(round(p[0]), round(p[1])) for p in PATH[::12]] + [(12, -2)], ground, 3, seed=3)
    road = {(x, z) for (x, z), y in ground.items() if b.get(x, y, z)[len(M):] in ("dirt_path", "coarse_dirt", "rooted_dirt", "gravel")
            and near(PATH, x, z)[0] < 2.6}
    for x, z in road:
        y = ground[(x, z)]
        if any((x + a, z + c) in road and ground[(x + a, z + c)] == y + 1 for a, c in nbs) and near(PATH, x, z)[0] < 1.7:
            b.set(x, y + 1, z, "cobblestone_slab[type=bottom]" if hash01(x, y, z, 7) < 0.6 else "mossy_cobblestone_slab[type=bottom]")
    b.road = road

    def at(x, z):
        return ground[(x, z)] + 1
    props.lamp_post(b, 9, at(9, -5), -5, facing="south", wood="dark_oak")
    props.lamp_post(b, -5, at(-5, -17), -17, facing="east", wood="dark_oak")
    props.garden_bed(b, -6, -5, -2, -1, at(-4, -3) - 1, wood="dark_oak", seed=2)
    props.woodpile(b, -4, at(-4, 2), 2, facing="north", kind="dark_oak", length=3)
    props.bench(b, 8, at(8, 17), 17, facing="south", wood="dark_oak") if at(8, 17) == G + 1 else None
    b.set(1, at(1, 1), 1, "water_cauldron[level=3]")
    nature.tree(b, -13, at(-13, -2), -2, "cherry", size="medium", seed=21)
    keep = road | {(x, z) for x, z in ground if math.hypot(x - 6, z - 4) < 19 or math.hypot(x - PX, z - PZ) < 12 or river_d(x, z) < 0 or (z > 2 and x > -24)}
    nature.woods(b, ground, ("spruce", "birch", "spruce"), 0.55, keep=keep, seed=6)
    for x, z, k, s, sd in ((24, 36, "willow", "small", 1), (-20, 37, "willow", "small", 2), (50, -20, "birch", "medium", 3), (48, -30, "spruce", "medium", 4),
                           (46, 30, "birch", "medium", 5), (50, 24, "spruce", "small", 6), (41, -12, "birch", "small", 7)):
        if (x, z) in ground and ground[(x, z)] > WATER:
            nature.tree(b, x, at(x, z), z, k, size=s, seed=sd)
    for x, z, s, sd in ((36, 24, 2.2, 1), (2, 37, 1.6, 2), (42, -24, 1.8, 3), (51, 12, 2.0, 5)):
        if (x, z) in ground:
            nature.boulders(b, x, z, ground, s, 3, seed=sd, palette=rock)
    nature.undergrowth(b, ground, 0.18, flowers=("allium", "cornflower", "oxeye_daisy"), seed=9)


def make_wizard_cliff(decor=True):
    b = Build("wizard_cliff")
    ground = land(b)
    waterfall(b, ground)
    cliff_stairs(b, ground)
    annex(b)
    shapes.cylinder(b, 5, 1, G - 4, G + 2, 4, BASE)
    turret(b, 5, 1, 3, G + 2, G + 44, 16)                    # stair turret, the second summit
    turret(b, 18, 14, 2, G + 10, G + 22, 12, corbel=9)       # hangs over the void
    tower(b)
    bridge(b)
    hat(b)
    tower_inside(b)
    turret_inside(b)
    pavilion(b)
    windows(b)
    cave(b)
    paint_all(b)
    rooms(b)
    jetty(b)
    if decor:
        surroundings(b, ground)
    b.set(5, G + 2, -3, "air")                               # the foot of the turret stood in front of its door
    b.set(5, G + 1, -4, "stone_brick_stairs[facing=south,half=bottom]")
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_wizard_cliff, "wizard_cliff")
