"""Compare the outline of a build with a picture: a photo, a drawing, a screenshot.

    r = likeness.compare(b, "house.png", view="south", out="likeness.png")
    print(r["score"], r["notes"])                   # 83, ["the roof is too low: ...", ...]

Only outlines are compared: proportions, roof line, towers. Colours and details are for the eye."""
import math
import os
import shutil
import subprocess
import sys
import tempfile
from typing import List, Optional, Sequence, Tuple

from .blockstate import AIR
from .build import Build

TALL = 160                                           # both outlines are brought to this height, in pixels
Mask = List[bytearray]


def load_picture(path: str) -> Tuple[int, int, bytes]:
    """(width, height, rgba) of a picture. PNG is read here; other formats go through Pillow if it is
    installed, or through what the computer has."""
    from .render.png import read_png
    if not os.path.isfile(path):
        raise ValueError(f"picture not found: {path}")
    with open(path, "rb") as f:
        head = f.read(8)
    if head == b"\x89PNG\r\n\x1a\n":
        with open(path, "rb") as f:
            return read_png(f.read())
    try:
        from PIL import Image
        with Image.open(path) as im:
            im = im.convert("RGBA")
            im.thumbnail((1200, 1200))
            return im.width, im.height, im.tobytes()
    except ImportError:
        pass
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "picture.png")
        full = os.path.abspath(path)
        if sys.platform == "darwin" and shutil.which("sips"):
            command = ["sips", "-s", "format", "png", "-Z", "1200", full, "--out", out]
        elif os.name == "nt":
            code = ("Add-Type -AssemblyName System.Drawing; $i=[Drawing.Image]::FromFile($env:GABLECRAFT_IN); $k=[Math]::Min(1,1200/[Math]::Max($i.Width,$i.Height));"
                    "$b=New-Object Drawing.Bitmap $i,([int]($i.Width*$k)),([int]($i.Height*$k)); $b.Save($env:GABLECRAFT_OUT,[Drawing.Imaging.ImageFormat]::Png)")
            command = ["powershell", "-NoProfile", "-NonInteractive", "-Command", code]
        else:
            tool = next((t for t in ("magick", "convert", "ffmpeg") if shutil.which(t)), None)
            command = None if tool is None else [tool, "-i", full, out] if tool == "ffmpeg" else [tool, full, "-resize", "1200x1200>", out]
        if command:
            subprocess.run(command, env=dict(os.environ, GABLECRAFT_IN=full, GABLECRAFT_OUT=out), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        if not os.path.isfile(out):
            raise ValueError(f"cannot read {os.path.basename(path)}: save it as PNG first")
        with open(out, "rb") as f:
            return read_png(f.read())


# --- outlines -------------------------------------------------------------------------------------
def outline_of_picture(width: int, height: int, rgba, tolerance: int = 26) -> Mask:
    """What stands before the background: transparent parts, or else everything that can be reached
    from the border through small steps of colour (sky, a plain wall, a gradient)."""
    step = max(1, math.ceil(max(width, height) / 420))
    w, h = width // step, height // step
    px = [[rgba[((y * step) * width + x * step) * 4:((y * step) * width + x * step) * 4 + 4] for x in range(w)] for y in range(h)]
    if any(p[3] < 128 for row in px for p in row):
        return [bytearray(1 if p[3] >= 128 else 0 for p in row) for row in px]
    out = [bytearray(b"\x01" * w) for _ in range(h)]
    todo = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    # the ground is seldom sky: the bottom border only counts where it looks like the top one
    tops = [px[0][x] for x in range(0, w, max(1, w // 24))]
    todo = [(x, y) for x, y in todo if y < h * 0.6 or min(sum(abs(a - b) for a, b in zip(px[y][x][:3], t[:3])) for t in tops) < 3 * tolerance]
    for x, y in todo:
        out[y][x] = 0
    while todo:
        x, y = todo.pop()
        here = px[y][x]
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and out[ny][nx] and sum(abs(a - b) for a, b in zip(here[:3], px[ny][nx][:3])) < tolerance:
                out[ny][nx] = 0
                todo.append((nx, ny))
    return out


def outline_of_points(points: Sequence[Tuple[float, float]], width: int, height: int) -> Mask:
    """The inside of a polygon whose corners are given as shares of the picture: (0, 0) top left,
    (1, 1) bottom right. For photos whose background is too busy: read the corners off the picture."""
    if len(points) < 3:
        raise ValueError("an outline needs three points or more")
    k = 420 / max(width, height)
    w, h = max(2, round(width * k)), max(2, round(height * k))
    pts = [(x * w, y * h) for x, y in points]
    out = []
    for y in range(h):
        row, cuts = bytearray(w), []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= y + 0.5) != (y1 <= y + 0.5):
                cuts.append(x0 + (y + 0.5 - y0) * (x1 - x0) / (y1 - y0))
        cuts.sort()
        for a, b in zip(cuts[::2], cuts[1::2]):
            for x in range(max(0, math.ceil(a - 0.5)), min(w, math.ceil(b - 0.5))):
                row[x] = 1
        out.append(row)
    return out


_BESIDE = {"south": (0, 1), "north": (0, -1), "east": (2, -1), "west": (2, 1)}


def outline_of_build(build: Build, view: str = "south", above: Optional[int] = None, area=None) -> Mask:
    """The build as a shadow on a wall, one cell per block, seen from one side."""
    if view not in _BESIDE:
        raise ValueError(f"view must be one of {', '.join(_BESIDE)}: a picture is compared with a side of the build")
    from .study import _plant, _short
    axis, way = _BESIDE[view]
    cells = set()
    for (x, y, z), s in build.blocks.items():
        if s == AIR or above is not None and y < above:
            continue
        if area is not None and not (min(area[0], area[2]) <= x <= max(area[0], area[2]) and min(area[1], area[3]) <= z <= max(area[1], area[3])):
            continue
        n = _short(s)
        if _plant(n) or n.endswith("_wood") and not n.startswith("stripped_"):
            continue                                 # trees and flowers hide the house
        cells.add(((x if axis == 0 else z) * way, y))
    if not cells:
        raise ValueError("nothing to compare: check `above` and `area`")
    x0, x1 = min(c[0] for c in cells), max(c[0] for c in cells)
    y0, y1 = min(c[1] for c in cells), max(c[1] for c in cells)
    return [bytearray(1 if (x, y) in cells else 0 for x in range(x0, x1 + 1)) for y in range(y1, y0 - 1, -1)]


def _trim(mask: Mask) -> Mask:
    rows = [y for y, r in enumerate(mask) if any(r)]
    if not rows:
        raise ValueError("no outline found in the picture: give its corners with `outline`")
    cols = [x for x in range(len(mask[0])) if any(r[x] for r in mask)]
    return [bytearray(r[cols[0]:cols[-1] + 1]) for r in mask[rows[0]:rows[-1] + 1]]


def _biggest(mask: Mask) -> Mask:
    """The largest piece alone, holes filled along each row: windows are part of the house."""
    h, w = len(mask), len(mask[0])
    seen, best = [bytearray(w) for _ in range(h)], []
    for y in range(h):
        for x in range(w):
            if mask[y][x] and not seen[y][x]:
                seen[y][x], piece = 1, [(x, y)]
                for cx, cy in piece:
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] and not seen[ny][nx]:
                            seen[ny][nx] = 1
                            piece.append((nx, ny))
                if len(piece) > len(best):
                    best = piece
    out = [bytearray(w) for _ in range(h)]
    for x, y in best:
        out[y][x] = 1
    return out


def _scaled(mask: Mask, height: int) -> Mask:
    h, w = len(mask), len(mask[0])
    width = max(1, round(w * height / h))
    return [bytearray(mask[min(h - 1, int((y + 0.5) * h / height))][min(w - 1, int((x + 0.5) * w / width))] for x in range(width)) for y in range(height)]


# --- comparing ------------------------------------------------------------------------------------
def compare(build: Build, picture: str, view: str = "south", out: Optional[str] = None, above: Optional[int] = None, area=None,
            outline: Optional[Sequence[Tuple[float, float]]] = None, crop=None, mirror: bool = False) -> dict:
    """How close is the outline of `build`, seen from `view`, to the one in `picture`?

    above: lowest y that counts, to leave the ground out. area=(x0, z0, x1, z1): the building alone.
    crop=(x0, y0, x1, y1): the part of the picture that shows the building, as shares (0 to 1, from the
    top left): leave its ground and its neighbours out, as `above` and `area` do for the build.
    outline: corners of the subject in the picture, as shares, when its background is busy.
    mirror: compare with the picture turned left to right. out: a PNG with both outlines.
    Returns {"score": 0 to 100 (shared surface), "proportions": (picture, build) as width / height,
    "notes": what differs, from top to bottom, "image"}."""
    width, height, rgba = load_picture(picture)
    if crop:
        x0, y0, x1, y1 = (round(v * k) for v, k in zip(crop, (width, height, width, height)))
        if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
            raise ValueError("crop is (left, top, right, bottom), each between 0 and 1")
        rows = [bytes(rgba[(y * width + x0) * 4:(y * width + x1) * 4]) for y in range(y0, y1)]
        if outline:
            outline = [((x * width - x0) / (x1 - x0), (y * height - y0) / (y1 - y0)) for x, y in outline]
        width, height, rgba = x1 - x0, y1 - y0, b"".join(rows)
    want = outline_of_points(outline, width, height) if outline else outline_of_picture(width, height, rgba)
    share = sum(map(sum, want)) / (len(want) * len(want[0]))
    want = _scaled(_trim(_biggest(_trim(want))), TALL)
    if mirror:
        want = [bytearray(reversed(r)) for r in want]
    have = _scaled(_trim(outline_of_build(build, view, above, area)), TALL)
    notes = []
    if share > 0.97 and not outline:
        notes.append("the picture fills its frame: no outline was found in it, so the score means nothing. Give its corners with `outline`")
    p, q = len(want[0]), len(have[0])
    w = max(p, q) + max(8, min(p, q) // 3)
    a = [bytearray((w - p) // 2) + r + bytearray(w - p - (w - p) // 2) for r in want]
    number = [int.from_bytes(r, "big") for r in a]   # one byte per cell: rows compare as big integers

    def placed(pad):
        return [bytearray(pad) + r + bytearray(w - pad - q) for r in have]
    best = max(range(0, w - q + 1), key=lambda pad: (sum(bin(n & int.from_bytes(r, "big")).count("1") for n, r in zip(number, placed(pad))), -abs(pad - (w - q) // 2)))
    b = placed(best)                                 # side by side where they agree most
    both = sum(x & y for r, s in zip(a, b) for x, y in zip(r, s))
    either = sum(x | y for r, s in zip(a, b) for x, y in zip(r, s))
    proportions = (round(len(want[0]) / TALL, 2), round(len(have[0]) / TALL, 2))
    ratio = proportions[1] / proportions[0]
    if not 0.9 < ratio < 1.1:
        notes.append(f"the whole build is {'too wide' if ratio > 1 else 'too narrow'} for its height: {proportions[1]} instead of {proportions[0]} times as wide as tall")
    # widths in ten slices, from the top; the same difference in a row is said once
    said = []
    for i in range(10):
        rows = range(i * TALL // 10, (i + 1) * TALL // 10)
        p, q = (sum(sum(m[y]) for y in rows) / len(rows) / TALL for m in (want, have))
        gap = q - p
        said.append(0 if abs(gap) < 0.07 else 1 if gap > 0 else -1)
    names = ("top", "upper part", "upper part", "upper middle", "middle", "middle", "lower middle", "lower part", "lower part", "foot")
    i = 0
    while i < 10:
        k = i
        while k + 1 < 10 and said[k + 1] == said[i]:
            k += 1
        if said[i]:
            part = names[i] if names[i] == names[k] else f"{names[i]} to the {names[k]}"
            notes.append(f"from {100 - 10 * (k + 1)}% to {100 - 10 * i}% of the height ({part}): {'wider' if said[i] > 0 else 'narrower'} than in the picture")
        i = k + 1
    result = {"score": round(100 * both / max(1, either)), "proportions": proportions, "notes": notes, "image": None}
    if out:
        from .render.png import write_png
        k, m = 3, 8
        W, H = (w + 2 * m) * k, (TALL + 2 * m) * k
        data = bytearray(bytes((238, 241, 244, 255)) * (W * H))
        colours = {(1, 1): (120, 132, 140), (1, 0): (74, 144, 200), (0, 1): (226, 128, 92)}
        for y in range(TALL):
            for x in range(w):
                c = colours.get((a[y][x], b[y][x]))
                if c:
                    for dy in range(k):
                        at = (((y + m) * k + dy) * W + (x + m) * k) * 4
                        data[at:at + 4 * k] = bytes((*c, 255)) * k
        folder = os.path.dirname(os.path.abspath(out))
        os.makedirs(folder, exist_ok=True)
        write_png(out, W, H, data)
        result["image"] = out
    return result
