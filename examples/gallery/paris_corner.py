"""Request (vague): "A Parisian corner building with a cafe on the ground floor." Direct mode, no matching style file.
Choices: a Haussmann block in cream stone, L-shaped around a courtyard, on the corner of two streets. A rounded corner
runs up through every storey and ends in a slate dome with a lantern: the one highest point. Ground floor: the cafe
(bottle green woodwork, red awning, zinc bar, terrace), a small bookshop, the concierge and a carriage passage to the
court. Three storeys of flats with iron balconies, then garrets under a slate mansard with zinc on top. The stairs turn
around a lift cage in their own tower on the court. On the blind east wall, an old painted advertisement: CAFE."""
from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, props

# x grows east, z grows south. The streets are west (x < 0) and south (z > 28); walking level is y = 1.
E, S = 32, 28                                   # last column of the south wing, plane of the south front
CX, CZ, R = 5, 23, 6                            # the round corner: it bulges one block over both fronts
F = (0, 6, 11, 16, 21)                          # floor layer of each storey, the garrets last
WALL, YARD, PARTY = "white_wool", "light_gray_wool", "gray_wool"       # placeholders, painted at the end
TRIM, GREEN, RED, SLATE, ZINC = "smooth_quartz", "dark_prismarine", "mangrove", "deepslate_tile", "polished_andesite"
PANE = "gray_stained_glass_pane"                # the flats: dark windows in a pale front; the shops keep clear glass
SOUTH_BAYS, WEST_BAYS = (12, 16, 20, 24, 28), (3, 7, 11, 15)           # first cell of each 2-wide window
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def disc(r):
    return {(x, z) for x in range(CX - r, CX + r + 1) for z in range(CZ - r, CZ + r + 1)
            if (x - CX) ** 2 + (z - CZ) ** 2 <= (r + 0.5) ** 2}


def rect(x0, z0, x1, z1):
    return {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}


def rings(cells, near=N4):
    """Depth of every cell: 0 on the outline, 1 behind it..."""
    depth, left, k = {}, set(cells), 0
    while left:
        edge = {(x, z) for x, z in left if any((x + i, z + j) not in left for i, j in near)}
        depth.update(dict.fromkeys(edge, k))
        left -= edge
        k += 1
    return depth


def outward(cells, n):
    """The n rings outside `cells`, on the street sides only: {cell: 1..n}."""
    out, seen = {}, set(cells)
    for k in range(1, n + 1):
        new = {(x + i, z + j) for x, z in seen for i, j in N8} - seen
        out.update(dict.fromkeys(new, k))
        seen |= new
    return {c: k for c, k in out.items() if (c[0] < 0 or c[1] > S) and c[0] <= E and c[1] >= 0}


CORNER = disc(R)
L_PLAN = (rect(0, 0, 11, S) | rect(0, 17, E, S)) - {(x, z) for x, z in rect(0, CZ, CX, S)}
PLAN = L_PLAN | CORNER
DEPTH = rings(PLAN)
OUT = outward(PLAN, 3)


def stair(fam, back, half="bottom"):
    return f"{fam}_stairs[facing={back},half={half},shape=straight]"


def inward(x, z):
    """Which way the building lies from a cell in front of the street."""
    if (x - CX) ** 2 + (z - CZ) ** 2 <= (R + 4.5) ** 2 and x <= 10 and z >= 18:
        return ("east" if x < CX else "west") if abs(x - CX) > abs(z - CZ) else ("north" if z > CZ else "south")
    return "east" if x < 0 else "north"


def street_windows():
    """Every street opening as a list of (outer cell, glass cell) columns, with the side it looks to."""
    out = [("south", [((x + i, S), (x + i, S - 1)) for i in (0, 1)]) for x in SOUTH_BAYS]
    out += [("west", [((0, z + i), (1, z + i)) for i in (0, 1)]) for z in WEST_BAYS]
    return out + round_windows()


def round_windows():
    return [("west", [((CX - R, CZ + i), (CX - R + 1, CZ + i)) for i in (-1, 0, 1)]),
            ("south", [((CX + i, CZ + R), (CX + i, CZ + R - 1)) for i in (-1, 0, 1)]),
            ("corner", [((0, 27), (1, 26)), ((1, 28), (2, 27))])]          # a niche at 45 degrees


# --- the shell --------------------------------------------------------------------------------------
def shell(b):
    for (x, z), d in DEPTH.items():
        b.fill(x, -2, z, x, -1, z, "stone")
        outside = WALL if (x < 11 and z > 0 and (x, z) not in rect(2, 0, 11, 18)) or z > 26 else YARD
        if x >= E - 1 or z <= 1:
            outside = PARTY if not (z > 26 or x < 2) else WALL
        for y in range(0, 22):
            if d < 2:
                b.set(x, y, z, outside)
            elif y in F:
                b.set(x, y, z, "spruce_planks" if y else "stone")
    for x, z in DEPTH:
        if DEPTH[(x, z)] == 0 and (x == 0 or z == S or (x, z) in CORNER) and z > 0:
            b.set(x, 0, z, "andesite")                                       # plinth


def street_front(b):
    for y0 in F[1:4]:
        b.fill(1, y0 + 1, 27, 1, y0 + 3, 27, "air")
        for side, cols in street_windows():
            for (ox, oz), (gx, gz) in cols:
                b.fill(ox, y0 + 1, oz, ox, y0 + 3, oz, "air")
                b.fill(gx, y0 + 1, gz, gx, y0 + 3, gz, "gray_stained_glass" if side == "corner" else PANE)
                b.set(ox, y0 + 4, oz, stair(TRIM, {"west": "east", "south": "north"}.get(side, inward(ox, oz)), "top"))
                if y0 == F[2]:
                    b.set(ox, y0 + 1, oz, "iron_bars")                       # guard rail in the reveal
    for (x, z), k in OUT.items():
        if k == 1:
            for y0 in (F[1], F[3]):                                          # running balconies
                b.set(x, y0, z, f"{TRIM}_slab[type=top]")
                b.set(x, y0 + 1, z, "iron_bars")
            b.set(x, F[2], z, f"{TRIM}_slab[type=bottom]")                   # string course
            b.set(x, F[4], z, stair(TRIM, inward(x, z), "top"))              # cornice
            if (x < 0 and (z - 1) % 4 in (0, 1) and z < 19) or (z > S and (x - 2) % 4 in (0, 1) and x > 10):
                for y0 in (F[1], F[3]):
                    b.set(x, y0 - 1, z, stair(TRIM, inward(x, z), "top"))    # consoles on the piers
                b.set(x, F[4] - 1, z, stair(TRIM, inward(x, z), "top"))
        if k == 2:
            b.set(x, F[4], z, f"{TRIM}_slab[type=top]")
    for c in ((E, S), (0, 0)):                                               # quoins where the neighbours would start
        for y in range(1, 21):
            if y % 2:
                b.set(c[0], y, c[1], TRIM)


def court_front(b):
    for y0 in F[:4]:
        for x in (20, 24, 28):
            if y0 == 0 and x == 28:
                continue
            b.fill(x, y0 + 1 + (y0 == 0), 17, x + 1, y0 + 3, 17, "air")
            b.fill(x, y0 + 1 + (y0 == 0), 18, x + 1, y0 + 3, 18, PANE)
            b.fill(x, y0 + 1, 17, x + 1, y0 + 1, 17, "stone_brick_slab[type=top]" if y0 == 0 else "iron_bars")
            b.fill(x - 1, y0 + 4, 16, x + 2, y0 + 4, 16, stair(TRIM, "south", "top"))
        for z in (3, 7):
            b.fill(11, y0 + 1 + (y0 == 0), z, 11, y0 + 3, z + 1, "air")
            b.fill(10, y0 + 1 + (y0 == 0), z, 10, y0 + 3, z + 1, PANE)
            b.fill(11, y0 + 1, z, 11, y0 + 1, z + 1, "stone_brick_slab[type=top]" if y0 == 0 else "iron_bars")
            b.fill(12, y0 + 4, z - 1, 12, y0 + 4, z + 2, stair(TRIM, "west", "top"))


# --- roofs ------------------------------------------------------------------------------------------
def mansard(b):
    """Slate, two blocks in for five up, then zinc at half a block per step. The party walls cut it straight."""
    depth = rings(rect(0, -14, 11, S) | rect(0, 17, E + 14, S))              # as if it went on next door
    top = {}
    for (x, z) in L_PLAN | (rect(0, CZ, CX, S) & PLAN):
        d = depth[(x, z)]
        side = min((x, "east"), (S - z, "north"), (11 - x if z < 17 else 99, "west"), (z - 17 if x > 11 else 99, "south"))[1]
        if d == 0:
            b.set(x, 22, z, f"{ZINC}_slab[type=bottom]")                     # gutter
            top[(x, z)] = 22
        elif d == 1:
            b.fill(x, 22, z, x, 23, z, "deepslate_tiles")
            b.set(x, 24, z, stair(SLATE, side))
            top[(x, z)] = 24
        elif d == 2:
            b.fill(x, 24, z, x, 26, z, "deepslate_tiles")
            b.set(x, 27, z, f"{ZINC}_slab[type=bottom]")
            top[(x, z)] = 27
        else:
            y, half = 27 + (d - 2) // 2, ("bottom", "top")[(d - 2) % 2]
            b.set(x, y, z, f"{ZINC}_slab[type={half}]")
            top[(x, z)] = y
    for (x, z), y in top.items():                                            # fire walls on the two party lines
        if x == E or (z == 0 and x < 12):
            b.fill(x, 22, z, x, y, z, PARTY)
            b.set(x, y + 1, z, f"{ZINC}_slab[type=bottom]")


def lucarne(b, side, a):
    """A stone dormer, window 2 wide at `a`, its front flush with the street wall or the court wall."""
    def put(i, k, y, state):
        x, z = {"south": (a + i, S - k), "west": (k, a + i), "north": (a + i, 17 + k), "east": (11 - k, a + i)}[side]
        b.set(x, y, z, state)
    left, right = ("east", "west") if side in ("south", "north") else ("south", "north")
    back = {"south": "north", "north": "south", "west": "east", "east": "west"}[side]
    for y in (22, 23, 24):
        for i in (-1, 2):
            put(i, 0, y, TRIM)
            put(i, 1, y, "deepslate_tiles")
        for i in (0, 1):
            put(i, 0, y, "iron_bars" if y == 22 else "air")
            put(i, 1, y, PANE)
            put(i, 2, y, "air")
    for k in (0, 1, 2):
        solid = k == 2                                                       # no gap to look through
        fam, full = (TRIM, TRIM) if k == 0 else (SLATE, "deepslate_tiles")
        put(-1, k, 25, full if solid else stair(fam, left))
        put(2, k, 25, full if solid else stair(fam, right))
        for i in (0, 1):
            put(i, k, 25, full)
            put(i, k, 26, f"{SLATE}_slab[type=bottom]" if k < 2 else "deepslate_tiles")
    for i in (0, 1):
        put(i, -1, 25, stair(TRIM, back, "top"))


def dome(b):
    """The round corner goes on above the cornice: a stone drum, a slate dome with zinc ribs, a lantern."""
    drum, depth = CORNER, rings(CORNER)
    for x, z in drum:
        b.fill(x, 22, z, x, 36, z, "air")
        if depth[(x, z)] < 2:
            b.fill(x, 22, z, x, 25, z, WALL)
    b.fill(1, 22, 27, 1, 24, 27, "air")
    for side, cols in round_windows():
        for (ox, oz), (gx, gz) in cols:
            b.fill(ox, 22, oz, ox, 24, oz, "air")
            b.set(ox, 22, oz, "iron_bars")
            b.fill(gx, 22, gz, gx, 24, gz, "gray_stained_glass" if side == "corner" else PANE)
    rim = {(x + i, z + j) for x, z in drum for i, j in N4} - drum
    for x, z in rim:
        back = ("east" if x < CX else "west") if abs(x - CX) > abs(z - CZ) else ("north" if z > CZ else "south")
        b.set(x, 25, z, stair(TRIM, back, "top"))
    radius = (6.5, 6.5, 6.4, 6.2, 5.9, 5.5, 5.0, 4.4, 3.6, 2.5)
    for i, r in enumerate(radius):
        inner = radius[i + 1] - 1.2 if i + 1 < len(radius) else 0
        for x, z in drum:
            d = ((x - CX) ** 2 + (z - CZ) ** 2) ** 0.5
            if d <= r and (d > inner or i == len(radius) - 1):
                rib = x == CX or z == CZ
                b.set(x, 26 + i, z, ZINC if rib or i == 0 and d > 5.5 else "polished_deepslate" if i % 3 == 0 else "deepslate_tiles")
    y = 26 + len(radius)
    for x, z in rect(CX - 1, CZ - 1, CX + 1, CZ + 1):                        # the lantern
        mid, corner = (x, z) == (CX, CZ), x != CX and z != CZ
        b.set(x, y, z, TRIM)
        b.fill(x, y + 1, z, x, y + 2, z, "quartz_pillar[axis=y]" if corner else "ochre_froglight[axis=y]" if mid else "glass_pane")
        b.set(x, y + 3, z, "deepslate_tiles" if mid else stair(SLATE, "east" if x < CX else "west" if x > CX else "south" if z < CZ else "north"))
    b.set(CX, y + 4, CZ, f"{SLATE}_wall")
    b.set(CX, y + 5, CZ, "gold_block")
    b.set(CX, y + 6, CZ, "lightning_rod[facing=up]")


def stack(b, x0, z0, x1, z1, y0, y1):
    """A broad Paris chimney: a brick slab with a stone cap and a row of clay pots."""
    b.fill(x0, y0, z0, x1, y1, z1, Material([("bricks", 5), ("mud_bricks", 1)], seed=4))
    b.fill(x0, y1, z0, x1, y1, z1, TRIM)
    for x, z in rect(x0, z0, x1, z1):
        if (x + z) % 2 == 0:
            b.set(x, y1 + 1, z, "brick_wall")
            if (x + 2 * z) % 3:
                b.set(x, y1 + 2, z, "flower_pot")


# --- stairs ------------------------------------------------------------------------------------------
def stair_tower(b):
    """On the court, in the angle: one turn per storey around an iron lift cage, landings on the two wings."""
    b.fill(11, -2, 11, 17, 0, 17, "stone")
    for y in range(1, 27):
        for x, z in rect(11, 11, 17, 17):
            rim = x in (11, 17) or z in (11, 17)
            if rim and (x == 17 or z == 11 or y > 20):
                b.set(x, y, z, YARD if (x, z) not in ((17, 11), (17, 17)) else TRIM)
            elif not rim:
                b.set(x, y, z, "air")
    for level, y in enumerate(F):
        for x, z in rect(12, 12, 12, 16) | rect(12, 16, 16, 16):
            b.set(x, y, z, "polished_andesite" if y else "smooth_stone")
        if y < F[-1]:
            rise = F[level + 1] - y
            steps = [(16, 15, "north"), (16, 14, "north"), (16, 13, "north"), (15, 12, "west"), (14, 12, "west"), (13, 12, "west")]
            for i, (x, z, way) in enumerate(steps):
                if i < rise:
                    b.set(x, y + 1 + i, z, stair("dark_oak", way))
                    if i:
                        b.set(x, y + i, z, stair("dark_oak", {"north": "south", "west": "east"}[way], "top"))
                else:
                    b.set(x, y + rise, z, "dark_oak_planks")
            b.set(16, y + 3, 12, "dark_oak_planks")
            b.fill(17, y + 3, 14, 17, y + 5, 14, PANE)                       # windows half way up
            b.fill(14, y + 4, 11, 14, y + 6, 11, PANE)
        if y:                                                                # string courses on the court
            b.fill(12, y, 10, 17, y, 10, stair(TRIM, "south", "top"))
            b.fill(18, y, 10, 18, y, 16, stair(TRIM, "west", "top"))
    b.fill(17, 23, 14, 17, 25, 14, PANE)                                     # the top landing
    b.fill(14, 23, 11, 14, 25, 11, PANE)
    b.set(16, 21, 15, "dark_oak_planks")
    b.set(16, 22, 15, "dark_oak_fence")
    for y in range(1, 25):
        for x, z in rect(13, 13, 15, 15):
            b.set(x, y, z, "iron_bars" if (x, z) != (14, 14) else "iron_chain[axis=y]")
    b.fill(14, 1, 14, 14, 3, 14, "dark_oak_planks")                          # the cabin
    b.fill(13, 25, 13, 15, 25, 15, "polished_andesite")
    for y in (5, 10, 15, 20, 24):
        b.set(14, y, 14, "ochre_froglight[axis=y]")
    for k in range(4):                                                       # a glass pyramid lights the well
        for x, z in rect(11 + k, 11 + k, 17 - k, 17 - k):
            if x in (11 + k, 17 - k) or z in (11 + k, 17 - k):
                b.set(x, 27 + k // 2, z, "polished_andesite" if k == 0 else "glass" if k < 3 else "polished_andesite_slab[type=bottom]")
    for y in F:                                                              # doors to the wings
        if y:
            b.fill(13, y + 1, 17, 15, y + 3, 18, YARD)
            b.fill(14, y + 1, 18, 14, y + 2, 18, "air")
            elements.door(b, 14, y + 1, 17, "north", "dark_oak")
        b.fill(10, y + 1, 13, 11, y + 3, 15, YARD)
        b.fill(10, y + 1, 14, 10, y + 2, 14, "air")
        elements.door(b, 11, y + 1, 14, "east", "dark_oak")
    elements.door(b, 17, 1, 16, "east", "dark_oak")
    b.set(18, 4, 16, stair(TRIM, "west", "top"))


# --- the ground floor --------------------------------------------------------------------------------
def shopfront(b):
    """Bottle green woodwork from the bookshop side of the corner to the concierge's window."""
    def cafe(x, z):
        return z >= 9 and x <= 22
    for (x, z), d in DEPTH.items():
        if d == 0 and cafe(x, z) and (x <= 0 or z >= S or ((x, z) in CORNER and x < 10 and z > 18)):
            b.fill(x, 1, z, x, 5, z, GREEN)
    b.fill(1, 1, 27, 1, 4, 27, "air")
    for side, cols in street_windows():
        for (ox, oz), (gx, gz) in cols:
            if cafe(ox, oz):
                door = cols[1][0] == (ox, oz) and side != "corner" and len(cols) == 3
                b.fill(ox, 1, oz, ox, 4, oz, "air")
                b.fill(gx, 1, gz, gx, 4, gz, "glass" if side == "corner" else "glass_pane")
                if door:
                    b.set(gx, 3, gz, GREEN)
                    elements.door(b, gx, 1, gz, side, "dark_oak")
                elif side != "corner":
                    b.set(ox, 1, oz, stair(GREEN, {"west": "east", "south": "north"}[side]))
                    b.set(gx, 1, gz, GREEN)
    for (ox, oz), (gx, gz) in [((x, S), (x, S - 1)) for x in (14, 18)] + [((0, z), (1, z)) for z in (13, 17)]:
        b.fill(ox, 2, oz, ox, 4, oz, "air")                                  # shop windows 3 wide, pillars 1 wide
        b.fill(gx, 2, gz, gx, 4, gz, "glass_pane")
        b.set(ox, 1, oz, stair(GREEN, "north" if oz == S else "east"))
        b.set(gx, 1, gz, GREEN)
    for (x, z), k in OUT.items():                                            # the awning
        if z >= 9 and x <= 23:
            b.set(x, 5 if k < 3 else 4, z, f"{RED}_slab[type={('top', 'bottom', 'top')[k - 1]}]")
    for z in (3, 7):                                                         # bookshop
        b.fill(0, 1, z, 0, 4, z + 1, "air")
        b.fill(1, 1, z, 1, 4, z + 1, "glass_pane")
        b.fill(1, 1, z, 1, 1, z + 1, "dark_oak_planks")
        b.fill(0, 1, z, 0, 1, z + 1, stair("dark_oak", "east"))
        b.fill(0, 4, z, 0, 4, z + 1, stair("dark_oak", "east", "top"))
    b.fill(0, 1, 5, 0, 4, 6, "dark_oak_planks")
    b.fill(0, 1, 6, 1, 2, 6, "air")
    elements.door(b, 1, 1, 6, "west", "dark_oak")
    b.fill(0, 1, 24 - 22, 0, 4, 2, "dark_oak_planks")
    b.fill(24, 1, S, 25, 4, S, "air")                                        # concierge
    b.fill(24, 1, S - 1, 25, 4, S - 1, "glass_pane")
    b.fill(24, 1, S, 25, 1, S, TRIM)
    b.fill(24, 4, S, 25, 4, S, stair(TRIM, "north", "top"))
    b.fill(27, 1, 17, 30, 5, S, "air")                                       # carriage passage
    b.fill(27, 0, 17, 30, 0, S, "cobblestone")
    b.fill(27, 5, 17, 30, 5, S, "spruce_planks")
    for z in (17, S):
        b.set(27, 4, z, stair(TRIM, "west", "top"))
        b.set(30, 4, z, stair(TRIM, "east", "top"))
        b.fill(27, 5, z, 30, 5, z, TRIM)
    for x, hinge in ((27, "east"), (30, "west")):                            # its two leaves, folded open
        b.fill(x, 1, S - 1, x, 3, S - 1, "dark_oak_planks")
        b.fill(x, 1, S - 2, x, 3, S - 2, "dark_oak_planks")
    for z in (20, 24):
        b.set(28, 4, z, "lantern[hanging=true]")


def partition(b, x0, y0, z0, x1, y1, z1):
    """A plaster wall that stops at the roof instead of cutting through the slates."""
    for x, z in rect(x0, z0, x1, z1):
        for y in range(y0, y1 + 1):
            if y < 22 or b.get(x, y, z) == "minecraft:air":
                b.set(x, y, z, "calcite")


def partitions(b):
    for level, y in enumerate(F):
        h = 5 if level == 0 else 4
        for x, z0, z1 in ((11, 19, 26), (22, 19, 26)):
            if not (level == 0 and x == 11):
                partition(b, x, y + 1, z0, x, y + h, z1)
                if level:
                    b.fill(10, y + 1, 23, 10, y + 2, 23, "air")              # through the drum of the dome
                    elements.door(b, x, y + 1, 23, "west", "birch")
        for z in (9, 17):
            if not (level == 0 and z == 17):
                partition(b, 2, y + 1, z, 9, y + h, z)
                if level:
                    b.fill(5, y + 1, 18, 5, y + 2, 18, "air")
                    elements.door(b, 5, y + 1, z, "north", "birch")
    b.fill(23, 1, 27, 25, 1, 27, WALL)
    b.fill(26, 1, 18, 26, 5, 27, YARD)
    b.fill(22, 1, 19, 22, 5, 26, YARD)
    elements.door(b, 26, 1, 22, "east", "dark_oak")


def cafe_room(b):
    for x, z in DEPTH:                                                       # checkered floor
        if DEPTH[(x, z)] >= 1 and z >= 10 and x <= 21:
            b.set(x, 0, z, "polished_deepslate" if (x + z) % 2 else "calcite")
    b.fill(12, 1, 19, 20, 1, 19, "barrel[facing=south]")                     # back bar, along the court wall
    b.fill(12, 2, 19, 18, 4, 19, "dark_oak_planks")
    for x in range(12, 19):
        b.set(x, 2, 19, "brewing_stand" if x % 3 == 0 else "potted_fern" if x % 3 == 1 else "candle[candles=4,lit=true]")
        b.set(x, 3, 19, "bookshelf" if x % 2 else "chiseled_bookshelf[facing=south]")
    b.fill(11, 1, 22, 19, 1, 22, stair("dark_oak", "south", "top"))          # the zinc
    b.fill(11, 2, 22, 19, 2, 22, "stone_pressure_plate")
    b.set(11, 1, 22, "dark_oak_planks")
    b.set(19, 1, 22, "dark_oak_planks")
    b.set(13, 2, 22, "cake")
    b.set(17, 2, 22, "brewing_stand")
    for x in range(12, 19, 2):
        b.set(x, 1, 23, "dark_oak_fence")                                    # bar stools
        b.set(x, 2, 23, "red_carpet")
    for x in (12, 16, 20):                                                   # tables by the south windows
        bistro(b, x, 1, 26, "x", "dark_oak")
    for z in (11, 15):
        bistro(b, 3, 1, z, "z", "dark_oak")
    b.fill(9, 1, 10, 9, 1, 12, stair(RED, "east"))                           # benches against the court wall
    b.fill(9, 1, 16, 9, 1, 17, stair(RED, "east"))
    for z in (11, 17):
        b.set(8, 1, z, "dark_oak_fence")
        b.set(8, 2, z, "white_carpet")
    for x, z in ((5, 23), (4, 23), (6, 23), (5, 22), (5, 24)):
        b.set(x, 1, z, RED + "_planks" if (x, z) == (5, 23) else stair(RED, {(4, 23): "east", (6, 23): "west", (5, 22): "south", (5, 24): "north"}[(x, z)]))
    b.set(5, 2, 23, "flowering_azalea")                                      # a round sofa under the dome's axis
    for x, z in ((5, 20), (5, 26), (9, 24), (13, 24), (17, 24), (21, 24), (5, 11), (5, 15), (13, 20), (18, 20)):
        b.set(x, 5, z, "iron_chain[axis=y]")
        b.set(x, 4, z, "lantern[hanging=true]")


def bistro(b, x, y, z, along, chair):
    """A round table and two chairs facing each other along x or z."""
    b.set(x, y, z, "dark_oak_fence")
    b.set(x, y + 1, z, "white_carpet")
    i, j = (1, 0) if along == "x" else (0, 1)
    b.set(x - i, y, z - j, stair(chair, "west" if i else "north"))
    b.set(x + i, y, z + j, stair(chair, "east" if i else "south"))


def flats(b):
    """Upper storeys: five rooms each, then garrets."""
    plans = {1: ("dining", "living", "library", "kitchen", "bedroom"), 2: ("living", "dining", "bedroom", "kitchen", "bedroom"),
             3: ("living", "dining", "bedroom", "library", "bathroom"), 4: ("bedroom", "workshop", "library", "storage", "bedroom")}
    woods, dyes = {1: "dark_oak", 2: "spruce", 3: "birch", 4: "oak"}, {1: "red", 2: "blue", 3: "green", 4: "yellow"}
    floors = {1: "dark_oak_planks", 2: "spruce_planks", 3: "birch_planks", 4: "spruce_planks"}
    for level, names in plans.items():
        y = F[level] + 1
        for (x, z), d in DEPTH.items():
            if d >= 2:
                b.set(x, y - 1, z, floors[level])
        attic = level == 4
        boxes = ((2, 18, 10, 27), (12, 19, 21, 26), (23, 19, 30, 26), (2, 10, 9, 16), (2, 2, 9, 8))
        for i, (box, name) in enumerate(zip(boxes, names)):
            interiors.furnish(b, *box, y, name, wood=woods[level], accent=dyes[level],
                              hearth=None if attic else ("quartz", "brick", "stone_brick")[level - 1],
                              keep={(2, 26), (3, 25), (4, 24)}, seed=level * 10 + i)
    interiors.furnish(b, 2, 2, 9, 8, 1, "library", wood="dark_oak", accent="green", hearth=None, seed=3)
    interiors.furnish(b, 23, 19, 25, 26, 1, "living", wood="spruce", accent="blue", hearth=None, seed=4)


# --- outside -----------------------------------------------------------------------------------------
def painted_wall(b):
    """An old advertisement on the blind wall: CA / FE over a steaming cup. Read from the east, south on the left."""
    b.fill(E, 2, 18, E, 20, 26, "blue_concrete")
    glyphs = {"C": ("###", "#..", "#..", "#..", "###"), "A": ("###", "#.#", "###", "#.#", "#.#"),
              "F": ("###", "#..", "##.", "#..", "#.."), "E": ("###", "#..", "##.", "#..", "###")}
    for word, y in (("CA", 19), ("FE", 13)):
        for i, letter in enumerate(word):
            for r, row in enumerate(glyphs[letter]):
                for c, dot in enumerate(row):
                    if dot == "#":
                        b.set(E, y - r, 25 - 4 * i - c, "white_concrete")
    for r, row in enumerate(("..o.o..", "#####..", "#######", "#####.#", ".#####.")):
        for c, dot in enumerate(row):
            if dot != ".":
                b.set(E, 7 - r, 25 - c, "white_concrete" if dot == "#" else "light_blue_concrete")


def blind_north_wall(b):
    """Brick flues in the party wall, up to the pots, and the ghost of the house that stood there: its roof line."""
    flues = Material([("bricks", 4), ("mud_bricks", 1)], seed=4)
    for x in (4, 7):
        b.fill(x, 6, 0, x, 23, 0, flues)
    for i in range(6):                                                       # plaster left inside the old gable
        b.fill(i + 2, 1, 0, 11 - i, 4 + 2 * i, 0, YARD)
    for x in (4, 7):
        b.fill(x, 2, 0, x, 14, 0, flues)


def streets(b):
    X0, Z1 = -13, 41
    pave = Material([("smooth_stone", 5), ("polished_andesite", 1)], scale=2.0, seed=8, grain=0.1)
    setts = Material([("cobblestone", 3), ("andesite", 2), ("stone", 2)], scale=3.0, seed=9, grain=0.15)
    slabs = Material([("cobblestone_slab", 3), ("andesite_slab", 2), ("stone_slab", 2)], scale=3.0, seed=9, grain=0.15)
    ground = {}
    for x, z in rect(X0, 0, E, Z1) - set(DEPTH):
        b.fill(x, -2, z, x, -1, z, "stone")
        if x >= 12 and z <= 16:
            if b.get(x, 0, z) == "minecraft:air":
                b.set(x, 0, z, setts)
            ground[(x, z)] = 0
            continue
        edge = min(x + 9, 37 - z)                                            # distance to the kerb, rounded at the corner
        if x < -4 and z > 32:
            edge = 5 - ((x + 4) ** 2 + (z - 32) ** 2) ** 0.5
        if edge >= 0.5:
            b.set(x, 0, z, pave)
            ground[(x, z)] = 0
        elif edge > -0.6:
            b.set(x, 0, z, "stone_bricks")
        else:
            b.set(x, -1, z, "cobblestone")
            b.set(x, 0, z, slabs)
    for x in range(13, 20, 2):                                               # zebra crossing
        b.fill(x, 0, 38, x, 0, Z1, f"{TRIM}_slab[type=bottom]")
    return ground


def lamp(b, x, z):
    b.set(x, 1, z, "polished_blackstone")
    b.fill(x, 2, z, x, 5, z, "polished_blackstone_wall")
    b.fill(x, 6, z, x, 6, z, "polished_blackstone")
    for i, j in ((1, 0), (-1, 0)) if z > S else ((0, 1), (0, -1)):
        b.set(x + i, 6, z + j, "polished_blackstone_slab[type=bottom]")
        b.set(x + i, 5, z + j, "lantern[hanging=true]")
    b.set(x, 7, z, "polished_blackstone_wall")


def morris_column(b, x, z):
    posters = {(0, 1): ("yellow_concrete", "red_concrete"), (0, -1): ("light_blue_concrete", "white_concrete"),
               (1, 0): ("white_concrete", "orange_concrete"), (-1, 0): ("red_concrete", "yellow_concrete")}
    b.fill(x, 1, z, x, 6, z, GREEN)
    for (i, j), (low, high) in posters.items():
        b.set(x + i, 1, z + j, GREEN)
        b.set(x + i, 2, z + j, low)
        b.set(x + i, 3, z + j, high)
        b.set(x + i, 4, z + j, high)
    for c in rect(x - 1, z - 1, x + 1, z + 1) - {(x, z)}:
        b.set(c[0], 5, c[1], f"{GREEN}_slab[type=bottom]")
    b.set(x, 7, z, f"{GREEN}_slab[type=bottom]")


def street_life(b, ground):
    for x, z in ((12, 33), (18, 33), (15, 35), (8, 34), (2, 34), (-3, 32)):
        bistro(b, x, 1, z, "x", "bamboo_mosaic")
    for x, z in ((-5, 13), (-6, 18), (-5, 24)):
        bistro(b, x, 1, z, "z", "bamboo_mosaic")
    for x in (10, 22):                                                       # planters close the terrace
        b.fill(x, 1, 32, x, 1, 34, "spruce_planks")
        b.fill(x, 2, 32, x, 2, 34, "azalea_leaves[persistent=true]")
    morris_column(b, -6, 34 - 4)
    for x, z in ((24, 35), (5, 36), (-8, 10), (-8, 22)):
        lamp(b, x, z)
    for x, z, seed in ((-6, 4, 3), (29, 33, 8)):                             # street trees in their iron grates
        for c in rect(x - 1, z - 1, x + 1, z + 1):
            b.set(c[0], 0, c[1], "coarse_dirt")
        nature.tree(b, x, 1, z, "birch", height=12, leaves="oak", seed=seed)  # pale bark, like a plane tree
    props.bench(b, -3, 1, 2, facing="west", wood="dark_oak", length=2)
    props.crates(b, -2, 1, 7, 3, seed=2)


def court(b, ground):
    b.fill(12, 1, 0, E, 4, 0, PARTY)
    b.fill(E, 1, 0, E, 4, 16, PARTY)
    b.fill(12, 5, 0, E, 5, 0, "stone_brick_slab[type=bottom]")
    b.fill(E, 5, 0, E, 5, 16, "stone_brick_slab[type=bottom]")
    b.fill(20, 0, 5, 26, 0, 10, "stone_bricks")
    b.fill(21, 0, 6, 25, 0, 9, "grass_block")
    nature.tree(b, 23, 1, 7, "cherry", height=10, seed=5)
    props.flower_bed(b, 13, 1, 30, 1, 0, back="north", seed=3)
    props.bench(b, 22, 1, 12, facing="north", wood="dark_oak", length=3)
    props.crates(b, 30, 1, 14, 4, seed=6)
    props.woodpile(b, 13, 1, 9, "north", "oak", 3, 2, seed=1)
    lamp(b, 19, 12)
    for x, z in ((21, 6), (25, 9), (21, 9)):
        b.set(x, 1, z, "fern")


def make_paris_corner():
    b = Build("paris_corner")
    shell(b)
    street_front(b)
    court_front(b)
    mansard(b)
    for x in SOUTH_BAYS[::2]:
        lucarne(b, "south", x)
    for z in WEST_BAYS[::2]:
        lucarne(b, "west", z)
    for x in (20, 28):
        lucarne(b, "north", x)
    lucarne(b, "east", 5)
    dome(b)
    stack(b, 31, 20, 32, 25, 24, 31)
    stack(b, 3, 0, 8, 1, 24, 31)
    stack(b, 17, 22, 18, 25, 27, 31)
    painted_wall(b)
    blind_north_wall(b)
    stair_tower(b)
    shopfront(b)
    partitions(b)
    cafe_room(b)
    flats(b)
    ground = streets(b)
    court(b, ground)
    street_life(b, ground)
    paint.weather(b, WALL, ["bone_block"], seed=2)
    paint.weather(b, YARD, ["bone_block"], seed=3)
    paint.weather(b, PARTY, ["andesite", "stone"], seed=4)
    light.brighten(b)
    physics.mend(b)
    elements.flush_doors(b)                                  # a window with a door is all in glass blocks
    return b


if __name__ == "__main__":
    run(make_paris_corner, "paris_corner")
