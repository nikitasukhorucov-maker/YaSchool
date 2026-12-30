import unittest

import app


class SessionAndNavigationUiTests(unittest.TestCase):
    def test_expired_session_returns_user_to_login(self):
        self.assertIn('r.status===401&&token&&me', app.PAGE)
        self.assertIn('Сеанс завершён. Войдите снова.', app.PAGE)
        self.assertIn('localStorage.removeItem("yaschool-auth-token")', app.PAGE)

    def test_profile_and_role_sections_load_when_opened(self):
        self.assertIn('if(id==="settings")loadProfile()', app.PAGE)
        self.assertIn('if(id==="attendance")loadAttendance()', app.PAGE)
        self.assertIn('if(id==="reports")loadReports()', app.PAGE)
        self.assertIn('await loadProfile()', app.PAGE)

    def test_api_handles_non_json_error_responses(self):
        self.assertIn('Сервер вернул некорректный ответ', app.PAGE)


if __name__ == "__main__":
    unittest.main()
