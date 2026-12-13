# Recipe: castle

A square castle on a hill: curtain walls with a wall walk and battlements, four round
corner towers with spires, a gatehouse with an arched gate, and a keep in the courtyard.
For a richer one (crag, climbing road, great hall, corbelled towers, painted stone) read
`examples/gallery/castle_on_hill.py`. For bigger castles build the parts separately
(subagent mode) and paste them.

## Steps

1. **Hill:** `nature.crag` for a rocky hill with a flat top, then `nature.rock_slopes` so only the steep parts are bare rock.
2. **Curtain walls:** 2 thick, 8–10 high, pale stone painted with `paint.weather`; a wall walk on top behind `battlements`.
3. **Corner towers:** round, 2–4 blocks taller than the walls, hollow, with a `spire` or battlements; vary their heights and leave one without a roof.
4. **Gatehouse:** two square towers flanking an `arch` gate in the middle of the front wall; a path up the hill to it.
5. **Keep:** the tallest volume, in the courtyard, square with a hip roof or battlements and its own corner turret.
6. **Courtyard:** paths, a well, a few small buildings against the walls (use the house recipe at small size), trees outside.

```python
from mcbuild import Build, Material, elements, light, nature, paint, roofs, shapes


def build(size=31, wall_height=9, palette=None, seed=0):
    p = palette or {
        "wall": "white_wool",                            # placeholder, painted at the end
        "paint": ["calcite", "white_concrete", "smooth_stone", "andesite", "stone", "stone_bricks"],
        "foundation": Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=seed + 1),
        "trim": Material([("polished_andesite", 3), ("stone_bricks", 1)], seed=seed + 2),
        "roof": Material([("deepslate_tiles", 5), ("deepslate_bricks", 1)], seed=seed + 3),
        "roof_family": "deepslate_tile",
        "walk": Material([("spruce_planks", 3), ("stone_bricks", 1), ("cobblestone", 1)], seed=seed + 4),
    }
    S, Hw, R = size, wall_height, 3                      # footprint 0..S-1, wall height, tower radius
    G = 4                                                # plateau level
    b = Build("castle")
    c = (S - 1) / 2
    m = 12

    def hill(x, z):
        d = max(abs(x - c), abs(z - c)) - (c + 2)
        return G if d <= 0 else max(0, G - int(d // 2))
    ground = nature.terrain(b, -m, -m, S - 1 + m, S - 1 + m, 0, 1, heightmap=hill, seed=seed)
    nature.rock_slopes(b, ground, seed=seed)
    y0 = G + 1                                           # first layer of the walls

    b.fill(-1, G - 3, -1, S, G, S, p["foundation"])
    for x0, z0, x1, z1 in ((0, 0, S - 1, 1), (0, S - 2, S - 1, S - 1), (0, 0, 1, S - 1), (S - 2, 0, S - 1, S - 1)):
        b.fill(x0, y0, z0, x1, y0 + Hw - 1, z1, p["wall"])
    b.fill(2, G, 2, S - 3, G, S - 3, Material([("grass_block", 3), ("coarse_dirt", 1), ("gravel", 1)]))
    b.fill(0, y0 + Hw - 1, 0, S - 1, y0 + Hw - 1, S - 1, "air")
    for x0, z0, x1, z1 in ((0, 0, S - 1, 1), (0, S - 2, S - 1, S - 1), (0, 0, 1, S - 1), (S - 2, 0, S - 1, S - 1)):
        b.fill(x0, y0 + Hw - 2, z0, x1, y0 + Hw - 2, z1, p["walk"])
    elements.battlements(b, 0, 0, S - 1, S - 1, y0 + Hw - 1, p["wall"])

    th = Hw + 4
    for tx, tz in ((0, 0), (S - 1, 0), (0, S - 1), (S - 1, S - 1)):
        shapes.cylinder(b, tx, tz, G - 2, y0 + th - 1, R, p["wall"], hollow=True)
        shapes.cylinder(b, tx, tz, y0, y0 + th + 8, R - 1, "air")
        shapes.cylinder(b, tx, tz, y0 + th - 2, y0 + th - 1, R + 1, p["trim"], hollow=True)
        roofs.spire(b, tx, tz, y0 + th, R + 1, p["roof"], height=14 + 2 * ((tx + 2 * tz) % 3), tip="lightning_rod")
        for k, (dx, dz, facing) in enumerate(((R, 0, "east"), (0, R, "south"), (-R, 0, "west"), (0, -R, "north"))):
            x, z = tx + dx, tz + dz
            if 0 <= x < S and 0 <= z < S:
                continue                                 # slits only on the outer faces
            elements.window(b, x, y0 + 4 + 3 * (k % 2), z, facing, height=2, glass="air")

    gx = S // 2                                          # gatehouse on the north side (z = 0)
    for ox in (gx - 4, gx + 2):
        b.fill(ox, y0, -2, ox + 2, y0 + Hw + 2, 2, p["wall"])
        elements.battlements(b, ox, -2, ox + 2, 2, y0 + Hw + 3, p["wall"])
    b.fill(gx - 1, y0 + Hw - 1, -2, gx + 1, y0 + Hw + 1, 2, p["wall"])
    shapes.arch(b, gx - 2, -2, gx + 2, -2, y0, 4, 3, "air", depth=5)
    b.fill(gx - 1, y0, -2, gx + 1, y0 + 2, 2, "air")
    b.fill(gx - 1, G, -2, gx + 1, G, 2, Material(["cobblestone", "gravel", "stone_bricks"]))
    b.set(gx - 2, y0 + 3, -3, "lantern[hanging=false]")
    b.set(gx + 2, y0 + 3, -3, "lantern[hanging=false]")

    k0, k1 = int(c) - 5, int(c) + 5                     # keep
    keep_h = Hw + 8
    b.walls(k0, y0, k0, k1, y0 + keep_h - 1, k1, p["wall"])
    for i in range(1, 3):
        b.fill(k0 + 1, y0 + 5 * i, k0 + 1, k1 - 1, y0 + 5 * i, k1 - 1, "spruce_planks")
    elements.trim(b, k0, k0, k1, k1, y0 + keep_h - 1, "stone_brick")
    roofs.hip(b, k0, k0, k1, k1, y0 + keep_h, p["roof_family"], overhang=1)
    elements.door(b, gx, y0, k0, "north", wood="dark_oak")
    for x in (k0 + 2, k1 - 2):
        for level in (y0 + 6, y0 + 11):
            elements.window(b, x, level, k0, "north", height=2, sill="stone_brick")
            elements.window(b, x, level, k1, "south", height=2, sill="stone_brick")
    shapes.cylinder(b, k1, k0, y0, y0 + keep_h + 4, 2, p["wall"])
    roofs.spire(b, k1, k0, y0 + keep_h + 5, 2, p["roof"], height=11, tip="lightning_rod")

    if "paint" in p:                                     # after the openings are cut
        paint.weather(b, p["wall"], p["paint"], reach=5, seed=seed)
    nature.path(b, [(gx, -3), (gx, -7), (gx - 4, -m)], 3, ground=ground)
    nature.path(b, [(gx, 3), (gx, k0 - 1)], 3, y=G)
    for i, (x, z) in enumerate(((-8, 6), (S + 6, 10), (S + 5, S + 6), (-7, S + 4))):
        nature.tree(b, x, ground[(x, z)] + 1, z, kind=("oak", "spruce", "birch", "oak")[i], seed=seed + 10 + i)
    nature.rock(b, -5, ground[(-5, -6)], -6, 1.8, seed=seed + 20)
    nature.undergrowth(b, ground, density=0.2, seed=seed)
    light.brighten(b)                                        # no dark corner for monsters
    return b
```

## Variations

- **Bigger castle:** `size=41`; add towers in the middle of each wall and an inner bailey with its own wall.
- **Ruined castle:** carve gaps out of the walls and one tower with `shapes.sphere(..., "air")`, leave the keep roofless, add moss and vines.
- **Fantasy castle:** fantasy palette, taller thinner towers (`R=2`, spires of 14 or more), more turrets on the keep.
- **Coastal fort:** replace the hill with a cliff edge and water on one side; no gatehouse on the sea side.

## Common mistakes

- Walls one block thick: they look like cardboard. Keep them 2 thick with a walk on top.
- Towers the same height as the walls, or all the same height: the skyline climbs from the gate to the keep.
- Dark walls under dark roofs: the mass turns into one blob. Pale stone, dark slate (or the reverse).
- A flat courtyard of grass only: add paths, a well, sheds against the walls.
- A gate with no path leading to it, or a gate wider than its gatehouse.
