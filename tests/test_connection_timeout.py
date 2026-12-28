import socket
import unittest

from server import create_server, Handler


class ConnectionTimeoutTests(unittest.TestCase):

    def test_default_timeout(self):
        with create_server(port=0) as server:
            self.assertEqual(
                server.connection_timeout, 5.0
            )

    def test_custom_timeout(self):
        with create_server(
            port=0,
            connection_timeout=2.0
        ) as server:
            self.assertEqual(
                server.connection_timeout, 2.0
            )

    def test_nonpositive_timeout_rejected(self):
        for value in [0, -1]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    with create_server(
                        port=0,
                        connection_timeout=value
                    ):
                        pass

    def test_invalid_timeout_type_rejected(self):
        for value in [None, "5", True, False]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    with create_server(
                        port=0,
                        connection_timeout=value
                    ):
                        pass

    def test_nonfinite_timeout_rejected(self):
        for value in [
            float("inf"),
            float("-inf"),
            float("nan")
        ]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    with create_server(
                        port=0,
                        connection_timeout=value
                    ):
                        pass

    def test_timeout_applied_to_socket(self):
        left, right = socket.socketpair()

        with left, right, create_server(
            port=0,
            connection_timeout=2.5
        ) as server:

            handler = Handler.__new__(Handler)
            handler.request = left
            handler.server = server

            handler.setup()

            try:
                self.assertEqual(left.gettimeout(), 2.5)
                self.assertEqual(handler.timeout, 2.5)

            finally:
                handler.finish()


if __name__ == "__main__":
    unittest.main(verbosity=2)
