"""The live editor: drawing data, edits, undo, selection, what Claude is told, saving, the server."""
import contextlib
import http.client
import io
import json
import os
import tempfile
import threading
import time
import unittest
from unittest import mock

from _paths import SCRIPTS  # noqa: F401
from mcbuild import Build
from mcbuild.connect import finalize, refresh
from mcbuild.formats import load, save
from mcbuild.live import client, place, server
from mcbuild.live.session import Session
from mcbuild.render.quads import quads_for
from mcbuild.render.textures import TextureChain

AIR = "minecraft:air"


def scene():
    b = Build("scene")
    b.fill(0, 0, 0, 8, 0, 8, "stone")
    b.fill(2, 1, 4, 6, 1, 4, "oak_fence")
    return finalize(b)


class Quads(unittest.TestCase):
    chain = TextureChain("bundled")

    def test_cube_has_six_closed_sides(self):
        d = quads_for("minecraft:stone", self.chain)
        self.assertEqual(len(d["quads"]), 6)
        self.assertEqual(d["solid"], 63)                              # hides what touches it, all round
        self.assertTrue(all(len(q["pos"]) == 12 and len(q["uv"]) == 8 for q in d["quads"]))

    def test_slab_hides_only_below(self):
        d = quads_for("minecraft:stone_slab[type=bottom]", self.chain)
        self.assertEqual(d["solid"], 2)                               # bit 1 = down
        self.assertEqual(max(q["pos"][i] for q in d["quads"] for i in (1, 4, 7, 10)), 0.5)

    def test_glass_hides_nothing(self):
        self.assertEqual(quads_for("minecraft:glass", self.chain)["solid"], 0)

    def test_unknown_block_still_drawn(self):
        self.assertEqual(len(quads_for("mod:thing", self.chain)["quads"]), 6)

    def test_official_models_when_the_pack_has_them(self):
        with tempfile.TemporaryDirectory() as d:
            def put(path, data):
                path = os.path.join(d, "assets", "minecraft", *path.split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w") as f:
                    json.dump(data, f)
            put("blockstates/oak_stairs.json", {"variants": {
                "facing=east": {"model": "minecraft:block/wedge"},
                "facing=south": {"model": "minecraft:block/wedge", "y": 90}}})
            put("models/block/base.json", {"elements": [{"from": [8, 0, 0], "to": [16, 16, 16], "faces": {
                "east": {"texture": "#side", "cullface": "east"}, "up": {"texture": "#side"}}}]})
            put("models/block/wedge.json", {"parent": "block/base", "textures": {"side": {"sprite": "minecraft:block/oak_planks"}}})
            chain = TextureChain(d)
            east = quads_for("minecraft:oak_stairs[facing=east,half=bottom]", chain)["quads"]
            south = quads_for("minecraft:oak_stairs[facing=south]", chain)["quads"]
            self.assertEqual(len(east), 2)
            self.assertEqual({q["tex"] for q in east}, {"block/oak_planks"})
            self.assertEqual({x for q in east if q["cull"] == 4 for x in q["pos"][0::3]}, {1.0})
            side = [q for q in south if q["cull"] == 3][0]             # east turned a quarter: south
            self.assertEqual(set(side["pos"][2::3]), {1.0})


class PngHoles(unittest.TestCase):
    def test_a_grey_or_a_colour_may_mean_transparent(self):
        import struct
        import zlib
        from mcbuild.render.png import SIGNATURE, read_png

        def png(ctype, pixels, trns):
            def chunk(k, b):
                return struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b))
            return (SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 1, 8, ctype, 0, 0, 0)) + chunk(b"tRNS", trns) +
                    chunk(b"IDAT", zlib.compress(b"\0" + pixels)) + chunk(b"IEND", b""))
        self.assertEqual(bytes(read_png(png(0, b"\x00\x64", b"\0\0"))[2]), b"\0\0\0\0\x64\x64\x64\xff")
        self.assertEqual(bytes(read_png(png(2, b"\1\2\3\4\5\6", b"\0\4\0\5\0\6"))[2]), b"\1\2\3\xff\4\5\6\0")


class Refresh(unittest.TestCase):
    def test_same_as_finalize_around_an_edit(self):
        b = scene()
        del b.blocks[(4, 1, 4)]
        b.blocks.update(refresh(b.blocks, [(4, 1, 4)]))
        self.assertIn("east=false", b.get(3, 1, 4))
        self.assertIn("west=true", b.get(3, 1, 4))
        self.assertIn("west=false", b.get(5, 1, 4))


class Placing(unittest.TestCase):
    def test_orientation(self):
        for state, face, frac, yaw, want in (
                ("oak_stairs", "up", (.5, 1, .5), "north", {"facing": "north", "half": "bottom"}),
                ("oak_stairs", "south", (.5, .8, 1), "north", {"facing": "north", "half": "top"}),
                ("oak_log", "east", (1, .5, .5), "west", {"axis": "x"}),
                ("stone_slab", "south", (.5, .8, 1), "north", {"type": "top"}),
                ("stone_slab", "up", (.5, 1, .5), "north", {"type": "bottom"}),
                ("chest", "up", (.5, 1, .5), "north", {"facing": "south"}),
                ("lantern", "down", (.5, 0, .5), "north", {"hanging": "true"}),
                ("oak_trapdoor", "south", (.5, .2, 1), "north", {"facing": "south", "half": "bottom"})):
            got = place.oriented(state, face, frac, yaw)
            for k, v in want.items():
                self.assertIn(f"{k}={v}", got, (state, got))
        self.assertTrue(place.oriented("torch", "south", (.5, .5, 1), "north").startswith("minecraft:wall_torch[facing=south"))
        self.assertIn("facing=west", place.oriented("oak_stairs[facing=west]", "up", (.5, 1, .5), "north"))  # explicit wins

    def test_swap_keeps_the_shape(self):
        old = "minecraft:oak_stairs[facing=east,half=top,shape=straight]"
        self.assertEqual(place.swapped(old, "spruce_stairs"), old.replace("oak", "spruce"))
        self.assertEqual(place.swapped(old, "stone"), "minecraft:stone")


class Edits(unittest.TestCase):
    def setUp(self):
        self.s = Session(scene(), chain=TextureChain("bundled"))

    def test_edit_undo_redo(self):
        before = dict(self.s.build.blocks)
        self.s.edit({(0, 1, 0): "glowstone", (4, 1, 4): AIR}, "user")
        self.assertEqual(self.s.build.get(0, 1, 0), "minecraft:glowstone")
        self.assertIn("east=false", self.s.build.get(3, 1, 4))          # the fence lets go
        after = dict(self.s.build.blocks)
        self.assertTrue(self.s.undo("user"))
        self.assertEqual(self.s.build.blocks, before)
        self.assertTrue(self.s.redo("user"))
        self.assertEqual(self.s.build.blocks, after)
        self.assertFalse(self.s.redo("user"))

    def test_no_change_is_no_edit(self):
        self.assertIsNone(self.s.edit({(0, 0, 0): "stone"}, "user"))
        self.assertEqual(self.s.seq, 0)

    def test_doors_come_and_go_whole(self):
        self.s.place((4, 0, 2), "up", (.5, 1, .5), "north", "oak_door", "user")
        self.assertIn("half=lower", self.s.build.get(4, 1, 2))
        self.assertIn("half=upper", self.s.build.get(4, 2, 2))
        self.s.edit({(4, 2, 2): AIR}, "user")
        self.assertEqual(self.s.build.get(4, 1, 2), AIR)

    def test_no_room_for_a_door(self):
        self.s.edit({(4, 2, 2): "stone"}, "user")
        with self.assertRaises(ValueError):
            self.s.place((4, 0, 2), "up", (.5, 1, .5), "north", "oak_door", "user")
        self.assertEqual(self.s.build.get(4, 1, 2), AIR)

    def test_place_merges_slabs(self):
        self.s.place((1, 0, 1), "up", (.5, 1, .5), "north", "oak_slab", "user")
        self.s.place((1, 1, 1), "up", (.5, .5, .5), "north", "oak_slab", "user")
        self.assertIn("type=double", self.s.build.get(1, 1, 1))

    def test_operations_on_a_selection(self):
        cells = [(x, 1, 4) for x in range(2, 7)]
        self.s.operate("swap", cells, "user", state="spruce_fence")
        self.assertTrue(all("spruce_fence" in self.s.build.get(*c) for c in cells))
        self.s.operate("remove", cells, "user")
        self.s.operate("fill", [(0, 3, 0), (2, 3, 2)], "user", state="oak_planks")
        self.assertEqual(self.s.build.get(1, 3, 1), "minecraft:oak_planks")
        self.s.edit({(5, 1, 5): "oak_stairs[facing=north]"}, "user")
        self.s.operate("rotate", [(5, 1, 5)], "user")
        self.assertIn("facing=east", self.s.build.get(5, 1, 5))

    def test_claude_is_told_every_change_once(self):
        self.s.edit({(0, 1, 0): "glowstone"}, "user")
        self.s.edit({(1, 1, 0): "gold_block"}, "claude", "a gold block")
        self.s.select([(0, 1, 0), (0, 0, 0)])
        r = self.s.report()
        self.assertEqual([e["author"] for e in r["edits"]], ["user"])      # not its own work
        self.assertEqual(r["edits"][0]["changes"], [[[0, 1, 0], AIR, "minecraft:glowstone"]])
        self.assertEqual(r["selection"]["count"], 2)
        self.assertEqual(r["selection"]["box"], [[0, 0, 0], [0, 1, 0]])
        self.assertEqual(self.s.report()["edits"], [])
        self.s.undo("user")
        self.assertEqual(self.s.report()["edits"][0]["label"], "undo")


class Saving(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home, self.game, self.away = (os.path.join(tmp.name, n) for n in ("home", "game", "away"))
        for d in (self.home, self.game, self.away):
            os.makedirs(d)
        env = mock.patch.dict(os.environ, {"GABLECRAFT_DIR": self.home})
        env.start()
        self.addCleanup(env.stop)

    def open(self, folder, **kw):
        path = os.path.join(folder, "hut.litematic")
        save(scene(), path, version="26.3")
        return path, Session.open(path, chain=TextureChain("bundled"), **kw)

    def test_a_file_from_elsewhere_is_never_overwritten(self):
        path, s = self.open(self.away)
        with open(path, "rb") as f:
            original = f.read()
        s.edit({(0, 1, 0): "glowstone"}, "user")
        out = s.save()["path"]
        self.assertEqual(os.path.dirname(out), self.home)
        self.assertEqual(load(out).get(0, 1, 0), "minecraft:glowstone")
        with open(path, "rb") as f:
            self.assertEqual(f.read(), original)

    def test_first_version_is_kept_aside(self):
        path, s = self.open(self.home)
        s.edit({(0, 1, 0): "glowstone"}, "user")
        self.assertEqual(s.save()["path"], path)
        kept = os.listdir(os.path.join(self.home, "backups"))
        self.assertEqual(len(kept), 1)
        self.assertNotIn("minecraft:glowstone", load(os.path.join(self.home, "backups", kept[0])).blocks.values())
        s.edit({(0, 1, 0): AIR}, "user")
        s.save()
        self.assertEqual(len(os.listdir(os.path.join(self.home, "backups"))), 1)

    def test_copy_for_the_game_spares_foreign_files(self):
        with open(os.path.join(self.game, "hut.litematic"), "wb") as f:
            f.write(b"someone else's")
        path, s = self.open(self.home, copy_to=self.game)
        s.edit({(0, 1, 0): "glowstone"}, "user")
        s.save()
        s.edit({(0, 2, 0): "glowstone"}, "user")
        s.save()
        names = sorted(os.listdir(self.game))
        self.assertEqual(len(names), 2)
        with open(os.path.join(self.game, "hut.litematic"), "rb") as f:
            self.assertEqual(f.read(), b"someone else's")
        other = [n for n in names if n != "hut.litematic"][0]
        self.assertEqual(load(os.path.join(self.game, other)).get(0, 2, 0), "minecraft:glowstone")

    def test_unsaved_work_survives_a_crash(self):
        path, s = self.open(self.home)
        self.assertIsNone(s.autosave())                              # nothing to keep
        s.edit({(0, 1, 0): "glowstone"}, "user")
        kept = s.autosave()
        self.assertEqual(load(kept).get(0, 1, 0), "minecraft:glowstone")
        self.assertNotIn("minecraft:glowstone", load(path).blocks.values())   # the file itself: untouched
        self.assertIsNone(s.autosave())                              # already kept
        s.save()
        self.assertFalse(os.path.exists(kept))

    def test_after_a_crash(self):
        path, s = self.open(self.home)
        s.edit({(0, 1, 0): "glowstone"}, "user")
        kept = s.autosave()
        os.utime(path, (1, 1))
        self.assertEqual(client.lost_work(path), kept)                # opening it again says so
        os.utime(kept, (0, 0))
        self.assertIsNone(client.lost_work(path))                     # older than the file: nothing lost
        with open(os.path.join(self.home, ".live.json"), "w") as f:
            json.dump({"port": 1, "pid": 0}, f)
        with self.assertRaisesRegex(client.NotRunning, "live open"):
            client.connect()

    def test_game_version_is_kept(self):
        from mcbuild.nbt import read_nbt
        _, s = self.open(self.home)
        s.edit({(0, 1, 0): "glowstone"}, "user")
        self.assertEqual(int(read_nbt(s.save()["path"])[1]["MinecraftDataVersion"]), 5023)


class Pins(unittest.TestCase):
    """What the user writes on places of the build."""

    def setUp(self):
        self.home = tempfile.mkdtemp()
        env = mock.patch.dict(os.environ, {"GABLECRAFT_DIR": self.home})
        env.start()
        self.addCleanup(env.stop)
        self.path = os.path.join(self.home, "hut.litematic")
        save(scene(), self.path)
        self.s = Session.open(self.path, TextureChain("bundled"))

    def test_mark_settle_remove(self):
        self.s.select([(0, 0, 0), (1, 0, 0)])
        one = self.s.pin("change", " higher ")
        two = self.s.pin("like", cells=[(4, 1, 4)])
        self.assertEqual((one["id"], one["text"], one["cells"], two["id"]), (1, "higher", [[0, 0, 0], [1, 0, 0]], 2))
        self.assertEqual([p["id"] for p in self.s.report()["pins"]], [1, 2])
        self.s.settle(1, "two blocks up")
        self.assertEqual([p["id"] for p in self.s.report()["pins"]], [2])
        self.assertEqual(self.s.state()["pins"][0]["answer"], "two blocks up")
        self.assertEqual(self.s.push({(4, 1, 4): "stone"}, 0, "x")["liked"], [2])
        self.assertEqual(self.s.push({(0, 1, 0): "stone"}, 0, "y")["liked"], [])
        self.s.unpin(1)
        self.assertEqual(len(self.s.pins), 1)
        for bad in (lambda: self.s.pin("hate"), lambda: self.s.settle(9), lambda: self.s.unpin(9), lambda: self.s.pin("like", cells=[(1, 2)])):
            with self.assertRaises(ValueError):
                bad()
        self.s.select([])
        with self.assertRaises(ValueError):
            self.s.pin("change", "where?")

    def test_kept_with_the_build(self):
        self.s.pin("change", "darker", [(0, 0, 0)])
        again = Session.open(self.path, TextureChain("bundled"))
        self.assertEqual([p["text"] for p in again.pins], ["darker"])
        again.unpin(1)
        self.assertEqual(os.listdir(os.path.join(self.home, "notes")), [])
        with open(os.path.join(self.home, "notes", "hut.json"), "w") as f:
            f.write("not json")
        self.assertEqual(Session.open(self.path, TextureChain("bundled")).pins, [])

    def test_claude_reads_and_answers(self):
        srv = server.make_server(self.s, port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        live = client.Live(srv.server_address[1])
        live.ask("/api/pin", {"kind": "change", "text": "higher", "cells": [[0, 0, 0]]})
        self.assertEqual([(p["text"], p["cells"]) for p in live.pins], [("higher", [(0, 0, 0)])])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            client.print_status(live)
        self.assertIn("note 1, TO CHANGE: higher", out.getvalue())
        live.settle(1, "done")
        self.assertEqual(live.pins, [])


class Server(unittest.TestCase):
    def setUp(self):
        self.s = Session(scene(), chain=TextureChain("bundled"))
        self.srv = server.make_server(self.s, port=0)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def ask(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = {"X-Gablecraft": "1", "Content-Type": "application/json"} if headers is None else headers
        c.request(method, path, json.dumps(body) if body is not None else None, h)
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, data

    def test_page_and_state(self):
        status, page = self.ask("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"<canvas", page)
        self.assertEqual(self.ask("GET", "/app.js")[0], 200)
        state = json.loads(self.ask("GET", "/api/state")[1])
        self.assertEqual(state["count"], len(self.s.build.blocks))
        self.assertEqual(len(state["states"]), len(state["models"]))
        self.assertTrue(state["textures"])
        self.assertEqual(self.ask("GET", "/../session.py")[0], 404)

    def test_only_our_own_page_may_write(self):
        body = {"op": "remove", "cells": [[0, 0, 0]]}
        self.assertEqual(self.ask("POST", "/api/edit", body, {"Content-Type": "text/plain"})[0], 403)
        self.assertEqual(self.ask("GET", "/api/state", None, {"Host": "evil.example"})[0], 403)
        self.assertEqual(self.ask("POST", "/api/edit", body, {"X-Gablecraft": "1", "Origin": "http://evil.example"})[0], 403)
        self.assertEqual(self.s.seq, 0)
        self.assertEqual(self.ask("POST", "/api/edit", body)[0], 200)
        self.assertEqual(self.s.build.get(0, 0, 0), AIR)

    def test_bad_requests_do_not_break_it(self):
        for path, body in (("/api/edit", {"op": "boom", "cells": []}), ("/api/edit", {}), ("/api/place", {"pos": [1]}),
                           ("/api/nope", {}), ("/api/edit", {"op": "fill", "cells": [[0, 0, 0], [9999, 9999, 9999]], "state": "stone"})):
            self.assertIn(self.ask("POST", path, body)[0], (400, 404), path)
        self.assertEqual(self.ask("GET", "/api/state")[0], 200)

    def test_events_reach_the_page(self):
        got = []

        def listen():
            c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
            c.request("GET", "/api/events?since=0")
            r = c.getresponse()
            while True:
                line = r.readline()
                if line.startswith(b"data:"):
                    got.append(json.loads(line[5:]))
                    break
            c.close()
        t = threading.Thread(target=listen)
        t.start()
        time.sleep(.2)
        self.s.edit({(0, 1, 0): "glowstone"}, "claude", "light")
        t.join(10)
        self.assertEqual(got[0]["type"], "edit")
        self.assertEqual(got[0]["label"], "light")
        self.assertEqual(got[0]["changes"][:3], [0, 1, 0])
        self.assertTrue(got[0]["defs"]["states"])                        # a block the page had never seen

    def test_claude_edits_with_the_toolkit(self):
        live = client.Live(self.port)
        b = live.build
        self.assertEqual(b.blocks, {p: s for p, s in self.s.build.blocks.items() if s != AIR})
        b.fill(0, 1, 0, 0, 3, 0, "oak_log[axis=y]")
        self.s.edit({(0, 2, 0): "glowstone"}, "user")                     # the user was faster there
        out = live.push("a post")
        self.assertEqual(out["kept"], [[0, 2, 0]])
        self.assertEqual(self.s.build.get(0, 2, 0), "minecraft:glowstone")
        self.assertEqual(self.s.build.get(0, 3, 0), "minecraft:oak_log[axis=y]")
        self.assertEqual(live.build.get(0, 2, 0), "minecraft:glowstone")   # and the copy is up to date

    def test_address_is_the_fast_one(self):
        self.assertEqual(client.Live(8377).url, "http://127.0.0.1:8377/")

    def test_status_text(self):
        self.s.edit({(0, 1, 0): "glowstone"}, "user")
        self.s.select([(0, 1, 0)])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            client.print_status(client.Live(self.port))
        self.assertIn("glowstone", out.getvalue())
        self.assertIn("(0, 1, 0)", out.getvalue())


if __name__ == "__main__":
    unittest.main()
