# Recipe: bridge

A stone arch bridge over a river valley, with piers, parapets and lanterns. The same
method gives viaducts (more arches) and small footbridges (one arch, wood).

## Steps

1. **Valley:** shape the terrain with a `heightmap`: two banks at deck level minus one, sloping down to a river bed; fill water up to the water level.
2. **Body:** one solid block of masonry from the river bed to the deck, a little longer than the gap so it bites into both banks.
3. **Arches:** carve them out of the body with `shapes.arch(..., "air", thickness=<height>)`, leaving piers between them. Odd numbers of arches look best; the middle one can be the widest.
4. **Piers:** add cutwaters (pointed noses) on both sides of each pier, up to just above the water.
5. **Deck:** a mixed paving on top, parapet walls on both edges, lanterns every 6 blocks with `compose.place_along`.
6. **Approaches:** paths on both banks leading to the deck; rocks and reeds at the water's edge.

```python
from mcbuild import Build, Material, compose, nature, shapes


def build(span=24, width=5, height=9, arches=3, palette=None, seed=0):
    p = palette or {
        "masonry": Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("andesite", 1)], seed=seed,
                            gradient=(0, 4, [("mossy_stone_bricks", 2), ("mossy_cobblestone", 1)])),
        "paving": Material([("cobblestone", 2), ("stone_bricks", 2), ("andesite", 1), ("gravel", 1)],
                           scale=1.5, seed=seed + 1),
        "parapet": Material([("stone_brick_wall", 3), ("mossy_stone_brick_wall", 1)], seed=seed + 2),
    }
    H, WATER = height, 2
    b = Build("bridge")

    def valley(x, z):
        if x <= 0 or x >= span:
            return H - 1
        return max(0, H - 1 - min(x, span - x))
    ground = nature.terrain(b, -12, -8, span + 12, width + 7, 0, 1, heightmap=valley, seed=seed)

    b.fill(-2, 0, 0, span + 2, H - 1, width - 1, p["masonry"])                  # body
    piers = [round(span * i / arches) for i in range(1, arches)]
    edges = [0] + [e for c in piers for e in (c - 1, c + 1)] + [span]
    for a, c in zip(edges[::2], edges[1::2]):
        shapes.arch(b, a + 1, 0, c - 1, 0, 0, H - 3, H, "air", depth=width)
    for (x, z), gy in ground.items():                                            # the bank comes back under the side arches
        for y in range(0, gy + 1):
            if b.get(x, y, z) == "minecraft:air":
                b.set(x, y, z, "coarse_dirt" if y == gy else "dirt" if y > gy - 3 else "stone")
    for c in piers:                                                              # cutwaters
        for z, facing in ((-1, "south"), (width, "north")):
            b.fill(c - 1, 0, z, c + 1, WATER, z, p["masonry"])
            b.fill(c - 1, WATER + 1, z, c + 1, WATER + 1, z,
                   f"stone_brick_stairs[facing={facing},half=bottom,shape=straight]")

    b.fill(-2, H - 1, 1, span + 2, H - 1, width - 2, p["paving"])
    for z in (0, width - 1):
        b.fill(-2, H, z, span + 2, H, z, p["parapet"])
    lamp = Build("lamp")
    lamp.set(0, 0, 0, "lantern[hanging=false]")
    for z in (0, width - 1):
        compose.place_along(b, lamp, [(0, z), (span, z)], 6, y=H + 1, face_path=False)

    for (x, z), gy in sorted(ground.items()):                                   # water under and around
        for y in range(gy + 1, WATER + 1):
            if b.get(x, y, z) == "minecraft:air":
                b.set(x, y, z, "water")

    mid = (width - 1) / 2
    nature.path(b, [(-12, round(mid)), (-3, round(mid))], width - 2, ground=ground)
    nature.path(b, [(span + 3, round(mid)), (span + 12, round(mid))], width - 2, ground=ground)
    nature.rock(b, 4, ground[(4, -4)], -4, 1.3, seed=seed + 3)
    nature.rock(b, span - 5, ground[(span - 5, width + 4)], width + 4, 1.6, seed=seed + 4)
    nature.bush(b, -6, ground[(-6, -4)] + 1, -4, seed=seed + 5)
    nature.tree(b, span + 7, ground[(span + 7, width + 4)] + 1, width + 4, kind="birch", seed=seed + 6)
    return b
```

## Variations

- **What the numbers mean:** `span` counts from abutment to abutment (24 leaves 23 blocks open), `width` includes both parapets.
- **One bold arch, humped road, boat and landing stage:** read `examples/gallery/stone_bridge.py`; it smooths the arch with stairs and slabs.
- **Viaduct:** `span=60, arches=7, height=12`; increase the river valley depth with the height.
- **Footbridge:** `width=3, arches=1`, wooden palette (spruce planks, fences as parapet).
- **Covered bridge:** add walls and a gable roof (`roofs.gable` with `ridge="x"`) on the deck.
- **Ruined bridge:** carve a gap in the middle span with `shapes.sphere(..., "air")` and drop rubble (`nature.rock`) into the river.

## Common mistakes

- Arches without piers between them, or piers thinner than 2 blocks: it looks like paper.
- A deck that ends in mid-air: the body must bite into both banks.
- No water, or water floating above the river bed: fill from the bed up to the water level, only into air.
- One flat material for the deck: use a mixed paving.
