import unittest

import app


class DashboardUiTests(unittest.TestCase):
    def test_dashboard_has_core_school_shortcuts(self):
        for tab in ("schedule", "diary", "calendar", "notifications"):
            with self.subTest(tab=tab):
                self.assertIn(f'data-tab="{tab}"', app.PAGE)
                self.assertIn(f'openYaTab(\'{tab}\')', app.PAGE)

    def test_dashboard_shows_events_and_notifications(self):
        self.assertIn('id="dashboardEvents"', app.PAGE)
        self.assertIn('id="dashboardNotifications"', app.PAGE)
        self.assertIn('async function loadDashboard()', app.PAGE)
        self.assertIn('/api/events?from=', app.PAGE)
        self.assertIn('/api/notifications', app.PAGE)

    def test_dashboard_is_loaded_after_login_and_when_opened(self):
        self.assertIn('if(b.dataset.tab==="dashboard")loadDashboard()', app.PAGE)
        self.assertIn('await refresh()', app.PAGE)

    def test_dashboard_cards_have_accessible_action_buttons(self):
        self.assertIn('aria-label="Основная навигация"', app.PAGE)
        self.assertIn('title="Главная"', app.PAGE)


if __name__ == "__main__":
    unittest.main()
