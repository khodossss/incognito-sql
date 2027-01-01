"""Permissions the human gave: this project may open this database under this name.

They are kept in the human's own folder, outside every project, and signed with a key
derived from the value key: an agent that edits a project's files can neither write one,
change one, nor bring back one that was taken away. An agent with a shell under the
same OS user can; so can it read the database without this server.
"""

import contextlib
import hashlib
import hmac
import json
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from sqlalchemy.engine import make_url

from incognito_sql.allow.address import Address, NoAddressError, address, is_network_path
from incognito_sql.demo import holds_only_the_demo
from incognito_sql.project.place import FOLDER

_INFO = b"incognito-sql allowed database"
_VERSION = 1


def user_file() -> Path:
    """Return where the user's permissions are kept.

    Ask before any --env-file is read: a file in the project must not choose the folder.
    """
    return Path.home() / ".config" / "incognito-sql" / "allowed.json"


def service_file(config: Path) -> Path:
    """Return the service's own permissions, next to its config in the administrator's folder."""
    return config.parent / f"{config.stem}.allowed.json"


@dataclass(frozen=True)
class Grants:
    """The permissions in one file; a new one is readable by whoever reads ``beside``."""

    path: Path
    beside: Path | None = None

    def allows(self, key: bytes, config: Path, name: str, where: Address) -> bool:
        """Tell whether the human allowed ``config`` to open ``where`` under ``name``."""
        expected = _sign(key, config, name, where)
        return any(
            hmac.compare_digest(expected, str(entry.get("signature", "")).encode("utf-8"))
            for entry in self._entries()
        )

    def add(self, key: bytes, config: Path, name: str, where: Address) -> None:
        """Allow it, in place of whatever this config was allowed under this name."""
        entry: dict[str, object] = {
            "config": _config(config),
            "name": name,
            "signature": _sign(key, config, name, where).decode("ascii"),
        }
        self._write([*self._others(config, name), entry])

    def revoke(self, config: Path, name: str) -> bool:
        """Take away what this config was allowed under this name; False when there is none."""
        kept = self._others(config, name)
        if len(kept) == len(self._entries()):
            return False
        self._write(kept)
        return True

    def _others(self, config: Path, name: str) -> list[dict[str, object]]:
        mine = (_config(config), name)
        return [e for e in self._entries() if (e.get("config"), e.get("name")) != mine]

    def _entries(self) -> list[dict[str, object]]:
        """Return the entries; a file that is missing or damaged allows nothing."""
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        entries = data.get("allowed") if isinstance(data, dict) else None
        return [e for e in entries if isinstance(e, dict)] if isinstance(entries, list) else []

    def _write(self, entries: list[dict[str, object]]) -> None:
        """Replace the file whole, so a server reading it never sees half of one."""
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd, new = tempfile.mkstemp(dir=self.path.parent, prefix=".allowed-")  # mode 0600
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump({"version": _VERSION, "allowed": entries}, handle, indent=2)
            if self.beside is not None:
                _same_reader(self.beside, new)
            Path(new).replace(self.path)
        except BaseException:
            with contextlib.suppress(OSError):
                Path(new).unlink()
            raise


def _same_reader(config: Path, new: str) -> None:
    """Let the service read what the administrator wrote: its owner and read bits."""
    if sys.platform != "win32":  # there a file takes the folder's own rights
        seen = config.stat()
        Path(new).chmod(0o600 | (seen.st_mode & 0o044))
        if os.geteuid() == 0:
            os.chown(new, seen.st_uid, seen.st_gid)


def allowed(  # noqa: PLR0913, PLR0917 -- what a permission binds together
    grants: Grants, key: bytes, config: Path, name: str, dialect: str, dsn: str
) -> str | None:
    """Return the DSN that ``config`` may open for ``dsn``: allowed, or the invented shop's.

    It names the file that was checked, whatever the text of ``dsn``; None: it may open none.

    The DSN must be of the declared dialect: the engine reads one DSN differently under
    another. Nothing is opened before a permission is found, save a local SQLite file to
    compare it with the demo.
    """
    try:
        where = address(dsn)
    except NoAddressError:
        return None
    if where.dialect != dialect:
        return None
    if grants.allows(key, config, name, where):
        return where.opens
    path = make_url(where.opens).database if dialect == "sqlite" else None
    if path is None or is_network_path(path):
        return None
    return where.opens if holds_only_the_demo(Path(path)) else None


def _config(config: Path) -> str:
    """Return the config's place: links are followed up to the project, not inside it.

    A repository can carry a link: one named `.incognito-sql` must not make this project
    pass for another one that has a permission.
    """
    folder = config.absolute().parent
    inside = [folder.name, config.name] if folder.name == FOLDER else [config.name]
    top = folder.parent if folder.name == FOLDER else folder
    return os.path.normcase(os.path.join(os.path.realpath(top), *inside))  # noqa: PTH118


def _sign(key: bytes, config: Path, name: str, where: Address) -> bytes:
    mac_key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=_INFO).derive(key)
    text = json.dumps([_VERSION, _config(config), name, where.signed])
    return hmac.new(mac_key, text.encode("utf-8"), hashlib.sha256).hexdigest().encode("ascii")
