"""Puts <repo>/scripts on sys.path so tests can `import mcbuild`."""
import os
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(REPO, "scripts")
os.environ["GABLECRAFT_DIR"] = tempfile.mkdtemp(prefix="gablecraft-tests-")   # nor the settings
os.environ["GABLECRAFT_GAME"] = "none"             # nor the game installed on it
os.environ["GABLECRAFT_PACK"] = "bundled"          # never the textures chosen on this computer
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
