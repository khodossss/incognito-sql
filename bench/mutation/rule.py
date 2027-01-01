"""The ten points a release has to meet, and the numbers behind each."""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from bench.mutation.measure import critical, equivalent, others, scores, share
from bench.mutation.outcome import ALIVE, ROUNDS, alive, seen, unclear, unstable
from bench.mutation.registry import (
    ENDLESS,
    FUNCTIONAL,
    PROTECTION,
    UNPROVEN,
    Baseline,
    Entry,
    confirmed,
)
from bench.mutation.source import function_of, module_of

MIN_FULL, MIN_CLEAN, MAX_DROP = 94.0, 98.5, 0.5
MAX_OTHERS, MAX_FALSE_KILLS = 0.10, 0.10


@dataclass(frozen=True)
class Point:
    """One point of the rule: whether it is met, and what was found."""

    title: str
    met: bool
    told: str
    names: tuple[str, ...] = ()


def judge(
    runs: Sequence[Mapping[str, str]],
    entries: Mapping[str, Entry],
    functions: Mapping[str, str],
    baseline: Baseline,
    repeats: Sequence[Mapping[str, str]] = (),
) -> list[Point]:
    """Check two or more finished runs of one commit; ``entries`` are those in force."""
    mutants, survivors = frozenset(runs[0]), alive(runs, repeats, entries)
    # "It hangs" explains a timeout; one that is alive all the same did something else.
    known = {n: entries[n] for n in survivors if n in entries and entries[n].cls != ENDLESS}
    unexplained = tuple(sorted(survivors - known.keys()))
    gaps = tuple(
        sorted(
            n
            for n, e in known.items()
            if e.cls == PROTECTION or (e.cls == UNPROVEN and critical(n))
        )
    )
    score = scores(mutants, survivors, entries)
    return [
        Point("1. survivors without an explanation", not unexplained, "", unexplained),
        Point("2. gaps in the protection, or unproven in a critical module", not gaps, "", gaps),
        _critical_modules(mutants, survivors, known, baseline),
        _regressions(survivors, known, functions, baseline, score),
        _enough(score),
        _repeatable(runs, entries),
        _repeated("7. timeouts and crashes", unclear(runs), runs, repeats),
        _repeated("8. unstable results", unstable(runs), runs, repeats),
    ]


def _critical_modules(
    mutants: frozenset[str],
    survivors: frozenset[str],
    known: Mapping[str, Entry],
    baseline: Baseline,
) -> Point:
    size = Counter(module_of(function_of(n)) for n in mutants)
    left = others(known, survivors)
    wrong = [f"{n}: functional" for n, e in known.items() if critical(n) and e.cls == FUNCTIONAL]
    wrong += [
        f"{n}: no second reviewer" for n, e in known.items() if critical(n) and not confirmed(e)
    ]
    # A module the last release did not have yet is held to the share alone.
    before = {module_of(f): 0 for f in baseline.functions} | dict(baseline.others)
    wrong += [
        f"{m}: {n} of {size[m]} are not equivalent, {before.get(m, 'none')} before"
        for m, n in left.items()
        if n > MAX_OTHERS * size[m] or n > before.get(m, n)
    ]
    most = max((share(n, size[m]) for m, n in left.items()), default=0.0)
    told = f"at most {most:.1f}% of a module"
    return Point("3. critical modules", not wrong, told, tuple(sorted(wrong)))


def _regressions(
    survivors: frozenset[str],
    known: Mapping[str, Entry],
    functions: Mapping[str, str],
    baseline: Baseline,
    score: Mapping[str, float],
) -> Point:
    revived = {
        n
        for n in survivors - baseline.survivors
        if functions.get(f := function_of(n)) == baseline.functions.get(f, "")
    }
    wrong = sorted(revived - known.keys())
    wrong += [
        f"{label}: {score[label]:.2f}%, {before:.2f}% before"
        for label, before in baseline.scores.items()
        if label.startswith("full") and before - score[label] > MAX_DROP
    ]
    told = f"{len(revived)} alive in unchanged code that {baseline.release} killed"
    return Point("4. regressions", not wrong, told, tuple(wrong))


def _enough(score: Mapping[str, float]) -> Point:
    low = [k for k, v in score.items() if v < (MIN_FULL if k.startswith("full") else MIN_CLEAN)]
    told = ", ".join(f"{label} {value:.1f}%" for label, value in score.items())
    return Point("5. mutation score", not low, told, tuple(low))


def _repeatable(runs: Sequence[Mapping[str, str]], entries: Mapping[str, Entry]) -> Point:
    # An equivalent mutant cannot be killed: a run that says so is wrong about it.
    same = [n for n, e in entries.items() if equivalent(e) and n in runs[0]]
    shares = [share(sum(run[n] not in ALIVE for n in same), len(same)) for run in runs]
    told = "killed by mistake: " + ", ".join(f"{share:.1f}%" for share in shares)
    return Point("6. runs agree", max(shares) <= 100 * MAX_FALSE_KILLS, told)


def _repeated(
    title: str,
    doubtful: frozenset[str],
    runs: Sequence[Mapping[str, str]],
    repeats: Sequence[Mapping[str, str]],
) -> Point:
    # Not a count of kills: what each of them was, over all the runs, is said by name.
    short = tuple(sorted(n for n in doubtful if len(seen(n, repeats)) < ROUNDS))
    told = "".join(
        f"\n       {n}: {', '.join(seen(n, runs))}; again: {', '.join(seen(n, repeats)) or 'no'}"
        for n in sorted(doubtful)
    )
    return Point(title, not short, f"{len(doubtful)}, {len(short)} not repeated{told}", short)
