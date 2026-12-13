# Desert (adobe villages, pueblos, oasis towns)

For "desert", "adobe", "pueblo", "Arabian", "oasis", "mesa" requests.

## Palette

- **Foundation:** sandstone or the wall itself, darker at the foot.
- **Walls:** one family of warm, close tones: smooth, cut and plain sandstone. For a mesa: terracotta and packed mud.
- **Frame:** almost none; beam ends in jungle or stripped acacia poke out of the walls.
- **Roof:** flat, a lived-in terrace behind a parapet (this style and modern only).
- **Accent:** terracotta bands, blue doors or cloth, coloured awnings, cactus, date palms, water.

```python
from mcbuild import Material

def palette():
    return {
        "foundation": Material([("sandstone", 3), ("cut_sandstone", 1)], seed=1),
        "wall": Material([("smooth_sandstone", 5), ("sandstone", 2), ("cut_sandstone", 2)], scale=2.5, seed=2),
        "frame": "stripped_jungle_log[axis=y]",
        "frame_family": "jungle",
        "roof": "smooth_sandstone_slab[type=bottom]",
        "roof_family": "smooth_sandstone",
        "trim_family": "cut_sandstone",
        "accent": "orange_terracotta",
    }
```

## Shapes and roofs

- **Stepped terraces, wind tower, awnings, parapets, slender date palms, a garden in the sand:** read `examples/gallery/desert_house.py`. Sand grows
  nothing by itself (`nature.undergrowth` needs soil): dead bushes and cacti by hand, green only round the water.

- Stacked boxes of different heights, each roof the terrace of the next; one tower rises above.
- **Flat roofs with a parapet:** one block high, lower in places, corners raised. `lint` reports `flat_roof`: expected here if the terrace is furnished.
- Narrow streets, courtyards with a pool, outside stairs from terrace to terrace.

## Proportions

- Volumes as tall as wide, 5–9 blocks; storeys of 4.
- Thick walls, windows 1 wide, set deep, few on the ground floor.
- The tower at least one and a half times the height of the house.

## Signature details

- Rows of beam ends below each terrace (`stripped_jungle_log` across the wall, every 2 blocks).
- Trapdoor shutters and lattices instead of glass; a terracotta band under the parapet.
- Cloth awnings on the terraces, carpets, pots, ladders against the walls.

## Avoid

- Random speckles of red on sandstone: use terracotta in bands.
- Grey stone, spruce, pitched roofs, large glass.
