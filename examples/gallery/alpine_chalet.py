"""Request (vague): "A chalet in the mountains." Direct mode, `plans` for the L-shaped house, references/styles/alpine.md.

Choices: a broad chalet dug into the slope, so that its white masonry floor opens on the valley and its timber floor on
the alp behind; a low roof with deep eaves, balconies full of red flowers, a lower wing with a sun deck over the
woodshed. Around it: a snowy cliff with a waterfall, the torrent and its footbridge, a granary on stone mushrooms,
hay meadows and spruces."""
import math

from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, plans, props, roofs
from mcbuild.noise import hash01, value_noise3 as vn

AIR = "minecraft:air"
X0, X1, Z0, Z1 = -36, 42, -38, 40
CREST = [(-40, -8, 20), (-27, -17, 32), (-15, -24, 41), (0, -27, 30), (14, -30, 20), (28, -33, 12), (46, -35, 8)]    # x, z, height
FX, LIP, TOP = -13, -9, 21                                   # the waterfall: its middle, the edge of the cliff, its level
TORRENT = [(FX, -5), (-14, 3), (-12, 11), (-15, 19), (-14, 26), (-11, 33), (-13, 44)]
BRIDGE = 26                                                  # z of the footbridge

BOARDS = Material([("oak_planks", 5), ("stripped_oak_wood[axis=y]", 1)], scale=2.0, seed=3)    # larch, honey-coloured
FLOOR = Material([("spruce_planks", 4), ("stripped_spruce_wood[axis=x]", 1)], scale=2.0, seed=4)
FOOT = Material([("cobblestone", 3), ("stone", 2), ("andesite", 2)], scale=2.0, seed=5)
PALE = ["calcite", "calcite", "white_concrete", "smooth_stone", "polished_andesite"]
MASONRY = "minecraft:white_wool"                             # a placeholder, painted at the end
FRAME, POSTS, ROOF, TRIM, RED, RAIL = "dark_oak", "stripped_spruce", "dark_oak", "spruce", "mangrove", "birch"
FLOWERS = ("poppy", "red_tulip", "white_tulip", "poppy", "red_tulip")


def stair(wood, facing, half="bottom"):
    return f"{wood}_stairs[facing={facing},half={half}]"


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# --- the mountain --------------------------------------------------------------------------------------------
def crest(x, z):
    """Distance to the crest line and its height there."""
    best = (1e9, 0)
    for (ax, az, ah), (bx, bz, bh) in zip(CREST, CREST[1:]):
        t = min(1.0, max(0.0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)))
        best = min(best, (math.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az)), ah + t * (bh - ah)))
    return best


def height(x, z):
    foot = 13 if x < 7 else 9.5                              # where the slope beside the house ends
    h = -0.27 * (z - 23) if z > 23 else 6 + 0.12 * (-1 - z) if z < -1 else 6 * max(0.0, 1 - (z + 1) / (foot + 1))
    yard = math.hypot(max(0, -4 - x, x - 28), max(0, -4 - z, z - 23))
    calm = min(1, yard / 8, math.hypot(x + 14, z - BRIDGE) / 9)
    h += calm * (3.4 * (vn(x, 0, z, 13, 1) - 0.5) + 0.06 * max(0, -16 - x))
    d, top = crest(x, z)
    m = top * max(0.0, 1 - d / (6 + 0.42 * top)) ** 1.2
    m += (8 * (vn(x, 0, z, 9, 2) - 0.5) + 1.5 * (vn(x, 0, z, 4, 3) - 0.5)) * min(1, m / 10)
    tilt = 5 * vn(x, 0, z, 22, 4)
    k, f = divmod(m + tilt, 6)                               # cliffs and ledges
    m = 6 * k + 6 * (0.25 * f / 6 + 0.75 * smooth((f / 6 - 0.35) / 0.45)) - tilt
    side = abs(x - FX) + 1.5 * (vn(x, 0, z, 4, 6) - 0.5)
    if LIP - 10 < z <= LIP:                                             # the buttress the water falls from
        m = max(m, TOP + 2 - 1.1 * max(0, side - 3.5), TOP + 9 - 2 * max(0, side - 2) - 5 * vn(x, 0, z, 4, 14) * (side > 2) if z < LIP - 4 else 0)
    elif z > LIP and side < 8:
        m *= smooth((side - 3.5) / 4)
    return int(round(max(h, m)))


def rock(x, y, z):
    band = vn(0, y + 5 * vn(x, 0, z, 16, 41), 0, 2.4, 42) + 0.3 * (vn(x, y, z, 4, 43) - 0.5)
    return ("tuff", "andesite", "stone", "stone", "andesite", "stone")[min(5, max(0, int(band * 6)))]


def mountain(b):
    ground = nature.terrain(b, X0, Z0, X1, Z1, -2, 6, heightmap=height)
    nature.rock_slopes(b, ground, rock)
    for (x, z), y in ground.items():
        low = min(ground.get((x + i, z + j), y) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        line = 23 + 7 * (vn(x, 0, z, 8, 7) - 0.5)
        if y > line and y - low < 6:
            for yy in range(min(y, max(low + 1, y - 1)), y + 1):
                b.set(x, yy, z, "snow_block")
        elif y > line - 6:
            if "grass" in b.get(x, y, z):
                b.set(x, y, z, ("stone", "andesite", "coarse_dirt", "grass_block")[int(vn(x, 0, z, 3, 8) * 3.99)])
            if y > line - 4 and hash01(x, 0, z, 9) < 0.55 and y - low < 3:
                b.set(x, y + 1, z, f"snow[layers={1 + int(hash01(x, 1, z, 9) * 3)}]")
    return ground


def torrent(b, ground):
    """The waterfall in two leaps, its pool, and the stream down the meadow. Returns the wet cells."""
    for x in (FX - 1, FX, FX + 1):
        for z in range(LIP - 4, LIP + 1):                    # between the two falls
            for y in range(TOP + 1, TOP + 12):
                b.blocks.pop((x, y, z), None)
            b.set(x, TOP, z, "water")
            b.set(x, TOP - 1, z, "stone")
            ground[(x, z)] = TOP - 1
        for y in range(TOP + 1, TOP + 8):                    # the upper one springs from the rock
            if x < FX + 1:
                b.set(x, y, LIP - 4, "water[level=8]")
        for y in range(6, TOP + 1):
            b.set(x, y, LIP + 1, "water[level=8]" if y < TOP else "water[level=1]")
    for x in (FX - 2, FX + 2):
        for z in range(LIP - 4, LIP + 1):
            b.set(x, TOP, z, "stone")
            if b.get(x, TOP + 1, z) == AIR:
                b.set(x, TOP + 1, z, "andesite" if z % 2 else "stone")
    pts = [TORRENT[0], *TORRENT, TORRENT[-1]]
    line, level = [], 5
    for p in zip(pts, pts[1:], pts[2:], pts[3:]):
        for i in range(24):
            t = i / 24
            x, z = (0.5 * (2 * q + (r - o) * t + (2 * o - 5 * q + 4 * r - s) * t * t + (3 * q - o - 3 * r + s) * t ** 3) for o, q, r, s in zip(*p))
            level = min(level, ground.get((round(x), round(z)), level + 1) - 1)
            line.append((x, z, level))
    wet = {}
    for (x, z) in list(ground):
        if z <= LIP or x < -24 or x > -4:
            continue
        d, lev = min((math.hypot(x - px, z - pz), lv) for px, pz, lv in line)
        pool = math.hypot(x - FX, (z + 5) * 1.1) < 4.4 + 1.4 * (vn(x, 0, z, 3, 11) - 0.5)
        if d < 1.5 + 0.9 * vn(x, 0, z, 5, 12) or pool:
            wet[(x, z)] = 5 if pool else lev
        elif d < 5.5:                                        # banks: never lower than the water, never a trench
            new = max(lev, min(ground[(x, z)], lev + 1 + int(max(0, d - 2.5))))
            if ground[(x, z)] < 8 and new != ground[(x, z)]:
                for y in range(min(new, ground[(x, z)]), max(new, ground[(x, z)]) + 1):
                    b.set(x, y, z, "dirt" if y < new else "grass_block" if y == new else "air")
                b.blocks.pop((x, new + 1, z), None)
                ground[(x, z)] = new
    for (x, z), lev in wet.items():
        for y in range(lev + 1, ground[(x, z)] + 3):
            if "water" not in b.get(x, y, z):
                b.blocks.pop((x, y, z), None)
        deep = 2 if lev == 5 and z < 0 else 1
        for y in range(lev - deep + 1, lev + 1):
            b.set(x, y, z, "water")
        b.set(x, lev - deep, z, ("gravel", "stone", "andesite", "gravel")[int(vn(x, 0, z, 2.5, 13) * 3.99)])
        b.set(x, lev - deep - 1, z, "stone")
        ground[(x, z)] = lev - deep
    for (x, z), lev in wet.items():                          # little leaps from one level to the next
        high = max(wet.get((x + i, z + j), lev) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        for y in range(lev + 1, high + 1):
            b.set(x, y, z, "water[level=1]" if y == high else "water[level=8]")
    for x, z, r in ((FX - 4, -7, 1.7), (FX + 5, -5, 1.4), (-11, 5, 1.0), (-17, 14, 1.2), (-9, 30, 1.2), (-16, 36, 1.0)):
        nature.rock(b, x, ground.get((x, z), 0) + 1, z, r, seed=x + z, palette=Material([("andesite", 2), ("stone", 2), ("mossy_cobblestone", 1)], seed=8))
    return set(wet)


# --- the house -----------------------------------------------------------------------------------------------
LOW = plans.Plan((0, 0, 14, 16), (9, 0, 23, 9))              # masonry, in the slope
UP = plans.Plan((-1, 0, 15, 17), (9, 0, 24, 10))             # timber, one block out on the three free sides
MAIN = plans.Plan((-1, 0, 15, 17))


def close(b, cells, y, fill):
    """Fill these columns from y up to the roof above them."""
    for x, z in cells:
        top = next((yy for yy in range(y, y + 12) if b.get(x, yy, z) != AIR), None)
        if top is None:
            continue
        if top > y:
            b.fill(x, y, z, x, top - 1, z, fill)
        b.set(x, top, z, b.get(x, top, z).replace("type=top", "type=double"))      # no slit under a raised slab


def shell(b):
    plans.base(b, LOW, -5, 1, FOOT)
    low = plans.storey(b, LOW, 2, 5, None, MASONRY)
    plans.floor(b, LOW, 1, FLOOR)
    high = plans.storey(b, UP, 6, 10, POSTS, BOARDS, step={"south": 5.33})
    for x, z in UP.ring | UP.inner:
        b.set(x, 6, z, f"{FRAME}_planks")
    plans.floor(b, UP, 6, FLOOR)
    for x, z in MAIN.ring:                                   # one more row under the main roof, and the attic floor
        b.set(x, 11, z, f"{POSTS}_log[axis={'x' if z in (0, 17) else 'z'}]")
    for x, z in MAIN.inner:
        b.set(x, 11, z, BOARDS)
    plans.floor(b, MAIN, 11, FLOOR)
    plans.brackets(b, LOW, UP, 5, FRAME)
    plans.roof(b, [(-1, 0, 15, 18, "z", 12), (9, 0, 24, 10, "x", 11)], 12, ROOF, trim=TRIM, pitch="low", overhang=2)

    sides = {(x, z) for x, z in MAIN.ring if x in (-1, 15)}
    close(b, sides | MAIN.inner, 12, BOARDS)
    b.fill(15, 12, 0, 15, 12, 10, f"{ROOF}_planks")          # the strip that shows in the valleys
    wing = {(x, z) for x, z in UP.ring | UP.inner if x > 15 and x != 24}
    close(b, wing | {(24, 0), (24, 10)}, 11, BOARDS)
    for z in (1, 9):                                         # where the two roofs cross
        b.set(17, 12, z, f"{ROOF}_slab[type=double]")
    for (x, y, z), state in list(b.blocks.items()):
        if x in (14, 15) and y > 12 and 0 <= z <= 10 and "oak" in state and "dark_oak" not in state:
            b.set(x, y, z, f"{ROOF}_planks")
    for z in (0, 17):                                        # the gables: posts one block proud, a tie beam, a king post
        close(b, [(4, z), (10, z)], 12, f"{POSTS}_log[axis=y]")
        elements.beam(b, (5, 14, z), (9, 14, z), POSTS)
        close(b, [(7, z)], 15, f"{POSTS}_log[axis=y]")
    close(b, [(24, 5)], 11, f"{POSTS}_log[axis=y]")
    for x in (-1, 3, 7, 11, 15):                             # purlins carry the eaves at both ends
        y = next(yy for yy in range(12, 19) if b.get(x, yy, 19) != AIR) - 1
        for z in (-1, -2, 18, 19, 20):
            b.set(x, y, z, f"{POSTS}_log[axis=z]")
    for z in (0, 5, 10):
        y = next(yy for yy in range(11, 17) if b.get(25, yy, z) != AIR) - 1
        elements.beam(b, (25, y, z), (26, y, z), FRAME)
    for z in (0, 4, 8, 13, 17):                              # brackets under the long eaves
        b.set(-2, 11, z, stair(FRAME, "east", "top"))
        if z > 11:
            b.set(16, 11, z, stair(FRAME, "west", "top"))
    for x in (20, 24):
        b.set(x, 10, 11, stair(FRAME, "north", "top"))
        b.set(x, 10, -1, stair(FRAME, "south", "top"))
    return low, high


def openings(b, low, high):
    # valley side, ground floor: an arched porch in the thickness of the wall
    b.fill(6, 2, 16, 8, 4, 16, "air")
    b.set(6, 4, 16, stair("stone_brick", "west", "top"))
    b.set(8, 4, 16, stair("stone_brick", "east", "top"))
    for x in (5, 9):
        b.fill(x, 2, 16, x, 4, 16, "stone_bricks")
    b.fill(5, 5, 16, 9, 5, 16, "stone_bricks")
    b.set(7, 5, 16, "chiseled_stone_bricks")
    elements.door(b, 7, 2, 15, "south", wood=FRAME)
    b.fill(6, 2, 15, 6, 3, 15, f"stripped_{FRAME}_log[axis=y]")
    b.fill(8, 2, 15, 8, 3, 15, f"stripped_{FRAME}_log[axis=y]")
    b.fill(6, 4, 15, 8, 4, 15, f"stripped_{FRAME}_log[axis=x]")
    for x in (6, 7, 8):
        b.set(x, 1, 17, stair("stone_brick", "north"))
    for x in (2, 11):
        elements.window(b, x, 3, 16, "south", width=2, sill=FRAME, shutters=RED)
    elements.window(b, 0, 3, 11, "west", width=2, sill=FRAME, shutters=RED)
    elements.window(b, 14, 3, 13, "east", width=2, sill=FRAME, shutters=RED)
    # the workshop of the wing, under the deck
    b.fill(19, 2, 9, 19, 4, 9, "air")
    elements.door(b, 19, 2, 8, "south", wood=FRAME)
    b.set(19, 1, 10, stair("stone_brick", "north"))
    b.set(19, 4, 9, "lantern[hanging=true]")
    elements.window(b, 21, 3, 9, "south", sill=FRAME)
    elements.window(b, 17, 3, 9, "south", sill=FRAME)
    elements.window(b, 23, 4, 6, "east", width=1, height=1)

    # timber floor
    for bay in high:
        x, z = bay.middle
        if bay.facing == "south" and x == 7 or bay.facing == "east" and bay.x == 14 and z > 13 or bay.facing == "south" and x > 17 and x < 21:
            continue
        if bay.facing == "north" and 9 <= x <= 13:
            continue
        plans.window(b, bay._replace(y0=7), 8, width=1 if bay.width == 3 else 0, wood=RED if bay.width >= 3 else FRAME, shutters=bay.width >= 3,
                     flowers=bay.width >= 3 and bay.facing != "north" and not (bay.facing == "south" and x < 15))
    for y, z in ((7, 16), (12, 16)):                         # glazed doors onto the two balconies
        b.fill(6, y, z, 8, y + 1, z, "glass_pane")
        elements.door(b, 7, y, z, "south", wood=TRIM)
        for x in (5, 9):
            b.fill(x, y, z + 1, x, y + 1, z + 1, f"{RED}_trapdoor[facing=south,half=bottom,open=true]")
    b.fill(6, 9, 16, 8, 9, 16, "glass_pane")
    elements.door(b, 14, 7, 12, "east", wood=TRIM)           # two doors onto the deck, one onto the alp behind
    elements.door(b, 18, 7, 9, "south", wood=TRIM)
    for x in (16, 19):
        b.fill(x, 8, 9, x, 9, 9, "glass_pane")
    elements.door(b, 10, 7, 1, "north", wood=FRAME)
    for x in (9, 11):
        b.fill(x, 7, 0, x, 9, 0, f"{POSTS}_log[axis=y]")
    b.set(10, 9, 0, "lantern[hanging=true]")
    b.fill(7, 12, 1, 7, 13, 1, "glass_pane")


def boards(b, cells, y, facing):
    """A balustrade of carved boards on the outer edge of these cells."""
    for x, z in cells:
        b.set(x, y, z, f"{RAIL}_trapdoor[facing={facing},half=bottom,open=true]")


def flowers(b, cells, y, facing):
    """Flower pots on a ledge outside a balustrade."""
    for i, (x, z) in enumerate(cells):
        b.set(x, y - 1, z, stair(TRIM, facing, "top"))
        b.set(x, y, z, "potted_" + FLOWERS[i % len(FLOWERS)])


def balconies(b):
    b.fill(-1, 6, 18, 15, 6, 19, f"{TRIM}_planks")
    for x in (1, 5, 9, 13):                                  # cantilever beams
        elements.beam(b, (x, 5, 17), (x, 5, 18), FRAME)
        b.set(x, 5, 19, stair(FRAME, "north", "top"))
    for x in (-1, 15):
        elements.beam(b, (x, 7, 19), (x, 11, 19), POSTS)
        b.set(x, 12, 19, f"{POSTS}_log[axis=z]")
    boards(b, [(x, 19) for x in range(0, 15)], 7, "north")
    boards(b, [(-1, 18)], 7, "east")
    boards(b, [(15, 18)], 7, "west")
    flowers(b, [(x, 20) for x in range(0, 15) if x % 5 != 2], 7, "north")
    b.fill(4, 11, 18, 10, 11, 18, f"{TRIM}_planks")          # the small one of the attic
    for x in (4, 7, 10):
        b.set(x, 10, 18, stair(FRAME, "north", "top"))
    boards(b, [(x, 18) for x in range(4, 11)], 12, "north")
    flowers(b, [(x, 19) for x in (4, 5, 6, 8, 9, 10)], 12, "north")
    for x in (3, 11):
        b.set(x, 10, 17, f"{POSTS}_log[axis=x]")


def deck(b):
    """The sun deck of the timber floor, on posts; below, the woodshed; a flight of steps down to the meadow."""
    b.fill(16, 6, 11, 24, 6, 17, f"{TRIM}_planks")
    elements.beam(b, (16, 6, 17), (24, 6, 17), f"stripped_{FRAME}")
    elements.beam(b, (24, 6, 11), (24, 6, 16), f"stripped_{FRAME}")
    for x, z in ((16, 17), (20, 17), (24, 17), (24, 13)):
        b.set(x, 1, z, "stone_bricks")
        b.fill(x, 2, z, x, 5, z, f"{POSTS}_log[axis=y]")
        b.set(x, 0, z, "cobblestone")
    for x, f in ((17, "west"), (19, "east"), (21, "west"), (23, "east")):
        b.set(x, 5, 17, stair(FRAME, f, "top"))
    boards(b, [(x, 17) for x in range(16, 24)], 7, "north")
    boards(b, [(24, z) for z in (14, 15, 16)], 7, "west")
    b.set(24, 7, 17, f"{FRAME}_fence")
    b.set(24, 8, 17, "lantern[hanging=false]")
    b.set(24, 7, 11, f"{FRAME}_fence")
    flowers(b, [(x, 18) for x in (17, 18, 19, 21, 22, 23)], 7, "north")
    for i, z in enumerate(range(12, 18)):
        for x in (25, 26):
            b.set(x, 6 - i, z, stair(TRIM, "north"))
            if i < 5:
                b.set(x, 5 - i, z, stair(TRIM, "south", "top"))
        b.set(26, 7 - i, z, f"{TRIM}_fence")
    for x in (25, 26):
        b.fill(x, 0, 12, x, 4, 12, "cobblestone")
        b.set(x, 5, 12, "cobblestone")
        b.set(x, 5, 11, stair(FRAME, "south", "top"))
        b.set(x, 6, 11, f"{TRIM}_planks")
        b.set(x, 7, 11, f"{TRIM}_fence")
    b.set(21, 7, 14, f"{TRIM}_fence")                        # a table in the sun
    b.set(21, 8, 14, f"{TRIM}_pressure_plate")
    b.set(20, 7, 14, stair(TRIM, "west"))
    b.set(22, 7, 14, stair(TRIM, "east"))
    b.set(18, 5, 14, "lantern[hanging=true]")
    props.woodpile(b, 21, 1, 10, "south", "spruce", 3, 2, seed=1)
    props.woodpile(b, 15, 1, 12, "east", "spruce", 1, 3, seed=3)


def chimney(b):
    stack = Material([("stone_bricks", 3), ("cobblestone", 1), ("andesite", 1)], scale=1.5, seed=9)
    b.fill(10, 9, 8, 11, 18, 9, stack)
    b.fill(10, 2, 8, 11, 8, 8, stack)                        # up from the kitchen, behind both hearths
    for x in (9, 12):                                        # the hearth of the living room
        b.fill(x, 7, 9, x, 8, 9, "stone_bricks")
        b.set(x, 9, 9, "stone_brick_slab[type=bottom]")
    for x in (10, 11):
        b.set(x, 7, 9, "campfire[facing=south,lit=true]")
        b.set(x, 6, 9, "stone_bricks")
        b.set(x, 5, 9, stack)
        b.set(x, 4, 9, stair("stone_brick", "north", "top"))
    b.set(10, 2, 9, "smoker[facing=south,lit=true]")
    b.set(11, 2, 9, "furnace[facing=south,lit=false]")
    for x, z in ((10, 8), (11, 8), (10, 9), (11, 9)):        # smoke under a slab on four legs
        b.set(x, 19, z, "stone_brick_wall" if (x + z) % 2 else "campfire[facing=north,lit=true,signal_fire=true]")
        b.set(x, 20, z, "smooth_stone_slab[type=bottom]")


def rooms(b):
    wall = "stripped_spruce_wood[axis=y]"
    b.fill(2, 2, 8, 12, 5, 8, wall)                          # ground floor: kitchen | cellar, workshop
    b.fill(12, 2, 2, 12, 5, 7, wall)
    b.fill(1, 7, 8, 14, 10, 8, wall)                         # timber floor: living room | bath, hall, bedroom
    b.fill(6, 7, 2, 6, 10, 7, wall)
    b.fill(14, 7, 2, 14, 10, 8, wall)
    close(b, [(x, 8) for x in range(1, 14)], 12, wall)       # attic: two bedrooms
    chimney(b)
    for x, y, z, f in ((8, 2, 8, "south"), (12, 2, 5, "east"), (8, 7, 8, "south"), (6, 7, 5, "east"), (14, 7, 5, "east"), (8, 12, 8, "south")):
        elements.door(b, x, y, z, f, wood="spruce")
    keep = interiors.staircase(b, 3, 2, 9, "east", 5, "spruce")
    up = interiors.staircase(b, 3, 7, 9, "east", 5, "spruce")
    mid = keep | up | {(x, 10) for x in range(2, 13)}
    for box, y, room, colour, k in (
            ((2, 10, 6, 14), 2, "dining", "red", keep), ((8, 9, 12, 14), 2, "kitchen", "red", keep | {(10, 10), (11, 10)}),
            ((2, 2, 11, 7), 2, "storage", "red", ()), ((13, 2, 21, 7), 2, "workshop", "red", ()),
            ((1, 9, 13, 15), 7, "living", "red", mid), ((1, 2, 5, 7), 7, "bathroom", "light_blue", ()),
            ((7, 2, 13, 7), 7, "library", "green", {(10, 2), (10, 3)}), ((15, 2, 22, 8), 7, "bedroom", "red", {(18, 8)}),
            ((1, 9, 13, 15), 12, "bedroom", "white", up | {(7, 15), (8, 10), (7, 10)}), ((1, 2, 13, 7), 12, "bedroom", "light_blue", ())):
        interiors.furnish(b, box[0], box[1], box[2], box[3], y, room, accent=colour, hearth=None, keep=k, seed=y + box[0])


# --- around it -----------------------------------------------------------------------------------------------
def footbridge(b, ground):
    g = max(ground[(-20, BRIDGE)], ground[(-9, BRIDGE)])
    for x in range(-19, -8):
        for z in (BRIDGE - 2, BRIDGE + 2):
            b.set(x, g + 1, z, f"stripped_{TRIM}_log[axis=x]")
            b.set(x, g + 2, z, f"{FRAME}_log[axis=y]" if x in (-19, -14, -9) else f"{TRIM}_fence")
            if x in (-19, -9):
                b.fill(x, ground[(x, z)], z, x, g, z, "cobblestone")
        for z in range(BRIDGE - 1, BRIDGE + 2):
            b.set(x, g + 1, z, f"{FRAME}_slab[type={'top' if -17 < x < -11 else 'bottom'}]")
            if x in (-19, -9):
                b.fill(x, ground[(x, z)], z, x, g, z, "cobblestone")
    for x, z in ((-19, BRIDGE - 2), (-9, BRIDGE + 2)):
        b.set(x, g + 3, z, "lantern[hanging=false]")
    return g


def granary(b, ground, x, z):
    """A raccard: a log store on stone mushrooms, out of reach of the mice."""
    g = min(ground[(x + i, z + j)] for i in range(5) for j in range(5))
    y = max(ground[(x + i, z + j)] for i in range(5) for j in range(5)) + 3
    for i in (0, 4):
        for j in (0, 4):
            b.fill(x + i, g, z + j, x + i, y - 2, z + j, "cobblestone_wall")
            b.set(x + i, y - 1, z + j, "smooth_stone_slab[type=top]")
    b.fill(x - 1, y, z, x + 5, y, z + 4, f"{FRAME}_planks")
    for k in range(1, 4):
        for i in range(-1, 6):
            for j in range(-1, 6):
                if (j in (0, 4) and (0 <= i <= 4 or k % 2)) and i in range(-1, 6):
                    b.set(x + i, y + k, z + j, f"stripped_{FRAME}_log[axis=x]")
                elif i in (0, 4) and (0 < j < 4 or k % 2 == 0):
                    b.set(x + i, y + k, z + j, f"stripped_{FRAME}_log[axis=z]")
    roofs.pitched(b, x, z, x + 4, z + 4, y + 4, "cobblestone", ridge="z", pitch="low", overhang=2, trim="stone_brick", gable_fill=f"{FRAME}_planks")
    close(b, [(x + i, z + j) for i in (0, 4) for j in range(5)], y + 4, f"{FRAME}_planks")
    elements.door(b, x + 2, y + 1, z + 4, "south", wood=TRIM)
    b.fill(x + 1, y, z + 5, x + 3, y, z + 5, f"{FRAME}_planks")
    drop = y - ground[(x + 2, z + 6)]
    for i in range(drop):                                    # the steps, down to the trail
        b.set(x + 2, y - i, z + 6 + i, stair(TRIM, "north"))
        if i < drop - 1:
            b.set(x + 2, y - i - 1, z + 6 + i, stair(TRIM, "south", "top"))
    b.set(x + 1, y + 1, z + 1, "hay_block[axis=y]")
    b.set(x + 1, y + 1, z + 2, "barrel[facing=up]")
    b.set(x + 3, y + 1, z + 1, "barrel[facing=up]")
    b.set(x + 1, y + 2, z + 2, "lantern[hanging=false]")
    return x + 2, z + 6 + drop


def fountain(b, x, z):
    """A hollowed trunk under a spout."""
    for i in range(3):
        b.set(x + i, 1, z, "water_cauldron[level=3]")
        for dz, f in ((-1, "north"), (1, "south")):
            b.set(x + i, 1, z + dz, f"{TRIM}_trapdoor[facing={f},half=bottom,open=true]")
    b.set(x + 3, 1, z, f"stripped_{TRIM}_log[axis=x]")
    b.fill(x - 1, 1, z, x - 1, 2, z, f"{TRIM}_log[axis=y]")
    b.set(x - 1, 3, z, "potted_red_tulip")
    b.set(x, 2, z, "tripwire_hook[facing=east]")


def haystack(b, x, z, ground):
    y = ground[(x, z)]
    for k, cells in enumerate((((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)), ((0, 0), (1, 0), (0, 1)), ((0, 0),))):
        for i, j in cells:
            b.fill(x + i, min(y + 1, ground[(x + i, z + j)] + 1), z + j, x + i, y + 1 + k, z + j, "hay_block[axis=y]")
    b.set(x, y + 4, z, f"{TRIM}_fence")


def surroundings(b, ground, wet):
    footbridge(b, ground)
    gx, gz = granary(b, ground, 31, 9)
    dry = {c: y for c, y in ground.items() if c not in wet}
    ends = {c: y for c, y in dry.items() if not (-20 < c[0] < -8 and abs(c[1] - BRIDGE) < 3)}
    nature.trail(b, [(X0, 31), (-27, 28), (-20, BRIDGE)], ends, 3, seed=1)
    nature.trail(b, [(-8, BRIDGE), (0, 25), (6, 22), (7, 18)], ends, 3, seed=2)
    nature.trail(b, [(6, 22), (16, 22), (25, 20), (gx, gz + 1), (X1, 24)], ends, 3, seed=3)
    nature.trail(b, [(19, 11), (19, 14), (18, 21)], ends, 2, seed=4)
    nature.trail(b, [(10, -1), (9, -4), (0, -5), (-6, -2)], ends, 2, seed=5)
    nature.trail(b, [(10, -4), (22, -5), (29, 0), (29, 10), (26, 19)], ends, 2, seed=6)

    fountain(b, 1, 21)
    props.bench(b, 4, 1, 17, "south", TRIM, 2)
    props.bench(b, -5, ground[(-5, -3)] + 1, -3, "west", TRIM, 2)
    props.garden_bed(b, -8, 17, -4, 21, 0, seed=2)
    props.cart(b, 21, 1, 24, "east", load="hay", seed=4) if ground[(21, 24)] == 0 else None
    props.lamp_post(b, 11, 1, 20, "hanging", facing="west")
    props.lamp_post(b, 27, ground[(27, 22)] + 1, 22, "hanging", facing="north")
    props.fence_line(b, [(6, 27), (36, 28), (36, 38), (6, 38), (6, 27)], ground, gates=[(16, 27)], worn=0.04, seed=3)
    for x, z in ((13, 32), (21, 35), (29, 32)):
        haystack(b, x, z, ground)
    nature.boulders(b, 37, 2, ground, 2.2, 4, seed=4)
    nature.boulders(b, -26, 16, ground, 2.4, 4, seed=5)
    nature.fallen_log(b, -30, ground[(-30, 22)] + 1, 22, "spruce", 6, "east", seed=5)

    paths = {(x + i, z + j) for x, z in ground if "path" in b.get(x, ground[(x, z)], z) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    view = {(x, z) for x, z in ground if -7 < x < 38 and z > 7 or -8 < x < 29 and z > -7 or abs(x - FX) < 8 and z < 0
            or x > 10 and abs(x + z - 16) < 13}
    for x, z, kind, size, seed in ((-21, -1, "pine", "medium", 3), (-25, 33, "birch", "medium", 4), (38, 14, "spruce", "medium", 8),
                                   (2, -11, "spruce", "medium", 12), (-22, 7, "spruce", "large", 14)):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind, size=size, seed=seed)
    open_ground = {c: y for c, y in dry.items() if y < 26}
    nature.woods(b, open_ground, ("spruce", "spruce", "pine", "birch"), 0.6, ("small", "medium", "medium", "large"), keep=paths | view | wet, clearings=0.25, seed=7)
    nature.woods(b, open_ground, ("spruce",), 0.8, ("small",), keep=paths | wet | {c for c in view if c[1] > -5}, clearings=0.35, seed=8)
    for x, z, kind in ((-3, 18, "spruce"), (-3, -2, "spruce"), (28, 11, "azalea"), (28, 16, "flowering_azalea")):
        nature.bush(b, x, ground[(x, z)] + 1, z, 1, seed=x, kind=kind)
    nature.undergrowth(b, dry, 0.15, flowers=("oxeye_daisy", "cornflower", "allium", "dandelion"), seed=5, keep=paths)


def make_alpine_chalet():
    b = Build("alpine_chalet")
    ground = mountain(b)
    wet = torrent(b, ground)
    low, high = shell(b)
    openings(b, low, high)
    balconies(b)
    deck(b)
    rooms(b)
    paint.weather(b, MASONRY, PALE, seed=2)
    surroundings(b, ground, wet)
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_alpine_chalet, "alpine_chalet")
