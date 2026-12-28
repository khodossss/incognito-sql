"""Which published release a client's entry may fetch: none for a development install."""

import json
from importlib.metadata import PackageNotFoundError, distribution
from shutil import which


def release() -> str | None:
    """Return the installed version if it is a published release, else None.

    An editable install (a checkout), the checkout's 0.0.0, a development or local
    version is no release: uvx would fetch something else under that name, or nothing.
    """
    try:
        dist = distribution("incognito-sql")
    except PackageNotFoundError:
        return None
    try:
        direct = json.loads(dist.read_text("direct_url.json") or "{}")
    except ValueError:
        return None
    info = direct.get("dir_info") if isinstance(direct, dict) else None
    version = dist.version
    if (isinstance(info, dict) and info.get("editable")) or version == "0.0.0":
        return None
    return None if "dev" in version or "+" in version else version


def program() -> list[str]:
    """Return how to run this program again: a `uvx` run leaves no script on the PATH."""
    version = release()
    return ["uvx", f"incognito-sql=={version}"] if version and which("uvx") else ["incognito-sql"]
