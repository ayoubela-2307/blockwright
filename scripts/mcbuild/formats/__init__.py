"""Save/load builds by file extension: .schem, .litematic, .nbt."""
import os
from typing import List

from ..build import Build
from .litematic import load_litematic, save_litematic
from .schem import load_schem, save_schem
from .structure import load_structure, save_structure

_SAVERS = {".schem": save_schem, ".litematic": save_litematic, ".nbt": save_structure}
_LOADERS = {".schem": load_schem, ".litematic": load_litematic, ".nbt": load_structure}


def _ext(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext not in _SAVERS:
        raise ValueError(f"unsupported file type {ext!r} (use .schem, .litematic or .nbt)")
    return ext


def save(build: Build, path: str, version=None, finalize: bool = True) -> None:
    _SAVERS[_ext(path)](build, path, version=version, finalize=finalize)


def load(path: str) -> Build:
    return _LOADERS[_ext(path)](path)


def save_all(build: Build, base_path: str, version=None) -> List[str]:
    """Write base_path.schem, .litematic and .nbt; return the three paths."""
    paths = [base_path + ext for ext in (".schem", ".litematic", ".nbt")]
    for p in paths:
        save(build, p, version=version)
    return paths
