import unittest

from graphql_api import execute_query
from security_core import SecurityCore


class RecordAuthorizationTests(unittest.TestCase):

    def setUp(self):
        self.core = SecurityCore()
        self.alice = self.core.sessions.create("alice")
        self.bob = self.core.sessions.create("bob")
        self.charlie = self.core.sessions.create("charlie")

        self.query = '''
            {
                record(recordId: "workout-1") {
                    owner
                    activity
                    visibility
                }
            }
        '''

    def read(self, token=None):
        return execute_query(
            self.core, self.query, token
        )

    def set_visibility(self, visibility):
        result = self.core.change_visibility(
            self.alice, "workout-1", visibility
        )
        self.assertEqual(
            result["data"]["visibility"], visibility
        )

    def assert_denied(self, result):
        self.assertIsNone(result["data"]["record"])
        self.assertEqual(
            result["errors"][0]["message"],
            "Access denied"
        )
        self.assertTrue(
            result["errors"][0]["extensions"]["reference"]
        )

    def test_owner_private_record(self):
        result = self.read(self.alice)
        self.assertEqual(
            result["data"]["record"]["owner"], "alice"
        )

    def test_non_owner_private_record_denied(self):
        self.assert_denied(self.read(self.bob))

    def test_anonymous_private_record_denied(self):
        self.assert_denied(self.read())

    def test_friend_record_allowed(self):
        self.set_visibility("friends")
        result = self.read(self.bob)

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "friends"
        )

    def test_non_friend_record_denied(self):
        self.set_visibility("friends")
        self.assert_denied(self.read(self.charlie))

    def test_anonymous_public_record_allowed(self):
        self.set_visibility("public")
        result = self.read()

        self.assertEqual(
            result["data"]["record"]["visibility"],
            "public"
        )

    def test_revoked_session_public_record_denied(self):
        self.set_visibility("public")
        self.core.sessions.revoke(self.bob)
        self.assert_denied(self.read(self.bob))

    def test_expired_session_public_record_denied(self):
        self.set_visibility("public")

        now = [100.0]
        self.core.sessions.clock = lambda: now[0]
        token = self.core.sessions.create("bob")

        now[0] += self.core.sessions.ttl

        self.assert_denied(self.read(token))


if __name__ == "__main__":
    unittest.main(verbosity=2)
