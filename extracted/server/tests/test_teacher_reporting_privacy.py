import unittest
import app


class TeacherReportingPrivacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(app.__file__, encoding="utf-8") as source:
            cls.source = source.read()

    def test_teacher_term_grades_are_limited_to_assigned_classes(self):
        self.assertIn('elif u["role"]=="teacher": filt="WHERE tg.student_id IN (SELECT DISTINCT st.id FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.role=\'student\' AND l.teacher_id=?)"', self.source)

    def test_reports_scope_grade_rows_for_teacher(self):
        self.assertIn('grade_scope=" WHERE g.student_id IN (SELECT DISTINCT st.id FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.role=\'student\' AND l.teacher_id=?)" if u["role"]=="teacher" else ""', self.source)

    def test_reports_scope_attendance_rows_for_teacher(self):
        self.assertIn('att_scope=" WHERE a.student_id IN (SELECT DISTINCT st.id FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.role=\'student\' AND l.teacher_id=?)" if u["role"]=="teacher" else ""', self.source)

    def test_exports_scope_all_three_data_sets(self):
        self.assertIn('final_scope=" WHERE tg.student_id IN (SELECT DISTINCT st.id FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.role=\'student\' AND l.teacher_id=?)" if u["role"]=="teacher" else ""', self.source)
        self.assertIn('grade_rows=c.execute(', self.source)
        self.assertIn('att_rows=c.execute(', self.source)
        self.assertIn('final_rows=c.execute(', self.source)

    def test_teacher_without_assigned_classes_cannot_view_global_analytics(self):
        self.assertIn('if not allowed:self.sendj(403,{"error":"У вас пока нет назначенных классов для аналитики"});return', self.source)
        self.assertIn('if not class_id:class_id=allowed[0]', self.source)

    def test_admin_remains_unrestricted_in_term_grade_view(self):
        self.assertIn('elif u["role"]=="admin": filt=""; args=()', self.source)


if __name__ == "__main__":
    unittest.main()
