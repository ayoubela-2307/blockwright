"""Request (vague): "A viking longhouse."

Choices: a chieftain's hall 41 long above a fjord, references/styles/nordic.md.
  * the plan is bowed like a hull: the long walls step out in the middle, raking props hold them;
  * pale oak staves between dark spruce posts, so that the low walls show under the eaves;
  * one huge roof of dark shingles, steep above and flatter at the eaves, whose ridge lifts towards both
    ends; the verges lean out and cross as horns, a louvre lets the smoke of the hearth out;
  * the double door in the west gable, a gabled porch on the south side, a byre under turf to the north;
  * inside: an entry with the stores, the hall with its long fire, tables, sleeping benches and high seat,
    the chamber of the chieftain;
  * a longship with a striped sail at the jetty, a runestone, drying racks, firewood, a pen, a pine wood."""
import math

from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, physics, props
from mcbuild.noise import fbm2, hash01, value_noise3

# The hall lies along x from 0 to LEN. Its axis runs between z = 0 and z = 1: the row `d` of a side is the
# number of cells from that axis, so both sides are exact mirrors and the double door sits in the middle.
LEN = 40
NORTH, SOUTH = -1, 1
WATER = -4
PLANKS = Material([("stripped_oak_wood[axis=y]", 4), ("oak_planks", 1)], scale=2.0, seed=4)     # pale staves
RUBBLE = Material([("cobblestone", 4), ("stone", 2), ("andesite", 1), ("mossy_cobblestone", 1)], scale=2.5, seed=1,
                  gradient=(-2, 1, [("mossy_cobblestone", 2), ("cobblestone", 1)]))
POST, BEAM = "spruce", "spruce"
# the roof, per row: (lowest block, highest block) before the lift of the ends
SKIN = {9: (5, 5), 8: (5, 5), 7: (6, 6), 6: (7, 7), 5: (8, 8), 4: (9, 10), 3: (11, 12), 2: (13, 14), 1: (15, 16), 0: (17, 18)}


def row(side, d):
    return 1 + d if side == SOUTH else -d


def depth(z):
    return z - 1 if z > 0 else -z


def half(x):
    """Row of the long wall: the hall is wider in the middle."""
    return 7 if 8 <= x <= LEN - 8 else 6


def lift(x):
    end = min(x, LEN - x)
    return 3 if end < 0 else 2 if end < 4 else 1 if end < 8 else 0


def under_roof(x, d):
    return SKIN[d][0] + lift(x) - 1


def stairs(wood, facing, upside=False):
    return f"{wood}_stairs[facing={facing},half={'top' if upside else 'bottom'},shape=straight]"


# --- ground ---------------------------------------------------------------------------------------------------
def height(x, z):
    """A level yard, pastures that rise to the wood in the north, a bank down to the fjord in the south."""
    away = math.hypot(max(-7 - x, 0, x - 47), max(-21 - z, 0, z - 16))
    h = 3.0 * (fbm2(x, z, 20, seed=8) - 0.45) * min(1, away / 8)
    if z < -21:
        h += 0.28 * (-21 - z)
    if z > 14:
        h -= 0.33 * (z - 14 + 4 * (fbm2(x, 5, 18, seed=3) - 0.5) * min(1, (z - 14) / 8))
    return max(-8, round(h))


def surface(x, y, z):
    if y < WATER:
        return "gravel" if value_noise3(x, y, z, 5, 6) > 0.45 else "sand"
    if z > 18 and y <= WATER + 1:
        return "gravel" if value_noise3(x, 0, z, 4, 7) > 0.4 else "coarse_dirt"
    return "grass_block"


def land(b):
    ground = nature.terrain(b, -18, -36, 58, 46, -9, 0, heightmap=height, depth=2, surface=surface)
    for (x, z), y in ground.items():
        for yy in range(y + 1, WATER + 1):
            b.set(x, yy, z, "water")
        if y < WATER - 1 and hash01(x, 1, z, 25) < 0.3 * (value_noise3(x, 0, z, 6, 26) > 0.66):
            b.set(x, y + 1, z, "seagrass")
    return ground


# --- the hall -------------------------------------------------------------------------------------------------
def walls(b):
    for x in range(0, LEN + 1):
        w = half(x)
        for z in range(row(NORTH, w), row(SOUTH, w) + 1):
            edge = depth(z) == w or x in (0, LEN)
            b.fill(x, -2, z, x, 1, z, RUBBLE if edge else "coarse_dirt")
            if not edge:
                b.set(x, 1, z, "spruce_planks")
            if edge or x in (8, LEN - 8):                        # outer walls, the two partitions
                b.fill(x, 2, z, x, under_roof(x, depth(z)), z, PLANKS)
    for side in (NORTH, SOUTH):
        for a, c, w in ((0, 8, 6), (8, 32, 7), (32, LEN, 6)):
            z, out = row(side, w), row(side, w + 1)
            elements.beam(b, (a, 5, z), (c, 5, z), BEAM)         # the wall plate
            for x in range(a, c + 1, 4):
                b.fill(x, -1, out, x, 1, out, RUBBLE)            # a post, and the prop that rakes against it
                elements.beam(b, (x, 2, out), (x, under_roof(min(max(x, a), c), w + 1), out), POST)
                b.set(x, 1, row(side, w + 2), stairs("cobblestone", "north" if side == SOUTH else "south"))


def roof(b):
    """Each slice across the hall has the same profile; slices near the ends are set higher."""
    for x in range(-3, LEN + 4):
        ends = -x if x < 0 else x - LEN
        for d, (low, high) in SKIN.items():
            reach = 3 if d <= 2 else 2 if d <= 5 else 1          # the verge leans out towards the ridge
            w = half(min(max(x, 0), LEN))
            if ends > reach or d > w + 2:
                continue
            wood = "spruce" if ends == reach or d == 0 or d == w + 2 else "dark_oak"
            for side in (NORTH, SOUTH):
                z, up = row(side, d), "south" if side == NORTH else "north"
                lo, hi = low + lift(x), high + lift(x)
                for y in range(lo, hi):
                    b.set(x, y, z, f"{wood}_planks")
                b.set(x, hi, z, f"{wood}_slab[type={'bottom' if d == 9 else 'top'}]" if d >= 8 else stairs(wood, up))
                if ends == reach > 1:                            # finished underside of the verge
                    b.set(x, lo - 1, z, stairs("spruce", "north" if side == NORTH else "south", True))
    for x, inward in ((-3, 1), (LEN + 3, -1)):                   # the verges cross at the ridge: horns
        y = SKIN[0][1] + lift(x) + 1
        for side in (NORTH, SOUTH):
            out = "south" if side == SOUTH else "north"
            b.set(x, y, row(side, 0), "spruce_planks")
            b.set(x, y, row(side, 1), stairs("spruce", "north" if side == SOUTH else "south", True))
            b.set(x, y + 1, row(side, 1), "spruce_planks")
            b.set(x, y + 1, row(side, 2), stairs("spruce", "north" if side == SOUTH else "south", True))
            b.set(x, y + 2, row(side, 2), stairs("spruce", out))
            b.set(x, y + 3, row(side, 2), "spruce_fence")


def louvre(b):
    """The smoke hole over the hearth, with its own little roof."""
    for x in range(18, 23):
        b.fill(x, 17, 0, x, 18, 1, "air")
        for side in (NORTH, SOUTH):
            z = row(side, 1)
            b.fill(x, 17, z, x, 18, z, "stripped_spruce_log[axis=y]" if x in (18, 20, 22) else "spruce_fence")
            if x in (18, 22):
                b.fill(x, 17, row(side, 0), x, 19, row(side, 0), PLANKS)
    for x in range(17, 24):
        wood = "spruce" if x in (17, 23) else "dark_oak"
        for side in (NORTH, SOUTH):
            up = "south" if side == NORTH else "north"
            for d, y in ((2, 18), (1, 19), (0, 20)):
                b.set(x, y, row(side, d), stairs(wood, up))
        for z in (0, 1):
            b.set(x, 21, z, "spruce_slab[type=bottom]")


def gables(b):
    """Posts, tie beams and a few carved things on the two end walls."""
    for x, out, facing in ((-1, -1, "west"), (LEN + 1, 1, "east")):
        wall = x - out
        for side in (NORTH, SOUTH):
            for d in (2, 6):
                b.fill(x, -1, row(side, d), x, 1, row(side, d), RUBBLE)
                elements.beam(b, (x, 2, row(side, d)), (x, under_roof(x, d), row(side, d)), POST)
            b.set(x, 11, row(side, 1), f"red_wall_banner[facing={facing}]")
            b.set(wall, 4, row(side, 4), "glass_pane")
            b.set(x, 3, row(side, 4), stairs("spruce", "east" if out < 0 else "west", True))
            b.set(x, 5, row(side, 4), "spruce_slab[type=bottom]")
        for y, d in ((7, 5), (13, 2)):
            elements.beam(b, (x, y, row(NORTH, d)), (x, y, row(SOUTH, d)), BEAM)
        for z in (0, 1):
            b.fill(wall, 10, z, wall, 11, z, "spruce_fence")      # the owl hole
            b.set(x, 9, z, stairs("spruce", "east" if out < 0 else "west", True))
            b.fill(x, 14, z, x, under_roof(x, 0), z, "spruce_log[axis=y]")
    # the great door
    for z, hinge in ((0, "left"), (1, "right")):
        elements.door(b, 0, 2, z, "west", wood="dark_oak", hinge=hinge, step="cobblestone")
        b.set(0, 4, z, "spruce_log[axis=z]")
        b.set(-1, 5, z, stairs("spruce", "east", True))
        b.set(-1, 6, z, "spruce_planks")
    for z, s in ((-1, "south"), (2, "north")):
        b.fill(0, 2, z, 0, 4, z, "spruce_log[axis=y]")
        b.set(-1, 5, z, stairs("spruce", "east", True))
        b.set(-1, 4, z, "lantern[hanging=true]")
        b.set(-1, 5, z, "spruce_planks")
        b.set(-1, 1, z, "cobblestone_slab[type=bottom]")


def long_walls(b):
    """Between the posts: a shield cloth, a narrow window, a shield cloth..."""
    for side, facing in ((NORTH, "north"), (SOUTH, "south")):
        for i, a in enumerate(range(0, LEN, 4)):
            x, w = a + 2, half(a + 2)
            if side == SOUTH and a == 12 or side == NORTH and a in (20, 24, 28):
                continue                                         # the porch, the byre
            z, out = row(side, w), row(side, w + 1)
            if i % 2:
                b.set(x, 3, z, "glass_pane")
                b.set(x, 2, out, stairs("spruce", "north" if side == SOUTH else "south", True))
                for k in (-1, 1):
                    b.set(x + k, 3, out, f"dark_oak_trapdoor[facing={facing},half=bottom,open=true]")
            else:
                b.set(x, 4, out, f"{'red' if i % 4 else 'white'}_wall_banner[facing={facing}]")


def porch(b):
    """A gabled porch in front of the south door, x 12 to 16."""
    front = row(SOUTH, 12)
    b.fill(12, -2, 9, 16, 1, front, RUBBLE)
    b.fill(13, 1, 9, 15, 1, front, "spruce_planks")
    b.fill(13, 2, 9, 15, 4, front, "air")
    for x in (12, 16):
        b.fill(x, 2, 9, x, 4, front, PLANKS)
        b.fill(x, 3, 11, x, 4, 11, "spruce_fence")
        elements.beam(b, (x, 2, front), (x, 5, front), POST)
        elements.beam(b, (x, 5, 9), (x, 5, front - 1), BEAM)
    elements.beam(b, (13, 5, front), (15, 5, front), BEAM)
    b.fill(13, 6, front, 15, 7, front, PLANKS)
    b.fill(14, 8, front, 14, 9, front, "spruce_log[axis=y]")
    b.set(14, 7, front + 1, "white_wall_banner[facing=south]")
    for z in range(3, front + 3):
        edge = z == front + 2
        wood = "spruce" if edge else "dark_oak"
        for c, lo, hi in ((3, 5, 5), (2, 6, 7), (1, 8, 9), (0, 10, 11)):
            for x, face in ((14 - c, "east"), (14 + c, "west")):
                for y in range(lo, hi + 1):
                    if y <= SKIN.get(depth(z), (0, 0))[1]:
                        continue                                 # the great roof goes through
                    if y < hi:
                        b.set(x, y, z, f"{wood}_planks")
                    else:
                        b.set(x, y, z, stairs(wood, face) if c else "spruce_slab[type=bottom]")
    for x in (13, 15):
        b.set(x, 4, front, stairs("spruce", "west" if x == 13 else "east", True))
        b.set(x, 2, 10, "barrel[facing=up]") if x == 13 else b.set(x, 2, 10, stairs("spruce", "east"))
    b.set(14, 4, 11, "lantern[hanging=true]")
    b.set(14, 5, 11, "spruce_planks")
    for x in (13, 14, 15):
        b.set(x, 1, front + 1, stairs("cobblestone", "north"))
    elements.door(b, 14, 2, row(SOUTH, 7), "south", wood="dark_oak", frame="spruce")


def byre(b, ground):
    """The winter house of the cattle: low rubble walls, a turf roof, a door into the hall."""
    back = -19
    turf = Material([("grass_block", 3), ("moss_block", 1)], scale=3.0, seed=9, grain=0.1)
    b.fill(21, -2, back, 31, 1, -8, RUBBLE)
    b.fill(22, 1, back + 1, 30, 1, -8, Material([("coarse_dirt", 2), ("packed_mud", 2)], seed=3))
    b.fill(22, 2, back + 1, 30, 5, -10, "air")
    b.fill(22, 2, -9, 30, 4, -8, "air")
    for x in (21, 31):
        b.fill(x, 2, back, x, 3, -8, RUBBLE)
        b.fill(x, 4, back, x, 4, -8, PLANKS)
        elements.beam(b, (x, 5, back), (x, 5, -8), BEAM)
    b.fill(21, 2, back, 31, 3, back, RUBBLE)
    for c in range(0, 6):
        for x in {26 - c, 26 + c}:
            b.fill(x, 4, back, x, 10 - c, back, PLANKS)
    elements.beam(b, (21, 5, back), (31, 5, back), BEAM)
    for x in (21, 24, 28, 31):                                   # posts in front of the rubble
        b.fill(x, -1, back - 1, x, 1, back - 1, RUBBLE)
        elements.beam(b, (x, 2, back - 1), (x, 10 - abs(x - 26), back - 1), POST)
    b.fill(26, 7, back, 26, 8, back, "spruce_fence")
    for x, out in ((21, 20), (31, 32)):
        for z in (-12, -16):
            b.set(x, 4, z, "glass_pane")
        for z in (-14, -18):
            b.fill(out, -1, z, out, 1, z, RUBBLE)
            elements.beam(b, (out, 2, z), (out, 4, z), POST)
    for z in range(back - 2, -2):
        edge = z == back - 2
        for c in range(0, 7):
            y = 11 - c
            if y <= SKIN.get(depth(z), (0, 0))[1]:
                continue
            for x in {26 - c, 26 + c}:
                b.set(x, y, z, "spruce_planks" if edge else turf)
                if c < 5 and z > back and y - 1 > SKIN.get(depth(z), (0, 0))[1]:
                    b.set(x, y - 1, z, "spruce_planks")
                elif edge and c < 6:
                    b.set(x, y - 1, z, stairs("spruce", "west" if x < 26 else "east", True))
                if not edge and hash01(x, y, z, 31) < 0.22:
                    b.set(x, y + 1, z, "short_grass" if hash01(x, y, z, 32) < 0.75 else "oxeye_daisy")
    elements.door(b, 26, 2, back, "north", wood="spruce", step="cobblestone", frame="spruce")
    elements.door(b, 26, 2, row(NORTH, 7), "north", wood="spruce", frame="spruce")
    # stalls on both sides of the passage
    for x0, x1, gate in ((22, 24, 24), (28, 30, 28)):
        for z in (-17, -13, -9):
            b.fill(x0, 2, z, x1, 2, z, "spruce_fence")
            b.fill(gate, 2, z, gate, 7, z, "spruce_log[axis=y]")
        for z in (-15, -11):
            b.fill(gate, 2, z - 1, gate, 2, z + 1, "spruce_fence")
            b.set(gate, 2, z, f"spruce_fence_gate[facing={'east' if x0 == 22 else 'west'}]")
            outer = x0 if x0 == 22 else x1
            b.set(outer, 2, z - 1, "hay_block[axis=y]")
            b.set(outer, 2, z + 1, "water_cauldron[level=3]")
        b.set(x0 if x0 == 22 else x1, 2, -18, "hay_block[axis=x]")
        b.set(x0 + 1, 2, -18, "hay_block[axis=x]" if x0 == 22 else "barrel[facing=up]")
        b.set(x0 + 1, 2, -8, "composter" if x0 == 22 else "barrel[facing=up]")
    for z in (-17, -13, -9):
        elements.beam(b, (24, 8, z), (28, 8, z), BEAM)
    for z in (-13, -17):
        b.set(26, 7, z, "lantern[hanging=true]")


def inside(b):
    # posts, plates and ties carry the great roof
    for side in (NORTH, SOUTH):
        elements.beam(b, (9, 10, row(side, 3)), (LEN - 9, 10, row(side, 3)), BEAM)
        for x in range(12, LEN - 8, 4):
            elements.beam(b, (x, 2, row(side, 3)), (x, 9, row(side, 3)), POST)
            elements.beam(b, (x, 6, row(side, 4)), (x, 6, row(side, 6)), BEAM)
    for x in range(12, LEN - 8, 4):
        elements.beam(b, (x, 8, row(NORTH, 2)), (x, 8, row(SOUTH, 2)), BEAM)
        if x != 20:                                              # the pot hangs there
            for z in (0, 1):
                b.set(x, 7, z, "iron_chain[axis=y]")
                b.set(x, 6, z, "lantern[hanging=true]")

    # the partitions: an open doorway to the entry, a small door to the chamber
    b.fill(8, 2, 0, 8, 4, 1, "air")
    for z in (-1, 2):
        elements.beam(b, (8, 2, z), (8, 4, z), POST)
    for x in (8, LEN - 8):
        elements.beam(b, (x, 5, -6), (x, 5, 7), BEAM)
        for side in (NORTH, SOUTH):
            elements.beam(b, (x, 2, row(side, 3)), (x, 9, row(side, 3)), POST)
        elements.beam(b, (x, 10, row(NORTH, 3)), (x, 10, row(SOUTH, 3)), BEAM)
    elements.door(b, LEN - 8, 2, -5, "west", wood="dark_oak")

    # the long fire
    b.fill(14, 1, -1, 26, 1, 2, Material([("cobblestone", 2), ("stone_bricks", 2), ("andesite", 1)], seed=5))
    for x in range(15, 26):
        for z in (0, 1):
            b.set(x, 0, z, "cobblestone")
            b.set(x, 1, z, "campfire[facing=east,lit=true]" if x % 5 else "polished_andesite")
    for z in (0, 1):                                             # a pot over the fire
        b.fill(20, 5, z, 20, 7, z, "iron_chain[axis=y]")
        b.set(20, 4, z, "cauldron")

    # tables and benches between the posts, sleeping benches along the walls
    on_table = ("candle[candles=3,lit=true]", None, "decorated_pot", "cake", None, "candle[candles=2,lit=true]", "flower_pot", None)
    n = 0
    for side, facing, back in ((NORTH, "north", "south"), (SOUTH, "south", "north")):
        for a in range(8, LEN - 8, 4):
            door = side == SOUTH and a == 12 or side == NORTH and a == 24
            if not door and 12 <= a < 28:
                for x in (a + 1, a + 2, a + 3):
                    b.set(x, 2, row(side, 3), "dark_oak_slab[type=top]")
                    b.set(x, 2, row(side, 4), stairs("spruce", facing))
                    thing = on_table[n % len(on_table)]
                    n += 1
                    if thing:
                        b.set(x, 3, row(side, 3), thing)
            if door:
                continue
            z = row(side, 6)
            kind = (a // 4 + (side == SOUTH)) % 3
            if kind == 2:                                        # chests, barrels, a loom
                for x, s in ((a + 1, "barrel[facing=up]"), (a + 2, "loom[facing=%s]" % back), (a + 3, "barrel[facing=up]")):
                    b.set(x, 2, z, s)
                b.set(a + 1, 3, z, "decorated_pot")
            else:                                                # a bed of planks under furs
                b.set(a + 1, 2, z, f"{'red' if kind else 'brown'}_bed[facing=east,part=foot]")
                b.set(a + 2, 2, z, f"{'red' if kind else 'brown'}_bed[facing=east,part=head]")
                b.set(a + 3, 2, z, f"chest[facing={back}]")
    for x, z, c in ((10, 0, "brown"), (11, 0, "brown"), (10, 1, "brown"), (11, 1, "brown"), (28, 0, "red"), (28, 1, "red"), (27, 0, "red"), (27, 1, "red")):
        b.set(x, 2, z, f"{c}_carpet")

    # the high seat, back to the chamber
    b.fill(30, 2, -2, 31, 2, 3, "dark_oak_planks")
    for z in range(-2, 4):
        b.set(29, 2, z, stairs("dark_oak", "east"))
    for z in (0, 1):
        b.set(31, 3, z, stairs("dark_oak", "east"))
        b.set(31, 7, z, "red_wall_banner[facing=west]")
        b.set(30, 3, z, "red_carpet")
    for z in (-1, 2):
        b.fill(31, 3, z, 31, 5, z, "spruce_log[axis=y]")
        b.set(31, 6, z, "bone_block[axis=y]")
    for z in (-2, 3):
        b.set(31, 3, z, "lantern[hanging=false]")

    # the entry: stores on the left and right of the way in
    way = {(x, z) for x in range(1, 8) for z in (0, 1)}
    interiors.furnish(b, 0, -6, 8, 0, 2, "storage", keep=way, seed=3)
    interiors.furnish(b, 0, 1, 8, 7, 2, "workshop", keep=way, hearth=None, seed=4)
    # the chamber
    interiors.furnish(b, LEN - 8, -6, LEN, 1, 2, "bedroom", accent="red", hearth=None, seed=5)
    interiors.furnish(b, LEN - 8, 0, LEN, 7, 2, "living", accent="red", hearth=None, seed=6)
    for (x, y, z), s in list(b.blocks.items()):                  # no books in this house: casks and the loom
        if x > LEN - 8 and s == "minecraft:bookshelf":
            b.set(x, y, z, "barrel[facing=up]" if y == 2 else "decorated_pot" if b.get(x, y - 1, z).startswith("minecraft:barrel") and y == 3 else "air")


# --- by the water ---------------------------------------------------------------------------------------------
def longship():
    """25 long, bow to the west; y = 0 is the water."""
    b = Build("longship")
    n = 11
    for x in range(-n, n + 1):
        t = abs(x) / n
        w = 2 if t < 0.62 else 1 if t < 0.9 else 0
        rail = 1 + round(3.2 * t ** 4)
        keel = -1 if t < 0.7 else 0 if t < 0.9 else 1
        for z in range(-w, w + 1):
            edge = abs(z) == w
            b.set(x, keel, z, "dark_oak_planks")
            for y in range(keel + 1, rail + 1):
                b.set(x, y, z, ("dark_oak_planks" if y == rail else "spruce_planks") if edge else "air")
            if not edge:
                b.set(x, max(0, keel), z, "spruce_planks")
        if t < 0.62:
            for side, facing in ((-1, "north"), (1, "south")):
                if x % 2 == 0:                                   # the shields along the rail
                    b.set(x, rail + 1, side * w, "red_wool" if x % 4 == 0 else "white_wool")
                    b.set(x, rail + 1, side * (w + 1), f"dark_oak_button[face=wall,facing={facing}]")
                else:
                    b.set(x, rail + 1, side * w, "dark_oak_slab[type=bottom]")
            if x % 2 and x not in (-1, 1):
                b.set(x, 1, -1, "spruce_slab[type=bottom]")
                b.set(x, 1, 1, "spruce_slab[type=bottom]")
    # stern with its curl
    b.fill(n, 2, 0, n, 5, 0, "dark_oak_planks")
    b.set(n + 1, 3, 0, stairs("dark_oak", "west", True))
    b.fill(n + 1, 4, 0, n + 1, 6, 0, "dark_oak_planks")
    b.set(n + 1, 7, 0, stairs("dark_oak", "west"))
    b.set(n, 7, 0, "dark_oak_planks")
    b.set(n, 8, 0, stairs("dark_oak", "east"))
    b.set(n - 1, 7, 0, stairs("dark_oak", "east", True))
    # stem with its dragon: a neck that leans out, open jaws, horns and a mane
    b.fill(-n, 2, 0, -n, 5, 0, "dark_oak_planks")
    b.set(-n - 1, 3, 0, stairs("dark_oak", "east", True))
    b.fill(-n - 1, 4, 0, -n - 1, 9, 0, "dark_oak_planks")
    b.set(-n, 6, 0, stairs("dark_oak", "west"))
    for y in (7, 8, 9):
        b.set(-n, y, 0, "dark_oak_fence")
    b.set(-n - 2, 8, 0, stairs("spruce", "east", True))          # lower jaw
    b.set(-n - 3, 8, 0, "spruce_slab[type=bottom]")
    b.fill(-n - 2, 9, 0, -n - 1, 9, 0, "spruce_planks")          # head
    b.set(-n - 3, 9, 0, "spruce_slab[type=top]")
    b.set(-n - 4, 9, 0, stairs("spruce", "east", True))
    b.set(-n - 2, 10, 0, stairs("spruce", "east"))
    b.set(-n - 1, 10, 0, "spruce_slab[type=bottom]")
    for z, f in ((-1, "north"), (1, "south")):
        b.set(-n - 2, 9, z, f"polished_blackstone_button[face=wall,facing={f}]")
        b.set(-n - 1, 9, z, f"spruce_stairs[facing={'south' if z < 0 else 'north'},half=top]")
        b.set(-n - 1, 10, z, "spruce_fence")
    # mast, yard and a sail that takes the wind
    b.fill(1, 0, 0, 1, 13, 0, "stripped_spruce_log[axis=y]")
    b.set(1, 14, 0, "spruce_fence")
    b.set(1, 15, 0, "red_banner[rotation=12]")
    for z in range(-5, 6):
        b.set(0, 12, z, "stripped_dark_oak_log[axis=z]")
        for y in range(5, 12):
            belly = 1 if 6 <= y <= 10 and abs(z) < 5 else 0
            b.set(-belly, y, z, "red_wool" if abs(z) in (0, 1, 4, 5) else "white_wool")
    b.set(7, 1, 0, "barrel[facing=up]")
    b.set(6, 1, 0, "chest[facing=west]")
    b.set(-6, 1, 0, "barrel[facing=up]")
    b.set(8, 1, 0, "lantern[hanging=false]")
    return b


def harbour(b, ground):
    deck = WATER + 2
    for z in range(22, 34):
        for x in range(33, 36):
            b.set(x, deck, z, "spruce_planks" if hash01(x, 0, z, 3) < 0.7 else "stripped_spruce_wood[axis=x]")
            for y in range(deck + 1, deck + 4):
                b.set(x, y, z, "air")
    for x in range(29, 40):
        for z in (32, 33):
            b.set(x, deck, z, "spruce_planks")
    for x, z in ((32, 25), (36, 25), (32, 29), (36, 29), (28, 33), (40, 33), (28, 32), (40, 32)):
        b.fill(x, ground[(x, z)] + 1, z, x, deck + 1, z, "spruce_log[axis=y]")
    for x, z in ((32, 25), (36, 29), (28, 33), (40, 33)):
        b.set(x, deck + 2, z, "lantern[hanging=false]")
    b.set(30, deck + 1, 32, "barrel[facing=up]")
    b.set(31, deck + 1, 32, "barrel[facing=up]")
    b.set(38, deck + 1, 32, "chest[facing=south]")
    for (x, y, z), s in longship().blocks.items():
        if not (s == "minecraft:air" and y + WATER < WATER):
            b.blocks[(x + 35, y + WATER, z + 37)] = s


def runestone(b, x, z, ground):
    y = ground[(x, z)] + 1
    b.fill(x, y - 2, z, x + 1, y + 2, z, "andesite")
    b.set(x, y + 1, z, "chiseled_stone_bricks")
    b.set(x + 1, y + 2, z, "chiseled_stone_bricks")
    b.set(x + 1, y, z, "mossy_cobblestone")
    b.set(x, y + 3, z, "andesite_slab[type=bottom]")
    b.set(x + 1, y + 3, z, "andesite_stairs[facing=west,half=bottom]")
    for dx, dz, s in ((-1, 0, "mossy_cobblestone_slab"), (2, 0, "cobblestone_slab"), (0, 1, "mossy_cobblestone_slab"), (1, -1, "cobblestone_slab")):
        b.set(x + dx, ground[(x + dx, z + dz)] + 1, z + dz, s + "[type=bottom]")


def drying_rack(b, x, z, length, ground):
    """Split cod on a pole, two rows."""
    y = max(ground[(x + i, z + k)] for i in range(length) for k in (0, 2)) + 3
    for k in (0, 2):
        for i in range(length):
            if i in (0, length - 1):
                b.fill(x + i, ground[(x + i, z + k)] + 1, z + k, x + i, y, z + k, "spruce_fence")
            b.set(x + i, y + 1, z + k, "spruce_fence")
            if 0 < i < length - 1:
                b.set(x + i, y, z + k, "pale_oak_trapdoor[facing=south,half=top,open=true]")


def yard(b, ground):
    nature.trail(b, [(-2, 0), (-8, 2), (-10, 9), (-3, 15), (8, 18), (14, 17)], ground, 3, seed=2)
    nature.trail(b, [(14, 15), (15, 18), (24, 20), (34, 21), (34, 23)], ground, 3, seed=3)
    nature.trail(b, [(-8, 2), (-13, -1), (-18, 0)], ground, 3, seed=4)
    nature.trail(b, [(26, -21), (26, -25), (14, -26), (2, -22), (-8, -12), (-9, 0)], ground, 2, seed=5)
    runestone(b, -8, 16, ground)
    drying_rack(b, 14, 23, 7, ground)
    props.woodpile(b, 18, 1, 10, "south", "spruce", 5, 2, seed=2)
    props.bench(b, 30, 1, 10, "south", "spruce", 2)
    props.cart(b, -6, 1, -9, "south", load="hay", seed=5)
    props.fence_line(b, [(36, -12), (46, -12), (46, -22), (36, -22), (36, -12)], ground, gates=[(36, -17)], seed=3)
    for x, y, z in ((44, 0, -20), (45, 0, -20), (44, 0, -19), (44, 1, -20)):
        b.set(x, ground[(x, z)] + 1 + y, z, "hay_block[axis=y]")
    b.set(38, ground[(38, -20)] + 1, -20, "water_cauldron[level=3]")
    props.campfire_ring(b, 44, ground[(44, 17)] + 1, 17, seed=2)
    props.lamp_post(b, -7, ground[(-7, 5)] + 1, 5, "hanging", facing="west")
    props.lamp_post(b, 20, ground[(20, 17)] + 1, 17, "hanging", facing="south")
    props.lamp_post(b, 31, ground[(31, 22)] + 1, 22, "hanging", facing="east")


def wild(b, ground):
    nature.boulders(b, 50, 22, ground, 2.8, 4, seed=3)
    nature.boulders(b, -13, 26, ground, 2.4, 4, seed=8)
    nature.boulders(b, 10, 27, ground, 1.6, 3, seed=6)
    nature.boulders(b, -14, -18, ground, 2.6, 4, seed=9)
    nature.fallen_log(b, -14, ground[(-14, 12)] + 1, 12, "spruce", 5, "south", seed=5)
    for x, z, kind, size in ((-13, -10, "spruce", "large"), (53, 4, "spruce", "large"), (54, 13, "birch", "medium"),
                             (12, -18, "birch", "medium"), (8, -20, "birch", "small"), (51, -6, "pine", "medium")):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind, size=size, seed=x * 3 + z)
    keep = {(x, z) for x, z in ground if z > -25 and x < 49 or z > 2}
    keep |= {(x + i, z + j) for x, z in ground if "path" in b.get(x, ground[(x, z)], z) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    nature.woods(b, ground, ("spruce", "spruce", "pine"), 0.6, ("small", "medium", "medium", "large"), keep=keep, clearings=0.2, seed=9)
    nature.undergrowth(b, ground, 0.16, flowers=("oxeye_daisy", "lily_of_the_valley"), seed=5)


def make_nordic_longhouse():
    b = Build("nordic_longhouse")
    ground = land(b)
    walls(b)
    roof(b)
    louvre(b)
    gables(b)
    long_walls(b)
    porch(b)
    byre(b, ground)
    inside(b)
    harbour(b, ground)
    yard(b, ground)
    wild(b, ground)
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_nordic_longhouse, "nordic_longhouse")
