# Recipe: house with wings (inn, tavern, manor, town hall, farmhouse)

Anything better than a box: an L, a T, a U or a courtyard plan, a storey that juts out over the lane, roofs
that meet in valleys, a stair tower in an angle. **Prefer it to the [house](house.md) recipe as soon as the
building is more than a cottage.** It is built on `plans` ([../api.md](../api.md)).

## Steps

1. **Plan:** two or three rectangles, 7 to 11 wide, that overlap: `plans.Plan(main, wing)`. Unequal lengths; one dominates.
2. **Ground floor** in thick masonry (`frame=None`), windows deep in the wall.
3. **Upper floors** in timber, one block out on the street sides (`plan.grown`), on `plans.brackets`.
4. **One roof** for all wings (`plans.roof`), then dormers away from the valleys, chimneys beside the ridges.
5. **One feature that breaks the outline:** here a round stair tower in the inner angle. Others: a porch with its own gable, an oriel
   (a 3-wide bay pushed out 1 block), a clock turret, an arcade.
6. **Rooms:** partitions, then `interiors.furnish` room by room. Look at each floor with `render.floors`.
7. **The outside tells what it is:** sign, benches, barrels and a cart for a tavern; flower beds and gravel for a manor.

```python
from mcbuild import Build, Material, elements, interiors, light, nature, plans, props, roofs, shapes


def build(main=(0, 0, 20, 9), wing=(11, 0, 20, 19), storeys=2, palette=None, tower=True, pitch="swept",
          room="tavern", seed=0):
    """`main` runs along x, `wing` along z towards the south; they share the north-east corner."""
    p = palette or {
        "stone": Material([("stone_bricks", 5), ("cobblestone", 2), ("stone", 2), ("andesite", 1)], scale=2.5, seed=seed + 2,
                          gradient=(0, 4, [("mossy_cobblestone", 1), ("cobblestone", 2)])),
        "wall": Material([("calcite", 5), ("white_concrete", 2)], scale=3.0, seed=seed + 3),
        "frame_family": "dark_oak", "floor": "spruce_planks", "roof_family": "spruce", "trim_family": "dark_oak",
        "spire": "deepslate_tiles", "accent": Material([("bricks", 4), ("mud_bricks", 1)], seed=seed + 5)}
    wood = p["frame_family"]
    b = Build("wings")
    (x0, z0, x1, _), (wx, _, _, z1) = main, wing
    ground = nature.terrain(b, x0 - 12, z0 - 14, x1 + 12, z1 + 10, 0, 0.8, scale=26, seed=seed)

    low = plans.Plan(main, wing)
    high = low.grown(north=1, east=1, south=1)                       # the jetty
    plans.base(b, low, -3, 1, p["stone"])
    bays = plans.storey(b, low, 2, 6, None, p["stone"])
    plans.floor(b, low, 1, p["floor"])
    front = [bay for bay in bays if bay.facing == "north" and bay.width >= 3]
    entry = front[len(front) // 3]
    gate = plans.door(b, entry, wood=wood)
    for bay in bays:
        if bay != entry and bay.width >= 2:
            plans.window(b, bay, 3, width=2, wood=wood)

    for s in range(1, storeys):
        y = 2 + 5 * s
        upper = plans.storey(b, high, y, y + 4, wood, p["wall"])
        for x, z in high.ring | high.inner:
            b.set(x, y, z, f"{wood}_planks")
        plans.floor(b, high, y, p["floor"])
        for i, bay in enumerate(upper):
            plans.window(b, bay._replace(y0=y + 1), y + 2, shutters=i % 3 == 0, flowers=bay.facing == "north" and i % 2 == 0)
    plans.brackets(b, low, high, 6, wood)
    eaves = 2 + 5 * storeys
    ax0, az0, ax1, az1 = high.rects[0]
    bx0, bz0, bx1, bz1 = high.rects[1]
    top = plans.roof(b, [(ax0, az0, ax1, az1, "x"), (bx0, bz0, bx1, bz1, "z")], eaves, p["roof_family"],
                     trim=p["trim_family"], pitch=pitch, gable_fill=p["wall"], gable_frame=wood)
    if pitch != "low":
        roofs.dormer(b, (x0 + wx) // 2, eaves + 1, az0 + 1, "north", p["roof_family"], p["wall"], trim=p["trim_family"])
    for x, z in ((x0 + 4, (az0 + az1) // 2 + 2), ((bx0 + bx1) // 2 + 2, z1 - 4)):
        elements.chimney(b, x, z, None, top + 1, p["accent"], smoke=True)

    keep = set()
    if tower:                                                        # stairs for every storey, in the inner angle
        tx, tz = wx - 4, main[3] + 4
        last = 2 + 5 * (storeys - 1)
        shapes.cylinder(b, tx, tz, -3, 1, 3.3, p["stone"])
        shapes.cylinder(b, tx, tz, 2, eaves + 3, 3.3, p["stone"], hollow=True)
        for x in range(tx - 2, tx + 3):
            for z in range(tz - 2, tz + 3):
                if (x - tx) ** 2 + (z - tz) ** 2 < 8:
                    b.fill(x, 2, z, x, eaves + 3, z, "air")
        elements.spiral_stairs(b, tx, tz, 2, last, 2, p["floor"].removesuffix("_planks"), core=f"{wood}_log[axis=y]",
                                arrive="north", landings=[2 + 5 * s for s in range(1, storeys - 1)])
        for x in range(tx - 3, tx + 4):                              # its head in timber: lighter than stone to the top
            for z in range(tz - 3, tz + 4):
                for y in range(eaves, eaves + 4):
                    if b.get(x, y, z) != "minecraft:air" and (x - tx) ** 2 + (z - tz) ** 2 >= 8:
                        edge = y in (eaves, eaves + 3) or abs(x - tx) == abs(z - tz) or 0 in (x - tx, z - tz)
                        b.set(x, y, z, f"{wood}_planks" if y in (eaves, eaves + 3) else f"{wood}_log[axis=y]" if edge else p["wall"])
        roofs.spire(b, tx, tz, eaves + 4, 3.3, p["spire"], height=10, tip="lightning_rod")
        for s in range(storeys):                                     # a way through both walls on each floor
            y = 2 if s == 0 else 3 + 5 * s
            b.fill(tx, y, main[3] - 1, tx, y + 1, tz - 3, "air")
            b.fill(tx, y - 1, main[3] - 1, tx, y - 1, tz - 2, p["floor"])
            b.fill(tx, y + 2, main[3], tx, y + 2, tz - 3, f"{wood}_planks")
            keep.add((tx, main[3] - 2))
        for y in range(5, eaves + 2, 4):
            b.fill(tx - 3, y, tz, tx - 3, y + 1, tz, "glass_pane")

    def partition(xa, za, xb, zb, y, door, facing):
        b.fill(xa, y, za, xb, y + 2, zb, "stripped_spruce_wood[axis=y]")
        elements.door(b, *door[:1], y, door[1], facing, wood="spruce")
    zb = main[3]
    partition(wx + 2, zb - 1, x1 - 2, zb - 1, 2, (wx + 4, zb - 1), "north")
    interiors.furnish(b, x0 + 2, z0 + 2, x1 - 2, zb - 2, 2, room, keep=keep, seed=seed + 1)
    interiors.furnish(b, wx + 2, zb, x1 - 2, z1 - 2, 2, "kitchen", seed=seed + 2)
    for s in range(1, storeys):
        y, mid = 3 + 5 * s, (x0 + wx) // 2
        partition(x0 + 2, zb - 3, wx + 1, zb - 3, y, (mid - 2, zb - 3), "south")
        elements.door(b, mid + 3, y, zb - 3, "south", wood="spruce")
        b.fill(mid + 1, y, z0 + 1, mid + 1, y + 2, zb - 4, "stripped_spruce_wood[axis=y]")
        partition(wx + 2, zb, x1 - 1, zb, y, (wx + 3, zb), "north")
        rooms = [((x0 + 2, z0 + 1, mid, zb - 4), "red"), ((mid + 2, z0 + 1, wx + 1, zb - 4), "blue"), ((wx + 2, zb + 1, x1 - 1, z1 - 1), "yellow")]
        b.fill(wx + 2, y, z0 + 1, wx + 2, y + 2, zb - 3, "stripped_spruce_wood[axis=y]")
        elements.door(b, wx + 2, y, zb - 4, "west", wood="spruce")
        rooms.append(((wx + 3, z0 + 1, x1 - 1, zb - 1), "green"))
        for (xa, za, xb, zc), colour in rooms:
            interiors.furnish(b, xa, za, xb, zc, y, "bedroom", accent=colour, hearth=None, seed=seed + xa + s)

    gx, gz = gate
    nature.trail(b, [(gx, gz), (gx, gz - 4), (gx - 3, z0 - 14)], ground, 3, seed=seed + 4)
    nature.trail(b, [(x0 - 12, gz - 5), (gx, gz - 4), (x1 + 12, gz - 6)], ground, 4, seed=seed + 5)
    props.bench(b, gx + 3, ground[(gx + 3, gz)] + 1, gz, "north", wood, 3)
    props.lamp_post(b, x1 + 3, ground[(x1 + 3, gz - 2)] + 1, gz - 2, "hanging", facing="west")
    props.cart(b, x0 - 4, ground[(x0 - 4, zb - 1)] + 1, zb - 1, "south", load="barrels", seed=seed)
    b.fill(x0 + 3, 5, az0 - 1, x0 + 3, 6, az0 - 1, f"{wood}_fence")                        # the sign
    b.set(x0 + 3, 6, az0 - 2, "red_wall_banner[facing=north]")
    for i, part in ((-1, "[facing=south,half=top]"), (0, "[facing=south,half=top]"), (1, "[facing=south,half=top]")):   # an awning over the door
        if b.get(gx + i, 5, gz) == "minecraft:air":
            b.set(gx + i, 5, gz, f"{p['roof_family']}_stairs{part}")
    clear = {(x, z) for x, z in ground if x < x1 + 5 and z < z1 + 6}                      # nothing between the house and its visitors
    nature.woods(b, ground, ("oak", "birch"), 0.35, ("small", "medium"), keep=clear, seed=seed + 6)
    nature.undergrowth(b, ground, 0.14, seed=seed + 7, keep={(gx + i, gz + j) for i in (-1, 0, 1) for j in (-1, 0, 1)})
    light.brighten(b)                                        # no dark corner for monsters
    return b
```

## Variations

- **Other plans:** swap the rectangles (longer wing, `wing` narrower than `main`); a T with the wing in the middle (then no tower); a U by
  adding a third rectangle to `Plan` and to `plans.roof`.
- **Three storeys:** `storeys=3`: a town inn. Steep roof (`pitch="steep"`) in the north, `"low"` with wide eaves in the mountains.
- **Manor:** stone on both floors (`frame=None` above too), `"deepslate_tile"` roof, `room="dining"`, gravel and flower beds.
- **More character:** the worked examples [coaching_inn.py](../../examples/gallery/coaching_inn.py) (`examples/gallery/coaching_inn.py`) and
  [windmill_farm.py](../../examples/gallery/windmill_farm.py).

## Common mistakes

- Wings of the same size: one must dominate. Same ridge height everywhere: raise or lower one (`plans.roof` takes a `y` per wing).
- Dormers in a valley, or so close that their roofs touch: one per 6 blocks of eaves.
- Trees in front of the facade: keep the side of the door open, and look at the front (`views=("sw", "ne", "north")`).
- Rooms that nobody can reach: `finish` reports them as `unreachable`. Fix the stairs or the furniture, do not ignore it.
