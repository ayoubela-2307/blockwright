"""The local web server behind the 3D page. It listens on this computer only, and refuses requests
that another web site would try to send through the browser."""
import hashlib
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional
from urllib.parse import parse_qs, urlsplit

from ..render.textures import TextureChain
from ..versions import block_names, block_version
from .chat import Chat
from .session import Session

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "page")
PAGES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
         "/scene.js": ("scene.js", "text/javascript"), "/chat.js": ("chat.js", "text/javascript"),
         "/style.css": ("style.css", "text/css")}
HIDDEN = {"air", "cave_air", "void_air", "moving_piston", "piston_head", "end_portal", "end_gateway", "nether_portal",
          "bubble_column", "fire", "soul_fire", "redstone_wire", "tripwire", "barrier", "light", "structure_void"}
DEFAULT_PORT = 8377
MAX_BODY = 60_000_000
IDLE_HOURS = 6


def page_version() -> str:
    """Changes with the files of the page: a page left open then loads itself again."""
    h = hashlib.sha1()
    for name, _ in PAGES.values():
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:12]


def block_ids(chain: TextureChain):
    """[name, version that brought it or None] for the block list: every block of the game up to the
    latest version known here, and those of the user's own jar if it is newer."""
    names = {n[:-5] for src in chain.sources for n in src.list("blockstates") if n.endswith(".json")}
    names.update(block_names())
    return [[n, block_version(n)] for n in sorted(names)
            if n not in HIDDEN and "wall_torch" not in n and not n.startswith("potted_") and
            not n.endswith(("_wall_banner", "_wall_sign", "_wall_hanging_sign", "_wall_head", "_wall_skull",
                            "_wall_fan", "_cauldron", "_plant")) or n == "water_cauldron"]


class LiveServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"            # on Windows it would let two servers share a port

    def __init__(self, session: Session, port: int):
        super().__init__(("127.0.0.1", port), Handler)
        self.session = session
        self.listeners = 0
        self.last_use = time.time()
        self.chat = Chat(self._tell)

    def _tell(self, event: dict) -> None:
        with self.session.lock:
            self.session._emit(event)

    def swap(self, session: Session) -> None:
        old, self.session = self.session, session
        with old.lock:
            old._emit({"type": "reload"})

    def look_after(self) -> None:
        """Keep copies of unsaved work, and stop after hours without anybody."""
        def watch():
            while True:
                time.sleep(20)
                try:
                    self.session.autosave()
                except (OSError, ValueError):
                    pass
                if not self.listeners and time.time() - self.last_use > IDLE_HOURS * 3600:
                    self.shutdown()
                    return
        threading.Thread(target=watch, daemon=True).start()

        def talk():
            while True:
                time.sleep(0.6)
                try:
                    self.chat.follow()
                except (OSError, ValueError):
                    pass
        threading.Thread(target=talk, daemon=True).start()

    def handle_error(self, request, client_address):
        pass                                         # a page that closes mid-answer is not an error


def make_server(session: Session, port: Optional[int] = None) -> LiveServer:
    """A server for `session`; port None tries the usual one, then any free one."""
    if port is not None:
        return LiveServer(session, port)
    for p in (DEFAULT_PORT, DEFAULT_PORT + 1, DEFAULT_PORT + 2, 0):
        try:
            return LiveServer(session, p)
        except OSError:
            continue
    raise OSError("no free port")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server: LiveServer

    def log_message(self, *args):
        pass

    # --- checks --------------------------------------------------------------------------------
    def _trusted(self) -> bool:
        port = self.server.server_address[1]
        ours = {f"{h}:{port}" for h in ("127.0.0.1", "localhost")}
        if self.headers.get("Host", "") not in ours:
            return False                             # a foreign name pointed at this computer
        origin = self.headers.get("Origin")
        if origin and origin not in {f"http://{h}" for h in ours}:
            return False
        # A page from elsewhere cannot add this header without our permission.
        return self.command == "GET" or self.headers.get("X-Gablecraft") == "1"

    def _send(self, status: int, body, kind: str = "application/json") -> None:
        data = body if isinstance(body, bytes) else json.dumps(body, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    # --- reading -------------------------------------------------------------------------------
    def do_GET(self):
        if not self._trusted():
            return self._send(403, {"error": "only the page on this computer may ask"})
        self.server.last_use = time.time()
        url = urlsplit(self.path)
        ask = {k: v[-1] for k, v in parse_qs(url.query).items()}
        session = self.server.session
        if url.path in PAGES:
            name, kind = PAGES[url.path]
            with open(os.path.join(HERE, name), "rb") as f:
                return self._send(200, f.read(), kind)
        if url.path == "/api/state":
            return self._send(200, {**session.state(), "page": page_version(), "chat": self.server.chat.state()})
        if url.path == "/api/blocks":
            return self._send(200, session.blocks())
        if url.path == "/api/ids":
            return self._send(200, block_ids(session.chain))
        if url.path == "/api/events":
            return self._stream(session, ask.get("since", "0"))
        return self._send(404, {"error": "nothing here"})

    def _stream(self, session: Session, since: str) -> None:
        try:
            n = int(since)
        except ValueError:
            return self._send(400, {"error": "since must be a number"})
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        self.server.listeners += 1
        try:
            while self.server.session is session:
                events = session.events_since(n)
                if events is None:
                    break
                for e in events:
                    self.wfile.write(b"data: " + json.dumps(e, separators=(",", ":")).encode() + b"\n\n")
                    n = e["n"]
                if not events:
                    self.wfile.write(b": still here\n\n")
                self.wfile.flush()
            self.wfile.write(b'data: {"type":"reload"}\n\n')
        except OSError:
            pass                                     # the page was closed
        finally:
            self.server.listeners -= 1
            self.server.last_use = time.time()

    # --- writing -------------------------------------------------------------------------------
    def do_POST(self):
        length = self.headers.get("Content-Length", "0")
        if not length.isdigit() or int(length) > MAX_BODY:
            self.close_connection = True
            return self._send(400, {"error": "bad request"})
        raw = self.rfile.read(int(length))
        if not self._trusted():
            return self._send(403, {"error": "only the page on this computer may change the build"})
        if self.path != "/api/wait":                 # Claude listening is not somebody at work
            self.server.last_use = time.time()
        action = getattr(self, "post_" + self.path[5:], None) if self.path.startswith("/api/") else None
        if action is None:
            return self._send(404, {"error": "nothing here"})
        try:
            ask = json.loads(raw or b"{}")
            if not isinstance(ask, dict):
                raise ValueError("an object is expected")
            answer = action(self.server.session, ask, "claude" if ask.get("author") == "claude" else "user")
        except KeyError as e:
            return self._send(400, {"error": f"missing {e}"})
        except (ValueError, TypeError, OSError) as e:
            return self._send(400, {"error": str(e)})
        return self._send(200, {"ok": True} if answer is None else answer)

    def post_edit(self, session, ask, author):
        return session.operate(ask["op"], ask["cells"], author, ask.get("state"))

    def post_place(self, session, ask, author):
        return session.place(ask["pos"], ask["face"], ask["frac"], ask["looking"], ask["state"], author)

    def post_select(self, session, ask, author):
        session.select(ask["cells"], author, str(ask.get("label", ""))[:200], str(ask.get("page", ""))[:40])

    def post_pin(self, session, ask, author):
        return session.pin(str(ask["kind"]), str(ask.get("text", "")), ask.get("cells"))

    def post_settle(self, session, ask, author):
        return session.settle(ask["id"], str(ask.get("answer", "")), bool(ask.get("done", True)))

    def post_unpin(self, session, ask, author):
        session.unpin(ask["id"])

    def post_undo(self, session, ask, author):
        return {"done": session.undo(author)}

    def post_redo(self, session, ask, author):
        return {"done": session.redo(author)}

    def post_save(self, session, ask, author):
        return session.save(ask.get("path"))

    def post_preview(self, session, ask, author):
        return session.preview([str(s) for s in ask["states"]][:200], int(ask.get("textures", 0)))

    def post_report(self, session, ask, author):
        mark = bool(ask.get("mark", True))
        return {**session.report(mark=mark), "messages": self.server.chat.take(mark), "chat": self.server.chat.flags()}

    def post_say(self, session, ask, author):
        chat = self.server.chat
        return chat.answer(ask["text"]) if author == "claude" else chat.say(ask["text"], session.selection)

    def post_wait(self, session, ask, author):
        return self.server.chat.wait(str(ask["token"])[:64], ask.get("timeout", 10))

    def post_link(self, session, ask, author):
        return {"linked": self.server.chat.link(str(ask["session"]))}

    def post_push(self, session, ask, author):
        flat, palette = ask["cells"], ask["palette"]
        changes = {tuple(flat[i:i + 3]): palette[flat[i + 3]] for i in range(0, len(flat), 4)}
        return session.push(changes, int(ask["base"]), str(ask.get("label", ""))[:200], author)

    def post_open(self, session, ask, author):
        self.server.swap(Session.open(ask["path"], copy_to=ask.get("copy_to")))

    def post_stop(self, session, ask, author):
        threading.Thread(target=self.server.shutdown, daemon=True).start()
