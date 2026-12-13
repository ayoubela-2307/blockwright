"""What is remembered about the user between conversations, in settings.json of the shared folder:
their textures, the formats and the game version they want, and the folder their game reads."""
import glob
import hashlib
import json
import os
import re
import shutil
import sys
from typing import Dict, List, Optional

KEYS = ("pack", "formats", "version", "game_folder")
PLATFORM = sys.platform


def _file() -> str:
    from .workflow import shared_folder
    return os.path.join(shared_folder(), "settings.json")


def _read() -> dict:
    try:
        with open(_file(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(data: dict) -> None:
    os.makedirs(os.path.dirname(_file()), exist_ok=True)
    with open(_file(), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def get(key: str, default=None):
    """A remembered value: "pack", "formats", "version" or "game_folder". BLOCKWRIGHT_GAME=none: no game folder."""
    if key == "game_folder" and os.environ.get("BLOCKWRIGHT_GAME") == "none":
        return default
    return _read().get(key, default)


def update(**values) -> None:
    """Remember values; None forgets one. Wrong values raise ValueError and change nothing."""
    from .render.textures import BUNDLED, _open_source
    from .versions import data_version
    from .workflow import FORMATS
    for key, value in list(values.items()):
        if key not in KEYS:
            raise ValueError(f"unknown setting {key!r} (use {', '.join(KEYS)})")
        if key == "pack" and value == BUNDLED:
            value = None
        if value is not None:
            if key in ("pack", "game_folder"):
                value = os.path.abspath(os.path.expanduser(value))
            if key == "pack":
                _open_source(value)
            elif key == "game_folder" and not os.path.isdir(value):
                raise ValueError(f"folder not found: {value}")
            elif key == "version":
                data_version(value)
            elif key == "formats":
                value = [value] if isinstance(value, str) else list(value)
                if not value or any(f not in FORMATS for f in value):
                    raise ValueError(f"unknown format in {value} (use {', '.join(FORMATS)})")
        values[key] = value
    data = {k: v for k, v in {**_read(), **values}.items() if v is not None}
    _write(data)


# --- the user's game ------------------------------------------------------------------------------
def _launchers() -> Dict[str, List[str]]:
    home = os.path.expanduser("~")
    if PLATFORM == "win32":
        data = os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
        official = os.path.join(data, ".minecraft")
    elif PLATFORM == "darwin":
        data = os.path.join(home, "Library", "Application Support")
        official = os.path.join(data, "minecraft")
    else:
        data = os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
        official = os.path.join(home, ".minecraft")
    multi = [os.path.join(d, n) for d in (data, home) for n in ("PrismLauncher", "MultiMC", "PolyMC")]
    multi.append(os.path.join(home, ".var", "app", "org.prismlauncher.PrismLauncher", "data", "PrismLauncher"))
    modrinth = [os.path.join(data, n) for n in ("ModrinthApp", "com.modrinth.theseus")]
    curse = [os.path.join(home, *p) for p in (("curseforge", "minecraft"), ("Documents", "curseforge", "minecraft"))]
    return {"official": [official], "multi": multi, "modrinth": modrinth, "curse": curse}


def find_game() -> dict:
    """Minecraft on this computer: {"jars": [{"version", "path"}, ...] newest first, "schematics":
    [folders that Litematica reads]}. Knows the official launcher, Prism, MultiMC, Modrinth and
    CurseForge. The client .jar of the version played holds the official textures and models."""
    if os.environ.get("BLOCKWRIGHT_GAME") == "none":
        return {"jars": [], "schematics": []}
    where = _launchers()
    jars, folders = {}, []

    def jar(pattern):
        for path in glob.glob(pattern):
            version = re.search(r"\d+(?:\.\d+)+", os.path.basename(path))
            if version and re.fullmatch(r"(?:minecraft-)?\d+(?:\.\d+)+(?:-client)?\.jar", os.path.basename(path)):
                jars.setdefault(version.group(), path)

    def schematics(pattern):
        folders.extend(p for p in sorted(glob.glob(pattern)) if os.path.isdir(p) and p not in folders)

    for root in map(glob.escape, where["official"]):
        jar(os.path.join(root, "versions", "*", "*.jar"))
        schematics(os.path.join(root, "schematics"))
    for root in map(glob.escape, where["multi"]):
        jar(os.path.join(root, "libraries", "com", "mojang", "minecraft", "*", "*client.jar"))
        for game in ("minecraft", ".minecraft"):
            schematics(os.path.join(root, "instances", "*", game, "schematics"))
    for root in map(glob.escape, where["modrinth"]):
        jar(os.path.join(root, "meta", "versions", "*", "*.jar"))
        schematics(os.path.join(root, "profiles", "*", "schematics"))
    for root in map(glob.escape, where["curse"]):
        jar(os.path.join(root, "Install", "versions", "*", "*.jar"))
        schematics(os.path.join(root, "Instances", "*", "schematics"))
    order = sorted(jars, key=lambda v: [int(n) for n in v.split(".")], reverse=True)
    return {"jars": [{"version": v, "path": jars[v]} for v in order], "schematics": folders}


# --- copies for the game --------------------------------------------------------------------------
def digest(path: str) -> Optional[str]:
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def free_name(path: str) -> str:
    """`path`, or "name (2).ext" and so on when it is taken."""
    base, ext = os.path.splitext(path)
    n, out = 2, path
    while os.path.exists(out):
        out, n = f"{base} ({n}){ext}", n + 1
    return out


def deliver(source: str, folder: str, known=()) -> str:
    """Copy a schematic into the game's folder and return where. Only our own earlier copy is
    replaced: a file of the same name that the user made or changed is left alone, and the copy
    takes another name. known: digests of other contents that are ours."""
    data = _read()
    copies = data.setdefault("copies", {})
    name = os.path.join(folder, os.path.basename(source))
    last = copies.get(name, {})
    target = last.get("path", name)
    if os.path.exists(target) and digest(target) not in {last.get("sha"), digest(source), *known}:
        target = free_name(name)
    shutil.copy2(source, target)
    copies[name] = {"path": target, "sha": digest(target)}
    _write(data)
    return target


# --- command line ---------------------------------------------------------------------------------
def show() -> None:
    from .render.textures import default_pack
    print("remembered:")
    print(f"  textures:    {default_pack() or 'bundled free pack'}")
    print(f"  formats:     {', '.join(get('formats') or ['schem, litematic, nbt (all)'])}")
    print(f"  version:     {get('version') or 'latest'}")
    print(f"  game folder: {get('game_folder') or 'none (nothing is copied into the game)'}")
    found = find_game()
    print("found on this computer:")
    for j in found["jars"][:6]:
        print(f"  official textures {j['version']}: {j['path']}")
    for s in found["schematics"][:12]:
        print(f"  schematics folder: {s}")
    if not found["jars"] and not found["schematics"]:
        print("  no Minecraft installation in the usual places")
