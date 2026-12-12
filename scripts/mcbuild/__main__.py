"""Command line: python scripts/mcbuild <render|convert|info|lint|study|setup|pack|live> ...  (or python -m mcbuild)."""
import argparse
import collections
import os
import sys

if __package__ in (None, ""):                      # run as `python scripts/mcbuild`
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    __package__ = "mcbuild"

from mcbuild.formats import load, save  # noqa: E402
from mcbuild.render import VIEWS, render  # noqa: E402
from mcbuild.render.textures import TextureChain  # noqa: E402
from mcbuild.versions import needs  # noqa: E402


class CliError(Exception):
    pass


def _parse_cut(text):
    if not text:
        return None
    axis, _, value = text.partition(":")
    if axis not in ("x", "y", "z") or not value.lstrip("-").isdigit():
        raise CliError(f"--cut must look like y:3 (axis x, y or z), got {text!r}")
    return axis, int(value)


def cmd_info(args):
    b = load(args.file)
    lo, (w, h, l) = b.bounds()
    counts = collections.Counter(s for _, s in b)
    print(f"{b.name}: {w} x {h} x {l} (x, y, z), {sum(counts.values())} blocks, "
          f"{len(counts)} block states")
    least, recent = needs(b)
    print(f"needs Minecraft {least or '1.20.1'} or later" + (f" ({', '.join(recent[:8])})" if recent else ""))
    for state, n in counts.most_common():
        print(f"  {n:6d}  {state}")


def cmd_convert(args):
    # Imported files already hold the states the game computed: keep them as they are.
    save(load(args.file), args.out_file, version=args.version, finalize=False)
    print(args.out_file)


def cmd_render(args):
    views = [v.strip() for v in args.views.split(",") if v.strip()]
    bad = [v for v in views if v not in VIEWS]
    if bad:
        raise CliError(f"unknown view(s) {', '.join(bad)}; use {', '.join(VIEWS)}")
    cut = _parse_cut(args.cut)
    b = load(args.file)
    out_dir = args.out or os.path.dirname(os.path.abspath(args.file))
    name = os.path.splitext(os.path.basename(args.file))[0]
    chain = TextureChain(args.pack)
    for v in views:
        print(render(b, os.path.join(out_dir, f"{name}_{v}.png"), view=v, scale=args.scale,
                     cut=cut, chain=chain))


def cmd_lint(args):
    from mcbuild.lint import lint
    issues = lint(load(args.file), pack=args.pack)
    for i in issues:
        print(f"{i.kind}: {i.message}")
    print(f"{len(issues)} issue(s)" if issues else "no issues")


def cmd_study(args):
    from mcbuild.study import report, study
    print(report(study(load(args.file))))


def cmd_setup(args):
    from mcbuild import settings
    given = {"pack": args.pack, "formats": args.formats.split(",") if args.formats else None,
             "version": args.version, "game_folder": args.game_folder}
    given = {k: (None if v in ("none", ["none"]) else v) for k, v in given.items() if v}
    if given:
        settings.update(**given)
    settings.show()


def cmd_pack(args):
    from mcbuild.render.textures import default_pack, set_default_pack
    if args.path:
        set_default_pack(args.path)
    print("default textures:", default_pack() or "bundled free pack")


def main(argv=None):
    p = argparse.ArgumentParser(prog="mcbuild", description="Inspect, convert and render "
                                "Minecraft builds (.schem, .litematic, .nbt).")
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("render", help="render PNG previews")
    r.add_argument("file")
    r.add_argument("--views", default="sw,ne", help="comma list of: " + ", ".join(VIEWS))
    r.add_argument("--scale", type=int, default=8, help="pixels per block (default 8)")
    r.add_argument("--pack", help="your resource pack: folder, .zip or client .jar")
    r.add_argument("--cut", help="keep layers up to N from the bottom/west/north, e.g. y:3")
    r.add_argument("--out", help="output folder (default: next to the file)")
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("convert", help="convert between .schem, .litematic and .nbt")
    c.add_argument("file")
    c.add_argument("out_file")
    c.add_argument("--version", help="target Minecraft version, e.g. 1.21.1 (default: latest)")
    c.set_defaults(func=cmd_convert)

    i = sub.add_parser("info", help="size and block list")
    i.add_argument("file")
    i.set_defaults(func=cmd_info)

    li = sub.add_parser("lint", help="automatic critique: flat walls and roofs, floating blocks, typos")
    li.add_argument("file")
    li.add_argument("--pack", help="your resource pack or client .jar: its blocks count as known")
    li.set_defaults(func=cmd_lint)

    s = sub.add_parser("study", help="measure relief, detail, glass, materials and interior")
    s.add_argument("file")
    s.set_defaults(func=cmd_study)

    u = sub.add_parser("setup", help="what is remembered about the user, and the Minecraft found here")
    u.add_argument("--pack", help="textures of every render: folder, .zip or client .jar ('none' to forget)")
    u.add_argument("--formats", help="what finish() writes, e.g. litematic or schem,nbt ('none' to forget)")
    u.add_argument("--version", help="the Minecraft version they play, e.g. 26.3 ('none' to forget)")
    u.add_argument("--game-folder", help="the schematics folder of their game: builds are copied there ('none')")
    u.set_defaults(func=cmd_setup)

    k = sub.add_parser("pack", help="show or choose the textures every render uses")
    k.add_argument("path", nargs="?", help="resource pack folder, .zip or client .jar; 'bundled' to go back")
    k.set_defaults(func=cmd_pack)

    from mcbuild.live import client
    client.add_commands(sub)

    args = p.parse_args(argv)
    try:
        if hasattr(args, "file") and not os.path.isfile(args.file):
            raise CliError(f"file not found: {args.file}")
        args.func(args)
    except (CliError, ValueError, OSError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
