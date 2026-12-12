# Medieval (European village, timber frame, stone keep)

The default for houses, villages, castles and bridges when the user gives no style.

## Palette

- **Foundation:** cobblestone, stone and mossy cobblestone, mossier at the bottom, for stone buildings and a low plinth (1–2 blocks) under timber houses; none when the user wants an all-wood build.
- **Walls:** light plaster infill (calcite with a little white concrete and polished diorite; white terracotta is pink next to them in the vanilla textures) or stone bricks for stone buildings.
- **Frame:** dark oak or spruce logs, posts and beams proud of the infill. Logs only as frame, never as panel infill; closed frames (`elements.timber_frame`).
- **Pale masonry (26.4):** `calcite`, `polished_calcite`, `polished_calcite_bricks` with their own stairs, slabs and walls: towers, cornices and battlements in one stone.
- **Roof:** spruce or dark oak stairs, or deepslate tiles for richer buildings, with the verges and the ridge in a second wood (`roofs.pitched(..., trim=)`).
- **Accent:** bricks for chimneys, lanterns, red or green banners, flower boxes.

```python
from mcbuild import Material

def palette():
    return {
        "foundation": Material([("cobblestone", 3), ("stone", 1), ("andesite", 1)], seed=1,
                               gradient=(0, 2, [("mossy_cobblestone", 2), ("cobblestone", 1)])),
        "wall": Material([("calcite", 5), ("white_concrete", 2), ("polished_diorite", 1)], scale=2.0, seed=2),
        "stone_wall": Material([("stone_bricks", 6), ("cracked_stone_bricks", 1), ("stone", 1)], seed=3,
                               gradient=(0, 4, [("mossy_stone_bricks", 2), ("mossy_cobblestone", 1)])),
        "frame": "dark_oak_log[axis=y]",
        "frame_family": "dark_oak",
        "roof": Material([("spruce_planks", 3), ("dark_oak_planks", 1)]),
        "roof_family": "spruce",
        "trim_family": "dark_oak",
        "accent": Material([("bricks", 4), ("mud_bricks", 1)]),
    }
```

## Shapes and roofs

- Rectangular footprints 7–13 wide, often with an annex or an L shape.
- **Gable roofs** (45°, overhang 1) with gable ends in planks or plaster; cross gables on bigger houses; hip roofs for inns.
- Upper storey jutting out by 1 block over the ground floor (jetty), supported by upside-down stairs.
- Stone towers are round or square with **battlements** on a corbelled head (`elements.machicolation`) or a slender **spire** (`roofs.spire`).

## Proportions

- Storeys 4–5 blocks; ground floor in stone up to 1–2 blocks, frame above.
- Roof height ≈ wall height; ridges run along the long side.
- Windows 1–2 wide, 2 high, one per bay between posts.
- Towers 3–4× as tall as wide; keeps square and massive.

## Signature details

- Frame pattern: posts every 3–4 blocks, a beam at each floor, optional diagonal braces (stairs) in larger bays.
- Window sills (upside-down spruce stairs), open trapdoor shutters, flower pots on sills.
- Chimney in bricks with a smoking campfire; a hanging lantern by the door.
- Cobblestone paths, fences, hay bales, barrels and a well in a village.

## Avoid

- Plaster without a frame (looks unfinished), oak planks everywhere, flat roofs, glass walls.
- Too many colours: keep plaster, dark wood, stone and one roof colour.
