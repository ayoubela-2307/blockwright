from _part import run

from mcbuild import Build, Material, elements, nature, roofs, shapes
from mcbuild.families import family

# Keep: 11x11 stone tower (x 3..13, z 3..13) on a plinth, 3 floors, steep deepslate hip
# roof, round corner turret (NE) with a cone roof, corner buttresses, raised door on the
# north face reached by a side stair running along the facade (foot at x=3, z=0..1).

X0, X1, Z0, Z1 = 3, 13, 3, 13          # outer wall footprint
CX = 8                                 # centre line (x and z)
TOP = 18                               # last wall layer
FLOORS = (3, 8, 13)                    # floor slabs (ground floor raised on the plinth)
TX, TZ = 12, 4                         # turret centre (engaged in the NE corner)


def palette():
    return {
        "wall": Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("andesite", 1)], seed=0,
                         gradient=(0, 4, [("mossy_stone_bricks", 2), ("mossy_cobblestone", 1)])),
        "foundation": Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=1),
        "trim": Material([("polished_andesite", 3), ("stone_bricks", 1)], seed=2),
        "cone": Material([("dark_oak_planks", 4), ("spruce_planks", 1)], seed=3),
        "roof": "deepslate_tile",
    }


def steep_hip(b, x0, z0, x1, z1, y, fam_name, overhang=1):
    """Hip roof at 2:1 pitch: each ring is a full block topped by a stair."""
    fam = family(fam_name)
    xa0, xb0, za0, zb0 = x0 - overhang, x1 + overhang, z0 - overhang, z1 + overhang
    k = 0
    while True:
        xa, xb, za, zb = xa0 + k, xb0 - k, za0 + k, zb0 - k
        if xa > xb or za > zb:
            break
        ys = y + 2 * k                     # stair layer of this ring
        if xb - xa <= 1 or zb - za <= 1:   # ridge / apex
            for x in range(xa, xb + 1):
                for z in range(za, zb + 1):
                    b.set(x, ys - 1, z, fam.block)
                    b.set(x, ys, z, fam.slab + "[type=bottom]")
            return ys
        for x in range(xa, xb + 1):
            for z in range(za, zb + 1):
                if xa < x < xb and za < z < zb:
                    continue
                side = "south" if z == za else "north" if z == zb else "east" if x == xa else "west"
                if k > 0:
                    b.set(x, ys - 1, z, fam.block)
                b.set(x, ys, z, f"{fam.stairs}[facing={side},half=bottom,shape=straight]")
        k += 1
    return y


def arched_window(b, x, y, z, facing, width=3, glass_h=3):
    """Tall window with a stepped arch top (upside-down stairs) and a keystone."""
    elements.window(b, x, y, z, facing, width=width, height=glass_h + 1, sill="stone_brick")
    ax, az = (1, 0) if facing in ("north", "south") else (0, 1)
    lo, hi = ("west", "east") if ax else ("north", "south")
    start = -((width - 1) // 2)
    left = (x + ax * start, z + az * start)
    right = (x + ax * (start + width - 1), z + az * (start + width - 1))
    ytop = y + glass_h
    b.set(left[0], ytop, left[1], f"stone_brick_stairs[facing={lo},half=top,shape=straight]")
    b.set(right[0], ytop, right[1], f"stone_brick_stairs[facing={hi},half=top,shape=straight]")
    mid = (x + ax * (start + width // 2), z + az * (start + width // 2))
    b.set(mid[0], ytop + 1, mid[1], "chiseled_stone_bricks")


def buttress(b, cx, cz, sx, sz, p, skip_z2=False):
    """Stepped buttresses on both faces of a corner; (sx, sz) point outward."""
    toward_x = "east" if sx < 0 else "west"
    toward_z = "south" if sz < 0 else "north"
    for d, ytop in ((1, 12), (2, 6)):
        b.fill(cx + sx * d, -3, cz, cx + sx * d, 1, cz, p["foundation"])
        b.fill(cx + sx * d, 2, cz, cx + sx * d, ytop, cz, p["wall"])
        b.set(cx + sx * d, ytop + 1, cz, f"stone_brick_stairs[facing={toward_x},half=bottom,shape=straight]")
        if skip_z2 and d == 2:
            continue
        b.fill(cx, -3, cz + sz * d, cx, 1, cz + sz * d, p["foundation"])
        b.fill(cx, 2, cz + sz * d, cx, ytop, cz + sz * d, p["wall"])
        b.set(cx, ytop + 1, cz + sz * d, f"stone_brick_stairs[facing={toward_z},half=bottom,shape=straight]")


def make_part() -> Build:
    p = palette()
    b = Build("keep")

    # ground layer of the footprint (plain grass, dirt below) and the sunk plinth
    b.fill(0, -3, 0, 16, -1, 16, "dirt")
    b.fill(0, 0, 0, 16, 0, 16, "grass_block")
    b.fill(X0 - 1, -3, Z0 - 1, X1 + 1, 1, Z1 + 1, p["foundation"])
    elements.trim(b, X0, Z0, X1, Z1, 2, "stone_brick")          # chamfered plinth cap

    # body: walls 2 thick
    b.walls(X0, 2, Z0, X1, TOP, Z1, p["wall"])
    b.walls(X0 + 1, 2, Z0 + 1, X1 - 1, TOP, Z1 - 1, p["wall"])
    b.fill(X0 + 2, 2, Z0 + 2, X1 - 2, 2, Z1 - 2, p["foundation"])
    for fy in FLOORS:
        b.fill(X0 + 2, fy, Z0 + 2, X1 - 2, fy, Z1 - 2, "spruce_planks")
    # dark oak beams under the upper floors
    for fy in FLOORS[1:]:
        for x in (X0 + 3, CX, X1 - 3):
            elements.beam(b, (x, fy - 1, Z0 + 2), (x, fy - 1, Z1 - 2), "dark_oak")

    # string courses between storeys and the cornice under the roof
    for y in (FLOORS[1], FLOORS[2]):
        elements.trim(b, X0, Z0, X1, Z1, y, "stone_brick")
    elements.trim(b, X0, Z0, X1, Z1, TOP, p["trim"])

    # openings: arrow slits on the ground floor, tall arched windows above
    faces = (("north", lambda t: (t, Z0)), ("south", lambda t: (t, Z1)),
             ("west", lambda t: (X0, t)), ("east", lambda t: (X1, t)))
    for facing, at in faces:
        for fy in FLOORS[1:]:
            x, z = at(CX)
            arched_window(b, x, fy + 1, z, facing)
            if fy == FLOORS[1]:                                # side slits, 2nd floor only
                for t in (X0 + 2, X1 - 2):
                    if facing in ("north", "east") and t == X1 - 2:
                        continue                               # turret side
                    x, z = at(t)
                    elements.window(b, x, fy + 2, z, facing, height=2, glass="air")
        for t in (X0 + 2, CX, X1 - 2):
            if facing == "north" and t == CX:
                continue                                       # door
            if facing in ("north", "east") and t == X1 - 2:
                continue
            x, z = at(t)
            elements.window(b, x, FLOORS[0] + 2, z, facing, height=2, glass="air")

    # buttresses (the NE corner carries the turret)
    buttress(b, X0, Z0, -1, -1, p, skip_z2=True)       # keep the stair foot free
    buttress(b, X0, Z1, -1, 1, p)
    buttress(b, X1, Z1, 1, 1, p)

    # roof
    apex = steep_hip(b, X0, Z0, X1, Z1, TOP + 1, p["roof"])
    b.set(CX, apex + 1, CX, "lightning_rod")                    # finial
    for lx, lz in ((X0 - 1, Z0 - 1), (X0 - 1, Z1 + 1), (X1 + 1, Z1 + 1)):
        b.set(lx, TOP - 1, lz, "lantern[hanging=true]")

    # corner turret: solid shaft, hollow inside above the floor, corbelled band, cone
    shapes.cylinder(b, TX, TZ, -3, 1, 3, p["foundation"])
    shapes.cylinder(b, TX, TZ, 2, 25, 2, p["wall"])
    shapes.cylinder(b, TX, TZ, FLOORS[0] + 1, 24, 1, "air")
    shapes.cylinder(b, TX, TZ, 25, 25, 3, p["trim"], hollow=True)
    for dx, dz, f in ((3, 0, "west"), (-3, 0, "east"), (0, 3, "north"), (0, -3, "south")):
        b.set(TX + dx, 24, TZ + dz, f"stone_brick_stairs[facing={f},half=top,shape=straight]")
    roofs.cone_roof(b, TX, TZ, 26, 2, p["cone"], overhang=1, rise=3, tip="lightning_rod")
    for y, (dx, dz, facing) in ((12, (0, -2, "north")), (17, (2, 0, "east")), (21, (0, -2, "north")),
                                (21, (2, 0, "east"))):
        elements.window(b, TX + dx, y, TZ + dz, facing, height=2, glass="air")
    b.set(TX, 23, TZ - 3, "red_wall_banner[facing=north]")

    # raised entrance: landing x 7..9 z 0..2, stair down to the west along the facade
    stone = family("stone_brick")
    b.fill(7, -1, 0, 9, 3, 2, p["foundation"])
    b.fill(7, 3, 0, 9, 3, 2, p["trim"])
    for i, x in enumerate((6, 5, 4)):
        top = 3 - i
        if top > 1:
            b.fill(x, -1, 0, x, top - 1, 1, p["foundation"])
        b.fill(x, 0, 0, x, 0, 1, p["foundation"])
        for z in (0, 1):
            b.set(x, top, z, f"{stone.stairs}[facing=east,half=bottom,shape=straight]")
    b.fill(9, 4, 0, 9, 4, 1, "stone_brick_wall")                       # parapet
    b.set(8, 4, 0, "stone_brick_wall")
    b.set(9, 5, 0, "lantern[hanging=false]")
    # door and its portal
    b.fill(CX, 4, Z0 + 1, CX, 5, Z0 + 1, "air")
    elements.door(b, CX, 4, Z0, "north", wood="dark_oak")
    for x in (CX - 1, CX + 1):
        b.fill(x, 4, Z0 - 1, x, 5, Z0 - 1, p["trim"])
    b.set(CX - 1, 6, Z0 - 1, "stone_brick_stairs[facing=west,half=top,shape=straight]")
    b.set(CX + 1, 6, Z0 - 1, "stone_brick_stairs[facing=east,half=top,shape=straight]")
    b.set(CX, 6, Z0 - 1, "chiseled_stone_bricks")
    b.set(CX, 6, Z0, "chiseled_stone_bricks")
    b.set(CX - 1, 3, Z0 - 1, p["trim"](CX - 1, 3, Z0 - 1))

    # banners and lanterns on the faces
    for x in (X0 + 2,):
        b.set(x, 12, Z0 - 1, "red_wall_banner[facing=north]")
        b.set(x, 17, Z0 - 1, "red_wall_banner[facing=north]")
    for x in (X0 + 2, X1 - 2):
        b.set(x, 12, Z1 + 1, "red_wall_banner[facing=south]")
    for z in (Z0 + 2, Z1 - 2):
        b.set(X0 - 1, 12, z, "red_wall_banner[facing=west]")
    b.set(X1 + 1, 12, Z1 - 2, "red_wall_banner[facing=east]")
    b.set(CX + 2, 7, Z0 - 1, "lantern[hanging=true]")

    # a little life at the foot of the walls
    nature.bush(b, 15, 1, 9, size=1, seed=5)
    nature.bush(b, 1, 1, 9, size=1, seed=6)
    nature.rock(b, 11, 0, 15, 1.0, seed=7)
    # keep the 1-block margin plain (y > 0 only; the stair may use the north margin)
    for (x, y, z) in list(b.blocks):
        if y > 0 and (x in (0, 16) or z == 16 or (z == 0 and not 3 <= x <= 9)):
            del b.blocks[(x, y, z)]
    return b


if __name__ == "__main__":
    run(make_part, "keep")
