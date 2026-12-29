import unittest

import app


class RegistrationUiTests(unittest.TestCase):
    def test_registration_explains_immediate_teacher_access(self):
        self.assertIn(
            "Учителя получают доступ сразу. Ученики и родители — после одобрения учителя.",
            app.PAGE,
        )
        self.assertIn("Создать аккаунт / отправить заявку", app.PAGE)


if __name__ == "__main__":
    unittest.main()
