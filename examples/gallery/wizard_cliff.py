"""Request: "A wizard's tower at the edge of a cliff with a river below, something impressive."

Choices: the tower does not stand near the cliff, it stands on it: a stack of rock that the river has cut off from
the plateau, 35 blocks above the water. A stone bridge leaps the chasm to a half-timbered hall, the hall leans
against a pale round tower, and the tower wears a crooked violet hat whose tip is the highest point. An alchemist's
turret hangs over the void, a thin one carries a copper armillary sphere, a waterfall drops into the cove behind,
and a stair cut in the rock winds down to a landing stage and a cave of amethyst. Every storey is furnished and can be
reached on foot. Palette: pale stone, dark violet slate, dark oak; amethyst and copper as the only accents.
"""
import math

from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, props, roofs, shapes
from mcbuild.noise import fbm2, hash01, value_noise3 as noise

AIR = "minecraft:air"
TOP = 35                                         # the ground on the stack and on the plateau; the river is at 0
X0, X1, Z0, Z1 = -36, 47, -42, 36                # the plot
F = [36, 42, 48, 54, 60, 68]                     # floors of the tower: entrance, brewery, bedroom, library, study, observatory
EAVES = 76                                       # first layer of the great roof
FLIGHTS = [(100, 36, 42), (195, 42, 48), (290, 48, 54), (20, 54, 60), (110, 60, 68)]     # start angle (east 0, south 90), from, to
SIDES = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
BACK = {"north": "south", "south": "north", "east": "west", "west": "east"}

PALE, ROUGH = "white_wool", "gray_wool"          # placeholders, painted at the end
BOARDS = Material([("dark_oak_planks", 3), ("spruce_planks", 2)], scale=2.5, seed=4, grain=0.15)
FLAGS = Material([("stone_bricks", 4), ("polished_andesite", 2), ("cobblestone", 1)], scale=2.0, seed=5)
PLASTER = Material([("calcite", 5), ("white_concrete", 2)], scale=3.0, seed=6)


def HAT(x, y, z):
    """Violet felt, with a seam of dark slate every seven rows."""
    return "deepslate_tiles" if (y - EAVES) % 7 == 0 else "blue_terracotta"


# ---------------------------------------------------------------- geometry

def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def disc(r, cx=0, cz=0):
    n = int(r) + 2
    return {(cx + x, cz + z) for x in range(-n, n + 1) for z in range(-n, n + 1) if x * x + z * z <= (r + 0.5) ** 2}


def rim(r, cx=0, cz=0):
    """The outer cells of a disc."""
    cells = disc(r, cx, cz)
    return sorted((x, z) for x, z in cells if any((x + i, z + k) not in cells for i, k in SIDES.values()))


def ring(r):
    """The outer cells of a disc in walking order, each one beside the next: the path of a stair."""
    cells = disc(r)
    edge = [c for c in cells if any((c[0] + i, c[1] + k) not in cells for i in (-1, 0, 1) for k in (-1, 0, 1))]
    return sorted(edge, key=lambda c: math.atan2(c[1], c[0]) % (2 * math.pi))


def inward(x, z):
    if abs(x) >= abs(z):
        return "west" if x > 0 else "east"
    return "north" if z > 0 else "south"


def heading(a, c):
    return next(f for f, d in SIDES.items() if d == (c[0] - a[0], c[1] - a[1]))


# ---------------------------------------------------------------- the land

FALL_T = -21                                     # where the stream falls, along the cliff


def across(x, z):
    """(d, t): d grows from the river to the plateau (north-east), t runs along the cliff (to the south-east)."""
    return (x - z) / math.sqrt(2), (x + z) / math.sqrt(2)


def edge(t):
    """d of the rim of the plateau: a cove behind the stack, closed by two headlands."""
    side = smooth((-t - 13) / 20) * 19 if t < 0 else smooth((t - 20) / 16) * 17
    return 24 - side


def cliff(d, height, x, z, seed=0):
    """From `height` at d = 0 down to 0: three walls of uneven height with ledges between them, then fallen rock."""
    def n(size, k):
        return min(1.0, max(0.0, 1.7 * (noise(x, 0, z, size, seed + k) - 0.5) + 0.5))
    d -= 3.4 * (n(8, 11) - 0.35) + 1.2 * (n(3, 12) - 0.5)
    if d <= 0:
        return height
    high, low = height * (0.58 + 0.3 * n(13, 13)), height * (0.16 + 0.34 * n(11, 14))
    wide1, wide2 = 3.6 * n(9, 15) ** 1.5, 4.2 * n(9, 16) ** 1.5
    for top, bottom, wall, ledge in ((height, high, 1.2, wide1), (high, low, 1.6, wide2), (low, 3.2, 1.2, 1.0)):
        if d < wall:
            return top + (bottom - top) * smooth(d / wall)
        d -= wall
        if d < ledge:
            return bottom - 0.5 * d
        d -= ledge
    return 3.2 - 0.9 * d - 1.5 * n(4, 17)


def from_stack(x, z):
    """Distance to the spine of the stack, from under the tower to the head of the bridge."""
    return math.hypot(x - min(13, max(0, x)), z)


def winding_stair():
    """{cell: (y, facing)} of the stair cut in the rock, from the forecourt round the south and west of the stack."""
    pts, n = [], 400
    run = 17 + math.pi * 0.52 * 13
    for i in range(n + 1):
        s = i / n
        r, along = 10.6 + 4.2 * s, s * run
        if along < 17:
            pts.append((17 - along, r))
        else:
            a = math.pi / 2 + (along - 17) / 13
            pts.append((r * math.cos(a), r * math.sin(a)))
    cells = []
    for x, z in pts:
        c = (round(x), round(z))
        if not cells:
            cells.append(c)
        elif c != cells[-1]:
            px, pz = cells[-1]
            if c[0] != px and c[1] != pz:
                cells.append((c[0], pz))
            cells.append(c)
    cells = list(dict.fromkeys(cells))
    drop, out, y = TOP - 1, {}, TOP
    flats = len(cells) - 1 - drop                                     # the cells left over are landings
    rest = {round((k + 1) * len(cells) / (flats + 1)) for k in range(flats)} if flats > 0 else set()
    for i, c in enumerate(cells):
        flat = i == 0 or i in rest or y <= 1
        if not flat:
            y -= 1
        out[c] = (y, None if flat else heading(c, cells[i - 1]))
    return out


STAIR = winding_stair()


def height(x, z):
    d, t = across(x, z)
    stack = from_stack(x, z) - 10
    river = -25 + 3 * math.sin(t / 10)
    shore = river - 8 - d - 2.5 * (noise(x, 0, z, 7, 3) - 0.5)            # > 0 on the far bank
    if shore > 0:
        low = min(0.5 + shore * 0.45, 4.5) + 3 * (fbm2(x, z, 14, seed=5) - 0.5) * min(1, shore / 4)
        return max(0, round(low))
    bed = -1.4 - 2.6 * smooth(min(-shore, 6) / 6) + 1.2 * (noise(x, 1, z, 5, 5) - 0.5)
    back = edge(t)
    fall = abs(t - FALL_T - (1.5 * math.sin(d / 5) if d > back + 2 else 0))
    if fall < 2.6 and back - 3 < d:                                       # the stream and its chute
        return -3 if d < back else TOP - 2 if fall < 1.9 else TOP
    level = min(smooth((fall - 3) / 7), smooth((math.hypot(x - 38, z) - 7) / 8), smooth((d - back - 4) / 12))
    plateau = TOP + level * 3.4 * (0.3 + fbm2(x, z, 18, seed=8)) - 13 * smooth((d - 39) / 26)      # and down to the woods behind
    if from_stack(x, z) <= 10.2:
        return TOP
    h = max(bed, cliff(stack, TOP, x, z), cliff(back - d, plateau, x, z, 40))
    near = min(STAIR, key=lambda c: (c[0] - x) ** 2 + (c[1] - z) ** 2)
    gap = math.dist(near, (x, z))
    if gap <= 5:                                                          # the ledge that carries the stair
        y = STAIR[near][0]
        outer = from_stack(x, z) >= from_stack(*near)
        if gap <= 2.3 and outer or gap <= 1.5:
            h = y if outer or gap == 0 else max(y, h)
        elif outer:
            h = max(min(h, y), y - 7 * (gap - 2.2) ** 1.1)
    fx, fz = list(STAIR)[-1]
    if fx - 22 < x < fx - 2 and -4 < z - fz < 7 and h < 9:                # deep water at the landing stage
        h = min(h, -3)
    return round(h)


def strata(x, y, z):
    beds = ("stone", "andesite", "stone", "tuff", "stone", "andesite", "tuff")
    lift = 7 * noise(x, 0, z, 15.0, 21) + 1.4 * noise(x, y, z, 3.0, 22)
    return "minecraft:" + beds[int((y + lift) // 3) % len(beds)]


def land(b):
    ground = nature.terrain(b, X0, Z0, X1, Z1, -5, 0, heightmap=height, depth=2, fill=strata)
    nature.rock_slopes(b, ground, rock=strata, seed=3)
    for (x, z), y in ground.items():
        patch = noise(x, 7, z, 6, 12)
        if y < 0:
            b.set(x, y, z, "sand" if patch > 0.62 else "gravel" if patch > 0.35 else "stone")
            b.fill(x, y + 1, z, x, 0, z, "water")
            if y < -1 and patch > 0.5 and hash01(x, 8, z, 1) < 0.35:
                b.set(x, y + 1, z, "seagrass")
        elif y == 0 and patch > 0.5:
            b.set(x, y, z, "sand" if patch > 0.62 else "gravel")
            b.set(x, y - 1, z, "stone")
        d, t = across(x, z)
        if y == TOP - 2 and d > edge(t) - 1 and abs(t - FALL_T) < 5:      # the stream on the plateau
            b.set(x, y, z, "gravel" if patch > 0.4 else "clay")
            b.set(x, y + 1, z, "water")
        elif y == TOP and d > edge(t) and abs(t - FALL_T) < 6 and "grass" not in b.get(x, y, z):      # its banks
            b.set(x, y, z, "grass_block")
            b.set(x, y - 1, z, "dirt")
        elif y <= -3 and edge(t) - 1.8 <= d < edge(t) and abs(t - FALL_T) < 2.6:
            b.fill(x, 1, z, x, TOP - 1, z, "water[level=8]")
    return ground


def erode(b, ground):
    """What a heightmap cannot give: hollows and overhangs in the cliffs, then creepers hanging from the ledges."""
    quiet = {(x + i, z + k) for x, z in STAIR for i in range(-3, 4) for k in range(-3, 4)}
    rock = [(x, z) for x, z in ground if (x, z) not in quiet and X0 < x < X1 and Z0 < z < Z1
            and min(ground[(x + i, z + k)] for i, k in SIDES.values()) < ground[(x, z)] - 3
            and abs(across(x, z)[1] - FALL_T) > 4]
    for depth in (0, 1):
        gone = []
        for x, z in rock:
            for y in range(4, ground[(x, z)] - 2):
                if noise(x, y * 1.7, z, 5.0, 61) > 0.6 + 0.07 * depth and b.get(x, y, z) != AIR and \
                        any(b.get(x + i, y, z + k) == AIR for i, k in SIDES.values()):
                    gone.append((x, y, z))
        for c in gone:
            b.set(*c, "air")
    for (x, z), y in ground.items():
        if "grass" not in b.get(x, y, z) or y < 8 or noise(x, y, z, 5.0, 62) < 0.5:
            continue
        for f, (i, k) in SIDES.items():
            cell, long = (x + i, z + k), int(2 + 7 * hash01(x, y, z, 63))
            if cell not in ground or ground[cell] > y - 4 or cell in quiet or hash01(x, 1, z, 64) > 0.7:
                continue
            for yy in range(y, y - long, -1):
                if b.get(cell[0], yy, cell[1]) != AIR:
                    break
                b.set(cell[0], yy, cell[1], f"vine[{BACK[f]}=true]")


# ---------------------------------------------------------------- the tower

def courses(b, r, y, family="deepslate_tile", half="top", cx=0, cz=0, gaps=False):
    """A ring of stairs round a wall: a cornice (half="top") or a sloping plinth (half="bottom")."""
    for x, z in rim(r, cx, cz):
        if not (gaps and (x + z) % 2) and b.get(x, y, z) == AIR:
            b.set(x, y, z, f"{family}_stairs[facing={inward(x - cx, z - cz)},half={half}]")


def shaft(b):
    shapes.cylinder(b, 0, 0, TOP - 4, TOP + 1, 8, ROUGH)
    shapes.cylinder(b, 0, 0, TOP + 2, TOP + 5, 7, ROUGH, hollow=True)
    shapes.cylinder(b, 0, 0, TOP + 2, F[5] - 1, 6, PALE, hollow=True)
    courses(b, 8, TOP + 2, "stone_brick", "bottom")
    courses(b, 7, TOP + 6, "stone_brick", "bottom")
    shapes.cylinder(b, 0, 0, F[0] + 1, F[5] + 7, 5, "air")
    for y in F[1:5]:
        courses(b, 7, y, "polished_andesite")
    # the head, two blocks wider, on two rows of corbels
    courses(b, 7, F[5] - 2, "deepslate_tile", gaps=True)
    shapes.cylinder(b, 0, 0, F[5] - 1, F[5] - 1, 7, "deepslate_tiles", hollow=True)
    courses(b, 8, F[5] - 1, "deepslate_tile", gaps=True)
    shapes.cylinder(b, 0, 0, F[5], F[5], 8, "deepslate_tiles")
    shapes.cylinder(b, 0, 0, F[5] + 1, EAVES - 1, 8, PALE, hollow=True)
    courses(b, 9, EAVES - 1, "deepslate_tile")


def hat(b):
    """A witch's hat: a wide brim, a steep cone, and a tip that leans over towards the waterfall."""
    n = 34

    def layer(k):
        t = k / (n - 1)
        r = 8.6 * (1 - t) ** 1.12 + 2.6 * max(0.0, 1 - t / 0.17) ** 2
        lean = 7.5 * max(0.0, t - 0.25) ** 2 / 0.5625
        return disc(max(0.35, r), -round(lean * 0.75), -round(lean * 0.66))

    for k in range(n):
        here, above = layer(k), layer(k + 1) if k + 1 < n else set()
        deep = {c for c in above if all((c[0] + i, c[1] + j) in above for i in (-2, 0, 2) for j in (-2, 0, 2))}
        for x, z in here - (deep if k < 24 else set()):
            b.set(x, EAVES + k, z, HAT)
    for x, z in rim(10.6):                                                # the brim ends in a thin edge
        b.set(x, EAVES, z, "deepslate_tile_slab[type=top]")
    for k in (5, 6):                                                      # the hat band
        cells = layer(k)
        for x, z in cells:
            if any((x + i, z + j) not in cells for i, j in SIDES.values()):
                b.set(x, EAVES + k, z, "waxed_cut_copper" if k == 5 else "waxed_copper_block")
    tip = layer(n - 1)
    x, z = sorted(tip)[len(tip) // 2]
    b.set(x, EAVES + n, z, "amethyst_block")
    b.set(x, EAVES + n + 1, z, "lightning_rod[facing=up]")


def lucarnes(b):
    """Four small gabled windows in the hat."""
    y, r = EAVES + 7, 7
    for f, (dx, dz) in SIDES.items():
        px, pz = -dz, dx                                                  # along the wall
        for out in range(3, r + 1):
            for u in (-1, 1):
                x, z = dx * out + px * u, dz * out + pz * u
                b.fill(x, y, z, x, y + 1, z, "deepslate_tiles")
                b.set(x, y + 2, z, f"deepslate_tile_stairs[facing={heading((px * u, pz * u), (0, 0))},half=bottom]")
            b.fill(dx * out, y, dz * out, dx * out, y + 1, dz * out, "air")
            b.set(dx * out, y + 2, dz * out, "deepslate_tiles")
            b.set(dx * out, y + 3, dz * out, "deepslate_tile_slab[type=bottom]")
        b.fill(dx * r, y, dz * r, dx * r, y + 1, dz * r, "magenta_stained_glass")
        b.set(dx * r, y - 1, dz * r, "deepslate_tiles")


def lancet(b, x, y, z, f, tall=3):
    """A narrow violet window between stone jambs, under a pointed hood."""
    dx, dz = SIDES[f]
    px, pz = -dz, dx
    elements.window(b, x, y, z, f, height=tall, glass="purple_stained_glass_pane", sill="polished_andesite")
    for u in (-1, 1):
        for k in range(tall):
            b.set(x + px * u, y + k, z + pz * u, "stone_bricks")
        b.set(x + dx + px * u, y + tall, z + dz + pz * u,
              f"deepslate_tile_stairs[facing={heading((px * u, pz * u), (0, 0))},half=bottom]")
    b.set(x + dx, y + tall, z + dz, f"deepslate_tile_stairs[facing={BACK[f]},half=top]")
    b.set(x + dx, y + tall + 1, z + dz, "deepslate_tile_slab[type=bottom]")


def tower_windows(b):
    for f, y in (("south", 43), ("south", 49), ("south", 55), ("north", 43), ("north", 50), ("north", 56), ("north", 62)):
        dx, dz = SIDES[f]
        lancet(b, dx * 6, y, dz * 6, f)
    for f, (dx, dz) in SIDES.items():                                     # the observatory: a three-light window a side
        px, pz = -dz, dx
        for u in (-1, 0, 1):
            x, z = dx * 8 + px * u, dz * 8 + pz * u
            b.fill(x, F[5] + 2, z, x, F[5] + (5 if u else 6), z, "purple_stained_glass_pane")
            b.set(x + dx, F[5] + 1, z + dz, f"polished_andesite_stairs[facing={BACK[f]},half=top]")
        for u in (-2, 2):
            b.fill(dx * 8 + px * u, F[5] + 1, dz * 8 + pz * u, dx * 8 + px * u, EAVES - 2, dz * 8 + pz * u, "stone_bricks")
        for u in (-1, 1):
            b.set(dx * 8 + px * u, F[5] + 6, dz * 8 + pz * u,
                  f"stone_brick_stairs[facing={heading((0, 0), (px * u, pz * u))},half=top]")
    for x, z in ((-6, -6), (-6, 6), (6, -6)):                             # and single lights between them
        b.fill(x, F[5] + 3, z, x, F[5] + 5, z, "magenta_stained_glass")


def inner_stairs(b):
    """Floors and the stair that climbs along the wall, one flight a storey. Returns its cells."""
    way = ring(5)
    used = set()
    for y in F:
        for x, z in disc(7 if y == F[5] else 5):
            b.set(x, y, z, (FLAGS if y == F[0] else BOARDS))
    for start, low, high in FLIGHTS:
        first = min(range(len(way)), key=lambda i: abs((math.degrees(math.atan2(way[i][1], way[i][0])) - start + 180) % 360 - 180))
        for k in range(high - low):
            c, after = way[(first + k) % len(way)], way[(first + k + 1) % len(way)]
            y, up = low + 1 + k, heading(way[(first + k) % len(way)], way[(first + k + 1) % len(way)])
            b.fill(c[0], y + 1, c[1], c[0], y + 3, c[1], "air")
            b.set(c[0], y, c[1], f"dark_oak_stairs[facing={up},half=bottom]")
            if y - 1 > low:                                               # carried by an inverted step
                b.set(c[0], y - 1, c[1], f"dark_oak_stairs[facing={BACK[up]},half=top]")
            used.add(c)
            if y + 3 >= high and k < high - low - 1:                      # a rail round the well
                for i, j in SIDES.values():
                    n = (c[0] + i, c[1] + j)
                    if n in disc(7 if high == F[5] else 5) and n not in way:
                        b.set(n[0], high + 1, n[1], "dark_oak_fence")
    return used


# ---------------------------------------------------------------- the two turrets

def corbel(b, cx, cz, r, y, depth):
    """A cone upside down, under a turret that hangs in the air."""
    for k in range(depth):
        shapes.cylinder(b, cx, cz, y - k, y - k, max(0.0, r * (1 - k / depth) ** 0.8), "deepslate_tiles" if k % 3 == 0 else PALE)


def alchemist(b):
    """The western turret, over the river: the laboratory."""
    cx, y = -9, F[2]
    inside = disc(5)
    for k in range(9):                                                    # the corbel, kept out of the tower
        for x, z in disc(max(0.0, 4 * (1 - k / 9) ** 0.8), cx, 0):
            if (x, z) not in inside:
                b.set(x, y - k, z, "deepslate_tiles" if k % 3 == 0 else PALE)
    for x, z in rim(3, cx, 0):
        if (x, z) not in inside:
            b.fill(x, y + 1, z, x, y + 6, z, PALE)
    courses(b, 4, y + 6, "deepslate_tile", cx=cx)
    for x, z in disc(2, cx, 0):
        b.fill(x, y + 1, z, x, y + 6, z, "air")
        b.set(x, y, z, BOARDS)
    for k in range(14):
        t = k / 13
        for x, z in disc(max(0.0, 4.1 * (1 - t) + 1.2 * max(0, 1 - t / 0.3) ** 2), cx, 0):
            if (x, z) not in disc(6):
                b.set(x, y + 7 + k, z, HAT)
    b.set(cx, y + 21, 0, "lightning_rod[facing=up]")
    b.fill(-7, y + 1, 0, -5, y + 3, 0, "air")
    b.fill(-7, y, 0, -5, y, 0, "dark_oak_planks")
    for x, z, f in ((cx - 3, 0, "west"), (cx, 3, "south"), (cx, -3, "north")):
        elements.window(b, x, y + 2, z, f, height=3, glass="purple_stained_glass_pane", sill="polished_andesite")
    b.set(cx - 2, y + 1, -1, "brewing_stand[has_bottle_0=true,has_bottle_1=true,has_bottle_2=false]")
    b.set(cx - 2, y + 1, 0, "barrel[facing=up]")
    b.set(cx - 2, y + 2, 0, "potted_warped_fungus")
    b.set(cx - 2, y + 1, 1, "barrel[facing=up]")
    b.set(cx - 2, y + 2, 1, "candle[candles=3,lit=true]")
    b.fill(cx - 1, y + 1, 2, cx - 1, y + 2, 2, "bookshelf")
    b.set(cx - 1, y + 1, -2, "water_cauldron[level=3]")
    b.set(cx + 1, y + 1, -2, "chest[facing=south]")
    b.set(cx, y + 6, 0, "lantern[hanging=true]")


SX, SZ, DECK = 8, 7, 86                          # the turret of the sphere: its axis and its open deck


def astronomer(b):
    """The thin turret: a ladder from the observatory to an open deck, under an armillary sphere of copper."""
    corbel(b, SX, SZ, 2, F[5] - 1, 8)
    shapes.cylinder(b, SX, SZ, F[5], DECK, 2, PALE)
    for y in (F[5], EAVES + 1, DECK - 4):
        courses(b, 3, y, "polished_andesite", cx=SX, cz=SZ)
    shapes.cylinder(b, SX, SZ, F[5] + 1, DECK, 1, "air")
    shapes.cylinder(b, SX, SZ, F[5], F[5], 1, BOARDS)
    courses(b, 3, DECK - 1, "deepslate_tile", cx=SX, cz=SZ)
    for x, z in disc(3, SX, SZ):
        b.set(x, DECK, z, "deepslate_tiles")
    for x, z in rim(3, SX, SZ):
        b.set(x, DECK + 1, z, "polished_deepslate_wall")
    for y in range(F[5] + 1, DECK + 1):
        b.set(SX + 1, y, SZ, "ladder[facing=west]")
    for x, z in ((5, 5), (6, 5), (6, 6), (7, 6)):                         # the way through the wall
        b.fill(x, F[5] + 1, z, x, F[5] + 3, z, "air")
        b.set(x, F[5], z, "dark_oak_planks")
    for f, (dx, dz) in (("south", (0, 1)), ("east", (1, 0))):
        for y in (F[5] + 5, F[5] + 11):
            if f == "south":
                b.fill(SX + dx * 2, y, SZ + dz * 2, SX + dx * 2, y + 1, SZ + dz * 2, "purple_stained_glass_pane")
    # the sphere: three rings round a crystal
    cy, r = DECK + 7, 4
    b.fill(SX, DECK + 1, SZ, SX, DECK + 2, SZ, "polished_deepslate_wall")
    for u, v in rim(r):
        b.set(SX + u, cy, SZ + v, "waxed_oxidized_cut_copper")
    for u, v in rim(r):
        b.set(SX + u, cy + v, SZ, "waxed_cut_copper")
        b.set(SX, cy + v, SZ + u, "waxed_cut_copper")
    b.fill(SX, DECK + 4, SZ, SX, cy + r - 1, SZ, "iron_chain[axis=y]")
    b.fill(SX, cy - 1, SZ, SX, cy + 1, SZ, "amethyst_block")
    b.set(SX, cy, SZ, "sea_lantern")
    for f, (dx, dz) in SIDES.items():
        b.set(SX + dx, cy + 1, SZ + dz, f"amethyst_cluster[facing={f}]")
        b.set(SX + dx, cy - 1, SZ + dz, f"amethyst_cluster[facing={f}]")
    b.set(SX, cy + r + 1, SZ, "lightning_rod[facing=up]")


# ---------------------------------------------------------------- the hall

HX1, HZ = 18, 4                                  # its east end, half its width


def hall(b):
    y0, y1 = F[0], F[1]
    b.fill(7, TOP - 4, -HZ - 1, HX1 + 1, TOP, HZ + 1, ROUGH)
    b.fill(7, y0, -HZ, HX1, y0, HZ, ROUGH)
    b.fill(7, y0 + 1, -HZ, HX1, y1 - 1, HZ, ROUGH)
    b.fill(8, y0, -HZ + 1, HX1 - 1, y0, HZ - 1, BOARDS)
    b.fill(8, y0 + 1, -HZ + 1, HX1 - 1, y1 - 1, HZ - 1, "air")
    # the timbered storey, one block out on the three free sides
    elements.timber_frame(b, 7, -HZ - 1, HX1 + 1, HZ + 1, y1, y1 + 5, "dark_oak", PLASTER, step=4)
    b.fill(8, y1 + 1, -HZ, HX1, y1 + 5, HZ, "air")
    b.fill(8, y1, -HZ, HX1, y1, HZ, BOARDS)
    for x in range(9, HX1 + 1, 2):
        for z, f in ((-HZ - 1, "south"), (HZ + 1, "north")):
            b.set(x, y1 - 1, z, f"dark_oak_stairs[facing={f},half=top]")
    for z in range(-HZ, HZ + 1, 2):
        b.set(HX1 + 1, y1 - 1, z, "dark_oak_stairs[facing=west,half=top]")
    roofs.pitched(b, 7, -HZ - 1, HX1 + 1, HZ + 1, y1 + 6, "deepslate_tile", ridge="x", pitch="steep", trim="dark_oak",
                  gable_fill=PLASTER, gable_frame="dark_oak")
    for x in (11, 15):                                                    # windows, both storeys
        for z, f in ((-HZ, "north"), (HZ, "south")):
            elements.window(b, x, y0 + 2, z, f, height=3, glass="purple_stained_glass_pane", sill="stone_brick")
    for x in (9, 13, 17):
        for z, f in ((-HZ - 1, "north"), (HZ + 1, "south")):
            elements.window(b, x, y1 + 2, z, f, height=2, sill="dark_oak", shutters="spruce")
    for z in (-3, 1):
        elements.window(b, HX1 + 1, y1 + 2, z, "east", height=2, width=2, sill="dark_oak")
    for z in (-2, 2):
        elements.window(b, HX1 + 1, y1 + 8, z, "east", height=2, sill="dark_oak")
    elements.door(b, HX1, y0 + 1, 0, "east", wood="dark_oak", step="stone_brick")
    for z in (-1, 1):
        b.fill(HX1, y0 + 1, z, HX1, y0 + 3, z, "stone_bricks")
        b.set(HX1 + 1, y0 + 4, z * 3, "lantern[hanging=true]")
        b.set(HX1 + 1, y0, z, "stone_brick_stairs[facing=west,half=bottom]")
    b.set(HX1, y0 + 3, 0, "chiseled_stone_bricks")
    roofs.dormer(b, 13, y1 + 7, HZ + 1, "south", "deepslate_tile", PLASTER, trim="dark_oak")
    roofs.dormer(b, 13, y1 + 7, -HZ - 1, "north", "deepslate_tile", PLASTER, trim="dark_oak")
    elements.chimney(b, 16, -2, y1 + 10, y1 + 19, spec=Material(["stone_bricks", "cobblestone"]), smoke=True)


# ---------------------------------------------------------------- bridge, landing stage, cave

BX0, BX1 = 23, 35


def bridge(b, ground):
    mid, half = (BX0 + BX1) / 2, (BX1 - BX0) / 2
    posts = (BX0 - 1, round(mid) - 3, round(mid) + 3, BX1 + 1)
    for x in range(BX0 - 1, BX1 + 2):
        u = (x - mid) / (half + 0.5)
        under = round(TOP - 2 - 9 * (1 - math.sqrt(1 - u * u))) if abs(u) < 1 else None
        for z in range(-2, 3):
            for y in range(TOP - 12 if under is None else under, TOP):
                if b.get(x, y, z) == AIR:
                    b.set(x, y, z, "stone_bricks" if y == under else ROUGH)
            b.set(x, TOP, z, FLAGS)
            b.fill(x, TOP + 1, z, x, TOP + 4, z, "air")
        for z, f in ((-3, "south"), (3, "north")):                         # a cornice carries the parapet
            if b.get(x, TOP, z) == AIR:
                b.set(x, TOP, z, f"stone_brick_stairs[facing={f},half=top]")
        for z in (-2, 2):
            if x in posts:
                b.fill(x, TOP + 1, z, x, TOP + 2, z, "stone_bricks")
                b.set(x, TOP + 3, z, "polished_deepslate_wall")
                b.set(x, TOP + 4, z, "lantern[hanging=false]")
            else:
                b.set(x, TOP + 1, z, "stone_brick_wall")


def rock_stair(b):
    """Oak steps on their ledge, two wide, with a rail on the side of the void. Returns the foot."""
    cells = list(STAIR)
    stone = Material([("stone_bricks", 2), ("cobblestone", 2), ("mossy_cobblestone", 1)], scale=2.5, seed=9)
    steps, n = {}, 0
    for c in cells:                                                       # the outer lane follows its neighbour
        ox, oz = (-1 if c[0] < 0 else 0), (1 if c[1] > 0 else -1)
        for o in (c, (c[0], c[1] + oz), (c[0] + ox, c[1])):
            if o == c or o not in STAIR and from_stack(*o) > from_stack(*c):
                steps.setdefault(o, STAIR[c]) if o != c else steps.update({c: STAIR[c]})
    for (x, z), (y, up) in steps.items():
        b.fill(x, y + 1, z, x, y + 3, z, "air")
        b.set(x, y, z, f"spruce_stairs[facing={up},half=bottom]" if up else "spruce_planks")
        b.fill(x, y - 2, z, x, y - 1, z, stone)
    rail = {}
    for (x, z), (y, up) in steps.items():
        for i, k in SIDES.values():
            o = (x + i, z + k)
            if o not in steps and from_stack(*o) > from_stack(x, z) and y > 2:
                rail[o] = max(y, rail.get(o, 0))
    for (x, z), y in sorted(rail.items(), key=lambda r: (r[1], r[0])):
        b.fill(x, y - 3, z, x, y, z, stone)
        b.fill(x, y + 1, z, x, y + 3, z, "air")
        b.set(x, y + 1, z, "dark_oak_fence")
        n += 1
        if n % 8 == 3:
            b.set(x, y + 2, z, "dark_oak_fence")
            b.set(x, y + 3, z, "lantern[hanging=false]")
    return cells[-1]


def landing(b, ground, foot):
    """A landing stage on piles with a rowing boat, at the foot of the stair."""
    fx, fz = foot
    x0, x1, z0, z1 = fx - 10, fx, fz - 1, fz + 1
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b.fill(x, 2, z, x, 5, z, "air")
            b.set(x, 1, z, "spruce_planks" if hash01(x, 0, z, 4) < 0.7 else "dark_oak_planks")
            if x in (x0, x0 + 4, x0 + 8) and z != fz:
                b.fill(x, ground[(x, z)], z, x, 1, z, "stripped_spruce_log[axis=y]")
                b.set(x, 2, z, "spruce_fence")
    b.set(x0, 3, z0, "lantern[hanging=false]")
    b.set(x0 + 8, 3, z1, "lantern[hanging=false]")
    b.set(x0 + 5, 2, z0, "barrel[facing=up]")
    b.set(x0 + 6, 2, z0, "barrel[facing=south]")
    x, z = x0 + 1, z1 + 1                                                 # the boat
    for i in range(1, 5):
        for dz, face in ((0, "south"), (2, "north")):
            b.set(x + i, 0, z + dz, f"spruce_stairs[facing={face},half=top,waterlogged=true]")
            b.set(x + i, 1, z + dz, "dark_oak_slab[type=bottom]")
        b.set(x + i, 0, z + 1, "spruce_slab[type=top]" if i in (2, 4) else "spruce_slab[type=bottom]")
    for i, face in ((0, "east"), (5, "west")):
        b.set(x + i, 0, z + 1, f"spruce_stairs[facing={face},half=top,waterlogged=true]")
        b.set(x + i, 1, z + 1, "dark_oak_slab[type=bottom]")
    b.set(x + 4, 1, z + 1, "lantern[hanging=false]")


def cave(b, foot):
    """A geode in the foot of the stack, open towards the landing stage."""
    cx, cy, cz = -4, 4, foot[1]
    for x in range(foot[0], cx + 9):
        for y in range(1, cy + 7):
            for z in range(cz - 7, cz + 8):
                q = math.sqrt(((x - cx) / 6) ** 2 + ((y - cy) / 4.3) ** 2 + ((z - cz) / 5) ** 2) + 0.12 * (noise(x, y, z, 3, 31) - 0.5)
                tunnel = x < cx and abs(z - cz) <= 1.6 and 2 <= y <= 4 + (z == cz)
                if tunnel or q < 1 and y >= 2:
                    b.set(x, y, z, "air")
                elif b.get(x, y, z) in (AIR, "minecraft:water"):
                    continue
                elif q < 1.22:
                    b.set(x, y, z, "amethyst_block" if noise(x, y, z, 2.5, 32) > 0.38 else "calcite")
                elif q < 1.4 and x > foot[0] + 3:
                    b.set(x, y, z, "smooth_basalt")
                if tunnel and y == 2 and "planks" not in b.get(x, 1, z):
                    b.set(x, 1, z, "smooth_basalt")
    for x in range(cx - 5, cx + 7):                                       # clusters on the crystal, off the path
        for y in range(2, cy + 6):
            for z in range(cz - 6, cz + 7):
                if b.get(x, y, z) != AIR or abs(z - cz) <= 1 and y < 5 or hash01(x, y, z, 34) > 0.3:
                    continue
                for f, d in (("up", (0, -1, 0)), ("down", (0, 1, 0)), ("east", (-1, 0, 0)), ("west", (1, 0, 0)), ("south", (0, 0, -1)), ("north", (0, 0, 1))):
                    if b.get(x + d[0], y + d[1], z + d[2]) == "minecraft:amethyst_block":
                        b.set(x, y, z, f"amethyst_cluster[facing={f}]")
                        break
    b.fill(cx + 3, 2, cz, cx + 3, 4, cz, "amethyst_block")                # its heart: a crystal as tall as the wizard
    b.set(cx + 3, 3, cz, "sea_lantern")
    b.set(cx + 3, 5, cz, "amethyst_cluster[facing=up]")
    for dx, dz in SIDES.values():
        b.set(cx + 3 + dx, 2, cz + dz, "amethyst_block")
        b.set(cx + 3 + dx, 3, cz + dz, "amethyst_cluster[facing=up]")


def balcony(b):
    """In front of the study, over the river."""
    y = F[4]
    for x in range(-2, 3):
        b.set(x, y, 7, "polished_andesite")
    elements.balcony(b, 0, y, 6, "south", 5, 3, "polished_andesite", "dark_oak_fence")
    for x in (-2, 0, 2):
        b.set(x, y - 1, 7, "stone_bricks")
        b.set(x, y - 1, 8, "stone_brick_stairs[facing=north,half=top]")
        b.set(x, y - 2, 7, "stone_brick_stairs[facing=north,half=top]")
    elements.door(b, 0, y + 1, 6, "south", wood="dark_oak")
    for x in (-1, 1):
        b.fill(x, y + 1, 6, x, y + 3, 6, "stone_bricks")
    b.set(0, y + 3, 6, "chiseled_stone_bricks")


def masses(b):
    ground = land(b)
    erode(b, ground)
    shaft(b)
    hat(b)
    lucarnes(b)
    hall(b)
    tower_windows(b)
    used = inner_stairs(b)
    for y in F[:2]:                                                       # the ways from the hall into the tower
        b.fill(5, y + 1, 0, 8, y + 3, 0, "air")
        b.fill(5, y, 0, 8, y, 0, "dark_oak_planks")
    alchemist(b)
    astronomer(b)
    balcony(b)
    bridge(b, ground)
    foot = rock_stair(b)
    landing(b, ground, foot)
    cave(b, foot)
    return ground, used, foot


# ---------------------------------------------------------------- inside

def against(b, y, angle, *stack, r=5):
    """A pile of blocks against the round wall, at an angle (east 0, south 90). {in} and {out}: its directions."""
    way = [c for c in ring(r) if b.get(c[0], y + 1, c[1]) == AIR and b.get(c[0], y, c[1]).endswith(("planks", "bricks", "andesite", "cobblestone", "tiles"))]
    x, z = min(way, key=lambda c: abs((math.degrees(math.atan2(c[1], c[0])) - angle + 180) % 360 - 180))
    face = inward(x, z)
    for k, block in enumerate(stack):
        b.set(x, y + 1 + k, z, block.replace("{in}", face).replace("{out}", BACK[face]))


def rug(b, y, r, inner, outer):
    for x, z in disc(r):
        if b.get(x, y + 1, z) == AIR and b.get(x, y, z) != AIR and "stairs" not in b.get(x, y, z):
            b.set(x, y + 1, z, (outer if (x, z) in rim(r) else inner) + "_carpet")


def furniture(b):
    shelf = ("bookshelf",) * 3
    y = F[0]                                                              # the entrance: coats, stores, the mail
    for a in (205, 217, 230):
        against(b, y, a, "barrel[facing=up]", "barrel[facing={in}]")
    against(b, y, 245, "chest[facing={in}]")
    against(b, y, 300, "dark_oak_stairs[facing={out},half=bottom]")
    against(b, y, 312, "dark_oak_stairs[facing={out},half=bottom]")
    against(b, y, 50, "lectern[facing={in},has_book=false]")
    against(b, y, 72, "dark_oak_planks", "potted_fern")
    rug(b, y, 2, "purple", "gray")

    y = F[1]                                                              # the brewery
    against(b, y, 300, "smoker[facing={in},lit=true]", "stone_brick_wall", "stone_brick_wall", "stone_brick_wall", "stone_brick_wall")
    against(b, y, 285, "water_cauldron[level=3]")
    against(b, y, 315, "barrel[facing=up]", "brewing_stand[has_bottle_0=true,has_bottle_1=true,has_bottle_2=true]")
    against(b, y, 330, "barrel[facing=up]", "potted_red_mushroom")
    against(b, y, 40, "dark_oak_planks", "potted_crimson_fungus")
    against(b, y, 55, "barrel[facing={in}]", "barrel[facing={in}]")
    against(b, y, 70, "composter[level=5]")
    b.set(0, y + 1, 0, "water_cauldron[level=3]")
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        b.set(dx, y + 1, dz, "gray_carpet")

    y = F[2]                                                              # the bedroom
    b.set(-1, y + 1, 3, "purple_bed[facing=south,part=foot]")
    b.set(-1, y + 1, 4, "purple_bed[facing=south,part=head]")
    b.set(0, y + 1, 4, "dark_oak_planks")
    b.set(0, y + 2, 4, "candle[candles=2,lit=true]")
    against(b, y, 130, *shelf)
    against(b, y, 145, "chest[facing={in}]")
    against(b, y, 45, *shelf)
    against(b, y, 30, "bookshelf", "bookshelf", "amethyst_cluster[facing=up]")
    against(b, y, 60, "loom[facing={in}]")
    rug(b, y, 2, "purple", "light_gray")

    y = F[3]                                                              # the library
    for a in (100, 112, 124, 136, 148, 160, 200, 212, 224, 236, 248, 290, 302):
        against(b, y, a, *shelf, "dark_oak_slab[type=bottom]")
    against(b, y, 180, "dark_oak_stairs[facing={out},half=bottom]")
    b.set(0, y + 1, 0, "enchanting_table")
    b.set(-2, y + 1, 0, "lectern[facing=west,has_book=false]")
    for x, z in ((-1, -1), (0, -1), (1, -1), (-1, 1), (0, 1), (1, 1), (1, 0), (-1, 0)):
        b.set(x, y + 1, z, "purple_carpet")

    y = F[4]                                                              # the study, with the balcony
    b.fill(1, y + 1, -1, 1, y + 1, 1, "dark_oak_slab[type=top]")
    b.set(1, y + 2, -1, "candle[candles=3,lit=true]")
    b.set(1, y + 2, 1, "potted_allium")
    b.set(0, y + 1, 0, "dark_oak_stairs[facing=west,half=bottom]")
    against(b, y, 355, "cartography_table")
    against(b, y, 10, *shelf)
    against(b, y, 340, *shelf)
    against(b, y, 325, "bookshelf", "bookshelf", "skeleton_skull[rotation=4]")
    against(b, y, 310, "chest[facing={in}]")
    against(b, y, 240, *shelf)
    against(b, y, 225, "bookshelf", "potted_blue_orchid")

    y = F[5]                                                              # the observatory: a telescope under the hat
    for a in (25, 65, 115, 205, 245, 295, 335):
        against(b, y, a, "bookshelf", "bookshelf", r=7)
    against(b, y, 225, "chest[facing={in}]", r=7)
    against(b, y, 315, "cartography_table", r=7)
    against(b, y, 270, "dark_oak_stairs[facing={out},half=bottom]", r=7)
    b.fill(0, y + 1, 0, 0, y + 2, 0, "dark_oak_fence")                    # its foot, its tube towards the north-west
    b.set(0, y + 3, 1, "waxed_cut_copper_slab[type=bottom]")
    b.set(0, y + 3, 0, "waxed_copper_block")
    b.set(0, y + 4, -1, "waxed_copper_block")
    b.set(0, y + 3, -1, "waxed_cut_copper_stairs[facing=north,half=top]")
    b.set(0, y + 4, -2, "waxed_cut_copper")
    b.set(0, y + 5, -3, "amethyst_block")
    b.set(0, y + 5, -2, "waxed_cut_copper_stairs[facing=north,half=bottom]")
    b.set(0, y + 4, -3, "waxed_cut_copper_stairs[facing=north,half=top]")
    rug(b, y, 3, "purple", "gray")

    interiors.furnish(b, 8, -3, HX1 - 1, 3, F[0] + 1, "dining", wood="dark_oak", accent="purple", hearth="stone_brick",
                      keep=[(x, 0) for x in range(8, HX1)], seed=3)
    interiors.furnish(b, 8, -4, HX1, 4, F[1] + 1, "library", wood="dark_oak", accent="purple", hearth=None,
                      keep=[(x, 0) for x in range(8, 11)], seed=5)


# ---------------------------------------------------------------- grounds

def stone_circle(b, ground, cx, cz):
    """Seven standing stones, one fallen, round an altar of amethyst."""
    rock = Material(["stone", "andesite", "mossy_cobblestone"], scale=2.0, seed=7)
    for i in range(7):
        a = i * 2 * math.pi / 7 + 0.3
        x, z = cx + round(6 * math.cos(a)), cz + round(6 * math.sin(a))
        y = ground[(x, z)]
        if i == 4:
            for k in range(3):
                b.set(x + k, ground[(x + k, z)] + 1, z, rock)
            continue
        tall = 3 + int(3 * hash01(i, 0, 0, 5))
        b.fill(x, y, z, x, y + tall, z, rock)
        side = 1 if math.cos(a) < 0 else -1
        b.fill(x + side, ground[(x + side, z)], z, x + side, y + tall - 1 - i % 2, z, rock)
        b.set(x, y + 2, z, "chiseled_deepslate")
    y = ground[(cx, cz)]
    b.fill(cx - 1, y, cz - 1, cx + 1, y, cz + 1, "polished_deepslate")
    b.set(cx, y + 1, cz, "amethyst_block")
    b.set(cx, y + 2, cz, "amethyst_cluster[facing=up]")


def grounds(b, ground, foot):
    up = {c: y + 1 for c, y in ground.items()}
    nature.overgrow(b, box=((-13, TOP + 1, -9), (7, F[2] - 1, 9)), amount=0.2, seed=4)
    nature.trail(b, [(37, 0), (41, -5), (38, -14), (41, -24), (39, -33), (42, -42)], ground, 3, seed=2)
    nature.trail(b, [(39, -18), (32, -22), (27, -25)], ground, 2, seed=5)
    nature.path(b, [(20, 0), (22, 0)], 3, FLAGS, ground=ground)
    nature.trail(b, [(20, 2), (18, 7), (17, 9)], ground, 2, seed=6)
    walk = {c for c in ground if any(w in b.get(c[0], ground[c], c[1]) for w in ("path", "coarse", "rooted"))}
    for x, z in sorted(walk):                                             # steps where the trail climbs the back slope
        y = ground[(x, z)]
        if z < -15 and (x, z + 1) in walk and ground[(x, z + 1)] == y + 1 and b.get(x, y + 1, z) == AIR:
            b.set(x, y + 1, z, "cobblestone_stairs[facing=south,half=bottom]")
            b.set(x, y, z, "coarse_dirt")
    for x, z, tall in ((45, -37, 13), (33, -39, 11), (46, -27, 10), (19, -40, 12), (28, -37, 8)):
        nature.tree(b, x, up[(x, z)], z, "spruce", height=tall, seed=x)
    stone_circle(b, ground, 22, -29)
    for x, z, f in ((39, -8, "west"), (43, -22, "west"), (30, -19, "south")):
        props.lamp_post(b, x, up[(x, z)], z, wood="dark_oak", facing=f)
    props.cart(b, 43, up[(43, -2)], -2, facing="west", wood="dark_oak", load="pumpkins", seed=2)
    props.bench(b, -2, TOP + 1, 9, facing="south", wood="dark_oak")
    props.garden_bed(b, 11, -10, 16, -7, TOP, crops=("beetroots", "carrots"), wood="dark_oak", seed=3)
    nature.tree(b, 21, TOP + 1, 5, "cherry", height=9, seed=4)
    nature.tree(b, 28, up[(28, -20)], -20, "dark_oak", height=14, seed=6)
    nature.tree(b, 41, up[(41, 8)], 8, "spruce", height=17, seed=8)
    nature.tree(b, -32, up[(-32, 32)], 32, "willow", height=8, seed=9)
    nature.tree(b, -19, up[(-19, 34)], 34, "birch", height=8, seed=10)
    nature.boulders(b, 13, 17, ground, 2.2, 3, seed=11)
    nature.boulders(b, -28, 30, ground, 1.8, 3, seed=12)
    keep = walk | {c for c in ground if math.hypot(c[0] - 22, c[1] + 29) < 9 or math.hypot(c[0] - 36, c[1]) < 7 or from_stack(*c) < 13}
    for c in ground:                                                      # no tree on the rim, by the river, or before the house
        d, t = across(*c)
        if d < edge(t) + 5 or ground[c] < 15 or 4 < t < 31 and d < 50 or -12 < t < 4 and 36 < d < 52:
            keep.add(c)
    nature.woods(b, ground, ("spruce", "dark_oak", "birch"), 0.6, sizes=("small", "medium", "medium"), keep=keep, clearings=0.3, seed=13)
    for (x, z), y in sorted(ground.items()):                              # reeds and lilies
        patch, v = noise(x, 4, z, 6, 21), hash01(x, 4, z, 22)
        if y == 0 and patch > 0.5 and v < 0.6 and b.get(x, 1, z) == AIR and any(
                b.get(x + i, 0, z + k) == "minecraft:water" for i, k in SIDES.values()):
            b.fill(x, 1, z, x, 1 + int(v * 5), z, "sugar_cane")
        elif b.get(x, 0, z) == "minecraft:water" and b.get(x, 1, z) == AIR and patch > 0.63 and v < 0.3 and y > -4:
            b.set(x, 1, z, "lily_pad")
    nature.undergrowth(b, ground, 0.2, flowers=("allium", "cornflower", "oxeye_daisy"), seed=14, keep=walk)


def make_wizard_cliff():
    b = Build("wizard_cliff")
    ground, used, foot = masses(b)
    furniture(b)
    paint.weather(b, PALE, ["calcite", "calcite", "white_concrete", "smooth_stone", "andesite", "stone"], reach=5, seed=1)
    paint.weather(b, ROUGH, ["andesite", "stone", "stone_bricks", "cobblestone", "mossy_cobblestone"], reach=4, seed=2)
    grounds(b, ground, foot)
    b.set(-9, TOP + 1, 2, "stone_brick_wall")                             # a lamp under the hanging turret
    b.set(-9, TOP + 2, 2, "lantern[hanging=false]")
    for box in (((-13, TOP - 3, -9), (20, EAVES + 34, 10)), ((foot[0] - 1, 1, foot[1] - 6), (6, 10, foot[1] + 6)),
                ((BX0 - 2, 1, -5), (BX1 + 2, TOP, 5))):
        light.brighten(b, area=box)
    for _ in range(8):                                                    # hollows of the cliff too deep for daylight: filled
        deep = [c for c in light.dark(b) if c[1] < TOP - 3]
        for c in deep:
            b.set(*c, strata(*c))
        if not deep:
            break
    physics.mend(b)
    return b


if __name__ == "__main__":
    run(make_wizard_cliff, "wizard_cliff")
