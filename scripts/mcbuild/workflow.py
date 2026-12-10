"""One call to finish a build: finalize, save the three formats, render, lint."""
import os
from typing import Optional, Sequence

from .build import Build
from .connect import finalize
from .formats import save
from .formats.structure import STRUCTURE_BLOCK_LIMIT
from .lint import lint
from .render import render


def auto_scale(size) -> int:
    w, h, l = size
    return max(2, min(16, 900 // max(1, w + l + h)))


def finish(build: Build, base: str, views: Sequence[str] = ("sw", "ne"), scale: Optional[int] = None,
           version: Optional[str] = None, cut=None, pack: Optional[str] = None) -> dict:
    """Write <base>.schem, .litematic and (if it fits a structure block) .nbt, render
    <base>_<view>.png for each view, lint, print a short summary and return
    {"files", "images", "issues", "notes", "size", "blocks"}."""
    from .render import VIEWS
    if isinstance(views, str):
        views = (views,)
    bad = [v for v in views if v not in VIEWS]
    if bad:
        raise ValueError(f"unknown view(s) {', '.join(map(repr, bad))}; use {', '.join(VIEWS)}")
    final = finalize(build)
    (_, size) = final.bounds()
    w, h, l = size
    folder = os.path.dirname(os.path.abspath(base))
    os.makedirs(folder, exist_ok=True)
    notes, files, images = [], [], []
    for ext in ("schem", "litematic", "nbt"):
        if ext == "nbt" and max(size) > STRUCTURE_BLOCK_LIMIT:
            notes.append(f".nbt skipped: {w}x{h}x{l} is larger than a structure block "
                         f"({STRUCTURE_BLOCK_LIMIT} per side); use .schem or .litematic")
            continue
        path = f"{base}.{ext}"
        save(final, path, version=version, finalize=False)
        files.append(path)
    scale = scale or auto_scale(size)
    for view in views:
        images.append(render(final, f"{base}_{view}.png", view=view, scale=scale, pack=pack, cut=cut))
    issues = lint(final, pack=pack)
    blocks = sum(1 for _ in final)
    result = {"files": files, "images": images, "issues": issues, "notes": notes,
              "size": (w, h, l), "blocks": blocks}
    _summary(final.name or os.path.basename(base), result)
    return result


def _summary(name, r):
    w, h, l = r["size"]
    print(f"{name}: {w}x{h}x{l} (W x H x L), {r['blocks']} blocks")
    for f in r["files"] + r["images"]:
        print(f"  wrote {f}")
    for n in r["notes"]:
        print(f"  note: {n}")
    if r["issues"]:
        print(f"  lint: {len(r['issues'])} issue(s)")
        for i in r["issues"][:8]:
            print(f"    {i.kind}: {i.message}")
        if len(r["issues"]) > 8:
            print(f"    ... {len(r['issues']) - 8} more")
    else:
        print("  lint: no issues")
