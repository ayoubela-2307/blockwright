"""Command line: python scripts/mcbuild <render|convert|info|lint|study|materials|light|compare|doc|new|setup|pack|live> ...  (or python -m mcbuild)."""
import argparse
import collections
import os
import sys

if __package__ in (None, ""):                      # run as `python scripts/mcbuild`
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    __package__ = "mcbuild"

from mcbuild.formats import load, release_of, save  # noqa: E402
from mcbuild.render import VIEWS, render  # noqa: E402
from mcbuild.render.textures import TextureChain  # noqa: E402
from mcbuild.versions import needs  # noqa: E402


class CliError(Exception):
    pass


def _parse_cut(text):
    if not text:
        return None
    if "=" in text:                                  # the build's own coordinates
        return text
    axis, _, value = text.partition(":")
    if axis not in ("x", "y", "z") or not value.lstrip("-").isdigit():
        raise CliError(f"--cut must look like y:3 (axis x, y or z), got {text!r}")
    return axis, int(value)


def cmd_materials(args):
    from mcbuild import stock
    from mcbuild.formats import load, save
    b = load(args.file)
    have = stock.Stock(args.have) if args.have else None
    if args.fit:
        if have is None:
            raise CliError("--fit needs --have")
        if os.path.exists(args.fit):
            raise CliError(f"{args.fit} exists already: choose another name")
        b, done = stock.fit(b, have, args.ground)
        save(b, args.fit)
        print(f"wrote {args.fit}")
        for block, new in done["swapped"].items():
            print(f"  {block} -> " + ", ".join(f"{k} x{n}" for k, n in new.items()))
    print(stock.table(b, have, args.ground))


def cmd_light(args):
    from mcbuild import light
    from mcbuild.formats import load, save
    if os.path.exists(args.out):
        raise CliError(f"{args.out} exists already: choose another name")
    b = load(args.file)
    before = len(light.dark(b))
    n = light.brighten(b, args.lamp)
    save(b, args.out)
    print(f"{before} dark cells indoors, {n} lamps added, {len(light.dark(b))} cells left; wrote {args.out}")


def _numbers(text, n, what):
    try:
        out = [float(v) for v in text.split(",")]
    except ValueError:
        out = []
    if len(out) != n:
        raise CliError(f"{what} needs {n} numbers separated by commas, got {text!r}")
    return out


def cmd_compare(args):
    from mcbuild import likeness
    from mcbuild.formats import load
    r = likeness.compare(load(args.file), args.picture, args.view, args.out, args.above,
                         [int(v) for v in _numbers(args.area, 4, "--area")] if args.area else None,
                         [tuple(_numbers(p, 2, "--outline")) for p in args.outline.split()] if args.outline else None,
                         _numbers(args.crop, 4, "--crop") if args.crop else None, args.mirror)
    print(f"outline: {r['score']}% alike, {r['proportions'][1]} wide for 1 tall (picture: {r['proportions'][0]})")
    for note in r["notes"]:
        print("  " + note)
    if r["image"]:
        print(f"wrote {r['image']} (blue: the picture, orange: the build, grey: both)")


def cmd_doc(args):
    import importlib
    import inspect
    for name in args.names:
        module, _, what = name.partition(".")
        if not what and module in ("finish", "Material", "Build", "render", "floors", "crop", "sheet"):     # said without their module
            module, what = {"finish": "workflow", "Material": "material", "Build": "build"}.get(module, "render"), module
        try:
            mod = importlib.import_module("mcbuild." + module)
        except ImportError:
            raise CliError(f"no module {module!r} in the toolkit") from None
        found = [what] if what else [n for n, f in vars(mod).items() if inspect.isfunction(f) and f.__module__ == mod.__name__ and n[0] != "_"]
        for n in found:
            f = getattr(mod, n, None)
            if f is None:
                raise CliError(f"no {n!r} in {module}")
            sign = str(inspect.signature(f)) if callable(f) else ""
            text = inspect.getdoc(f) or ""
            print(f"{module}.{n}{sign}\n    " + (text if what else text.split("\n\n")[0]).replace("\n", "\n    ") + "\n")


def cmd_new(args):
    import re
    here = os.path.dirname(os.path.abspath(__file__))
    folder = os.path.join(here, "..", "..", "references", "recipes")
    parts = [p for p in args.recipe.replace("\\", "/").split("/") if p not in ("", ".", "..")]
    path = os.path.join(folder, *parts[-2:]) + ".md"
    if not os.path.isfile(path) or os.path.basename(path) == "README.md":
        community = os.path.join(folder, "community")
        known = ", ".join(sorted(f[:-3] for f in os.listdir(folder) if f.endswith(".md")) +
                          sorted("community/" + f[:-3] for f in os.listdir(community) if f.endswith(".md") and f != "README.md"))
        raise CliError(f"no recipe {args.recipe!r} (known: {known})")
    if os.path.exists(args.out):
        raise CliError(f"{args.out} exists already: choose another name")
    with open(path, encoding="utf-8") as f:
        code = next((c for c in re.findall(r"```python\n(.*?)```", f.read(), re.S) if "def build(" in c), "")
    from mcbuild.recipes import check
    problems = check(code)
    if problems:                                   # never hand over code that could harm, even from the skill's folders
        raise CliError(f"recipe {args.recipe!r} refused, it could be harmful or is incomplete: " + "; ".join(problems))
    name = os.path.splitext(os.path.basename(args.out))[0]
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        code = re.sub(r'Build\("\w+"\)', f'Build("{name}")', code, count=1)
        f.write(f'import sys\n\nsys.path.insert(0, r"{os.path.dirname(here)}")\n' + code.rstrip() +
                f'\n\n\nif __name__ == "__main__":\n    from mcbuild import finish\n    finish(build(), "{name}")\n')
    print(args.out)


def cmd_info(args):
    b = load(args.file)
    lo, (w, h, l) = b.bounds()
    counts = collections.Counter(s for _, s in b)
    print(f"{b.name}: {w} x {h} x {l} (x, y, z), {sum(counts.values())} blocks, "
          f"{len(counts)} block states")
    least, recent = needs(b, release_of(args.file))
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


def cmd_report(args):
    from mcbuild.report import report
    r = report(args.title, args.what, args.steps or "", args.expected or "")
    print(r["text"])
    print("saved in", r["path"])
    print("nothing was sent. To send it, open one of these links, read it and press Submit:")
    print("  no account needed:", r["form"])
    print("  with a GitHub account:", r["url"])


def cmd_share(args):
    from mcbuild.recipes import RecipeError, share
    try:
        r = share(args.script, args.name, args.notes, args.author)
    except RecipeError as e:
        raise CliError(str(e))
    print("recipe:", r["path"])
    print("picture:", r["picture"])
    print("nothing was sent. To share it, open this link (a GitHub account is needed), tick the licence box, drag both files in, Submit:")
    print(r["url"])


def cmd_check_recipe(args):
    from mcbuild.recipes import review
    r = review(args.file)
    for p in r["problems"]:
        print("problem:", p)
    for a in r["advice"]:
        print("advice:", a)
    if r["problems"]:
        raise CliError(f"{len(r['problems'])} problem(s): do not add this recipe as it is")
    print(f"no problem found: {r['blocks']} blocks, picture {r['picture']}. Read the code too before adding it.")


def main(argv=None):
    p = argparse.ArgumentParser(prog="mcbuild", description="Inspect, convert and render "
                                "Minecraft builds (.schem, .litematic, .nbt).")
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("render", help="render PNG previews")
    r.add_argument("file")
    r.add_argument("--views", default="sw,ne", help="comma list of: " + ", ".join(VIEWS))
    r.add_argument("--scale", type=int, default=8, help="pixels per block (default 8)")
    r.add_argument("--pack", help="your resource pack: folder, .zip or client .jar")
    r.add_argument("--cut", help="y:3 keeps the 4 lowest layers; y=12, x=4, z=4 cut at that coordinate of the build")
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

    m = sub.add_parser("materials", help="what a build costs; --have: what lacks; --fit: the build again with the blocks one has")
    m.add_argument("file")
    m.add_argument("--have", help="a list of blocks: a text file (one per line, with or without a number)")
    m.add_argument("--fit", metavar="OUT", help="write the build with the blocks of --have")
    m.add_argument("--ground", action="store_true", help="count the natural ground of the plot too")
    m.set_defaults(func=cmd_materials)

    g = sub.add_parser("light", help="hang lanterns where monsters could appear, and write the result")
    g.add_argument("file")
    g.add_argument("out")
    g.add_argument("--lamp", default="lantern", help="lantern (default), soul_lantern, torch...")
    g.set_defaults(func=cmd_light)

    v = sub.add_parser("compare", help="how close is the outline of a build to a picture")
    v.add_argument("file")
    v.add_argument("picture")
    v.add_argument("--view", default="south", help="south, north, east or west")
    v.add_argument("--out", help="a PNG with both outlines: blue the picture, orange the build")
    v.add_argument("--above", type=int, help="lowest y that counts, to leave the ground out")
    v.add_argument("--area", help="x0,z0,x1,z1: the building alone")
    v.add_argument("--crop", help="left,top,right,bottom of the building in the picture, from 0 to 1")
    v.add_argument("--outline", help="its corners in the picture: \"0.1,0.9 0.1,0.4 0.5,0.1 ...\"")
    v.add_argument("--mirror", action="store_true")
    v.set_defaults(func=cmd_compare)

    sh = sub.add_parser("share", help="a recipe from a build script, for the user to send (sends nothing)")
    sh.add_argument("script", help="a script that defines build() and returns the Build")
    sh.add_argument("--name", required=True, help="the name of the recipe, e.g. 'Water mill'")
    sh.add_argument("--notes", required=True, help="markdown: one paragraph, then ## Steps, ## Variations, ## Common mistakes")
    sh.add_argument("--author", help="the name to credit, only if the user wants it")
    sh.set_defaults(func=cmd_share)

    cr = sub.add_parser("check-recipe", help="for the maintainer: is a shared recipe safe, does it build, a picture of it")
    cr.add_argument("file")
    cr.set_defaults(func=cmd_check_recipe)

    rp = sub.add_parser("report", help="a bug report about the skill, for the user to read and send (sends nothing)")
    rp.add_argument("title")
    rp.add_argument("--what", required=True, help="what went wrong")
    rp.add_argument("--steps", help="the shortest code that shows it")
    rp.add_argument("--expected", help="what should have happened")
    rp.set_defaults(func=cmd_report)

    d = sub.add_parser("doc", help="signature and help of toolkit functions, e.g. doc roofs.dormer nature (a whole module)")
    d.add_argument("names", nargs="+")
    d.set_defaults(func=cmd_doc)

    n = sub.add_parser("new", help="start a build script from a recipe, e.g. new house builds/mill.py")
    n.add_argument("recipe", help="a file of references/recipes, without .md")
    n.add_argument("out")
    n.set_defaults(func=cmd_new)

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
