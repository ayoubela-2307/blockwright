"""Request (precise): "A Parisian corner building with a cafe on the ground floor." Built by a Claude that only
had the skill, without a recipe for it. Choices: seven levels of pale stone around a rotunda with a dome, running
balconies on the 2nd and 5th floors, a slate and zinc mansard, clay-pot chimneys, the red awnings and the
terrace of the cafe, and what others forget: the courtyard, the party walls and their painted advertisement."""
import math

from _common import run
from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, props, shapes
from mcbuild.noise import hash01


def make_paris_corner():
    b = Build("paris_corner")
    N4 = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
    OPP = {"north": "south", "south": "north", "east": "west", "west": "east"}
    N8 = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
    XE, ZS = 31, 26                       # east party wall, south facade
    CX, CZ = 6, 20                        # centre of the corner rotunda
    FL = [0, 7, 12, 17, 22, 27]           # floor levels (0 = street)
    Q, QS, QL = "smooth_quartz", "quartz_stairs", "quartz_slab"


    def r2(x, z): return (x - CX) ** 2 + (z - CZ) ** 2
    def st(block, facing, half="bottom"): return f"{block}[facing={facing},half={half},shape=straight]"


    # --- plan -----------------------------------------------------------------------------------
    F = set()
    for x in range(-1, XE + 1):
        for z in range(0, ZS + 2):
            wing = (0 <= x <= 10 and z <= ZS) or (z >= 16 and 0 <= x and z <= ZS)
            if x < CX and z > CZ:
                wing = False
            if wing or (r2(x, z) <= 56.25 and (x <= 10 or z >= 16)):
                F.add((x, z))


    def court(c): return 11 <= c[0] <= XE and c[1] <= 15
    def street(c): return c not in F and not court(c) and c[0] <= XE and c[1] >= 0


    def grow(cells, taken):
        return {(x + i, z + j) for x, z in cells for i, j in N8} - taken


    OUT1 = {c for c in grow(F, F) if street(c)}
    OUT2 = {c for c in grow(OUT1, F | OUT1) if street(c)}
    R1 = {c for c in F if any((c[0] + i, c[1] + j) in OUT1 for i, j in N4.values())}
    R2 = {c for c in grow(R1, R1) if c in F}
    COURT = {c for c in F if any(court((c[0] + i, c[1] + j)) for i, j in N8)}
    PARTY = {c for c in F if c[0] == XE or c[1] == 0}
    WALL = R1 | R2 | COURT | PARTY
    IN = F - WALL


    def inward(c, inner):
        """Direction from an outer ring cell to the ring inside it."""
        x, z = c
        hit = [d for d, (i, j) in N4.items() if (x + i, z + j) in inner]
        if hit:
            return ("north" if abs(z - CZ) >= abs(x - CX) else "east") if len(hit) > 1 and {"north", "east"} <= set(hit) else hit[0]
        return "north" if z > CZ and x > CX - 5 else "east"


    def ring(cells, inner, y, what):
        for c in cells:
            s = what(c, inward(c, inner)) if callable(what) else what
            if s:
                b.set(c[0], y, c[1], s)


    # openings: front cells in R1, glazing behind, direction of the street
    S_BAYS, W_BAYS = [12, 17, 22, 27], [13, 8, 3]
    OPEN = [dict(k="bay", f="south", front=[(x, 26), (x + 1, 26)], glass=[(x, 25), (x + 1, 25)]) for x in S_BAYS]
    OPEN += [dict(k="bay", f="west", front=[(0, z), (0, z + 1)], glass=[(1, z), (1, z + 1)]) for z in W_BAYS]
    OPEN += [dict(k="rot", f="south", front=[(x, 27) for x in (5, 6, 7)], glass=[(x, 26) for x in (5, 6, 7)]),
             dict(k="rot", f="west", front=[(-1, z) for z in (19, 20, 21)], glass=[(0, z) for z in (19, 20, 21)]),
             dict(k="diag", f="south", front=[(1, 25)], glass=[(1, 24), (2, 25)])]
    SIDE = {"south": ("west", "east"), "west": ("north", "south"), "north": ("west", "east"), "east": ("north", "south")}

    # --- ground ---------------------------------------------------------------------------------
    X0, X1, Z0, Z1 = -12, 33, -2, 38
    road = Material([("gray_concrete_powder", 5), ("cobbled_deepslate", 1)], scale=4.0, seed=3)
    pavement = Material([("smooth_stone", 6), ("polished_andesite", 1)], scale=1.0, seed=5)


    def is_road(x, z):
        return x < -7 or z > 33 or (x < -2 and z > 28 and (x + 2) ** 2 + (z - 28) ** 2 > 5.6 ** 2)


    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            b.set(x, -3, z, "stone")
            b.set(x, -2, z, "dirt" if not is_road(x, z) else "stone")
            if is_road(x, z):
                near = any(not is_road(x + i, z + j) for i, j in N8)
                b.set(x, -1, z, "cobblestone" if near else road)
            else:
                b.set(x, -1, z, "stone")
                curb = any(is_road(x + i, z + j) for i, j in N8)
                b.set(x, 0, z, "polished_diorite" if curb else pavement)
    for z in (34, 36, 38):
        b.fill(3, -1, z, 8, -1, z, "white_concrete")
    for x in (-8, -10, -12):
        b.fill(x, -1, 18, x, -1, 23, "white_concrete")

    # --- carcass --------------------------------------------------------------------------------
    WALLP, COURTP, BOSS = "white_wool", "light_gray_wool", "pink_wool"
    parquet = Material([("oak_planks", 5), ("birch_planks", 1)], scale=1.5, seed=8)
    for x, z in F:
        b.set(x, -1, z, "stone_bricks")
        for y in range(0, 28):
            c = (x, z)
            if y in FL:
                s = parquet if y else ("white_concrete" if (x + z) % 2 else "polished_deepslate")
                if c in WALL:
                    s = Q if c in R1 else COURTP if c in COURT | PARTY else Q
                b.set(x, y, z, s)
            elif c in R1 | R2:
                b.set(x, y, z, WALLP)
            elif c in WALL:
                b.set(x, y, z, COURTP)
    for x, z in F:                                                   # residents' hall: stone floor
        if (x, z) in IN and x <= 9 and z <= 15:
            b.set(x, 0, z, "polished_andesite" if (x + z) % 2 else "smooth_stone")

    # --- street facades, upper storeys ----------------------------------------------------------
    BARS = "iron_bars"
    for n, f in enumerate(FL[1:5], 1):
        tall = 4 if n == 2 else 3
        for o in OPEN:
            fr, gl, face = o["front"], o["glass"], o["f"]
            fx, fz = N4[face]
            for y in range(f + 1, f + 1 + tall):
                for c in gl:
                    b.set(c[0], y, c[1], "glass_pane")
                for c in fr:
                    b.set(c[0], y, c[1], "air")
            if o["k"] == "diag":
                b.fill(2, f + 1, 24, 2, f + tall, 24, "air")
            if n in (1, 3):
                for c in fr:
                    b.set(c[0], f + 1, c[1], BARS)
            lo, hi = SIDE[face]
            if o["k"] != "diag":
                a, z_ = fr[0], fr[-1]
                if n in (1, 2):                                      # arched head
                    top = f + tall if n == 2 else f + 3
                    b.set(a[0], top, a[1], st(QS, lo, "top"))
                    b.set(z_[0], top, z_[1], st(QS, hi, "top"))
                for c in fr:
                    if n != 2:
                        b.set(c[0], f + 4, c[1], Q)
                if n == 2:                                           # hood of the noble floor
                    dx, dz = N4[hi]
                    cells = [(a[0] - dx, a[1] - dz)] + fr + [(z_[0] + dx, z_[1] + dz)]
                    for i, c in enumerate(cells):
                        end = i in (0, len(cells) - 1)
                        b.set(c[0] + fx, f + 5, c[1] + fz, st(QS, OPP[face], "top") if end else f"{QL}[type=top]")
                if n == 3:                                           # keystones
                    for c in fr[1:-1] or fr:
                        b.set(c[0] + fx, f + 4, c[1] + fz, f"{QL}[type=top]")
            else:
                for c in fr + gl:
                    for y in range(f + tall + 1, f + 5):
                        b.set(c[0], y, c[1], Q)

    for x, z in ((4, 27), (8, 27), (-1, 18), (-1, 22)):              # pilasters of the rotunda
        for y in range(8, 27):
            if y not in FL:
                b.set(x, y, z, "quartz_pillar[axis=y]")
    for y in range(8, 27):                                           # quoins at both ends
        if y not in FL:
            w = 2 if y % 2 else 1
            b.fill(XE - w + 1, y, ZS, XE, y, ZS, "quartz_bricks")
            b.fill(0, y, 0, 0, y, w - 1, "quartz_bricks")


    def near_window(c, reach=1):
        return any(abs(c[0] - q[0]) + abs(c[1] - q[1]) <= reach for o in OPEN for q in o["front"])


    # cornice over the shops, two running balconies, crown cornice
    ring(OUT1, F, 7, lambda c, d: st(QS, d, "top"))
    for f in (12, 22):
        ring(OUT1, F, f, "smooth_stone_slab[type=top]")
        ring(OUT1, F, f + 1, BARS)
        for o in OPEN:
            if o["k"] == "diag":
                continue
            dx, dz = N4[SIDE[o["f"]][1]]
            fx, fz = N4[o["f"]]
            for c in ((o["front"][0][0] - dx, o["front"][0][1] - dz), (o["front"][-1][0] + dx, o["front"][-1][1] + dz)):
                b.set(c[0] + fx, f - 1, c[1] + fz, st(QS, OPP[o["f"]], "top"))
    ring(OUT1, F, 26, lambda c, d: st(QS, d, "top") if (c[0] + c[1]) % 2 else None)
    ring(OUT1, F, 27, "quartz_block")
    ring(OUT2, OUT1, 27, f"{QL}[type=top]")
    for c in R1:
        b.set(c[0], 26, c[1], Q)

    # --- cafe front -----------------------------------------------------------------------------
    WOOD, BAND = "mangrove_planks", "black_concrete"
    shop = {c for c in R1 if (c[1] >= 17 and c[0] <= 30)}
    posts = {(x, 26) for x in (10, 15, 20, 25, 30)} | {(4, 27), (8, 27), (-1, 18), (-1, 22), (2, 26), (0, 24), (0, 17), (3, 26), (0, 23)}
    for x, z in R1:
        for y in range(1, 7):
            b.set(x, y, z, BOSS)
    for x, z in shop:
        post = (x, z) in posts
        for y in range(1, 7):
            b.set(x, y, z, BAND if y == 6 else WOOD if y in (1, 5) else "stripped_mangrove_log[axis=y]" if post else "air")
        if post:
            b.set(x, 1, z, "polished_blackstone")
    lit = {(x, z - 1) if z >= 26 and x > 3 else (x + 1, z) for x, z in shop - posts if (x, z) != (1, 25)} | {(1, 24), (2, 25)}
    for x, z in lit:
        b.set(x, 1, z, WOOD)
        b.fill(x, 2, z, x, 5, z, "glass_pane")
    b.fill(2, 1, 24, 2, 6, 24, "air")
    for (dx_, dz_), (gx, gz), face in (((6, 27), (6, 26), "south"), ((-1, 20), (0, 20), "west")):
        b.fill(dx_, 1, dz_, dx_, 4, dz_, "air")
        elements.door(b, gx, 1, gz, face, wood="mangrove")
        b.set(gx, 3, gz, "glass_pane")


    def awn(c, outer):
        """Red canvas with white stripes, the stripes running down the slope."""
        x, z = c
        k = x if z > CZ and x > 1 else z
        return "white_wool" if k % 5 == 0 else "red_wool"


    awning1 = {c for c in OUT1 if c[1] >= 17 and c[0] <= 30}
    awning2 = {c for c in OUT2 if c[1] >= 17 and c[0] <= 30}
    ring(awning1, F, 5, lambda c, d: st(awn(c, 0) + "_stairs", d))
    ring(awning2, OUT1, 4, lambda c, d: st(awn(c, 1) + "_stairs", d))

    # --- residents' entrance on the west street ---------------------------------------------------
    for z in range(0, 17):
        for y in range(1, 7):
            b.set(0, y, z, "polished_andesite" if y == 1 else "quartz_bricks" if y % 2 else BOSS)
    for z in (13, 3):
        for y in (2, 3, 4):
            b.fill(0, y, z, 0, y, z + 1, "air")
            b.fill(1, y, z, 1, y, z + 1, "glass_pane")
            b.fill(0, y, z, 0, y, z + 1, BARS)
        b.fill(0, 5, z, 0, 5, z + 1, Q)
        b.fill(-1, 1, z, -1, 1, z + 1, st("smooth_quartz_stairs", "east", "top"))
    b.fill(0, 1, 8, 1, 5, 9, "air")
    b.set(0, 5, 8, st(QS, "north", "top")); b.set(0, 5, 9, st(QS, "south", "top"))
    b.fill(0, 1, 7, 0, 5, 7, "quartz_pillar[axis=y]"); b.fill(0, 1, 10, 0, 5, 10, "quartz_pillar[axis=y]")
    elements.door(b, 1, 1, 8, "west", wood="dark_oak", hinge="left")
    elements.door(b, 1, 1, 9, "west", wood="dark_oak", hinge="right")
    b.fill(1, 3, 8, 1, 3, 9, "dark_oak_planks")
    b.fill(1, 4, 8, 1, 5, 9, "glass_pane")
    for z in (7, 10):
        b.set(-1, 4, z, "lantern[hanging=true]")
        b.set(-1, 5, z, st(QS, "east", "top"))

    # --- courtyard facades ------------------------------------------------------------------------
    for n, f in enumerate(FL[:6]):
        if n == 0:
            continue
        ytop = 3 if n < 5 else 2
        for x in S_BAYS:
            elements.window(b, x, f + 2, 16, "north", width=2, height=ytop - 1, sill="smooth_quartz", shutters="pale_oak") if n < 5 else None
        elements.window(b, 10, f + 2, 4, "east", width=2, height=2, sill="smooth_quartz", shutters="pale_oak") if n < 5 else None
        if n < 5:
            elements.window(b, 10, f + 2, 8, "east", width=1, height=2, sill="smooth_quartz")
            elements.window(b, 10, f + 4, 13, "east", width=1, height=1, sill="smooth_quartz")
    for x in (12, 17, 22):
        elements.window(b, x, 3, 16, "north", width=2, height=2, sill="smooth_quartz")
    elements.door(b, 28, 1, 16, "north", wood="dark_oak")             # kitchen door
    elements.door(b, 10, 1, 8, "east", wood="dark_oak", hinge="right")

    # --- attic, slate mansard and zinc --------------------------------------------------------------
    outside = [c for c in OUT1]
    def ds(c): return int(min(math.dist(c, o) for o in outside) + 0.5)
    def dc(c): return min([max(0, 11 - c[0]) + 0 if c[1] <= 15 else 99, (c[1] - 15) if c[0] >= 11 else 99,
                           max(11 - c[0], c[1] - 15)])


    slate = Material([("deepslate_tiles", 5), ("deepslate_bricks", 1)], scale=1.5, seed=4)
    DRUM = {(x, z) for x in range(-1, 14) for z in range(12, 28) if r2(x, z) <= 42.25}
    DR = {c for c in DRUM if any((c[0] + i, c[1] + j) not in DRUM for i, j in N4.values())}


    def zinc_h(c):
        return min(ds(c) - 4, dc(c) - 1)


    for c in F - DRUM:
        x, z = c
        d, k = ds(c), dc(c)
        face = "north" if (z > 16 and x > 8) else "east"
        if c in PARTY:
            top = 28 if d == 1 else 30 if d == 2 else 32 if d == 3 else 33
            b.fill(x, 28, z, x, top, z, COURTP)
            b.set(x, top + 1, z, "smooth_stone_slab[type=bottom]")
            continue
        if d == 1:
            continue
        if d <= 3:
            y = 28 if d == 2 else 30
            b.set(x, y, z, slate)
            b.set(x, y + 1, z, st("deepslate_tile_stairs", face))
            continue
        if c in COURT:
            b.fill(x, 28, z, x, 31, z, COURTP)
        else:
            b.set(x, 31, z, "spruce_planks")
        h = zinc_h(c)
        b.set(x, 32, z, "smooth_stone_slab[type=bottom]" if h <= 0 else "smooth_stone")
        if h >= 2:
            b.set(x, 33, z, "smooth_stone_slab[type=bottom]")
    for c in COURT - PARTY - DRUM:                                     # gutter on the courtyard side
        for d, (i, j) in N4.items():
            q = (c[0] + i, c[1] + j)
            if court(q) and q not in F:
                b.set(q[0], 31, q[1], st("smooth_quartz_stairs", OPP[d], "top"))
                b.set(q[0], 27, q[1], "smooth_quartz_slab[type=top]")
    for x in S_BAYS:
        elements.window(b, x, 29, 16, "north", width=2, height=2, sill="smooth_quartz")
    elements.window(b, 10, 29, 4, "east", width=2, height=2, sill="smooth_quartz")
    elements.window(b, 10, 29, 9, "east", width=1, height=2, sill="smooth_quartz")


    def dormer(cells, face):
        """cells: the four front cells (cheek, glass, glass, cheek) in the plane of the facade."""
        ix, iz = N4[OPP[face]]
        lo, hi = SIDE[face]
        for i, (x, z) in enumerate(cells):
            cheek = i in (0, 3)
            for k in (0, 1, 2):
                cx, cz = x + ix * k, z + iz * k
                if cheek:
                    if k == 0:
                        b.fill(cx, 28, cz, cx, 30, cz, "quartz_pillar[axis=y]")
                    elif k == 1:
                        b.fill(cx, 28, cz, cx, 30, cz, slate)
                else:
                    b.set(cx, 28, cz, Q if k == 0 else "air")
                    b.fill(cx, 29, cz, cx, 30, cz, "glass_pane" if k == 0 else "air")
                if k < 2:
                    m = QS if k == 0 else "deepslate_tile_stairs"
                    b.set(cx, 31, cz, st(m, OPP[lo] if i == 0 else OPP[hi]) if cheek else (Q if k == 0 else "deepslate_tiles"))
                if k < 3 and not cheek:
                    b.set(cx, 32, cz, f"{QL}[type=bottom]" if k == 0 else "deepslate_tile_slab[type=bottom]")
                if k == 2 and not cheek:
                    b.set(cx, 31, cz, "deepslate_tiles")


    for x in S_BAYS:
        dormer([(x + i, 26) for i in (-1, 0, 1, 2)], "south")
    for z in W_BAYS[1:]:
        dormer([(0, z + i) for i in (-1, 0, 1, 2)], "west")

    # --- drum and dome ------------------------------------------------------------------------------
    DO1 = grow(DRUM, DRUM)
    for c in DRUM:
        if c in DR:
            b.fill(c[0], 28, c[1], c[0], 32, c[1], WALLP if c[0] <= 8 and c[1] >= 18 else Q)
        else:
            b.fill(c[0], 28, c[1], c[0], 32, c[1], "air")
    for cells, lo, hi in (([(x, 26) for x in (5, 6, 7)], "west", "east"), ([(0, z) for z in (19, 20, 21)], "north", "south")):
        for x, z in cells:
            b.fill(x, 29, z, x, 31, z, "glass_pane")
    for x, z in ((4, 26), (8, 26), (0, 18), (0, 22), (2, 25), (1, 24)):
        b.fill(x, 28, z, x, 31, z, "quartz_pillar[axis=y]")
    ring(DR, DRUM - DR, 32, Q)
    ring(DO1, DRUM, 32, lambda c, d: st(QS, d, "top"))
    ring(DO1, DRUM, 33, "smooth_stone_slab[type=bottom]")
    BASE, H = 33, 9
    rad = lambda y: 6.45 * max(0.0, 1 - ((y - BASE) / H) ** 2.3) ** 0.8
    for y in range(BASE, BASE + H):
        r, up = rad(y), rad(y + 1)
        shell = [(x, z) for x in range(CX - 7, CX + 8) for z in range(CZ - 7, CZ + 8) if min(r - 1.0, up - 0.6) < math.sqrt(r2(x, z)) <= r + 0.25]
        ribs = {c for c in shell if abs(abs(c[0] - CX) - abs(c[1] - CZ)) <= (0 if any(abs(q[0] - CX) == abs(q[1] - CZ) and r2(*q) >= (r - 0.6) ** 2 for q in shell) else 1)}
        for x in range(CX - 7, CX + 8):
            for z in range(CZ - 7, CZ + 8):
                d = math.sqrt(r2(x, z))
                if d <= r + 0.25:
                    if d > min(r - 1.0, up - 0.6) or y == BASE + H - 1:
                        dx, dz = x - CX, z - CZ
                        rib = (x, z) in ribs
                        way = ("east" if dx < 0 else "west") if abs(dx) >= abs(dz) else ("south" if dz < 0 else "north")
                        if d > up + 0.25 and y > BASE + 1:
                            b.set(x, y, z, st("polished_andesite_stairs" if rib else "deepslate_tile_stairs", way))
                        else:
                            b.set(x, y, z, "polished_andesite" if rib else slate)
                    else:
                        b.set(x, y, z, "air")
    for k in (-1, 0, 1):                                              # round windows of the dome
        for y in (34, 35, 36):
            hole = k == 0 and y == 35
            for (x, z), w in (((CX + k, 26), "south"), ((0, CZ + k), "west")):
                lo, hi = SIDE[w]
                s = "glass_pane" if hole else st(QS, hi if k < 0 else lo, "bottom" if y == 36 else "top") if k and y != 35 else Q
                b.set(x, y, z, s)
        b.set(CX + k, 35, 25, "air"); b.set(1, 35, CZ + k, "air")
    TOPY = BASE + H
    b.fill(CX - 1, TOPY, CZ - 1, CX + 1, TOPY, CZ + 1, "smooth_stone_slab[type=bottom]")
    b.set(CX, TOPY, CZ, "gold_block")
    b.set(CX, TOPY + 1, CZ, "lightning_rod[facing=up]")

    # --- chimney stacks with their clay pots -------------------------------------------------------
    brick = Material([("bricks", 5), ("granite", 1)], scale=1.5, seed=6)


    def stack(cells, y0, y1):
        for i, (x, z) in enumerate(cells):
            b.fill(x, y0, z, x, y1, z, brick)
            b.set(x, y1 + 1, z, "smooth_stone_slab[type=double]")
            b.set(x, y1 + 2, z, "flower_pot")


    stack([(XE, z) for z in range(18, 24)], 32, 36)
    stack([(x, 0) for x in range(3, 9)], 32, 36)
    stack([(20, z) for z in range(18, 23)], 32, 35)
    stack([(x, 6) for x in range(4, 8)], 32, 35)
    for x in (4, 6, 8):
        b.fill(x, 8, 0, x, 31, 0, brick)

    # --- paint -------------------------------------------------------------------------------------
    facade = ["bone_block[axis=y]"] * 5 + ["mushroom_stem"]
    paint.weather(b, WALLP, ["bone_block[axis=y]"], seed=2)
    paint.weather(b, BOSS, ["bone_block[axis=y]"], seed=3)
    for (x, y, z), v in list(b.blocks.items()):
        if v == "minecraft:" + COURTP and y in (12, 17, 22, 27):
            b.set(x, y, z, Q)
    for c in COURT | PARTY:                                             # stone chains at the corners, dressed foot
        for y in range(1, 33):
            if b.get(c[0], y, c[1]) != "minecraft:" + COURTP:
                continue
            corner = min(abs(c[0] - XE) + abs(c[1] - 16), abs(c[0] - XE) + abs(c[1] - ZS), abs(c[0] - 10) + abs(c[1]), abs(c[0]) + abs(c[1]))
            if corner <= (1 if y % 2 else 0):
                b.set(c[0], y, c[1], "quartz_bricks")
            elif y <= 2:
                b.set(c[0], y, c[1], "stone_bricks" if y == 1 else "polished_andesite")
    FONT = {"C": "01111 10000 10000 10000 01111", "A": "01110 10001 11111 10001 10001",
            "F": "11111 10000 11110 10000 10000", "E": "11111 10000 11110 10000 11111"}
    for y in range(5, 32):                                              # an old painted advertisement on the party wall
        for z in range(17, 26):
            if 18 <= z <= 24 and 6 < y < 32 or hash01(0, y, z, 5) > 0.45:
                b.set(XE, y, z, "light_blue_terracotta")
    for n, (ch, top) in enumerate((("C", 30), ("A", 24), ("F", 18), ("E", 11))):
        for r, row in enumerate(FONT[ch].split()):
            for k, v in enumerate(row):
                if v == "1":
                    b.set(XE, top - r, 23 - k, "bone_block[axis=y]")
    b.set(XE, 13, 21, "bone_block[axis=y]"); b.set(XE, 14 - 1, 20, "bone_block[axis=y]")
    paint.weather(b, COURTP, ["mushroom_stem"], seed=4)

    # --- inside: partitions, stairs, rooms ------------------------------------------------------------
    def PLASTER(x, y, z):                                                    # a wallpaper per storey
        return ("smooth_quartz", "white_terracotta", "smooth_quartz", "light_gray_wool", "white_terracotta", "white_wool")[max(n for n, f in enumerate(FL) if f < y)]


    for x, z in IN:                                                          # lining of the party walls
        if x == XE - 1 or z == 1:
            for y in range(1, 32):
                if b.get(x, y, z) == "minecraft:air" and (y < 28 or ds((x, z)) > 3):
                    b.set(x, y, z, PLASTER(x, y, z))


    def partition(x0, z0, x1, z1, y0, y1, doors, facing, wood="birch"):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if (x, z) in IN:
                    for y in range(y0, y1 + 1):
                        if b.get(x, y, z) == "minecraft:air":
                            b.set(x, y, z, PLASTER if y > y0 else "birch_planks" if y0 > 1 else "dark_oak_planks")
        for x, z in doors:
            elements.door(b, x, y0, z, facing, wood=wood)


    for n, f in enumerate(FL):
        top = 6 if n == 0 else 4 if n < 5 else 3
        y0, y1 = f + 1, f + top
        if n < 5:
            partition(2, 16, 9, 16, y0, y1, [(7, 16)] if n else [], "north")
            partition(2, 6, 9, 6, y0, y1, [(7, 6)] if n else [(4, 6)], "south")
            if n:
                partition(6, 7, 6, 15, y0, y1, [(6, 8)], "east")
                partition(15, 17, 15, 24, y0, y1, [(15, 19)], "east")
            partition(25, 17, 25, 24, y0, y1, [(25, 19)], "east")
        else:
            partition(2, 6, 9, 6, y0, y1, [(7, 6)], "south")
            partition(18, 17, 18, 24, y0, y1, [(18, 18)], "east")
            partition(25, 17, 25, 24, y0, y1, [(25, 18)], "east")
    for x, z, way in ((7, 14, "north"), (12, 20, "east")):              # doors of the room under the dome
        elements.door(b, x, 28, z, way, wood="birch")

    keep = {n: set() for n in range(6)}
    for n in range(5):
        cells = interiors.staircase(b, 9, FL[n] + 1, 15, "north", 7 if n == 0 else 5, "dark_oak")
        keep[n] |= cells
        keep[n + 1] |= cells
    land = {(x, z) for x in (7, 8) for z in range(7, 16)}

    PLAN = {1: ("living", "dining", "kitchen", "bedroom", "library"), 2: ("living", "library", "dining", "bedroom", "kitchen"),
            3: ("dining", "living", "kitchen", "bedroom", "library"), 4: ("living", "bedroom", "bedroom", "library", "kitchen")}
    COL = {1: "red", 2: "green", 3: "blue", 4: "yellow"}
    for n, rooms in PLAN.items():
        y = FL[n] + 1
        kw = dict(wood="dark_oak" if n % 2 else "oak", accent=COL[n])
        interiors.furnish(b, 1, 17, 14, 24, y, rooms[0], seed=n, hearth="quartz", **kw)
        interiors.furnish(b, 16, 17, 24, 24, y, rooms[1], seed=n + 10, hearth="quartz", **kw)
        interiors.furnish(b, 26, 17, 30, 24, y, rooms[2], seed=n + 20, hearth=None, **kw)
        interiors.furnish(b, 2, 1, 9, 5, y, rooms[3], seed=n + 30, hearth=None, **kw)
        interiors.furnish(b, 2, 7, 5, 15, y, rooms[4], seed=n + 40, hearth=None, **kw)
        b.set(8, y + 3, 8, "lantern[hanging=true]")
    interiors.furnish(b, 13, 17, 17, 23, 28, "workshop", hearth=None, wood="spruce", keep={(13, 20)}, seed=50)
    interiors.furnish(b, 19, 17, 24, 23, 28, "bedroom", hearth=None, wood="spruce", accent="light_blue", seed=51)
    interiors.furnish(b, 26, 17, 30, 23, 28, "bedroom", hearth=None, wood="spruce", accent="orange", seed=52)
    interiors.furnish(b, 3, 1, 9, 5, 28, "bedroom", hearth=None, wood="spruce", accent="pink", seed=53)
    interiors.furnish(b, 2, 15, 10, 25, 28, "library", hearth=None, wood="dark_oak", accent="purple", seed=54)
    b.set(6, 30, 8, "lantern[hanging=true]")

    elements.window(b, 10, 3, 4, "east", width=2, height=2, sill="smooth_quartz")
    for c in ((11, 4, 7), (27, 4, 15)):                                 # lamps beside the courtyard doors
        b.set(*c, "lantern[hanging=true]")
        b.set(c[0], 5, c[2], st("smooth_quartz_stairs", "west" if c[0] == 11 else "south", "top"))
    # residents' hall and the concierge's lodge
    interiors.furnish(b, 2, 1, 9, 5, 1, "living", hearth=None, wood="spruce", accent="green", seed=60)
    for x in range(2, 9):
        for z in (8, 9):
            if b.get(x, 1, z) == "minecraft:air":
                b.set(x, 1, z, "red_carpet")
    for x in (3, 4, 5):
        for y in (1, 2):
            b.set(x, y, 15, "chiseled_bookshelf[facing=north]")
    for x, z in ((2, 7), (2, 11), (6, 15)):
        b.set(x, 1, z, "flowering_azalea" if z == 11 else "potted_fern")
    b.set(5, 6, 9, "iron_chain[axis=y]"); b.set(5, 5, 9, "lantern[hanging=true]")
    b.set(5, 6, 13, "iron_chain[axis=y]"); b.set(5, 5, 13, "lantern[hanging=true]")

    # --- the cafe -------------------------------------------------------------------------------------
    RATTAN = "bamboo_mosaic_stairs"


    def bistro(x, y, z, along="x", top="white_carpet", only=(-1, 1), chair=RATTAN):
        b.set(x, y, z, "dark_oak_fence")
        b.set(x, y + 1, z, top)
        for s in only:
            c = (x + s, z) if along == "x" else (x, z + s)
            way = ("east" if s > 0 else "west") if along == "x" else ("south" if s > 0 else "north")
            b.set(c[0], y, c[1], st(chair, way))


    for i, x in enumerate(range(14, 24)):                               # bar, back bar
        end = x in (14, 23)
        b.set(x, 1, 20, "polished_blackstone" if end else "dark_oak_planks" if i % 3 else "stripped_mangrove_log[axis=y]")
        if x < 24:
            b.set(x, 1, 17, ("barrel[facing=south]", "smoker[facing=south,lit=false]", "barrel[facing=south]", "dark_oak_planks", "water_cauldron[level=3]")[i % 5])
    b.set(14, 1, 19, "polished_blackstone")
    for x, s in ((14, "lantern[hanging=false]"), (16, "cake"), (18, "potted_red_tulip"), (20, "brewing_stand"), (22, "lantern[hanging=false]"), (23, "potted_fern")):
        b.set(x, 2, 20, s)
    for x, s in ((14, "potted_azure_bluet"), (15, "brewing_stand"), (16, "candle[candles=4,lit=false]"), (19, "bookshelf"), (20, "bookshelf"),
                 (21, "candle[candles=3,lit=false]"), (23, "decorated_pot[facing=south]")):
        b.set(x, 2, 17, s)
    for x in (15, 17, 19, 21):
        b.set(x, 1, 21, "mangrove_slab[type=bottom]")
    for x in (12, 17, 22):
        bistro(x, 1, 24, top="red_carpet", chair="mangrove_stairs")
    for x, z in ((3, 18), (9, 24), (9, 18), (4, 22)):
        bistro(x, 1, z, top="red_carpet", chair="mangrove_stairs")
    for x, z in ((6, 20), (10, 22), (16, 22), (22, 22), (16, 18), (21, 18), (3, 20)):
        b.set(x, 6, z, "iron_chain[axis=y]")
        b.set(x, 5, z, "lantern[hanging=true]")
    b.set(11, 1, 17, "flowering_azalea"); b.set(12, 1, 17, "jukebox"); b.set(8, 1, 22, "potted_fern") if b.get(8, 1, 22) == "minecraft:air" else None
    interiors.furnish(b, 26, 17, 30, 24, 1, "kitchen", hearth=None, wood="dark_oak", keep={(28, 17), (28, 18)}, seed=70)

    # --- terrace and street ------------------------------------------------------------------------------
    tops = ("white_carpet", "red_carpet")
    for i, x in enumerate((12, 16, 20, 24, 28)):
        bistro(x, 1, 28, top=tops[i % 2])
    for i, x in enumerate((14, 22)):
        bistro(x, 1, 30, top=tops[(i + 1) % 2])
    bistro(-3, 1, 24, along="z", top="white_carpet")
    bistro(-2, 1, 16, along="z", top="red_carpet", only=(1,)) if False else None
    for x in (10, 18, 26):                                                # clipped hedges that close the terrace
        for k in (0, 1):
            b.set(x + k, 1, 30, "spruce_planks"); b.set(x + k, 2, 30, "azalea_leaves[persistent=true]" if k else "flowering_azalea_leaves[persistent=true]")
    for z in (17, 26):
        b.set(-3, 1, z, "spruce_planks"); b.set(-3, 2, z, "flowering_azalea_leaves[persistent=true]")
    for x, z in ((10, 27), (20, 27), (30, 27), (-2, 17)):                  # lanterns over the sign
        if b.get(x, 6, z) == "minecraft:air":
            b.set(x, 6, z, "lantern[hanging=true]")


    def candelabra(x, z, way):
        fx, fz = N4[way]
        b.set(x, 1, z, "polished_blackstone")
        b.set(x, 2, z, "polished_blackstone_wall")
        b.fill(x, 3, z, x, 5, z, "dark_oak_fence")
        for s in (-1, 1):
            b.set(x + fx * s, 5, z + fz * s, "dark_oak_fence")
            b.set(x + fx * s, 6, z + fz * s, "lantern[hanging=false]")
        b.set(x, 6, z, "dark_oak_fence")
        b.set(x, 7, z, "lantern[hanging=false]")


    candelabra(18, 32, "east")
    candelabra(-6, 15, "north")
    candelabra(-2, 30, "east")


    def plane_tree(x, z, seed, h):
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                if i or j:
                    b.set(x + i, 0, z + j, "iron_trapdoor[facing=north,half=top,open=false]")
                    b.set(x + i, -1, z + j, "coarse_dirt")
        b.set(x, 0, z, "rooted_dirt")
        nature.tree(b, x, 1, z, "birch", height=h, seed=seed, size="medium", leaves="oak", lean=0.03)


    plane_tree(30, 31, 11, 13)
    plane_tree(-5, 2, 23, 12)

    # Morris column
    mx, mz = -5, 9
    POSTER = {(-1, 0): ("yellow_terracotta", "white_terracotta"), (1, 0): ("red_terracotta", "white_terracotta"),
              (0, 1): ("white_terracotta", "light_blue_terracotta"), (0, -1): ("orange_terracotta", "white_terracotta")}
    for (dx, dz), (low, high) in POSTER.items():
        for y, s in ((1, "dark_prismarine"), (2, "dark_prismarine"), (3, low), (4, high), (5, "dark_prismarine"), (6, "dark_prismarine")):
            b.set(mx + dx, y, mz + dz, s)
        way = next(d for d, v in N4.items() if v == (-dx, -dz))
        b.set(mx + dx, 7, mz + dz, st("dark_prismarine_stairs", way))
        for k in (-1, 1):                                                 # moulding at the corners
            b.set(mx + (dx or k), 1, mz + (dz or k), "dark_prismarine_slab[type=bottom]")
            b.set(mx + (dx or k), 6, mz + (dz or k), "dark_prismarine_slab[type=top]")
    b.fill(mx, 1, mz, mx, 6, mz, "dark_prismarine")
    b.set(mx, 7, mz, "dark_prismarine"); b.set(mx, 8, mz, "dark_prismarine_slab[type=bottom]")
    props.bench(b, -6, 1, 12, facing="east", wood="dark_oak", length=2)
    props.bench(b, 24, 1, 32, facing="north", wood="dark_oak", length=2)
    props.crates(b, 2, 1, 29, n=0, seed=1) if False else None

    # potted geraniums on the running balconies
    for f in (12, 22):
        for i, o in enumerate(OPEN):
            if o["k"] == "bay":
                c = o["front"][i % 2]
                b.set(c[0], f + 1, c[1], "potted_red_tulip" if i % 3 else "potted_azalea_bush")

    # --- courtyard --------------------------------------------------------------------------------------
    setts = Material([("cobblestone", 3), ("andesite", 2), ("stone", 1)], scale=2.0, seed=31)
    ground = {}
    for x in range(11, XE + 1):
        for z in range(0, 16):
            ground[(x, z)] = 0
            garden = (x - 23.5) ** 2 / 26 + (z - 6.5) ** 2 / 12 <= 1
            b.set(x, 0, z, "grass_block" if garden else setts)
            if garden:
                b.set(x, -1, z, "dirt")
    for x in range(11, XE + 1):                                             # garden wall, with a gate to the next court
        for y in range(1, 5):
            b.set(x, y, 0, "stone_bricks" if y == 1 else COURTP)
        b.set(x, 5, 0, "smooth_stone_slab[type=bottom]")
    for z in range(0, 16):
        for y in range(1, 5):
            b.set(XE, y, z, "stone_bricks" if y == 1 else COURTP)
        b.set(XE, 5, z, "smooth_stone_slab[type=bottom]")
    for x in (11, 18, 25, XE):
        b.fill(x, 1, 0, x, 5, 0, "quartz_bricks"); b.set(x, 6, 0, "smooth_stone_slab[type=bottom]")
    for z in (7, 15):
        b.fill(XE, 1, z, XE, 5, z, "quartz_bricks"); b.set(XE, 6, z, "smooth_stone_slab[type=bottom]")
    paint.weather(b, COURTP, ["mushroom_stem"], seed=4)
    nature.tree(b, 24, 1, 7, "oak", height=9, seed=41, size="medium")
    props.bench(b, 19, 1, 3, facing="south", wood="dark_oak", length=2)
    props.crates(b, 29, 1, 13, n=4, seed=3)
    b.set(25, 1, 14, "composter"); b.set(24, 1, 14, "composter"); b.set(22, 1, 14, "cauldron")
    nature.overgrow(b, box=((11, 1, 0), (XE, 6, 5)), amount=0.4, seed=9)
    nature.undergrowth(b, {c: 0 for c in ground if b.get(c[0], 0, c[1]) == "minecraft:grass_block"}, 0.35, seed=12)
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_paris_corner, "paris_corner")
