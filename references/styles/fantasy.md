# Fantasy (wizard towers, elven halls, storybook cottages)

For "magical", "wizard", "elf", "fairy", "enchanted" requests, and when a vague request
would benefit from something more dramatic than medieval.

## Palette

- **Foundation:** deepslate and tuff, mossy, with roots and rocks around it.
- **Walls:** stone and deepslate bricks, or white plaster with curved timber; purpur or prismarine for magical towers.
- **Frame:** stripped dark oak, mangrove or cherry wood, curved with `bezier`.
- **Roof:** steep, often purple, blue or green: purpur, warped planks, prismarine, deepslate tiles.
- **Accent:** amethyst, glowing blocks (lanterns, sea lanterns, shroomlights), copper, gold.

```python
from mcbuild import Material

def palette():
    return {
        "foundation": Material([("deepslate_bricks", 3), ("cobbled_deepslate", 2), ("tuff", 1)], seed=1,
                               gradient=(0, 3, [("moss_block", 1), ("mossy_cobblestone", 2)])),
        "wall": Material([("stone_bricks", 4), ("polished_andesite", 1), ("cracked_stone_bricks", 1)], seed=2),
        "frame": "stripped_dark_oak_log[axis=y]",
        "frame_family": "dark_oak",
        "roof": Material([("purpur_block", 3), ("amethyst_block", 1)], scale=2.0),
        "roof_family": "purpur",
        "accent": Material([("amethyst_block", 2), ("sea_lantern", 1)]),
    }
```

## Shapes and roofs

- **Exaggerated silhouettes:** tall thin towers, `roofs.spire` with a height of 4–6× the radius, roofs taller than the walls.
- Towers that lean or step out as they rise (each upper section 1 block wider, on corbels).
- Curves: `ellipsoid` and `dome` for rooms, `bezier` buttresses and roots, `arch` doorways.
- Several roof heights clustered together; small turrets on corners.

## Proportions

- Towers 5–8× as tall as wide; roofs ½ to 1½× the wall height.
- Doors and windows taller than usual (3–4 high, arched).
- Storybook cottages: low walls (3), huge roofs, chimneys taller than the ridge.

## Signature details

- Glowing windows (glass with a light block behind), lanterns on chains.
- Overgrown base: moss, roots (`bezier` with radius 1), vines, flowers, a giant tree nearby.
- Spiral stairs around or inside towers; floating details are allowed only if connected by chains or roots.
- Crooked chimneys and spires.

## Avoid

- Symmetric boxes; normal-height roofs; too many saturated colours at once (one roof colour + one accent).
- Using glowing blocks as whole walls.
