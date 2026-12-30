import unittest
from pathlib import Path

class WeeklyScheduleUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(__file__).resolve().parents[1].joinpath('app.py').read_text(encoding='utf-8')

    def test_schedule_uses_mobile_lesson_cards(self):
        self.assertIn('schedule-lesson', self.source)
        self.assertIn('schedule-number', self.source)
        self.assertIn('schedule-today', self.source)

    def test_schedule_escapes_dynamic_fields(self):
        self.assertIn('escapeHtml(x.subject)', self.source)
        self.assertIn('escapeHtml(x.teacher)', self.source)
        self.assertIn('escapeHtml(x.room)', self.source)

if __name__ == '__main__':
    unittest.main()