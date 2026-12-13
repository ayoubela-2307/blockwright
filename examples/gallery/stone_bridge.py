"""Request: "A stone arch bridge spanning 24 blocks over a river, 5 wide, lanterns every 6 blocks."

Choices: one segmental arch instead of three, 24 from abutment to abutment, under a humped roadway that climbs by
half steps; 5 wide in all, so 3 of paving between two solid parapets. The lanterns, on posts of the parapet, keep
their 6 blocks from one end to the other: one over the keystone, one over each abutment, the last ones where the road
begins. A pale ring, a cornice and parapets of dressed stone, rubble set one block back between them. Around it, a bend of
the river with its two banks, a worn road, steps down to a landing stage with a rowing boat, a willow and a few trees."""
import math

from _common import run

from mcbuild import Build, Material, light, nature, paint, physics, props
from mcbuild.families import family
from mcbuild.noise import hash01, value_noise3

AIR, WATER = "minecraft:air", "minecraft:water"
SPAN, WIDTH, STEP = 24, 5, 6             # what was asked
MID = SPAN // 2                          # x of the keystone; the axis of the road is z = 2
END = 18                                 # the parapets stop this far from the keystone, under their last lantern
LEVEL = 0                                # y of the water
BED = -3                                 # the deepest of it
RISE, SPRING = 7.0, 1.0                  # of the arch: its height, and where it starts
ROAD = 10.0                              # top of the paving above the keystone
RING = 1.5                               # thickness of the arch ring
DROP = [0, 0, 0, .5, .5, 1, 1, 1.5, 1.5, 2, 2.5, 2.5, 3, 3, 3.5, 3.5, 4, 4, 4]      # the hump, from the keystone outwards
BANK = int(ROAD - DROP[END]) - 1         # y of the ground where the road arrives

HALF = SPAN / 2 - 0.5                    # half the opening
R = (HALF ** 2 + RISE ** 2) / (2 * RISE)
CY = SPRING + RISE - R                   # centre of the circle, far below the water

RUBBLE = ["andesite", "stone", "cobblestone", "stone_bricks"]


def road(x):
    """Top of the paving at this x, a whole or a half number."""
    return ROAD - DROP[abs(x - MID)]


STAIR, LANDING = (-6, 4), (12, 13)       # x of the top and the foot of the steps to the water, and their z


# --- the river ------------------------------------------------------------------------------------------------
def axis(z):
    """x of the middle of the river: a lazy S that runs straight under the bridge."""
    t = z - 2
    return MID + 5.5 * math.sin(t / 12) * min(1, max(0, abs(t) - 3) / 10)


def shore(x, z):
    """Blocks between this cell and the edge of the water, negative in the river."""
    near = min(1, max(0, abs(z - 2) - 4) / 8)
    return abs(x - axis(z)) - HALF - near * 3 * (value_noise3(x * 0.2, 0, z, 7, 3) - 0.45)


def height(x, z):
    d = shore(x, z)
    if d <= 0:
        return max(BED, round(LEVEL - 1 - 2 * min(1, max(0, -d - 1) / 4) + 0.9 * (value_noise3(x, 1, z, 5, 5) - 0.5)))
    if STAIR[0] <= x <= STAIR[1] and z in LANDING:
        return round(BANK * (STAIR[1] - x) / (STAIR[1] - STAIR[0]))
    steep = 8 + 5 * value_noise3(x, 2, z, 12, 8)
    t = min(1, d / steep)
    h = BANK * t * t * (3 - 2 * t) + 1.6 * (value_noise3(x, 3, z, 9, 9) - 0.5) * t
    beside = max(0, 1 - max(0, abs(z - 2) - 3) / 5)                  # the road comes in on a level bank
    return max(LEVEL, round(h * (1 - beside) + beside * min(BANK, BANK * min(1, d / 6))))


def river(b):
    ground = nature.terrain(b, -16, -16, SPAN + 16, 20, BED - 2, 1, heightmap=height, depth=2)
    for (x, z), y in ground.items():
        d, patch = shore(x, z), value_noise3(x, 7, z, 6, 12)
        if y < LEVEL:
            b.set(x, y, z, "sand" if d > -2.5 and patch > 0.45 else "gravel" if patch > 0.3 else "coarse_dirt")
            b.fill(x, y + 1, z, x, LEVEL, z, WATER)
            if y < LEVEL - 1 and value_noise3(x, 8, z, 5, 13) > 0.55 and hash01(x, 8, z, 1) < 0.5:
                b.set(x, y + 1, z, "seagrass")
        elif y == LEVEL and patch > 0.45:
            b.set(x, y, z, "sand" if patch < 0.7 else "gravel")
            b.set(x, y - 1, z, "dirt")
    return ground


def waterside(b, ground):
    """Steps down the bank, a landing stage with a rowing boat, reeds and lilies where the water is slow."""
    for z in LANDING:
        for x in range(STAIR[0] + 1, STAIR[1] + 1):
            y = ground[(x, z)]
            if ground[(x - 1, z)] > y:
                b.set(x, y + 1, z, "cobblestone_stairs[facing=west,half=bottom]")
            b.set(x, y, z, "cobblestone" if hash01(x, y, z, 2) < 0.6 else "mossy_cobblestone")
    x0, x1, z0, z1 = STAIR[1] + 1, STAIR[1] + 5, LANDING[0] - 1, LANDING[1] + 1
    b.fill(x0, LEVEL + 1, z0, x1, LEVEL + 1, z1, "spruce_slab[type=bottom]")
    for x in (x0, x1):
        for z in (z0, z1):
            b.fill(x, ground[(x, z)] + 1, z, x, LEVEL + 1, z, "stripped_spruce_log[axis=y]")
    b.set(x1, LEVEL + 2, z1, "spruce_fence")
    b.set(x1, LEVEL + 2, z0, "spruce_fence")
    b.set(x0, LEVEL + 2, z0, "barrel[facing=up]")
    b.set(x0 + 1, LEVEL + 2, z0, "barrel[facing=east]")
    x, z = x1 - 1, z1 + 1                                    # the boat, bow to the east
    for i in range(1, 5):
        for dz, face in ((0, "south"), (2, "north")):
            b.set(x + i, LEVEL, z + dz, f"spruce_stairs[facing={face},half=top,waterlogged=true]")
            b.set(x + i, LEVEL + 1, z + dz, "dark_oak_slab[type=bottom]")
        b.set(x + i, LEVEL, z + 1, "spruce_slab[type=top]" if i in (2, 4) else "spruce_slab[type=bottom]")
    for i, face in ((0, "east"), (5, "west")):
        b.set(x + i, LEVEL, z + 1, f"spruce_stairs[facing={face},half=top,waterlogged=true]")
        b.set(x + i, LEVEL + 1, z + 1, "dark_oak_slab[type=bottom]" if i == 0 else "dark_oak_stairs[facing=west,half=top]")

    for (x, z), y in sorted(ground.items()):
        moored = STAIR[1] - 1 <= x <= x1 + 6 and z0 - 2 <= z <= z1 + 5
        if not -2 <= z <= WIDTH + 1 and not moored and b.get(x, LEVEL + 1, z) == AIR:
            patch, v, d = value_noise3(x, 4, z, 6, 21), hash01(x, 4, z, 22), shore(x, z)
            wet = any(b.get(x + i, LEVEL, z + k) == WATER for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if y == LEVEL and wet and patch > 0.5 and v < 0.75:
                if b.get(x, y, z) == "minecraft:gravel":
                    b.set(x, y, z, "sand")
                b.fill(x, y + 1, z, x, y + 1 + int(v * 4), z, "sugar_cane")
            elif b.get(x, LEVEL, z) == WATER and -4 < d and patch > 0.55 and v < 0.35:
                b.set(x, LEVEL + 1, z, "lily_pad")


# --- the bridge -----------------------------------------------------------------------------------------------
def masonry(x, y):
    """The piece of the arch ring in this cell: what the curve leaves of it, cut to the nearest stair or slab."""
    def where(dx, dy):
        r = math.hypot(x + dx - MID, y + dy - CY)
        return -1 if r < R else 1 if r > R + RING else 0

    quarters = {(dx, dy): where(dx, dy) for dx in (-.25, .25) for dy in (.25, .75)}
    inside = sum(q == -1 for q in quarters.values())
    outside = sum(q == 1 for q in quarters.values())
    if inside + outside >= 3 or outside == 2 and inside:
        return None
    half, n, kind = ("top", inside, -1) if inside else ("bottom", outside, 1)
    if n == 0:
        return "block"
    if n == 2:
        return f"slab[type={half}]" if quarters[(-.25, .25 if inside else .75)] == kind and quarters[(.25, .25 if inside else .75)] == kind else "block"
    gone = next(k for k, q in quarters.items() if q == kind)
    return f"stairs[facing={'west' if gone[0] > 0 else 'east'},half={half}]"


def dressed(stone, piece):
    f = family(stone)
    if piece == "block":
        return f.block
    name, _, rest = piece.partition("[")
    return f"{f.get(name)}[{rest}"


def bridge(b):
    z0, z1 = 0, WIDTH - 1
    # the body: abutments down to the river bed, rubble above the arch, one block back from the faces
    for x in range(MID - END, MID + END + 1):
        top = math.floor(road(x)) - 1
        d = abs(x - MID)
        for y in range(BED - 1, top + 1):
            if d >= HALF + .5:
                deep = range(z0, z1 + 1)
            elif y >= SPRING and math.hypot(d, y + .5 - CY) > R + .5:
                deep = range(z0 + 1, z1)
            else:
                continue
            for z in deep:
                b.set(x, y, z, "white_wool")
    # the ring, right through the bridge
    for x in range(-2, SPAN + 3):
        for y in range(int(SPRING), int(ROAD) - 1):
            piece = masonry(x, y)
            for z in range(z0, z1 + 1):
                if piece and (z in (z0, z1) or piece == "block" or "top" in piece):
                    b.set(x, y, z, dressed("stone_brick" if z0 < z < z1 else "polished_andesite" if "stairs" in piece else "smooth_stone", piece))
    for z in (z0, z1):
        b.set(MID, int(ROAD) - 2, z, "chiseled_stone_bricks")                # the keystone
    # buttresses with a stepped foot on the abutments, below their lanterns
    for x in (0, SPAN):
        out = -1 if x == 0 else 1
        for z, dz, face in ((z0, -1, "south"), (z1, 1, "north")):
            b.fill(x, BED - 1, z + dz, x, int(road(x)) - 3, z + dz, "stone_bricks")
            b.set(x, int(road(x)) - 2, z + dz, f"stone_brick_stairs[facing={face},half=bottom]")
            b.fill(x + out, BED - 1, z + dz, x + 2 * out, 2, z + dz, "stone_bricks")
            b.fill(x + out, 3, z + dz, x + 2 * out, 3, z + dz, f"stone_brick_stairs[facing={face},half=bottom]")
    paint.weather(b, "white_wool", RUBBLE, reach=3, seed=4)

    # cornice, parapet, paving
    paving = Material([("cobblestone", 5), ("andesite", 3), ("mossy_cobblestone", 1)], scale=2.0, seed=6, grain=0.3)
    parapet = Material([("stone_bricks", 5), ("cracked_stone_bricks", 1)], scale=2.0, seed=9)
    for x in range(MID - END, MID + END + 1):
        s = road(x)
        y = math.floor(s)
        half = s != y
        for z, face in ((z0, "south"), (z1, "north")):
            b.set(x, y - 1, z, f"polished_andesite_stairs[facing={face},half=top]")
            b.set(x, y, z, parapet)
            if half:
                b.set(x, y + 1, z, "stone_brick_slab[type=bottom]")
        for z in range(z0 + 1, z1):
            stone = family(paving(x, 0, z).partition(":")[2])
            b.set(x, y - 1, z, stone.block)
            if half:
                b.set(x, y, z, f"{stone.slab}[type=bottom]")
    # a lantern every 6 blocks, on both sides
    for x in range(MID - END, MID + END + 1, STEP):
        y = int(road(x))
        for z in (z0, z1):
            b.set(x, y, z, "chiseled_stone_bricks")
            b.set(x, y + 1, z, "stone_brick_wall")
            b.set(x, y + 2, z, "lantern[hanging=false]")


def age(b):
    """Moss where the river wets the stone."""
    for (x, y, z), state in list(b.blocks.items()):
        name = state.partition(":")[2]
        if name == "stone_bricks" and y < 5 and value_noise3(x, y * 1.5, z, 3, 31) > 0.3 + 0.12 * max(0, y):
            b.set(x, y, z, "mossy_stone_bricks")
    nature.overgrow(b, ((MID - END, 0, -1), (-2, 7, WIDTH)), 0.3, seed=5)
    nature.overgrow(b, ((SPAN + 2, 0, -1), (MID + END, 7, WIDTH)), 0.3, seed=8)


def make_stone_bridge():
    b = Build("stone_bridge")
    ground = river(b)
    bridge(b)
    age(b)
    waterside(b, ground)

    def at(x, z):
        return x, ground[(x, z)] + 1, z

    nature.trail(b, [(-16, 5), (-12, 4), (-7, 2)], ground, 3, seed=2)
    nature.trail(b, [(-12, 4), (-11, 9), (STAIR[0] - 1, 12)], ground, 2, seed=4)
    nature.trail(b, [(SPAN + 7, 2), (SPAN + 11, 1), (SPAN + 16, -2)], ground, 3, seed=3)
    props.bench(b, *at(SPAN + 9, 5), facing="west", wood="spruce", length=2)
    nature.boulders(b, -4, -5, ground, 1.8, 3, seed=2)
    nature.boulders(b, 32, 12, ground, 2.2, 4, seed=5)
    for x, z, kind, size, seed in ((-7, -11, "willow", "medium", 4), (-13, -5, "birch", "medium", 6), (-13, -14, "oak", "medium", 9),
                                   (35, 15, "oak", "large", 3), (30, 19, "birch", "medium", 12), (36, -11, "birch", "small", 15)):
        nature.tree(b, *at(x, z), kind, size=size, seed=seed)
    for i, (x, z) in enumerate(((-14, 10), (-11, 17), (30, -6), (36, 7), (34, -9))):
        nature.bush(b, *at(x, z), 1 + i % 2, seed=i, kind=("oak", "azalea")[i % 2])
    nature.undergrowth(b, ground, 0.15, seed=7)
    light.brighten(b)
    physics.mend(b)
    return b


if __name__ == "__main__":
    run(make_stone_bridge, "stone_bridge")
