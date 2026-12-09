"""Minecraft Java data versions.

Source: https://minecraft.wiki/w/Data_version (read 2026-12-09).
A newer game upgrades older data automatically; the reverse is not true,
so pick the oldest version your players use when sharing files.
"""
from typing import Dict, Optional

VERSIONS: Dict[str, int] = {
    "1.20.1": 3465,
    "1.20.4": 3700,
    "1.20.6": 3839,
    "1.21.1": 3955,
    "1.21.4": 4189,
    "1.21.5": 4325,
    "1.21.8": 4440,
    "1.21.10": 4556,
    "1.21.11": 4671,
    "26.1": 4786,
    "26.1.2": 4790,
    "26.2": 4903,
    "26.3": 5023,
    "26.4": 5136,
}
DEFAULT_VERSION = "26.4"


def data_version(version: Optional[str]) -> int:
    """DataVersion for a release name; None means DEFAULT_VERSION."""
    if version is None:
        version = DEFAULT_VERSION
    try:
        return VERSIONS[version]
    except KeyError:
        known = ", ".join(VERSIONS)
        raise ValueError(f"unknown Minecraft version {version!r} (known: {known})") from None
