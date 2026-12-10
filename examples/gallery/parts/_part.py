"""Shared header for part scripts: puts the toolkit on sys.path."""
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))


def run(make, slug):
    from mcbuild import finish
    return finish(make(), os.path.join(ROOT, "out", "gallery", "parts", slug))
