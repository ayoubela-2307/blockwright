# Recipe: tower

A round stone tower with a spiral staircase inside, crowned by a steep cone roof or by
battlements. Use it alone (watchtower, wizard tower, lighthouse) or as the corner towers of
a castle.

## Steps

1. **Base:** a plinth one block wider than the tower, sunk 3 blocks, rough and mossy.
2. **Shaft:** a hollow cylinder (`hollow=True`), height 3–5× the diameter, pale stone painted darker towards the foot (`paint.weather`).
3. **Inside:** clear it, lay a floor, and run `spiral_stairs` at radius `r - 1` so the steps rest on the wall.
4. **Openings:** a door at the bottom, arrow slits (1×2, no glass) on alternating sides every 4 blocks.
5. **Top:** a corbelled band (a ring one block wider, 2 high) under the roof, then either a `spire` (steep, with flared eaves) or battlements on the band. For a fortified look use `elements.machicolation_ring` instead of the plain band.
6. **Details:** a lantern by the door, a step, rocks and a path at the foot.

```python
from mcbuild import Build, Material, elements, light, nature, paint, roofs, shapes


def build(radius=4, height=18, top="cone", palette=None, seed=0, roof_rise=3):
    p = palette or {
        "foundation": Material([("cobblestone", 3), ("mossy_cobblestone", 2), ("stone", 1)], seed=seed),
        "wall": "white_wool",                            # placeholder, painted at the end
        "paint": ["calcite", "white_concrete", "smooth_stone", "andesite", "stone", "stone_bricks"],
        "band": Material([("polished_andesite", 3), ("stone_bricks", 1)], seed=seed + 2),
        "roof": Material([("dark_oak_planks", 4), ("spruce_planks", 1)], seed=seed + 3),
        "stairs_family": "stone_brick",
    }
    if top not in ("cone", "battlements"):
        raise ValueError("top must be 'cone' or 'battlements'")
    R, BASE, TOP = radius, 1, 1 + height
    b = Build("tower")
    m = R + 6
    ground = nature.terrain(b, -m, -m, m, m, 0, 1.5, scale=12, seed=seed)

    shapes.cylinder(b, 0, 0, -3, BASE, R + 1, p["foundation"])
    shapes.cylinder(b, 0, 0, BASE + 1, TOP, R, p["wall"], hollow=True)
    shapes.cylinder(b, 0, 0, BASE + 1, TOP + height, R - 1, "air")
    shapes.cylinder(b, 0, 0, BASE, BASE, R - 1, "spruce_planks")
    elements.spiral_stairs(b, 0, 0, BASE + 1, TOP - 2, R - 1, p["stairs_family"])
    shapes.cylinder(b, 0, 0, TOP - 1, TOP - 1, R - 1, "spruce_planks")          # top floor
    b.fill(R - 1, TOP - 1, 0, R - 1, TOP - 1, 0, "air")                          # stair hole

    shapes.cylinder(b, 0, 0, TOP - 1, TOP, R + 1, p["band"], hollow=True)
    slits = [((R, 0), "east"), ((0, -R), "north"), ((-R, 0), "west"), ((0, R), "south")]
    for i, level in enumerate(range(BASE + 5, TOP - 3, 4)):
        for j, ((x, z), facing) in enumerate(slits):
            if (i + j) % 2 == 0 and not (facing == "south" and level < BASE + 5):
                elements.window(b, x, level, z, facing, height=2, glass="air")

    elements.door(b, 0, BASE + 1, R, "south", wood="dark_oak")
    b.set(0, BASE + 3, R, "chiseled_stone_bricks")
    b.set(0, BASE + 4, R + 1, "dark_oak_fence")
    b.set(0, BASE + 3, R + 1, "lantern[hanging=true]")
    b.set(0, BASE, R + 1, "stone_brick_stairs[facing=north,half=bottom,shape=straight]")
    b.set(0, BASE, R + 2, "stone_brick_stairs[facing=north,half=bottom,shape=straight]")

    if top == "cone":
        roofs.spire(b, 0, 0, TOP + 1, R + 1, p["roof"], height=roof_rise * (R + 2) + 1, tip="lightning_rod")
    else:
        deck = Material([("stone_bricks", 3), ("polished_andesite", 1), ("cobblestone", 1)], seed=seed + 7)
        shapes.cylinder(b, 0, 0, TOP, TOP, R, deck)                              # roof deck
        b.fill(R - 1, TOP, 0, R - 1, TOP, 0, "spruce_trapdoor[facing=north,half=top,open=false]")
        elements.battlements_ring(b, 0, 0, TOP + 1, R + 1, p["band"])

    if "paint" in p:                                     # after the openings are cut
        paint.weather(b, p["wall"], p["paint"], reach=6, seed=seed + 1)
    nature.rock(b, R + 2, ground[(R + 2, -R)], -R, 1.5, seed=seed + 4)
    nature.rock(b, -R - 3, ground[(-R - 3, 2)], 2, 1.2, seed=seed + 5)
    nature.bush(b, -R - 1, ground[(-R - 1, -R - 2)] + 1, -R - 2, seed=seed + 6)
    nature.path(b, [(0, R + 3), (1, R + 5), (3, m)], 2, ground=ground)
    light.brighten(b)                                        # no dark corner for monsters
    return b
```

## Variations

- **Wizard tower:** fantasy palette, `roof_rise=4`, a balcony ring (`elements.battlements_ring` with fences) half way up, glowing windows.
- **Lighthouse:** white and red bands (alternate `Material`s every 4 layers), glass lantern room on top with a sea lantern.
- **Ruined tower:** `top="battlements"`, then clear a jagged bite out of one side with `shapes.sphere(..., "air")` and scatter rubble.
- **Square tower:** `b.walls` instead of `cylinder`, `battlements` instead of `battlements_ring`, a `hip` roof.

## Common mistakes

- `height` is the shaft alone: the roof adds `roof_rise * (radius + 2) + 1`. For a total given by the user, subtract it (and the tip) first.
- A stair that does not go round: a turn at radius 3 takes 24 steps, at radius 1 only 8. In a low tower put the spiral close to its core
  (`examples/gallery/deepslate_tower.py` has a two-wide one in slabs).
- A fat short tower: keep the height at 3–5× the diameter.
- Spiral stairs at radius `r` (inside the wall) instead of `r - 1`.
- A squat roof on a tall tower looks like an onion: the spire is at least 3× as high as the tower radius, usually as high as half the shaft.
- Arrow slits with glass panes, or all on one side.
