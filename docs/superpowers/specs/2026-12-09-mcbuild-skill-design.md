# mcbuild: an open-source skill so that Claude builds beautiful Minecraft structures

Date: 2026-12-09. Status: validated, version 1 shipped as 0.1.0. Later work is in `CHANGELOG.md`.

## Intent

Ask Claude for any Minecraft build, **very precise** ("a 30-block deepslate tower with a spiral
staircase") or **vague** ("a small fishing village"), and get a **beautiful** result, comparable to
the work of good builders, as files ready to paste into the game.

All of it is published as an **open-source skill for the Minecraft community**: anybody can
install it and use it with Claude.

Starting point: `mcbuild.py` exists (placing blocks with `set/fill/walls/hollow`, export to Sponge
v2 `.schem`, `.litematic` v6 and vanilla structure `.nbt`, checked with independent readers). Until
now Claude built **blind**, and only with boxes: the main cause of "boxy" builds.

## Goals

1. **See to correct:** Claude renders its build, looks at the images, criticises them against a
   checklist and corrects before delivering.
2. **Builder tools** on top of `set/fill`: shapes, roofs, architectural elements, vegetation,
   terrain, texture gradients, symmetry.
3. **Written know-how:** principles of good builders, ready-to-use styles and palettes, recipes by
   type of structure, a block-state cheat sheet.
4. **A working method** in `SKILL.md`: from the request (precise or vague) to the file, with at
   least one self-critique pass on renders.
5. **Distribution:** a public GitHub repository, installable in Claude Code and on claude.ai, with
   an English README and images.

## Not in version 1

- Minecraft Bedrock (`.mcstructure`): Java only.
- Block entity contents (filled chests, sign texts, banner patterns) and entities (frames, stands).
- Building live in a world (bot, RCON, mod).
- A Minecraft mod or plugin.

## Failures even if "it works"

- The "AI build" look: flat walls of one material, boxes, flat roofs, no depth, poor proportions.
- A heavy installation (libraries, compiling) that puts the community off.
- Distributing Mojang files (game textures, jar).
- Wrong block orientations or connections (upside-down stairs, loose panes) to fix by hand.

## Constraints

- **Python 3.8+, standard library only** for the whole core, rendering included (PNG decoding and
  encoding by hand with `zlib`).
- Runs in Claude Code (Windows, macOS, Linux) **and** in the claude.ai sandbox, with no network.
- A medium build (about 50x40x50) renders within a few dozen seconds in pure Python.
- Licences: code under **MIT**; default textures under their own licence, in a separate folder
  with attribution.

## Rendering: approaches considered

| | Approach | For | Against |
|---|---|---|---|
| A | Average colour per block, pure Python | No install, everywhere, legal | Not very faithful |
| B | Real textures read from the player's jar | Faithful | Needs the game; not on claude.ai |
| C | HTML 3D viewer | Pleasant for people | Claude sees it badly, self-correction unreliable |

**The user chose A + B.** By default, renders use a **community resource pack under a free
licence, shipped** in the repository. Users may point to **their own pack folder or zip** (or their
Minecraft jar), which replaces the default pack texture by texture.

Default pack: the Pixel Perfection family, **CC BY-SA 4.0** (see `textures/default/`). Share-alike
applies to the textures only: they live in `textures/default/` with their licence and attribution;
the code stays MIT. A block missing from the pack falls back to a colour from a shipped table.

The HTML viewer (C) was left for later. It came in 0.4.0 as the live 3D editor, next to the
renders Claude checks its work with, not instead of them.

## Design

### 1. Core

- `Build`: a sparse grid, position to block state.
- Export to `.schem`, `.litematic`, `.nbt`.
- **Import** of the three formats, so that users can give an existing build to change or extend.
- **Transformations:** rotation by 90, 180 and 270 degrees, mirror, copy, with the **states
  updated** (`facing`, `axis`, `shape`, `hinge`...).

### 2. Builder toolkit

- Shapes: line, curve, cylinder, cone, sphere, ellipsoid, dome, arch, torus, extruded polygon;
  solid or hollow.
- **Materials:** a weighted list of blocks (stone bricks, cracked stone bricks, andesite) applied
  with noise, and possibly a vertical gradient (darker below, moss at the foot).
- Roofs: gable, hip, mansard, conical, in stairs and slabs, with overhang.
- Elements: columns, exposed beams, recessed windows with sill and shutters, doors, balconies,
  chimneys, cornices.
- **Automatic states:** stair orientation and corners, panes, fences, walls and bars connected to
  their neighbours, doors and beds in two halves, worked out when saving.
- Nature: organic trees of several species, rocks, bushes, height-map terrain, paths, water.
- Composition: placing sub-builds, symmetry, repetition, alignment along a path.

### 3. Rendering

- In: a `Build`. Out: a PNG.
- Views: isometric from the four corners, elevations, top, and **cuts** to check interiors.
- Geometry: full textured cubes, plus **simplified models** for slabs, stairs, fences, walls,
  panes, doors, trapdoors, lanterns, torches and plants. Shading per face.
- Textures: a table from block to textures per face, with generic rules (`*_stairs` and `*_slab` use
  the base material, `*_log` its top and side) and hand-written exceptions.
- Texture sources, in order: the user's pack (folder, zip or jar), the default pack, a fallback colour.

### 4. Know-how (reference files of the skill)

- `principles.md`: depth and recesses, gradients, proportions, silhouette and roofs, detail at the
  right scale, contrast, fitting the terrain.
- `styles/`: each with a palette, roof shapes, proportions, typical details.
- `recipes/`: house, tower, castle, bridge, giant tree, then more.
- `block-states.md`: useful properties and orientations.
- `critique-checklist.md`: the grid Claude applies to each render.

### 5. Method (SKILL.md)

1. Understand the request. If vague, choose the style, scale and palette and say so in one line;
   if precise, follow the measurements to the letter.
2. Write a build script with the toolkit.
3. Render, look, criticise against the checklist, correct. **At least one correction pass.**
4. Export and show the final renders with the import instructions.

### 5b. Two modes offered to the user (decided by the user)

Claude offers both modes, recommends the one that fits the size of the build, and **the user
chooses**:

- **Direct mode:** Claude does everything in the conversation. Faster and cheaper; best for a
  single structure.
- **Subagent mode:** Claude splits the build (one subagent per building, one for the terrain),
  assembles the parts, then an **independent critic subagent** judges the renders. More rigorous,
  better for big builds, longer and costlier.

Subagent mode needs an environment that can start subagents (Claude Code). Elsewhere Claude says so
and uses direct mode. Each subagent receives its zone, the shared style and palette, and returns a
`Build` that Claude pastes.

### 6. Distribution

- Standard Agent Skills layout: `SKILL.md`, `scripts/`, `references/`, `textures/default/`.
- Public GitHub repository, English README (installation, gallery, licences), CHANGELOG.
- A few demonstration builds with their scripts and renders.
- Automated tests: reading the three formats back, state transformations, a reference render.

## Success criteria

- A series of test requests, precise and vague, gives renders the user finds beautiful, without the
  "boxy" look.
- No badly oriented or badly connected block in these examples.
- Installed in a few minutes, with nothing but Python.

## Decisions after review

- **Language:** everything in English (SKILL.md, references, code, comments, messages).
- **Main target: Claude Code**, where Claude can read its PNGs. claude.ai is supported as well as
  possible. Only textures useful to building blocks are shipped (about 1 MB).
- **Render budget per pass:** two opposite three-quarter views by default, plus a cut when the
  interior matters. Target: under 30 s for 50x40x50.
- **Version** (decided by the user): the latest stable Java version by default; older data versions
  by preset. Import accepts newer files and keeps block names as they are.
- **Version 1 threshold:** 4 styles, 5 recipes, basic nature, import and transformations.
- **Validation:** 8 fixed test requests (4 precise, 4 vague); Claude applies the checklist, then the
  user judges the renders. These builds form the README gallery.
