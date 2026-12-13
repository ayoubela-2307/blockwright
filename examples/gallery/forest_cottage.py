"""Request (vague): "A cottage in the woods."

Choices: a forester's cottage, storybook rather than grand. Low plastered walls in a dark oak frame carry a
roof twice as tall as they are, which sweeps down over a porch set in the angle of the L plan. Below, one long
room (hearth, stairs, kitchen) with a pantry in the wing; above, two bedrooms under the rafters. The cottage
stands in a clearing of an old mixed wood: one great oak leans over the roof, the trail crosses a brook on a
plank bridge to reach the porch, and the kitchen door opens on a fenced vegetable garden."""
import math

from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, noise, physics, plans, props, roofs

MAIN, WING = (0, 0, 15, 10), (9, 4, 15, 16)     # the front looks south, the porch fills the inner angle
FLOOR, BEAM = 1, 6                              # ground floor boards; beam and boards of the loft
PLOT = (-16, -14, 31, 33)
WOOD, ROOF = "dark_oak", "spruce"
BRIDGE_X = 2                                    # the bridge: rails at x and x + 3, two planks to walk on


def _stair(kind, facing, half="bottom"):
    return f"{kind}_stairs[facing={facing},half={half},shape=straight]"


def _brook(x):
    """z of the middle of the brook."""
    return 24.5 + 2.2 * math.sin((x - 3) / 7.0) + 0.8 * math.sin(x / 3.1)


def _site(b):
    """A clearing at level 0, higher ground in the wood, a brook cut one block deep. Returns the dry ground."""
    def height(x, z):
        off = abs(z - _brook(x))
        if off <= 1.6:
            return -2
        out = max(-4 - x, x - 25, -3 - z, z - 18, 0)
        rise = min(1.0, out / 9) * min(1.0, max(0.0, off - 3) / 5)
        return round(rise * (0.6 + (4.2 if z < 18 else 1.6) * noise.fbm2(x, z, 17, seed=5)))
    ground = nature.terrain(b, *PLOT, 0, 5, depth=2, heightmap=height)
    bed = Material([("gravel", 3), ("sand", 1), ("clay", 1), ("mossy_cobblestone", 1)], scale=2.5, seed=3)
    for (x, z), y in list(ground.items()):
        if y == -2:
            b.set(x, y, z, bed(x, y, z))
            b.set(x, -1, z, "water")
            del ground[(x, z)]
    return ground


def _walls(b, stone, plaster):
    plan = plans.Plan(MAIN, WING)
    plans.base(b, plan, -3, FLOOR, stone)
    bays = plans.storey(b, plan, FLOOR + 1, BEAM, WOOD, plaster)
    for y in (FLOOR, BEAM):
        plans.floor(b, plan, y, "spruce_planks")
    return plan, bays


def _roof(b, plaster):
    (x0, z0, x1, z1), (wx, _, _, wz) = MAIN, WING
    plans.roof(b, [(x0, z0, x1, z1, "x"), (wx, 6, x1, wz, "z")], BEAM + 1, ROOF, trim=WOOD, pitch="swept", overhang=2,
               gable_fill=plaster, gable_frame=WOOD)
    for (x, y, z), state in list(b.blocks.items()):               # old shingles have darkened in patches
        if state.startswith("minecraft:spruce_s") and y > BEAM and noise.value_noise3(x, 2 * y, z, 3.5, 4) > 0.72:
            b.set(x, y, z, state.replace("spruce", WOOD))
    attic = {(x, z) for x in range(1, 15) for z in range(2, 9)} | {(x, z) for x in (11, 12, 13) for z in range(9, 16)}
    for x, z in plans.Plan(MAIN, WING).cells - attic:             # knee walls: the rafters come down to the floor there
        y = BEAM + 1
        while b.get(x, y, z) == "minecraft:air":
            b.set(x, y, z, "spruce_planks")
            y += 1
    for x, z, side in ((0, 6, "west"), (x1, 4, "east"), (x1, 6, "east"), (11, wz, "south"), (13, wz, "south")):
        elements.window(b, x, BEAM + 2, z, side, height=1 if side == "south" else 2, recess=0, sill=ROOF)
    roofs.dormer(b, 4, BEAM + 2, 9, "south", ROOF, plaster, trim=WOOD)
    roofs.dormer(b, 7, BEAM + 2, 1, "north", ROOF, plaster, trim=WOOD)


def _porch(b, stone):
    """The main roof runs on down over a deck in the angle of the two wings."""
    b.fill(0, -3, 11, 8, 0, 13, stone)
    b.fill(0, FLOOR, 11, 8, FLOOR, 13, "spruce_planks")
    b.fill(0, FLOOR, 13, 8, FLOOR, 13, "stripped_dark_oak_log[axis=x]")
    for x in range(-2, 9):
        edge = WOOD if x == -2 else ROOF
        b.set(x, BEAM, 13, f"{edge}_planks")
        b.set(x, BEAM, 14, f"{edge}_slab[type=bottom]")
    for x in (0, 4, 8):
        elements.beam(b, (x, FLOOR + 1, 13), (x, BEAM - 1, 13), WOOD)
    for x, side in ((1, "west"), (3, "east"), (5, "west"), (7, "east")):
        b.set(x, BEAM - 1, 13, _stair(WOOD, side, "top"))
    for x in (1, 2, 3):
        b.set(x, FLOOR + 1, 13, f"{WOOD}_fence")
    for z in (11, 12):
        b.set(0, FLOOR + 1, z, f"{WOOD}_fence")
    for x in (5, 6, 7):
        b.set(x, FLOOR, 14, _stair("cobblestone", "north"))
    props.bench(b, 2, FLOOR + 1, 11, "south", ROOF, 2)


def _openings(b, bays):
    """Returns the cells in front of the two doors."""
    front = [bay for bay in bays if bay.facing == "south" and bay.z == 9]
    entry = front[-1]
    kitchen = next(bay for bay in bays if bay.facing == "east" and bay.z <= 6 <= bay.z + bay.width)
    doors = [plans.door(b, entry, WOOD, step=None), plans.door(b, kitchen, ROOF, step="cobblestone")]
    for bay in bays:
        if bay not in (entry, kitchen) and not (bay.facing == "west" and bay.x == 1 and bay.z < 5):     # the hearth is there
            plans.window(b, bay, FLOOR + 2, width=min(2, bay.width), wood=ROOF, shutters=bay.width >= 3,
                         flowers=bay.facing == "south" and bay.z > 10)
    return doors


def _inside(b, brick):
    y0, y1 = FLOOR + 1, BEAM + 1
    stairs = interiors.staircase(b, 4, y0, 2, "east", 5, ROOF)
    # the hearth on the west wall, its flue through the loft
    b.fill(2, y0, 3, 2, BEAM, 5, brick)
    b.set(2, y0, 4, "campfire[facing=east,lit=true,signal_fire=false]")
    b.set(2, y0 + 1, 4, "air")
    b.set(2, FLOOR, 4, "bricks")
    b.fill(2, BEAM, 3, 3, 18, 4, brick)
    for x in range(1, 5):                                         # its crown: a corbelled rim around the embers
        for z in range(2, 6):
            if x in (2, 3) and z in (3, 4):
                b.set(x, 19, z, "campfire[facing=south,lit=true,signal_fire=true]")
            elif x in (2, 3) or z in (3, 4):
                b.set(x, 19, z, _stair("cobblestone", "east" if x == 1 else "west" if x == 4 else "south" if z == 2 else "north", "top"))
    hearth = {(x, z) for x in (2, 3) for z in (3, 4, 5)}
    interiors.furnish(b, 2, 2, 8, 8, y0, "living", ROOF, "green", None, stairs | hearth | {(5, 3), (5, 4)}, 3)
    b.set(5, y0, 3, _stair(ROOF, "east"))                         # an armchair and a rug before the fire
    for x in range(4, 8):
        for z in range(3, 7):
            if b.get(x, y0, z) == "minecraft:air":
                b.set(x, y0, z, "green_carpet")
    interiors.furnish(b, 9, 2, 13, 8, y0, "kitchen", ROOF, hearth=None, keep=stairs, seed=4)
    interiors.furnish(b, 11, 10, 13, 14, y0, "storage", ROOF, hearth=None, keep={(12, 10), (12, 11)}, seed=5)
    for z in range(2, 9):                                         # a wall between the two bedrooms
        y = y1
        while b.get(10, y, z) == "minecraft:air":
            b.set(10, y, z, "stripped_spruce_wood[axis=y]")
            y += 1
    elements.door(b, 10, y1, 5, "west", wood=ROOF)
    interiors.furnish(b, 1, 2, 9, 8, y1, "bedroom", ROOF, "green", None, stairs | hearth, 6)
    interiors.furnish(b, 11, 2, 14, 8, y1, "library", ROOF, "red", None, {(12, 8), (12, 7)}, 7)
    interiors.furnish(b, 11, 9, 13, 15, y1, "bedroom", ROOF, "red", None, {(12, 9), (12, 10), (11, 15), (13, 15)}, 8)


def _bridge(b):
    x, mid = BRIDGE_X, round(_brook(BRIDGE_X + 1.5))
    for z in range(mid - 4, mid + 5):
        high = abs(z - mid) <= 2
        for i in range(4):
            b.set(x + i, 1, z, f"spruce_slab[type={'top' if high else 'bottom'}]")
            if high and i in (0, 3):
                b.set(x + i, 1, z, "stripped_dark_oak_log[axis=z]")
                b.set(x + i, 2, z, f"{WOOD}_fence")
    for i, z in ((0, mid + 2), (3, mid - 2)):
        b.set(x + i, 3, z, "lantern[hanging=false]")
    return mid


def _outside(b, ground, doors):
    (gx, gz), (kx, kz) = doors
    mid = _bridge(b)
    tx = BRIDGE_X + 1
    nature.trail(b, [(6, 15), (6, 17), (tx, mid - 5)], ground, 3, seed=1)
    nature.trail(b, [(tx, mid + 5), (tx - 1, 31), (tx - 4, 33)], ground, 3, seed=2)
    nature.trail(b, [(kx, kz), (18, 12), (16, 19), (6, 18)], ground, 2, seed=3)
    walked = {(x, z) for x, z in ground if any(k in b.get(x, ground[(x, z)], z) for k in ("path", "coarse", "rooted", "gravel"))}

    at = lambda x, z: ground[(x, z)] + 1
    props.garden_bed(b, 20, 1, 24, 9, 0, wood=ROOF, seed=5)
    props.fence_line(b, [(19, 5), (19, -1), (26, -1), (26, 11), (19, 11), (19, 8)], ground, ROOF, seed=6)
    props.scarecrow(b, 25, at(25, 5), 5, "west")
    props.woodpile(b, -2, at(-2, 3), 3, "west", ROOF, 5, 2, seed=4)
    nature.stump(b, -5, at(-5, 8), 8, "oak", 1, seed=2)
    props.lamp_post(b, BRIDGE_X - 1, at(BRIDGE_X - 1, mid - 5), mid - 5, "hanging", ROOF, facing="east")
    props.lamp_post(b, 18, at(18, 13), 13, "hanging", ROOF, facing="west")
    props.flower_bed(b, 10, 18, 14, 18, 0, "north", seed=3)
    for x, z, kind, size, seed in ((-7, -4, "oak", "large", 12), (8, -10, "spruce", "large", 3), (-12, 5, "birch", "medium", 4),
                                   (27, 17, "birch", "medium", 5), (16, -11, "dark_oak", "medium", 9)):
        nature.tree(b, x, at(x, z), z, kind, size=size, seed=seed)
    nature.overgrow(b, box=((-1, 1, -1), (16, 8, 17)), amount=0.15, seed=6)
    for i, (x, z, kind) in enumerate(((-2, 11, "flowering_azalea"), (17, 15, "oak"), (17, 0, "oak"), (-2, 0, "azalea"))):
        nature.bush(b, x, at(x, z), z, 1, seed=i, kind=kind)
    nature.boulders(b, -6, 20, ground, 1.8, 3, seed=2)
    nature.fallen_log(b, 18, at(18, 21), 21, "oak", 5, "east", seed=3)
    clearing = {(x, z) for x, z in ground if -5 <= x <= 26 and -3 <= z <= 20
                or 5 <= x + z <= 29 and z > x or 6 <= x + z <= 33 and x > z and z < 10}     # and a glade on the two sides it is seen from
    nature.woods(b, ground, ("oak", "spruce", "birch"), 1.0, ("small", "medium", "medium", "large"), keep=walked | clearing,
                 clearings=0.0, seed=9)
    steps = {(x, z) for x in range(4, 9) for z in range(14, 17)} | {(kx + i, kz + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    nature.undergrowth(b, ground, 0.2, seed=7, keep=steps)


def make_forest_cottage():
    b = Build("forest_cottage")
    stone = Material([("cobblestone", 5), ("stone", 1), ("mossy_cobblestone", 3)], scale=2.5, seed=1)
    plaster = Material([("calcite", 5), ("white_concrete", 2)], scale=3.0, seed=2)
    brick = Material([("cobblestone", 4), ("andesite", 1), ("stone", 1)], scale=2.0, seed=5)
    ground = _site(b)
    _, bays = _walls(b, stone, plaster)
    _roof(b, plaster)
    _porch(b, stone)
    doors = _openings(b, bays)
    _inside(b, brick)
    _outside(b, ground, doors)
    physics.mend(b)                                              # nothing that the game would drop
    light.brighten(b)                                            # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_forest_cottage, "forest_cottage")
