import unittest
import app


class HomeworkProgressUiTests(unittest.TestCase):
    def test_academic_homework_includes_submission_state(self):
        self.assertIn("hs.status submission_status", app.PAGE if hasattr(app, "PAGE") else open(app.__file__, encoding="utf-8").read())
        source = open(app.__file__, encoding="utf-8").read()
        self.assertIn('LEFT JOIN homework_submissions hs ON hs.homework_id=h.id AND hs.student_id=?', source)
        self.assertIn('hs.teacher_comment', source)

    def test_homework_status_labels_are_visible(self):
        source = open(app.__file__, encoding="utf-8").read()
        self.assertIn("Отправлено на проверку", source)
        self.assertIn("Проверено учителем", source)
        self.assertIn("Нужно доработать", source)
        self.assertIn("Не выполнено", source)


if __name__ == "__main__":
    unittest.main()
