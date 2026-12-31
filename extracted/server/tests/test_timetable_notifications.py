import sqlite3
import sys
import unittest
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_DIR))
import app


class TimetableNotificationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                role TEXT NOT NULL,
                class_id INTEGER,
                active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE parent_links (
                parent_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                PRIMARY KEY(parent_id, student_id)
            );
            CREATE TABLE notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
        """)
        self.db.executemany(
            "INSERT INTO users(id,role,class_id,active) VALUES(?,?,?,?)",
            [
                (1, "student", 10, 1),
                (2, "student", 10, 1),
                (3, "student", 10, 0),
                (4, "student", 11, 1),
                (5, "parent", None, 1),
                (6, "parent", None, 0),
                (7, "teacher", None, 1),
                (8, "teacher", None, 0),
            ],
        )
        self.db.executemany(
            "INSERT INTO parent_links(parent_id,student_id) VALUES(?,?)",
            [(5, 1), (5, 2), (6, 1), (5, 3)],
        )

    def tearDown(self):
        self.db.close()

    def test_only_active_affected_users_receive_one_notification(self):
        count = app.notify_timetable_change(
            self.db, [10, 10, None], [7, 8, 7],
            "Расписание класса 5А изменено."
        )
        rows = self.db.execute(
            "SELECT user_id,title,body FROM notifications ORDER BY user_id"
        ).fetchall()

        self.assertEqual(count, 4)
        self.assertEqual([row["user_id"] for row in rows], [1, 2, 5, 7])
        self.assertTrue(all(row["title"] == "Расписание обновлено" for row in rows))
        self.assertTrue(all(row["body"] == "Расписание класса 5А изменено." for row in rows))

    def test_empty_affected_lists_create_no_notifications(self):
        self.assertEqual(app.notify_timetable_change(self.db, [], [], "No changes"), 0)
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM notifications").fetchone()[0], 0
        )


if __name__ == "__main__":
    unittest.main()
