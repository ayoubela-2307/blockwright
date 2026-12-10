from _part import run

from mcbuild import Build, Material, elements
from mcbuild.families import family

# Gatehouse in the middle of the castle's north wall.
# Local axes: outside / path to the NORTH (-z), courtyard to the SOUTH (+z).
# Passage x 5..7, open z 0..9, floor y 0. Curtain wall joins at x 0 / x 12, z 4..5,
# wall-walk floor y 9 (doorways into the gate hall at y 10..11).


def make_part() -> Build:
    wall = Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("andesite", 1)], seed=0,
                    gradient=(0, 4, [("mossy_stone_bricks", 2), ("mossy_cobblestone", 1)]))
    foundation = Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=1)
    trim = Material([("polished_andesite", 3), ("stone_bricks", 1)], seed=2)
    paving = Material([("cobblestone", 3), ("gravel", 1), ("stone_bricks", 1)], seed=5)
    sb = family("stone_brick")
    dk = family("dark_oak")

    b = Build("gatehouse")
    TOWERS = ((0, 4), (8, 12))                 # x ranges of the two flanking towers
    TZ0, TZ1 = 1, 8                            # tower depth (z)
    TOP = 16                                   # tower roof floor; battlements at 17
    CTOP = 14                                  # roof over the passage; battlements at 15

    # --- foundations (sunk to y -3) -------------------------------------------------
    b.fill(0, -3, 0, 12, -1, 9, foundation)
    for x0, x1 in TOWERS:
        b.fill(x0, 0, 0, x1, 0, 9, foundation)

    # --- tower bodies ---------------------------------------------------------------
    for x0, x1 in TOWERS:
        b.fill(x0, 1, TZ0, x1, TOP, TZ1, wall)
        b.clear(x0 + 1, 1, TZ0 + 1, x1 - 1, 8, TZ1 - 1)          # ground-floor guardroom
        b.fill(x0 + 1, 9, TZ0 + 1, x1 - 1, 9, TZ1 - 1, dk.planks)
        # quoins: trim on alternate courses at the four corners
        for y in range(1, TOP + 1):
            if y % 2:
                for cx in (x0, x1):
                    for cz in (TZ0, TZ1):
                        b.set(cx, y, cz, trim)
        # string course at the wall-walk level
        b.fill(x0, 9, TZ0, x1, 9, TZ0, trim)
        b.fill(x0, 9, TZ1, x1, 9, TZ1, trim)
        b.fill(x0, 9, TZ0, x0, 9, TZ1, trim)
        b.fill(x1, 9, TZ0, x1, 9, TZ1, trim)
        # battered plinth: stairs leaning on the north and south faces
        for x in range(x0, x1 + 1):
            b.set(x, 1, 0, f"{sb.stairs}[facing=south,half=bottom,shape=straight]")
            b.set(x, 1, 9, f"{sb.stairs}[facing=north,half=bottom,shape=straight]")
        # machicolation: corbels, overhanging parapet, battlements
        for x in range(x0, x1 + 1):
            b.set(x, TOP - 1, 0, f"{sb.stairs}[facing=south,half=top,shape=straight]")
            b.set(x, TOP - 1, 9, f"{sb.stairs}[facing=north,half=top,shape=straight]")
        b.fill(x0, TOP, 0, x1, TOP, 0, trim)
        b.fill(x0, TOP, 9, x1, TOP, 9, trim)
        elements.battlements(b, x0, 0, x1, 9, TOP + 1, wall)

    # --- block over the passage + gate hall ----------------------------------------
    b.fill(5, 5, 3, 7, CTOP, 6, wall)                 # recessed 2 behind the tower fronts
    b.clear(5, 1, 0, 7, 4, 9)                  # passage, open end to end
    b.clear(6, 5, 0, 6, 5, 9)                  # arched crown of the vault
    b.fill(5, 0, 0, 7, 0, 9, paving)
    b.fill(5, 0, 0, 7, 0, 1, dk.planks)        # lowered drawbridge deck at the outer end
    for x0, x1 in TOWERS:                      # upper tower rooms
        b.clear(x0 + 1, 10, TZ0 + 1, x1 - 1, 13, TZ1 - 1)
    b.clear(4, 10, 4, 8, 13, 5)                # hall above the gate joining both towers
    b.fill(4, 9, 4, 8, 9, 5, dk.planks)
    # doorways from the curtain wall-walk (floor y 9) into the hall
    b.clear(0, 10, 4, 0, 11, 5)
    b.clear(12, 10, 4, 12, 11, 5)
    # roof of the centre block: battlements front and back between the towers
    b.fill(5, CTOP, 3, 7, CTOP, 6, trim)
    for z in (3, 6):
        b.set(5, CTOP + 1, z, wall)
        b.set(7, CTOP + 1, z, wall)
    # string course on the recessed centre faces
    b.fill(5, 9, 3, 7, 9, 3, trim)
    b.fill(5, 9, 6, 7, 9, 6, trim)

    # --- arches: proud voussoir ring at both ends ------------------------------------
    for z in (2, 7):
        b.set(5, 5, z, f"{sb.stairs}[facing=east,half=top,shape=straight]")
        b.set(7, 5, z, f"{sb.stairs}[facing=west,half=top,shape=straight]")
        b.fill(5, 6, z, 7, 6, z, trim)
        b.set(6, 6, z, "chiseled_stone_bricks")
        b.set(6, 7, z, f"{sb.slab}[type=bottom]")
    # portcullis (iron bars) half raised, just behind the outer arch
    for x in range(5, 8):
        b.set(x, 4, 3, "iron_bars")
        b.set(x, 3, 3, "iron_bars")
    b.set(6, 5, 3, "iron_bars")
    # inner gate leaves, open against the passage walls
    for z in (6, 7):
        for y in range(1, 5):
            b.set(5, y, z, f"{dk.trapdoor}[facing=east,half=bottom,open=true]")
            b.set(7, y, z, f"{dk.trapdoor}[facing=west,half=bottom,open=true]")

    # --- doors from the passage into the guardrooms --------------------------------
    elements.door(b, 4, 1, 4, "east", wood="dark_oak")
    elements.door(b, 8, 1, 4, "west", wood="dark_oak", hinge="right")

    # --- arrow slits -----------------------------------------------------------------
    for x in (5, 7):                                           # gate hall, north
        elements.window(b, x, 11, 3, "north", height=2, glass="air")
    elements.window(b, 6, 11, 6, "south", height=2, glass="glass_pane", sill="stone_brick")
    for x0, x1 in TOWERS:
        cx = (x0 + x1) // 2
        elements.window(b, cx, 4, TZ0, "north", height=2, glass="air")
        elements.window(b, cx, 11, TZ0, "north", height=2, glass="air")
        elements.window(b, cx, 11, TZ1, "south", width=1, height=2, glass="glass_pane", sill="stone_brick")
        elements.window(b, x0 + 1 if x0 == 0 else x1 - 1, 4, TZ1, "south", height=2, glass="air")
    elements.window(b, 0, 12, 2, "west", height=2, glass="air")
    elements.window(b, 12, 12, 2, "east", height=2, glass="air")
    elements.window(b, 0, 4, 7, "west", height=2, glass="air")
    elements.window(b, 12, 4, 7, "east", height=2, glass="air")

    # --- banners and lanterns ---------------------------------------------------------
    for x in (2, 10):
        b.set(x, 8, 0, "red_wall_banner[facing=north]")
        b.set(x, 8, 9, "red_wall_banner[facing=south]")
    for x in (4, 8):                                           # gate lamps on dark oak posts
        b.set(x, 1, 0, dk.log + "[axis=y]")
        b.set(x, 2, 0, dk.fence)
        b.set(x, 3, 0, "lantern[hanging=false]")
        b.set(x, 1, 9, dk.log + "[axis=y]")
        b.set(x, 2, 9, dk.fence)
        b.set(x, 3, 9, "lantern[hanging=false]")
    b.set(6, 5, 4, "lantern[hanging=true]")                    # under the vault
    for x in (2, 10):                                          # tower-top flag poles
        b.set(x, TOP + 1, 4, dk.fence)
        b.set(x, TOP + 2, 4, "red_banner[rotation=0]")
    # hall furnishing
    b.set(2, 10, 3, "barrel[facing=up]")
    b.set(10, 10, 6, "barrel[facing=up]")
    b.set(6, 13, 4, "lantern[hanging=true]")
    return b


if __name__ == "__main__":
    run(make_part, "gatehouse")
