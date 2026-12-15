# Nature and small details

What makes a build feel real is mostly what surrounds it: trees that grew, ground that was walked on,
things people left there. This file comes from about 190 hand-made trees under open licences, measured
block by block, from Mojang's own features, and from builders' tutorials.

## Trees

`nature.tree(b, x, y, z, kind, size=..., seed=...)`. **Never place two with the same seed and size.**

| Kind | Silhouette | Where |
|---|---|---|
| `oak` | Broad, bumpy crown on spreading boughs | Villages, meadows, lone landmark |
| `birch` | Tall, slender, light tufts along the trunk | Edges of woods, in groups |
| `dark_oak` | Heavy trunk, wide dense roof | Old forest, castles, spooky places |
| `spruce` | Narrow cone of drooping tiers | Mountains, north |
| `pine` | Long bare trunk, flat clouds on top | Dry hills, coast, Japanese gardens |
| `cypress` | Dark column | Villas, avenues, cemeteries, Italy |
| `poplar` (26.3) | Flame, one autumn colour per tree | Along roads and rivers, autumn |
| `cherry` | Low, wide, layered pink clouds | Japanese gardens, orchards |
| `azalea` | Small, round, flowering | Gardens, near houses |
| `willow` | Curtains of leaves almost to the ground | Beside water, only there |
| `jungle` | High trunk, umbrella crown, vines | Tropics |
| `palm` | Curved stem, arching fronds | Beaches, oases |
| `acacia` | Splits low, flat roofs of leaves | Savanna, desert edge |
| `mangrove` | Raised on arching roots | Swamp, shore |
| `pale_oak` | Grey, with hanging moss | Haunted places |
| `dead` | Bare forked branches, fence twigs | Ruins, wasteland, one in a wood |

Sizes: `small` 6–10 blocks, `medium` 10–18, `large` 17–29, `huge` 25–40; `height=` for anything else, up to 60 and
more. `leaves=` puts other leaves on the same shape (`leaves="cherry"`, `leaves=["orange_poplar", "oak"]`).

**What real ones have in common** (and what to check on a tree of your own):

- **Bark on every side:** `_wood` blocks, not `_log`: no sawn rings on a living branch.
- **A foot:** 8–10 blocks of wood on the ground for a 20-block oak, 4 a quarter of the way up, 1 at the top. Roots
  are uneven; one climbs the trunk.
- **A lean:** the top is about 3 blocks away from the foot on a large tree. No straight posts.
- **5–7 boughs**, at different heights, in all directions, the low ones longer. Long ones fork.
- **Small tufts at the ends**, 2–3 blocks in radius, flatter below than above. Leaves are never more than 4 blocks from
  wood. **The sky shows between them.** One big ball is the mark of a beginner.
- **Conifers are narrow:** 24 tall for 7 wide.
- Leaves on the trunk itself are rare, except birch and conifers.

### Woods

`nature.woods(b, ground, ("oak", "birch"), density, keep=path_cells)` plants mixed ages in groves, with clearings
and the right floor: podzol under conifers, litter under broad-leaved trees, petals under cherries, a fallen
trunk now and then. Keep a view of the building: pass as `keep` the cells between it and the visitor. Three sizes
in view at once, dense behind the building, open in front.

- **Frame, do not hide:** one large tree beside the house, overhanging the roof a little; small ones far behind.
- **Edges:** bushes and small trees at the border of a wood, large ones inside.
- Odd groups of 3 or 5, never a row (except avenues, where the row is the point).

## Ground

- **Trails** (`nature.trail`): curved, 2–3 wide, trodden in the middle (`dirt_path`), frayed into the grass at the rim through
  coarse dirt. A path goes **from a door to a place**, around obstacles, not across them. Do not alternate blocks
  like a chessboard: colours must move in patches.
- **Undergrowth** (`nature.undergrowth`): in drifts, dense at the foot of walls, rocks and trunks, thin in the open. One
  flower per patch. Call it last, with a density of 0.1 to 0.2 around a house.
- **Rocks** (`nature.boulders`): a big one half buried, smaller ones beside it, pebbles and ferns. Broken faces, moss on top. Same
  stone everywhere in a scene. They belong to slopes, river banks and bends of a path.
- **Waterfalls** (`nature.cascade`): never a sheet of water out of a flat wall, and never a block of rock put there to carry it. The mountain comes
  first: two or three cliffs of uneven height with ledges between them, under a higher crest; the stream springs in a cleft, runs on the ledges,
  falls on the cliffs, and lands among boulders.
- **Ponds** (`nature.pond`): irregular bank of soil and a little sand, reeds in clumps on one side, lily pads in one corner,
  weeds below. No ring of sand all around. A willow, a bench or a jetty gives it a reason.
- **Bushes** (`nature.bush`): two or three lobes, darker leaves below. At corners, beside doors, along fences.
- **Fallen trunks and stumps** (`nature.fallen_log`, `nature.stump`): the stump, then the trunk one or two blocks away, moss and
  mushrooms on it. One per scene.
- **Old walls** (`nature.overgrow`): vines in patches from ledges, leaves at the foot, moss on sills. `amount` 0.15 on a house
  people live in, 0.35 on an old tower, 0.8 on a ruin. Call it before furnishing the ground, with a `box`.

## Signs of life

`props` holds the small outdoor things. Put each **where it would be used**, within a few steps of its user:

| Thing | Where |
|---|---|
| `well` | The middle of a village, or a few steps from the kitchen door |
| `lamp_post` | At turns and forks of a path, at a bridge, every 10–14 blocks, never in front of a door |
| `bench` | Against a wall in the sun, facing a pond or a view |
| `woodpile` | Under the eaves, by the back door |
| `garden_bed`, `scarecrow` | Behind a fence, on flat ground beside the house |
| `flower_bed` | At the foot of the front wall, tall plants at the back |
| `cart`, `crates` | Beside a shop, a barn, a gate, loaded with what is made there |
| `fence_line` | Around fields; it follows the ground and is not perfect (`worn=0.1`) |
| `campfire_ring` | In a clearing, at the edge of a wood |

- **Three or four per house** are enough. Each needs empty space around it.
- Ask what happens here: who lives there, what did they do this morning? An axe-cut stump beside the woodpile, a cart half
  loaded, a gate left open tell more than ten lanterns.

## Order

Terrain, then buildings, `overgrow`, trails, props, water and rocks, trees and `woods`, and `undergrowth` last: each step
respects what is already there.

```python
from mcbuild import Build, nature, props
b = Build("clearing")
ground = nature.terrain(b, -20, -20, 20, 20, 0, 1.5, scale=24, seed=3)
nature.trail(b, [(-20, 4), (-6, 1), (5, 5), (20, 2)], ground, 3, seed=1)
path = {c for c in ground if "path" in b.get(c[0], ground[c], c[1])}
props.lamp_post(b, -5, ground[(-5, -2)] + 1, -2, facing="south")
props.bench(b, 4, ground[(4, 8)] + 1, 8, facing="north")
nature.pond(b, 9, -9, 5, ground, depth=3, seed=2)
nature.tree(b, 3, ground[(3, -13)] + 1, -13, "willow", size="medium", seed=4)
nature.boulders(b, 15, -4, ground, 2.0, 3, seed=5)
nature.woods(b, ground, ("oak", "birch"), 0.5, keep=path, seed=6)
nature.undergrowth(b, ground, 0.15, seed=7)
```

## Common mistakes

- Trees in a straight row, all the same height, or all one species in perfect rotation.
- A tree touching a window or growing through a roof. Leaves stop at walls by themselves, the trunk needs its own place.
- Flowers everywhere like confetti; a lantern every 4 blocks.
- A flat green carpet around a rich building: the eye sees the step in quality at once.
- Detail at one scale only: mix big shapes (a tree, a rock), middle ones (a bush, a cart) and small ones (a button, a fern).
