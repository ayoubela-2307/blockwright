from _part import run

from mcbuild import Build, Material, elements, roofs
from mcbuild.families import family

# Local layout (x 0..8, y -3..13, z 0..25); courtyard to the west (-x), curtain wall east of x = 8.
#   stable : walls x 2..8, z 1..12, frame planes z 0 / 13, lean-to roof (spruce) with a hayloft dormer
#   alley  : z 14..15, a cart and barrels
#   smithy : walls x 2..8, z 17..24, gable roof (deepslate tiles) ridge along z, brick-less stone chimney
# x = 0 is kept empty (margin); x = 1 only carries posts, roof eaves and props.

WOOD = "dark_oak"


def palette():
    return {
        "wall": Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("andesite", 1)], seed=0,
                         gradient=(0, 4, [("mossy_stone_bricks", 2), ("mossy_cobblestone", 1)])),
        "foundation": Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=1),
        "infill": Material([("white_terracotta", 5), ("calcite", 2), ("mushroom_stem", 1)], scale=2.0, seed=5),
    }


def stair(fam, facing, half="bottom"):
    return f"{family(fam).get('stairs')}[facing={facing},half={half},shape=straight]"


def slab(fam, kind="bottom"):
    return f"{family(fam).get('slab')}[type={kind}]"


# ---------------------------------------------------------------------------------- stable
def stable(b, p):
    Z0, Z1 = 1, 12                       # side walls (infill planes)

    def roof_y(x):                       # lean-to: one stair per block, low on the courtyard side
        return x + 3                     # x = 1 -> 4 (eave), x = 8 -> 11

    # foundation and floor
    b.fill(2, -3, 0, 8, 0, 13, p["foundation"])
    b.fill(3, 0, 2, 7, 0, 11, Material([("coarse_dirt", 3), ("packed_mud", 1), ("dirt", 1)], seed=7))
    for z in (1, 5, 9, 12):
        b.set(1, 0, z, p["foundation"])                           # plinth stones in front of posts

    # back wall (against the curtain wall), stone, up under the roof
    for x in (8,):
        b.fill(x, 1, Z0, x, roof_y(x) - 1, Z1, p["wall"])
    # side walls: stone base, plaster above, up to the roof line
    for z in (Z0, Z1):
        for x in range(2, 9):
            top = roof_y(x) - 1
            b.fill(x, 1, z, x, min(2, top), z, p["wall"])
            if top >= 3:
                b.fill(x, 3, z, x, top, z, p["infill"])
    # side frames, one block proud of the infill (z = 0 and z = 13)
    for z in (0, 13):
        elements.beam(b, (2, 1, z), (2, 4, z), WOOD)                  # corner post
        elements.beam(b, (5, 1, z), (5, roof_y(5) - 1, z), WOOD)      # middle post
        elements.beam(b, (8, 1, z), (8, roof_y(8) - 1, z), WOOD)      # back post
        elements.beam(b, (3, 3, z), (7, 3, z), WOOD)                  # rail over the stone base
        for x in (3, 4, 6, 7):                                        # rafter line under the roof
            b.set(x, roof_y(x) - 1, z, stair(WOOD, "west", "top"))

    # open front: posts and the eave beam
    for z in (1, 5, 9, 12):
        elements.beam(b, (2, 1, z), (2, 3, z), WOOD)
    elements.beam(b, (2, 4, 0), (2, 4, 13), WOOD)
    for z in (2, 4, 6, 8, 10, 11):                                    # brackets under the beam
        b.set(2, 3, z, stair(WOOD, "north" if z in (2, 6, 10) else "south", "top"))

    # hayloft floor
    b.fill(3, 4, 2, 7, 4, 11, "spruce_planks")
    for z in (2, 5, 8, 11):
        elements.beam(b, (3, 4, z), (7, 4, z), WOOD)                  # joists showing underneath

    # main lean-to roof (spruce), overhang 1 on the courtyard side, rafters flush with the side frames
    for x in range(1, 9):
        for z in range(0, 14):
            b.set(x, roof_y(x), z, stair("spruce", "east"))
    for z in range(0, 14):
        b.set(8, roof_y(8) + 1, z, slab("spruce"))                    # cap against the curtain wall
        b.set(1, roof_y(1) - 1, z, stair("spruce", "west", "top"))    # eave fascia

    # --- hayloft dormer (half-timbered gable facing the courtyard), z 5..9
    D0, D1, DC = 5, 9, 7

    def dormer_y(z):
        return 8 + min(z - (D0 - 1), (D1 + 1) - z)                    # z4/10 -> 8, z7 -> 11

    # clear the main roof inside the dormer, turn it into side walls on z = 5 / 9
    for z in range(D0, D1 + 1):
        for x in range(2, 9):
            y = roof_y(x)
            if y < dormer_y(z):
                if z in (D0, D1):
                    b.set(x, y, z, p["infill"])
                else:
                    b.set(x, y, z, "air")
    for z in (D0, D1):                                                # dormer side walls
        for x in range(2, 9):
            for y in range(5, dormer_y(z)):
                if y >= roof_y(x):
                    b.set(x, y, z, p["infill"])
    # dormer front (x = 2): posts, tie beam, plaster gable, loading door
    for z in (D0, D1):
        elements.beam(b, (2, 5, z), (2, 7, z), WOOD)
    b.fill(2, 5, D0 + 1, 2, 7, D1 - 1, p["infill"])
    elements.beam(b, (2, 8, D0), (2, 8, D1), WOOD)
    for z in range(D0 + 1, D1):
        for y in range(9, dormer_y(z)):
            b.set(2, y, z, p["infill"])
    b.set(2, 9, DC, f"{WOOD}_log[axis=y]")                            # king post
    b.fill(2, 5, DC, 2, 6, DC, "air")                                 # loading door
    b.set(2, 5, DC - 1, f"spruce_trapdoor[facing=west,half=bottom,open=true]")
    b.set(2, 5, DC + 1, f"spruce_trapdoor[facing=west,half=bottom,open=true]")
    b.set(2, 7, DC, stair(WOOD, "west", "top"))                       # lintel
    # dormer roof: only where it rises above the main roof
    for z in range(D0 - 1, D1 + 2):
        y = dormer_y(z)
        for x in range(1, 9):
            if y < roof_y(x) or (y == roof_y(x) and z in (D0 - 1, D1 + 1)):
                continue
            if z == DC:
                b.set(x, y, z, slab("spruce"))
            else:
                b.set(x, y, z, stair("spruce", "south" if z < DC else "north"))
    # hoist beam with a chain and lantern above the loading door
    b.set(1, 10, DC, f"{WOOD}_log[axis=x]")
    b.set(1, 9, DC, "iron_chain[axis=y]")
    b.set(1, 8, DC, "lantern[hanging=true]")

    # --- stalls: two horse stalls (z 2..4, 6..8) and a feed corner (z 10..11)
    for z in (5, 9):
        b.fill(3, 1, z, 7, 1, z, "spruce_fence")
    for z0 in (2, 6):
        b.set(3, 1, z0, "spruce_fence")
        b.set(3, 1, z0 + 1, "spruce_fence_gate[facing=west,in_wall=false,open=false,powered=false]")
        b.set(3, 1, z0 + 2, "spruce_fence")
        b.set(7, 1, z0, "hay_block[axis=y]")
        b.set(7, 1, z0 + 1, "air")
        b.set(7, 0, z0 + 1, "water[level=0]")                         # sunken trough
        b.set(6, 1, z0 + 1, "spruce_trapdoor[facing=west,half=bottom,open=true]")
        b.set(7, 1, z0 + 2, "hay_block[axis=z]")
        b.set(7, 2, z0, "hay_block[axis=x]")
    # feed corner
    b.fill(6, 1, 10, 7, 2, 11, "hay_block[axis=y]")
    b.set(6, 2, 10, "air")
    b.set(5, 1, 11, "barrel[facing=up,open=false]")
    b.set(4, 1, 11, "hay_block[axis=x]")
    b.set(7, 3, 11, "hay_block[axis=z]")
    # hay in the loft
    for (x, z) in ((5, 2), (6, 2), (7, 2), (6, 3), (7, 3), (5, 6), (6, 7), (6, 8), (7, 6), (7, 7),
                   (7, 8), (7, 9), (6, 10), (7, 10), (7, 11), (4, 8)):
        b.set(x, 5, z, f"hay_block[axis={'x' if (x + z) % 2 else 'z'}]")
    b.set(7, 6, 7, "hay_block[axis=y]")
    b.set(7, 6, 3, "hay_block[axis=y]")
    # lanterns, banner, water trough in front of the feed corner
    b.set(2, 3, 3, "lantern[hanging=true]")
    b.set(2, 3, 7, "lantern[hanging=true]")
    b.set(1, 3, 12, "red_wall_banner[facing=west]")


# ---------------------------------------------------------------------------------- smithy
def smithy(b, p):
    X0, X1, Z0, Z1 = 2, 8, 17, 24
    TOP = 5                                                           # wall plate level
    b.fill(X0, -3, Z0, X1, 0, Z1, p["foundation"])
    for z in (17, 20, 24):
        b.fill(1, -3, z, 1, 0, z, p["foundation"])

    # walls: stone base (y 1..2), plaster panels above, stone back wall
    b.walls(X0, 1, Z0, X1, TOP, Z1, p["wall"])
    b.fill(X0, 3, Z0 + 1, X0, 4, Z1 - 1, p["infill"])                 # front panels
    for z in (Z0, Z1):
        b.fill(X0 + 1, 3, z, X1 - 1, TOP, z, p["infill"])             # side panels
    b.fill(X0, 3, Z0, X0, TOP, Z0, f"{WOOD}_log[axis=y]")
    b.fill(X0, 3, Z1, X0, TOP, Z1, f"{WOOD}_log[axis=y]")
    elements.beam(b, (X0, 3, Z0), (X0, 3, Z1), WOOD)                  # sill beam over the stone
    elements.beam(b, (X0, TOP, Z0), (X0, TOP, Z1), WOOD)              # wall plate
    b.fill(X0 + 1, 0, Z0 + 1, X1 - 1, 0, Z1 - 1, Material([("cobblestone", 2), ("stone", 2), ("gravel", 1)], seed=9))

    # proud front posts at x = 1 carrying the eave
    for z in (17, 20, 24):
        elements.beam(b, (1, 1, z), (1, TOP, z), WOOD)
    elements.beam(b, (1, TOP, 17), (1, TOP, 24), WOOD)
    for z in (18, 21, 23):
        b.set(1, TOP - 1, z, stair(WOOD, "south" if z in (18, 21) else "north", "top"))
    b.set(1, TOP - 1, 19, stair(WOOD, "north", "top"))

    # openings: a wide forge opening (z 18..19), the door (z 22)
    b.fill(X0, 1, 18, X0, 3, 19, "air")
    b.set(X0, 4, 18, stair(WOOD, "west", "top"))
    b.set(X0, 4, 19, stair(WOOD, "west", "top"))
    b.fill(X0, 0, 18, X0, 0, 19, "spruce_planks")                    # worn threshold
    elements.door(b, X0, 1, 22, "west", wood="spruce")
    b.set(1, 0, 22, "stone_brick_slab[type=top]")
    b.set(X0, 3, 22, stair(WOOD, "west", "top"))
    elements.window(b, X0, 2, 23, "west", width=1, height=1, glass="air", sill="spruce")
    # side window on the north gable end (faces the alley)
    elements.window(b, 5, 3, Z0, "north", width=1, height=2, sill="spruce",
                    shutters="spruce_trapdoor")

    # gable roof, ridge along z, slopes down to the courtyard and to the curtain wall
    roofs.gable(b, X0, Z0, X1, Z1, TOP + 1, "deepslate_tile", ridge="z", overhang=1, gable_fill=p["infill"])
    for (x, y, z) in list(b.blocks):                                  # nothing past the box (x = 9)
        if x > 8:
            del b.blocks[(x, y, z)]
    # eave cap on the east side: full block against the curtain wall
    for z in range(16, 26):
        b.set(8, TOP + 1, z, "deepslate_tiles")
    # gable frames on the end walls (proud, under the overhang)
    for z in (16, 25):
        elements.beam(b, (X0, TOP + 1, z), (X1, TOP + 1, z), WOOD)    # tie beam
        elements.beam(b, (5, TOP + 2, z), (5, TOP + 4, z), WOOD)      # king post
        b.set(4, TOP + 2, z, stair(WOOD, "east", "bottom"))           # braces
        b.set(6, TOP + 2, z, stair(WOOD, "west", "bottom"))
        for x in (2, 8):
            elements.beam(b, (x, 3, z), (x, TOP, z), WOOD)            # corner posts over the stone
        b.set(5, TOP, z, stair(WOOD, "north" if z == 16 else "south", "top"))

    # chimney: 2x2 stone stack against the back wall, smoking above the ridge
    b.fill(7, 1, 19, 8, 11, 20, p["wall"])
    b.fill(7, 12, 19, 8, 12, 20, "stone_brick_slab[type=bottom]")
    elements.chimney(b, 7, 19, 12, 12, p["wall"], smoke=True)
    b.set(7, 11, 20, "stone_brick_wall")
    b.set(7, 12, 20, "air")
    # forge: blast furnace and an open hearth under a stone hood
    b.set(6, 1, 19, "blast_furnace[facing=west,lit=true]")
    b.set(6, 1, 20, "stone_bricks")
    b.set(6, 2, 20, "campfire[facing=west,lit=true,signal_fire=false,waterlogged=false]")
    b.set(6, 2, 19, "stone_brick_slab[type=bottom]")
    b.set(6, 3, 19, stair("stone_brick", "east", "top"))
    b.set(6, 3, 20, stair("stone_brick", "east", "top"))
    b.set(6, 4, 19, "stone_bricks")
    b.set(6, 4, 20, "stone_bricks")
    b.set(6, 1, 21, "cauldron")                                       # quench tub
    b.set(6, 1, 18, "smithing_table")
    b.set(4, 1, 19, "anvil[facing=north]")
    b.set(4, 1, 21, "grindstone[face=floor,facing=north]")
    b.set(7, 1, 23, "barrel[facing=up,open=false]")
    b.set(7, 2, 23, "barrel[facing=west,open=false]")
    b.set(6, 1, 23, "barrel[facing=up,open=false]")
    b.set(7, 1, 22, "chest[facing=west,type=single,waterlogged=false]")
    b.set(3, 4, 21, "lantern[hanging=true]")
    b.fill(3, TOP, 18, 7, TOP, 18, f"{WOOD}_log[axis=x]")              # tie beams inside
    b.fill(3, TOP, 22, 7, TOP, 22, f"{WOOD}_log[axis=x]")
    b.set(4, TOP - 1, 22, "lantern[hanging=true]")
    # outside: lantern by the door, banner, grindstone and a bench at the forge window
    b.set(1, 4, 22, "lantern[hanging=true]")
    b.set(1, 3, 21, "red_wall_banner[facing=west]")
    b.set(1, 1, 18, "grindstone[face=floor,facing=north]")


# ---------------------------------------------------------------------------------- alley
def alley(b, p):
    b.fill(2, 0, 14, 8, 0, 15, Material([("cobblestone", 3), ("gravel", 2), ("mossy_cobblestone", 1)], seed=11))
    # two-wheeled hand cart, shafts towards the courtyard
    b.fill(3, 1, 15, 6, 1, 15, "spruce_slab[type=top]")
    b.set(5, 1, 14, "dark_oak_trapdoor[facing=north,half=bottom,open=true]")
    b.set(5, 1, 16, "dark_oak_trapdoor[facing=south,half=bottom,open=true]")
    b.set(2, 1, 15, "spruce_fence")
    b.set(1, 1, 15, "spruce_fence")
    b.set(4, 2, 15, "hay_block[axis=x]")
    b.set(5, 2, 15, "barrel[facing=up,open=false]")
    b.set(6, 2, 15, "spruce_trapdoor[facing=east,half=bottom,open=true]")
    # crates and barrels against the curtain wall
    b.set(8, 1, 14, "barrel[facing=up,open=false]")
    b.set(8, 1, 15, "barrel[facing=up,open=false]")
    b.set(8, 2, 15, "barrel[facing=north,open=false]")
    b.set(7, 1, 15, "spruce_planks")
    b.set(7, 2, 15, "spruce_trapdoor[facing=north,half=top,open=false]")
    b.set(8, 2, 14, "hay_block[axis=z]")
    b.set(7, 1, 14, "composter[level=0]")


def stretched(src, y_at):
    """Copy of src with layer y_at repeated once (everything above moves up by 1):
    the stable is drawn with a compact storey and stretched to a 4-block open front."""
    out = Build(src.name)
    for (x, y, z), s in src.blocks.items():
        out.blocks[(x, y + 1 if y >= y_at else y, z)] = s
        if y == y_at:
            out.blocks[(x, y, z)] = s
    return out


def make_part() -> Build:
    p = palette()
    b = Build("yard_buildings")
    st = Build("stable")
    stable(st, p)
    b.paste(stretched(st, 2))
    smithy(b, p)
    alley(b, p)
    return b


if __name__ == "__main__":
    run(make_part, "yard_buildings")
