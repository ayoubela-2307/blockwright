"""Request: "A traditional Japanese house with a garden."

Choices: a country residence behind a tiled garden wall. The house is an L of one storey, raised on an
engawa (veranda), with a smaller upper storey in the angle of the roofs: white plaster and planed spruce,
paper screens, grey tiles, hip-and-gable (irimoya) roofs and a gabled entrance porch. The L embraces a raked
dry garden; beyond it lie a koi pond crossed by a red arched bridge, a tea house, a pine on a mound, a cherry
tree and a bamboo grove. Furnished inside: entrance hall, irori room, reception room, kitchen, study, bedrooms.
North is -z; the gate and the garden are on the south side.
"""
from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, physics, plans, props, roofs

AIR = "minecraft:air"
WOOD = "stripped_spruce"
TILE = "deepslate_tile"
PLASTER = Material([("white_concrete", 5), ("calcite", 1)], scale=3.0, seed=2)
STONE = Material([("stone_bricks", 3), ("polished_andesite", 2), ("andesite", 1)], seed=1)
PAVING = Material([("polished_andesite", 3), ("andesite", 2), ("stone", 2)], scale=2.0, seed=4)
MOSSY = Material([("grass_block", 3), ("moss_block", 2)], scale=5.0, seed=8, grain=0.1)

MAIN, WING, UPPER = (10, 9, 32, 21), (30, 9, 40, 31), (13, 11, 29, 19)
YARD = (0, 0, 52, 54)                       # the garden wall
TOWARDS = {"north": "south", "south": "north", "west": "east", "east": "west"}

# Roof rows from the eaves inwards: (layer above the eaves, shape). Flat eaves, then steeper: the Japanese curve.
LOW = [(k // 2, "bottom" if k % 2 == 0 else "top") for k in range(12)]
CURVED = [(0, "bottom"), (0, "top"), (1, "bottom"), (1, "top"), (2, "stair"), (3, "stair"), (4, "stair"), (5, "stair"), (6, "bottom")]
PORCH = [(0, "bottom"), (0, "top"), (1, "stair"), (2, "stair"), (3, "bottom")]


# ---------------------------------------------------------------- the lower roofs, as one surface

def slope(eaves, rows, ridge, hips, depth=99):
    """Roof cells {(x, z): (layer, shape, uphill)} over the rectangle `eaves`. `hips`: the ends that slope
    too, over `depth` rows; above them stands a gable. Also returns the verge and the gable cells."""
    x0, z0, x1, z1 = eaves
    top, verge, gable = {}, {}, {}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            sides = {"west": x - x0, "east": x1 - x, "north": z - z0, "south": z1 - z}
            long = ("north", "south") if ridge == "x" else ("west", "east")
            side = min(long, key=sides.get)
            row = rows[min(sides[side], len(rows) - 1)] + (TOWARDS[side],)
            ends = [(sides[e], e) for e in hips]
            d, end = min(ends) if ends else (99, None)
            if d < depth and d < sides[side]:
                top[(x, z)] = rows[min(d, len(rows) - 1)] + (TOWARDS[end],)
                if d == depth - 1:
                    verge[(x, z)] = row
            else:
                top[(x, z)] = row
                if d == depth:
                    gable[(x, z)] = row
    return top, verge, gable


def height(row):
    return 2 * row[0] + (1 if row[1] == "bottom" else 2)


def tile(row):
    layer, shape, uphill = row
    return f"{TILE}_stairs[facing={uphill},half=bottom]" if shape == "stair" else f"{TILE}_slab[type={shape}]"


def lower_roofs(b, plan, y, skip):
    """Main skirt roof, wing and porch: the highest surface wins in each column, so the valleys fit by themselves."""
    main = slope((MAIN[0] - 3, MAIN[1] - 3, 35, MAIN[3] + 3), LOW, "x", ["west"])
    wing = slope((WING[0] - 3, WING[1] - 3, WING[2] + 3, WING[3] + 3), CURVED, "z", ["north", "south"], 5)
    porch = slope((8, 18, 17, 27), PORCH, "z", [])
    roof = {}
    for part in (main[0], wing[0], porch[0]):
        for cell, row in part.items():
            if cell not in skip and (cell not in roof or height(row) > height(roof[cell])):
                roof[cell] = row
    ring = plan.ring | plan.inner
    for (x, z), row in roof.items():
        top = y + row[0]
        b.set(x, top, z, tile(row))
        if (x, z) in ring:                                        # the wall goes up to the tiles
            if row[1] == "top":
                b.set(x, top, z, f"{TILE}s")
            if top > y + 1:
                b.fill(x, y + 1, z, x, top - 1, z, PLASTER)
        elif (x, z) in plan and top - y <= 2:                     # no dark crawl space
            b.fill(x, y + 1, z, x, top - 1, z, "dark_oak_planks") if top > y + 1 else None
            if row[1] == "top":
                b.set(x, top, z, f"{TILE}s")
    for (x, z), row in wing[2].items():                           # gables of the wing
        if roof.get((x, z)) == row:
            for yy in range(y + 2, y + row[0]):
                b.set(x, yy, z, f"{WOOD}_log[axis=x]" if yy == y + 3 else f"{WOOD}_log[axis=y]" if x == 35 else PLASTER(x, yy, z))
    for (x, z), row in wing[1].items():
        if height(row) > height(roof[(x, z)]) + 1:
            b.set(x, y + row[0], z, tile(row).replace(TILE, "polished_deepslate"))
    for z in range(12, 29):                                       # ridge cap
        if b.get(35, y + 6, z) != AIR:
            b.set(35, y + 6, z, "polished_deepslate_slab[type=double]" if z in (12, 28) else f"{TILE}_slab[type=double]")
    # gable of the porch, between its two posts
    for x in range(10, 16):
        for yy in range(y, y + porch[0][(x, 26)][0]):
            b.set(x, yy, 26, f"{WOOD}_log[axis=x]" if yy == y else PLASTER(x, yy, 26))
    for x, yy in ((11, 1), (12, 1), (13, 1), (14, 1), (12, 2), (13, 2)):
        b.set(x, y + yy, 27, "spruce_fence")
    for x in range(8, 18):
        b.set(x, y + porch[0][(x, 27)][0], 27, tile(porch[0][(x, 27)]).replace(TILE, "polished_deepslate"))


# ---------------------------------------------------------------- walls

def cells_of(bay):
    along_x = bay.facing in ("north", "south")
    return [(bay.x + i, bay.z) if along_x else (bay.x, bay.z + i) for i in range(bay.width)]


def outside(bay):
    return {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}[bay.facing]


def shoji(b, bay):
    """Sliding paper screens over the whole bay, with a latticed transom above them."""
    for i, (x, z) in enumerate(cells_of(bay)):
        hinge = "left" if i % 2 == 0 else "right"
        if bay.facing in ("north", "west"):
            hinge = "left" if hinge == "right" else "right"
        for half, y in (("lower", bay.y0), ("upper", bay.y0 + 1)):
            b.set(x, y, z, f"birch_door[facing={TOWARDS[bay.facing]},half={half},hinge={hinge},open=false]")
        b.set(x, bay.y0 + 2, z, "dark_oak_planks")
        dx, dz = outside(bay)
        b.set(x + dx, bay.y0 + 3, z + dz, f"birch_trapdoor[facing={bay.facing},half=bottom,open=true]")


def lattice(b, bay, y, width, tall=2, sill=True):
    """A window of wooden lattice over paper."""
    cells = cells_of(bay)
    start = (len(cells) - width) // 2
    dx, dz = outside(bay)
    for x, z in cells[start:start + width]:
        for yy in range(y, y + tall):
            b.set(x, yy, z, "white_stained_glass")
            b.set(x + dx, yy, z + dz, "spruce_fence")
        if sill:
            b.set(x + dx, y - 1, z + dz, f"spruce_stairs[facing={TOWARDS[bay.facing]},half=top]")


def tatami(b, x0, z0, x1, z1, y):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b.set(x, y, z, f"stripped_bamboo_block[axis={'x' if ((x - x0) // 2 + (z - z0) // 2) % 2 else 'z'}]")


def sliding_wall(b, x0, z0, x1, z1, y0, y1, doors):
    """A light partition; `doors`: (x, z) of paper doors in it."""
    facing = "east" if x0 == x1 else "south"
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in range(y0, y1 + 1):
                b.set(x, y, z, "birch_planks" if y < y1 else "dark_oak_planks")
    for i, (x, z) in enumerate(doors):
        for half, y in (("lower", y0), ("upper", y0 + 1)):
            b.set(x, y, z, f"birch_door[facing={facing},half={half},hinge={'left' if i % 2 else 'right'},open=false]")


def low_table(b, x, z, y, colour, length=2):
    for i in range(length):
        b.set(x + i, y, z, "dark_oak_slab[type=bottom]")
        for dz in (-1, 1):
            b.set(x + i, y, z + dz, f"{colour}_carpet")


def house(b):
    plan = plans.Plan(MAIN, WING)
    plans.base(b, plan, -2, 1, STONE)
    bays = plans.storey(b, plan, 2, 6, WOOD, PLASTER, step=5)
    plans.floor(b, plan, 1, "spruce_planks")
    garden = [v for v in bays if (v.facing == "south" and v.x >= 20) or (v.facing == "west" and v.x > 25)]
    for bay in bays:
        if bay in garden:
            shoji(b, bay)
        elif not (bay.facing == "south" and bay.x < 15):
            lattice(b, bay, 3, 2)

    # the upper storey, on a double floor
    up = plans.Plan(UPPER)
    for x, z in plan.cells:
        if b.get(x, 6, z) == AIR:
            b.set(x, 6, z, "dark_oak_planks")
    for x, z in up.cells:
        b.set(x, 7, z, "spruce_planks")
    lower_roofs(b, plan, 6, up.cells)
    for bay in plans.storey(b, up, 8, 12, WOOD, PLASTER):
        lattice(b, bay, 10, bay.width, sill=False)
    roofs.irimoya(b, *UPPER, 13, TILE, ridge="x", overhang=2, skirt=4, trim="polished_deepslate", gable_fill=PLASTER)
    for x, z in up.room:                                          # flat ceiling under the great roof
        b.set(x, 13, z, "dark_oak_planks")
    x0, x1 = 15, 27
    for x in (x0 - 1, x1 + 1):                                    # ridge-end tiles
        b.set(x, max(y for y in range(14, 24) if b.get(x, y, 15) != AIR), 15, "polished_deepslate")

    # engawa: boards that float above a shadow, round posts and a purlin under the eaves
    deck = {(x, z) for x in range(18, 30) for z in (22, 23)} | {(x, z) for x in (28, 29) for z in range(22, 34)}
    deck |= {(x, z) for x in range(28, 43) for z in (32, 33)}
    for x, z in deck:
        b.set(x, 1, z, "spruce_slab[type=top]")
    line = [(x, 23) for x in range(18, 28)] + [(28, z) for z in range(23, 34)] + [(x, 33) for x in range(29, 43)]
    for x, z in line:
        along = "z" if x == 28 and z not in (23, 33) else "x"
        b.set(x, 5, z, f"{WOOD}_log[axis={along}]")
        b.set(x, 6, z, f"{TILE}s" if b.get(x, 6, z) != AIR else AIR)
    for x, z in ((18, 23), (20, 23), (25, 23), (28, 23), (28, 26), (28, 31), (28, 33), (30, 33), (35, 33), (40, 33), (42, 33)):
        b.fill(x, 1, z, x, 5, z, f"{WOOD}_log[axis=y]")
        b.set(x, 0, z, "polished_andesite")
    for x, z in ((22, 24), (23, 24), (27, 28), (27, 29), (37, 34), (38, 34)):   # stones to step down to the garden
        b.set(x, 1, z, "polished_andesite_slab[type=bottom]")
    for x, z in ((23, 22), (29, 28), (37, 32)):
        b.set(x, 5, z, "spruce_slab[type=bottom]") if b.get(x, 6, z) == AIR else None

    # entrance porch
    b.fill(10, 0, 22, 15, 0, 27, PAVING)
    for x in (10, 15):
        b.fill(x, 1, 26, x, 5, 26, f"{WOOD}_log[axis=y]")
        b.fill(x, 5, 22, x, 5, 25, f"{WOOD}_log[axis=z]")
        b.fill(x, 6, 22, x, 6, 25, f"{TILE}s")
    b.fill(11, 5, 26, 14, 5, 26, f"{WOOD}_log[axis=x]")
    b.fill(11, 1, 22, 14, 1, 22, "polished_andesite_stairs[facing=north,half=bottom]")
    for x, hinge in ((12, "left"), (13, "right")):
        for half, y in (("lower", 2), ("upper", 3)):
            b.set(x, y, 20, f"dark_oak_door[facing=north,half={half},hinge={hinge},open=false]")
        b.set(x, 4, 20, "dark_oak_planks")
    b.fill(12, 1, 21, 13, 1, 21, "polished_andesite")
    b.fill(12, 2, 21, 13, 4, 21, "air")
    for x in (11, 14):
        b.set(x, 4, 25, "lantern[hanging=true]")
        b.set(x, 1, 25, "decorated_pot" if x == 11 else "potted_azalea_bush")
    rooms(b)
    return plan


def rooms(b):
    sliding_wall(b, 20, 11, 20, 19, 2, 5, [(20, 13), (20, 17), (20, 18)])
    sliding_wall(b, 21, 15, 29, 15, 2, 5, [(24, 15), (25, 15)])
    sliding_wall(b, 30, 11, 30, 19, 2, 5, [(30, 12)])
    sliding_wall(b, 31, 18, 38, 18, 2, 5, [(34, 18), (35, 18)])
    sliding_wall(b, 32, 26, 38, 26, 2, 5, [(34, 26), (35, 26)])
    # entrance hall: a lower stone floor, then boards; stairs to the upper floor
    b.fill(12, 1, 18, 14, 1, 19, "polished_andesite")
    interiors.staircase(b, 13, 2, 13, "east", 6, wood="dark_oak")
    for x in (13, 16, 19):
        b.set(x, 2, 11, "barrel[facing=up]")
    b.set(16, 3, 11, "decorated_pot")
    b.set(16, 2, 19, "barrel[facing=up]")
    b.set(16, 3, 19, "potted_bamboo")
    b.set(18, 2, 19, "barrel[facing=up]")
    for z in (15, 16, 17):
        b.set(15, 2, z, "red_carpet")
    # irori room
    tatami(b, 21, 11, 29, 14, 1)
    b.fill(23, 1, 12, 26, 1, 14, "polished_blackstone")
    b.fill(24, 1, 13, 25, 1, 13, "campfire[facing=south,lit=true]")
    b.set(24, 5, 13, "iron_chain[axis=y]")
    b.set(24, 4, 13, "iron_chain[axis=y]")
    for x, z in ((22, 12), (22, 13), (27, 12), (27, 13)):
        b.set(x, 2, z, "blue_carpet")
    b.fill(21, 2, 11, 21, 3, 11, "barrel[facing=south]")
    b.set(29, 2, 14, "barrel[facing=up]")
    # reception room, open to the garden: tokonoma in the east end
    tatami(b, 21, 16, 29, 19, 1)
    b.fill(29, 2, 16, 29, 2, 18, "dark_oak_slab[type=bottom]")
    b.fill(29, 5, 16, 29, 5, 18, "dark_oak_slab[type=top]")
    b.set(29, 4, 17, "white_wall_banner[facing=west]")
    b.set(29, 2, 16, "dark_oak_planks")
    b.set(29, 3, 16, "potted_cherry_sapling")
    b.set(29, 2, 18, "dark_oak_planks")
    b.set(29, 3, 18, "decorated_pot")
    low_table(b, 24, 17, 2, "green", 3)
    # wing
    interiors.furnish(b, 31, 11, 38, 17, 2, "kitchen", wood="dark_oak", hearth=None, keep={(31, 12), (31, 13)}, seed=3)
    tatami(b, 32, 19, 38, 25, 1)
    low_table(b, 34, 22, 2, "cyan", 2)
    b.fill(38, 2, 19, 38, 3, 19, "bookshelf")
    b.fill(38, 2, 25, 38, 3, 25, "bookshelf")
    b.set(38, 2, 20, "barrel[facing=up]")
    b.set(38, 3, 20, "potted_fern")
    tatami(b, 32, 27, 38, 29, 1)
    for z in (27, 29):
        b.set(37, 2, z, "white_bed[facing=east,part=foot]")
        b.set(38, 2, z, "white_bed[facing=east,part=head]")
    b.set(38, 2, 28, "barrel[facing=up]")
    b.set(38, 3, 28, "lantern[hanging=false]")
    b.set(32, 2, 27, "decorated_pot")
    # upper floor: a landing with books, a bedroom
    sliding_wall(b, 21, 13, 21, 17, 8, 11, [(21, 15)])
    tatami(b, 22, 13, 27, 17, 7)
    for z in (14, 16):
        b.set(26, 8, z, "light_gray_bed[facing=east,part=foot]")
        b.set(27, 8, z, "light_gray_bed[facing=east,part=head]")
    b.set(27, 8, 15, "barrel[facing=up]")
    b.set(27, 9, 15, "lantern[hanging=false]")
    b.set(22, 8, 17, "barrel[facing=up]")
    b.fill(15, 8, 16, 15, 8, 17, "bookshelf")
    b.set(15, 9, 17, "potted_bamboo")
    low_table(b, 18, 16, 8, "green", 2)


# ---------------------------------------------------------------- the grounds

def garden_wall(b, ground):
    x0, z0, x1, z1 = YARD
    for x, z in {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1) if x in (x0, x1) or z in (z0, z1)}:
        if z == z1 and 15 <= x <= 19:
            continue
        along_x = z in (z0, z1)
        t = x if along_x else z
        post = t % 6 == 0 or (x in (x0, x1) and z in (z0, z1))
        b.fill(x, min(ground[(x, z)], 0) - 1, z, x, 1, z, STONE)
        b.set(x, 2, z, f"{WOOD}_log[axis=y]" if post else PLASTER(x, 2, z))
        b.set(x, 3, z, f"{TILE}s")
        b.set(x, 4, z, f"{TILE}_slab[type=bottom]")
        for dx, dz in (((0, -1), (0, 1)) if along_x else ((-1, 0), (1, 0))):
            if b.get(x + dx, 3, z + dz) == AIR:
                b.set(x + dx, 3, z + dz, f"{TILE}_slab[type=bottom]")


def gate(b):
    b.fill(15, 0, 52, 19, 0, 56, PAVING)
    for x in (15, 19):
        b.fill(x, 1, 54, x, 5, 54, f"{WOOD}_log[axis=y]")
        b.fill(x, 5, 53, x, 5, 55, f"{WOOD}_log[axis=z]")
        b.set(x, 4, 55, "lantern[hanging=true]")
    b.fill(14, 4, 54, 20, 4, 54, f"{WOOD}_log[axis=x]")
    b.fill(16, 5, 54, 18, 5, 54, PLASTER)
    roofs.pitched(b, 14, 53, 20, 55, 6, TILE, ridge="x", pitch="low", overhang=1, trim="polished_deepslate", gable_fill="dark_oak_planks")
    for x, hinge in ((16, "left"), (18, "right")):                # both leaves stand open
        for half, y in (("lower", 1), ("upper", 2)):
            b.set(x, y, 54, f"dark_oak_door[facing=north,half={half},hinge={hinge},open=true]")
    b.fill(16, 3, 54, 18, 3, 54, "dark_oak_slab[type=top]")


def stone_lantern(b, x, z, y=1, tall=True):
    if tall:
        b.set(x, y, z, "stone_brick_wall")
        y += 1
    b.set(x, y, z, "chiseled_stone_bricks")
    b.set(x, y + 1, z, "lantern[hanging=false]")
    b.set(x, y + 2, z, "stone_brick_slab[type=bottom]")


def dry_garden(b):
    """White gravel raked in lines, smooth around three rocks on their moss."""
    rocks = [(20, 28, 2), (25, 31, 1), (25, 26, 0)]
    for x in range(17, 28):
        for z in range(25, 36):
            if x == 17 or z == 35:
                b.set(x, 0, z, "polished_andesite")
                continue
            d = min(max(abs(x - cx), abs(z - cz)) + 0.5 * min(abs(x - cx), abs(z - cz)) for cx, cz, _ in rocks)
            b.set(x, 0, z, "moss_block" if d <= 1 else "white_concrete_powder" if z % 2 else "light_gray_concrete_powder" if d > 2 else "white_concrete")
    for x, z, tall in rocks:
        b.fill(x, 1, z, x, 1 + tall, z, "andesite")
        b.set(x, 2 + tall, z, "andesite_slab[type=bottom]")
        b.set(x + 1, 1, z, "stone" if tall else "cobbled_deepslate_slab[type=bottom]")
        b.set(x, 1, z + 1, "cobbled_deepslate_slab[type=bottom]")


def bridge(b, x0, x1, z0):
    """A red arched bridge along x, 4 wide: two beams with railings, boards between them."""
    mid = (x0 + x1) / 2
    n = int(mid - x0)
    tops = {n: 1, n - 1: 2, n - 2: 3, n - 3: 4, n - 4: 4}
    for x in range(x0, x1 + 1):
        h = tops.get(int(abs(x - mid)), 5)                        # height of the boards, in half blocks
        y = (h + 1) // 2
        for z in (z0 + 1, z0 + 2):
            b.set(x, y, z, f"mangrove_slab[type={'bottom' if h % 2 else 'top'}]")
            if y > 1 and b.get(x, 0, z) != AIR and "water" not in b.get(x, 0, z):
                b.fill(x, 1, z, x, y - 1, z, STONE)
        for z in (z0, z0 + 3):
            b.set(x, y, z, "mangrove_planks")
            b.set(x, y + 1, z, "stripped_mangrove_log[axis=y]" if abs(x - mid) in (0, n) else "mangrove_fence")
            if abs(x - mid) == n:
                b.set(x, y + 2, z, "mangrove_slab[type=bottom]")


def tea_house(b, x0, z0):
    x1, z1 = x0 + 6, z0 + 5
    earth = Material([("smooth_sandstone", 4), ("packed_mud", 1)], scale=3.0, seed=5, grain=0.1)
    b.fill(x0, -1, z0, x1, 1, z1, STONE)
    elements.timber_frame(b, x0, z0, x1, z1, 2, 5, "stripped_spruce", earth, step=3)
    b.fill(x0, 1, z0 + 1, x0, 1, z1 - 1, "spruce_planks")
    b.fill(x0 + 1, 2, z0 + 1, x1 - 1, 5, z1 - 1, "air")
    tatami(b, x0 + 1, z0 + 1, x1 - 1, z1 - 1, 1)
    for i, z in enumerate((z0 + 1, z0 + 2)):
        for half, y in (("lower", 2), ("upper", 3)):
            b.set(x0, y, z, f"birch_door[facing=east,half={half},hinge={'left' if i == 0 else 'right'},open=false]")
        b.set(x0, 1, z, "spruce_planks")
        b.set(x0, 4, z, "spruce_planks")
        b.set(x0 - 1, 1, z, "polished_andesite_slab[type=bottom]")
    for z in (z0, z1):                                            # round-cornered windows of bamboo lattice
        f = "north" if z == z0 else "south"
        for x in (x0 + 4, x0 + 5):
            b.set(x, 3, z, "white_stained_glass_pane")
            b.set(x, 3, z + (-1 if z == z0 else 1), f"bamboo_trapdoor[facing={f},half=bottom,open=true]")
    roofs.irimoya(b, x0, z0, x1, z1, 6, TILE, ridge="x", overhang=2, skirt=3, trim="polished_deepslate", gable_fill=earth)
    low_table(b, x0 + 2, z0 + 2, 2, "red", 2)
    b.set(x1 - 1, 2, z1 - 1, "potted_bamboo")
    b.set(x1 - 1, 2, z0 + 1, "cauldron")


def clipped(b, x, z, ground, r, leaves="azalea"):
    """A shrub clipped into a low dome."""
    g = ground[(x, z)] + 1
    n = int(r + 1)
    for dx in range(-n, n + 1):
        for dz in range(-n, n + 1):
            for dy in range(n):
                if (dx * dx + dz * dz) / (r * r) + (dy / (r * 0.8)) ** 2 <= 1.05 and b.get(x + dx, g + dy, z + dz) == AIR:
                    b.set(x + dx, g + dy, z + dz, f"{leaves}_leaves[persistent=true]")


def bamboo(b, ground, cells, seed=0):
    import random
    rng = random.Random(seed)
    for x, z in cells:
        if rng.random() < 0.42 and b.get(x, ground[(x, z)] + 1, z) == AIR:
            g, tall = ground[(x, z)], rng.randint(8, 14)
            b.set(x, g, z, "podzol")
            for i in range(1, tall + 1):
                leaves = "large" if i > tall - 2 else "small" if i > tall - 5 else "none"
                b.set(x, g + i, z, f"bamboo[age=1,leaves={leaves},stage=0]")


def make_japanese_house():
    b = Build("japanese_house")
    x0, z0, x1, z1 = YARD

    def relief(x, z):
        out = max(x0 - x, x - x1, z0 - z, z - z1, 0)
        if out > 1:
            return 0 if z > z1 else min(2, (out - 1) // 2) if z < z0 else min(1, (out - 1) // 2)
        mound = 3.4 - ((x - 7) ** 2 / 9 + (z - 37) ** 2 / 16) ** 0.5 * 1.9     # an artificial hill for the pine
        return max(0, round(mound))
    ground = nature.terrain(b, x0 - 6, z0 - 6, x1 + 6, z1 + 6, 0, 0, heightmap=relief, surface=MOSSY)

    nature.pond(b, 30, 45, 7, ground, depth=3, seed=3)
    nature.pond(b, 35, 49, 4, ground, depth=2, seed=5)
    nature.pond(b, 24, 41, 4, ground, depth=2, seed=6)
    for x in range(18, 44):                                       # three ponds that overlap: one water level
        for z in range(35, 54):
            if b.get(x, 0, z) in (AIR, "minecraft:lily_pad", "minecraft:water") or "sugar_cane" in b.get(x, 0, z):
                for y in (0, -1, -2):
                    if b.get(x, y, z) == AIR or any(n in b.get(x, y, z) for n in ("lily_pad", "sugar_cane")):
                        b.set(x, y, z, "water")
                for y in (1, 2, 3):
                    if "sugar_cane" in b.get(x, y, z):
                        b.set(x, y, z, "air")
    plan = house(b)
    garden_wall(b, ground)
    gate(b)
    dry_garden(b)
    bridge(b, 22, 37, 43)
    tea_house(b, 43, 43)

    nature.path(b, [(17, 53), (16, 46), (13, 37), (12, 28)], 3, PAVING, ground=ground)
    steps = [(18, 45), (19, 44), (21, 44), (21, 45), (38, 44), (38, 45), (40, 45), (41, 44),                  # stepping stones
             (39, 41), (39, 39), (40, 37), (22, 37), (21, 39), (20, 41), (43, 38), (45, 36), (46, 34), (46, 32), (45, 30), (46, 28)]
    for x, z in steps:
        if b.get(x, 1, z) == AIR and "water" not in b.get(x, ground[(x, z)], z):
            b.set(x, ground[(x, z)], z, "polished_andesite")
    for x, z, tall in ((19, 50, True), (10, 31, True), (40, 47, False), (20, 37, False), (44, 33, True), (6, 20, True)):
        stone_lantern(b, x, z, ground[(x, z)] + 1, tall)
    b.set(41, 1, 42, "cauldron")

    # kitchen yard, east of the wing
    props.well(b, 47, 1, 13, wood="dark_oak", stone="stone_bricks", seed=1)
    props.garden_bed(b, 45, 18, 50, 24, 0, wood="dark_oak", seed=2)
    props.woodpile(b, 42, 1, 22, facing="east", kind="spruce", length=4, seed=1)

    nature.boulders(b, 10, 40, ground, 1.6, 3, seed=4)
    nature.boulders(b, 37, 39, ground, 1.5, 3, seed=9)
    nature.boulders(b, 4, 16, ground, 1.3, 3, seed=2)
    nature.tree(b, 6, ground[(6, 37)] + 1, 37, "pine", height=14, seed=11)
    nature.tree(b, 48, 1, 37, "cherry", size="small", seed=3)
    nature.tree(b, 6, 1, 49, "cherry", size="medium", seed=8)
    for x, z, r, kind in ((20, 52, 1.6, "azalea"), (22, 51, 1.2, "flowering_azalea"), (13, 51, 1.3, "azalea"), (17, 40, 1.3, "flowering_azalea"),
                          (8, 32, 1.5, "azalea"), (41, 51, 1.8, "azalea"), (39, 52, 1.2, "flowering_azalea"), (4, 27, 1.8, "azalea"),
                          (3, 31, 1.3, "flowering_azalea"), (50, 40, 1.4, "azalea"), (50, 52, 1.3, "azalea"), (26, 52, 1.4, "azalea"),
                          (3, 22, 1.4, "azalea"), (4, 12, 1.5, "flowering_azalea"), (3, 9, 1.2, "azalea"), (33, 37, 1.3, "azalea")):
        clipped(b, x, z, ground, r, kind)
    bamboo(b, ground, [(x, z) for x in range(1, 52) for z in (1, 2, 3) if x < 22 or x > 34], seed=2)
    bamboo(b, ground, [(x, z) for x in range(45, 52) for z in range(4, 9)], seed=3)
    house_and_south = {(x, z) for x, z in ground if z > -2 and -3 < x < x1 + 3 or z > 20}
    nature.woods(b, ground, ("pine", "cherry"), 0.5, ("small", "medium"), keep=house_and_south, seed=6)
    still = {(x, z) for x in range(16, 28) for z in range(24, 36)} | {(x, z) for x, z in plan.cells}
    nature.undergrowth(b, ground, 0.08, flowers=("azure_bluet", "lily_of_the_valley"), seed=7, keep=still)
    physics.mend(b)
    light.brighten(b)
    for x, y, z in light.dark(b):                                 # under the trees, in the corners of the garden wall
        b.set(x, y, z, "lantern[hanging=false]")
    return b


if __name__ == "__main__":
    run(make_japanese_house, "japanese_house")
