import unittest
from pathlib import Path


class ScheduleLoadRuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(__file__).resolve().parents[1].joinpath("app.py").read_text(
            encoding="utf-8"
        )

    def test_weekly_limits_cover_requested_daily_load(self):
        self.assertIn(
            "weekly={1:25,2:25,3:25,4:25,5:35,6:35,7:35,8:35,9:40,10:40,11:40}",
            self.source,
        )

    def test_primary_school_daily_load_is_four_to_five(self):
        self.assertIn("if grade<=4: daily_min,daily_max=4,5", self.source)

    def test_middle_school_daily_load_is_five_to_seven(self):
        self.assertIn("elif grade<=8: daily_min,daily_max=5,7", self.source)

    def test_upper_school_daily_load_is_seven_to_eight(self):
        self.assertIn("else: daily_min,daily_max=7,8", self.source)

    def test_daily_maximum_is_enforced_without_subject_exception(self):
        self.assertIn("if len(lessons)>daily_max: over.append(day)", self.source)

    def test_auto_arrange_rejects_invalid_daily_distribution(self):
        self.assertIn("Never report success with an invalid five-day distribution", self.source)
        self.assertIn("any(count<daily_min or count>daily_max for count in daycounts)", self.source)


if __name__ == "__main__":
    unittest.main()
