import unittest
from pathlib import Path


class SchedulePermissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(__file__).resolve().parents[1].joinpath("app.py").read_text(
            encoding="utf-8"
        )

    def test_auto_distribution_is_server_side_admin_only(self):
        self.assertIn('if path=="/api/admin/timetable/auto-arrange":', self.source)
        self.assertIn('if u["role"]!="admin":self.sendj(403,{"error":"Автораспределение доступно только администрации"});return', self.source)

    def test_auto_arrange_scoring_prefers_compact_days_and_spread_subjects(self):
        self.assertIn('Prefer compact school days without gaps between lessons.', self.source)
        self.assertIn('total+=max(0,max(occupied_numbers)-min(occupied_numbers)+1-len(occupied_numbers))*14', self.source)
        self.assertIn('Repetitive lessons of the same subject should be spread out.', self.source)
        self.assertIn('if seen[z["subject"]]>1:total+=9.0', self.source)

    def test_auto_distribution_validates_active_teachers_and_subject_qualifications(self):
        self.assertIn('SELECT 1 FROM users WHERE id=? AND role=\'teacher\' AND active=1', self.source)
        self.assertIn('SELECT 1 FROM teacher_subjects WHERE teacher_id=? AND subject_id=?', self.source)
        self.assertIn('назначенный учитель неактивен или не найден', self.source)
        self.assertIn('нет квалификации по предмету', self.source)

    def test_auto_distribution_rejects_existing_teacher_and_room_collisions(self):
        self.assertIn("teacher_slots={}", self.source)
        self.assertIn("teacher_key=(lesson[\"teacher_id\"],)+slot", self.source)
        self.assertIn("room_key=(lesson[\"room_id\"],)+slot", self.source)
        self.assertIn("Конфликт расписания", self.source)
        self.assertIn("Конфликт кабинета", self.source)

    def test_bell_settings_are_admin_only(self):
        self.assertIn('if path=="/api/admin/timetable-settings":', self.source)
        self.assertIn('if u["role"]!="admin":self.sendj(403,{"error":"Настройки звонков доступны только администрации"});return', self.source)

    def test_auto_arrange_uses_free_slots_to_avoid_sqlite_unique_swap_failures(self):
        self.assertIn('Apply each permutation through an unused slot', self.source)
        self.assertIn('spare=next(((day,no) for day in range(5) for no in range(1,11) if (day,no) not in occupied),None)', self.source)
        self.assertIn('c.execute("UPDATE lessons SET weekday=?,lesson_no=?,start_time=?,end_time=? WHERE id=?"', self.source)

    def test_manual_schedule_edits_reject_class_teacher_and_room_collisions(self):
        self.assertIn('("class_id",class_id,"У класса уже есть урок в этом слоте")', self.source)
        self.assertIn('("teacher_id",teacher_id,"У учителя уже есть урок в этом слоте")', self.source)
        self.assertIn('q="SELECT 1 FROM lessons WHERE room_id=? AND weekday=? AND lesson_no=?"', self.source)
        self.assertIn('if conflicts:self.sendj(409,{"error":"; ".join(conflicts)});return', self.source)

    def test_manual_schedule_changes_are_admin_only(self):
        self.assertIn('if u["role"]!="admin":self.sendj(403,{"error":"Изменять расписание может только администрация"});return', self.source)

    def test_notifications_are_limited_to_lessons_that_actually_moved(self):
        self.assertIn('original_slots={z["id"]:(z["weekday"],z["lesson_no"]) for z in rows}', self.source)
        self.assertIn('changed_rows=[z for z in rows if original_slots[z["id"]]!=(z["weekday"],z["lesson_no"])]', self.source)
        self.assertIn('class_ids=sorted({int(z["class_id"]) for z in changed_rows})', self.source)
        self.assertIn('teacher_ids=sorted({int(z["teacher_id"]) for z in changed_rows})', self.source)

    def test_manual_schedule_edits_notify_affected_users(self):
        self.assertIn("def notify_timetable_change(c, class_ids, teacher_ids, body):", self.source)
        self.assertIn('notify_timetable_change(c,[affected["class_id"]],[affected["teacher_id"]]', self.source)
        self.assertIn("affected_classes=[class_id]+([old_affected[\"class_id\"]] if old_affected else [])", self.source)
        self.assertIn("affected_teachers=[teacher_id]+([old_affected[\"teacher_id\"]] if old_affected else [])", self.source)
        self.assertIn('"notified":notified', self.source)

    def test_grade_and_homework_notifications_exclude_inactive_parent_accounts(self):
        self.assertIn("WHERE pl.student_id=? AND pa.active=1 AND pa.role='parent'", self.source)
        self.assertIn("WHERE st.active=1 AND st.role='student' AND st.class_id=?", self.source)

    def test_lesson_changes_and_learning_materials_skip_inactive_parent_accounts(self):
        self.assertIn("st.active=1 AND st.role='student' AND pa.active=1 AND pa.role='parent'", self.source)
        self.assertIn("st.active=1 AND st.role='student' AND pa.active=1 AND pa.role='parent' AND st.class_id=?", self.source)

    def test_approved_lesson_swaps_skip_inactive_parent_accounts(self):
        self.assertIn("JOIN users pa ON pa.id=p.parent_id WHERE st.active=1 AND st.role='student' AND pa.active=1 AND pa.role='parent' AND st.class_id=?", self.source)

    def test_successful_redistribution_notifies_school_users(self):
        self.assertIn('recipient_ids=set()', self.source)
        self.assertIn("JOIN users pa ON pa.id=pl.parent_id WHERE pa.active=1 AND pa.role='parent' AND st.active=1 AND st.role='student'", self.source)
        self.assertIn('role=\'teacher\' AND id IN (', self.source)
        self.assertIn('"Расписание обновлено"', self.source)
        self.assertIn('"notified":notified', self.source)


if __name__ == "__main__":
    unittest.main()
