# Recipe: house

A timber-frame house of 1 to 3 storeys on a small plot. Works for cottages, village houses,
inns (bigger, 2–3 storeys) and, with the style palette swapped, for most styles that use
pitched roofs. Read the style file first; this recipe uses the medieval palette by default.

## Steps

1. **Plot:** terrain around the footprint with a little relief (`nature.terrain`), 6–8 blocks of margin.
2. **Foundation:** sink it 3 blocks, show 1 block above the ground, `Material` with a mossy gradient.
3. **Walls:** infill one block **behind** the frame, so the frame and every opening have depth.
4. **Frame:** posts on the outer ring every 3–4 blocks (an odd number of bays, so the door gets the middle one), a beam at every floor level.
5. **Openings:** door in the middle bay of the front; one window per bay and storey, with sill and shutters when the bay is wide enough.
6. **Roof:** gable along the long side, overhang 1, gable ends filled; a beam across each gable.
7. **Details:** chimney with smoke on a gable end, a hanging lantern by the door, a step in front of the door.
8. **Surroundings:** a path to the door, bushes at the corners, a tree to the side or back.

```python
from mcbuild import Build, Material, elements, nature, roofs


def _bays(n, step=3.5):
    """Post positions 0..n-1 with an odd number of bays."""
    bays = max(1, round((n - 1) / step))
    if bays % 2 == 0:
        bays += 1
    return sorted({round(i * (n - 1) / bays) for i in range(bays + 1)})


def _openings(posts, n):
    """(start, width, shutters) for a window centred in each bay, keeping clear of the
    wall corners (cells 1 and n - 2 belong to two walls)."""
    out = []
    for a, b in zip(posts, posts[1:]):
        lo, hi = max(a + 1, 2), min(b - 1, n - 3)
        inner = hi - lo + 1
        if inner < 1:
            continue
        width = 2 if inner >= 4 else 1
        start = lo + (inner - width) // 2
        out.append((start, width, start - 1 > a and start + width < b))
    return out


def build(width=11, depth=9, storeys=1, palette=None, seed=0, bay=3.5, windows=None):
    """windows(facing, storey, index) -> bool picks which windows to keep (default: all)."""
    p = palette or {
        "foundation": Material([("cobblestone", 3), ("stone", 1), ("andesite", 1)], seed=seed,
                               gradient=(-2, 1, [("mossy_cobblestone", 2), ("cobblestone", 1)])),
        "wall": Material([("white_terracotta", 5), ("calcite", 2), ("mushroom_stem", 1)], scale=2.0, seed=seed + 1),
        "frame_family": "dark_oak",
        "roof_family": "spruce",
        "accent": Material([("bricks", 4), ("mud_bricks", 1)], seed=seed + 2),
    }
    W, L, FLOOR = width, depth, 1
    TOP = FLOOR + 4 * storeys                       # beam level of the top storey
    b = Build("house")
    ground = nature.terrain(b, -8, -10, W + 7, L + 8, 0, 1.5, scale=16, seed=seed)

    b.fill(0, -3, 0, W - 1, FLOOR, L - 1, p["foundation"])
    b.fill(1, FLOOR, 1, W - 2, FLOOR, L - 2, "spruce_planks")
    b.fill(0, FLOOR + 1, 0, W - 1, TOP + max(W, L), L - 1, "air")
    b.walls(1, FLOOR + 1, 1, W - 2, TOP, L - 2, p["wall"])
    for s in range(1, storeys):
        b.fill(2, FLOOR + 4 * s, 2, W - 3, FLOOR + 4 * s, L - 3, "spruce_planks")

    wood = p["frame_family"]
    px, pz = _bays(W, bay), _bays(L, bay)
    keep = windows or (lambda facing, storey, i: True)
    for x in px:
        for z in (0, L - 1):
            elements.beam(b, (x, FLOOR + 1, z), (x, TOP, z), wood)
    for z in pz:
        for x in (0, W - 1):
            elements.beam(b, (x, FLOOR + 1, z), (x, TOP, z), wood)
    for s in range(1, storeys + 1):
        y = FLOOR + 4 * s
        for z in (0, L - 1):
            elements.beam(b, (0, y, z), (W - 1, y, z), wood)
        for x in (0, W - 1):
            elements.beam(b, (x, y, 1), (x, y, L - 2), wood)

    door_x = (W - 1) // 2
    elements.door(b, door_x, FLOOR + 1, 1, "north", wood=wood)
    b.set(door_x, FLOOR, 0, "cobblestone")
    b.set(door_x, FLOOR - 1, -1, "stone_brick_stairs[facing=north,half=bottom,shape=straight]")
    b.set(door_x, FLOOR + 3, 0, "lantern[hanging=true]")
    shutters = f"{wood}_trapdoor" if wood != "dark_oak" else "spruce_trapdoor"
    for s in range(storeys):
        y = FLOOR + 2 + 4 * s
        for i, (start, w, shut) in enumerate(_openings(px, W)):
            for z, facing in ((1, "north"), (L - 2, "south")):
                if facing == "north" and s == 0 and start <= door_x < start + w + 1:
                    continue
                if not keep(facing, s, i):
                    continue
                elements.window(b, start, y, z, facing, width=w, sill="spruce",
                                shutters=shutters if shut else None)
        for i, (start, w, shut) in enumerate(_openings(pz, L)):
            for x, facing in ((1, "west"), (W - 2, "east")):
                if not keep(facing, s, i):
                    continue
                elements.window(b, x, y, start, facing, width=w, sill="spruce",
                                shutters=shutters if shut else None)

    ridge = "x" if W >= L else "z"
    roofs.gable(b, 0, 0, W - 1, L - 1, TOP + 1, p["roof_family"], ridge=ridge, overhang=1,
                gable_fill=p["wall"])
    rise = (min(W, L) + 1) // 2
    if ridge == "x":
        for x in (0, W - 1):
            elements.beam(b, (x, TOP + rise // 2 + 1, 2), (x, TOP + rise // 2 + 1, L - 3), wood)
        cx, cz = W, L // 2
    else:
        for z in (0, L - 1):
            elements.beam(b, (2, TOP + rise // 2 + 1, z), (W - 3, TOP + rise // 2 + 1, z), wood)
        cx, cz = W // 2, L
    elements.chimney(b, cx, cz, ground[(cx, cz)] - 1, TOP + rise + 2, p["accent"], smoke=True)

    nature.path(b, [(door_x, -1), (door_x, -5), (door_x - 2, -10)], 3, ground=ground)
    nature.bush(b, -2, ground[(-2, -2)] + 1, -2, seed=seed + 3)
    nature.bush(b, W + 1, ground[(W + 1, -2)] + 1, -2, seed=seed + 4, kind="azalea")
    nature.tree(b, -5, ground[(-5, -6)] + 1, -6, kind="oak", seed=seed + 5)
    return b
```

## Variations

- **Fewer windows:** `windows=lambda facing, storey, i: facing in ("north", "south")` keeps the long facades only; `bay=5` gives wider bays.
- **Bigger house or inn:** `build(width=15, depth=11, storeys=2)`; add a second chimney and a sign.
- **Stone house:** replace `wall` with the style's `stone_wall` and drop the frame posts except at corners.
- **Other styles:** pass `palette=` from a style file (`frame_family`, `roof_family`, `wall`, `foundation`, `accent`).
- **L-shaped house:** build two houses (`build(...)`) and `paste` the second turned with `rotated(1)`, so the roofs meet in a cross gable.
- **Hip roof:** swap `roofs.gable` for `roofs.hip` (no gable fill, no gable beams).

## Common mistakes

- Walls flush with the frame: everything looks flat. Keep the infill one block behind.
- A door bay that falls on a post: use an odd number of bays (`_bays` does it).
- Roof ridge along the short side: the roof looks too tall and narrow.
- Forgetting the foundation: the house floats on uneven terrain (`lint` reports `floating`).
- Chimney inside the roof slope without rising above the ridge.
