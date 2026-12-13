"""Request (vague): "A chalet in the mountains." Direct mode, references/styles/alpine.md.
Choices: a masonry ground floor, two wooden storeys jutting out over it, a low roof with wide
eaves, a balcony across the gable, all rooms furnished."""
from _common import run, style_palette
from mcbuild import Build, elements, interiors, light, nature, physics, roofs


def make_alpine_chalet():
    p = style_palette("alpine")
    b = Build("alpine_chalet")
    ground = nature.terrain(b, -10, -8, 24, 26, 0, 1.6, scale=18, seed=21)
    W, L = 13, 15                                    # the gable (south, z = L) faces the view
    b.fill(0, -4, 0, W, 0, L, p["foundation"])
    b.fill(0, 1, 0, W, 12, L, "air")
    b.walls(0, 1, 0, W, 4, L, p["wall"])
    for x, z in ((0, 0), (W, 0), (0, L), (W, L)):
        b.fill(x, 1, z, x, 4, z, "stone_bricks")
    b.fill(1, 0, 1, W - 1, 0, L - 1, "spruce_planks")

    # wooden storey, one block proud of the masonry on the long sides
    b.fill(-1, 5, 0, W + 1, 5, L, "spruce_planks")
    elements.timber_frame(b, -1, 0, W + 1, L, 5, 9, "stripped_dark_oak", p["cladding"], step=5)
    for z in range(1, L, 3):
        b.set(-1, 4, z, "dark_oak_stairs[facing=east,half=top,shape=straight]")
        b.set(W + 1, 4, z, "dark_oak_stairs[facing=west,half=top,shape=straight]")
    roofs.pitched(b, -1, 0, W + 1, L, 10, p["roof_family"], ridge="z", pitch="low", overhang=2,
                  trim=p["trim_family"], gable_fill=p["cladding"], gable_frame="stripped_dark_oak")

    # openings: the door and shop-wide windows below, pairs above
    elements.door(b, 6, 1, L, "south", wood="dark_oak")
    for x in (3, 10):
        elements.window(b, x, 2, L, "south", width=2, sill="spruce", shutters="dark_oak", recess=0)
    for z in (4, 10):
        elements.window(b, 0, 2, z, "west", sill="stone_brick", recess=0)
        elements.window(b, W, 2, z, "east", sill="stone_brick", recess=0)
    for x in (1, 11):
        elements.window(b, x, 7, L, "south", shutters="spruce", recess=0)
    elements.door(b, 6, 6, L, "south", wood="spruce")
    for x in (2, 11):
        elements.window(b, x, 7, 0, "north", shutters="spruce", recess=0)
        elements.flower_box(b, x, 7, 0, "north", wood="dark_oak")
    for z in (2, 7, 12):
        for x, side in ((-1, "west"), (W + 1, "east")):
            elements.window(b, x, 7, z, side, shutters="spruce", recess=0)
            elements.flower_box(b, x, 7, z, side, wood="dark_oak")
    b.fill(6, 10, L, 7, 11, L, "glass_pane")

    # balcony across the gable
    b.fill(-1, 5, L + 1, W + 1, 5, L + 2, "spruce_planks")
    for x in range(-1, W + 2):
        b.set(x, 6, L + 2, "dark_oak_fence")
        if x % 3 == 0:
            b.set(x, 5, L + 3, "spruce_trapdoor[facing=south,half=top,open=false]")
            b.set(x, 6, L + 3, "potted_red_tulip" if x % 2 else "potted_oxeye_daisy")
    for x in (-1, 4, 9, W + 1):
        b.set(x, 6, L + 1, "dark_oak_fence") if x in (-1, W + 1) else None
        b.set(x, 4, L + 1, "dark_oak_stairs[facing=north,half=top,shape=straight]")
        b.fill(x, 6, L + 2, x, 9, L + 2, "stripped_dark_oak_log[axis=y]") if x in (-1, W + 1) else None
    b.set(6, 4, L + 1, "lantern[hanging=true]")

    # inside
    keep = interiors.staircase(b, 4, 1, 1, "east", 5, "spruce")
    interiors.furnish(b, 1, 1, W - 1, 7, 1, "kitchen", keep=keep, seed=3)
    interiors.furnish(b, 1, 8, W - 1, L - 1, 1, "living", accent="red", hearth="cobblestone", seed=4)
    interiors.furnish(b, 0, 1, W, 7, 6, "library", keep=keep, seed=5)
    interiors.furnish(b, 0, 8, W, L - 1, 6, "bedroom", accent="white", seed=6)
    elements.chimney(b, W - 2, 5, None, 15, "cobblestone", smoke=True)

    # firewood, bench, path, spruces
    for x in (-1, -2):
        gy = ground[(x, 6)] + 1
        for z in range(5, 9):
            for y in range(gy, gy + 2 if x == -1 else gy + 1):
                b.set(x, y, z, "spruce_log[axis=x]")
    gy = ground[(9, L + 1)] + 1
    b.fill(9, gy, L + 1, 10, gy, L + 1, "spruce_stairs[facing=north,half=bottom,shape=straight]")
    b.set(6, ground[(6, L + 1)] + 1, L + 1, "air")
    for x in range(4, 9):                                    # the ground comes down to the door
        for z in range(L + 1, L + 4):
            for y in range(1, ground[(x, z)] + 1):
                b.set(x, y, z, "air")
            b.set(x, min(0, ground[(x, z)]), z, "grass_block")
            ground[(x, z)] = min(0, ground[(x, z)])
    nature.path(b, [(6, L + 1), (6, 20), (3, 26)], 3, ground=ground)
    for x, z, size in ((-7, -4, "large"), (20, -3, "medium"), (21, 14, "large"), (-7, 18, "medium")):
        nature.tree(b, x, ground[(x, z)] + 1, z, "spruce", seed=x + z, size=size)
    nature.undergrowth(b, ground, 0.2, seed=7)
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_alpine_chalet, "alpine_chalet")
