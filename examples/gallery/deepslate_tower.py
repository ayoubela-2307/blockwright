"""Request: "A 30-block-tall round deepslate tower with a spiral staircase inside and a conical roof."

Choices: 30 blocks from the grass to the tip of the lightning rod, roof included. A stair tower 9 wide on a battered
foot, with a lookout room 11 wide carried on corbels under a cone of verdigris copper. The stair makes two full turns
around a stone newel, half a block at a time, so it is climbed without a jump; a copper ribbon winds up the outside at
the height of the treads, with the windows standing on it: the tower shows its staircase from afar.
"""
import math

from _common import run

from mcbuild import Build, Material, elements, light, nature, paint, physics, props, shapes
from mcbuild.noise import hash01, value_noise3

TOP = 30                            # the last block; the grass is layer 0
FLOOR, ROOM, EAVES = 1, 13, 17      # floor of the hall, floor of the lookout, first layer of the roof
START = 125                         # where the stair begins, in degrees: east 0, south 90, west 180
WALL, HEAD = "gray_wool", "black_wool"                      # placeholders, painted at the end
TRIM = "polished_andesite"
BOARDS = Material([("dark_oak_planks", 4), ("stripped_dark_oak_wood[axis=x]", 1)], scale=2.0, seed=3)
SIDES = {"south": (0, 1), "west": (-1, 0), "north": (0, -1), "east": (1, 0)}
BACK = {"south": "north", "north": "south", "east": "west", "west": "east"}


def side(name):
    """Cells of one side: at(u, v) is u blocks to the right of its middle (seen from inside), v blocks out."""
    fx, fz = SIDES[name]
    right = {(0, 1): "west", (-1, 0): "north", (0, -1): "east", (1, 0): "south"}[(fx, fz)]
    rx, rz = SIDES[right]
    return (lambda u, v: (fx * v + rx * u, fz * v + rz * u)), right


def step_of(x, z):
    """Number of the tread (0 to 11) in its turn: one every 30 degrees."""
    return int(((math.degrees(math.atan2(z, x)) - START) % 360) // 30)


def tread(n):
    """(layer, slab type) of tread n: each one is half a block above the last."""
    return FLOOR + 1 + n // 2, "top" if n % 2 else "bottom"


def inward(x, z):
    if abs(x) >= abs(z):
        return "west" if x > 0 else "east"
    return "north" if z > 0 else "south"


def disc(r):
    n = int(r) + 1
    return {(x, z) for x in range(-n, n + 1) for z in range(-n, n + 1) if x * x + z * z <= (r + 0.5) ** 2}


def rim(r):
    cells = disc(r)
    return {(x, z) for x, z in cells if not {(x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)} <= cells}


INSIDE = disc(4) - rim(4)           # the shaft between its walls, 7 wide


def ring_stairs(b, r, y, family):
    for x, z in rim(r):
        b.set(x, y, z, f"{family}_stairs[facing={inward(x, z)},half=bottom]")


# ---------------------------------------------------------------- masonry

def shell(b):
    rough = Material([("cobbled_deepslate", 3), ("deepslate_tiles", 1), ("mossy_cobblestone", 1)], seed=2)
    shapes.cylinder(b, 0, 0, -3, FLOOR - 1, 6, rough)
    shapes.cylinder(b, 0, 0, FLOOR, 2, 5, WALL)                        # battered foot, two blocks thick
    ring_stairs(b, 6, FLOOR, "cobbled_deepslate")
    ring_stairs(b, 5, 3, "deepslate_tile")                             # the set-back sheds the rain
    shapes.cylinder(b, 0, 0, 3, ROOM - 2, 4, WALL, hollow=True)
    elements.machicolation_ring(b, 0, 0, 4, ROOM - 1, HEAD, corbel=TRIM, battlement=False)
    shapes.cylinder(b, 0, 0, ROOM + 1, EAVES - 1, 5, HEAD, hollow=True)
    for x, z in rim(6):                                                # brackets of the eaves, between the windows
        if min(abs(x), abs(z)) > 1:
            b.set(x, EAVES - 1, z, f"deepslate_tile_stairs[facing={inward(x, z)},half=top]")
    for x, z in INSIDE:
        b.set(x, FLOOR, z, "polished_deepslate")
        b.fill(x, FLOOR + 1, z, x, ROOM, z, "air")


# ---------------------------------------------------------------- staircase

def stair(b):
    cells = INSIDE - {(0, 0)}
    b.fill(0, FLOOR + 1, 0, 0, ROOM, 0, "polished_deepslate")
    for x, z in cells:
        for turn in (0, 12):
            n = step_of(x, z) + turn
            y, half = tread(n)
            if n < 23:                                                 # the last one is the floor above
                b.set(x, y, z, f"spruce_slab[type={half}]")
            if n < 4:                                                  # solid foot, storage under the rest
                for yy in range(FLOOR + 1, y + (half == "top")):
                    b.set(x, yy, z, WALL)
                if half == "top":
                    b.set(x, y, z, "spruce_planks")
    for x, z in disc(4):                                               # floor of the lookout, open over the last treads
        if (x, z) in disc(3) - {(0, 0)} and 5 <= step_of(x, z) <= 10:
            continue
        b.set(x, ROOM, z, BOARDS(x, ROOM, z))
    for n in (6, 10, 14, 18):                                          # lanterns under the treads, along the wall
        x, z = max((c for c in cells if step_of(*c) == n % 12), key=lambda c: (math.hypot(*c), c))
        b.set(x, tread(n)[0] - 1, z, "lantern[hanging=true]")


def ribbon(b):
    """The string course that climbs with the treads, and the windows above it."""
    for x, z in rim(5):
        for n in (step_of(x, z), step_of(x, z) + 12):
            y, half = tread(n)
            if 4 <= y <= ROOM - 2:
                b.set(x, y, z, f"oxidized_cut_copper_slab[type={half}]")
    for name in SIDES:
        at, _ = side(name)
        x, z = at(0, 4)
        for n in (step_of(x, z), step_of(x, z) + 12):
            y = max(4, tread(n)[0] + 1)                                # from the tread to above the eyes
            if y + 3 < ROOM:
                elements.window(b, x, y, z, name, height=3)
                hood(b, name, 5, 5, y + 2, TRIM)


def _xyz(cell, y):
    return cell[0], y, cell[1]


# ---------------------------------------------------------------- openings and roof

def hood(b, name, v0, v1, y, family="oxidized_cut_copper"):
    """A small gable, three wide, from v0 to v1 out of the axis: the same over the door and the windows."""
    at, right = side(name)
    for v in range(v0, v1 + 1):
        for u, face in ((-1, right), (1, BACK[right])):
            b.set(*_xyz(at(u, v), y), f"{family}_stairs[facing={face},half=bottom]")
        b.set(*_xyz(at(0, v), y + 1), f"{family}_slab[type=bottom]")


def entrance(b):
    for y in (2, 3):
        b.set(0, y, 5, "air")
    elements.door(b, 0, 2, 4, "south", wood="spruce")
    b.set(0, 4, 4, "chiseled_stone_bricks")
    b.set(0, 4, 5, "chiseled_stone_bricks")
    for x in (-1, 1):
        b.fill(x, 2, 5, x, 3, 5, TRIM)
        b.fill(x, 2, 6, x, 3, 6, "deepslate_brick_wall")
    b.fill(-1, 1, 6, 1, 1, 6, "polished_deepslate")
    b.fill(-1, 1, 7, 1, 1, 7, "polished_deepslate_stairs[facing=north,half=bottom]")
    hood(b, "south", 5, 6, 4)
    b.set(0, 4, 6, "lantern[hanging=true]")


def lookout_windows(b):
    for name in SIDES:
        at, right = side(name)
        for u in (-1, 0, 1):
            b.set(*_xyz(at(u, 5), 15), "glass_pane")
            b.set(*_xyz(at(u, 6), 14), f"{TRIM}_stairs[facing={BACK[name]},half=top]")
        b.set(*_xyz(at(0, 5), 16), "glass_pane")
        for u, face in ((-1, BACK[right]), (1, right)):
            b.set(*_xyz(at(u, 5), 16), f"deepslate_tile_stairs[facing={face},half=top]")


def cone(b):
    """Rings of copper from the eaves to the needle. Where a ring is wider than the next one, slabs soften the step."""
    layers = TOP - EAVES

    def radius(k):
        t = k / (layers - 1)
        return 5.6 * (1 - t) + 0.5 * max(0.0, 1 - t / 0.2) ** 2

    for k in range(layers):
        here = disc(radius(k))
        above = disc(radius(k + 1)) if k + 1 < layers else set()
        hollow = disc(radius(k + 1) - 2) if k + 1 < layers and radius(k + 1) >= 2 else set()
        y = EAVES + k
        for x, z in here - hollow:
            if (x, z) not in above and (x, z) != (0, 0):
                b.set(x, y, z, "oxidized_cut_copper_slab[type=bottom]")
            else:
                b.set(x, y, z, "oxidized_copper")
    b.set(0, TOP, 0, "lightning_rod[facing=up]")


# ---------------------------------------------------------------- inside

def furniture(b):
    y = FLOOR + 1                                                      # the hall: stores under the stair
    b.set(-1, y, -3, "barrel[facing=up]")
    b.set(0, y, -3, "barrel[facing=south]")
    b.set(1, y, -3, "barrel[facing=up]")
    b.set(0, y + 1, -3, "potted_fern")
    b.set(3, y, -1, "chest[facing=west]")
    b.set(3, y, 1, "crafting_table")

    y = ROOM + 1                                                       # the lookout: a desk at the west window, a bed
    b.set(-1, y, -4, "cyan_bed[facing=west,part=foot]")
    b.set(-2, y, -4, "cyan_bed[facing=west,part=head]")
    for x, z, h in ((-3, -3, 3), (-4, -2, 2), (-4, 2, 2)):
        b.fill(x, y, z, x, y + h - 1, z, "bookshelf")
    b.set(-4, y, -1, "barrel[facing=up]")
    b.set(-4, y, 0, "cartography_table")
    b.set(-4, y, 1, "barrel[facing=up]")
    b.set(-4, y + 1, 1, "candle[candles=3,lit=true]")
    b.set(-3, y, 0, "spruce_stairs[facing=east,half=bottom]")
    b.set(-3, y, 3, "chest[facing=east]")
    for x, z in ((-2, -1), (-2, 0), (-2, 1), (-1, -2), (-2, -2), (-3, -1), (-3, 1), (-1, 1), (-1, -1)):
        b.set(x, y, z, "cyan_carpet")
    for x, z in ((0, 0), (0, -1), (0, -2), (0, -3), (-1, 1)):           # rails of the stairwell
        b.set(x, y, z, "spruce_fence")
    b.set(0, y + 1, 0, "lantern[hanging=false]")
    for c in ((4, -1), (4, 0), (4, 1)):
        b.set(*_xyz(c, y), "oxidized_copper_trapdoor[facing=east,half=bottom,open=true]")
    b.set(1, y, 4, "oxidized_copper_trapdoor[facing=south,half=bottom,open=true]")
    b.set(1, y, -4, "oxidized_copper_trapdoor[facing=north,half=bottom,open=true]")
    for k in range(-3, 4):                                             # tie beams of the roof
        b.set(0, EAVES, k, "stripped_spruce_log[axis=z]")
        b.set(k, EAVES, 0, "stripped_spruce_log[axis=x]")
    b.set(0, EAVES - 1, 2, "bell[attachment=ceiling,facing=north]")    # the watch bell, in the south window


# ---------------------------------------------------------------- grounds

def land(b):
    def height(x, z):
        far = max(0.0, math.hypot(x, z) - 8) / 9
        return int(round(far * 3.2 * (value_noise3(x, 0, z, 9, 4) - 0.35))) if far else 0
    return nature.terrain(b, -17, -17, 17, 17, 0, 0, heightmap=height)


def ivy(b):
    """Vines on the two shady sides, hanging from the ribbon and from the corbels."""
    for name in ("north", "west"):
        at, _ = side(name)
        for u in (-2, -1, 1, 2):
            for y in range(ROOM - 2, 3, -1):
                cell = _xyz(at(u, 5), y)
                above = b.get(cell[0], y + 1, cell[2])
                if b.get(*cell) == "minecraft:air" and above != "minecraft:air" and hash01(u, y, len(name), 11) < 0.72:
                    b.set(*cell, f"vine[{BACK[name]}=true]")


def grounds(b, ground):
    up = {c: y + 1 for c, y in ground.items()}
    nature.trail(b, [(0, 8), (1, 11), (-3, 14), (-5, 17)], ground, 3, seed=2)
    rocks = Material([("cobbled_deepslate", 3), ("tuff", 1), ("mossy_cobblestone", 1)], seed=8)
    ivy(b)
    nature.boulders(b, 9, 3, ground, 1.8, 3, seed=4, palette=rocks)
    nature.boulders(b, -12, 5, ground, 1.5, 3, seed=9, palette=rocks)
    props.lamp_post(b, 4, up[(4, 11)], 11, facing="west")
    props.bench(b, -8, up[(-8, 2)], 2, facing="west")
    props.campfire_ring(b, 10, up[(10, -9)], -9, seed=3)
    nature.tree(b, -12, up[(-12, -11)], -11, "spruce", height=17, seed=3)
    nature.tree(b, -15, up[(-15, -4)], -4, "spruce", height=9, seed=8)
    nature.tree(b, 12, up[(12, 11)], 11, "birch", height=11, seed=5)
    for x, z in ((6, -5), (-6, -5), (5, 6)):
        nature.bush(b, x, up[(x, z)], z, seed=x + z)
    nature.undergrowth(b, ground, 0.18, seed=7)


def make_deepslate_tower():
    b = Build("deepslate_tower")
    ground = land(b)
    shell(b)
    stair(b)
    ribbon(b)
    lookout_windows(b)
    entrance(b)
    cone(b)
    furniture(b)
    stone = ["deepslate_bricks", "deepslate_bricks", "cracked_deepslate_bricks", "cobbled_deepslate", "deepslate_tiles"]
    paint.weather(b, [WALL, HEAD], stone, reach=5, seed=1)
    grounds(b, ground)
    light.brighten(b)
    physics.mend(b)
    return b


if __name__ == "__main__":
    run(make_deepslate_tower, "deepslate_tower")
