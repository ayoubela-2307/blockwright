"""Request (vague): "A desert house with terraces." Direct mode, references/styles/desert.md.
Choices: three boxes of different heights and a tower, each roof a furnished terrace, beam ends,
terracotta bands, awnings, a walled court with a pool."""
from _common import run, style_palette
from mcbuild import Build, elements, interiors, nature


def make_desert_house():
    p = style_palette("desert")
    b = Build("desert_house")
    ground = nature.terrain(b, -8, -8, 30, 28, 0, 1.2, scale=20, seed=14, surface="sand", under="sand", fill="stone")

    def box(x0, z0, x1, z1, floor, top, band=True):
        """One volume: floor level, roof level (the terrace), parapet, band and beam ends."""
        b.fill(x0, floor - 1 if floor else -4, z0, x1, floor, z1, p["foundation"])
        b.fill(x0, floor + 1, z0, x1, top + 1, z1, "air")
        b.walls(x0, floor + 1, z0, x1, top + 1, z1, p["wall"])
        b.fill(x0 + 1, top, z0 + 1, x1 - 1, top, z1 - 1, "smooth_sandstone")
        if band:
            b.walls(x0, top, z0, x1, top, z1, p["accent"])
        for x in (x0, x1):
            for z in (z0, z1):
                b.fill(x, top - 1, z, x, top + 2, z, "cut_sandstone")
        for x in range(x0 + 2, x1 - 1, 2):
            for z, dz in ((z0, -1), (z1, 1)):
                if b.get(x, top - 1, z + dz) == "minecraft:air":
                    b.set(x, top - 1, z + dz, "stripped_jungle_log[axis=z]")
        for z in range(z0 + 2, z1 - 1, 2):
            for x, dx in ((x0, -1), (x1, 1)):
                if b.get(x + dx, top - 1, z) == "minecraft:air":
                    b.set(x + dx, top - 1, z, "stripped_jungle_log[axis=x]")

    box(0, 0, 12, 10, 0, 5)                           # main house
    box(2, 0, 10, 8, 5, 10)                           # upper floor, set back
    box(12, 2, 19, 9, 0, 5)                           # side wing
    box(-5, 2, 0, 7, 0, 14)                           # tower
    box(-5, 2, 0, 7, 5, 14)
    b.fill(-4, 6, 3, -1, 13, 6, "air")
    b.fill(-4, 10, 3, -1, 10, 6, "smooth_sandstone")
    b.walls(-5, 9, 2, 0, 9, 7, p["accent"])

    # openings: deep slits, lattices and a few panes
    elements.door(b, 6, 1, 10, "south", wood="jungle")
    elements.door(b, 0, 1, 4, "east", wood="jungle")
    elements.door(b, 12, 1, 6, "east", wood="jungle")
    elements.door(b, 6, 6, 8, "south", wood="jungle")
    for x, z, side in ((2, 10, "south"), (10, 10, "south"), (4, 0, "north"), (9, 0, "north"), (15, 9, "south"),
                       (15, 2, "north"), (19, 5, "east"), (-3, 7, "south"), (-5, 4, "west")):
        elements.window(b, x, 2, z, side, shutters="jungle", sill="cut_sandstone", recess=0)
    for x, z, side in ((3, 8, "south"), (9, 8, "south"), (5, 0, "north"), (8, 0, "north"), (10, 4, "east")):
        elements.window(b, x, 7, z, side, shutters="jungle", sill="cut_sandstone", recess=0)
    for x, z, side in ((-3, 7, "south"), (-5, 4, "west"), (-3, 2, "north")):
        elements.window(b, x, 7, z, side, recess=0)
        elements.window(b, x, 11, z, side, width=2, recess=0)

    # rooms
    keep = interiors.staircase(b, 8, 1, 1, "west", 5, "jungle")
    interiors.furnish(b, 1, 1, 11, 9, 1, "living", wood="jungle", accent="orange", hearth="smooth_sandstone", keep=keep, seed=1)
    interiors.furnish(b, 13, 3, 18, 8, 1, "kitchen", wood="jungle", seed=2)
    interiors.furnish(b, 3, 1, 9, 7, 6, "bedroom", wood="jungle", accent="cyan", keep=keep, seed=3)
    interiors.furnish(b, -4, 3, -1, 6, 1, "storage", wood="jungle", seed=4)
    interiors.furnish(b, -4, 3, -1, 6, 6, "library", wood="jungle", seed=5)

    # furnished terraces: an awning on the wing, plants on the main roof
    for x, z in ((13, 3), (18, 3), (13, 7), (18, 7)):
        b.fill(x, 6, z, x, 7, z, "jungle_fence")
    for x in range(13, 19):
        for z in range(3, 8):
            b.set(x, 8, z, "orange_wool" if x % 2 else "white_wool")
    b.fill(15, 6, 5, 16, 6, 5, "jungle_slab[type=top]")
    b.fill(14, 6, 4, 14, 6, 6, "jungle_stairs[facing=west,half=bottom,shape=straight]")
    for x in (1, 11):
        b.set(x, 6, 9, "potted_cactus")
        b.set(x, 6, 7, "decorated_pot[facing=north]")
    b.fill(4, 11, 3, 8, 11, 6, "cyan_carpet")
    b.set(3, 11, 1, "potted_dead_bush")

    # the court: low wall, gate, pool, palms
    b.walls(1, -2, 11, 18, 2, 22, p["wall"])
    b.fill(2, 1, 11, 17, 2, 11, "air")
    b.set(6, 3, 11, "lantern[hanging=true]")
    b.set(6, 4, 11, "stripped_jungle_log[axis=z]")
    b.fill(2, -2, 11, 17, 0, 21, p["foundation"])
    b.fill(2, 1, 12, 17, 6, 21, "air")
    for x in range(1, 19, 3):
        b.set(x, 3, 22, "cut_sandstone_slab[type=bottom]")
    b.fill(6, 1, 22, 7, 2, 22, "air")
    for x in (5, 8):
        b.fill(x, 1, 22, x, 4, 22, "cut_sandstone")
    b.fill(5, 4, 22, 8, 4, 22, p["accent"])
    b.fill(11, -1, 14, 15, 0, 18, "cut_sandstone")
    b.fill(12, 0, 15, 14, 0, 17, "water")
    for z in range(12, 22):                           # a tiled walk to the door
        b.fill(5, 0, z, 8, 0, z, "terracotta" if z % 3 else "cut_sandstone")
    for x, z in ((4, 18), (16, 13)):
        b.set(x, 0, z, "sand")
        for y in range(1, 8):
            b.set(x, y, z, "jungle_log[axis=y]")
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for k, dy in ((1, 7), (2, 7), (3, 6)):
                b.set(x + dx * k, dy, z + dz * k, "jungle_leaves[persistent=true]")
            b.set(x + dx + dz, 7, z + dz - dx, "jungle_leaves[persistent=true]")
        b.set(x, 8, z, "jungle_leaves[persistent=true]")
    nature.path(b, [(6, 23), (6, 28)], 3, "smooth_sandstone", ground=ground)
    for x, z in ((24, 4), (-6, 20), (25, 18), (22, -4)):
        y = ground[(x, z)] + 1
        b.fill(x, y, z, x, y + 1 + (x + z) % 2, z, "cactus")
    for x, z in ((23, 10), (-6, 12), (14, -5), (27, 22), (3, -5)):
        b.set(x, ground[(x, z)] + 1, z, "dead_bush")
    return b


if __name__ == "__main__":
    run(make_desert_house, "desert_house")
