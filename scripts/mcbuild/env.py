"""Variables and folders of Gablecraft. The project was called Blockwright until 0.7: its variables
and its folder still work."""
import os
from typing import Optional

NAMES = ("GABLECRAFT_", "BLOCKWRIGHT_")


def variable(name: str) -> Optional[str]:
    """GABLECRAFT_<name>, or the same with the former name."""
    return next((os.environ[p + name] for p in NAMES if os.environ.get(p + name)), None)


def home() -> str:
    """The folder of every build: GABLECRAFT_DIR, else ~/Gablecraft, or the ~/Blockwright of somebody
    who used the skill before it changed its name."""
    chosen = variable("DIR")
    if chosen:
        return chosen
    here, before = (os.path.join(os.path.expanduser("~"), n) for n in ("Gablecraft", "Blockwright"))
    return before if os.path.isdir(before) and not os.path.isdir(here) else here
