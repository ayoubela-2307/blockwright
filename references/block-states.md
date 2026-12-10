# Block states cheat sheet

A block state is `minecraft:<id>[property=value,...]`. Wrong properties are the second
cause of builds that need fixing by hand (after flat walls). This sheet lists the ones
that matter for building, what they look like, and what `finalize` sets for you.

Directions: **north = -z, south = +z, west = -x, east = +x**.

## What `finalize` fixes for you

`finish()`, every save and every render run `finalize`, so you never set these:

- **Stair corners:** `shape` (`straight`, `inner_left`, `inner_right`, `outer_left`, `outer_right`) from the neighbouring stairs.
- **Connections:** glass panes, iron bars, fences and walls connect to their neighbours (`north/south/east/west`, walls also `up`).
- **Two-block things:** door upper halves, tall plants (`tall_grass`, `large_fern`, `sunflower`...), bed heads.

## What you must set yourself

### `facing` — stairs

The side of the **tall half** (the back of the step). On a roof, the tall half points up the
slope, so the north slope of a gable uses `facing=south`.

- `minecraft:oak_stairs[facing=south,half=bottom,shape=straight]` — a normal step; you climb it going south.
- `minecraft:stone_brick_stairs[facing=north,half=top,shape=straight]` — upside down, used for cornices, window sills and eaves.

### `half` — stairs, trapdoors

`bottom` sits on the floor of the cell, `top` hangs from its ceiling.

- `minecraft:spruce_trapdoor[facing=north,half=top,open=false]` — a thin plate at the top of the cell.

### `type` — slabs

`bottom`, `top` or `double` (a full block).

- `minecraft:smooth_stone_slab[type=bottom]`
- `minecraft:oak_slab[type=top]` — a ceiling or the underside of a floor.

### `axis` — logs, wood, pillars, chains, basalt

The direction the grain runs: `y` vertical (posts), `x` east–west, `z` north–south (beams).

- `minecraft:dark_oak_log[axis=y]` — a post.
- `minecraft:stripped_spruce_log[axis=x]` — a beam running east–west.
- `minecraft:quartz_pillar[axis=y]`

### `facing`, `half`, `hinge`, `open` — doors

`facing` is the direction you face when you walk in, so for a door in a wall whose outside
faces north, `facing=south`. `elements.door` does this for you.

- `minecraft:oak_door[facing=south,half=lower,hinge=left,open=false,powered=false]`

### `facing`, `open` — trapdoors as shutters

An open trapdoor stands up against the side of its cell **opposite** to `facing`.
For a shutter in front of a wall whose outside faces north (the shutter cell is north of the
wall), use `facing=north,open=true`: the panel lies flat against the wall.

- `minecraft:spruce_trapdoor[facing=north,half=bottom,open=true]`

### `facing` — wall decorations

Wall torches, ladders, wall signs and buttons use `facing` = the direction they point away
from the block they hang on.

- `minecraft:wall_torch[facing=east]` — hangs on the block to its west, pointing east.
- `minecraft:ladder[facing=north]` — hangs on the block to its south.

### `hanging` — lanterns

- `minecraft:lantern[hanging=true]` — under a beam or a ceiling.
- `minecraft:lantern[hanging=false]` — standing on a block.

### `persistent` — leaves

Leaves placed by hand must not decay: always `persistent=true`. `nature.tree` and `nature.bush` do it.

- `minecraft:oak_leaves[persistent=true]`

### `waterlogged` — stairs, slabs, fences, lanterns...

`true` fills the block with water: docks, flooded ruins.

- `minecraft:oak_slab[type=bottom,waterlogged=true]`

### `lit` — campfires, lanterns-like blocks, furnaces

- `minecraft:campfire[facing=north,lit=true,signal_fire=true,waterlogged=false]` — `signal_fire=true` makes tall smoke (chimneys).

### `snowy`, `distance`... — leave them

The game computes them. Do not set them.

## Quick reference: block ids that are easy to get wrong

- Plural full blocks, singular variants: `stone_bricks` but `stone_brick_stairs`, `stone_brick_slab`, `stone_brick_wall`. Same for `deepslate_tiles`, `nether_bricks`, `mud_bricks`, `tuff_bricks`.
- `bricks` (the block) but `brick_stairs`.
- Nether woods: `crimson_stem`, `crimson_hyphae` (not `_log`, `_wood`).
- `short_grass` (since 1.20.3), not `grass`.
- `dirt_path`, not `grass_path`.

Use `family("stone_brick").stairs` instead of typing ids: it is always right. `lint` reports
ids that do not exist (`unknown_block`).

Valid examples of each, for reference:

- `minecraft:stone_brick_wall[up=true]`
- `minecraft:deepslate_tile_stairs[facing=east,half=bottom,shape=straight]`
- `minecraft:crimson_stem[axis=y]`
- `minecraft:mud_brick_slab[type=bottom]`
