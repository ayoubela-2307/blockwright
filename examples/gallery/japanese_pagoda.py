"""Request 4 (precise): "A three-tier Japanese pagoda, 9x9 at the base, dark-oak posts,
deepslate-tile roofs with upturned eaves." Direct mode, following references/styles/japanese.md
(no recipe: built from the toolkit)."""
from _common import run, style_palette
from mcbuild import Build, Material, light, nature, physics
from mcbuild.families import family

TILE = family("deepslate_tile")
POST = "dark_oak_log[axis=y]"


def stair(facing, half="bottom"):
    return f"{TILE.stairs}[facing={facing},half={half},shape=straight]"


def skirt(b, h, y, overhang, layers):
    """A short hip roof around the square -h..h: `layers` rings of stairs rising inwards,
    with upturned corners (the corner stair lifted one layer on an upside-down stair)."""
    for k in range(layers):
        e = h + overhang - k
        yy = y + k
        for t in range(-e, e + 1):
            b.set(t, yy, -e, stair("south"))
            b.set(t, yy, e, stair("north"))
            b.set(-e, yy, t, stair("east"))
            b.set(e, yy, t, stair("west"))
    e = h + overhang
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * e, sz * e
            b.set(x, y, z, stair("south" if sz < 0 else "north", "top"))
            b.set(x, y + 1, z, stair("south" if sz < 0 else "north"))
            for dx, dz in ((sx, 0), (0, sz)):          # little flick past the corner
                b.set(x + dx, y + 1, z + dz, f"{TILE.slab}[type=bottom]")
    # ceiling under the eaves, so the roof does not look paper-thin from below
    for k in range(layers - 1):
        e = h + overhang - k - 1
        for t in range(-e, e + 1):
            for x, z in ((t, -e), (t, e), (-e, t), (e, t)):
                if b.get(x, y + k, z) == "minecraft:air":
                    b.set(x, y + k, z, "dark_oak_planks")


def tier(b, h, y0, height, p):
    """Walls of the square -h..h from y0 to y0 + height - 1: dark oak posts at the corners and
    beside the middle bay, white panels between them, a dark oak beam on top, a fence balcony
    on the roof below (upper tiers), hollow inside."""
    b.fill(-h, y0 - 1, -h, h, y0 - 1, h, "dark_oak_planks")
    for t in range(-h, h + 1):
        for x, z in ((t, -h), (t, h), (-h, t), (h, t)):
            post = abs(t) in (h, 1)
            for y in range(y0, y0 + height - 1):
                b.set(x, y, z, POST if post else p["wall"](x, y, z))
    yb = y0 + height - 1
    b.fill(-h, yb, -h, h, yb, -h, "stripped_dark_oak_log[axis=x]")
    b.fill(-h, yb, h, h, yb, h, "stripped_dark_oak_log[axis=x]")
    b.fill(-h, yb, -h + 1, -h, yb, h - 1, "stripped_dark_oak_log[axis=z]")
    b.fill(h, yb, -h + 1, h, yb, h - 1, "stripped_dark_oak_log[axis=z]")
    b.fill(-h + 1, y0, -h + 1, h - 1, yb, h - 1, "air")
    for t in range(-h, h + 1):                                 # lattice band under the beam
        for x, z, f in ((t, -h - 1, "north"), (t, h + 1, "south"), (-h - 1, t, "west"), (h + 1, t, "east")):
            if abs(t) not in (h, 1) and b.get(x, yb - 1, z) == "minecraft:air":
                b.set(x, yb - 1, z, f"spruce_trapdoor[facing={f},half=top,open=false]")


def make_japanese_pagoda():
    p = style_palette("japanese")
    b = Build("pagoda")
    ground = nature.terrain(b, -16, -16, 16, 16, 0, 1, scale=14, seed=4)

    # stone platform, 2 high, with steps on the south (front, -z is north) side
    plat = p["foundation"]
    b.fill(-7, -3, -7, 7, 2, 7, plat)
    b.fill(-6, 3, -6, 6, 3, 6, "polished_andesite")
    for i in range(3):
        b.fill(-1, 2 - i, -8 - i, 1, 2 - i, -8 - i, "stone_brick_stairs[facing=south,half=bottom,shape=straight]")
        b.fill(-1, -3, -8 - i, 1, 1 - i, -8 - i, plat)
    for x, z in ((-7, -7), (7, -7), (-7, 7), (7, 7)):
        b.set(x, 3, z, "stone_brick_wall")
        b.set(x, 4, z, "lantern[hanging=false]")

    y = 4
    tiers = [(4, 5, 2), (3, 4, 2), (2, 4, 2)]                # (half size, wall height, roof overhang)
    for i, (h, height, ov) in enumerate(tiers):
        tier(b, h, y, height, p)
        if i == 0:
            b.set(0, y, -4, "dark_oak_door[facing=north,half=lower,hinge=left,open=false]")
            b.set(0, y + 1, -4, "dark_oak_door[facing=north,half=upper,hinge=left,open=false]")
            b.set(0, y + 2, -4, POST)
        else:
            for t in range(-h - 1, h + 2):                   # fence balcony on the roof below
                for x, z in ((t, -h - 1), (t, h + 1), (-h - 1, t), (h + 1, t)):
                    b.set(x, y, z, "dark_oak_fence")
        top = y + height
        skirt(b, h, top - 1, ov, 2)
        b.fill(-h, top, -h, h, top, h, "deepslate_tiles")
        if i < len(tiers) - 1:
            y = top + 1
            continue
        for k in range(h + ov):                              # the last roof rises to a point
            e = h + ov - 2 - k
            yy = top + 1 + k
            if e <= 0:
                b.set(0, yy, 0, "polished_deepslate")
                break
            for t in range(-e, e + 1):
                b.set(t, yy, -e, stair("south"))
                b.set(t, yy, e, stair("north"))
                b.set(-e, yy, t, stair("east"))
                b.set(e, yy, t, stair("west"))
            b.fill(-e + 1, yy, -e + 1, e - 1, yy, e - 1, "deepslate_tiles")
        for j, s_ in enumerate(("polished_deepslate_wall", "iron_chain[axis=y]", "lantern[hanging=false]",
                                "iron_chain[axis=y]", "lightning_rod[facing=up]")):
            b.set(0, yy + 1 + j, 0, s_)

    # garden: gravel path, stone lanterns, cherry trees, a pond
    nature.path(b, [(0, -11), (0, -16)], 3, Material([("gravel", 3), ("andesite", 1)]), ground=ground)
    for x in (-4, 4):
        gy = ground[(x, -12)] + 1
        b.set(x, gy, -12, "stone_brick_wall")
        b.set(x, gy + 1, -12, "lantern[hanging=false]")
        b.set(x, gy + 2, -12, "stone_brick_slab[type=bottom]")
    nature.tree(b, -12, ground[(-12, -10)] + 1, -10, kind="cherry", seed=1)
    nature.tree(b, 12, ground[(12, 9)] + 1, 9, kind="cherry", seed=2)
    nature.pond(b, 11, -11, 3, ground, seed=3)
    nature.bush(b, -11, ground[(-11, 10)] + 1, 10, seed=5, kind="azalea")
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_japanese_pagoda, "japanese_pagoda")
