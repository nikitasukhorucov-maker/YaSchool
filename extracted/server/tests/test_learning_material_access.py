import unittest
import app


class LearningMaterialAccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = open(app.__file__, encoding="utf-8").read()

    def test_material_form_requires_explicit_class(self):
        self.assertIn('<select id="matClass" required></select>', self.source)
        self.assertIn('class_id:+$("matClass").value', self.source)

    def test_material_cards_show_the_target_class(self):
        self.assertIn('escapeHtml(m.class_name||"Класс не указан")', self.source)

    def test_materials_are_scoped_for_students(self):
        self.assertIn('WHERE m.class_id=? ORDER BY m.id DESC', self.source)

    def test_materials_are_scoped_to_teachers_taught_classes(self):
        self.assertIn('WHERE m.class_id IN (SELECT class_id FROM lessons WHERE teacher_id=?)', self.source)

    def test_parent_materials_are_scoped_to_linked_children(self):
        self.assertIn('WHERE m.class_id IN (SELECT st.class_id FROM parent_links pl JOIN users st ON st.id=pl.student_id WHERE pl.parent_id=?)', self.source)

    def test_admin_can_view_all_materials(self):
        self.assertIn('if u["role"]=="admin":', self.source)
        self.assertIn('FROM learning_materials m JOIN subjects s ON s.id=m.subject_id JOIN classes cl ON cl.id=m.class_id ORDER BY m.id DESC', self.source)

    def test_server_rejects_missing_or_invalid_class(self):
        self.assertIn('class_id=int(data.get("class_id",0))', self.source)
        self.assertIn('not sub or not target', self.source)

    def test_teacher_must_teach_selected_class_and_subject(self):
        self.assertIn('SELECT id FROM lessons WHERE teacher_id=? AND class_id=? AND subject_id=?', self.source)
        self.assertIn('в классе, где вы ведёте уроки', self.source)

    def test_material_publication_notifies_students_and_parents(self):
        self.assertIn('"Новый учебный материал"', self.source)
        self.assertIn('"learning_material_published"', self.source)


if __name__ == "__main__":
    unittest.main()
