"""Build the installable skill zip: python tools/package_skill.py [--out dist/gablecraft-skill.zip]

The zip holds one top folder, gablecraft/, with SKILL.md, the licences, scripts/,
references/ and textures/: what claude.ai's skill upload and ~/.claude/skills expect.
Deterministic: same files give the same bytes."""
import argparse
import os
import zipfile

NAME = "gablecraft"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["SKILL.md", "LICENSE", "NOTICE", "README.md", "CHANGELOG.md"]
FOLDERS = ["scripts", "references", "examples", "textures"]
SKIP_DIRS = {"__pycache__", ".git"}
STAMP = (2026, 1, 1, 0, 0, 0)


def collect():
    out = [f for f in FILES if os.path.isfile(os.path.join(REPO, f))]
    for folder in FOLDERS:
        for root, dirs, files in os.walk(os.path.join(REPO, folder)):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for f in sorted(files):
                if not f.endswith(".pyc"):
                    out.append(os.path.relpath(os.path.join(root, f), REPO).replace(os.sep, "/"))
    return sorted(out)


def package(out_path):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel in collect():
            info = zipfile.ZipInfo(f"{NAME}/{rel}", STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            with open(os.path.join(REPO, rel), "rb") as f:
                z.writestr(info, f.read())
    return os.path.getsize(out_path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=os.path.join(REPO, "dist", f"{NAME}-skill.zip"))
    a = ap.parse_args()
    size = package(a.out)
    print(f"wrote {a.out} ({size / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
