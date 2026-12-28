"""The plugin's launcher: answers the MCP client at once and starts the real server behind it.

A first start downloads the server and compiles it, longer than a client waits for a
server (Claude Code: 30 s), and a client that gave up has no tools for the whole session.
So the client starts this file, which needs nothing but Python: it answers the handshake
and the lists from `launch.json` (what this release's server answers, written beside it),
runs the command named there, and passes every tool call to it, as it is. A call that
comes before the server is up waits for it, then is told that it is still starting.

The server alone opens the database and refuses; this file reads no answer of it and
writes nothing down. It is copied into the plugin as `launch.py`: standard library only.
"""

import contextlib
import json
import os
import subprocess
import sys
import threading
import time
from collections.abc import Mapping
from pathlib import Path
from typing import IO, Any, BinaryIO, cast

WAIT_S = 40.0  # under the 60 s Codex gives a call
_GRACE_S = 5.0  # for the server to close its database once the client left
_LAST_WORDS_S = 1.0  # for what the server wrote before it ended
_HELLO = "incognito-sql-launcher"  # the id of this file's own `initialize`
_NO_METHOD, _NOT_NOW = -32601, -32000

Message = dict[str, Any]


class Launcher:
    """One client on stdin and stdout, and the server it is told about."""

    def __init__(self, facts: Message, out: BinaryIO, wait_s: float = WAIT_S) -> None:
        """Hold what the server answers, the client's stream and how long a call may wait."""
        self._facts, self._out, self._wait_s = facts, out, wait_s
        self._writing = threading.Lock()  # one line at a time to the client
        self._changed = threading.Condition()  # guards everything below
        self._server: subprocess.Popen[bytes] | None = None
        self._ready = self._installed = self._leaving = False
        self._failed: int | None = None
        self._began = 0.0
        self._params: Message = {}
        self._readers: list[threading.Thread] = []
        self._held: dict[str, bytes] = {}  # calls that wait, by their id as JSON

    def run(self, client: BinaryIO) -> None:
        """Serve the client until it closes its stream, then close the server."""
        self._start()
        for line in client:
            if line.strip():
                self._take(line)
        self._leave()

    # -- the client's side

    def _take(self, line: bytes) -> None:
        try:
            message = json.loads(line)
        except ValueError:
            message = None
        method = message.get("method") if isinstance(message, dict) else None
        if not isinstance(message, dict) or not isinstance(method, str | None):
            self._pass(line)  # the server says what is wrong with it
            return
        if method == "initialize":
            self._hello(message)
        elif method == "notifications/initialized":
            pass  # the server had this file's own
        elif method == "notifications/cancelled":
            self._cancel(message, line)
        elif method == "tools/call" and "id" in message:
            self._call(message["id"], line)
        elif method in self._facts["answers"]:
            self._reply(message.get("id"), {"result": self._facts["answers"][method]})
        elif method is not None and "id" in message:
            error = {"code": _NO_METHOD, "message": "Method not found", "data": method}
            self._reply(message["id"], {"error": error})
        else:
            self._pass(line)

    def _hello(self, message: Message) -> None:
        params = message.get("params")
        params = params if isinstance(params, dict) else {}
        known = self._facts["versions"]
        asked = params.get("protocolVersion")
        version = asked if asked in known else known[-1]
        with self._changed:
            self._params = {**params, "protocolVersion": version}  # one version on both sides
            self._greet()
        result = {"protocolVersion": version, **self._facts["hello"]}
        self._reply(message.get("id"), {"result": result})

    def _call(self, call_id: object, line: bytes) -> None:
        with self._changed:
            if self._ready:
                self._send(line)
                return
            if self._failed is not None:  # the network is back, perhaps: no restart needed
                self._start()
            self._held[json.dumps(call_id)] = line
        threading.Thread(target=self._wait, args=(call_id,), daemon=True).start()

    def _wait(self, call_id: object) -> None:
        """Pass a held call on once the server is up, or answer it in the server's place."""
        key = json.dumps(call_id)
        with self._changed:
            self._changed.wait_for(
                lambda: self._ready or self._failed is not None or key not in self._held,
                self._wait_s,
            )
            line = self._held.pop(key, None)
            if line is None:  # cancelled: it must not run
                return
            if self._ready:
                self._send(line)
                return
            words = self._words()
        content = [{"type": "text", "text": json.dumps(words)}]
        self._reply(call_id, {"result": {"content": content, "isError": False}})

    def _words(self) -> Message:
        if self._failed is not None:
            hint = (
                f"the server did not start (exit code {self._failed}): tell the user. Its first "
                "start downloads packages, so it needs the network; the reason is in the client's "
                "log of this MCP server. Calling the tool again tries once more, no restart needed"
            )
            return {"error": "start_failed", "retry": "ask_user", "hint": hint}
        stage = "loading for the first time" if self._installed else "downloading its packages"
        hint = (
            f"incognito-sql is {stage}, {time.monotonic() - self._began:.0f} s so far; only a "
            "first start takes this long. Tell the user so, then make this same call again: "
            "nothing was run, and no restart is needed"
        )
        return {"error": "starting", "retry": "same_call", "hint": hint}

    def _cancel(self, message: Message, line: bytes) -> None:
        params = message.get("params")
        key = json.dumps(params.get("requestId") if isinstance(params, dict) else None)
        with self._changed:
            if self._held.pop(key, None) is not None:
                self._changed.notify_all()
                return
        self._pass(line)

    def _reply(self, call_id: object, body: Message) -> None:
        self._write(json.dumps({"jsonrpc": "2.0", "id": call_id, **body}).encode() + b"\n")

    def _write(self, line: bytes) -> None:
        with self._writing:
            self._out.write(line)
            self._out.flush()

    # -- the server's side

    def _start(self) -> None:
        """Start the server; the caller holds the lock, or is alone."""
        self._failed, self._installed, self._began = None, False, time.monotonic()
        try:
            server = subprocess.Popen(  # noqa: S603 -- the command the plugin's file names
                command(self._facts["command"], os.environ),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=environment(os.environ),
            )
        except OSError:
            self._failed = -1
            return
        self._server = server
        readers = (self._listen, self._relay_log)
        self._readers = [threading.Thread(target=r, args=(server,), daemon=True) for r in readers]
        for reader in self._readers:
            reader.start()
        threading.Thread(target=self._end, args=(server, self._readers[0]), daemon=True).start()
        self._greet()

    def _greet(self) -> None:
        """Say hello to the server, without waiting: until it is installed nobody reads it."""
        if self._server is not None and self._params and not self._ready:
            hello = _line({"id": _HELLO, "method": "initialize", "params": self._params})
            threading.Thread(target=self._send, args=(hello,), daemon=True).start()

    def _listen(self, server: "subprocess.Popen[bytes]") -> None:
        with cast("IO[bytes]", server.stdout) as said:
            for line in said:
                if self._ready:
                    self._write(line)
                elif _is_hello(line):
                    with self._changed:
                        self._send(_line({"method": "notifications/initialized"}))
                        self._ready = True
                        self._changed.notify_all()

    def _end(self, server: "subprocess.Popen[bytes]", listener: threading.Thread) -> None:
        """Say that the server ended, even if a program it opened still holds its stdout."""
        code = server.wait()
        listener.join(_LAST_WORDS_S)
        with self._changed:
            if self._ready and not self._leaving:  # as if the client had started it itself
                os._exit(code or 1)
            with contextlib.suppress(OSError):
                cast("IO[bytes]", server.stdin).close()
            self._failed = code
            self._changed.notify_all()

    def _relay_log(self, server: "subprocess.Popen[bytes]") -> None:
        with cast("IO[bytes]", server.stderr) as log:
            for line in log:
                if line.startswith(b"Installed "):
                    self._installed = True
                sys.stderr.buffer.write(line)
                sys.stderr.buffer.flush()

    def _pass(self, line: bytes) -> None:
        with self._changed:
            if self._ready:
                self._send(line)

    def _send(self, line: bytes) -> None:
        if self._server is None or self._server.stdin is None:
            return
        with contextlib.suppress(OSError, ValueError):  # it has ended: `_listen` says so
            self._server.stdin.write(line if line.endswith(b"\n") else line + b"\n")
            self._server.stdin.flush()

    def _leave(self) -> None:
        self._leaving = True
        server = self._server
        if server is None or server.stdin is None:
            return
        with contextlib.suppress(OSError):
            server.stdin.close()
        try:
            server.wait(_GRACE_S)
        except subprocess.TimeoutExpired:
            server.terminate()
            server.wait()
        for reader in self._readers:  # what it said last still reaches the client
            reader.join(_GRACE_S)


def command(named: list[str], env: Mapping[str, str]) -> list[str]:
    """Return the server's command, run by the same uv that ran this file."""
    uv = env.get("UV")
    return [uv, "tool", "run", *named[1:]] if uv and named[0] == "uvx" else named


def environment(env: Mapping[str, str]) -> dict[str, str]:
    """Return the client's environment without what `uvx python` put into it."""
    own = {os.path.normcase(str(Path(sys.executable).parent))}
    path = [p for p in env.get("PATH", "").split(os.pathsep) if os.path.normcase(p) not in own]
    return {**env, "PATH": os.pathsep.join(path)}


def _line(message: Message) -> bytes:
    return json.dumps({"jsonrpc": "2.0", **message}).encode() + b"\n"


def _is_hello(line: bytes) -> bool:
    try:
        message = json.loads(line)
    except ValueError:
        return False
    return isinstance(message, dict) and message.get("id") == _HELLO


if __name__ == "__main__":
    known = json.loads(Path(__file__).with_name("launch.json").read_text(encoding="utf-8"))
    Launcher(known, sys.stdout.buffer).run(sys.stdin.buffer)
    os._exit(0)  # threads may still wait on the server's streams
