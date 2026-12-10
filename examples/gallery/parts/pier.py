from _part import run

from mcbuild import Build, Material, roofs, elements
from mcbuild.families import family

# Local frame: y = 0 is the water surface, lake bed at y = -3, shore surface at y = 2 (z = 0..1).
BED = -3
DECK = 1
SHORE = 2

WX0, WX1 = 7, 9            # walkway deck (3 wide)
PX0, PX1 = 2, 14           # end platform
PZ0, PZ1 = 12, 22
HX0, HX1 = 4, 12           # boathouse posts
HZ0, HZ1 = 14, 20
EAVE = 5                   # top beam of the boathouse


def palette():
    return {
        "foundation": Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=1),
        "deck": Material([("spruce_planks", 4), ("stripped_spruce_wood[axis=y]", 1)], scale=2.0, seed=2),
    }


def stairs(fam, facing, half="bottom"):
    return f"{family(fam).stairs}[facing={facing},half={half},shape=straight]"


def slab(fam, t="bottom"):
    return f"{family(fam).slab}[type={t}]"


def trapdoor(facing, half="bottom", open_=True):
    return f"{family('spruce').trapdoor}[facing={facing},half={half},open={'true' if open_ else 'false'}]"


def post(b, x, z, top, wood="spruce"):
    """A log post from the lake bed up to `top`."""
    elements.beam(b, (x, BED, z), (x, top, z), wood)


def rowing_boat(b, c, z0, bow="north"):
    """A 3x5 rowing boat at the water surface, centre line x = c, from z0 to z0 + 4."""
    z1 = z0 + 4
    zb, zs = (z0, z1) if bow == "north" else (z1, z0)
    inner = range(z0 + 1, z1) if bow == "north" else range(z0, z1)
    # keel / underside, just below the waterline
    for z in range(z0, z1 + 1):
        b.set(c, -1, z, slab("spruce", "top"))
    for z in inner:
        for x in (c - 1, c + 1):
            b.set(x, -1, z, slab("spruce", "top"))
    # hull sides: stairs with their tall half outward
    for z in inner:
        b.set(c - 1, 0, z, stairs("spruce", "west"))
        b.set(c + 1, 0, z, stairs("spruce", "east"))
        b.set(c, 0, z, slab("spruce", "bottom"))          # floor boards
    b.set(c, 0, zb, stairs("spruce", bow))                  # pointed bow
    stern = "south" if bow == "north" else "north"
    b.set(c, 0, zs, stairs("spruce", stern))                # transom
    # thwart (seat) across the middle and a stern seat
    mid = (z0 + z1) // 2
    b.set(c, 0, mid, slab("spruce", "top"))
    # oar lying on the seat
    b.set(c, 1, mid, trapdoor("east" if bow == "north" else "west", "bottom", False))


def make_part() -> Build:
    p = palette()
    b = Build("pier")
    sp = family("spruce")

    # ---- shore abutment: stone landing that bites into the bank ----
    b.fill(WX0 - 1, BED, 0, WX1 + 1, SHORE - 1, 1, p["foundation"])
    b.fill(WX0, SHORE, 0, WX1, SHORE, 1, p["deck"])
    for x in range(WX0, WX1 + 1):                          # half step down to the pier deck
        b.set(x, SHORE, 2, slab("spruce"))
    for x in (WX0 - 1, WX1 + 1):                            # stone kerbs either side of the landing
        b.set(x, SHORE, 0, "cobblestone_wall")
        b.set(x, SHORE, 1, "mossy_cobblestone_wall")

    # ---- walkway: posts, cross beams, stringers, deck ----
    rows = [2, 5, 8, 11]
    for z in rows:
        for x in (WX0 - 1, WX1 + 1):
            post(b, x, z, DECK + 1)                         # bollard 1 above deck
        elements.beam(b, (WX0, 0, z), (WX1, 0, z), "stripped_spruce")
    for x in (WX0, WX1):
        elements.beam(b, (x, 0, 2), (x, 0, PZ0 - 1), "spruce")
    b.fill(WX0, DECK, 2, WX1, DECK, PZ0 - 1, p["deck"])
    # fascia boards on the deck edges between posts
    for z in range(3, PZ0):
        if z in rows:
            continue
        b.set(WX0 - 1, DECK, z, trapdoor("west"))
        b.set(WX1 + 1, DECK, z, trapdoor("east"))
    # cross braces under the deck (stairs hanging from the beams)
    for z in (5, 11):
        b.set(WX0 - 1, 0, z - 1, stairs("spruce", "south", "top"))
        b.set(WX1 + 1, 0, z - 1, stairs("spruce", "south", "top"))

    # lanterns on posts (fence + lantern on the bollards), alternating sides
    for x, z in ((WX0 - 1, 2), (WX1 + 1, 2), (WX1 + 1, 8), (WX0 - 1, 11)):
        b.set(x, DECK + 2, z, sp.fence)
        b.set(x, DECK + 3, z, "lantern[hanging=false]")

    # ---- end platform ----
    for z in (PZ0, 16, 19, PZ1):
        for x in (PX0, 5, 8, 11, PX1):
            post(b, x, z, 0)
        elements.beam(b, (PX0, 0, z), (PX1, 0, z), "stripped_spruce")
    b.fill(PX0, DECK, PZ0, PX1, DECK, PZ1, p["deck"])
    for z in range(PZ0, PZ1 + 1):                           # edge planks in stripped logs
        b.set(PX0, DECK, z, "stripped_spruce_log[axis=z]")
        b.set(PX1, DECK, z, "stripped_spruce_log[axis=z]")
    for x in range(PX0, PX1 + 1):
        b.set(x, DECK, PZ1, "stripped_spruce_log[axis=x]")
    # fascia around the platform
    for z in range(PZ0, PZ1 + 1):
        b.set(PX0 - 1, DECK, z, trapdoor("west"))
        b.set(PX1 + 1, DECK, z, trapdoor("east"))
    for x in range(PX0, PX1 + 1):
        b.set(x, DECK, PZ1 + 1, trapdoor("south"))

    # ladder down into the water at the fishing gap (hangs on the post at x = 8, z = 22)
    for y in range(-2, DECK + 1):
        b.set(8, y, PZ1 + 1, "ladder[facing=south]")
    # bench for the fishermen by the gap
    b.set(6, DECK + 1, PZ1 - 1, stairs("spruce", "south"))
    b.set(10, DECK + 1, PZ1 - 1, stairs("spruce", "south"))

    # railing on the south (lake) end, with a gap for fishing in the middle
    for x in list(range(PX0, 6)) + list(range(11, PX1 + 1)):
        b.set(x, DECK + 1, PZ1, sp.fence)
    for z in range(HZ1 + 1, PZ1):
        b.set(PX0, DECK + 1, z, sp.fence)
        b.set(PX1, DECK + 1, z, sp.fence)

    # ---- boathouse: posts, eave beams, roof ----
    for x in (HX0, HX1):
        for z in (HZ0, 17, HZ1):
            post(b, x, z, EAVE - 1)
    elements.beam(b, (HX0, EAVE, HZ0), (HX1, EAVE, HZ0), "spruce")
    elements.beam(b, (HX0, EAVE, HZ1), (HX1, EAVE, HZ1), "spruce")
    elements.beam(b, (HX0, EAVE, HZ0 + 1), (HX0, EAVE, HZ1 - 1), "spruce")
    elements.beam(b, (HX1, EAVE, HZ0 + 1), (HX1, EAVE, HZ1 - 1), "spruce")
    elements.beam(b, (HX0 + 1, EAVE, 17), (HX1 - 1, EAVE, 17), "stripped_spruce")   # tie beam
    # knee braces under the eave beams at the corner posts
    for z in (HZ0, HZ1):
        b.set(HX0 + 1, EAVE - 1, z, stairs("spruce", "west", "top"))
        b.set(HX1 - 1, EAVE - 1, z, stairs("spruce", "east", "top"))
    for x in (HX0, HX1):
        b.set(x, EAVE - 1, HZ0 + 1, stairs("spruce", "north", "top"))
        b.set(x, EAVE - 1, HZ1 - 1, stairs("spruce", "south", "top"))
    roofs.gable(b, HX0, HZ0, HX1, HZ1, EAVE + 1, "dark_oak", ridge="z", overhang=1,
                gable_fill=Material([("stripped_spruce_wood[axis=y]", 3), ("spruce_planks", 1)], seed=5))
    # a little window in each gable
    b.set(8, EAVE + 2, HZ0, "spruce_trapdoor[facing=north,half=bottom,open=true]")
    b.set(8, EAVE + 2, HZ1, "spruce_trapdoor[facing=south,half=bottom,open=true]")
    # hanging lantern under the tie beam, blue banners on the front beam
    b.set(8, EAVE - 1, 17, "lantern[hanging=true]")
    b.set(6, EAVE, HZ0 - 1, "blue_wall_banner[facing=north]")
    b.set(10, EAVE, HZ0 - 1, "blue_wall_banner[facing=north]")

    # back wall (half-height plank screen) on the west side with the net rack against it
    for z in range(HZ0 + 1, HZ1):
        if z == 17:
            continue
        b.set(HX0, DECK + 1, z, sp.fence)
    # net rack: two fence posts, a top rail, nets (cobweb) hanging between
    for z in (15, 19):
        b.fill(HX0 + 1, DECK + 1, z, HX0 + 1, DECK + 3, z, sp.fence)
    b.fill(HX0 + 1, DECK + 3, 16, HX0 + 1, DECK + 3, 18, sp.fence)
    for z in (16, 17, 18):
        b.set(HX0 + 1, DECK + 2, z, "cobweb")

    # crates, barrels and dried kelp inside and on the porch
    b.set(11, DECK + 1, 15, "barrel[facing=up,open=false]")
    b.set(11, DECK + 2, 15, "barrel[facing=up,open=false]")
    b.set(10, DECK + 1, 15, "barrel[facing=west,open=false]")
    b.set(11, DECK + 1, 16, "dried_kelp_block")
    b.set(11, DECK + 1, 19, "spruce_planks")                # crate
    b.set(11, DECK + 2, 19, trapdoor("north", "bottom", False))
    b.set(10, DECK + 1, 19, "composter")                    # fish bin
    b.set(3, DECK + 1, 13, "barrel[facing=up,open=false]")
    b.set(13, DECK + 1, 13, "dried_kelp_block")
    b.set(13, DECK + 2, 13, "lantern[hanging=false]")
    b.set(13, DECK + 1, 22 - 1, "barrel[facing=up,open=false]")
    b.set(3, DECK + 1, 21, "dried_kelp_block")
    b.set(7, DECK + 1, PZ1, "blue_wool")                    # a folded sail / tarp by the gap
    b.set(9, DECK + 1, PZ1, "barrel[facing=up,open=false]")
    # crates at the land end of the walkway
    b.set(WX1, DECK + 1, 3, "barrel[facing=up,open=false]")
    b.set(WX1, DECK + 1, 4, "dried_kelp_block")

    # ---- mooring posts standing in the water ----
    for x, z in ((4, 4), (4, 10), (13, 6)):
        post(b, x, z, DECK + 1)
        b.set(x, DECK + 2, z, sp.fence)

    # ---- two rowing boats ----
    rowing_boat(b, 2, 4, bow="north")       # west of the walkway, tied to (4, 4) and (6, 5)
    rowing_boat(b, 13, 7, bow="south")      # east of the walkway, near (13, 6)
    return b


def make_preview() -> Build:
    """Preview only: the part with a temporary lake bed, water and shore around it."""
    part = make_part()
    b = Build("pier_preview")
    b.fill(0, BED, 0, 16, BED, 23, "sand")
    b.fill(0, BED + 1, 0, 16, SHORE, 1, "dirt")
    b.fill(0, SHORE, 0, 16, SHORE, 1, "grass_block")
    b.paste(part)
    for x in range(17):
        for z in range(2, 24):
            for y in range(BED + 1, 1):
                if b.get(x, y, z) == "minecraft:air":
                    b.set(x, y, z, "water")
    return b


if __name__ == "__main__":
    import sys
    run(make_part, "pier")
    if "--preview" in sys.argv:
        run(make_preview, "pier_preview")
