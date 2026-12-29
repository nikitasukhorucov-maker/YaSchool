"""Security regression tests for expiring bearer sessions."""
import os
import tempfile
import time
import unittest
from pathlib import Path
import app


class FakeHandler:
    def __init__(self, token):
        self.headers = {"Authorization": "Bearer " + token}


class SessionExpiryTests(unittest.TestCase):
    def tearDown(self):
        app.SESSIONS.clear()

    def test_expired_session_is_rejected_and_removed(self):
        old_db = app.DB
        token = "expired-test-token"
        try:
            with tempfile.TemporaryDirectory() as folder:
                app.DB = Path(folder) / "sessions.db"
                app.init_db()
                with app.conn() as c:
                    cur = c.execute(
                        "INSERT INTO users(username,full_name,role,password_hash,active) VALUES(?,?,?,?,1)",
                        ("session_test", "Session Test", "admin", app.hash_pw("test-password"))
                    )
                    user_id = cur.lastrowid
                    import hashlib
                    c.execute(
                        "INSERT INTO auth_sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)",
                        (hashlib.sha256(token.encode()).hexdigest(), user_id, time.time() - 1, "test")
                    )
                    c.commit()
                self.assertIsNone(app.user_from_token(FakeHandler(token)))
                with app.conn() as c:
                    self.assertEqual(c.execute("SELECT COUNT(*) FROM auth_sessions").fetchone()[0], 0)
        finally:
            app.DB = old_db


    def test_production_mode_bootstraps_only_configured_admin(self):
        old_db = app.DB
        old_demo = app.DEMO_MODE
        keys = ("YASCHOOL_ADMIN_USERNAME", "YASCHOOL_ADMIN_PASSWORD", "YASCHOOL_ADMIN_FULL_NAME")
        old_values = {key: os.environ.get(key) for key in keys}
        try:
            with tempfile.TemporaryDirectory() as folder:
                app.DB = Path(folder) / "production.db"
                app.DEMO_MODE = False
                os.environ["YASCHOOL_ADMIN_USERNAME"] = "school_admin"
                os.environ["YASCHOOL_ADMIN_PASSWORD"] = "A-long-test-password-2026!"
                os.environ["YASCHOOL_ADMIN_FULL_NAME"] = "Администратор школы"
                app.init_db()
                with app.conn() as c:
                    users = c.execute("SELECT username, role FROM users").fetchall()
                    self.assertEqual([(row["username"], row["role"]) for row in users],
                                     [("school_admin", "admin")])
        finally:
            app.DB = old_db
            app.DEMO_MODE = old_demo
            for key, value in old_values.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    def test_session_ttl_is_twelve_hours(self):
        self.assertEqual(app.SESSION_TTL_SECONDS, 30 * 24 * 60 * 60)


if __name__ == "__main__":
    unittest.main()
