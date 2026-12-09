"""Example: a timber-frame cottage on a small patch of land.

Walls sit one block behind a dark-oak frame, so windows and the door get depth.
Run:  python examples/cottage.py   -> out/cottage.schem / .litematic / .nbt + renders
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from mcbuild import Build, Material  # noqa: E402
from mcbuild import elements, nature, roofs  # noqa: E402

W, L = 11, 9            # outer footprint x 0..10, z 0..8
FLOOR, TOP = 1, 5       # floor level, top of the walls
POSTS_X = (0, 3, 7, 10)
POSTS_Z = (0, 4, 8)


def make_cottage() -> Build:
    b = Build("cottage")

    # Land around the house, gentle relief
    ground = nature.terrain(b, -9, -12, 19, 17, 0, 1.5, scale=16, seed=11)

    # Foundation: cobblestone, mossier towards the ground
    stone = Material([("cobblestone", 3), ("stone", 1), ("andesite", 1)], seed=1,
                     gradient=(-2, 1, [("mossy_cobblestone", 2), ("cobblestone", 1)]))
    b.fill(0, -3, 0, W - 1, FLOOR, L - 1, stone)
    b.fill(1, FLOOR, 1, W - 2, FLOOR, L - 2, "spruce_planks")
    b.fill(0, FLOOR + 1, 0, W - 1, TOP + 6, L - 1, "air")      # clear the volume

    # Infill walls one block inside the frame
    infill = Material([("birch_planks", 5), ("stripped_birch_wood[axis=y]", 1)], seed=2)
    b.walls(1, FLOOR + 1, 1, W - 2, TOP, L - 2, infill)

    # Dark-oak frame: posts on the outer ring, beams on top
    for x in POSTS_X:
        for z in (0, L - 1):
            elements.beam(b, (x, FLOOR + 1, z), (x, TOP, z), "dark_oak")
    for z in POSTS_Z:
        for x in (0, W - 1):
            elements.beam(b, (x, FLOOR + 1, z), (x, TOP, z), "dark_oak")
    for z in (0, L - 1):
        elements.beam(b, (0, TOP, z), (W - 1, TOP, z), "dark_oak")
    for x in (0, W - 1):
        elements.beam(b, (x, TOP, 1), (x, TOP, L - 2), "dark_oak")

    # Front (north): door in the middle bay, wide windows either side
    elements.door(b, 5, FLOOR + 1, 1, "north", wood="dark_oak")
    b.set(5, FLOOR, 0, "cobblestone")
    b.set(5, FLOOR - 1, -1, "stone_brick_stairs[facing=north,half=bottom,shape=straight]")
    for x in (1, 8):
        elements.window(b, x, FLOOR + 2, 1, "north", width=2, sill="spruce")
    elements.window(b, 5, FLOOR + 2, L - 2, "south", sill="spruce", shutters="spruce_trapdoor")
    for x in (1, 8):
        elements.window(b, x, FLOOR + 2, L - 2, "south", width=2, sill="spruce")
    for z in (2, 6):
        elements.window(b, 1, FLOOR + 2, z, "west", sill="spruce", shutters="spruce_trapdoor")
        elements.window(b, W - 2, FLOOR + 2, z, "east", sill="spruce", shutters="spruce_trapdoor")
    b.set(5, TOP - 1, 0, "lantern[hanging=true]")

    # Gable roof, ridge along x, overhang, gable ends filled with planks
    roofs.gable(b, 0, 0, W - 1, L - 1, TOP + 1, "spruce", ridge="x", overhang=1,
                gable_fill=Material([("birch_planks", 4), ("stripped_birch_wood[axis=y]", 1)], seed=3))
    elements.beam(b, (0, TOP + 3, 2), (0, TOP + 3, L - 3), "dark_oak")
    elements.beam(b, (W - 1, TOP + 3, 2), (W - 1, TOP + 3, L - 3), "dark_oak")

    # Chimney on the east gable
    bricks = Material([("bricks", 4), ("mud_bricks", 1)], seed=4)
    elements.chimney(b, W, 4, ground[(W, 4)] + 1, TOP + 7, bricks, smoke=True)

    # Garden: path to the door, bushes, a tree
    nature.path(b, [(5, -1), (5, -5), (3, -8), (2, -12)], 3, ground=ground)
    nature.bush(b, -2, ground[(-2, -2)] + 1, -2, size=1, seed=5)
    nature.bush(b, 12, ground[(12, -1)] + 1, -1, size=1, seed=6, kind="azalea")
    nature.tree(b, -6, ground[(-6, -8)] + 1, -8, kind="oak", size="medium", seed=7)
    return b


if __name__ == "__main__":
    from mcbuild.formats import save_all
    from mcbuild.render import render_set
    out_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out"))
    build = make_cottage()
    for p in save_all(build, os.path.join(out_dir, "cottage")):
        print(p)
    for p in render_set(build, out_dir, views=("sw", "ne"), scale=12):
        print(p)
