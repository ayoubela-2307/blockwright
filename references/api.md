# Toolkit API sheet

Every function the skill offers, with its exact signature. Read the conventions and the
argument-order traps first: most mistakes come from them.

```python
import os, sys
sys.path.insert(0, os.path.join("<skill dir>", "scripts"))   # once, at the top of a build script
```

**One function:** `python "<skill dir>/scripts/mcbuild" doc roofs.dormer plans` prints its signature and help: no need to read this whole file.

## Conventions

- **Axes:** +x is east, +z is south, +y is up. Positions are integers; centres and radii may be floats (`0.5` centres a shape between cells, for even widths).
- **Block specs:** wherever a function takes a block, it accepts a state string (`"oak_log[axis=x]"`; `minecraft:` is optional), a `Material`, or any function `(x, y, z) -> state`.
- **Ranges are inclusive:** `fill(0, 0, 0, 4, 0, 0, ...)` sets 5 blocks.
- **Overwrite:** every function replaces what is in its way, like `/fill`, except leaves and branches of `nature`, which only grow into air.
- **Return value:** placing functions return how many cells they set.
- **Walls and `facing`:** elements on a wall (`window`, `door`, `balcony`) take the wall cell and `facing`, the direction the **outside** of the wall faces.
- **Roofs** take the wall footprint and `y` = the first layer above the wall tops; they never place anything below `y`.
- **Determinism:** the same call with the same `seed` gives the same blocks on every machine.
- **Finalize:** `finish()` (and every save and render) runs `finalize`, which sets stair corner shapes, connects panes, fences, walls and bars, and completes doors, beds and tall plants. Set `facing`, `half` and `axis` yourself.

- **Round shapes are half a block wider than `r`:** a cylinder of radius 4 is 9 wide. Use 3.5 for 8, 4.5 for 10.
- **Cuts:** `cut="y=12"` uses the coordinates of your build (`"z=4"`, `"x=4"` open it on the side of the camera); `"y:3"` counts layers from the lowest one, terrain included.

## Argument order traps

Pass these with keywords when in doubt.

| Function | Order |
|---|---|
| `shapes.cylinder` | `cx, cz, y0, y1, r` — centre is **x, z**, then the **y range**, then radius |
| `shapes.cone` | `cx, cz, y0, height, r` — **height**, not top y |
| `shapes.ellipsoid` / `sphere` / `dome` | `cx, cy, cz, ...` — centre is **x, y, z** |
| `roofs.spire` | `cx, cz, y, r` — **y before r** |
| `elements.machicolation_ring` | `cx, cz, r, y` — **r before y** (`battlements_ring` is `cx, cz, y, r`) |
| `elements.column` | `x, y, z, height` |
| `elements.chimney` | `x, z, y0, y1` — no y in the position |

## Build (`from mcbuild import Build`)

`Build.set(x, y, z, state)` — one block.
`Build.get(x, y, z)` — the state at a position (`minecraft:air` if empty).
`Build.fill(x1, y1, z1, x2, y2, z2, state)` — a box.
`Build.walls(x1, y1, z1, x2, y2, z2, state)` — the four walls of a box, no floor or ceiling.
`Build.hollow(x1, y1, z1, x2, y2, z2, state)` — a box shell (walls, floor and ceiling).
`Build.clear(x1, y1, z1, x2, y2, z2)` — set a box to air.
`Build.paste(other, dx=0, dy=0, dz=0)` — copy another build in, shifted.
`Build.copy()` — an independent copy.
`Build.rotated(quarter_turns)` — a copy turned clockwise seen from above, states updated; min corner kept.
`Build.mirrored(axis)` — a copy mirrored along `"x"` or `"z"`, states updated.
`Build.bounds()` — `((min_x, min_y, min_z), (width, height, length))` of non-air blocks.
`Build.palette()` — the states used, air first.

## Materials (`from mcbuild import Material`)

`Material.Material(blocks, scale=3.0, seed=0, gradient=None, grain=0.25)` — a textured mix. `blocks`: `["stone", "andesite"]` or `[("stone", 3), ("andesite", 1)]`; `scale`: clump size in blocks; `grain`: 0 calm patches, 1 confetti (keep it under 0.3 on walls); `gradient=(y_bottom, y_top, bottom_blocks)`: below `y_top` the mix shifts towards `bottom_blocks`, fully at `y_bottom` (moss at the foot of a wall).
`material.resolve(spec)` — turn any block spec into a function `(x, y, z) -> state`.

```python
from mcbuild import Build, Material
wall = Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("andesite", 1)], seed=2,
                gradient=(0, 4, [("mossy_stone_bricks", 1)]))
b = Build("demo")
b.walls(0, 0, 0, 8, 6, 6, wall)
```

## Painting (`from mcbuild import paint`)

Build in placeholder blocks (one per surface type, e.g. `"white_wool"` for walls), then paint. `weather` repaints that exact block only: trims, battlements and stairs take their final family from the start (since 26.3 wool has stairs and slabs too, so a placeholder there would stay wool, and ask for 26.3).

`paint.weather(b, targets, palette, box=None, reach=4, strength=1.0, scale=4.0, seed=0)` — repaint every `targets` block with a palette ordered light to dark: darker at the foot, in drips below openings and at corners; touching cells never differ by more than one step. Do it after the openings are cut.
`paint.order(blocks, pack=None)` — sort blocks from light to dark.
`paint.jumps(palette, pack=None)` — the neighbours in a palette that will not blend (tint or lightness too far apart); empty when it is fine.
`paint.shade(block, pack=None)` — lightness of a block, 0 to 255.

```python
from mcbuild import Build, elements, paint
b = Build("painted")
b.fill(0, 0, 0, 12, 8, 1, "white_wool")
elements.window(b, 6, 4, 0, "north", width=2, sill="stone_brick")
pale = ["calcite", "white_concrete", "smooth_stone", "andesite", "stone", "stone_bricks"]
print(paint.jumps(pale))                                  # in the textures you render with
paint.weather(b, "white_wool", pale)
```

## Shapes (`from mcbuild import shapes`)

`shapes.line(b, p0, p1, spec, radius=0.0)` — straight line between two `(x, y, z)` points; `radius > 0` makes it thick.
`shapes.line_cells(p0, p1)` — the cells of that line, without placing them.
`shapes.bezier(b, points, spec, radius=0.0, steps=None)` — smooth curve through control points (roots, branches, bridges).
`shapes.cylinder(b, cx, cz, y0, y1, r, spec, hollow=False)` — vertical; `hollow=True` gives walls only (open top and bottom).
`shapes.cone(b, cx, cz, y0, height, r, spec, hollow=False)` — radius `r` at `y0` to a point.
`shapes.ellipsoid(b, cx, cy, cz, rx, ry, rz, spec, hollow=False, part='all')` — `part`: `"all"`, `"upper"` or `"lower"`.
`shapes.sphere(b, cx, cy, cz, r, spec, hollow=False)`
`shapes.dome(b, cx, cy, cz, r, spec, hollow=True)` — upper half sphere sitting on `y = cy`.
`shapes.torus(b, cx, cy, cz, R, r, spec)` — horizontal ring, major radius `R`, tube radius `r`.
`shapes.arch(b, x0, z0, x1, z1, y, height, thickness, spec, depth=1)` — arch between two feet aligned on x or z, extruded `depth` towards +z (span along x) or +x (span along z).
`shapes.prism(b, points_xz, y0, y1, spec, hollow=False)` — extruded polygon of `(x, z)` points, edges included.

## Block families (`from mcbuild.families import family`)

`families.family(name)` — `family("spruce").stairs` → `"minecraft:spruce_stairs"`. Variants: `block, stairs, slab, wall, fence, fence_gate, door, trapdoor, button, pressure_plate, log, stripped_log, wood, planks`; a missing one is `None`, and `family(...).get("stairs")` raises a clear error instead. Names: every wood (`oak` … `cherry`, `pale_oak`, `bamboo`, `crimson`, `warped`) and the stone families (`stone_brick`, `deepslate_tile`, `cobblestone`, `sandstone`, `brick`, `mud_brick`, `tuff_brick`, `blackstone`, `quartz`, `purpur`, `prismarine`, copper...). Typos get a "did you mean".
`families.all_families()` — every family.

## Roofs (`from mcbuild import roofs`)

`roofs.gable(b, x0, z0, x1, z1, y, material, ridge='x', overhang=1, gable_fill=None)` — two slopes, ridge along `"x"` or `"z"`; `material` is a family name (`"spruce"`, `"deepslate_tile"`); odd spans end in a slab ridge; `gable_fill` fills the end triangles.
`roofs.pitched(b, x0, z0, x1, z1, y, material, ridge='x', pitch='classic', overhang=1, trim=None, gable_fill=None, gable_frame=None)` — the gable to prefer. `pitch`: `"low"` (slabs, 1 in 2: alpine), `"classic"` (45°), `"steep"` (2 in 1: nordic), `"swept"` (flat eaves curving up to a steep ridge: storybook), `"gambrel"` (steep then flat: barns). `material`: a family, or a list from the eaves to the ridge. `trim`: a second family for the verges, their underside and the ridge. `gable_frame`: a wood family that timbers the filled gables.
`roofs.irimoya(b, x0, z0, x1, z1, y, material, ridge='x', overhang=2, skirt=4, trim=None, gable_fill=None)` — Japanese hip-and-gable roof: a wide hipped skirt with lifted corners under a smaller gable.
`roofs.dormer(b, x, y, z, facing, material, wall, glass='glass_pane', trim=None)` — a 3-wide gabled window on a slope falling towards `facing`; `(x, y, z)` = the middle of its front wall, raised to the slope if needed. Call it after the roof. On a house up to 9 deep there is only room right above the wall: give the `z` of the wall itself.
`roofs.hip(b, x0, z0, x1, z1, y, material, overhang=1)` — four slopes.
`roofs.mansard(b, x0, z0, x1, z1, y, material, steep_height=3, top='hip')` — steep lower part, then `"hip"` or `"flat"`.
`roofs.cone_roof(b, cx, cz, y, r, spec, overhang=1, tip=None, rise=1)` — round tower roof; `rise=2` or `3` makes a steep spire; `tip` is a block placed on top.

`roofs.spire(b, cx, cz, y, r, spec, height=None, overhang=1, flare=0.25, tip=None, square=False)` — slender tower roof with flared eaves; default height about 3.5× the radius; `square=True` for square towers (`r` = half the width). Prefer it to `cone_roof`.

## Free plans (`from mcbuild import plans`)

L, T, U and courtyard buildings with roofs that meet: see the [wings](recipes/wings.md) recipe.

`plans.Plan(*rects)` — union of rectangles `(x0, z0, x1, z1)`, 5 or more wide. `.grown(north=0, south=0, west=0, east=0)`: outer sides moved out (a jetty); `.cells`, `.ring` (frame), `.inner` (wall behind it), `.room`.
`plans.base(b, plan, y0, y1, spec)` — solid foundation, its top layer `y1` carries the walls.
`plans.storey(b, plan, y0, y1, frame, infill, step=4)` — framed walls from `y0` to the beam at `y1`, emptied inside; `step={"south": 5}`: posts further apart on one side, so that an odd number of bays leaves the middle to the door; `frame=None`: thick masonry. Returns the `Bay`s: `facing, x, z, width, y0, y1`, `.middle`, `.outside`.
`plans.window(b, bay, y, width=0, height=2, wood='spruce', shutters=False, flowers=False, glass='glass_pane')` — as wide as fits; `False` if the bay is too small.
`plans.door(b, bay, wood='dark_oak', step='stone_brick', light=True)` — returns the `(x, z)` in front of it, for the path.
`plans.floor(b, plan, y, spec)` — floorboards inside the walls.
`plans.brackets(b, below, above, y, wood, every=2)` — upside-down stairs under a jetty.
`plans.roof(b, wings, y, material, trim=None, pitch='classic', overhang=1, gable_fill=None, gable_frame=None)` — `wings`: `(x0, z0, x1, z1, ridge)` or `(..., ridge, y)`; valleys where they meet. Returns the highest layer.

## Architectural elements (`from mcbuild import elements`)

`elements.column(b, x, y, z, height, spec, base=None, capital=None)`
`elements.beam(b, p0, p1, wood)` — axis-aligned log beam with the right `axis`; `wood`: `"oak"`, `"stripped_spruce"`...
`elements.window(b, x, y, z, facing, width=1, height=2, glass='glass_pane', sill=None, shutters=None, lintel=None, recess=1)` — opening in an existing wall; the pane is recessed only as deep as the wall is thick; on a wall two blocks thick keep `recess=1`, or cut the block behind yourself; `sill` and `shutters` accept a family name (`"spruce"`).
`elements.flower_box(b, x, y, z, facing, width=1, wood='spruce', flowers=('poppy', 'dandelion', 'azure_bluet', 'oxeye_daisy'))` — potted flowers on a ledge outside a window: same position, facing and width as `window`; replaces its sill.
`elements.door(b, x, y, z, facing, wood='oak', hinge='left', step=None, frame=None)` — two-block door in the wall cell; `step="spruce"` puts a stair outside at `y - 1` when the floor is above the ground (always pass it when the floor is raised); `frame="spruce"` adds log posts on both sides and a lintel.

`elements.flush_doors(b)` — whole glass in every window that touches a door (panes leave a gap, and a window half panes, half blocks looks patched); `door` does it for glass already there, call this when windows come after the doors.

`elements.flight(points, top, foot, width=2, side='left')` — plan of an outdoor stair `{(x, z): (y, facing)}` along straight legs, with flat landings at the turns; `top` and `foot` are the y of the ground blocks at both ends. Use the plan in the heightmap too, so that the ledge follows it.

`elements.lay_flight(b, plan, spec, landing=None, under=None, deep=2, headroom=3)` — builds it.
`elements.timber_frame(b, x0, z0, x1, z1, y0, y1, frame, infill, step=4)` — `frame`: `"spruce"` or `"stripped_spruce"`; the four walls of one storey as a closed timber frame: log posts at the corners and every `step` blocks over the full height, log beams at `y0` and `y1`, `infill` (planks, a `Material`, plaster) in the panels. Stack storeys by sharing the beam row (`y1` of one = `y0` of the next). Put windows in the middle of the panels.
`elements.balcony(b, x, y, z, facing, width, depth, floor, railing)`
`elements.chimney(b, x, z, y0=None, y1=None, spec='bricks', cap='auto', smoke=False)` — comes out of the roof at `(x, z)` (build the roof first) and ends just above the ridge; give `y0`, `y1` only for another height. `smoke=True` ends it with a smoking campfire hidden by trapdoors; otherwise a wall tops it.
`elements.trim(b, x0, z0, x1, z1, y, spec, outward=1)` — cornice ring; a family name gives upside-down stairs facing inward.
`elements.battlements(b, x0, z0, x1, z1, y, spec, merlon=1, gap=1)` — crenellations on a rectangle ring; corners always solid.
`elements.battlements_ring(b, cx, cz, y, r, spec, merlon=1, gap=1)` — crenellations on a round tower.
`elements.machicolation(b, x0, z0, x1, z1, y, spec, corbel='stone_brick', spacing=2, battlement=True)` — corbelled head of a square tower: a parapet one block out on upside-down stairs with shadow gaps. `y` = first layer above the wall; it uses `y .. y + 2`, merlons at `y + 3`. With `battlement=False` put a `spire` at `y + 3`.
`elements.machicolation_ring(b, cx, cz, r, y, spec, corbel='stone_brick', spacing=2, battlement=True)` — the same on a round tower of radius `r`.
`elements.spiral_stairs(b, cx, cz, y0, y1, r, material, core=None, clockwise=True, arrive=None, landings=())` — one step per layer around a centre column (integer centre only); put it in a hollow tower of radius `r + 1` so steps rest on the wall. `arrive="north"`: the last step ends on that side, at the upper door; `landings`: the floor layers in between that also open on that side. It does not cut the floors it goes through: clear the ring `r` in each. With `r=2` a gap stays around the core: prefer `r=1`, or a core of 3x3.

## Interiors (`from mcbuild import interiors`)

Call these last, once walls, floors, ceilings, doors and windows are in place.

`interiors.furnish(b, x0, z0, x1, z1, y, room='living', wood='spruce', accent='red', hearth='brick', keep=(), seed=0)` — furnish the room between the walls `x0..x1, z0..z1`, `y` = first air layer. `room`: `living, bedroom, kitchen, dining, tavern, library, workshop, storage, bathroom`. Doors, stairs and windows stay usable and the whole floor stays walkable. `hearth`: stone family of the fireplace, or `None`. Split a big space (over about 60 cells) into zones with one call each, and look at it with `render.floors`: a room full of stairs and posts may stay half empty.
`interiors.staircase(b, x, y, z, facing, rise, wood='spruce', railing=True)` — a straight flight climbing towards `facing`, `rise` steps, the last one level with the upper floor (floor blocks at `y + rise - 1`); opens and rails the floor above. Returns the cells to pass as `keep=` to `furnish` on both floors.

```python
from mcbuild import Build, elements, interiors
b = Build("two_rooms")
b.fill(0, 0, 0, 10, 9, 8, "calcite")
for floor in (0, 4):
    b.fill(1, floor, 1, 9, floor, 7, "oak_planks")
    b.fill(1, floor + 1, 1, 9, floor + 3, 7, "air")
elements.door(b, 5, 1, 8, "south")
stairs = interiors.staircase(b, 3, 1, 1, "east", 4)
interiors.furnish(b, 1, 1, 9, 7, 1, "living", keep=stairs)
interiors.furnish(b, 1, 1, 9, 7, 5, "bedroom", accent="blue", keep=stairs)
```

## Nature (`from mcbuild import nature`)

How to use it all: [nature.md](nature.md).

`trees.tree(b, x, y, z, kind='oak', height=None, seed=0, size='medium', leaves=None, lean=None, details=True)` — also `nature.tree`. Kinds: `oak, birch, spruce, pine, dark_oak, pale_oak, cherry, azalea, jungle, acacia, mangrove, willow, palm, cypress, poplar` (26.3)`, dead`; sizes `small, medium, large, huge`; `height` up to 60 and more; `leaves`: other leaf kinds on the same shape. Stands on `(x, y - 1, z)`; never grows into a build.
`nature.woods(b, ground, kinds=('oak', 'birch'), density=0.6, sizes=('small', 'medium', 'medium', 'large'), keep=(), clearings=0.3, floor=True, litter=None, seed=0)` — plant a wood with its floor; `keep`: `(x, z)` cells left open. Returns the trees placed.
`nature.fallen_log(b, x, y, z, kind='oak', length=None, facing='east', seed=0, with_stump=True)` — stump and mossy trunk.
`nature.stump(b, x, y, z, kind='oak', height=1, seed=0)`
`nature.boulders(b, x, z, ground, size=2.0, n=3, seed=0, palette=None)` — a group of rocks set in the ground, with pebbles and ferns.
`nature.trail(b, points_xz, ground, width=3, mix=('dirt_path', 'dirt_path', 'coarse_dirt', 'rooted_dirt'), stones='gravel', edge=True, seed=0)` — a curved, worn path; `mix` from the middle to the rim. Prefer it to `path`. On a slope steeper than a block every 2, add the steps yourself: a stair in each cell where the trail climbs.
`nature.overgrow(b, box=None, amount=0.35, seed=0)` — vines, leaves and moss on the outside of built walls. `box=((x0, y0, z0), (x1, y1, z1))`.
`nature.bush(b, x, y, z, size=1, seed=0, kind='oak', shade=True)` — kind: any leaves; darker ones below unless `shade=False`.
`nature.canopy(b, cx, cy, cz, r, kind='oak', seed=0, flat=0.7)` — a noisy leaf crown centred on a point (for big custom trees); grows only into air.
`nature.rock(b, cx, cy, cz, size, seed=0, palette=None)`
`nature.terrain(b, x0, z0, x1, z1, base_y, amplitude, scale=24.0, seed=0, surface='grass_block', under='dirt', depth=3, fill='stone', heightmap=None)` — returns `ground`, a dict `{(x, z): surface_y}` that `path`, `pond` and `place_along` use.
`nature.crag(cx, cz, r, height, reach=14.0, ledges=3, seed=0)` — a `heightmap` for `terrain`: a rocky hill with a flat top of radius `r`, falling to 0 in cliffs and ledges.

`nature.cascade(b, ground, points_xz, width=3, rock=None, gully=4, seed=0)` — a stream that falls from ledge to ledge down the terrain, in its gully; returns the wet cells. Shape the cliffs in the heightmap first.
`nature.rock_slopes(b, ground, rock=None, steep=2, seed=0)` — bare rock in strata where the ground is steep, soil untouched where it is flat. Call it right after `terrain`.
`nature.icicles(b, x, y, z, length, up=False, kind='icicle')` — one icicle (or `"pointed_dripstone"`, `"sulfur_spike"`) from `(x, y, z)` down, with the right shape at each level; stops at what is in its way.
`nature.undergrowth(b, ground, density=0.25, flowers=('oxeye_daisy', 'cornflower', 'poppy'), seed=0, keep=())` — grass, ferns, flowers and low bushes in drifts, denser at the foot of walls. `keep`: `(x, z)` cells left bare. Call it last.
`nature.path(b, points_xz, width, spec=None, ground=None, y=None)` — paving with its own `spec` and an exact width; without a `spec` on natural ground it is a `trail`.
`nature.pond(b, cx, cz, r, ground, depth=2, seed=0, decor=True)` — carves and fills a pond with a living bank; updates `ground`.

## Outdoor props (`from mcbuild import props`)

`(x, y, z)` is the first free block above the ground. Where to put them: [nature.md](nature.md).

`props.well(b, x, y, z, wood='spruce', stone='cobblestone', seed=0)` — 5 wide with its roof.
`props.lamp_post(b, x, y, z, style='hanging', wood='spruce', height=4, facing='south', light='lantern')` — styles: `lantern, hanging, double, stone`.
`props.bench(b, x, y, z, facing='south', wood='spruce', length=2)`
`props.cart(b, x, y, z, facing='south', wood='spruce', load='hay', seed=0)` — loads: `hay, barrels, pumpkins, logs, flowers, empty`.
`props.woodpile(b, x, y, z, facing='south', kind='spruce', length=4, height=2, seed=0)`
`props.crates(b, x, y, z, n=5, seed=0)`
`props.garden_bed(b, x0, z0, x1, z1, y, crops=('wheat', 'carrots', 'potatoes', 'beetroots'), wood='spruce', seed=0)` — `y` is the soil layer.
`props.flower_bed(b, x0, z0, x1, z1, y, back='north', edge=None, seed=0, tall=('rose_bush', 'peony', 'lilac'), middle=('allium', 'cornflower', 'oxeye_daisy', 'fern'), low=('azure_bluet', 'poppy', 'pink_petals[flower_amount=4,facing=north]'))` — tall plants at the `back`.
`props.fence_line(b, points_xz, ground, wood='spruce', posts=5, worn=0.08, gates=(), seed=0)` — follows the ground.
`props.campfire_ring(b, x, y, z, wood='spruce', seed=0)`
`props.scarecrow(b, x, y, z, facing='south')`

## Composition (`from mcbuild import compose`)

`compose.repeat(b, part, count, dx=0, dy=0, dz=0, origin=(0, 0, 0))`
`compose.place_along(b, part, points_xz, spacing, y=None, face_path=True, ground=None)` — draw `part` around `(0, 0, 0)` as if the path ran east; copies turn to follow it.
`compose.symmetric(b, part, axis, centre)` — the part and its mirror across `axis = centre` (half-integers allowed).

## Finishing and checking

`workflow.finish(build, base, views=('sw', 'ne'), scale=None, version=None, cut=None, pack=None, formats=None, area=None)` — `base` is a bare name (`"cabin"`: the shared folder, renders in its `previews/`) or a path. Finalize, save `<base>.schem`, `.litematic` and (≤ 48 per side) `.nbt`, render `<base>_<view>.png`, lint, print a summary; returns `{"files", "copies", "images", "issues", "notes", "size", "blocks", "needs"}` (`needs`: the minimum version, `None` for 1.20.1). `formats`, `version` and `pack` default to what `setup` remembers; with a bare name, the schematic is also copied into the game folder it knows. `cut="y:12"` keeps layers up to 12 above the bottom (also `x:` and `z:`).
`workflow.shared_folder()` — the folder that collects every build: `~/Gablecraft`, or `GABLECRAFT_DIR` if set.
`lint.lint(build, pack=None)` (or `lint(build)` after `from mcbuild import lint`) — list of `Issue(kind, message, where)`; kinds `flat_wall`, `flat_roof`, `floating`, `unknown_block`, `log_infill` (a panel of horizontal bark logs), `door_step` (a door a block above the ground: add a stair), `door_blocked`, `unreachable` (a door nobody can walk to from the edge of the plot: a closed courtyard, missing stairs or landing, furniture in the way), `would_drop` (a lantern that hangs from nothing, sand over a void...), `would_flow`, `would_melt`, `blind_window` (glass in front of a wall nobody cut), `dark` (indoor floor without light), `contrast` (a roof that melts into the walls). `lint.BUGS`: the kinds that are bugs, not advice. Blocks newer than the bundled pack (e.g. poplar, 26.x) count as unknown unless `pack=` is the user's pack or client jar; `finish(pack=...)` passes it on.
`study.study(build)` — measures a build as a viewer sees it: facade relief, share of small detail, glass, materials of walls and roof, furnishings per 100 floor cells, lights. Use it on your build, or on a schematic whose style the user wants you to match.
`study.section(build, axis, at)` — one slice as text (plane `x = at` or `z = at`), to read how a wall, an eave or a roof is made.
`study.report(m)` — the same as readable lines (also `python scripts/mcbuild study file`).
`study.contrast(build, pack=None, area=None)` — roof against walls: `roof`, `walls` (main material, lightness), `gap`, `hue`, `enough`, `light` (share of light blocks on each side); `None` without a pitched roof.
`connect.finalize(build)` — the copy with connections and shapes fixed (done for you by `finish`).

```python
from mcbuild import Build, finish
b = Build("hut")
b.fill(0, 0, 0, 6, 0, 6, "cobblestone")
b.walls(0, 1, 0, 6, 3, 6, "oak_planks")
result = finish(b, "out/hut", scale=4)
assert result["files"]
```

## In the game (`from mcbuild import light, physics, stock, likeness`)

How and when: [survival.md](survival.md).

`light.brighten(build, lamp='lantern', area=None, limit=400)` — a lamp in every dark indoor place; `area=((x0, y0, z0), (x1, y1, z1))`. Returns how many. Call it last.
`light.dark(build, light=None)` — indoor cells at light 0.
`light.levels(build)` — `{cell: block light}`.
`light.level(state)` — the light a block gives, 0 to 15.
`light.rooms(cells)` — cells grouped by place, the largest first.
`physics.mend(build)` — repair or remove what the game would drop; returns the number of blocks changed.
`physics.troubles(build)` — what the game would change: `(kind, message, where)`.
`stock.Stock(spec)` — the blocks somebody has: a file, a text, a list or a dict.
`stock.materials(build, ground=False)` — `{item: number}`.
`stock.items(state)` — the items that one block costs.
`stock.amount(n)` — a number in shulkers and stacks.
`stock.missing(build, stock, ground=False)` — `[(item, needed, there)]`.
`stock.fit(build, stock, ground=False, pack=None)` — `(build, {"swapped", "missing"})` with the blocks of the stock.
`stock.table(build, have=None, ground=False)` — the list as text.
`likeness.compare(build, picture, view='south', out=None, above=None, area=None, outline=None, crop=None, mirror=False)` — `score` (0 to 100), `proportions` (picture, build), `notes`, `image`.
`likeness.load_picture(path)` — `(width, height, rgba)`.
`likeness.outline_of_picture(width, height, rgba, tolerance=26)` — what stands before a plain background.
`likeness.outline_of_points(points, width, height)` — the inside of a polygon.
`likeness.outline_of_build(build, view='south', above=None, area=None)` — the shadow of the build.

## Live editor (`from mcbuild import live`)

`live.connect()` — the running session (`mcbuild live open <file>` starts one). `.build`: the `Build` as it is now, to change with the toolkit; `.selection`: the cells the user selected; `.push(label)`: show your changes in the page, returns `{"seq", "count", "kept"}`; `.refresh()`: read the build again; `.select(cells)`: point at cells in the page; `.save(path=None)`; `.report(mark=True)`: selection and user changes as a dict.
`live.open_file(path, copy_to=None, port=None)` — open a schematic, starting the server when needed.

Command line: `mcbuild live open FILE [--copy-to FOLDER]`, `status [--all] [--keep] [--json]`, `save [OUT]`, `undo`, `stop`.

## Bug reports (`from mcbuild import report`)

`report.report(title, what, steps='', expected='')` — a report on a bug of the skill itself, saved in `reports/` of the shared folder: `{"text", "form", "url", "path"}`; `form` opens a form filled in with it (no account needed), `url` a GitHub issue. Sends nothing; home folders and e-mail addresses are taken out.

`report.form_link(text)` — the form link alone.

`report.link(title, body)` — the GitHub link, cut to a length browsers accept.

`report.skill_version()` — the version of the skill.

## Shared recipes (`from mcbuild import recipes`)

`recipes.share(script, name, notes, author=None)` — a recipe from a script that defines `build()`, for the user to send: `{"text", "path", "picture", "url"}`, in `shared/<name>/` of the shared folder. `notes`: markdown, one paragraph then `## Steps`, `## Variations`, `## Common mistakes`. Takes out `sys.path`, `finish` and the `__main__` block, home folders and e-mail addresses; `author` only if the user wants credit. Sends nothing.

`recipes.review(path, timeout=180)` — for the maintainer: `{"problems", "blocks", "picture", "advice"}`; reads the code, builds it only if it looks safe, lints it, draws it next to the file.

`recipes.check(code)` — what makes code unfit for a recipe, without running it (files, network, other programs, `finish`): `[]` when fine. A first filter, not a sandbox.

`recipes.run(code, timeout=180)` — builds it in a separate Python, stopped after `timeout`; returns the Build.

`recipes.code_of(markdown)` — the Python block of a recipe that defines `build()`.

## Rendering and files

`render.render(build, path, view='sw', scale=8, pack=None, cut=None, background=(0, 0, 0, 0), chain=None)` — one PNG. Views: `sw, se, ne, nw` (3/4), `south, east, north, west`, `top`.
`render.floors(build, path, levels, area=None, pack=None, cell=0)` — look inside: one picture per storey with its ceiling off; `cell`: width of one picture in pixels (900 to check furniture; never more than 16 pixels a block, so a small room stays small: for those use `render.render(render.crop(...), scale=30)`); `levels`: the y of each floor, the block people stand on (not the air above it); `area=(x0, z0, x1, z1)`: the building without its garden. **Use it to check every furnished build.**
`render.crop(build, area)` — that part alone, to render a close-up (`finish(..., area=...)` adds one).
`render.render_set(build, out_dir, views=('sw', 'ne'), scale=8, pack=None, cut=None)`
`render.sheet(builds, path, columns=4, cell=420, view='sw', pack=None, cut=None, background=(232, 236, 240, 255))` — several builds side by side in one picture.
`formats.save(build, path, version=None, finalize=True)` — format from the extension.
`formats.load(path)` — read `.schem` (v2/v3), `.litematic` or `.nbt` to edit an existing build.
`formats.save_all(build, base_path, version=None)`

`versions.needs(build, version=None)` — `(minimum version or None, [the blocks that ask for it])`; `version`: the release the file is written for.
`versions.block_version(name)` — the version that brought a block, `None` if 1.20.1 had it.
`settings.get(key, default=None)` — what is remembered about the user: `pack`, `formats`, `version` or `game_folder` (also `mcbuild setup`).
`settings.update(**values)` — remember values; `None` forgets one.
`settings.find_game()` — Minecraft on this computer: `{"jars": [{"version", "path"}], "schematics": [folders]}`.
`settings.deliver(source, folder, known=())` — copy a schematic into a folder, replacing only our own earlier copy.
`render.textures.set_default_pack(path)` — remember the user's textures for every later render, lint and `paint` call (also `mcbuild pack <path>`); `None` goes back to the bundled pack.
`render.textures.default_pack()` — the current choice, or `None`. The `GABLECRAFT_PACK` variable overrides it.

`pack=` takes a resource pack for one call: a folder, a `.zip` or a Minecraft client `.jar`; `"bundled"` forces the free pack.
