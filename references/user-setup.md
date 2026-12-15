# The user's game: textures, formats, folders

Set these once; every later conversation uses them (`settings.json` in the shared folder).

```bash
# no-run
python "<skill dir>/scripts/mcbuild" setup                 # what is remembered, and the Minecraft found here
python "<skill dir>/scripts/mcbuild" setup --pack "<client .jar or pack>" --formats litematic --version 26.3 --game-folder "<schematics folder>"
```

Run `setup` without arguments at the start of your first build with a user on their own computer. It
only reads. Propose the rest in one line, for example: "I found your Minecraft 26.3 and your
Litematica folder: shall I use its textures and drop builds there?" Set only what they accept, or
what they asked for.

| Setting | Meaning |
|---|---|
| `--pack` | Textures of every render, lint, palette check and of the 3D page |
| `--formats` | The only files `finish` writes; keep `litematic` in the list, it is always delivered (Litematica). Add `schem` for WorldEdit, `nbt` for structure blocks |
| `--version` | The Minecraft version they play: files are written for it |
| `--game-folder` | Each finished or saved schematic is copied there |

`none` forgets a setting. A value given in a call (`finish(b, "cabin", formats="schem")`) still wins.

## "My textures", "the official textures"

- **A resource pack** is a folder or a `.zip` in `resourcepacks/`. Many packs change only a few
  blocks or no block at all (a brightness pack, for instance): the missing ones come from the bundled pack, so a partial
  pack gives a mixed look. Check that it holds `textures/block/` before using it.
- **The official textures** are inside the client `.jar` of the version they play. `setup` finds it
  for the official launcher, Prism, MultiMC, Modrinth and CurseForge. Use the version of the
  instance they build in. It is read in place: never copy, commit or publish anything from it.
- Colours differ between packs: a mix that blends in one can look blotchy in another (white
  terracotta is cream in the bundled pack and pink in the official textures). Palette functions use
  the remembered pack, so check a mix with `paint.jumps` after changing it.

## The game folder

- Litematica reads `<instance>/schematics/`, one folder per instance. When several instances have
  one, ask which they build in, or take the one they name.
- Copies follow one rule: **only our own earlier copy is replaced.** A file of the same name made or
  changed by the user stays, and ours becomes `name (2)`.
- Never edit a user's schematic in place. Load it, change it, save it under a clear new name.

## Changing a build the user made

1. `load` the file, `study` it and render it before touching anything: match its palette, its window
   rhythm, its roof slope.
2. Change only what was asked. Keep every other block, including odd ones: they may be on purpose.
3. If they want their own objects out of the way (chests, farms, decorations), replace them by what
   surrounds them, and say what you removed.
4. Warn when the file has chest contents, signs or entities: a saved copy loses them.
