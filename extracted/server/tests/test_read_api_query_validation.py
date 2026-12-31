import unittest
import app


class ReadApiQueryValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(app.__file__, encoding="utf-8") as source:
            cls.source = source.read()

    def block(self, start, end):
        get = self.source.index('    def do_GET(self):')
        a = self.source.index(start, get)
        b = self.source.index(end, a)
        return self.source[a:b]

    def test_attendance_rejects_non_numeric_lesson_id(self):
        block = self.block('elif path=="/api/attendance":', 'elif path=="/api/reports":')
        self.assertIn('except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный номер урока"});return', block)

    def test_assessment_attempts_reject_non_numeric_id(self):
        block = self.block('elif path=="/api/assessments/attempts":', 'elif path=="/api/analytics":')
        self.assertIn('Некорректный идентификатор теста', block)

    def test_analytics_rejects_non_numeric_class_id(self):
        block = self.block('elif path=="/api/analytics":', 'elif path=="/api/profile":')
        self.assertIn('Некорректный идентификатор класса', block)


if __name__ == "__main__":
    unittest.main()
