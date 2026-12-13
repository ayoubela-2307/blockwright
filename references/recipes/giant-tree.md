# Recipe: giant tree

A landmark tree 35–65 blocks tall: `nature.tree` grows it, the recipe gives it its ground, long
roots, its small world at the foot, and something for scale. Read [../nature.md](../nature.md) for the
other kinds and sizes.

## Steps

1. **Ground:** a gentle patch, radius ≈ height / 2 + 6.
2. **The tree:** `nature.tree(..., size="huge", height=H)`. Change `seed` and look: the outline matters more than anything else.
3. **Long roots:** 5–7 curves that leave the trunk, crawl over the ground and dive into it.
4. **The foot:** moss, podzol and litter in the shade, rocks caught between the roots, ferns, mushrooms.
5. **Scale:** a few ordinary trees at the edge, a lantern, a door or a bench. Without them nobody sees that it is giant.

```python
import math

from mcbuild import Build, nature, shapes
from mcbuild.noise import hash01, value_noise3


def build(height=44, kind="oak", seed=0, company=True):
    b = Build("giant_tree")
    m = height // 2 + 8
    ground = nature.terrain(b, -m, -m, m, m, 0, 2, scale=22, seed=seed)
    wood = nature.KINDS[kind]["wood"]
    foot = min(ground[(x, z)] for x in range(-3, 4) for z in range(-3, 4))

    r0, n = height / 13, 6
    for i in range(n):                                   # roots crawl, then dive
        a = 2 * math.pi * (i + 0.6 * hash01(i, 1, 0, seed)) / n
        L = r0 * (3 + 2.6 * hash01(i, 2, 0, seed))
        bend = a + 0.9 * (hash01(i, 3, 0, seed) - 0.5)
        ex, ez = math.cos(bend) * L, math.sin(bend) * L
        gy = ground.get((round(ex), round(ez)), 0)
        shapes.bezier(b, [(math.cos(a) * r0 * 0.5, foot + 1 + r0 * 0.9, math.sin(a) * r0 * 0.5),
                          (math.cos(a) * L * 0.55, foot + 1.6, math.sin(a) * L * 0.55), (ex, gy - 1, ez)],
                      f"{wood}_wood[axis=y]", radius=0.9)
    nature.tree(b, 0, foot + 1, 0, kind, height=height, size="huge", seed=seed)

    for (x, z), y in ground.items():                     # the shade has its own soil
        d = math.hypot(x, z) / (height * 0.4) + 0.5 * (value_noise3(x, 0, z, 4.0, seed) - 0.5)
        if d < 1 and b.get(x, y, z) == "minecraft:grass_block":
            v = value_noise3(x, 1, z, 3.0, seed + 1)
            b.set(x, y, z, "moss_block" if v < 0.4 else "podzol" if v < 0.58 else "rooted_dirt" if v < 0.64 else "grass_block")
    for i in range(3):
        a, d = 2.1 * i + seed, r0 * 2.2 + 3 * i
        nature.boulders(b, round(math.cos(a) * d), round(math.sin(a) * d), ground, 1.4 + 0.5 * (i == 1), 3, seed=seed + i)
    if company:                                          # ordinary trees, for scale
        near = {(x, z) for x, z in ground if math.hypot(x, z) < height * 0.36}
        nature.woods(b, ground, ("oak", "birch"), 0.35, ("small", "medium"), keep=near, seed=seed + 5)
    nature.undergrowth(b, ground, 0.2, flowers=("lily_of_the_valley", "azure_bluet"), seed=seed + 6)
    return b
```

## Variations

- **Weeping giant** over water: `kind="willow"`, a `nature.pond` under one side of its crown.
- **Jungle emergent:** `kind="jungle"`, height 60, low dark undergrowth, vines.
- **Cherry giant:** `kind="cherry"`, height 35, petals on the ground come with `nature.woods`.
- **Autumn:** `leaves=["orange_poplar", "yellow_poplar"]` (26.3) on an oak.
- **Dead giant:** `kind="dead"`, lightning-struck, with `nature.overgrow` on its foot.
- **Tree house:** platforms around the trunk at 1/3 and 2/3 of the height (`shapes.cylinder`, radius of the trunk + 3), braced
  by upside-down stairs, with fences, hanging lanterns, a rope bridge to a second tree.

- **Over 50 blocks tall:** shape it by hand: a trunk a sixth of the height wide with furrows and crawling roots, boughs, then leaf clouds in
  layers with gaps of sky; small trees and a way in at its foot give the scale. Read `examples/gallery/giant_tree.py`.

## Common mistakes

- A straight cylinder with a ball on top: the trunk must lean, taper and split, the crown be many tufts with sky between.
- The same tree copied around: change the seed, the size and the kind.
- No scale: a giant alone on a lawn looks like a normal tree seen from close.
- Roots that end in the air: they must dive below the ground at their tips.
