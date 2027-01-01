"""Check the built archives: the package and its papers, byte for byte, and nothing else.

``uv build`` and then ``python -m tests.support.packages dist`` from the repository's root.
"""

import subprocess
import sys
import tarfile
import zipfile
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = "src/incognito_sql/"
PAPERS = (".gitignore", "CHANGELOG.md", "LICENSE", "NOTICE", "README.md", "SECURITY.md")
LICENSES = ("LICENSE", "NOTICE")
MADE = ("METADATA", "RECORD", "WHEEL", "entry_points.txt")  # written by the build


def expected_wheel(tracked: Iterable[str], info: str) -> dict[str, str]:
    """Return the repository file behind each file of the wheel; an empty one is made."""
    files = {p.removeprefix("src/"): p for p in tracked if p.startswith(PACKAGE)}
    files |= {f"{info}/licenses/{name}": name for name in LICENSES}
    return files | {f"{info}/{name}": "" for name in MADE}


def expected_sdist(tracked: Iterable[str], top: str) -> dict[str, str]:
    """Return the repository file behind each file of the source archive."""
    names = [p for p in tracked if p.startswith(PACKAGE)] + [*PAPERS, "pyproject.toml"]
    return {f"{top}/{p}": p for p in names} | {f"{top}/PKG-INFO": ""}


def differences(held: dict[str, bytes], expected: dict[str, str], root: Path) -> list[str]:
    """Return each file that is extra, missing, or not the one in the repository."""
    found = [f"{name}: must not be there" for name in sorted(held.keys() - expected.keys())]
    found += [f"{name}: is missing" for name in sorted(expected.keys() - held.keys())]
    for name, source in sorted(expected.items()):
        if source and name in held and held[name] != (root / source).read_bytes():
            found.append(f"{name}: differs from {source}")
    return found


def read_wheel(path: Path) -> dict[str, bytes]:
    """Return the files of a wheel."""
    with zipfile.ZipFile(path) as wheel:
        return {name: wheel.read(name) for name in wheel.namelist() if not name.endswith("/")}


def read_sdist(path: Path) -> dict[str, bytes]:
    """Return the files of a source archive; a link counts as an empty file."""
    with tarfile.open(path) as tar:
        members = [m for m in tar.getmembers() if not m.isdir()]
        blobs = {m.name: tar.extractfile(m) if m.isfile() else None for m in members}
        return {name: blob.read() if blob else b"" for name, blob in blobs.items()}


def check(dist: Path, root: Path, tracked: list[str]) -> list[str]:
    """Check the one wheel and the one source archive in ``dist``."""
    wheels, sdists = list(dist.glob("*.whl")), list(dist.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        return [f"{dist}: expected one wheel and one source archive"]
    info = "-".join(wheels[0].name.split("-")[:2]) + ".dist-info"
    top = sdists[0].name.removesuffix(".tar.gz")
    return [
        *differences(read_wheel(wheels[0]), expected_wheel(tracked, info), root),
        *differences(read_sdist(sdists[0]), expected_sdist(tracked, top), root),
    ]


def main(argv: list[str]) -> int:
    """Check the archives in the folder ``argv[0]`` against the repository's files."""
    if len(argv) != 1:
        sys.stderr.write("usage: python -m tests.support.packages <folder of the archives>\n")
        return 2
    listing = subprocess.run(  # noqa: S603 -- fixed git arguments
        ["git", "-C", str(ROOT), "ls-files", "-z"],  # noqa: S607 -- git from the PATH
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    found = check(Path(argv[0]), ROOT, [p for p in listing.split("\0") if p])
    sys.stderr.write("".join(f"packages: {line}\n" for line in found))
    if not found:
        sys.stdout.write("packages: the package and its papers, nothing else\n")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
