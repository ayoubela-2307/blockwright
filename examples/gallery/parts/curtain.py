from _part import run

from mcbuild import Build, Material, elements, roofs, shapes

DIR = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}

# Layout (local coordinates)
LO, HI = 5, 45                  # outer faces of the ring
WALK_Y = 9                      # wall walk floor
CREN_Y = 10                     # battlements
GATE = (19, 31)                 # north wall opening, inclusive
TOWER_R = 4
TOWER_TOP = 14
TOWERS = [(5.5, 5.5, -1, -1), (44.5, 5.5, 1, -1), (5.5, 44.5, -1, 1), (44.5, 44.5, 1, 1)]


def palette():
    return {
        "wall": Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("andesite", 1)], seed=0,
                         gradient=(0, 4, [("mossy_stone_bricks", 2), ("mossy_cobblestone", 1)])),
        "foundation": Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=1),
        "trim": Material([("polished_andesite", 3), ("stone_bricks", 1)], seed=2),
        "cone": Material([("dark_oak_planks", 4), ("spruce_planks", 1)], seed=3),
        "walk": Material([("spruce_planks", 3), ("stone_bricks", 1), ("cobblestone", 1)], seed=4),
    }


def _sides():
    """Each wall as (x0, z0, x1, z1, outward (dx, dz), along-axis)."""
    return [
        (LO, LO, HI, LO + 1, (0, -1), "x"),          # north
        (LO, HI - 1, HI, HI, (0, 1), "x"),           # south
        (LO, LO, LO + 1, HI, (-1, 0), "z"),          # west
        (HI - 1, LO, HI, HI, (1, 0), "z"),           # east
    ]


def _outer_cell(side, t):
    """Outer wall cell at position t along the side."""
    x0, z0, x1, z1, (dx, dz), ax = side
    if ax == "x":
        return t, (z0 if dz < 0 else z1)
    return (x0 if dx < 0 else x1), t


def make_part() -> Build:
    p = palette()
    b = Build("curtain")

    # ---- curtain walls -------------------------------------------------
    for side in _sides():
        x0, z0, x1, z1, (dx, dz), ax = side
        # foundation and plinth: one block wider on the outside
        fx0, fz0 = min(x0, x0 + dx), min(z0, z0 + dz)
        fx1, fz1 = max(x1, x1 + dx), max(z1, z1 + dz)
        b.fill(fx0, -3, fz0, fx1, 0, fz1, p["foundation"])
        b.fill(fx0, 1, fz0, fx1, 2, fz1, p["foundation"])
        b.fill(x0, 1, z0, x1, WALK_Y - 1, z1, p["wall"])
        b.fill(x0, WALK_Y, z0, x1, WALK_Y, z1, p["walk"])
        # batter: stair course on top of the plinth, sloping up to the wall
        face = DIR[(-dx, -dz)]
        rng = range(x0, x1 + 1) if ax == "x" else range(z0, z1 + 1)
        for t in rng:
            ox, oz = _outer_cell(side, t)
            b.set(ox + dx, 3, oz + dz, f"stone_brick_stairs[facing={face},half=bottom,shape=straight]")
            # string course of trim stone at y = 7 on the outer face
            b.set(ox, 7, oz, p["trim"](ox, 7, oz))

    # corbel course under the battlements
    elements.trim(b, LO, LO, HI, HI, 8, "stone_brick", outward=1)
    # battlements on the outer edge
    elements.battlements(b, LO, LO, HI, HI, CREN_Y, p["wall"])

    # ---- buttresses and arrow slits on the outer faces -----------------
    for side in _sides():
        x0, z0, x1, z1, (dx, dz), ax = side
        north = (dx, dz) == (0, -1)
        face = DIR[(-dx, -dz)]
        for pair in ((12, 13), (20, 21), (29, 30), (37, 38)):
            if north and pair[0] <= GATE[1] and pair[1] >= GATE[0]:
                continue
            for t in pair:
                ox, oz = _outer_cell(side, t)
                c1 = (ox + dx, oz + dz)            # on the plinth line
                c2 = (ox + 2 * dx, oz + 2 * dz)    # outer step
                b.fill(c2[0], -3, c2[1], c2[0], 0, c2[1], p["foundation"])
                for y in range(1, 7):
                    b.set(c1[0], y, c1[1], p["wall"](c1[0], y, c1[1]))
                for y in range(1, 4):
                    b.set(c2[0], y, c2[1], p["wall"](c2[0], y, c2[1]))
                b.set(c1[0], 7, c1[1], f"stone_brick_stairs[facing={face},half=bottom,shape=straight]")
                b.set(c2[0], 4, c2[1], f"stone_brick_stairs[facing={face},half=bottom,shape=straight]")
        slits = (17, 33) if north else (17, 25, 33)
        for t in slits:
            ox, oz = _outer_cell(side, t)
            for y in (5, 6):
                b.set(ox, y, oz, "air")
                b.set(ox - dx, y, oz - dz, "air")
            b.set(ox, 4, oz, p["trim"](ox, 4, oz))
            b.set(ox, 7, oz, "chiseled_stone_bricks")
        if not north:                              # red banner in the middle of the long walls
            ox, oz = _outer_cell(side, 25)
            b.set(ox + dx, 7, oz + dz, f"red_wall_banner[facing={DIR[(dx, dz)]}]")

    # ---- gate gap (gatehouse goes here) ---------------------------------
    b.clear(GATE[0], -3, LO - 3, GATE[1], 26, LO + 1)
    for x in (GATE[0] - 1, GATE[1] + 1):           # clean merlons at the wall ends
        b.set(x, CREN_Y, LO, p["wall"](x, CREN_Y, LO))
        for y in range(3, WALK_Y):                 # dressed quoins on the clean wall ends
            for z in (LO, LO + 1):
                if (y + z) % 2 == 0:
                    b.set(x, y, z, p["trim"](x, y, z))

    # ---- corner towers ---------------------------------------------------
    R = TOWER_R
    for cx, cz, sx, sz in TOWERS:
        def at(a, c, cx=cx, cz=cz, sx=sx, sz=sz):
            # half-integer offsets: a outward along x, c outward along z
            return int(round(cx + sx * a)), int(round(cz + sz * c))

        ox, oz = DIR[(sx, 0)], DIR[(0, sz)]
        ix, iz = DIR[(-sx, 0)], DIR[(0, -sz)]
        shapes.cylinder(b, cx, cz, -3, 2, R + 1, p["foundation"])                 # plinth
        shapes.cylinder(b, cx, cz, 3, 26, R, "air")
        shapes.cylinder(b, cx, cz, 3, TOWER_TOP, R, p["wall"], hollow=True)
        shapes.cylinder(b, cx, cz, 2, 2, R - 1, "spruce_planks")                  # ground floor
        shapes.cylinder(b, cx, cz, WALK_Y, WALK_Y, R - 1, "spruce_planks")        # walk-level floor
        # corbelled band: upside-down stairs, then two courses of trim
        band = set()
        for x in range(int(cx) - 6, int(cx) + 7):
            for z in range(int(cz) - 6, int(cz) + 7):
                d2 = (x - cx) ** 2 + (z - cz) ** 2
                if (R + 0.5) ** 2 < d2 <= (R + 1.5) ** 2:   # same rule as shapes._disc
                    band.add((x, z))
        for x, z in band:
            ddx, ddz = x - cx, z - cz
            if abs(ddx) >= abs(ddz):
                f = "west" if ddx > 0 else "east"
            else:
                f = "north" if ddz > 0 else "south"
            b.set(x, TOWER_TOP - 2, z, f"stone_brick_stairs[facing={f},half=top,shape=straight]")
            for y in (TOWER_TOP - 1, TOWER_TOP):
                b.set(x, y, z, p["trim"](x, y, z))
        roofs.cone_roof(b, cx, cz, TOWER_TOP + 1, R + 1, p["cone"], overhang=1, rise=2, tip="lightning_rod")

        # ladder from the ground floor to the walk-level floor (against the outer x wall)
        lx, lz = at(2.5, 0.5)
        for y in range(3, WALK_Y + 1):
            b.set(lx, y, lz, f"ladder[facing={ix}]")
        # arrow slits on the outer faces
        for (a, c), facing in (((3.5, -0.5), ox), ((-0.5, 3.5), oz), ((0.5, 3.5), oz)):
            x, z = at(a, c)
            for y0 in (5, 11):
                if (a, c) == (0.5, 3.5) and y0 == 5:
                    continue
                if (a, c) == (-0.5, 3.5) and y0 == 11:
                    continue
                b.set(x, y0, z, "air")
                b.set(x, y0 + 1, z, "air")
        # red banner on the outer diagonal, under the band
        x, z = at(4.5, 2.5)
        b.set(x, TOWER_TOP - 3, z, f"red_wall_banner[facing={ox}]")
        # doors from the wall walk (inner walk cell, both walls)
        for (a, c), facing in (((-3.5, -0.5), ix), ((-0.5, -3.5), iz)):
            x, z = at(a, c)
            elements.door(b, x, WALK_Y + 1, z, facing, wood="dark_oak")
            # lantern on the merlon beside the door
            if facing == ix:
                mx, mz = at(-4.5, 0.5)
            else:
                mx, mz = at(0.5, -4.5)
            b.set(mx, CREN_Y, mz, p["wall"](mx, CREN_Y, mz))
            b.set(mx, CREN_Y + 1, mz, "lantern[hanging=false]")
    return b


if __name__ == "__main__":
    run(make_part, "curtain")
