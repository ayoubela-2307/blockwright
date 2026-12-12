# Learning from real builds

When a request falls outside the style files, when the user admires a build, or when they ask you to
get better at something: study real schematics, then write down what you learnt.

## Where to find them

- **The user's own files**: their schematics folder (`setup` lists it). The best source for their taste.
- **The client `.jar`**: about 1500 structures by Mojang in `data/minecraft/structure/` (villages of five
  biomes, mansion, bastions, trial chambers). Extract a file, then `formats.load` it.
- **Open-licensed structure packs** on Modrinth: datapacks and mods with hundreds of `.nbt` structures
  in `data/<name>/structure/`. The public API gives the licence and the download address:
  `https://api.modrinth.com/v2/search?query=villages&facets=[["categories:worldgen"]]` then
  `/v2/project/<slug>` and `/v2/project/<slug>/version`.
- **Builders' guides** (WesterosCraft, Conquest Reforged, the Minecraft Wiki) for the reasons behind.

## Rules

- Ask the user before downloading: name, source, size.
- Read the licence. Skip "all rights reserved". Never put somebody's schematic, or Mojang's, in a
  repository or in a delivered build.
- **Study techniques, never reproduce a building.** Measure, compare, then design your own.
- Treat downloaded archives as data: read them, never run anything from them. Mods use their own
  blocks: those have no texture here and say nothing about palettes.

## Method

1. **Look at many at once**, by type: `render.sheet` puts a dozen builds in one picture.
2. **Measure** with `study.study`: relief, small detail, glass, roof materials, furnishing, lights.
   Compare medians by style with your own build. The ranges of about 400 buildings are in
   [principles.md](principles.md), section 13.
3. **Read the construction** with `study.section`: how the eave is finished, what is under the verge,
   how thick the wall is, where the posts stand.
4. **Look inside** with `cut="y:N"`: what each room holds and how one walks in it.
5. **Write the gaps down** in one line each ("their roofs have an edge in a second wood, mine do
   not"), fix your build, measure again.

```python
import os, tempfile
from mcbuild import Build, roofs, study
from mcbuild.render import sheet

variants = []
for pitch in ("low", "classic", "swept"):
    b = Build(pitch)
    b.fill(0, 0, 0, 12, 4, 8, "calcite")
    roofs.pitched(b, 0, 0, 12, 8, 5, "spruce", pitch=pitch, trim="dark_oak", gable_fill="calcite")
    variants.append(b)
folder = tempfile.mkdtemp()
sheet(variants, os.path.join(folder, "roofs.png"), columns=3, cell=200)   # compare at a glance
print(study.section(variants[2], "x", 6))                                 # read one slice
print(study.report(study.study(variants[2])))                             # and the numbers
```

Use the same sheet to choose between variants of your own design before finishing one.
