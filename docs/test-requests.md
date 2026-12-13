# Validation requests

Seventeen requests, four precise and thirteen vague. Each was given to a Claude that had never seen the project, with nothing
but the skill (version 0.8, then 0.8 with the fixes of the first builds) and without the example script of its own request. Nobody
answered questions, and the builds were not retouched. Scripts: `examples/gallery/`; renders: `docs/gallery/`.

| # | Kind | Request | Script |
|---|---|---|---|
| 1 | precise | A 30-block-tall round deepslate tower with a spiral staircase inside and a conical roof. | `deepslate_tower.py` |
| 2 | precise | A 15×11 two-storey medieval house: cobblestone base, oak frame, gable roof, 6 windows. | `medieval_house.py` |
| 3 | precise | A stone arch bridge spanning 24 blocks over a river, 5 wide, lanterns every 6 blocks. | `stone_bridge.py` |
| 4 | precise | A three-tier Japanese pagoda, 9×9 at the base, dark-oak posts, deepslate-tile roofs with upturned eaves. | `japanese_pagoda.py` |
| 5 | vague | A small fishermen's village. | `fishing_village.py` |
| 6 | vague | A giant tree. | `giant_tree.py` |
| 7 | vague | A castle on a hill. | `castle_on_hill.py` |
| 8 | vague | A cozy modern house. | `modern_house.py` |
| 9 | vague | A cottage in the woods. | `forest_cottage.py` |
| 10 | vague | A medieval tavern with rooms upstairs. | `coaching_inn.py` |
| 11 | vague | A small farm with a windmill, a barn and fields. | `windmill_farm.py` |
| 12 | vague | A wizard's tower at the edge of a cliff with a river below, something impressive. | `wizard_cliff.py` |
| 13 | vague | A Parisian corner building with a cafe on the ground floor. | `paris_corner.py` |
| 14 | vague | A chalet in the mountains. | `alpine_chalet.py` |
| 15 | vague | A viking longhouse. | `nordic_longhouse.py` |
| 16 | vague | A desert house with terraces. | `desert_house.py` |
| 17 | vague | A traditional Japanese house with a garden. | `japanese_house.py` |

Run one with `python examples/gallery/<script>` (outputs go to `out/gallery/`).
Set `GABLECRAFT_PACK` to a resource pack or a client jar to render them with other textures than the bundled ones.
