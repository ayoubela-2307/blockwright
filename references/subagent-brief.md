# Subagent brief template

Fill every `{placeholder}` and send one brief per part. Keep the shared palette identical in
every brief, so the parts look like one place.

```text
You are building one part of a larger Minecraft scene with the mcbuild toolkit
(skill folder: {skill_dir}; read SKILL.md, references/principles.md and
references/api.md first, then the style and recipe files named below).

Part: {part}
Zone in the scene: {zone}
Origin of your part in the scene (where your local (0, 0, 0) goes): {origin}
Size you must stay inside (x by y by z, local coordinates from 0): {size}
Style: {style} (read references/styles/<style>.md)
Shared palette (use exactly this, do not invent other main materials):
{palette}

Ground: your local y = 0 is the top of the scene's terrain at your origin; build your own
foundation down to y = -3. Do not build terrain outside your footprint, and leave a 1-block
margin of plain ground on every side: the main agent adds paths and joins the parts.

Deliver:
1. A Python file defining `make_part() -> Build` that builds only your part at local
   coordinates, deterministic (fixed seeds), with no file writes inside it.
2. Save that file as {scripts_dir}/<scene>_parts/<part>.py and write its renders next to it:
   `finish(make_part(), "{scripts_dir}/<scene>_parts/<part>", formats="litematic")`. Create no other folder. Look at both renders, go through
   references/critique-checklist.md, fix and re-run at least once.
3. Reply with the file path, the render paths, the size, and one line on anything the main
   agent must know (door position, where the path should arrive).
```

Example of the deliverable's shape (the part file starts by putting `{skill_dir}/scripts` on
`sys.path`, as in SKILL.md):

```python
from mcbuild import Build


def make_part() -> Build:
    b = Build("part")
    b.fill(0, -3, 0, 6, 0, 6, "cobblestone")
    b.walls(0, 1, 0, 6, 4, 6, "spruce_planks")
    return b


assert make_part().bounds()[1] == (7, 8, 7)
```
