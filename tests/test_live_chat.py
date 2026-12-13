"""The chat beside the build: the session's log, messages from the page, waiting; Claude's selections."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from _paths import SCRIPTS
from mcbuild import Build
from mcbuild.live import client, server
from mcbuild.live.chat import Chat, Log, log_file, read_line
from mcbuild.live.session import Session
from mcbuild.render.textures import TextureChain

ID = "aaaaaaaa-1111-2222-3333-bbbbbbbbbbbb"


def line(kind, content, uuid="u", **more):
    stop = {"stop_reason": more.pop("stop")} if "stop" in more else {}
    return json.dumps({"type": kind, "uuid": uuid, "timestamp": "2026-12-12T20:00:00Z",
                       "message": {"content": content, **stop}, **more}).encode()


def text(t):
    return [{"type": "text", "text": t}]


class LogLines(unittest.TestCase):
    def said(self, raw):
        m = read_line(raw)
        return (m["who"], m["text"], m["busy"]) if m else None

    def test_words_of_both(self):
        self.assertEqual(self.said(line("user", "a tower")), ("user", "a tower", True))
        self.assertEqual(self.said(line("user", text("a tower"), origin={"kind": "human"})), ("user", "a tower", True))
        self.assertEqual(self.said(line("assistant", text("Here"), stop="end_turn")), ("claude", "Here", False))
        self.assertEqual(self.said(line("assistant", text("First"), stop="tool_use")), ("claude", "First", True))

    def test_only_words(self):
        """Thoughts, tool results, notices and other agents are not part of the conversation."""
        hidden = [line("user", [{"type": "tool_result", "content": "SECRET"}]), line("user", "SECRET", isMeta=True),
                  line("user", "SECRET", isCompactSummary=True), line("user", "SECRET", isSidechain=True),
                  line("assistant", text("SECRET"), isSidechain=True), line("user", "SECRET", origin={"kind": "task-notification"}),
                  line("user", "<system-reminder>SECRET</system-reminder>"), b'{"type":"user", broken', b'["user"]',
                  line("user", "<task-notification>\nSECRET</task-notification>"),
                  json.dumps({"type": "system", "content": 'SECRET "user"'}).encode()]
        for raw in hidden:
            self.assertIsNone(self.said(raw), raw)
        m = self.said(line("assistant", [{"type": "thinking", "thinking": "SECRET"}, *text("Hello")], stop="end_turn"))
        self.assertEqual(m[1], "Hello")
        m = self.said(line("user", "a house<system-reminder>SECRET</system-reminder>"))
        self.assertEqual(m[1], "a house")

    def test_written_while_claude_works(self):
        raw = json.dumps({"type": "attachment", "uuid": "q", "attachment": {
            "type": "queued_command", "prompt": "and a pond", "commandMode": "prompt", "origin": {"kind": "human"}}}).encode()
        self.assertEqual(self.said(raw), ("user", "and a pond", True))
        raw = raw.replace(b'"human"', b'"task-notification"')
        self.assertIsNone(self.said(raw))

    def test_interrupted(self):
        self.assertEqual(self.said(line("user", text("[Request interrupted by user]"))), ("user", "", False))

    def test_command(self):
        self.assertEqual(self.said(line("user", "<command-message>x</command-message><command-name>/blockwright</command-name>"
                                        "<command-args>a castle</command-args>"))[1], "/blockwright a castle")


class WithLog(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = tmp.name
        self.path = os.path.join(tmp.name, "projects", "demo", ID + ".jsonl")
        os.makedirs(os.path.dirname(self.path))
        p = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": tmp.name, "CLAUDE_CODE_SESSION_ID": ID})
        p.start()
        self.addCleanup(p.stop)

    def write(self, *lines, end=b"\n"):
        with open(self.path, "ab") as f:
            f.write(b"\n".join(lines) + end)


class Following(WithLog):
    def test_an_id_is_never_a_path(self):
        self.write(line("user", "x"))
        self.assertEqual(log_file(ID), self.path)
        for bad in ("../../secret", "..", "", None, "*" * 12, ID + "/x", "a\\b" * 4):
            self.assertIsNone(log_file(bad), bad)

    def test_follows_what_is_added(self):
        self.write(line("user", "one", "1"))
        log = Log(ID)
        self.assertEqual([m["text"] for m in log.read()], ["one"])
        self.assertEqual(log.read(), [])
        half = line("assistant", text("two"), "2", stop="end_turn")
        self.write(half[:40], end=b"")
        self.assertEqual(log.read(), [])                                 # a line still being written
        self.write(half[40:])
        self.assertEqual([m["text"] for m in log.read()], ["two"])

    def test_long_log_starts_near_its_end(self):
        self.write(*(line("user", f"message {i}", str(i)) for i in range(200)))
        with mock.patch("mcbuild.live.chat.FIRST_LOOK", 1500):
            got = [m["text"] for m in Log(ID).read()]
        self.assertTrue(0 < len(got) < 20)
        self.assertEqual(got[-1], "message 199")

    def test_chat_shows_each_line_once(self):
        told = []
        chat = Chat(told.append)
        self.assertFalse(chat.link("cccccccc-0000"))
        self.write(line("user", "a tower", "1"), line("assistant", text("On it"), "2", stop="tool_use"))
        self.assertTrue(chat.link(ID))
        self.assertTrue(chat.busy)
        self.write(line("assistant", text("On it"), "2", stop="tool_use"), line("assistant", text("Done"), "3", stop="end_turn"))
        chat.follow()
        chat.link(ID)
        self.assertEqual([(e["who"], e["text"]) for e in chat.state()["entries"]], [("user", "a tower"), ("claude", "On it"), ("claude", "Done")])
        self.assertFalse(chat.busy)
        self.assertEqual(sum(e["type"] == "chat" for e in told), 3)


class Waiting(unittest.TestCase):
    def test_message_wakes_the_listener(self):
        chat, got = Chat(lambda e: None), []
        t = threading.Thread(target=lambda: got.append(chat.wait("a", 10)))
        t.start()
        time.sleep(.2)
        self.assertTrue(chat.listening)
        self.assertEqual(chat.wait("b", 0), {"ready": False, "taken": True})
        chat.say("darker here", [(1, 2, 3)])
        t.join(3)
        self.assertEqual(got, [{"ready": True, "taken": False}])
        self.assertFalse(chat.listening)
        self.assertEqual(len(chat.take(mark=False)), 1)
        self.assertEqual(chat.take()[0]["cells"], [[1, 2, 3]])
        self.assertEqual(chat.take(), [])
        self.assertTrue(chat.entries[0]["read"])

    def test_earlier_message_is_not_lost(self):
        chat = Chat(lambda e: None)
        chat.say("first")
        self.assertTrue(chat.wait("a", 0)["ready"])

    def test_a_listener_that_died_is_forgotten(self):
        chat = Chat(lambda e: None)
        with mock.patch("mcbuild.live.chat.GRACE", 0.05):
            chat.wait("a", 0.01)
            time.sleep(.1)
            self.assertFalse(chat.listening)
            self.assertFalse(chat.wait("b", 0.01)["taken"])

    def test_empty_message(self):
        with self.assertRaises(ValueError):
            Chat(lambda e: None).say("  \n")

    def test_without_a_session_log(self):
        chat = Chat(lambda e: None)
        chat.say("hello")
        chat.take()
        self.assertTrue(chat.busy)
        chat.answer("hi")
        self.assertFalse(chat.busy)
        self.assertEqual([e["who"] for e in chat.entries], ["user", "claude"])


class Together(WithLog):
    def setUp(self):
        super().setUp()
        b = Build("scene")
        b.fill(0, 0, 0, 8, 3, 8, "stone")
        self.s = Session(b, chain=TextureChain("bundled"))
        self.srv = server.make_server(self.s, port=0)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.live = client.Live(self.srv.server_address[1])

    def status(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            client.print_status(self.live)
        return out.getvalue()

    def test_selection_of_claude_adjusted_by_the_user(self):
        self.live.select([(x, 3, 0) for x in range(5)], "the edge")
        state = self.live.ask("/api/state")
        self.assertEqual((state["selected_by"], state["selected_label"]), ("claude", "the edge"))
        self.assertIn("by you", self.status())
        self.s.select([(x, 3, 0) for x in range(1, 5)] + [(0, 2, 0)])
        out = self.status()
        self.assertIn("adjusted by the user: 1 added, 1 removed", out)
        self.assertIn("added: (0, 2, 0)", out)
        self.assertIn("removed: (0, 3, 0)", out)
        self.assertEqual(len(self.live.selection), 5)
        self.s.select([(8, 0, 8)])                                       # somewhere else: a selection of their own
        self.assertNotIn("adjusted", self.status())

    def test_messages_and_status(self):
        self.s.select([(0, 3, 0)])
        self.srv.chat.say("señal aquí 🌳", self.s.selection)
        self.s.select([(1, 3, 0)])
        self.assertEqual(self.live.wait(5), "message")
        out = self.status()
        self.assertIn("señal aquí 🌳", out)
        self.assertIn("selected then: (0, 3, 0)", out)
        self.assertNotIn("señal", self.status())                    # told once
        self.assertEqual(self.live.wait(0.2), "timeout")

    def test_the_page_gets_the_conversation(self):
        self.write(line("user", "a tower", "1"))
        self.assertTrue(self.live.link())
        state = self.live.ask("/api/state")
        self.assertEqual([e["text"] for e in state["chat"]["entries"]], ["a tower"])
        self.assertTrue(state["chat"]["linked"])
        self.assertTrue(state["page"])
        self.live.say("hello")
        self.srv.swap(Session(Build("other"), chain=TextureChain("bundled")))      # another build, same conversation
        self.assertEqual(len(self.live.ask("/api/state")["chat"]["entries"]), 2)

    def test_listening_does_not_keep_the_server_alive(self):
        self.srv.last_use = 0
        self.live.wait(0.1)
        self.assertEqual(self.srv.last_use, 0)

    def test_closed(self):
        self.srv.shutdown()
        self.srv.server_close()
        with mock.patch("mcbuild.live.client.time.sleep"):
            self.assertEqual(self.live.wait(), "closed")


class CommandLine(WithLog):
    def test_wait_prints_accents(self):
        """The whole way, as Claude runs it: open, wait in the background, a message, its text."""
        from mcbuild.formats import save
        b = Build("scene")
        b.fill(0, 0, 0, 3, 1, 3, "stone")
        path = os.path.join(self.home, "scene.litematic")
        save(b, path)
        env = dict(os.environ, BLOCKWRIGHT_DIR=os.path.join(self.home, "shared"), BLOCKWRIGHT_GAME="none", BLOCKWRIGHT_PACK="bundled")
        run = [sys.executable, os.path.join(SCRIPTS, "mcbuild"), "live"]
        self.write(line("user", "a tower", "1"))
        with socket_free() as port:
            pass
        opened = subprocess.run(run + ["open", path, "--port", str(port)], env=env, capture_output=True, timeout=90)
        try:
            self.assertIn(b"the page shows this session", opened.stdout, opened.stderr)
            waiting = subprocess.Popen(run + ["wait"], env=env, stdout=subprocess.PIPE)
            live = client.Live(port)
            for _ in range(80):
                if live.ask("/api/state")["chat"]["listening"]:
                    break
                time.sleep(.1)
            import http.client
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            c.request("POST", "/api/say", json.dumps({"text": "Señal 🌳"}), {"X-Blockwright": "1"})
            self.assertEqual(c.getresponse().status, 200)
            c.close()
            self.assertIn("Señal 🌳", waiting.communicate(timeout=30)[0].decode("utf-8"))
        finally:
            subprocess.run(run + ["stop"], env=env, capture_output=True, timeout=60)


@contextlib.contextmanager
def socket_free():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    try:
        yield s.getsockname()[1]
    finally:
        s.close()


if __name__ == "__main__":
    unittest.main()
