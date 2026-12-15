"""Request: "A three-tier Japanese pagoda, 9x9 at the base, dark-oak posts, deepslate-tile roofs
with upturned eaves." Direct mode, references/styles/japanese.md.

Choices: the walls of the ground storey are exactly 9x9, on a stone podium that the eaves cover; the
storeys shrink by two (9, 7, 5) and each roof reaches 3 blocks out, so the outline keeps the same
slope from the lowest eave to the copper finial. White plaster between the dark-oak posts, paper
screens in the middle bays, vermilion balustrades as the only accent. Inside, a spiral stair turns
around the heart pillar up to the second storey, a ladder goes on to the bell room; both upper
storeys have a door to their balcony. Around it: a drip line of gravel, a paved approach between stone
lanterns, a pond, pines, cherries and bamboo."""
from _common import run

from mcbuild import Build, Material, elements, light, nature, physics, props
from mcbuild.families import family
from mcbuild.noise import fbm2, hash01

C = 4                                                    # the centre, on both axes: the base is 0..8
FLOOR = (2, 11, 18)                                      # y of the three floors
EAVE = (9, 16, 23)                                       # y of the lowest tiles of the three roofs
OVER = 3                                                 # how far the eaves reach out
LIFT = (3, 2, 1)                                         # upturn of the eaves, in half blocks, from the corner inwards
WOOD, TILE = family("dark_oak"), family("deepslate_tile")
POST = WOOD.log + "[axis=y]"
PLASTER = "smooth_quartz"                                # panels this small look spotty in a mix
PAPER = "white_stained_glass_pane"
RAIL = "acacia_trapdoor"                                 # vermilion bars
IN = {"north": "south", "south": "north", "west": "east", "east": "west"}


def ring(r):
    """The cells of the square ring at distance r from the centre: (x, z, side, distance to the corner)."""
    for i in range(-r, r + 1):
        yield C + i, C - r, "north", r - abs(i)
        yield C + i, C + r, "south", r - abs(i)
    for i in range(-r + 1, r):
        yield C - r, C + i, "west", r - abs(i)
        yield C + r, C + i, "east", r - abs(i)


def square(b, r, y0, y1, state):
    b.fill(C - r, y0, C - r, C + r, y1, C + r, state)


def lying(side):
    """A log along a wall."""
    return f"{WOOD.log}[axis={'x' if side in ('north', 'south') else 'z'}]"


def step(fam, side, half="bottom"):
    """A stair of a ring, its tall half towards the centre."""
    return f"{fam.stairs}[facing={IN[side]},half={half},shape=straight]"


def tiled_roof(b, r, y, heights):
    """A tiled skirt from the eave (ring r, layer y) inwards. heights: the top of each ring above y, in
    half blocks. Near the corners every ring is raised by LIFT, so the eave line curves up to a tip that
    carries a lantern, where temples hang a wind bell."""
    top = {}
    for k, h in enumerate(heights):
        for x, z, side, a in ring(r - k):
            lift = LIFT[a + k] if a + k < len(LIFT) else 0
            top[x, z] = (h + lift, "tip" if k + a == 0 else "slab" if h % 2 or lift or k == 0 else side)
    for (x, z), (h, kind) in top.items():
        layer = y + (h - 1) // 2
        if kind in IN:
            b.set(x, layer, z, step(TILE, kind))
            continue
        b.set(x, layer, z, f"{TILE.slab}[type={'bottom' if h % 2 else 'top'}]")
        around = [top[c] for c in ((x - 1, z), (x + 1, z), (x, z - 1), (x, z + 1)) if c in top]
        low = min(t - (k in IN) for t, k in around)      # the outer half of a stair is lower
        if kind != "tip" and h % 2 == 0 and low < h - 1:
            b.set(x, layer, z, TILE.block)
        while kind != "tip" and 2 * (layer - y) > low:   # no daylight between two rows
            layer -= 1
            b.set(x, layer, z, TILE.block)
    for sx in (-1, 1):                                   # each corner flies out by one more block
        for sz in (-1, 1):
            x, z, tip = C + sx * r, C + sz * r, y + (heights[0] + LIFT[0]) // 2
            b.set(x + sx, tip - 1, z, TILE.slab + "[type=top]")
            b.set(x, tip - 1, z + sz, TILE.slab + "[type=top]")
            b.set(x + sx, tip, z + sz, TILE.slab + "[type=bottom]")
            b.set(x + sx, tip - 1, z + sz, "lantern[hanging=true]")


def eaves(b, r, y, posts):
    """What carries the roof over the walls of ring r: a purlin, a bracket on every post, and rafters."""
    for x, z, side, a in ring(r + 1):
        b.set(x, y, z, lying(side))
        if (x if side in ("north", "south") else z) in posts or a == 0:
            b.set(x, y - 1, z, step(WOOD, side, "top"))
    for out in (2, 3):
        for x, z, side, a in ring(r + out):
            if a + OVER - out >= len(LIFT) and (a + out) % 2 == 0:
                b.set(x, y - 1, z, f"{WOOD.trapdoor}[facing={side},half=top,open=false]")


def walls(b, r, y0, y1, posts):
    """One storey: plaster between dark-oak posts, under a head beam at y1."""
    for x, z, side, a in ring(r):
        along = x if side in ("north", "south") else z
        b.fill(x, y0, z, x, y1 - 1, z, POST if along in posts else PLASTER)
        b.set(x, y1, z, POST if a == 0 else lying(side))


def balcony(b, r, y):
    """The deck at layer y on the roof below, and its balustrade."""
    for x, z, side, _ in ring(r):
        b.set(x, y, z, step(WOOD, side, "top"))
        b.set(x, y + 1, z, f"{RAIL}[facing={IN[side]},half=bottom,open=true]")


def storey_one(b):
    """9x9, three bays a side: the middle one 3 wide with paper screens, the outer ones barred."""
    y, posts = FLOOR[0] + 1, (0, 2, 6, 8)
    square(b, 4, y - 1, y - 1, WOOD.planks)
    square(b, 3, y - 1, y - 1, "spruce_planks")
    square(b, 3, y, EAVE[0] - 1, "air")
    walls(b, 4, y, EAVE[0] - 1, posts)
    for x, z, side, _ in ring(4):
        along = x if side in ("north", "south") else z
        if along in (3, 4, 5):
            b.fill(x, y if side == "south" else y + 1, z, x, y + 2, z, PAPER)
            b.set(x, y + 3, z, lying(side))
        elif along in (1, 7):
            b.fill(x, y + 1, z, x, y + 2, z, WOOD.fence)
    elements.door(b, C, y, 8, "south", wood="dark_oak")
    square(b, 4, EAVE[0], EAVE[0] + 1, WOOD.planks)      # ceiling, up to the floor above
    eaves(b, 4, EAVE[0], posts)
    b.set(C, EAVE[0] - 1, 9, "lantern[hanging=true]")
    tiled_roof(b, 7, EAVE[0], (1, 2, 4))


def upper_storey(b, i, posts):
    """7x7 then 5x5: a door to the balcony on the south side, a paper window on the others."""
    r, y = 4 - i, FLOOR[i] + 1
    square(b, r + 1, y - 1, y - 1, "spruce_planks")
    balcony(b, r + 1, y - 1)
    walls(b, r, y, EAVE[i] - 1, posts)
    for x, z in ((C, C - r), (C - r, C), (C + r, C)):
        b.fill(x, y + 1, z, x, y + 2, z, PAPER)
    elements.door(b, C, y, C + r, "south", wood="dark_oak")
    square(b, r, EAVE[i], EAVE[i] + 1, WOOD.planks)
    eaves(b, r, EAVE[i], posts)


def crown(b):
    """The tall roof of the last storey, and the finial: base, nine rings, spike."""
    y = EAVE[2]
    square(b, 1, y + 2, y + 2, WOOD.planks)
    square(b, 1, y + 3, y + 3, TILE.block)
    tiled_roof(b, 5, y, (1, 2, 4, 6, 10))
    b.set(C, y + 4, C, TILE.block)
    for i, state in enumerate(["waxed_cut_copper"] + ["waxed_copper_grate"] * 3 + ["lightning_rod[facing=up]"] * 4):
        b.set(C, y + 5 + i, C, state)


def stairs_and_rooms(b):
    """The heart pillar with its spiral stair, the ladder to the bell room, and the furniture."""
    one, two, three = (y + 1 for y in FLOOR)
    square(b, 1, EAVE[0], EAVE[0] + 1, "air")            # stair well
    b.fill(5, FLOOR[1], 3, 5, FLOOR[1], 5, "air")
    elements.spiral_stairs(b, C, C, one, FLOOR[1], 1, "dark_oak", core=POST, arrive="south")
    b.fill(C, two, C, C, FLOOR[2], C, POST)
    b.fill(5, two, 3, 5, two, 5, RAIL + "[facing=west,half=bottom,open=true]")
    b.fill(3, two, C, 3, FLOOR[2], C, "ladder[facing=west]")

    # ground storey: the altar at the back, sutra shelves, cushions
    b.fill(3, one, 1, 5, one, 1, WOOD.slab + "[type=top]")
    b.set(C, one, 1, "gold_block")
    b.set(C, one + 1, 1, "decorated_pot[facing=south]")
    for x in (3, 5):
        b.set(x, one + 1, 1, "red_candle[candles=3,lit=true]")
    for x, side in ((1, "east"), (7, "west")):
        b.fill(x, one, 1, x, one, 2, f"chiseled_bookshelf[facing={side},slot_0_occupied=true,slot_1_occupied=true,"
                                     "slot_3_occupied=true,slot_4_occupied=true]")
        b.set(x, one + 1, 2, "potted_azalea_bush")
        b.fill(x, one, 4, x, one, 5, "red_carpet")
        b.set(x, one, 7, "barrel[facing=up]" if x == 1 else "decorated_pot[facing=north]")
    for x, z in ((2, 2), (6, 2), (2, 6), (6, 6)):
        b.set(x, EAVE[0] - 1, z, "lantern[hanging=true]")
    # second storey: the scrolls
    b.fill(2, two, 2, 2, two + 1, 2, "bookshelf")
    b.set(6, two, 2, "barrel[facing=up]")
    b.set(6, two + 1, 2, "potted_azalea_bush")
    b.set(2, two, 6, "lectern[facing=north]")
    b.set(6, two, 6, "decorated_pot[facing=north]")
    for x, z in ((2, 2), (6, 6)):
        b.set(x, EAVE[1] - 1, z, "lantern[hanging=true]")
    # third storey: the bell
    b.set(C, EAVE[2] - 1, C, "bell[attachment=ceiling,facing=north]")
    b.set(5, three, 3, "potted_fern")
    b.set(3, EAVE[2] - 1, 5, "lantern[hanging=true]")


def podium(b):
    """Two courses of stone, steps to the south, a drip line of gravel under the eaves."""
    stone = Material([("stone_bricks", 4), ("andesite", 2), ("cracked_stone_bricks", 1)], seed=1,
                     gradient=(0, 2, [("mossy_stone_bricks", 1)]))
    b.fill(-2, -3, -2, 10, 1, 10, stone)
    b.fill(-2, 2, -2, 10, 2, 10, "polished_andesite")
    b.fill(-1, 2, -1, 9, 2, 9, "stone_bricks")
    for x, z, _, _ in ring(7):
        b.set(x, 0, z, "gravel")
        b.set(x, -1, z, "stone")
    b.fill(2, -2, 11, 6, 0, 12, stone)
    b.fill(2, 1, 11, 6, 1, 11, stone)
    for y, z in ((2, 11), (1, 12)):
        b.fill(3, y, z, 5, y, z, "stone_brick_stairs[facing=north,half=bottom,shape=straight]")
    for x in (2, 6):
        b.set(x, 2, 11, "polished_andesite_slab[type=bottom]")
        b.set(x, 1, 12, "polished_andesite_slab[type=bottom]")


def stone_lantern(b, x, y, z):
    b.set(x, y, z, "stone_bricks")
    b.set(x, y + 1, z, "stone_brick_wall")
    b.set(x, y + 2, z, "chiseled_stone_bricks")
    b.set(x, y + 3, z, "lantern[hanging=false]")
    b.set(x, y + 4, z, "stone_brick_slab[type=bottom]")


def lie_of_the_land(x, z):
    """Level around the podium, the pond and the approach, low mounds behind and to the sides."""
    away = max(-6 - x, x - 14, -6 - z, 0 if z < 12 else min(z - 12, abs(x - 4) - 12))
    return round(min(max(away, 0) / 5, 1) * 2.6 * fbm2(x, z, 11, 3, 4))


def garden(b, ground):
    approach = [(4, 13), (4, 19), (5, 23), (5, 26)]
    nature.path(b, approach, 3, Material([("stone", 3), ("andesite", 2), ("stone_bricks", 1)], seed=5), ground=ground)
    paved = {(x, z) for (x, z), y in ground.items() if z > 12 and b.get(x, y, z) in
             ("minecraft:stone", "minecraft:andesite", "minecraft:stone_bricks")}
    for x in (1, 7):
        stone_lantern(b, x, ground[x, 15] + 1, 15)
    y = ground[9, 19] + 1                                # the basin where visitors rinse their hands
    b.set(8, y, 19, "water_cauldron[level=3]")
    b.set(9, y, 19, "mossy_cobblestone")
    b.set(9, y, 20, "mossy_cobblestone_slab[type=bottom]")
    b.set(9, y + 1, 19, "bamboo_fence")
    nature.pond(b, -8, 17, 5, ground, seed=3)
    nature.boulders(b, -3, 20, ground, 1.6, 3, seed=2)
    nature.boulders(b, 16, -8, ground, 2.0, 3, seed=4)
    props.bench(b, -8, ground[-8, 11] + 1, 11, facing="south", wood="dark_oak")
    for x, z, kind, size, seed in ((-10, -8, "pine", "large", 3), (-11, 2, "cherry", "small", 5), (16, 20, "cherry", "medium", 1),
                                   (20, 10, "pine", "medium", 7), (3, -11, "pine", "small", 9)):
        nature.tree(b, x, ground[x, z] + 1, z, kind, size=size, seed=seed)
    for i in range(16):
        x, z = 17 + int(hash01(i, 0, 0, 5) * 5), -4 + int(hash01(i, 1, 0, 5) * 7)
        y = ground[x, z] + 1
        b.fill(x, y, z, x, y + 4 + int(hash01(i, 2, 0, 5) * 5), z, "bamboo[leaves=small]")
    nature.undergrowth(b, ground, 0.12, flowers=("pink_petals", "azure_bluet", "allium"), seed=8, keep=paved)


def make_japanese_pagoda():
    b = Build("japanese_pagoda")
    ground = nature.terrain(b, -17, -14, 25, 26, 0, 0, heightmap=lie_of_the_land)
    for (x, z), y in ground.items():                     # an even underside under the mounds
        b.fill(x, -4, z, x, y - 4, z, "stone")
    podium(b)
    storey_one(b)
    upper_storey(b, 1, (1, 3, 5, 7))
    tiled_roof(b, 6, EAVE[1], (1, 2, 4))
    upper_storey(b, 2, (2, 6))
    crown(b)
    stairs_and_rooms(b)
    garden(b, ground)
    physics.mend(b)
    light.brighten(b)
    elements.flush_doors(b)                                  # a window with a door is all in glass blocks
    return b


if __name__ == "__main__":
    run(make_japanese_pagoda, "japanese_pagoda")
