from _part import run

from mcbuild import Build, Material, elements, roofs

# Local layout (x east, z south, y up; y = 0 is the ground layer):
#   house frame ring  x 2..8, z 2..9   (infill one block behind: x 3..7, z 3..8)
#   lean-to net shed  x 9..11, z 3..9  (open to the east and south)
#   roof overhang reaches x 1..11, z 1..10; ring x = 0, x = 12, z = 0, z = 11 stays plain ground.
#   door: (5, 1..2, 8) facing south; threshold path cell (5, 0, 9..11).

X0, X1, Z0, Z1 = 2, 8, 2, 9           # frame ring
FLOOR = 1
TOP = 6                               # beam level, roof starts at TOP + 1
DOOR_X = 5


def _stairs(wood, facing, half="bottom"):
    return f"{wood}_stairs[facing={facing},half={half},shape=straight]"


def make_part() -> Build:
    foundation = Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=1)
    wall = Material([("spruce_planks", 4), ("stripped_spruce_wood[axis=y]", 1)], scale=2.0, seed=2)
    b = Build("net_cottage")

    # --- foundation (sunk to y = -3) and plinth course at y = 1 ---------------------------
    b.fill(X0, -3, Z0, X1, 0, Z1, foundation)
    b.walls(X0, 1, Z0, X1, 1, Z1, foundation)
    b.walls(X0 + 1, 1, Z0 + 1, X1 - 1, 1, Z1 - 1, foundation)
    b.fill(X0 + 2, FLOOR, Z0 + 2, X1 - 2, FLOOR, Z1 - 2, "spruce_planks")
    # shed slab
    b.fill(9, -3, 3, 11, 0, 9, foundation)

    # --- infill walls, one block behind the frame -----------------------------------------
    b.walls(X0 + 1, 2, Z0 + 1, X1 - 1, TOP, Z1 - 1, wall)
    b.fill(X0 + 2, TOP, Z0 + 2, X1 - 2, TOP, Z1 - 2, "spruce_planks")       # attic floor

    # --- spruce frame: posts, beams, corner posts -----------------------------------------
    xs = (2, 4, 6, 8)
    zs = (2, 4, 7, 9)
    for x in xs:
        for z in (Z0, Z1):
            elements.beam(b, (x, 2, z), (x, TOP, z), "spruce")
    for z in zs:
        for x in (X0, X1):
            elements.beam(b, (x, 2, z), (x, TOP, z), "spruce")
    for z in (Z0, Z1):
        elements.beam(b, (X0, TOP, z), (X1, TOP, z), "stripped_spruce")
    for x in (X0, X1):
        elements.beam(b, (x, TOP, Z0 + 1), (x, TOP, Z1 - 1), "stripped_spruce")

    # --- openings --------------------------------------------------------------------------
    elements.door(b, DOOR_X, FLOOR, Z1 - 1, "south", wood="spruce")
    b.set(DOOR_X, FLOOR, Z1 - 2, "spruce_stairs[facing=north,half=bottom]")   # step up inside, not a wall
    b.set(DOOR_X, 1, Z1, "air")                                             # open threshold in the frame plane
    b.set(DOOR_X, 0, Z1, "stone")                                           # threshold stone, level with the ground
    for x in (3, 7):
        elements.window(b, x, 3, Z1 - 1, "south", width=1, sill="spruce")
        elements.window(b, x, 3, Z0 + 1, "north", width=1, sill="spruce")
    elements.window(b, X0 + 1, 3, 5, "west", width=2, sill="spruce", shutters="spruce_trapdoor")
    elements.window(b, X1 - 1, 3, 5, "east", width=2, sill="spruce")

    # --- steep dark-oak gable roof, ridge along z (gable faces the lane) -------------------
    roofs.gable(b, X0, Z0, X1, Z1, TOP + 1, "dark_oak", ridge="z", overhang=1, gable_fill=wall)
    # gable tie beams and an attic window over the door
    for z in (Z0, Z1):
        elements.beam(b, (X0 + 2, TOP + 2, z), (X1 - 2, TOP + 2, z), "spruce")
    b.set(DOOR_X, TOP + 3, Z1, "glass_pane")
    b.set(DOOR_X, TOP + 3, Z0, "glass_pane")
    b.set(DOOR_X, TOP + 2, Z1 + 1, "spruce_trapdoor[facing=south,half=top,open=false]")

    # chimney out of the roof near the north gable, cobble from the palette
    elements.chimney(b, DOOR_X + 1, Z0 + 2, spec=foundation, smoke=True)

    # --- lean-to net shed on the east side -------------------------------------------------
    for x, y in ((9, TOP), (10, TOP - 1), (11, TOP - 2)):
        for z in range(2, 11):
            b.set(x, y, z, _stairs("dark_oak", "east"))
    for z in (3, 6, 9):
        elements.beam(b, (11, 1, z), (11, TOP - 3, z), "spruce")
    elements.beam(b, (10, TOP - 2, 3), (10, TOP - 2, 9), "stripped_spruce")   # purlin under the roof
    # net rail between the posts with nets (cobwebs) hanging to dry, kept sparse
    for z in (4, 5, 7, 8):
        b.set(11, TOP - 3, z, "spruce_fence")
    for z, y in ((4, 2), (5, 2), (5, 1), (7, 2), (8, 2)):
        b.set(11, y, z, "cobweb")
    # second net drying on a rail across the shed's south end
    b.set(10, TOP - 3, 9, "spruce_fence")
    b.set(10, 2, 9, "cobweb")

    # shed contents: barrels, crate stack, hay, kelp, loom (the net-maker's tools)
    b.set(9, 1, 3, "barrel[facing=up]")
    b.set(9, 2, 3, "barrel[facing=up]")
    b.set(10, 1, 3, "barrel[facing=east]")
    b.set(9, 1, 4, "hay_block[axis=z]")
    b.set(9, 1, 5, "loom[facing=east]")
    b.set(9, 1, 7, "hay_block[axis=x]")
    b.set(9, 1, 8, "blue_wool")
    b.set(9, 2, 8, "blue_carpet")

    # --- details by the door ---------------------------------------------------------------
    b.set(DOOR_X, TOP - 1, Z1, "lantern[hanging=true]")
    b.set(3, 2, Z1 + 1, "blue_carpet")                                      # blue touch on the barrel
    # crate stack and barrels west of the door
    b.set(3, 1, Z1 + 1, "barrel[facing=up]")
    b.set(2, 1, Z1 + 1, "barrel[facing=south]")
    b.set(2, 2, Z1 + 1, "spruce_trapdoor[facing=south,half=bottom,open=false]")
    # west side: stacked crates (stripped spruce wood) and a hay bale under the eave
    b.set(1, 1, 3, "stripped_spruce_wood[axis=x]")
    b.set(1, 1, 4, "stripped_spruce_wood[axis=z]")
    b.set(1, 2, 3, "stripped_spruce_wood[axis=y]")
    b.set(1, 1, 7, "hay_block[axis=y]")
    b.set(1, 1, 8, "barrel[facing=up]")
    # nets on a little rack against the north wall
    b.set(7, 1, 1, "spruce_fence")
    b.set(7, 2, 1, "cobweb")
    return b


if __name__ == "__main__":
    run(make_part, "net_cottage")
