# Единый набор тестов YaSchool 20.0

# Объединено из test_account_settings.py
"""Integration tests for profile security and notification read state."""
import json, sqlite3, tempfile, threading, unittest
from pathlib import Path
from urllib.request import Request, urlopen
import app

# Demo fixtures are enabled only inside the automated test process.
app.DEMO_MODE = True

class DatabaseConnectionLifecycleTests(unittest.TestCase):
    def test_connection_closes_after_context_manager(self):
        connection = app.conn()
        with connection:
            connection.execute("SELECT 1").fetchone()
        with self.assertRaises(sqlite3.ProgrammingError):
            connection.execute("SELECT 1")


class RequestValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.old_db = app.DB
        app.DB = Path(cls.tmp.name) / "request-validation.db"
        app.init_db()
        cls.server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        app.DB = cls.old_db
        cls.tmp.cleanup()

    def setUp(self):
        app.LOGIN_FAILURES.clear()

    def post_raw(self, body, content_type="application/json"):
        from urllib.error import HTTPError
        request = Request(self.base + "/api/login", data=body, headers={"Content-Type": content_type}, method="POST")
        try:
            with urlopen(request) as response:
                return response.status
        except HTTPError as error:
            return error.code

    def test_rejects_non_json_content_type(self):
        self.assertEqual(self.post_raw(b"{}", "text/plain"), 400)

    def test_rejects_json_array_instead_of_object(self):
        self.assertEqual(self.post_raw(b"[]"), 400)

    def test_rejects_oversized_request_body(self):
        self.assertEqual(self.post_raw(b" " * (app.MAX_REQUEST_BODY_BYTES + 1)), 400)

    def test_accepts_valid_json_object_and_returns_auth_error(self):
        self.assertEqual(self.post_raw(b'{"username":"missing","password":"wrong"}'), 401)

    def test_health_endpoint_checks_database(self):
        with urlopen(self.base + "/healthz") as response:
            payload = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(payload["service"], "yaschool")

    def test_database_uses_wal_and_busy_timeout(self):
        with app.conn() as connection:
            mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
            timeout = connection.execute("PRAGMA busy_timeout").fetchone()[0]
        self.assertEqual(str(mode).lower(), "wal")
        self.assertEqual(timeout, 5000)

    def test_json_responses_have_no_store_and_nosniff_headers(self):
        request = Request(self.base + "/healthz")
        with urlopen(request) as response:
            self.assertEqual(response.headers.get("Cache-Control"), "no-store")
            self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")


class AccountSettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.old_db=app.DB; app.DB=Path(cls.tmp.name)/'settings.db'; app.SESSIONS.clear(); app.init_db()
        cls.server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler); cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start(); cls.base=f'http://127.0.0.1:{cls.server.server_port}'
        cls.token=cls.call('POST','/api/login',{'username':'student1','password':'school123'})['token']
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); app.DB=cls.old_db; app.SESSIONS.clear(); cls.tmp.cleanup()
    @classmethod
    def call(cls,method,path,data=None,token=None):
        body=None if data is None else json.dumps(data).encode(); headers={'Content-Type':'application/json'}
        if token: headers['Authorization']='Bearer '+token
        req=Request(cls.base+path,data=body,headers=headers,method=method)
        with urlopen(req) as r:return json.loads(r.read())
    def test_profile_only_exposes_safe_account_fields(self):
        d=self.call('GET','/api/profile',token=self.token)
        self.assertEqual(d['username'],'student1'); self.assertEqual(d['role'],'student')
        self.assertNotIn('password_hash',d)
    def test_password_change_requires_current_password_and_revokes_other_sessions(self):
        second=self.call('POST','/api/login',{'username':'student1','password':'school123'})['token']
        with self.assertRaises(Exception): self.call('POST','/api/profile/password',{'current_password':'wrongpass','new_password':'newpassword123'},self.token)
        self.call('POST','/api/profile/password',{'current_password':'school123','new_password':'newpassword123'},self.token)
        # The session used to change the password remains valid; all other sessions are revoked.
        self.assertEqual(self.call('GET','/api/me',token=self.token)['user']['username'],'student1')
        with self.assertRaises(Exception): self.call('GET','/api/me',token=second)
        new=self.call('POST','/api/login',{'username':'student1','password':'newpassword123'})
        self.assertTrue(new['token'])
    def test_notification_read_is_scoped_to_current_user(self):
        with app.conn() as c:
            uid=c.execute("SELECT id FROM users WHERE username='student1'").fetchone()[0]
            c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",(uid,'Тест','Сообщение','2026-12-28T12:00:00'))
        self.assertEqual(self.call('GET','/api/notifications',token=self.token)['unread'],1)
        self.call('POST','/api/notifications/read',{},self.token)
        self.assertEqual(self.call('GET','/api/notifications',token=self.token)['unread'],0)

    def test_notifications_can_be_filtered_and_marked_individually(self):
        baseline=self.call('GET','/api/notifications',token=self.token)
        with app.conn() as c:
            uid=c.execute("SELECT id FROM users WHERE username='student1'").fetchone()[0]
            c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",(uid,'Первое','Текст 1','2026-12-28T12:00:00'))
            first=c.execute("SELECT last_insert_rowid()").fetchone()[0]
            c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",(uid,'Второе','Текст 2','2026-12-28T12:01:00'))
            second=c.execute("SELECT last_insert_rowid()").fetchone()[0]
        all_rows=self.call('GET','/api/notifications',token=self.token)
        self.assertEqual(all_rows['unread'],baseline['unread']+2)
        self.assertEqual(all_rows['total'],baseline['total']+2)
        self.assertTrue({first,second}.issubset({x['id'] for x in all_rows['rows']}))
        self.call('POST','/api/notifications/read',{'notification_id':first},self.token)
        unread=self.call('GET','/api/notifications?unread=1',token=self.token)
        self.assertEqual([x['id'] for x in unread['rows']],[second])
        self.assertEqual(unread['unread'],baseline['unread']+1)

    def test_user_cannot_mark_another_users_notification_read(self):
        with app.conn() as c:
            other=c.execute("SELECT id FROM users WHERE username='student2'").fetchone()[0]
            c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",(other,'Чужое','Не для меня','2026-12-28T12:00:00'))
            notification_id=c.execute("SELECT last_insert_rowid()").fetchone()[0]
        from urllib.error import HTTPError
        with self.assertRaises(HTTPError) as err:
            self.call('POST','/api/notifications/read',{'notification_id':notification_id},self.token)
        self.assertEqual(err.exception.code,404)
        with app.conn() as c:
            self.assertEqual(c.execute("SELECT is_read FROM notifications WHERE id=?",(notification_id,)).fetchone()[0],0)




# Объединено из test_assessments.py
"""Tests for quizzes, attempt limits, answer privacy and analytics."""
import json, tempfile, threading, unittest
from pathlib import Path
from urllib.request import Request, urlopen
import app

class AssessmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.old_db=app.DB; app.DB=Path(cls.tmp.name)/'tests.db'; app.SESSIONS.clear(); app.init_db()
        cls.server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler); cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start(); cls.base=f'http://127.0.0.1:{cls.server.server_port}'
        cls.student=cls.login('student1'); cls.teacher=cls.login('teacher1'); cls.parent=cls.login('parent1')
        with app.conn() as c:
            cls.class_id=c.execute("SELECT class_id FROM users WHERE username='student1'").fetchone()[0]
            cls.subject_id=c.execute("SELECT id FROM subjects WHERE name='Математика'").fetchone()[0]
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); app.DB=cls.old_db; app.SESSIONS.clear(); cls.tmp.cleanup()
    @classmethod
    def call(cls,method,path,data=None,token=None):
        body=None if data is None else json.dumps(data,ensure_ascii=False).encode(); headers={'Content-Type':'application/json'}
        if token: headers['Authorization']='Bearer '+token
        req=Request(cls.base+path,data=body,headers=headers,method=method)
        with urlopen(req) as r:return json.loads(r.read())
    @classmethod
    def login(cls,name):return cls.call('POST','/api/login',{'username':name,'password':'school123'})['token']
    def create(self,max_attempts=1):
        return self.call('POST','/api/assessments',{'title':'Проверка знаний','description':'Тест','class_id':self.class_id,'subject_id':self.subject_id,'max_attempts':max_attempts,'questions':[{'text':'Сколько будет 2+2?','options':['3','4','5'],'correct_index':1},{'text':'Столица Франции?','options':['Париж','Рим'],'correct_index':0}]},self.teacher)['assessment_id']
    def test_student_gets_questions_without_correct_answers(self):
        aid=self.create(); data=self.call('GET','/api/assessments',token=self.student); item=next(x for x in data['rows'] if x['id']==aid)
        self.assertNotIn('correct_index',item['questions'][0]); self.assertEqual(item['remaining_attempts'],1)
    def test_student_is_read_only_and_cannot_submit_assessment(self):
        aid=self.create()
        with self.assertRaises(Exception):
            self.call('POST','/api/assessments/submit',{'assessment_id':aid,'answers':[1,0]},self.student)
    def test_parent_cannot_create_or_view_assessments(self):
        with self.assertRaises(Exception):self.call('GET','/api/assessments',token=self.parent)
        with self.assertRaises(Exception):self.call('POST','/api/assessments',{'title':'x'},self.parent)
    def test_teacher_analytics_is_available(self):
        data=self.call('GET','/api/analytics',token=self.teacher)
        self.assertIn('students',data); self.assertIn('attendance',data); self.assertIn('subjects',data)




# Объединено из test_calendar_management.py
import json, tempfile, threading, unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import app

class CalendarManagementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.old_db=app.DB; app.DB=Path(cls.tmp.name)/"calendar.db"; app.SESSIONS.clear(); app.init_db()
        cls.server=app.ThreadingHTTPServer(("127.0.0.1",0),app.Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start()
        cls.base=f"http://127.0.0.1:{cls.server.server_port}"
        cls.tokens={n:cls.call("POST","/api/login",{"username":n,"password":"school123"})["token"] for n in ("admin1","teacher1","teacher2","student1")}
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); app.DB=cls.old_db; app.SESSIONS.clear(); cls.tmp.cleanup()
    @classmethod
    def call(cls,method,path,data=None,token=None):
        body=None if data is None else json.dumps(data).encode()
        headers={"Content-Type":"application/json"}
        if token: headers["Authorization"]="Bearer "+token
        req=Request(cls.base+path,data=body,headers=headers,method=method)
        try:
            with urlopen(req) as r:return {**json.loads(r.read()),"_status":r.status}
        except HTTPError as e:
            e.payload=json.loads(e.read()); raise
    def event(self,**changes):
        d={"action":"create","title":"Пробный экзамен","description":"Проверка календаря","event_date":"2027-03-15","event_type":"exam"};d.update(changes);return d
    def test_teacher_can_create_event_and_student_can_see_it(self):
        created=self.call("POST","/api/events",self.event(),self.tokens["teacher1"])
        self.assertEqual(created["_status"],201)
        rows=self.call("GET","/api/events",token=self.tokens["student1"])["rows"]
        self.assertTrue(any(x["id"]==created["event_id"] and x["event_type"]=="exam" for x in rows))
    def test_new_event_creates_notification_for_other_users(self):
        created=self.call("POST","/api/events",self.event(title="Уведомление о собрании"),self.tokens["teacher1"])
        notices=self.call("GET","/api/notifications",token=self.tokens["student1"])["rows"]
        self.assertTrue(any(x["title"]=="Новое событие в школьном календаре" and "Уведомление о собрании" in x["body"] for x in notices))
    def test_teacher_cannot_edit_another_teachers_event(self):
        created=self.call("POST","/api/events",self.event(),self.tokens["teacher1"])
        with self.assertRaises(HTTPError) as err:
            self.call("POST","/api/events",self.event(action="update",event_id=created["event_id"],title="Чужое изменение"),self.tokens["teacher2"])
        self.assertEqual(err.exception.code,403)
    def test_admin_can_update_and_delete_event(self):
        created=self.call("POST","/api/events",self.event(),self.tokens["teacher1"])
        updated=self.call("POST","/api/events",self.event(action="update",event_id=created["event_id"],title="Новая дата экзамена",event_date="2027-03-20"),self.tokens["admin1"])
        self.assertEqual(updated["_status"],200)
        rows=self.call("GET","/api/events?type=exam&from=2027-03-19",token=self.tokens["student1"])["rows"]
        self.assertTrue(any(x["id"]==created["event_id"] and x["title"]=="Новая дата экзамена" for x in rows))
        deleted=self.call("POST","/api/events",{"action":"delete","event_id":created["event_id"]},self.tokens["admin1"])
        self.assertEqual(deleted["_status"],200)
        rows=self.call("GET","/api/events",token=self.tokens["student1"])["rows"]
        self.assertFalse(any(x["id"]==created["event_id"] for x in rows))
    def test_invalid_event_date_is_rejected(self):
        with self.assertRaises(HTTPError) as err:
            self.call("POST","/api/events",self.event(event_date="не дата"),self.tokens["admin1"])
        self.assertEqual(err.exception.code,400)




# Объединено из test_homework_workflow.py
"""Integration tests for the homework submission/review flow.
Run from project directory: python -m unittest discover -s tests -v
"""
import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

import app


class HomeworkWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.old_db = app.DB
        app.DB = Path(cls.temp.name) / "test.db"
        app.SESSIONS.clear()
        app.init_db()
        cls.server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        cls.student = cls.login("student1")
        cls.teacher = cls.login("teacher1")
        with app.conn() as c:
            cls.homework_id = c.execute("SELECT id FROM homework ORDER BY id LIMIT 1").fetchone()[0]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        app.DB = cls.old_db
        app.SESSIONS.clear()
        cls.temp.cleanup()

    @classmethod
    def login(cls, username):
        result = cls.call("POST", "/api/login", {"username": username, "password": "school123"})
        return result["token"]

    @classmethod
    def call(cls, method, path, data=None, token=None):
        payload = None if data is None else json.dumps(data).encode()
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        req = Request(cls.base + path, data=payload, headers=headers, method=method)
        with urlopen(req) as response:
            return json.loads(response.read())

    def test_student_is_read_only_and_cannot_submit_homework(self):
        with self.assertRaises(Exception):
            self.call("POST", "/api/homework/submit", {
                "homework_id": self.homework_id, "answer": "Проверочный ответ"
            }, self.student)
        # Ученик по-прежнему может читать список своих работ.
        own = self.call("GET", "/api/homework/submissions", token=self.student)
        self.assertIn("rows", own)

    def test_teacher_cannot_submit_as_student(self):
        with self.assertRaises(Exception):
            self.call("POST", "/api/homework/submit", {
                "homework_id": self.homework_id, "answer": "Недопустимо"
            }, self.teacher)





# Объединено из test_interface.py
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "app.py"
SOURCE = APP.read_text(encoding="utf-8")

class InterfaceTests(unittest.TestCase):
    def test_russian_document_language(self):
        self.assertIn('<html lang="ru">', SOURCE)

    def test_dark_theme_and_light_theme_are_defined(self):
        self.assertIn(':root[data-theme="dark"]', SOURCE)
        self.assertIn('--surface:', SOURCE)

    def test_theme_can_be_changed_and_is_persisted(self):
        self.assertIn('function toggleTheme()', SOURCE)
        self.assertIn("localStorage.setItem('yaschool-theme'", SOURCE)
        self.assertIn("localStorage.getItem('yaschool-theme'", SOURCE)

    def test_calendar_management_controls_are_russian(self):
        self.assertIn('Изменить событие', SOURCE)
        self.assertIn('Контрольные и экзамены', SOURCE)
        self.assertIn('Отменить редактирование', SOURCE)

    def test_timetable_edit_controls_exist(self):
        self.assertIn('function editTimetableLesson(id)', SOURCE)
        self.assertIn("action==='update'", SOURCE)
    def test_theme_toggle_has_russian_labels(self):
        self.assertIn('Тёмный режим', SOURCE)
        self.assertIn('Светлый режим', SOURCE)

    def test_month_calendar_and_lesson_change_controls_are_russian(self):
        self.assertIn('calendarMonthGrid', SOURCE)
        self.assertIn('Предыдущий', SOURCE)
        self.assertIn('Следующий', SOURCE)
        self.assertIn('Оформить перенос урока', SOURCE)
        self.assertIn('/api/lesson-changes', SOURCE)




# Объединено из test_lesson_changes.py
import json, tempfile, threading, unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import app

class LessonChangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.old_db=app.DB; app.DB=Path(cls.tmp.name)/"changes.db"; app.SESSIONS.clear(); app.init_db()
        cls.server=app.ThreadingHTTPServer(("127.0.0.1",0),app.Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start()
        cls.base=f"http://127.0.0.1:{cls.server.server_port}"
        cls.tokens={n:cls.call("POST","/api/login",{"username":n,"password":"school123"})["token"] for n in ("admin1","teacher1","student1","parent1")}
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); app.DB=cls.old_db; app.SESSIONS.clear(); cls.tmp.cleanup()
    @classmethod
    def call(cls,method,path,data=None,token=None):
        body=None if data is None else json.dumps(data).encode()
        headers={"Content-Type":"application/json"}
        if token: headers["Authorization"]="Bearer "+token
        req=Request(cls.base+path,data=body,headers=headers,method=method)
        try:
            with urlopen(req) as r:return {**json.loads(r.read()),"_status":r.status}
        except HTTPError as e:
            e.payload=json.loads(e.read()); raise
    def test_admin_can_create_change_and_students_are_notified(self):
        with app.conn() as c: lesson=c.execute("SELECT id,weekday FROM lessons LIMIT 1").fetchone()
        old=f"2027-03-{15+lesson['weekday']:02d}"
        result=self.call("POST","/api/lesson-changes",{"action":"create","lesson_id":lesson['id'],"original_date":old,"new_date":"2027-03-25","note":"Школьное мероприятие"},self.tokens['admin1'])
        self.assertEqual(result['_status'],201)
        rows=self.call("GET","/api/lesson-changes",token=self.tokens['student1'])['rows']
        self.assertTrue(any(x['new_date']=="2027-03-25" for x in rows))
        notices=self.call("GET","/api/notifications",token=self.tokens['student1'])['rows']
        self.assertTrue(any(x['title']=="Изменение расписания" and "2027-03-25" in x['body'] for x in notices))
    def test_student_cannot_create_change(self):
        with app.conn() as c: lesson=c.execute("SELECT id,weekday FROM lessons LIMIT 1").fetchone()
        old=f"2027-03-{15+lesson['weekday']:02d}"
        with self.assertRaises(HTTPError) as err:self.call("POST","/api/lesson-changes",{"action":"create","lesson_id":lesson['id'],"original_date":old,"new_date":"2027-03-25"},self.tokens['student1'])
        self.assertEqual(err.exception.code,403)
    def test_original_date_must_match_weekday(self):
        with app.conn() as c: lesson=c.execute("SELECT id FROM lessons LIMIT 1").fetchone()
        with self.assertRaises(HTTPError) as err:self.call("POST","/api/lesson-changes",{"action":"create","lesson_id":lesson['id'],"original_date":"2027-03-14","new_date":"2027-03-25"},self.tokens['admin1'])
        self.assertEqual(err.exception.code,400)
    def test_duplicate_change_is_rejected(self):
        with app.conn() as c: lesson=c.execute("SELECT id,weekday FROM lessons LIMIT 1").fetchone()
        old=f"2027-04-{5+lesson['weekday']:02d}"; payload={"action":"create","lesson_id":lesson['id'],"original_date":old,"new_date":"2027-04-25"}
        self.call("POST","/api/lesson-changes",payload,self.tokens['admin1'])
        with self.assertRaises(HTTPError) as err:self.call("POST","/api/lesson-changes",payload,self.tokens['admin1'])
        self.assertEqual(err.exception.code,409)
    def test_admin_can_cancel_change(self):
        with app.conn() as c: lesson=c.execute("SELECT id,weekday FROM lessons LIMIT 1").fetchone()
        old=f"2027-05-{3+lesson['weekday']:02d}"
        self.call("POST","/api/lesson-changes",{"action":"create","lesson_id":lesson['id'],"original_date":old,"new_date":"2027-05-24"},self.tokens['admin1'])
        rows=self.call("GET","/api/lesson-changes",token=self.tokens['admin1'])['rows']; change=next(x for x in rows if x['new_date']=="2027-05-24")
        self.call("POST","/api/lesson-changes",{"action":"delete","change_id":change['id']},self.tokens['admin1'])
        rows=self.call("GET","/api/lesson-changes",token=self.tokens['admin1'])['rows']
        self.assertFalse(any(x['id']==change['id'] for x in rows))


    def test_moved_lesson_disappears_from_original_date_and_appears_on_new_date(self):
        with app.conn() as c:
            lesson=c.execute("SELECT id,weekday FROM lessons ORDER BY id LIMIT 1").fetchone()
        original=f"2027-06-{7+lesson['weekday']:02d}"
        destination="2027-06-20"
        self.call("POST","/api/lesson-changes",{
            "action":"create","lesson_id":lesson["id"],
            "original_date":original,"new_date":destination,
            "note":"Перенос для проверки расписания"
        },self.tokens["admin1"])
        original_rows=self.call("GET",f"/api/lessons?date={original}",token=self.tokens["student1"])["rows"]
        destination_rows=self.call("GET",f"/api/lessons?date={destination}",token=self.tokens["student1"])["rows"]
        self.assertFalse(any(row["id"]==lesson["id"] for row in original_rows))
        moved=next(row for row in destination_rows if row["id"]==lesson["id"])
        self.assertTrue(moved["is_moved"])
        self.assertEqual(moved["schedule_date"],destination)
        self.assertEqual(moved["change_note"],"Перенос для проверки расписания")

    def test_regular_lesson_is_still_on_its_weekday(self):
        with app.conn() as c:
            lesson=c.execute("SELECT id,weekday FROM lessons ORDER BY id LIMIT 1").fetchone()
        regular=f"2027-07-{5+lesson['weekday']:02d}"
        rows=self.call("GET",f"/api/lessons?date={regular}",token=self.tokens["student1"])["rows"]
        self.assertTrue(any(row["id"]==lesson["id"] and not row["is_moved"] for row in rows))




# Объединено из test_progress.py
\
"""Role-scoped student progress dashboard tests."""
import json, tempfile, threading, unittest
from pathlib import Path
from urllib.request import Request, urlopen
import app

class ProgressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.old_db=app.DB; app.DB=Path(cls.tmp.name)/"progress.db"; app.SESSIONS.clear(); app.init_db()
        cls.server=app.ThreadingHTTPServer(("127.0.0.1",0),app.Handler); cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start(); cls.base=f"http://127.0.0.1:{cls.server.server_port}"
        cls.tokens={n:cls.call("POST","/api/login",{"username":n,"password":"school123"})["token"] for n in ("student1","student2","teacher1","parent1","admin1")}
        with app.conn() as c:
            cls.sid=c.execute("SELECT id FROM users WHERE username='student1'").fetchone()[0]
            cls.sid2=c.execute("SELECT id FROM users WHERE username='student2'").fetchone()[0]
            c.execute("INSERT OR IGNORE INTO classes(name) VALUES('8Б')")
            other_class=c.execute("SELECT id FROM classes WHERE name='8Б'").fetchone()[0]
            c.execute("INSERT INTO users(username,full_name,role,class_id,password_hash,active) VALUES(?,?,?,?,?,1)",('student3','Третий Ученик','student',other_class,app.hash_pw('school123')))
            cls.sid3=c.execute("SELECT id FROM users WHERE username='student3'").fetchone()[0]
            cls.pid=c.execute("SELECT id FROM users WHERE username='parent1'").fetchone()[0]
            c.execute("INSERT OR IGNORE INTO parent_links(parent_id,student_id) VALUES(?,?)",(cls.pid,cls.sid))
            sub=c.execute("SELECT id FROM subjects LIMIT 1").fetchone()[0]
            tid=c.execute("SELECT id FROM users WHERE username='teacher1'").fetchone()[0]
            c.execute("INSERT INTO grades(student_id,teacher_id,subject_id,grade,created_at) VALUES(?,?,?,?,?)",(cls.sid,tid,sub,5,"2026-12-01T10:00:00"))
            c.commit()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); app.DB=cls.old_db; app.SESSIONS.clear(); cls.tmp.cleanup()
    @classmethod
    def call(cls,method,path,data=None,token=None):
        body=None if data is None else json.dumps(data).encode(); headers={"Content-Type":"application/json"}
        if token: headers["Authorization"]="Bearer "+token
        req=Request(cls.base+path,data=body,headers=headers,method=method)
        with urlopen(req) as r:return json.loads(r.read())
    def test_student_sees_only_own_progress(self):
        d=self.call("GET","/api/progress",token=self.tokens["student1"])
        self.assertEqual(d["student"]["id"],self.sid); self.assertGreater(d["overall_average"],0)
    def test_student_cannot_read_other_student(self):
        with self.assertRaises(Exception):self.call("GET",f"/api/progress?student_id={self.sid2}",token=self.tokens["student1"])
    def test_parent_sees_linked_child_only(self):
        d=self.call("GET","/api/progress",token=self.tokens["parent1"])
        self.assertEqual(d["student"]["id"],self.sid); self.assertEqual(len(d["children"]),1)
        with self.assertRaises(Exception):self.call("GET",f"/api/progress?student_id={self.sid2}",token=self.tokens["parent1"])
    def test_admin_can_select_student(self):
        d=self.call("GET",f"/api/progress?student_id={self.sid2}",token=self.tokens["admin1"])
        self.assertEqual(d["student"]["id"],self.sid2)
    def test_teacher_cannot_read_unassigned_student(self):
        with self.assertRaises(Exception):self.call("GET",f"/api/progress?student_id={self.sid3}",token=self.tokens["teacher1"])
    def test_progress_includes_monthly_grade_trend_and_term_comparison(self):
        with app.conn() as c:
            tid=c.execute("SELECT id FROM users WHERE username='teacher1'").fetchone()[0]
            subject=c.execute("SELECT id FROM subjects LIMIT 1").fetchone()[0]
            c.execute("INSERT INTO grades(student_id,teacher_id,subject_id,grade,created_at) VALUES(?,?,?,?,?)",(self.sid,tid,subject,3,"2026-11-15T10:00:00"))
            c.execute("INSERT INTO term_grades(student_id,subject_id,period,school_year,final_grade,created_by,created_at) VALUES(?,?,?,?,?,?,?)",(self.sid,subject,"1 четверть","2026/2027",4,tid,"2026-12-01T10:00:00"))
            c.commit()
        data=self.call("GET","/api/progress",token=self.tokens["student1"])
        self.assertEqual([x["month"] for x in data["grade_trend"]], ["2026-11","2026-12"])
        self.assertEqual(data["grade_trend"][0]["average"],3.0)
        self.assertEqual(data["term_comparison"][str(subject)][0]["grade"],4)
    def test_progress_trend_is_scoped_to_selected_student(self):
        data=self.call("GET",f"/api/progress?student_id={self.sid3}",token=self.tokens["admin1"])
        self.assertEqual(data["grade_trend"],[])
        self.assertEqual(data["term_comparison"],{})




# Объединено из test_timetable_admin.py
import json, tempfile, threading, unittest
from pathlib import Path
from urllib.request import Request, urlopen
import app

class TimetableAdminTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.old_db=app.DB; app.DB=Path(cls.tmp.name)/"timetable.db"; app.SESSIONS.clear(); app.init_db()
        cls.server=app.ThreadingHTTPServer(("127.0.0.1",0),app.Handler); cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start(); cls.base=f"http://127.0.0.1:{cls.server.server_port}"
        cls.tokens={n:cls.call("POST","/api/login",{"username":n,"password":"school123"})["token"] for n in ("admin1","teacher1","student1")}
        with app.conn() as c:
            cls.class9=c.execute("SELECT id FROM classes WHERE name='9А'").fetchone()[0]
            c.execute("INSERT OR IGNORE INTO classes(name) VALUES('10Б')"); cls.class10=c.execute("SELECT id FROM classes WHERE name='10Б'").fetchone()[0]
            cls.math=c.execute("SELECT id FROM subjects WHERE name='Математика'").fetchone()[0]
            cls.eng=c.execute("SELECT id FROM subjects WHERE name='Английский язык'").fetchone()[0]
            cls.t1=c.execute("SELECT id FROM users WHERE username='teacher1'").fetchone()[0]
            cls.t3=c.execute("SELECT id FROM users WHERE username='teacher3'").fetchone()[0]
            cls.room214=c.execute("SELECT id FROM rooms WHERE name='214'").fetchone()[0]
            cls.room108=c.execute("SELECT id FROM rooms WHERE name='108'").fetchone()[0]
            c.commit()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); app.DB=cls.old_db; app.SESSIONS.clear(); cls.tmp.cleanup()
    @classmethod
    def call(cls,method,path,data=None,token=None):
        body=None if data is None else json.dumps(data).encode(); headers={"Content-Type":"application/json"}
        if token: headers["Authorization"]="Bearer "+token
        req=Request(cls.base+path,data=body,headers=headers,method=method)
        with urlopen(req) as r:
            payload=json.loads(r.read());payload["_status"]=r.status;return payload
    def payload(self,**kw):
        d={"action":"create","class_id":self.class10,"subject_id":self.math,"teacher_id":self.t3,"room_id":self.room108,"weekday":0,"lesson_no":4,"start_time":"11:25","end_time":"12:10"};d.update(kw);return d
    def test_admin_can_create_valid_lesson(self):
        d=self.call("POST","/api/admin/lessons",self.payload(),self.tokens["admin1"])
        self.assertEqual(d["_status"],201);self.assertTrue(d["lesson_id"])
    def test_class_slot_conflict_rejected(self):
        with self.assertRaises(Exception):
            self.call("POST","/api/admin/lessons",self.payload(class_id=self.class9,lesson_no=1),self.tokens["admin1"])
    def test_teacher_conflict_rejected(self):
        with self.assertRaises(Exception):
            self.call("POST","/api/admin/lessons",self.payload(teacher_id=self.t1,subject_id=self.math,lesson_no=1),self.tokens["admin1"])
    def test_room_conflict_rejected(self):
        with self.assertRaises(Exception):
            self.call("POST","/api/admin/lessons",self.payload(room_id=self.room214),self.tokens["admin1"])
    def test_unqualified_teacher_rejected(self):
        with self.assertRaises(Exception):
            self.call("POST","/api/admin/lessons",self.payload(teacher_id=self.t1,subject_id=self.eng),self.tokens["admin1"])
    def test_timetable_api_returns_fields_needed_for_editing(self):
        d=self.call("GET","/api/admin/timetable",token=self.tokens["admin1"])
        self.assertIn("classes",d);self.assertIn("teachers",d)
        self.assertTrue(all(k in d["lessons"][0] for k in ("class_id","subject_id","teacher_id","room_id")))
    def test_admin_can_update_existing_lesson(self):
        created=self.call("POST","/api/admin/lessons",self.payload(weekday=4,lesson_no=10),self.tokens["admin1"])
        updated=self.call("POST","/api/admin/lessons",self.payload(action="update",lesson_id=created["lesson_id"],weekday=4,lesson_no=10,start_time="11:30",end_time="12:15"),self.tokens["admin1"])
        self.assertEqual(updated["_status"],200)
        with app.conn() as c:
            row=c.execute("SELECT start_time,end_time FROM lessons WHERE id=?",(created["lesson_id"],)).fetchone()
        self.assertEqual((row["start_time"],row["end_time"]),("11:30","12:15"))
    def test_non_admin_cannot_manage_timetable(self):
        with self.assertRaises(Exception):
            self.call("POST","/api/admin/lessons",self.payload(),self.tokens["teacher1"])
        with self.assertRaises(Exception):
            self.call("GET","/api/admin/timetable",token=self.tokens["student1"])
    def test_invalid_time_rejected(self):
        with self.assertRaises(Exception):
            self.call("POST","/api/admin/lessons",self.payload(start_time="12:30",end_time="11:00"),self.tokens["admin1"])




# Registration policy regression tests: teachers are activated immediately,
# while student and parent accounts still require teacher review.
class RegistrationApprovalPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.old_db = app.DB
        app.DB = Path(cls.tmp.name) / "registration-policy.db"
        app.SESSIONS.clear()
        app.REGISTRATION_ATTEMPTS.clear()
        app.init_db()
        cls.server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        app.DB = cls.old_db
        app.SESSIONS.clear()
        app.REGISTRATION_ATTEMPTS.clear()
        cls.tmp.cleanup()

    @classmethod
    def call(cls, method, path, data=None, token=None):
        body = None if data is None else json.dumps(data, ensure_ascii=False).encode()
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        req = Request(cls.base + path, data=body, headers=headers, method=method)
        with urlopen(req) as response:
            return json.loads(response.read())

    def setUp(self):
        app.REGISTRATION_ATTEMPTS.clear()

    def register(self, username, role, class_name="9А"):
        return self.call("POST", "/api/register-request", {
            "full_name": "Тестовый пользователь",
            "username": username,
            "password": "secure-test-password",
            "role": role,
            "class_name": class_name if role in ("student", "parent") else ""
        })

    def teacher_token(self):
        return self.call("POST", "/api/login", {
            "username": "teacher1", "password": "school123"
        })["token"]

    def test_teacher_sees_only_requests_for_assigned_classes(self):
        self.register("student_in_assigned_class", "student", "9А")
        self.register("student_in_other_class", "student", "8А")
        token = self.teacher_token()
        rows = self.call("GET", "/api/teacher/registration-requests", token=token)["rows"]
        usernames = {row["username"] for row in rows}
        self.assertIn("student_in_assigned_class", usernames)
        self.assertNotIn("student_in_other_class", usernames)

    def test_teacher_cannot_approve_request_from_unassigned_class(self):
        self.register("student_outside_teacher_class", "student", "8А")
        token = self.teacher_token()
        with self.assertRaises(Exception) as err:
            self.call("POST", "/api/teacher/registration-review", {
                "user_id": self.user_id("student_outside_teacher_class"),
                "action": "approve"
            }, token=token)
        self.assertEqual(err.exception.code, 404)
        with app.conn() as c:
            active = c.execute(
                "SELECT active FROM users WHERE username=?",
                ("student_outside_teacher_class",)
            ).fetchone()["active"]
        self.assertEqual(active, 0)

    def user_id(self, username):
        with app.conn() as c:
            return c.execute(
                "SELECT id FROM users WHERE username=?", (username,)
            ).fetchone()["id"]

    def test_parent_registration_requires_class_for_teacher_routing(self):
        with self.assertRaises(Exception) as err:
            self.call("POST", "/api/register-request", {
                "full_name": "Родитель тест",
                "username": "parent_without_class",
                "password": "secure-test-password",
                "role": "parent",
                "class_name": ""
            })
        self.assertEqual(err.exception.code, 400)

    def test_teacher_is_active_and_can_login_immediately(self):
        result = self.register("new_teacher", "teacher")
        self.assertTrue(result["ok"])
        with app.conn() as c:
            user = c.execute(
                "SELECT active, role FROM users WHERE username=?",
                ("new_teacher",)
            ).fetchone()
            self.assertEqual((user["active"], user["role"]), (1, "teacher"))
        login = self.call("POST", "/api/login", {
            "username": "new_teacher", "password": "secure-test-password"
        })
        self.assertTrue(login["token"])
        self.assertEqual(login["user"]["role"], "teacher")

    def test_student_registration_still_requires_teacher_review(self):
        result = self.register("new_student", "student")
        self.assertTrue(result["ok"])
        with app.conn() as c:
            user = c.execute(
                "SELECT active, role FROM users WHERE username=?",
                ("new_student",)
            ).fetchone()
            self.assertEqual((user["active"], user["role"]), (0, "student"))
        with self.assertRaises(Exception):
            self.call("POST", "/api/login", {
                "username": "new_student", "password": "secure-test-password"
            })
