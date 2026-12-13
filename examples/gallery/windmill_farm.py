"""Request (vague): "A small farm with a windmill, a barn and fields." Direct mode, no recipe for either building.
Choices: a smock mill on a knoll as the landmark (stone foot, plaster body that narrows, gallery, four cloth sails,
three furnished floors), a red gambrel barn with pale timber, hayloft, stalls and a lean-to, a paddock between them;
a wheat field half harvested, strips of vegetables and a pumpkin patch in front, so that nothing hides the buildings."""
import math

from _common import run

from mcbuild import Build, Material, elements, light, nature, paint, physics, plans, props, roofs
from mcbuild.noise import fbm2, hash01, value_noise3

ROOF = ["cobbled_deepslate", "deepslate_tile"]                # one roof colour for the whole farm
DARK, PALE = "dark_oak", "stripped_pale_oak"
MILL, KNOLL = (21, -13), 4                                   # centre and height of the knoll
BARN = (-23, -24)                                            # north-west corner
YARD = (-5, -2)                                              # where the trails meet


# ---------------------------------------------------------------- windmill

def octagon(r, h=2):
    """Cells of an octagon 2r + 1 wide whose straight sides are 2h + 1 long."""
    return {(x, z) for x in range(-r, r + 1) for z in range(-r, r + 1) if abs(x) + abs(z) <= r + h}


def sails(b, y, z, length=12):
    """Four sails in the plane `z`, turning around (0, y): a spar, two columns of cloth, a lattice edge."""
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        px, py = -dy, dx                                     # the side that carries the cloth
        axis = "x" if dx else "y"
        for u in range(1, length + 1):
            b.set(dx * u, y + dy * u, z, f"dark_oak_wood[axis={axis}]")
            if u < 4:
                continue
            batten = u % 4 == 0
            for v in (1, 2, 3):
                cloth = "white_wool" if not batten and v < 3 else "dark_oak_fence"
                b.set(dx * u + px * v, y + dy * u + py * v, z, cloth)


def make_mill():
    """Centre (0, 0), ground surface at y = 0."""
    b = Build("mill")
    plaster = "calcite"                                      # the dark frame breaks it up
    storeys = [(6, 2, 6), (5, 7, 14), (4, 15, 21)]           # radius, first and last layer
    for x, z in octagon(7):
        b.fill(x, -4, z, x, 0, z, "gray_wool")
    for x, z in octagon(6):
        b.fill(x, 1, z, x, 1, z, "gray_wool")
    for x, z in octagon(7) - octagon(6):                     # a sloping kerb
        facing = "west" if x > 4 else "east" if x < -4 else "north" if z > 0 else "south"
        b.set(x, 1, z, f"cobblestone_stairs[facing={facing}]")
    for r, y0, y1 in storeys:
        inner = octagon(r - 1, 1)
        for x, z in octagon(r) - inner:
            corner = (abs(x), abs(z)) in ((r, 2), (2, r))
            wall = "gray_wool" if r == 6 else f"{DARK}_log[axis=y]" if corner else plaster
            b.fill(x, y0, z, x, y1, z, wall)
            if r < 6 and max(abs(x), abs(z)) == r and min(abs(x), abs(z)) < 2:
                b.set(x, y1, z, f"{DARK}_log[axis={'x' if abs(z) == r else 'z'}]")
            elif r < 6 and not corner:
                b.set(x, y1, z, f"{DARK}_planks")
        for x, z in inner:
            b.fill(x, y0, z, x, y1, z, "air")
    for r, y in ((5, 1), (4, 7), (4, 14), (3, 21)):          # floors; y = 7 and 14 are wall layers too
        for x, z in octagon(r, 1):
            b.set(x, y, z, "spruce_planks" if y != 1 else Material([("stone_bricks", 3), ("smooth_stone", 1)], seed=2))
    for x, z in octagon(5) - octagon(4):                     # a dripstone course where the body narrows
        if b.get(x, 15, z) == "minecraft:air":
            b.set(x, 15, z, f"{DARK}_slab[type=bottom]")

    # the gallery from which the miller sets the sails
    for x, z in octagon(8, 3) - octagon(5):
        b.set(x, 7, z, "spruce_planks")
    for x, z in octagon(8, 3) - octagon(7, 2):               # two cells on the slanted sides: fences join along the axes
        b.set(x, 8, z, f"{DARK}_fence")
        if max(abs(x), abs(z)) == 8:
            b.set(x, 7, z, f"{DARK}_log[axis={'x' if abs(z) == 8 else 'z'}]")
    for side in (-1, 1):
        for k in (-2, 2):
            b.set(7 * side, 6, k, f"{DARK}_stairs[facing={'west' if side > 0 else 'east'},half=top]")
            b.set(k, 6, 7 * side, f"{DARK}_stairs[facing={'north' if side > 0 else 'south'},half=top]")

    # openings: the door looks at the farmyard (west), the sails at the open land (south)
    elements.door(b, -6, 2, 0, "west", wood="spruce")
    b.set(-6, 4, 0, "chiseled_stone_bricks")
    b.set(-5, 2, 0, "air")
    b.fill(-7, 1, -1, -7, 1, 1, "stone_brick_stairs[facing=east]")
    b.set(-7, 6, 0, "lantern[hanging=true]")
    for x, z, facing in ((6, 0, "east"), (0, -6, "north"), (0, 6, "south")):
        elements.window(b, x, 3, z, facing, sill="stone_brick")
    elements.door(b, 0, 8, -5, "north", wood="spruce")
    for x, z, facing in ((5, 0, "east"), (-5, 0, "west"), (0, 5, "south")):
        elements.window(b, x, 9, z, facing, sill="spruce")
    for x, z, facing in ((4, 0, "east"), (-4, 0, "west"), (0, 4, "south"), (0, -4, "north")):
        elements.window(b, x, 17, z, facing, sill="spruce")

    # the cap, turned into the wind
    roofs.pitched(b, -4, -5, 4, 4, 22, ROOF, ridge="z", pitch="swept", trim=DARK, gable_fill="spruce_planks", gable_frame=DARK)
    for x, z in octagon(4):
        if b.get(x, 21, z) == "minecraft:air":
            b.set(x, 21, z, "spruce_planks")
    hub = 24
    b.fill(0, hub, -3, 0, hub, 6, "stripped_spruce_log[axis=z]")
    b.set(0, hub, 7, f"{DARK}_button[face=wall,facing=south]")
    sails(b, hub, 6)
    # inside: one stair around the great shaft; flour below, the miller's room, the stones above
    for y in (7, 14):
        b.fill(-1, y, -1, 1, y, 1, "air")
    elements.spiral_stairs(b, 0, 0, 2, 14, 1, "spruce", core="stripped_spruce_log[axis=y]", arrive="south", landings=[7])
    b.fill(0, 14, 0, 0, 24, 0, "stripped_spruce_log[axis=y]")
    for x, y, z, s in (
            (4, 2, 2, "barrel[facing=up]"), (4, 3, 2, "barrel[facing=west]"), (3, 2, 3, "barrel[facing=up]"), (4, 2, 1, "composter[level=8]"),
            (2, 2, 4, "white_wool"), (1, 2, 5, "white_wool"), (2, 3, 4, "white_carpet"), (5, 2, -1, "chest[facing=west]"),
            (3, 2, -3, "crafting_table"), (4, 2, -2, "barrel[facing=up]"), (-2, 2, 4, "hay_block[axis=y]"), (-3, 2, 3, "hay_block[axis=x]"),
            (-3, 3, 3, "hay_block[axis=z]"), (-1, 2, 5, "hay_block[axis=y]"), (-3, 2, -3, "barrel[facing=up]"), (-2, 2, -4, "barrel[facing=up]"),
            (-3, 3, -3, "potted_fern"),
            # the miller's room
            (3, 8, 2, "red_bed[facing=east,part=foot]"), (4, 8, 2, "red_bed[facing=east,part=head]"), (3, 8, 3, "barrel[facing=up]"),
            (3, 9, 3, "lantern[hanging=false]"), (-3, 8, 2, "bookshelf"), (-3, 9, 2, "bookshelf"), (-2, 8, 3, "chest[facing=north]"),
            (-4, 8, -1, "spruce_stairs[facing=north]"), (-3, 8, -2, "spruce_fence"), (-3, 9, -2, "white_carpet"), (3, 8, -2, "smoker[facing=west]"),
            (2, 8, -3, "barrel[facing=up]"), (2, 9, -3, "potted_dandelion"), (4, 8, 0, "red_carpet"), (3, 8, 0, "red_carpet"),
            # two pairs of stones, driven by the great wheel
            (3, 15, -1, "smooth_stone"), (3, 15, 0, "smooth_stone"), (3, 16, -1, "smooth_stone_slab[type=bottom]"), (3, 16, 0, "smooth_stone_slab[type=bottom]"),
            (-3, 15, -1, "smooth_stone"), (-3, 15, 0, "smooth_stone"), (-3, 16, -1, "smooth_stone_slab[type=bottom]"),
            (-3, 16, 0, "smooth_stone_slab[type=bottom]"), (-2, 15, -2, "hay_block[axis=y]"), (2, 15, -2, "barrel[facing=up]"),
            (2, 15, 2, "white_wool"), (-2, 15, 2, "barrel[facing=up]")):
        b.set(x, y, z, s)
    for x in range(-2, 3):
        for z in range(-2, 3):
            if (x or z) and abs(x) + abs(z) < 4:             # the great spur wheel
                b.set(x, 19, z, "spruce_slab[type=top]" if max(abs(x), abs(z)) == 1 else "stripped_oak_wood[axis=y]")
    for x in (-3, 3):
        b.fill(x, 17, 0, x, 19, 0, "spruce_fence")
    paint.weather(b, "gray_wool", ["andesite", "stone", "cobblestone", "stone_bricks", "mossy_stone_bricks"], reach=5, seed=3)
    return b


# ---------------------------------------------------------------- barn

def make_barn():
    """13 x 17 from (0, 0), gable and great door to the south, lean-to on the west side (the farm mirrors it); ground at y = 0."""
    b = Build("barn")
    plan = plans.Plan((0, 0, 12, 16))
    stone = Material([("cobblestone", 3), ("stone", 2), ("mossy_cobblestone", 1)], seed=5)
    boards = Material([("mangrove_planks", 5), ("stripped_mangrove_wood[axis=y]", 2)], scale=2.0, seed=6)
    plans.base(b, plan, -3, 0, stone)
    plans.floor(b, plan, 0, Material([("packed_mud", 3), ("coarse_dirt", 2)], seed=8))
    bays = plans.storey(b, plan, 1, 6, PALE, lambda x, y, z: stone(x, y, z) if y == 1 else boards(x, y, z))
    roofs.pitched(b, 0, 0, 12, 16, 7, ROOF, ridge="z", pitch="gambrel", trim="pale_oak", gable_fill=boards, gable_frame=PALE)
    for bay in bays:
        if bay.facing == "north" and bay.middle[0] == 6:
            plans.door(b, bay, wood="spruce", step=None)
            b.fill(5, 0, 0, 7, 0, 0, "cobblestone")
        elif not (bay.facing == "south" and bay.middle[0] == 6) and bay.facing != "west":
            plans.window(b, bay, 3, width=1, wood="pale_oak")

    # the great door, its leaves slid aside on a rail
    b.fill(5, 1, 15, 7, 4, 16, "air")
    b.fill(5, 5, 16, 7, 5, 16, f"{PALE}_log[axis=x]")
    b.fill(5, 0, 14, 7, 0, 16, "packed_mud")
    for x0 in (2, 8):
        b.fill(x0, 1, 17, x0 + 2, 4, 17, "spruce_trapdoor[facing=south,half=bottom,open=true]")
    b.fill(1, 5, 17, 11, 5, 17, f"{DARK}_slab[type=bottom]")
    # the hay door and its hoist
    b.fill(5, 8, 16, 7, 9, 16, "air")
    for x, facing in ((4, "south"), (8, "south")):
        b.fill(x, 8, 17, x, 9, 17, f"spruce_trapdoor[facing={facing},half=bottom,open=true]")
    b.fill(6, 11, 14, 6, 11, 19, f"{DARK}_log[axis=z]")
    b.set(6, 10, 19, "iron_chain[axis=y]")
    b.set(6, 9, 19, "hay_block[axis=y]")
    # a louvred cupola airs the hay
    b.fill(5, 12, 7, 7, 15, 9, f"{PALE}_log[axis=y]")
    for x, z, f in ((6, 7, "north"), (6, 9, "south"), (5, 8, "west"), (7, 8, "east")):
        b.fill(x, 14, z, x, 15, z, f"spruce_trapdoor[facing={f},half=bottom,open=true]")
    b.fill(6, 12, 8, 6, 15, 8, "air")
    roofs.hip(b, 5, 7, 7, 9, 16, "deepslate_tile")
    b.set(6, 19, 8, "lightning_rod")

    # lean-to
    for i, (y, kind) in enumerate(((6, "bottom"), (5, "top"), (5, "bottom"), (4, "top"), (4, "bottom"), (3, "top"))):
        for z in range(0, 17):
            edge = z in (0, 16)
            b.set(-1 - i, y, z, f"{'pale_oak' if edge else 'cobbled_deepslate'}_slab[type={kind}]")
    for z in range(1, 16):
        b.set(-5, 3, z, f"{PALE}_log[axis=z]")
        for x in range(-5, 0):
            b.set(x, 0, z, Material([("coarse_dirt", 3), ("packed_mud", 2), ("rooted_dirt", 1)], seed=9))
    for z in (1, 6, 10, 15):
        b.fill(-5, 1, z, -5, 2, z, f"{PALE}_log[axis=y]")
        b.fill(-4, 3, z, -1, 3, z, f"{PALE}_log[axis=x]")

    # stalls, hayloft
    for z in range(2, 15):
        for x in (*range(2, 5), *range(8, 11), *(range(5, 8) if z < 6 else ())):
            b.set(x, 6, z, "spruce_planks")
        for x in (4, 8):
            if z >= 6:
                b.set(x, 7, z, "spruce_fence")
    b.fill(5, 7, 5, 7, 7, 5, "spruce_fence")
    for z in (5, 9, 13):
        for x, out in ((4, 2), (8, 10)):
            b.fill(x, 1, z, x, 5, z, f"{PALE}_log[axis=y]")
            for xx in range(min(x, out), max(x, out) + 1):
                if xx != x:
                    b.set(xx, 1, z, "spruce_fence")
        b.fill(5, 6, z, 7, 6, z, f"{PALE}_log[axis=x]")
        b.set(6, 5, z, "lantern[hanging=true]")
    for z0 in (2, 6, 10):
        for x, back in ((4, 2), (8, 10)):
            b.fill(x, 1, z0, x, 1, z0 + 2, "spruce_fence")
            b.set(x, 1, z0 + 1, f"spruce_fence_gate[facing=east,open={'true' if x == 4 and z0 == 6 else 'false'}]")
            b.set(back, 1, z0, "hay_block[axis=y]")
            b.set(back, 1, z0 + 2, "water_cauldron[level=3]")
    b.set(2, 1, 14, "barrel[facing=up]")
    b.set(3, 1, 14, "barrel[facing=up]")
    b.set(2, 2, 14, "barrel[facing=east]")
    b.set(10, 1, 14, "crafting_table")
    b.set(9, 1, 14, "composter[level=4]")
    b.fill(7, 1, 13, 7, 6, 13, "ladder[facing=west]")
    b.set(8, 7, 13, "air")
    for x in (2, 3, 9, 10, 5, 6, 7):                         # hay, stacked by armfuls
        for z in range(2, 15 if x < 5 or x > 7 else 5):
            if x in (9, 10) and z > 11 or x == 3 and z % 5 == 4 or x == 6:
                continue
            top = int(1 + 2.4 * value_noise3(x, 0, z, 3.0, 5)) if x not in (3, 9) else int(2 * value_noise3(x, 0, z, 3.0, 8) + 0.4)
            if top:
                b.fill(x, 7, z, x, 6 + top, z, f"hay_block[axis={'x' if hash01(x, 1, z, 3) < 0.5 else 'z'}]")
    return b


# ---------------------------------------------------------------- land

def land(x, z):
    """Level fields and yard, a knoll for the mill, rising ground behind."""
    d = math.hypot(x - MILL[0], z - MILL[1])
    t = min(1.0, max(0.0, (17.5 - d) / 8))
    knoll = KNOLL * t * t * (3 - 2 * t)
    out = max(0.0, abs(x) - 33, -25 - z, z - 25)             # how far outside the worked land
    wild = min(1.0, out / 4) * (4.0 * fbm2(x, z, 20, seed=8) - (0.6 if z < 0 else 1.6))
    return round(max(knoll, wild if d > 10 else knoll))


def wheat_field(b, cells, stubble):
    """Rows along x, ripe in patches, two ditches; the part in `stubble` is already cut."""
    for x, z in cells:
        if z in (8, 17) and not stubble(x, z):
            b.set(x, 0, z, "water")
        elif stubble(x, z):
            b.set(x, 0, z, Material([("coarse_dirt", 3), ("rooted_dirt", 1), ("dirt_path", 1)], seed=2) if z % 3 else "packed_mud")
        else:
            b.set(x, 0, z, "farmland[moisture=7]")
            ripe = value_noise3(x, 0, z, 7.0, 6)
            if hash01(x, 3, z, 1) > 0.03:
                b.set(x, 1, z, f"wheat[age={7 if ripe > 0.2 else 6}]")


def make_windmill_farm():
    b = Build("windmill_farm")
    ground = nature.terrain(b, -38, -32, 40, 30, 0, 5, heightmap=land)
    b.paste(make_barn().mirrored("x"), BARN[0] + 5, 0, BARN[1])      # its lean-to opens on the paddock
    b.paste(make_mill(), MILL[0], KNOLL, MILL[1])

    # trails: from the south between the fields, to the barn, up to the mill
    nature.trail(b, [(-4, 30), (-5, 20), (-3, 8), YARD], ground, 3, seed=1)
    nature.trail(b, [YARD, (-10, -4), (-17, -5), (-17, -7)], ground, 4, seed=2)
    nature.trail(b, [YARD, (3, -4), (9, -8), (13, -13)], ground, 3, seed=3)
    nature.trail(b, [(-17, -5), (-27, -4), (-38, -1)], ground, 3, seed=4)
    nature.trail(b, [(5, -4), (14, 2), (23, 7)], ground, 2, seed=9)

    for x in range(4, 13):                                   # steps where the mill path climbs
        for z in range(-16, -2):
            y = ground[(x, z)]
            if "path" in b.get(x, y, z) and ground[(x + 1, z)] == y + 1 and b.get(x, y + 1, z) == "minecraft:air":
                b.set(x, y, z, "dirt")
                b.set(x, y + 1, z, "cobblestone_stairs[facing=east]")

    # fields
    def corner(x, z, box):                                   # worn, rounded corners
        x0, z0, x1, z1 = box
        return min(x - x0, x1 - x) + min(z - z0, z1 - z) < 2
    west = (-32, 4, -10, 23)
    wheat_field(b, [(x, z) for x in range(west[0], west[2] + 1) for z in range(west[1], west[3] + 1) if not corner(x, z, west)],
                lambda x, z: x + 1.2 * math.sin(z) > -17 and z > 12)
    props.fence_line(b, [(-33, 3), (-8, 3), (-8, 24), (-33, 24), (-33, 3)], ground, gates=[(-8, 19), (-8, 20), (-18, 3)], worn=0.05, seed=2)
    for x, z, axis in ((-15, 15, "x"), (-12, 20, "z")):      # round bales
        b.fill(x, 1, z, x + 1, 2, z + 1, f"hay_block[axis={axis}]")
    b.set(-13, 1, 14, "hay_block[axis=z]")
    b.set(-16, 1, 21, "hay_block[axis=x]")
    props.scarecrow(b, -24, 1, 12, "south")
    strips = ("carrots", "potatoes", "beetroots", "wheat")
    for x in range(1, 16):                                   # strips of vegetables, rows along z
        for z in range(4, 25):
            if corner(x, z, (1, 4, 15, 24)):
                continue
            if x in (4, 12):
                b.set(x, 0, z, "water")
            elif x == 8:
                b.set(x, 0, z, Material([("dirt_path", 3), ("coarse_dirt", 1)], seed=7))
            else:
                crop = strips[(x > 4) + (x > 8) + (x > 12)]
                age = 3 if crop == "beetroots" else 7
                b.set(x, 0, z, "farmland[moisture=7]")
                young = z > 15 and crop != "carrots"
                if hash01(x, 4, z, 2) > 0.05:
                    b.set(x, 1, z, f"{crop}[age={max(1, round(age * (0.45 if young else 0.9 + 0.1 * hash01(x, 5, z, 3))))}]")
    for z in (9, 18):                                        # planks over the ditches
        for x in (4, 12):
            b.set(x, 1, z, "spruce_slab[type=bottom]")
    for x in range(21, 34):                                  # pumpkins and melons on both sides of a ditch
        for z in range(8, 18):
            if corner(x, z, (21, 8, 33, 17)):
                continue
            kind = "pumpkin" if x < 27 else "melon"
            if x == 27:
                b.set(x, 0, z, "water")
            elif (z - 8) % 3 == 1:
                b.set(x, 0, z, "farmland[moisture=7]")
                b.set(x, 1, z, f"{kind}_stem[age={4 + int(4 * hash01(x, 1, z, 4))}]")
            else:
                b.set(x, 0, z, Material([("coarse_dirt", 2), ("rooted_dirt", 1)], seed=12))
                if hash01(x, 2, z, 7) < 0.27:
                    b.set(x, 1, z, kind)

    # paddock between the barn and the knoll
    props.fence_line(b, [(-5, -9), (4, -9), (4, -23), (-5, -23)], ground, gates=[(-3, -9), (-2, -9)], worn=0.0, seed=5)
    b.fill(1, 1, -22, 3, 1, -22, "water_cauldron[level=3]")
    b.fill(-3, 1, -21, -2, 1, -20, "hay_block[axis=y]")
    b.set(-3, 2, -21, "hay_block[axis=x]")

    # life, where the work is
    props.well(b, -1, 1, -5, seed=1)
    props.cart(b, -25, 1, -5, "east", load="hay", seed=3)
    props.crates(b, -11, 1, -6, 5, seed=4)
    props.woodpile(b, -24, 1, -22, "west", "oak", 5, 2, seed=2)
    props.crates(b, -9, 1, -13, 5, seed=8)
    b.fill(-9, 1, -20, -9, 2, -16, "hay_block[axis=x]")
    b.fill(-8, 1, -19, -8, 1, -17, "hay_block[axis=z]")
    props.cart(b, 12, KNOLL + 1, -18, "south", load="barrels", seed=6)
    props.bench(b, 22, KNOLL + 1, -4, "south", "dark_oak", 2)
    for x, z, f in ((-8, 0, "east"), (6, -8, "south"), (-7, 26, "east"), (-30, -6, "south")):
        props.lamp_post(b, x, ground[(x, z)] + 1, z, "hanging", facing=f)

    nature.pond(b, 27, 24, 5, ground, depth=2, seed=4)
    nature.boulders(b, 34, -2, ground, 2.2, 4, seed=3)
    nature.boulders(b, 12, 0, ground, 1.5, 3, seed=6)
    for i, (x, z, kind, size) in enumerate(((-33, -27, "oak", "large"), (-7, -28, "oak", "medium"), (36, 22, "willow", "small"), (37, 4, "birch", "medium"),
                                            (4, -28, "birch", "medium"), (-36, 8, "oak", "small"))):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind, size=size, seed=20 + i)
    keep = {(x, z) for x, z in ground if z > -26 and x < 35 or z > 10}
    nature.woods(b, ground, ("oak", "birch"), 0.5, ("small", "medium", "small"), keep=keep, seed=6)
    for i, (x, z) in enumerate(((-9, -7), (-30, -8), (13, -5), (29, -8), (17, 22))):
        nature.bush(b, x, ground[(x, z)] + 1, z, 1, seed=i, kind=("oak", "azalea", "flowering_azalea")[i % 3])
    nature.undergrowth(b, ground, 0.16, seed=5, keep={(-17, -7), (-18, -7), (-16, -7), (13, -13), (12, -13)})
    light.brighten(b)                                        # no dark corner for monsters
    physics.mend(b)                                          # nothing that the game would drop
    return b


if __name__ == "__main__":
    run(make_windmill_farm, "windmill_farm")
