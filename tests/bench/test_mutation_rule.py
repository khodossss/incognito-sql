"""The release rule: each of its points stops a release on its own, and doubt is no pass."""

from dataclasses import replace

import pytest
from mutation_world import KEY, PLAIN, Judge, Run, alive, entry, judge

from bench.mutation.registry import Entry

__all__ = ["judge"]  # the fixture


def test_a_clean_pair_of_runs_passes(judge: Judge) -> None:
    assert judge({}, {}) == 0


def test_an_explained_equivalent_passes_and_one_run_may_miss_it(
    judge: Judge, capsys: pytest.CaptureFixture[str]
) -> None:
    left = alive(KEY, *range(1, 11))
    entries = [entry(n) for n in left]
    lived = ({f"{KEY}1": "survived"},) * 3
    assert judge(left, {**left, f"{KEY}1": "killed"}, *entries, before=left, again=lived) == 0
    assert "killed by mistake: 0.0%, 10.0%" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("point", "left", "entries"),
    [
        ("1.", alive(PLAIN, 1), []),
        ("1.", alive(PLAIN, 1), [replace(entry(f"{PLAIN}1"), fingerprint="0" * 16)]),
        ("2.", alive(PLAIN, 1), [entry(f"{PLAIN}1", "P")]),
        ("2.", alive(KEY, 1), [entry(f"{KEY}1", "U")]),
        ("3.", alive(KEY, 1), [entry(f"{KEY}1", "F")]),
        ("3.", alive(KEY, 1), [entry(f"{KEY}1", confirmed="")]),
        ("3.", alive(KEY, 1), [entry(f"{KEY}1", confirmed="one")]),
        ("5.", alive(PLAIN, *range(1, 32)), [entry(f"{PLAIN}{i}", "M") for i in range(1, 32)]),
    ],
)
def test_one_point_stops_the_release(
    judge: Judge, capsys: pytest.CaptureFixture[str], point: str, left: Run, entries: list[Entry]
) -> None:
    assert judge(left, left, *entries, before=left) == 1
    said = capsys.readouterr().out.splitlines()
    assert [line[5:7] for line in said if line.startswith("STOP")] == [point]


def test_a_critical_module_may_not_leave_more_than_before(
    judge: Judge, capsys: pytest.CaptureFixture[str]
) -> None:
    before, now = alive(KEY, 1), alive(KEY, 1, 2)
    entries = [entry(n, "M") for n in now]
    assert judge(now, now, *entries, before=now) == 0
    assert judge(now, now, *entries, before=before) == 1
    assert "2 of 1000 are not equivalent, 1 before" in capsys.readouterr().out


def test_a_mutant_that_was_killed_is_named_until_it_is_explained(
    judge: Judge, capsys: pytest.CaptureFixture[str]
) -> None:
    now = alive(PLAIN, 7)
    assert judge(now, now) == 1
    assert "STOP 4." in capsys.readouterr().out
    assert judge(now, now, entry(f"{PLAIN}7")) == 0
    assert "1 alive in unchanged code that 1 killed" in capsys.readouterr().out


def test_a_score_may_not_fall_by_more_than_half_a_point(
    judge: Judge, capsys: pytest.CaptureFixture[str]
) -> None:
    now = alive(PLAIN, *range(1, 12))  # 0.55 of all 2,000
    entries = [entry(n) for n in now]
    assert judge(now, now, *entries) == 1
    assert "full all: 99.45%, 100.00% before" in capsys.readouterr().out
    assert judge(now, now, *entries, before=alive(PLAIN, 1)) == 0


def test_a_run_that_kills_too_many_equivalents_stops_the_release(
    judge: Judge, capsys: pytest.CaptureFixture[str]
) -> None:
    left = alive(PLAIN, *range(1, 10))
    entries = [entry(n) for n in left]
    lived = ({f"{PLAIN}1": "survived"},) * 3
    assert judge(left, {**left, f"{PLAIN}1": "killed"}, *entries, before=left, again=lived) == 1
    assert "STOP 6." in capsys.readouterr().out


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ({}, None),  # one run
        ({}, {f"{KEY}1": "not checked"}),
        ({}, {f"{KEY}1001": "killed"}),  # other code
        ({"incognito_sql.gone.x_h__mutmut_1": "killed"},) * 2,  # not of this checkout
    ],
)
def test_doubt_is_no_verdict(judge: Judge, first: Run, second: Run | None) -> None:
    assert judge(first, second) == 2


def test_an_entry_without_a_reason_is_refused(judge: Judge) -> None:
    with pytest.raises(ValueError, match=r"registry\.tsv:2"):
        judge({}, {}, replace(entry(f"{KEY}1"), reason=" "))
