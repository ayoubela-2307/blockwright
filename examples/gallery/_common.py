"""Shared bits for the gallery scripts: the toolkit on sys.path and recipe loading."""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))


def recipe(name):
    """The `build` function of references/recipes/<name>.md, as SKILL.md says to reuse it."""
    with open(os.path.join(ROOT, "references", "recipes", name + ".md"), encoding="utf-8") as f:
        text = f.read()
    code = [c for c in re.findall(r"```python\n(.*?)```", text, re.S) if "def build(" in c][0]
    ns = {}
    exec(code, ns)
    return ns["build"]


def style_palette(name):
    with open(os.path.join(ROOT, "references", "styles", name + ".md"), encoding="utf-8") as f:
        text = f.read()
    code = [c for c in re.findall(r"```python\n(.*?)```", text, re.S) if "def palette():" in c][0]
    ns = {}
    exec(code, ns)
    return ns["palette"]()


def run(make, slug):
    from mcbuild import finish
    return finish(make(), os.path.normpath(os.path.join(ROOT, "out", "gallery", slug)), pack=os.environ.get("BLOCKWRIGHT_PACK", "bundled"),
                  formats=("schem", "litematic", "nbt"))
