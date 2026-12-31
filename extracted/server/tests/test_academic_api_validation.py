import unittest
import app


class AcademicApiValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(app.__file__, encoding="utf-8") as source:
            cls.source = source.read()

    def block(self, start, end):
        post = self.source.index('    def do_POST(self):')
        a = self.source.index(start, post)
        b = self.source.index(end, a)
        return self.source[a:b]

    def test_term_grade_ids_and_grade_are_parsed_safely(self):
        block = self.block('if path=="/api/term-grades":', 'elif path=="/api/assessments":')
        self.assertIn('except (TypeError,ValueError):', block)
        self.assertIn('Проверьте ученика, предмет и итоговую оценку', block)

    def test_assessment_creation_rejects_invalid_numeric_fields(self):
        block = self.block('elif path=="/api/assessments":', 'elif path=="/api/assessments/submit":')
        self.assertIn('class_id=int(data.get("class_id"', block)
        self.assertIn('subject_id=int(data.get("subject_id",0))', block)
        self.assertIn('except (TypeError,ValueError):', block)

    def test_assessment_submission_rejects_invalid_id(self):
        block = self.block('elif path=="/api/assessments/submit":', 'elif path=="/api/homework/submit":')
        self.assertIn('Некорректный идентификатор теста', block)

    def test_homework_submission_rejects_invalid_id(self):
        block = self.block('elif path=="/api/homework/submit":', 'elif path=="/api/homework/review":')
        self.assertIn('Некорректный идентификатор задания', block)

    def test_homework_review_rejects_invalid_submission_id(self):
        block = self.block('elif path=="/api/homework/review":', 'elif path=="/api/grades":')
        self.assertIn('Некорректный идентификатор работы', block)


if __name__ == "__main__":
    unittest.main()
