# Recent blocks and versions

A block that is newer than the player's game is simply missing once placed. Every block here knows
the version that brought it.

```python
from mcbuild import Build, versions
b = Build("hut")
b.fill(0, 0, 0, 4, 3, 4, "snow_bricks")
assert versions.needs(b) == ("26.4", ["snow_bricks"])      # the minimum version, and why
assert versions.block_version("poplar_planks") == "26.3"   # None: 1.20.1 already had it
```

- `finish`, `mcbuild info`, `live status` and the 3D page all state the **minimum version**. Give it
  to the user with the schematic: "needs Minecraft 26.4 or later".
- **Before using a recent block, know the user's version** (`setup`, or ask). If it is older, use the
  substitute below, or ask whether they will play the newer version.
- The 3D page lists every block, with its version on it, highlighted when the user's game is older.

## What came when, and what it is good for

| Version | Blocks | Use | Before that |
|---|---|---|---|
| 26.4 | **Calcite family:** `calcite` stairs, slab, wall; `polished_calcite` and `polished_calcite_bricks` with all shapes; `calcite_pillar` | The pale masonry that was missing: walls, cornices, steps and battlements in one colour | `calcite` with `smooth_quartz` or `polished_diorite` stairs |
| 26.4 | **Snow bricks:** `snow_bricks` with stairs, slab, wall | Igloos, frozen keeps, snow-covered copings; pure white with visible joints | `snow_block`, `white_concrete` |
| 26.4 | **Packed ice bricks** with all shapes, `chiseled_packed_ice` | Ice palaces, accents and floors, opaque pale blue | `packed_ice`, `blue_ice` |
| 26.4 | `icicle`, `ice_crystal` | Under eaves and arches (`nature.icicles`), crystals in caves and on rocks | `pointed_dripstone` (brown: for caves, not ice), `amethyst_cluster` |
| 26.4 | `brittle_ice`, `chiseled_soulshale` | Thin ice on ponds; carved dark accent | `ice`, `chiseled_deepslate` |
| 26.3 | **Wool and concrete stairs and slabs**, 16 colours | Tents, awnings, sofas, cushions on benches; smooth modern roofs and steps | Full blocks and carpets |
| 26.3 | **Poplar** wood, leaves in red, orange and yellow, `shelf_mushroom`, `red_shrub`, `straw_bed` | A pale wood; autumn gardens; camps | `birch`, `oak` |
| 26.2 | **Cinnabar** (dark red) and **sulfur** (dull yellow), raw, polished and bricks, all shapes; `sulfur_spike` | Red or ochre masonry with every shape, desert and oriental trims | `red_nether_bricks`, `cut_sandstone` |
| 1.21.9 | Copper bars, chains, lanterns, torches, chests; wooden shelves | Warm or green metal details; furnished walls | Iron bars, `iron_chain`, `lantern`, `bookshelf` |
| 1.21.5 | `leaf_litter`, `wildflowers`, `bush`, `firefly_bush`, dry grasses | Forest floors and gardens | `nature.undergrowth` flowers, `fern` |
| 1.21.4 | **Pale oak**, pale moss, **resin bricks**, eyeblossoms | White-grey timber; bright orange trim | `birch`, `bricks` |
| 1.21 | **Tuff** and tuff bricks, all shapes; copper bulbs, grates, doors, trapdoors | Grey-green masonry; industrial details | `andesite`, `stone_bricks` |

Recent families work like the others: `family("calcite").stairs`, `family("snow_brick").wall`,
`family("red_wool").slab`, `roofs.pitched(..., "packed_ice_brick")`.

## Palettes that work

Checked with `paint.jumps` in the official textures: neighbours differ little, with the same tint.

- **Pale wall, light to dark (26.4):** `calcite`, `polished_calcite`, `polished_calcite_bricks`,
  `polished_diorite`, `diorite`, `stone`. The first three are so close that they read as one
  stone, worn: ideal for `paint.weather`.
- **Ice, light to dark (26.4):** `packed_ice`, `chiseled_packed_ice`, `packed_ice_bricks`. Keep it
  apart from the snow whites: white to blue is a jump, so separate them with a moulding, never mix
  them in one wall.
- **Red masonry (26.2):** `polished_cinnabar` with `cinnabar_bricks`. Raw `cinnabar` is browner: use it
  for rock, not in the wall.
- **Ochre (26.2):** `sulfur`, `polished_sulfur`, `sulfur_bricks` blend freely.

## Icicles

`nature.icicles(b, x, y, z, length)` gives each level its shape and stops at what is below. Vary the
lengths, leave gaps, hang them from stairs, slabs and beams, and keep them off doors.

```python
from mcbuild import Build, nature, roofs
from mcbuild.noise import hash01
b = Build("frozen_eave")
b.fill(0, 0, 0, 12, 4, 6, "snow_bricks")
roofs.pitched(b, 0, 0, 12, 6, 5, "packed_ice_brick", trim="snow_brick", gable_fill="snow_bricks", overhang=2)
for x in range(-1, 14):
    if hash01(x, 0, 0, 7) > 0.45:
        nature.icicles(b, x, 4, -2, 1 + int(hash01(x, 1, 0, 7) * 3))
```

## Entities are not blocks

Cushions (26.3), item frames, paintings, armour stands and minecarts are **entities**: they cannot be
placed or kept by this toolkit. For a seat, use `stairs`, or a wool slab (26.3) or a carpet for the
look of a cushion, and tell the user they can add real ones in game.

## A version this file does not know

`python tools/update_blocks.py <folder of client jars>` (in the repository) rebuilds the list of blocks,
their versions and colours. Until then, a newer block from the user's own `.jar` still shows in the 3D
page, without a version.

`iron_chain` was called `chain` before 1.21.9: one of them is enough for `finish` to ask for 1.21.9. For an older game pass
`finish(..., version="1.21.4")`: the old name is written.
