# Recipe: house

A timber-frame house of 1 to 3 storeys on a small plot. Works for cottages, village houses,
small farmhouses and, for anything bigger or more striking see [wings](wings.md), with the style palette swapped, for most styles that use
pitched roofs. Read the style file first; this recipe uses the medieval palette by default.

## Steps

1. **Plot:** terrain around the footprint with a little relief (`nature.terrain`), 6–8 blocks of margin.
2. **Foundation:** sink it 3 blocks, show 1 block above the ground, `Material` with a mossy gradient.
3. **Walls:** infill one block **behind** the frame, so the frame and every opening have depth.
4. **Frame:** posts on the outer ring every 3–4 blocks (an odd number of bays, so the door gets the middle one), a beam at every floor level.
5. **Openings:** door in the middle bay of the front; one window per bay and storey, with sill and shutters when the bay is wide enough.
6. **Roof:** `roofs.pitched` along the long side, with a second wood for the verges and the ridge (`trim`), overhang 1, gable ends filled and timbered (`gable_frame`).
7. **Interior:** a straight `interiors.staircase` against the back wall between storeys, then `interiors.furnish` for each room: living room and kitchen below, bedrooms above.
8. **Details:** a smoking chimney that comes out of the roof near the ridge (never a stack up the wall from the ground), flower boxes under some windows, a hanging lantern by the door, a step in front of the door.
9. **Surroundings:** a path to the door, bushes at the corners, a tree to the side or back.

```python
from mcbuild import Build, Material, elements, interiors, light, nature, roofs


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


def _interior(b, W, L, floor, storeys, wood, seed):
    """Stairs along the back (then front) wall, two rooms per storey in wide houses."""
    keep = [set() for _ in range(storeys)]
    for s in range(storeys - 1):
        if W < 11:
            break                                   # too short for a straight flight: use a ladder
        z, facing, x = ((L - 3, "east", 3) if s % 2 == 0 else (2, "west", W - 4))
        cells = interiors.staircase(b, x, floor + 1 + 4 * s, z, facing, 4, wood)
        keep[s] |= cells
        keep[s + 1] |= cells
    for s in range(storeys):
        rooms = ("kitchen", "living") if s == 0 else ("bedroom", "library" if s % 2 else "workshop")
        half = W // 2
        zones = [(2, half, rooms[0]), (half + 1, W - 3, rooms[1])] if W >= 13 else [(2, W - 3, rooms[s == 0])]
        for i, (xa, xb, room) in enumerate(zones):
            interiors.furnish(b, xa, 2, xb, L - 3, floor + 1 + 4 * s, room, wood=wood, keep=keep[s],
                              seed=seed + 10 * s + i)


def build(width=11, depth=9, storeys=1, palette=None, seed=0, bay=3.5, windows=None,
          pitch="classic", furnished=True):
    """windows(facing, storey, index) -> bool picks which windows to keep (default: all).
    pitch: the slope of the roof, see roofs.pitched."""
    p = palette or {
        "foundation": Material([("cobblestone", 3), ("stone", 1), ("andesite", 1)], seed=seed,
                               gradient=(-2, 1, [("mossy_cobblestone", 2), ("cobblestone", 1)])),
        "wall": Material([("calcite", 5), ("white_concrete", 2)], scale=2.0, seed=seed + 1),
        "frame_family": "dark_oak",
        "roof_family": "spruce",
        "trim_family": "dark_oak",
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
                if facing == "north" and s == storeys - 1:
                    elements.flower_box(b, start, y, z, facing, width=w)
        for i, (start, w, shut) in enumerate(_openings(pz, L)):
            for x, facing in ((1, "west"), (W - 2, "east")):
                if not keep(facing, s, i):
                    continue
                elements.window(b, x, y, start, facing, width=w, sill="spruce",
                                shutters=shutters if shut else None)

    ridge = "x" if W >= L else "z"
    roofs.pitched(b, 0, 0, W - 1, L - 1, TOP + 1, p["roof_family"], ridge=ridge, pitch=pitch,
                  trim=p.get("trim_family"), gable_fill=p["wall"], gable_frame=wood)
    rise = max(y for (_, y, _), _ in b) - TOP       # iterating a Build skips air
    mid, pane = (L if ridge == "x" else W) // 2, TOP + 1
    for a in ((0, W - 1) if ridge == "x" else (0, L - 1)):      # a small window in each gable
        at = (a, pane, mid) if ridge == "x" else (mid, pane, a)
        b.set(*at, "glass_pane")
    cx, cz = (W - 3, mid + 2) if ridge == "x" else (mid + 2, L - 3)      # out of the roof, beside the ridge
    elements.chimney(b, cx, cz, None, TOP + rise + 1, p["accent"], smoke=True)

    if furnished:
        _interior(b, W, L, FLOOR, storeys, p["roof_family"], seed + 7)

    nature.path(b, [(door_x, -1), (door_x, -5), (door_x - 2, -10)], 3, ground=ground)
    nature.bush(b, -2, ground[(-2, -2)] + 1, -2, seed=seed + 3)
    nature.bush(b, W + 1, ground[(W + 1, -2)] + 1, -2, seed=seed + 4, kind="azalea")
    nature.tree(b, -5, ground[(-5, -6)] + 1, -6, kind="oak", seed=seed + 5)
    light.brighten(b)                                        # no dark corner for monsters
    return b
```

## Variations

- **Fewer windows:** `windows=lambda facing, storey, i: facing in ("north", "south")` keeps the long facades only; `bay=5` gives wider bays.
- **An exact number of windows:** choose them by hand (two beside the door, two above, one in each gable end make six), then count the groups of panes in the result: gables, dormers and half-glazed doors count too.
- **Bigger house or inn:** `build(width=15, depth=11, storeys=2)`; add a second chimney and a sign.
- **Stone house:** replace `wall` with the style's `stone_wall` and drop the frame posts except at corners.
- **Other styles:** pass `palette=` from a style file (`frame_family`, `roof_family`, `wall`, `foundation`, `accent`).
- **L-shaped house:** build two houses (`build(...)`) and `paste` the second turned with `rotated(1)`, so the roofs meet in a cross gable.
- **Other roof lines:** `pitch="swept"` for a storybook cottage, `"steep"` for the north, `"low"` for the Alps; give the roof a list of two shades (`["cobbled_deepslate", "deepslate_brick"]`).
- **Attic window:** `roofs.dormer(b, x, TOP + 3, 2, "north", roof, wall)` on the long slope (on a house up to 9 deep: `z` = 0, right above the wall).
- **Hip roof:** swap `roofs.pitched` for `roofs.hip` (no gable fill or frame).

## Common mistakes

- Walls flush with the frame: everything looks flat. Keep the infill one block behind.
- A door bay that falls on a post: use an odd number of bays (`_bays` does it).
- An empty inside: real houses have 20 to 50 furnishings per 100 floor cells. Render with `cut="y:4"` to check.
- A roof of one single block: trim the verges and the ridge in a second wood.
- Roof ridge along the short side: the roof looks too tall and narrow.
- Forgetting the foundation: the house floats on uneven terrain (`lint` reports `floating`).
- Chimney inside the roof slope without rising above the ridge.
