import unittest
import app


class AssessmentIntegerValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(app.__file__, encoding="utf-8") as source:
            cls.source = source.read()

    def test_correct_option_index_requires_real_integer(self):
        self.assertIn('type(ci) is not int or ci<0 or ci>=len(opts)', self.source)

    def test_submitted_answers_require_real_integers(self):
        self.assertIn('type(x) is not int or x<0 or x>=len(q["options"])', self.source)


if __name__ == "__main__":
    unittest.main()
