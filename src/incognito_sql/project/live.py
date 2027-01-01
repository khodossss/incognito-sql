"""The project's gateway and cards, opened on first use and again when the setup changes.

The client starts the server once per session, often before anything is set up. Each
call looks at the declaration and the DSN as they are now: a declaration written or
edited, or a DSN set, during the session is taken without a restart. What cannot open
is said in one safe line (never the DSN, never a driver's text).
"""

import hashlib
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from incognito_sql.allow.grants import Grants, allowed
from incognito_sql.connect.clients import valid_variable
from incognito_sql.core.config import Declaration, parse_declaration
from incognito_sql.core.config.report import protection_warnings
from incognito_sql.core.pipeline import Gateway
from incognito_sql.problems import quiet_problem
from incognito_sql.project.dsn import FILE, Found
from incognito_sql.project.place import Place
from incognito_sql.project.serve_cards import ServedCards
from incognito_sql.project.words import NOT_ALLOWED
from incognito_sql.serving import StartError, checked_gateway


class NotReady(Exception):  # noqa: N818 -- a state the agent is told, not a failure
    """The setup is not complete; the message names what is missing and is safe to show."""


@dataclass(frozen=True)
class Setup:
    """What the project holds now: the declaration, its DSN and the hash of its bytes.

    ``found`` is a DSN the human allowed this project to open. One that is not allowed is
    None, as one that is not set: the agent must not learn which of the two it is.
    """

    decl: Declaration | None
    problem: str | None
    found: Found | None
    digest: str = ""


@dataclass
class _Open:
    stamp: tuple[str, str]
    decl: Declaration
    gateway: Gateway
    cards: ServedCards


class Live:
    """The project's open parts, behind one lock."""

    def __init__(
        self,
        place: Place,
        find: Callable[[str, Path], Found | None],
        key: Callable[[], bytes],
        grants: Grants,
    ) -> None:
        """Hold the project's place, how to find a DSN and load the key, the permissions."""
        self._place, self._find, self._key, self._grants = place, find, key, grants
        self._lock = threading.Lock()
        self._open: _Open | None = None

    def setup(self) -> Setup:
        """Read the declaration and find its DSN, opening nothing."""
        config = self._place.config
        if not config.exists():
            return Setup(None, None, None)
        try:
            # One read: the stamp hashes the bytes parsed, so a later save differs (coarse mtime).
            raw = config.read_bytes()
            decl = parse_declaration(raw.decode("utf-8"))
        except Exception as exc:  # noqa: BLE001 -- file, YAML or schema: any is a bad config
            return Setup(None, f"the declaration cannot be read: {quiet_problem(exc)}", None)
        digest = hashlib.sha256(raw).hexdigest()
        if not valid_variable(decl.dsn_env):
            return Setup(decl, "the declaration's dsn_env must be a variable's NAME", None, digest)
        try:
            found = self.find(decl.dsn_env, decl.dialect)
        except (RuntimeError, ValueError) as exc:  # the key's fixed, safe lines
            return Setup(decl, str(exc), None, digest)
        return Setup(decl, None, found, digest)

    def find(self, name: str, dialect: str, dsn: str | None = None) -> Found | None:
        """Return the DSN named ``name`` (or ``dsn``, a file's) if the project may open it.

        The key comes first, so its failure does not tell a variable that is set from one
        that is not: RuntimeError or ValueError, as `load_key` raises them.
        """
        key = self._key()
        found = self._find(name, self._place.env_file) if dsn is None else Found(dsn, FILE)
        config = self._place.config
        if found is None:
            return None
        opens = allowed(self._grants, key, config, name, dialect, found.dsn)
        return None if opens is None else Found(opens, found.source)

    def gateway(self) -> Gateway:
        """Return the gateway for the setup as it is now, reopened if it changed."""
        with self._lock:
            return self._current().gateway

    def sign_in(self) -> tuple[int, str]:
        """Issue a sign-in code on the cards this process serves; return their port and it.

        Both come from one look under the lock, so a setup reopened by another call can
        neither leave the port unknown nor close the sessions between the two. NotReady
        if the cards are off, cannot open, or another process holds their port.
        """
        with self._lock:
            cards = self._current().cards
            if cards.parts is None:
                raise NotReady(cards.unserved())
            return cards.decl.web_port, cards.parts.sessions.issue_code()

    def served(self) -> tuple[Declaration, int | str]:
        """Return the open declaration and its cards' port, or why this process serves none.

        One look under the lock: the gateway opens (NotReady if it cannot), and the port
        and the declaration are of that same open setup.
        """
        with self._lock:
            now = self._current()
            return now.decl, now.cards.port()

    def close(self) -> None:
        """Close whatever is open."""
        with self._lock:
            self._close()

    def _current(self) -> _Open:
        setup = self.setup()
        if setup.decl is None:
            raise NotReady(setup.problem or "no declaration yet")
        if setup.problem is not None:
            raise NotReady(setup.problem)
        if setup.found is None:
            self._close()  # what was open under a permission taken back, its cards too
            raise NotReady(NOT_ALLOWED)
        stamp = (setup.digest, hashlib.sha256(setup.found.dsn.encode()).hexdigest())
        if self._open is not None and self._open.stamp == stamp:
            self._open.cards.serve()  # not served yet: their port may be free by now
            return self._open
        self._close()
        self._open = self._start(stamp, setup.decl, setup.found.dsn)
        return self._open

    def _start(self, stamp: tuple[str, str], decl: Declaration, dsn: str) -> _Open:
        config = self._place.config
        try:
            key = self._key()
            gateway = checked_gateway(config, decl, dsn, key)
        except (RuntimeError, ValueError, StartError) as exc:  # fixed, safe lines
            raise NotReady(str(exc)) from None
        for line in protection_warnings(decl):
            sys.stderr.write(f"incognito-sql: {line}\n")
        return _Open(stamp, decl, gateway, ServedCards.started(config, decl, dsn, key))

    def _close(self) -> None:
        if self._open is None:
            return
        self._open.cards.stop()
        self._open.gateway.close()
        self._open = None
