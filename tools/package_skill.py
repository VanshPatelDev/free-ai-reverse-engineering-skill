"""Build a portable skill folder ZIP and verify its paths and file contents."""
import argparse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills" / "rebuild-product"
DEST = ROOT / "downloads" / "rebuild-product.zip"
FILES = (
    "SKILL.md", "references/measure.md", "references/quality.md",
    "scripts/probe.py", "scripts/sweep.py", "scripts/compare.py",
    "scripts/report.html", "scripts/requirements.txt",
)


def package(check=False):
    entries = {f"{SOURCE.name}/{p}": (SOURCE/p).read_bytes() for p in FILES}
    if not check:
        DEST.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(DEST, "w") as z:
            for path, data in entries.items():
                info = zipfile.ZipInfo(path)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(DEST) as z:
        if z.namelist() != list(entries) or any(z.read(k) != v for k,v in entries.items()):
            raise SystemExit("Skill ZIP does not match source. Run python tools/package_skill.py")
    print(f"Verified {len(entries)} skill files in {DEST.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    package(parser.parse_args().check)
