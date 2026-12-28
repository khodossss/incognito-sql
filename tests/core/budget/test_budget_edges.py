"""What one probe costs, and what a full budget still lets through."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from incognito_sql.core.budget import LiteralBudget
from incognito_sql.core.config import Limits
from incognito_sql.core.errors import Reason, Rejection
from incognito_sql.core.tokens.crypto import Cipher

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def _open(path: Path, probes: int) -> LiteralBudget:
    limits = Limits(literal_budget=20, probe_budget=probes)
    return LiteralBudget(path / "b.db", Cipher(bytes(range(32))), limits)


def test_a_single_probe_is_counted(tmp_path: Path) -> None:
    budget = _open(tmp_path, 2)
    for _ in range(2):
        assert budget.spend("c1", [], NOW, probes=1).probes == 1
    with pytest.raises(Rejection) as raised:
        budget.spend("c1", [], NOW, probes=1)
    assert raised.value.reason is Reason.PROBE_BUDGET
    budget.close()


def test_a_query_without_probes_passes_a_lowered_probe_budget(tmp_path: Path) -> None:
    before = _open(tmp_path, 5)
    before.spend("c1", [], NOW, probes=5)
    before.close()
    lowered = _open(tmp_path, 3)  # the operator lowered it: five are already spent
    assert lowered.spend("c1", ["Zqname"], NOW).literals == 1
    with pytest.raises(Rejection):
        lowered.spend("c1", [], NOW, probes=1)
    lowered.close()
