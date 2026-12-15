"""Request (vague): "A small fishermen's village."

Direct mode, no recipe: a cove on a northern coast, seen from the sea (the south-west). Choices:
  * whitewashed cottages under slate roofs climb the slope behind a stone quay; work buildings are of tarred or bare
    wood under shingles, so that one can tell at a glance where people live and where they work;
  * every family has its colour: the door and shutters of its house, its net hut on the beach and its boat
    share the same paint (red, teal, yellow);
  * one highest point, the lighthouse on the headland; a breakwater with a small beacon closes the harbour;
  * what the village lives on is everywhere: jetties, smacks and rowing boats, nets, lobster pots, fish racks, a
    smokehouse, a fish market, a boathouse on piles and an inn."""
import math

from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, plans, props, roofs, shapes
from mcbuild.families import family
from mcbuild.noise import fbm2, hash01, value_noise3 as vn

X0, Z0, X1, Z1 = 0, 0, 87, 78
BED, QUAY = -4, 2                                     # sea bed of the harbour, top layer of the quay; the sea is at y = 0
AIR = "minecraft:air"
WHITE, LIME, GRANITE = "white_wool", "yellow_wool", "light_gray_wool"      # placeholders, painted once everything is cut
RED, TEAL, YELLOW = "mangrove", "warped", "bamboo"    # the three families
SLATE, SHINGLE = "deepslate_tile", "spruce"

RUBBLE = Material([("cobblestone", 4), ("andesite", 2), ("stone", 2), ("stone_bricks", 1)], scale=2.5, seed=2)
WET = Material([("cobblestone", 3), ("stone_bricks", 3), ("andesite", 2)], scale=2.5, seed=3,
               gradient=(-3, 2, [("mossy_cobblestone", 3), ("mossy_stone_bricks", 2), ("cobblestone", 1)]))
PAVING = Material([("stone_bricks", 3), ("cobblestone", 2), ("andesite", 3), ("gravel", 1)], scale=2.5, seed=4)
BOARDS = Material([("spruce_planks", 4), ("stripped_spruce_wood[axis=y]", 1)], scale=2.0, seed=5)
DECK = Material([("spruce_planks", 5), ("stripped_spruce_wood[axis=x]", 1), ("oak_planks", 0.4)], scale=1.5, seed=6)
TAR = Material([("dark_oak_planks", 5), ("stripped_dark_oak_wood[axis=y]", 1)], scale=2.0, seed=7)
BRICK = Material([("bricks", 4), ("mud_bricks", 1)], seed=8)
STEP = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


# --- the land -------------------------------------------------------------------------------------
def curve(pts, step=0.4):
    """Catmull-Rom samples through (x, z, y) points: the same line as nature.trail draws."""
    p, out = [pts[0], *pts, pts[-1]], []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        n = max(2, int(math.dist(b[:2], c[:2]) / step))
        for i in range(n):
            t = i / n
            x, z = (0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                           + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1))
            out.append((x, z, b[2] + (c[2] - b[2]) * t))
    return out + [pts[-1]]


# (x, z, height) of the ways, then their width
STREET = [(46, 33, 2), (46, 31, 2), (46, 27, 6), (46, 21, 6)]                                     # steps between the inn and cottage C
LANE = [(46, 22, 6), (42, 17, 7), (34, 17, 8), (28, 18, 7.6), (25, 23, 6), (25, 29, 4), (23, 37, 2), (20, 42, 1)]
TO_CAPTAIN = [(35, 17, 8), (36, 12, 10)]
TO_RED = [(25, 23, 6), (21, 24, 7), (19, 22, 7)]
TERRACE = [(46, 27, 6), (54, 27, 6), (62, 27, 6), (69, 28, 7), (74, 33, 8), (77, 41, 9)]
TO_MOLE = [(75, 50, 9), (73, 54, 7), (71, 58, 4), (70, 60, 2)]
TO_SMOKE = [(75, 36, 8), (79, 38, 9), (83, 37, 9)]
TO_HUTS = [(23, 37, 2), (15, 36, 3), (9, 36, 3)]
WAYS = [(STREET, 3), (LANE, 3), (TO_CAPTAIN, 2), (TO_RED, 2), (TERRACE, 3), (TO_MOLE, 2), (TO_SMOKE, 2), (TO_HUTS, 2)]
LINES = [(curve(pts), width) for pts, width in WAYS]

# level ground: (x0, z0, x1, z1), its height, how far the slope around it is eased
PADS = [((79, 28, 87, 41), 9, 5), ((7, 10, 25, 26), 7, 5), ((20, 2, 43, 13), 10, 5), ((42, 11, 46, 15), 9, 3), ((48, 14, 64, 29), 6, 6), ((63, 14, 79, 28), 7, 11),
        ((6, 29, 23, 34), 3, 3), ((72, 42, 84, 54), 9, 4)]
SHORE = [(0, 53), (8, 50), (16, 47), (25, 45), (26, 44), (66, 44), (69, 50), (72, 58), (80, 64), (87, 61)]


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def shore(x):
    for (a, p), (c, q) in zip(SHORE, SHORE[1:]):
        if x <= c:
            line = p + (q - p) * (x - a) / (c - a)
            return line if 25 <= x <= 66 else line + 3 * (vn(x, 0, 0, 6, 11) - 0.5)
    return SHORE[-1][1]


def height(x, z):
    d = shore(x) - z
    if d <= 0:
        low = -0.4 + 0.42 * d if x < 24 or x > 66 else BED
        h = max(BED, low)
    else:
        h = 1 + 0.12 * min(d, 9) + 0.29 * max(0, min(d, 41) - 9) + 2.4 * (fbm2(x, z, 22, seed=5) - 0.5) * min(1, d / 14)
    e = 1 - math.hypot((x - 80) / 13, (z - 45) / 19) + 0.16 * (vn(x, 0, z, 7, 12) - 0.5)               # the headland
    if e > 0:
        h = max(h, BED + (9.3 - BED) * smooth(e / 0.2))
    for (xa, za, xb, zb), y, ease in PADS:
        away = math.hypot(max(xa - x, 0, x - xb), max(za - z, 0, z - zb))
        if away < ease:
            h = y + (h - y) * smooth(away / ease)
    for line, width in LINES:
        px, pz, py = min(line, key=lambda q: (q[0] - x) ** 2 + (q[1] - z) ** 2)
        away = math.hypot(px - x, pz - z) - width / 2 - 0.3
        if away < 2.5:
            h = py + (h - py) * smooth(away / 2.5)
    if 26 <= x <= 66 and 30 <= z <= 44 and not (44 < x < 48 and z == 30):
        h = QUAY
    return int(round(h))


def surface(x, y, z):
    v = vn(x, y, z, 4, 21)
    if y < 0:                                         # sand in the shallows, gravel below
        return "sand" if y + 2.6 + 3 * (vn(x, 0, z, 11, 27) - 0.5) > 0 else "gravel"
    if y <= 1 or y == 2 and z > 36 + 4 * v:
        return "gravel" if v > 0.68 else "sand"
    return "coarse_dirt" if y == 2 and v > 0.6 else "grass_block"


def rock(x, y, z):
    """Dry stone walls in the village, strata on the cliffs, dark and weedy at the foot."""
    if x < 68 and z < 46:
        return RUBBLE(x, y, z)
    if y <= 1:
        return ("cobbled_deepslate", "mossy_cobblestone", "tuff", "andesite")[int(vn(x, y, z, 3, 22) * 3.99)]
    bands = ("andesite", "stone", "stone", "andesite", "tuff", "stone")
    return bands[int(y + 6 * vn(x, 0, z, 13, 23) + 1.2 * vn(x, y, z, 3, 24)) // 2 % len(bands)]


def land(b):
    ground = nature.terrain(b, X0, Z0, X1, Z1, -7, 0, heightmap=height, depth=2, surface=surface,
                            under=lambda x, y, z: "gravel" if y < 1 else "dirt")
    nature.rock_slopes(b, ground, rock)
    for (x, z), y in ground.items():
        for yy in range(y + 1, 1):
            b.set(x, yy, z, "water")
        if y < -1 and hash01(x, 1, z, 25) < 0.35 * (vn(x, 0, z, 6, 26) > 0.6):
            b.set(x, y + 1, z, "seagrass")
    return ground


def steps(b, ground, cells):
    """A stair wherever a way climbs one block."""
    for x, z in cells:
        y = ground.get((x, z))
        if y is None or b.get(x, y + 1, z) != AIR and "grass" not in b.get(x, y + 1, z) and "button" not in b.get(x, y + 1, z) \
                and "fern" not in b.get(x, y + 1, z) and "mossy_cobblestone_slab" not in b.get(x, y + 1, z):
            continue
        up = [f for f, (dx, dz) in STEP.items() if (x + dx, z + dz) in cells and ground.get((x + dx, z + dz)) == y + 1]
        if up:
            b.set(x, y, z, "cobblestone")
            b.set(x, y + 1, z, f"cobblestone_stairs[facing={up[0]},half=bottom]")


def ways(b, ground):
    for (pts, width), (line, _) in zip(WAYS, LINES):
        stone = pts in (STREET, TO_MOLE)
        flat = [(x, z) for x, z, _ in pts]
        if not stone:
            nature.trail(b, flat, ground, width, mix=("dirt_path", "dirt_path", "coarse_dirt", "gravel"), seed=len(pts))
        cells = {(x, z) for x, z in ground if min((q[0] - x) ** 2 + (q[1] - z) ** 2 for q in line) <= (width / 2 + 0.2) ** 2
                 and not (26 <= x <= 66 and 31 <= z <= 44)}
        if stone:
            for x, z in cells:
                b.blocks[(x, ground[(x, z)], z)] = PAVING(x, 0, z).replace("gravel", "andesite")
        steps(b, ground, cells)


# --- the harbour ------------------------------------------------------------------------------------
def quay(b):
    for x in range(26, 67):
        for z in range(30, 45):
            edge = z == 44 or x in (26, 66) and z > 35
            for y in range(BED, QUAY):
                if edge or b.get(x, y, z) == "minecraft:water":
                    b.blocks[(x, y, z)] = WET(x, y, z)
            b.blocks[(x, QUAY, z)] = "minecraft:polished_andesite" if edge else PAVING(x, QUAY, z)
    for x in (28, 33, 41, 45, 54):                    # bollards
        b.set(x, QUAY + 1, 44, "polished_blackstone_wall")
    for i in range(4):                                # steps down to the water, beside the second jetty
        y = QUAY - i
        for yy in range(y + 1, QUAY + 1):
            b.set(46 + i, yy, 44, "water" if yy <= 0 else "air")
        b.set(46 + i, y, 44, f"stone_brick_stairs[facing=west,half=bottom,waterlogged={'true' if y <= 0 else 'false'}]")


def pile(b, x, z, top):
    y = top
    while y >= BED - 1 and (y > 0 or b.get(x, y, z) in (AIR, "minecraft:water") or "seagrass" in b.get(x, y, z)):
        b.set(x, y, z, "spruce_log[axis=y]")
        y -= 1


def jetty(b, x0, z0, x1, z1, ends=()):
    """Planks one step below the quay, on piles that stick out beside the deck."""
    b.fill(x0, 1, z0, x1, 1, z1, DECK)
    for x in range(x0, x1 + 1):
        if z0 == 45:
            b.set(x, 2, 45, "spruce_stairs[facing=north,half=bottom]")
    for z in range(z0 + 2, z1 + 1, 4):
        for x in (x0 - 1, x1 + 1):
            pile(b, x, z, 2)
            if hash01(x, 0, z, 31) < 0.4:
                b.set(x, 3, z, "lantern[hanging=false]")


def harbour(b, ground):
    jetty(b, 35, 45, 37, 61)
    b.fill(33, 1, 59, 39, 1, 61, DECK)
    for x in (33, 39):
        pile(b, x, 62, 2)
    b.set(34, 2, 61, "barrel[facing=up]")
    b.set(38, 2, 61, "barrel[facing=up]")
    b.set(38, 3, 61, "lantern[hanging=false]")
    jetty(b, 51, 45, 52, 54)

    # the derrick that empties the boats
    b.fill(45, 3, 42, 45, 8, 42, "spruce_log[axis=y]")
    b.fill(45, 9, 41, 45, 9, 47, "stripped_spruce_log[axis=z]")
    b.set(45, 8, 43, "spruce_stairs[facing=north,half=top]")
    b.set(45, 9, 40, "spruce_stairs[facing=south,half=top]")
    b.fill(45, 6, 47, 45, 8, 47, "iron_chain[axis=y]")
    b.set(45, 5, 47, "barrel[facing=up]")

    # the breakwater: masonry walk, parapet and boulders on the side of the open sea, a beacon at its head
    line = curve([(70, 59, 2), (64, 65, 2), (55, 69, 2), (45, 69, 2)])
    for x in range(40, 74):
        for z in range(54, 77):
            i = min(range(len(line)), key=lambda k: (line[k][0] - x) ** 2 + (line[k][1] - z) ** 2)
            away, sea = math.hypot(line[i][0] - x, line[i][1] - z), z > line[i][1] or x > line[i][0] + 1
            if away <= 2.6:
                if ground[(x, z)] >= 3:
                    continue
                for y in range(BED, 2):
                    b.blocks[(x, y, z)] = WET(x, y, z)
                b.blocks[(x, 2, z)] = PAVING(x, 2, z).replace("gravel", "andesite")
                for y in range(3, 6):
                    b.set(x, y, z, "air")
                if away > 1.6 and sea:
                    b.blocks[(x, 3, z)] = WET(x, 3, z)
                    b.set(x, 4, z, "cobblestone_slab[type=bottom]")
                ground[(x, z)] = 2
            elif away <= 5.2 and sea and ground[(x, z)] < 2:
                top = round(1.6 - 1.1 * (away - 2.6) + 2.2 * (vn(x, 0, z, 2.2, 32) - 0.5))
                for y in range(ground[(x, z)], top + 1):
                    b.blocks[(x, y, z)] = "minecraft:" + ("andesite", "stone", "cobblestone", "tuff")[int(vn(x, y, z, 2, 33) * 3.99)]
                ground[(x, z)] = max(top, ground[(x, z)])
    shapes.cylinder(b, 45, 69, BED, 2, 3.2, WET)
    shapes.cylinder(b, 45, 69, 3, 3, 2.2, "stone_bricks")
    shapes.cylinder(b, 45, 69, 4, 8, 1.3, WHITE)
    shapes.cylinder(b, 45, 69, 6, 6, 1.3, "red_concrete")
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            b.set(45 + dx, 9, 69 + dz, "stone_brick_slab[type=bottom]" if dx or dz else "stone_bricks")
    b.set(45, 10, 69, "glowstone")
    for dx, dz in STEP.values():
        b.set(45 + dx, 10, 69 + dz, "iron_bars")
    roofs.cone_roof(b, 45, 69, 11, 1, "red_concrete", overhang=0, tip="lightning_rod")


# --- boats: bow to the east, the water at y = 0 --------------------------------------------------------------
def smack(colour, sail, raised=True):
    """A one-masted fishing boat, 13 long and 5 wide."""
    f, b = family(colour), Build("smack")
    for x, w in enumerate((1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 0)):
        for z in range(-w, w + 1):
            edge = abs(z) == w or x in (0, 12)
            if 0 < x < 11 and abs(z) < w:
                b.set(x, -1, z, "dark_oak_planks")
            b.set(x, 0, z, "dark_oak_planks" if edge else "spruce_planks")
            b.set(x, 1, z, f.planks if edge else "air")
    for z, inward in ((-2, "south"), (2, "north")):
        b.set(10, 1, z, f"{f.stairs}[facing=west,half=top]")
        b.set(0, 1, z, f"{f.stairs}[facing=east,half=top]")
    for x in (10, 11):
        for z in (-1, 1):
            b.set(x, 2, z, f"{f.slab}[type=bottom]")
    for z in (-1, 0, 1):
        b.set(0, 2, z, f"{f.slab}[type=bottom]")
    b.set(12, 2, 0, f"{f.stairs}[facing=west,half=top]")
    b.fill(13, 2, 0, 14, 2, 0, "spruce_fence")
    b.set(11, 1, 0, f"{f.slab}[type=top]")
    b.fill(2, 1, -1, 3, 1, 1, "spruce_planks")        # the cuddy
    b.fill(2, 2, -1, 3, 2, 1, "spruce_slab[type=bottom]")
    b.set(4, 1, 0, "spruce_trapdoor[facing=east,half=bottom,open=true]")
    for x, z, s in ((5, 1, "barrel[facing=up]"), (8, -1, "barrel[facing=up]"), (6, -1, "cobweb"), (9, 1, "cobweb"), (9, 0, "lantern[hanging=false]")):
        b.set(x, 1, z, s)
    b.fill(7, 1, 0, 7, 4, 0, "stripped_spruce_log[axis=y]")
    b.fill(7, 5, 0, 7, 12, 0, "spruce_fence")
    b.fill(1, 4, 0, 6, 4, 0, "spruce_fence")
    if raised:
        for x in range(1, 7):
            b.fill(x, 5, 0, x, int(8 + (6 - x) * 0.6), 0, sail)
        for x in range(9, 13):
            b.fill(x, 3 + (x < 12), 0, x, 4 + (12 - x) * 2, 0, sail)
    else:
        b.fill(2, 5, 0, 6, 5, 0, sail)
    return b


def rowboat(colour, gear=True):
    """6 long and 3 wide, low in the water, with its thwart and something left aboard."""
    f, b = family(colour), Build("rowboat")
    for x in range(1, 5):
        b.set(x, 0, 0, "spruce_stairs[facing=south,half=top]")
        b.set(x, 0, 2, "spruce_stairs[facing=north,half=top]")
        b.set(x, 0, 1, "spruce_slab[type=bottom]")
        b.set(x, 1, 1, "air")
        for z in (0, 2):
            b.set(x, 1, z, f"{f.slab}[type=bottom]")
    b.set(0, 0, 1, "spruce_stairs[facing=east,half=top]")
    b.set(5, 0, 1, "spruce_stairs[facing=west,half=top]")
    b.set(0, 1, 1, f"{f.slab}[type=bottom]")
    b.set(5, 1, 1, f"{f.stairs}[facing=west,half=top]")
    b.set(2, 0, 1, "spruce_slab[type=top]")
    if gear:
        b.set(4, 0, 1, "barrel[facing=up]")
        b.set(1, 0, 1, "spruce_planks")
        b.set(1, 1, 1, "cobweb")
    return b


def upturned(b, x, y, z, colour):
    """A rowing boat keel up on the beach, 6 long, for the tar brush."""
    f = family(colour)
    for i in range(1, 5):
        b.set(x + i, y, z, f"{f.stairs}[facing=south,half=bottom]")
        b.set(x + i, y, z + 1, "spruce_planks")
        b.set(x + i, y, z + 2, f"{f.stairs}[facing=north,half=bottom]")
        b.set(x + i, y + 1, z + 1, "spruce_slab[type=bottom]")
    b.set(x, y, z + 1, f"{f.stairs}[facing=east,half=bottom]")
    b.set(x + 5, y, z + 1, f"{f.stairs}[facing=west,half=bottom]")


def moor(b, boat, x, z, turns=0, y=0):
    """(x, z): the north-west corner of the boat once turned (0: bow east, 1: south, 2: west, 3: north)."""
    part = boat.rotated(turns) if turns else boat
    (mx, _, mz), _ = part.bounds()
    b.paste(part, x - mx, y, z - mz)


# --- houses ------------------------------------------------------------------------------------------
def quoins(b, x0, z0, x1, z1, y0, y1):
    """Dressed corner stones, long and short in turn."""
    for x, sx in ((x0, 1), (x1, -1)):
        for z, sz in ((z0, 1), (z1, -1)):
            for y in range(y0, y1 + 1):
                for cell in ((x, z), (x + sx, z) if y % 2 else (x, z + sz)):
                    if b.get(cell[0], y, cell[1]).startswith("minecraft:" + WHITE):
                        b.set(cell[0], y, cell[1], GRANITE)


def window(b, x, y, z, facing, colour, width=1, shutters=True, flowers=False):
    elements.window(b, x, y, z, facing, width=width, sill=colour, shutters=colour if shutters else None)
    if flowers:
        elements.flower_box(b, x, y, z, facing, width=width, wood=colour)


def cottage(b, x0, z0, x1, z1, floor, colour, storeys=1, ridge="x", dormers=(), chimneys=(), rooms=("living",), accent="red", seed=0):
    """Whitewashed walls two blocks thick, deep windows, a slate roof with stone verges and a room under it. The door
    looks south. `floor`: the layer of the floorboards, one above the ground."""
    plan, top = plans.Plan((x0, z0, x1, z1)), floor + 4 * storeys
    mid_x, mid_z = (x0 + x1) // 2, (z0 + z1) // 2
    plans.base(b, plan, floor - 5, floor, RUBBLE)
    plans.floor(b, plan, floor, "spruce_planks")
    for s in range(storeys):
        plans.storey(b, plan, floor + 1 + 4 * s, floor + 4 + 4 * s, None, WHITE)
        plans.floor(b, plan, floor + 4 + 4 * s, "spruce_planks")
    quoins(b, x0, z0, x1, z1, floor + 1, top)
    roofs.pitched(b, x0, z0, x1, z1, top + 1, SLATE, ridge=ridge, trim="stone_brick", gable_fill=WHITE)

    wide = x1 - x0 >= 10
    side = (x0 + 2, x1 - 3) if wide else (x0 + 2, x1 - 2)
    for s in range(storeys):
        y = floor + 2 + 4 * s
        for x in side:
            window(b, x, y, z1, "south", colour, 2 if wide else 1, flowers=s == storeys - 1 and x == side[seed % 2])
            window(b, x, y, z0, "north", colour, 1, shutters=False)
        if s:
            window(b, mid_x, y, z1, "south", colour, 1, shutters=False)
        for x, facing in ((x0, "west"), (x1, "east")):
            window(b, x, y, mid_z, facing, colour, 1, shutters=s == 0)
    plans.door(b, plans.Bay("south", mid_x, z1 - 1, 1, floor + 1, floor + 3, 1), wood=colour, step="stone_brick")
    for i in (-1, 0, 1):                              # a stone hood over the door
        b.set(mid_x + i, floor + 4, z1 + 1, "stone_brick_slab[type=bottom]" if i == 0 or storeys > 1 else "stone_brick_stairs[facing=north,half=top]")
    for at, facing in (((x0, mid_z), "west"), ((x1, mid_z), "east")) if ridge == "x" else (((mid_x, z0), "north"), ((mid_x, z1), "south")):
        window(b, at[0], top + 2, at[1], facing, colour, 1, shutters=facing == "south")
    for x in dormers:
        roofs.dormer(b, x, top + 2, z1, "south", SLATE, WHITE)
    for i, (x, z) in enumerate(chimneys):
        elements.chimney(b, x, z, spec=BRICK, smoke=i == 0)

    keep = []
    for s in range(storeys):                          # one flight above the other, alternately
        if ridge == "z":
            keep.append(interiors.staircase(b, x0 + 2, floor + 1, z0 + 3, "south", 4))
        elif s % 2 == 0:
            keep.append(interiors.staircase(b, x0 + 3, floor + 1 + 4 * s, z0 + 2, "east", 4))
        else:
            keep.append(interiors.staircase(b, x1 - 3, floor + 1 + 4 * s, z1 - 2, "west", 4))
    for s in range(storeys + 1):
        busy = set().union(*keep[max(0, s - 1):s + 1])
        room = rooms[min(s, len(rooms) - 1)]
        attic = s == storeys
        ends = (1, 0) if ridge == "x" else (0, 1)
        xa, za = (x0 + 2 - attic * ends[0], z0 + 2 - attic * ends[1])
        xb, zb = (x1 - 2 + attic * ends[0], z1 - 2 + attic * ends[1])
        interiors.furnish(b, xa, za, xb, zb, floor + 1 + 4 * s, room, accent=accent, keep=busy, seed=seed + s,
                          hearth="stone_brick" if s == 0 else None)


def lean_to(b, x0, z0, x1, z1, floor, wall, door_wood):
    """A shed against the east wall of a house: its roof falls towards the east."""
    b.fill(x0, floor - 5, z0, x1, floor, z1, RUBBLE)
    for x in range(x0, x1 + 1):
        top = floor + 3 + (x1 - x)
        for z in range(z0, z1 + 1):
            shell = x == x1 or z in (z0, z1)
            for y in range(floor + 1, top + 1):
                b.set(x, y, z, wall if shell else "air")
    for i, x in enumerate(range(x1 + 1, x0 - 1, -1)):
        for z in range(z0 - 1, z1 + 2):
            b.set(x, floor + 3 + i, z, f"{SHINGLE if z0 - 1 < z < z1 + 1 else 'dark_oak'}_stairs[facing=west,half=bottom]")
    x = (x0 + x1) // 2
    elements.door(b, x, floor + 1, z1, "south", wood=door_wood, step="cobblestone")
    elements.window(b, x1, floor + 2, (z0 + z1) // 2, "east", height=1, sill="spruce", recess=0)
    b.set(x1 - 1, floor + 1, z0 + 1, "barrel[facing=up]")
    b.set(x1 - 1, floor + 2, z0 + 1, "lantern[hanging=false]")
    b.set(x0, floor + 1, z0 + 1, "chest[facing=south]")


def red_house(b):
    """The largest household: an L, its gable towards the beach."""
    x0, z0, x1, z1, floor = 9, 12, 23, 25, 8
    main, wing = (x0, z0, x1, z0 + 8), (x0, z0, x0 + 8, z1)
    plan = plans.Plan(main, wing)
    plans.base(b, plan, floor - 5, floor, RUBBLE)
    plans.floor(b, plan, floor, "spruce_planks")
    plans.storey(b, plan, floor + 1, floor + 4, None, WHITE)
    plans.floor(b, plan, floor + 4, "spruce_planks")
    quoins(b, x0, z0, x1, z0 + 8, floor + 1, floor + 4)
    quoins(b, x0, z0, x0 + 8, z1, floor + 1, floor + 4)
    plans.roof(b, [main + ("x",), wing + ("z",)], floor + 5, SLATE, trim="stone_brick", gable_fill=WHITE)
    for x, z, facing, width in ((x0 + 4, z1, "south", 2), (x1 - 3, z0 + 8, "south", 1), (x0, z0 + 4, "west", 1), (x0, z1 - 4, "west", 2),
                                (x0 + 4, z0, "north", 1), (x1 - 4, z0, "north", 1), (x1, z0 + 4, "east", 1)):
        window(b, x, floor + 2, z, facing, RED, width, flowers=facing == "south")
    window(b, x0 + 4, floor + 6, z1, "south", RED, 1)
    window(b, x1, floor + 6, z0 + 4, "east", RED, 1, shutters=False)
    roofs.dormer(b, x1 - 4, floor + 6, z0 + 8, "south", SLATE, WHITE)
    roofs.dormer(b, x0, floor + 6, z1 - 3, "west", SLATE, WHITE)
    plans.door(b, plans.Bay("south", x0 + 10, z0 + 7, 1, floor + 1, floor + 3, 1), wood=RED, step="stone_brick")
    elements.chimney(b, x1 - 1, z0 + 4, spec=BRICK, smoke=True)
    elements.chimney(b, x0 + 4, z0 + 5, spec=BRICK)
    b.fill(x0 + 2, floor + 1, z0 + 7, x0 + 6, floor + 3, z0 + 7, "stripped_spruce_wood[axis=y]")
    elements.door(b, x0 + 5, floor + 1, z0 + 7, "north", wood="spruce")
    up = interiors.staircase(b, x0 + 5, floor + 1, z0 + 2, "east", 4)
    interiors.furnish(b, x0 + 2, z0 + 2, x1 - 2, z0 + 6, floor + 1, "living", hearth="stone_brick", keep=up, seed=3)
    interiors.furnish(b, x0 + 2, z0 + 8, x0 + 6, z1 - 2, floor + 1, "kitchen", hearth="brick", seed=4)
    interiors.furnish(b, x0 + 9, z0 + 2, x1 - 1, z0 + 6, floor + 5, "bedroom", hearth=None, keep=up, seed=5)
    interiors.furnish(b, x0 + 2, z0 + 6, x0 + 6, z1 - 1, floor + 5, "bedroom", accent="orange", hearth=None, keep=up, seed=6)


def inn(b):
    """The only house in timber and stone: the gable over the quay, the terrace in the angle of its wings."""
    main, wing = (28, 21, 44, 29), (36, 21, 44, 36)
    low = plans.Plan(main, wing)
    high = low.grown(south=1)
    plans.base(b, low, -1, 3, RUBBLE)
    stone = Material([("stone_bricks", 3), ("cobblestone", 3), ("andesite", 2), ("stone", 2)], scale=2.5, seed=9,
                     gradient=(3, 6, [("cobblestone", 3), ("mossy_cobblestone", 1)]))
    plans.storey(b, low, 4, 7, None, stone)
    plans.floor(b, low, 3, "spruce_planks")
    plans.storey(b, high, 8, 12, "dark_oak", LIME)
    for x, z in high.ring | high.inner:
        b.set(x, 8, z, "dark_oak_planks")
    plans.floor(b, high, 8, "spruce_planks")
    plans.brackets(b, low, high, 7, "dark_oak")
    top = plans.roof(b, [main + ("x",), (36, 21, 44, 37, "z")], 13, SLATE, trim="dark_oak", gable_fill=LIME, gable_frame="dark_oak")

    plans.door(b, plans.Bay("south", 32, 28, 1, 4, 6, 1), wood="dark_oak")
    for x, z, facing, width in ((30, 29, "south", 1), (34, 29, "south", 1), (36, 33, "west", 2), (39, 36, "south", 1), (41, 36, "south", 1),
                                (44, 25, "east", 1), (44, 32, "east", 2)):
        elements.window(b, x, 5, z, facing, width=width, sill="dark_oak")
    for x, z, facing, width, shut, pots in ((31, 28, "south", 2, True, True), (39, 36, "south", 1, False, True), (41, 36, "south", 1, False, True),
                                            (37, 33, "west", 2, True, False), (43, 25, "east", 2, True, False), (43, 33, "east", 2, True, False),
                                            (29, 25, "west", 2, True, False), (32, 22, "north", 2, True, False), (40, 22, "north", 2, True, False)):
        elements.window(b, x, 10, z, facing, width=width, sill="spruce", shutters="spruce" if shut else None, recess=0)
        if pots:
            elements.flower_box(b, x, 10, z, facing, width=width)
    for x, z, facing in ((40, 37, "south"), (28, 25, "west")):
        elements.window(b, x, 14, z, facing, height=2, recess=0)
    elements.chimney(b, 30, 27, None, top + 1, BRICK, smoke=True)
    elements.chimney(b, 42, 31, None, top + 1, BRICK)
    b.fill(44, 10, 38, 44, 10, 39, "dark_oak_fence")      # the sign over the quay
    b.set(44, 10, 38, "dark_oak_log[axis=z]")
    b.set(44, 9, 39, "lantern[hanging=true]")

    up = interiors.staircase(b, 36, 4, 23, "west", 5)
    b.fill(38, 4, 28, 42, 6, 28, "stripped_spruce_wood[axis=y]")
    elements.door(b, 39, 4, 28, "north", wood="spruce")
    interiors.furnish(b, 37, 23, 42, 27, 4, "tavern", hearth="brick", keep=up, seed=3)
    interiors.furnish(b, 30, 24, 36, 27, 4, "dining", hearth=None, keep=up, seed=4)
    interiors.furnish(b, 38, 29, 42, 34, 4, "kitchen", hearth="brick", seed=5)
    b.fill(39, 9, 23, 39, 11, 35, "stripped_spruce_wood[axis=y]")
    b.fill(40, 9, 29, 42, 11, 29, "stripped_spruce_wood[axis=y]")
    for z in (26, 32):
        elements.door(b, 39, 9, z, "west", wood="spruce")
    interiors.furnish(b, 40, 23, 42, 28, 9, "bedroom", accent="red", hearth=None, seed=6)
    interiors.furnish(b, 40, 30, 42, 35, 9, "bedroom", accent="blue", hearth=None, seed=7)
    interiors.furnish(b, 30, 23, 37, 27, 9, "library", hearth=None, keep=up, seed=8)

    for x, z in ((30, 33), (33, 35)):                     # tables outside: a barrel and two stools
        b.set(x, 3, z, "barrel[facing=up]")
        b.set(x, 4, z, "candle[candles=2,lit=true]" if x == 30 else "potted_oxeye_daisy")
        b.set(x - 1, 3, z, "spruce_stairs[facing=west,half=bottom]")
        b.set(x + 1, 3, z, "spruce_stairs[facing=east,half=bottom]")


def net_hut(b, x, z, floor, storeys, colour, seed):
    """Tarred, tall and narrow, because the beach is taxed by the foot: a floor for each kind of gear, a ladder, a
    loading door on every floor."""
    top = floor + 4 * storeys
    b.fill(x, floor - 4, z, x + 4, floor, z + 4, RUBBLE)
    b.fill(x + 1, floor, z + 1, x + 3, floor, z + 3, "spruce_planks")
    b.walls(x, floor + 1, z, x + 4, top, z + 4, TAR)
    b.fill(x + 1, floor + 1, z + 1, x + 3, top, z + 3, "air")
    for cx in (x, x + 4):
        for cz in (z, z + 4):
            b.fill(cx, floor + 1, cz, cx, top, cz, "dark_oak_log[axis=y]")
    for s in range(1, storeys):
        b.fill(x + 1, floor + 4 * s, z + 1, x + 3, floor + 4 * s, z + 3, "spruce_planks")
        for side in (-1, 5):                              # a string course
            b.fill(x + 1, floor + 4 * s, z + 4 if side > 0 else z, x + 3, floor + 4 * s, z + 4 if side > 0 else z, "dark_oak_log[axis=x]")
    roofs.pitched(b, x, z, x + 4, z + 4, top + 1, SHINGLE, ridge="z", trim="dark_oak", gable_fill=TAR)
    b.fill(x + 2, floor + 1, z + 1, x + 2, top - 1, z + 1, "ladder[facing=south]")
    elements.door(b, x + 2, floor + 1, z + 4, "south", wood=colour, step="cobblestone")
    leaf = family(colour).trapdoor
    for s in range(1, storeys):                           # loading doors, their leaves folded back on the wall
        y = floor + 1 + 4 * s
        b.fill(x + 2, y, z + 4, x + 2, y + 1, z + 4, "spruce_trapdoor[facing=north,half=bottom,open=true]")
        for side in (1, 3):
            for k in (0, 1):
                b.set(x + side, y + k, z + 5, f"{leaf}[facing=south,half=bottom,open=true]")
    b.fill(x + 2, top + 2, z + 4, x + 2, top + 2, z + 6, "dark_oak_log[axis=z]")
    b.set(x + 2, top + 1, z + 6, "iron_chain[axis=y]")
    for s in range(storeys):
        y = floor + 1 + 4 * s
        goods = ("barrel[facing=up]", "cobweb", "chest[facing=south]", "barrel[facing=south]")
        b.set(x + 1, y, z + 3, goods[(s + seed) % 4])
        b.set(x + 3, y, z + 1 + (s + seed) % 3, "barrel[facing=up]")
        b.set(x + 3, y + 1, z + 1 + (s + seed) % 3, "lantern[hanging=false]")
        b.set(x + 1, y + 2, z + 3, "cobweb")


def fish_pole(b, x0, x1, y, z, axis="x"):
    """A pole with fish hung up to dry (the tips of dripstone do it well)."""
    for a in range(x0, x1 + 1):
        x, zz = (a, z) if axis == "x" else (z, a)
        b.set(x, y, zz, f"stripped_spruce_log[axis={axis}]")
        if x0 < a < x1 and a % 5 != 2 and b.get(x, y - 1, zz) == AIR:
            nature.icicles(b, x, y - 1, zz, 1, kind="pointed_dripstone")


def smokehouse(b):
    x0, z0, x1, z1, floor = 80, 29, 86, 35, 10
    b.fill(x0, floor - 4, z0, x1, floor, z1, RUBBLE)
    b.walls(x0, floor + 1, z0, x1, floor + 4, z1, RUBBLE)
    b.fill(x0 + 1, floor + 1, z0 + 1, x1 - 1, floor + 12, z1 - 1, "air")
    roofs.pitched(b, x0, z0, x1, z1, floor + 5, SHINGLE, ridge="z", trim="dark_oak", gable_fill=TAR)
    elements.door(b, x0 + 3, floor + 1, z1, "south", wood="dark_oak", frame="dark_oak")
    for z in (z0 + 1, z0 + 3):
        elements.chimney(b, x0 + 3, z, spec="cobblestone", smoke=True)
    for z in (z0 + 2, z0 + 4):
        fish_pole(b, x0 + 1, x1 - 1, floor + 5, z)
    for x, z in ((x0 + 2, z0 + 3), (x0 + 4, z0 + 3)):
        b.set(x, floor + 1, z, "campfire[facing=north,lit=true]")
    b.set(x0 + 1, floor + 1, z0 + 1, "barrel[facing=up]")
    b.set(x1 - 1, floor + 1, z0 + 1, "barrel[facing=up]")
    for x, facing in ((x0, "west"), (x1, "east")):
        elements.window(b, x, floor + 3, z0 + 3, facing, height=1, glass="iron_bars", sill="stone_brick", recess=0)


def drying_rack(b, x, z, length, ground):
    """Two rows of poles over forked posts, on the wind side of the beach."""
    y = max(ground[(x + i, z + k)] for i in range(length) for k in (0, 3)) + 4
    for k in (0, 3):
        for i in (0, length - 1):
            b.fill(x + i, ground[(x + i, z + k)] + 1, z + k, x + i, y - 1, z + k, "spruce_log[axis=y]")
        fish_pole(b, x, x + length - 1, y, z + k)
    for i in (0, length - 1):
        b.fill(x + i, y, z + 1, x + i, y, z + 2, "spruce_fence")
    b.fill(x, y + 1, z + 1, x, y + 1, z + 1, "air")


def market(b):
    """An open hall on the quay where the catch is sold."""
    x0, z0, x1, z1 = 51, 33, 61, 38
    for x in (x0, x0 + 5, x1):
        for z in (z0, z1):
            b.set(x, 3, z, "cobblestone")
            b.fill(x, 4, z, x, 6, z, "spruce_log[axis=y]")
            for side, facing in ((1, "west"), (-1, "east")):
                if x0 <= x + side <= x1:
                    b.set(x + side, 6, z, f"spruce_stairs[facing={facing},half=top]")
    for z in (z0, z1):
        b.fill(x0, 7, z, x1, 7, z, "stripped_spruce_log[axis=x]")
    for x in (x0, x0 + 5, x1):
        b.fill(x, 7, z0 + 1, x, 7, z1 - 1, "stripped_spruce_log[axis=z]")
    roofs.pitched(b, x0, z0, x1, z1, 8, SHINGLE, ridge="x", pitch="classic", trim="dark_oak", gable_fill=BOARDS, overhang=1)
    for x in (x0 + 2, x0 + 7):                            # slabs of ice and fish
        for i in range(3):
            b.set(x + i, 3, z0 + 1, "spruce_slab[type=top]")
            b.set(x + i, 4, z0 + 1, "dead_tube_coral_fan[waterlogged=false]" if i % 2 else "white_carpet")
            b.set(x + i, 3, z1 - 1, "barrel[facing=up]" if i != 1 else "composter")
            b.set(x + i, 4, z1 - 1, "dead_horn_coral_fan[waterlogged=false]" if i == 0 else "white_carpet" if i == 2 else "air")
    b.set(x0 + 5, 6, z0 + 2, "lantern[hanging=true]")
    b.set(x0 + 5, 6, z0 + 3, "lantern[hanging=true]")


def boathouse(b, ground):
    """On piles at the end of the quay: the boat rows in under the net loft."""
    x0, z0, x1, z1 = 56, 43, 66, 55
    for x in range(x0, x1 + 1, 5):
        for z in (z0, 47, 51, z1):
            if x == 61 and z > 45:
                continue
            pile(b, x, z, 1)
    b.fill(x0, 2, z0, x1, 2, z1, DECK)
    b.fill(x0 + 1, 3, z0 + 1, x1 - 1, 14, z1 - 1, "air")
    elements.timber_frame(b, x0, z0, x1, z1, 2, 7, "dark_oak", BOARDS, step=4)
    b.fill(59, 1, 47, 63, 2, z1, "air")                   # the dock
    b.fill(59, 3, z1, 63, 6, z1, "air")
    for x, facing in ((59, "west"), (63, "east")):
        b.set(x, 6, z1, f"dark_oak_stairs[facing={facing},half=top]")
        b.fill(x - 1 if x == 59 else x + 1, 2, z1, x - 1 if x == 59 else x + 1, 7, z1, "dark_oak_log[axis=y]")
    b.fill(x0 + 1, 7, z0 + 1, x1 - 1, 7, z1 - 1, "spruce_planks")
    roofs.pitched(b, x0, z0, x1, z1, 8, SHINGLE, ridge="z", pitch="gambrel", trim="dark_oak", gable_fill=BOARDS, gable_frame="dark_oak")
    elements.door(b, 61, 3, z0, "north", wood="spruce", frame="dark_oak")
    for z in (48, 52):
        for x, facing in ((x0, "west"), (x1, "east")):
            elements.window(b, x, 4, z if z == 48 else 53, facing, sill="spruce", recess=0)
    b.fill(60, 8, z1, 62, 10, z1, "air")                  # the loading door of the loft, its leaves, its hoist
    b.fill(59, 8, z1, 59, 10, z1, "dark_oak_log[axis=y]")
    b.fill(63, 8, z1, 63, 10, z1, "dark_oak_log[axis=y]")
    b.fill(59, 11, z1, 63, 11, z1, "dark_oak_log[axis=x]")
    b.fill(60, 8, z1, 62, 8, z1, "spruce_fence")
    b.fill(61, 13, z1 - 1, 61, 13, z1 + 2, "dark_oak_log[axis=z]")
    b.fill(61, 10, z1 + 2, 61, 12, z1 + 2, "iron_chain[axis=y]")
    b.set(61, 9, z1 + 2, "cobweb")
    up = interiors.staircase(b, 65, 3, 52, "north", 5)
    moor(b, rowboat(TEAL), 60, 48, 1)
    interiors.furnish(b, 57, 44, 65, 46, 3, "workshop", keep=up | {(61, 44), (61, 45), (64, 46), (65, 46)}, seed=2)
    interiors.furnish(b, 58, 44, 64, 54, 8, "storage", keep=up | {(61, 53), (61, 54)}, seed=3)
    for i, s in enumerate(("barrel[facing=up]", "white_wool", "terracotta", "barrel[facing=east]", "chest[facing=east]", "mangrove_roots", "white_wool")):
        b.set(58, 8, 46 + i, s)                           # spare sails, casks, pots along the slope of the roof
        if i % 3 == 1:
            b.set(58, 9, 46 + i, "spruce_slab[type=bottom]")
    for z in range(47, 51):                               # the long table where the nets are mended
        b.set(61, 8, z, "spruce_slab[type=top]")
        b.set(62, 8, z, "spruce_stairs[facing=east,half=bottom]")
        if z % 2:
            b.set(61, 9, z, "cobweb")
    b.set(61, 9, 48, "lantern[hanging=false]")


def lighthouse(b):
    """A tapering tower, a watch room at the top of the stairs, the gallery and the lamp above it."""
    cx, cz, y0, watch, top = 78, 48, 10, 29, 33             # first layer, floor of the watch room, floor of the gallery
    shapes.cylinder(b, cx, cz, 5, 9, 5.4, RUBBLE)
    for y in range(y0, top):
        t = (y - y0) / (top - y0)
        band = 16 <= y <= 20 or 26 <= y <= 30
        shapes.cylinder(b, cx, cz, y, y, 3.3 + 1.4 * (1 - t) ** 1.8, GRANITE if y < y0 + 2 else "red_wool" if band else LIME)
    well = [(x, z) for x in range(cx - 2, cx + 3) for z in range(cz - 2, cz + 3) if (x - cx) ** 2 + (z - cz) ** 2 < 8]
    for x, z in well:
        b.fill(x, y0, z, x, top - 1, z, "air")
        b.set(x, y0 - 1, z, "spruce_planks")
    elements.spiral_stairs(b, cx, cz, y0, watch, 2, "spruce", core="stripped_spruce_log[axis=y]", arrive="north")
    for dx, dz in STEP.values():                          # no gap between the newel and the steps
        b.fill(cx + dx, y0, cz + dz, cx + dx, watch - 1, cz + dz, "stripped_spruce_wood[axis=y]")
    for x, z in well:                                     # the watch room, open over the last steps
        if (x, z) != (cx, cz) and not any("stairs" in b.get(x, y, z) for y in range(watch - 3, watch + 1)):
            b.set(x, watch, z, "spruce_planks")
    b.fill(cx, watch + 1, cz, cx, top, cz, "stripped_spruce_log[axis=y]")
    # the gallery on its corbels
    for x, z in elements._ring_cells(cx, cz, 4.3):
        dx, dz = x - cx, z - cz
        face = ("west" if dx > 0 else "east") if abs(dx) >= abs(dz) else ("north" if dz > 0 else "south")
        b.set(x, top - 1, z, f"stone_brick_stairs[facing={face},half=top]")
    shapes.cylinder(b, cx, cz, top, top, 4.3, "polished_andesite")
    for x, z in elements._ring_cells(cx, cz, 4.3):
        b.set(x, top + 1, z, "iron_bars")
    b.fill(cx, watch + 1, cz + 1, cx, top, cz + 1, "ladder[facing=south]")
    # the lamp in its glass house
    for x, z in elements._ring_cells(cx, cz, 2.3):
        corner = abs(x - cx) == abs(z - cz) or abs(x - cx) + abs(z - cz) == 3
        b.fill(x, top + 1, z, x, top + 3, z, "polished_deepslate" if corner and abs(x - cx) == 2 else "glass")
        b.set(x, top + 4, z, "polished_deepslate")
    b.set(cx, top + 1, cz, "lodestone")
    b.fill(cx, top + 2, cz, cx, top + 3, cz, "ochre_froglight[axis=y]")
    b.fill(cx - 2, top + 1, cz, cx - 2, top + 2, cz, "air")          # out to the gallery
    roofs.cone_roof(b, cx, cz, top + 5, 2.3, "red_wool", overhang=0, tip="lightning_rod")

    elements.door(b, cx, y0, cz - 3, "north", wood=RED)
    b.fill(cx, y0, cz - 6, cx, y0 + 1, cz - 4, "air")
    b.set(cx, y0 + 2, cz - 4, "lantern[hanging=true]")
    for i, y in enumerate((14, 18, 23, 30)):              # deep little windows, every half turn
        for dx, dz in (((-1, 0), (1, 0)) if i % 2 else ((0, 1), (0, -1))):
            for k in range(6, 2, -1):
                b.fill(cx + dx * k, y, cz + dz * k, cx + dx * k, y + 1, cz + dz * k, "glass_pane" if k == 3 else "air")


# --- what people leave outside ---------------------------------------------------------------------------
def nets(b, x0, x1, y, z, seed=0):
    """Nets hung between posts."""
    for x in range(x0, x1 + 1):
        b.set(x, y + 2, z, "spruce_fence")
        if (x - x0) % 4 == 0 or x == x1:
            b.fill(x, y, z, x, y + 2, z, "spruce_fence")
        else:
            b.set(x, y + 1, z, "cobweb")
            if hash01(x, 0, z, seed) < 0.45:
                b.set(x, y, z, "cobweb")


def pots(b, x, y, z, n, seed=0):
    """A heap of lobster pots."""
    for i in range(n):
        dx, dz = i % 3, i // 3 % 2
        yy = y + (i >= 6)
        b.set(x + dx, yy, z + dz, "mangrove_roots" if hash01(x + dx, yy, z + dz, seed) < 0.4 else "scaffolding[distance=0,bottom=false]")


def laundry(b, x0, x1, z, ground, colours):
    y = max(ground[(x0, z)], ground[(x1, z)]) + 1
    for x in (x0, x1):
        b.fill(x, ground[(x, z)] + 1, z, x, y + 1, z, "spruce_fence")
    b.fill(x0, y + 2, z, x1, y + 2, z, "stripped_spruce_log[axis=x]")
    for i, x in enumerate(range(x0 + 1, x1)):
        if i < len(colours) and colours[i]:
            b.set(x, y + 2, z + 1, f"{colours[i]}_wall_banner[facing=south]")


def life(b, ground):
    q = QUAY + 1
    for x, z, style, facing in ((27, 41, "hanging", "east"), (49, 41, "hanging", "west"), (48, 31, "hanging", "south"), (64, 40, "hanging", "west")):
        props.lamp_post(b, x, q, z, style, facing=facing)
    for x, z, facing in ((38, 19, "north"), (28, 24, "east"), (62, 29, "south"), (73, 37, "east"), (17, 38, "south"), (72, 51, "west"), (28, 15, "south"), (55, 28, "south"), (67, 27, "east")):
        if (x, z) in ground and b.get(x, ground[(x, z)] + 1, z) == AIR:
            props.lamp_post(b, x, ground[(x, z)] + 1, z, "hanging", facing=facing)
    coping = [c for c in ground if c[1] > 56 and "cobblestone_slab" in b.get(c[0], 4, c[1])]
    for at in ((52, 70), (60, 69), (67, 64)):             # lanterns along the parapet of the breakwater
        x, z = min(coping, key=lambda c: (math.dist(c, at), c))
        b.set(x, 4, z, "cobblestone")
        b.set(x, 5, z, "lantern[hanging=false]")
    props.crates(b, 41, q, 41, 6, seed=3)
    props.crates(b, 63, q, 34, 5, seed=5)
    props.cart(b, 49, q, 35, "west", load="barrels", seed=2)
    props.bench(b, 39, q, 39, "south", "spruce", 3)
    nets(b, 29, 34, q, 42, seed=1)
    nets(b, 57, 63, q, 41, seed=2)
    pots(b, 28, q, 39, 8, seed=3)
    pots(b, 54, q, 42, 7, seed=4)

    # the beach: one boat on rollers, one keel up, racks in the wind
    moor(b, rowboat(YELLOW, gear=False), 11, 40, 3, y=ground[(12, 43)] + 1)
    upturned(b, 2, ground[(5, 42)] + 1, 41, RED)
    b.set(9, ground[(9, 43)] + 1, 43, "cauldron")
    moor(b, rowboat(RED, gear=False), 19, 45, 1, y=1)
    nets(b, 1, 7, ground[(4, 38)] + 1, 38, seed=6)
    pots(b, 11, ground[(12, 37)] + 1, 37, 5, seed=5)
    drying_rack(b, 1, 30, 5, ground)
    drying_rack(b, 80, 38, 6, ground)

    # behind the houses
    props.garden_bed(b, 21, 4, 27, 9, 10, seed=2)
    props.fence_line(b, [(20, 11), (20, 2), (28, 2), (28, 11)], ground, worn=0.1, seed=3)
    props.scarecrow(b, 24, 11, 5, "south")
    props.woodpile(b, 31, 11, 2, "north", "spruce", 4, 2, seed=4)
    laundry(b, 50, 57, 13, ground, ("white", "light_blue", None, "white", "yellow", "white"))
    props.woodpile(b, 49, 7, 14, "north", "oak", 3, 2, seed=6)
    props.bench(b, 56, 7, 27, "south", "spruce", 2)
    props.flower_bed(b, 50, 26, 52, 26, 6, back="north", seed=2)
    props.bench(b, 80, 10, 54, "south", "spruce", 2)
    props.well(b, 44, 10, 13, seed=2)
    for x in range(48, 63):                               # the parapet of the terrace
        if b.get(x, 7, 29) == AIR:
            b.set(x, 7, 29, "cobblestone_wall")


def green(b, ground):
    wind = [("pine", "medium", 13, 5), ("pine", "large", 5, 8), ("oak", "medium", 47, 6), ("oak", "small", 27, 15), ("pine", "medium", 82, 20),
            ("birch", "small", 4, 16), ("oak", "small", 62, 12)]
    for i, (kind, size, x, z) in enumerate(wind):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind, size=size, seed=40 + i, lean=0.2)
    for x, z, size, n in ((69, 36, 1.8, 3), (72, 7, 2.4, 4), (2, 46, 1.6, 3), (18, 6, 1.6, 3)):
        nature.boulders(b, x, z, ground, size, n, seed=x)
    for x, z, size in ((73, 66, 2.3), (80, 69, 2.8), (85, 66, 1.8), (76, 72, 1.5), (4, 60, 1.7), (8, 64, 1.2)):      # rocks awash
        nature.rock(b, x, -1, z, size, seed=x + z)
    for x, z, kind in ((7, 23, "azalea"), (27, 21, "oak"), (47, 15, "flowering_azalea"), (39, 13, "azalea"), (61, 26, "azalea"), (64, 27, "oak"), (29, 13, "azalea")):
        if b.get(x, ground[(x, z)] + 1, z) == AIR:
            nature.bush(b, x, ground[(x, z)] + 1, z, 1, seed=x, kind=kind)
    way = {(x + i, z + k) for x, z in ground for i in (-1, 0, 1) for k in (-1, 0, 1) if b.get(x, ground[(x, z)], z).startswith(("minecraft:dirt_path", "minecraft:cobble"))}
    open_ = {(x, z) for x, z in ground if z > 13 or 18 < x < 64}
    nature.woods(b, ground, ("pine", "pine", "oak"), 0.4, ("small", "medium", "medium"), keep=way | open_, clearings=0.2, seed=8)
    nature.undergrowth(b, ground, 0.16, flowers=("allium", "oxeye_daisy", "cornflower", "pink_tulip"), seed=9)


def make_fishing_village():
    b = Build("fishing_village")
    ground = land(b)
    quay(b)
    ways(b, ground)
    harbour(b, ground)

    inn(b)
    red_house(b)
    cottage(b, 31, 3, 41, 11, 11, TEAL, storeys=2, chimneys=((32, 7), (40, 7)), dormers=(33, 39), rooms=("kitchen", "bedroom", "library"),
            accent="cyan", seed=10)
    cottage(b, 49, 16, 59, 24, 7, YELLOW, chimneys=((58, 20),), dormers=(51, 57), rooms=("living", "bedroom"), accent="yellow", seed=21)
    lean_to(b, 60, 17, 62, 23, 7, RUBBLE, "spruce")
    cottage(b, 65, 16, 73, 24, 8, RED, ridge="z", chimneys=((69, 18),), rooms=("kitchen", "bedroom"), accent="blue", seed=30)
    lean_to(b, 74, 18, 76, 23, 8, RUBBLE, "spruce")
    net_hut(b, 7, 29, 4, 1, RED, 1)
    net_hut(b, 13, 29, 4, 3, TEAL, 2)
    net_hut(b, 19, 29, 4, 2, YELLOW, 3)
    smokehouse(b)
    market(b)
    boathouse(b, ground)
    lighthouse(b)

    paint.weather(b, WHITE, ["white_concrete", "calcite", "calcite", "calcite", "smooth_stone"], strength=0.8, seed=3)
    paint.weather(b, LIME, ["white_concrete", "calcite"], seed=6)
    paint.weather(b, GRANITE, ["smooth_stone", "andesite", "stone_bricks"], seed=4)
    paint.weather(b, "red_wool", ["red_concrete"], seed=5)

    def tan(x, y, z):                                     # old sails, patched
        return "red_terracotta" if (x, y) in ((4, 6), (2, 8), (3, 8)) else "terracotta"

    def canvas(x, y, z):
        return "light_gray_wool" if (x, y) in ((2, 6), (3, 6), (5, 8), (1, 9), (10, 5)) else "white_wool"
    moor(b, smack(RED, tan), 29, 46, 1)
    moor(b, smack(TEAL, "white_wool", raised=False), 40, 46, 3)
    moor(b, smack(YELLOW, canvas), 8, 58)
    moor(b, rowboat(YELLOW), 47, 48, 1)
    moor(b, rowboat(RED), 53, 47, 3)
    moor(b, rowboat(TEAL), 20, 53)

    b.set(83, 10, 36, "cobblestone_stairs[facing=north,half=bottom,shape=straight]")       # the step of the keeper's door
    life(b, ground)
    green(b, ground)
    physics.mend(b)                                       # nothing that the game would drop
    light.brighten(b)                                     # no dark corner for monsters
    elements.flush_doors(b)                                  # a window with a door is all in glass blocks
    return b


if __name__ == "__main__":
    run(make_fishing_village, "fishing_village")
