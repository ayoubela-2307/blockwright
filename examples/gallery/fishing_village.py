"""Request 5 (vague): "A small fishermen's village." Subagent mode (SKILL.md).

Scene plan (main agent): a lake shore running east-west; land at y = 2 north of z = 34, a
beach, then the lake (water surface y = 0, bed y = -3). A lane runs along z ~ 20 in front of
three houses, each built by its own subagent from references/subagent-brief.md with one shared
palette; a fourth subagent built the pier. The main agent made the terrain, the lake, the
lane and the paths, pasted the parts at their origins and finished the whole scene.

Parts (examples/gallery/parts/): net_cottage (4, 2, 6), fisher_house (21, 2, 3),
smokehouse (41, 2, 7), pier (22, 0, 34).
"""
import importlib.util
import os

from _common import run
from mcbuild import Build, Material, light, nature, physics

PARTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts")
LAND, WATER = 2, 0
SHORE = 35                                   # last land row


def part(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PARTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.path.insert(0, PARTS)
    spec.loader.exec_module(mod)
    return mod.make_part()


def height(x, z):
    if z <= SHORE - 1:
        return LAND
    return max(-3, LAND - 1 - (z - SHORE) )   # 35 -> 1, 36 -> 0, 37 -> -1 ... -3


def make_fishing_village():
    b = Build("fishing_village")
    ground = nature.terrain(b, -6, -8, 58, 54, 0, 0.8, heightmap=lambda x, z: height(x, z), scale=18, seed=31)
    sand = Material([("sand", 4), ("gravel", 1)], seed=32)
    bed = Material([("sand", 4), ("gravel", 1)], scale=4.0, seed=33)
    for (x, z), gy in ground.items():
        if gy <= LAND - 1:                                   # beach and lake bed
            b.set(x, gy, z, sand(x, gy, z) if gy >= 0 else bed(x, gy, z))
            b.set(x, gy - 1, z, "sand")

    for name, origin in (("net_cottage", (4, 2, 6)), ("fisher_house", (21, 2, 3)),
                         ("smokehouse", (41, 2, 7)), ("pier", (22, 0, 34))):
        b.paste(part(name), *origin)
    for (x, z), gy in ground.items():                        # the lake, only into air (boats stay dry)
        for y in range(gy + 1, WATER + 1):
            if b.get(x, y, z) == "minecraft:air":
                b.set(x, y, z, "water")

    nature.trail(b, [(-6, 21), (8, 20), (28, 21), (46, 20), (58, 21)], ground, 4, seed=34)
    for pts in ([(9, 17), (9, 20)], [(28, 17), (28, 20)], [(46, 15), (46, 20)], [(30, 22), (30, 33)]):
        nature.trail(b, pts, ground, 3 if pts[0][0] == 30 else 2, seed=pts[0][0])

    # a well where the pier path leaves the lane
    b.fill(35, LAND, 23, 37, LAND + 1, 25, Material([("cobblestone", 2), ("mossy_cobblestone", 1)], seed=35))
    b.set(36, LAND + 1, 24, "water")
    for x, z in ((35, 23), (37, 23), (35, 25), (37, 25)):
        b.set(x, LAND + 2, z, "spruce_fence")
        b.set(x, LAND + 3, z, "spruce_fence")
    b.fill(35, LAND + 4, 23, 37, LAND + 4, 25, "spruce_slab[type=bottom]")
    b.set(36, LAND + 3, 24, "lantern[hanging=true]")

    # kitchen gardens behind the houses
    for x0, z0, crop in ((0, -4, "wheat[age=7]"), (13, -6, "carrots[age=7]"), (36, -4, "potatoes[age=7]"),
                         (46, -5, "beetroots[age=3]")):
        for x in range(x0, x0 + 6):
            for z in range(z0, z0 + 4):
                b.set(x, LAND, z, "farmland[moisture=7]")
                b.set(x, LAND + 1, z, crop)
        b.set(x0 + 2, LAND, z0 + 1, "water")
        b.set(x0 + 2, LAND + 1, z0 + 1, "air")
        for x in range(x0 - 1, x0 + 7):
            b.set(x, LAND + 1, z0 - 1, "spruce_fence")
            b.set(x, LAND + 1, z0 + 4, "spruce_fence" if x != x0 + 3 else "spruce_fence_gate[facing=south,open=false]")
        for z in range(z0, z0 + 4):
            b.set(x0 - 1, LAND + 1, z, "spruce_fence")
            b.set(x0 + 6, LAND + 1, z, "spruce_fence")

    # village life along the lane and the shore
    for x, z in ((17, 23), (38, 23)):
        b.set(x, LAND + 1, z, "barrel[facing=up]")
    for x in range(13, 18):
        b.set(x, LAND + 1, 24, "spruce_fence")
    b.set(15, LAND + 2, 24, "lantern[hanging=false]")
    for x, z in ((-6, 23), (56, 22), (19, 24)):
        b.set(x, LAND + 1, z, "spruce_fence")
        b.set(x, LAND + 2, z, "lantern[hanging=false]")
    for i, (x, z, kind) in enumerate(((-3, 4, "spruce"), (26, -5, "oak"), (55, -4, "spruce"),
                                      (56, 9, "oak"), (-2, 14, "oak"), (19, 28, "spruce"))):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind=kind, seed=50 + i)
    for i, (x, z) in enumerate(((15, 12), (37, 14), (-3, 25), (54, 26), (2, 30), (50, 30))):
        nature.bush(b, x, ground[(x, z)] + 1, z, seed=60 + i)
    for i, (x, z, r) in enumerate(((8, 36, 1.6), (47, 37, 2.0), (0, 35, 1.2))):
        nature.rock(b, x, ground[(x, z)], z, r, seed=70 + i)
    for x in (2, 3, 14, 15, 41, 52, 53):
        z = SHORE + 1
        if b.get(x, ground[(x, z)] + 1, z) == "minecraft:air":
            for y in range(ground[(x, z)] + 1, ground[(x, z)] + 3):
                b.set(x, y, z, "sugar_cane")
    for i, (x, z) in enumerate(((12, 44), (14, 46), (45, 43), (48, 48), (5, 50), (50, 51))):
        if b.get(x, WATER, z) == "minecraft:water":
            b.set(x, WATER + 1, z, "lily_pad")
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_fishing_village, "fishing_village")
