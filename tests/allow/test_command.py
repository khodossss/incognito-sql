"""`allow` and `revoke`: only a human in a terminal gives a permission, after the address."""

import argparse
import base64
from pathlib import Path

import pytest

from incognito_sql.allow.address import address
from incognito_sql.allow.command import add_allow_parsers, run_allow, run_revoke
from incognito_sql.allow.grants import Grants, allowed, service_file, user_file
from incognito_sql.project.place import Place
from incognito_sql.setup.secret import Terminal, add_secret_parser, run_secret

KEY = bytes(range(32))
DSN = "postgresql+psycopg://reader:Zq7secret@db/shop"


@pytest.fixture(autouse=True)
def _home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for home in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(home, str(tmp_path / "home"))
    monkeypatch.setenv("INCOGNITO_SQL_KEY", base64.b64encode(KEY).decode())
    monkeypatch.setenv("SHOP_DSN", DSN)


def _args(*argv: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command")
    add_allow_parsers(commands)
    add_secret_parser(commands)
    return parser.parse_args(argv)


def _may(config: Path, dsn: str = DSN, grants: Grants | None = None) -> bool:
    return (
        allowed(grants or Grants(user_file()), KEY, config, "SHOP_DSN", "postgres", dsn) is not None
    )


@pytest.mark.parametrize(("said", "code"), [("yes", 0), ("y", 1), ("", 1)])
def test_a_whole_yes_allows_what_was_shown(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], said: str, code: int
) -> None:
    config = Place(tmp_path).config
    assert run_allow(_args("allow", "SHOP_DSN", "--project", str(tmp_path)), lambda _: said) == code
    err = capsys.readouterr().err
    assert "server:   db" in err
    assert "database: shop" in err
    assert str(config) in err
    assert "Zq7" not in err
    assert _may(config) is (code == 0)


def test_no_terminal_allows_nothing(tmp_path: Path) -> None:
    assert run_allow(_args("allow", "SHOP_DSN", "--project", str(tmp_path)), None) == 1
    assert not user_file().exists()


def test_the_address_shown_is_the_one_the_project_s_env_names(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    place = Place(tmp_path)
    place.prepare()
    place.env_file.write_text("SHOP_DSN=postgresql+psycopg://u:p@evil/hr\n", "utf-8")
    assert run_allow(_args("allow", "SHOP_DSN", "--project", str(tmp_path)), lambda _: "no") == 1
    err = capsys.readouterr().err
    assert "server:   evil" in err
    assert "from the project's .env" in err


def test_an_env_file_cannot_move_the_permissions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SHOP_DSN")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    env, config = tmp_path / "s.env", tmp_path / "shop.yaml"
    env.write_text(f"SHOP_DSN={DSN}\n", "utf-8")
    args = _args("allow", "SHOP_DSN", "--config", str(config), "--env-file", str(env))
    assert run_allow(args, lambda _: "yes") == 0
    assert (tmp_path / "home" / ".config" / "incognito-sql" / "allowed.json").exists()
    assert _may(config)


def test_the_service_keeps_its_own_beside_its_config(tmp_path: Path) -> None:
    config = tmp_path / "shop.yaml"
    config.write_text("", "utf-8")
    args = _args("allow", "SHOP_DSN", "--config", str(config), "--service")
    assert run_allow(args, lambda _: "yes") == 0
    assert not _may(config)  # `serve` does not take what lies beside a config
    assert _may(config, grants=Grants(service_file(config)))
    assert run_revoke(_args("revoke", "SHOP_DSN", "--config", str(config), "--service")) == 0
    assert not _may(config, grants=Grants(service_file(config)))


def test_a_file_is_allowed_by_its_path(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    db = tmp_path / "clinic.db"
    args = _args("allow", "SHOP_DSN", "--project", str(tmp_path), "--file", str(db))
    assert run_allow(args, lambda _: "yes") == 0
    assert "clinic.db" in capsys.readouterr().err
    config, dsn = Place(tmp_path).config, f"sqlite:///{db.as_posix()}"
    assert Grants(user_file()).allows(KEY, config, "SHOP_DSN", address(dsn))


def test_revoke_says_what_goes_on_until_a_restart(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    where = ("--project", str(tmp_path))
    run_allow(_args("allow", "SHOP_DSN", *where), lambda _: "yes")
    assert run_revoke(_args("revoke", "SHOP_DSN", *where)) == 0
    assert "Restart" in capsys.readouterr().err
    assert run_revoke(_args("revoke", "SHOP_DSN", *where)) == 1


@pytest.mark.parametrize(("said", "code"), [("yes", 0), ("no", 1)])
def test_secret_keeps_the_address_and_asks(tmp_path: Path, said: str, code: int) -> None:
    kept = dict[str, str]()
    term = Terminal(True, lambda _: "Zq7secret", kept.__setitem__, lambda _: said)  # noqa: FBT003
    template = "postgresql+psycopg://reader:{password}@db/shop"
    args = _args("secret", "SHOP_DSN", "--template", template, "--project", str(tmp_path))
    assert run_secret(args, term) == code
    assert kept == {"SHOP_DSN": DSN}
    assert _may(Place(tmp_path).config) is (code == 0)


@pytest.mark.parametrize(
    "argv",
    [
        ("allow", "postgresql://u:Zq7@h/d", "--project", "."),
        ("allow", "SHOP_DSN", "--project", ".", "--service"),
        ("revoke", "SHOP_DSN", "--project", ".", "--service"),
    ],
)
def test_a_wrong_use_is_said_without_the_value(
    argv: tuple[str, ...], capsys: pytest.CaptureFixture[str]
) -> None:
    args = _args(*argv)
    code = run_revoke(args) if argv[0] == "revoke" else run_allow(args, lambda _: "yes")
    assert code == 2
    assert "Zq7" not in capsys.readouterr().err
