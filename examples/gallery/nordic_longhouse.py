"""Request (vague): "A viking longhouse." Direct mode, references/styles/nordic.md.
Choices: a single hall 27 long under one swept roof, posts outside like ribs, horned gables,
a fire down the middle, benches and tables on both sides."""
from _common import run, style_palette
from mcbuild import Build, elements, interiors, light, nature, physics, roofs

FIRE = "campfire[facing=east,lit=true]"


def make_nordic_longhouse():
    p = style_palette("nordic")
    b = Build("nordic_longhouse")
    ground = nature.terrain(b, -11, -10, 37, 22, 0, 1.4, scale=18, seed=9)
    W, L = 26, 12
    b.fill(0, -4, 0, W, 0, L, p["foundation"])
    b.fill(0, 1, 0, W, 22, L, "air")
    b.fill(1, 0, 1, W - 1, 0, L - 1, "spruce_planks")
    b.walls(0, 1, 0, W, 4, L, p["wall"])
    b.walls(0, 1, 0, W, 1, L, p["foundation"])

    # ribs: posts one block proud, on stone feet
    for x in range(0, W + 1, 4):
        x = min(x, W)
        for z in (-1, L + 1):
            b.fill(x, -3, z, x, 1, z, p["foundation"])
            b.fill(x, 2, z, x, 4, z, p["frame"])
    for x in (0, W):
        for z in (0, 4, 8, L):
            b.fill(x, 1, z, x, 4, z, "spruce_log[axis=y]")

    roofs.pitched(b, 0, -1, W, L + 1, 5, p["roof_family"], pitch="swept", trim=p["trim_family"], overhang=1,
                  gable_fill=p["wall"])
    top = max(y for (x, y, z), _ in b if x == 13)
    for x in (-1, W + 1):                            # horns
        for side in (-1, 1):
            z = 6 + side
            b.set(x, top, z, "spruce_stairs[facing=%s,half=bottom,shape=straight]" % ("south" if side > 0 else "north"))
            b.set(x, top + 1, z + side, "spruce_stairs[facing=%s,half=bottom,shape=straight]" % ("south" if side > 0 else "north"))
            b.set(x, top, z + side, "spruce_stairs[facing=%s,half=top,shape=straight]" % ("north" if side > 0 else "south"))
    for x in (0, W):                                 # gable timber and a round light
        for z in range(1, L):
            if b.get(x, 5, z) == "minecraft:spruce_planks":
                b.set(x, 5, z, "stripped_spruce_log[axis=z]")
        for y in range(6, top - 1):
            for z in (4, 8) if y < 10 else (6,):
                if b.get(x, y, z) == "minecraft:spruce_planks":
                    b.set(x, y, z, p["frame"])
        b.fill(x, 7, 5, x, 8, 7, "iron_bars")

    # doors in both gables, under a small porch roof at the front
    elements.door(b, 0, 1, 6, "west", wood="dark_oak", frame="spruce")
    elements.door(b, W, 1, 6, "east", wood="dark_oak", frame="spruce", step="cobblestone")
    for z in (3, 9):
        b.set(-1, 4, z, "red_wall_banner[facing=west]")
        b.set(W + 1, 4, z, "red_wall_banner[facing=east]")
    for x in range(2, W, 4):
        for z, side in ((0, "north"), (L, "south")):
            b.set(x, 3, z, "spruce_trapdoor[facing=%s,half=bottom,open=true]" % side)

    # the hall: a row of fires, king posts, tables and benches
    for x in range(7, 20):
        b.set(x, 0, 6, "cobblestone")
        b.set(x, 1, 6, FIRE if x % 4 in (0, 1) else "cobblestone_slab[type=bottom]")
    for x in (4, 12, 20):
        for z in (4, 8):
            if x != 12:
                b.fill(x, 1, z, x, 8, z, "spruce_log[axis=y]")
        b.fill(x, 8, 3, x, 8, 9, "stripped_spruce_log[axis=z]")
        b.set(x, 7, 6, "lantern[hanging=true]")
    keep = {(x, z) for x in range(6, 21) for z in (5, 7)}
    interiors.furnish(b, 1, 1, 5, L - 1, 1, "storage", keep=keep, seed=2)
    interiors.furnish(b, 6, 1, 19, 4, 1, "tavern", hearth=None, keep=keep, seed=3)
    interiors.furnish(b, 6, 8, 19, L - 1, 1, "tavern", hearth=None, keep=keep, seed=4)
    interiors.furnish(b, 21, 1, W - 1, L - 1, 1, "bedroom", accent="red", keep=keep, seed=5)

    nature.path(b, [(-1, 6), (-6, 6), (-11, 9)], 3, ground=ground)
    nature.path(b, [(W + 2, 6), (37, 4)], 3, ground=ground)
    for x, z, size in ((-7, -5, "large"), (31, -6, "medium"), (32, 16, "large"), (4, 19, "medium"), (16, -8, "medium")):
        nature.tree(b, x, ground[(x, z)] + 1, z, "spruce", seed=x * 3 + z, size=size)
    nature.rock(b, -6, ground[(-6, 15)], 15, 2, seed=3)
    for i, z in enumerate((16, 17)):
        b.set(22 + i, ground[(22 + i, z)] + 1, z, "hay_block[axis=x]")
    nature.undergrowth(b, ground, 0.25, flowers=("cornflower", "azure_bluet"), seed=6)
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_nordic_longhouse, "nordic_longhouse")
