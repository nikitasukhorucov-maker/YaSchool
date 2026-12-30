import unittest
from pathlib import Path
import app


class CalendarInteractionUiTests(unittest.TestCase):
    def test_calendar_days_are_clickable_and_keyboard_accessible(self):
        source = Path(app.__file__).read_text(encoding="utf-8")
        self.assertIn('role="button" tabindex="0"', source)
        self.assertIn('aria-pressed="${ds===selectedCalendarDate}"', source)
        self.assertIn('selectCalendarDay(&quot;${ds}&quot;)', source)
        self.assertIn('event.key===&quot;Enter&quot;', source)


if __name__ == "__main__":
    unittest.main()
