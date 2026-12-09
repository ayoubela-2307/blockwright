"""Example: a small timber house with a gable roof.

Run:  python examples/house.py   -> out/house.schem / .litematic / .nbt
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from mcbuild import Build  # noqa: E402


def make_house() -> Build:
    b = Build("house")
    W, L, H = 9, 7, 4          # width (x), depth (z), wall height

    # Floor and foundation
    b.fill(0, 0, 0, W - 1, 0, L - 1, "cobblestone")
    b.fill(1, 0, 1, W - 2, 0, L - 2, "oak_planks")

    # Plank walls, log corner posts, stripped-log top beams
    b.walls(0, 1, 0, W - 1, H, L - 1, "oak_planks")
    for x, z in [(0, 0), (W - 1, 0), (0, L - 1), (W - 1, L - 1)]:
        b.fill(x, 1, z, x, H, z, "oak_log[axis=y]")
    b.fill(0, H, 0, W - 1, H, 0, "stripped_oak_log[axis=x]")
    b.fill(0, H, L - 1, W - 1, H, L - 1, "stripped_oak_log[axis=x]")

    # Door (front, z=0) and windows
    mid = W // 2
    b.set(mid, 1, 0, "oak_door[facing=south,half=lower,hinge=left,open=false,powered=false]")
    b.set(mid, 2, 0, "oak_door[facing=south,half=upper,hinge=left,open=false,powered=false]")
    for x in (2, W - 3):
        b.set(x, 2, 0, "glass_pane[east=true,west=true]")
        b.set(x, 2, L - 1, "glass_pane[east=true,west=true]")
    b.set(0, 2, L // 2, "glass_pane[north=true,south=true]")
    b.set(W - 1, 2, L // 2, "glass_pane[north=true,south=true]")

    # Gable roof sloping along z, plank gables
    for i in range((L + 1) // 2 + 1):
        y = H + i                      # i=0: overhang level with the wall tops
        z_front, z_back = i - 1, L - i
        if z_front > z_back:
            break
        if z_front == z_back:
            b.fill(-1, y, z_front, W, y, z_front, "spruce_slab[type=bottom]")
            break
        b.fill(-1, y, z_front, W, y, z_front, "spruce_stairs[facing=south,half=bottom,shape=straight]")
        b.fill(-1, y, z_back, W, y, z_back, "spruce_stairs[facing=north,half=bottom,shape=straight]")
        if i >= 1 and z_back - z_front > 1:
            b.fill(0, y, z_front + 1, 0, y, z_back - 1, "oak_planks")
            b.fill(W - 1, y, z_front + 1, W - 1, y, z_back - 1, "oak_planks")

    # Interior
    b.set(1, 1, L - 2, "red_bed[facing=west,part=head,occupied=false]")
    b.set(2, 1, L - 2, "red_bed[facing=west,part=foot,occupied=false]")
    b.set(W - 2, 1, L - 2, "crafting_table")
    b.set(W - 2, 1, 1, "furnace[facing=south,lit=false]")
    b.set(mid, H + 3, L // 2, "lantern[hanging=true,waterlogged=false]")
    return b


if __name__ == "__main__":
    from mcbuild.formats import save_all
    from mcbuild.render import render_set
    out_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out"))
    house = make_house()
    for p in save_all(house, os.path.join(out_dir, "house")):
        print(p)
    for p in render_set(house, out_dir, views=("sw", "ne"), scale=16):
        print(p)
