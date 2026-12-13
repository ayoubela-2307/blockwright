# Alpine (chalets, mountain inns, farmhouses)

For "chalet", "alpine", "Swiss", "Austrian", "mountain house", "ski lodge" requests.

## Palette

- **Two materials, one above the other** (`wall` below, `cladding` of honey timber above); snow line, cascade, granary: read
  `examples/gallery/alpine_chalet.py`.
- **Foundation and ground floor:** pale masonry: calcite, or stone bricks on rough ground.
- **Walls (upper floors):** dark horizontal planks, spruce or dark oak, inside a log frame.
- **Frame:** stripped dark oak or spruce logs, with the beam ends showing under the eaves.
- **Roof:** dark oak slabs, very wide and flat, spruce underneath.
- **Accent:** flower boxes everywhere, red or white shutters, a stone chimney, stacked firewood.

```python
from mcbuild import Material

def palette():
    return {
        "foundation": Material([("cobblestone", 3), ("stone", 2), ("andesite", 1)], seed=1),
        "wall": "calcite",
        "cladding": "spruce_planks",
        "frame": "stripped_dark_oak_log[axis=y]",
        "frame_family": "dark_oak",
        "roof": "dark_oak_planks",
        "roof_family": "dark_oak",
        "trim_family": "spruce",
        "accent": "red_wool",
    }
```

## Shapes and roofs

- A compact, broad block, often half buried in the slope: the stone floor opens downhill only.
- **Low roof:** `roofs.pitched(..., pitch="low", overhang=2)`, the ridge pointing at the view, so the main facade is the wide gable.
- The wooden floors jut out by one block over the masonry, on beam ends or upside-down stairs.

## Proportions

- Wider than tall: 11–15 wide, two storeys of 4 plus the loft; the roof is only a quarter of the height.
- Eaves 2 blocks out on every side: the shadow under them is the signature.
- Windows small (1 wide, 2 high) and numerous, in pairs.

## Signature details

- A balcony across the whole gable, trapdoor or fence railing, with flowers along it.
- `elements.flower_box` under every window of the wooden floors.
- Firewood stacked against the stone wall, a bench by the door, a well or trough.

## Avoid

- Steep roofs (that is nordic or medieval); grey stone above the ground floor.
- Shallow eaves: below 2 blocks the chalet turns into a shed.
