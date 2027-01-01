"""Doubt in the release rule: timeouts, unstable mutants, the second look, runs of other code."""

import json
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest
from mutation_world import KEY, PLAIN, Judge, alive, entry, judge

from bench.mutation import conditions, recheck
from bench.mutation.again import main as again
from bench.mutation.recheck import Look, draw, problems, too_mild

__all__ = ["judge"]  # the fixture
ONE = f"{KEY}1"
SAID = pytest.CaptureFixture[str]


def _stops(capsys: SAID) -> list[str]:
    lines = capsys.readouterr().out.splitlines()
    return [line[5:].split(".")[0] for line in lines if line.startswith("STOP")]


def _times(status: str, rounds: int = 3) -> tuple[dict[str, str], ...]:
    return ({ONE: status},) * rounds


@pytest.mark.parametrize("status", ["timeout", "segfault", "suspicious"])
def test_a_timeout_or_a_crash_kills_nothing(judge: Judge, capsys: SAID, status: str) -> None:
    assert judge({ONE: status}, {ONE: status}) == 1
    assert _stops(capsys) == ["1", "4", "7"]
    assert judge({ONE: status}, {ONE: status}, again=_times(status)) == 1
    assert _stops(capsys) == ["1", "4"]


def test_a_timeout_a_test_confirms_is_a_kill(judge: Judge, capsys: SAID) -> None:
    assert judge({ONE: "timeout"}, {}, again=_times("killed", 2)) == 1
    assert _stops(capsys) == ["7"]


def test_a_timeout_repeated_and_killed_passes(judge: Judge) -> None:
    assert judge({ONE: "timeout"}, {}, again=_times("killed")) == 0


def test_code_that_never_ends_passes_with_an_entry(judge: Judge, capsys: SAID) -> None:
    late = {ONE: "timeout"}
    assert judge(late, late, entry(ONE, "T"), again=_times("timeout")) == 0
    assert "0 alive in 2 runs" in capsys.readouterr().out


@pytest.mark.parametrize("name", [KEY, PLAIN])
@pytest.mark.parametrize("found", ["survived", "segfault"])
def test_an_entry_that_it_never_ends_explains_nothing_else(
    judge: Judge, capsys: SAID, name: str, found: str
) -> None:
    other = {f"{name}1": found}
    known = entry(f"{name}1", "T")
    rounds = ({f"{name}1": "timeout"},) * 3
    assert judge(other, other, known, before=alive(name, 1), again=rounds) == 1
    assert "1" in _stops(capsys)


def test_code_that_never_ends_needs_a_second_reviewer(judge: Judge, capsys: SAID) -> None:
    late = {ONE: "timeout"}
    assert judge(late, late, entry(ONE, "T", confirmed=""), again=_times("timeout")) == 1
    assert "1" in _stops(capsys)


def test_one_life_in_a_round_is_a_life(judge: Judge, capsys: SAID) -> None:
    rounds = ({ONE: "timeout"}, {ONE: "survived"}, {ONE: "killed"})
    assert judge({ONE: "timeout"}, {ONE: "killed"}, again=rounds) == 1
    assert _stops(capsys) == ["1", "4"]


def test_runs_that_disagree_are_repeated_and_told_apart(judge: Judge, capsys: SAID) -> None:
    known = entry(ONE, "M")
    assert judge(alive(KEY, 1), {}, known, before=alive(KEY, 1)) == 1
    out = capsys.readouterr().out
    assert "STOP 8. unstable results: 1, 1 not repeated" in out
    assert f"{ONE}: survived, killed; again: no" in out


def test_a_second_look_that_finds_a_gap_stops(judge: Judge, capsys: SAID) -> None:
    left = alive(KEY, 1, 2)
    entries = [entry(n, "M") for n in left]
    assert judge(left, left, *entries, before=left, second_look="P") == 1
    assert _stops(capsys) == ["9"]


def test_a_wrong_entry_opens_its_class(judge: Judge, capsys: SAID) -> None:
    left = {**alive(KEY, 1), **alive(PLAIN, 1)}
    # The plain module is outside the draw, but its entry is of the class that had the error.
    entries = [entry(n, "E") for n in sorted(left, reverse=True)]
    assert judge(left, left, *entries, before=left, second_look="M", looked=1) == 1
    assert "had a wrong entry, look at it again" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("first", "second", "mild"),
    [
        *[("E", second, True) for second in "PFUDML"],
        *[(first, gap, True) for first in "DML" for gap in "PFU"],
        *[("P", second, False) for second in "PFUDMLE"],
        ("F", "P", True),
        ("M", "D", False),
        ("D", "E", False),
        ("E", "E", False),
    ],
)
def test_an_entry_is_too_mild_only_against_a_stricter_answer(
    first: str,
    second: str,
    mild: bool,  # noqa: FBT001
) -> None:
    assert too_mild(first, second) is mild


@pytest.mark.parametrize(("first", "second"), [("T", "M"), ("D", "E"), ("M", "D")])
def test_any_wrong_class_opens_it(first: str, second: str) -> None:
    looked, other = f"{PLAIN}1", f"{PLAIN}2"
    entries = {n: replace(entry(n, first), fingerprint="0") for n in (looked, other)}
    looks = {looked: Look("2", looked, "0", first, second, "three", "x")}
    assert any(p.startswith(f"{other}: its class") for p in problems(entries, looks, "seed"))


@pytest.mark.parametrize(("by", "taken"), [("one", False), ("two", False), ("three", True)])
def test_only_a_third_pair_of_eyes_is_independent(by: str, taken: bool) -> None:  # noqa: FBT001
    entries = {ONE: replace(entry(ONE), fingerprint="0")}
    looks = {ONE: Look("2", ONE, "0", "E", "E", by, "x")}
    assert (problems(entries, looks, "seed") == []) is taken


def test_an_answer_is_asked_for_every_drawn_entry_and_every_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(recheck, "critical", lambda _: True)  # more modules than the count
    names = [f"incognito_sql.core.sql.m{i}.x_f__mutmut_{n}" for i in range(35) for n in (1, 2)]
    entries = {n: replace(entry(n), fingerprint="0") for n in names}
    drawn = [e.mutant for e in draw(entries, "seed")]
    assert len({n.split(".")[3] for n in drawn}) == len(drawn) == 35
    looks = {n: Look("2", n, "0", "E", "E", "three", "x") for n in drawn}
    assert problems(entries, looks, "seed") == []
    others = {n: replace(looks[drawn[0]], mutant=n) for n in names if n not in drawn}
    assert len(problems(entries, others, "seed")) == 35  # as many answers, picked by hand


def test_no_second_look_is_no_pass(judge: Judge, capsys: SAID) -> None:
    left = alive(KEY, 1)
    assert judge(left, left, entry(ONE), before=left, looked=0) == 1
    assert _stops(capsys) == ["9"]


def test_the_draw_gives_every_critical_module_one_and_can_be_repeated() -> None:
    names = [
        f"incognito_sql.core.sql.{m}.x_f__mutmut_{i}" for m in ("flows", "bind") for i in "123"
    ]
    entries = {n: replace(entry(n), fingerprint="0") for n in [*names, f"{PLAIN}1"]}
    drawn = [e.mutant for e in draw(entries, "seed", 2)]
    assert {n.split(".")[3] for n in drawn} == {"flows", "bind"}
    assert drawn == [e.mutant for e in draw(entries, "seed", 2)]
    assert len(draw(entries, "seed", 5)) == 5
    assert f"{PLAIN}1" not in [e.mutant for e in draw(entries, "seed", 30)]


def test_the_doubtful_are_named_for_another_round(tmp_path: Path, capsys: SAID) -> None:
    for name, text in (
        ("a", "x__mutmut_1: killed\ny__mutmut_1: timeout\nz__mutmut_1: killed\n"),
        ("b", "x__mutmut_1: survived\ny__mutmut_1: killed\nz__mutmut_1: killed\n"),
    ):
        (tmp_path / name).mkdir()
        (tmp_path / name / "part-0.txt").write_text(text, "utf-8")
    assert again([str(tmp_path / "a"), str(tmp_path / "b")]) == 0
    assert capsys.readouterr().out.split() == ["x__mutmut_1", "y__mutmut_1"]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """Return a repository of one commit with two finished runs of it beside."""
    root = tmp_path / "repo"
    for name in ("src/a.py", "docs/a.md", "README.md", "tests/a.md", "tools/mutation/registry.tsv"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("1\n", "utf-8")
    who = ("-c", "user.name=t", "-c", "user.email=t@example.com")
    for args in (("init", "-q"), ("add", "-A"), (*who, "commit", "-q", "-m", "1")):
        subprocess.run(["git", *args], cwd=root, check=True)  # noqa: S603, S607
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],  # noqa: S607
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    for name in ("run-1", "run-2"):
        _note(tmp_path / name, commit=head.stdout.strip())
    return root


def _note(folder: Path, **changed: object) -> None:
    folder.mkdir(exist_ok=True)
    line = {
        "started": folder.name,
        "commit": "c",
        "parts": ["p"],
        "children": 4,
        "code": 0,
        "killed_for_memory": 0,
    }
    (folder / "run.jsonl").write_text(json.dumps(line | changed) + "\n", "utf-8")


@pytest.mark.parametrize(
    ("name", "kept"),
    [
        ("README.md", True),
        ("docs/a.md", True),
        ("tools/mutation/registry.tsv", True),
        ("src/a.py", False),
        ("tests/a.md", False),
    ],
)
def test_only_texts_may_change_after_the_runs(repo: Path, name: str, kept: bool) -> None:  # noqa: FBT001
    runs = [repo.parent / "run-1", repo.parent / "run-2"]
    assert conditions.problems(runs, [], repo) == []
    (repo / name).write_text("2\n", "utf-8")
    assert conditions.problems(runs, [], repo) == (
        [] if kept else [f"changed since the runs: {name}"]
    )


def test_runs_made_otherwise_or_cut_are_no_pair(tmp_path: Path) -> None:
    runs = [tmp_path / "run-1", tmp_path / "run-2"]
    _note(runs[0])
    assert "not recorded" in conditions.problems(runs)[0]
    _note(runs[1], children=2)
    assert conditions.problems(runs) == ["the runs differ in children"]
    _note(runs[1], killed_for_memory=1)
    assert conditions.problems(runs) == ["run-2: did not end well"]
    _note(runs[1])
    assert conditions.problems(runs, [], tmp_path) == [
        "changed since the runs: commit c is not here"
    ]


def test_a_new_file_beside_the_commit_is_other_code(repo: Path) -> None:
    (repo / "src" / "new.py").write_text("1\n", "utf-8")
    (repo / "docs" / "new.md").write_text("1\n", "utf-8")
    runs = [repo.parent / "run-1", repo.parent / "run-2"]
    assert conditions.problems(runs, [], repo) == ["changed since the runs: src/new.py"]


def test_one_round_given_three_times_is_no_three_rounds(repo: Path) -> None:
    runs = [repo.parent / "run-1", repo.parent / "run-2"]
    _note(repo.parent / "again", commit=conditions.commit_of(runs[0]), parts=["one"])
    assert conditions.problems(runs, [repo.parent / "again"], repo) == []
    assert conditions.problems(runs, [repo.parent / "again"] * 3, repo) == [
        "one run is given twice"
    ]
