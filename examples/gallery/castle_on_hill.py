"""Request (vague): "A castle on a hill."

Choices: medieval, pale stone under dark slate, red banners as the only accent. The castle follows its hill instead
of a square: a road climbs to a spur of rock, a bridge with a drawbridge leaps a ravine to the gatehouse, a lower ward
holds a half-timbered lodge, stables and a well, and a stair leads up a terrace to the upper ward, where the great hall
and the keep stand on the edge of the cliff. The stair turret of the keep tops everything. Every room is furnished and
can be reached on foot.
"""
import math

from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, plans, props, roofs, shapes
from mcbuild.noise import fbm2, hash01, value_noise3 as noise

LOW, HIGH = 18, 25                       # ground of the lower and of the upper ward
WALK, WALK2 = 27, 32                     # floor of the wall walks below and above
X0, X1, Z0, Z1 = -54, 47, -44, 68        # the plot
GATE = -6                                # x of the gate, the bridge and the spur
AIR = "minecraft:air"

# Corners of the two wards: the middle of their walls, and the centre of their towers.
SW, GW, GE, SE, EE, NW, WW = (-27, 17), (-11, 27), (-1, 27), (18, 20), (26, 2), (-14, -18), (-29, -4)
LOWER = [SW, GW, GE, SE, EE, (26, -12), NW, WW]
UPPER = [(-10, 2), (26, 2), (26, -24), (-8, -23), NW]
ROAD = [(-38, 68), (-31, 62), (-19, 58), (-3, 59), (12, 59), (23, 54), (20, 47), (8, 49), (-6, 48), (-6, 43)]

# Placeholders, painted at the end: pale walls, the older outer wall, the rough foot of everything, open parapets.
PALE, OUTER, BASE, CREST = "white_wool", "light_gray_wool", "gray_wool", "brown_wool"
SLATE = Material([("deepslate_tiles", 3), ("deepslate_bricks", 3), ("polished_deepslate", 1)], scale=2.5, seed=3, grain=0.15)
ROOF = ["deepslate_tile", "deepslate_brick"]             # the same slate in stairs, darker at the eaves
BOARDS = Material([("spruce_planks", 4), ("stripped_spruce_wood[axis=x]", 1)], scale=2.0, seed=4)
FLAGS = Material([("stone_bricks", 4), ("polished_andesite", 2), ("cobblestone", 1)], scale=2.0, seed=5)
PLASTER = Material([("calcite", 5), ("white_concrete", 2)], scale=3.0, seed=6)
COBBLE = Material([("cobblestone", 4), ("stone", 2), ("andesite", 1)], scale=2.0, seed=7)
SIDES = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
BACK = {"north": "south", "south": "north", "east": "west", "west": "east"}


# --- the hill ------------------------------------------------------------------------------------------
def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def to_segment(p, a, c):
    """Distance from p to the segment a-c, and how far along it (0 to 1)."""
    dx, dz = c[0] - a[0], c[1] - a[1]
    t = min(1.0, max(0.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz), t


def outside(p, polygon):
    """Distance from p to a polygon, 0 inside."""
    inside, pairs = False, list(zip(polygon, polygon[1:] + polygon[:1]))
    for (ax, az), (cx, cz) in pairs:
        if (az > p[1]) != (cz > p[1]) and p[0] < (cx - ax) * (p[1] - az) / (cz - az) + ax:
            inside = not inside
    return 0.0 if inside else min(to_segment(p, a, c)[0] for a, c in pairs)


def on_road(p):
    """Distance to the road and how far up it is, 0 at the foot and 1 at the bridge."""
    best, total, done = (99.0, 0.0), sum(math.dist(a, c) for a, c in zip(ROAD, ROAD[1:])), 0.0
    for a, c in zip(ROAD, ROAD[1:]):
        d, t = to_segment(p, a, c)
        if d < best[0]:
            best = d, (done + t * math.dist(a, c)) / total
        done += math.dist(a, c)
    return best


def road_level(t):
    return 1.5 + (LOW - 1.5) * min(1.0, t / 0.88) ** 1.15


def cliff(d, height, reach, x, z):
    """From `height` down to 0 over about `reach` blocks: cliffs with ledges between them."""
    d -= 0.4 * reach * noise(x, 0, z, 9.0, 11)
    if d <= 0:
        return height
    u = max(0.0, 1 - d / reach) ** 1.2 * 3 + 0.4 * (noise(x, 0, z, 5.0, 12) - 0.5)
    u = min(3.0, max(0.0, u))
    k = math.floor(u)
    return height * (k + smooth((u - k - 0.5) * 2.4 + 0.5)) / 3


def hill(x, z):
    low, high = outside((x, z), LOWER), outside((x, z), UPPER)
    if high <= 1.6 and not (x < -11 and z > -15) and z < 4:
        return HIGH
    if low <= 4:
        h = LOW if high > 0 or z > 0 else HIGH
        if z < 34:
            return h
    meadow = 1.5 + 3.4 * (fbm2(x, z, 26.0, seed=5) - 0.5) + 4 * max(0.0, 1 - low / 34)
    spur = math.hypot((x - GATE) / 1.15, z - 47)
    h = max(meadow, cliff(low - 4, LOW, 15, x, z), cliff(high - 1.6, HIGH, 17, x, z), cliff(spur - 6, LOW, 13, x, z))
    if -34 < x < 24 and 31 < z < 43:                         # the ravine before the gate
        h = min(h, LOW - 11 * smooth((5.6 - abs(z - 36.5 - 1.5 * math.sin(x / 7))) / 4.6))
    d, t = on_road((x, z))
    if d < 8 and z > 43:
        p = road_level(t)
        h = p + (h - p) * smooth((d - 2.6) / 4.5)
    return int(round(h))


def strata(x, y, z):
    beds = ("stone", "andesite", "stone", "tuff", "stone", "andesite")
    lift = 8 * noise(x, 0, z, 15.0, 21) + 1.4 * noise(x, y, z, 3.0, 22)
    return "minecraft:" + beds[int((y + lift) // 3) % len(beds)]


# --- walls and towers ----------------------------------------------------------------------------------
def footing(b, ground, x, z, top, spec=BASE):
    """A column of masonry from `top` down into the ground."""
    for y in range(min(top, ground.get((x, z), top)) - 2, top + 1):
        b.set(x, y, z, spec)


def curtain(b, ground, p0, p1, centre, base, walk, spec=OUTER, buttress=7):
    """A wall 3 thick between two towers: battered foot, buttresses, a walk behind a corbelled parapet."""
    length = math.dist(p0, p1)
    ux, uz = (p1[0] - p0[0]) / length, (p1[1] - p0[1]) / length
    nx, nz = -uz, ux
    if (centre[0] - p0[0]) * nx + (centre[1] - p0[1]) * nz > 0:
        nx, nz = -nx, -nz
    inward = max(SIDES, key=lambda f: -SIDES[f][0] * nx - SIDES[f][1] * nz)
    for x in range(min(p0[0], p1[0]) - 4, max(p0[0], p1[0]) + 5):
        for z in range(min(p0[1], p1[1]) - 4, max(p0[1], p1[1]) + 5):
            along, off = (x - p0[0]) * ux + (z - p0[1]) * uz, (x - p0[0]) * nx + (z - p0[1]) * nz
            if not -0.5 <= along <= length + 0.5:
                continue
            k = x if abs(ux) >= abs(uz) else z
            if -1.5 < off <= 1.5:
                footing(b, ground, x, z, base)
                b.fill(x, base + 1, z, x, walk - 1, z, spec)
                b.set(x, walk, z, FLAGS)
            elif 1.5 < off <= 2.5:
                footing(b, ground, x, z, base + 1)
                b.set(x, base + 2, z, f"stone_brick_stairs[facing={inward},half=bottom]")
                if buttress and k % buttress == 0:
                    b.fill(x, base + 2, z, x, walk - 3, z, spec)
                    b.set(x, walk - 2, z, f"stone_brick_stairs[facing={inward},half=bottom]")
                if k % 2 == 0:
                    b.set(x, walk, z, f"stone_brick_stairs[facing={inward},half=top]")
                b.set(x, walk + 1, z, CREST)
                if k % 3:
                    b.set(x, walk + 2, z, CREST)


def disc(cx, cz, r):
    n = math.ceil(r) + 1
    return [(x, z) for x in range(cx - n, cx + n + 1) for z in range(cz - n, cz + n + 1) if math.hypot(x - cx, z - cz) <= r + 0.5]


def rim(cx, cz, r):
    """The outer cells of a disc."""
    cells = set(disc(cx, cz, r))
    return [(x, z) for x, z in sorted(cells) if any((x + i, z + k) not in cells for i, k in SIDES.values())]


def tower(b, ground, at, r, base, top, spire=None, spec=OUTER, solid=None):
    """A round tower. `top`: last layer of the shaft; `spire`: height of the roof, None for an open deck;
    `solid`: filled with rubble up to that layer."""
    cx, cz = at
    for x, z in disc(cx, cz, r + 1):
        footing(b, ground, x, z, base + 1)
    for x, z in rim(cx, cz, r + 1):
        b.set(x, base + 2, z, f"stone_brick_stairs[facing={towards(x - cx, z - cz)},half=bottom]")
    shapes.cylinder(b, cx, cz, base + 1, top, r, spec, hollow=True)
    shapes.cylinder(b, cx, cz, base + 1, top + 3, r - 1, "air")
    shapes.cylinder(b, cx, cz, base, base, r - 1, FLAGS)
    if solid:
        shapes.cylinder(b, cx, cz, base + 1, solid, r - 1, COBBLE)
    elements.machicolation_ring(b, cx, cz, r, top + 1, spec if spire else CREST, battlement=spire is None)
    if spire is None:
        shapes.cylinder(b, cx, cz, top + 1, top + 1, r, FLAGS)
    else:
        roofs.spire(b, cx, cz, top + 4, r + 1, SLATE, height=spire, overhang=0.5, flare=0.2, tip="lightning_rod")


def towards(dx, dz):
    """The side a block at (dx, dz) from a centre must face to look at that centre."""
    return ("west" if dx > 0 else "east") if abs(dx) >= abs(dz) else ("north" if dz > 0 else "south")


def storey(b, cx, cz, r, y, spec=BOARDS):
    """The floor of a round room, open above the last steps of a spiral stair."""
    for x, z in disc(cx, cz, r):
        if "_stairs" in b.get(x, y, z):
            continue
        b.set(x, y, z, "air" if any("_stairs" in b.get(x, y - k, z) for k in (1, 2, 3)) else spec)


def hatch(b, at, r, top):
    """A ladder from the room of an open tower to its deck."""
    x, z = at[0], at[1] - r + 1
    for y in range(WALK + 1, top + 1):
        b.set(x, y, z, "ladder[facing=south]")
    b.set(x, top + 1, z, "spruce_trapdoor[facing=north,half=top,open=false]")


def doorway(b, at, r, to, y):
    """A passage through the wall of a round tower, from its room at floor y towards `to`."""
    length = math.dist(at, to)
    ux, uz = (to[0] - at[0]) / length, (to[1] - at[1]) / length
    for x, z in disc(*at, r + 2):
        along, off = (x - at[0]) * ux + (z - at[1]) * uz, abs((z - at[1]) * ux - (x - at[0]) * uz)
        if along > r - 1.5 and off <= 0.75:
            for k in (1, 2, 3):
                if not (k == 3 and along > r + 0.9):
                    b.set(x, y + k, z, "air")
            if b.get(x, y, z) == AIR or "wool" in b.get(x, y, z):
                b.set(x, y, z, FLAGS)


def slit(b, x, y, z, facing, height=2):
    elements.window(b, x, y, z, facing, height=height, glass="air")


def lancet(b, x, y, z, facing, height=3, glass="glass_pane"):
    """A tall narrow window, deep in the wall, with a sill and a hood."""
    dx, dz = SIDES[facing]
    elements.window(b, x, y, z, facing, height=height, glass=glass, sill="stone_brick")
    b.set(x, y + height - 1, z, f"stone_brick_stairs[facing={facing},half=top]")
    b.set(x + dx, y + height, z + dz, f"stone_brick_stairs[facing={BACK[facing]},half=top]")


def banner(b, x, y, z, facing):
    b.set(x, y, z, f"red_wall_banner[facing={facing}]")


def flag(b, x, y, z, height=6):
    """A pole with a red swallow-tailed flag in the wind."""
    b.fill(x, y, z, x, y + height, z, "spruce_fence")
    for i in range(1, 7):
        for k in (0, 1, 2) if i < 6 else (0, 2):
            b.set(x + i, y + height - k - (i > 2) + (i > 4), z, "red_wool")


# --- the parts of the castle ---------------------------------------------------------------------------
def outer_walls(b, ground):
    middle = (0, 5)
    for p0, p1 in ((SW, GW), (GE, SE), (SE, EE), (WW, SW), (NW, WW)):
        curtain(b, ground, p0, p1, middle, LOW, WALK)
    curtain(b, ground, (25, -10), (25, 0), middle, HIGH, WALK2, PALE, buttress=0)
    curtain(b, ground, NW, (-8, -19), middle, HIGH, WALK2, PALE, buttress=0)

    tower(b, ground, SW, 4, LOW, 33, spire=22)
    tower(b, ground, WW, 3, LOW, 32, solid=WALK - 1)
    tower(b, ground, SE, 5, LOW, 33)
    tower(b, ground, NW, 4, LOW, 39, spire=24, solid=WALK - 1, spec=PALE)
    tower(b, ground, EE, 4, LOW, 38, spire=20, solid=WALK - 1, spec=PALE)
    for (cx, cz), r, walks in ((SW, 4, (GW, WW)), (WW, 3, (SW, NW)), (SE, 5, (GE, EE)), (NW, 4, (WW,)), (EE, 4, (SE,))):
        if (cx, cz) in (SW, SE):                             # these two have stairs from the ward
            elements.spiral_stairs(b, cx, cz, LOW + 1, WALK, r - 1, "stone_brick", core="stone_bricks", arrive="east")
            side = "east" if (cx, cz) == SW else "west"
            dx = SIDES[side][0]
            for y in range(LOW + 1, LOW + 3):                # a doorway through the plinth too
                b.set(cx + dx * (r + 1), y, cz, "air")
            b.set(cx + dx * (r + 1), LOW, cz, FLAGS)
            elements.door(b, cx + dx * r, LOW + 1, cz, side, wood="dark_oak")
        storey(b, cx, cz, r - 1, WALK)
        for to in walks:
            doorway(b, (cx, cz), r, to, WALK)
    storey(b, *EE, 3, WALK2)                                 # an upper room here, for the walk to the keep
    for y in range(WALK + 1, WALK2 + 1):
        b.set(EE[0] - 3, y, EE[1], "ladder[facing=east]")
    doorway(b, EE, 4, (25, -8), WALK2)
    hatch(b, WW, 3, 32)
    hatch(b, SE, 5, 33)
    for x, y, z, f in ((-31, 22, 17, "west"), (-27, 24, 21, "south"), (-31, 30, 17, "west"), (-27, 30, 21, "south"), (-30, 30, 14, "west"),
                       (-32, 29, -4, "west"), (23, 24, 20, "east"), (18, 23, 25, "south"), (18, 30, 25, "south"), (23, 30, 20, "east"),
                       (-18, 30, -18, "west"), (-14, 35, -14, "south"), (-18, 36, -18, "west"), (-14, 30, -22, "north"), (-14, 36, -22, "north"),
                       (30, 29, 2, "east"), (26, 29, 6, "south"), (30, 35, 2, "east"), (26, 35, 6, "south"), (26, 35, -2, "north")):
        if b.get(x, y, z) != AIR and b.get(x, y + 1, z) != AIR:
            slit(b, x, y, z, f)


def gatehouse(b, ground):
    for at in (GW, GE):
        tower(b, ground, at, 3, LOW, 33)
    x0, x1 = GATE - 2, GATE + 2
    for x in range(x0, x1 + 1):
        for z in range(24, 30):
            footing(b, ground, x, z, LOW)
    b.fill(x0, LOW + 1, 24, x1, 36, 29, OUTER)
    b.fill(x0, 32, 30, x1, 36, 30, OUTER)                    # the storey over the gate stands out on corbels
    roofs.pitched(b, x0, 24, x1, 30, 37, ROOF, ridge="z", pitch="steep", trim="polished_blackstone_brick", gable_fill=OUTER)
    b.fill(GATE - 1, LOW, 23, GATE + 1, LOW, 30, COBBLE)
    b.fill(GATE - 1, LOW + 1, 23, GATE + 1, LOW + 4, 30, "air")
    for z in range(24, 30):                                  # the vault
        b.set(GATE, LOW + 5, z, "air")
        for x, f in ((GATE - 1, "west"), (GATE + 1, "east")):
            b.set(x, LOW + 5, z, f"stone_brick_stairs[facing={f},half=top]")
    b.fill(GATE - 1, LOW + 4, 28, GATE + 1, LOW + 4, 28, "iron_bars")      # the portcullis, raised
    b.set(GATE, LOW + 5, 28, "iron_bars")
    b.set(GATE, LOW + 5, 26, "lantern[hanging=true]")
    b.fill(GATE - 1, WALK, 25, GATE + 1, WALK, 28, BOARDS)                 # the winch room
    b.fill(GATE - 1, WALK + 1, 25, GATE + 1, WALK + 4, 28, "air")
    for (cx, cz), stairs in ((GW, False), (GE, True)):
        if stairs:
            elements.spiral_stairs(b, cx, cz, LOW + 1, WALK, 2, "stone_brick", core="stone_bricks", arrive="west")
        for y in (LOW + 1, LOW + 2):
            b.set(cx, y, cz - 4, "air")
        b.set(cx, LOW, cz - 4, FLAGS)
        elements.door(b, cx, LOW + 1, cz - 3, "north", wood="dark_oak")
        storey(b, cx, cz, 2, WALK)
        doorway(b, (cx, cz), 3, (GATE, 27), WALK)
        doorway(b, (cx, cz), 3, SW if cx < GATE else SE, WALK)
        for dx in (-2, 2):
            slit(b, cx + dx, 29, cz + 2, "south")
        slit(b, cx, 21, cz + 3, "south")
        hatch(b, (cx, cz), 3, 33)
    for x in (GATE - 1, GATE + 1):
        slit(b, x, 29, 29, "south")
    for x in range(x0, x1 + 1):
        b.set(x, 31, 30, "stone_brick_stairs[facing=north,half=top]")
    b.fill(GATE - 1, WALK + 5, 25, GATE + 1, WALK + 5, 29, BOARDS)         # and its loft
    b.fill(GATE - 1, WALK + 6, 25, GATE + 1, 36, 29, "air")
    for x in (GATE - 1, GATE + 1):
        lancet(b, x, 33, 30, "south", 2)
    lancet(b, GATE, 35, 24, "north", 1)
    b.set(GATE, WALK + 5, 25, "spruce_trapdoor[facing=north,half=top,open=false]")
    for y in range(WALK + 1, WALK + 5):
        b.set(GATE, y, 25, "ladder[facing=south]")
    banner(b, GATE, 28, 30, "south")
    b.set(GATE, LOW + 6, 30, "chiseled_stone_bricks")        # the keystone, and a jamb on each side
    for x in (x0, x1):
        b.fill(x, LOW + 1, 30, x, LOW + 4, 30, BASE)
        b.set(x, LOW + 5, 30, "stone_brick_stairs[facing=north,half=bottom]")
    for x in (GW[0], GE[0]):                                 # long red cloths on the drum towers
        b.set(x, 29, 31, "stone_brick_stairs[facing=north,half=bottom]")
        b.fill(x, 25, 31, x, 28, 31, "red_wool")


def bridge(b, ground):
    """From the spur over the ravine: a stone arch, a pier, then the drawbridge."""
    x0, x1 = GATE - 2, GATE + 2
    for z in range(35, 45):
        for x in range(x0, x1 + 1):
            rise = {37: 5, 38: 3, 39: 2, 40: 2, 41: 3, 42: 5}.get(z)      # the underside of the arch, below the deck
            low = LOW - rise + 1 if rise else min(ground[(x, z)], LOW) - 1
            b.fill(x, min(low, LOW), z, x, LOW, z, BASE if z < 37 or z > 42 else OUTER)
        b.fill(GATE - 1, LOW, z, GATE + 1, LOW, z, COBBLE)
        for x in (x0, x1):
            b.set(x, LOW + 1, z, "stone_bricks" if z in (35, 44) else "stone_brick_wall")
    for z in (35, 36):                                       # cutwaters on the pier
        for x in (x0 - 1, x1 + 1):
            b.fill(x, min(ground[(x, z)], LOW) - 1, z, x, LOW - 3, z, BASE)
            b.set(x, LOW - 2, z, f"stone_brick_stairs[facing={'east' if x < GATE else 'west'},half=bottom]")
    for x in (x0, x1):
        for z in (35, 44):
            b.set(x, LOW + 2, z, "stone_brick_wall")
            b.set(x, LOW + 3, z, "lantern[hanging=false]")
    b.fill(GATE - 1, LOW, 30, GATE + 1, LOW, 34, "spruce_planks")
    for x in (x0, x1):                                       # its frame, and the arms that lift it by two chains
        b.fill(x, LOW, 30, x, LOW, 34, "dark_oak_log[axis=z]")
        b.fill(x, LOW + 7, 30, x, LOW + 7, 34, "dark_oak_log[axis=z]")
        b.fill(x, LOW + 1, 34, x, LOW + 6, 34, "iron_chain[axis=y]")


def terrace(b, ground):
    """The upper ward stands 7 blocks higher, behind a wall with a turret and a small gate."""
    west, step, gate = -11, -5, 4                            # its west edge, the first step, the inner gate
    for x in range(west, 23):
        for z in range(-14, 4):
            edge = z in (1, 2) or x in (west, west + 1) and z < 3
            if not edge:
                continue
            b.fill(x, LOW - 1, z, x, HIGH - 1, z, OUTER)
            b.set(x, HIGH, z, FLAGS)
            if z == 2 or x == west:
                k = x if z == 2 else z
                b.set(x, HIGH + 1, z, CREST)
                if k % 3:
                    b.set(x, HIGH + 2, z, CREST)
    for k in range(7):                                       # the great stair
        x = step + k
        for z in (3, 4, 5):
            b.fill(x, LOW, z, x, LOW + k, z, BASE)
            b.set(x, LOW + 1 + k, z, "stone_brick_stairs[facing=east,half=bottom]")
        b.set(x, LOW + 1 + k, 6, BASE)
        b.fill(x, LOW, 6, x, LOW + k, 6, BASE)
        b.set(x, LOW + 2 + k, 6, "stone_brick_wall")
    b.fill(gate - 2, LOW, 3, gate + 2, HIGH - 1, 6, BASE)
    b.fill(gate - 2, HIGH, 3, gate + 2, HIGH, 6, FLAGS)
    for x in range(gate - 2, gate + 3):
        b.set(x, HIGH + 1, 6, "stone_brick_wall")
    for z in (3, 4, 5):
        b.set(gate + 2, HIGH + 1, z, "stone_brick_wall")
    b.fill(gate - 2, HIGH + 1, 1, gate + 2, HIGH + 6, 2, PALE)             # the inner gate
    b.fill(gate - 1, HIGH + 1, 1, gate + 1, HIGH + 3, 2, "air")
    for z in (1, 2):
        b.set(gate, HIGH + 4, z, "air")
        for x, f in ((gate - 1, "west"), (gate + 1, "east")):
            b.set(x, HIGH + 4, z, f"stone_brick_stairs[facing={f},half=top]")
    roofs.pitched(b, gate - 2, 1, gate + 2, 2, HIGH + 7, "deepslate_tile", ridge="x", pitch="classic", gable_fill=PALE)
    b.set(gate, HIGH + 4, 1, "lantern[hanging=true]")
    for x in (gate - 2, gate + 2):
        banner(b, x, HIGH + 5, 3, "south")
    turret(b, west, 2, 2, 24, 32, 13, corbel=5)


def turret(b, x, z, r, foot, top, height, corbel=4):
    """A small round turret carried by a corbelled cone."""
    for k in range(corbel):
        shapes.cylinder(b, x, z, foot - 1 - k, foot - 1 - k, max(0, r + 0.4 - (r + 0.6) * (k + 1) / corbel), PALE)
    shapes.cylinder(b, x, z, foot, top, r, PALE)
    elements.machicolation_ring(b, x, z, r, top + 1, PALE, battlement=False)
    shapes.cylinder(b, x, z, top + 1, top + 3, r, PALE)
    roofs.spire(b, x, z, top + 4, r + 1, SLATE, height=height, overhang=0.3, flare=0.2, tip="lightning_rod")
    shapes.cylinder(b, x, z, top + 4, top + 7, 1, SLATE)
    for f, (dx, dz) in SIDES.items():
        if b.get(x + dx * (r + 1), top - 2, z + dz * (r + 1)) == AIR:
            slit(b, x + dx * r, top - 2, z + dz * r, f)


HX0, HX1, HZ0, HZ1 = -8, 11, -23, -13                        # the great hall
KX0, KX1, KZ0, KZ1 = 12, 26, -25, -11                        # the keep


def great_hall(b, ground):
    eaves = HIGH + 10
    for x in range(HX0, HX1 + 1):
        for z in range(HZ0, HZ1 + 1):
            footing(b, ground, x, z, HIGH)
    b.fill(HX0, HIGH + 1, HZ0, HX1, eaves - 1, HZ1, PALE)
    b.fill(HX0 + 2, HIGH + 1, HZ0 + 2, HX1, eaves + 14, HZ1 - 2, "air")
    b.fill(HX0 + 2, HIGH, HZ0 + 2, HX1, HIGH, HZ1 - 2, FLAGS)
    roofs.pitched(b, HX0, HZ0, HX1, HZ1, eaves, ROOF, ridge="x", pitch="steep", trim="polished_blackstone_brick", gable_fill=PALE)
    for x in range(HX0, HX1 + 1, 4):                         # buttresses that step back
        for z, out, f in ((HZ0, -1, "south"), (HZ1, 1, "north")):
            if z == HZ1 and x == 0:
                continue
            footing(b, ground, x, z + out, HIGH + 1)
            footing(b, ground, x, z + 2 * out, HIGH + 1)
            b.fill(x, HIGH + 1, z + out, x, eaves - 2, z + out, PALE)
            b.set(x, eaves - 1, z + out, f"stone_brick_stairs[facing={f},half=bottom]")
            b.fill(x, HIGH + 1, z + 2 * out, x, HIGH + 4, z + 2 * out, PALE)
            b.set(x, HIGH + 5, z + 2 * out, f"stone_brick_stairs[facing={f},half=bottom]")
    for x in range(HX0 + 2, HX1, 4):                         # a tall window in every bay
        lancet(b, x, HIGH + 3, HZ0, "north", 5)
        if x != -2:
            lancet(b, x, HIGH + 3, HZ1, "south", 5)
    mid = (HZ0 + HZ1) // 2
    for x in (4, 8):
        roofs.dormer(b, x, eaves + 2, HZ1, "south", ROOF[1], PALE, trim=ROOF[0])
    b.fill(1, eaves + 9, mid - 1, 3, eaves + 13, mid + 1, PALE)             # a slender lantern turret on the ridge
    for f, (dx, dz) in SIDES.items():
        slit(b, 2 + dx, eaves + 12, mid + dz, f)
    roofs.spire(b, 2, mid, eaves + 14, 2, SLATE, height=10, overhang=0.4, tip="lightning_rod")
    for z, y, h in ((mid, HIGH + 5, 6), (mid - 2, HIGH + 5, 5), (mid + 2, HIGH + 5, 5), (mid, eaves + 5, 2)):
        lancet(b, HX0, y, z, "west", h)
    for x in range(HX0 + 4, HX1, 4):                         # open timber roof
        elements.beam(b, (x, eaves, HZ0 + 2), (x, eaves, HZ1 - 2), "dark_oak")
        for z, f in ((HZ0 + 2, "north"), (HZ1 - 2, "south")):
            b.set(x, eaves - 1, z, f"dark_oak_stairs[facing={f},half=top]")
        elements.beam(b, (x, eaves + 1, mid), (x, eaves + 9, mid), "dark_oak")
        elements.beam(b, (x, eaves + 5, mid - 2), (x, eaves + 5, mid + 2), "dark_oak")
        for z in (mid - 2, mid + 2):
            b.set(x, eaves - 1, z, "iron_chain[axis=y]")
            b.set(x, eaves - 2, z, "iron_chain[axis=y]")
            b.set(x, eaves - 3, z, "lantern[hanging=true]")
    # the porch
    b.fill(-4, HIGH, -12, 0, HIGH, -10, FLAGS)
    for x in (-4, 0):
        b.fill(x, HIGH + 1, -11, x, HIGH + 4, -11, PALE)
        b.set(x, HIGH + 1, -10, "stone_brick_stairs[facing=north,half=bottom]")
        b.fill(x, HIGH + 1, -12, x, HIGH + 4, -12, PALE)
    b.fill(-3, HIGH + 1, -12, -1, HIGH + 4, -11, "air")
    b.fill(-4, HIGH + 5, -12, 0, HIGH + 5, -11, PALE)
    roofs.pitched(b, -4, -12, 0, -11, HIGH + 6, ROOF, ridge="z", pitch="steep", trim="polished_blackstone_brick", gable_fill=PALE)
    for x, f in ((-3, "west"), (-1, "east")):
        for z in (-12, -11):
            b.set(x, HIGH + 4, z, f"stone_brick_stairs[facing={f},half=top]")
    b.set(-2, HIGH + 4, -11, "lantern[hanging=true]")
    b.fill(-2, HIGH + 1, HZ1, -2, HIGH + 2, HZ1, "air")
    b.fill(-2, HIGH + 1, HZ1 - 1, -2, HIGH + 2, HZ1 - 1, "air")
    elements.door(b, -2, HIGH + 1, HZ1, "south", wood="dark_oak")
    for x in (6, 7):                                         # the stack of the great fireplace
        b.fill(x, HIGH + 1, HZ0 - 1, x, eaves + 13, HZ0 - 1, PALE)
        footing(b, ground, x, HZ0 - 1, HIGH)
        b.set(x, eaves + 14, HZ0 - 1, "campfire[facing=north,lit=true,signal_fire=true,waterlogged=false]")
        for z, f in ((HZ0 - 2, "north"), (HZ0, "south")):
            b.set(x, eaves + 14, z, f"spruce_trapdoor[facing={f},half=bottom,open=true]")
    for x, f in ((5, "west"), (8, "east")):
        b.set(x, eaves + 14, HZ0 - 1, f"spruce_trapdoor[facing={f},half=bottom,open=true]")


def keep(b, ground):
    for x in range(KX0 - 1, KX1 + 2):
        for z in range(KZ0 - 1, KZ1 + 2):
            footing(b, ground, x, z, HIGH + (2 if KX0 <= x <= KX1 and KZ0 <= z <= KZ1 else 0))
    b.fill(KX0, HIGH + 1, KZ0, KX1, 49, KZ1, PALE)
    for x in range(KX0 - 1, KX1 + 2):
        for z in range(KZ0 - 1, KZ1 + 2):
            ox, oz = x < KX0 or x > KX1, z < KZ0 or z > KZ1
            if ox or oz:
                f = ("east" if x < KX0 else "west") if ox else ("south" if z < KZ0 else "north")
                b.set(x, HIGH + 1, z, BASE)                  # the battered foot
                b.set(x, HIGH + 2, z, f"stone_brick_stairs[facing={f},half=bottom]")
                cx, cz = min(x - KX0, KX1 - x) < 3, min(z - KZ0, KZ1 - z) < 3
                if cx and cz:                                # clasping buttresses at the corners
                    b.fill(x, HIGH + 2, z, x, 44, z, PALE)
                    b.set(x, 45, z, f"stone_brick_stairs[facing={f},half=bottom]")
                else:                                        # string courses at two of the floors
                    for y in (31, 43):
                        b.set(x, y, z, f"stone_brick_stairs[facing={f},half=top]")
    levels = (HIGH, 31, 37, 43, 49)
    for y, up in zip(levels, levels[1:] + (54,)):
        b.fill(KX0 + 2, y, KZ0 + 2, KX1 - 2, y, KZ1 - 2, FLAGS if y == HIGH else BOARDS)
        b.fill(KX0 + 2, y + 1, KZ0 + 2, KX1 - 2, up - 1, KZ1 - 2, "air")
    elements.machicolation(b, KX0, KZ0, KX1, KZ1, 50, PALE, battlement=False)
    roofs.spire(b, (KX0 + KX1) // 2, (KZ0 + KZ1) // 2, 53, 8, SLATE, height=18, overhang=0.6, square=True, tip="lightning_rod")
    for y in levels[1:4]:
        for k in (16, 22):
            if y < 40:
                lancet(b, k, y + 2, KZ0, "north")
            if k == 22:
                lancet(b, k, y + 2, KZ1, "south")
        for k in (-21, -15):
            lancet(b, KX1, y + 2, k, "east")
        if y > 40:
            for k in (-21, -15):
                lancet(b, KX0, y + 2, k, "west")
    slit(b, 18, HIGH + 4, KZ0, "north")
    slit(b, KX1, HIGH + 4, -18, "east")
    for x, z in ((KX0, KZ0), (KX1, KZ0), (KX1, KZ1)):
        turret(b, x, z, 2, 46, 55, 14)

    # An oriel over the cliff, for the lord's study.
    for k, out in ((0, 2), (1, 1)):
        for z in range(-20, -15):
            for x in range(KX1 + 1, KX1 + 1 + out):
                b.set(x, 37 - k, z, "stone_brick_stairs[facing=west,half=top]" if x == KX1 + out else PALE)
    b.fill(KX1 + 1, 38, -20, KX1 + 2, 41, -16, PALE)
    b.fill(KX1 - 1, 38, -19, KX1 + 1, 41, -17, "air")
    b.fill(KX1 - 1, 37, -19, KX1 + 1, 37, -17, BOARDS)
    b.fill(KX1 + 2, 39, -19, KX1 + 2, 40, -17, "glass_pane")
    for z in (-20, -16):
        b.fill(KX1 + 1, 39, z, KX1 + 1, 40, z, "glass_pane")
    for k in range(3):
        for z in range(-21 + k, -14 - k):
            for x in range(KX1 + 1, KX1 + 4 - k):
                edge = x == KX1 + 3 - k or z in (-21 + k, -15 - k)
                f = "west" if x == KX1 + 3 - k else "south" if z == -21 + k else "north"
                b.set(x, 42 + k, z, f"deepslate_tile_stairs[facing={f},half=bottom]" if edge else "deepslate_tiles")

    # A timber gallery hangs on the north face, outside the lord's chamber.
    b.fill(16, 43, KZ0 - 3, 22, 43, KZ0 - 1, "dark_oak_planks")
    for x in (16, 19, 22):
        b.set(x, 42, KZ0 - 2, "dark_oak_stairs[facing=south,half=top]")
        b.set(x, 42, KZ0 - 1, "dark_oak_planks")
        b.set(x, 41, KZ0 - 1, "dark_oak_stairs[facing=south,half=top]")
    b.fill(16, 44, KZ0 - 3, 22, 46, KZ0 - 1, PLASTER)
    b.fill(17, 44, KZ0 - 2, 21, 46, KZ0 - 1, "air")
    for x in (16, 19, 22):
        elements.beam(b, (x, 43, KZ0 - 3), (x, 46, KZ0 - 3), "dark_oak")
    elements.beam(b, (16, 47, KZ0 - 3), (22, 47, KZ0 - 3), "dark_oak")
    for x in (16, 22):
        b.set(x, 45, KZ0 - 2, "glass_pane")
        b.fill(x, 47, KZ0 - 2, x, 47, KZ0 - 1, PLASTER)
        b.set(x, 48, KZ0 - 1, PLASTER)
    for x in (17, 18, 20, 21):
        b.set(x, 45, KZ0 - 3, "glass_pane")
    for k in range(4):
        for x in range(15, 24):
            b.set(x, 46 + k, KZ0 - 4 + k, f"{'dark_oak' if x in (15, 23) else 'spruce'}_stairs[facing=south,half=bottom]")
    b.fill(19, 44, KZ0, 19, 45, KZ0 + 1, "air")
    b.set(19, 43, KZ0, BOARDS)
    b.set(19, 43, KZ0 + 1, BOARDS)

    # The stair turret serves every floor, then climbs to a lookout above all roofs.
    tx, tz, last = 15, -9, 56
    for x, z in disc(tx, tz, 4):
        footing(b, ground, x, z, HIGH + (1 if z > KZ1 else 0))
    for x, z in rim(tx, tz, 4):
        if z > KZ1:
            b.set(x, HIGH + 2, z, f"stone_brick_stairs[facing={towards(x - tx, z - tz)},half=bottom]")
    shapes.cylinder(b, tx, tz, HIGH + 1, 60, 3, PALE, hollow=True)
    shapes.cylinder(b, tx, tz, HIGH + 1, 63, 2, "air")
    shapes.cylinder(b, tx, tz, HIGH, HIGH, 2, FLAGS)
    elements.spiral_stairs(b, tx, tz, HIGH + 1, last, 2, "stone_brick", core=FLAGS, arrive="north", landings=levels[1:])
    storey(b, tx, tz, 2, last, FLAGS)
    elements.machicolation_ring(b, tx, tz, 3, 61, PALE, battlement=False)
    roofs.spire(b, tx, tz, 64, 4, SLATE, height=19, overhang=0.5, flare=0.2, tip="lightning_rod")
    for y in levels:                                         # a way into each storey
        b.fill(tx, y + 1, -12, tx, y + 2, -12, "air")
        b.set(tx, y, -12, FLAGS)
        if y < 49:
            elements.door(b, tx, y + 1, -12, "south", wood="spruce")
    for y in (HIGH + 1, HIGH + 2):
        b.set(tx, y, -5, "air")
        b.set(21, y, -10, "air")
        b.fill(21, y, -12, 21, y, -11, "air")
        b.fill(12, y, -18, 13, y, -18, "air")
    b.set(tx, HIGH, -5, FLAGS)
    elements.door(b, tx, HIGH + 1, -6, "south", wood="dark_oak")
    elements.door(b, 21, HIGH + 1, -12, "south", wood="dark_oak")
    elements.door(b, 12, HIGH + 1, -18, "west", wood="dark_oak")
    b.set(21, HIGH + 3, -11, "stone_brick_stairs[facing=north,half=top]")
    for y, (dx, dz, f) in zip((33, 39, 46, 52), ((0, 3, "south"), (-3, 0, "west"), (3, 0, "east"), (0, 3, "south"))):
        slit(b, tx + dx, y, tz + dz, f)
    for f, (dx, dz) in SIDES.items():                        # the lookout
        slit(b, tx + 3 * dx, last + 2, tz + 3 * dz, f)


def lodge(b, ground):
    """Kitchen and workshop below, two rooms above, against the west wall."""
    low = plans.Plan((-24, -4, -17, 10))
    high = low.grown(east=1)
    plans.base(b, low, LOW - 2, LOW, COBBLE)
    bays = plans.storey(b, low, LOW + 1, LOW + 5, None, COBBLE)
    plans.floor(b, low, LOW, BOARDS)
    east = [bay for bay in bays if bay.facing == "east"]
    for i, bay in enumerate(east):
        if i == 1:
            plans.door(b, bay, wood="dark_oak", step=None)
        else:
            plans.window(b, bay, LOW + 2, wood="dark_oak")
    upper = plans.storey(b, high, LOW + 6, LOW + 10, "dark_oak", PLASTER)
    for x, z in high.ring | high.inner:
        b.set(x, LOW + 6, z, "dark_oak_planks")
    plans.floor(b, high, LOW + 6, BOARDS)
    plans.brackets(b, low, high, LOW + 5, "dark_oak")
    for i, bay in enumerate(upper):
        plans.window(b, bay._replace(y0=LOW + 7), LOW + 8, wood="dark_oak", shutters=bay.facing != "west", flowers=bay.facing == "east" and i % 2 == 0)
    x0, z0, x1, z1 = high.rects[0]
    roofs.pitched(b, x0, z0, x1, z1, LOW + 11, "spruce", ridge="z", pitch="steep", trim="dark_oak", gable_fill=PLASTER, gable_frame="dark_oak")
    roofs.dormer(b, x1, LOW + 12, 3, "east", "spruce", PLASTER, trim="dark_oak")
    elements.chimney(b, -21, 7, spec=Material([("bricks", 3), ("mud_bricks", 1)], seed=2), smoke=True)
    y = LOW + 1
    b.fill(-22, y, 4, -19, y + 3, 4, "stripped_spruce_wood[axis=y]")
    elements.door(b, -20, y, 4, "north", wood="spruce")
    steps = interiors.staircase(b, -22, y, -2, "south", 6)
    b.fill(-22, y + 6, 4, -18, y + 8, 4, "stripped_spruce_wood[axis=y]")
    elements.door(b, -19, y + 6, 4, "north", wood="spruce")
    interiors.furnish(b, -22, -2, -19, 3, y, "workshop", keep=steps, hearth=None, seed=1)
    interiors.furnish(b, -22, 5, -19, 8, y, "kitchen", seed=2)
    interiors.furnish(b, -22, -2, -18, 3, y + 6, "living", keep=steps, hearth=None, accent="green", seed=3)
    interiors.furnish(b, -22, 5, -18, 8, y + 6, "bedroom", hearth=None, accent="blue", seed=4)


def stables(b, ground):
    """An open shed against the terrace: three stalls under a lean-to."""
    x0, x1 = 8, 20
    b.fill(x0, LOW, 3, x1, LOW, 7, Material([("coarse_dirt", 2), ("rooted_dirt", 1), ("dirt_path", 1)], seed=8))
    for x in range(x0, x1 + 1):
        for k, z in enumerate(range(8, 2, -1)):
            b.set(x, LOW + 4 + k // 2, z, f"spruce_slab[type={'top' if k % 2 else 'bottom'}]")
    for x in range(x0, x1 + 1, 4):
        elements.beam(b, (x, LOW + 1, 7), (x, LOW + 3, 7), "dark_oak")
        b.set(x, LOW + 4, 7, "dark_oak_log[axis=x]")
        for z in range(3, 7):
            b.set(x, LOW + 1, z, "spruce_planks")
            b.set(x, LOW + 2, z, "spruce_fence")
    elements.beam(b, (x0, LOW + 4, 7), (x1, LOW + 4, 7), "dark_oak")
    for x in range(x0 + 1, x1):
        if (x - x0) % 4:
            b.set(x, LOW + 1, 7, "spruce_fence_gate[facing=south,open=false]" if (x - x0) % 4 == 2 else "spruce_fence")
    for i, x in enumerate(range(x0 + 1, x1, 4)):
        b.set(x, LOW + 1, 3, "hay_block[axis=x]")
        b.set(x + 2, LOW + 1, 3, "water_cauldron[level=3]")
        if i % 2:
            b.set(x, LOW + 2, 3, "hay_block[axis=z]")
        b.set(x + 1, LOW + 4, 7, "dark_oak_log[axis=x]")
        b.set(x + 1, LOW + 3, 7, "lantern[hanging=true]")


def furnish(b):
    # the great hall: two long tables, a runner, the high table on its dais, a fire
    y = HIGH + 1
    for x in range(-3, HX1 + 1):
        b.set(x, y, -18, "red_carpet")
    for x in range(1, 10):
        for z, bench, f in ((-20, -21, "north"), (-16, -15, "south")):
            if z == -20 and 4 < x:                           # open before the fire
                continue
            b.set(x, y, z, "dark_oak_planks" if x in (1, 4, 9) else "spruce_slab[type=top]")
            b.set(x, y, bench, f"dark_oak_stairs[facing={f},half=bottom]")
            if x % 3 == 0:
                b.set(x, y + 1, z, "candle[candles=3,lit=true]")
    b.fill(-6, y, -21, -5, y, -15, "spruce_planks")          # the dais under the great window
    for z in range(-21, -14):
        b.set(-4, y, z, "spruce_stairs[facing=west,half=bottom]")
        if z in (-20, -19, -17, -16):
            b.set(-5, y + 1, z, "spruce_slab[type=top]" if z in (-19, -17) else "dark_oak_planks")
    for z in (-19, -18, -17):
        b.set(-6, y + 1, z, "dark_oak_stairs[facing=west,half=bottom]")
    for z in (-20, -16):
        b.set(-5, y + 2, z, "candle[candles=3,lit=true]")
    b.fill(6, y, -22, 7, y + 1, -22, "air")                  # the hearth, under its stack
    b.fill(6, y - 1, -22, 7, y - 1, -22, "netherrack")
    b.fill(6, y, -22, 7, y, -22, "campfire[facing=south,lit=true,signal_fire=false,waterlogged=false]")
    for x in (5, 8):
        b.fill(x, y + (x == 8), -21, x, y + 2, -21, "stone_bricks")
    b.fill(5, y + 3, -21, 8, y + 3, -21, "stone_brick_slab[type=bottom]")
    for z in (-21, -15):
        for x in (0, 8):
            banner(b, x, y + 5, z, "north" if z == -15 else "south")
    # the keep, floor by floor
    a0, a1, c0, c1 = KX0 + 2, KX1 - 2, KZ0 + 2, KZ1 - 2
    ways = {(15, -13), (15, -14), (16, -13), (21, -13), (21, -14), (14, -18), (15, -18)}
    b.fill(19, HIGH + 1, c0, 19, 30, c1, "stripped_spruce_wood[axis=y]")
    elements.door(b, 19, HIGH + 1, -15, "west", wood="spruce")
    interiors.furnish(b, a0, c0, 18, c1, HIGH + 1, "kitchen", hearth="stone_brick", keep=ways, seed=11)
    interiors.furnish(b, 20, c0, a1, c1, HIGH + 1, "storage", keep=ways, seed=12)
    interiors.furnish(b, a0, c0, a1, c1, 32, "tavern", wood="dark_oak", hearth="stone_brick", keep=ways, seed=13)
    interiors.furnish(b, a0, c0, a1, c1, 38, "library", wood="dark_oak", keep=ways | {(x, z) for x in (23, 24) for z in range(-19, -16)}, seed=14)
    interiors.furnish(b, a0, c0, a1, c1, 44, "bedroom", wood="dark_oak", keep=ways | {(19, c0), (19, c0 + 1)}, seed=15)
    interiors.furnish(b, a0, c0, a1, c1, 50, "storage", keep=ways, seed=16)
    for x, z, n in ((18, -19, 7), (22, -20, 5), (21, -15, 4)):
        props.crates(b, x, 50, z, n, seed=x)
    for x, z in ((15, -21), (16, -21), (15, -20)):
        b.set(x, 50, z, "hay_block[axis=x]")
    # guards' things in the towers
    for x, z, what in ((-9 - 2, 29, "barrel[facing=up]"), (GATE - 1, 26, "grindstone[face=floor,facing=east]"), (-29, 18, "chest[facing=east]"),
                       (20, 17, "barrel[facing=up]"), (-30, -5, "barrel[facing=up]"), (-16, -19, "chest[facing=east]"), (28, 3, "barrel[facing=up]")):
        if b.get(x, WALK + 1, z) == AIR and b.get(x, WALK, z) != AIR:
            b.set(x, WALK + 1, z, what)


def outdoors(b, ground):
    walls = {(x, z) for x, z in ground if outside((x, z), LOWER) < 6}
    # the road, with half steps where it climbs
    nature.trail(b, ROAD, ground, 4, mix=("dirt_path", "gravel", "coarse_dirt", "rooted_dirt"), stones="cobblestone", seed=2)
    way = set()
    for x, z in ground:
        d, t = on_road((x, z))
        if d < 5:
            way.add((x, z))
        if d > 1.8 + 0.8 * (hash01(x, 0, z, 3) - 0.5):
            continue
        y = ground[(x, z)]
        higher = any(ground.get((x + i, z + k), y) == y + 1 and on_road((x + i, z + k))[0] < 2.3 for i, k in SIDES.values())
        if higher and b.get(x, y + 1, z) in (AIR, "minecraft:short_grass", "minecraft:fern"):
            b.set(x, y + 1, z, "mud_brick_slab[type=bottom]")
    # ways inside the walls
    nature.trail(b, [(GATE, 22), (-8, 14), (-8, 5)], ground, 4, stones="cobblestone", seed=3)
    nature.trail(b, [(-8, 14), (-13, 6), (-15, 2)], ground, 2, seed=4)
    nature.trail(b, [(-8, 15), (3, 12), (14, 9)], ground, 3, seed=5)
    nature.trail(b, [(2, 12), (9, 17), (12, 20)], ground, 2, seed=6)
    nature.path(b, [(4, 0), (1, -5), (-2, -9)], 3, Material([("gravel", 2), ("cobblestone", 2), ("andesite", 1)], seed=9), ground=ground)
    nature.path(b, [(2, -4), (8, -3), (15, -4), (21, -8)], 2, Material([("gravel", 2), ("cobblestone", 2), ("andesite", 1)], seed=9), ground=ground)
    props.well(b, 4, LOW + 1, 16, seed=1)
    props.cart(b, 12, LOW + 1, 12, "west", load="hay", seed=2)
    props.crates(b, -14, LOW + 1, 11, 5, seed=3)
    props.woodpile(b, -15, LOW + 1, 8, "east", length=3, seed=4)
    for x, z, f in ((-11, 19, "east"), (9, 11, "west")):
        props.lamp_post(b, x, LOW + 1, z, facing=f)
    nature.tree(b, 7, HIGH + 1, -7, "oak", height=11, seed=8)
    props.bench(b, 4, HIGH + 1, -7, "west", length=2)
    props.flower_bed(b, 2, -11, 3, -11, HIGH, back="north", seed=6)
    props.flower_bed(b, 6, -11, 7, -11, HIGH, back="north", seed=7)
    props.flower_bed(b, -7, -11, -6, -11, HIGH, back="north", seed=8)
    props.lamp_post(b, 19, HIGH + 1, -5, facing="west")
    # along the road
    for x, z, f in ((-23, 55, "south"), (8, 55, "south"), (19, 58, "west"), (-11, 51, "east")):
        if (x, z) in ground:
            props.lamp_post(b, x, ground[(x, z)] + 1, z, facing=f)
    props.cart(b, -30, ground[(-30, 54)] + 1, 54, "west", load="barrels", seed=5)
    # the country around
    nature.pond(b, 28, 46, 7, ground, depth=3, seed=4)
    nature.tree(b, 37, ground[(37, 49)] + 1, 49, "willow", size="medium", seed=5)
    for x, z, s in ((-24, 38, 2.6), (34, 30, 2.2), (-44, -12, 2.2), (38, 12, 2.4), (10, -40, 2.0)):
        nature.boulders(b, x, z, ground, s, 4, seed=int(x + z), palette=strata)
    pond = {(x, z) for x, z in ground if math.hypot(x - 28, z - 46) < 10}
    open_ = walls | way | pond | {(x, z) for x, z in ground if z - x > 56 and z > 4} | {(x, z) for x, z in ground if abs(x - GATE) < 12 and z > 28}
    nature.woods(b, ground, ("spruce", "oak", "birch"), 0.5, ("small", "small", "medium", "medium"), keep=open_, seed=7)
    road = {c for c in way if on_road(c)[0] < 2.5}
    steep = {c for c in ground if outside(c, LOWER) < 24}
    nature.undergrowth(b, ground, 0.1, flowers=(), seed=8, keep=road | (set(ground) - steep))
    nature.undergrowth(b, ground, 0.14, seed=9, keep=road | steep)


def make_castle_on_hill():
    b = Build("castle_on_hill")
    ground = nature.terrain(b, X0, Z0, X1, Z1, 0, 4, heightmap=hill)
    nature.rock_slopes(b, ground, rock=strata, seed=3)
    outer_walls(b, ground)
    terrace(b, ground)
    gatehouse(b, ground)
    bridge(b, ground)
    great_hall(b, ground)
    keep(b, ground)
    lodge(b, ground)
    stables(b, ground)
    furnish(b)
    flag(b, SE[0], 35, SE[1], 8)
    paint.weather(b, PALE, ["calcite", "calcite", "white_concrete", "smooth_stone", "andesite", "stone_bricks"], reach=5, seed=1)
    paint.weather(b, OUTER, ["calcite", "white_concrete", "smooth_stone", "andesite", "stone", "stone_bricks"], reach=6, strength=1.1, seed=2)
    paint.weather(b, CREST, ["smooth_stone", "andesite", "stone", "stone_bricks"], seed=4)
    paint.weather(b, BASE, ["andesite", "stone", "stone_bricks", "cobblestone", "tuff_bricks"], seed=3)
    outdoors(b, ground)
    light.brighten(b)
    physics.mend(b)
    return b


if __name__ == "__main__":
    run(make_castle_on_hill, "castle_on_hill")
