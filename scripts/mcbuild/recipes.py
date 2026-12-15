"""Recipes shared by users: prepared for sending without personal details, and checked before anyone runs them.

    r = recipes.share("~/Gablecraft/scripts/water_mill.py", "Water mill", "notes.md", author="Sam")
    r["path"], r["picture"], r["url"]     # the recipe, its picture, a GitHub issue to send them with
    recipes.review("water-mill.md")       # for the maintainer: is it safe, does it build, what does it look like

check() reads the code without running it and refuses what could touch the computer (files, network, other programs);
run() then builds it in a separate Python that is stopped after a while. This is a first filter, not a sandbox: a person
still reads every recipe before it joins the skill.
"""
import ast
import os
import re
import subprocess
import sys
import tempfile

from .report import REPO_URL, _clean

SAFE_MODULES = {"math", "random", "itertools", "functools", "collections", "typing", "statistics", "heapq", "string",
                "enum", "dataclasses"}
CLOSED_PARTS = {"formats", "live", "settings", "report", "workflow", "render", "likeness", "recipes", "env", "__main__"}
CLOSED_NAMES = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars", "getattr", "setattr",
                "delattr", "input", "breakpoint", "exit", "quit", "help", "memoryview", "__builtins__"}
CLOSED_ATTRS = CLOSED_PARTS | {"finish", "save", "load", "system", "popen", "remove", "unlink", "rmtree", "rmdir"}
SECTIONS = ("## Steps", "## Variations", "## Common mistakes")
LICENCE = "Apache 2.0 with the Commons Clause"


class RecipeError(ValueError):
    pass


def code_of(markdown: str) -> str:
    """The Python block of a recipe that defines build()."""
    for code in re.findall(r"```python\n(.*?)```", markdown, re.S):
        if "def build(" in code:
            return code
    return ""


def check(code: str) -> list:
    """What makes this code unfit for a recipe, without running it: [] when it may be built."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [f"it does not read as Python: {e.msg}, line {e.lineno}"]
    problems = []
    for node in ast.walk(tree):
        line = getattr(node, "lineno", "?")
        if isinstance(node, ast.Import):
            for a in node.names:
                if not _module_ok(a.name):
                    problems.append(f"line {line}: import {a.name}")
        elif isinstance(node, ast.ImportFrom):
            if node.level or not _module_ok(node.module or ""):
                problems.append(f"line {line}: from {node.module} import ...")
            for a in node.names:
                if a.name in CLOSED_ATTRS or a.name == "*":
                    problems.append(f"line {line}: imports {a.name}")
        elif isinstance(node, ast.Name) and node.id in CLOSED_NAMES:
            problems.append(f"line {line}: uses {node.id}")
        elif isinstance(node, ast.Attribute) and (node.attr.startswith("__") or node.attr in CLOSED_ATTRS):
            problems.append(f"line {line}: uses .{node.attr}")
    if not any(isinstance(n, ast.FunctionDef) and n.name == "build" for n in tree.body):
        problems.append("no build() function: put the building in def build(...) that returns the Build")
    return problems


def _module_ok(name: str) -> bool:
    parts = name.split(".")
    if parts[0] == "mcbuild":
        return not CLOSED_PARTS & set(parts[1:])
    return name in SAFE_MODULES


_RUNNER = r'''
import sys
sys.path.insert(0, sys.argv[1])
from mcbuild.formats import save
ns = {}
with open(sys.argv[2], encoding="utf-8") as f:
    exec(compile(f.read(), "recipe", "exec"), ns)
save(ns["build"](), sys.argv[3])
'''


def run(code: str, timeout: int = 180):
    """Build the recipe in a separate Python, stopped after `timeout` seconds; returns its Build."""
    from .formats import load
    problems = check(code)
    if problems:
        raise RecipeError("unsafe or incomplete recipe: " + "; ".join(problems))
    scripts = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with tempfile.TemporaryDirectory() as tmp:
        src, out = os.path.join(tmp, "recipe.py"), os.path.join(tmp, "recipe.litematic")
        with open(src, "w", encoding="utf-8") as f:
            f.write(code)
        env = dict(os.environ, GABLECRAFT_DIR=tmp, GABLECRAFT_GAME="none")
        try:
            done = subprocess.run([sys.executable, "-I", "-c", _RUNNER, scripts, src, out], cwd=tmp, env=env,
                                  capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RecipeError(f"the recipe did not finish in {timeout} seconds")
        if done.returncode != 0 or not os.path.isfile(out):
            raise RecipeError("the recipe failed: " + (done.stderr.strip().splitlines() or ["no build"])[-1])
        return load(out)


def _tidy(source: str) -> str:
    """The script without what only made it run here: sys.path, finish(), the __main__ block."""
    tree = ast.parse(source)
    lines = source.splitlines()
    drop = set()
    for node in tree.body:
        span = range(node.lineno - 1, getattr(node, "end_lineno", node.lineno))
        main = isinstance(node, ast.If) and "__name__" in (ast.get_source_segment(source, node.test) or "")
        path = isinstance(node, ast.Expr) and "sys.path" in (ast.get_source_segment(source, node) or "")
        plain = isinstance(node, ast.Import) and all(a.name in ("os", "sys") for a in node.names)
        if main or path or plain:
            drop.update(span)
    kept = [l for i, l in enumerate(lines) if i not in drop]
    text = "\n".join(kept)
    text = re.sub(r"(from mcbuild import [^\n]*?)(, finish\b|\bfinish, )", r"\1", text)
    return re.sub(r"\n{3,}", "\n\n\n", text).strip() + "\n"


def share(script: str, name: str, notes: str, author: str = None) -> dict:
    """A recipe made from a build script that defines build(), ready for the user to send: {"text", "path", "picture",
    "url"}. notes: a markdown file with one paragraph about the build, then ## Steps, ## Variations and ## Common mistakes.
    author: the name to credit, only if the user wants it. Saved in shared/<name>/ of the shared folder; sends nothing."""
    from .render import render
    from .workflow import auto_scale, shared_folder
    if not (name or "").strip():
        raise RecipeError("a recipe needs a name")
    try:
        with open(os.path.expanduser(script), encoding="utf-8") as f:
            source = f.read()
        with open(os.path.expanduser(notes), encoding="utf-8") as f:
            about = f.read().strip()
    except OSError as e:
        raise RecipeError(f"cannot read {e.filename}")
    missing = [s for s in SECTIONS if s not in about]
    if missing:
        raise RecipeError("the notes lack " + ", ".join(missing))
    try:
        code = _tidy(source)
    except SyntaxError as e:
        raise RecipeError(f"the script does not read as Python: {e.msg}, line {e.lineno}")
    b = run(code)
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "recipe"
    folder = os.path.join(shared_folder(), "shared", slug)
    os.makedirs(folder, exist_ok=True)
    picture = os.path.join(folder, slug + ".png")
    render(b, picture, view="sw", scale=auto_scale(b.bounds()[1]))
    summary, _, rest = about.partition("## ")
    steps, _, more = ("## " + rest).partition("\n## ")
    text = (f"# Recipe: {name.strip()}\n\nShared by {author.strip() if author and author.strip() else 'a Gablecraft user'}, "
            f"under the licence of Gablecraft ({LICENCE}).\n\n{summary.strip()}\n\n![{name.strip()}]({slug}.png)\n\n"
            f"{steps.strip()}\n\n```python\n{code}```\n\n## {more.strip()}\n")
    text = _clean(text)
    if check(code_of(text)):
        raise RecipeError("the recipe changed when personal details were taken out: check it by hand")
    path = os.path.join(folder, slug + ".md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return {"text": text, "path": path, "picture": picture, "url": _issue(name.strip(), slug, folder)}


def _issue(name: str, slug: str, folder: str) -> str:
    from urllib.parse import urlencode
    body = (f"A recipe for Gablecraft, written with Claude.\n\n"
            f"- [ ] I agree that this recipe is shared under the licence of Gablecraft ({LICENCE}), with the credit written in it.\n\n"
            f"**Attach the two files** by dragging them into this box: `{slug}.md` and `{slug}.png`, from `{_clean(folder)}`.\n")
    return f"{REPO_URL}/issues/new?" + urlencode({"title": f"Recipe: {name}", "labels": "recipe", "body": body})


def review(path: str, timeout: int = 180) -> dict:
    """For the maintainer, before a shared recipe joins the skill: {"problems", "blocks", "picture", "advice"}.
    Reads the code first and builds it only if nothing looks unsafe; the picture is written next to the file."""
    from .connect import finalize
    from .lint import BUGS, lint
    from .render import render
    from .workflow import auto_scale
    with open(path, encoding="utf-8") as f:
        text = f.read()
    blocks = re.findall(r"```python\n(.*?)```", text, re.S)
    code = code_of(text)
    problems = [] if len(blocks) == 1 else [f"{len(blocks)} Python blocks: a recipe has exactly one"]
    problems += [m for m in (check(code) if code else ["no build() function"]) if m not in problems]
    problems += [f"lacks {s}" for s in SECTIONS if s not in text]
    out = {"problems": problems, "blocks": 0, "picture": None, "advice": []}
    if problems:
        return out
    try:
        b = run(code, timeout)
    except RecipeError as e:
        out["problems"].append(str(e))
        return out
    final = finalize(b)
    issues = lint(final)
    out["problems"] += [f"lint {i.kind}: {i.message}" for i in issues if i.kind in BUGS]
    out["advice"] = [f"{i.kind}: {i.message}" for i in issues if i.kind not in BUGS]
    out["blocks"] = sum(1 for _ in final)
    out["picture"] = os.path.splitext(path)[0] + "_check.png"
    render(b, out["picture"], view="sw", scale=auto_scale(b.bounds()[1]))
    return out
