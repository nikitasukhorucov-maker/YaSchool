import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SERVER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_DIR))
import app


class DatabaseInitializationTests(unittest.TestCase):
    def test_fresh_database_has_all_classes_and_core_tables(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "yaschool-test.db"
            with patch.object(app, "DB", database), patch.object(app, "DEMO_MODE", False), patch.dict(
                os.environ,
                {
                    "YASCHOOL_ADMIN_USERNAME": "",
                    "YASCHOOL_ADMIN_PASSWORD": "",
                    "YASCHOOL_ADMIN_FULL_NAME": "",
                },
            ):
                app.init_db()
                with app.conn() as connection:
                    class_count = connection.execute(
                        "SELECT COUNT(*) FROM classes"
                    ).fetchone()[0]
                    class_names = {
                        row[0] for row in connection.execute(
                            "SELECT name FROM classes"
                        ).fetchall()
                    }
                    tables = {
                        row[0] for row in connection.execute(
                            "SELECT name FROM sqlite_master WHERE type='table'"
                        ).fetchall()
                    }
                    settings = connection.execute(
                        "SELECT start_time,lesson_minutes FROM timetable_settings WHERE id=1"
                    ).fetchone()
                    indexes = {
                        row[0] for row in connection.execute(
                            "SELECT name FROM sqlite_master WHERE type='index'"
                        ).fetchall()
                    }
                    demo_users = connection.execute(
                        "SELECT COUNT(*) FROM users WHERE username IN "
                        "('admin1','teacher1','teacher2','teacher3','student1','parent1')"
                    ).fetchone()[0]

            self.assertEqual(class_count, 88)
            self.assertIn("1А", class_names)
            self.assertIn("11З", class_names)
            self.assertTrue(
                {"users", "auth_sessions", "lessons", "grades", "notifications",
                 "homework", "parent_links", "timetable_settings"}.issubset(tables)
            )
            self.assertEqual(tuple(settings), ("08:00", 45))
            self.assertTrue({
                "idx_sessions_expiry", "idx_lessons_teacher_weekday",
                "idx_lessons_class_weekday", "idx_grades_student_subject_date",
                "idx_grades_student_date", "idx_attendance_student_date",
                "idx_notifications_user_unread_date", "idx_homework_class_due",
                "idx_announcements_active_date", "idx_messages_recipient_read_date",
                "idx_audit_created_at",
            }.issubset(indexes))
            self.assertEqual(demo_users, 0)


if __name__ == "__main__":
    unittest.main()
