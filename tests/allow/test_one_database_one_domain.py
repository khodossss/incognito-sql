"""A link the agent gave opens in a `web` started by hand, however its address is typed."""

from pathlib import Path

from incognito_sql.allow.address import address
from incognito_sql.core.tokens.crypto import Cipher
from incognito_sql.wiring import token_domain

from .test_grants import KEY, link

CIPHER = Cipher(KEY)


def test_the_typed_and_the_resolved_address_share_their_tokens(tmp_path: Path) -> None:
    (tmp_path / "real").mkdir()
    link(tmp_path / "data", tmp_path / "real")
    (tmp_path / "real" / "x.db").write_bytes(b"")
    typed = f"sqlite:///{(tmp_path / 'data' / 'x.db').as_posix()}"
    assert address(typed).opens != typed
    assert token_domain(CIPHER, typed) == token_domain(CIPHER, address(typed).opens)


def test_an_address_that_cannot_be_allowed_keeps_a_domain() -> None:
    assert token_domain(CIPHER, "sqlite:///x.db") != token_domain(CIPHER, "sqlite:///y.db")
