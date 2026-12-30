import unittest
import app


class CalendarInteractionUiTests(unittest.TestCase):
    def test_calendar_days_are_clickable_and_keyboard_accessible(self):
        source = open(app.__file__, encoding="utf-8").read()
        self.assertIn('role="button" tabindex="0"', source)
        self.assertIn('aria-pressed="${ds===selectedCalendarDate}"', source)
        self.assertIn('selectCalendarDay(&quot;${ds}&quot;)', source)
        self.assertIn('event.key===&quot;Enter&quot;', source)


if __name__ == "__main__":
    unittest.main()
