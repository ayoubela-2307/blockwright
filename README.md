# Gablecraft

**A Claude skill that designs and builds beautiful Minecraft structures.** Ask for "a 15×11
two-storey medieval house" or just "a castle on a hill": Claude plans the build, writes it
block by block with a small Python toolkit, renders previews, critiques them against a
builder's checklist, fixes what looks wrong, and hands you `.schem` (WorldEdit),
`.litematic` (Litematica) and `.nbt` (structure block) files. Then open it in 3D in your browser and
edit it together, live.

No Minecraft, mod or Python package needed to generate them: only Python 3.8+.

## Gallery

Test requests, precise and vague, built with the skill (scripts in [examples/gallery](examples/gallery), requests in [docs/test-requests.md](docs/test-requests.md)), shown with Minecraft's
own textures, which the skill uses when it finds your game.

<table>
<tr><td width="50%" align="center"><img src="docs/gallery/wizard_cliff_sw.png" alt="wizard_cliff_sw"><br><sub>“A wizard's tower at the edge of a cliff with a river below, something impressive.”</sub></td><td width="50%" align="center"><img src="docs/gallery/paris_corner_sw.png" alt="paris_corner_sw"><br><sub>“A Parisian corner building with a cafe on the ground floor.”</sub></td></tr>
<tr><td width="50%" align="center"><img src="docs/gallery/windmill_farm_sw.png" alt="windmill_farm_sw"><br><sub>“A small farm with a windmill, a barn and fields.”</sub></td><td width="50%" align="center"><img src="docs/gallery/coaching_inn_sw.png" alt="coaching_inn_sw"><br><sub>“A medieval tavern with rooms upstairs.”</sub></td></tr>
<tr><td width="50%" align="center"><img src="docs/gallery/forest_cottage_sw.png" alt="forest_cottage_sw"><br><sub>“A cottage in the woods.”</sub></td><td width="50%" align="center"><img src="docs/gallery/trees.png" alt="trees"><br><sub>The sixteen kinds of trees, each one grown, never copied.</sub></td></tr>
<tr><td width="50%" align="center"><img src="docs/gallery/deepslate_tower_sw.png" alt="deepslate_tower_sw"><br><sub>“A 30-block-tall round deepslate tower with a spiral staircase inside and a conical roof.”</sub></td><td width="50%" align="center"><img src="docs/gallery/medieval_house_close.png" alt="medieval_house_close"><br><sub>“A 15×11 two-storey medieval house: cobblestone base, oak frame, gable roof, 6 windows.”</sub></td></tr>
<tr><td width="50%" align="center"><img src="docs/gallery/stone_bridge_sw.png" alt="stone_bridge_sw"><br><sub>“A stone arch bridge spanning 24 blocks over a river, 5 wide, lanterns every 6 blocks.”</sub></td><td width="50%" align="center"><img src="docs/gallery/japanese_pagoda_sw.png" alt="japanese_pagoda_sw"><br><sub>“A three-tier Japanese pagoda, 9×9 at the base, dark-oak posts, deepslate-tile roofs with upturned eaves.”</sub></td></tr>
<tr><td width="50%" align="center"><img src="docs/gallery/fishing_village_sw.png" alt="fishing_village_sw"><br><sub>“A small fishermen's village.”</sub></td><td width="50%" align="center"><img src="docs/gallery/giant_tree_sw.png" alt="giant_tree_sw"><br><sub>“A giant tree.”</sub></td></tr>
<tr><td width="50%" align="center"><img src="docs/gallery/castle_on_hill_close.png" alt="castle_on_hill_close"><br><sub>“A castle on a hill.”</sub></td><td width="50%" align="center"><img src="docs/gallery/modern_house_sw.png" alt="modern_house_sw"><br><sub>“A cozy modern house.”</sub></td></tr>
<tr><td width="50%" align="center"><img src="docs/gallery/alpine_chalet_sw.png" alt="alpine_chalet_sw"><br><sub>“A chalet in the mountains.”</sub></td><td width="50%" align="center"><img src="docs/gallery/nordic_longhouse_sw.png" alt="nordic_longhouse_sw"><br><sub>“A viking longhouse.”</sub></td></tr>
<tr><td width="50%" align="center"><img src="docs/gallery/desert_house_sw.png" alt="desert_house_sw"><br><sub>“A desert house with terraces.”</sub></td><td width="50%" align="center"><img src="docs/gallery/japanese_house_sw.png" alt="japanese_house_sw"><br><sub>“A traditional Japanese house with a garden.”</sub></td></tr>
</table>

Every build above was made by a Claude that had never seen this project, given only the request and the skill
(without the example script of that request).

## Free or paid Claude?

**The free plan is enough to make builds.** The live 3D editor and everything that touches your own
computer need Claude Code, which the free plan does not include.

| | Free Claude (claude.ai) | Claude Code (Pro, Max, Ultra, Team, Enterprise) |
|---|---|---|
| Design builds: every style, recipe, tree and detail | ✅ | ✅ |
| Download `.schem`, `.litematic` and `.nbt` files | ✅ | ✅ |
| Upload a schematic to convert, study or change it | ✅ | ✅ |
| Preview pictures | ✅ with the bundled free textures | ✅ also with Minecraft's own textures or your pack, found on your computer |
| Builds copied into your game folder | ❌ download them, then move them yourself | ✅ |
| Remembers your version, formats and folders | ❌ say them in each conversation | ✅ |
| Live 3D editor: select, edit, see changes at once | ❌ | ✅ |
| Claude selects blocks, chat beside the build | ❌ | ✅ |
| Big scenes built in parallel by subagents | ❌ built in one go | ✅ |

- A big build is a lot of work for Claude: on the free plan, expect to reach the usage limit sooner. Start with
  a house or a tower, and ask for a castle in several steps.
- Pro is enough for Claude Code; a higher plan only gives more usage. It also works without a subscription, with a
  [Claude Console](https://platform.claude.com/) account billed by usage.
- On a paid plan, the claude.ai chat does the same as the free column: the right-hand column needs Claude Code itself.

Plans change: see Anthropic's pages on [skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude)
and [Claude Code](https://code.claude.com/docs/en/setup).

## Install

**claude.ai, free plan included**

1. Download `gablecraft-skill.zip` from the [latest release](https://github.com/ayoubela-2307/gablecraft/releases/latest).
2. In *Settings → Capabilities*, turn on code execution and file creation.
3. In [*Customize → Skills*](https://claude.ai/customize/skills), add a skill and upload the zip.

**Claude Code**

```bash
git clone https://github.com/ayoubela-2307/gablecraft ~/.claude/skills/gablecraft
```

## Use

Just ask:

- *"Build a 30-block-tall round deepslate tower with a spiral staircase and a conical roof."*
- *"A cozy modern house."*
- *"A fishermen's village by a lake."*

For anything bigger than one building, Claude offers two ways to work and recommends one:

| Mode | How | Best for |
|---|---|---|
| **Direct** | Claude builds everything in one script | one or a few buildings, fast and cheap |
| **Subagent** | Claude plans the scene, parallel subagents build each part, Claude assembles | villages, castles with towns, big scenes |

Every build comes with renders (`_sw.png`, `_ne.png`) that Claude checks before showing you.

### For survival

- **No monsters inside:** every indoor corner is lit, attics and cellars too; the skill checks it with the game's own light rules.
- **Nothing falls apart:** lanterns, sand, flowers and water are checked before you paste.
- **Only the blocks you have:** give a list ("oak planks 5 stacks, cobblestone, all wool…") and the build is made with it.
- **After a picture:** give a photo or a drawing; the outline of the build is compared with it and corrected.

### In game

- **`.schem`**: put it in `config/worldedit/schematics/` (WorldEdit or FAWE), then `//schem load <name>` and `//paste`.
- **`.litematic`**: put it in `.minecraft/schematics/` and load it with Litematica.
- **`.nbt`**: put it in `<world>/generated/minecraft/structures/` and load it with a structure block (only for builds up to 48 blocks per side).

Files target the latest Minecraft Java by default; ask for an older version (e.g. 1.20.4) if you need it.

### Edit together, in 3D

*Needs Claude Code.*

<img src="docs/gallery/live_editor.png" alt="The live 3D editor: a Japanese house, blocks selected by Claude, and the chat">

Ask Claude to open the build in 3D. A page in your browser shows it with your textures: turn around
it, look inside layer by layer, select, place, break or replace blocks. Claude sees your selection
and each of your changes, and what you ask in the chat appears in the page at once. Claude can also select
blocks for you, and you adjust its selection with arrows before saying what to do. Leave notes on places ("to change",
"I like it"), and have them done together. The chat with Claude sits beside
the build, so you never leave the page; hide it when you want room. Undo, redo and
saving are there too, and your original file is never overwritten. Everything stays on your computer.

### Your textures, your game

By default, renders use the bundled Pixel Perfection Fidelity textures. In Claude Code, Claude can find your Minecraft (official
launcher, Prism, MultiMC, Modrinth, CurseForge) and remember your choices: the official textures or
your own pack, the format you need, your version, and the folder where Litematica reads schematics,
so that finished builds land there. Every schematic comes with the minimum Minecraft version it needs, with
all blocks up to 26.4. `python scripts/mcbuild setup` shows and sets all of it.

## Command line

```bash
python scripts/mcbuild render  build.schem --views sw,ne --pack MyPack.zip
python scripts/mcbuild convert build.schem build.litematic
python scripts/mcbuild info    build.litematic
python scripts/mcbuild lint    build.nbt
python scripts/mcbuild materials build.litematic --have my_blocks.txt
python scripts/mcbuild light   build.litematic lit.litematic
python scripts/mcbuild compare build.litematic photo.jpg --view south --out likeness.png
python scripts/mcbuild live open build.litematic
python scripts/mcbuild setup
```

## Python toolkit

`scripts/mcbuild` offers shapes (cylinders, domes, arches, curves), block families
(`family("spruce").stairs`), textured materials, roofs (gables of four slopes, hip, irimoya, dormers, spires), furnished interiors, architectural
elements (windows, doors, beams, battlements, spiral stairs…), nature (sixteen kinds of trees that grow with
roots and boughs, woods, rocks, terrain, trails, ponds, overgrown walls), outdoor props (wells, lamps, carts, gardens, fences), composition helpers, an automatic critic (`lint`), and `finish()` which saves, renders
and checks in one call. See [references/api.md](references/api.md).

The building knowledge Claude reads lives in [references/](references/): principles, a critique
checklist, eight styles (medieval, fantasy, japanese, modern, alpine, nordic, desert, frozen) and five tested recipes (house,
tower, castle, bridge, giant tree).

## Contributing

New styles, recipes and fixes are welcome. Run the tests before opening a pull request:

```bash
python -m unittest discover -s tests
```

Every code snippet in `SKILL.md` and `references/` is executed by the tests, so documentation
cannot drift from the code.

## Thanks

Once called Blockwright, like some thirty other projects. Three of them gave good ideas, written anew here:
[JHVIW/blockwright](https://github.com/JHVIW/blockwright) (light against monsters, contrast between roof and walls, building with one's own blocks),
[AIKUSAN/blockwright-mcp](https://github.com/AIKUSAN/blockwright-mcp) (comparing outlines with a picture) and
[gildaltar/Blockwright](https://github.com/gildaltar/Blockwright) (notes on places).

## Share a recipe

Built something no recipe covers, and liked it? Claude can turn it into a recipe for everyone: it writes it without your names or
files, draws it, and gives you a link to a GitHub issue where you drop the two files (it needs a GitHub account). Each recipe is read
and checked before it joins [the community recipes](references/recipes/community/), with your name if you want credit.

## Found a bug?

When Claude meets a bug of the skill itself, it offers a report: it writes it without your names or files, shows it to you, and gives
you a link to a form filled in with it (no account needed) and one to a GitHub issue. Nothing is sent unless you press *Submit*. You can
also use [the form](https://tally.so/r/aOBRx2) or [open an issue](https://github.com/ayoubela-2307/gablecraft/issues/new) yourself.

## Licences

- **Code and documentation:** © 2026 Ayoubela2307, under the [Apache License 2.0 with the Commons Clause](LICENSE). You may use,
  change and share them for free **if you credit the author**, but **not sell them**, nor a product or service built mostly on them: keep the [NOTICE](NOTICE) file and the license, and say what you changed. Versions up
  to 0.8.1 were under MIT.
- **What you build with it is yours:** schematics and pictures you make need no credit.
- **Textures:** Pixel Perfection Fidelity by SourAlien, based on Pixel Perfection by XSSheep,
  CC BY-SA 4.0; see [textures/default/ATTRIBUTION.md](textures/default/ATTRIBUTION.md).
- No files from Minecraft or Mojang are included; the pictures above show the game's textures, which belong to
  Mojang. Not an official Minecraft product; not
  approved by or associated with Mojang or Microsoft.
