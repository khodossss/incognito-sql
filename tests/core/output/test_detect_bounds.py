"""What stays unexamined is hidden, and what is long is not yet a secret."""

import random
from datetime import datetime

import pytest

from incognito_sql.core.config import Declaration, Operation
from incognito_sql.core.config.protection import CustomProfile
from incognito_sql.core.output.detect import personal_kind
from incognito_sql.core.output.shape import shape
from incognito_sql.core.tokens.store import TokenStore

from .conftest import OPEN, out_rows, rows

NOT_AN_IBAN = "ZZ00AAAAAAAAAAA"  # its check digits are wrong


def test_more_iban_candidates_than_are_examined_are_hidden() -> None:
    assert personal_kind(", ".join([NOT_AN_IBAN] * 50)) is None
    assert personal_kind(", ".join([NOT_AN_IBAN] * 51)) == "iban"


@pytest.mark.parametrize("text", ["zq1" * 17, "Zone-7_" * 7, "xyzxyzxyz0" * 5])
def test_a_long_repeating_text_is_no_secret(text: str) -> None:
    assert personal_kind(text) is None


def test_a_long_mixed_text_is_a_secret() -> None:
    assert personal_kind("q7RmZ0xVb3KdLw9TnYc5HsGf2JpUe8AaXi4oWl1M") == "secret"


@pytest.mark.parametrize(("preset", "printed"), [("strict", 1), ("balanced", 1.0)])
def test_a_custom_profile_prints_numbers_as_its_preset(
    store: TokenStore, decl: Declaration, now: datetime, preset: str, printed: object
) -> None:
    profiles = {"own": CustomProfile(extends=preset, deny=[Operation.LENGTH])}
    own = decl.model_copy(update={"protection": "own", "protections": profiles})
    out = shape(rows([(1.0,)]), [OPEN], store, own, now, random.Random(7))  # noqa: S311
    [[cell]] = out_rows(out)
    assert type(cell) is type(printed)
