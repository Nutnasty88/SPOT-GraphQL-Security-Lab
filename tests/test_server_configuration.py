import io
import unittest

from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from server import create_server, main
from security_core import SecurityCore
from record_repository import InMemoryRecordRepository
from sqlite_repository import SQLiteRecordRepository


class ServerConfigurationTests(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.database = Path(directory.name) / "lab.sqlite3"

    def test_default_in_memory_mode(self):
        with create_server(port=0) as server:
            self.assertIsInstance(
                server.core.repository,
                InMemoryRecordRepository
            )

    def test_persistent_database_mode(self):
        with create_server(
            port=0, database_path=self.database
        ) as server:

            self.assertIsInstance(
                server.core.repository,
                SQLiteRecordRepository
            )

            token = server.core.sessions.create("alice")

            result = server.core.change_visibility(
                token, "workout-1", "friends"
            )

            self.assertEqual(
                result["data"]["visibility"], "friends"
            )

        with create_server(
            port=0, database_path=self.database
        ) as reopened:
            record = reopened.core.repository.get("workout-1")

            self.assertEqual(record["visibility"], "friends")

    def test_conflicting_storage_options_rejected(self):
        with self.assertRaises(ValueError):
            create_server(
                port=0,
                core=SecurityCore(),
                database_path=self.database
            )

    def test_database_initialization_failure_closes_socket(self):
        with patch("server.HTTPServer") as http_server:
            with patch(
                "server.SQLiteRecordRepository",
                side_effect=OSError("Synthetic database failure")
            ):
                with self.assertRaises(OSError):
                    create_server(
                        port=0, database_path=self.database
                    )

            http_server.return_value.server_close.assert_called_once()

    def test_loopback_binding_preserved(self):
        with create_server(port=0) as server:
            self.assertEqual(server.server_address[0], "127.0.0.1")

        with create_server(
            port=0, database_path=self.database
        ) as server:
            self.assertEqual(server.server_address[0], "127.0.0.1")

    def run_cli(self, args):
        output = io.StringIO()

        with patch("server.logging.basicConfig"):
            with patch("server.create_server") as factory:
                instance = factory.return_value.__enter__.return_value
                instance.server_address = ("127.0.0.1", 8766)
                instance.serve_forever.side_effect = KeyboardInterrupt

                with redirect_stdout(output):
                    main(args)

                instance.serve_forever.assert_called_once()

        return factory, output.getvalue()

    def test_cli_default_configuration(self):
        factory, output = self.run_cli([])

        factory.assert_called_once_with(
            port=8766,
            database_path=None,
            connection_timeout=5.0,
            request_deadline=10.0,
            max_resolver_calls=32
        )

        self.assertIn("Storage mode: in-memory", output)

    def test_cli_explicit_database_configuration(self):
        database = str(self.database)

        factory, output = self.run_cli([
            "--port", "8767",
            "--database", database
        ])

        factory.assert_called_once_with(
            port=8767,
            database_path=database,
            connection_timeout=5.0,
            request_deadline=10.0,
            max_resolver_calls=32
        )

        self.assertIn("Storage mode: SQLite", output)

    def test_cli_custom_timeout_configuration(self):
        factory, _ = self.run_cli([
            "--connection-timeout", "2.5",
            "--request-deadline", "7.5"
        ])

        factory.assert_called_once_with(
            port=8766,
            database_path=None,
            connection_timeout=2.5,
            request_deadline=7.5,
            max_resolver_calls=32
        )

    def test_cli_invalid_timeouts_rejected(self):
        for option in [
            "--connection-timeout",
            "--request-deadline"
        ]:
            for value in ["0", "-1", "nan", "inf", "invalid"]:
                with self.subTest(option=option, value=value):
                    with patch("server.create_server") as factory:
                        with redirect_stderr(io.StringIO()):
                            with self.assertRaises(SystemExit) as result:
                                main([option, value])

                        self.assertEqual(result.exception.code, 2)
                        factory.assert_not_called()

    def test_cli_help_does_not_start_server(self):
        with patch("server.logging.basicConfig"):
            with patch("server.create_server") as factory:
                with redirect_stdout(io.StringIO()):
                    with self.assertRaises(SystemExit) as result:
                        main(["--help"])

                self.assertEqual(result.exception.code, 0)
                factory.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
