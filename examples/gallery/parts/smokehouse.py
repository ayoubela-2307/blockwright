from _part import run

from mcbuild import Build, Material, elements, roofs
from mcbuild.families import family

# Hut walls x 2..8, z 2..6 (7 x 5); roof overhang reaches x 1..9, z 1..7.
# Chimney x 9..10, z 3..5 on the east gable. Yard (rack, barrels, logs) z 7..9.
X0, X1, Z0, Z1 = 2, 8, 2, 6
DOOR_X = 5
BEAM_Y = 5
ROOF_Y = 6


def make_part() -> Build:
    foundation = Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=1)
    wall = Material([("spruce_planks", 4), ("stripped_spruce_wood[axis=y]", 1)], scale=2.0, seed=2)
    roof_fam = family("dark_oak")
    spruce = family("spruce")

    b = Build("smokehouse")

    # --- foundation, floor, stone base course (y -3..2) ---
    b.fill(X0, -3, Z0, X1, 1, Z1, foundation)
    b.walls(X0, 2, Z0, X1, 2, Z1, foundation)

    # --- timber upper walls (y 3..4): posts on the ring, infill bays set back 1 ---
    posts_x = (2, 4, 6, 8)
    for x in posts_x:
        for z in (Z0, Z1):
            elements.beam(b, (x, 3, z), (x, 4, z), "spruce")
    for z in (Z0, 4, Z1):
        for x in (X0, X1):
            elements.beam(b, (x, 3, z), (x, 4, z), "spruce")
    # south (front): side bays recessed, door bay flush
    for x in (3, 7):
        b.fill(x, 3, Z1 - 1, x, 4, Z1 - 1, wall)
    b.fill(DOOR_X, 3, Z1, DOOR_X, 4, Z1, wall)
    # north (back): infill flush between the posts
    for x in (3, 5, 7):
        b.fill(x, 3, Z0, x, 4, Z0, wall)
    # west gable wall: bays recessed
    for z in (3, 5):
        b.fill(X0 + 1, 3, z, X0 + 1, 4, z, wall)
    # east wall (behind the chimney): flush
    b.fill(X1, 3, 3, X1, 4, 5, wall)

    # beams at the eaves
    for z in (Z0, Z1):
        elements.beam(b, (X0, BEAM_Y, z), (X1, BEAM_Y, z), "spruce")
    for x in (X0, X1):
        elements.beam(b, (x, BEAM_Y, Z0 + 1), (x, BEAM_Y, Z1 - 1), "spruce")

    # --- openings ---
    elements.door(b, DOOR_X, 2, Z1, "south", wood="spruce")
    b.set(DOOR_X, 1, Z1 + 1, "cobblestone_stairs[facing=north,half=bottom,shape=straight]")
    for x in (3, 7):
        elements.window(b, x, 4, Z1 - 1, "south", height=1, sill="spruce")
    for x in (3, 7):
        elements.window(b, x, 3, Z0, "north", height=1, sill="spruce", shutters="spruce")
    # smoking vents in the west bays: open trapdoor louvres
    for z in (3, 5):
        b.set(X0 + 1, 4, z, "spruce_trapdoor[facing=west,half=top,open=false]")

    # --- roof: dark oak gable along x, smoke vent on the ridge ---
    roofs.gable(b, X0, Z0, X1, Z1, ROOF_Y, "dark_oak", ridge="x", overhang=1, gable_fill=wall)
    for x in (X0, X1):
        elements.beam(b, (x, ROOF_Y, Z0), (x, ROOF_Y, Z1), "spruce")
    ridge_y = ROOF_Y + 3
    b.set(4, ridge_y, 4, "spruce_fence")
    b.set(6, ridge_y, 4, "spruce_fence")
    b.set(5, ridge_y, 4, "air")
    b.set(5, ridge_y - 1, 4, "campfire[facing=north,lit=false,signal_fire=false,waterlogged=false]")
    for x in (4, 5, 6):
        b.set(x, ridge_y + 1, 3, f"{roof_fam.stairs}[facing=south,half=bottom,shape=straight]")
        b.set(x, ridge_y + 1, 5, f"{roof_fam.stairs}[facing=north,half=bottom,shape=straight]")
        b.set(x, ridge_y + 1, 4, f"{roof_fam.slab}[type=bottom]")

    # --- big stone smoke chimney on the east gable ---
    b.fill(9, -3, 3, 10, 10, 5, foundation)
    b.fill(9, 11, 3, 10, 11, 5, "stone_bricks")
    b.set(9, 11, 4, "campfire[facing=north,lit=true,signal_fire=true,waterlogged=false]")
    b.set(9, 10, 4, "hay_block")
    for x in (9, 10):
        for z in (3, 5):
            b.set(x, 12, z, "cobblestone_wall")
    # stone band where the chimney clears the roof
    b.walls(9, 7, 3, 10, 7, 5, "stone_bricks")
    # hearth: opening from the hut into the chimney, smoking fire inside
    b.fill(X1, 2, 4, X1, 3, 4, "air")
    b.set(9, 2, 4, "campfire[facing=west,lit=true,signal_fire=false,waterlogged=false]")
    b.set(9, 3, 4, "air")

    # --- details on the hut ---
    b.set(DOOR_X + 1, BEAM_Y, Z1 + 1, "lantern[hanging=true]")
    b.set(X0 - 1, 4, 4, "blue_wall_banner[facing=west]")
    b.set(4, 3, Z1 + 1, "blue_wall_banner[facing=south]")
    # inside: kelp drying on the floor racks
    b.set(3, 2, 3, "dried_kelp_block")
    b.set(3, 2, 5, "barrel[facing=up,open=false]")

    # --- drying rack in front (west of the door) ---
    for x in (1, 4):
        b.fill(x, 1, 8, x, 3, 8, "spruce_fence")
    b.fill(2, 3, 8, 3, 3, 8, "spruce_fence")
    for x in (2, 3):
        b.set(x, 2, 8, "dried_kelp_block")
    b.set(1, 4, 8, "spruce_slab[type=bottom]")
    b.set(4, 4, 8, "spruce_slab[type=bottom]")
    b.set(1, 1, 9, "hay_block")
    b.set(2, 1, 9, "dried_kelp_block")

    # --- barrels (east of the door) ---
    for x, y, z in ((7, 1, 8), (8, 1, 8), (7, 1, 9), (7, 2, 8)):
        b.set(x, y, z, "barrel[facing=up,open=false]")

    # --- chopping block and log pile by the chimney ---
    b.fill(10, 1, 6, 10, 1, 8, "spruce_log[axis=z]")
    b.fill(10, 2, 6, 10, 2, 7, "spruce_log[axis=z]")
    b.set(9, 1, 8, "stripped_spruce_log[axis=y]")
    b.set(9, 1, 9, "spruce_log[axis=x]")
    b.set(9, 2, 8, f"{spruce.pressure_plate}")
    return b


if __name__ == "__main__":
    run(make_part, "smokehouse")
