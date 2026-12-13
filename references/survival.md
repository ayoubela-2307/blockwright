# Built in the game: light, physics, materials

A picture can look perfect and the build still disappoint in the game: monsters in the bedroom, sand that
fell, lanterns on the ground, 900 blocks the player does not have. These tools see it beforehand.

## Light

Monsters appear wherever block light is 0: every indoor floor needs some, attics, cellars and stair towers too.

- `interiors.furnish` hangs lanterns in the rooms it furnishes. **Finish every build with `light.brighten(b)`**: it finds
  the dark places that remain and hangs a lantern in each, on a chain when the ceiling is high, never in a doorway.
- `lint` says `dark` when some are left. `light.dark(b)` lists them.
- Other lamps: `light.brighten(b, "soul_lantern")` in the Nether style or near ice (it does not melt it).
- A file the user already has: `mcbuild light castle.litematic "castle lit.litematic"`.
- Outside, a lamp at each door and every 6 to 9 blocks along the paths (`props.lamp_post`).

## What the game breaks

As soon as something moves next to a block, the game checks it. `lint` reports it before:

| Kind | Means | Do |
|---|---|---|
| `would_drop` | It falls off, falls down, decays or turns to dirt | `physics.mend(b)`, or put the missing support |
| `would_flow` | Water or lava that spreads into the air beside it | Bank it; leave it when a waterfall is wanted |
| `would_melt` | Ice or snow beside a strong light | `packed_ice`, `snow_block`, or a soul lantern |

Mistakes everybody makes: a lantern hanging from a **top slab or an upside-down stair** (nothing to hang from: their lower face
is not at the edge of the block), a torch on a stair, flowers on stone or on a path, sand or gravel over a void, a banner on a
fence's empty side. `physics.mend(b)` turns lanterns over, makes sand into sandstone, keeps leaves from decaying, and
removes what cannot hold. Doors and ladders are left to you.

## Only the blocks the player has

Ask survival players what they have: a list in their words is enough (`oak planks 5 stacks`, `*_log`, `#wool`, `1 shulker`). Litematica's
material list works too.

```python
from mcbuild import Build, stock
b = Build("hut")
b.fill(0, 0, 0, 6, 0, 6, "stone_bricks")
b.walls(0, 1, 0, 6, 3, 6, "spruce_planks")
have = stock.Stock("oak planks 3 stacks\ncobblestone")
print(stock.table(b, have))                      # what it costs, what LACKS
b, report = stock.fit(b, have)                   # nearest colours, same shapes, walls before foundations
assert report["missing"] == []
```

- **Better: design with the list from the start** (choose the palette among it), and use `fit` for what is left.
- Always look at the result of `fit`: wood stays wood and stone stays stone, but a close colour can still make a dull wall.
- The natural ground of the plot is not counted. `mcbuild materials build.litematic --have mine.txt --fit "mine.litematic"`.

## Built after a picture

```python
# no-run
from mcbuild import likeness
r = likeness.compare(b, "photo.jpg", view="south", above=1, out="likeness.png")
print(r["score"], r["proportions"], r["notes"])
```

1. **Look at the picture first**: count storeys, bays, roof shapes; note the proportions (width / height).
2. Build the masses and the roofs alone, then compare. The picture shows the reference in blue, the build in orange, both in grey.
3. Fix what `notes` say ("from 60% to 80% of the height: wider than in the picture"), compare again, and only then add details.

- `above` leaves the ground out, `area` the garden; `crop=(left, top, right, bottom)` does the same in the picture (shares from 0 to 1).
- A busy background hides the outline: read the corners of the building off the picture and pass them, `outline=[(0.1, 0.9), (0.1, 0.4), (0.5, 0.1), ...]`.
- Photos are taken from below and at an angle: 75 is already close. The score says nothing about colours and details.
- The result is a likeness of a real place, not a copy of somebody's Minecraft build: do not reproduce another builder's work.
