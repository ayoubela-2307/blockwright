"""One call to finish a build: finalize, save the three formats, render, lint."""
import os
from typing import Optional, Sequence

from .build import Build
from .connect import finalize
from .env import home
from .formats import save
from .formats.structure import STRUCTURE_BLOCK_LIMIT
from .lint import BUGS, lint
from .render import render
from .versions import DEFAULT_VERSION, needs, newer

FORMATS = ("schem", "litematic", "nbt")


def auto_scale(size) -> int:
    w, h, l = size                                   # a picture is about (w + l) * scale wide
    return max(3, min(16, 1200 // max(1, w + l + h // 2)))


def shared_folder() -> str:
    """The one folder that collects every build: schematics at the top, build scripts in
    scripts/, renders in previews/. ~/Gablecraft, or the GABLECRAFT_DIR variable."""
    return home()


def finish(build: Build, base: str, views: Sequence[str] = ("sw", "ne"), scale: Optional[int] = None,
           version: Optional[str] = None, cut=None, pack: Optional[str] = None,
           formats: Optional[Sequence[str]] = None, area=None) -> dict:
    """Write <base>.schem, .litematic and (if it fits a structure block) .nbt, render
    <base>_<view>.png for each view, lint, print a short summary and return
    {"files", "copies", "images", "issues", "notes", "size", "blocks", "needs"}. A bare name ("cabin") writes to
    shared_folder(), with the renders in previews/, and copies the schematic into the user's game
    folder if settings know it; a path writes everything there.
    area=(x0, z0, x1, z1): one more picture, <base>_close.png, of that part alone: the building
    without its grounds. formats: only these, e.g. ("litematic",). Formats, version and pack default to the settings."""
    from . import settings
    from .render import VIEWS
    formats = formats or settings.get("formats") or FORMATS
    version = version or settings.get("version")
    if isinstance(views, str):
        views = (views,)
    bad = [v for v in views if v not in VIEWS]
    if bad:
        raise ValueError(f"unknown view(s) {', '.join(map(repr, bad))}; use {', '.join(VIEWS)}")
    if isinstance(formats, str):
        formats = (formats,)
    wrong = [f for f in formats if f not in FORMATS]
    if wrong or not formats:
        raise ValueError(f"unknown format(s) {', '.join(map(repr, wrong))}; use {', '.join(FORMATS)}")
    final = finalize(build)
    (_, size) = final.bounds()
    least, recent = needs(final, version or DEFAULT_VERSION)
    w, h, l = size
    picture, shared = base, not os.path.dirname(base)
    if shared:
        name, root = base, shared_folder()
        base, picture = os.path.join(root, name), os.path.join(root, "previews", name)
        os.makedirs(os.path.join(root, "scripts"), exist_ok=True)
    for path in (base, picture):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    notes, files, images = [], [], []
    if newer(least, version or DEFAULT_VERSION):
        notes.append(f"made for {version or DEFAULT_VERSION}, where these blocks do not exist: {', '.join(recent[:8])}"
                     f"{'...' if len(recent) > 8 else ''}. They need {least}: play that version or replace them")
    for ext in formats:
        if ext == "nbt" and max(size) > STRUCTURE_BLOCK_LIMIT:
            notes.append(f".nbt skipped: {w}x{h}x{l} is larger than a structure block "
                         f"({STRUCTURE_BLOCK_LIMIT} per side); use .schem or .litematic")
            continue
        path = f"{base}.{ext}"
        save(final, path, version=version, finalize=False)
        files.append(path)
    game, copies = settings.get("game_folder"), []
    if shared and game and os.path.isdir(game):      # Litematica and WorldEdit read these two
        copies = [settings.deliver(f, game) for f in files if f.endswith((".litematic", ".schem"))][-1:]
    scale = scale or auto_scale(size)
    for view in views:
        images.append(render(final, f"{picture}_{view}.png", view=view, scale=scale, pack=pack, cut=cut))
    if area is not None:
        from .render import crop
        near = crop(final, area)
        images.append(render(near, f"{picture}_close.png", view=views[0], scale=auto_scale(near.bounds()[1]), pack=pack))
    issues = lint(final, pack=pack)
    blocks = sum(1 for _ in final)
    result = {"files": files, "copies": copies, "images": images, "issues": issues, "notes": notes,
              "size": (w, h, l), "blocks": blocks, "needs": least}
    _summary(final.name or os.path.basename(base), result)
    return result


def _summary(name, r):
    w, h, l = r["size"]
    print(f"{name}: {w}x{h}x{l} (W x H x L), {r['blocks']} blocks")
    print(f"  needs Minecraft {r['needs'] or '1.20.1'} or later")
    for f in r["files"] + r["images"]:
        print(f"  wrote {f}")
    for f in r["copies"]:
        print(f"  copied into the game: {f}")
    for n in r["notes"]:
        print(f"  note: {n}")
    if r["issues"]:
        bugs = [i for i in r["issues"] if i.kind in BUGS]
        advice = [i for i in r["issues"] if i.kind not in BUGS]
        print(f"  lint: {len(bugs)} to fix, {len(advice)} to consider")
        for title, some, most in (("fix", bugs, 12), ("consider", advice, 5)):
            for i in some[:most]:
                print(f"    {title}: {i.kind}: {i.message}")
            if len(some) > most:
                print(f"    ... {len(some) - most} more to {title}")
    else:
        print("  lint: no issues")
