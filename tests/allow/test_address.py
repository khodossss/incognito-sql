"""The address a permission is signed for, and what the human reads before saying yes."""

import os
import re
from pathlib import Path
from urllib.parse import quote

import pytest
from sqlalchemy.engine import make_url

from incognito_sql.allow.address import NoAddressError, address

SHOP = "postgresql+psycopg://reader:Zq7secret@db:5432/shop"


def test_a_new_password_keeps_the_address() -> None:
    assert address(SHOP).signed == address(SHOP.replace("Zq7secret", "other")).signed
    assert address(f"{SHOP}?password=a").signed == address(f"{SHOP}?password=b").signed


@pytest.mark.parametrize(
    "other",
    [
        SHOP.replace("@db", "@prod"),
        SHOP.replace("5432", "5433"),
        SHOP.replace("/shop", "/hr"),
        SHOP.replace("reader", "admin"),
        f"{SHOP}?host=prod",
        f"{SHOP}?dbname=hr",
        SHOP.replace("postgresql+psycopg", "mysql+pymysql"),
    ],
)
def test_another_server_database_or_login_is_another_address(other: str) -> None:
    assert address(SHOP).signed != address(other).signed


def test_the_human_sees_where_the_driver_really_goes() -> None:
    shown = "\n".join(address(f"{SHOP}?host=prod&dbname=hr&user=root&port=1&password=Zq7x").shown)
    assert "server:   prod (host), port 1" in shown
    assert "database: hr (dbname)" in shown
    assert "login:    root (user)" in shown
    assert "Zq7" not in shown


def test_a_further_parameter_is_shown_but_for_a_secret() -> None:
    shown = "\n".join(address(f"{SHOP}?sslpassword=Zq7key&sslmode=disable").shown)
    assert "also set: sslpassword (value not shown)" in shown
    assert "also set: sslmode=disable" in shown


@pytest.mark.parametrize(
    ("query", "server"),
    [
        ("?host=::1&port=57430", "::1 (host), port 57430"),
        ("?host=::1", "::1 (host), port 5432"),
        ("?host=a:7", "a:7 (host)"),
        ("?host=a:7&host=b:8", "a:7, b:8 (host)"),
        ("?host=a&host=b", "a, b (host), each on the driver's default port"),
    ],
)
def test_the_port_shown_is_the_driver_s(query: str, server: str) -> None:
    assert f"server:   {server}" in address(SHOP + query).shown


def test_a_refused_parameter_is_named_when_it_is_a_plain_name() -> None:
    with pytest.raises(NoAddressError, match="`conninfo`"):
        address(f"{SHOP}?conninfo=x")
    with pytest.raises(NoAddressError) as caught:
        address(f"{SHOP}?Zq7%40secret=x")
    assert "Zq7" not in str(caught.value)


def test_a_file_s_address_opens_the_place_it_was_resolved_to(tmp_path: Path) -> None:
    file = tmp_path / "100% a?b#c.db" if os.name != "nt" else tmp_path / "100% a#c.db"
    file.write_bytes(b"")
    opens = address(f"sqlite:///{quote(file.as_posix(), safe='/:')}").opens
    assert Path(make_url(opens).database or "") == file.resolve()


def test_what_a_terminal_would_act_on_is_escaped() -> None:
    shown = "\n".join(address("mysql+pymysql://u@h/a%1B[2Kb%E2%80%AEc").shown)
    assert "\x1b" not in shown
    assert "\u202e" not in shown
    assert "\\u001b" in shown


@pytest.mark.parametrize(
    "dsn",
    [
        "https://u:p@h:TOPSECRET/x",
        "oracle://u:TOPSECRET@h/x",
        "TOPSECRET",
        "postgresql+psycopg://?service=TOPSECRET",
        "postgresql+psycopg://h/x?passfile=TOPSECRET",
        "mysql+pymysql://h/x?read_default_file=TOPSECRET",
        "mssql+pyodbc:///?odbc_connect=TOPSECRET",
        "sqlite://",
        "sqlite:///:memory:",
        "sqlite:////shop/link/../TOPSECRET.db",
        "sqlite:///TOPSECRET.db",  # whose folder: the human's or the server's?
        "duckdb:///~/TOPSECRET.duckdb",  # DuckDB alone would read ~ as the home folder
        "sqlite://TOPSECRET//shop.db",
        # A second name for the server, the database or the login: the driver's pick is its own.
        "mssql+pymssql://r:p@real/hr?server=TOPSECRET",
        "mysql+pymysql://r:p@h/hr?db=TOPSECRET",
        "mysql+pymysql://r:p@h/hr?HOST=TOPSECRET",
        "mysql+pymysql://r:p@h/hr?port=1",
        "postgresql+psycopg://r:p@h/hr?database=TOPSECRET",
        "postgresql+pg8000://r:p@h/hr?host=TOPSECRET",
        # Parameters that open something else than the address shows.
        "postgresql+psycopg://r:p@h/hr?conninfo=hostaddr%3DTOPSECRET",
        "postgresql+psycopg2://r:p@h/hr?dsn=host%3DTOPSECRET",
        "postgresql+psycopg://r:p@h/hr?plugin=TOPSECRET",
        "mysql+pymysql://r:p@h/hr?init_command=USE%20TOPSECRET",
        "mssql+pymssql://r:p@h/hr?conn_properties=USE%20TOPSECRET",
        "duckdb:////shop/y.duckdb?user=/../TOPSECRET.duckdb",
        "duckdb:///C:/shop/y.duckdb?user=/../TOPSECRET.duckdb",
        "mssql+pyodbc://TOPSECRET",
        "postgresql+psycopg://r:p@h/hr?options=-csearch_path%3DTOPSECRET",
        # What follows `?` and is no `name=value` is dropped by the parser without a word.
        "duckdb:///\\\\?\\C:\\TOPSECRET.duckdb",
        "duckdb://///?/C:/TOPSECRET.duckdb",
        "duckdb:///C:/shop/y.duckdb?TOPSECRET",
        "sqlite:///C:/shop/y.db?TOPSECRET",
        "sqlite:////shop/y.db?TOPSECRET",
        # Drivers cut a text at a NUL; `//localhost/` is a local file to SQLite.
        "sqlite:////shop/TOPSECRET.db%00",
        "sqlite:///C:/shop/TOPSECRET.db%00.txt",
        "duckdb:///C:/shop/TOPSECRET.duckdb%00",
        "mysql+pymysql://r:p@h/TOPSECRET%00",
        "mysql+pymysql://r:p@h/hr?unix_socket=/TOPSECRET%00",
        "sqlite://///localhost/C:/TOPSECRET.db",
        # Windows's other spellings of a local path, whose links would not be followed.
        "sqlite:///////%3F/C:/TOPSECRET.db",
        "sqlite://///%3F/C:/TOPSECRET.db",
        "sqlite://///./C:/TOPSECRET.db",
    ],
)
def test_no_address_and_nothing_repeated(dsn: str) -> None:
    with pytest.raises(NoAddressError) as caught:
        address(dsn)
    assert "TOPSECRET" not in str(caught.value)
    assert caught.value.__cause__ is None


def test_a_file_is_named_by_its_whole_path(tmp_path: Path) -> None:
    path = (tmp_path / "shop.db").as_posix()
    line = address(f"sqlite:///{path}").shown[1]
    assert line.endswith("shop.db")
    assert address(f"duckdb:///{path}").signed != address(f"sqlite:///{path}").signed


@pytest.mark.parametrize(
    "dsn",
    [
        SHOP,
        f"{SHOP}?host=prod&dbname=hr&user=root&port=1",
        "mysql+pymysql://reader:p@db:3307/shop",
        "mssql+pymssql://reader:p@db:1434/shop",
    ],
)
def test_what_is_shown_is_what_the_driver_is_given(dsn: str) -> None:
    url = make_url(dsn)
    args, given = url.get_dialect()().create_connect_args(url)
    assert args == []
    assert given.keys() <= {"host", "port", "dbname", "database", "db", "user", "username"} | {
        *("password", "passwd", "client_flag", "charset")
    }
    shown = "\n".join(address(dsn).shown)
    if "port" not in given:  # pymssql: in `host`
        assert str(given["host"]).endswith(f":{url.port}")
        given["host"], given["port"] = str(given["host"]).split(":")
    for names in (("host",), ("port",), ("dbname", "database", "db"), ("user", "username")):
        [value] = {str(given[n]) for n in names if n in given}
        assert re.search(rf"(: +|port ){re.escape(value)}\b", shown), (names, value, shown)
