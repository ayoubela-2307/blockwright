"""Part: fisher_house -- the largest house of the lakeside fishing village.

Local footprint x 1..13, z 1..12 (1-block margin kept on every side inside 15 x 14).
Stone ground floor (x 1..13, z 1..11, walls 2 thick), timber-framed plaster upper floor
(x 1..13, z 1..12) jutting 1 block south over the door on upside-down stair brackets,
dark-oak gable roof (ridge east-west) with a south cross gable, brick chimney out
of the roof near the east gable. Door on the south side at x = 7.
"""
from _part import run

from mcbuild import Build, Material, elements, roofs

# Shared palette (scene-wide).
FOUNDATION = Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=1)
WALL = Material([("spruce_planks", 4), ("stripped_spruce_wood[axis=y]", 1)], scale=2.0, seed=2)
PLASTER = Material([("calcite", 5), ("white_concrete", 2)], scale=2.0, seed=3)
FRAME = "spruce"
ROOF = "dark_oak"
# Ground-floor stone (stone bricks / cobblestone mix, mossy foot).
STONE = Material([("stone_bricks", 5), ("cobblestone", 3), ("cracked_stone_bricks", 1)], seed=4,
                 gradient=(1, 4, [("mossy_cobblestone", 2), ("mossy_stone_bricks", 2)]))
BRICK = Material([("bricks", 5), ("mud_bricks", 1)], seed=5)

X0, X1 = 1, 13          # footprint x
Z0, ZG, ZU = 1, 11, 12  # north wall, ground-floor south wall, upper-floor (jetty) south face
FLOOR = 1               # floor / plinth layer
GB = 6                  # beam layer between the storeys (upper floor level)
TB = 11                 # top beam layer
ROOF_Y = TB + 1
DOOR_X = 7

FLOWERS = ["poppy", "cornflower", "allium", "dandelion", "azure_bluet", "oxeye_daisy"]


def _win(b, cells, y0, h, inward, depth=1, glass="glass_pane"):
    """Recessed window: clear `depth` cells from the outer cells inward, pane behind."""
    dx, dz = inward
    for (x, z) in cells:
        for y in range(y0, y0 + h):
            for d in range(depth):
                b.set(x + dx * d, y, z + dz * d, "air")
            b.set(x + dx * depth, y, z + dz * depth, glass)


def _trapdoor(facing):
    return f"spruce_trapdoor[facing={facing},half=bottom,open=true]"


def _upper_window(b, cells, outward, flowers=False, shutters=True, seed=0):
    """Window in the plaster (one behind the frame); sill or flower box in the frame line."""
    fx, fz = outward
    facing = {(0, 1): "south", (0, -1): "north", (1, 0): "east", (-1, 0): "west"}[outward]
    inward_facing = {"south": "north", "north": "south", "east": "west", "west": "east"}[facing]
    for (x, z) in cells:
        for y in (8, 9):
            b.set(x, y, z, "glass_pane")
        ox, oz = x + fx, z + fz
        if flowers:
            b.set(ox, 7, oz, "podzol[snowy=false]")                 # flower box
            b.set(ox, 8, oz, FLOWERS[(x + z + seed) % len(FLOWERS)])
        else:
            b.set(ox, 7, oz, f"spruce_stairs[facing={inward_facing},half=top,shape=straight]")
    if shutters:
        ax, az = (1, 0) if fz != 0 else (0, 1)
        (x0, z0), (x1, z1) = cells[0], cells[-1]
        for sx, sz in ((x0 - ax + fx, z0 - az + fz), (x1 + ax + fx, z1 + az + fz)):
            for y in (8, 9):
                b.set(sx, y, sz, _trapdoor(facing))


def make_part() -> Build:
    b = Build("fisher_house")

    # ---- foundation and paving --------------------------------------------------
    b.fill(X0, -3, Z0, X1, FLOOR, ZG, FOUNDATION)
    b.fill(X0, -2, ZU, X1, 0, ZU, FOUNDATION)               # paved strip under the jetty
    b.fill(X0 + 2, FLOOR, Z0 + 2, X1 - 2, FLOOR, ZG - 2, "spruce_planks")

    # ---- ground floor: stone walls 2 thick ---------------------------------------
    for y in range(FLOOR + 1, GB):
        b.walls(X0, y, Z0, X1, y, ZG, STONE)
        b.walls(X0 + 1, y, Z0 + 1, X1 - 1, y, ZG - 1, STONE)
    # corner quoins in plain stone bricks, alternating mossy at the foot
    for (x, z) in ((X0, Z0), (X1, Z0), (X0, ZG), (X1, ZG)):
        for y in range(FLOOR + 1, GB):
            b.set(x, y, z, "mossy_stone_bricks" if y == FLOOR + 1 else "stone_bricks")

    # ground-floor windows, recessed 1 into the thick wall
    for xs in ((3, 4), (10, 11)):
        _win(b, [(x, ZG) for x in xs], 3, 2, (0, -1))      # south
        _win(b, [(x, Z0) for x in xs], 3, 2, (0, 1))       # north
    for z in (4, 8):
        _win(b, [(X0, z)], 3, 2, (1, 0))                    # west
    _win(b, [(X1, 4)], 3, 2, (-1, 0))                       # east
    _win(b, [(X1, 9)], 3, 2, (-1, 0))

    # door, south, middle; thick wall cleared behind it
    elements.door(b, DOOR_X, FLOOR + 1, ZG, "south", wood=FRAME, hinge="left")
    b.clear(DOOR_X, FLOOR + 1, ZG - 1, DOOR_X, FLOOR + 2, ZG - 1)
    for x in (DOOR_X - 1, DOOR_X + 1):
        elements.beam(b, (x, FLOOR + 1, ZG), (x, FLOOR + 3, ZG), "stripped_spruce")
    elements.beam(b, (DOOR_X - 1, FLOOR + 4, ZG), (DOOR_X + 1, FLOOR + 4, ZG), "spruce")
    b.set(DOOR_X, FLOOR, ZG, "stone_bricks")                                  # threshold
    b.set(DOOR_X, FLOOR, ZU, "stone_brick_stairs[facing=north,half=bottom,shape=straight]")

    # ---- upper floor -------------------------------------------------------------
    # floor beams ring + planks
    b.fill(X0, GB, Z0, X1, GB, ZU, "spruce_planks")
    for z in (Z0, ZU):
        elements.beam(b, (X0, GB, z), (X1, GB, z), FRAME)
    for x in (X0, X1):
        elements.beam(b, (x, GB, Z0 + 1), (x, GB, ZU - 1), FRAME)
    # jetty brackets: upside-down stairs under the overhanging beam
    for x in (1, 3, 5, 9, 11, 13):
        b.set(x, GB - 1, ZU, "spruce_stairs[facing=north,half=top,shape=straight]")
    b.set(DOOR_X, GB - 1, ZU, "lantern[hanging=true]")

    # plaster infill one block behind the frame
    b.walls(X0 + 1, GB + 1, Z0 + 1, X1 - 1, TB - 1, ZU - 1, PLASTER)
    # frame posts and top beam
    px = (1, 5, 9, 13)
    pz = (1, 5, 8, 12)
    for x in px:
        for z in (Z0, ZU):
            elements.beam(b, (x, GB + 1, z), (x, TB - 1, z), FRAME)
    for z in pz:
        for x in (X0, X1):
            elements.beam(b, (x, GB + 1, z), (x, TB - 1, z), FRAME)
    for z in (Z0, ZU):
        elements.beam(b, (X0, TB, z), (X1, TB, z), FRAME)
    for x in (X0, X1):
        elements.beam(b, (x, TB, Z0 + 1), (x, TB, ZU - 1), FRAME)
    # attic floor
    b.fill(X0 + 1, TB, Z0 + 1, X1 - 1, TB, ZU - 1, "spruce_planks")

    # diagonal braces in the outer bays of the south and north faces
    for z, f in ((ZU, "south"), (Z0, "north")):
        b.set(2, 10, z, f"spruce_stairs[facing=west,half=top,shape=straight]")
        b.set(12, 10, z, f"spruce_stairs[facing=east,half=top,shape=straight]")

    # upper windows
    _upper_window(b, [(3, ZU - 1)], (0, 1), flowers=True, seed=1)
    _upper_window(b, [(6, ZU - 1), (7, ZU - 1), (8, ZU - 1)], (0, 1), flowers=True, shutters=False, seed=2)
    _upper_window(b, [(11, ZU - 1)], (0, 1), flowers=True, seed=3)
    _upper_window(b, [(3, Z0 + 1)], (0, -1))
    _upper_window(b, [(7, Z0 + 1)], (0, -1), flowers=True, shutters=False, seed=4)
    _upper_window(b, [(11, Z0 + 1)], (0, -1))
    for z in (3, 10):
        _upper_window(b, [(X0 + 1, z)], (-1, 0))
    _upper_window(b, [(X1 - 1, 3)], (1, 0))
    _upper_window(b, [(X1 - 1, 10)], (1, 0))

    # ---- roof ----------------------------------------------------------------------
    roofs.gable(b, X0, Z0, X1, ZU, ROOF_Y, ROOF, ridge="x", overhang=1, gable_fill=WALL)
    # beams across the gable ends
    for x in (X0, X1):
        elements.beam(b, (x, ROOF_Y + 3, 4), (x, ROOF_Y + 3, 9), "stripped_spruce")

    # cross gable facing south: a two-layer wall rising from the jetty face (x 4..10),
    # then its own gable roof from y 14 up to the main ridge.
    cx0, cx1, cz0, cz1 = 4, 10, 9, ZU
    cy = ROOF_Y + 2
    # clear the main-roof cells that fall inside the cross gable volume
    for x in range(cx0, cx1 + 1):
        top = cy + min(x - (cx0 - 1), (cx1 + 1) - x)
        for k in range(0, 7):
            z = ZU + 1 - k
            if z >= cz0 and ROOF_Y + k < top:
                b.set(x, ROOF_Y + k, z, "air")
    # dormer walls: plaster front with frame posts, plaster cheeks back into the roof
    for y in (ROOF_Y, ROOF_Y + 1):
        for x in range(cx0, cx1 + 1):
            b.blocks[(x, y, ZU)] = PLASTER(x, y, ZU)
        for x in (cx0, cx1):
            for z in range(cz0 + 1, ZU):
                b.blocks[(x, y, z)] = PLASTER(x, y, z)
            b.set(x, y, ZU, "spruce_log[axis=y]")
    roofs.gable(b, cx0, cz0, cx1, cz1, cy, ROOF, ridge="z", overhang=1, gable_fill=WALL)
    elements.beam(b, (cx0, cy, ZU), (cx1, cy, ZU), FRAME)
    _win(b, [(6, ZU), (7, ZU), (8, ZU)], ROOF_Y, 2, (0, -1), depth=0)
    for x in (5, 9):
        b.set(x, ROOF_Y, ZU + 1, "air")
    b.set(7, cy + 2, ZU + 1, "blue_wall_banner[facing=south]")

    # ---- chimney, out of the roof near the east gable ---------------------------------------------
    stack = ((10, 6), (11, 6), (10, 7), (11, 7))
    for (x, z) in stack:
        b.fill(x, max(y for (a, y, c), _ in b if (a, c) == (x, z)), z, x, 20, z, BRICK)
    b.set(11, 20, 6, "campfire[facing=north,lit=true,signal_fire=true,waterlogged=false]")
    b.set(10, 20, 7, "campfire[facing=north,lit=true,signal_fire=true,waterlogged=false]")
    for (x, z) in (stack[0], stack[3]):                      # the two others smoke
        b.set(x, 21, z, "brick_wall")
    # the hearth on the ground floor, below
    b.set(11, 2, 6, "campfire[facing=west,lit=true,signal_fire=false,waterlogged=false]")

    # ---- porch details under the jetty ----------------------------------------------
    # bench west of the door
    b.set(3, FLOOR, ZU, "spruce_stairs[facing=north,half=bottom,shape=straight]")
    b.set(4, FLOOR, ZU, "spruce_stairs[facing=north,half=bottom,shape=straight]")
    b.set(2, FLOOR, ZU, "spruce_trapdoor[facing=west,half=bottom,open=true]")
    b.set(5, FLOOR, ZU, "spruce_trapdoor[facing=east,half=bottom,open=true]")
    # barrels and kelp east of the door
    b.set(10, FLOOR, ZU, "barrel[facing=up,open=false]")
    b.set(11, FLOOR, ZU, "barrel[facing=north,open=false]")
    b.set(11, FLOOR + 1, ZU, "barrel[facing=up,open=false]")
    b.set(12, FLOOR, ZU, "dried_kelp_block")

    # ---- a little interior -----------------------------------------------------------
    for y in range(FLOOR + 1, GB + 1):
        b.set(3, y, 3, "ladder[facing=south]")
    b.set(3, GB, 3, "ladder[facing=south]")
    b.fill(3, FLOOR + 1, 2, 3, GB, 2, "stone_bricks")               # a wall behind the ladder, no window
    b.set(9, FLOOR + 1, 4, "barrel[facing=up,open=false]")
    b.set(6, FLOOR + 1, 5, "spruce_fence")
    b.set(6, FLOOR + 2, 5, "spruce_pressure_plate")
    b.set(7, GB - 1, 6, "lantern[hanging=true]")
    b.set(7, TB - 1, 6, "lantern[hanging=true]")
    return b


if __name__ == "__main__":
    run(make_part, "fisher_house")
