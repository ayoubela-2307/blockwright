"""Texture lookup: user pack -> bundled default pack -> fallback colours."""
import hashlib
import json
import os
import warnings
import zipfile
from typing import Dict, Optional, Tuple

from ..env import variable
from .png import read_png

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_PACK = os.path.join(REPO, "textures", "default")
FALLBACK_FILE = os.path.join(REPO, "textures", "fallback_colors.json")
RECENT_FILE = os.path.join(REPO, "textures", "recent_colors.json")
PREFIX = "assets/minecraft/textures/"
BUNDLED = "bundled"                                  # pack="bundled": the free pack, whatever the setting

RGBA = Tuple[int, int, int, int]


class Texture:
    """A square RGBA texture (first frame of animated strips)."""

    def __init__(self, size: int, rgba: bytearray):
        self.size = size
        self.rgba = rgba
        self._avg: Optional[RGBA] = None

    def average(self) -> RGBA:
        """Mean colour of the non-transparent pixels; alpha = mean alpha."""
        if self._avg is None:
            r = g = b = n = alpha = 0
            px = self.rgba
            for i in range(0, len(px), 4):
                a = px[i + 3]
                alpha += a
                if a >= 128:
                    r += px[i]
                    g += px[i + 1]
                    b += px[i + 2]
                    n += 1
            count = len(px) // 4
            n = max(n, 1)
            self._avg = (round(r / n), round(g / n), round(b / n), round(alpha / count))
        return self._avg

    def sample(self, u: float, v: float) -> RGBA:
        """Nearest texel at (u, v) in [0, 1]; v grows downwards."""
        s = self.size
        x = min(s - 1, max(0, int(u * s)))
        y = min(s - 1, max(0, int(v * s)))
        i = (y * s + x) * 4
        p = self.rgba
        return p[i], p[i + 1], p[i + 2], p[i + 3]


def _decode(data: bytes) -> Optional[Texture]:
    try:
        w, h, px = read_png(data)
    except Exception:                       # broken or exotic PNG: treat as missing
        return None
    side = min(w, h)
    if w == side and h == side:
        return Texture(side, px)
    rows = bytearray()
    for y in range(side):                   # top-left square = first animation frame
        start = y * w * 4
        rows += px[start:start + side * 4]
    return Texture(side, rows)


class _Source:
    def read(self, name: str) -> Optional[bytes]:
        raise NotImplementedError

    def read_file(self, path: str) -> Optional[bytes]:
        """Any file below assets/minecraft/, such as a block model."""
        return None

    def list(self, folder: str) -> list:
        """File names in a folder below assets/minecraft/."""
        return []


class _DirSource(_Source):
    def __init__(self, root: str):
        self.root = root

    def read(self, name):
        path = os.path.join(self.root, *(PREFIX + name + ".png").split("/"))
        if os.path.isfile(path):
            with open(path, "rb") as f:
                return f.read()
        return None


    def read_file(self, path):
        full = os.path.join(self.root, "assets", "minecraft", *path.split("/"))
        if os.path.isfile(full):
            with open(full, "rb") as f:
                return f.read()
        return None

    def list(self, folder):
        full = os.path.join(self.root, "assets", "minecraft", *folder.split("/"))
        return os.listdir(full) if os.path.isdir(full) else []


class _ZipSource(_Source):
    def __init__(self, path: str):
        self.zip = zipfile.ZipFile(path)
        self.names = set(self.zip.namelist())
        # Some packs nest everything in one top folder.
        self.base = ""
        if not any(n.startswith("assets/") for n in self.names):
            for n in self.names:
                if "/assets/minecraft/" in n:
                    self.base = n.split("assets/minecraft/")[0]
                    break

    def read(self, name):
        key = self.base + PREFIX + name + ".png"
        return self.zip.read(key) if key in self.names else None

    def read_file(self, path):
        key = f"{self.base}assets/minecraft/{path}"
        return self.zip.read(key) if key in self.names else None

    def list(self, folder):
        start = f"{self.base}assets/minecraft/{folder}/"
        return [n[len(start):] for n in self.names if n.startswith(start) and not n.endswith("/")]


def _open_source(path: str) -> _Source:
    if os.path.isdir(path):
        if not os.path.isdir(os.path.join(path, "assets")) and os.path.isdir(os.path.join(path, "block")):
            # A bare textures folder: wrap it as if it were assets/minecraft/textures.
            class _Bare(_DirSource):
                def read(self, name):
                    p = os.path.join(self.root, *(name + ".png").split("/"))
                    if os.path.isfile(p):
                        with open(p, "rb") as f:
                            return f.read()
                    return None
            return _Bare(path)
        return _DirSource(path)
    if os.path.isfile(path) and zipfile.is_zipfile(path):
        return _ZipSource(path)
    raise ValueError(f"texture pack not found or not a folder/zip/jar: {path}")


# New texture name -> name used by packs made for older versions.
LEGACY_NAMES = {"dirt_path_top": "grass_path_top", "dirt_path_side": "grass_path_side",
                "short_grass": "grass", "smooth_stone": "stone_slab_top"}


def _names(name: str):
    yield name
    folder, _, base = name.rpartition("/")
    if base in LEGACY_NAMES:
        yield f"{folder}/{LEGACY_NAMES[base]}" if folder else LEGACY_NAMES[base]


def default_pack() -> Optional[str]:
    """The textures used when a call gives no pack: the GABLECRAFT_PACK variable, else the
    user's choice (set_default_pack), else None for the bundled pack."""
    from ..settings import get
    path = variable("PACK") or get("pack")
    return None if not path or path == BUNDLED else path


def set_default_pack(path: Optional[str]) -> None:
    """Remember the user's textures (folder, .zip or client .jar) for every later render.
    None or "bundled" goes back to the bundled pack."""
    from ..settings import update
    update(pack=path)


def _newest_game() -> Optional[str]:
    """The newest client jar on this computer: it completes a pack, or an older version of the game."""
    from ..settings import find_game
    jars = find_game()["jars"]
    return jars[0]["path"] if jars else None


def _plain(rgb, name: str) -> Texture:
    """A 16x16 texture of one colour with a little grain, for blocks too recent for the packs at hand."""
    px = bytearray()
    for i in range(256):
        k = 0.95 + hashlib.md5(f"{name}{i}".encode()).digest()[0] / 255 * 0.1
        px += bytes(min(255, int(c * k)) for c in rgb[:3]) + b"\xff"
    return Texture(16, px)


class TextureChain:
    def __init__(self, user_pack: Optional[str] = None, default_dir: Optional[str] = None,
                 fallback_colors: Optional[Dict[str, list]] = None):
        self.sources = []
        if user_pack and user_pack != BUNDLED:
            self.sources.append(_open_source(user_pack))
        elif user_pack is None and default_dir is None and default_pack():
            try:
                self.sources.append(_open_source(default_pack()))
            except (ValueError, OSError, zipfile.BadZipFile):
                warnings.warn(f"your default textures are gone ({default_pack()}): using the bundled pack. "
                              "Choose them again with `mcbuild pack <path>`.")
        if self.sources and default_dir is None:
            newest = _newest_game()
            if newest and os.path.normcase(newest) != os.path.normcase(user_pack or default_pack() or ""):
                try:
                    self.sources.append(_open_source(newest))
                except (ValueError, OSError, zipfile.BadZipFile):
                    pass
        self.recent: Dict[str, list] = {}
        if default_dir is None and os.path.isfile(RECENT_FILE):
            with open(RECENT_FILE, encoding="utf-8") as f:
                self.recent = json.load(f)
        default_dir = default_dir or DEFAULT_PACK
        if os.path.isdir(default_dir):
            self.sources.append(_DirSource(default_dir))
        if fallback_colors is None:
            fallback_colors = {}
            if os.path.isfile(FALLBACK_FILE):
                with open(FALLBACK_FILE, encoding="utf-8") as f:
                    fallback_colors = json.load(f)
        self.fallback = fallback_colors
        self._cache: Dict[str, Optional[Texture]] = {}
        self._where: Dict[str, int] = {}
        self._real: Dict[str, str] = {}
        self._variants: Dict[str, list] = {}
        self._json: Dict[str, Optional[dict]] = {}

    def get(self, name: str) -> Optional[Texture]:
        """Texture like 'block/oak_planks', or None if no source has it.
        Packs made for older versions are searched under the old name too."""
        if name not in self._cache:
            tex = None
            for i, src in enumerate(self.sources):
                for real in _names(name):
                    data = src.read(real)
                    tex = _decode(data) if data is not None else None
                    if tex is not None:
                        self._where[name] = i
                        self._real[name] = real
                        break
                if tex is not None:
                    break
            if tex is None and name in self.recent:
                tex = _plain(self.recent[name], name)
            self._cache[name] = tex
        return self._cache[name]

    def json(self, path: str) -> Optional[dict]:
        """A .json file below assets/minecraft/ (block model or block state), or None."""
        if path not in self._json:
            self._json[path] = None
            for src in self.sources:
                data = src.read_file(path)
                try:
                    found = json.loads(data.decode("utf-8-sig")) if data is not None else None
                except ValueError:
                    found = None
                if isinstance(found, dict):
                    self._json[path] = found
                    break
        return self._json[path]

    def variants(self, name: str) -> list:
        """[name, name1, name2, ...]: random variants some packs ship
        (only from the same pack as `name`, so a user pack is never mixed)."""
        if name not in self._variants:
            found = [name]
            if self.get(name) is not None and name in self._where:
                src = self.sources[self._where[name]]
                k = 1
                while k < 16:
                    data = src.read(f"{self._real.get(name, name)}{k}")
                    tex = _decode(data) if data is not None else None
                    if tex is None or tex.size != self._cache[name].size:
                        break
                    self._cache[f"{name}{k}"] = tex
                    found.append(f"{name}{k}")
                    k += 1
            self._variants[name] = found
        return self._variants[name]

    def color_for_block(self, block_id: str) -> Tuple[int, int, int]:
        """Flat colour for a block with no usable texture (stable across runs)."""
        if block_id in self.fallback:
            r, g, b = self.fallback[block_id][:3]
            return int(r), int(g), int(b)
        digest = hashlib.md5(block_id.encode("utf-8")).digest()
        return tuple(70 + d % 140 for d in digest[:3])
