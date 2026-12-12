"""Puts <repo>/scripts on sys.path so tests can `import mcbuild`."""
import os
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "scripts")
os.environ["BLOCKWRIGHT_DIR"] = tempfile.mkdtemp(prefix="blockwright-tests-")   # nor the settings
os.environ["BLOCKWRIGHT_GAME"] = "none"             # nor the game installed on it
os.environ["BLOCKWRIGHT_PACK"] = "bundled"          # never the textures chosen on this computer
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
