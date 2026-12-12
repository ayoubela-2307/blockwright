# Changelog

## Unreleased

- Live 3D editor: `mcbuild live open <file>` shows a build in the browser; the user selects and edits blocks, Claude sees every change (`live status`) and pushes its own (`live.connect()`). Undo, redo, layer by layer view, block list, automatic backups. No dependency.
- With a client jar, the page draws Minecraft's own block models.
- Fixed: textures in grey with one transparent level (leaves overlay, grass sides) were read as opaque.
- Your own textures by default: `mcbuild pack <folder, zip or client jar>` once, and every render, lint and palette check uses them; `pack="bundled"` for the free pack.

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
