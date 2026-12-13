"""Request 8 (vague): "A cozy modern house." Direct mode, references/styles/modern.md.
Choices: two offset volumes (white ground floor, wood-clad upper floor cantilevered 4 blocks),
a glass garden side facing a pool and deck, warm lights, a planted roof terrace and a green roof on top."""
from _common import run, style_palette
from mcbuild import Build, Material, interiors, light, nature, physics


def glass_wall(b, xs, z, y0, y1, frame="black_concrete", glass="glass_pane", step=5):
    """A floor-to-ceiling glass face along x at z, black mullions every `step` cells."""
    for i, x in enumerate(xs):
        for y in range(y0, y1 + 1):
            b.set(x, y, z, frame if i % step == 0 or i == len(xs) - 1 else glass)


def make_modern_house():
    p = style_palette("modern")
    b = Build("modern_house")
    ground = nature.terrain(b, -8, -10, 27, 24, 0, 0.6, scale=20, seed=8)
    for (x, z) in list(ground):                       # a level lawn around the house
        if -3 <= x <= 22 and -3 <= z <= 20:
            for y in range(ground[(x, z)] + 1, 1):
                b.set(x, y, z, "grass_block")
            for y in range(1, ground[(x, z)] + 1):
                b.set(x, y, z, "air")
            b.set(x, 0, z, "grass_block")
            ground[(x, z)] = 0

    # ground floor: white volume on a dark plinth
    b.fill(-1, -2, -1, 16, 0, 10, p["foundation"])
    b.fill(0, 1, 0, 15, 4, 9, p["wall"])
    b.fill(1, 1, 1, 14, 4, 8, "air")
    b.fill(1, 0, 1, 14, 0, 8, "birch_planks")
    b.fill(-1, 5, -1, 16, 5, 10, "smooth_stone")                     # thin roof plate, 1 proud
    glass_wall(b, range(1, 15), 9, 1, 4)                              # garden side, full glass
    glass_wall(b, range(9, 15), 0, 2, 3, step=6)                      # street side: a window band
    b.set(4, 1, 0, "dark_oak_door[facing=north,half=lower,hinge=left,open=false]")
    b.set(4, 2, 0, "dark_oak_door[facing=north,half=upper,hinge=left,open=false]")
    b.fill(3, 1, 0, 3, 4, 0, "black_concrete")
    b.fill(5, 1, 0, 5, 4, 0, "black_concrete")
    b.fill(2, 4, -2, 6, 4, -1, "smooth_stone_slab[type=top]")        # porch canopy
    b.set(4, 4, -1, "smooth_stone")
    b.set(4, 3, -1, "lantern[hanging=true]")

    # upper floor: wood-clad box, shifted east and cantilevered 4 over the lawn
    b.fill(6, 6, 1, 19, 9, 9, p["cladding"])
    b.fill(7, 6, 2, 18, 9, 8, "air")
    b.fill(7, 5, 2, 18, 5, 8, "spruce_planks")
    b.fill(16, 5, 1, 19, 5, 9, "black_concrete")                     # underside of the cantilever
    for x, z in ((6, 1), (19, 1), (6, 9), (19, 9)):
        b.fill(x, 6, z, x, 9, z, p["frame"])
    glass_wall(b, range(7, 19), 9, 6, 9)
    glass_wall(b, range(7, 19), 1, 7, 8, step=3)
    for z in range(2, 9):
        b.set(19, 7, z, "light_gray_stained_glass_pane" if z % 3 else p["frame"])
        b.set(19, 8, z, "light_gray_stained_glass_pane" if z % 3 else p["frame"])
    b.fill(5, 10, 0, 20, 10, 10, "smooth_stone")
    b.fill(7, 10, 2, 18, 10, 8, Material([("moss_block", 4), ("grass_block", 2), ("coarse_dirt", 1)], scale=2.0))
    for x, z in ((9, 4), (13, 6), (16, 3), (11, 7)):                  # green roof
        b.set(x, 11, z, ("short_grass", "fern", "azalea", "short_grass")[(x + z) % 4])
    for x in range(5, 21):
        for z in (0, 10):
            b.set(x, 11, z, "smooth_stone_slab[type=bottom]")
    for z in range(1, 10):
        for x in (5, 20):
            b.set(x, 11, z, "smooth_stone_slab[type=bottom]")

    # roof terrace on the ground floor roof, west of the upper box
    b.fill(0, 6, 0, 5, 6, 9, "glass_pane")
    b.fill(1, 6, 1, 4, 6, 8, "air")
    b.fill(1, 5, 1, 4, 5, 8, "spruce_planks")
    for z in (2, 7):
        b.set(1, 6, z, "potted_azalea_bush")
        b.set(4, 6, z, "moss_block")
        b.set(4, 7, z, "flowering_azalea")
    b.fill(1, 6, 4, 1, 6, 5, "spruce_stairs[facing=west,half=bottom,shape=straight]")

    # warm lights under the eaves
    for x in range(1, 15, 4):
        b.set(x, 5, 10, "ochre_froglight")
    for x in range(8, 19, 4):
        b.set(x, 5, 9, "ochre_froglight") if b.get(x, 5, 9) == "minecraft:air" else None
        b.set(x, 10, 10, "ochre_froglight")

    # inside: an open ground floor, a bedroom and a study above
    keep = interiors.staircase(b, 7, 1, 1, "east", 5, "birch")
    interiors.furnish(b, 1, 1, 6, 8, 1, "kitchen", wood="birch", keep=keep, seed=1)
    interiors.furnish(b, 7, 1, 14, 8, 1, "living", wood="birch", accent="light_gray", hearth="smooth_quartz", keep=keep, seed=2)
    interiors.furnish(b, 7, 2, 12, 8, 6, "library", wood="birch", accent="light_gray", keep=keep, seed=3)
    interiors.furnish(b, 13, 2, 18, 8, 6, "bedroom", wood="birch", accent="light_gray", keep=keep, seed=4)

    # pool and deck on the garden side
    b.fill(0, 0, 11, 17, 0, 18, "stripped_birch_wood[axis=x]")
    b.fill(2, -2, 13, 12, 0, 16, "smooth_quartz")
    b.fill(3, -1, 14, 11, 0, 15, "water")
    for x in range(3, 12, 4):
        b.set(x, -2, 14, "sea_lantern")
    for x in (14, 16):
        b.set(x, 1, 13, "white_carpet")
        b.set(x, 1, 14, "white_carpet")

    # street side: driveway and planters, garden: birches and bushes
    nature.path(b, [(4, -1), (4, -10)], 3, Material([("smooth_stone", 3), ("polished_andesite", 1)]), y=0)
    nature.path(b, [(12, -1), (12, -10)], 5, Material([("gravel", 2), ("polished_andesite", 1)]), y=0)
    for x in (0, 7):
        b.fill(x, 1, -2, x + 1, 1, -2, "polished_deepslate")
        nature.bush(b, x, 2, -2, seed=x, kind="azalea")
    for i, (x, z) in enumerate(((24, -5), (-5, -7), (24, 17))):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind="oak", seed=30 + i)
    for i, (x, z) in enumerate(((19, 12), (-2, 12), (16, -3))):
        nature.bush(b, x, 1, z, seed=40 + i)
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_modern_house, "modern_house")
