"""Security regression tests for expiring bearer sessions."""
import time
import unittest
import app


class FakeHandler:
    def __init__(self, token):
        self.headers = {"Authorization": "Bearer " + token}


class SessionExpiryTests(unittest.TestCase):
    def tearDown(self):
        app.SESSIONS.clear()

    def test_expired_session_is_rejected_and_removed(self):
        token = "expired-test-token"
        app.SESSIONS[token] = {
            "user_id": 1,
            "expires_at": time.time() - 1,
        }
        self.assertIsNone(app.user_from_token(FakeHandler(token)))
        self.assertNotIn(token, app.SESSIONS)

    def test_session_ttl_is_twelve_hours(self):
        self.assertEqual(app.SESSION_TTL_SECONDS, 12 * 60 * 60)


if __name__ == "__main__":
    unittest.main()
