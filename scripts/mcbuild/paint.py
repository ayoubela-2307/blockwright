"""Ordered gradients. Build the shape in plain blocks first, then paint it: the walls get
darker where water and dirt collect (foot, under openings, corners), always moving one
shade at a time. A Material scatters its variants; weather() places them for a reason.
"""
import heapq
from typing import Dict, List, Sequence

from .blockstate import block_id, normalize
from .build import Build
from .noise import hash01, value_noise3

_SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))
_N6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
_TONES: Dict[tuple, tuple] = {}


def _rgb(block: str, pack=None) -> tuple:
    """Mean colour of a block's side texture, biome tint included."""
    from .render.models import model_for
    from .render.textures import TextureChain, default_pack
    state = normalize(block)
    key = (state, pack or default_pack())
    if key in _TONES:
        return _TONES[key]
    chain = TextureChain(pack)
    boxes = model_for(state, chain)
    rgb = None
    if boxes:
        faces = boxes[0].faces
        side = "south" if "south" in faces else next(iter(faces))
        tex = chain.get(faces[side])
        if tex is not None:
            rgb = tex.average()[:3]
            tint = (boxes[0].tint or {}).get(side)
            if tint:
                rgb = tuple(c * t / 255 for c, t in zip(rgb, tint))
    if rgb is None:
        rgb = chain.fallback.get(block_id(state))
    if rgb is None:
        raise ValueError(f"no texture known for {block!r}")
    rgb = tuple(rgb[:3])
    _TONES[key] = rgb
    return rgb


def shade(block: str, pack=None) -> float:
    """Lightness of a block's side texture, 0 (black) to 255 (white)."""
    r, g, b = _rgb(block, pack)
    return 0.299 * r + 0.587 * g + 0.114 * b


def jumps(palette: Sequence[str], pack=None) -> List[str]:
    """What breaks a gradient: neighbours in the palette whose tint (warm/cold, green) or
    lightness is too far apart. An empty list means the palette blends."""
    out = []
    for p, q in zip(palette, palette[1:]):
        (r0, g0, b0), (r1, g1, b1) = _rgb(p, pack), _rgb(q, pack)
        warm = (r1 - b1) - (r0 - b0)
        green = (g1 - (r1 + b1) / 2) - (g0 - (r0 + b0) / 2)
        step = shade(p, pack) - shade(q, pack)
        if (warm * warm + 4 * green * green) ** 0.5 > 16:
            out.append(f"{p} -> {q}: different tint, the mix will look like camouflage")
        elif abs(step) > 70:
            out.append(f"{p} -> {q}: too big a step in lightness, add a block in between")
    return out


def order(blocks: Sequence[str], pack=None) -> List[str]:
    """The blocks sorted from lightest to darkest: a palette ready for weather()."""
    return sorted(blocks, key=lambda s: -shade(s, pack))


def weather(b: Build, targets, palette: Sequence[str], box=None, reach: int = 4, strength: float = 1.0,
            scale: float = 4.0, seed: int = 0) -> int:
    """Repaint every `targets` block (an id or a list of ids) with `palette`, ordered light
    to dark. Darkness grows over `reach` blocks at the foot of the walls, in drips below
    openings and at corners, with broad noise in between; two touching cells never differ by
    more than one step of the palette. box=((x0, y0, z0), (x1, y1, z1)) limits the area."""
    from .connect import is_full
    states = [normalize(s) for s in palette]
    if not states:
        raise ValueError("weather needs a palette of at least one block, light to dark")
    ids = {block_id(normalize(t)) for t in ([targets] if isinstance(targets, str) else targets)}
    cells = {p for p, s in b.blocks.items() if block_id(s) in ids}
    if box is not None:
        box = tuple(box[0]) + tuple(box[1]) if len(box) == 2 else box
        lo = [min(box[i], box[i + 3]) for i in range(3)]
        hi = [max(box[i], box[i + 3]) for i in range(3)]
        cells = {p for p in cells if all(lo[i] <= p[i] <= hi[i] for i in range(3))}
    if not cells:
        return 0
    full: Dict[str, bool] = {}

    def solid(p):
        s = b.blocks.get(p)
        if s is None:
            return False
        if s not in full:
            full[s] = is_full(s)
        return full[s]

    height, drip = {}, {}
    for x, y, z in sorted(cells, key=lambda p: p[1]):
        below = (x, y - 1, z)
        height[(x, y, z)] = height[below] + 1 if below in height else 0
    for x, y, z in sorted(cells, key=lambda p: -p[1]):
        above = (x, y + 1, z)
        if above in cells:
            drip[(x, y, z)] = max(0.0, drip[above] - 1.0 / max(reach, 1))
        else:                              # a pane or sill above; open sky is a wall top, not an opening
            drip[(x, y, z)] = 1.0 if above in b.blocks and not solid(above) else 0.0
    for _ in range(2):                     # stains widen, so the one-step rule keeps them
        drip = {p: max([v] + [drip.get((p[0] + dx, p[1], p[2] + dz), 0.0) - 0.35 for dx, dz in _SIDES])
                for p, v in drip.items()}
    n = len(states) - 1
    level = {}
    for p in cells:
        x, y, z = p
        dark = max(0.0, 1.0 - height[p] / (reach + 1.0))
        dark = max(dark, 0.7 * drip[p])
        open_x = not solid((x + 1, y, z)) or not solid((x - 1, y, z))
        open_z = not solid((x, y, z + 1)) or not solid((x, y, z - 1))
        if open_x and open_z:
            dark = max(dark, 0.3)
        # sheared, so that no wall plane runs along the noise lattice (where it would be flat)
        noise = value_noise3(x + 0.5 * y, y + 0.5 * z, z + 0.5 * x, scale, seed) - 0.5
        noise += 0.35 * (hash01(x, y, z, seed + 1) - 0.5)          # a little grain inside the patches
        v = 0.14 + 0.8 * strength * dark + noise
        level[p] = int(round(min(1.0, max(0.0, v)) * n))
    # One step at a time: relax outwards from the light cells.
    heap = [(v, p) for p, v in level.items()]
    heapq.heapify(heap)
    while heap:
        v, p = heapq.heappop(heap)
        if v > level[p]:
            continue
        for dx, dy, dz in _N6:
            q = (p[0] + dx, p[1] + dy, p[2] + dz)
            if level.get(q, -1) > v + 1:
                level[q] = v + 1
                heapq.heappush(heap, (v + 1, q))
    for p, v in level.items():
        b.blocks[p] = states[v]
    return len(level)
