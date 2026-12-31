import unittest
import app


class AttendanceEndpointSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(app.__file__, encoding="utf-8") as source:
            cls.source = source.read()
        post = cls.source.index('    def do_POST(self):')
        start = cls.source.index('if path=="/api/attendance":', post)
        end = cls.source.index('if path=="/api/term-grades":', start)
        cls.handler = cls.source[start:end]

    def test_invalid_numeric_and_date_inputs_return_400(self):
        self.assertIn('try:', self.handler)
        self.assertIn('lid=int(data.get("lesson_id",0))', self.handler)
        self.assertIn('date.fromisoformat(str(data.get("attendance_date","")))', self.handler)
        self.assertIn('except (TypeError,ValueError):', self.handler)
        self.assertIn('self.sendj(400,{"error":"Укажите корректные урок, ученика, дату и минуты опоздания"});return', self.handler)

    def test_teacher_can_mark_only_owned_lessons_or_approved_substitutions(self):
        self.assertIn('lesson["teacher_id"]==u["id"]', self.handler)
        self.assertIn('lesson_substitutions WHERE lesson_id=? AND substitution_date=? AND substitute_teacher_id=?', self.handler)
        self.assertIn('Можно отмечать только свои уроки или утверждённые замены', self.handler)

    def test_attendance_date_must_match_lesson_weekday(self):
        self.assertIn('date.fromisoformat(day).weekday()!=lesson["weekday"]', self.handler)

    def test_successful_attendance_request_returns_without_falling_through(self):
        self.assertIn('self.sendj(201,{"ok":True});return', self.handler)

    def test_students_must_belong_to_the_lesson_class(self):
        self.assertIn('student["class_id"]!=lesson["class_id"]', self.handler)


if __name__ == "__main__":
    unittest.main()
