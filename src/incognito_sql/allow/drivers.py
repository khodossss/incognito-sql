"""The drivers an address may name, and the parameters each may be given in it."""

_LIBPQ = frozenset(
    {"host", "hostaddr", "port", "dbname", "user", "password", "application_name"}
    | {"sslmode", "sslrootcert", "sslcert", "sslkey", "sslpassword", "sslcrl", "sslnegotiation"}
    | {"ssl_min_protocol_version", "channel_binding", "gssencmode", "require_auth"}
    | {"connect_timeout", "keepalives", "keepalives_idle", "keepalives_interval"}
    | {"keepalives_count", "tcp_user_timeout", "target_session_attrs", "client_encoding"}
    | {"ssl_max_protocol_version", "sslsni", "krbsrvname", "load_balance_hosts"}
)
_PYMYSQL = frozenset(
    {"unix_socket", "password", "passwd", "charset", "use_unicode", "program_name"}
    | {"ssl_ca", "ssl_cert", "ssl_key", "ssl_key_password", "ssl_capath", "ssl_cipher"}
    | {"ssl_check_hostname", "ssl_verify_cert", "ssl_verify_identity", "ssl_disabled"}
    | {"connect_timeout", "read_timeout", "write_timeout"}
)
# The drivers the package installs, and the parameters after `?` each may be given: those that
# cannot change where it goes unseen. Every other one is refused, not only the known bad ones:
# psycopg's `conninfo`, PyMySQL's `init_command`, DuckDB's `user` and SQLAlchemy's `plugin`
# each open something else than the address shows; libpq's `options` would show a setting that the
# server's own replaces. A name is taken in the driver's own case.
TAKEN = {
    "postgresql": _LIBPQ,  # SQLAlchemy's default driver: psycopg or psycopg2, by its version
    "postgresql+psycopg": _LIBPQ,
    "postgresql+psycopg2": _LIBPQ,
    "mysql+pymysql": _PYMYSQL,
    "mariadb+pymysql": _PYMYSQL,
    "mssql+pymssql": frozenset(
        {"password", "charset", "timeout", "login_timeout", "tds_version", "appname"}
        | {"encryption", "read_only"}
    ),
    "duckdb": frozenset({"threads", "memory_limit"}),
}
