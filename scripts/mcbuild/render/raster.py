"""Software rasterizer: z-buffered textured faces, isometric and orthographic views.

Every view is rendered from one canonical camera after turning the build:
  iso   - camera at the south-west corner, 30 degrees above the horizon
  south - orthographic elevation seen from the south
  top   - orthographic plan seen from above (north at the top of the image)
"""
import math
import os
import re
from typing import Dict, List, Optional, Sequence, Tuple

from ..blockstate import AIR
from ..build import Build
from ..connect import finalize
from .models import Box, model_for
from .png import write_png
from .textures import TextureChain

VIEWS = {  # view -> (canonical camera, clockwise quarter turns applied to the build)
    "sw": ("iso", 0), "se": ("iso", 1), "ne": ("iso", 2), "nw": ("iso", 3),
    "south": ("south", 0), "east": ("south", 1), "north": ("south", 2), "west": ("south", 3),
    "top": ("top", 0),
}
VISIBLE = {"iso": ("up", "south", "west"), "south": ("south",), "top": ("up",)}
SHADE = {"up": 1.0, "north": 0.8, "south": 0.8, "east": 0.6, "west": 0.6, "down": 0.5}
NEIGHBOUR = {"up": (0, 1, 0), "down": (0, -1, 0), "north": (0, 0, -1), "south": (0, 0, 1),
             "east": (1, 0, 0), "west": (-1, 0, 0)}
TRANSLUCENT = re.compile(r"glass|water|slime|honey_block|/(frosted_|brittle_)?ice(_\d)?$")

MAX_SCALE = 64
COS30 = math.cos(math.radians(30))
SIN30 = math.sin(math.radians(30))
INV_SQRT2 = 1 / math.sqrt(2)


def _projector(camera: str):
    """Return f(x, y, z) -> (u, v, depth); v grows upwards, smaller depth is nearer."""
    if camera == "iso":
        def f(x, y, z):
            a = (x + z) * INV_SQRT2
            b = (x - z) * INV_SQRT2
            return a, COS30 * y + SIN30 * b, b * COS30 - y * SIN30
    elif camera == "south":
        def f(x, y, z):
            return x, y, -z
    else:
        def f(x, y, z):
            return x, -z, -y
    return f


def _face_geometry(box: Box, face: str):
    """(origin, edge A, edge B, (u0, v0, u1, v1)) in block units / texture units 0..16."""
    x0, y0, z0 = box.frm
    x1, y1, z1 = box.to
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    if face == "up":
        return (x0, y1, z0), (dx, 0, 0), (0, 0, dz), (x0, z0, x1, z1)
    if face == "down":
        return (x0, y0, z1), (dx, 0, 0), (0, 0, -dz), (x0, 16 - z1, x1, 16 - z0)
    v = (16 - y1, 16 - y0)
    if face == "south":
        return (x0, y1, z1), (dx, 0, 0), (0, -dy, 0), (x0, v[0], x1, v[1])
    if face == "north":
        return (x1, y1, z0), (-dx, 0, 0), (0, -dy, 0), (16 - x1, v[0], 16 - x0, v[1])
    if face == "east":
        return (x1, y1, z1), (0, 0, -dz), (0, -dy, 0), (16 - z1, v[0], 16 - z0, v[1])
    return (x0, y1, z0), (0, 0, dz), (0, -dy, 0), (z0, v[0], z1, v[1])     # west


def _is_full(boxes) -> bool:
    return (boxes is None or
            (len(boxes) == 1 and boxes[0].frm == (0, 0, 0) and boxes[0].to == (16, 16, 16)))


class _Canvas:
    def __init__(self, width: int, height: int, background):
        self.w, self.h = width, height
        self.rgba = bytearray(bytes(background) * (width * height))
        self.depth = [math.inf] * (width * height)


def _cut(build: Build, cut, view: str = "sw") -> Build:
    """"y:3": the 4 lowest layers. "y=12": up to the layer y = 12 of the build's own coordinates, and
    "x=4" / "z=4" open the building at that plane, on the side of the camera."""
    if not cut:
        return build
    if isinstance(cut, str) and "=" in cut:
        axis, _, num = cut.partition("=")
        if axis not in ("x", "y", "z") or not num.lstrip("-").isdigit():
            raise ValueError(f"cut must look like 'y=12' or 'y:3', got {cut!r}")
        i, at = "xyz".index(axis), int(num)
        far = axis == "z" and view in ("north", "ne", "nw") or axis == "x" and view in ("west", "nw", "sw")
        out = Build(build.name, build.author)
        out.blocks = {p: s for p, s in build.blocks.items() if (p[i] >= at if far else p[i] <= at)}
        return out
    if isinstance(cut, str):
        axis, _, num = cut.partition(":")
        if axis not in ("x", "y", "z") or not num.lstrip("-").isdigit():
            raise ValueError(f"cut must look like 'y:3' or ('y', 3), got {cut!r}")
        cut = (axis, int(num))
    axis, limit = cut
    index = "xyz".index(axis)
    lo = build.bounds()[0][index]
    out = Build(build.name, build.author)
    out.blocks = {p: s for p, s in build.blocks.items() if p[index] - lo <= limit}
    return out


def render(build: Build, path: str, view: str = "sw", scale: int = 8, pack: Optional[str] = None,
           cut=None, background=(0, 0, 0, 0),
           chain: Optional[TextureChain] = None) -> str:
    """Render `build` to a PNG at `path` and return the path."""
    if view not in VIEWS:
        raise ValueError(f"unknown view {view!r} (use one of {', '.join(VIEWS)})")
    if not 1 <= scale <= MAX_SCALE:
        raise ValueError(f"scale must be between 1 and {MAX_SCALE} pixels per block")
    build.bounds()                                   # raises on an empty build
    camera, turns = VIEWS[view]
    chain = chain or TextureChain(pack)
    world = _cut(finalize(build), cut, view)
    if not any(s != AIR for s in world.blocks.values()):
        raise ValueError("nothing left to render after the cut")
    if turns:
        world = world.rotated(turns)
    project = _projector(camera)

    jobs = collect_faces(world, camera, chain)

    # Image bounds from the corners of the occupied box.
    (x0, y0, z0), (sx, sy, sz) = world.bounds()
    us, vs = [], []
    for cx in (x0, x0 + sx):
        for cy in (y0, y0 + sy):
            for cz in (z0, z0 + sz):
                u, v, _ = project(cx, cy, cz)
                us.append(u)
                vs.append(v)
    umin, vmax = min(us), max(vs)
    width = max(1, int(math.ceil((max(us) - umin) * scale - 1e-6)))
    height = max(1, int(math.ceil((vmax - min(vs)) * scale - 1e-6)))
    canvas = _Canvas(width, height, background)

    def to_screen(x, y, z):
        u, v, d = project(x, y, z)
        return (u - umin) * scale, (vmax - v) * scale, d

    deferred = []
    for job in jobs:
        if job[7]:
            deferred.append(job)
        else:
            _draw_face(canvas, chain, to_screen, scale, job, blend=False)
    for job in deferred:
        _draw_face(canvas, chain, to_screen, scale, job, blend=True)

    write_png(path, width, height, canvas.rgba)
    return path


def collect_faces(world: Build, camera: str, chain: TextureChain) -> list:
    """Faces to draw: (x, y, z, box, face, texture, flat colour or None, translucent)."""
    blocks = {p: s for p, s in world.blocks.items() if s != AIR}
    models: Dict[str, Optional[List[Box]]] = {s: model_for(s, chain) for s in set(blocks.values())}

    def translucent_tex(name: str) -> bool:
        return TRANSLUCENT.search(name) is not None

    def opaque_full(state: str) -> bool:
        boxes = models[state]
        if not _is_full(boxes):
            return False
        if boxes is None:
            return True
        return not any(translucent_tex(t) for t in boxes[0].faces.values()) and             all((chain.get(t) is None or chain.get(t).average()[3] >= 250) for t in boxes[0].faces.values())

    opaque = {s: opaque_full(s) for s in models}
    jobs = []
    for (bx, by, bz), state in blocks.items():
        boxes = models[state]
        flat = None
        if boxes is None:
            r, g, b = chain.color_for_block(state.partition("[")[0])
            boxes = [Box((0, 0, 0), (16, 16, 16), {f: "" for f in SHADE})]
            flat = (r, g, b, 255)
        full = _is_full(models[state])
        bid = state.partition("[")[0]
        for box in boxes:
            for face in VISIBLE[camera]:
                if face not in box.faces:
                    continue
                tex_name = box.faces[face]
                translucent = translucent_tex(tex_name)
                if full:
                    nx, ny, nz = NEIGHBOUR[face]
                    other = blocks.get((bx + nx, by + ny, bz + nz))
                    if other is not None:
                        if opaque[other]:
                            continue
                        if translucent and other.partition("[")[0] == bid and _is_full(models[other]):
                            continue                     # glass-to-glass, water-to-water
                jobs.append((bx, by, bz, box, face, tex_name, flat, translucent))
    return jobs


def _draw_face(canvas: _Canvas, chain: TextureChain, to_screen, scale, job, blend: bool):
    bx, by, bz, box, face, tex_name, flat, _ = job
    rot = box.rot.get(face, 0) % 4
    origin, ea, eb, (u0, v0, u1, v1) = _face_geometry(box, face)
    ox, oy, oz = bx + origin[0] / 16, by + origin[1] / 16, bz + origin[2] / 16
    sx0, sy0, d0 = to_screen(ox, oy, oz)
    ax, ay, da = to_screen(ox + ea[0] / 16, oy + ea[1] / 16, oz + ea[2] / 16)
    bxs, bys, db = to_screen(ox + eb[0] / 16, oy + eb[1] / 16, oz + eb[2] / 16)
    ax, ay, da = ax - sx0, ay - sy0, da - d0
    bxs, bys, db = bxs - sx0, bys - sy0, db - d0
    det = ax * bys - ay * bxs
    if abs(det) < 1e-9:
        return                                       # seen edge-on
    shade = SHADE[face]
    tint = box.tint.get(face) if box.tint else None
    if flat is None:
        variants = chain.variants(tex_name)
        if len(variants) > 1:
            tex_name = variants[hash((bx * 73856093) ^ (by * 19349663) ^ (bz * 83492791)) % len(variants)]
        tex = chain.get(tex_name)
        if tex is None:
            r, g, b = chain.color_for_block(tex_name.replace("block/", "minecraft:"))
            flat = (r, g, b, 255)
    xs = (sx0, sx0 + ax, sx0 + bxs, sx0 + ax + bxs)
    ys = (sy0, sy0 + ay, sy0 + bys, sy0 + ay + bys)
    px0 = max(0, int(math.floor(min(xs))))
    px1 = min(canvas.w - 1, int(math.ceil(max(xs))))
    py0 = max(0, int(math.floor(min(ys))))
    py1 = min(canvas.h - 1, int(math.ceil(max(ys))))
    inv = 1.0 / det
    du, dv = (u1 - u0) / 16, (v1 - v0) / 16
    bu, bv = u0 / 16, v0 / 16
    w = canvas.w
    rgba, depth = canvas.rgba, canvas.depth
    eps = 1e-7
    for py in range(py0, py1 + 1):
        cy = py + 0.5 - sy0
        for px in range(px0, px1 + 1):
            cx = px + 0.5 - sx0
            s = (cx * bys - cy * bxs) * inv
            if s < -eps or s >= 1 - eps:
                continue
            t = (ax * cy - ay * cx) * inv
            if t < -eps or t >= 1 - eps:
                continue
            d = d0 + s * da + t * db
            i = py * w + px
            if d >= depth[i]:
                continue
            if flat is not None:
                r, g, b, a = flat
            else:
                if rot:
                    ss, tt = s, t
                    for _ in range(rot):
                        ss, tt = tt, 1 - ss
                    r, g, b, a = tex.sample(bu + ss * du, bv + tt * dv)
                else:
                    r, g, b, a = tex.sample(bu + s * du, bv + t * dv)
                if a < 128 and not blend:
                    continue
                if a == 0:
                    continue
            if tint:
                r, g, b = r * tint[0] // 255, g * tint[1] // 255, b * tint[2] // 255
            r, g, b = int(r * shade), int(g * shade), int(b * shade)
            j = i * 4
            if blend:
                if rgba[j + 3] == 0:
                    rgba[j:j + 4] = bytes((r, g, b, 160))
                else:
                    rgba[j] = (rgba[j] + r) // 2
                    rgba[j + 1] = (rgba[j + 1] + g) // 2
                    rgba[j + 2] = (rgba[j + 2] + b) // 2
            else:
                rgba[j:j + 4] = bytes((r, g, b, 255))
                depth[i] = d


def render_set(build: Build, out_dir: str, views: Sequence[str] = ("sw", "ne"), scale: int = 8,
               pack: Optional[str] = None, cut=None) -> List[str]:
    """The default critique pass: one PNG per view, named <build>_<view>.png."""
    chain = TextureChain(pack)
    os.makedirs(out_dir, exist_ok=True)
    return [render(build, os.path.join(out_dir, f"{build.name}_{v}.png"), view=v, scale=scale,
                   cut=cut, chain=chain) for v in views]


def crop(build: Build, area) -> Build:
    """The part of a build inside area = (x0, z0, x1, z1), for a close-up."""
    x0, x1, z0, z1 = min(area[0], area[2]), max(area[0], area[2]), min(area[1], area[3]), max(area[1], area[3])
    out = Build(build.name, build.author)
    out.blocks = {p: s for p, s in build.blocks.items() if x0 <= p[0] <= x1 and z0 <= p[2] <= z1}
    return out


def floors(build: Build, path: str, levels: Sequence[int], area=None, pack: Optional[str] = None, cell: int = 0) -> str:
    """Look inside: one picture per storey, its roof and ceiling taken off. levels: the y of each floor
    (the block people stand on); area=(x0, z0, x1, z1): the building alone, without its garden;
    cell: width of one picture in pixels, for a closer look (no wider than 16 pixels a block)."""
    parts = []
    whole, most = finalize(build), 0
    for y in levels:
        part = Build(f"floor {y}")
        part.blocks = {p: s for p, s in whole.blocks.items() if y <= p[1] <= y + 2 and s != AIR and
                       (area is None or area[0] <= p[0] <= area[2] and area[1] <= p[2] <= area[3])}
        if not part.blocks:
            raise ValueError(f"nothing at y = {y}")
        parts.append(part)
        (w, h, l) = part.bounds()[1]
        most = max(most, int(16.5 * max((w + l) * 0.75, h * 0.9 + (w + l) * 0.4)))     # 16 pixels a block, the textures' own size
    w, _, l = parts[0].bounds()[1]
    return sheet(parts, path, columns=min(2, len(parts)), cell=min(cell, most) if cell else int(max(240, min(1100, (w + l) * 11))), pack=pack)


def sheet(builds: Sequence[Build], path: str, columns: int = 4, cell: int = 420, view: str = "sw",
          pack: Optional[str] = None, cut=None, background=(232, 236, 240, 255)) -> str:
    """Several builds side by side in one picture, each scaled to its square: compare designs,
    styles or variants at a glance."""
    from .png import read_png
    if not builds:
        raise ValueError("no builds to show")
    chain = TextureChain(pack)
    rows = -(-len(builds) // columns)
    width, height = columns * cell, rows * cell
    out = bytearray(bytes(background) * (width * height))
    for i, build in enumerate(builds):
        w, h, l = build.bounds()[1]
        scale = max(1, min(16, int(cell / max((w + l) * 0.75, h * 0.9 + (w + l) * 0.4))))
        render(build, path, view=view, scale=scale, cut=cut, chain=chain)
        with open(path, "rb") as f:
            pw, ph, px = read_png(f.read())
        left, top = i % columns * cell + (cell - pw) // 2, i // columns * cell + (cell - ph) // 2
        for y in range(max(0, -top), min(ph, height - top)):
            for x in range(max(0, -left), min(pw, width - left)):
                j = (y * pw + x) * 4
                if px[j + 3] > 20:
                    k = ((top + y) * width + left + x) * 4
                    out[k:k + 4] = bytes((px[j], px[j + 1], px[j + 2], 255))
    write_png(path, width, height, out)
    return path
