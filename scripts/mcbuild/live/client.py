"""Claude's side of a live session: open a file, read what the user did, push changes."""
import base64
import http.client
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
from typing import Optional

from ..blockstate import AIR, normalize
from ..build import Build

SHOWN = 40                                           # cells listed before the rest is counted


class NotRunning(Exception):
    pass


def _note_file() -> str:
    from ..workflow import shared_folder
    return os.path.join(shared_folder(), ".live.json")


class Live:
    """A running session. `build` is the build as it is now; change it with the toolkit, then
    push(). `selection` is the list of cells the user selected in the page."""

    def __init__(self, port: int):
        self.port = port
        self.url = f"http://127.0.0.1:{port}/"          # "localhost" tries IPv6 first: slow on Windows
        self._build: Optional[Build] = None
        self._was: dict = {}
        self._seq = 0

    def ask(self, path: str, body: Optional[dict] = None, timeout: float = 120):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            if body is None:
                c.request("GET", path)
            else:
                c.request("POST", path, json.dumps(dict(body, author="claude")),
                          {"X-Blockwright": "1", "Content-Type": "application/json"})
            r = c.getresponse()
            data = json.loads(r.read())
        except (OSError, http.client.HTTPException, ValueError) as e:
            raise NotRunning(f"the live session does not answer ({e})") from None
        finally:
            c.close()
        if r.status != 200:
            raise ValueError(data.get("error", "refused"))
        return data

    @property
    def build(self) -> Build:
        if self._build is None:
            self.refresh()
        return self._build

    def refresh(self) -> Build:
        """Read the build again, with the user's latest changes."""
        d = self.ask("/api/blocks")
        raw, palette = base64.b64decode(d["blocks"]), d["palette"]
        b = Build("live")
        b.blocks = {(x, y, z): palette[i] for x, y, z, i in struct.iter_unpack("<iiiI", raw)}
        self._build, self._was, self._seq = b, dict(b.blocks), d["seq"]
        return b

    @property
    def selection(self):
        picked = self.ask("/api/report", {"mark": False})["selection"]
        return [tuple(c) for c, _ in picked["cells"]] if picked else []

    def push(self, label: str) -> dict:
        """Show the changes made to `build` in the page, as one step the user can undo. Cells the
        user changed in the meantime keep their version and are returned in "kept"."""
        now, was = self.build.blocks, self._was
        palette, index, flat = [], {}, []
        for p in set(now) | set(was):
            new = now.get(p, AIR)
            if new != was.get(p, AIR):
                new = normalize(new)
                if new not in index:
                    index[new] = len(palette)
                    palette.append(new)
                flat += (*p, index[new])
        out = self.ask("/api/push", {"cells": flat, "palette": palette, "base": self._seq, "label": label})
        self.refresh()
        return out

    def report(self, mark: bool = True) -> dict:
        return self.ask("/api/report", {"mark": mark})

    def select(self, cells) -> None:
        """Show cells to the user by selecting them in the page."""
        self.ask("/api/select", {"cells": [list(c) for c in cells]})

    def save(self, path: Optional[str] = None) -> dict:
        return self.ask("/api/save", {"path": path} if path else {})


def connect() -> Live:
    """The session running on this computer."""
    try:
        with open(_note_file(), encoding="utf-8") as f:
            live = Live(int(json.load(f)["port"]))
        live.ask("/api/report", {"mark": False}, timeout=20)
        return live
    except (OSError, ValueError, KeyError, NotRunning):
        raise NotRunning("no live session: start one with `mcbuild live open <file>`") from None


def lost_work(path: str) -> Optional[str]:
    """The copy of unsaved work that a session left when the computer or the server stopped, if it is
    more recent than the file."""
    from ..workflow import shared_folder
    name, ext = os.path.splitext(os.path.basename(path))
    kept = os.path.join(os.path.abspath(shared_folder()), "backups", f"{name} unsaved{ext}")
    return kept if os.path.isfile(kept) and os.path.getmtime(kept) > os.path.getmtime(path) else None


# --- command line ---------------------------------------------------------------------------------
def open_file(path: str, copy_to: Optional[str] = None, port: Optional[int] = None) -> Live:
    """Open a schematic in the page, starting the server when needed (it stays on its own)."""
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise ValueError(f"file not found: {path}")
    copy_to = os.path.abspath(copy_to) if copy_to else None
    if copy_to and not os.path.isdir(copy_to):
        raise ValueError(f"folder not found: {copy_to}")
    try:
        live = connect()
        if live.report(mark=False)["dirty"]:
            live.save()                              # never lose the previous build
        live.ask("/api/open", {"path": path, "copy_to": copy_to})
        return live
    except NotRunning:
        pass
    if os.path.exists(_note_file()):
        os.remove(_note_file())
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    command = [sys.executable, here, "live", "serve", path]
    if copy_to:
        command += ["--copy-to", copy_to]
    if port:
        command += ["--port", str(port)]
    log = os.path.join(tempfile.gettempdir(), "blockwright-live.log")
    with open(log, "w", encoding="utf-8") as out:
        extra = {"creationflags": 0x08000000 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=out, stderr=out, close_fds=True, **extra)
    for _ in range(240):
        time.sleep(0.25)
        try:
            return connect()
        except NotRunning:
            if process.poll() is not None:
                break
    with open(log, encoding="utf-8") as f:
        raise ValueError(f"the live server did not start: {f.read()[-600:]}")


def serve(path: str, copy_to: Optional[str], port: Optional[int]) -> None:
    from .server import make_server
    from .session import Session
    server = make_server(Session.open(path, copy_to=copy_to), port)
    os.makedirs(os.path.dirname(_note_file()), exist_ok=True)
    with open(_note_file(), "w", encoding="utf-8") as f:
        json.dump({"port": server.server_address[1], "pid": os.getpid()}, f)
    server.look_after()
    try:
        server.serve_forever()
    finally:
        server.server_close()
        if server.session.seq != server.session.saved_seq:
            server.session.save()
        try:
            os.remove(_note_file())
        except OSError:
            pass


def _cell(c) -> str:
    return f"({c[0]}, {c[1]}, {c[2]})"


def _bare(state: str) -> str:
    return state.replace("minecraft:", "", 1)


def print_status(live: Live, mark: bool = True, everything: bool = False) -> None:
    """What the user selected and changed, as text."""
    r = live.report(mark)
    limit = 10 ** 9 if everything else SHOWN
    lo, hi = r["box"]
    print(f"{r['name']}: {r['count']} blocks, {_cell(lo)} to {_cell(hi)}, edit {r['seq']}, "
          f"{'NOT SAVED' if r['dirty'] else 'saved'}, {live.url}")
    least, recent = r["needs"]
    print(f"needs Minecraft {least or '1.20.1'} or later" + (f" because of {', '.join(recent[:8])}" if recent else "") +
          (f"; the user plays {r['plays']}" if r["plays"] else ""))
    s = r["selection"]
    if s:
        print(f"selected: {s['count']} cell(s), {_cell(s['box'][0])} to {_cell(s['box'][1])}")
        for state, n in s["blocks"][:12]:
            print(f"  {n:5d}  {_bare(state)}")
        if s["count"] <= limit:
            print("  cells: " + ", ".join(_cell(c) for c, _ in s["cells"]))
    else:
        print("selected: nothing")
    if not r["edits"]:
        print("changes by the user since the last look: none")
        return
    print(f"changes by the user since the last look: {len(r['edits'])}")
    for e in r["edits"]:
        print(f"  #{e['seq']} {e['label'] or e['op']}, {e['count']} block(s)")
        groups = {}
        for cell, a, b in e["changes"]:
            groups.setdefault((a, b), []).append(cell)
        for (a, b), cells in sorted(groups.items(), key=lambda g: -len(g[1]))[:limit]:
            where = ", ".join(_cell(c) for c in cells[:limit]) + (f" ... {len(cells) - limit} more" if len(cells) > limit else "")
            print(f"      {_bare(a)} -> {_bare(b)}: {where}")


def add_commands(sub) -> None:
    p = sub.add_parser("live", help="edit a schematic in 3D in the browser, together with Claude")
    p.set_defaults(func=run)
    todo = p.add_subparsers(dest="todo", required=True)
    for name, text in (("open", "open a file in the page"), ("serve", "the server itself (used by open)")):
        o = todo.add_parser(name, help=text)
        o.add_argument("file")
        o.add_argument("--copy-to", help="copy each save into this folder instead of the remembered game folder")
        o.add_argument("--port", type=int)
    s = todo.add_parser("status", help="what the user selected and changed since the last look")
    s.add_argument("--keep", action="store_true", help="do not mark the changes as seen")
    s.add_argument("--all", action="store_true", help="list every cell")
    s.add_argument("--json", action="store_true")
    v = todo.add_parser("save", help="write the schematic")
    v.add_argument("out", nargs="?")
    todo.add_parser("undo", help="undo the last change")
    todo.add_parser("stop", help="save and close the session")


def run(args) -> None:
    if args.todo == "serve":
        return serve(args.file, args.copy_to, args.port)
    if args.todo == "open":
        lost = lost_work(args.file) if os.path.isfile(args.file) else None
        live = open_file(args.file, args.copy_to, args.port)
        print(live.url)
        if lost:
            print(f"note: the last session on this file ended without saving; its work is in {lost}")
        for note in live.report(mark=False)["notes"]:
            print({"entities": "note: this file holds entities (armour stands, item frames...): a saved copy loses them",
                   "contents": "note: this file holds chest contents or sign texts: a saved copy loses them"}[note])
        return None
    try:
        live = connect()
    except NotRunning as e:
        raise ValueError(str(e)) from None
    if args.todo == "status":
        if args.json:
            print(json.dumps(live.report(not args.keep)))
        else:
            print_status(live, not args.keep, args.all)
    elif args.todo == "save":
        out = live.save(os.path.abspath(args.out) if args.out else None)
        print(out["path"])
        if out["copy"]:
            print(out["copy"])
    elif args.todo == "undo":
        print("undone" if live.ask("/api/undo", {})["done"] else "nothing to undo")
    else:
        if live.report(mark=False)["dirty"]:
            print(live.save()["path"])
        live.ask("/api/stop", {})
        print("closed")
    return None
