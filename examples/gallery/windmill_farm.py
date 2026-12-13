"""Request (vague): "A small farm with a windmill, a barn and fields." Built by a Claude that only had the
skill. Choices: a whitewashed tower mill on a mound (gallery, lattice sails, millstones), a red barn with a
gambrel roof, stalls and a hay loft, a farmhouse, two irrigated fields, a paddock and an orchard."""
import math

from _common import run
from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, props, roofs, shapes
from mcbuild.families import family
from mcbuild.noise import hash01, fbm2, value_noise3

X0, X1, Z0, Z1 = -34, 32, -27, 28
MX, MZ, KNOLL = -17, -13, 4                       # the mill and its mound
FLAT = [(1, -23, 28, 18), (-33, 6, 25, 26), (-6, -11, 12, 28)]
HOUSE = (2, -22, 18, -12)
BARN = (8, 4, 24, 16)
F = "dark_oak"

plaster = Material([("calcite", 5), ("white_concrete", 2)], scale=2.0, seed=2)
stone = Material([("cobblestone", 3), ("stone", 1), ("andesite", 1)], seed=1,
                 gradient=(-1, 2, [("mossy_cobblestone", 2), ("cobblestone", 1)]))
red = Material([("mangrove_planks", 5), ("stripped_mangrove_wood[axis=y]", 2)], scale=2.5, seed=5)
SLATE = ["cobbled_deepslate", "deepslate_tile"]


def height(x, z):
    d = min(max(a - x, x - c, bz - z, z - e, 0) for a, bz, c, e in FLAT)
    roll = (fbm2(x, z, 22, seed=11) - 0.45) * 5 * min(1.0, d / 7)
    r = math.hypot(x - MX, z - MZ) + 1.6 * (value_noise3(x, 0, z, 6.0, 3) - 0.5)
    t = min(1.0, max(0.0, (16 - r) / 8.0))
    return round(max(-1, min(2, roll)) * (1 - t) + KNOLL * t * t * (3 - 2 * t))


def mill(b):
    BASE, G1, G2, G3, TOP = 5, 10, 15, 20, 25
    rad = lambda y: 4.9 - 1.5 * (y - BASE) / (TOP - BASE)   # the toolkit adds half a block
    shapes.cylinder(b, MX, MZ, 0, BASE, 5.6, "gray_wool")
    for y in range(BASE + 1, TOP + 1):
        shapes.cylinder(b, MX, MZ, y, y, rad(y), "air")
        shapes.cylinder(b, MX, MZ, y, y, rad(y), "gray_wool" if y < BASE + 4 else "white_wool", hollow=True)
    def floor(y, mat="spruce_planks"):
        for x in range(MX - 5, MX + 6):
            for z in range(MZ - 5, MZ + 6):
                if (x - MX) ** 2 + (z - MZ) ** 2 <= (rad(y) + 0.5) ** 2 and "wool" not in b.get(x, y, z) or y == BASE and (x - MX) ** 2 + (z - MZ) ** 2 <= 20:
                    b.set(x, y, z, mat)
    for y in (BASE, G1, G2, G3):
        floor(y)

    def wall(dx, dz, y, far=7):
        """the outermost wall cell on that side"""
        for k in range(far, 0, -1):
            if b.get(MX + dx * k, y, MZ + dz * k) != "minecraft:air":
                return MX + dx * k, MZ + dz * k
    sides = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}

    def win(y, facing, h=2, shut=True):
        x, z = wall(*sides[facing], y)
        elements.window(b, x, y, z, facing, height=h, sill="spruce", shutters="dark_oak" if shut else None,
                        lintel="stripped_dark_oak_log[axis=%s]" % ("x" if facing in ("north", "south") else "z"))
    win(BASE + 2, "east"); win(BASE + 2, "west")
    for f in ("east", "west", "north"):
        win(G2 + 2, f)
    win(G1 + 2, "north")
    win(G3 + 2, "north", 1, False)
    win(G2 + 1, "south", 2)

    # gallery (the miller's stage)
    inner = {(x, z) for x in range(MX - 6, MX + 7) for z in range(MZ - 6, MZ + 7) if (x - MX) ** 2 + (z - MZ) ** 2 <= (rad(G1) + 0.5) ** 2}
    ring = {(x, z) for x in range(MX - 9, MX + 10) for z in range(MZ - 9, MZ + 10)
            if (x - MX) ** 2 + (z - MZ) ** 2 <= 7.5 ** 2} - inner
    for x, z in ring:
        rim = any((x + dx, z + dz) not in ring | inner for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        b.set(x, G1, z, "dark_oak_planks" if rim else "spruce_slab[type=top]")
        if rim:
            b.set(x, G1 + 1, z, "dark_oak_fence")
    for f, (dx, dz) in sides.items():                 # struts: straight ones and corner ones
        back = elements.OPPOSITE[f]
        b.set(MX + 6 * dx, G1 - 1, MZ + 6 * dz, f"dark_oak_stairs[facing={back},half=top]")
        b.set(MX + 7 * dx, G1 - 1, MZ + 7 * dz, "dark_oak_fence") if f != "south" else None
    for sx in (-1, 1):
        for sz in (-1, 1):
            for k, (ax, az) in enumerate(((5, 5), (5, 2), (2, 5))):
                if k == 0:
                    b.fill(MX + 5 * sx, 4, MZ + 5 * sz, MX + 5 * sx, G1 - 1, MZ + 5 * sz, "dark_oak_log[axis=y]")
            b.set(MX + 5 * sx, 4, MZ + 5 * sz, "cobblestone")
            b.set(MX + 4 * sx, G1 - 1, MZ + 5 * sz, f"dark_oak_stairs[facing={'east' if sx > 0 else 'west'},half=top]")
            b.set(MX + 5 * sx, G1 - 1, MZ + 4 * sz, f"dark_oak_stairs[facing={'south' if sz > 0 else 'north'},half=top]")
    for f in ("east", "west"):
        x, z = wall(*sides[f], G1 + 1, far=5)
        elements.door(b, x, G1 + 1, z, f, wood=F)
        b.set(x, G1 + 3, z, "stripped_dark_oak_log[axis=z]")
        b.set(x + sides[f][0], G1 + 3, z, "dark_oak_slab[type=bottom]")
    # ground door, under the gallery
    x, z = wall(0, 1, BASE + 1)
    elements.door(b, x, BASE + 1, z, "south", wood=F, frame=F)
    b.set(x, BASE, z, "stone_bricks")
    b.set(x, BASE, z + 1, "cobblestone_stairs[facing=north,half=bottom]")
    for s in (-1, 1):
        b.set(x + s, BASE, z + 1, "cobblestone_stairs[facing=north,half=bottom]")
    b.set(x + 2, G1, z + 1, "dark_oak_planks"); b.set(x + 2, G1 - 1, z + 1, "lantern[hanging=true]")
    for dx, dz in ((5, 5), (-5, 5), (5, -5), (-5, -5)):
        b.set(MX + dx, G1 + 1, MZ + dz, "dark_oak_fence"); b.set(MX + dx, G1 + 2, MZ + dz, "lantern[hanging=false]")

    # head: corbelled band and conical cap with flared eaves
    shapes.cylinder(b, MX, MZ, TOP, TOP, rad(TOP) + 1, "dark_oak_planks", hollow=True)
    shapes.cylinder(b, MX, MZ, TOP + 1, TOP + 1, rad(TOP) + 0.2, "dark_oak_planks", hollow=True)
    roof = lambda x, y, z: "minecraft:cobbled_deepslate" if y < TOP + 4 else "minecraft:deepslate_tiles"
    roofs.spire(b, MX, MZ, TOP + 1, 4, roof, height=11, overhang=1, tip="lightning_rod")

    # windshaft and sails
    HY, SZ = TOP - 1, MZ + 7
    b.fill(MX, HY, MZ - 2, MX, HY, SZ + 1, "stripped_dark_oak_log[axis=z]")
    b.set(MX, HY, SZ + 2, "dark_oak_button[face=wall,facing=south]")
    b.fill(MX - 1, HY + 1, MZ + 4, MX + 1, HY + 1, MZ + 5, "dark_oak_slab[type=bottom]")
    sails(b, HY, SZ, 45, 14.5)

    # machinery: great wheel, upright shaft, stones
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if 2.5 < dx * dx + dy * dy <= 5.5 and b.get(MX + dx, HY + dy, MZ + 1) == "minecraft:air":
                b.set(MX + dx, HY + dy, MZ + 1, "spruce_planks")
    b.fill(MX, G1 + 3, MZ, MX, HY - 1, MZ, "stripped_spruce_log[axis=y]")
    b.fill(MX - 1, G1 + 1, MZ - 1, MX + 1, G1 + 1, MZ + 1, "stripped_spruce_log[axis=x]")
    b.fill(MX - 1, G1 + 2, MZ - 1, MX + 1, G1 + 2, MZ + 1, "smooth_stone_slab[type=bottom]")
    b.set(MX, G1 + 2, MZ, "smooth_stone")

    s1 = interiors.staircase(b, MX - 3, BASE + 1, MZ - 3, "east", 5)
    interiors.furnish(b, MX - 4, MZ - 4, MX + 4, MZ + 4, BASE + 1, "storage", hearth=None, keep=s1, seed=3)
    s2 = interiors.staircase(b, MX + 2, G1 + 1, MZ + 3, "west", 5)
    for i, (dx, dz) in enumerate(((3, -2), (2, -3), (-3, 1), (-3, -1))):
        if b.get(MX + dx, G1 + 1, MZ + dz) == "minecraft:air" and (MX + dx, MZ + dz) not in s1 | s2:
            b.set(MX + dx, G1 + 1, MZ + dz, ("barrel[facing=up]", "hay_block[axis=y]", "composter[level=5]", "barrel[facing=up]")[i])
    for dx, dz, g in ((2, -2, "hay_block[axis=y]"), (3, -1, "barrel[facing=up]"), (3, 0, "barrel[facing=up]"), (2, -1, "white_wool")):
        b.set(MX + dx, G2 + 1, MZ + dz, g if g != "white_wool" else "bone_block[axis=y]")
    for y in (BASE, G1, G2):
        b.set(MX + 1, y + 4, MZ, "lantern[hanging=true]")
    b.set(MX, BASE + 4, MZ, "air")
    for y in range(G2 + 1, G3 + 1):                     # ladder to the cap
        b.set(MX - 1, y, MZ + 0, "ladder[facing=west]")


def sails(b, hy, z, angle, L):
    """Four lattice sails in the plane z; white cloth on the trailing side of each spar."""
    n = int(L) + 4
    for dx in range(-n, n + 1):
        for dy in range(-n, n + 1):
            best = None
            for k in range(4):
                a = math.radians(angle + 90 * k)
                u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
                if u < -0.5 or u > L:
                    continue
                if -0.72 <= v <= 0.3:
                    best = "spar"; break
                if 3.2 <= u and 0.3 < v <= 4.3:
                    best = "edge" if v > 3.4 or u > L - 0.9 else "batten" if abs((u - 3.2) % 3.7 - 2.9) < 0.4 else "cloth"
                    break
            if best == "spar":
                b.set(MX + dx, hy + dy, z, "dark_oak_planks")
            elif best == "cloth":
                b.set(MX + dx, hy + dy, z, "white_wool")
            elif best == "batten":
                b.set(MX + dx, hy + dy, z, "spruce_trapdoor[facing=south,half=bottom,open=true]")
            elif best == "edge":
                b.set(MX + dx, hy + dy, z, "dark_oak_fence")


def house(b):
    x0, z0, x1, z1 = HOUSE
    FL, TOP = 1, 5
    b.fill(x0, -3, z0, x1, FL, z1, stone)
    b.fill(x0 + 1, FL, z0 + 1, x1 - 1, FL, z1 - 1, "spruce_planks")
    b.fill(x0, FL + 1, z0, x1, TOP + 10, z1, "air")
    b.walls(x0 + 1, FL + 1, z0 + 1, x1 - 1, TOP, z1 - 1, plaster)
    b.fill(x0 + 2, TOP, z0 + 2, x1 - 2, TOP, z1 - 2, "spruce_planks")
    px, pz = range(x0, x1 + 1, 4), (z0, z0 + 3, z0 + 7, z1)
    for x in px:
        for z in (z0, z1):
            elements.beam(b, (x, FL + 1, z), (x, TOP, z), F)
    for z in pz:
        for x in (x0, x1):
            elements.beam(b, (x, FL + 1, z), (x, TOP, z), F)
    for z in (z0, z1):
        elements.beam(b, (x0, TOP, z), (x1, TOP, z), F)
    for x in (x0, x1):
        elements.beam(b, (x, TOP, z0), (x, TOP, z1), F)
    b.fill(10, FL + 1, z0 + 2, 10, TOP - 1, z1 - 2, plaster)                 # partition
    b.set(10, FL + 1, -15, "air"); b.set(10, FL + 2, -15, "air")
    elements.door(b, 8, FL + 1, z1 - 1, "south", wood="spruce")
    b.set(8, FL, z1 + 1, "cobblestone_stairs[facing=north,half=bottom]")
    b.set(7, FL, z1 + 1, "cobblestone_stairs[facing=north,half=bottom]")
    b.set(9, FL, z1 + 1, "cobblestone_stairs[facing=north,half=bottom]")
    b.set(7, TOP - 1, z1, "lantern[hanging=true]")
    for x in (4, 12, 16):
        elements.window(b, x, FL + 2, z1 - 1, "south", sill="spruce", lintel="stripped_spruce_log[axis=x]")
    elements.flower_box(b, 12, FL + 2, z1 - 1, "south")
    elements.flower_box(b, 16, FL + 2, z1 - 1, "south")
    for x in (4, 8, 12, 16):
        elements.window(b, x, FL + 2, z0 + 1, "north", sill="spruce", lintel="stripped_spruce_log[axis=x]")
    for x, f in ((x0 + 1, "west"), (x1 - 1, "east")):
        elements.window(b, x, FL + 2, -17, f, width=1, sill="spruce", shutters="spruce")
    roofs.pitched(b, x0, z0, x1, z1, TOP + 1, SLATE, ridge="x", trim=F, gable_fill=plaster, gable_frame=F)
    for x, f in ((x0, "west"), (x1, "east")):
        b.set(x, TOP + 2, -17, "glass_pane"); b.set(x, TOP + 3, -17, "glass_pane")
    for p in [p for p, st in b.blocks.items() if st == "minecraft:air" and x0 - 1 <= p[0] <= x1 + 1 and z0 - 1 <= p[2] <= z1 + 1 and p[1] > TOP]:
        del b.blocks[p]                                  # dormer() takes air cells for roof
    for x in (6, 14):
        roofs.dormer(b, x, TOP + 3, z1, "south", "deepslate_tile", plaster, trim=F)
    elements.chimney(b, 12, -18, spec=Material([("bricks", 4), ("mud_bricks", 1)], seed=4), smoke=True)
    k = interiors.staircase(b, 5, FL + 1, z0 + 2, "east", 4)
    interiors.furnish(b, 4, z0 + 2, 9, z1 - 2, FL + 1, "kitchen", keep=k | {(9, -15), (8, -14)}, seed=4)
    interiors.furnish(b, 11, z0 + 2, 16, z1 - 2, FL + 1, "living", keep={(11, -15)}, seed=5)
    for z in (z0 + 1, z1 - 1):                          # knee walls: furnish() needs full walls to lean on
        for x in range(x0 + 1, x1):
            for y in (TOP + 1, TOP + 2):
                if b.get(x, y, z) == "minecraft:air":
                    b.set(x, y, z, plaster)
    interiors.furnish(b, 4, -20, 16, -14, TOP + 1, "bedroom", hearth=None, keep=k, seed=6)


def barn(b):
    x0, z0, x1, z1 = BARN
    TOP = 6
    b.fill(x0, -3, z0, x1, 0, z1, stone)
    b.fill(x0, 1, z0, x1, TOP + 14, z1, "air")
    soil = Material([("coarse_dirt", 3), ("packed_mud", 2), ("dirt_path", 2)], scale=2.5, seed=6)
    b.fill(x0 + 1, 0, z0 + 1, x1 - 1, 0, z1 - 1, soil)
    b.walls(x0 + 1, 1, z0 + 1, x1 - 1, TOP, z1 - 1, red)
    b.walls(x0 + 1, 1, z0 + 1, x1 - 1, 1, z1 - 1, stone)
    px, pz = range(x0, x1 + 1, 4), range(z0, z1 + 1, 4)
    for x in px:
        for z in (z0, z1):
            b.set(x, 1, z, "cobblestone"); elements.beam(b, (x, 2, z), (x, TOP, z), F)
    for z in pz:
        for x in (x0, x1):
            b.set(x, 1, z, "cobblestone"); elements.beam(b, (x, 2, z), (x, TOP, z), F)
    for z in (z0, z1):
        elements.beam(b, (x0, TOP, z), (x1, TOP, z), F)
    for x in (x0, x1):
        elements.beam(b, (x, TOP, z0), (x, TOP, z1), F)
    # braces under the tie beams
    for x in px:
        for s, f in ((1, "west"), (-1, "east")):
            if x0 < x + s < x1:
                for z in (z0, z1):
                    b.set(x + s, TOP - 1, z, f"dark_oak_stairs[facing={f},half=top]")
    # big doors: west (open, leaves slid aside) and east (shut)
    for x, out in ((x0, -1), (x1, 1)):
        f = "west" if out < 0 else "east"
        wx = x0 + 1 if out < 0 else x1 - 1
        b.fill(wx, 1, 9, wx, 4, 11, "air" if out < 0 else "air")
        b.fill(wx, 5, 9, wx, 5, 11, "pale_oak_planks")
        if out < 0:
            for a in (5, 13):
                b.fill(x, 1, a, x, 4, a + 2, f"pale_oak_trapdoor[facing={f},half=bottom,open=true]")
            b.fill(x, 5, 9, x, 5, 11, "dark_oak_slab[type=top]")
        else:
            b.fill(wx, 1, 9, wx, 4, 11, f"pale_oak_trapdoor[facing={f},half=bottom,open=true]")
    for x in (10, 14, 18, 22):
        for z, f in ((z0 + 1, "north"), (z1 - 1, "south")):
            if f == "north" and x > 12 or x in (14, 22):
                continue
            elements.window(b, x, 3, z, f, width=1, height=2, sill="dark_oak", shutters="pale_oak")
    roofs.pitched(b, x0, z0, x1, z1, TOP + 1, SLATE, ridge="x", pitch="gambrel", trim=F, gable_fill=red, gable_frame=F)
    # loft hatch, hoist
    for x, out, f in ((x0, -1, "west"), (x1, 1, "east")):
        b.fill(x, TOP + 2, 9, x, TOP + 4, 11, "pale_oak_planks")
        b.fill(x, TOP + 2, 10, x, TOP + 3, 10, "air" if out < 0 else "pale_oak_trapdoor[facing=east,half=bottom,open=true]")
        b.set(x, TOP + 1, 9, red); b.set(x, TOP + 1, 10, "dark_oak_log[axis=z]"); b.set(x, TOP + 1, 11, red)
    b.fill(x0 - 2, TOP + 6, 10, x0 + 2, TOP + 6, 10, "stripped_dark_oak_log[axis=x]")
    b.set(x0 - 2, TOP + 5, 10, "iron_chain[axis=y]"); b.set(x0 - 2, TOP + 4, 10, "iron_chain[axis=y]")
    b.set(x0 - 2, TOP + 3, 10, "hay_block[axis=x]")
    # inside: loft over the back half, stalls below
    b.fill(15, TOP, z0 + 2, x1 - 2, TOP, z1 - 2, "spruce_planks")
    for z in (z0 + 4, z1 - 4):
        elements.beam(b, (15, 1, z), (15, TOP - 1, z), F); elements.beam(b, (19, 1, z), (19, TOP - 1, z), F)
    elements.beam(b, (15, TOP, z0 + 2), (15, TOP, z1 - 2), F)
    b.fill(15, TOP + 1, z0 + 2, 15, TOP + 1, z1 - 2, "dark_oak_fence")
    k = interiors.staircase(b, 10, 1, z1 - 2, "east", 6, railing=True)
    b.set(15, TOP + 1, z1 - 2, "air"); b.set(16, TOP + 1, z1 - 2, "air")
    for side, (za, zb, zf) in enumerate(((z0 + 2, z0 + 3, z0 + 4), (z1 - 3, z1 - 2, z1 - 4))):
        for x in range(16, x1 - 1):
            if x == 19:
                continue
            b.set(x, 1, zf, f"dark_oak_fence_gate[facing={'north' if side else 'south'},open={'true' if x == 17 else 'false'}]" if x in (17, 21) else "dark_oak_fence")
        b.fill(15, 1, za, 15, 1, zb, "dark_oak_fence"); b.fill(19, 1, za, 19, 1, zb, "dark_oak_fence")
        for x in (16, 20):
            z = za if side == 0 else zb
            b.set(x, 1, z, "hay_block[axis=x]"); b.set(x + 1, 1, z, "water_cauldron[level=3]")
        for x in range(16, x1 - 1):
            for z in (za, zb):
                if x != 19 and b.get(x, 1, z) == "minecraft:air" and hash01(x, 1, z, 4) < 0.5:
                    b.set(x, 0, z, "hay_block[axis=x]")
    for x in range(16, x1 - 1):                         # hay stacked in the loft
        for z in range(z0 + 2, z1 - 1):
            edge = min(z - (z0 + 2), (z1 - 2) - z)
            if edge <= 2 and x > 17 and (x, z) not in k:
                for y in range(TOP + 1, TOP + 4 - edge + (hash01(x, 0, z, 8) < 0.4)):
                    if b.get(x, y, z) == "minecraft:air":
                        b.set(x, y, z, f"hay_block[axis={'x' if hash01(x, y, z, 1) < 0.5 else 'z'}]")
    for x, z, s in ((10, 6, "crafting_table"), (11, 6, "barrel[facing=up]"), (12, 6, "smithing_table"), (13, 6, "grindstone[face=floor,facing=south]"),
                    (14, 6, "barrel[facing=south]"), (14, 7, "composter[level=4]"), (10, 7, "hay_block[axis=z]"), (12, 14, "air")):
        if s != "air":
            b.set(x, 1, z, s)
    b.set(11, 2, 6, "lantern[hanging=false]")
    for x in (12,):
        elements.beam(b, (x, TOP, z0 + 2), (x, TOP, z1 - 3), F)
        b.set(x, TOP - 1, 10, "lantern[hanging=true]")
    b.set(17, TOP - 1, 10, "lantern[hanging=true]"); b.set(21, TOP - 1, 10, "lantern[hanging=true]")
    b.set(17, TOP + 1, 10, "lantern[hanging=false]")
    b.set(x0, 4, 8 - 1, "pale_oak_trapdoor[facing=west,half=bottom,open=true]")
    # ventilation turret on the ridge
    top = max(y for (x, y, z), _ in b if x == 18 and z == 10)
    top -= 1
    b.fill(17, top, 9, 19, top, 11, "dark_oak_planks"); b.fill(17, top + 1, 10, 19, top + 1, 10, "dark_oak_planks")
    b.fill(17, top + 1, 9, 19, top + 2, 11, "pale_oak_planks")
    for x, z, f in ((18, 9, "north"), (18, 11, "south"), (17, 10, "west"), (19, 10, "east")):
        b.set(x, top + 1, z, f"dark_oak_trapdoor[facing={f},half=bottom,open=true]"); b.set(x, top + 2, z, f"dark_oak_trapdoor[facing={f},half=bottom,open=true]")
    b.fill(18, top + 1, 10, 18, top + 2, 10, "dark_oak_planks")
    roofs.hip(b, 17, 9, 19, 11, top + 3, "deepslate_tile", overhang=1)
    b.set(18, top + 5, 10, "lightning_rod[facing=up]")
    # lean-to shelter on the paddock side
    for x in range(14, 25):
        edge = x in (14, 24)
        fam = family(F if edge else "deepslate_tile")
        for z, y, t in ((3, 5, "top"), (2, 5, "bottom"), (1, 4, "top"), (0, 4, "bottom"), (-1, 3, "top")):
            b.set(x, y, z, f"{fam.slab}[type={t}]")
    for x in (14, 19, 24):
        b.set(x, 0, 0, "cobblestone"); elements.beam(b, (x, 1, 0), (x, 3, 0), F)
    elements.beam(b, (14, 3, 0), (24, 3, 0), F)
    for x in (14, 19, 24):
        elements.beam(b, (x, 1, 0), (x, 3, 0), F)
    for x, s in ((16, "hay_block[axis=x]"), (17, "hay_block[axis=x]"), (21, "water_cauldron[level=3]"), (22, "water_cauldron[level=3]")):
        b.set(x, 1, 3, s)
    b.set(17, 2, 3, "hay_block[axis=x]")
    b.set(19, 4, 1, "deepslate_tiles"); b.set(19, 3, 1, "lantern[hanging=true]")
    for z in (8, 12):                                  # lanterns on brackets, beside the doors and along the south wall
        b.set(7, 5, z, "dark_oak_fence"); b.set(7, 4, z, "lantern[hanging=true]")
    for x in (12, 20):
        b.set(x, 5, 17, "dark_oak_fence"); b.set(x, 4, 17, "lantern[hanging=true]")


def field(b, x0, z0, x1, z1, crop, ditch, seed, round_=5):
    """Farmland with softened corners. crop(x, z) -> (block, ages) or a state; ditch(x, z) -> bool."""
    cells = set()
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            ex, ez = min(x - x0, x1 - x), min(z - z0, z1 - z)
            if ex + ez < round_ * value_noise3(x, 0, z, 7.0, seed):
                continue
            cells.add((x, z))
    for x, z in sorted(cells):
        inner = all((x + i, z + j) in cells for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if ditch(x, z) and inner:
            b.set(x, 0, z, "water")
            continue
        c = crop(x, z)
        v = hash01(x, 3, z, seed)
        if c is None:                                      # harvested: stubble
            b.set(x, 0, z, "farmland[moisture=7]" if v < 0.55 else "coarse_dirt")
            if v < 0.55 and hash01(x, 4, z, seed) < 0.5:
                b.set(x, 1, z, "wheat[age=%d]" % (1 + int(v * 4)))
            continue
        b.set(x, 0, z, "farmland[moisture=7]")
        if v > 0.97:
            continue
        kind, full = c
        ripe = 0.62 + 0.55 * value_noise3(x, 8, z, 5.0, seed + 2) + 0.1 * (v - 0.5)
        b.set(x, 1, z, f"{kind}[age={max(1, min(full, round(full * ripe)))}]")
    return cells


def fields(b, ground):
    def west(x, z):
        if z <= 17:
            return None if x > -18 + 2 * value_noise3(x, 0, z, 4.0, 5) and z > 12 else ("wheat", 7)
        return ("carrots", 7) if z in (18, 19, 20) else ("potatoes", 7) if z <= 22 else ("beetroots", 3)
    field(b, -32, 8, -12, 24, west, lambda x, z: z in (12, 21) and not (z == 12 and x in (-21, -20)), 21)
    b.set(-20, 0, 12, "farmland[moisture=7]")
    for x, z, h in ((-15, 15, 2), (-14, 15, 1), (-15, 16, 1), (-13, 13, 1)):
        for y in range(1, h + 1):
            b.set(x, 0, z, "coarse_dirt"); b.set(x, y, z, f"hay_block[axis={'x' if y == 1 else 'z'}]")
    props.scarecrow(b, -24, 1, 15, facing="south")
    props.fence_line(b, [(-11, 7), (-33, 7), (-33, 25), (-11, 25), (-11, 18)], ground, posts=6, worn=0.05, seed=4)
    props.fence_line(b, [(-11, 7), (-11, 12)], ground, posts=6, worn=0, gates=(), seed=5)

    def south(x, z):
        if x > 19:
            return None
        return ("wheat", 7) if x <= 11 else ("beetroots", 3) if x <= 13 else ("carrots", 7) if x <= 16 else ("potatoes", 7)
    field(b, 5, 20, 29, 27, south, lambda x, z: z == 23 and x < 20, 31, 4)
    for i, (x, z) in enumerate(((21, 21), (24, 23), (21, 24), (26, 21), (23, 26), (27, 24), (26, 26), (23, 21))):      # pumpkins and their stems
        f = ("east", "west", "south", "north")[i % 4]
        dx, dz = elements.DIRS[f]
        b.set(x, 0, z, "farmland[moisture=7]")
        b.set(x, 1, z, f"attached_pumpkin_stem[facing={f}]")
        b.set(x + dx, 0, z + dz, "coarse_dirt")
        b.set(x + dx, 1, z + dz, "pumpkin" if i != 3 else "carved_pumpkin[facing=west]")
        for j, k in ((1, 1), (-1, 1), (1, -1)):
            if hash01(x + j, i, z + k, 3) < 0.6 and b.get(x + j, 1, z + k) == "minecraft:air":
                b.set(x + j, 0, z + k, "coarse_dirt"); b.set(x + j, 1, z + k, "oak_leaves[persistent=true]" if i % 2 else "fern")
    props.scarecrow(b, 12, 1, 21, facing="south")


def surroundings(b, ground):
    nature.trail(b, [(0, 28), (-1, 22), (2, 14), (3, 6), (4, -2), (8, -10)], ground, 4, seed=1)
    nature.trail(b, [(2, 10), (5, 10), (8, 10)], ground, 5, seed=2)
    mill_way = [(4, 0), (-3, 0), (-10, -1), (-15, -4), (-17, -7)]
    nature.trail(b, mill_way, ground, 3, seed=3)
    nature.trail(b, [(1, 15), (-5, 15), (-12, 15)], ground, 3, seed=4)
    nature.trail(b, [(5, -5), (10, -6), (14, -5)], ground, 2, seed=5)
    # steps where the way to the mill climbs
    for (x, z), y in list(ground.items()):
        if -20 <= x <= -4 and -8 <= z <= 2 and any(k in b.get(x, y, z) for k in ("dirt_path", "coarse_dirt", "rooted", "gravel")):
            for f, (dx, dz) in (("north", (0, 1)), ("west", (1, 0))):
                n = (x + dx, z + dz)
                if ground.get(n) == y - 1 and "dirt" in b.get(n[0], y - 1, n[1]) or ground.get(n) == y - 1 and "gravel" in b.get(n[0], y - 1, n[1]):
                    b.set(x, y, z, f"cobblestone_stairs[facing={f},half=bottom]"); b.set(x, y + 1, z, "air")
                    break
    # paddock
    mud = Material([("grass_block", 4), ("coarse_dirt", 2), ("mud", 1), ("rooted_dirt", 1)], scale=4, seed=8)
    for x in range(15, 28):
        for z in range(-8, 4):
            if b.get(x, 0, z) == "minecraft:grass_block" and (x < 25 or z < 4):
                b.set(x, 0, z, mud if z < 0 else "coarse_dirt")
    props.fence_line(b, [(14, -1), (14, -9), (28, -9), (28, 4), (25, 4)], ground, posts=4, worn=0.0, gates=((14, -5),), seed=6)
    b.set(25, 1, -6, "water_cauldron[level=3]"); b.set(26, 1, -6, "water_cauldron[level=3]")
    b.set(22, 1, -5, "hay_block[axis=x]")
    # yard
    props.well(b, 9, 1, -2, seed=3)
    props.cart(b, 4, 1, 17, facing="north", load="hay", seed=4)
    props.crates(b, 6, 1, 14, n=4, seed=5)
    props.lamp_post(b, 0, 1, 3, facing="east")
    props.lamp_post(b, -12, ground[(-12, -5)] + 1, -5, facing="south", style="lantern", height=3)
    props.lamp_post(b, -9, 1, 12, facing="west", style="lantern", height=3)
    props.lamp_post(b, 3, 1, 23, facing="west")
    props.lamp_post(b, 12, 1, -8, facing="west", style="lantern", height=3)
    props.woodpile(b, 19, 1, -15, facing="east", kind="oak", length=5, height=2, seed=2)
    b.set(21, 1, -13, "oak_log[axis=y]")
    props.bench(b, 15, 1, -11, facing="south")
    props.flower_bed(b, 3, -11, 5, -11, 0, back="north", seed=4, tall=("rose_bush",))
    props.flower_bed(b, 11, -11, 13, -11, 0, back="north", seed=7, tall=("lilac",))
    props.garden_bed(b, 22, -21, 29, -14, 0, seed=8)
    for x, z in ((-3, -23), (-1, -24)):
        pass
    nature.pond(b, -5, 9, 3, ground, depth=2, seed=2)
    nature.boulders(b, -27, -5, ground, 1.6, 3, seed=5)
    # orchard behind, between the mill and the house
    T = lambda x, z, kind, size, seed, **k: nature.tree(b, x, ground[(x, z)] + 1, z, kind, size=size, seed=seed, **k)
    T(-2, -23, "oak", "small", 31); T(-5, -13, "azalea", "small", 32); T(-5, -18, "oak", "small", 33, leaves=["oak", "flowering_azalea"])
    for i, x in enumerate((-4, -2)):
        b.set(x, ground[(x, -26)] + 1, -26, "spruce_slab[type=top]"); b.set(x, ground[(x, -26)] + 2, -26, "beehive[facing=south,honey_level=5]")
    # frame
    T(-30, -23, "oak", "large", 41); T(-22, -25, "birch", "medium", 42); T(-32, -14, "birch", "small", 43)
    T(30, 18, "oak", "medium", 44); T(30, 8, "birch", "medium", 45)
    T(21, -25, "oak", "small", 47); T(31, -25, "birch", "medium", 48)
    for i, (x, z, k) in enumerate(((-10, -2, "oak"), (-25, -3, "azalea"), (1, -10, "azalea"), (20, -11, "oak"), (7, 17, "oak"), (-9, 5, "oak"), (27, 8, "oak"))):
        nature.bush(b, x, ground[(x, z)] + 1, z, 1, seed=50 + i, kind=k)
    nature.undergrowth(b, ground, 0.13, seed=7)
    for x0, z0, x1, z1 in ((-34, 6, -10, 26), (4, 19, 30, 28), (13, -10, 29, 5)):      # keep the fences and crops clear
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                y = ground.get((x, z), 0)
                if "oak_leaves" in b.get(x, y + 1, z) and "leaves" not in b.get(x, y + 2, z) and hash01(x, 7, z, 3) < 0.85:
                    b.set(x, y + 1, z, "short_grass" if b.get(x, y, z).startswith("minecraft:grass") else "air")


def make_windmill_farm():
    b = Build("windmill_farm")
    ground = nature.terrain(b, X0, Z0, X1, Z1, 0, 1, heightmap=height)
    b.fill(X0, -6, Z0, X1, -5, Z1, "stone")
    for (x, z), y in ground.items():
        for yy in range(-5, y - 3):
            b.set(x, yy, z, "stone")
    mill(b); house(b); barn(b)
    fields(b, ground)
    paint.weather(b, "white_wool", ["calcite", "calcite", "calcite", "white_concrete", "smooth_stone"], box=(MX - 6, 4, MZ - 6, MX + 6, 25, MZ + 5), reach=5, seed=3)
    paint.weather(b, "gray_wool", ["stone", "andesite", "cobblestone", "mossy_cobblestone"], reach=3, seed=4)
    surroundings(b, ground)
    from mcbuild.connect import is_full
    for (x, y, z), st in list(b.blocks.items()):       # a path turns to dirt under a full block
        if "dirt_path" in st and (is_full(b.get(x, y + 1, z)) or "grindstone" in b.get(x, y + 1, z)):
            b.set(x, y, z, "coarse_dirt")
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_windmill_farm, "windmill_farm")
