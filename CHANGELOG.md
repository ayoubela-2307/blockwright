# Changelog

## 0.8.5 (2026-12-15)

- **Shared recipes:** when a user liked a build that no recipe covered, Claude offers to share it. `mcbuild share` turns the script into
  a recipe (steps, code, variations, mistakes, a picture) without names, folders or e-mail addresses, builds it to be sure, and gives a
  GitHub link where the user drops the files and accepts the licence. Recipes that pass review join `references/recipes/community/`;
  `mcbuild new community/<name>` starts from one.
- **No code that could harm:** `mcbuild check-recipe` (for the maintainer) and `recipes.check` refuse code that reaches files, the
  network or other programs, and build recipes in a separate Python with a time limit; `new` refuses such a recipe. Claude must read
  any Python it did not write and check it before running it.

## 0.8.4 (2026-12-15)

- **Bug reports:** when Claude meets a bug of the skill itself, it offers a report. `mcbuild report` (or `report.report`) writes it
  without names, home folders or e-mail addresses, saves it in `reports/` of the shared folder, and gives two links filled in with it:
  [a form](https://tally.so/r/aOBRx2) that needs no account, and a GitHub issue. Nothing is sent until the user reads it and presses Submit.

## 0.8.3 (2026-12-15)

- **Played in the game:** the gallery was walked through in Minecraft, and what a player found is now fixed for every build:
  - A pane beside a door leaves a gap (the pane stands in the middle of its block, the door on the edge). A window that touches a door is now
    all in glass blocks: `elements.door` does it, `elements.flush_doors` for windows added later, lint `door_gap` finds the rest.
  - Outdoor stairs could not be climbed: their landings were one block too high, and steps that followed a curve turned at every block.
    `elements.flight` and `lay_flight` make straight flights with flat landings; lint `bad_steps` (a bug) and `zigzag_steps` (advice).
  - Waterfalls: `nature.cascade`, a stream that falls from ledge to ledge in its gully, between rock banks, instead of a sheet of water out of a wall.
  - A turf roof in full blocks looked like a terrain bug: the Viking byre has a wooden roof, and the Nordic style says why.
  - Taverns and storerooms got a barrel the game could not read (`facing={in}`); the lint now finds any broken block state.
- **Always a `.litematic`:** the skill hands over the Litematica file with every build and edit; other formats only in addition.
- Gallery: the wizard's cliff, the alpine chalet, the longhouse and the modern house are rebuilt, with new pictures.

## 0.8.2 (2026-12-13)

- **License:** Apache 2.0 with the Commons Clause instead of MIT: whoever shares the code or a version of it keeps the credit (`NOTICE`), and nobody may sell it. What you build with the skill is yours.

## 0.8.1 (2026-12-13)

- **The whole gallery is new:** the same seventeen requests, each given to a Claude that had never seen the project, with only the skill and without the example of its own request.
- What they stumbled on:
  - lint `blind_window`: glass in front of a wall nobody cut; `unreachable` now starts from the edge of the plot, so a gate or a bridge that leads nowhere is found; a deck on the ground is no longer called a flat roof.
  - `interiors.furnish(..., "bathroom")`; `plans.storey(..., step={"south": 5})` for the posts of one side.
  - `study` leaves garden trees out; nothing grows at the foot of steps any more; big builds get bigger pictures.
  - `info` and the 3D editor forgot that a file written for a recent game uses recent names (`iron_chain`) when they gave its minimum version.
  - About a hundred small blocks (flowers, copper lanterns, sugar cane, leaf litter...) were taken for full ones and stopped the light; the list now follows the game's own models.
  - Roofs: no daylight under a `low`, `swept` or `gambrel` roof, nor where one wing's eaves pass in front of another's gable.
  - `light.brighten` leaves no dark corner where a lamp does not fit: glow lichen on the floor.
  - Plants and overgrowth stay out of caves, rooms and water; a bench on a slope has legs; the cut side of the ground is no flat wall.
  - A plain list of blocks works wherever a palette does; lily pads, leaf litter and potted bamboo are drawn properly.
  - Styles and recipes: plain plaster between timbers, pagodas, longhouses, desert terraces, chalets, Japanese houses, total height of a tower, what `span` counts.
  - `from mcbuild import lint` then `lint.lint(b)` or `lint.BUGS` works.

## 0.8.0 (2026-12-13)

**Blockwright is now Gablecraft**: some thirty projects shared the old name. The old variables (`BLOCKWRIGHT_*`) and folder (`~/Blockwright`) still work.

- **Light against monsters:** `light.brighten(b)` lights every dark indoor corner with the game's light rules; lint `dark`; `mcbuild light` for a file you have.
- **What the game breaks:** `would_drop`, `would_flow`, `would_melt`, and `physics.mend(b)` to repair it: hanging lanterns, falling sand, flowers on stone, water that spreads...
- **Only the blocks you have:** `stock` counts what a build costs and makes it again with your own list, walls first; `mcbuild materials`.
- **After a picture:** `likeness.compare` measures how close the outline is to a photo or a drawing, and says where it differs; `mcbuild compare`.
- **Notes on places** in the 3D editor: "to change" with your words, "I like it"; Claude does them and answers on each.
- `study.contrast`: the roof must stand out from the walls.
- The lint tells bugs (`fix`) from advice (`consider`). New guide `references/survival.md`.
- Fixed in the examples and recipes: a castle without light or furniture, dry pits under the bridge, lanterns and signs that held on nothing.

## 0.7.0 (2026-12-13)

Five Claudes who only had the skill built a tavern (twice), a farm, a wizard's tower and a Paris street corner. What they stumbled on is fixed; what they did best is now in the skill.

- **Free plans:** `plans` builds L, T and U houses with jetties and roofs that meet in valleys; new recipe "house with wings" for inns and manors.
- **Worked examples** in the package: a windmill farm, a wizard's tower on a cliff, a Parisian corner building, a coaching inn.
- **New checks:** doors nobody can walk to (`unreachable`), lanterns and paths the game would drop (`would_drop`).
- `render.floors` looks into each storey; `finish(area=...)` adds a close-up; `cut="y=12"` uses the coordinates of the build.
- `mcbuild doc` prints the help of a function, `mcbuild new` starts a script from a recipe.
- Spiral stairs arrive in front of a door and have landings; taverns get a real bar; `"gambrel"` barn roofs.
- **Calmer walls:** mixes come in patches, and the pale palettes no longer use diorite, far too busy in the official textures. `nature.path` is a worn trail.
- Fixed: dormers over explicit air; lanterns, chains and torches invisible in renders; vines inside closed buildings; the minimum version of renamed blocks (`iron_chain`: 1.21.9); `BLOCKWRIGHT_GAME=none` still copied into the game; `live wait` took a sleeping computer for a closed session.

## 0.6.0 (2026-12-12)

Talk to Claude without leaving the 3D page.

- **Chat beside the build:** a panel shows the conversation of the Claude Code session, and what you write there reaches Claude at once (`live wait`), with the blocks selected at that moment. Hide it with its button; T writes, Escape goes back to the build.
- **Claude selects for you:** `s.select(cells, "why")` lights up blocks with a reason, and Claude is told what you add or remove.
- **Adjust any selection:** arrows on its six sides, "Only" and "−" for each kind of block, previous selection (P).
- The page loads its new version by itself after an update of the skill.

## 0.5.0 (2026-12-12)

Nature and small details, learnt from about 190 hand-made trees, Mojang's features and builders' tutorials.

- **Trees grow:** uneven roots, trunks that lean and taper, boughs that fork, small tufts with sky between them, bark on every side. Sixteen kinds (new: pine, willow, palm, cypress, azalea, poplar, dead), four sizes or any height up to 60 and more, other leaves with `leaves=`. They never grow into a build.
- `nature.woods`: mixed ages, groves, clearings, and the right floor (podzol, leaf litter, petals, fallen trunks).
- `nature.trail`, `boulders`, `fallen_log`, `stump`, `overgrow`; ponds with reeds, lily pads and natural banks; two-tone bushes; rocks with broken faces.
- `props`: wells, lamp posts, benches, carts, woodpiles, crates, garden and flower beds, fences that follow the ground, campfires, scarecrows.
- **Chimneys come out of the roof** instead of climbing the wall from the ground: `elements.chimney(b, x, z)` finds the roof and the ridge by itself; house recipe and examples corrected.
- Guide `references/nature.md`, giant tree recipe rewritten, new gallery build: a cottage in the woods.

## 0.4.1 (2026-12-12)

- Every release from 1.20.1 to 26.4 is accepted as a version (1.21, 1.21.7, 1.21.9, 26.1.1... were refused).
- Heads, copper chests and golem statues, wall and hanging signs, candle cakes, wall corals and cocoa are drawn with their shape instead of as plain cubes.
- After a crash, `live status` says how to start again, and `live open` says where the unsaved work is.

## 0.4.0 (2026-12-12)

See a build in 3D and edit it together with Claude; the skill knows the user's game.

- **Live 3D editor:** `mcbuild live open <file>` shows a build in the browser, with the user's textures and, with a client jar, Minecraft's own block models. Fly (WASD, ZQSD or arrows), hide layers, select (right click extends the current selection), place, break, replace, rotate, pick, undo, redo, save. Claude sees the selection and every change (`live status`) and pushes its own (`live.connect()`). Nothing to install, nothing leaves the computer, originals are never overwritten, unsaved work is backed up.
- **Settings remembered between conversations:** `mcbuild setup` finds the user's Minecraft (official launcher, Prism, MultiMC, Modrinth, CurseForge) and keeps their textures, formats, version and the game folder where finished schematics are copied. Only our own earlier copies are ever replaced.
- **Studying real builds:** `render.sheet` (several builds in one picture), `study.section` (a slice as text), and the guide `references/studying-builds.md`.
- **All blocks up to 26.4, with their version:** 44 new families (calcite, snow bricks, packed ice bricks, cinnabar, sulfur, wool and concrete stairs and slabs...), `nature.icicles`, a frozen style, plausible colours in the bundled pack. `versions.needs` gives the minimum version of a build and why: shown by `finish`, `info`, `live status` and the 3D page, with a warning when the user's game is older. `tools/update_blocks.py` refreshes the list.
- With an older client jar or a partial pack, missing textures and models come from the newest Minecraft found on the computer.
- New guides: `live-editor.md`, `user-setup.md`, `studying-builds.md`, `new-blocks.md`. Everything in the repository is now in English.
- Fixed: packed ice was drawn see-through; `lint` knows every block of the game whatever the pack.
- Fixed: textures in grey with one transparent level (leaves overlay, grass sides) were read as opaque.

## 0.3.0 (2026-12-12)

Techniques learnt from studying professional builds, building guides and about 400 real schematics.

- `paint.weather`: ordered light-to-dark gradients driven by the foot of walls, openings and corners, one shade at a time; `paint.order`, `paint.shade`, `paint.jumps` to choose a palette.
- `roofs.spire`: slender tower roofs with flared eaves, round or square.
- `elements.machicolation` and `machicolation_ring`: corbelled tower heads.
- `nature.crag`, `nature.rock_slopes`, `nature.undergrowth`: rocky hills, rock only where it is steep, planting in drifts.
- Principles section 12, checklist, castle and tower recipes updated; the gallery castle is rebuilt.
- One shared folder for every build (`~/Blockwright`, or `BLOCKWRIGHT_DIR`): schematics at the top, scripts in `scripts/`, renders in `previews/`; `finish(..., formats=)` saves only the wanted formats; the schematic is the deliverable, not the script.
- `study`: measure any schematic (relief, detail, glass, materials, interior), also on the command line; principles section 13 gives the ranges found in about 400 real buildings.
- `interiors.furnish` (eight kinds of room, always walkable) and `interiors.staircase`.
- `roofs.pitched` (low, classic, steep, swept; trims, shades, timbered gables), `roofs.irimoya`, `roofs.dormer`; `elements.flower_box`; stripped logs in `timber_frame` and `door`.
- Styles: alpine, nordic, desert, each with a gallery build; a Japanese house; the house recipe has stairs, furnished rooms, timbered gables and a trimmed roof.
- Fixed: structure `.nbt` files for 26.3 and later use the new palette keys (`id`, `properties`), and those files can be read.
- Fixed: plaster mixes no longer turn pink and white in the vanilla textures; large spruces end in a point; water, bamboo and furniture render properly.
- Fixed: the tips of large spruces could float.

## 0.2.0 (2026-12-10)

- `elements.timber_frame`: closed timber frames (posts over the full height, beams top and bottom, infill in the panels).
- `elements.door(..., step=, frame=)`: a stair in front of raised floors, log posts and a lintel around the door.
- lint: `log_infill` (wall panels of horizontal bark logs), `door_step`, `door_blocked`.
- Knowledge from an in-game review: logs only as frame, closed frames, the asked material everywhere, the same care on towers and gables, steps and headroom at doors, editing a user's world, checking elevations up close.
- Poplar wood family; lint knows the blocks of the user's pack or client jar; magma block renders.
- Fishing village: the net cottage's floor no longer blocks its door.

## 0.1.0 (2026-12-10)

First version.

- **Formats:** write Sponge `.schem` (v2), Litematica `.litematic` (v6) and vanilla structure
  `.nbt`; read `.schem` v2/v3, `.litematic` and `.nbt`; convert between them. Data versions from
  1.20.1 to the latest Java release (26.4).
- **Rendering:** isometric and side PNG previews, cut views, the bundled Pixel Perfection Fidelity
  textures or any user resource pack (folder, zip or client jar).
- **Toolkit:** shapes, block families, textured materials, roofs, architectural elements
  (windows, doors, beams, chimneys, battlements, spiral stairs…), nature (trees, canopies,
  rocks, terrain, paths, ponds), composition, automatic connections (stairs, fences, panes,
  doors), `lint` critique and `finish()`.
- **Knowledge:** building principles, critique checklist, API and block-state cheat sheets,
  four styles, five tested recipes, a subagent brief template.
- **Skill:** `SKILL.md` with direct and subagent modes; `tools/package_skill.py` builds the zip.
