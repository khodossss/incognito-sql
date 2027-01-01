"""Fill a SQLite or DuckDB file, statement by statement."""

import contextlib
import sqlite3
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

import duckdb

Run = Callable[[str], list[tuple[object, ...]]]


@contextlib.contextmanager
def connected(dialect: str, path: Path) -> Iterator[Run]:
    """Yield a statement runner on the file; SQLite commits when the block ends."""
    if dialect == "sqlite":
        con = sqlite3.connect(path)
        try:
            yield lambda sql: con.execute(sql).fetchall()
            con.commit()
        finally:
            con.close()
        return
    with duckdb.connect(str(path)) as duck:
        yield lambda sql: duck.execute(sql).fetchall()


def fill_file(dialect: str, path: Path, statements: Iterable[str]) -> None:
    """Run ``statements`` in the SQLite or DuckDB file ``path`` (created if missing)."""
    with connected(dialect, path) as run:
        for statement in statements:
            run(statement)
