"""One schematic being edited by several hands: the blocks, the history, the selection, the file."""
import base64
import collections
import json
import os
import shutil
import struct
import threading
import time
from typing import Dict, List, Optional

from ..blockstate import AIR, normalize
from ..build import Build
from ..connect import refresh
from ..formats import load, save
from ..render.quads import quads_for
from ..render.textures import TextureChain
from ..settings import deliver, digest, free_name
from ..settings import get as remembered
from ..versions import VERSIONS, needs
from .place import DIRS, oriented, partner, replaceable, short, swapped

MAX_CHANGES = 400_000
KEPT_EVENTS = 3000
OPERATIONS = ("set", "swap", "remove", "fill", "rotate")
PINS = ("change", "like")                             # what the user can say about a place


class Session:
    """Every change goes through edit(): pages hear about it, it can be undone, and Claude finds
    it in report() if somebody else made it."""

    def __init__(self, build: Build, chain: Optional[TextureChain] = None, path: Optional[str] = None,
                 copy_to: Optional[str] = None, version: Optional[str] = None, notes=()):
        self.build = build
        self.chain = chain or TextureChain()
        self.path, self.copy_to, self.version, self.notes = path, copy_to, version, list(notes)
        self.lock = threading.RLock()
        self.news = threading.Condition(self.lock)
        self.id = f"{time.time():.6f}"
        self.seq = 0                                 # number of edits so far
        self.first_event, self.events = 1, []        # what pages must replay, numbered from 1
        self.history, self.undone = [], []           # steps: {"author", "label", "op", "changes"}
        self.log: List[dict] = []                    # one line per edit, for the page
        self.touched: List[tuple] = []               # (seq, positions)
        self.unseen: List[dict] = []                 # edits report() has not given yet
        self.selection: List[tuple] = []
        self.selected_by, self.selected_label = "user", ""
        self.proposed: List[tuple] = []              # the last selection made by Claude, while the user adjusts it
        self.saved_seq, self.saved_to = 0, None
        self._kept_seq, self._kept = 0, None         # last automatic copy
        self._ours = {path} if path else set()       # files this session may replace...
        self._written = {digest(path)} if path else set()   # ...and every content it knows as its own
        self.states: List[str] = [AIR]
        self.state_index: Dict[str, int] = {AIR: 0}
        self.models: List[dict] = [{"q": [], "solid": 0}]
        self.textures: List[dict] = [{"name": "", "size": 1, "soft": 0, "rgba": base64.b64encode(b"\xff" * 4).decode()}]
        self.texture_index: Dict[str, int] = {"": 0}
        self.pins: List[dict] = self._read_pins()
        build.blocks = {p: s for p, s in build.blocks.items() if s != AIR}
        for s in sorted(set(build.blocks.values())):
            self._define(s)

    @classmethod
    def open(cls, path: str, chain: Optional[TextureChain] = None, copy_to: Optional[str] = None) -> "Session":
        path = os.path.abspath(path)
        build = load(path)
        build.name = os.path.splitext(os.path.basename(path))[0]
        version, notes = _about(path)
        return cls(build, chain, path, copy_to, version, notes)

    # --- drawing data --------------------------------------------------------------------------
    def _define(self, state: str) -> int:
        i = self.state_index.get(state)
        if i is None:
            i = self.state_index[state] = len(self.states)
            self.states.append(state)
            self.models.append(self._model(state))
        return i

    def _model(self, state: str) -> dict:
        d = quads_for(state, self.chain)
        m = {"solid": d["solid"], "q": [
            [q["pos"], [round(u, 4) for u in q["uv"]], self._texture(q["tex"]), q["tint"], q["face"], q["cull"]]
            for q in d["quads"]]}
        s = short(state)
        if s in ("water", "lava"):
            m["fluid"] = 1
        if s in ("water", "lava") or s.endswith(("glass", "glass_pane", "ice", "slime_block", "honey_block")):
            m["join"] = s                            # no face between two of them
        return m

    def _texture(self, name: str) -> int:
        i = self.texture_index.get(name)
        if i is None:
            tex = self.chain.get(name)
            if tex is None:
                return 0
            i = self.texture_index[name] = len(self.textures)
            rgba = bytearray(tex.rgba)
            mean = bytes(tex.average()[:3])
            for k in range(0, len(rgba), 4):         # no dark halo around holes seen from afar
                if rgba[k + 3] < 8:
                    rgba[k:k + 3] = mean
            soft = any(12 < a < 243 for a in rgba[3::4])
            self.textures.append({"name": name, "size": tex.size, "soft": int(soft),
                                  "rgba": base64.b64encode(bytes(rgba)).decode()})
        return i

    def preview(self, states, known_textures: int) -> dict:
        """Models for the block list of the page, and the textures it does not have yet."""
        with self.lock:
            models = {s: self._model(normalize(s)) for s in states}
            return {"models": models, "textures": self._textures_from(known_textures)}

    def _textures_from(self, n: int):
        return [[i, self.textures[i]] for i in range(max(0, n), len(self.textures))]

    def state(self) -> dict:
        """Everything a page needs to start."""
        with self.lock:
            return {"id": self.id, "name": self.build.name, "event": self.first_event + len(self.events) - 1,
                    "states": self.states, "models": self.models, "textures": self.textures, "notes": self.notes,
                    "selection": [list(c) for c in self.selection], "selected_by": self.selected_by,
                    "selected_label": self.selected_label, "pins": self.pins, "log": self.log[-60:], **self.blocks()}

    def blocks(self) -> dict:
        with self.lock:
            data = bytearray()
            for (x, y, z), s in self.build.blocks.items():
                data += struct.pack("<iiiI", x, y, z, self.state_index[s])
            return {"seq": self.seq, "count": len(self.build.blocks), "box": self.box(), "palette": self.states,
                    "blocks": base64.b64encode(bytes(data)).decode(), **self._flags()}

    def box(self):
        if not self.build.blocks:
            return [[0, 0, 0], [0, 0, 0]]
        lo, size = self.build.bounds()
        return [list(lo), [lo[i] + size[i] - 1 for i in range(3)]]

    def _flags(self) -> dict:
        return {"dirty": self.seq != self.saved_seq, "undo": len(self.history), "redo": len(self.undone),
                "saved_to": self.saved_to, "needs": list(needs(self.build)), "plays": remembered("version")}

    def _emit(self, event: dict) -> None:
        event["n"] = self.first_event + len(self.events)
        self.events.append(event)
        drop = len(self.events) - KEPT_EVENTS
        if drop > 0:
            del self.events[:drop]
            self.first_event += drop
        self.news.notify_all()

    def events_since(self, n: int, timeout: float = 15.0) -> Optional[List[dict]]:
        """Events after number n, waiting for one; None when the page must reload everything."""
        with self.lock:
            end = self.first_event + len(self.events)
            if not self.first_event <= n + 1 <= end:
                return None
            if n + 1 == end:
                self.news.wait(timeout)
            return self.events[max(0, n + 1 - self.first_event):]

    # --- editing -------------------------------------------------------------------------------
    def edit(self, changes: Dict[tuple, str], author: str, label: str = "", op: str = "set") -> Optional[dict]:
        """Apply {position: state} as one step that can be undone. The other halves of doors, beds
        and tall plants follow, and neighbours connect as in the game. None when nothing changes."""
        if len(changes) > MAX_CHANGES:
            raise ValueError(f"too many blocks at once ({len(changes)}, at most {MAX_CHANGES})")
        with self.lock:
            blocks = self.build.blocks
            todo = self._with_halves({p: normalize(s) for p, s in changes.items()})
            before = {p: blocks.get(p, AIR) for p in todo}
            self._write(todo)
            for p, s in refresh(blocks, [p for p, s in todo.items() if s != before[p]]).items():
                before.setdefault(p, blocks.get(p, AIR))
                blocks[p] = s
            done = [(p, a, blocks.get(p, AIR)) for p, a in before.items() if a != blocks.get(p, AIR)]
            if not done:
                return None
            step = {"author": author, "label": label, "op": op, "changes": done}
            self.history.append(step)
            self.undone.clear()
            return self._announce(step)

    def _with_halves(self, todo: Dict[tuple, str]) -> Dict[tuple, str]:
        get = self.build.blocks.get
        out = dict(todo)
        for p, new in todo.items():                  # what was there loses its other half
            old = get(p, AIR)
            other = partner(p, old)
            if other and short(new) != short(old) and other[0] not in todo and short(get(other[0], AIR)) == short(old):
                out[other[0]] = AIR
        for p, new in todo.items():                  # what comes brings its own
            other = partner(p, new)
            if other and other[0] not in todo:
                there = get(other[0], AIR)
                if out.get(other[0], there) != AIR and not replaceable(there) and short(there) != short(new):
                    raise ValueError(f"no room for {short(new)} at {p}")
                out[other[0]] = other[1]
        return out

    def _write(self, changes: Dict[tuple, str]) -> None:
        for p, s in changes.items():
            if s == AIR:
                self.build.blocks.pop(p, None)
            else:
                self.build.blocks[p] = s

    def _announce(self, step: dict) -> dict:
        self.seq += 1
        changes = step["changes"]
        states, textures, flat = len(self.states), len(self.textures), []
        for (x, y, z), _, s in changes:
            flat += (x, y, z, self._define(s))
        line = {"seq": self.seq, "author": step["author"], "label": step["label"], "op": step["op"],
                "count": len(changes), "summary": _summary(changes), "at": list(changes[0][0])}
        self.log.append(line)
        self.unseen.append({**line, "cells": changes})
        self.touched.append((self.seq, {p for p, _, _ in changes}))
        self._emit({"type": "edit", **line, "changes": flat, "defs": {
            "states": [[i, self.states[i], self.models[i]] for i in range(states, len(self.states))],
            "textures": self._textures_from(textures)}, **self._flags()})
        return line

    def undo(self, author: str) -> bool:
        return self._travel(self.history, self.undone, author, "undo")

    def redo(self, author: str) -> bool:
        return self._travel(self.undone, self.history, author, "redo")

    def _travel(self, source, target, author: str, word: str) -> bool:
        with self.lock:
            if not source:
                return False
            step = source.pop()
            back = [(p, b, a) for p, a, b in step["changes"]]
            self._write({p: s for p, _, s in back})
            target.append(dict(step, changes=back))
            self._announce({"author": author, "label": word, "op": word, "changes": back})
            return True

    def place(self, pos, face: str, frac, looking: str, state: str, author: str) -> Optional[dict]:
        """Place a block by hand against side `face` of the block at `pos`."""
        pos = tuple(int(v) for v in pos)
        if len(pos) != 3 or face not in DIRS or looking not in ("north", "east", "south", "west"):
            raise ValueError("place needs a position, a side and a direction")
        with self.lock:
            hit = self.build.blocks.get(pos, AIR)
            new = oriented(state, face, frac, looking)
            if short(new).endswith("_slab") and short(hit) == short(new):
                if "type=bottom" in hit and face == "up" or "type=top" in hit and face == "down":
                    return self.edit({pos: f"{new.partition('[')[0]}[type=double]"}, author, op="place")
            target = pos
            if not replaceable(hit):
                target = tuple(a + b for a, b in zip(pos, DIRS[face]))
                if not replaceable(self.build.blocks.get(target, AIR)):
                    raise ValueError("that cell is taken")
            return self.edit({target: new}, author, op="place")

    def operate(self, op: str, cells, author: str, state: Optional[str] = None) -> Optional[dict]:
        """set, swap (keeps the orientation), remove, rotate: the given cells. fill: the box around them."""
        from ..transform import rotate_state
        if op not in OPERATIONS:
            raise ValueError(f"unknown operation {op!r} (use one of {', '.join(OPERATIONS)})")
        cells = [tuple(int(v) for v in c) for c in cells]
        if not cells or any(len(c) != 3 for c in cells):
            raise ValueError("no cells given")
        if op in ("set", "swap", "fill") and not state:
            raise ValueError("no block given")
        with self.lock:
            get = self.build.blocks.get
            if op == "remove":
                changes = {c: AIR for c in cells}
            elif op == "set":
                changes = {c: state for c in cells}
            elif op == "swap":
                changes = {c: swapped(get(c), state) for c in cells if get(c)}
            elif op == "rotate":
                changes = {c: rotate_state(get(c), 1) for c in cells if get(c)}
            else:
                lo, hi = ([f(c[i] for c in cells) for i in range(3)] for f in (min, max))
                if (hi[0] - lo[0] + 1) * (hi[1] - lo[1] + 1) * (hi[2] - lo[2] + 1) > MAX_CHANGES:
                    raise ValueError("that box is too big to fill")
                changes = {(x, y, z): state for x in range(lo[0], hi[0] + 1) for y in range(lo[1], hi[1] + 1)
                           for z in range(lo[2], hi[2] + 1)}
            return self.edit(changes, author, op=op)

    def select(self, cells, author: str = "user", label: str = "", page: str = "") -> None:
        """Change what is selected, in every page. `page`: the one it comes from."""
        with self.lock:
            cells = {tuple(int(v) for v in c) for c in cells}
            if any(len(c) != 3 for c in cells):
                raise ValueError("a cell is [x, y, z]")
            self.selection = sorted(cells)
            self.selected_by, self.selected_label = author, label if author == "claude" else ""
            if author == "claude":
                self.proposed = self.selection
            elif not cells.intersection(self.proposed):
                self.proposed = []                   # the user went elsewhere
            self._emit({"type": "select", "cells": [list(c) for c in self.selection], "by": self.selected_by,
                        "label": self.selected_label, "page": page})

    # --- what the user thinks of a place -------------------------------------------------------
    def _pin_file(self) -> Optional[str]:
        from ..workflow import shared_folder
        return os.path.join(os.path.abspath(shared_folder()), "notes", self.build.name + ".json") if self.path else None

    def _read_pins(self) -> List[dict]:
        """The notes of an earlier session on this build."""
        path = self._pin_file()
        try:
            with open(path, encoding="utf-8") as f:
                pins = json.load(f)
            return [p for p in pins if isinstance(p, dict) and p.get("kind") in PINS and isinstance(p.get("id"), int) and p.get("cells")]
        except (OSError, ValueError, TypeError):
            return []

    def _pins_changed(self) -> None:
        path = self._pin_file()
        if path:
            try:
                if self.pins:
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "w", encoding="utf-8") as f:
                        json.dump(self.pins, f, ensure_ascii=False)
                elif os.path.exists(path):
                    os.remove(path)
            except OSError:
                pass                                 # the notes still live in the page
        self._emit({"type": "pins", "pins": self.pins})

    def pin(self, kind: str, text: str = "", cells=None) -> dict:
        """The user marks some cells: "change" (with what they want) or "like" (leave it as it is)."""
        if kind not in PINS:
            raise ValueError(f"unknown mark {kind!r} (use one of {', '.join(PINS)})")
        with self.lock:
            cells = sorted({tuple(int(v) for v in c) for c in cells}) if cells else self.selection
            if not cells or any(len(c) != 3 for c in cells):
                raise ValueError("select the blocks first")
            if len(self.pins) >= 200:
                raise ValueError("too many notes: remove some")
            mark = {"id": 1 + max((p["id"] for p in self.pins), default=0), "kind": kind, "text": str(text).strip()[:2000],
                    "cells": [list(c) for c in cells], "done": False, "answer": ""}
            self.pins.append(mark)
            self._pins_changed()
            return mark

    def settle(self, number: int, answer: str = "", done: bool = True) -> dict:
        """A change is done (or open again): `answer` says what was done."""
        with self.lock:
            mark = next((p for p in self.pins if p["id"] == int(number)), None)
            if mark is None:
                raise ValueError(f"no note number {number}")
            mark["done"], mark["answer"] = bool(done), str(answer).strip()[:2000]
            self._pins_changed()
            return mark

    def unpin(self, number: int) -> None:
        with self.lock:
            left = [p for p in self.pins if p["id"] != int(number)]
            if len(left) == len(self.pins):
                raise ValueError(f"no note number {number}")
            self.pins = left
            self._pins_changed()

    # --- for Claude ----------------------------------------------------------------------------
    def report(self, mark: bool = True, author: str = "claude") -> dict:
        """The selection, and every change made by others since the last report."""
        with self.lock:
            edits = [{"seq": e["seq"], "author": e["author"], "label": e["label"], "op": e["op"], "count": e["count"],
                      "changes": [[list(p), a, b] for p, a, b in e["cells"]]}
                     for e in self.unseen if e["author"] != author]
            if mark:
                self.unseen = []
            sel, picked = self.selection, None
            if sel:
                held = [self.build.blocks.get(c, AIR) for c in sel]
                picked = {"count": len(sel), "box": [[f(c[i] for c in sel) for i in range(3)] for f in (min, max)],
                          "blocks": collections.Counter(held).most_common(),
                          "cells": [[list(c), s] for c, s in zip(sel, held)], "by": self.selected_by}
                if self.proposed and self.proposed != sel:
                    picked["added"] = [list(c) for c in sorted(set(sel) - set(self.proposed))]
                    picked["removed"] = [list(c) for c in sorted(set(self.proposed) - set(sel))]
            return {"name": self.build.name, "path": self.path, "seq": self.seq, "count": len(self.build.blocks),
                    "box": self.box(), "edits": edits, "selection": picked,
                    "pins": [p for p in self.pins if not p["done"]], "notes": self.notes, **self._flags()}

    def push(self, changes: Dict[tuple, str], base: int, label: str, author: str = "claude") -> dict:
        """Apply changes worked out on the build as it was at edit `base`. Cells that somebody
        changed since then are left alone, and returned in "kept"."""
        with self.lock:
            since = set().union(*(cells for seq, cells in self.touched if seq > base))
            kept = sorted(p for p in changes if p in since)
            line = self.edit({p: s for p, s in changes.items() if p not in since}, author, label, op="script")
            liked = [p["id"] for p in self.pins if p["kind"] == "like" and any(tuple(c) in changes for c in p["cells"])]
            return {"seq": self.seq, "count": line["count"] if line else 0, "kept": [list(p) for p in kept], "liked": liked}

    # --- files ---------------------------------------------------------------------------------
    def save(self, path: Optional[str] = None) -> dict:
        """Write the schematic. A file that came from elsewhere is never touched: the result goes to
        the shared folder. A file of the shared folder is replaced, its first version kept in backups/."""
        from ..workflow import shared_folder
        with self.lock:
            home = os.path.abspath(shared_folder())
            if path is None:
                path = self.saved_to
            if path is None and self.path and _same(os.path.dirname(self.path), home):
                path = self.path
            if path is None:
                ext = os.path.splitext(self.path or "")[1].lower() or ".litematic"
                path = os.path.join(home, self.build.name + ext)
            path = self._write_file(os.path.abspath(path))
            self.saved_to, self.saved_seq = path, self.seq
            if self._kept and os.path.exists(self._kept):
                os.remove(self._kept)
            game = self.copy_to or remembered("game_folder")
            copied = deliver(path, game, self._written) if game and os.path.isdir(game) else None
            self._emit({"type": "saved", "path": path, "copy": copied, **self._flags()})
            return {"path": path, "copy": copied}

    def autosave(self) -> Optional[str]:
        """Keep unsaved work in backups/ in case the computer stops; the file itself is not touched."""
        from ..workflow import shared_folder
        with self.lock:
            if self.seq in (self.saved_seq, self._kept_seq) or not self.build.blocks:
                return None
            folder = os.path.join(os.path.abspath(shared_folder()), "backups")
            os.makedirs(folder, exist_ok=True)
            ext = os.path.splitext(self.path or "")[1].lower() or ".litematic"
            self._kept = os.path.join(folder, f"{self.build.name} unsaved{ext}")
            save(self.build, self._kept, version=self.version, finalize=False)
            self._kept_seq = self.seq
            return self._kept

    def _write_file(self, path: str) -> str:
        if os.path.exists(path) and path not in self._ours:
            path = free_name(path)                  # somebody else's file: take another name
        folder, (name, ext) = os.path.dirname(path), os.path.splitext(os.path.basename(path))
        os.makedirs(folder, exist_ok=True)
        if path == self.path and self.saved_to is None:
            os.makedirs(os.path.join(folder, "backups"), exist_ok=True)
            shutil.copy2(path, os.path.join(folder, "backups", f"{name} {time.strftime('%Y-%m-%d %H.%M.%S')}{ext}"))
        part = os.path.join(folder, f"{name}.part{ext}")
        save(self.build, part, version=self.version, finalize=False)
        os.replace(part, path)
        self._ours.add(path)
        self._written.add(digest(path))
        return path


def _same(a: str, b: str) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _summary(changes) -> List[list]:
    """The most frequent changes, orientation aside: [["oak_planks", "air", 12], ...]."""
    return [[a, b, n] for (a, b), n in collections.Counter((short(a), short(b)) for _, a, b in changes).most_common(3)]


def _about(path: str):
    """(game version of the file, what this editor would lose: "entities", "contents")."""
    from ..nbt import read_nbt
    try:
        _, root = read_nbt(path)
    except Exception:
        return None, []
    root = root.get("Schematic", root)
    number = root.get("MinecraftDataVersion", root.get("DataVersion"))
    older = [v for v, n in VERSIONS.items() if number is not None and n <= int(number)]
    regions = list(root["Regions"].values()) if "Regions" in root else [root]
    notes = []
    if any(r.get("Entities") or r.get("entities") for r in regions):
        notes.append("entities")
    blocks = root.get("blocks")
    if any(r.get("TileEntities") or r.get("BlockEntities") for r in regions) or \
            isinstance(blocks, list) and any("nbt" in b for b in blocks):
        notes.append("contents")
    return (max(older, key=VERSIONS.get) if older else None), notes
