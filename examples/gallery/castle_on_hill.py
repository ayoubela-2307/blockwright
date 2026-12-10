"""Request 7 (vague): "A castle on a hill." Subagent mode (SKILL.md).

Scene plan (main agent): a hill whose plateau (ground layer y = 12) carries a square castle,
41 blocks from wall face to wall face. Four subagents built the parts from
references/subagent-brief.md with one shared palette: the curtain walls with four round
corner towers, the gatehouse in the north wall, the keep in the middle, and the stable and
smithy against the east wall. The main agent made the hill, the courtyard, the paths, a well
and the trees, pasted the parts at their origins and finished the whole scene.

Parts (examples/gallery/parts/): curtain (-5, 12, -5), gatehouse (14, 12, -4),
keep (12, 12, 14), yard_buildings (30, 12, 8).
"""
import importlib.util
import os
import sys

from _common import run
from mcbuild import Build, Material, nature

PARTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts")
G = 12                                        # plateau ground layer
C = 20                                        # castle centre (x and z)


def part(name):
    sys.path.insert(0, PARTS)
    spec = importlib.util.spec_from_file_location(name, os.path.join(PARTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.make_part()


def hill(x, z):
    d = (abs(x - C) ** 3 + abs(z - C) ** 3) ** (1 / 3) - 27     # rounded hill
    return G if d <= 0 else max(0, G - int(d * 0.75))


def make_castle_on_hill():
    b = Build("castle_on_hill")
    m = 17
    ground = nature.terrain(b, C - 26 - m, C - 26 - m, C + 26 + m, C + 26 + m, 0, 1,
                            heightmap=hill, scale=16, seed=41)
    slope = Material([("grass_block", 6), ("coarse_dirt", 2), ("stone", 2), ("andesite", 1), ("gravel", 1)],
                     scale=3.0, seed=45)
    for (x, z), gy in ground.items():                       # rocky, worn slopes so the hill reads
        if 0 < gy < G and any(ground.get((x + dx, z + dz), gy) < gy for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            b.set(x, gy, z, slope(x, gy, z))
            if gy > 1:
                b.set(x, gy - 1, z, "stone" if (x + z) % 3 else "andesite")
    yard = Material([("grass_block", 4), ("coarse_dirt", 2), ("gravel", 1), ("cobblestone", 1)], scale=2.0, seed=42)
    for x in range(-4, 45):
        for z in range(-4, 45):
            b.set(x, G, z, yard(x, G, z))
    for name, origin in (("curtain", (-5, G, -5)), ("gatehouse", (14, G, -4)),
                         ("keep", (12, G, 14)), ("yard_buildings", (30, G, 8))):
        b.paste(part(name), *origin)

    road = Material([("cobblestone", 3), ("gravel", 2), ("coarse_dirt", 1), ("stone_bricks", 1)], seed=43)
    nature.path(b, [(20, -5), (20, -12), (13, -20), (6, -30), (4, -48)], 3, road, ground=ground)
    nature.path(b, [(20, 6), (20, 10), (15, 12)], 3, road, y=G)          # gate to the keep stair
    nature.path(b, [(20, 10), (28, 11), (28, 30), (20, 32)], 2, road, y=G)  # round the keep to the sheds

    # a well and a training yard on the west side of the courtyard
    b.fill(5, G, 26, 7, G + 1, 28, Material([("stone_bricks", 2), ("mossy_stone_bricks", 1)], seed=44))
    b.set(6, G + 1, 27, "water")
    for x, z in ((5, 26), (7, 26), (5, 28), (7, 28)):
        b.set(x, G + 2, z, "dark_oak_fence")
    b.fill(5, G + 3, 26, 7, G + 3, 28, "deepslate_tile_slab[type=bottom]")
    for x, z in ((4, 16), (4, 19)):
        b.set(x, G + 1, z, "hay_block[axis=y]")
        b.set(x, G + 2, z, "carved_pumpkin[facing=east]")
    b.set(9, G + 1, 34, "barrel[facing=up]")
    b.set(10, G + 1, 34, "barrel[facing=up]")

    # trees and rocks on the slopes
    for i, (x, z, kind) in enumerate(((-14, 2, "oak"), (-12, 30, "spruce"), (55, 6, "spruce"), (52, 38, "oak"),
                                      (8, 56, "oak"), (34, 55, "spruce"), (40, -14, "oak"), (-2, -16, "spruce"))):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind=kind, seed=60 + i)
    for i, (x, z, r) in enumerate(((-10, -8, 2.0), (50, -10, 1.6), (-16, 46, 1.8), (58, 50, 1.4))):
        nature.rock(b, x, ground[(x, z)], z, r, seed=70 + i)
    return b


if __name__ == "__main__":
    run(make_castle_on_hill, "castle_on_hill")
