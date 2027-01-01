from unittest.mock import Mock, call

import pytest

from request_deadline import DeadlineSocketReader


@pytest.mark.parametrize("previous_timeout", [
    None, 0.0, 2.5
])
@pytest.mark.parametrize("read_fails", [
    False, True
])
def test_original_socket_timeout_restored(
    previous_timeout, read_fails
):
    sock = Mock()
    sock.gettimeout.return_value = previous_timeout
    sock.recv_into.return_value = 3

    reader = DeadlineSocketReader(
        sock,
        deadline=10,
        inactivity_timeout=5,
        clock=Mock(side_effect=[8, 9])
    )

    if read_fails:
        sock.recv_into.side_effect = TimeoutError()

        with pytest.raises(TimeoutError):
            reader.readinto(bytearray(8))
    else:
        assert reader.readinto(bytearray(8)) == 3

    assert sock.settimeout.call_args_list == [
        call(2),
        call(previous_timeout)
    ]
