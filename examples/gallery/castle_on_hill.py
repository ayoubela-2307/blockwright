"""Request 7 (vague): "A castle on a hill."

Pale stone walls, dark slate spires, a rocky crag. The silhouette climbs from the gate to
the keep: curtain wall (low), corner towers (middle), great hall, keep and its stair turret
(the highest point). The shape is built in plain blocks, then painted with paint.weather.
"""
from _common import run
from mcbuild import Build, Material, elements, interiors, light, nature, paint, physics, roofs, shapes

G = 18                                        # plateau ground layer
STONE, BASE = "white_wool", "gray_wool"       # placeholders, painted at the end
PALE = ["calcite", "white_concrete", "smooth_stone", "andesite", "stone", "stone_bricks"]
ROUGH = ["stone", "cobblestone", "stone_bricks", "mossy_stone_bricks"]
SLATE = Material([("deepslate_tiles", 7), ("deepslate_bricks", 2), ("cracked_deepslate_tiles", 1)], scale=5.0, seed=7)
FLOOR = "spruce_planks"


def slit(b, x, y, z, facing):
    elements.window(b, x, y, z, facing, height=2, glass="air")


def round_tower(b, x, z, r, top, roof=True, height=None, foot=G - 8):
    """Plinth, shaft, corbelled head, spire. `top` is the last shaft layer."""
    shapes.cylinder(b, x, z, foot, G + 2, r + 1, BASE)
    shapes.cylinder(b, x, z, G + 3, top, r, STONE)
    shapes.cylinder(b, x, z, G + 1, top, r - 1, "air")
    for y in range(G + 5, top, 6):
        shapes.cylinder(b, x, z, y, y, r - 1, FLOOR)
    elements.machicolation_ring(b, x, z, r, top + 1, STONE, battlement=not roof)
    shapes.cylinder(b, x, z, top + 1, top + 1, r - 1, FLOOR)
    if roof:
        roofs.spire(b, x, z, top + 4, r + 1, SLATE, height=height, tip="lightning_rod")


def square_tower(b, x0, z0, x1, z1, top, foot=G - 8):
    b.fill(x0 - 1, foot, z0 - 1, x1 + 1, G + 1, z1 + 1, BASE)
    b.fill(x0, G + 2, z0, x1, top, z1, STONE)
    b.fill(x0 + 1, G + 1, z0 + 1, x1 - 1, top, z1 - 1, "air")
    for y in range(G, top, 6):
        b.fill(x0 + 1, y, z0 + 1, x1 - 1, y, z1 - 1, FLOOR)


def wall(b, x0, z0, x1, z1, out, top):
    """Curtain wall between two towers, 3 thick, with a battered foot and buttresses."""
    ox, oz = out
    b.fill(x0, G - 8, z0, x1, top, z1, STONE)
    ax, az = min(x0, x0 + ox), min(z0, z0 + oz)
    b.fill(ax, G - 8, az, max(x1, x1 + ox), G + 1, max(z1, z1 + oz), BASE)
    if ox:
        b.fill(x0, top, z0, x1, top, z1, FLOOR)
        x = x0 - 1 if ox < 0 else x1 + 1
        line = [(x, z) for z in range(z0, z1 + 1)]
    else:
        b.fill(x0, top, z0, x1, top, z1, FLOOR)
        z = z0 - 1 if oz < 0 else z1 + 1
        line = [(x, z) for x in range(x0, x1 + 1)]
    face = {(-1, 0): "east", (1, 0): "west", (0, -1): "south", (0, 1): "north"}[out]
    for i, (x, z) in enumerate(line):
        if i % 2 == 0:
            b.set(x, top - 1, z, f"stone_brick_stairs[facing={face},half=top]")
        b.fill(x, top, z, x, top + (2 if i % 3 < 2 else 1), z, STONE)
        if i % 9 == 4:                                       # buttress
            b.fill(x, G + 2, z, x, top - 4, z, STONE)
            b.set(x, top - 3, z, f"stone_brick_stairs[facing={face},half=bottom]")
        elif i % 9 == 0 and 0 < i < len(line) - 1:
            slit(b, x - ox, G + 5, z - oz, {"east": "west", "west": "east", "south": "north", "north": "south"}[face])


def make_castle_on_hill():
    b = Build("castle_on_hill")
    ground = nature.terrain(b, -46, -50, 46, 46, 0, 1,
                            heightmap=nature.crag(0, 0, 27, G, reach=17, ledges=3, seed=11))
    nature.rock_slopes(b, ground, seed=11)

    # the road climbs from the plain to the gate on an earth ramp
    for i, z in enumerate(range(-48, -21)):
        h = max(1, min(G, round(i * G / 22)))
        for x in range(-3, 4):
            edge = abs(x) == 3
            for y in range(0, h + 1):
                b.set(x, y, z, BASE if edge or y < h else "dirt")
            for y in range(h + 1, G + 8):
                if (x, y, z) in b.blocks:
                    b.set(x, y, z, "air")
            if edge:
                b.set(x, h + 1, z, "stone_brick_wall")
            ground[(x, z)] = h
    road = Material([("gravel", 3), ("dirt_path", 2), ("cobblestone", 1)], scale=4.0, seed=43)
    nature.path(b, [(0, -50), (0, -22)], 5, road, ground=ground)

    # curtain walls and corner towers; the south-west tower is the stout old one
    W = 20
    top = G + 9
    wall(b, -W, -W, W, -W + 2, (0, -1), top)
    wall(b, -W, W - 2, W, W, (0, 1), top)
    wall(b, -W, -W, -W + 2, W, (-1, 0), top)
    wall(b, W - 2, -W, W, W, (1, 0), top)
    b.fill(-W + 3, G + 1, -W + 3, W - 3, top + 4, W - 3, "air")
    for x, z, r, t in ((-W, -W, 4, G + 17), (W, -W, 4, G + 15), (W, W, 4, G + 18)):
        round_tower(b, x, z, r, t)
        shapes.cylinder(b, x, z, G, G, r - 1, FLOOR)
    round_tower(b, -W, W, 5, G + 13, roof=False)

    # gatehouse: twin towers and an arch
    for x in (-6, 6):
        round_tower(b, x, -W - 1, 3, G + 14, height=13)
    b.fill(-3, G + 1, -W - 2, 3, G + 13, -W + 3, STONE)
    elements.battlements(b, -3, -W - 2, 3, -W + 3, G + 14, STONE)
    b.fill(-2, G + 1, -W - 5, 2, G + 4, -W + 4, "air")
    b.fill(-1, G + 5, -W - 5, 1, G + 5, -W + 4, "air")
    for z in (-W - 2, -W + 3):
        b.set(-2, G + 5, z, "stone_brick_stairs[facing=west,half=top]")
        b.set(2, G + 5, z, "stone_brick_stairs[facing=east,half=top]")
    for x in range(-2, 3):                                   # raised portcullis
        b.set(x, G + 5, -W, "iron_bars")
        b.set(x, G + 4, -W, "iron_bars")
    for x in (-1, 1):
        slit(b, x, G + 8, -W - 2, "north")
    b.set(0, G + 11, -W - 3, "red_wall_banner[facing=north]")

    # great hall along the east wall, gable roof, tall windows
    hx0, hx1, hz0, hz1 = 5, 15, -8, 14
    b.fill(hx0, G, hz0, hx1, G + 9, hz1, STONE)
    b.fill(hx0 + 1, G + 1, hz0 + 1, hx1 - 1, G + 9, hz1 - 1, "air")
    b.fill(hx0 + 1, G, hz0 + 1, hx1 - 1, G, hz1 - 1, FLOOR)
    for z in range(hz0, hz1 + 1, 4):
        b.fill(hx0 - 1, G, z, hx0 - 1, G + 6, z, STONE)
        b.set(hx0 - 1, G + 7, z, "stone_brick_stairs[facing=east,half=bottom]")
    for z in range(hz0 + 2, hz1, 4):
        if z != -2:
            elements.window(b, hx0, G + 3, z, "west", height=4, sill="stone_brick")
        elements.window(b, hx1, G + 4, z, "east", height=3)
    elements.trim(b, hx0, hz0, hx1, hz1, G + 9, "stone_brick")
    roofs.gable(b, hx0, hz0, hx1, hz1, G + 10, "deepslate_tile", ridge="z", gable_fill=STONE)
    elements.window(b, 10, G + 11, hz0, "north", height=3)
    elements.chimney(b, 13, 8, None, G + 19, Material(["stone_bricks", "cobblestone"]), smoke=True)
    elements.door(b, hx0, G + 1, -2, "west", wood="dark_oak", frame="dark_oak")

    # keep: the tallest mass, pavilion spire, with a stair turret that tops everything
    kx0, kx1, kz0, kz1 = -12, -2, 2, 12
    ktop = G + 24
    square_tower(b, kx0, kz0, kx1, kz1, ktop, foot=G - 3)
    for x, z in ((kx0, kz0), (kx1, kz0), (kx0, kz1), (kx1, kz1)):   # clasping buttresses
        sx, sz = (-1 if x == kx0 else 1), (-1 if z == kz0 else 1)
        b.fill(x, G, z, x + sx, G + 13, z + sz, STONE)
        b.fill(x + sx, G, z, x + sx, G + 13, z - sz, STONE)
        b.fill(x, G, z + sz, x - sx, G + 13, z + sz, STONE)
    for y in (G + 14, G + 19):
        elements.trim(b, kx0, kz0, kx1, kz1, y, "stone_brick")
    elements.machicolation(b, kx0, kz0, kx1, kz1, ktop + 1, STONE)
    b.fill(kx0, ktop + 2, kz0, kx1, ktop + 2, kz1, FLOOR)
    roofs.spire(b, -7, 7, ktop + 4, 6, SLATE, height=17, square=True, tip="lightning_rod")
    for y, h in ((G + 8, 3), (G + 15, 3), (G + 21, 2)):
        for x, z, f in ((-7, kz0, "north"), (-7, kz1, "south"), (kx0, 7, "west"), (kx1, 7, "east")):
            elements.window(b, x, y, z, f, height=h, width=2 if y == G + 15 else 1, sill="stone_brick")
    round_tower(b, kx0, kz0, 2, G + 35, height=13, foot=G - 3)
    for y in range(G + 8, G + 34, 6):
        slit(b, kx0, y, kz0 - 2, "north")
    b.fill(-7, G + 1, kz0 - 1, -5, G + 2, kz0 - 1, "air")
    elements.door(b, -6, G + 1, kz0, "north", wood="dark_oak", frame="dark_oak")

    # slits of the round towers
    for x, z, r, t in ((-W, -W, 4, G + 17), (W, -W, 4, G + 15), (W, W, 4, G + 18), (-W, W, 5, G + 13)):
        for y in (G + 6, G + 12):
            slit(b, x + (r if x > 0 else -r), y, z, "east" if x > 0 else "west")
            slit(b, x, y + 2, z + (r if z > 0 else -r), "south" if z > 0 else "north")
    for x in (-6, 6):
        slit(b, x, G + 9, -W - 4, "north")

    paint.weather(b, STONE, PALE, reach=5, scale=4.0, seed=5)
    paint.weather(b, BASE, ROUGH, reach=4, seed=6)

    # courtyard: paths, a well, planting
    nature.path(b, [(0, -18), (0, -6), (-6, 0)], 3, road, y=G)
    nature.path(b, [(0, -6), (3, -2)], 3, road, y=G)
    shapes.cylinder(b, 0, -11 + 22, G + 1, G + 1, 1, "stone_brick_wall", hollow=True)
    b.set(0, G + 1, 11, "water")
    nature.tree(b, -12, G + 1, -9, kind="oak", seed=5)
    for i, (x, z, kind) in enumerate(((-38, -30, "spruce"), (-41, -24, "spruce"), (-36, -38, "oak"), (36, -40, "oak"),
                                      (41, -33, "spruce"), (40, 30, "spruce"), (34, 40, "oak"), (-38, 38, "oak"),
                                      (-42, 12, "spruce"), (43, -4, "spruce"), (-20, -44, "oak"), (18, -45, "birch"))):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind=kind, seed=60 + i, size="large" if i % 3 == 0 else "medium")
    for i, (x, z, r) in enumerate(((-24, -40, 2.2), (30, -32, 1.8), (-40, 28, 2.0))):
        nature.rock(b, x, ground[(x, z)], z, r, seed=70 + i)
    nature.undergrowth(b, ground, density=0.2, seed=9)
    # a hall to feast in, a keep to live in
    interiors.furnish(b, 6, -7, 14, 2, G + 1, "dining", accent="red", hearth="stone_brick", seed=3)
    interiors.furnish(b, 6, 3, 14, 13, G + 1, "tavern", accent="red", hearth="stone_brick", seed=4)
    stairs = set()
    for i in range(3):
        stairs |= interiors.staircase(b, *((-10, G + 1 + 6 * i, 10, "east") if i % 2 == 0 else (-4, G + 1 + 6 * i, 4, "west")), 6, "spruce")
    for y, room in ((G + 1, "kitchen"), (G + 7, "living"), (G + 13, "library"), (G + 19, "bedroom")):
        interiors.furnish(b, -11, 3, -3, 11, y, room, accent="red", hearth="stone_brick" if room == "living" else None,
                           keep=stairs, seed=y)
    physics.mend(b)                                          # nothing that the game would drop
    light.brighten(b)                                        # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_castle_on_hill, "castle_on_hill")
