"""What several runs say of one mutant: only a test that failed kills it.

A timeout or a crash is no failed test: the computer was busy, or the runner fell. Such a
mutant, and one that a run killed and another left alive, is run again (`bench.mutation.again`).
"""

from collections.abc import Iterable, Mapping, Sequence

from bench.mutants import UNDECIDED
from bench.mutation.registry import ENDLESS, Entry, confirmed

KILLED = frozenset({"killed", "caught by type check"})
ALIVE = frozenset({"survived", "no tests"})
ROUNDS = 3  # how often a doubtful mutant is run again
Run = Mapping[str, str]


def seen(mutant: str, runs: Iterable[Run]) -> list[str]:
    """Return the statuses of the runs that decided about the mutant."""
    found = (run.get(mutant) for run in runs)
    return [status for status in found if status is not None and status not in UNDECIDED]


def unclear(runs: Sequence[Run]) -> frozenset[str]:
    """Return the mutants some run did not judge by a test: a timeout, a crash."""
    known = KILLED | ALIVE | UNDECIDED
    return frozenset(n for run in runs for n, status in run.items() if status not in known)


def unstable(runs: Sequence[Run]) -> frozenset[str]:
    """Return the mutants one run killed and another left alive."""
    dead = {n for run in runs for n, status in run.items() if status in KILLED}
    return frozenset(n for run in runs for n, s in run.items() if s in ALIVE and n in dead)


def alive(
    runs: Sequence[Run], repeats: Sequence[Run], entries: Mapping[str, Entry]
) -> frozenset[str]:
    """Return the mutants that count as alive.

    One that lived once is alive, however often it was killed: a run may kill one by mistake,
    not revive it. One that no test ever killed is alive too, unless it only ever ran out
    of time and the registry, with a second reviewer, explains on which test it hangs.
    """
    every = [*runs, *repeats]
    lived = {n for run in every for n, status in run.items() if status in ALIVE}
    killed = {n for run in every for n, status in run.items() if status in KILLED}
    endless = {
        n
        for n, entry in entries.items()
        if entry.cls == ENDLESS and confirmed(entry) and set(seen(n, every)) == {"timeout"}
    }
    return frozenset(n for run in runs for n in run if n in lived or n not in killed | endless)
