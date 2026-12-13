# Japanese (temples, pagodas, tea houses, torii)

For "Japanese", "pagoda", "temple", "shrine", "zen", "samurai" requests.

## Palette

- **Foundation:** raised stone platform (stone bricks, polished andesite) with steps.
- **Walls:** white panels (white concrete, calcite) between wooden posts, or wood panels (stripped spruce).
- **Frame:** dark oak or stripped spruce posts and beams; red (crimson) for shrines and torii.
- **Roof:** dark grey tiles: deepslate tiles or dark prismarine, with wide overhangs.
- **Accent:** red (crimson wood, red terracotta), lanterns, bamboo, cherry trees, water.

```python
from mcbuild import Material

def palette():
    return {
        "foundation": Material([("stone_bricks", 3), ("polished_andesite", 2), ("andesite", 1)], seed=1),
        "wall": Material([("white_concrete", 5), ("calcite", 1)], seed=2),
        "frame": "stripped_spruce_log[axis=y]",
        "frame_family": "spruce",
        "roof": Material([("deepslate_tiles", 4), ("cracked_deepslate_tiles", 1)]),
        "roof_family": "deepslate_tile",
        "accent": "crimson_planks",
    }
```

## Shapes and roofs

- Buildings stand on a platform 1–3 blocks high, with a veranda (engawa) of slabs around them.
- Houses and halls: **hip-and-gable roof** (`roofs.irimoya`, overhang 2–3), pale gable ends. **Hip roofs** on small pavilions; for pagodas, one roof per tier, each tier 2 blocks narrower.
- **Upturned eaves:** at each roof corner, put the last 1–2 stairs one layer higher (upside-down stairs under them), so the corners lift.
- Torii gates: two posts and two beams, the top one longer with upturned ends.

## Proportions

- Low, wide halls: wall height 4–5, roof height about the same, overhang 2.
- Pagodas: 3 or 5 tiers, base 9–11 wide, each tier 3–4 high, finial (iron chain + lantern, lightning rod) on top.
- Posts every 2–3 blocks; panels between them.

## Signature details

- Paper-screen walls: white panels with spruce trapdoors or fences as lattice.
- Stone lanterns (walls, slabs, a lantern inside), gravel gardens (raked: gravel with stone paths), koi ponds, bamboo, cherry trees.
- Red accents only on shrines and gates.

- **Pagoda:** each storey 2 blocks narrower than the one below, its roof a skirt 3 blocks deep around the walls (not a closed `hip`), corners raised
  *and* pushed out one block so that the upturn shows from the front. Read `examples/gallery/japanese_pagoda.py`.

- **House with a garden:** shoji from birch doors and trapdoors, veranda, walled garden with a roofed gate, raked gravel, tea house: read
  `examples/gallery/japanese_house.py`. Dig one `nature.pond` per garden: two that overlap give two water levels.

## Avoid

- Steep 45° gable roofs without overhang (that is medieval); cobblestone; glass walls.
- Too much red: it is an accent, not the main colour.
