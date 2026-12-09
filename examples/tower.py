"""Example: a round watchtower with a steep conical roof.

Run:  python examples/tower.py   -> out/tower.schem / .litematic / .nbt + renders
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from mcbuild import Build, Material  # noqa: E402
from mcbuild import elements, nature, roofs, shapes  # noqa: E402

R = 4            # tower radius
BASE = 1         # first floor level
TOP = 18         # top of the wall


def make_tower() -> Build:
    b = Build("tower")
    ground = nature.terrain(b, -10, -10, 10, 10, 0, 1.5, scale=12, seed=21)

    # Plinth: a wider, rougher base sunk into the ground
    plinth = Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=1)
    shapes.cylinder(b, 0, 0, -3, BASE, R + 1, plinth)

    # Wall: stone bricks, cracked and mossy towards the foot
    wall = Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("andesite", 1)], seed=2,
                    gradient=(BASE, BASE + 6, [("mossy_stone_bricks", 3), ("cracked_stone_bricks", 1)]))
    shapes.cylinder(b, 0, 0, BASE + 1, TOP, R, wall, hollow=True)
    shapes.cylinder(b, 0, 0, BASE + 1, TOP + 6, R - 1, "air")      # keep the inside clear
    b.fill(-2, BASE, -2, 2, BASE, 2, "spruce_planks")

    # Corbelled band under the roof
    band = Material([("polished_andesite", 3), ("stone_bricks", 1)], seed=3)
    shapes.cylinder(b, 0, 0, TOP - 1, TOP, R + 1, band, hollow=True)

    # Arrow slits on alternating sides, a door facing south
    slits = [((R, 0), "east"), ((0, -R), "north"), ((-R, 0), "west"), ((0, R), "south")]
    for i, level in enumerate((BASE + 5, BASE + 9, BASE + 13)):
        for j, ((x, z), facing) in enumerate(slits):
            if (i + j) % 2 == 0 and not (facing == "south" and i == 0):
                elements.window(b, x, level, z, facing, height=2, glass="air")
    elements.door(b, 0, BASE + 1, R, "south", wood="dark_oak")
    b.set(0, BASE + 3, R, "chiseled_stone_bricks")
    b.set(0, BASE + 3, R + 1, "lantern[hanging=false]")
    b.set(0, BASE, R + 1, "stone_brick_stairs[facing=north,half=bottom,shape=straight]")

    # Steep conical roof
    shingles = Material([("dark_oak_planks", 4), ("spruce_planks", 1)], seed=4)
    roofs.cone_roof(b, 0, 0, TOP + 1, R + 1, shingles, overhang=1, rise=2, tip="lightning_rod")

    # Rocks and a bush at the foot
    nature.rock(b, 6, ground[(6, -5)], -5, 1.6, seed=5)
    nature.rock(b, -7, ground[(-7, 3)], 3, 1.2, seed=6)
    nature.bush(b, -5, ground[(-5, -6)] + 1, -6, size=1, seed=7)
    nature.path(b, [(0, R + 2), (1, 7), (3, 10)], 2, ground=ground)
    return b


if __name__ == "__main__":
    from mcbuild.formats import save_all
    from mcbuild.render import render_set
    out_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out"))
    build = make_tower()
    for p in save_all(build, os.path.join(out_dir, "tower")):
        print(p)
    for p in render_set(build, out_dir, views=("sw", "ne"), scale=12):
        print(p)
