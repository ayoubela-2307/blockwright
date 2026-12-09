"""Example: a small grove with a pond and a winding path.

Run:  python examples/grove.py   -> out/grove.schem / .litematic / .nbt + renders
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from mcbuild import Build  # noqa: E402
from mcbuild import nature  # noqa: E402
from mcbuild.noise import hash01  # noqa: E402

SIZE = 32
FLOWERS = ("poppy", "dandelion", "cornflower", "oxeye_daisy", "azure_bluet")


def make_grove() -> Build:
    b = Build("grove")
    ground = nature.terrain(b, 0, 0, SIZE - 1, SIZE - 1, 0, 4, scale=20, seed=5)
    nature.pond(b, 22, 21, 5, ground, depth=2, seed=3)
    nature.path(b, [(0, 6), (7, 9), (13, 7), (18, 11), (16, 16), (12, 22), (13, 31)], 3, ground=ground)

    trees = [(5, 22, "oak", "large", 1), (24, 6, "oak", "medium", 2), (9, 15, "birch", "medium", 3),
             (28, 12, "birch", "small", 4), (4, 2, "spruce", "large", 5)]
    for x, z, kind, size, seed in trees:
        nature.tree(b, x, ground[(x, z)] + 1, z, kind=kind, size=size, seed=seed)

    for x, z, s, seed in ((20, 3, 1.8, 1), (11, 28, 1.3, 2), (28, 27, 1.5, 3)):
        nature.rock(b, x, ground[(x, z)], z, s, seed=seed)
    for x, z, seed in ((2, 12, 1), (17, 26, 2), (29, 18, 3), (14, 3, 4)):
        nature.bush(b, x, ground[(x, z)] + 1, z, size=1, seed=seed)

    # Grass and flowers scattered on free grass blocks
    for (x, z), h in ground.items():
        if b.get(x, h, z) != "minecraft:grass_block" or b.get(x, h + 1, z) != "minecraft:air":
            continue
        v = hash01(x, 0, z, 77)
        if v < 0.04:
            b.set(x, h + 1, z, FLOWERS[int(hash01(x, 1, z, 78) * len(FLOWERS))])
        elif v < 0.16:
            b.set(x, h + 1, z, "short_grass")
    return b


if __name__ == "__main__":
    from mcbuild.formats import save_all
    from mcbuild.render import render_set
    out_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out"))
    build = make_grove()
    for p in save_all(build, os.path.join(out_dir, "grove")):
        print(p)
    for p in render_set(build, out_dir, views=("sw", "ne"), scale=12):
        print(p)
