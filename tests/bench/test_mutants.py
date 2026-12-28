"""A mutation run in parts: one verdict, and an unfinished part never passes for a clean one."""

from fnmatch import fnmatch
from json import loads
from pathlib import Path

import pytest
import yaml

from bench.mutants import main

ROOT = Path(__file__).resolve().parents[2]
A, B = "pkg.a.x_f__mutmut_1", "pkg.b.x_g__mutmut_1"


def _parts(tmp_path: Path, *parts: dict[str, str]) -> list[str]:
    files = []
    for i, part in enumerate(parts):
        file = tmp_path / f"{i}.txt"
        file.write_text("".join(f"    {n}: {s}\n" for n, s in part.items()), encoding="utf-8")
        files.append(str(file))
    return files


@pytest.mark.parametrize(
    ("first", "second", "code"),
    [
        ({A: "killed", B: "not checked"}, {A: "not checked", B: "killed"}, 0),
        ({A: "killed", B: "not checked"}, {A: "not checked", B: "survived"}, 1),
        ({A: "killed", B: "not checked"}, {A: "not checked", B: "not checked"}, 2),
        ({A: "killed", B: "not checked"}, {A: "killed"}, 2),
        ({A: "killed", B: "killed"}, {}, 2),
    ],
)
def test_the_verdict_over_two_parts(
    tmp_path: Path, first: dict[str, str], second: dict[str, str], code: int
) -> None:
    assert main(["--allowed", "0", *_parts(tmp_path, first, second)]) == code


def test_triaged_survivors_are_allowed(tmp_path: Path) -> None:
    assert main(["--allowed", "1", *_parts(tmp_path, {A: "survived", B: "killed"})]) == 0


def test_every_protective_module_is_in_exactly_one_part() -> None:
    import tomllib  # noqa: PLC0415 -- this test only

    settings = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    chosen = settings["tool"]["mutmut"]["only_mutate"]
    flow = yaml.safe_load((ROOT / ".github/workflows/mutation.yml").read_text(encoding="utf-8"))
    parts = loads(flow[True]["workflow_dispatch"]["inputs"]["parts"]["default"])
    files = [p.relative_to(ROOT).as_posix() for p in (ROOT / "src").rglob("*.py")]
    for file in (f for f in files if any(fnmatch(f, c) for c in chosen)):
        name = file.removeprefix("src/").removesuffix(".py").removesuffix("/__init__")
        mutant = f"{name.replace('/', '.')}.x_f__mutmut_1"
        if not file.endswith("__init__.py"):
            hits = [p for p in parts if any(fnmatch(mutant, one) for one in p.split())]
            assert len(hits) == 1, file
