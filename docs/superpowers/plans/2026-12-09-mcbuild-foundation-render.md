# mcbuild — Plan 1 : fondations et rendu — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the existing `mcbuild.py` prototype into an English, tested Python package that can import/export `.schem` / `.litematic` / `.nbt`, rotate and mirror builds with correct block states, auto-connect blocks, and render textured PNG previews Claude can look at.

**Architecture:** A stdlib-only package under `scripts/mcbuild/` (Agent Skill layout). `Build` is a sparse `{(x,y,z): state}` grid; format modules convert to/from NBT; a `finalize` pass fixes connection states; the renderer rasterizes simplified block models with a z-buffer using textures resolved through a chain (user pack → bundled default pack → fallback colours).

**Tech Stack:** Python 3.8+ standard library only (`gzip`, `zlib`, `struct`, `zipfile`, `json`, `unittest`). Pillow/numpy never required.

**Spec:** `docs/superpowers/specs/2026-12-09-mcbuild-skill-design.md`

**Plans 2 and 3 (later, separate files):** builder toolkit (shapes, materials, roofs, elements, nature) ; knowledge files, `SKILL.md`, README, gallery, publication.

## Global Constraints

- Python 3.8+, standard library only, for all runtime code. Dev may use nothing beyond `unittest`.
- Everything in English: identifiers, docstrings, comments, CLI messages.
- Code licence MIT; bundled textures keep their own licence (CC BY-SA 4.0) in `textures/default/` with `LICENSE` + `ATTRIBUTION.md`.
- Never bundle Mojang files (vanilla textures, client jar).
- Default target: latest stable Minecraft Java version; DataVersion selectable by version preset.
- Render budget: one critique pass (2 three-quarter views, low resolution) of a 50×40×50 build in < 30 s in pure Python.
- Works on Windows, macOS, Linux; paths via `os.path`/`pathlib`, never hard-coded separators.
- Tests run with: `python -m unittest discover -s tests -v` from the repo root.

## Review Focus

1. **Palettes > 128 and > 256 states** — `.schem` varints become multi-byte and `.litematic` entries span two longs; round-trip must stay exact. (Task 2: `test_roundtrip_large_palette`)
2. **Negative and offset coordinates** — a build placed at (-20, 64, 1000) must export with min corner at 0 and re-import with the same relative layout. (Task 2: `test_roundtrip_negative_coords`)
3. **Empty build** — export, render and finalize raise `ValueError("build is empty")`, never write a broken file. (Task 1: `test_empty_build_raises`)
4. **Unknown or modded block ids** (`create:andesite_casing`, misspelled `minecraft:stonee`) — render with a deterministic fallback colour and keep the id unchanged on export. (Task 7: `test_unknown_block_fallback`)
5. **User packs that differ from 16×16** — 32×/64× textures and animated strips (height = n × width) must load (first frame, any square size). (Task 6: `test_hd_and_animated_textures`)

---

## File structure

```
scripts/mcbuild/
  __init__.py          exports Build, load, save_all, render
  nbt.py               NBT tag types, write_nbt, read_nbt
  blockstate.py        parse_state, format_state, normalize
  build.py             Build class
  versions.py          VERSIONS dict, DEFAULT_VERSION, data_version()
  transform.py         rotate_state, mirror_state
  connect.py           finalize(build)
  formats/__init__.py  save, load, save_all (dispatch by extension)
  formats/schem.py     save_schem, load_schem
  formats/litematic.py save_litematic, load_litematic
  formats/structure.py save_structure, load_structure
  render/__init__.py   render()
  render/png.py        read_png, write_png
  render/textures.py   TextureChain
  render/models.py     model_for(state) -> list[Box]
  render/raster.py     rasterizer + views
  __main__.py          CLI
textures/default/      vendored Pixel Perfection CE block textures + LICENSE + ATTRIBUTION.md
textures/fallback_colors.json
examples/house.py
tests/_paths.py        inserts <repo>/scripts on sys.path
tests/test_*.py
```

---

### Task 1: Package skeleton and English port of the core

**Files:**
- Create: `scripts/mcbuild/__init__.py`, `nbt.py`, `blockstate.py`, `build.py`, `versions.py`, `tests/_paths.py`, `tests/test_core.py`, `.gitignore`, `LICENSE` (MIT)
- Move: `mcbuild.py` → split into the modules above (delete the old file at the end of Task 2); `exemple_maison.py` → `examples/house.py` (translated, exposing `make_house() -> Build`; `if __name__ == "__main__"` saves the files)

**Interfaces:**
- Produces:
  - `nbt`: classes `Byte, Short, Int, Long, ByteArray, IntArray, LongArray, List(tag, items)`; `write_nbt(path, root: dict, root_name="")`.
  - `blockstate.parse_state(s) -> tuple[str, dict[str,str]]`, `format_state(name, props) -> str`, `normalize(s) -> str` (adds `minecraft:`, sorts properties).
  - `build.Build(name="build", author="mcbuild")` with `set, get, fill, walls, hollow, clear`, `blocks: dict`, `bounds() -> (min_xyz, size_xyz)`, `__iter__` over `((x,y,z), state)` non-air, `copy()`, `paste(other: Build, dx, dy, dz)`, `palette() -> list[str]` (air first).
  - `versions.VERSIONS: dict[str,int]`, `DEFAULT_VERSION: str`, `data_version(version: str | None) -> int`.

- [ ] **Step 1:** `git init` in `C:\Dev\mc-schem`, add `.gitignore` (`__pycache__/`, `sortie/`, `out/`), commit the existing files as "chore: import prototype".
- [ ] **Step 2: Write failing tests** in `tests/test_core.py`:
  - `test_normalize`: `normalize("oak_stairs[half=bottom,facing=north]") == "minecraft:oak_stairs[facing=north,half=bottom]"`; `normalize("create:casing") == "create:casing"`.
  - `test_fill_and_bounds`: fill (-2,0,0)→(1,2,0) stone; `bounds() == ((-2,0,0),(4,3,1))`.
  - `test_palette_air_first`: `palette()[0] == "minecraft:air"`.
  - `test_empty_build_raises`: `Build().bounds()` raises `ValueError` with message `"build is empty"`.
  - `test_data_version`: `data_version(None) == VERSIONS[DEFAULT_VERSION]`; `data_version("1.21.1") == 3955`; unknown version raises `ValueError`.
- [ ] **Step 3:** Run `python -m unittest discover -s tests -v` → FAIL (import errors).
- [ ] **Step 4:** Implement by moving code from `mcbuild.py`. For `versions.py`, look up exact DataVersions on minecraft.wiki "Data version" page for: 1.20.1, 1.20.4, 1.21.1, 1.21.4, 1.21.5+, and every stable release after that up to the latest; `DEFAULT_VERSION` = latest stable. Record the source URL in a comment.
- [ ] **Step 5:** Run tests → PASS.
- [ ] **Step 6:** Commit "feat: split core into mcbuild package (English)".

### Task 2: NBT reader, format modules, import, round-trips

**Files:**
- Modify: `scripts/mcbuild/nbt.py` (add reader)
- Create: `scripts/mcbuild/formats/{__init__,schem,litematic,structure}.py`, `tests/test_formats.py`
- Delete: `mcbuild.py`

**Interfaces:**
- Consumes: Task 1.
- Produces:
  - `nbt.read_nbt(path) -> tuple[str, dict]` (root name, root); handles gzip and uncompressed.
  - `save_schem(build, path, version=None)`, `load_schem(path) -> Build` — Sponge v2 write; read v2 **and** v3 (v3 nests `Blocks{Palette,Data,BlockEntities}`).
  - `save_litematic(build, path, version=None)`, `load_litematic(path) -> Build` — read merges all regions, honours negative `Size`.
  - `save_structure(build, path, version=None, include_air=True)`, `load_structure(path) -> Build`.
  - `formats.save(build, path, version=None)` dispatch on `.schem/.litematic/.nbt`; `formats.load(path)`; `save_all(build, base_path, version=None) -> list[str]`.
  - Every `save_*` calls `connect.finalize` (Task 4) once it exists — add the call in Task 4.

- [ ] **Step 1: Write failing tests** in `tests/test_formats.py`, each for all three formats via a helper `roundtrip(build, ext) -> Build`:
  - `test_roundtrip_house`: `examples/house.py` exposes `make_house() -> Build`; re-imported blocks (relative to min corner) equal the original's.
  - `test_roundtrip_large_palette`: 300 distinct states (`minecraft:oak_stairs` with combinations, plus `f"minecraft:{c}_wool"` etc.) placed in a 20×1×20 grid; round-trip exact.
  - `test_roundtrip_negative_coords`: build at (-20,64,1000); loaded build min corner is (0,0,0), relative layout identical.
  - `test_schem_v3_import`: hand-written v3 NBT dict (`Schematic{Version:3, Blocks{Palette,Data}}`) loads correctly.
  - `test_structure_skip_air`: `include_air=False` → air positions absent from `blocks` list.
  - `test_unknown_ids_preserved`: `create:andesite_casing` survives all three round-trips.
- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement. Reader must accept list tags of type End with length 0.
- [ ] **Step 4:** Run → PASS. Also re-run the scratch independent check (`nbtlib` + `litemapy` in a throw-away venv) against `examples/house.py` output; expected: all three OK.
- [ ] **Step 5:** Commit "feat: import/export for schem, litematic and structure nbt".

### Task 3: Rotations and mirrors with state updates

**Files:**
- Create: `scripts/mcbuild/transform.py`, `tests/test_transform.py`
- Modify: `scripts/mcbuild/build.py` (add methods)

**Interfaces:**
- Produces: `rotate_state(state, quarter_turns: int) -> str` (clockwise seen from above, `+x` east, `+z` south); `mirror_state(state, axis: "x"|"z") -> str`; `Build.rotated(quarter_turns) -> Build`; `Build.mirrored(axis) -> Build`. Both keep min corner at the original min corner.

Properties to transform: `facing` (horizontal only), `axis` (x↔z on odd turns), `rotation` (0–15, +4 per turn; mirror: x→`(16-r)%16`, z→`(8-r)%16`), connection booleans/enums `north/east/south/west`, `shape` for stairs and rails (`inner_left`↔`inner_right`, `outer_left`↔`outer_right` on mirror; rail shapes `north_south`↔`east_west`, `ascending_*` and corners remapped), `hinge` left↔right on mirror, `type` of chests left↔right on mirror.

- [ ] **Step 1: Write failing tests**:
  - `test_rotate_facing`: `rotate_state("oak_stairs[facing=north,half=bottom,shape=straight]",1)` has `facing=east`; 4 turns returns the input.
  - `test_rotate_axis`: `oak_log[axis=x]` → `axis=z` after 1 turn, unchanged after 2.
  - `test_rotate_connections`: `glass_pane[north=true,east=false,south=false,west=false]` → `east=true` only.
  - `test_rotate_sign_rotation`: `oak_sign[rotation=0]` → `rotation=4`.
  - `test_mirror_stairs_shape`: mirror x of `facing=east,shape=inner_left` → `facing=west,shape=inner_right`.
  - `test_mirror_door_hinge`: mirror z of `oak_door[facing=north,hinge=left,...]` → `facing=south,hinge=right`.
  - `test_build_rotated_positions`: a 3×1×1 line along x becomes 1×1×3 along z; block at (2,0,0) ends at (0,0,2) relative to min corner.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run → PASS.
- [ ] **Step 5:** Commit "feat: rotate and mirror builds with block-state updates".

### Task 4: Automatic connection states (`finalize`)

**Files:**
- Create: `scripts/mcbuild/connect.py`, `tests/test_connect.py`
- Modify: `formats/*.py` (call `finalize` on a copy before writing)

**Interfaces:**
- Produces: `finalize(build: Build) -> Build` (returns a new Build; never mutates). Rules:
  - Glass panes, iron bars, fences: `north/east/south/west=true` when the neighbour is the same family, a full solid block, or (fences) a fence gate facing across; never overwrite a property the user set explicitly — explicit means the stored state already contains that property.
  - Walls (`*_wall`): sides `low` when connected (`tall` if a block is above the wall at that side), `up=true` at ends, corners and when nothing connects.
  - Stairs: compute `shape` (straight/inner/outer, left/right) from neighbour stairs with same `half`, using vanilla rules.
  - Double blocks: a lone lower door/tall plant/bed head gets its other half added if that cell is empty; raises `ValueError` if occupied by something else.
  - "Full solid block" = has no `_slab/_stairs/_pane/_fence/_wall/door/trapdoor/glass/leaves/torch/lantern/carpet/button/sign/bars/chain` marker and is not air/water/lava (keep the list in one constant).

- [ ] **Step 1: Write failing tests**:
  - `test_pane_row_connects`: three `glass_pane` along x → middle has `east=true,west=true,north=false,south=false`.
  - `test_explicit_props_kept`: a pane given `east=false` explicitly stays `east=false`.
  - `test_fence_to_solid`: fence next to `stone` → connects toward stone.
  - `test_wall_corner_post`: L-shaped wall → corner has `up=true`.
  - `test_stairs_corners` (vanilla `StairBlock.getStairsShape`: look at the stair in front, i.e. at `pos + facing`; if same `half`, other axis → `outer_left` when its facing is our facing turned counter-clockwise, else `outer_right`. Otherwise look behind, at `pos - facing`, same test → `inner_left` / `inner_right`):
    - stair `facing=north` at (0,0,0) + stair `facing=west` at (0,0,-1) → (0,0,0) is `outer_left`;
    - stair `facing=north` at (0,0,0) + stair `facing=west` at (0,0,1) → (0,0,0) is `inner_left`;
    - same with the neighbour `facing=east` → `outer_right` / `inner_right`.
  - `test_door_completed`: only the lower door set → upper half added with same `facing/hinge`.
  - `test_finalize_does_not_mutate`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full suite → PASS.
- [ ] **Step 5:** Commit "feat: finalize pass for connections, stair shapes and double blocks".

### Task 5: PNG codec

**Files:**
- Create: `scripts/mcbuild/render/png.py`, `tests/test_png.py`

**Interfaces:**
- Produces: `read_png(data: bytes) -> tuple[int, int, bytearray]` (width, height, RGBA 8-bit, row-major); `write_png(path, width, height, rgba: bytes|bytearray)`. Reader supports colour types 0, 2, 3 (with `tRNS`), 4, 6, bit depth 8 (plus 1/2/4 for palette), all five filter types, non-interlaced; raises `ValueError("unsupported PNG: interlaced")` for Adam7.

- [ ] **Step 1: Write failing tests**: write a 3×2 RGBA image then read it back identical; decode small fixture PNGs stored as base64 constants in the test (one palette+tRNS, one greyscale, one RGB using Paeth filter); interlaced fixture raises `ValueError`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run → PASS.
- [ ] **Step 5:** Commit "feat: stdlib PNG reader/writer".

### Task 6: Texture chain and bundled default pack

**Files:**
- Create: `scripts/mcbuild/render/textures.py`, `textures/default/**`, `textures/default/LICENSE`, `textures/default/ATTRIBUTION.md`, `textures/fallback_colors.json`, `tools/vendor_textures.py`, `tests/test_textures.py`

**Interfaces:**
- Produces: `TextureChain(user_pack: str | None = None)`; `.get(texture_name: str) -> Texture | None` where `texture_name` is like `"block/oak_planks"`; `Texture(size: int, rgba: bytearray)` with `.average() -> (r,g,b,a)` and `.sample(u: float, v: float) -> (r,g,b,a)`; `.color_for_block(block_id) -> (r,g,b)` from `fallback_colors.json`, else a deterministic colour hashed from the id (stable across runs and platforms).
- `user_pack` may be a folder, a `.zip` resource pack, or a client `.jar`; textures resolved at `assets/minecraft/textures/<name>.png`. Non-square images: take the top square (first animation frame).

- [ ] **Step 1 (needs the user's OK — it downloads files):** Ask the user to approve downloading Pixel Perfection CE from `https://github.com/Athemis/PixelPerfectionCE`. Read its LICENSE in the repo; continue only if it is CC BY-SA 4.0 (or more permissive). Otherwise stop and report.
- [ ] **Step 2:** Write `tools/vendor_textures.py <pack_dir>` copying only `assets/minecraft/textures/block/*.png` into `textures/default/block/`, plus LICENSE; write `ATTRIBUTION.md` (pack name, authors, URL, licence, "modified: subset of block textures"). Then generate `fallback_colors.json` (`block_id -> [r,g,b]`) from average colours. Run it; check total size of `textures/` < 2 MB.
- [ ] **Step 3: Write failing tests** with a temp pack built in the test:
  - `test_user_pack_overrides_default`: temp folder pack with a red `block/stone.png` → `get("block/stone")` average is red.
  - `test_zip_pack`: same as a `.zip`.
  - `test_hd_and_animated_textures`: 32×32 texture and 16×64 animated strip load as square 32 and 16.
  - `test_missing_texture_returns_none`; `test_hashed_colour_stable`: `color_for_block("create:x")` equals a hard-coded value computed once.
- [ ] **Step 4:** Run → FAIL. **Step 5:** Implement. **Step 6:** Run → PASS.
- [ ] **Step 7:** Commit "feat: texture chain with bundled CC BY-SA default pack".

### Task 7: Simplified block models

**Files:**
- Create: `scripts/mcbuild/render/models.py`, `tests/test_models.py`

**Interfaces:**
- Produces: `Box(frm: (x,y,z), to: (x,y,z), faces: dict[str, str])` in 0–16 units, faces keyed `up/down/north/south/east/west` → texture name; `model_for(state: str, chain: TextureChain) -> list[Box] | None` — `None` means "render as flat-coloured full cube from `color_for_block`".
- Generic texture resolution for id `<name>` (try in order, first that exists): `block/<name>`; logs/wood `block/<name>_top` for up/down + `block/<name>` sides; `*_stairs`/`*_slab`/`*_wall`/`*_fence` → base material (strip suffix; map `bricks` plurals, `_planks` for wood types, e.g. `oak_stairs` → `oak_planks`, `stone_brick_stairs` → `stone_bricks`); blocks with `_side`/`_top`/`_bottom` variants (grass_block, furnace front via `_front` on the `facing` face). Keep the hand-written exceptions in one dict `TEXTURE_OVERRIDES`.
- Shapes: full cube; slab (bottom/top/double); stairs (two boxes, oriented by `facing`/`half`, ignore `shape` corners beyond straight+one extra box for inner/outer); fence/wall/pane/bars (post + arms per connection); door/trapdoor (thin box by facing/open); carpet, pressure plate; torch/lantern/chain (small box); cross plants (`*_sapling`, flowers, grass, ferns → two crossed quads approximated by a thin centred box); leaves/glass as full cubes with alpha.
- Every block that ends up neither in a rule nor in the pack → `None`.

- [ ] **Step 1: Write failing tests** (use default chain):
  - `test_full_cube_textures`: `model_for("minecraft:stone")` → one box 0..16, all faces `block/stone`.
  - `test_log_axis`: `oak_log[axis=y]` up face `block/oak_log_top`.
  - `test_stairs_material`: `oak_stairs[facing=north,half=bottom,...]` faces use `block/oak_planks`; two boxes; the upper box sits on the north half (z 0..8).
  - `test_slab_top`: `type=top` box y 8..16.
  - `test_pane_arms`: pane with `east=true` only → post + one arm reaching x=16.
  - `test_unknown_block_fallback`: `model_for("minecraft:stonee")` is `None`, and `chain.color_for_block` returns a colour.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run → PASS.
- [ ] **Step 5:** Commit "feat: simplified block models with texture resolution".

### Task 8: Renderer, views and cutaways

**Files:**
- Create: `scripts/mcbuild/render/raster.py`, `scripts/mcbuild/render/__init__.py`, `tests/test_render.py`

**Interfaces:**
- Consumes: Tasks 4–7.
- Produces: `render(build, path, view="sw", scale=8, pack=None, cut=None, background=(0,0,0,0)) -> str`.
  - `view` ∈ `"ne","nw","se","sw"` (isometric 3/4 from that corner, looking down 30°), `"north","south","east","west"` (orthographic elevation from that side), `"top"`.
  - `scale` = pixels per block edge (default 8 → low-res critique render).
  - `cut` = `("y", n)` keep y ≤ n, or `("x"|"z", n)` keep ≤ n — for interior checks.
  - Runs `finalize` first. Faces shaded: up ×1.0, north/south ×0.8, east/west ×0.6, down ×0.5. Faces touching an opaque full-cube neighbour are culled. Alpha < 128 pixels are skipped (cut-out leaves/glass); glass blended at 50 %.
  - `render_set(build, out_dir, views=("sw","ne"), scale=8, pack=None) -> list[str]` — the default critique pass.

- [ ] **Step 1: Write failing tests**:
  - `test_single_block_top_pixel`: one red-textured cube (temp pack), view `top`, scale 16 → centre pixel ≈ red (±10 per channel).
  - `test_shading_order`: one stone cube, view `sw` → sampled up/west/south face pixels have brightness up > south > west.
  - `test_occlusion`: a block in front hides one behind in `south` view (pixel shows front block's colour).
  - `test_cut`: hollow box with gold block inside; `cut=("y",1)` top view shows gold, uncut shows roof colour.
  - `test_output_is_png`: file starts with `b"\x89PNG"` and `read_png` gives expected size.
  - `test_render_budget`: random 50×40×50 build with 30 % fill of 20 block types → `render_set` defaults complete in < 30 s (skip with `unittest.skipUnless(os.environ.get("MCBUILD_PERF"))` so CI stays fast; run it manually in Step 4).
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement (algorithm free; z-buffer per pixel recommended). **Step 4:** Run full suite → PASS; run `MCBUILD_PERF=1` budget test → PASS. If it fails, optimise (culling first, then per-face texture caching) before moving on.
- [ ] **Step 5:** Commit "feat: textured isometric and orthographic renderer with cutaways".

### Task 9: CLI, example and visual check

**Files:**
- Create: `scripts/mcbuild/__main__.py`, `tests/test_cli.py`
- Modify: `examples/house.py`, `scripts/mcbuild/__init__.py`

**Interfaces:**
- Produces (run as `python scripts/mcbuild <cmd>` or with `scripts` on `PYTHONPATH`: `python -m mcbuild <cmd>`):
  - `render <file> [--views sw,ne] [--scale 8] [--pack PATH] [--cut y:3] [--out DIR]` → prints written PNG paths.
  - `convert <file> <out_file> [--version V]` (any → any of the 3 formats).
  - `info <file>` → size, block count, palette with counts.
  - Exit code 2 with a one-line English error on bad input.
- `examples/house.py`: `make_house() -> Build`; running it writes `out/house.{schem,litematic,nbt}` and `out/house_sw.png`, `out/house_ne.png`.

- [ ] **Step 1: Write failing tests** (`subprocess` with `sys.executable`): `info` on a house export lists `minecraft:oak_planks`; `convert` schem→litematic round-trips; `render` writes two PNGs; unknown file → exit code 2.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full suite → PASS.
- [ ] **Step 5: Visual check:** run `python examples/house.py`, open `out/house_sw.png` and `out/house_ne.png` with the Read tool, confirm: roof stairs face outward, door is two halves, panes connected, textures visible. Fix anything wrong, re-run tests.
- [ ] **Step 6:** Commit "feat: CLI and rendered house example".
