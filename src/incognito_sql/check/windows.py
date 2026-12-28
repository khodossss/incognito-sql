"""Asking Windows which rights this user has on a path: a handle, closed at once."""

import sys
from pathlib import Path

ACCESS_DENIED = 5
_BUSY = (32, 33)  # another process holds the file: the permissions are not told


def windows_error(path: Path, right: int) -> int:
    """Ask Windows for a handle with ``right``; close it; return the error, 0 if given."""
    if sys.platform != "win32":  # for the type checker: only Windows asks
        raise OSError(right)
    import ctypes  # noqa: PLC0415 -- Windows only
    from ctypes import wintypes  # noqa: PLC0415 -- Windows only

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.restype = wintypes.HANDLE
    create.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    share_all, open_existing, folders_too = 0x7, 3, 0x02000000
    handle = create(str(path), right, share_all, None, open_existing, folders_too, None)
    if handle == wintypes.HANDLE(-1).value:
        return ctypes.get_last_error()
    kernel.CloseHandle(wintypes.HANDLE(handle))
    return 0


def busy(path: Path) -> bool:
    """Tell whether Windows refused to open ``path`` because another process holds it."""
    generic_read = 0x80000000
    return sys.platform == "win32" and windows_error(path, generic_read) in _BUSY
