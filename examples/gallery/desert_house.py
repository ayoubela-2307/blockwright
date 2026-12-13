"""Request (vague): "A desert house with terraces." Direct mode, references/styles/desert.md.
Choices: stacked adobe boxes climbing from a walled courtyard to a wind tower, every roof a terrace that is lived on.
Outside stairs join them: courtyard, lounge under a striped awning, dinner on the kitchen roof, beds under the stars,
and the tower's lookout, whose own stair also serves every storey indoors. Cream sandstone, one wing in mud brick,
terracotta bands; teal doors and lattices and orange cloth are the accents. Around it: dunes, date palms, an
irrigated garden, a well. Needs Minecraft 26.3 (wool slabs and stairs for the awnings and cushions)."""
from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, props
from mcbuild.noise import hash01, value_noise3

CREAM, MUD = "white_concrete", "brown_concrete"          # placeholders, painted at the end
BAND, TRIM, COPING = "terracotta", "cut_sandstone", "smooth_sandstone_slab[type=bottom]"
TEAL, WOOD, BEAM = "warped", "jungle", "stripped_jungle_log"
OUT = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
BACK = {"north": "south", "south": "north", "west": "east", "east": "west"}


def stair(name, back, half="bottom"):
    """`back`: the side of the tall half."""
    return f"{name}_stairs[facing={back},half={half},shape=straight]"


def pot(b, x, y, z, plant=None):
    """A clay jar, or a potted plant."""
    b.set(x, y, z, f"potted_{plant}" if plant else "decorated_pot[facing=north]")


# --- pieces of adobe ---------------------------------------------------------------------------

def lattice(b, x, y, z, facing, height=2, frame=False):
    """A narrow opening closed by a teal lattice set deep in the wall, a sill below; frame: a thick stone surround."""
    dx, dz = OUT[facing]
    b.fill(x, y, z, x, y + height - 1, z, f"{TEAL}_trapdoor[facing={facing},half=bottom,open=true]")
    b.set(x + dx, y - 1, z + dz, stair("smooth_sandstone", BACK[facing], "top"))
    if frame:                                            # cheeks one block proud: a thick wall
        for s in (-1, 1):
            b.fill(x + dx + s * abs(dz), y - 1, z + dz + s * abs(dx),
                   x + dx + s * abs(dz), y + height - 1, z + dz + s * abs(dx), TRIM)
            b.set(x + dx + s * abs(dz), y + height, z + dz + s * abs(dx), COPING)
        b.set(x + dx, y + height, z + dz, TRIM)


def beam_ends(b, x0, z0, x1, z1, y, sides):
    """The ends of the roof beams, every second block."""
    for side in sides:
        dx, dz = OUT[side]
        if dz:
            z = z0 - 1 if side == "north" else z1 + 1
            cells = [(x, z) for x in range(x0 + 1, x1, 2)]
        else:
            x = x0 - 1 if side == "west" else x1 + 1
            cells = [(x, z) for z in range(z0 + 1, z1, 2)]
        for x, z in cells:
            if b.get(x, y, z) == "minecraft:air":
                b.set(x, y, z, f"{BEAM}[axis={'z' if dz else 'x'}]")


def parapet(b, x0, z0, x1, z1, y, spec, gaps=(), horns=True):
    """One block high, corners raised in steps. gaps: (x, z) cells left open."""
    ring = [(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) if x in (x0, x1) or z in (z0, z1)]
    for x, z in ring:
        if (x, z) not in gaps:
            b.set(x, y, z, spec)
    if not horns:
        return
    for x, sx in ((x0, 1), (x1, -1)):
        for z, sz in ((z0, 1), (z1, -1)):
            if (x, z) in gaps:
                continue
            b.set(x, y + 1, z, spec)
            b.set(x, y + 2, z, COPING)
            for cx, cz, back in ((x + sx, z, "west" if sx > 0 else "east"), (x, z + sz, "north" if sz > 0 else "south")):
                if (cx, cz) not in gaps:
                    b.set(cx, y + 1, cz, stair("smooth_sandstone", back))


def batter(b, cells, facing):
    """The thick sloping foot of a mud wall."""
    for x, z in cells:
        if b.get(x, 1, z) == "minecraft:air":
            b.set(x, 1, z, stair("mud_brick", BACK[facing]))


def awning(b, x0, z0, x1, z1, y, down, colours=("orange", "white"), posts=True):
    """Striped cloth falling half a block per row towards `down`; y = layer of its high edge."""
    dx, dz = OUT[down]
    depth = (x1 - x0 if dx else z1 - z0) + 1
    for d in range(depth):
        half = 2 * y + 1 - d
        kind, yy = ("top" if half % 2 else "bottom"), half // 2
        for i in range((z1 - z0 if dx else x1 - x0) + 1):
            x = (x0 + d if dx > 0 else x1 - d) if dx else x0 + i
            z = z0 + i if dx else (z0 + d if dz > 0 else z1 - d)
            b.set(x, yy, z, f"{colours[i % 2]}_wool_slab[type={kind}]")
            edge = i in (0, z1 - z0 if dx else x1 - x0)
            if posts and edge and d in (0, depth - 1):
                low = yy - 1
                while low > y - 8 and b.get(x, low, z) == "minecraft:air":
                    b.set(x, low, z, f"{WOOD}_fence")
                    low -= 1


# --- the house ---------------------------------------------------------------------------------

def dunes(b):
    """Flat where people live, dunes rising to the north-east and at the edges."""
    def height(x, z):
        away = max(-3 - x, x - 26, z - 25, -6 - z, 0)
        crest = value_noise3(x + 0.6 * z, 0, z * 0.5, 9, 11)
        return round(min(4, away * (0.1 + 0.75 * max(0, crest - 0.25))))
    return nature.terrain(b, -11, -13, 35, 33, 0, 1, surface="sand", under="sandstone", fill="sandstone", heightmap=height)


def main_floor(b):
    """x 0..20, z 0..10: floor at 1, terrace at 6; an arcade carries the terrace two blocks further south."""
    b.fill(0, -2, 0, 20, 1, 10, "mud_bricks")
    b.fill(1, 1, 1, 19, 1, 9, "terracotta")
    b.fill(0, 2, 0, 20, 12, 10, "air")
    b.walls(0, 2, 0, 20, 5, 10, CREAM)
    b.walls(0, 2, 0, 20, 2, 10, MUD)
    b.fill(12, 2, 1, 12, 5, 9, CREAM)
    b.fill(0, 6, 0, 20, 6, 12, "smooth_sandstone")
    for x in range(0, 13):                               # the arcade
        if x % 4 == 0:
            b.fill(x, 2, 12, x, 5, 12, CREAM)
            b.set(x, 2, 12, "mud_bricks")
            b.set(x, 5, 11, f"{BEAM}[axis=z]")
        else:
            b.set(x, 5, 12, "smooth_sandstone_slab[type=top]" if x % 4 == 2 else
                  stair("smooth_sandstone", "west" if x % 4 == 1 else "east", "top"))
    b.fill(0, 6, 12, 12, 6, 12, BAND)                    # the band below the parapets
    b.fill(0, 6, 0, 0, 6, 11, BAND)
    b.fill(1, 6, 0, 7, 6, 0, BAND)
    for x in (3, 6, 9, 14, 17):                          # ceiling beams
        b.fill(x, 5, 1, x, 5, 9, f"{BEAM}[axis=z]")


def kitchen_wing(b):
    """x 13..22, z 11..20, one step lower and in mud: floor at 1, terrace at 5."""
    b.fill(13, -2, 11, 22, 1, 20, "mud_bricks")
    b.fill(14, 1, 11, 21, 1, 19, "smooth_sandstone")
    b.fill(13, 2, 11, 22, 4, 20, "air")
    for x in (13, 22):
        b.fill(x, 2, 11, x, 4, 20, MUD)
    b.fill(21, 2, 10, 22, 4, 10, MUD)
    b.fill(13, 2, 20, 22, 4, 20, MUD)
    b.fill(13, 5, 11, 22, 5, 20, "smooth_sandstone")
    for x in (13, 22):
        b.fill(x, 5, 11, x, 5, 20, BAND)
    b.fill(13, 5, 20, 22, 5, 20, BAND)
    for z in (13, 16):
        b.fill(14, 4, z, 21, 4, z, f"{BEAM}[axis=x]")


def upper_floor(b):
    """x 8..20, z 0..8: floor at 6, roof at 11."""
    b.fill(9, 6, 1, 19, 6, 7, f"{WOOD}_planks")
    b.walls(8, 7, 0, 20, 10, 8, CREAM)
    b.fill(15, 7, 1, 15, 10, 7, CREAM)
    b.fill(8, 11, 0, 20, 11, 8, "smooth_sandstone")
    b.walls(8, 11, 0, 20, 11, 8, BAND)
    for x in (11, 13, 17):
        b.fill(x, 10, 1, x, 10, 7, f"{BEAM}[axis=z]")


RING = [(19, 1)] + [(19, z) for z in (0, -1, -2, -3)] + [(x, -3) for x in (20, 21, 22, 23)] \
    + [(23, z) for z in (-2, -1, 0, 1)] + [(x, 1) for x in (22, 21, 20)]
CLIMB = {(19, 0): "north", (19, -2): "north", (21, -3): "east", (23, -2): "south", (23, 0): "south"}


def wind_tower(b):
    """x 18..24, z -4..2. One turn of the stair per storey; a lookout open to the wind at 16, roof at 20."""
    b.fill(18, -2, -4, 24, 1, 2, "mud_bricks")
    b.fill(19, 2, -3, 23, 19, 1, "air")
    b.walls(18, 2, -4, 24, 19, 2, CREAM)
    b.walls(18, 2, -4, 24, 2, 2, MUD)
    b.fill(20, 2, -2, 22, 15, 0, CREAM)                  # the core
    b.fill(19, 16, -3, 23, 16, 1, "terracotta")
    for x, z in ((20, -3), (21, -3), (22, -3), (23, -3), (23, -2), (23, -1), (23, 0)):
        b.set(x, 16, z, "air")                           # the stairwell
    for storey in (1, 6, 11):
        h = storey
        for x, z in RING:
            if (x, z) in CLIMB:
                h += 1
                b.set(x, h, z, stair("smooth_sandstone", CLIMB[(x, z)]))
            else:
                b.set(x, h, z, "smooth_sandstone")
            if storey == 1 and h > 2:
                b.fill(x, 2, z, x, h - 1, z, CREAM)      # nothing hollow under the first flight
        for x, z, up in ((20, -1, 3), (22, -1, 6)):      # lamps in niches of the core
            b.set(x, storey + up, z, "lantern[hanging=false]")
    for x, z in ((20, -2), (21, -2), (22, -2), (22, -1)):
        b.set(x, 17, z, f"{WOOD}_fence")

    b.walls(18, 16, -4, 24, 16, 2, BAND)
    for x, z, back in ((18, -5, "south"), (24, -5, "south"), (25, -4, "west"), (25, 2, "west"), (17, -4, "east"), (24, 3, "north")):
        top = 11 if (x, z) in ((24, -5), (25, -4)) else 8                      # buttresses lean on the corners
        b.fill(x, 1, z, x, top, z, CREAM)
        b.set(x, top + 1, z, stair("smooth_sandstone", back))
    for i in (1, 3, 5):                                  # three tall slots on each side
        for x, z in ((18 + i, -4), (18 + i, 2), (18, -4 + i), (24, -4 + i)):
            b.fill(x, 17, z, x, 19, z, "air")
            b.set(x, 17, z, "sandstone_wall")
    b.fill(18, 20, -4, 24, 20, 2, "smooth_sandstone")
    elements.trim(b, 18, -4, 24, 2, 20, "smooth_sandstone")
    parapet(b, 18, -4, 24, 2, 21, CREAM)
    b.set(21, 19, -1, "lantern[hanging=true]")
    beam_ends(b, 18, -4, 24, 2, 15, ("north", "east", "south", "west"))
    b.set(21, 21, -1, "smooth_sandstone")                # a mast and its pennant
    b.fill(21, 22, -1, 21, 25, -1, f"{WOOD}_fence")
    b.set(22, 25, -1, "orange_wool")
    b.set(23, 25, -1, "orange_wool_slab[type=top]")


def outside_stairs(b):
    """Courtyard to lounge, lounge to kitchen roof, lounge to the upper roof."""
    for i in range(5):                                   # x 11..12, climbing north to the arcade roof
        z, y = 18 - i, 2 + i
        b.fill(11, y, z, 12, y, z, stair("smooth_sandstone", "north"))
        if y > 2:
            b.fill(11, max(2, y - 1 if z == 14 else 2), z, 12, y - 1, z, CREAM)
    b.fill(11, 6, 13, 12, 6, 13, "smooth_sandstone")
    b.fill(15, 6, 11, 16, 6, 11, stair("smooth_sandstone", "north"))
    for i in range(5):                                   # x 6..7, climbing north along the upper floor
        z, y = 8 - i, 7 + i
        b.fill(6, y, z, 7, y, z, stair("smooth_sandstone", "north"))
        if i:
            b.fill(6, 7, z, 7, y - 1, z, CREAM)
    b.fill(6, 7, 2, 7, 10, 3, CREAM)
    b.fill(6, 11, 2, 7, 11, 3, BAND)
    b.fill(6, 7, 3, 6, 8, 3, "air")                      # a niche for jars under the landing
    pot(b, 6, 7, 3)


def roofs_edges(b):
    up = {(11, 12), (12, 12)}
    parapet(b, 0, 0, 12, 12, 7, CREAM, gaps=up | {(x, z) for x in range(8, 13) for z in range(0, 12)})
    b.fill(17, 7, 10, 20, 7, 10, CREAM)
    b.fill(13, 7, 10, 14, 7, 10, CREAM)
    b.fill(20, 7, 9, 20, 7, 10, CREAM)
    parapet(b, 13, 10, 22, 20, 6, MUD, gaps={(x, 10) for x in range(13, 23)} | {(13, 11), (22, 10)})
    tower = {(x, z) for x in range(18, 25) for z in range(-4, 3)}
    parapet(b, 8, 0, 20, 8, 12, CREAM, gaps=tower | {(8, 2), (8, 3)})


def openings(b):
    for x in (2, 10):
        lattice(b, x, 3, 10, "south")
    for z in (3, 7):
        lattice(b, 0, 3, z, "west", frame=True)
    for x in (9, 15):
        lattice(b, x, 3, 0, "north", frame=x == 15)
    lattice(b, 20, 3, 5, "east")
    for z in (13, 16):
        lattice(b, 22, 3, z, "east", height=1)
    for x in (16, 19):
        lattice(b, x, 3, 20, "south", height=1)
    for x in (10, 13):
        lattice(b, x, 8, 0, "north", frame=x == 13)
    for x in (13, 17):
        lattice(b, x, 8, 8, "south", frame=x == 17)
    lattice(b, 20, 8, 5, "east", frame=True)
    for y, side in ((4, "north"), (9, "east"), (8, "north"), (13, "north"), (14, "east"), (4, "east")):
        x, z = (21, -4) if side == "north" else (24, -1)
        lattice(b, x, y, z, side)
    lattice(b, 18, 13, -2, "west")

    door = elements.door
    door(b, 6, 2, 10, "south", wood=TEAL)
    door(b, 5, 2, 0, "north", wood=TEAL, step="mud_brick", frame="stripped_jungle")
    door(b, 12, 2, 5, "west", wood=TEAL)
    door(b, 16, 2, 10, "south", wood=TEAL)
    door(b, 13, 2, 13, "west", wood=TEAL)
    door(b, 11, 7, 8, "south", wood=TEAL, frame="stripped_jungle")
    door(b, 15, 7, 5, "west", wood=TEAL)
    for y in (2, 7, 12):
        door(b, 19, y, 2, "south", wood=TEAL)


def foot(b):
    batter(b, [(-1, z) for z in range(0, 23)], "west")
    batter(b, [(x, -1) for x in range(0, 18) if x != 5], "north")
    batter(b, [(23, z) for z in range(11, 21)], "east")
    batter(b, [(x, 21) for x in range(14, 23)], "south")
    batter(b, [(x, -5) for x in range(18, 25)], "north")
    batter(b, [(25, z) for z in range(-4, 3)], "east")
    batter(b, [(17, z) for z in range(-4, -1)], "west")
    batter(b, [(x, 3) for x in range(21, 25)], "south")
    batter(b, [(21, z) for z in range(4, 10)], "east")


# --- lived-in terraces -------------------------------------------------------------------------

def courtyard(b):
    """x 0..13, z 11..22: paving, a tiled pool, a date palm, an arched gate to the south."""
    b.fill(0, -2, 11, 13, 0, 22, "sandstone")
    for x in range(0, 14):
        for z in range(11, 23):
            if not (x == 13 and z < 21):
                b.set(x, 1, z, "cut_sandstone" if (x + z) % 2 else "smooth_sandstone")
    b.fill(0, 2, 13, 0, 3, 22, CREAM)
    b.fill(0, 2, 22, 13, 3, 22, CREAM)
    b.fill(13, 2, 21, 13, 3, 22, CREAM)
    b.fill(0, 4, 13, 0, 4, 21, COPING)
    b.fill(0, 4, 22, 13, 4, 22, COPING)
    b.fill(13, 4, 21, 13, 4, 22, COPING)
    b.fill(0, 4, 22, 0, 4, 22, CREAM)
    b.set(0, 5, 22, COPING)
    for x in (4, 8):                                     # the gate
        b.fill(x, 2, 22, x, 6, 22, CREAM)
        b.fill(x, 2, 23, x, 5, 23, CREAM)
        b.set(x, 6, 23, stair("smooth_sandstone", "north"))
    b.fill(5, 2, 22, 7, 4, 22, "air")
    b.set(5, 4, 22, stair("smooth_sandstone", "west", "top"))
    b.set(7, 4, 22, stair("smooth_sandstone", "east", "top"))
    b.fill(5, 5, 22, 7, 5, 22, CREAM)
    b.fill(4, 6, 22, 8, 6, 22, BAND)
    b.fill(4, 7, 22, 8, 7, 22, COPING)
    b.set(6, 7, 22, "smooth_sandstone")
    b.set(6, 8, 22, COPING)
    b.set(6, 4, 22, "lantern[hanging=true]")
    b.fill(5, 1, 23, 7, 1, 23, stair("smooth_sandstone", "north"))

    b.fill(3, -1, 14, 9, 1, 19, TRIM)                    # the pool
    for x in range(3, 10):
        for z in range(14, 20):
            if x in (3, 9) or z in (14, 19):
                b.set(x, 1, z, "cyan_terracotta" if (x + z) % 2 else "orange_terracotta")
    b.fill(4, -1, 15, 8, -1, 18, "light_blue_terracotta")
    b.fill(4, 0, 15, 8, 1, 18, "water")
    b.fill(6, 0, 16, 6, 0, 17, "sea_lantern")
    b.set(4, 2, 18, "lily_pad")
    b.set(8, 2, 15, "lily_pad")
    b.set(5, 2, 18, "lily_pad")

    b.fill(1, 1, 20, 3, 1, 21, "grass_block")            # beds with the palm
    b.fill(10, 1, 20, 12, 1, 21, "grass_block")
    for x, z, plant in ((1, 20, "fern"), (3, 21, "orange_tulip"), (3, 20, "orange_tulip"), (1, 21, "fern"), (10, 21, "orange_tulip"),
                        (11, 20, "fern"), (12, 20, "flowering_azalea"), (12, 21, "fern"), (10, 20, "fern")):
        b.set(x, 2, z, plant)
    for z in (15, 16, 17):
        b.set(1, 2, z, stair(WOOD, "west"))
    b.set(1, 2, 14, "barrel[facing=up]")
    pot(b, 1, 3, 14, "cactus")
    pot(b, 1, 2, 18)
    pot(b, 1, 2, 13)
    pot(b, 10, 2, 18, "azalea_bush")
    pot(b, 10, 2, 16)
    for x in (2, 6, 10):                                 # lamps in the arcade
        b.set(x, 5, 11, "lantern[hanging=true]")
    b.set(4, 2, 11, stair(WOOD, "north"))
    b.set(8, 2, 11, stair(WOOD, "north"))
    pot(b, 11, 2, 11)


def lounge(b):
    """West terrace, walked at 7: cushions, a rug and a low table in the shade."""
    awning(b, 1, 1, 5, 5, 10, "west")
    for z in (2, 3, 4):
        b.set(1, 7, z, stair("orange_wool" if z % 2 else "white_wool", "west"))
    for x in (2, 3, 4):
        b.set(x, 7, 1, stair("orange_wool" if x % 2 else "white_wool", "north"))
    b.fill(2, 7, 2, 4, 7, 4, "orange_carpet")
    b.set(3, 7, 3, "jungle_slab[type=bottom]")
    for x, z, plant in ((1, 11, "cactus"), (1, 8, None), (1, 9, "dead_bush"), (4, 11, None), (5, 11, "azalea_bush"), (12, 9, "cactus"), (8, 9, None)):
        pot(b, x, 7, z, plant)
    b.set(1, 7, 7, "barrel[facing=up]")
    b.set(1, 8, 7, "lantern[hanging=false]")
    b.set(9, 7, 11, "lantern[hanging=false]")
    b.set(19, 7, 9, "barrel[facing=up]")
    pot(b, 19, 8, 9, "cactus")
    b.set(18, 7, 9, "hay_block[axis=x]")


def dinner_roof(b):
    """Kitchen roof, walked at 6: a long table under a pergola, a clay oven."""
    for x in (15, 20):
        for z in (14, 18):
            b.fill(x, 6, z, x, 8, z, f"{WOOD}_fence")
        b.fill(x, 9, 13, x, 9, 19, f"{BEAM}[axis=z]")
    for z in range(13, 20, 2):
        b.fill(14, 10, z, 21, 10, z, f"{WOOD}_slab[type=bottom]")
    for x, z in ((15, 18), (16, 19), (15, 19), (14, 19), (20, 13), (21, 13), (20, 14), (16, 17), (19, 19)):
        b.set(x, 10, z, "flowering_azalea_leaves[persistent=true]")
    b.fill(17, 6, 15, 18, 6, 17, f"{WOOD}_slab[type=top]")
    for z in (15, 16, 17):
        b.set(16, 6, z, stair(WOOD, "west"))
        b.set(19, 6, z, stair(WOOD, "east"))
    b.set(17, 7, 16, "candle[candles=3,lit=true]")
    b.set(18, 7, 15, "cake")
    b.set(18, 7, 17, "potted_orange_tulip")
    for x in (15, 20):
        b.set(x, 8, 16, "lantern[hanging=true]")
    b.set(21, 6, 12, "smoker[facing=west,lit=true]")
    b.set(21, 7, 12, "mud_brick_wall")
    b.set(21, 6, 11, "mud_bricks")
    b.set(21, 6, 13, "barrel[facing=up]")
    pot(b, 14, 6, 19, "cactus")
    pot(b, 21, 6, 19)
    pot(b, 14, 6, 12)


def star_roof(b):
    """Upper roof, walked at 12: beds under a light canopy for the hot nights, planters, a rug to air."""
    awning(b, 10, 1, 13, 4, 15, "north", colours=("white", "orange"))
    for x in (11, 12):
        b.set(x, 12, 1, "orange_bed[facing=north,part=head]")
        b.set(x, 12, 2, "orange_bed[facing=north,part=foot]")
    b.set(10, 12, 2, "barrel[facing=up]")
    b.set(10, 13, 2, "lantern[hanging=false]")
    b.fill(11, 12, 3, 12, 12, 4, "cyan_carpet")
    b.fill(10, 12, 7, 15, 12, 7, "grass_block")          # a planter along the sunny side
    for x, plant in zip(range(10, 16), ("fern", "flowering_azalea", "orange_tulip", "orange_tulip", "azalea", "fern")):
        b.set(x, 13, 7, plant)
    b.set(9, 12, 7, TRIM)
    b.set(16, 12, 7, TRIM)
    for z in (4, 5):
        b.set(16, 12, z, stair(WOOD, "west"))
    b.set(16, 12, 3, "barrel[facing=up]")
    pot(b, 16, 13, 3, "cactus")
    pot(b, 17, 12, 1)
    pot(b, 19, 12, 7)
    pot(b, 9, 12, 5, "dead_bush")
    b.set(18, 12, 7, "lantern[hanging=false]")


def indoors(b):
    def room(x0, z0, x1, z1, y, kind, seed, **more):
        interiors.furnish(b, x0, z0, x1, z1, y, kind, wood=WOOD, accent="orange", seed=seed, **more)
    b.fill(3, 2, 3, 8, 2, 7, "orange_carpet")
    b.fill(4, 2, 4, 7, 2, 6, "white_carpet")
    for z in range(3, 8):                                # the majlis: low cushions around a rug
        b.set(1, 2, z, stair("cyan_wool" if z % 2 else "orange_wool", "west"))
    for x in (2, 3, 8, 9, 10):
        b.set(x, 2, 9 if x > 3 else 1, stair("orange_wool" if x % 2 else "cyan_wool", "south" if x > 3 else "north"))
    b.fill(5, 2, 5, 6, 2, 5, f"{WOOD}_slab[type=bottom]")
    b.set(1, 2, 1, "barrel[facing=up]")
    pot(b, 1, 3, 1, "azalea_bush")
    pot(b, 1, 2, 9)
    pot(b, 11, 2, 9)
    b.fill(8, 2, 1, 8, 3, 1, "barrel[facing=south]")
    b.fill(10, 2, 1, 11, 3, 1, "bookshelf")
    b.set(9, 2, 1, "barrel[facing=up]")
    b.fill(11, 2, 2, 11, 2, 3, "chest[facing=west]")
    for x, z in ((3, 5), (9, 5), (6, 3)):
        b.set(x, 4, z, "lantern[hanging=true]")
    room(13, 1, 19, 9, 2, "library", 4, hearth=None)
    room(14, 11, 21, 14, 2, "kitchen", 5, hearth="mud_brick")
    room(14, 15, 21, 19, 2, "dining", 6, hearth=None)
    room(9, 1, 14, 7, 7, "bedroom", 7, hearth=None)
    room(16, 1, 19, 7, 7, "bathroom", 8, hearth=None)


# --- around the house --------------------------------------------------------------------------

def date_palm(b, x, y, z, height, lean=(1, 0), seed=0):
    """A slender stem that bends twice and eight arching fronds: lighter than the toolkit's palm beside a house."""
    for k in range(height):
        bend = (k > height * 0.35) + (k > height * 0.7)
        b.set(x + lean[0] * bend, y + k, z + lean[1] * bend, "jungle_wood[axis=y]")
    x, z, top = x + 2 * lean[0], z + 2 * lean[1], y + height

    def leaf(i, j, k):
        if b.get(x + i, top + j, z + k) == "minecraft:air":
            b.set(x + i, top + j, z + k, "jungle_leaves[persistent=true]")
    leaf(0, 0, 0)
    for n, (i, k) in enumerate(((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))):
        long = (3 if i and k else 4) - (hash01(n, seed, 0, 9) < 0.35)
        arch = (0, 0, -1) if i and k else (0, 1, 0, -1)
        for d in range(1, long + 1):
            leaf(i * d, arch[d - 1], k * d)
        leaf(i * long, arch[long - 1] - 1, k * long)
        if i and k:
            leaf(i, 0, 0)
            leaf(i * 2, 0, k)


def outdoors(b, ground):
    for x, z in list(ground):                            # no growth under the house
        if -1 <= x <= 13 and -1 <= z <= 23 or 13 <= x <= 25 and -5 <= z <= 21:
            ground.pop((x, z))
    worn = ("dirt_path", "dirt_path", "coarse_dirt", "sand")
    nature.trail(b, [(6, 24), (6, 27), (3, 30), (2, 33)], ground, 3, mix=worn, stones="sandstone", seed=2)
    nature.trail(b, [(4, 26), (-3, 25), (-5, 16), (-5, 4), (-4, -5), (4, -3)], ground, 2, mix=worn, stones=None, seed=3)
    nature.trail(b, [(8, 26), (17, 25), (26, 22)], ground, 2, mix=worn, stones=None, seed=4)
    path = {c for c in ground if b.get(c[0], ground[c], c[1])[10:] in ("dirt_path", "coarse_dirt")}

    awning(b, 3, -3, 7, -1, 5, "north")                  # shade at the back door
    b.fill(5, 1, -1, 5, 1, -1, stair("mud_brick", "south"))
    props.crates(b, 9, 1, -3, 4, seed=3)
    props.well(b, -7, ground[(-7, -8)] + 1, -8, wood=WOOD, stone="cut_sandstone", seed=1)

    for x in range(25, 34):                              # the irrigated garden, on its own soil
        for z in range(6, 19):
            if (x, z) in ground:
                b.fill(x, 1, z, x, 6, z, "air")
                b.fill(x, -1, z, x, 0, z, "sandstone")
                b.set(x, 0, z, "grass_block" if hash01(x, 0, z, 4) < 0.7 else "coarse_dirt")
                ground[(x, z)] = 0
    props.garden_bed(b, 27, 8, 32, 14, 0, wood=WOOD, seed=3)
    props.scarecrow(b, 26, 1, 16, facing="west")

    for x, z in ((9, 28), (-7, 24), (-3, 11), (-2, -6), (20, 23), (24, 5), (14, -7)):
        if (x, z) in ground and (x, z) not in path:      # clay lamps along the way round
            b.set(x, ground[(x, z)] + 1, z, "mud_brick_wall")
            b.set(x, ground[(x, z)] + 2, z, "lantern[hanging=false]")

    def soil(cx, cz, r):
        """Grass where water seeps at the foot of the palms."""
        for (x, z), y in ground.items():
            if ((x - cx) ** 2 + (z - cz) ** 2) ** 0.5 < r + 1.6 * (value_noise3(x, 0, z, 3, 8) - 0.5) and (x, z) not in path:
                b.set(x, y, z, "grass_block")
    for x, z, tall, lean, seed in ((-7, 2, 12, (0, 1), 2), (-6, -3, 7, (0, -1), 5), (30, 17, 10, (1, 0), 7), (28, 4, 12, (0, -1), 4),
                                   (32, 1, 8, (1, 0), 8), (19, 28, 9, (1, 0), 11), (23, 31, 6, (0, 1), 12)):
        soil(x, z, 2.6)
        date_palm(b, x, ground[(x, z)] + 1, z, tall, lean, seed)
    date_palm(b, 11, 2, 21, 8, (0, 1), 3)
    nature.tree(b, 31, ground[(31, 25)] + 1, 25, "acacia", size="small", seed=6)
    rock = Material([("sandstone", 3), ("cut_sandstone", 1), ("smooth_sandstone", 1)], scale=2, seed=5)
    nature.boulders(b, 12, -10, ground, 2.4, 4, seed=5, palette=rock)
    nature.boulders(b, 31, -8, ground, 2.8, 4, seed=8, palette=rock)
    nature.undergrowth(b, ground, 0.35, flowers=("orange_tulip", "azure_bluet"), seed=5, keep=path)

    for (x, z), y in ground.items():                     # dry plants in drifts, a few cactuses
        if (x, z) in path or b.get(x, y, z) != "minecraft:sand" or b.get(x, y + 1, z) != "minecraft:air":
            continue
        v = hash01(x, 1, z, 21)
        if v < 0.02 and all(b.get(x + dx, yy, z + dz) == "minecraft:air" for dx, dz in OUT.values() for yy in range(y + 1, y + 5)) \
                and (x < -2 or z < -6 or z > 26 or x > 27):
            tall = 1 + int(hash01(x, 2, z, 21) * 3)
            b.fill(x, y + 1, z, x, y + tall, z, "cactus")
            b.set(x, y + tall + 1, z, "cactus_flower")
        elif v < max(0, 0.9 * (value_noise3(x, 0, z, 5, 22) - 0.5)):
            b.set(x, y + 1, z, "dead_bush" if v < 0.03 else "tall_dry_grass" if v < 0.1 else "short_dry_grass")


def make_desert_house():
    b = Build("desert_house")
    ground = dunes(b)
    main_floor(b)
    kitchen_wing(b)
    upper_floor(b)
    courtyard(b)
    wind_tower(b)
    outside_stairs(b)
    roofs_edges(b)
    openings(b)
    beam_ends(b, 0, 0, 20, 12, 5, ("west",))
    beam_ends(b, 0, 0, 18, 10, 5, ("north",))
    beam_ends(b, 0, 0, 12, 12, 5, ("south",))
    beam_ends(b, 13, 11, 22, 20, 4, ("east", "south"))
    beam_ends(b, 8, 0, 20, 8, 10, ("south", "east"))
    beam_ends(b, 8, 0, 18, 8, 10, ("north",))
    foot(b)
    paint.weather(b, CREAM, ["smooth_sandstone", "cut_sandstone", "sandstone"], seed=3)
    paint.weather(b, MUD, ["packed_mud", "mud_bricks"], seed=4)
    indoors(b)
    lounge(b)
    dinner_roof(b)
    star_roof(b)
    outdoors(b, ground)
    light.brighten(b)
    physics.mend(b)
    return b


if __name__ == "__main__":
    run(make_desert_house, "desert_house")
