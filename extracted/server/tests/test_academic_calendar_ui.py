import unittest
from pathlib import Path


class AcademicCalendarUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(__file__).resolve().parents[1].joinpath('app.py').read_text(encoding='utf-8')

    def test_diary_has_summary_and_subject_averages(self):
        self.assertIn('academic-summary', self.source)
        self.assertIn('Средний балл', self.source)
        self.assertIn('Успеваемость по предметам', self.source)
        self.assertIn('Последние оценки', self.source)

    def test_homework_status_and_teacher_comment_are_rendered(self):
        self.assertIn('Проверено учителем', self.source)
        self.assertIn('Нужно доработать', self.source)
        self.assertIn('Комментарий учителя:', self.source)

    def test_calendar_day_selection_filters_events(self):
        self.assertIn('function selectCalendarDay(date)', self.source)
        self.assertIn('selectedCalendarDate?d.rows.filter', self.source)
        self.assertIn('selected', self.source)


if __name__ == '__main__':
    unittest.main()