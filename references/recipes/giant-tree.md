# Recipe: giant tree

A custom tree 30–60 blocks tall, much bigger than `nature.tree`: a flared trunk with
roots, a few thick branches split into smaller ones, and big noisy leaf crowns. Built from
`shapes.bezier` (with radius) and `nature.canopy`.

## Steps

1. **Ground:** a gentle terrain patch large enough for the roots (radius ≈ height / 2).
2. **Roots:** 5–7 curves from the trunk base outwards and down into the ground, thick at the trunk, thin at the tip.
3. **Trunk:** a stack of discs whose radius shrinks from the base to about 2/3 of the height, with a slight lean.
4. **Branches:** 4–6 main branches leaving the upper trunk at different heights and angles, each splitting into 2 smaller ones.
5. **Crowns:** a `canopy` at the end of every branch, plus a big one on the top; crowns overlap so the outline is lumpy, not a sphere.
6. **Details:** moss and grass at the foot, a few rocks between roots, hanging vines or lanterns for fantasy.

```python
import math

from mcbuild import Build, Material, nature, shapes
from mcbuild.noise import hash01


def build(height=40, kind="oak", seed=0):
    H = height
    log = f"minecraft:{kind}_log" if kind not in ("crimson", "warped") else f"minecraft:{kind}_stem"
    bark = f"minecraft:{kind}_wood" if kind not in ("crimson", "warped") else f"minecraft:{kind}_hyphae"
    wood = Material([(f"{log}[axis=y]", 3), (f"{bark}[axis=y]", 2)], scale=2.0, seed=seed)
    b = Build("giant_tree")
    m = H // 2 + 6
    ground = nature.terrain(b, -m, -m, m, m, 0, 2, scale=20, seed=seed)

    def rnd(i):
        return hash01(i, 7, 3, seed)

    r0 = max(3, H // 8)                                              # trunk radius at the base
    trunk_top = int(H * 0.65)
    lean_x, lean_z = (rnd(1) - 0.5) * 4, (rnd(2) - 0.5) * 4
    for y in range(0, trunk_top + 1):
        t = y / trunk_top
        r = r0 * (1 - 0.55 * t) + (2.0 if y < 3 else 0) * (1 - y / 3)
        shapes.cylinder(b, lean_x * t, lean_z * t, y, y, r, wood)

    n_roots = 6
    for i in range(n_roots):
        a = 2 * math.pi * (i + rnd(10 + i) * 0.5) / n_roots
        L = r0 * 2.5 + rnd(20 + i) * r0 * 2
        ex, ez = math.cos(a) * L, math.sin(a) * L
        gy = ground.get((round(ex), round(ez)), 0)
        shapes.bezier(b, [(math.cos(a) * r0 * 0.6, 3, math.sin(a) * r0 * 0.6),
                          (math.cos(a) * L * 0.6, 2, math.sin(a) * L * 0.6), (ex, gy - 1, ez)],
                      f"{bark}[axis=y]", radius=1.2)

    tops = []
    for i in range(5):
        a = 2 * math.pi * (i / 5 + rnd(30 + i) * 0.15)
        hy = trunk_top * (0.7 + 0.3 * rnd(40 + i))
        L = H * (0.25 + 0.15 * rnd(50 + i))
        sx, sz = lean_x * hy / trunk_top, lean_z * hy / trunk_top
        ex, ey, ez = sx + math.cos(a) * L, hy + L * 0.55, sz + math.sin(a) * L
        shapes.bezier(b, [(sx, hy, sz), (sx + math.cos(a) * L * 0.5, hy + L * 0.15, sz + math.sin(a) * L * 0.5),
                          (ex, ey, ez)], f"{bark}[axis=y]", radius=1.4)
        for j, da in enumerate((-0.5, 0.5)):
            L2 = L * 0.45
            fx, fy, fz = ex + math.cos(a + da) * L2, ey + L2 * 0.4, ez + math.sin(a + da) * L2
            shapes.bezier(b, [(ex, ey, ez), (fx, fy, fz)], f"{log}[axis=y]", radius=0.6)
            tops.append((fx, fy, fz, H * 0.14 + rnd(60 + 2 * i + j) * 2))
        tops.append((ex, ey + 1, ez, H * 0.16))
    tops.append((lean_x, trunk_top + H * 0.15, lean_z, H * 0.22))
    shapes.bezier(b, [(lean_x, trunk_top, lean_z), (lean_x, trunk_top + H * 0.15, lean_z)],
                  f"{log}[axis=y]", radius=1.5)
    for k, (x, y, z, r) in enumerate(tops):
        nature.canopy(b, x, y, z, r, kind=kind, seed=seed + k, flat=0.6)

    for i in range(10):
        a, d = 2 * math.pi * rnd(70 + i), r0 + 2 + rnd(80 + i) * (m - r0 - 4)
        x, z = round(math.cos(a) * d), round(math.sin(a) * d)
        if b.get(x, ground[(x, z)] + 1, z) == "minecraft:air":
            if i < 3:
                nature.rock(b, x, ground[(x, z)], z, 1.2, seed=seed + i)
            else:
                b.set(x, ground[(x, z)] + 1, z, ("fern", "short_grass", "moss_carpet")[i % 3])
    return b
```

## Variations

- **Ancient dark tree:** `kind="dark_oak"`, height 50, more roots (8) and lower, wider crowns.
- **Cherry giant:** `kind="cherry"`, flatter crowns (`flat=0.45`), petals (pink petals) on the ground.
- **Tree house:** add platforms of planks around the trunk at 1/3 and 2/3 height with `shapes.cylinder` (disc of radius `r + 3`), fences and a ladder; link them with a `spiral_stairs`-like ring of slabs.
- **Mangrove or swamp tree:** roots arching above water (`bezier` going up then down), `kind="mangrove"`.

## Common mistakes

- A straight cylinder trunk with a sphere on top (lollipop): flare the base, taper the trunk, split the crown into many blobs.
- Leaves replacing the trunk or branches: `canopy` only grows into air, so place wood first, leaves last.
- Roots floating above uneven ground: end each root below the ground height at its tip.
- Branches that are lines of single logs on a 40-block tree: give them a radius (1–1.5).
