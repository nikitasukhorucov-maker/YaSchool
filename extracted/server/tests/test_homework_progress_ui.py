import unittest
from pathlib import Path
import app


class HomeworkProgressUiTests(unittest.TestCase):
    def test_academic_homework_includes_submission_state(self):
        source = Path(app.__file__).read_text(encoding="utf-8")
        self.assertIn("hs.status submission_status", source)
        self.assertIn('LEFT JOIN homework_submissions hs ON hs.homework_id=h.id AND hs.student_id=?', source)
        self.assertIn('hs.teacher_comment', source)

    def test_homework_status_labels_are_visible(self):
        source = Path(app.__file__).read_text(encoding="utf-8")
        self.assertIn("Отправлено на проверку", source)
        self.assertIn("Проверено учителем", source)
        self.assertIn("Нужно доработать", source)
        self.assertIn("Не выполнено", source)


if __name__ == "__main__":
    unittest.main()
