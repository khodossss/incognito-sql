"""Numbers bound against a SQLite column find the rows its affinity stored."""

import sqlite3

import pytest

from incognito_sql.core.sql.bind_type import bind_domain

STORED = ["12345678901234567", "2.5", "100000000000000000000", "7"]
# Written as a script would: the column's affinity decides how each is stored.
INSERT = "INSERT INTO t VALUES (12345678901234567), (2.5), (100000000000000000000), (7)"


@pytest.mark.parametrize("column_type", ["NUMERIC", "DECIMAL(20, 2)", "REAL", "DOUBLE", "FLOAT"])
@pytest.mark.parametrize("raw", STORED)
def test_a_bound_number_finds_its_row(column_type: str, raw: str) -> None:
    con = sqlite3.connect(":memory:")
    con.execute(f"CREATE TABLE t (num {column_type})")
    con.execute(INSERT)
    value = bind_domain(column_type, "sqlite").check(raw)
    found = con.execute("SELECT count(*) FROM t WHERE num = ?", (value,)).fetchone()
    con.close()
    assert found == (1,), (column_type, raw, value)
