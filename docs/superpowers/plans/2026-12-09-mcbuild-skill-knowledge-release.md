# mcbuild — Plan 3 : savoir-faire, SKILL.md et publication — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the toolkit into an installable Agent Skill: written builder know-how (principles, 4 styles, 5 recipes, block states, API sheet, critique checklist), a `SKILL.md` that offers a direct mode and a subagent mode, automatic self-checks (lint + one-call finish), an English README with a gallery of 8 validated builds, and a packaged release.

**Architecture:** The repo root is the skill folder (`SKILL.md`, `scripts/`, `references/`, `textures/`). Knowledge lives in Markdown under `references/`, loaded on demand by `SKILL.md`. Every Python snippet in the Markdown is executed by the test suite, and every signature in the API sheet is checked against the code, so the docs cannot drift from the toolkit. Two small code additions close the loop: `lint.py` (automatic critique) and `workflow.finish()` (finalize → save 3 formats → render → lint, in one call).

**Tech Stack:** Python 3.8+ standard library only; `unittest`; Markdown.

**Spec:** `docs/superpowers/specs/2026-12-09-mcbuild-skill-design.md` (sections 4, 5, 5 bis, 6, « Critères de réussite », « Décisions prises après relecture »).

**Depends on (Plans 1–2, merged on `main`):** the whole `mcbuild` package — `Build`, `formats.save/save_all/load`, `connect.finalize`, `render.render/render_set`, `Material`, `shapes`, `families`, `roofs`, `elements`, `nature`, `compose`, CLI `python scripts/mcbuild render|convert|info`.

## Global Constraints

- English everywhere: SKILL.md, references, README, code, messages.
- Python 3.8+, standard library only; nothing new to install.
- v1 cut (from the spec): 4 styles — medieval, fantasy, japanese, modern; 5 recipes — house, tower, castle, bridge, giant tree.
- Render budget per pass: 2 opposite 3/4 views at low resolution (+ one cut if the interior matters), < 30 s for 50×40×50.
- Default Minecraft version: latest Java (`DEFAULT_VERSION = "26.4"`); never edit Mojang files into the repo.
- Code MIT; textures CC BY-SA 4.0 in `textures/default/` with attribution; README states both.
- `SKILL.md`: YAML frontmatter with `name` (lowercase, digits, hyphens, ≤ 64 chars) and `description` (≤ 1024 chars); body ≤ 500 lines; heavy content goes to `references/`.
- Working name `mcbuild` until the user picks the final name and GitHub account (Task 11). Nothing is pushed or published without the user's explicit OK.
- Tests: `python -m unittest discover -s tests` from the repo root; the whole suite stays green.

## Review Focus

1. **Docs that lie** — a snippet in a style or recipe that no longer runs, or an API sheet signature with the wrong argument order (the final review of Plan 2 flagged argument order as the top AI-user trap). (Task 4: `test_python_snippets_run`, `test_api_sheet_matches_code`)
2. **Lint false positives on good builds** — terrain sides, tree canopies and water must not be reported as "flat walls" or "floating"; the Plan 2 example scenes must come out clean. (Task 3: `test_examples_lint_clean`)
3. **Hanging and attached blocks reported as floating** — a hanging lantern under a beam, leaves attached to a trunk, a door: connected, not floating. (Task 3: `test_lint_floating_ignores_attached`)
4. **Big builds through `finish()`** — a build wider than 48 blocks still saves `.schem` and `.litematic`, skips `.nbt` with a clear note instead of failing, and picks a render scale that keeps images under ~1000 px. (Task 3: `test_finish_large_build`)
5. **The packaged skill missing a file or carrying junk** — the zip must contain SKILL.md, scripts, references, textures and licences, and nothing from tests, docs, examples, out or caches. (Task 9: `test_package_contents`)

---

## File structure

```
SKILL.md                         skill entry point (Task 8)
README.md, CHANGELOG.md          (Task 9)
references/
  api.md                         toolkit cheat sheet, exact signatures (Task 4)
  block-states.md                facing/axis/half/shape/... cheat sheet (Task 4)
  principles.md                  what makes builds look good (Task 5)
  critique-checklist.md          the grid applied to every render (Task 5)
  subagent-brief.md              brief template for subagent mode (Task 8)
  styles/medieval.md, fantasy.md, japanese.md, modern.md      (Task 6)
  recipes/house.md, tower.md, castle.md, bridge.md, giant-tree.md  (Task 7)
scripts/mcbuild/
  material.py                    faster noise, same output (Task 1)
  noise.py                       lattice cache (Task 1)
  elements.py                    + battlements, battlements_ring, spiral_stairs (Task 2)
  lint.py                        automatic critique (Task 3)
  workflow.py                    finish() (Task 3)
  __main__.py                    + `lint` subcommand (Task 3)
tools/package_skill.py           builds dist/mcbuild-skill.zip (Task 9)
docs/test-requests.md            the 8 validation requests (Task 10)
examples/gallery/*.py            one script per request (Task 10)
docs/gallery/*.png               renders shown in the README (Task 10)
tests/test_perf_material.py, test_elements_more.py, test_lint.py,
tests/test_workflow.py, test_docs.py, test_skill.py, test_package.py
```

---

### Task 1: Faster Material, identical output

The final review measured ~30 µs/block (125 000-block `fill` with a 2-block Material: 3.6 s on the dev machine). Recipes put Material everywhere, so this comes first.

**Files:**
- Modify: `scripts/mcbuild/noise.py`, `scripts/mcbuild/material.py`
- Test: `tests/test_perf_material.py`

**Interfaces:**
- Consumes: `noise.value_noise3(x, y, z, scale, seed=0)`, `noise.hash01(x, y, z, seed=0)`, `Material.__call__`.
- Produces: same public API, same outputs bit for bit.

- [ ] **Step 1: Write the failing tests**

```python
GOLDEN = [  # sha256 of "|".join(m(x, y, z) for x in range(-10, 10) for y in range(0, 20) for z in range(-10, 10))
    (dict(blocks=[("stone", 3), ("andesite", 1)], seed=4,
          gradient=(0, 10, ["mossy_cobblestone", "cobblestone"])),
     "406252364860c531fc6ed36c653bc3e0fddefc09d3c521d54b3a9ce95709a31e"),
    (dict(blocks=[("stone", 3), ("andesite", 1)], scale=1.5, seed=9),
     "70a12d942692e6f2fae31cefcbb4e9d571a43980d22b87a2e68a748888b99edc"),
]
def test_material_output_unchanged(self): ...      # both digests match
def test_single_block_material_skips_noise(self):  # Material(["stone"]) never calls value_noise3 (patch it to raise)
@unittest.skipUnless(os.environ.get("MCBUILD_PERF") == "1", "perf")
def test_material_fill_speed(self):                 # 50x50x50 fill with Material(["stone", "andesite"]) < 1.2 s
```

- [ ] **Step 2:** Run → `test_single_block_material_skips_noise` FAILS (digests already pass: they pin current output). With `MCBUILD_PERF=1` the speed test fails.
- [ ] **Step 3: Implement.** In `noise.py`, cache lattice-corner hashes per `(ix, iy, iz, seed)` in a bounded dict (clear when it exceeds 200 000 entries) and flatten the trilinear blend into local variables (no nested lists). In `Material.__call__`, return the only state directly when the table has one entry and there is no gradient; skip the gradient value when `t == 0`.
- [ ] **Step 4:** Full suite → PASS; `MCBUILD_PERF=1 python -m unittest tests.test_perf_material` → PASS. Record the measured time in the ledger.
- [ ] **Step 5:** Commit "perf: faster Material with identical output".

### Task 2: Battlements and spiral stairs

Castle and tower recipes (and validation request 1) need them; building them by hand in every script is where AI builds go wrong.

**Files:**
- Modify: `scripts/mcbuild/elements.py`
- Test: `tests/test_elements_more.py`

**Interfaces:**
- Consumes: `shapes._disc(cx, cz, r)`, `families.family`, `material.resolve`.
- Produces:
  - `battlements(b, x0, z0, x1, z1, y, spec, merlon=1, gap=1) -> int` — one-block-high merlons on the rectangle ring at height `y`, alternating `merlon` solid and `gap` empty cells along each side; the four corners are always solid.
  - `battlements_ring(b, cx, cz, y, r, spec, merlon=1, gap=1) -> int` — same on the outer ring of a disc (same inclusion rule as `shapes.cylinder`), alternating by angle.
  - `spiral_stairs(b, cx, cz, y0, y1, r, material, core=None, clockwise=True) -> int` — one stair step per layer from `y0` to `y1` on the ring of radius `r` around a centre column (`core` spec, default the family's `block`), each step `material` family stairs facing the direction of climb, with a top-half slab of the same family under the next step when the gap is 2+ cells; raises `ValueError` if `r < 1` or the material family has no stairs.

- [ ] **Step 1: Write the failing tests**

```python
def test_battlements_pattern_and_corners(self):     # 9x7 rectangle, merlon=1, gap=1: corners set, (1, y, z0) empty, (2, y, z0) set; only y
def test_battlements_wider_merlons(self):           # merlon=2, gap=1 on a 12-long side: pattern SS_SS_...
def test_battlements_ring(self):                    # r=5: every placed cell on the outer ring; between 40% and 60% of ring cells set
def test_spiral_stairs_walkable(self):              # r=2, y0=0, y1=11: one stair per layer; step k+1 within 1 block (Chebyshev, x/z) of step k; all stair ids end with "_stairs"; core column filled 0..11
def test_spiral_stairs_direction(self):             # clockwise=False mirrors the turn direction (angle of step 4 differs in sign)
def test_spiral_stairs_errors(self):                # r=0 -> ValueError; material="glass" -> ValueError naming glass
```

- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement (angle per step chosen so a full turn uses about `8 * r` steps; facing = the quantised tangent direction). **Step 4:** Full suite → PASS; render a 30-high r=2 spiral inside a hollow cylinder with `render(..., cut="y:15")` and look at it with Read: steps must form a continuous helix.
- [ ] **Step 5:** Commit "feat: battlements and spiral stairs".

### Task 3: Automatic critique (`lint`) and one-call `finish()`

**Files:**
- Create: `scripts/mcbuild/lint.py`, `scripts/mcbuild/workflow.py`
- Modify: `scripts/mcbuild/__main__.py` (add `lint <file>`), `scripts/mcbuild/__init__.py` (export `finish`, `lint`)
- Test: `tests/test_lint.py`, `tests/test_workflow.py`

**Interfaces:**
- Consumes: `Build`, `connect.finalize`, `formats.save`, `render.render`, `render.models.model_for`, `textures/fallback_colors.json`.
- Produces:
  - `Issue(kind: str, message: str, where: tuple)` (a `NamedTuple`); kinds: `"flat_wall"`, `"flat_roof"`, `"floating"`, `"unknown_block"`.
  - `lint(build) -> list[Issue]`, sorted by kind then position. Rules:
    - `flat_wall`: a connected region (4-neighbour, in one vertical plane x=const or z=const) of ≥ 30 identical exposed cells (air on the outward side) of a non-natural block. Natural blocks are never reported: any id containing `dirt`, `grass`, `sand`, `gravel`, `water`, `lava`, `leaves`, `_log`, `moss`, `snow`, `ice` or `clay`, plus exactly `minecraft:stone`, `minecraft:deepslate`, `minecraft:tuff`, `minecraft:andesite`, `minecraft:diorite`, `minecraft:granite` (terrain fill). Everything else, terracotta included, can be reported.
    - `flat_roof`: a connected horizontal region of ≥ 49 identical non-natural cells with air above, at least 3 blocks above the build's lowest y.
    - `floating`: a 6-connected component of non-air blocks that does not reach the build's lowest layer; message gives its size and a position.
    - `unknown_block`: a `minecraft:` id that neither the bundled pack (`model_for` not None) nor `fallback_colors.json` knows — almost always a typo.
  - `finish(build, base, views=("sw", "ne"), scale=None, version=None, cut=None, pack=None) -> dict` in `workflow.py`: `finalize`, save `.schem` and `.litematic`, save `.nbt` only if every side ≤ 48 (else note it), render each view (scale `None` → `max(2, min(16, 900 // (w + l + h)))`), run `lint`; returns `{"files": [...], "images": [...], "issues": [...], "notes": [...], "size": (w, h, l), "blocks": n}` and prints a 5–15 line human summary.
  - CLI: `python scripts/mcbuild lint out/house.schem` prints one line per issue and exits 0 (issues are advice, not errors); exit 2 on unreadable files.

- [ ] **Step 1: Write the failing tests**

```python
def test_lint_flat_wall(self):          # 9x5x9 hollow box of "stone_bricks" -> at least one flat_wall; same box in a 3-block Material -> no flat_wall
def test_lint_flat_roof(self):          # 10x10 slab of "oak_planks" on 4-high posts -> flat_roof
def test_lint_floating(self):           # ground slab + a block at y=10 -> one floating issue of size 1
def test_lint_floating_ignores_attached(self):  # lantern[hanging=true] under a beam, a tree from nature.tree, a door: no floating
def test_lint_unknown_block(self):      # "minecraft:stone_brikcs" -> unknown_block naming it; "mymod:thing" -> no issue
def test_examples_lint_clean(self):     # make_cottage/make_tower/make_grove (examples/): no flat_wall, floating or unknown_block
def test_finish_outputs(self):          # small house -> 3 files exist, 2 PNGs, dict keys as above, issues is a list
def test_finish_large_build(self):      # 60x5x5 build -> .schem and .litematic exist, no .nbt, a note mentions 48; PNG width <= 1100
def test_cli_lint(self):                # subprocess on a saved .schem with a typo block -> stdout contains "unknown_block", exit 0
```

- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Full suite → PASS; run `finish()` on the three examples and paste the summaries in the ledger.
- [ ] **Step 5:** Commit "feat: lint and finish workflow".

### Task 4: API sheet, block-state sheet and the docs test harness

**Files:**
- Create: `references/api.md`, `references/block-states.md`, `tests/test_docs.py`

**Interfaces:**
- Consumes: every public toolkit function (Plans 1–2 and Tasks 2–3).
- Produces: the doc conventions every later task follows:
  - A fenced ```` ```python ```` block in any `.md` under the repo root's `SKILL.md` or `references/` is executed by the tests unless its first line is `# no-run`. Snippets start with `from mcbuild import ...`, must not write files outside the current directory, and run in a temp working directory with `scripts/` on `sys.path`.
  - In `api.md`, every signature line has the form `` `module.function(param, param=default, ...)` `` — one per line, starting with the backtick.

- [ ] **Step 1: Write the failing tests** in `tests/test_docs.py` (they collect the files at run time, so later tasks are covered automatically):

```python
def test_python_snippets_run(self):     # every python block in SKILL.md + references/**/*.md runs without error (subTest per file:line)
def test_api_sheet_matches_code(self):  # every `module.func(...)` line in api.md: function exists, parameter names and order equal inspect.signature
def test_api_sheet_covers_toolkit(self):# every public function of shapes, roofs, elements, nature, compose, families.family, workflow.finish, lint.lint appears in api.md
def test_relative_links_resolve(self):  # every [text](relative/path) in SKILL.md, README.md, references/** points to an existing file
def test_block_state_examples_valid(self):  # every `minecraft:...[...]` in block-states.md: normalize() accepts it and model_for() is not None
```

- [ ] **Step 2:** Run → FAIL (files missing).
- [ ] **Step 3: Write `references/api.md`**: grouped by module, one signature line each plus one line of meaning; a top section "Conventions" (coordinates +x east / +z south / +y up; block specs; inclusive ranges; `facing` on walls = outside; roofs never go below `y`; everything overwrites except leaves; deterministic seeds) and a section **"Argument order traps"** listing the five easiest to confuse: `cylinder(cx, cz, y0, y1, r)`, `cone(cx, cz, y0, height, r)`, `ellipsoid/sphere(cx, cy, cz, ...)`, `column(x, y, z, height)`, `chimney(x, z, y0, y1)` — with the advice to pass keyword arguments.
- [ ] **Step 4: Write `references/block-states.md`**: per property (`facing`, `axis`, `half`, `type`, `shape`, `hinge`, `open`, `waterlogged`, `persistent`, `hanging`, `lit`), what it means visually, which blocks use it, and one valid example state; plus "What `finalize` fixes for you" (stair shapes, panes/fences/walls/bars connections, door and tall-plant halves) and "What it does not" (stair facing/half, log axis, trapdoor facing).
- [ ] **Step 5:** Full suite → PASS. Commit "docs: API sheet, block-state sheet, docs tests".

### Task 5: Principles and the critique checklist

**Files:**
- Create: `references/principles.md`, `references/critique-checklist.md`
- Test: covered by `tests/test_docs.py`; add `test_checklist_matches_lint` to it.

**Interfaces:**
- Consumes: `lint` kinds (Task 3), the spec's anti-goals.
- Produces: the checklist items Task 8 tells Claude to apply after every render.

- [ ] **Step 1: Failing test** `test_checklist_matches_lint`: every lint kind (`flat_wall`, `flat_roof`, `floating`, `unknown_block`) appears in `critique-checklist.md`, and the checklist has between 8 and 15 numbered items.
- [ ] **Step 2: Write `principles.md`** — one section each, each with a short "do / don't" and a runnable snippet showing the toolkit call that applies it: depth and setbacks (frames proud of walls, recessed windows, trims), texture gradients (`Material` with `gradient`), proportions (storey height 4–5, roof pitch 45°, windows ≈ 1/3 of a bay), silhouette and roofs (overhang 1, no flat roofs except in modern style, chimneys and dormers break the ridge), detail at scale (small builds: slabs/stairs/trapdoors; large builds: whole-block detail), contrast (2–3 main materials + 1 accent), integration with terrain (foundations sunk 2–3 blocks, paths, plants at the foot).
- [ ] **Step 3: Write `critique-checklist.md`** — 8–15 numbered questions answered by looking at the two views (e.g. "Is any wall a single flat material? → lint `flat_wall`", "Are stairs on roofs facing outward and down?", "Does the build sit on the ground?", "Do windows have depth?", "Is the silhouette interesting from both views?", "Do proportions match the style file?"), and a closing rule: fix every "no", re-render, and do at least one correction pass before delivery.
- [ ] **Step 4:** Full suite → PASS. Commit "docs: principles and critique checklist".

### Task 6: Four styles

**Files:**
- Create: `references/styles/medieval.md`, `fantasy.md`, `japanese.md`, `modern.md`
- Modify: `tests/test_docs.py` (add `test_styles_complete`)

**Interfaces:**
- Consumes: `Material`, `family`, `roofs`, `elements`.
- Produces: per style, a `palette()` snippet the recipes reuse by copying.

- [ ] **Step 1: Failing test** `test_styles_complete`: each style file has the sections `## Palette`, `## Shapes and roofs`, `## Proportions`, `## Signature details`, `## Avoid`, and a python block defining `def palette():` returning a dict with keys `"wall"`, `"frame"`, `"roof"`, `"foundation"`, `"accent"` whose values `resolve()` accepts.
- [ ] **Step 2:** Run → FAIL. **Step 3: Write the four files.** Palettes and signature details:
  - medieval — cobblestone/stone foundation with mossy gradient, plaster (white/calcite-like planks or stripped birch) with dark-oak frame, spruce or deepslate-tile gable roofs, steep pitch, overhanging upper storey.
  - fantasy — exaggerated silhouettes, cone roofs with `rise=2–3`, curved walls (`ellipsoid`, `bezier` buttresses), mixed purples/blues (purpur, prismarine, amethyst accents), oversized chimneys and crooked towers.
  - japanese — raised wooden platforms, dark-oak/stripped spruce posts, white walls in panels, deepslate-tile or dark-prismarine roofs with upturned eaves made from stairs one layer above the ends, engawa veranda, stone lanterns.
  - modern — flat roofs allowed (lint `flat_roof` is expected here: say so), white concrete/quartz/smooth stone, large glass panes, cantilevers, black accents, minimal ornament, pools.
- [ ] **Step 4:** Full suite → PASS. Commit "docs: four styles".

### Task 7: Five recipes

**Files:**
- Create: `references/recipes/house.md`, `tower.md`, `castle.md`, `bridge.md`, `giant-tree.md`
- Modify: `tests/test_docs.py` (add `test_recipes_build`)

**Interfaces:**
- Consumes: Tasks 2, 3, 6 and the whole toolkit.
- Produces: one complete, parameterised builder function per recipe that Claude adapts per request.

- [ ] **Step 1: Failing test** `test_recipes_build`: each recipe has `## Steps`, `## Variations`, `## Common mistakes`, and one python block defining `def build(...) -> Build` with defaults; the test calls `build()` with defaults, then `finalize`, and asserts ≥ 10 distinct block ids and no `floating` or `unknown_block` from `lint`.
- [ ] **Step 2:** Run → FAIL. **Step 3: Write the recipes**, each as numbered steps (footprint → foundation → walls → openings → roof → details → surroundings) with a full `build()`:
  - house — `build(width=11, depth=9, storeys=1, style="medieval")`, frame-proud walls, gable roof, chimney, path, garden.
  - tower — `build(radius=4, height=18, style="medieval", stairs=True)`, round, plinth, corbelled band, `spiral_stairs` inside, `cone_roof`, slits.
  - castle — `build(size=31, style="medieval")`, curtain walls with `battlements`, 4 corner round towers with `battlements_ring` or cone roofs, gatehouse with `arch`, keep in the centre, on a raised `terrain` hill.
  - bridge — `build(span=24, width=5, height=6)`, `arch` piers, deck of slabs with walls/fences, lanterns via `compose.place_along`, water under it.
  - giant tree — `build(height=40, kind="oak", seed=0)`: multi-trunk base with roots (`bezier` with radius), branch tiers, large leaf blobs, built from `shapes` + `nature` primitives (not just `tree(size="huge")`).
- [ ] **Step 4:** Full suite → PASS (whole docs test < 60 s). Render each recipe once with `finish()` and look at both views with Read; fix what the checklist catches; note fixes in the ledger.
- [ ] **Step 5:** Commit "docs: five recipes".

### Task 8: SKILL.md with the two modes

**Files:**
- Create: `SKILL.md`, `references/subagent-brief.md`, `tests/test_skill.py`

**Interfaces:**
- Consumes: every reference file, `finish`, `lint`, the CLI.
- Produces: the skill entry point.

- [ ] **Step 1: Failing tests** in `tests/test_skill.py`:

```python
def test_frontmatter(self):         # starts with '---'; name matches ^[a-z0-9-]{1,64}$; description <= 1024 chars, mentions Minecraft, .schem, .litematic and .nbt
def test_body_size(self):           # body <= 500 lines
def test_both_modes(self):          # headings "## Direct mode" and "## Subagent mode"; text says Claude offers both, recommends one, and the user chooses
def test_every_reference_linked(self):  # every file under references/ is linked from SKILL.md (directly or via styles/ and recipes/ index lines)
def test_brief_placeholders(self):  # subagent-brief.md contains {zone}, {origin}, {size}, {style}, {palette}, {part} and the instruction to return a make_part() -> Build
```

- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3: Write `SKILL.md`** (English, ≤ 500 lines). Required content, in order:
  1. Frontmatter: `name: mcbuild`, description saying it builds Minecraft Java structures from precise or vague requests and exports `.schem`, `.litematic` and `.nbt`, with rendered previews.
  2. **Setup**: Python 3.8+ only; how to call the toolkit (`sys.path.insert(0, "<skill dir>/scripts")`); where outputs go (`out/` in the user's working directory).
  3. **Start of every request**: restate the request in one line; if vague, pick style, scale and palette and announce them in one line; if precise, follow measurements to the letter; then **offer both modes**, recommend one (direct for a single structure, subagent mode for builds with several distinct parts such as a village or a castle with grounds) and let the user choose. Outside Claude Code (no subagents), say so and use direct mode.
  4. **## Direct mode**: read the style file and the closest recipe → write `build_<name>.py` with the toolkit → `finish()` → look at both PNGs with the checklist and the lint issues → fix → at least one correction pass → deliver.
  5. **## Subagent mode**: split into parts with non-overlapping zones (origin, size) on a site plan; one subagent per part using `references/subagent-brief.md` filled in; one for terrain and paths; paste parts with `Build.paste`; `finish()`; an **independent critic subagent** applies the checklist to the renders and reports; fix; deliver.
  6. **Delivery**: show the final renders; list the three files; import instructions (WorldEdit `//schem load`, Litematica, structure block for `.nbt` ≤ 48); version note (`--version` on `convert` for older worlds); offer a cut view for interiors.
  7. **Using your own texture pack**: `pack=` / `--pack` with a folder, zip or jar.
  8. **Reference index**: one line per file in `references/` saying when to read it.
- [ ] **Step 4: Write `references/subagent-brief.md`**: a fill-in template (zone, origin, size, style, palette snippet, part description, rules: stay inside the zone, origin at the zone's min corner, return `make_part() -> Build`, run `finish()` on the part alone and check it before returning).
- [ ] **Step 5:** Full suite → PASS. Commit "feat: SKILL.md with direct and subagent modes".

### Task 9: README, changelog and the packaged skill

**Files:**
- Create: `README.md`, `CHANGELOG.md`, `tools/package_skill.py`, `tests/test_package.py`
- Modify: `.gitignore` (add `dist/`)

**Interfaces:**
- Consumes: the repo layout.
- Produces: `python tools/package_skill.py` → `dist/mcbuild-skill.zip` (top folder `mcbuild/` inside the zip) and prints its size.

- [ ] **Step 1: Failing test** `test_package_contents`: run the tool into a temp dir; the zip contains `mcbuild/SKILL.md`, `mcbuild/LICENSE`, `mcbuild/scripts/mcbuild/__init__.py`, `mcbuild/references/api.md`, `mcbuild/textures/default/LICENSE.md`, `mcbuild/textures/fallback_colors.json`; it contains nothing under `tests/`, `docs/`, `examples/`, `out/`, `dist/`, `tools/`, `.superpowers/`, no `__pycache__` or `.pyc`; total size ≤ 5 MB.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement the tool (stdlib `zipfile`, deterministic order, fixed timestamps).
- [ ] **Step 4: Write `README.md`** (English): one-paragraph pitch; gallery placeholder section filled by Task 10; install for Claude Code (`git clone <repo> ~/.claude/skills/mcbuild`), for claude.ai (upload `dist/mcbuild-skill.zip` in Settings → Capabilities → Skills); usage examples (a precise and a vague request; choosing a mode); importing files in game; own texture pack; CLI (`render`, `convert`, `info`, `lint`); Python API pointer to `references/api.md`; licences (MIT code, CC BY-SA 4.0 Pixel Perfection Fidelity textures with attribution, no Mojang files); contributing (run the tests). `CHANGELOG.md`: `0.1.0` with the v1 scope.
- [ ] **Step 5:** Full suite → PASS. Commit "docs: README, changelog, skill packaging".

### Task 10: The 8 validation requests and the gallery (needs the user)

**Files:**
- Create: `docs/test-requests.md`, `examples/gallery/<slug>.py` (8), `docs/gallery/<slug>_sw.png` and `_ne.png`
- Modify: `README.md` (gallery section), `tests/test_examples_render.py` (also load the gallery scripts, at scale 2)

**Interfaces:**
- Consumes: `SKILL.md` followed literally, as a user would trigger it.

The 8 requests (4 precise, 4 vague), written to `docs/test-requests.md`:

1. *precise* — "A 30-block-tall round deepslate tower with a spiral staircase inside and a conical roof."
2. *precise* — "A 15×11 two-storey medieval house: cobblestone base, oak frame, gable roof, 6 windows."
3. *precise* — "A stone arch bridge spanning 24 blocks over a river, 5 wide, lanterns every 6 blocks."
4. *precise* — "A three-tier Japanese pagoda, 9×9 at the base, dark-oak posts, deepslate-tile roofs with upturned eaves."
5. *vague* — "A small fishermen's village."  (run in **subagent mode**)
6. *vague* — "A giant tree."
7. *vague* — "A castle on a hill."  (run in **subagent mode**)
8. *vague* — "A cozy modern house."

- [ ] **Step 1:** For each request, follow `SKILL.md` exactly (mode as marked, direct otherwise), save the script as `examples/gallery/<slug>.py` exposing `make_<slug>()`, run `finish()` into `out/gallery/`, apply the checklist, do ≥ 1 correction pass. Record per request in the ledger: mode, passes, what was fixed, lint issues left and why.
- [ ] **Step 2:** Copy the final `_sw`/`_ne` renders (scale chosen by `finish()`) to `docs/gallery/`; total ≤ 4 MB.
- [ ] **Step 3:** Extend `test_examples_render.py` to cover the 8 gallery scripts. Full suite → PASS.
- [ ] **Step 4: Show the 8 renders to the user and ask for their verdict on each** (spec success criterion: the user judges them beautiful, no "box" look, no wrong orientation). Rework the ones they reject, then repeat this step. Do not continue until the user approves.
- [ ] **Step 5:** Fill the README gallery (image + request text for each). Commit "docs: validation gallery".

### Task 11: Publication (needs the user)

**Files:**
- Modify (only if the user picks another name): `SKILL.md` `name`, `README.md`, `tools/package_skill.py` zip name, `LICENSE` copyright holder.

- [ ] **Step 1: Ask the user** for the project name, the GitHub account or organisation, the licence holder name for `LICENSE` (currently "mcbuild contributors"), and whether the repo is public now. Wait for answers.
- [ ] **Step 2:** Apply the name (search and replace `mcbuild` in user-facing text only — the Python package can stay `mcbuild`); full suite → PASS; rebuild the zip.
- [ ] **Step 3: Get the user's explicit OK to publish**, naming the account and repo. Then create the repo with `gh repo create <account>/<name> --public --source . --push`, tag `v0.1.0`, and create a GitHub release with `dist/<name>-skill.zip` attached. Exclude `.superpowers/` and `out/` (already in `.gitignore`); check `git ls-files` for anything private before pushing.
- [ ] **Step 4:** Report the repo and release URLs to the user.
