"""Request (vague): "A cottage in the woods." Direct mode, the house recipe and references/nature.md.
Choices: a storybook cottage in a clearing, its garden, well and woodpile within reach of the door, a
trail that leaves through the trees, a pond with reeds, a mixed wood of old oaks and birches."""
from _common import recipe, run
from mcbuild import Build, Material, light, nature, physics, props


def make_forest_cottage():
    b = Build("forest_cottage")
    R = 34
    ground = nature.terrain(b, -R, -R, R, R, 0, 3.0, scale=30, seed=12)
    for (x, z), y in list(ground.items()):               # the clearing is nearly level
        d = max(0.0, 1 - max(0.0, (x * x + z * z) ** 0.5 - 11) / 7)
        new = round(y * (1 - d))
        for yy in range(new + 1, y + 1):
            b.set(x, yy, z, "air")
        for yy in range(y, new):
            b.set(x, yy, z, "dirt")
        b.set(x, new, z, "grass_block")
        ground[(x, z)] = new

    # the house, its own terrain left out
    house = recipe("house")(width=11, depth=9, storeys=1, seed=5, pitch="swept", palette={
        "foundation": Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=4),
        "wall": Material([("calcite", 5), ("white_concrete", 2)], scale=2.0, seed=6),
        "frame_family": "dark_oak", "roof_family": "spruce", "trim_family": "dark_oak",
        "accent": Material([("bricks", 4), ("mud_bricks", 1)], seed=7)})
    for (x, y, z), s in house.blocks.items():
        if -1 <= x <= 11 and -1 <= z <= 9 and (y >= 1 or 0 <= x <= 10 and 0 <= z <= 8 and y >= -3):
            if "leaves" not in s and "_log" not in s or y > 1 and 0 <= x <= 10 and 0 <= z <= 8:
                b.blocks[(x - 5, y, z - 4)] = s
    nature.overgrow(b, box=((-6, 1, -5), (6, 14, 5)), amount=0.3, seed=3)

    # what people use, close to where they use it
    trail = [(0, -6), (1, -11), (-4, -19), (-2, -27), (4, -R)]
    nature.trail(b, trail, ground, 3, seed=2)
    nature.trail(b, [(0, -8), (8, -8), (12, -3)], ground, 2, seed=4)
    nature.trail(b, [(12, -3), (15, 6), (13, 13)], ground, 2, seed=5)
    props.well(b, 12, ground[(12, -4)] + 1, -5, seed=1)
    props.garden_bed(b, -14, -3, -8, 5, 0, seed=2)
    props.scarecrow(b, -12, 1, 3, "east")
    props.fence_line(b, [(-16, -5), (-7, -5)], ground, gates=[(-9, -5)], seed=3)
    props.fence_line(b, [(-16, -5), (-16, 8), (-7, 8)], ground, worn=0.12, seed=4)
    props.woodpile(b, 1, 1, 6, "south", "oak", 5, 2, seed=2)
    props.cart(b, 7, 1, 4, "east", load="pumpkins", seed=5)
    props.bench(b, -4, 1, -6, "north", "dark_oak", 2)
    props.lamp_post(b, 4, ground[(4, -13)] + 1, -13, "hanging", facing="west")
    props.lamp_post(b, -7, ground[(-7, -18)] + 1, -18, "hanging", facing="east")
    props.crates(b, 7, 1, -3, 4, seed=3)
    props.campfire_ring(b, 13, ground[(13, 15)] + 1, 15, seed=2)

    nature.pond(b, 17, 24, 6, ground, depth=3, seed=4)
    nature.boulders(b, 22, 14, ground, 2.6, 4, seed=3)
    nature.boulders(b, -22, 20, ground, 3.2, 5, seed=8)
    nature.boulders(b, -12, -22, ground, 1.8, 3, seed=6)
    nature.fallen_log(b, -13, ground[(-13, 14)] + 1, 14, "oak", 7, "east", seed=5)
    for i, (x, z, k) in enumerate(((-6, -5, "flowering_azalea"), (6, -6, "azalea"), (-7, 6, "oak"), (8, 7, "oak"))):
        nature.bush(b, x, ground[(x, z)] + 1, z, 1, seed=i, kind=k)

    # the wood: open around the house and the trail, thick behind
    keep = {(x, z) for x, z in ground if x * x + z * z < 14 ** 2 or z < 0 and abs(x + 2) < 7 - z * 0.25}     # a view of the house
    keep |= {(x + dx, z + dz) for x, z in ground if "path" in b.get(x, ground[(x, z)], z) for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
    nature.tree(b, -12, ground[(-12, 11)] + 1, 11, "oak", size="large", seed=11)            # the old oak of the house
    nature.woods(b, ground, ("oak", "birch", "oak"), 0.5, ("small", "medium", "medium", "large"), keep=keep, clearings=0.3, seed=9)
    nature.undergrowth(b, ground, 0.16, flowers=("oxeye_daisy", "cornflower", "lily_of_the_valley"), seed=5)
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_forest_cottage, "forest_cottage")
