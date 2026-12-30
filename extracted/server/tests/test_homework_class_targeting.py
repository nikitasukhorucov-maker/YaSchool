import unittest
from pathlib import Path
import app


class HomeworkClassTargetingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(app.__file__).read_text(encoding="utf-8")

    def test_teacher_and_admin_receive_class_choices(self):
        self.assertIn('SELECT DISTINCT cl.id,cl.name FROM classes cl JOIN lessons l ON l.class_id=cl.id WHERE l.teacher_id=?', self.source)
        self.assertIn('SELECT id,name FROM classes ORDER BY name', self.source)

    def test_homework_form_requires_explicit_class(self):
        self.assertIn('<select id="hwClass" required></select>', self.source)
        self.assertIn('class_id:+$("hwClass").value', self.source)

    def test_server_does_not_fall_back_to_demo_class(self):
        self.assertNotIn("class_id=u[\"class_id\"] or c.execute(\"SELECT id FROM classes WHERE name='9А'\")", self.source)
        self.assertIn('class_id=int(data.get("class_id",0))', self.source)

    def test_teacher_must_teach_subject_in_selected_class(self):
        self.assertIn('SELECT id FROM lessons WHERE teacher_id=? AND class_id=? AND subject_id=?', self.source)
        self.assertIn('в классе, где ведёте уроки', self.source)

    def test_homework_publication_notifies_students_and_parents(self):
        self.assertIn('role=\'student\' AND class_id=?', self.source)
        self.assertIn('role=\'parent\' AND id IN (SELECT pl.parent_id', self.source)
        self.assertIn('"Новое домашнее задание"', self.source)
        self.assertIn('"homework_published"', self.source)


if __name__ == "__main__":
    unittest.main()
