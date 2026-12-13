"""Request (vague): "A medieval tavern with rooms upstairs."

Choices: a galleried coaching inn. Three ranges stand around a cobbled yard that is open to the north. The street front
looks south: coaches drive through an arched passage under a gatehouse, the tallest part of the inn, which carries two
storeys of the best lodgings. Stone below, plaster and dark oak above, jettied over the street, under spruce roofs.

Ground floor: taproom (street door, inglenook, bar, stairs), kitchen and cellar in the west wing, dining parlour east of
the passage, stable in the east wing. Upstairs every room opens on a covered timber gallery around the yard: two rooms
in the west wing, the corner room with its own fireplace, the gatehouse suite (parlour, and bedroom above it), one room
over the stable, and the innkeeper's two rooms. The gallery is reached from the taproom stairs or by steps in the yard."""
from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, plans, props, roofs

WOOD, TILE = "dark_oak", "spruce"                       # frame and trim; roof, floors and furniture
PLASTER = Material([("calcite", 5), ("white_concrete", 2)], scale=3.0, seed=3)
BRICK = Material([("bricks", 4), ("mud_bricks", 1)], seed=5)
PAVING = Material([("cobblestone", 5), ("gravel", 2), ("andesite", 2)], scale=3.5, grain=0.1, seed=7)
ROUGH = "gray_wool"                                     # placeholder of the masonry, painted once the openings are cut
MASONRY = ["andesite", "stone", "stone_bricks", "cobblestone"]

# x to the east, z to the south. Ground 0; floors at y = 1, 7 and 12; beams under the eaves at 11 and 16.
LOW = plans.Plan((0, 12, 34, 22), (0, 0, 9, 22), (25, 4, 34, 22), (13, 12, 21, 24))
HIGH = plans.Plan((-1, 12, 35, 23), (-1, -1, 9, 23), (25, 3, 35, 23), (13, 12, 21, 25))
GATE = plans.Plan((13, 12, 21, 25))
PASS_X = range(15, 20)                                  # the coach passage
DECK_WEST, DECK_EAST = 2, 5                             # first row of the gallery on each side
DECK = {(x, z) for x in range(10, 25) for z in range(2, 12)
        if z >= 9 or (x <= 12 and z >= DECK_WEST) or (x >= 22 and z >= DECK_EAST)}


def stair(wood, facing, half="bottom"):
    return f"{wood}_stairs[facing={facing},half={half},shape=straight]"


def make_ground(b):
    """Gentle relief, level under the inn, its yard and the forecourt."""
    hills = nature.terrain(Build(), -16, -20, 50, 42, 0, 2, scale=22, seed=12)

    def height(x, z):
        away = max(0, -4 - x, x - 38, -9 - z, z - 36)
        return round(hills[(x, z)] * min(1, away / 8))
    return nature.terrain(b, -16, -20, 50, 42, 0, 2, heightmap=height)


def nearest(bays, facing, x, z):
    """The bay on that side whose middle is closest to (x, z)."""
    return min((k for k in bays if k.facing == facing), key=lambda k: abs(k.middle[0] - x) + abs(k.middle[1] - z))


def masonry_door(b, x, y, z, facing, depth=2, wood="spruce"):
    """A door in the outer face of a thick wall, the cells behind it opened."""
    dx, dz = plans.SIDES[facing]
    for i in range(1, depth):
        b.fill(x - dx * i, y, z - dz * i, x - dx * i, y + 1, z - dz * i, "air")
    elements.door(b, x, y, z, facing, wood=wood)


def partition(b, x0, z0, x1, z1, y, top, door=None, facing="south"):
    """Plaster above a wainscot; door: its (x, z)."""
    b.fill(x0, y, z0, x1, y, z1, f"{TILE}_planks")
    b.fill(x0, y + 1, z0, x1, top, z1, PLASTER)
    if door:
        elements.door(b, door[0], y, door[1], facing, wood=TILE)


def ground_floor(b):
    plans.base(b, LOW, -3, 1, ROUGH)
    bays = plans.storey(b, LOW, 2, 6, None, ROUGH)
    plans.floor(b, LOW, 1, f"{TILE}_planks")
    # the passage: level with the yard, under heavy joists
    for x in (13, 14, 20, 21):
        b.fill(x, -2, 12, x, 6, 24, ROUGH)
    b.fill(15, 1, 12, 19, 6, 24, "air")
    for x in PASS_X:
        for z in range(12, 25):
            b.set(x, 0, z, PAVING(x, 0, z))
    for z in (15, 18, 21):
        elements.beam(b, (15, 6, z), (19, 6, z), WOOD)
        for x, side in ((15, "west"), (19, "east")):
            b.set(x, 5, z, stair(WOOD, side, "top"))
    for z in (12, 13, 23, 24):                          # its arches
        for x, side, inner in ((15, "west", 16), (19, "east", 18)):
            b.set(x, 6, z, ROUGH)
            b.set(x, 5, z, stair("stone_brick", side, "top"))
            b.set(inner, 6, z, stair("stone_brick", side, "top"))
    b.set(17, 5, 18, "lantern[hanging=true]")
    # the stable: earth floor, wide way in under the gallery
    b.fill(27, 1, 6, 32, 1, 12, "air")
    for x in range(27, 33):
        for z in range(6, 13):
            b.set(x, 0, z, "coarse_dirt" if (x * 7 + z * 3) % 5 else "packed_mud")
    b.fill(27, 1, 13, 32, 6, 13, ROUGH)
    b.fill(25, 1, 7, 26, 4, 9, "air")
    for z in range(7, 10):
        b.set(25, 0, z, "cobblestone")
        b.set(26, 0, z, "cobblestone")
        b.set(25, 5, z, f"{WOOD}_log[axis=z]")
    # doors
    street = nearest(bays, "south", 10, 22)
    used = {street} | {k for k in bays if k.facing in ("west", "east") and k.middle[0] in (1, 33)
                       and any(k.z <= z < k.z + k.width for z in ((6, 13) if k.middle[0] == 1 else (13,)) + (15, 16, 17, 18, 19))}
    front = plans.door(b, street, wood=WOOD)
    back = nearest(bays, "east", 9, 9)
    used.add(back)
    plans.door(b, back, wood=TILE, light=False)
    for x, inner, z, facing in ((14, 13, 14, "east"), (20, 21, 17, "west")):                # from the passage
        masonry_door(b, x, 2, z, facing)
        b.set(x + (1 if facing == "east" else -1), 1, z, stair("stone_brick", "west" if facing == "east" else "east"))
    for bay in bays:
        if bay not in used and not (bay.facing == "west" and bay.x > 20) and not 12 < bay.middle[0] < 22:
            plans.window(b, bay, 3, width=2 if bay.width >= 2 else 1, wood=WOOD, shutters=bay.facing == "south")
    for x, out, side in ((-1, -1, "east"), (35, 1, "west")):                                # buttresses beside the chimneys
        for z in (14, 20):
            b.fill(x, -2, z, x, 5, z, ROUGH)
            b.fill(x + out, -2, z, x + out, 2, z, ROUGH)
            b.set(x + out, 3, z, stair("stone_brick", side))
    paint.weather(b, ROUGH, MASONRY, seed=4)
    porch(b, *street.middle)
    return front


def porch(b, x, z):
    """The street door: a timber surround in the masonry and a small roof on brackets. (x, z): the door."""
    for dx in (-1, 1):
        b.fill(x + dx, 2, z + 1, x + dx, 4, z + 1, f"{WOOD}_log[axis=y]")
        b.set(x + dx, 4, z + 2, stair(WOOD, "north", "top"))
    for dx in (-2, -1, 0, 1, 2):
        b.set(x + dx, 5, z + 1, f"{WOOD}_log[axis=x]")
        b.set(x + dx, 5, z + 2, stair(TILE, "north"))
        b.set(x + dx, 4, z + 3, f"{TILE}_slab[type=top]" if abs(dx) < 2 else f"{WOOD}_slab[type=top]")


def upper_floor(b):
    bays = plans.storey(b, HIGH, 7, 11, WOOD, PLASTER)
    for x, z in HIGH.ring | HIGH.inner:
        b.set(x, 7, z, f"{WOOD}_planks")
    plans.floor(b, HIGH, 7, f"{TILE}_planks")
    plans.floor(b, HIGH, 11, f"{TILE}_planks")
    b.fill(14, 11, 14, 20, 11, 21, "air")               # the gatehouse parlour is a block higher
    b.fill(15, 11, 22, 19, 11, 23, "air")
    plans.brackets(b, LOW, HIGH, 6, WOOD)
    doors = {nearest(bays, *at) for at in (("east", 9, 4), ("east", 9, 9), ("north", 11, 12), ("north", 17, 12),
                                           ("north", 23, 12), ("west", 25, 8))}
    for bay in doors:
        plans.door(b, bay._replace(y0=8), wood=TILE, step=None, light=False)
    breasts = {k for k in bays if k.facing in ("west", "east") and k.middle[0] in (0, 34) and k.z < 19 and k.z + k.width > 15}
    for i, bay in enumerate(k for k in bays if k not in doors | breasts):
        plans.window(b, bay._replace(y0=8), 9, wood=WOOD, shutters=bay.facing in ("south", "west") and i % 2 == 0,
                     flowers=bay.facing == "south" and i % 2 == 1)
    return doors


def gate_top_and_roofs(b):
    plans.roof(b, [(-1, 12, 35, 23, "x"), (-1, -1, 9, 23, "z"), (25, 3, 35, 18, "z"), (13, 12, 21, 25, "z", 17)],
                     12, TILE, trim=WOOD, pitch="classic", gable_fill=PLASTER, gable_frame=WOOD)
    bays = plans.storey(b, GATE, 12, 16, WOOD, PLASTER)
    for x, z in GATE.ring | GATE.inner:
        b.set(x, 12, z, f"{WOOD}_planks")
    plans.floor(b, GATE, 12, f"{TILE}_planks")
    plans.floor(b, GATE, 16, f"{TILE}_planks")
    for bay in bays:
        if bay.facing in ("north", "south"):
            plans.window(b, bay._replace(y0=13), 14, wood=WOOD, flowers=bay.facing == "south")
    for x, z in HIGH.ring:                              # the foot of a gable that another wing's eaves hide
        if (x, z) not in GATE and b.get(x, 12, z) == "minecraft:air":
            b.set(x, 12, z, f"{WOOD}_planks")
    for x, y, z in ((13, 17, 12), (21, 17, 12), (13, 17, 25), (21, 17, 25), (0, 13, 23), (1, 13, 23), (7, 13, 23), (8, 13, 23)):
        if b.get(x, y, z) in ("minecraft:calcite", "minecraft:white_concrete"):
            b.set(x, y, z, f"{WOOD}_planks")
    for x in (25, 31):
        roofs.dormer(b, x, 13, 22, "south", TILE, PLASTER, trim=WOOD)
    bell_turret(b, 17, 19)


def bell_turret(b, x, z):
    """An open belfry astride the gatehouse ridge: the highest point of the inn."""
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            b.fill(x + dx, 21, z + dz, x + dx, 22, z + dz, f"{WOOD}_planks")
            b.set(x + dx, 23, z + dz, f"{WOOD}_fence" if dx and dz else "air" if dx or dz else f"{WOOD}_slab[type=bottom]")
            if dx and dz:
                b.set(x + dx, 24, z + dz, f"{WOOD}_fence")
    for y, r in ((25, 2), (27, 1)):                     # a bell-cast cap
        roofs.hip(b, x - r, z - r, x + r, z + r, y, TILE, overhang=0)
    b.fill(x - 1, 25, z - 1, x + 1, 25, z + 1, f"{WOOD}_planks")
    b.fill(x - 1, 26, z - 1, x + 1, 26, z + 1, f"{TILE}_planks")
    b.fill(x, 27, z, x, 28, z, f"{WOOD}_planks")
    b.set(x, 29, z, f"{WOOD}_fence")
    b.set(x, 30, z, "lightning_rod[facing=up]")
    b.set(x, 24, z, "bell[attachment=ceiling,facing=south]")


def stack(b, x, z, y0, y1):
    """A 2x2 brick stack, one of its flues smoking."""
    for cx in (x, x + 1):
        for cz in (z, z + 1):
            b.fill(cx, y0, cz, cx, y1, cz, BRICK)
            b.set(cx, y1 + 1, cz, "brick_wall")
    b.set(x, y1 + 1, z, "campfire[facing=north,lit=true,signal_fire=true]")


def hearths(b):
    """An inglenook on the ground floor, a chimney breast in the room above, a stack out of the roof."""
    for x, inward, side in ((2, 1, "east"), (32, -1, "west")):
        for z in range(15, 20):
            b.fill(x, 2, z, x, 6, z, BRICK)
        b.fill(x, 2, 16, x, 3, 18, "air")
        for z in (16, 18):
            b.set(x, 3, z, stair("brick", "north" if z == 16 else "south", "top"))
        b.set(x, 2, 17, f"campfire[facing={side},lit=true]")
        for z in (16, 18):
            b.set(x, 2, z, "spruce_log[axis=x]" if z == 16 else "cauldron")
        b.fill(x, 4, 15, x, 4, 19, f"stripped_{WOOD}_log[axis=z]")
        near, wall = x, x - inward                      # one room up
        for z in (16, 17, 18):
            for cx in (near, wall):
                b.fill(cx, 8, z, cx, 10, z, BRICK)
        b.set(near, 9, 17, "air")
        b.set(near, 8, 17, f"campfire[facing={side},lit=true]")
        stack(b, min(near, wall), 16, 11, 19)


def gallery(b):
    """A deck on posts around the yard, railed, under a lean-to that prolongs the eaves."""
    def away(x, z):
        """Distance to the nearest wall of the yard."""
        near = [x - 9] if z >= -1 else []
        near += [25 - x] if z >= 3 else []
        return min(near + [12 - z])
    edge = {(x, z) for x, z in DECK if away(x, z) == 3}
    for x, z in DECK:
        b.set(x, 7, z, f"{TILE}_planks")
    posts = [(12, z) for z in (2, 5, 9)] + [(14, 9), (20, 9)] + [(22, z) for z in (5, 9)]
    for x, z in edge:
        along = "z" if (x, z + 1) in edge or (x, z - 1) in edge else "x"
        b.set(x, 7, z, f"{WOOD}_log[axis={along}]")
        b.set(x, 8, z, f"{WOOD}_fence")
    for x, z in posts:
        b.fill(x, 0, z, x, 0, z, "cobblestone")
        b.fill(x, 1, z, x, 7, z, f"{WOOD}_log[axis=y]")
        b.fill(x, 8, z, x, 10, z, f"{WOOD}_fence")
        for (dx, dz), back in (((1, 0), "west"), ((-1, 0), "east"), ((0, 1), "north"), ((0, -1), "south")):
            if (x + dx, z + dz) in edge:                # braces
                b.set(x + dx, 6, z + dz, stair(WOOD, back, "top"))
    for x in (23, 24):                                  # the open end on the stable side
        b.set(x, 8, DECK_EAST, f"{WOOD}_fence")
    slab = f"{TILE}_slab[type=%s]"
    for x in range(10, 25):
        for z in range(0, 12):
            d = away(x, z)
            if d <= 4 and (x >= 14 or z >= DECK_WEST - 1) and (x <= 20 or z >= DECK_EAST - 1 or d == 12 - z):
                y, kind = {1: (12, None), 2: (11, "top"), 3: (11, "bottom"), 4: (10, "top")}[d]
                if kind:
                    b.set(x, y, z, slab % kind)
    for x in (10, 11):                                  # steps up from the yard
        interiors.staircase(b, x, 1, DECK_WEST - 7, "south", 7, wood=TILE, railing=False)
    for i in range(1, 7):
        z = DECK_WEST - 7 + i
        b.fill(12, i, z, 12, i + 1, z, f"{WOOD}_fence")
        for y in range(1, i):
            b.set(12, y, z, f"{WOOD}_fence" if i in (3, 6) else "air")
    for x, z in ((11, 6), (17, 10), (23, 8)):           # light under the deck and on it
        b.set(x, 6, z, "lantern[hanging=true]")
    for x, z in ((10, 7), (14, 11), (20, 11), (24, 10)):
        b.set(x, 11, z, f"{TILE}_planks")
        b.set(x, 10, z, "lantern[hanging=true]")


def stable(b):
    for z in (8, 10):                                   # stalls along the east wall, a gate each
        for x in (30, 31, 32):
            b.set(x, 1, z, f"{TILE}_fence")
        b.fill(30, 1, z, 30, 5, z, f"stripped_{TILE}_log[axis=y]")
    for z in (7, 9, 11):
        b.set(30, 1, z, f"{TILE}_fence_gate[facing=west,open={'true' if z == 9 else 'false'}]")
        b.set(32, 1, z, "hay_block[axis=y]" if z != 9 else "water_cauldron[level=3]")
    for z in (6, 12):
        b.set(30, 1, z, f"{TILE}_fence")
    for x, y, z in ((27, 1, 12), (28, 1, 12), (27, 2, 12), (27, 1, 6)):
        b.set(x, y, z, "hay_block[axis=y]" if x + y != 29 else "hay_block[axis=x]")
    b.set(28, 1, 6, "barrel[facing=up]")
    b.set(28, 6, 9, "lantern[hanging=true]")


def rooms(b):
    up = interiors.staircase(b, 12, 2, 15, "south", 6, wood=TILE)        # taproom to the gallery hall
    suite = interiors.staircase(b, 14, 8, 15, "south", 5, wood=TILE)     # inside the gatehouse
    partition(b, 2, 13, 7, 13, 2, 6, (4, 13))                            # taproom | kitchen | cellar
    partition(b, 2, 6, 7, 6, 2, 6, (5, 6))
    partition(b, 1, 6, 7, 6, 8, 10)
    partition(b, 1, 12, 7, 12, 8, 10)
    partition(b, 7, 13, 7, 21, 8, 10, (7, 15), "east")                   # corner room | hall
    for x in (13, 21):
        partition(b, x, 14, x, 21, 8, 11)
    partition(b, 27, 12, 33, 12, 8, 10)
    partition(b, 27, 13, 27, 21, 8, 10, (27, 15), "west")                # the innkeeper's two rooms
    stable(b)
    interiors.furnish(b, 2, 14, 12, 20, 2, "tavern", hearth=None, wood=WOOD, keep=up, seed=3)
    for z in (16, 19):                                  # two more tables between the bar and the stairs
        b.set(10, 2, z, f"{WOOD}_slab[type=top]")
        b.set(10, 3, z, "candle[candles=3,lit=true]")
        b.set(10, 2, z - 1, stair(WOOD, "north"))
        b.set(10, 2, z + 1, stair(WOOD, "south"))
    interiors.furnish(b, 2, 7, 7, 12, 2, "kitchen", wood=WOOD, seed=4)
    interiors.furnish(b, 2, 2, 7, 5, 2, "storage", wood=WOOD, seed=5)
    interiors.furnish(b, 22, 14, 32, 20, 2, "dining", hearth=None, wood=WOOD, seed=6)
    for (x0, z0, x1, z1), room, colour in (
            ((1, 1, 7, 5), "bedroom", "green"), ((1, 7, 7, 11), "bedroom", "blue"), ((1, 13, 6, 21), "bedroom", "red"),
            ((8, 14, 12, 21), "living", "brown"), ((27, 5, 33, 11), "bedroom", "yellow"),
            ((22, 14, 26, 21), "living", "red"), ((28, 13, 33, 21), "bedroom", "orange"),
            ((14, 14, 20, 23), "living", "purple")):
        interiors.furnish(b, x0, z0, x1, z1, 8, room, accent=colour, hearth=None, wood=WOOD,
                          keep=up | suite, seed=x0 + z0)
    interiors.furnish(b, 15, 14, 19, 23, 13, "bedroom", accent="purple", hearth=None, wood=WOOD, keep=suite, seed=9)


def coach(b, x, y, z):
    """A travelling coach heading west: body 3 long and 3 wide from (x, z), a box in front, luggage on the roof."""
    for i in range(-1, 4):
        for j in range(3):
            b.set(x + i, y, z + j, f"{WOOD}_slab[type=top]")
    for i in (0, 2):
        for j in (0, 2):
            b.fill(x + i, y + 1, z + j, x + i, y + 2, z + j, "mangrove_planks")
        b.set(x + i, y + 1, z + 1, "mangrove_planks")
        b.set(x + i, y + 2, z + 1, "glass_pane")
    for j in (0, 2):
        b.set(x + 1, y + 1, z + j, "mangrove_trapdoor[facing=%s,half=bottom,open=true]" % ("north" if j == 0 else "south"))
        b.set(x + 1, y + 2, z + j, "mangrove_trapdoor[facing=%s,half=top,open=true]" % ("north" if j == 0 else "south"))
    b.set(x + 1, y + 1, z + 1, "red_wool")
    for i in range(3):
        for j in range(3):
            b.set(x + i, y + 3, z + j, f"{WOOD}_slab[type=bottom]")
    b.set(x + 3, y + 1, z + 1, "barrel[facing=east]")
    b.set(x + 3, y + 1, z, "chest[facing=east]")
    for j in (0, 1, 2):
        b.set(x - 1, y + 1, z + j, stair(WOOD, "east") if j < 2 else "lantern[hanging=false]")
    for i in (0, 2):                                    # wheels
        for j, side in ((-1, "north"), (3, "south")):
            b.set(x + i, y, z + j, f"grindstone[face=wall,facing={side}]")
    for i in (-2, -3, -4):
        b.set(x + i, y, z + 1, f"{WOOD}_fence")


def grounds(b, ground, front):
    for x in range(8, 27):                              # the yard, its edges worn into the grass
        for z in range(-8, 12):
            edge = max(10 - x, x - 24, -5 - z)
            if (x, z) not in LOW and (edge <= 0 or (x * 5 + z * 11) % (3 + edge) == 0):
                b.set(x, ground[(x, z)], z, PAVING(x, 0, z))
    for x in range(7, 28):                              # the forecourt
        for z in range(23, 30):
            edge = max(8 - x, x - 26, z - 28)
            if (x, z) not in LOW and (edge <= 0 or (x + z) % 2):
                b.set(x, ground[(x, z)], z, PAVING(x, 0, z))
    nature.trail(b, [(-16, 34), (4, 32), (20, 31), (36, 33), (50, 31)], ground, 5, seed=2)
    nature.trail(b, [(17, -6), (15, -12), (19, -20)], ground, 3, seed=3)
    coach(b, 29, 1, 27)
    props.well(b, 20, 1, -2, seed=2)
    props.cart(b, 25, 1, -4, "north", load="hay", seed=2)
    props.crates(b, 11, 1, 11, 3, seed=1)
    fx, fz = front
    props.bench(b, 4, 1, 24, "south", WOOD, 3)
    props.bench(b, 24, 1, 24, "south", WOOD, 2)
    for x, z in ((8, 23), (12, 24), (12, 25)):
        b.set(x, 1, z, "barrel[facing=up]")
    for x in (13, 21):                                  # the colours of the inn on the gatehouse posts
        b.set(x, 10, 26, "red_wall_banner[facing=south]")
    props.lamp_post(b, 6, ground[(6, 28)] + 1, 28, "hanging", WOOD, facing="south")
    props.lamp_post(b, 38, ground[(38, 29)] + 1, 29, "hanging", WOOD, facing="south")
    props.lamp_post(b, 11, 1, -9, "hanging", WOOD, facing="east")
    props.woodpile(b, -1, 1, 15, "west", length=4, seed=1)
    props.garden_bed(b, -11, 10, -7, 16, ground[(-9, 13)], seed=2)
    props.fence_line(b, [(-5, 8), (-13, 8), (-13, 18), (-5, 18)], ground, seed=3, gates=((-5, 13),))
    nature.tree(b, -8, ground[(-8, -6)] + 1, -6, "oak", size="large", seed=5)
    nature.tree(b, 43, ground[(43, 18)] + 1, 18, "oak", size="medium", seed=8)
    open_ = {(x, z) for x, z in ground if z > 22 or (x > -5 and x < 41) or z < -3 and x > 30}
    nature.woods(b, ground, ("oak", "birch"), 0.5, ("small", "medium"), keep=open_, seed=6)
    near = {(x, z) for x, z in ground if 8 <= x <= 26 and (-6 <= z <= 11 or 23 <= z <= 29)}
    nature.undergrowth(b, ground, 0.15, seed=7, keep=near)


def make_coaching_inn():
    b = Build("coaching_inn")
    ground = make_ground(b)
    front = ground_floor(b)
    upper_floor(b)
    gate_top_and_roofs(b)
    gallery(b)
    hearths(b)
    rooms(b)
    grounds(b, ground, front)
    light.brighten(b)
    physics.mend(b)
    return b


if __name__ == "__main__":
    run(make_coaching_inn, "coaching_inn")
