"""The last values a type holds bind exactly, whatever time zone the server runs in."""

import sys
import time
from collections.abc import Iterator

import pytest

from incognito_sql.core.sql.bind_forms import Stamps
from incognito_sql.core.sql.bind_type import DOUBLE


def test_the_smallest_and_the_largest_double_bind() -> None:
    for edge in (sys.float_info.max, sys.float_info.min):
        assert DOUBLE.check(repr(edge)) == edge
        assert DOUBLE.check(repr(-edge)) == -edge


@pytest.fixture
def far_east(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Run in UTC+14 where the system lets a process choose its zone (not on Windows)."""
    tzset = getattr(time, "tzset", lambda: None)
    monkeypatch.setenv("TZ", "UTC-14")
    tzset()
    yield
    monkeypatch.undo()
    tzset()


@pytest.mark.usefixtures("far_east")
def test_the_last_moment_is_measured_in_utc() -> None:
    last = "9999-12-31 23:30:00+00:00"
    assert Stamps(zone=True).check(last) == last
