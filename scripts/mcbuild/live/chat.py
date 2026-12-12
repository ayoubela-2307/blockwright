"""The conversation beside the build. Messages typed in the page wait here until Claude reads them
(`live wait` returns as soon as one arrives); what is said in the Claude Code session is shown in
the page by following the session's own log on this computer. Nothing leaves the computer."""
import glob
import json
import os
import re
import threading
import time
from typing import Callable, List, Optional, Tuple

KEPT = 300                                           # messages a page receives when it opens
FIRST_LOOK = 30_000_000                              # bytes read back in a long log
MAX_TEXT = 20_000
GRACE = 6.0                                          # seconds a listener may be silent between two polls


# --- the log of the Claude Code session -----------------------------------------------------------
def log_file(session_id: str) -> Optional[str]:
    """The log of a Claude Code session, or None. The id is checked: it is never a path."""
    if not re.fullmatch(r"[0-9A-Za-z-]{8,64}", session_id or ""):
        return None
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    found = glob.glob(os.path.join(glob.escape(home), "projects", "*", session_id + ".jsonl"))
    return max(found, key=os.path.getmtime) if found else None


def _words(content) -> str:
    """The text of a message, without what the tools or the application added to it."""
    if isinstance(content, list):
        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in content):
            return ""
        content = "\n\n".join(x.get("text", "") if x.get("type") == "text" else "[image]" if x.get("type") == "image" else ""
                              for x in content if isinstance(x, dict))
    if not isinstance(content, str):
        return ""
    command = re.search(r"<command-name>(.*?)</command-name>", content, re.S)
    if command:
        more = re.search(r"<command-args>(.*?)</command-args>", content, re.S)
        return f"{command.group(1)} {more.group(1) if more else ''}".strip()
    text = re.sub(r"<(system-reminder|local-command-[a-z]+|bash-[a-z]+|task-notification)\b.*?</\1>", "", content, flags=re.S)
    text = re.sub(r"</?pasted_content\b[^>]*>", "", text).strip()
    return text[:MAX_TEXT]


def read_line(line: bytes) -> Optional[dict]:
    """One line of the log as {"who", "text", "ref", "at", "busy"}; None when it is nobody's words.
    "busy" says whether Claude is at work after it (None: no news)."""
    if not any(w in line for w in (b'"assistant"', b'"user"', b'"queued_command"')):
        return None
    try:
        m = json.loads(line)
    except ValueError:
        return None
    if not isinstance(m, dict) or any(m.get(k) for k in ("isMeta", "isSidechain", "isCompactSummary", "isVisibleInTranscriptOnly")):
        return None
    out = {"who": "user", "text": "", "ref": m.get("uuid"), "at": m.get("timestamp"), "busy": None}
    said = m.get("message") if isinstance(m.get("message"), dict) else {}
    if m.get("type") == "assistant":
        parts = [x.get("text", "") for x in said.get("content") or [] if isinstance(x, dict) and x.get("type") == "text"]
        out.update(who="claude", text="\n\n".join(parts).strip()[:MAX_TEXT],
                   busy={"end_turn": False, "stop_sequence": False, "tool_use": True}.get(said.get("stop_reason")))
        return out if out["text"] or out["busy"] is not None else None
    extra = m.get("attachment") if isinstance(m.get("attachment"), dict) else {}
    if m.get("type") == "user":
        origin, content = m.get("origin"), said.get("content")
    elif m.get("type") == "attachment" and extra.get("type") == "queued_command":   # written while Claude was working
        origin, content = extra.get("origin"), extra.get("prompt")
        if not origin and extra.get("commandMode") != "prompt":
            return None
    else:
        return None
    if isinstance(origin, dict) and origin.get("kind") != "human":
        return None
    text = _words(content)
    if text.startswith("[Request interrupted"):
        return dict(out, busy=False)
    return dict(out, text=text, busy=True) if text else None


class Log:
    """Follows the log of one session."""

    def __init__(self, session_id: str):
        self.session_id, self.path = session_id, log_file(session_id)
        self.at, self.rest, self.looked = 0, b"", time.time()
        if self.path:
            self.at = max(0, os.path.getsize(self.path) - FIRST_LOOK)
            self.cut = self.at > 0                   # the first line is only the end of one

    def read(self) -> List[dict]:
        """What was said since the last call."""
        if time.time() - self.looked > 10:           # the log moves with the session's folder
            self.looked, path = time.time(), log_file(self.session_id)
            if path and path != self.path:
                self.path, self.at, self.rest, self.cut = path, max(0, os.path.getsize(path) - FIRST_LOOK), b"", True
        if not self.path:
            return []
        try:
            size = os.path.getsize(self.path)
            if size < self.at:
                self.at, self.rest, self.cut = 0, b"", False
            if size == self.at:
                return []
            with open(self.path, "rb") as f:
                f.seek(self.at)
                data = f.read(FIRST_LOOK * 2)
        except OSError:
            return []
        self.at += len(data)
        *lines, self.rest = (self.rest + data).split(b"\n")
        if self.cut and lines:
            lines, self.cut = lines[1:], False
        return [m for m in map(read_line, lines) if m]


# --- the conversation -----------------------------------------------------------------------------
class Chat:
    """What the page shows, and what Claude has not read yet. `emit` sends an event to the pages."""

    def __init__(self, emit: Callable[[dict], None]):
        self.emit = emit
        self.news = threading.Condition(threading.RLock())
        self.entries: List[dict] = []
        self.unread: List[dict] = []
        self.known = set()                           # lines of the log already shown
        self.log: Optional[Log] = None
        self.busy = False
        self.number = 0
        self.listener: Tuple[str, float] = ("", 0.0)  # (token, silent until)
        self._told = None

    # --- state ---------------------------------------------------------------------------------
    @property
    def listening(self) -> bool:
        return self.listener[1] > time.time()

    def flags(self) -> dict:
        return {"listening": self.listening, "busy": self.busy, "linked": bool(self.log and self.log.path)}

    def state(self) -> dict:
        with self.news:
            return {"entries": self.entries[-KEPT:], **self.flags()}

    def tell(self) -> None:
        """Say to the pages whether Claude listens or works, when that changed."""
        with self.news:
            now = self.flags()
            if now == self._told:
                return
            self._told = now
        self.emit({"type": "chat-state", **now})

    def _add(self, who: str, text: str, where: str, at=None, **more) -> dict:
        self.number += 1
        entry = {"id": self.number, "who": who, "text": text, "where": where, "at": at or time.time(), **more}
        self.entries.append(entry)
        del self.entries[:-KEPT]
        return entry

    # --- the user, in the page -----------------------------------------------------------------
    def say(self, text: str, cells=()) -> dict:
        """A message from the page, with the cells selected at that moment."""
        text = str(text).strip()[:MAX_TEXT]
        if not text:
            raise ValueError("the message is empty")
        with self.news:
            entry = self._add("user", text, "page", read=False, picked=len(cells))
            self.unread.append({"id": entry["id"], "text": text, "cells": [list(c) for c in cells]})
            self.news.notify_all()
        self.emit({"type": "chat", "entry": entry})
        return {"id": entry["id"], "listening": self.listening}

    # --- Claude --------------------------------------------------------------------------------
    def answer(self, text: str) -> dict:
        """Words of Claude for the page alone, when no session log can be followed."""
        text = str(text).strip()[:MAX_TEXT]
        if not text:
            raise ValueError("the message is empty")
        with self.news:
            entry = self._add("claude", text, "page")
            if not self.log:
                self.busy = False
        self.emit({"type": "chat", "entry": entry})
        self.tell()
        return {"id": entry["id"]}

    def take(self, mark: bool = True) -> List[dict]:
        """The messages Claude has not read; mark=True: they are read now."""
        with self.news:
            out = list(self.unread)
            if not mark or not out:
                return out
            self.unread.clear()
            ids = [m["id"] for m in out]
            for e in self.entries:
                if e["id"] in ids:
                    e["read"] = True
            self.busy = True
        self.emit({"type": "chat-read", "ids": ids})
        self.tell()
        return out

    def wait(self, token: str, timeout: float) -> dict:
        """Wait for a message: {"ready"}, or {"taken"} when somebody else already listens."""
        timeout = max(0.0, min(float(timeout), 25.0))
        with self.news:
            if self.listening and self.listener[0] != token:
                return {"ready": False, "taken": True}
            self.listener = (token, time.time() + timeout + GRACE)
        self.tell()
        with self.news:
            ready = self.news.wait_for(lambda: self.unread, timeout)
            self.listener = ("", 0.0) if ready else (token, time.time() + GRACE)
        self.tell()
        return {"ready": bool(ready), "taken": False}

    # --- the session ---------------------------------------------------------------------------
    def link(self, session_id: str) -> bool:
        """Show the conversation of this Claude Code session."""
        with self.news:
            if not self.log or self.log.session_id != session_id or not self.log.path:
                log = Log(session_id)
                if not log.path:
                    return False
                self.log = log
        self.follow()
        return True

    def follow(self) -> None:
        """Bring in what was said in the session since the last call."""
        with self.news:
            fresh = []
            for m in self.log.read() if self.log else []:
                if m["busy"] is not None:
                    self.busy = m["busy"]
                if m["text"] and m["ref"] not in self.known:
                    self.known.add(m["ref"])
                    fresh.append(self._add(m["who"], m["text"], "session", m["at"]))
        for entry in fresh[-KEPT:]:
            self.emit({"type": "chat", "entry": entry})
        self.tell()
