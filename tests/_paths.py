"""Puts <repo>/scripts on sys.path so tests can `import mcbuild`."""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "scripts")
os.environ["BLOCKWRIGHT_PACK"] = "bundled"          # never the textures chosen on this computer
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
