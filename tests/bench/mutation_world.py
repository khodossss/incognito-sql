"""Two runs of invented mutants, a registry and a last release: what the rule is judged on."""

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from bench.mutation import conditions
from bench.mutation.__main__ import main
from bench.mutation.registry import Entry
from bench.mutation.source import fingerprints

CODE = "def f(a):\n    return a + 1\n\n\ndef g(a):\n    return a - 1\n"
KEY = "incognito_sql.core.sql.flows.x_f__mutmut_"  # a critical module
PLAIN = "incognito_sql.core.display.x_f__mutmut_"
LOOKS = "release\tmutant\tfingerprint\tfirst\tsecond\tby\treason\n"
HEAD = "mutant\tfingerprint\tchange\tcls\tproof\treason\tby\tconfirmed_by\n"
Run = dict[str, str]
Judge = Callable[..., int]


@pytest.fixture
def judge(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Judge:
    """Run the tool on two runs of 1,000 mutants in each of two modules, killed unless named."""
    source = tmp_path / "src"
    for module in ("core/sql/flows.py", "core/display.py"):
        (source / module).parent.mkdir(parents=True, exist_ok=True)
        (source / module).write_text(CODE, encoding="utf-8")
    everything = {f"{name}{i}": "killed" for name in (KEY, PLAIN) for i in range(1, 1001)}
    registry, baseline = tmp_path / "registry.tsv", tmp_path / "baseline.json"
    looks = tmp_path / "recheck.tsv"
    print_of = _fingerprint(source)
    monkeypatch.setattr(conditions, "problems", lambda *_: [])

    def write_runs(first: Run, second: Run | None) -> list[str]:
        folders = []
        for i, changed in enumerate((first, second)):
            if changed is None:
                continue
            folder = tmp_path / f"run-{i}"
            folder.mkdir(exist_ok=True)
            lines = (f"    {n}: {s}\n" for n, s in ({**everything, **changed}).items())
            (folder / "part-0.txt").write_text("".join(lines), encoding="utf-8")
            folders.append(str(folder))
        return folders

    def run(  # noqa: PLR0913
        first: Run,
        second: Run | None = None,
        *entries: Entry,
        before: Run | None = None,
        again: tuple[Run, ...] = (),
        second_look: str = "",  # the class it gives to all, instead of the entry's own
        looked: int | None = None,
    ) -> int:
        rows = [vars(replace(e, fingerprint=e.fingerprint or print_of)).values() for e in entries]
        registry.write_text(HEAD + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
        common = ["--registry", str(registry), "--source", str(source)]
        old = write_runs(before or {}, before or {})
        assert main([*common, "--write-baseline", str(baseline), "--release", "1", *old]) == 0
        for file in tmp_path.glob("run-*/part-*.txt"):
            file.unlink()
        answers = [
            ["2", e.mutant, e.fingerprint or print_of, e.cls, second_look or e.cls, "three", "x"]
            for e in entries[:looked]
        ]
        looks.write_text(LOOKS + "".join("\t".join(a) + "\n" for a in answers), "utf-8")
        rounds = []
        for i, found in enumerate(again):
            rounds.append(tmp_path / f"again-{i}")
            rounds[-1].mkdir()
            lines = (f"    {n}: {s}\n" for n, s in found.items())
            (rounds[-1] / "part-0.txt").write_text("".join(lines), "utf-8")
        more = ["--release", "2", "--recheck", str(looks)]
        more += ["--repeats", *map(str, rounds)] if rounds else []
        return main([*common, "--baseline", str(baseline), *write_runs(first, second), *more])

    return run


def _fingerprint(source: Path) -> str:
    return fingerprints(source)["core.sql.flows.x_f"]


def entry(mutant: str, cls: str = "E", by: str = "one", confirmed: str = "two") -> Entry:
    return Entry(mutant, "", "- a + b", cls, "reasoning", "changes nothing", by, confirmed)


def alive(name: str, *numbers: int) -> Run:
    return {f"{name}{i}": "survived" for i in numbers}
