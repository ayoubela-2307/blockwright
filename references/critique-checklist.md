# Critique checklist

Apply this to **every** render before showing anything to the user. Look at both views
(`_sw.png` and `_ne.png`) and read the `lint` issues printed by `finish()`. Answer each
question honestly; every "no" is a fix.

1. **Is any wall a single flat material?** (lint `flat_wall`) → use a `Material` with variants and a gradient, or add a frame, trims or recesses. Conversely, does any wall or slope look like random confetti or camouflage? → `paint.weather` with an ordered palette, `paint.jumps` to check it.
2. **Does every facade have at least two depths?** → frame proud of the wall, recessed windows with sills, a trim under the roof.
3. **Is the roof pitched, with an overhang, and are its stairs facing up the slope?** (lint `flat_roof` outside the modern style; a walkway behind battlements is fine) → use `roofs.pitched` with a `trim`, and the slope of the style; check that no stair looks upside down or sideways at the ridge and the corners.
4. **Is the roof big enough?** → roof height about ½ to 1× the wall height.
5. **Does the silhouette have more than one volume or height?** → add an annex, a chimney (out of the roof, never from the ground), a dormer, a tower; break long ridges. One clear highest point; towers of different heights; slender spires, no onion roofs.
6. **Do proportions match the style file?** → storey 4–5 blocks, windows about a third of a bay, towers 3–5× as tall as wide.
7. **Does the build sit on the ground, with nothing floating?** (lint `floating`) → connect or remove floating parts; sink the foundation; fill gaps under walls on uneven terrain.
8. **Are all block ids real?** (lint `unknown_block`) → use `family(...)` instead of typed ids.
9. **Do doors, windows and paths make sense?** → a door at ground level reachable by a path, windows on every side that has rooms, nothing blocked. Look into every storey (`render.floors`): is each room furnished, reachable by stairs and without a dark corner (lint `dark`: `light.brighten(b)`)? Does anything drop in the game (lint `would_drop`: `physics.mend(b)`, [survival.md](survival.md))?
10. **Is the palette 2–3 materials + 1 accent, with light/dark contrast, even in the small render?** → frame darker or lighter than infill, roof darker than walls.
11. **Is the terrain alive?** → trees of different kinds, sizes and seeds that frame (not hide) the facade, with roots and sky between their tufts; a curved worn trail (`nature.trail`) to the door; planting in drifts (`nature.undergrowth`); bare rock only where it is steep; three or four `props` where they are used ([nature.md](nature.md)).
12. **Is there detail where the eye goes?** → entrance, corners, roof edges, window frames; scale of detail fits the size of the build.
13. **Are logs only in the frame, is every frame closed, and does every part get the same care?** (lint `log_infill`) → panels in planks or a `Material`; posts from bottom beam to top beam, corners in the same log, same grid on every storey (`elements.timber_frame`); towers, annexes and gable ends get frame, windows and texture, no blank panel bigger than about 4×4; stone only where the style or the user wants it.
14. **Can you walk through every door, seen up close?** (lint `door_step`, `door_blocked`, `door_gap`, `bad_steps`) → render `views=("south", "north", "east", "west")` at scale 12+; a stair in front of a raised floor (`step=`), a frame around the door (`frame=`), 2 blocks of headroom under porch eaves.
15. **Does it match the request?** → precise requests: check every number (size, height, count, materials); vague requests: the style and scale announced at the start.

Then: **fix every "no", call `finish()` again and look again.** Do at least one correction pass
before delivery, even if the first render looks fine: there is always something to improve.
In subagent mode the critic subagent applies this list to the final renders and reports
each failing item with what to change.
