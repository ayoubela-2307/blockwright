# Validation requests

Eight requests, four precise and four vague, built by following `SKILL.md` as a user would
trigger it. Scripts: `examples/gallery/`; renders: `docs/gallery/`.

| # | Kind | Request | Mode | Script |
|---|---|---|---|---|
| 1 | precise | A 30-block-tall round deepslate tower with a spiral staircase inside and a conical roof. | direct | `deepslate_tower.py` |
| 2 | precise | A 15×11 two-storey medieval house: cobblestone base, oak frame, gable roof, 6 windows. | direct | `medieval_house.py` |
| 3 | precise | A stone arch bridge spanning 24 blocks over a river, 5 wide, lanterns every 6 blocks. | direct | `stone_bridge.py` |
| 4 | precise | A three-tier Japanese pagoda, 9×9 at the base, dark-oak posts, deepslate-tile roofs with upturned eaves. | direct | `japanese_pagoda.py` |
| 5 | vague | A small fishermen's village. | subagent (4 parts) | `fishing_village.py` |
| 6 | vague | A giant tree. | direct | `giant_tree.py` |
| 7 | vague | A castle on a hill. | subagent (4 parts) | `castle_on_hill.py` |
| 8 | vague | A cozy modern house. | direct | `modern_house.py` |

Run one with `python examples/gallery/<script>` (outputs go to `out/gallery/`).
Set `BLOCKWRIGHT_PACK` to a resource pack or a client jar to render them with other textures than the bundled ones.
