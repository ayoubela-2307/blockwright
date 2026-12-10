# Blockwright

**A Claude skill that designs and builds beautiful Minecraft structures.** Ask for "a 15×11
two-storey medieval house" or just "a castle on a hill": Claude plans the build, writes it
block by block with a small Python toolkit, renders previews, critiques them against a
builder's checklist, fixes what looks wrong, and hands you `.schem` (WorldEdit),
`.litematic` (Litematica) and `.nbt` (structure block) files.

No Minecraft, mod or Python package needed to generate them: only Python 3.9+.

## Gallery

*Coming with the first release: eight requests, four precise and four vague, built by the skill as is.*

## Install

**Claude Code**

```bash
git clone https://github.com/ayoubela-2307/blockwright ~/.claude/skills/blockwright
```

**claude.ai / Claude desktop:** download `blockwright-skill.zip` from the latest release (or
build it with `python tools/package_skill.py`), then upload it in *Settings → Capabilities → Skills*.
Code execution must be enabled.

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

### In game

- **`.schem`**: put it in `config/worldedit/schematics/` (WorldEdit or FAWE), then `//schem load <name>` and `//paste`.
- **`.litematic`**: put it in `.minecraft/schematics/` and load it with Litematica.
- **`.nbt`**: put it in `<world>/generated/minecraft/structures/` and load it with a structure block (only for builds up to 48 blocks per side).

Files target the latest Minecraft Java by default; ask for an older version (e.g. 1.20.4) if you need it.

### Your own texture pack

Renders use the bundled Pixel Perfection Fidelity textures. To preview in your own pack, give
Claude the path to its folder, `.zip`, or a Minecraft client `.jar`.

## Command line

```bash
python scripts/mcbuild render  build.schem --views sw,ne --pack MyPack.zip
python scripts/mcbuild convert build.schem build.litematic
python scripts/mcbuild info    build.litematic
python scripts/mcbuild lint    build.nbt
```

## Python toolkit

`scripts/mcbuild` offers shapes (cylinders, domes, arches, curves), block families
(`family("spruce").stairs`), textured materials, roofs (gable, hip, mansard, cone), architectural
elements (windows, doors, beams, battlements, spiral stairs…), nature (trees, rocks, terrain,
paths), composition helpers, an automatic critic (`lint`), and `finish()` which saves, renders
and checks in one call. See [references/api.md](references/api.md).

The building knowledge Claude reads lives in [references/](references/): principles, a critique
checklist, four styles (medieval, fantasy, japanese, modern) and five tested recipes (house,
tower, castle, bridge, giant tree).

## Contributing

New styles, recipes and fixes are welcome. Run the tests before opening a pull request:

```bash
python -m unittest discover -s tests
```

Every code snippet in `SKILL.md` and `references/` is executed by the tests, so documentation
cannot drift from the code.

## Licences

- **Code and documentation:** MIT, see [LICENSE](LICENSE).
- **Textures:** Pixel Perfection Fidelity by SourAlien, based on Pixel Perfection by XSSheep,
  CC BY-SA 4.0; see [textures/default/ATTRIBUTION.md](textures/default/ATTRIBUTION.md).
- No files from Minecraft or Mojang are included. Not an official Minecraft product; not
  approved by or associated with Mojang or Microsoft.
