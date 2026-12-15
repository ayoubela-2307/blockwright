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
b.walls(1, 0, 1, 9, 4, 7, "calcite")   # infill, set back
for x in (0, 5, 10):                                                              # frame in front
    elements.beam(b, (x, 0, 0), (x, 4, 0), "dark_oak")
elements.beam(b, (0, 5, 0), (10, 5, 0), "dark_oak")
b.fill(1, 0, 2, 9, 4, 2, "calcite")                                               # thicker wall behind the window
elements.window(b, 3, 1, 1, "north", width=2, sill="spruce", shutters="spruce")
```

## 2. Texture: mix materials, darker and mossier at the bottom

Real walls are never one block. Use a `Material` with a main block and 1–3 variants, and a
vertical `gradient` so the base is darker, cracked or mossy, the way weather and ground water
age a wall.

- **Big or important walls: paint instead of scattering.** Random variants on a large wall read as
  noise ("splatter"), or as camouflage when their tints differ. Build in a placeholder block,
  then `paint.weather` with a palette ordered light to dark (see section 12).
- **Mind the texture, not only the colour.** In the official textures `diorite` and `polished_diorite` are twice as busy as their
  neighbours: a few of them in a pale wall look like holes. Calm ones: `calcite`, `white_concrete`, `smooth_stone`, `andesite`,
  `stone`. Never mushroom stems (their inner side shows). Keep mixes in patches (`Material(..., grain=0.25)` or less).
- Main block ≈ 60–80 %, variants ≈ 20–40 %.
- Variants should be close in colour (stone bricks / cracked / andesite), not random.
- Gradient over the first 2–5 blocks: mossy, cracked, cobbled.

```python
from mcbuild import Material
stone_wall = Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("andesite", 1)], seed=3,
                      gradient=(0, 4, [("mossy_stone_bricks", 2), ("mossy_cobblestone", 1)]))
plaster = "calcite"       # between timbers keep it plain: flat white_concrete among it looks like window panes
roof = Material([("dark_oak_planks", 4), ("spruce_planks", 1)])
```

## 3. Proportions

- **Storey height:** 4–5 blocks floor to floor (3 inside + floor + beam). A 3-block storey looks squashed; 7+ looks empty.
- **Roof pitch:** 45° (one stair per block) for most styles; steeper (cone `rise=2–3`) for fantasy spires; shallow or flat for modern.
- **Roof height** ≈ ½ to 1× the wall height. A tiny roof on tall walls looks like a box with a hat.
- **Windows** take about a third of each bay between posts; keep them aligned between storeys.
- **Footprints** with odd widths (7, 9, 11) give a centre line for doors and ridges.
- **Towers:** height ≈ 3–5× the diameter; a fat short tower looks like a silo. Spires at least
  3× the radius, with flared eaves (`roofs.spire`).

## 4. Silhouette and roofs

The outline against the sky is what people see first.

- No flat roofs outside the modern style. Use gable, hip, mansard or cone roofs with a 1-block overhang.
- Break long ridges: chimneys, dormers, a cross gable, a small tower.
- A chimney **comes out of the roof**, near the ridge and above the hearth, and rises 1–3 blocks over it. Do not run a stack
  up the outside wall from the ground unless the user asks for one.
- Vary heights: a main volume and smaller annexes; never one big box. `plans` makes L, T and U plans with joined roofs
  ([recipes/wings.md](recipes/wings.md)).
- Asymmetry is fine and often better (a chimney on one side, an extension on the other).

```python
from mcbuild import Build, Material, roofs, elements
b = Build("silhouette")
b.walls(0, 0, 0, 10, 4, 6, Material(["spruce_planks", "stripped_spruce_wood[axis=y]"]))
roofs.gable(b, 0, 0, 10, 6, 5, "deepslate_tile", ridge="x", overhang=1, gable_fill="spruce_planks")
b.walls(10, 0, 2, 14, 3, 6, "spruce_planks")                                   # lower annex
roofs.gable(b, 10, 2, 14, 6, 4, "deepslate_tile", ridge="z", overhang=1)
elements.chimney(b, 3, 4, spec=Material(["bricks", "mud_bricks"]), smoke=True)   # out of the roof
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

- **Measure it:** `study.contrast(b)` gives the lightness of roof and walls. Keep them 40 apart (0 to 255), or of clearly different colours;
  below, they merge into one mass from afar however detailed they are. It also gives the share of light blocks on each side: under 10 %, a facade
  looks gloomy; show more plaster, pale trim or lighter shutters there.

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

## 9. Wood buildings: logs frame, they don't fill

What players notice first when they walk around a timber build:

- **Bark logs only for the frame:** posts, beams, corners, lintels, ridge beams. A whole panel
  of horizontal logs looks dull and unfinished (lint `log_infill`). Fill the panels with
  planks, a `Material` of planks and stripped wood for grain, or plaster.
- **Closed frames:** every post runs from the bottom beam to the top beam, corners
  included, in the same log. No light post standing on a dark beam, no corner block in
  another wood, no post stopping a block short. Use the same post grid on every storey and
  put each window in the middle of its panel. `elements.timber_frame` does all this.
- **The material the user asked for:** "mostly poplar" means walls, frame and details in
  poplar. Stone only where it belongs (a chimney, a low plinth if the style wants it);
  never a cobblestone and mossy cobblestone mix by default on a wooden building or its tower.
- **Every part gets the same care:** a tower or an annex gets frame, windows and texture
  like the main body. No blank panel bigger than about 4×4, gable ends included: a beam at
  the base of the gable, planks or plaster, a window.

```python
from mcbuild import Build, Material, elements
b = Build()
infill = Material([("spruce_planks", 4), ("stripped_spruce_wood", 1)], scale=2.0)
elements.timber_frame(b, 0, 0, 12, 8, 1, 5, "dark_oak", infill, step=4)   # ground storey
elements.timber_frame(b, 0, 0, 12, 8, 5, 9, "dark_oak", infill, step=4)   # upper storey shares y=5
```

## 10. Doors, steps and walkways

- **Outdoor stairs are straight flights with flat landings** (`elements.flight`), also round a hill: steps that follow a curve turn at every
  block and their corners cut into each other. A landing is one block *below* the first stair above it, else people must jump.
- **No pane against a door:** the pane stands in the middle of its block and the door on the edge, so there is a gap. When a window touches a door, make the **whole window**
  of glass blocks, never panes and blocks mixed (`elements.door` does it; `elements.flush_doors` when windows come last); or put a post between.
- A floor above the ground needs a **step in front of every door**: `elements.door(...,
  step="spruce")` (lint `door_step`; lint `door_blocked` when a block stands in the way).
- Give doors a frame (`frame="dark_oak"`: posts and a lintel) so the wood around them is not
  the same flat panel.
- Porch roofs, arches and walkways: **2 blocks of headroom** wherever people walk in or out;
  the lowest eave row must not close the way out.

## 11. Editing a user's world

- Save under a new name with the same origin and size, so it overlays the original exactly.
- Remove only what was asked. Chests and shulker boxes lose their contents in a schematic:
  ask whether to keep, remove or replace the user's own things.
- When clearing plants, never use a test that also matches building blocks (`"log"` matches
  the walls).
- **Look as a player would:** besides the 3/4 views, render the elevations
  (`views=("south", "north", "east", "west")`) at scale 12 or more and check each door and
  frame up close. 3/4 views hide unfinished frames, holes and missing steps.

## 12. What the best builds have in common

Observed on large professional servers and showcase builds, compared with our own renders:

- **A skyline that climbs.** One peak, not four equal towers: gate low, walls, corner towers,
  hall, keep, and one thin turret that tops everything. Vary tower heights by 2–5 blocks and
  leave one stout tower without a roof.
- **Two values at a distance.** Pale walls under dark roofs (or the reverse). Squint at the
  small render: if walls and roofs merge, change the palette before adding detail.
- **Gradients with a reason.** Order the palette light to dark; move one step at a time; never
  layer it like sediment. Dark and rough goes where water runs: the foot, under sills, corners.
  The bright area stays where the eye should go. Tint matters as much as lightness: a brownish
  stone next to a greenish one looks like camouflage (`paint.jumps` finds this).
- **Structure explains depth.** Buttresses, corbels, sills, string courses and reveals hold
  something up or shed water. Depth that has no job looks arbitrary.
- **Tower heads stand out.** A parapet one block out on corbels, with shadow gaps, then the
  spire (`elements.machicolation`, `machicolation_ring`).
- **Rock is where it is steep.** Cliffs in coherent strata, grass on every ledge and flat.
  Never speckle stone blocks over a grass slope.
- **Foundations follow the slope** down to the ground on the low side; no earth under a wall.
- **Planting in drifts:** patches of one species, dense at the foot of walls, open elsewhere.
- **Every wing has a purpose** (hall, chapel, stable, stair). If you cannot name it, drop it.

```python
from mcbuild import Build, elements, nature, paint, roofs, shapes
b = Build("pro_tower")
ground = nature.terrain(b, -20, -20, 20, 20, 0, 1, heightmap=nature.crag(0, 0, 6, 10, reach=11))
nature.rock_slopes(b, ground)
shapes.cylinder(b, 0, 0, 6, 12, 5, "gray_wool")                        # rough foot
shapes.cylinder(b, 0, 0, 13, 28, 4, "white_wool", hollow=True)         # shaft
elements.window(b, 4, 20, 0, "east", height=2, glass="air")
elements.machicolation_ring(b, 0, 0, 4, 29, "white_wool", battlement=False)
roofs.spire(b, 0, 0, 32, 5, "deepslate_tiles", tip="lightning_rod")
paint.weather(b, "white_wool", ["calcite", "white_concrete", "smooth_stone", "andesite", "stone"])
paint.weather(b, "gray_wool", ["stone", "cobblestone", "stone_bricks", "mossy_stone_bricks"])
nature.undergrowth(b, ground)
```

Only full blocks take the paint: give battlements, trims and stairs their final stone from the start.

## 13. What real schematics measure

Medians by style, from about 400 published buildings (Mojang's villages and open-licensed structure packs,
medieval, alpine, nordic, japanese, desert), measured with `study.study` (method: [studying-builds.md](studying-builds.md)). Use them as a range to
aim for, never as designs to copy.

| Measure | Real builds | If yours is lower |
|---|---|---|
| Facade relief (neighbours at different depths) | 20–50% | posts one block proud, jetties, recessed windows |
| Small detail on facades (stairs, slabs, trapdoors, fences) | 40–70%, less on plain stone and adobe | sills, shutters, brackets, eaves |
| Roof made of stairs and slabs | 70–100%, except log and flat roofs | `roofs.pitched` |
| Roofs with two materials | half of them | `trim=` on verges and ridge, a list of shades |
| Glass | 0–4% of the facade | leave it: small windows are normal |
| Furnishings per 100 floor cells | 5–110, mostly 25–75 in houses | `interiors.furnish` |
| Lights per 1000 ground cells | 25–90 | lanterns at doors, under eaves, in every room |

- **Windows are small:** 80% are one block wide and nearly all one or two high. Several narrow
  windows beat one big one, except in the modern style.
- **Ceilings** are mostly 3 or 4 blocks above the floor, 5 in halls.
- **Three roles for wood:** one for the frame, one for the panels, one for the roof edge. The
  contrast between them draws the house from far away.
- **The slope says where you are:** low and wide for the Alps, steep for the north, curved for
  Japan and storybooks, flat with a parapet for the desert. Change it before changing the palette.
- **Ground floor heavier than the floors above:** stone below, wood above, the upper floor out by one.
- **Nobody walks in an empty house.** Give every room a use, a light and a path through it.
- **Check mixes in the user's textures.** A block can match in one pack and not in another: white
  terracotta is cream in the bundled pack and pink in vanilla (`paint.jumps(palette, pack=...)`).
