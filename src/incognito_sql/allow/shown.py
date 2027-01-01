"""An address in the lines the human reads before saying yes."""

import re
from collections.abc import Mapping

from sqlalchemy.engine import URL

_SERVER = ("host", "hostaddr", "unix_socket")
_SECRET = frozenset({"sslpassword", "ssl_key_password"})
_PORTED = re.compile(r"[a-zA-Z0-9.-]*:\d*")  # SQLAlchemy reads `host:port` so, and in no other form


def server_lines(dialect: str, url: URL, query: Mapping[str, str]) -> tuple[str, ...]:
    """Return the lines for a server database: where the driver goes, as whom, with what."""

    def effective(names: tuple[str, ...], own: object) -> str:
        given = [f"{query[n]} ({n})" for n in names if n in query]
        return plain(", ".join(given) or str(own or "(the driver's default)"))

    hosts = [h.strip() for h in query.get("host", "").split(",")]
    port = f", port {plain(str(query.get('port') or url.port))}"
    if "port" not in query and (len(hosts) > 1 or _PORTED.fullmatch(hosts[0])):
        # SQLAlchemy takes each port from its host then, and none from the URL.
        port = "" if all(map(_PORTED.fullmatch, hosts)) else ", each on the driver's default port"
        if port and any(map(_PORTED.fullmatch, hosts)):
            port = " or the driver's default port"
    elif not (query.get("port") or url.port):
        port = ""
    return (
        f"system:   {dialect}",
        f"server:   {effective(_SERVER, url.host)}{port}",
        f"database: {effective(('dbname',), url.database)}",
        f"login:    {effective(('user',), url.username)}",
        *others({k: v for k, v in query.items() if k not in {*_SERVER, "port", "dbname", "user"}}),
    )


def others(query: Mapping[str, str]) -> tuple[str, ...]:
    """Return a line for each further parameter; a value is shown only where it is no secret."""
    return tuple(
        f"also set: {plain(k)}{' (value not shown)' if k in _SECRET else f'={plain(v)}'}"
        for k, v in sorted(query.items())
    )


def plain(text: str) -> str:
    """Escape what a terminal would act on or show as something else."""
    return "".join(c if c.isprintable() else f"\\u{ord(c):04x}" for c in text)
