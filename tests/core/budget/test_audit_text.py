"""The audit log keeps names in any alphabet readable, chained or not."""

from pathlib import Path

import pytest

from incognito_sql.core.audit import AuditLog
from incognito_sql.core.audit_chain import Anchor, Chain
from incognito_sql.core.tokens.crypto import Cipher


@pytest.mark.parametrize("chained", [False, True])
def test_a_name_is_written_as_it_is(tmp_path: Path, *, chained: bool) -> None:
    path = tmp_path / "audit.jsonl"
    anchor = Anchor(tmp_path / "t.db") if chained else None
    chain = Chain(Cipher(bytes(range(32))), anchor) if anchor else None
    log = AuditLog(path, chain)
    log.record(
        outcome="ok",
        reason=None,
        tables=["заказы"],
        row_count=1,
        ms=1,
        sql_tokenized="SELECT город FROM заказы",
    )
    log.close()
    written = path.read_text(encoding="utf-8")
    assert "заказы" in written
    assert "SELECT город FROM заказы" in written
    assert '"probes": 0' in written
