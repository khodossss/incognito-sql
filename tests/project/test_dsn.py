"""keep replaces a variable in the project's .env however the file spells its line."""

from pathlib import Path

import pytest

from incognito_sql.project import dsn


@pytest.mark.parametrize(
    "line", ["X_DSN = old", "  X_DSN=old", "X_DSN\t= 'old'", "\ufeffX_DSN=old"]
)
def test_keep_replaces_the_variable_in_any_spelling(tmp_path: Path, line: str) -> None:
    env = tmp_path / ".env"
    env.write_text(f"{line}\n# X_DSN=kept as a comment\nOTHER_DSN=one\n", encoding="utf-8")
    dsn.keep(env, "X_DSN", "new")
    assert (
        env.read_text(encoding="utf-8") == "# X_DSN=kept as a comment\nOTHER_DSN=one\nX_DSN=new\n"
    )
    assert dsn.find("X_DSN", env, {}, lambda _: None) == dsn.Found("new", dsn.PROJECT)
