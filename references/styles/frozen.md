# Frozen (ice palaces, igloos, northern keeps)

For "ice", "snow", "frozen", "winter palace", "igloo", "Frostbite" requests. The palette needs
**Minecraft 26.4**; for older games, use the substitutes in `older_palette()`.

## Palette

- **Foundation:** packed ice and stone, as if the building grew out of the glacier.
- **Walls:** snow bricks in large calm surfaces, with smooth snow blocks; white, hardly textured.
- **Frame:** packed ice bricks: buttresses, corners, arches and string courses, pale blue on white.
- **Roof:** steep, in packed ice bricks; or a dome in snow bricks for an igloo.
- **Accent:** chiseled packed ice, icicles, ice crystals, blue glass; warm light behind it.

```python
from mcbuild import Material

def palette():
    return {
        "foundation": Material([("packed_ice", 3), ("packed_ice_bricks", 2)], seed=1),
        "wall": Material([("snow_bricks", 5), ("snow_block", 2)], scale=3.0, seed=2),
        "frame": "packed_ice_bricks",
        "frame_family": "packed_ice_brick",
        "roof": Material([("packed_ice_bricks", 4), ("packed_ice", 1)], seed=3),
        "roof_family": "packed_ice_brick",
        "trim_family": "snow_brick",
        "accent": "chiseled_packed_ice",
    }

def older_palette():                                  # any version from 1.20.1
    return dict(palette(), wall="snow_block", foundation="packed_ice", frame="packed_ice",
                frame_family="smooth_quartz", roof="packed_ice", roof_family="deepslate_tile",
                trim_family="smooth_quartz", accent="blue_ice")     # no blue stairs before 26.4: dark roofs
```

## Shapes and roofs

- Verticals everywhere: tall pointed windows, buttresses that end in `ice_crystal`, slender spires
  (`roofs.spire` in `packed_ice_bricks`) with a flared foot.
- Steep or swept roofs (`roofs.pitched(..., pitch="steep", trim="snow_brick")`): snow slides off.
- Igloos: `shapes.dome` in snow bricks, 7–11 wide, a low barrel entrance facing away from the wind.
- The building rises from a frozen crag (`nature.crag` with packed ice, snow on every ledge).

## Proportions

- Towers 4 to 6 times as tall as wide, in clusters of different heights around the tallest.
- Windows 1 wide and 4 to 6 high, in groups of three.
- White surfaces up to 6 blocks wide between two blue verticals: larger ones look empty.

## Signature details

- Icicles of uneven lengths under eaves, arches and bridges (`nature.icicles`), never in a regular row.
- Warm light inside (lanterns, campfires) glowing through blue glass: the only warm colour.
- Snow layers on every flat top, frozen ponds (`ice`, a few cells of `brittle_ice`), dark spruces around.
- Floors in a chequer of packed ice bricks and polished calcite.

## Avoid

- Snow white and ice blue mixed at random in one wall: the tints jump. Give each its role.
- `ice` or `blue_ice` as a main wall: see-through or too saturated.
- Torches next to `ice` and snow layers: they melt in survival. Packed ice and snow bricks do not.
