"""Edit a schematic together: a 3D page in the browser for the user, this toolkit for Claude.

    python scripts/mcbuild live open build.litematic      # prints the address of the page
    python scripts/mcbuild live status                    # what the user selected and changed

    from mcbuild import live
    s = live.connect()
    s.build.fill(...)            # the build as it is now, with the user's changes
    s.push("a steeper roof")     # appears in the page at once
"""
from .client import Live, connect, open_file  # noqa: F401
