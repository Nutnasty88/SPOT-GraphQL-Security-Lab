import http.client
import json
import select
import signal
import subprocess
import sys
import unittest

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit


class ProcessPersistenceTests(unittest.TestCase):

    @contextmanager
    def standalone_server(self, database):
        script = Path(__file__).resolve().parent.parent.joinpath(
            "server.py"
        )

        with subprocess.Popen(
            [
                sys.executable,
                str(script),
                "--port", "0",
                "--database", str(database)
            ],
            cwd=script.parent,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True
        ) as process:

            try:
                ready, _, _ = select.select(
                    [process.stdout], [], [], 5
                )

                self.assertTrue(ready, "Server startup timed out")

                line = process.stdout.readline().strip()
                prefix = "SPOT GraphQL Lab: "

                self.assertTrue(
                    line.startswith(prefix),
                    f"Unexpected startup response: {line}"
                )

                address = urlsplit(line[len(prefix):])

                self.assertEqual(address.hostname, "127.0.0.1")
                self.assertIsNotNone(address.port)

                yield address.port

            finally:
                if process.poll() is None:
                    process.send_signal(signal.SIGINT)

                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)

    def read_public_record(self, port):
        connection = http.client.HTTPConnection(
            "127.0.0.1", port, timeout=5
        )

        try:
            connection.request(
                "POST",
                "/graphql",
                body=json.dumps({
                    "query": (
                        '{ record(recordId: "workout-1") '
                        '{ owner activity visibility } }'
                    )
                }),
                headers={
                    "Content-Type": "application/json"
                }
            )

            response = connection.getresponse()
            self.assertEqual(response.status, 200)

            result = json.loads(response.read())
            self.assertNotIn("errors", result)

            return result["data"]["record"]

        finally:
            connection.close()

    def test_persistence_across_independent_servers(self):
        with TemporaryDirectory() as directory:
            database = Path(directory) / "lab.sqlite3"

            setup_script = """
import sys
from security_core import SecurityCore
from sqlite_repository import SQLiteRecordRepository

repository = SQLiteRecordRepository(sys.argv[1])
core = SecurityCore(repository=repository)

token = core.sessions.create("alice")

result = core.change_visibility(
    token, "workout-1", "public"
)

assert result["data"]["visibility"] == "public"
"""

            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    setup_script,
                    str(database)
                ],
                check=True,
                timeout=5
            )

            with self.standalone_server(database) as port:
                first = self.read_public_record(port)

            with self.standalone_server(database) as port:
                second = self.read_public_record(port)

            self.assertEqual(first, second)

            self.assertEqual(second, {
                "owner": "alice",
                "activity": "Running",
                "visibility": "public"
            })


if __name__ == "__main__":
    unittest.main(verbosity=2)
