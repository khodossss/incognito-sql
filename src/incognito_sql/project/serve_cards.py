"""The cards beside one open gateway of the project: served when they can be, or why not.

A port held by another program, or cards that cannot open, leave the gateway answering;
each later call may try again. Why there are no cards is one safe line.
"""

from dataclasses import dataclass
from pathlib import Path

from incognito_sql.core.config import Declaration
from incognito_sql.serving import StartError, opened
from incognito_sql.web.run import LocalWeb, WebParts, bind_local
from incognito_sql.wiring import open_cards


@dataclass
class ServedCards:
    """The cards of one open setup: their parts and server once served."""

    config: Path
    decl: Declaration
    dsn: str
    key: bytes
    parts: WebParts | None = None
    web: LocalWeb | None = None
    problem: str | None = None

    @classmethod
    def started(cls, config: Path, decl: Declaration, dsn: str, key: bytes) -> "ServedCards":
        """Return the cards of a setup just opened, served if they can be."""
        cards = cls(config, decl, dsn, key)
        cards.serve()
        return cards

    def port(self) -> int | str:
        """Return the port the cards are served on, or why none are served."""
        return self.decl.web_port if self.parts is not None else self.unserved()

    def serve(self) -> None:
        """Serve the cards if they are on, not served yet and their port is free."""
        if self.parts is not None or not self.decl.web_enabled:
            return
        sock = bind_local(self.decl.web_port)
        if sock is None:
            return
        config, decl, dsn, key = self.config, self.decl, self.dsn, self.key
        try:
            parts = opened(lambda: open_cards(config, decl, dsn, key), sock)  # closes sock
        except StartError as exc:
            self.problem = f"the cards cannot open: {exc}"
            return
        self.problem = None
        self.parts, self.web = parts, LocalWeb(parts, sock)
        self.web.start()

    def unserved(self) -> str:
        """Say why no cards are served: one safe line."""
        if not self.decl.web_enabled:
            return "the cards are off: web_enabled is false in the declaration"
        held = (
            f"port {self.decl.web_port} is held by another program: the cards are not served here"
        )
        return self.problem or held

    def stop(self) -> None:
        """Stop the cards' server, if it runs."""
        if self.web is not None:
            self.web.stop()
