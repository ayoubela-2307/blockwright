"""A bug report about the skill itself, for the user to read and send: nothing leaves the computer here.

    r = report.report("cascade leaks", "water spills over the bank", steps="nature.cascade(...)")
    r["text"], r["form"], r["url"], r["path"]   # the report; a form filled in with it (no account needed);
                                                # a GitHub issue filled in with it; the file it is saved in
"""
import os
import platform
import re
import sys
from datetime import date
from urllib.parse import urlencode

REPO_URL = "https://github.com/ayoubela-2307/gablecraft"
FORM_URL = "https://tally.so/r/aOBRx2"       # the same report, for people with no GitHub account
MAX_URL = 6500                      # browsers and GitHub refuse much longer links
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")


def skill_version() -> str:
    """The version of the skill: the first entry of its CHANGELOG."""
    try:
        with open(os.path.join(_ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
            for line in f:
                m = re.match(r"## (\d+\.\d+\.\d+)", line)
                if m:
                    return m.group(1)
    except OSError:
        pass
    return "unknown"


def _clean(text: str) -> str:
    """No home folder, user name or e-mail address."""
    text = text or ""
    home = os.path.expanduser("~")
    for h in {home, home.replace("\\", "/"), home.replace("/", "\\")}:
        if len(h) > 3:
            text = text.replace(h, "~")
    return _EMAIL.sub("<e-mail>", text)


def _text(title, what, steps, expected) -> str:
    parts = [f"**What happened:** {what.strip()}"]
    if expected and expected.strip():
        parts.append(f"**Expected:** {expected.strip()}")
    if steps and steps.strip():
        parts.append(f"**How to see it again:**\n\n```python\n{steps.strip()}\n```")
    parts.append(f"Gablecraft {skill_version()}, Python {platform.python_version()}, {platform.system() or sys.platform}")
    parts.append("_Written by Claude with the gablecraft skill, read and sent by its user._")
    return _clean(f"# {title.strip()}\n\n" + "\n\n".join(parts) + "\n")


def link(title: str, body: str) -> str:
    """A link to a new GitHub issue with this title and body, cut to a length browsers accept."""
    def make(b):
        return f"{REPO_URL}/issues/new?" + urlencode({"title": title, "labels": "bug", "body": b})
    url, keep = make(body), len(body)
    while len(url) > MAX_URL and keep > 0:
        keep = keep * 3 // 4
        url = make(body[:keep] + "\n\n_(cut: the whole report is in the file the user kept)_")
    return url


def form_link(text: str) -> str:
    """A link to the report form filled in with this text as plain words, cut to a length browsers accept."""
    plain = re.sub(r"^# ", "", text)
    plain = plain.replace("**", "").replace("```python\n", "").replace("\n```", "")
    plain = re.sub(r"(?m)^_(.*)_$", r"\1", plain)
    url, keep = FORM_URL + "?" + urlencode({"report": plain}), len(plain)
    while len(url) > MAX_URL and keep > 0:
        keep = keep * 3 // 4
        url = FORM_URL + "?" + urlencode({"report": plain[:keep] + " (cut)"})
    return url


def report(title: str, what: str, steps: str = "", expected: str = "") -> dict:
    """A report on a bug of the skill: {"text", "form", "url", "path"}. Saved in reports/ of the shared folder; sends nothing.
    title: one line; what: what went wrong; steps: the shortest code that shows it; expected: what should have happened."""
    if not (title or "").strip() or not (what or "").strip():
        raise ValueError("a report needs a title and what happened")
    title = _clean(title.strip())
    text = _text(title, what, steps, expected)
    from .workflow import shared_folder
    folder = os.path.join(shared_folder(), "reports")
    os.makedirs(folder, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "report"
    path = os.path.join(folder, f"{date.today().isoformat()}-{slug}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return {"text": text, "form": form_link(text), "url": link(title, text.split("\n", 2)[2] if text.count("\n") > 1 else text), "path": path}
