"""Request (vague): "A medieval tavern with rooms upstairs." Direct mode, `plans` for an L-shaped house.
Choices: a stone ground floor, a timbered storey that juts out over the lane, a round stair tower in the
angle of the two wings, a yard with a well, barrels and a cart."""
from _common import run
from mcbuild import Build, Material, elements, interiors, light, nature, physics, plans, props, roofs, shapes


def make_coaching_inn():
    b = Build("coaching_inn")
    ground = nature.terrain(b, -13, -15, 33, 31, 0, 2.2, scale=26, seed=7)
    for (x, z), y in list(ground.items()):                        # level under the house and its yard
        d = max(0, -3 - x, x - 24, -4 - z, z - 21)
        new = round(y * min(1, d / 5))
        for yy in range(min(y, new), max(y, new) + 1):
            b.set(x, yy, z, "air" if yy > new else "dirt")
        b.set(x, new, z, "grass_block")
        ground[(x, z)] = new

    stone = Material([("stone_bricks", 5), ("cobblestone", 2), ("stone", 2), ("andesite", 1)], scale=2.0, seed=2,
                     gradient=(0, 4, [("mossy_cobblestone", 1), ("cobblestone", 2)]))
    plaster = Material([("calcite", 5), ("white_concrete", 2)], scale=2.0, seed=3)
    ground_floor = plans.Plan((0, 0, 20, 9), (11, 0, 20, 19))
    upper = ground_floor.grown(north=1, east=1, south=1)
    plans.base(b, ground_floor, -3, 1, stone)
    low = plans.storey(b, ground_floor, 2, 6, None, stone)
    plans.floor(b, ground_floor, 1, "spruce_planks")
    high = plans.storey(b, upper, 7, 11, "dark_oak", plaster)
    for x, z in upper.ring | upper.inner:                          # the beam the upper storey stands on
        b.set(x, 7, z, "dark_oak_planks")
    plans.floor(b, upper, 7, "spruce_planks")
    plans.brackets(b, ground_floor, upper, 6, "dark_oak", every=2)
    top = plans.roof(b, [(0, -1, 21, 10, "x"), (10, -1, 21, 20, "z")], 12, "spruce", trim="dark_oak", pitch="swept",
                     gable_fill=plaster, gable_frame="dark_oak")

    for bay in low:
        if bay.facing == "north" and bay.x <= 8 <= bay.x + bay.width:
            entrance = plans.door(b, bay)
        elif bay.width >= 2:
            plans.window(b, bay, 3, width=2, wood="dark_oak")
    for i, bay in enumerate(high):
        plans.window(b, bay._replace(y0=8), 9, wood="spruce", shutters=i % 3 == 0, flowers=bay.facing == "north" and i % 2 == 0)

    # the stair tower, in the angle of the wings: both storeys open onto it
    tx, tz = 7, 13
    shapes.cylinder(b, tx, tz, -3, 1, 3.3, stone)
    shapes.cylinder(b, tx, tz, 2, 15, 3.3, stone, hollow=True)
    b.fill(tx - 1, 2, tz - 1, tx + 1, 15, tz + 1, "air")
    for y in range(2, 16):                                        # nothing of the roof inside
        for x in range(tx - 2, tx + 3):
            for z in range(tz - 2, tz + 3):
                if (x - tx) ** 2 + (z - tz) ** 2 < 8:
                    b.set(x, y, z, "air")
    elements.spiral_stairs(b, tx, tz, 2, 7, 2, "spruce", core="dark_oak_log[axis=y]", arrive="north")
    for x in range(tx - 3, tx + 4):                               # its head in timber
        for z in range(tz - 3, tz + 4):
            for y in range(12, 16):
                if b.get(x, y, z) != "minecraft:air" and (x - tx) ** 2 + (z - tz) ** 2 >= 8:
                    post = abs(x - tx) == abs(z - tz) or 0 in (x - tx, z - tz)
                    b.set(x, y, z, "dark_oak_planks" if y in (12, 15) else "dark_oak_log[axis=y]" if post else plaster)
    roofs.spire(b, tx, tz, 16, 3.3, "deepslate_tiles", height=10, tip="lightning_rod")
    for y in (2, 8):
        b.fill(tx, y, 8, tx, y + 1, tz - 3, "air")
        b.fill(tx, y - 1, 8, tx, y - 1, tz - 2, "spruce_planks")
        b.fill(tx, y + 2, 9, tx, y + 2, tz - 3, "dark_oak_planks")
    for y, (dx, dz) in ((5, (-3, 0)), (9, (-2, 2)), (13, (-3, 0)), (13, (0, 3))):
        if b.get(tx + dx, y, tz + dz) != "minecraft:air":
            b.fill(tx + dx, y, tz + dz, tx + dx, y + 1, tz + dz, "glass_pane")

    for x in (5,):
        roofs.dormer(b, x, 13, 1, "north", "spruce", plaster, trim="dark_oak")
    roofs.dormer(b, 19, 13, 14, "east", "spruce", plaster, trim="dark_oak")
    brick = Material([("bricks", 4), ("mud_bricks", 1)], seed=5)
    elements.chimney(b, 4, 6, None, top + 1, brick, smoke=True)
    elements.chimney(b, 15, 16, None, top + 1, brick, smoke=True)

    # rooms: the hall and the kitchen below, four bedrooms along a corridor above
    def partition(x0, z0, x1, z1, y, door, facing):
        b.fill(x0, y, z0, x1, y + 2, z1, "stripped_spruce_wood[axis=y]")
        elements.door(b, door[0], y, door[1], facing, wood="spruce")
    partition(13, 8, 18, 8, 2, (15, 8), "north")
    interiors.furnish(b, 2, 2, 11, 7, 2, "tavern", hearth="brick", keep={(tx, 2, 7)}, seed=3)
    interiors.furnish(b, 12, 2, 18, 7, 2, "dining", hearth=None, seed=4)
    interiors.furnish(b, 13, 9, 18, 17, 2, "kitchen", hearth="brick", seed=5)
    partition(2, 6, 12, 6, 8, (4, 6), "south")
    elements.door(b, 10, 8, 6, "south", wood="spruce")
    b.fill(7, 8, 1, 7, 10, 5, "stripped_spruce_wood[axis=y]")
    partition(13, 9, 19, 9, 8, (14, 9), "north")
    b.fill(13, 8, 1, 13, 10, 6, "stripped_spruce_wood[axis=y]")
    elements.door(b, 13, 8, 5, "west", wood="spruce")
    for (x0, z0, x1, z1), colour in (((2, 1, 6, 5), "red"), ((8, 1, 12, 5), "blue"), ((14, 1, 19, 8), "green"), ((13, 10, 19, 18), "yellow")):
        interiors.furnish(b, x0, z0, x1, z1, 8, "bedroom", accent=colour, hearth=None, seed=x0)
    for x in (4, 10):
        b.set(x, 10, 8, "lantern[hanging=true]")

    # the sign over the lane, the yard, what the guests left
    b.fill(3, 5, -2, 3, 6, -2, "dark_oak_fence")
    b.set(3, 6, -3, "red_wall_banner[facing=north]")
    ex, ez = entrance
    nature.trail(b, [(-13, -6), (ex - 3, -5), (ex + 6, -6), (33, -9)], ground, 4, seed=3)
    nature.trail(b, [(ex, ez), (ex, -5)], ground, 2, seed=4)
    nature.trail(b, [(-13, -6), (-5, 2), (-4, 14), (2, 18)], ground, 3, seed=5)
    props.well(b, -1, 1, 21, seed=2)
    props.cart(b, -5, 1, 8, "south", load="barrels", seed=3)
    props.crates(b, 9, 1, 18, 5, seed=2)
    props.woodpile(b, 22, 1, 12, "east", "oak", 5, 2, seed=4)
    props.bench(b, 11, 1, -2, "north", "dark_oak", 3)
    props.lamp_post(b, 23, ground[(23, -4)] + 1, -4, "hanging", facing="west")
    props.lamp_post(b, -6, ground[(-6, -3)] + 1, -3, "hanging", facing="south")
    nature.overgrow(b, box=((-1, 1, -1), (22, 9, 21)), amount=0.14, seed=6)
    nature.bush(b, 23, 1, 2, 1, seed=1, kind="flowering_azalea")
    nature.bush(b, 23, 1, 19, 1, seed=2)
    keep = {(x, z) for x, z in ground if x < 26 and z < 28}
    nature.tree(b, 28, ground[(28, 8)] + 1, 8, "oak", size="large", seed=4)
    nature.woods(b, ground, ("oak", "birch"), 0.35, ("small", "medium"), keep=keep, clearings=0.2, seed=6)
    nature.undergrowth(b, ground, 0.14, seed=7)
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_coaching_inn, "coaching_inn")
