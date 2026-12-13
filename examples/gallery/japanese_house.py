"""Request (vague): "A traditional Japanese house with a garden." Direct mode,
references/styles/japanese.md. Choices: a raised house with a veranda all round, a hip-and-gable
tiled roof, paper panels between posts, a raked gravel garden with a pond."""
from _common import run, style_palette
from mcbuild import Build, Material, elements, interiors, light, nature, physics, roofs

POST = "stripped_spruce_log[axis=y]"


def make_japanese_house():
    p = style_palette("japanese")
    b = Build("japanese_house")
    ground = nature.terrain(b, -11, -9, 29, 29, 0, 0.8, scale=22, seed=6)
    W, L = 18, 11
    b.fill(-2, -3, -2, W + 2, 0, L + 2, p["foundation"])
    b.fill(-2, 1, -2, W + 2, 1, L + 2, "spruce_slab[type=top]")      # veranda
    b.fill(0, 1, 0, W, 1, L, "spruce_planks")
    b.fill(-2, 2, -2, W + 2, 16, L + 2, "air")

    # panels: posts every 3, a wooden dado, paper above, a rail beam
    b.walls(0, 2, 0, W, 5, L, p["wall"])
    b.walls(0, 2, 0, W, 2, L, "spruce_planks")
    for x in range(0, W + 1, 3):
        for z in (0, L):
            b.fill(x, 2, z, x, 5, z, POST)
    for z in (0, 4, 7, L):
        for x in (0, W):
            b.fill(x, 2, z, x, 5, z, POST)
    for z in (0, L):
        b.fill(0, 5, z, W, 5, z, "stripped_spruce_log[axis=x]")
    for x in (0, W):
        b.fill(x, 5, 1, x, 5, L - 1, "stripped_spruce_log[axis=z]")
    for x in range(1, W, 3):                          # lattice windows
        for z, side in ((0, "north"), (L, "south")):
            if side == "south" and 7 <= x <= 11:
                continue
            b.fill(x, 3, z, x + 1, 4, z, "white_stained_glass_pane")
            for i in (0, 1):
                b.set(x + i, 4, z + (1 if side == "south" else -1), "spruce_trapdoor[facing=%s,half=top,open=false]" % side)
    for z in (2, 9):
        for x in (0, W):
            b.fill(x, 3, z, x, 4, z, "white_stained_glass_pane")
    b.fill(7, 2, L, 11, 4, L, "white_stained_glass_pane")             # sliding front
    b.set(9, 5, L, "stripped_spruce_log[axis=x]")
    b.fill(8, 2, L, 8, 4, L, POST)
    b.fill(10, 2, L, 10, 4, L, POST)
    elements.door(b, 9, 2, L, "south", wood="spruce")
    b.set(9, 4, L, "spruce_planks")

    roofs.irimoya(b, 0, 0, W, L, 6, p["roof_family"], overhang=3, skirt=5, gable_fill=p["wall"])
    for x in range(-2, W + 3, 5):                     # veranda posts under the eaves
        for z in (-2, L + 2):
            b.fill(x, 2, z, x, 5, z, "spruce_fence")
    for z in (3, 8):
        for x in (-2, W + 2):
            b.fill(x, 2, z, x, 5, z, "spruce_fence")
    for x in (6, 12):
        b.set(x, 5, L + 1, "lantern[hanging=true]") if b.get(x, 6, L + 1) != "minecraft:air" else None

    # ceiling, rooms divided by paper screens
    b.fill(1, 6, 1, W - 1, 6, L - 1, "spruce_planks")
    b.fill(6, 2, 1, 6, 5, L - 1, p["wall"])
    b.fill(12, 2, 1, 12, 5, L - 1, p["wall"])
    for x, side in ((6, "west"), (12, "east")):
        b.fill(x, 2, 6, x, 3, 6, "air")
        for z in (3, 9):
            b.fill(x, 2, z, x, 5, z, POST)
    interiors.furnish(b, 1, 1, 5, L - 1, 2, "bedroom", accent="red", seed=1)
    interiors.furnish(b, 7, 1, 11, L - 1, 2, "dining", accent="green", hearth=None, seed=2)
    interiors.furnish(b, 13, 1, W - 1, L - 1, 2, "library", accent="green", seed=3)

    # steps, garden of raked gravel, pond, lanterns, cherry and bamboo
    b.fill(8, 1, L + 3, 10, 1, L + 3, "stone_brick_stairs[facing=north,half=bottom,shape=straight]")
    b.fill(8, 0, L + 3, 10, 0, L + 3, "stone_bricks")
    nature.path(b, [(9, L + 4), (9, 22), (12, 29)], 3, Material([("stone", 2), ("andesite", 1)]), ground=ground)
    nature.path(b, [(17, 17), (22, 19), (24, 23)], 5, "gravel", ground=ground)
    nature.rock(b, 20, ground[(20, 18)] + 1, 18, 1.5, seed=2)
    nature.rock(b, 24, ground[(24, 22)] + 1, 22, 1, seed=4)
    nature.pond(b, 0, 21, 4, ground, seed=3)
    for x, z in ((6, 17), (12, 17)):
        y = ground[(x, z)] + 1
        b.set(x, y, z, "stone_brick_wall")
        b.set(x, y + 1, z, "lantern[hanging=false]")
        b.set(x, y + 2, z, "stone_brick_slab[type=bottom]")
    nature.tree(b, 16, ground[(16, 24)] + 1, 24, "cherry", seed=1)
    nature.tree(b, 25, ground[(25, 10)] + 1, 10, "cherry", seed=5)
    for i in range(7):
        x, z = 25 + i % 3, -5 + 2 * i
        y = ground[(x, z)] + 1
        b.fill(x, y, z, x, y + 5 + i % 3, z, "bamboo[leaves=small]")
    nature.undergrowth(b, ground, 0.06, flowers=("allium", "pink_petals"), seed=8)
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_japanese_house, "japanese_house")
