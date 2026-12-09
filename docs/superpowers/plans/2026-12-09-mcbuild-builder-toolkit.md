# mcbuild — Plan 2 : boîte à outils de builder — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give Claude high-level building tools (textured materials, shapes, roofs, architectural elements, trees, rocks, terrain, composition helpers) on top of `Build`, so builds stop looking like boxes.

**Architecture:** New stdlib-only modules in `scripts/mcbuild/`. Everything that places blocks takes a **block spec**: a state string, a `Material` (weighted, noise-driven mix with optional vertical gradient), or any callable `(x, y, z) -> state`. All placement is deterministic (seeded noise, never `random` without a seed, never `hash()` of strings). Every function writes into a `Build` and overwrites what is there, like `/fill`.

**Tech Stack:** Python 3.8+ standard library only; tests with `unittest`; visual checks with the Plan 1 renderer.

**Spec:** `docs/superpowers/specs/2026-12-09-mcbuild-skill-design.md` (section « 2. Boîte à outils du builder »).

**Depends on (Plan 1, merged on `main`):** `Build` (`set, get, fill, walls, hollow, clear, paste, copy, rotated, mirrored, bounds, palette`), `blockstate.normalize/parse_state/format_state/block_id`, `connect.finalize`, `render.render/render_set`, `formats.save_all`.

## Global Constraints

- Python 3.8+, standard library only, English everywhere (identifiers, docstrings, messages).
- Deterministic output: same call + same seed → same blocks on every OS and Python version. Use the integer hash in `noise.py`, never `hash()` on `str` and never unseeded `random`.
- Coordinates: +x east, +z south, +y up; integer block positions; centres and radii may be floats.
- Every placing function accepts a block spec (`str | Material | Callable[[int,int,int], str]`) wherever it takes a block, and returns the number of blocks it set.
- Toolkit functions overwrite existing blocks (like `/fill`) unless a parameter says otherwise.
- Tests: `python -m unittest discover -s tests -v` from the repo root; the whole suite must stay green.

## Review Focus

1. **Degenerate sizes** — radius 0 or 0.5, height 1, a line of length 0, a polygon with < 3 points: no crash; either one sensible block or `ValueError` with a clear message. (Task 2: `test_degenerate_shapes`)
2. **Negative and fractional coordinates** — a sphere centred at (-10.5, 64, -3.5) is symmetric and lands at the right cells. (Task 2: `test_sphere_negative_fractional_centre`)
3. **Determinism across runs** — the same `Material` and seed give identical blocks in two separate Python processes (`PYTHONHASHSEED` differs). (Task 1: `test_material_deterministic_across_processes`)
4. **Materials missing a variant** — asking for stairs of `glass` or a slab of `oak_log` raises `ValueError` naming the material and the missing variant, never writes an invalid id. (Task 3: `test_missing_variant_raises`)
5. **Roofs on odd and even widths and with overhang** — no holes at the ridge, ridge ends with slabs on odd spans, stairs face outward on every side, hip corners use corner shapes after `finalize`. (Task 4: `test_gable_odd_even_no_holes`, `test_hip_corners`)

---

## File structure

```
scripts/mcbuild/
  noise.py       hash01, value_noise3, fbm2               (deterministic noise)
  material.py    Material, resolve(spec)                   (block specs)
  families.py    family(material) -> Family                (block/stairs/slab/wall/fence/... ids)
  shapes.py      line, bezier, cylinder, cone, ellipsoid, sphere, dome, torus, arch, prism
  roofs.py       gable, hip, mansard, cone_roof
  elements.py    column, beam, window, door, balcony, chimney, trim
  nature.py      tree, rock, bush, terrain, path, pond
  compose.py     repeat, place_along, symmetric
  build.py       (modified) set/fill/walls/hollow accept block specs
examples/
  cottage.py, tower.py, grove.py   (visual check scenes)
tests/
  test_noise_material.py, test_families.py, test_shapes.py, test_roofs.py,
  test_elements.py, test_nature.py, test_compose.py, test_examples_render.py
```

---

### Task 1: Deterministic noise, materials and block specs

**Files:**
- Create: `scripts/mcbuild/noise.py`, `scripts/mcbuild/material.py`, `tests/test_noise_material.py`
- Modify: `scripts/mcbuild/build.py` (`set`, `fill`, `walls`, `hollow` accept specs), `scripts/mcbuild/__init__.py` (export `Material`)

**Interfaces:**
- Produces:
  - `noise.hash01(x: int, y: int, z: int, seed: int = 0) -> float` in [0, 1), integer-only mixing (e.g. a 32-bit avalanche such as `x*374761393 + y*668265263 + z*2147483647 + seed*144665`, then xorshift-multiply), identical on every platform.
  - `noise.value_noise3(x: float, y: float, z: float, scale: float, seed: int = 0) -> float` in [0, 1), trilinear interpolation of `hash01` at the lattice of `scale`.
  - `noise.fbm2(x: float, z: float, scale: float, octaves: int = 4, seed: int = 0) -> float` in [0, 1) (2D fractal noise for terrain).
  - `Material(blocks, scale=3.0, seed=0, gradient=None)`: `blocks` is a list of `(state, weight)` or of plain states (weight 1). `gradient=(y_bottom, y_top, bottom_blocks)` blends towards `bottom_blocks` (same format) as y goes down from `y_top` to `y_bottom`. `Material.__call__(x, y, z) -> str` (normalized state). Choice = weighted pick using `value_noise3` (clumps) mixed 50/50 with `hash01` (speckle).
  - `material.resolve(spec) -> Callable[[int,int,int], str]` for `str` (constant), `Material`, or callable; anything else → `TypeError`.
  - `Build.set/fill/walls/hollow` take a spec; strings keep the old behaviour; `Build.fill` normalizes each distinct returned state once (cache).

- [ ] **Step 1: Write failing tests** in `tests/test_noise_material.py`:
  - `test_hash01_range_and_repeatable`: 1000 samples in [0,1); same inputs → same value; `hash01(1,2,3)` equals a value hard-coded after first implementation (computed once, then pinned).
  - `test_value_noise_continuous`: `abs(value_noise3(x,0,0,8) - value_noise3(x+0.01,0,0,8)) < 0.01` for x in 0..20.
  - `test_material_weights`: `Material([("stone", 3), ("andesite", 1)])` over a 40×1×40 area → stone share between 0.6 and 0.9, andesite between 0.1 and 0.4, nothing else.
  - `test_material_gradient`: `Material(["stone_bricks"], gradient=(0, 10, ["mossy_stone_bricks"]))` → y=0 row ≥ 80 % mossy, y=10 row ≤ 10 % mossy.
  - `test_material_deterministic_across_processes`: run a tiny script in two `subprocess` calls with `PYTHONHASHSEED=1` and `=2` that prints the 100 states of a 10×1×10 fill; outputs identical.
  - `test_fill_accepts_material_and_callable`: `b.fill(0,0,0,4,0,4, Material(["stone","dirt"]))` sets 25 blocks from {stone, dirt}; `b.fill(..., lambda x,y,z: "gold_block" if x==0 else "stone")` puts gold only at x=0.
  - `test_resolve_rejects_bad_spec`: `resolve(42)` raises `TypeError`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full suite → PASS.
- [ ] **Step 5:** Commit "feat: deterministic noise and textured materials".

### Task 2: Shapes

**Files:**
- Create: `scripts/mcbuild/shapes.py`, `tests/test_shapes.py`

**Interfaces:**
- Consumes: `resolve` (Task 1), `Build`.
- Produces (all return `int` = blocks set; `hollow=True` keeps a 1-block shell; `b` is a `Build`):
  - `line(b, p0, p1, spec, radius=0.0)` — 3D Bresenham-style; `radius>0` thickens with a sphere at each step.
  - `bezier(b, points, spec, radius=0.0, steps=None)` — quadratic/cubic/any-degree Bézier through control `points`; `steps` default = 2 × curve length.
  - `cylinder(b, cx, cz, y0, y1, r, spec, hollow=False)` — vertical. For horizontal round shapes use `line(..., radius=r)` (solid) — no separate axis parameter.
  - `cone(b, cx, cz, y0, height, r, spec, hollow=False)` — radius shrinks linearly to 0 at `y0+height-1`.
  - `ellipsoid(b, cx, cy, cz, rx, ry, rz, spec, hollow=False, part="all")` — `part` ∈ `all|upper|lower`.
  - `sphere(b, cx, cy, cz, r, spec, hollow=False)`, `dome(b, cx, cy, cz, r, spec, hollow=True)` (= upper ellipsoid).
  - `torus(b, cx, cy, cz, R, r, spec)` (horizontal ring).
  - `arch(b, x0, z0, x1, z1, y, height, thickness, spec, depth=1)` — semicircular (or elliptical when `height` ≠ half span) arch between two feet on the same y, extruded `depth` blocks perpendicular to the span.
  - `prism(b, points_xz, y0, y1, spec, hollow=False)` — extruded polygon (even-odd fill); < 3 points → `ValueError("prism needs at least 3 points")`.
- Inclusion rule for round shapes: a cell (x,y,z) is inside when its centre satisfies the inequality with `r + 0.5` (so `r=0` gives exactly the centre cell when the centre is integral). Hollow = inside and at least one 6-neighbour outside.

- [ ] **Step 1: Write failing tests** in `tests/test_shapes.py`:
  - `test_line_endpoints_and_length`: line (0,0,0)→(10,3,-4) includes both endpoints, is 6-connected-or-diagonal (no gaps: each step changes each coordinate by ≤ 1), count == 11.
  - `test_cylinder_counts`: r=3, height 4 → every layer identical and symmetric under x↔−x, z↔−z; hollow layer has no interior cells.
  - `test_sphere_symmetry_and_hollow`: sphere r=5 at integer centre is symmetric on all three axes; hollow shell has no cell with all 6 neighbours inside.
  - `test_sphere_negative_fractional_centre`: centre (-10.5, 64, -3.5), r=2 → symmetric around the fractional centre (mirror of every cell is in the set).
  - `test_dome_only_upper`: no cell below cy.
  - `test_cone_tip`: top layer has exactly 1 cell at the axis; bottom layer radius r.
  - `test_arch_opening`: arch between x=0 and x=8 at y=0, height 4, thickness 1 → cells (0,0,*) and (8,0,*) set, (4,1,0) empty (opening), (4,4,0) set (keystone).
  - `test_prism_triangle` and `test_degenerate_shapes`: r=0 sphere → 1 block; line p0==p1 → 1 block; cylinder y0==y1 → one layer; prism with 2 points → `ValueError`.
  - `test_bezier_passes_endpoints`: endpoints set; no gaps.
  - `test_shapes_accept_material`: sphere with `Material(["stone","cobblestone"])` uses only those two ids.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full suite → PASS.
- [ ] **Step 5:** Commit "feat: shape toolkit".

### Task 3: Block families

**Files:**
- Create: `scripts/mcbuild/families.py`, `tests/test_families.py`

**Interfaces:**
- Produces: `Family` (dataclass-like, plain class OK) with attributes `block, stairs, slab, wall, fence, fence_gate, door, trapdoor, button, pressure_plate, log, stripped_log, wood, planks` — each a namespaced id or `None`. `family(name: str) -> Family`; `Family.get(variant: str) -> str` returns the id or raises `ValueError(f"{name} has no {variant}")`.
- Data: a table covering every wood type (oak, spruce, birch, jungle, acacia, dark_oak, mangrove, cherry, pale_oak, bamboo, crimson, warped) and every stone-like set with stairs/slabs in 1.21.x (stone, cobblestone, mossy_cobblestone, stone_brick(s), mossy_stone_brick(s), smooth_stone, andesite, polished_andesite, diorite, polished_diorite, granite, polished_granite, sandstone, smooth_sandstone, cut_sandstone, red variants, brick(s), mud_brick(s), deepslate (cobbled_deepslate, polished_deepslate, deepslate_brick(s), deepslate_tile(s)), tuff family, blackstone family, nether_brick(s), red_nether_brick(s), end_stone_brick(s), purpur, quartz, smooth_quartz, prismarine family, copper (cut_copper and oxidation stages)). Accept singular or plural names (`"stone_brick"` and `"stone_bricks"` → same family). Unknown name → `ValueError` listing close matches (`difflib.get_close_matches`).
- Keep the table as data (dict of dicts) in the module, not code branches.

- [ ] **Step 1: Write failing tests**:
  - `test_wood_family`: `family("spruce").stairs == "minecraft:spruce_stairs"`, `.planks == "minecraft:spruce_planks"`, `.log == "minecraft:spruce_log"`; `family("crimson").log == "minecraft:crimson_stem"`.
  - `test_stone_families`: `family("stone_brick").block == "minecraft:stone_bricks"`; `family("stone_bricks").wall == "minecraft:stone_brick_wall"`; `family("smooth_stone").stairs is None`; `family("deepslate_tile").stairs == "minecraft:deepslate_tile_stairs"`.
  - `test_missing_variant_raises`: `family("glass")` → `ValueError` (not a family) or `.get("stairs")` → `ValueError` mentioning "stairs"; `family("smooth_stone").get("stairs")` raises.
  - `test_unknown_family_suggests`: `family("spruse")` → message contains "spruce".
  - `test_all_ids_render`: every non-None id in the table yields a non-None `model_for(...)` with the default `TextureChain` **or** is listed in a test-local allow-list of ids the bundled pack lacks (keep the list short and commented).
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full suite → PASS.
- [ ] **Step 5:** Commit "feat: block families for stairs, slabs, walls and wood sets".

### Task 4: Roofs

**Files:**
- Create: `scripts/mcbuild/roofs.py`, `tests/test_roofs.py`

**Interfaces:**
- Consumes: `family` (Task 3), `resolve` (Task 1), `connect.finalize`.
- Produces (rectangle = the wall footprint `x0..x1`, `z0..z1` inclusive; `y` = first layer above the wall tops; `material` = family name; returns blocks set):
  - `gable(b, x0, z0, x1, z1, y, material, ridge="x", overhang=1, gable_fill=None)` — `ridge="x"`: ridge runs along x, slopes face north and south. Each layer moves in by 1 and up by 1; stairs `half=bottom` facing outward-up (north slope `facing=south`, south slope `facing=north`); when the span is odd, the ridge row is a `slab[type=bottom]`; when even, the two top stair rows meet. Gable ends (the triangles under the roof at x0 and x1) are filled with `gable_fill` (spec) when given. Overhang extends the roof by `overhang` blocks on all four sides (eaves and verges).
  - `hip(b, x0, z0, x1, z1, y, material, overhang=1)` — slopes on four sides; corners resolved by placing stairs and letting `finalize` compute `outer_*` shapes; the top becomes a ridge line (rectangle) or a single slab (square).
  - `mansard(b, x0, z0, x1, z1, y, material, steep_height=3, top="hip")` — a steep lower part (full blocks of `material` stepped in by 1 every 2 layers, with upside-down stairs on the outer edge) then a hip or flat top.
  - `cone_roof(b, cx, cz, y, r, spec, overhang=1, tip=None)` — for round towers: stacked rings shrinking 1 per layer starting at `r + overhang`; optional `tip` state (e.g. `"lightning_rod"`) above the apex.
- Roofs never touch cells below `y`.

- [ ] **Step 1: Write failing tests**:
  - `test_gable_odd_even_no_holes`: for widths (z-span) 5, 6, 7, 8 with ridge="x": project the roof onto the x–z plane over the overhung footprint → every cell covered; with odd span the ridge row ids are `*_slab`; north-slope stairs have `facing=south`, south-slope `facing=north`.
  - `test_gable_fill`: with `gable_fill="oak_planks"`, cells at x=x0 under the roof and above `y-1` are planks, and none sticks out above the roof line.
  - `test_hip_corners`: square 7×7 hip → after `finalize`, the four corner stairs on the first layer have `shape=outer_left` or `outer_right`; top is a single slab.
  - `test_cone_roof_rings`: r=4 → layer k has ring radius `r+overhang-k`; apex 1 block; `tip` placed above it.
  - `test_roof_never_below_y`: no cell with y < `y` for all four roof types.
  - `test_roofs_render`: render each roof over a hollow box (scale 8, view `sw`) without error.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full suite → PASS.
- [ ] **Step 5:** Commit "feat: gable, hip, mansard and cone roofs".

### Task 5: Architectural elements

**Files:**
- Create: `scripts/mcbuild/elements.py`, `tests/test_elements.py`

**Interfaces:**
- Consumes: Tasks 1, 3.
- Wall convention: an element on a wall takes the wall cell `(x, y, z)` and `facing` = the direction the wall's outside faces (`north|south|east|west`).
- Produces:
  - `column(b, x, y, z, height, spec, base=None, capital=None)` — base/capital (specs) at bottom/top cell.
  - `beam(b, p0, p1, wood)` — straight axis-aligned run of `<wood>_log` (or stripped when `wood` starts with `stripped_`) with `axis` set from the direction; non-axis-aligned → `ValueError`.
  - `window(b, x, y, z, facing, width=1, height=2, glass="glass_pane", sill=None, shutters=None, lintel=None, recess=1)` — opening in the wall plane centred on (x, z) along the wall, panes set **`recess` blocks inside** the wall (depth), optional sill (stairs or slab of a family, placed on the outside below), lintel (spec above), shutters (trapdoor id placed open on both sides, outside).
  - `door(b, x, y, z, facing, wood="oak", hinge="left")` — two halves with correct states; facing = outward.
  - `balcony(b, x, y, z, facing, width, depth, floor, railing)` — floor slab/blocks sticking out with fence/wall railing on the free edges.
  - `chimney(b, x, z, y0, y1, spec, cap="cobblestone_wall", smoke=False)` — `smoke=True` puts a `campfire[lit=true,signal_fire=true]` hidden one block below the cap.
  - `trim(b, x0, z0, x1, z1, y, spec, outward=1)` — cornice ring around a rectangle at height y, `outward` blocks outside the footprint, using upside-down stairs facing inward when `spec` is a family name with stairs, else the spec as-is.

- [ ] **Step 1: Write failing tests**:
  - `test_window_recess_and_sill`: wall along x at z=0 facing north, window at (5,2,0) width 2 height 2 recess 1 → panes at z=1 (one block inside), air at z=0 in the opening, sill stairs at (x,1,-1) with `half=top`.
  - `test_window_shutters_open`: trapdoors at both sides outside, `open=true`, facing away from the window.
  - `test_door_states`: lower and upper halves, `facing` = outward, `hinge` honoured.
  - `test_beam_axis`: beam from (0,3,0) to (5,3,0) → `axis=x` logs; diagonal beam → `ValueError`.
  - `test_trim_corners`: rectangle trim gives a closed ring of `outward`-offset cells; stairs `half=top` facing inward.
  - `test_chimney_smoke_hidden`: campfire is directly below the cap and not visible from above (cap cell set).
  - `test_balcony_railing`: railing only on the three free edges.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full suite → PASS.
- [ ] **Step 5:** Commit "feat: architectural elements".

### Task 6: Nature

**Files:**
- Create: `scripts/mcbuild/nature.py`, `tests/test_nature.py`

**Interfaces:**
- Consumes: Tasks 1, 2 (`line`, `bezier`, `ellipsoid`), `noise.fbm2`.
- Produces:
  - `tree(b, x, y, z, kind="oak", height=None, seed=0, size="medium")` — `kind` ∈ `oak, birch, spruce, dark_oak, cherry, jungle, acacia, pale_oak, mangrove`; `size` ∈ `small|medium|large|huge`. Trunk of `<kind>_log` (with `axis`), branches drawn with `bezier` (logs with axis from the dominant direction), foliage as several noisy ellipsoid blobs of `<kind>_leaves[persistent=true]` at branch ends. Spruce = conical layered foliage; large/huge trunks are 2×2 (dark_oak always 2×2). Leaves never overwrite logs. Returns blocks set.
  - `rock(b, cx, cy, cz, size, seed=0, palette=None)` — noisy ellipsoid; default palette `Material` of stone/andesite/cobblestone/mossy_cobblestone with moss towards the top.
  - `bush(b, x, y, z, size=1, seed=0, kind="oak")`.
  - `terrain(b, x0, z0, x1, z1, base_y, amplitude, scale=24.0, seed=0, surface="grass_block", under="dirt", depth=3, fill="stone", heightmap=None)` — `heightmap(x, z) -> int` overrides noise; columns filled from `base_y` up to the surface height: `fill` below, `under` for `depth` layers, `surface` on top. Returns a dict `{(x, z): surface_y}` (needed to place things on the ground).
  - `path(b, points_xz, width, spec, ground=None)` — `ground` = dict from `terrain`; follows the surface height, replacing surface blocks (default spec: `Material` of `dirt_path`, `coarse_dirt`, `gravel`).
  - `pond(b, cx, cz, r, ground, depth=2, seed=0)` — carves a noisy round basin below the surface and fills it with water; shore of sand/clay/gravel.

- [ ] **Step 1: Write failing tests**:
  - `test_tree_kinds`: each kind at medium size has logs of that kind, leaves of that kind with `persistent=true`, leaves count > logs count, nothing below y; same seed → identical; different seed → different.
  - `test_tree_leaves_dont_replace_logs`: every log position from the trunk/branches still holds a log.
  - `test_large_trunk_2x2`: `size="large"` oak and any dark_oak → trunk cells at y form a 2×2.
  - `test_spruce_conical`: foliage radius per layer is non-increasing going up (± 1 allowed).
  - `test_rock_palette`: only palette ids, roughly round (bounding box ratio ≤ 2).
  - `test_terrain_layers`: for every column: surface at the returned height, `under` for `depth` cells below, `fill` below that; heights within `base_y ± amplitude`; `heightmap=lambda x,z: 70` gives flat 70.
  - `test_path_follows_ground` and `test_pond_water_below_surface`: path cells sit at `ground[(x,z)]`; pond water never above the original surface and enclosed by non-air.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full suite → PASS.
- [ ] **Step 5:** Commit "feat: trees, rocks, bushes, terrain, paths and ponds".

### Task 7: Composition helpers

**Files:**
- Create: `scripts/mcbuild/compose.py`, `tests/test_compose.py`
- Modify: `scripts/mcbuild/__init__.py` (export the toolkit modules: `from . import shapes, roofs, elements, nature, compose, families, material, noise`)

**Interfaces:**
- Consumes: `Build.paste`, `Build.rotated`, `Build.mirrored`.
- Produces:
  - `repeat(b, part: Build, count, dx=0, dy=0, dz=0, origin=(0,0,0)) -> int` — pastes `part` `count` times, each shifted by (dx,dy,dz).
  - `place_along(b, part, points_xz, spacing, y, face_path=True, ground=None) -> int` — places copies every `spacing` blocks along a polyline; `face_path=True` rotates each copy (quarter turns) to face along the local direction; `ground` (from `terrain`) sets each copy's y.
  - `symmetric(b, part, axis, centre) -> int` — pastes `part` and its mirror across the plane `axis = centre` (`axis` "x" or "z"; `centre` may be a half-integer).

- [ ] **Step 1: Write failing tests**: `test_repeat_offsets` (3 copies at expected offsets), `test_place_along_spacing_and_rotation` (L-shaped path → copies on the second leg are rotated by 1 quarter turn), `test_symmetric_half_integer` (a block at x=1 mirrored across x=2.5 lands at x=4; stairs facing east become west).
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full suite → PASS.
- [ ] **Step 5:** Commit "feat: composition helpers".

### Task 8: Example scenes and visual check

**Files:**
- Create: `examples/cottage.py`, `examples/tower.py`, `examples/grove.py`, `tests/test_examples_render.py`
- Modify: `examples/house.py` → keep as the "Plan 1 baseline" (unchanged)

**Interfaces:**
- Each example exposes `make_<name>() -> Build` and, when run, writes `out/<name>.{schem,litematic,nbt}` and `out/<name>_sw.png`, `out/<name>_ne.png` (scale 12).
  - `cottage.py`: ~11×9 timber-frame cottage on a small terrain patch: cobblestone `Material` foundation with gradient, plank walls with log `beam` frame, recessed windows with sills and shutters, door, `gable` roof with overhang and gable fill, `chimney` with smoke, a path to the door, two bushes, one oak tree.
  - `tower.py`: round stone tower r=4, height ~18: stone-brick `Material` with mossy/cracked gradient at the base, `cone_roof` with dark-oak stairs/planks and a `tip`, arrow-slit windows, a `trim` ring under the roof, a door.
  - `grove.py`: 32×32 `terrain` with a `pond`, a winding `path`, 5 trees of 3 kinds and sizes, rocks and bushes.

- [ ] **Step 1: Write failing tests** in `tests/test_examples_render.py`: for each example, `make_*()` returns a non-empty build, `formats.save` to a temp dir in all three formats succeeds, `render` (view `sw`, scale 4) succeeds; the build uses ≥ 8 distinct block ids (proxy for "not a box").
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement the three examples with the toolkit only (no raw `set` loops longer than a few lines).
- [ ] **Step 4:** Run full suite → PASS.
- [ ] **Step 5: Visual check:** run the three examples, open each `out/<name>_sw.png` and `_ne.png` with the Read tool, and check against the spec's anti-goals: no flat single-material walls, roofs have overhang and correct stair orientation, windows are recessed, trees look organic (not lollipops), terrain has relief. Fix and re-run until it looks right; record what you changed in the ledger.
- [ ] **Step 6:** Commit "feat: example scenes built with the toolkit".
