"""Request 2 (precise): "A 15x11 two-storey medieval house: cobblestone base, oak frame,
gable roof, 6 windows." Direct mode, from the house recipe: three wide bays on the long
sides; six two-wide windows (two each side of the door, two on the back upper floor)."""
from _common import recipe, run
from mcbuild import Material


def make_medieval_house():
    palette = {
        "foundation": Material([("cobblestone", 4), ("mossy_cobblestone", 1), ("andesite", 1)], seed=11,
                               gradient=(-2, 1, [("mossy_cobblestone", 2), ("cobblestone", 1)])),
        "wall": Material([("calcite", 5), ("white_concrete", 2), ("polished_diorite", 1)], scale=2.0, seed=12),
        "frame_family": "oak",
        "roof_family": "spruce",
        "trim_family": "dark_oak",
        "accent": Material([("bricks", 4), ("mud_bricks", 1)], seed=13),
    }

    def six(facing, storey, i):
        return i != 1 and (facing == "north" or (facing == "south" and storey == 1))

    return recipe("house")(width=15, depth=11, storeys=2, palette=palette, seed=3, bay=5, windows=six)


if __name__ == "__main__":
    run(make_medieval_house, "medieval_house")
