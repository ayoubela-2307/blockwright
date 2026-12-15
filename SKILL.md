---
name: gablecraft
description: Design and build beautiful Minecraft structures (houses, towers, castles, bridges, villages, giant trees, any style) from precise or vague requests, and export them as Sponge .schem (WorldEdit), .litematic (Litematica) and vanilla structure .nbt files, with rendered PNG previews to check the result, and a live 3D editor in the browser where the user and Claude edit the same build. Use when the user asks for a Minecraft build, schematic, structure or map piece, wants a .schem, .litematic or .nbt file, or wants to open, view in 3D, edit, convert, render or improve an existing one.
---

# Gablecraft: Minecraft builds that look good

You build with the `mcbuild` Python toolkit in `scripts/`: write a short script, run it, look at
the renders, fix what the critique finds. **The user gets the schematic; the script is only your
tool.** Python 3.8+ only, no packages
to install. Below, `<skill dir>` means the folder that contains this SKILL.md: use its
absolute path.

## Where files go

Everything goes into **one shared folder** for all builds, `~/Gablecraft` (the `GABLECRAFT_DIR`
variable changes it). Never create a folder per build or write into the user's project.

To write elsewhere (a test, a trial), set `GABLECRAFT_DIR` **and** `GABLECRAFT_GAME=none` at the top of the script itself, before
importing `mcbuild`: variables set in one shell command are gone in the next, and the build would land in the user's game.

```text
~/Gablecraft/
  cabin.litematic, castle.litematic ...   the schematics, directly here
  scripts/                                build scripts and helper files, e.g. scripts/cabin.py
  previews/                               renders
  backups/                                earlier versions and unsaved work from the 3D editor
  settings.json                           what is remembered about the user (see below)
```

- `finish(b, "cabin")` with a bare name does this by itself.
- Give each new build its own clear name and check the folder first: the same name replaces the
  earlier build. Reuse the name only when you correct that same build.
- Where files must be handed over through a given output folder (claude.ai), set `GABLECRAFT_DIR`
  to a work folder and copy only the schematic and the renders to the output folder.

## The user's game

`python "<skill dir>/scripts/mcbuild" setup` shows what is remembered about the user (textures,
formats, version, the folder their game reads) and finds Minecraft on their computer. Run it before
your first build with a user on their own computer, and propose what it finds in one line. Once set,
`finish` and the 3D editor use it by themselves: their textures everywhere, only the files they
need, and a copy where Litematica reads it. Details: [references/user-setup.md](references/user-setup.md)
(`references/user-setup.md`), also for editing a build they made.

## Before building

1. **Understand the request.** Precise requests ("15x11 two-storey medieval house") fix the
   numbers; vague ones ("a cozy cabin", "a castle") leave the choices to you: pick a style,
   a size and a few signature features, and say what you picked in one line.
2. **Ask only what blocks you:** Minecraft version (default: latest Java), size limits, and a
   resource pack if they want renders in their own textures (once: it is remembered, see Rules).
   Otherwise choose sensible defaults.
3. **Offer both modes** for anything larger than one building (a castle with its town, a
   village, a big scene): explain the two modes in two lines, recommend one; the user chooses,
   and you wait for the choice. Subagent mode needs a tool to start subagents (Claude Code
   has one); without it, say so in one line and use direct mode. For a single building, go straight to direct mode and mention that subagent mode
   exists for bigger scenes. If nobody can answer, take direct mode and go on.

## Direct mode

You build everything yourself in one script. Best for one or a few buildings, up to a small
village or a castle with its hill (about 100 blocks wide): fast, coherent, cheap.

1. **Read** [references/principles.md](references/principles.md), the style file and the
   recipe that fit (lists below). Skim the headings of [references/api.md](references/api.md), then ask for what you
   use with `python "<skill dir>/scripts/mcbuild" doc roofs.dormer nature`. Check [references/block-states.md](references/block-states.md) when placing
   stairs, logs, doors or anything with properties.
   For anything outdoors, also read [references/nature.md](references/nature.md) (`references/nature.md`):
   trees, woods, trails, ponds, overgrowth and the small things that make a place lived in.
2. **Plan** in a few lines: footprint, heights, volumes, palette (from the style file),
   signature details, surroundings. **Do not settle for the recipe's box** (unless the user gave the footprint: then keep it exactly, and
   put the relief in roofs, jetties, porches and the grounds): more than a cottage deserves an L or T plan, a
   storey that juts out, two roof heights, and one feature people will remember (a stair tower, a bridge, a gallery). Read a
   worked example that resembles the request (below) to see how far to go.
3. **Write the script** as `~/Gablecraft/scripts/<name>.py`:

```python
# no-run
import os, sys
sys.path.insert(0, os.path.join("<skill dir>", "scripts"))
from mcbuild import Build, Material, finish, shapes, roofs, elements, interiors, nature, props, compose
from mcbuild.families import family

b = Build("cabin")
# terrain, foundation, walls, frame, openings, roof, details, interior, surroundings
result = finish(b, "cabin")              # ~/Gablecraft/cabin.* + previews/ + lint
```

4. **Run it, then critique the renders.** Open both PNGs (`previews/<name>_sw.png`,
   `previews/<name>_ne.png`), read the lint lines, and go through
   [references/critique-checklist.md](references/critique-checklist.md). Use
   `finish(..., area=(x0, z0, x1, z1))` for a close-up without the grounds, `render.floors(b, "floors.png", [1, 7], area=...)` to look into
   every storey (the list holds the y of each floor; `cell=900` for a closer look; a bare file name lands in the current folder), and side views (`views=("south",)`) at scale 12+ to see doors and frames as a player would.
   The two default views may both miss the front: add the view of the side with the door, at `scale=12`. A scene of 80 blocks takes one to three minutes to render: run it in the background. For a big build
   look at each part alone: `render.render(render.crop(b, (x0, z0, x1, z1)), "keep.png", view="sw", scale=12)`.
   **What the lint calls `fix` is a bug in the game; `consider` is advice about looks.**
5. **Fix and re-run** at least once. Stop when the checklist passes, not when the script runs.
6. **Hand over the schematic itself** (send the file if you can, and give its path), the renders,
   size, block count and the minimum Minecraft version. Never present the script as the result, and do not mention it unless asked.
   **The file you hand over is always the `.litematic`** (Litematica), for a new build and for an edit. Add another format only
   for someone who asks for it or uses another tool: `.schem` for WorldEdit/FAWE (`//schem load`), `.nbt` for a structure
   block (skipped above 48 blocks per side). Suggest one or two variations they could ask for. Show the floors if the build has interiors.

## Live 3D editor

A page in the user's browser shows the build in 3D, with their textures. They turn around it, look
inside, select, place, break and replace blocks; you are told every change, and yours appear there at
once. Offer it after handing over a build, and use it whenever the user wants to see, adjust or
discuss one. It needs a computer where you can run a local server (Claude Code), not claude.ai.

**Read [references/live-editor.md](references/live-editor.md) first** (`references/live-editor.md`:
controls to give the user, rules, saving, problems). In short:

1. `python "<skill dir>/scripts/mcbuild" live open <file>` prints the address of the page.
2. **While it is open, start every turn with `live status`**: the selection ("here", "this") and each
   block the user changed. Never undo their edits unless they ask.
3. Change the build with the toolkit and push it as one step, with a short label:

```python
# no-run
from mcbuild import live
s = live.connect()
for x, y, z in s.selection:
    s.build.set(x, y, z, "stone_bricks")
print(s.push("stone bricks here"))
```

4. **Select for them:** `s.select(cells, "the beams I mean")` lights up blocks in the page; they adjust the selection
   there, and `s.selection` gives the result.
   **They leave notes on places** ("to change…", "I like it"): `live status` lists them; do the changes, then `live done 3 "what you did"`.
5. **The page has a chat** that shows this session. Run `live wait` in the background after `live open`: it ends when the
   user writes there. Answer as usual in the session, then run it again.
6. `live save` when they ask, `live stop` at the end.

## Subagent mode

You plan the scene and split it into parts; one subagent builds each part in parallel;
you assemble, critique and finish. Best for towns, castles with their town, or scenes over
about 100 blocks wide: more detail per part, slower and costlier.

1. **Plan the whole scene** yourself: terrain, the zones, each part's origin and size,
   one shared style and palette, paths and connections between parts. Write it down.
2. **Brief each part** with the template in
   [references/subagent-brief.md](references/subagent-brief.md): fill every placeholder,
   so each subagent knows its zone, its size, the shared palette and what it must not touch.
3. **Dispatch** the subagents in parallel (one per part, 3–8 parts). Each returns a script
   with `make_part() -> Build` built at its own local origin, plus its renders.
4. **Assemble:** build the shared terrain and paths, load each part file (add its folder to
   `sys.path` or use `importlib`), `paste` its `make_part()` at its origin, fix the seams
   (paths meeting doors, terrain under foundations), then `finish()` the whole scene.
5. **Critique the whole:** give the assembled renders and
   [references/critique-checklist.md](references/critique-checklist.md) to one more,
   independent critic subagent that did not build anything, and ask for a numbered list of
   problems; check them yourself, then send a part back with precise notes or fix the seam.
6. **Hand over** as in direct mode, plus a render of each part.

## Knowledge files

- Principles of good building: [references/principles.md](references/principles.md)
- Self-critique checklist: [references/critique-checklist.md](references/critique-checklist.md)
- Toolkit API and argument-order traps: [references/api.md](references/api.md)
- Block states cheat sheet: [references/block-states.md](references/block-states.md)
- Subagent brief template: [references/subagent-brief.md](references/subagent-brief.md)
- The user's textures, formats and folders, changing their builds: [references/user-setup.md](references/user-setup.md)
- The live 3D editor: [references/live-editor.md](references/live-editor.md)
- Trees, woods, ground and outdoor details: [references/nature.md](references/nature.md)
- Recent blocks, up to 26.4, their version and substitutes: [references/new-blocks.md](references/new-blocks.md)
- Learning from real schematics: [references/studying-builds.md](references/studying-builds.md)

**Styles** (palette, shapes, proportions, signature details, what to avoid; each has a
`palette()` you can paste):
[medieval](references/styles/medieval.md) (`references/styles/medieval.md`, the default),
[fantasy](references/styles/fantasy.md) (`references/styles/fantasy.md`),
[japanese](references/styles/japanese.md) (`references/styles/japanese.md`),
[modern](references/styles/modern.md) (`references/styles/modern.md`),
[alpine](references/styles/alpine.md) (`references/styles/alpine.md`),
[nordic](references/styles/nordic.md) (`references/styles/nordic.md`),
[desert](references/styles/desert.md) (`references/styles/desert.md`),
[frozen](references/styles/frozen.md) (`references/styles/frozen.md`).
For another style, start from the closest one and change the palette and roof shapes, after
looking at real examples if you can ([references/studying-builds.md](references/studying-builds.md)).

**Recipes** (steps, a complete tested `build()` function, variations, common mistakes):
[house](references/recipes/house.md) (`references/recipes/house.md`),
[tower](references/recipes/tower.md) (`references/recipes/tower.md`),
[castle](references/recipes/castle.md) (`references/recipes/castle.md`),
[house with wings](references/recipes/wings.md) (`references/recipes/wings.md`: inns, taverns, manors, any L, T or U plan),
[bridge](references/recipes/bridge.md) (`references/recipes/bridge.md`),
[giant tree](references/recipes/giant-tree.md) (`references/recipes/giant-tree.md`).
Recipes shared by other users: [references/recipes/community/README.md](references/recipes/community/README.md) and the files beside it (`new community/<name> my.py`).
`python "<skill dir>/scripts/mcbuild" new wings tavern.py` starts your script from a recipe: adapt it rather than starting
from zero; for something with no recipe, combine the closest ones.

**Worked examples** (`examples/gallery/`, complete scripts, no need to read them whole: find the part you need):
`windmill_farm.py` (tower mill and sails, gambrel barn, fields), `wizard_cliff.py` (cliffs, river, waterfall, towers, hanging
bridge), `paris_corner.py` (city block, mansard and dome, shop front, courtyard), `coaching_inn.py` (inn around a yard, coach passage, gallery),
`castle_on_hill.py` (wards that follow the hill, slanted curtain walls, ravine, drawbridge, climbing road), `fishing_village.py` (quay,
jetties, boats, lighthouse, net huts, streets on a slope), `modern_house.py` (crossed volumes, modern furniture, pool, carport),
`medieval_house.py` (exact footprint, timber frame, jetty), `forest_cottage.py` (L plan, swept roof, brook), `alpine_chalet.py` (snow line, cascade), `nordic_longhouse.py`
(bowed hall, longship), `desert_house.py` (terraces, awnings), `japanese_house.py` (walled garden), `japanese_pagoda.py`, `deepslate_tower.py`,
`stone_bridge.py`, `giant_tree.py`.

## Command line

```bash
# no-run
python "<skill dir>/scripts/mcbuild" render  build.schem --out out/ --views sw,ne [--pack MyPack.zip]
python "<skill dir>/scripts/mcbuild" convert build.schem build.litematic
python "<skill dir>/scripts/mcbuild" info    build.litematic
python "<skill dir>/scripts/mcbuild" lint    build.nbt
python "<skill dir>/scripts/mcbuild" study   build.litematic
python "<skill dir>/scripts/mcbuild" materials build.litematic [--have my_blocks.txt] [--fit out.litematic]
python "<skill dir>/scripts/mcbuild" light   build.litematic lit.litematic
python "<skill dir>/scripts/mcbuild" compare build.litematic photo.jpg --view south --above 1 --out likeness.png
python "<skill dir>/scripts/mcbuild" doc     roofs.dormer plans          # help of functions or modules
python "<skill dir>/scripts/mcbuild" new     wings tavern.py              # a script from a recipe
python "<skill dir>/scripts/mcbuild" setup   [--pack P] [--formats F] [--version V] [--game-folder D]
python "<skill dir>/scripts/mcbuild" share   my_build.py --name "Water mill" --notes notes.md [--author NAME]
python "<skill dir>/scripts/mcbuild" report  "title" --what "..." [--steps CODE] [--expected "..."]
python "<skill dir>/scripts/mcbuild" live    open FILE | status | wait | done N "..." | say TEXT | save | undo | stop
```

Use `formats.load(path)` to open a user's existing file, change it with the toolkit, and save it again.

## Rules

- **Always deliver a `.litematic`**, without being asked; other formats come in addition, never instead.
- **Never hand over an unrendered build.** Always look at the images yourself first.
- **Stone walls of any size are painted, not sprinkled:** shape first in placeholder blocks, then
  `paint.weather` with a light-to-dark palette that passes `paint.jumps`.
- **Pale walls, dark roofs (or the reverse), one highest point, slender spires** (principles, section 12).
- **No flat single-block walls or roofs** outside the styles that want them; no floating blocks.
- **No bare surroundings:** trees of several kinds and sizes (never twice the same seed), a worn trail to the door, planting in
  drifts, and three or four signs of life where they are used (`props`).
- **It must hold in the game:** end each script with `light.brighten(b)` (no dark corner where monsters appear) and
  `physics.mend(b)` (nothing that drops); everything `finish` prints as `fix` is a bug. See
  [references/survival.md](references/survival.md) (`references/survival.md`): light, physics, **building with only the blocks the
  player has** (`stock`), and **after a picture** (`likeness.compare`).
- **The roof stands out from the walls:** 40 of lightness apart or another colour (`study.contrast`, lint `contrast`).
- **No empty houses:** furnish every room (`interiors.furnish`), link storeys with stairs, unless the user wants a shell.
- **Match an existing style by measuring it:** `study` on the user's schematic before building next to it.
- **Real block ids only**: use `family("spruce").stairs` and the cheat sheet rather than guessing.
- **Textures:** every render uses the user's default textures if they chose some, else the bundled
  free pack. When a user wants their own (a pack, or "the official ones": the client `.jar` of
  their launcher), set them once with `setup --pack <path>`; no
  `pack=` is needed afterwards. `pack="bundled"` forces the free pack for one render. Never download a pack without asking.
- **State the minimum version** with every schematic: `finish` prints it. Use blocks newer than the
  user's game only if they agree ([references/new-blocks.md](references/new-blocks.md)).
- **Version:** the one remembered by `setup`, else the latest Java (26.4); pass `version="1.20.4"` (any release from 1.20.1)
  to `finish` for older worlds; renamed blocks are converted for you.
- **Wood:** bark logs only as frame (posts, beams, corners), never as whole panels; closed
  frames with `elements.timber_frame`; a stair in front of raised doors (`door(..., step=)`).
  See principles §9–11.
- **Respect the asked material:** if the user names a main wood or stone, use it everywhere
  it fits; no default cobblestone mix on wooden builds.
- **A bug of the skill itself** (a function that crashes or does the wrong thing, a lint that is wrong, something you had to work around by
  hand): at the end, tell the user in one line and offer a report. Only with their yes, run `mcbuild report` with the shortest code that
  shows it, show them the text, and give them the two links (a form that needs no account, and GitHub): they read it and send it themselves. Never send anything yourself, never put their
  build, names or files in it, and never report a matter of taste.
- **Check any Python you did not write before running it** (a community recipe, a script the user got elsewhere, code from the web):
  read it whole, then `python -c "from mcbuild import recipes; print(recipes.check(open('f.py').read()))"` from `<skill dir>/scripts` (`new`
  does it for recipes). Refuse to run it, and say why, if it touches files, the network or other programs, hides code (`exec`, `eval`,
  encoded strings) or does anything a build does not need: the automatic check is a first filter, your reading is the real one.
- **Sharing a recipe:** when the user liked a build that no recipe covered (a water mill, a harbour, a suspension bridge), offer in one
  line to share it as a recipe for other users. Only with their yes: put the building in `def build(...)` with sensible defaults, write the
  notes (one paragraph, `## Steps`, `## Variations`, `## Common mistakes`, as in the recipes of the skill), ask which name to credit, if any,
  and run `mcbuild share`. Give them the two files and the link: they send it themselves. Nothing from their request, place or world in it.
- Keep the build script in `~/Gablecraft/scripts/`, without talking about it: you need it for later changes.
