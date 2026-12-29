import io
import socket
import time
from unittest.mock import Mock, call

import pytest

from request_deadline import DeadlineSocketReader


def make_reader(times):
    sock = Mock()
    sock.gettimeout.return_value = 5
    sock.recv_into.return_value = 3

    reader = DeadlineSocketReader(
        sock,
        deadline=10,
        inactivity_timeout=5,
        clock=Mock(side_effect=times)
    )
    return reader, sock


def test_readable():
    reader, _ = make_reader([])
    assert reader.readable()


def test_successful_read():
    reader, sock = make_reader([0, 1])
    assert reader.readinto(bytearray(8)) == 3
    assert sock.settimeout.call_args_list == [
        call(5), call(5)
    ]


def test_remaining_deadline():
    reader, sock = make_reader([8, 9])
    assert reader.readinto(bytearray(8)) == 3
    assert sock.settimeout.call_args_list == [
        call(2), call(5)
    ]


def test_expired_deadline():
    reader, sock = make_reader([10])
    with pytest.raises(TimeoutError):
        reader.readinto(bytearray(8))
    sock.recv_into.assert_not_called()


def test_deadline_expires_during_read():
    reader, sock = make_reader([9, 10])
    with pytest.raises(TimeoutError):
        reader.readinto(bytearray(8))
    assert sock.settimeout.call_args_list == [
        call(1), call(5)
    ]


def test_timeout_restored_on_failure():
    reader, sock = make_reader([8])
    sock.recv_into.side_effect = TimeoutError()
    with pytest.raises(TimeoutError):
        reader.readinto(bytearray(8))
    assert sock.settimeout.call_args_list == [
        call(2), call(5)
    ]


def test_closed_reader():
    reader, sock = make_reader([])
    reader.close()
    with pytest.raises(ValueError):
        reader.readinto(bytearray(8))
    sock.recv_into.assert_not_called()


def test_buffered_reader():
    left, right = socket.socketpair()

    with left, right:
        left.settimeout(2)
        right.sendall(b"health\n")

        reader = DeadlineSocketReader(
            left,
            deadline=time.monotonic() + 5,
            inactivity_timeout=2
        )

        with io.BufferedReader(reader) as buffered:
            assert buffered.readline() == b"health\n"

        assert left.gettimeout() == 2


def test_incremental_progress_does_not_reset_deadline():
    reader, sock = make_reader([0, 1, 8, 9, 10])

    chunks = iter([b"a", b"b"])

    def receive(buffer):
        chunk = next(chunks)
        buffer[:len(chunk)] = chunk
        return len(chunk)

    sock.recv_into.side_effect = receive

    with io.BufferedReader(reader, buffer_size=8) as buffered:
        with pytest.raises(TimeoutError):
            buffered.readline()

    assert sock.recv_into.call_count == 2
    assert sock.settimeout.call_args_list == [
        call(5), call(5),
        call(2), call(5)
    ]


def test_incremental_read_completes_before_deadline():
    reader, sock = make_reader([0, 1, 2, 3])

    chunks = iter([b"he", b"alth\n"])

    def receive(buffer):
        chunk = next(chunks)
        buffer[:len(chunk)] = chunk
        return len(chunk)

    sock.recv_into.side_effect = receive

    with io.BufferedReader(reader, buffer_size=8) as buffered:
        assert buffered.readline() == b"health\n"

    assert sock.recv_into.call_count == 2


def test_end_of_stream_before_deadline():
    reader, sock = make_reader([0, 1])

    sock.recv_into.return_value = 0

    assert reader.readinto(bytearray(8)) == 0

    assert sock.settimeout.call_args_list == [
        call(5), call(5)
    ]
