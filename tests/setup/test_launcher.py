"""The plugin's launcher: the client is answered at once, its calls reach the server or say why."""

import io
import json
import os
import subprocess
import sys
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from incognito_sql.setup import launcher
from incognito_sql.setup.launcher import Launcher, command, environment

# A stand-in server: comes up once the file `go` exists, notes each line it is given.
SERVER = """
HOLDER = '''import pathlib, sys, time
for _ in range(600):
    time.sleep(0.1)
    if (pathlib.Path(sys.argv[1]) / "free").exists(): break
'''
import json, pathlib, subprocess, sys, time
here = pathlib.Path(sys.argv[1])
sys.stderr.write("Installed 42 packages in 1s\\n"); sys.stderr.flush()
while not (here / "go").exists():
    if (here / "die").exists(): sys.exit(3)
    time.sleep(0.01)
for line in sys.stdin:
    with (here / "seen").open("a") as out: out.write(line)
    asked = json.loads(line)
    if asked.get("method") == "tools/call" and asked["params"]["name"] == "die":
        subprocess.Popen([sys.executable, "-c", HOLDER, str(here)], stdout=sys.stdout)
        sys.exit(4)
    if "id" in asked:
        said = {"jsonrpc": "2.0", "id": asked["id"], "result": {"from": "server"}}
        sys.stdout.write(json.dumps(said) + "\\n"); sys.stdout.flush()
"""
HELLO = {"capabilities": {"tools": {}}, "serverInfo": {"name": "s", "version": ""}}


class Client:
    """The client's two streams of a launcher that runs in a thread."""

    def __init__(self, here: Path, wait_s: float) -> None:
        self.here = here
        read, write = os.pipe()
        self._to, self._from = os.fdopen(write, "wb"), os.fdopen(read, "rb")
        back, out = os.pipe()
        self._said, self._out = os.fdopen(back, "rb"), os.fdopen(out, "wb")
        facts = {
            "command": [sys.executable, "-c", SERVER, str(here)],
            "versions": ["2025-06-18", "2025-11-25"],
            "hello": HELLO,
            "answers": {"tools/list": {"tools": [{"name": "query"}]}, "ping": {}},
        }
        self.launcher = Launcher(facts, self._out, wait_s)
        self.thread = threading.Thread(target=self.launcher.run, args=(self._from,))
        self.thread.start()

    def send(self, method: str, call_id: object = None, **params: object) -> None:
        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method, "params": params}
        self.raw(json.dumps(message | ({} if call_id is None else {"id": call_id})).encode())

    def raw(self, line: bytes) -> None:
        self._to.write(line + b"\n")
        self._to.flush()

    def read(self) -> dict[str, Any]:
        said = json.loads(self._said.readline())
        assert isinstance(said, dict)
        return said

    def words(self) -> dict[str, Any]:
        """Return what a call was told in the server's place."""
        told = json.loads(self.read()["result"]["content"][0]["text"])
        assert isinstance(told, dict)
        return told

    def seen(self) -> list[dict[str, Any]]:
        return [json.loads(x) for x in (self.here / "seen").read_text().splitlines()]

    def hello(self) -> dict[str, Any]:
        self.send("initialize", 0, protocolVersion="2025-06-18", clientInfo={"name": "c"})
        said = self.read()
        self.send("notifications/initialized")
        return said

    def close(self) -> None:
        self._to.close()
        self.thread.join(20)
        assert not self.thread.is_alive()
        for stream in (self._from, self._said, self._out):
            stream.close()


@contextmanager
def _client(here: Path, wait_s: float = 20) -> Iterator[Client]:
    client = Client(here, wait_s)
    try:
        yield client
    finally:
        client.close()


def test_the_handshake_and_the_lists_do_not_wait_for_the_server(tmp_path: Path) -> None:
    with _client(tmp_path) as client:
        assert client.hello()["result"] == {"protocolVersion": "2025-06-18", **HELLO}
        client.send("tools/list", 1)
        assert client.read() == {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"tools": [{"name": "query"}]},
        }
        client.send("server/discover", 2)
        assert client.read()["error"]["code"] == -32601
        client.send("initialize", 3, protocolVersion="1999-01-01")
        assert client.read()["result"]["protocolVersion"] == "2025-11-25"
        assert not (tmp_path / "seen").exists()
        (tmp_path / "die").touch()


def test_a_call_waits_for_the_server_and_reaches_it_as_it_was(tmp_path: Path) -> None:
    with _client(tmp_path) as client:
        client.hello()
        client.send("tools/call", "a", name="query", arguments={"sql": "SELECT 'é'"})
        (tmp_path / "go").touch()
        assert client.read() == {"jsonrpc": "2.0", "id": "a", "result": {"from": "server"}}
        client.send("tools/call", 7, name="describe", arguments={})  # now passed straight on
        assert client.read()["id"] == 7
        client.send("tools/list", 8)  # the same words before and after
        assert client.read()["result"] == {"tools": [{"name": "query"}]}
    seen = client.seen()
    assert [m["method"] for m in seen] == [
        "initialize",
        "notifications/initialized",
        "tools/call",
        "tools/call",
    ]
    assert seen[0]["params"] == {"protocolVersion": "2025-06-18", "clientInfo": {"name": "c"}}
    assert seen[2]["params"]["arguments"] == {"sql": "SELECT 'é'"}


def test_a_call_that_waited_too_long_is_told_so_and_never_runs(tmp_path: Path) -> None:
    with _client(tmp_path, wait_s=0.5) as client:
        client.hello()
        client.send("tools/call", 1, name="create_demo", arguments={})
        told = client.words()
        assert (told["error"], told["retry"]) == ("starting", "same_call")
        assert "nothing was run" in told["hint"]
        (tmp_path / "go").touch()
        while True:  # the same call again, as the words ask
            client.send("tools/call", 2, name="create_demo", arguments={})
            said = client.read()
            if said["result"] == {"from": "server"}:
                break
    assert [m["id"] for m in client.seen() if m["method"] == "tools/call"] == [2]


def test_a_cancelled_call_never_runs(tmp_path: Path) -> None:
    with _client(tmp_path) as client:
        client.hello()
        client.send("tools/call", 1, name="query", arguments={})
        client.send("notifications/cancelled", requestId=1)
        client.send("tools/call", 2, name="query", arguments={})
        (tmp_path / "go").touch()
        assert client.read()["id"] == 2
        client.send("notifications/cancelled", requestId=9)  # one the server has: passed on
        client.send("tools/call", 3, name="query", arguments={})
        assert client.read()["id"] == 3
    seen = client.seen()
    assert [m["id"] for m in seen if m["method"] == "tools/call"] == [2, 3]
    assert [m["params"] for m in seen if "cancelled" in m["method"]] == [{"requestId": 9}]


def test_a_server_that_did_not_start_is_started_again_by_the_next_call(tmp_path: Path) -> None:
    with _client(tmp_path) as client:
        client.hello()
        client.send("tools/call", 1, name="query", arguments={})
        (tmp_path / "die").touch()
        told = client.words()
        assert (told["error"], told["retry"]) == ("start_failed", "ask_user")
        assert "exit code 3" in told["hint"]
        (tmp_path / "die").unlink()
        (tmp_path / "go").touch()
        client.send("tools/call", 2, name="query", arguments={})
        assert client.read()["result"] == {"from": "server"}
    assert client.seen()[0]["method"] == "initialize"  # the client's hello, said again


def test_a_command_that_cannot_run_is_said(tmp_path: Path) -> None:
    out = io.BytesIO()
    facts = {"command": [str(tmp_path / "none")], "versions": ["1"], "hello": {}, "answers": {}}
    call = b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{}}\n'
    waiting = threading.enumerate()
    Launcher(facts, out).run(io.BytesIO(b"\n" + call))
    for thread in set(threading.enumerate()) - set(waiting):
        thread.join(20)
    assert b"start_failed" in out.getvalue()


def test_what_is_no_request_is_the_server_s_to_judge(tmp_path: Path) -> None:
    with _client(tmp_path) as client:
        client.hello()
        (tmp_path / "go").touch()
        client.send("tools/call", 1, name="query", arguments={})
        client.read()
        client.raw(b'{"jsonrpc": "2.0", "id": "x", "result": {}}')  # an answer of the client's
        assert client.read()["id"] == "x"


def test_the_launcher_ends_with_a_server_that_ended(tmp_path: Path) -> None:
    """As a client sees a server it started itself: the process is gone, with its code,
    even while a program it opened (a browser) still holds its stdout."""
    (tmp_path / "go").touch()
    (tmp_path / "launch.py").write_text(Path(launcher.__file__).read_text("utf-8"), "utf-8")
    facts = {
        "command": [sys.executable, "-c", SERVER, str(tmp_path)],
        "versions": ["1"],
        "hello": {},
        "answers": {},
    }
    (tmp_path / "launch.json").write_text(json.dumps(facts), "utf-8")
    with subprocess.Popen(  # noqa: S603 -- the file under test
        [sys.executable, "-I", str(tmp_path / "launch.py")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as process:
        assert process.stdin is not None
        for n, (method, name) in enumerate((("initialize", ""), ("tools/call", "die"))):
            asked = {"jsonrpc": "2.0", "id": n, "method": method, "params": {"name": name}}
            process.stdin.write(json.dumps(asked).encode() + b"\n")
            process.stdin.flush()
        assert process.wait(30) == 4
        (tmp_path / "free").touch()


def test_the_server_runs_by_the_same_uv_without_the_launcher_s_python(tmp_path: Path) -> None:
    named = ["uvx", "--from", "x", "x"]
    assert command(named, {"UV": "/bin/uv"}) == ["/bin/uv", "tool", "run", "--from", "x", "x"]
    assert command(named, {}) == named
    assert command(["x"], {"UV": "/bin/uv"}) == ["x"]
    own = str(Path(sys.executable).parent)
    path = os.pathsep.join([own, str(tmp_path)])
    assert environment({"PATH": path, "A": "b"}) == {"PATH": str(tmp_path), "A": "b"}


@pytest.fixture(autouse=True)
def _short_grace(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(launcher, "_GRACE_S", 1.0)


def test_a_hello_longer_than_the_pipe_does_not_wait_for_the_server(tmp_path: Path) -> None:
    with _client(tmp_path) as client:
        client.send("initialize", 0, clientInfo={"name": "c" * 200_000})
        assert client.read()["id"] == 0  # the server reads nothing yet
        client.send("tools/call", 1, name="query", arguments={})
        (tmp_path / "go").touch()
        assert client.read()["result"] == {"from": "server"}


def test_a_message_of_a_wrong_shape_does_not_end_the_session(tmp_path: Path) -> None:
    with _client(tmp_path) as client:
        client.raw(b'{"jsonrpc":"2.0","id":1,"method":[]}')
        client.raw(b'{"jsonrpc":"2.0","method":"notifications/cancelled","params":[]}')
        client.raw(b'{"jsonrpc":"2.0","id":2,"method":"initialize","params":[]}')
        assert client.read()["id"] == 2
        (tmp_path / "die").touch()
