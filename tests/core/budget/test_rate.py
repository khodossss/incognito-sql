"""The query rate: one sliding window for the whole installation, refused queries count."""

import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from incognito_sql.core.config import Limits
from incognito_sql.core.errors import Reason, Rejection
from incognito_sql.core.rate import QueryRate

NOW = datetime(2026, 11, 2, 12, 0, tzinfo=UTC)


def test_the_window_refuses_past_the_rate_and_frees_up(tmp_path: Path) -> None:
    limits = Limits(query_rate=3, query_window_s=60)
    first, second = QueryRate(tmp_path / "t.db", limits), QueryRate(tmp_path / "t.db", limits)
    try:
        first.hit(NOW)
        second.hit(NOW)  # another process of the installation: the same window
        first.hit(NOW + timedelta(seconds=30))
        with pytest.raises(Rejection) as refused:
            second.hit(NOW + timedelta(seconds=31))
        assert refused.value.reason is Reason.RATE_LIMIT
        second.hit(NOW + timedelta(seconds=61))  # the first two left the window
    finally:
        first.close()
        second.close()


def test_threads_share_one_rate(tmp_path: Path) -> None:
    rate = QueryRate(tmp_path / "t.db", Limits(query_rate=100, query_window_s=60))
    errors: list[Exception] = []
    refused: list[Rejection] = []

    def work() -> None:
        for _ in range(20):
            try:
                rate.hit(NOW)
            except Rejection as exc:
                refused.append(exc)
            except Exception as exc:  # noqa: BLE001
                errors.append(exc)

    threads = [threading.Thread(target=work) for _ in range(8)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    rate.close()
    assert not errors
    assert len(refused) == 60  # 160 hits, 100 admitted
