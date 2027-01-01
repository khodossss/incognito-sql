"""A fingerprint stays while the code does, whatever is written about it."""

from pathlib import Path

import pytest

from bench.mutation.source import fingerprints, function_of, module_of

ROOT = Path(__file__).resolve().parents[2]
CODE = '''class A:
    def f(self, a):
        """Say."""
        return f"{a} x" + 'y'  # why


def f(a):
    if a:
        return 1
    return 2
'''


def _of(tmp_path: Path, code: str) -> dict[str, str]:
    (tmp_path / "m.py").write_text(code, encoding="utf-8")
    return fingerprints(tmp_path)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("  # why", ""),
        ('"""Say."""', '"""Say\n\n        more.\n        """'),
        ("\n\n\ndef", "\n# c\n\ndef"),
    ],
)
def test_words_about_the_code_do_not_count(tmp_path: Path, old: str, new: str) -> None:
    assert _of(tmp_path, CODE.replace(old, new)) == _of(tmp_path, CODE)


@pytest.mark.parametrize(
    ("old", "new", "changed"),
    [("'y'", "'z'", "m.xǁAǁf"), ("return 2", "return 3", "m.x_f"), ("if a", "if not a", "m.x_f")],
)
def test_a_change_of_the_code_counts_in_its_function_alone(
    tmp_path: Path, old: str, new: str, changed: str
) -> None:
    before, after = _of(tmp_path, CODE), _of(tmp_path, CODE.replace(old, new))
    assert {name for name in before if before[name] != after[name]} == {changed}


def test_the_parts_of_a_mutants_name() -> None:
    mutant = "incognito_sql.core.sql.lineage.xǁLineageǁ_by_name__mutmut_4"
    assert module_of(function_of(mutant)) == "core.sql.lineage"
    assert function_of(mutant).removeprefix("incognito_sql.") in fingerprints(
        ROOT / "src/incognito_sql"
    )
