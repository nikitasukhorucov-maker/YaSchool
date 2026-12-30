import unittest

import app


class DiaryFilterUiTests(unittest.TestCase):
    def test_diary_has_accessible_grade_filters(self):
        self.assertIn('id="gradeSearch"', app.PAGE)
        self.assertIn('id="gradeDateFrom"', app.PAGE)
        self.assertIn('id="gradeDateTo"', app.PAGE)
        self.assertIn('aria-label="Поиск оценок по предмету или комментарию"', app.PAGE)

    def test_grade_filtering_is_applied_to_cards_and_subject_table(self):
        self.assertIn('function renderAcademic(d)', app.PAGE)
        self.assertIn('visibleGrades', app.PAGE)
        self.assertIn('visibleAverages', app.PAGE)
        self.assertIn('function clearGradeFilters()', app.PAGE)

    def test_filter_values_are_escaped_before_rendering(self):
        self.assertIn('escapeHtml(g.subject)', app.PAGE)
        self.assertIn('escapeHtml(g.comment)', app.PAGE)


if __name__ == "__main__":
    unittest.main()
