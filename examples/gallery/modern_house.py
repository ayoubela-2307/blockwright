"""Request (vague): "A cozy modern house." Direct mode, references/styles/modern.md.
Choices: two crossed volumes. A low bar of warm white and glass under a roof garden; over it a timber house
with a dark gable, carried 4 blocks out on both sides: it shelters the front door (north) and the terrace
(south). One white chimney serves a fire in the living room and one in the bedroom. Outside: a deck with a pool, a
sunken fire pit, a carport with solar panels and a mint estate car. Honey oak, warm white, dark grey; green is the accent."""
from _common import run

from mcbuild import Build, elements, interiors, light, nature, physics, props, roofs
from mcbuild.noise import hash01, value_noise3

WHITE, BRICK, DARK, TILES = "smooth_quartz", "quartz_bricks", "gray_concrete", "deepslate_tiles"
GLASS, FLOOR, CEILING = "glass_pane", "spruce_planks", "oak_planks"


def boards(x, y, z):
    """Upright cladding: each board keeps its shade from bottom to top."""
    return ("stripped_jungle_wood" if hash01(x, 0, z, 5) < 0.3 else "stripped_oak_wood") + "[axis=y]"


def stair(wood, back, half="bottom"):
    """`back`: the side of the tall half (the back of a seat)."""
    return f"{wood}_stairs[facing={back},half={half},shape=straight]"


def pendant(b, x, y, z, chain=1):
    """A lantern on `chain` links under the ceiling at y."""
    b.fill(x, y - chain, z, x, y - 1, z, "iron_chain[axis=y]")
    b.set(x, y - chain - 1, z, "lantern[hanging=true]")


def plot(b):
    """Level where people live, rising a little towards the west and the south-east."""
    def height(x, z):
        away = max(-6 - x, x - 34, z - 25, 0)
        return round(min(3, away * (0.3 + 0.6 * value_noise3(x, 0, z, 9, 3))))
    return nature.terrain(b, -11, -14, 36, 29, 0, 1, heightmap=height)


def bar(b):
    """Ground floor: x 0..24, z 0..10, floor at 1, ceiling at 6."""
    b.fill(0, -3, 0, 24, 0, 10, DARK)
    b.fill(0, 1, 0, 24, 1, 10, DARK)
    b.fill(1, 1, 1, 11, 1, 9, FLOOR)
    b.fill(12, 1, 1, 23, 1, 9, "smooth_stone")
    b.fill(0, 2, 0, 24, 5, 10, "air")
    b.walls(0, 2, 0, 24, 5, 10, WHITE)
    b.fill(20, 2, 1, 20, 5, 9, WHITE)
    b.fill(21, 2, 5, 23, 5, 5, WHITE)
    # roof slab, 2 blocks out to the south and the west, its edge white, its underside oak
    b.fill(-2, 6, -1, 24, 6, 12, WHITE)
    b.fill(-1, 6, 0, 11, 6, 11, CEILING)
    b.fill(21, 6, 1, 23, 6, 9, CEILING)

    # garden side: glass from floor to ceiling between thin dark posts
    for x in range(1, 20):
        b.fill(x, 2, 10, x, 5, 10, DARK if x % 4 == 0 else GLASS)
    b.fill(20, 2, 10, 20, 5, 10, DARK)
    b.fill(21, 2, 10, 23, 5, 10, boards)
    elements.window(b, 22, 4, 10, "south", glass=GLASS, height=1)
    # west: a picture window in an oak box, with a seat inside
    b.fill(-1, 2, 3, -1, 5, 9, boards)
    b.fill(-1, 3, 4, -1, 4, 8, "air")
    b.fill(0, 3, 4, 0, 4, 8, GLASS)
    # street: a long window band in a dark frame, then the oak entrance
    b.fill(1, 2, -1, 10, 5, -1, DARK)
    b.fill(2, 3, -1, 9, 4, -1, "air")
    b.fill(2, 3, 0, 9, 4, 0, GLASS)
    b.fill(12, 2, 0, 20, 5, 0, boards)
    b.fill(17, 2, 0, 17, 4, 0, GLASS)
    for z, w in ((2, 2), (7, 1)):
        elements.window(b, 24, 4, z, "east", width=w, height=1, glass=GLASS)
    elements.window(b, 22, 4, 0, "north", height=1, glass=GLASS)


def gable(b):
    """Upper floor: x 12..20, z -4..14, floor at 6, walls to 10, ridge at 15."""
    b.fill(12, 6, -4, 20, 6, 14, TILES)                      # the dark outline of the floor
    b.fill(13, 6, -3, 19, 6, 13, FLOOR)
    b.fill(12, 7, -4, 20, 10, 14, "air")
    for x in (12, 20):
        b.fill(x, 7, -3, x, 10, 13, boards)
        for z in (-4, 14):
            b.fill(x, 7, z, x, 10, z, TILES)
    roofs.gable(b, 12, -3, 20, 13, 10, "deepslate_tile", ridge="z", overhang=1)
    for x in (12, 20):                                       # the roof starts one row lower than the wall top
        b.fill(x, 10, -3, x, 10, 13, boards)
    for k in range(3):                                       # oak lining under the slopes
        b.fill(13 + k, 11 + k, -3, 13 + k, 11 + k, 13, stair("oak", "west", "top"))
        b.fill(19 - k, 11 + k, -3, 19 - k, 11 + k, 13, stair("oak", "east", "top"))
    b.fill(16, 14, -4, 16, 14, 14, "stripped_spruce_log[axis=z]")

    def end(z, spec, skip=()):
        """Close the house shape at z, up to the ridge beam."""
        for x in range(13, 20):
            for y in range(7, 14 - max(0, abs(x - 16) - 0)):
                if (x, y) not in skip:
                    b.set(x, y, z, spec)
            if abs(x - 16) < 3:
                b.fill(x, 10, z, x, 13 - abs(x - 16), z, spec)
                b.set(x, 14 - abs(x - 16), z, CEILING)       # no notch of the lining in this plane
        b.set(13, 11, z, CEILING)
        b.set(19, 11, z, CEILING)
    end(-3, boards)                                          # street: one tall window
    b.fill(15, 7, -3, 17, 11, -3, GLASS)
    b.set(16, 12, -3, GLASS)
    end(11, GLASS)                                           # garden: all glass behind a loggia
    for x in (14, 18):
        b.fill(x, 7, 11, x, 11, 11, DARK)
    b.fill(13, 10, 11, 19, 10, 11, DARK)
    end(4, WHITE)                                            # bedroom wall
    for x in range(13, 20):                                  # loggia rail
        b.set(x, 7, 14, GLASS)

    # side windows, narrow and tall
    for z in (-1, 1, 9):
        b.fill(20, 8, z, 20, 9, z, GLASS)
    for z in (-1, 9):
        b.fill(12, 7, z, 12, 9, z, GLASS)


def hearths(b):
    """One chimney, two fires: x 12..14, z 5..8."""
    b.fill(12, 2, 5, 13, 5, 8, BRICK)
    b.fill(12, 1, 6, 12, 1, 7, TILES)
    b.fill(11, 1, 5, 11, 1, 8, TILES)
    b.fill(13, 2, 6, 13, 3, 7, TILES)
    b.fill(12, 2, 6, 12, 2, 7, "campfire[facing=west,lit=true,signal_fire=false]")
    b.fill(12, 3, 6, 12, 3, 7, "air")
    b.fill(12, 2, 5, 12, 3, 5, "oak_log[axis=x]")
    b.fill(11, 4, 5, 11, 4, 8, "oak_slab[type=bottom]")

    b.fill(13, 7, 5, 14, 13, 8, BRICK)                       # bedroom
    b.fill(14, 6, 6, 14, 6, 7, TILES)
    b.fill(13, 7, 6, 13, 8, 7, TILES)
    b.fill(14, 7, 6, 14, 7, 7, "campfire[facing=east,lit=true,signal_fire=false]")
    b.fill(14, 8, 6, 14, 8, 7, "air")

    b.fill(13, 12, 5, 14, 16, 8, BRICK)                      # out of the roof, above the ridge
    b.fill(13, 17, 5, 14, 17, 8, "deepslate_tile_slab[type=bottom]")
    b.fill(13, 16, 6, 14, 16, 7, "campfire[facing=north,lit=true,signal_fire=true]")
    for z in (6, 7):
        b.set(13, 17, z, "air")
        b.set(14, 17, z, "air")


def doors(b):
    wood = "dark_oak"
    elements.door(b, 16, 2, 0, "north", wood=wood)
    elements.door(b, 10, 2, 10, "south", wood=wood)
    elements.door(b, 18, 2, 10, "south", wood=wood)
    elements.door(b, 24, 2, 8, "east", wood=wood, step="smooth_quartz")
    elements.door(b, 20, 2, 2, "west", wood=wood)
    elements.door(b, 20, 2, 8, "west", wood=wood)
    elements.door(b, 12, 7, 1, "west", wood=wood)
    elements.door(b, 16, 7, 11, "south", wood=wood)
    elements.door(b, 19, 7, 4, "north", wood=wood)


def roof_garden(b):
    """Planters along the edges of the low roof, an oak deck in the middle."""
    for x in range(-2, 25):
        for z in range(-1, 13):
            if 12 <= x <= 20:
                continue
            if x == -2 or x == 24 or z in (-1, 12):
                b.set(x, 7, z, "smooth_quartz_slab[type=bottom]")
            elif x > 20 or x < 2 or z in (0, 10, 11):
                b.set(x, 7, z, "grass_block")
    soil = {(x, z): 7 for x in range(-1, 24) for z in range(0, 12) if b.get(x, 7, z) == "minecraft:grass_block"}
    for i, (x, z, kind) in enumerate(((0, 1, "azalea"), (0, 10, "flowering_azalea"), (6, 11, "azalea"), (22, 8, "azalea"))):
        nature.bush(b, x, 8, z, 1, seed=i, kind=kind)
    nature.undergrowth(b, soil, 0.45, flowers=("oxeye_daisy", "allium", "white_tulip"), seed=8)
    for x, z in ((4, 6), (4, 8)):                            # two loungers towards the evening sun
        b.set(x, 7, z, stair("spruce", "east"))
        b.set(x - 1, 7, z, "spruce_slab[type=bottom]")
    b.set(4, 7, 7, "spruce_slab[type=top]")
    b.set(4, 8, 7, "potted_fern")
    for z in (4, 6, 8):                                      # a pergola and its sofa against the timber wall
        b.fill(7, 10, z, 10, 10, z, "stripped_oak_log[axis=x]")
        b.set(11, 7, z, stair("oak", "east"))
    b.fill(7, 10, 5, 7, 10, 5, "stripped_oak_log[axis=z]")
    b.fill(7, 10, 7, 7, 10, 7, "stripped_oak_log[axis=z]")
    for z in (4, 8):
        b.fill(7, 7, z, 7, 9, z, "oak_fence")
        b.set(11, 7, z, "barrel[facing=up]")
    for z in (5, 7):
        b.set(11, 7, z, stair("oak", "east"))
    b.set(11, 8, 4, "potted_azalea_bush")
    b.set(11, 8, 8, "potted_fern")
    b.set(9, 9, 6, "lantern[hanging=true]")
    b.fill(9, 7, 5, 10, 7, 7, "light_gray_carpet")
    for x, z in ((7, 8), (8, 8), (7, 7), (7, 4), (9, 8)):
        b.set(x, 11, z, "flowering_azalea_leaves[persistent=true]")


def terrace(b):
    """South: an oiled deck level with the floor, the pool set in it, loungers and a parasol."""
    for x0, z0, x1, z1 in ((-2, 11, 20, 15), (-4, 16, 12, 22)):
        b.fill(x0, 0, z0, x1, 0, z1, "dirt")
        b.fill(x0, 1, z0, x1, 1, z1, FLOOR)
    b.fill(13, 1, 16, 20, 1, 16, stair("spruce", "north"))
    b.fill(-5, 1, 18, -5, 1, 20, stair("spruce", "east"))

    b.fill(-2, -2, 16, 9, 1, 21, WHITE)                      # the pool: coping, walls, water, lights
    b.fill(-1, -1, 17, 8, 1, 20, "water")
    b.fill(-1, 0, 17, -1, 0, 20, "smooth_quartz_stairs[facing=west,half=bottom,shape=straight,waterlogged=true]")
    for x in (1, 5):
        b.set(x, 0, 16, "sea_lantern")
        b.set(x, 0, 21, "sea_lantern")
    for z in (17, 20):                                       # loungers facing the water
        b.set(12, 2, z, stair("oak", "east"))
        b.set(11, 2, z, "oak_slab[type=bottom]")
    b.fill(12, 2, 18, 12, 4, 18, "oak_fence")
    b.fill(11, 5, 17, 13, 5, 19, "smooth_quartz_slab[type=bottom]")
    b.set(12, 2, 19, "barrel[facing=up]")
    b.set(12, 3, 19, "potted_fern")

    for x in (14, 15, 16):                                   # dinner outside, under the bedroom
        b.set(x, 2, 13, "smooth_quartz_slab[type=top]")
        b.set(x, 2, 12, stair("oak", "north"))
        b.set(x, 2, 14, stair("oak", "south"))
    b.set(15, 3, 13, "candle[candles=3,lit=true]")
    pendant(b, 14, 6, 13)
    pendant(b, 16, 6, 13)
    for x in (1, 5, 9):                                      # lights let into the eaves, soil above them
        b.set(x, 6, 11, "ochre_froglight[axis=y]")
    for z in (2, 10):
        b.set(-1, 6, z, "ochre_froglight[axis=y]")
    for x, plant in ((0, "potted_azalea_bush"), (4, "potted_fern"), (12, "potted_flowering_azalea_bush"), (20, "potted_azalea_bush")):
        b.set(x, 2, 11, plant)


def fire_pit(b, ground):
    """A sunken square of benches around a fire, a few steps from the table."""
    cx, cz = 18, 22
    b.fill(cx - 3, 0, cz - 3, cx + 3, 3, cz + 3, "air")
    b.fill(cx - 3, -1, cz - 3, cx + 3, -1, cz + 3, "smooth_stone")
    for i in range(-3, 4):
        b.set(cx - 3, 0, cz + i, stair("spruce", "west"))
        b.set(cx + 3, 0, cz + i, stair("spruce", "east"))
    for i in range(-3, 4):
        b.set(cx + i, 0, cz - 3, stair("spruce", "north"))
        b.set(cx + i, 0, cz + 3, stair("spruce", "south"))
    b.fill(cx - 1, 0, cz - 1, cx + 1, 0, cz + 1, "deepslate_tile_slab[type=bottom]")
    b.set(cx, 0, cz, "campfire[facing=north,lit=true,signal_fire=false]")
    for x in range(cx - 3, cx + 4):
        for z in range(cz - 3, cz + 4):
            ground.pop((x, z), None)
    props.woodpile(b, 23, 1, 21, "west", "oak", 3, 2, seed=3)


def carport(b):
    """East: a thin roof with solar panels on dark posts, an oak screen, wheel tracks, the car."""
    b.fill(25, 0, -1, 32, 0, 10, "smooth_stone")
    for x in (27, 28, 30, 31):
        b.fill(x, 0, -14, x, 0, -2, "smooth_stone")
    b.fill(25, 5, -1, 32, 5, 10, DARK)
    b.fill(26, 5, 0, 31, 5, 9, CEILING)
    for z in (-1, 10):
        b.fill(32, 1, z, 32, 4, z, DARK)
    for x in range(25, 32, 2):
        b.fill(x, 1, 10, x, 4, 10, "stripped_oak_log[axis=y]")
    for z0 in (1, 5):
        b.fill(27, 6, z0, 30, 6, z0 + 2, "black_carpet")
    props.woodpile(b, 31, 1, 8, "west", "oak", 3, 2, seed=1)
    b.set(26, 4, 4, "lantern[hanging=true]")
    b.set(30, 4, 7, "lantern[hanging=true]")

    x, z, mint = 28, -5, "waxed_oxidized_c"                  # the car: 3 wide, 6 long, nose to the street
    b.fill(x, 1, z, x + 2, 1, z + 5, mint + "opper")
    b.fill(x, 2, z, x + 2, 2, z, mint + "ut_copper_slab[type=bottom]")
    b.fill(x, 2, z + 1, x + 2, 2, z + 5, "light_gray_stained_glass")
    for side in (x, x + 2):
        b.set(side, 2, z + 3, mint + "opper")
        b.set(side, 2, z + 5, mint + "opper")
        for axle in (z + 1, z + 4):
            b.set(side, 1, axle, "black_concrete")
        b.set(side, 1, z - 1, "birch_button[face=wall,facing=north]")
        b.fill(side, 3, z + 1, side, 3, z + 5, "smooth_quartz_slab[type=bottom]")
    b.fill(x + 1, 3, z + 1, x + 1, 3, z + 5, mint + "ut_copper_slab[type=bottom]")


def entrance(b, ground):
    """North: slabs in the grass, a raised porch behind a brick fin, a planted bed and a hedge."""
    b.fill(12, 0, -4, 20, 0, -1, DARK)
    b.fill(12, 1, -4, 20, 1, -1, "smooth_stone")
    b.fill(12, 2, -4, 12, 5, -1, BRICK)
    b.fill(15, 1, -5, 17, 1, -5, stair("smooth_quartz", "south"))
    for z in range(-14, -5):
        if z % 3 != 1:
            b.fill(15, 0, z, 17, 0, z, "smooth_stone")
    b.fill(13, 2, -3, 13, 2, -2, stair("oak", "west"))
    b.set(16, 2, -1, "brown_carpet")
    b.set(14, 2, -1, "potted_flowering_azalea_bush")
    b.set(19, 2, -1, "potted_azalea_bush")
    b.set(19, 2, -4, "potted_fern")
    pendant(b, 14, 6, -3)
    pendant(b, 18, 6, -3)
    props.flower_bed(b, 0, -4, 11, -2, 0, back="south", seed=4, tall=("large_fern", "lilac"),
                     middle=("fern", "allium", "white_tulip"), low=("azure_bluet", "oxeye_daisy"))
    for x0, x1 in ((-5, 12), (20, 25)):
        b.fill(x0, 1, -12, x1, 1, -12, "azalea_leaves[persistent=true]")
    for x, z in ((14, -8), (18, -12), (14, -13)):
        b.set(x, 1, z, "deepslate_tile_wall")
        b.set(x, 2, z, "lantern[hanging=false]")


def planting(b, ground):
    """Trees behind and beside the house, never between it and the visitor."""
    def tree(x, z, kind, size, seed, **more):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind, size=size, seed=seed, **more)
    tree(-8, -8, "birch", "large", 3)
    tree(-9, -2, "birch", "medium", 5)
    tree(-4, -13, "birch", "medium", 9)
    tree(-1, -8, "cherry", "small", 2)
    tree(31, 18, "oak", "large", 12)
    tree(34, 27, "birch", "medium", 6)
    nature.boulders(b, -8, 10, ground, 1.8, 3, seed=4)
    for i, (x, z, kind) in enumerate(((-3, 0, "azalea"), (-3, 11, "flowering_azalea"), (22, 12, "azalea"), (24, 13, "oak"), (34, 2, "azalea"),
                                      (34, 8, "oak"), (11, 24, "azalea"), (23, -3, "flowering_azalea"))):
        nature.bush(b, x, ground[(x, z)] + 1, z, 1, seed=i + 20, kind=kind)
    bare = {(x, z) for x in range(14, 19) for z in range(-14, -4)} | {(x, z) for x in range(25, 33) for z in range(-14, 0)}
    bare |= {(x, z) for x in range(13, 23) for z in range(17, 27)} | {(-6, z) for z in range(17, 22)}
    nature.undergrowth(b, ground, 0.14, flowers=("oxeye_daisy", "allium", "white_tulip"), seed=5, keep=bare)


def living_room(b):
    for x in (3, 4):                                         # the table, in the evening sun
        for z in range(4, 8):
            b.set(x, 2, z, "oak_slab[type=top]")
    for z in (4, 5, 6, 7):
        b.set(2, 2, z, stair("dark_oak", "west"))
        b.set(5, 2, z, stair("dark_oak", "east"))
    b.set(3, 3, 5, "candle[candles=3,lit=true]")
    b.set(4, 3, 6, "potted_oxeye_daisy")
    pendant(b, 3, 6, 4)
    pendant(b, 4, 6, 7)
    b.fill(8, 2, 5, 11, 2, 8, "light_gray_carpet")           # sofa, rug and low table before the fire
    b.fill(9, 2, 6, 10, 2, 7, "white_carpet")
    for z in range(4, 9):
        b.set(7, 2, z, stair("smooth_quartz", "west"))
    for x in (7, 8, 9):
        b.set(x, 2, 4, stair("smooth_quartz", "north"))
    b.fill(9, 2, 6, 9, 2, 7, "spruce_slab[type=bottom]")
    pendant(b, 9, 6, 5)
    for x in range(2, 10):                                   # a long low shelf under the window band
        b.set(x, 2, 1, "bookshelf")
    for x, thing in ((2, "potted_fern"), (5, "potted_azalea_bush"), (8, "potted_white_tulip")):
        b.set(x, 3, 1, thing)
    b.set(1, 2, 1, "barrel[facing=up]")
    b.set(1, 3, 1, "lantern[hanging=false]")
    b.set(11, 5, 5, "potted_fern")
    b.set(11, 5, 6, "candle[candles=2,lit=true]")
    b.set(11, 5, 8, "potted_oxeye_daisy")


def kitchen(b):
    b.fill(14, 2, 5, 14, 4, 5, "iron_block")                 # fridge, ovens and a cupboard behind the hearth
    b.set(14, 2, 6, "blast_furnace[facing=east,lit=false]")
    b.set(14, 3, 6, "smoker[facing=east,lit=false]")
    b.set(14, 4, 6, "oak_planks")
    b.fill(14, 2, 7, 14, 4, 8, "barrel[facing=east]")
    b.fill(16, 2, 5, 16, 2, 7, WHITE)                        # island and stools
    b.set(16, 3, 5, "cake")
    b.set(16, 3, 7, "potted_fern")
    for z in (5, 7):
        b.set(17, 2, z, stair("oak", "east"))
    pendant(b, 16, 6, 6)
    b.set(19, 2, 5, WHITE)                                   # sink run and hanging cupboards
    b.set(19, 2, 6, "water_cauldron[level=3]")
    b.set(19, 2, 7, "barrel[facing=west]")
    b.set(19, 3, 5, "potted_red_tulip")
    b.fill(19, 4, 5, 19, 4, 7, "oak_planks")
    b.fill(13, 2, 1, 14, 2, 1, "barrel[facing=up]")          # hall: a chest for the shoes, a lamp
    b.set(13, 3, 1, "potted_flowering_azalea_bush")
    b.set(14, 3, 1, "lantern[hanging=false]")
    b.set(16, 2, 1, "brown_carpet")


def back_rooms(b):
    b.fill(22, 1, 4, 23, 1, 4, "water")                      # bathroom: a sunken bath
    b.set(22, 2, 1, "water_cauldron[level=3]")
    b.set(23, 2, 1, "barrel[facing=up]")
    b.set(23, 3, 1, "potted_fern")
    b.set(23, 2, 2, stair("smooth_quartz", "east"))
    pendant(b, 22, 6, 3, 0)
    for x in (21, 22, 23):                                   # pantry and laundry
        b.fill(x, 2, 6, x, 3, 6, "barrel[facing=south]")
    b.set(21, 2, 9, "chest[facing=north]")
    b.set(23, 2, 9, "composter")
    pendant(b, 22, 6, 7, 0)


def upstairs(b, stairs):
    for x in (15, 16, 17, 18):                               # glass rail around the stairwell
        b.set(x, 7, 2 if x < 18 else 3, GLASS)
    interiors.furnish(b, 13, -2, 19, 2, 7, "library", wood="oak", accent="green", keep=stairs | {(13, 1), (13, 2), (19, 2)}, seed=3)
    for z in (7, 8):                                         # bedroom: the bed looks into the fire
        b.set(19, 7, z, "green_bed[facing=east,part=head]")
        b.set(18, 7, z, "green_bed[facing=east,part=foot]")
        b.set(17, 7, z, "spruce_slab[type=bottom]")
    for z in (6, 9):
        b.set(19, 7, z, "barrel[facing=up]")
        b.set(19, 8, z, "lantern[hanging=false]" if z == 6 else "potted_white_tulip")
    for x in (15, 16, 17):
        b.fill(x, 7, 5, x, 8, 5, "oak_planks")               # wardrobe
        b.set(x, 8, 6, "dark_oak_button[face=wall,facing=south]")
    b.fill(15, 7, 7, 16, 7, 9, "white_carpet")
    b.set(13, 7, 9, stair("smooth_quartz", "west"))
    b.set(13, 7, 10, "barrel[facing=up]")
    b.set(13, 8, 10, "potted_fern")
    pendant(b, 16, 14, 8, 3)
    for x in (14, 18):                                       # loggia
        b.set(x, 7, 12, stair("oak", "north"))
    b.set(13, 7, 13, "potted_flowering_azalea_bush")
    b.set(19, 7, 13, "potted_fern")
    pendant(b, 16, 14, 13, 1)


def make_modern_house():
    b = Build("modern_house")
    ground = plot(b)
    bar(b)
    gable(b)
    hearths(b)
    stairs = interiors.staircase(b, 18, 2, 3, "west", 5, "spruce", railing=False)
    terrace(b)
    carport(b)
    entrance(b, ground)
    doors(b)
    roof_garden(b)
    living_room(b)
    kitchen(b)
    back_rooms(b)
    upstairs(b, stairs)
    fire_pit(b, ground)
    planting(b, ground)
    physics.mend(b)
    light.brighten(b)
    elements.flush_doors(b)                                  # a window with a door is all in glass blocks
    return b


if __name__ == "__main__":
    run(make_modern_house, "modern_house")
