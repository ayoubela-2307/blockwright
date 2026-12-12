"""Request 1 (precise): "A 30-block-tall round deepslate tower with a spiral staircase
inside and a conical roof." Direct mode, from the tower recipe."""
from _common import recipe, run
from mcbuild import Material


def make_deepslate_tower():
    palette = {
        "foundation": Material([("cobbled_deepslate", 3), ("mossy_cobblestone", 1), ("tuff", 1)], seed=1),
        "wall": Material([("deepslate_bricks", 6), ("cracked_deepslate_bricks", 1), ("deepslate_tiles", 1),
                          ("polished_deepslate", 1)], seed=2,
                         gradient=(1, 7, [("cobbled_deepslate", 2), ("mossy_cobblestone", 1)])),
        "band": Material([("polished_deepslate", 3), ("deepslate_tiles", 1)], seed=3),
        "roof": Material([("dark_oak_planks", 3), ("spruce_planks", 1)], seed=4),
        "stairs_family": "deepslate_brick",
    }
    return recipe("tower")(radius=4, height=16, top="cone", palette=palette, seed=7, roof_rise=2)


if __name__ == "__main__":
    run(make_deepslate_tower, "deepslate_tower")
