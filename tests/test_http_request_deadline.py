import http.client
import json
import socket
import threading
from unittest.mock import patch

import pytest

from server import create_server


def test_default_request_deadline():
    with create_server(port=0) as server:
        assert server.request_deadline == 10.0


def test_custom_request_deadline():
    with create_server(
        port=0, request_deadline=2.5
    ) as server:
        assert server.request_deadline == 2.5


@pytest.mark.parametrize("value", [
    None, "10", True, False, 0, -1,
    float("inf"), float("-inf"), float("nan")
])
def test_invalid_request_deadline(value):
    with pytest.raises(ValueError):
        create_server(port=0, request_deadline=value)


@pytest.fixture
def running_server():
    with create_server(
        port=0,
        connection_timeout=5.0,
        request_deadline=0.5
    ) as server:
        thread = threading.Thread(
            target=server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True
        )
        thread.start()

        try:
            yield server
        finally:
            server.shutdown()
            thread.join(timeout=5)
            assert not thread.is_alive()


@pytest.mark.parametrize("partial_request", [
    b"POST /graph",
    b"POST /graphql HTTP/1.0\r\n"
    b"Content-Type: application/json\r\n",
    b"POST /graphql HTTP/1.0\r\n"
    b"Content-Type: application/json\r\n"
    b"Content-Length: 22\r\n\r\n"
    b'{"query":'
], ids=["request-line", "headers", "body"])
def test_incomplete_request_deadline(
    running_server, partial_request
):
    port = running_server.server_address[1]

    with patch("server.execute_query") as execute:
        with socket.create_connection(
            ("127.0.0.1", port), timeout=2
        ) as client:
            client.sendall(partial_request)
            assert client.recv(4096) == b""

        execute.assert_not_called()

    connection = http.client.HTTPConnection(
        "127.0.0.1", port, timeout=2
    )

    try:
        connection.request(
            "POST",
            "/graphql",
            body=b'{"query":"{ health }"}',
            headers={"Content-Type": "application/json"}
        )

        response = connection.getresponse()

        assert response.status == 200
        assert json.loads(response.read())["data"]["health"] == "ok"

    finally:
        connection.close()



def test_incremental_reception_cannot_extend_deadline(
    running_server
):
    import select
    import time

    port = running_server.server_address[1]
    progress = 0

    with patch("server.execute_query") as execute:
        with socket.create_connection(
            ("127.0.0.1", port), timeout=2
        ) as client:
            client.sendall(b"POST /graph")

            limit = time.monotonic() + 2.0
            closed = False

            while time.monotonic() < limit:
                readable, _, _ = select.select(
                    [client], [], [], 0.05
                )

                try:
                    if readable:
                        assert client.recv(4096) == b""
                        closed = True
                        break

                    client.sendall(b"x")
                    progress += 1

                except (BrokenPipeError, ConnectionResetError):
                    closed = True
                    break

            assert progress >= 2
            assert closed, "Absolute deadline was not enforced"

        execute.assert_not_called()
