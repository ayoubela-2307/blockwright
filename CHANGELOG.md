# Changelog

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
