"""Request (precise): "A 15x11 two-storey medieval house: cobblestone base, oak frame, gable roof, 6 windows."

Choices: the house of a grain merchant. The frame measures 15x11 exactly; only the roof, the sills and the step
go beyond it. A cobblestone ground storey carries a timbered one in oak and pale plaster, under a dark gable
roof. A cross gable over the door holds the loft hatch and its hoist, with a barrel on its way up. The six
windows: two beside the door, two above them, one in each gable end. Stairs run along the back wall, which has
a kitchen door and no window."""
from _common import run

from mcbuild import Build, Material, elements, interiors, light, nature, physics, plans, props

W, D = 15, 11                       # x 0..14, z 0..10; the front looks south
FLOOR, BEAM, TOP = 1, 5, 9          # ground floor, beam under the upper floor, beam under the roof
POSTS_X, POSTS_Z = (0, 5, 9, 14), (0, 3, 7, 10)
STACK = (12, 3)                     # the chimney, above the kitchen hearth
OAK = "oak_log"
# the upper windows: first cell (x, z), side, width, the cells of the inner wall behind the panes
UPPER = [(2, D - 1, "south", 2, [(2, D - 2), (3, D - 2)]), (11, D - 1, "south", 2, [(11, D - 2), (12, D - 2)]),
         (0, 5, "west", 1, [(1, 5)]), (W - 1, 5, "east", 1, [(W - 2, 5)])]


def _stair(kind, facing, half="bottom"):
    return f"{kind}_stairs[facing={facing},half={half},shape=straight]"


def _ground(b):
    """Gentle relief, level under the house and its yard."""
    ground = nature.terrain(b, -12, -12, 25, 23, 0, 1.6, scale=22, seed=11)
    for (x, z), y in list(ground.items()):
        d = max(0, -3 - x, x - 19, -4 - z, z - 15)
        new = round(y * min(1, d / 5))
        for yy in range(min(y, new), max(y, new) + 1):
            b.set(x, yy, z, "air" if yy > new else "dirt")
        b.set(x, new, z, "grass_block")
        ground[(x, z)] = new
    return ground


def _walls(b, stone, plaster):
    plan = plans.Plan((0, 0, W - 1, D - 1))
    plans.base(b, plan, -3, FLOOR, stone)
    for y0, y1, fill in ((FLOOR + 1, BEAM, stone), (BEAM + 1, TOP, plaster)):
        for x, z in plan.cells:
            b.fill(x, y0, z, x, y1, z, "air")
        # stone stands one block behind its posts; plaster fills the frame, so the upper storey seems to jut out
        for x, z in plan.inner if y0 < BEAM else plan.inner | plan.ring:
            for y in range(y0, y1 + 1):
                b.set(x, y, z, fill(x, y, z))
        for x in POSTS_X:
            for z in (0, D - 1):
                elements.beam(b, (x, y0, z), (x, y1, z), "oak")
        for z in POSTS_Z:
            for x in (0, W - 1):
                elements.beam(b, (x, y0, z), (x, y1, z), "oak")
        for z in (0, D - 1):
            elements.beam(b, (0, y1, z), (W - 1, y1, z), "oak")
        for x in (0, W - 1):
            elements.beam(b, (x, y1, 1), (x, y1, D - 2), "oak")
    for y in (FLOOR, BEAM):
        plans.floor(b, plan, y, "spruce_planks")
    b.fill(1, TOP, 1, W - 2, TOP, D - 2, "spruce_planks")          # the loft runs under the whole roof
    for x, z in plan.ring:                                       # the foot of the stone wall spreads between the posts
        if b.get(x, FLOOR + 1, z) == "minecraft:air":
            side = "south" if z == 0 else "north" if z == D - 1 else "east" if x == 0 else "west"
            b.set(x, FLOOR + 1, z, _stair("cobblestone", side))


def _roof(b, plaster):
    plans.roof(b, [(0, 0, W - 1, D - 1, "x"), (5, 6, 9, D - 1, "z", TOP + 3)], TOP + 1, "dark_oak", trim="spruce")

    def under_roof(x, z, spec):
        y = TOP + 1
        while b.get(x, y, z) == "minecraft:air":
            b.set(x, y, z, spec(x, y, z) if callable(spec) else spec)
            y += 1
    for x in (0, W - 1):                                          # gable ends: an oak truss filled with plaster
        for z in (3, 5, 7):
            under_roof(x, z, f"{OAK}[axis=y]")
        for z in range(D):
            under_roof(x, z, plaster)
        for z in range(3, 8):
            b.set(x, TOP + 4, z, f"{OAK}[axis=z]")
    for x in range(5, 10):                                        # the cross gable
        under_roof(x, D - 2, plaster)
    for x in (5, 9):
        under_roof(x, D - 1, f"{OAK}[axis=y]")


def _openings(b):
    south, north = D - 2, 1
    elements.door(b, 7, FLOOR + 1, south, "south", wood="oak")
    b.set(7, FLOOR + 1, D - 1, "air")
    b.set(7, FLOOR, D, _stair("cobblestone", "north"))
    elements.door(b, 10, FLOOR + 1, north, "north", wood="oak", hinge="right")
    b.set(10, FLOOR + 1, 0, "air")
    b.set(10, FLOOR, -1, _stair("cobblestone", "south"))
    for x, z in ((7, D - 1), (10, 0)):
        b.set(x, BEAM - 1, z, "lantern[hanging=true]")

    for x in (2, 11):                                             # six windows: two in the stone, the spread foot is their sill
        elements.window(b, x, FLOOR + 2, south, "south", width=2, shutters="oak")
    for x, z, side, width, behind in UPPER:                       # four in the frame
        elements.window(b, x, BEAM + 2, z, side, width=width, recess=0, sill="oak", shutters="oak")
        if side == "south":
            elements.flower_box(b, x, BEAM + 2, z, side, width=width, wood="oak")
        for cx, cz in behind:                                     # the wall is two blocks thick here: open it behind the panes
            b.fill(cx, BEAM + 2, cz, cx, BEAM + 3, cz, "glass_pane")


def _hoist(b):
    """The loft hatch in the cross gable: closed leaves, a beam that sticks out, a barrel on its chain."""
    for y in (TOP + 1, TOP + 2):
        b.set(7, y, D - 2, "spruce_trapdoor[facing=north,half=bottom,open=true]")
    elements.beam(b, (7, TOP + 4, D - 2), (7, TOP + 4, D + 1), "oak")
    b.fill(7, BEAM + 3, D + 1, 7, TOP + 3, D + 1, "iron_chain[axis=y]")
    b.set(7, BEAM + 2, D + 1, "barrel[facing=up]")


def _braces(b):
    """Knee braces under the beams, in the panels that have no window."""
    for y in (BEAM - 1, TOP - 1):
        for a, c in zip(POSTS_X, POSTS_X[1:]):
            b.set(a + 1, y, 0, _stair("oak", "west", "top"))
            b.set(c - 1, y, 0, _stair("oak", "east", "top"))
        for x in (0, W - 1):
            b.set(x, y, 1, _stair("oak", "north", "top"))
            b.set(x, y, D - 2, _stair("oak", "south", "top"))
        b.set(6, y, D - 1, _stair("oak", "west", "top"))
        b.set(8, y, D - 1, _stair("oak", "east", "top"))


def _inside(b, brick):
    y0, y1, y2 = FLOOR + 1, BEAM + 1, TOP + 1
    stairs = interiors.staircase(b, 6, y0, 2, "west", 4, "oak")
    # kitchen hearth, its flue through the bedroom and the loft
    cx, cz = STACK
    for z in (cz - 1, cz + 1):
        b.fill(cx, y0, z, cx, y0 + 1, z, brick)
        b.set(cx, y0 + 2, z, "brick_slab[type=bottom]")
    b.set(cx, FLOOR, cz, "bricks")
    b.set(cx, y0, cz, "campfire[facing=west,lit=true,signal_fire=false]")
    b.fill(cx, y0 + 2, cz, cx, TOP + 4, cz, brick)
    elements.chimney(b, cx, cz, None, None, brick, smoke=True)

    # upper floor: a wall with a door between the counting room (stairs, ladder) and the bedroom
    b.fill(8, y1, 2, 8, TOP - 1, D - 3, "stripped_oak_wood[axis=y]")
    elements.door(b, 8, y1, 7, "west", wood="spruce")
    b.fill(7, y1, 4, 7, TOP, 4, "ladder[facing=west]")
    b.set(7, y2, 4, "spruce_trapdoor[facing=west,half=bottom,open=true]")

    interiors.furnish(b, 2, 2, 7, D - 3, y0, "dining", "oak", hearth=None, keep=stairs, seed=3)
    interiors.furnish(b, 8, 2, 12, D - 3, y0, "kitchen", "oak", hearth=None,
                      keep={(cx - 1, z) for z in range(2, 5)}, seed=4)
    interiors.furnish(b, 2, 2, 7, D - 3, y1, "library", "oak", "green", None, stairs | {(2, 3), (3, 3), (6, 4), (7, 4)}, 5)
    interiors.furnish(b, 9, 2, 12, D - 3, y1, "bedroom", "oak", "red", None, (), 6)
    interiors.furnish(b, 1, 3, 13, 7, y2, "storage", "oak", hearth=None,
                      keep={(x, z) for x in (6, 7, 8) for z in range(3, 8)}, seed=7)
    props.crates(b, 3, y2, 7, 6, seed=1)                          # what came up by the hoist
    props.crates(b, 10, y2, 7, 6, seed=4)
    props.crates(b, 3, y2, 3, 5, seed=9)
    for _, _, _, _, behind in UPPER:                              # furnish() has seen the windows: leave a deep board inside
        for x, z in behind:
            b.fill(x, BEAM + 2, z, x, BEAM + 3, z, "air")


def _outside(b, ground):
    nature.trail(b, [(7, 12), (7, 15), (4, 19), (6, 23)], ground, 3, ("dirt_path", "dirt_path", "coarse_dirt"), seed=3)
    nature.trail(b, [(7, 14), (14, 14), (18, 8), (16, -2), (10, -2)], ground, 2, ("dirt_path", "coarse_dirt"), seed=4)
    props.bench(b, 2, 1, D + 1, "south", "oak", 2)
    props.crates(b, 11, 1, D + 1, 5, seed=2)
    props.cart(b, 14, 1, 17, "west", "oak", load="barrels", seed=3)
    props.lamp_post(b, 3, ground[(3, 15)] + 1, 15, "hanging", "oak", facing="east")
    props.lamp_post(b, 19, ground[(19, 3)] + 1, 3, "hanging", "oak", facing="west")
    props.woodpile(b, 4, 1, -1, "north", "oak", 5, 2, seed=4)
    props.garden_bed(b, -9, 1, -4, 8, 0, wood="oak", seed=5)
    nature.overgrow(b, box=((-1, 1, -1), (W, TOP, D)), amount=0.12, seed=6)
    for i, (x, z, kind) in enumerate(((-2, D + 1, "flowering_azalea"), (W + 1, D, "oak"), (W + 1, -1, "oak"), (21, 3, "azalea"))):
        nature.bush(b, x, ground[(x, z)] + 1, z, 1, seed=i, kind=kind)
    # trees to the left and the right of both views, never in front of the house
    for x, z, kind, size, seed in ((-6, -7, "oak", "medium", 4), (1, -9, "birch", "medium", 5), (-10, -1, "birch", "small", 6),
                                   (20, 14, "oak", "small", 7), (22, 19, "birch", "medium", 8)):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind, size=size, seed=seed)
    nature.boulders(b, 21, -7, ground, 1.6, 3, seed=2)
    nature.undergrowth(b, ground, 0.14, seed=7, keep={(x, z) for x in range(5, 10) for z in range(11, 15)})


def make_medieval_house(outside=True):
    b = Build("medieval_house")
    stone = Material([("cobblestone", 7), ("andesite", 1)], scale=2.0, seed=1,
                     gradient=(0, 3, [("mossy_cobblestone", 2), ("cobblestone", 3)]))
    plaster = Material(["calcite"])
    brick = Material([("bricks", 4), ("mud_bricks", 1)], seed=5)
    ground = _ground(b)
    _walls(b, stone, plaster)
    _roof(b, plaster)
    _openings(b)
    _hoist(b)
    _braces(b)
    _inside(b, brick)
    if outside:
        _outside(b, ground)
    physics.mend(b)                                              # nothing that the game would drop
    light.brighten(b)                                            # no dark corner for monsters
    return b


if __name__ == "__main__":
    run(make_medieval_house, "medieval_house")
