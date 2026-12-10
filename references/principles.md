# Building principles

What separates a good Minecraft build from an "AI build" (flat walls, boxes, flat roofs). Apply
all of them, whatever the style; the style files say how far to push each one.

## 1. Depth: nothing sits in one plane

A wall that is one flat layer looks like a texture, not a building. Give every facade at least
two depths:

- **Frame proud of the infill:** posts, beams and corners one block in front of the wall, or the
  wall one block behind the frame.
- **Recessed openings:** windows and doors one block deep, with a sill (upside-down stair) in front.
- **Trims and cornices** under the roof and between storeys (`elements.trim`).
- **Overhangs:** roofs stick out by 1; upper storeys can jut out by 1 over the ground floor.

Do: frame, recess, trim. Don't: a 9×5 rectangle of one block with holes for windows.

```python
from mcbuild import Build, Material, elements
b = Build("depth")
b.walls(1, 0, 1, 9, 4, 7, Material([("white_terracotta", 4), ("calcite", 1)]))   # infill, set back
for x in (0, 5, 10):                                                              # frame in front
    elements.beam(b, (x, 0, 0), (x, 4, 0), "dark_oak")
elements.beam(b, (0, 5, 0), (10, 5, 0), "dark_oak")
b.fill(1, 0, 2, 9, 4, 2, "white_terracotta")                                      # thicker wall behind the window
elements.window(b, 3, 1, 1, "north", width=2, sill="spruce", shutters="spruce")
```

## 2. Texture: mix materials, darker and mossier at the bottom

Real walls are never one block. Use a `Material` with a main block and 1–3 variants, and a
vertical `gradient` so the base is darker, cracked or mossy, the way weather and ground water
age a wall.

- Main block ≈ 60–80 %, variants ≈ 20–40 %.
- Variants should be close in colour (stone bricks / cracked / andesite), not random.
- Gradient over the first 2–5 blocks: mossy, cracked, cobbled.

```python
from mcbuild import Material
stone_wall = Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("andesite", 1)], seed=3,
                      gradient=(0, 4, [("mossy_stone_bricks", 2), ("mossy_cobblestone", 1)]))
plaster = Material([("white_terracotta", 5), ("calcite", 2), ("diorite", 1)], scale=2.0)
roof = Material([("dark_oak_planks", 4), ("spruce_planks", 1)])
```

## 3. Proportions

- **Storey height:** 4–5 blocks floor to floor (3 inside + floor + beam). A 3-block storey looks squashed; 7+ looks empty.
- **Roof pitch:** 45° (one stair per block) for most styles; steeper (cone `rise=2–3`) for fantasy spires; shallow or flat for modern.
- **Roof height** ≈ ½ to 1× the wall height. A tiny roof on tall walls looks like a box with a hat.
- **Windows** take about a third of each bay between posts; keep them aligned between storeys.
- **Footprints** with odd widths (7, 9, 11) give a centre line for doors and ridges.
- **Towers:** height ≈ 3–5× the diameter; a fat short tower looks like a silo.

## 4. Silhouette and roofs

The outline against the sky is what people see first.

- No flat roofs outside the modern style. Use gable, hip, mansard or cone roofs with a 1-block overhang.
- Break long ridges: chimneys, dormers, a cross gable, a small tower.
- Vary heights: a main volume and smaller annexes; never one big box.
- Asymmetry is fine and often better (a chimney on one side, an extension on the other).

```python
from mcbuild import Build, Material, roofs, elements
b = Build("silhouette")
b.walls(0, 0, 0, 10, 4, 6, Material(["spruce_planks", "stripped_spruce_wood[axis=y]"]))
roofs.gable(b, 0, 0, 10, 6, 5, "deepslate_tile", ridge="x", overhang=1, gable_fill="spruce_planks")
b.walls(10, 0, 2, 14, 3, 6, "spruce_planks")                                   # lower annex
roofs.gable(b, 10, 2, 14, 6, 4, "deepslate_tile", ridge="z", overhang=1)
elements.chimney(b, 3, 7, 0, 11, Material(["bricks", "mud_bricks"]), smoke=True)
```

## 5. Detail at the right scale

- **Small builds (under ~15 blocks):** detail with slabs, stairs, trapdoors, walls, fences, buttons, lanterns. One block is a lot.
- **Large builds (castles, cities):** detail with whole blocks and shapes — buttresses, arches, battlements, towers. Trapdoor detail disappears at that scale.
- Detail where the eye goes: entrances, corners, roof edges, window frames.
- Every opening gets something: a sill, a lintel, shutters, a lantern, flower pots.

## 6. Contrast and palette

- 2–3 main materials + 1 accent. More becomes noise.
- Contrast value (light/dark) between frame and infill: dark oak frame on light plaster; light stone trim on dark brick.
- Roof darker than walls, foundation darker than walls.
- Keep the accent rare: copper, gold, a coloured roof, a banner colour.

## 7. Terrain: the build belongs somewhere

- Never place a build on a flat void. Use `nature.terrain` with a little relief around it.
- Sink foundations 2–3 blocks into the ground and let them show 1 block above it.
- Paths lead to doors (`nature.path`); plants, bushes and rocks sit at the foot of walls.
- Trees frame the build from the sides and back, never hide the facade from the main views.

```python
from mcbuild import Build, Material, nature
b = Build("site")
ground = nature.terrain(b, -8, -8, 18, 16, 0, 1.5, seed=4)
b.fill(0, -2, 0, 10, 1, 8, Material(["cobblestone", "stone", "mossy_cobblestone"]))   # sunk foundation
nature.path(b, [(5, -1), (5, -8)], 3, ground=ground)
nature.bush(b, -2, ground[(-2, 2)] + 1, 2, seed=1)
nature.tree(b, 14, ground[(14, 12)] + 1, 12, kind="birch", seed=2)
```

## 8. Interiors (when asked)

- Floors one block thick with a different material than walls; ceilings with beams.
- Furniture with stairs, slabs, trapdoors, barrels, lanterns; leave walkways 2 wide.
- Render a cut (`cut="y:4"`) to check rooms.
