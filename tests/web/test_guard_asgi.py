"""The guard around any ASGI app: the request passes through whole, the headers are added."""

import anyio
from starlette.testclient import TestClient
from starlette.types import Message, Receive, Scope, Send

from incognito_sql.web.guard import SAFETY_HEADERS, Guard

from .conftest import BASE, PORT, Parts


async def _echo(scope: Scope, receive: Receive, send: Send) -> None:
    """Answer with the request body and no headers of its own (ASGI allows that)."""
    del scope
    body = b""
    more = True
    while more:
        message = await receive()
        body += message.get("body", b"")
        more = message.get("more_body", False)
    await send({"type": "http.response.start", "status": 200})
    await send({"type": "http.response.body", "body": body})


def test_the_body_reaches_the_app_and_the_answer_is_guarded(
    parts: Parts, cookie: dict[str, str]
) -> None:
    guarded = Guard(_echo, port=PORT, sessions=parts.sessions)
    client = TestClient(guarded, base_url=BASE)  # no lifespan: the echo app has none
    response = client.post("/echo", content=b"zz-request-body", headers=cookie)
    assert (response.status_code, response.content) == (200, b"zz-request-body")
    for name, value in SAFETY_HEADERS:
        assert response.headers[name.decode()] == value.decode()


async def _breaks_midway(scope: Scope, receive: Receive, send: Send) -> None:
    del scope, receive
    await send({"type": "http.response.start", "status": 200})
    raise RuntimeError


def test_an_app_that_fails_midway_gets_no_second_answer(
    parts: Parts, cookie: dict[str, str]
) -> None:
    sent: list[Message] = []

    async def send(message: Message) -> None:
        sent.append(message)

    name, value = next(iter(cookie.items()))
    headers = [(b"host", f"127.0.0.1:{PORT}".encode()), (name.lower().encode(), value.encode())]
    scope = {"type": "http", "method": "GET", "path": "/echo", "headers": headers}
    guarded = Guard(_breaks_midway, port=PORT, sessions=parts.sessions)
    anyio.run(guarded, scope, _nothing, send)
    assert [m["type"] for m in sent] == ["http.response.start"]


async def _nothing() -> Message:
    return {"type": "http.request", "body": b"", "more_body": False}
