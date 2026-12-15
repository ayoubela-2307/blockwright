# Nordic (longhouses, stave churches, northern villages)

For "viking", "nordic", "Scandinavian", "longhouse", "stave church", "taiga" requests.

## Palette

- **Foundation:** low rough stone: cobblestone, stone, mossy patches.
- **Walls:** spruce planks between log posts; hardly any plaster.
- **Frame:** stripped spruce logs against bark logs: light on dark.
- **Roof:** spruce or dark oak, huge; deepslate on richer halls. No turf in full blocks: beside grass it reads as a terrain bug, not as a roof.
- **Accent:** shields (banners), campfires, iron chains and lanterns, hay, bone, red wool.

```python
from mcbuild import Material

def palette():
    return {
        "foundation": Material([("cobblestone", 4), ("stone", 2), ("mossy_cobblestone", 1)], seed=1),
        "wall": "stripped_oak_wood[axis=y]",                # pale staves: spruce would melt into the dark roof
        "frame": "stripped_spruce_log[axis=y]",
        "frame_family": "spruce",
        "roof": Material([("dark_oak_planks", 3), ("spruce_planks", 1)]),
        "roof_family": "dark_oak",
        "trim_family": "spruce",
        "accent": "red_wool",
    }
```

## Shapes and roofs

- **Longhouse with bowed walls, raised ridge, horned gables, lower byre, longship at its jetty:** read `examples/gallery/nordic_longhouse.py`.

- One long room, two or three times longer than wide, with the door in a gable end or a porch.
- **The roof is the building:** `pitch="steep"` or `"swept"`, starting 3 blocks above the ground and taking two thirds of the height.
- Verges crossed at the ridge like horns: continue the trim two blocks past the top.
- Halls and churches stack two or three roofs of the same pitch, each smaller than the one below.

## Proportions

- Walls 3 high, roof 8 to 12 high for a hall 11 wide.
- A post every 3 blocks, set one block proud, like a ship's ribs.
- Few windows: small, high, or none; light comes from the door, the smoke hole and the fire.

## Signature details

- A long hearth of campfires in the middle of the hall, benches and tables on both sides.
- Crossed or carved gable ends, shields along the walls, a smoke hole on the ridge.
- Outside: hay, barrels, a boat or a drying rack, dirt paths, dark spruces.

## Avoid

- 45° roofs of a single wood; white plaster; large panes of glass.
- Bright colours beyond one red accent.
