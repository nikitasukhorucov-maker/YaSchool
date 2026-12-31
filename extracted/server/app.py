"""
YaSchool 22.0 — русскоязычная электронная школа с интегрированными переносами уроков с тёмной темой и управлением событиями.
Python 3.9+, стандартная библиотека.
Запуск: python app.py
Открыть: http://127.0.0.1:8000
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import sqlite3, json, hashlib, secrets, hmac, re
from pathlib import Path
import os
from datetime import date, datetime, timedelta
import random
import io, tempfile, time
from collections import defaultdict, deque

HOST, PORT = "0.0.0.0", int(os.environ.get("PORT", "8000"))
DB = Path(os.environ.get("YASCHOOL_DB", str(Path(__file__).with_name("yaschool.db"))))
SESSIONS = {}
LOGIN_FAILURES = defaultdict(deque)
REGISTRATION_ATTEMPTS = defaultdict(deque)
LOGIN_LIMIT = 8
LOGIN_WINDOW_SECONDS = 300
MAX_REQUEST_BODY_BYTES = 100_000
SESSION_TTL_SECONDS = 30 * 24 * 60 * 60

# Public school staff directory. Unknown details are not invented.
SCHOOL_TEACHERS = [
  {
    "name": "Беленко Татьяна Петровна",
    "role": "Учитель географии",
    "subjects": [
      "География"
    ],
    "bio": "Педагогический профиль: география. Подробная официальная биография требует подтверждения школы."
  },
  {
    "name": "Додд Светлана Васильевна",
    "role": "Учитель английского языка",
    "subjects": [
      "Английский язык"
    ],
    "bio": "Преподаёт английский язык; дополнительные сведения пока не подтверждены."
  },
  {
    "name": "Егорова Анна Михайловна",
    "role": "Заместитель директора по учебно-воспитательной работе",
    "subjects": [
      "История",
      "Обществознание"
    ],
    "bio": "В открытом профессиональном профиле указана работа учителем истории и обществознания; должность заместителя директора указана в справочнике гимназии."
  },
  {
    "name": "Еремеев Дмитрий Дмитриевич",
    "role": "Директор гимназии",
    "subjects": [],
    "bio": "Руководитель образовательной организации. Предмет преподавания в доступном источнике не указан."
  },
  {
    "name": "Иваненко Ольга Борисовна",
    "role": "Учитель истории и обществознания",
    "subjects": [
      "История",
      "Обществознание"
    ],
    "bio": "Педагогический профиль по истории и обществознанию."
  },
  {
    "name": "Иванова Ольга Васильевна",
    "role": "Учитель истории и обществознания",
    "subjects": [
      "История",
      "Обществознание"
    ],
    "bio": "Ведёт общественно-исторические дисциплины; имеет публичный образовательный ресурс с материалами по истории и обществознанию."
  },
  {
    "name": "Козина Галина Николаевна",
    "role": "Учитель химии",
    "subjects": [
      "Химия"
    ],
    "bio": "В открытом профессиональном профиле указаны преподавание химии и интерес к методике её обучения."
  },
  {
    "name": "Крайсветная Елена Владимировна",
    "role": "Учитель английского языка",
    "subjects": [
      "Английский язык"
    ],
    "bio": "Педагогический профиль: иностранный язык. Подробная биография требует подтверждения школы."
  },
  {
    "name": "Мартынова Татьяна Николаевна",
    "role": "Социальный педагог",
    "subjects": [],
    "bio": "Социально-педагогическое сопровождение. Учебные предметы в открытом справочнике не указаны."
  },
  {
    "name": "Письменная Алеся Александровна",
    "role": "Учитель русского языка и литературы; советник директора по воспитанию",
    "subjects": [
      "Русский язык",
      "Литература"
    ],
    "bio": "Ведёт русский язык и литературу; также указана как советник директора по воспитанию."
  },
  {
    "name": "Разумная Наталья Николаевна",
    "role": "Учитель начальных классов",
    "subjects": [
      "Предметы начальной школы"
    ],
    "bio": "Педагог начального общего образования."
  },
  {
    "name": "Сотина Ирина Викторовна",
    "role": "Заместитель директора по учебно-воспитательной работе",
    "subjects": [
      "Предмет уточняется"
    ],
    "bio": "Указана в открытом справочнике как заместитель директора; текущую учебную нагрузку необходимо подтвердить."
  },
  {
    "name": "Фисенко Инна Алексеевна",
    "role": "Учитель начальных классов",
    "subjects": [
      "Предметы начальной школы"
    ],
    "bio": "Педагог начального общего образования."
  },
  {
    "name": "Широкова Ирина Александровна",
    "role": "Учитель начальных классов",
    "subjects": [
      "Предметы начальной школы"
    ],
    "bio": "Педагог начального общего образования."
  },
  {
    "name": "Шульц Наталья Викторовна",
    "role": "Учитель физики",
    "subjects": [
      "Физика"
    ],
    "bio": "Педагогический профиль: физика."
  },
  {
    "name": "Сабецкая Ирина Викторовна",
    "role": "Учитель информатики",
    "subjects": [
      "Информатика",
      "Информатика и ИКТ"
    ],
    "bio": "В открытой анкете педагога указаны квалификация учителя математики и информатики и преподавание информатики."
  },
  {
    "name": "Ковалева Наринэ Аркадьевна",
    "role": "Учитель",
    "subjects": [
      "История",
      "Обществознание",
      "Кубановедение"
    ],
    "bio": "В материалах образовательной конференции указана как учитель истории, обществознания и кубановедения гимназии."
  },
  {
    "name": "Марченко Татьяна Николаевна",
    "role": "Заместитель директора",
    "subjects": [],
    "bio": "Упоминается в материалах образовательной конференции как заместитель директора гимназии."
  },
  {
    "name": "Чекулаева Елена Валентиновна",
    "role": "Заведующий библиотекой",
    "subjects": [],
    "bio": "Упоминается в материалах образовательной конференции как заведующая библиотекой."
  },
  {
    "name": "Никонова Ирина Валентиновна",
    "role": "Заместитель директора",
    "subjects": [],
    "bio": "Упоминается в материалах образовательной конференции; текущая должность требует подтверждения."
  },
  {
    "name": "Гамиева Ольга Николаевна",
    "role": "Учитель истории и обществознания",
    "subjects": [
      "История",
      "Обществознание"
    ],
    "bio": "Автор опубликованного педагогического опыта по социализации обучающихся на уроках истории и обществознания."
  },
  {
    "name": "Тарновская Юлия Александровна",
    "role": "Учитель иностранного языка",
    "subjects": [
      "Иностранный язык"
    ],
    "bio": "Упоминается в программе образовательной конференции как учитель иностранного языка."
  },
  {
    "name": "Пелевин Владлен Валериевич",
    "role": "Учитель",
    "subjects": [
      "Предмет уточняется"
    ],
    "bio": "ФИО встречается в опубликованном перечне педагогов; предмет и актуальность работы в гимназии требуют подтверждения."
  }
]
# Гибкий справочник: состав и названия предметов в СГО настраиваются конкретной школой/учебным планом.
SUBJECT_CATALOG = [
  {
    "category": "Начальная школа",
    "subjects": [
      "Русский язык",
      "Литературное чтение",
      "Иностранный язык",
      "Математика",
      "Окружающий мир",
      "Технология",
      "Изобразительное искусство",
      "Музыка",
      "Физическая культура",
      "Основы религиозных культур и светской этики"
    ]
  },
  {
    "category": "Русский язык и литература",
    "subjects": [
      "Русский язык",
      "Родной язык",
      "Литература",
      "Родная литература",
      "Литературное чтение"
    ]
  },
  {
    "category": "Иностранные языки",
    "subjects": [
      "Английский язык",
      "Немецкий язык",
      "Французский язык",
      "Испанский язык",
      "Китайский язык",
      "Иной иностранный язык",
      "Второй иностранный язык"
    ]
  },
  {
    "category": "Математика и информатика",
    "subjects": [
      "Математика",
      "Алгебра",
      "Геометрия",
      "Вероятность и статистика",
      "Информатика",
      "Информатика и ИКТ",
      "Основы алгоритмизации и программирования"
    ]
  },
  {
    "category": "Естественные науки",
    "subjects": [
      "Окружающий мир",
      "Биология",
      "Физика",
      "Химия",
      "География",
      "Астрономия",
      "Естествознание"
    ]
  },
  {
    "category": "Общественные науки",
    "subjects": [
      "История России",
      "Всеобщая история",
      "История",
      "Обществознание",
      "Экономика",
      "Право",
      "Основы финансовой грамотности"
    ]
  },
  {
    "category": "Искусство и культура",
    "subjects": [
      "Музыка",
      "Изобразительное искусство",
      "Мировая художественная культура",
      "Искусство"
    ]
  },
  {
    "category": "Технология и безопасность",
    "subjects": [
      "Труд (технология)",
      "Технология",
      "Основы безопасности и защиты Родины",
      "Основы безопасности жизнедеятельности",
      "Черчение"
    ]
  },
  {
    "category": "Физическая культура",
    "subjects": [
      "Физическая культура",
      "Адаптивная физическая культура"
    ]
  },
  {
    "category": "Духовно-нравственная культура",
    "subjects": [
      "Основы религиозных культур и светской этики",
      "Основы духовно-нравственной культуры народов России",
      "Основы православной культуры",
      "Основы исламской культуры",
      "Основы буддийской культуры",
      "Основы иудейской культуры",
      "Основы мировых религиозных культур",
      "Основы светской этики"
    ]
  },
  {
    "category": "Региональные, элективные и проектные курсы",
    "subjects": [
      "Кубановедение",
      "Краеведение",
      "Индивидуальный проект",
      "Проектная деятельность",
      "Функциональная грамотность",
      "Финансовая грамотность",
      "Шахматы",
      "Профориентация",
      "Элективный курс",
      "Факультативный курс",
      "Внеурочная деятельность"
    ]
  }
]

# Demo accounts must be explicitly enabled; never seed demo users in a normal deployment.
DEMO_MODE = os.environ.get('YASCHOOL_DEMO_MODE', '0').strip().lower() in ('1', 'true', 'yes', 'on')

class ClosingConnection(sqlite3.Connection):
    """Close SQLite connections after a `with conn()` block."""
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def conn():
    c = sqlite3.connect(DB, factory=ClosingConnection, timeout=5.0)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA busy_timeout=5000")
    return c

def hash_pw(password, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return salt.hex()+":"+digest.hex()

def check_pw(password, stored):
    try:
        salt, expected = stored.split(":", 1)
        got = hash_pw(password, bytes.fromhex(salt)).split(":", 1)[1]
        return hmac.compare_digest(got, expected)
    except Exception:
        return False

def audit(c, actor, action, details):
    c.execute("INSERT INTO audit_log(actor_id,action,details,created_at) VALUES(?,?,?,?)",
              (actor, action, details, datetime.now().isoformat(timespec="seconds")))

def notify_timetable_change(c, class_ids, teacher_ids, body):
    """Notify active users connected to affected classes and teachers."""
    class_ids=sorted({int(value) for value in class_ids if value is not None})
    teacher_ids=sorted({int(value) for value in teacher_ids if value is not None})
    recipients=set()
    if class_ids:
        marks=",".join("?" for _ in class_ids)
        recipients.update(row["id"] for row in c.execute(
            "SELECT id FROM users WHERE active=1 AND role='student' AND class_id IN ("+marks+")",class_ids
        ).fetchall())
        recipients.update(row["parent_id"] for row in c.execute(
            "SELECT DISTINCT pl.parent_id FROM parent_links pl JOIN users st ON st.id=pl.student_id "
            "JOIN users pa ON pa.id=pl.parent_id WHERE pa.active=1 AND st.active=1 AND st.role='student' AND st.class_id IN ("+marks+")",class_ids
        ).fetchall())
    if teacher_ids:
        marks=",".join("?" for _ in teacher_ids)
        recipients.update(row["id"] for row in c.execute(
            "SELECT id FROM users WHERE active=1 AND role='teacher' AND id IN ("+marks+")",teacher_ids
        ).fetchall())
    now=datetime.now().isoformat(timespec="seconds")
    c.executemany("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",
        [(uid,"Расписание обновлено",body,now) for uid in sorted(recipients)])
    return len(recipients)

CLASS_LETTERS = ("А", "Б", "В", "Г", "Д", "Е", "Ж", "З")

def class_grade(class_name):
    match = re.match(r"^(\d{1,2})", str(class_name or ""))
    return int(match.group(1)) if match else None

def init_db():
    with conn() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript("""
        CREATE TABLE IF NOT EXISTS classes(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, full_name TEXT NOT NULL,
          role TEXT NOT NULL CHECK(role IN ('student','teacher','admin','parent')),
          class_id INTEGER REFERENCES classes(id), password_hash TEXT NOT NULL, active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS auth_sessions(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires_at REAL NOT NULL,created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS subjects(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS rooms(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS teacher_subjects(
          teacher_id INTEGER NOT NULL REFERENCES users(id), subject_id INTEGER NOT NULL REFERENCES subjects(id),
          PRIMARY KEY(teacher_id,subject_id)
        );
        CREATE TABLE IF NOT EXISTS lessons(
          id INTEGER PRIMARY KEY, class_id INTEGER NOT NULL REFERENCES classes(id),
          subject_id INTEGER NOT NULL REFERENCES subjects(id), teacher_id INTEGER NOT NULL REFERENCES users(id),
          room_id INTEGER REFERENCES rooms(id), weekday INTEGER NOT NULL CHECK(weekday BETWEEN 0 AND 4),
          lesson_no INTEGER NOT NULL CHECK(lesson_no BETWEEN 1 AND 10),
          start_time TEXT NOT NULL, end_time TEXT NOT NULL, UNIQUE(class_id,weekday,lesson_no)
        );
        CREATE TABLE IF NOT EXISTS absence_requests(
          id INTEGER PRIMARY KEY, teacher_id INTEGER NOT NULL REFERENCES users(id),
          absence_date TEXT NOT NULL, lesson_ids TEXT NOT NULL, note TEXT DEFAULT '',
          status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
          created_at TEXT NOT NULL, reviewed_by INTEGER REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS substitutions(
          id INTEGER PRIMARY KEY, absence_request_id INTEGER NOT NULL REFERENCES absence_requests(id),
          lesson_id INTEGER NOT NULL REFERENCES lessons(id), substitute_teacher_id INTEGER NOT NULL REFERENCES users(id),
          status TEXT NOT NULL DEFAULT 'proposed' CHECK(status IN ('proposed','approved')),
          created_at TEXT NOT NULL, approved_by INTEGER REFERENCES users(id),
          UNIQUE(lesson_id, absence_request_id)
        );
        CREATE TABLE IF NOT EXISTS lesson_substitutions(
          id INTEGER PRIMARY KEY, lesson_id INTEGER NOT NULL REFERENCES lessons(id),
          substitution_date TEXT NOT NULL, substitute_teacher_id INTEGER NOT NULL REFERENCES users(id),
          approved_by INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
          UNIQUE(lesson_id,substitution_date));
        CREATE TABLE IF NOT EXISTS attendance(
          id INTEGER PRIMARY KEY, lesson_id INTEGER NOT NULL REFERENCES lessons(id),
          student_id INTEGER NOT NULL REFERENCES users(id), attendance_date TEXT NOT NULL,
          status TEXT NOT NULL CHECK(status IN ('present','absent','late','excused')),
          minutes_late INTEGER NOT NULL DEFAULT 0, note TEXT DEFAULT '',
          marked_by INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
          UNIQUE(lesson_id,student_id,attendance_date));
        CREATE TABLE IF NOT EXISTS notifications(
          id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
          title TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL, is_read INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS audit_log(
          id INTEGER PRIMARY KEY, actor_id INTEGER REFERENCES users(id), action TEXT NOT NULL,
          details TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS direct_messages(
          id INTEGER PRIMARY KEY, sender_id INTEGER NOT NULL REFERENCES users(id),
          recipient_id INTEGER NOT NULL REFERENCES users(id), body TEXT NOT NULL,
          created_at TEXT NOT NULL, is_read INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS announcements(
          id INTEGER PRIMARY KEY, author_id INTEGER NOT NULL REFERENCES users(id),
          title TEXT NOT NULL, body TEXT NOT NULL, audience TEXT NOT NULL DEFAULT 'all',
          created_at TEXT NOT NULL, active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS parent_links(
          parent_id INTEGER NOT NULL REFERENCES users(id), student_id INTEGER NOT NULL REFERENCES users(id),
          PRIMARY KEY(parent_id,student_id)
        );
        CREATE TABLE IF NOT EXISTS grades(
          id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES users(id),
          teacher_id INTEGER NOT NULL REFERENCES users(id), subject_id INTEGER NOT NULL REFERENCES subjects(id),
          grade INTEGER NOT NULL CHECK(grade BETWEEN 1 AND 5), comment TEXT DEFAULT '',
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS term_grades(
          id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES users(id),
          subject_id INTEGER NOT NULL REFERENCES subjects(id),
          period TEXT NOT NULL CHECK(period IN ('1 четверть','2 четверть','3 четверть','4 четверть','год')),
          school_year TEXT NOT NULL, final_grade INTEGER NOT NULL CHECK(final_grade BETWEEN 1 AND 5),
          comment TEXT DEFAULT '', created_by INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
          UNIQUE(student_id,subject_id,period,school_year));
        CREATE TABLE IF NOT EXISTS homework(
          id INTEGER PRIMARY KEY, teacher_id INTEGER NOT NULL REFERENCES users(id),
          class_id INTEGER NOT NULL REFERENCES classes(id), subject_id INTEGER NOT NULL REFERENCES subjects(id),
          title TEXT NOT NULL, description TEXT NOT NULL, due_date TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS homework_submissions(
          id INTEGER PRIMARY KEY, homework_id INTEGER NOT NULL REFERENCES homework(id),
          student_id INTEGER NOT NULL REFERENCES users(id), answer TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'submitted' CHECK(status IN ('submitted','reviewed','returned')),
          teacher_comment TEXT DEFAULT '', submitted_at TEXT NOT NULL, reviewed_at TEXT,
          UNIQUE(homework_id,student_id)
        );
        CREATE TABLE IF NOT EXISTS assessments(
          id INTEGER PRIMARY KEY, author_id INTEGER NOT NULL REFERENCES users(id),
          class_id INTEGER NOT NULL REFERENCES classes(id), subject_id INTEGER NOT NULL REFERENCES subjects(id),
          title TEXT NOT NULL, description TEXT DEFAULT '', questions_json TEXT NOT NULL,
          due_at TEXT DEFAULT '', max_attempts INTEGER NOT NULL DEFAULT 1 CHECK(max_attempts BETWEEN 1 AND 5),
          active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS assessment_attempts(
          id INTEGER PRIMARY KEY, assessment_id INTEGER NOT NULL REFERENCES assessments(id),
          student_id INTEGER NOT NULL REFERENCES users(id), attempt_no INTEGER NOT NULL,
          answers_json TEXT NOT NULL, score INTEGER NOT NULL DEFAULT 0,
          total INTEGER NOT NULL DEFAULT 0, submitted_at TEXT NOT NULL,
          UNIQUE(assessment_id,student_id,attempt_no)
        );
        CREATE INDEX IF NOT EXISTS idx_assessments_class_due ON assessments(class_id,active,due_at);
        CREATE INDEX IF NOT EXISTS idx_assessment_attempts_student ON assessment_attempts(student_id,assessment_id);
        CREATE TABLE IF NOT EXISTS school_events(
          id INTEGER PRIMARY KEY, author_id INTEGER NOT NULL REFERENCES users(id),
          title TEXT NOT NULL, description TEXT DEFAULT '', event_date TEXT NOT NULL,
          event_type TEXT NOT NULL DEFAULT 'event', audience TEXT NOT NULL DEFAULT 'all',
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS lesson_date_changes(
          id INTEGER PRIMARY KEY, lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
          original_date TEXT NOT NULL, new_date TEXT NOT NULL, note TEXT DEFAULT '',
          changed_by INTEGER NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
          UNIQUE(lesson_id,original_date));
        CREATE INDEX IF NOT EXISTS idx_lesson_date_changes_new_date ON lesson_date_changes(new_date);
        CREATE TABLE IF NOT EXISTS timetable_settings(
          id INTEGER PRIMARY KEY CHECK(id=1), start_time TEXT NOT NULL DEFAULT '08:00',
          lesson_minutes INTEGER NOT NULL DEFAULT 45, short_break_minutes INTEGER NOT NULL DEFAULT 10,
          long_break_after INTEGER NOT NULL DEFAULT 3, long_break_minutes INTEGER NOT NULL DEFAULT 20,
          updated_by INTEGER REFERENCES users(id), updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS lesson_swap_proposals(
          id INTEGER PRIMARY KEY, absence_request_id INTEGER NOT NULL REFERENCES absence_requests(id) ON DELETE CASCADE,
          absent_lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
          swap_lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
          status TEXT NOT NULL DEFAULT 'proposed' CHECK(status IN ('proposed','approved','rejected')),
          created_at TEXT NOT NULL, approved_by INTEGER REFERENCES users(id),
          UNIQUE(absence_request_id,absent_lesson_id,swap_lesson_id)
        );
        CREATE TABLE IF NOT EXISTS learning_materials(
          id INTEGER PRIMARY KEY, author_id INTEGER NOT NULL REFERENCES users(id),
          class_id INTEGER NOT NULL REFERENCES classes(id), subject_id INTEGER NOT NULL REFERENCES subjects(id),
          title TEXT NOT NULL, description TEXT DEFAULT '', resource_url TEXT NOT NULL,
          created_at TEXT NOT NULL
        );
        """)
        # Индексы для основных экранов: дневник, расписание, уведомления и домашние задания.
        # CREATE INDEX IF NOT EXISTS безопасен для уже существующих баз данных.
        c.executescript("""
        CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON auth_sessions(expires_at);
        CREATE INDEX IF NOT EXISTS idx_lessons_teacher_weekday ON lessons(teacher_id,weekday,lesson_no);
        CREATE INDEX IF NOT EXISTS idx_lessons_class_weekday ON lessons(class_id,weekday,lesson_no);
        CREATE INDEX IF NOT EXISTS idx_grades_student_subject_date ON grades(student_id,subject_id,created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_grades_student_date ON grades(student_id,created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_attendance_student_date ON attendance(student_id,attendance_date DESC);
        CREATE INDEX IF NOT EXISTS idx_notifications_user_unread_date ON notifications(user_id,is_read,created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_homework_class_due ON homework(class_id,due_date);
        CREATE INDEX IF NOT EXISTS idx_announcements_active_date ON announcements(active,created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_messages_recipient_read_date ON direct_messages(recipient_id,is_read,created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_audit_created_at ON audit_log(created_at DESC);
        """)
        c.execute("INSERT OR IGNORE INTO timetable_settings(id,start_time,lesson_minutes,short_break_minutes,long_break_after,long_break_minutes) VALUES(1,'08:00',45,10,3,20)")
        # Подготовить параллели 1–11 классов с отдельными буквами.
        for grade in range(1, 12):
            for letter in CLASS_LETTERS:
                c.execute("INSERT OR IGNORE INTO classes(name) VALUES(?)", (f"{grade}{letter}",))
        if DEMO_MODE:
            c.execute("INSERT OR IGNORE INTO classes(name) VALUES('9А')")
            cid = c.execute("SELECT id FROM classes WHERE name='9А'").fetchone()[0]
            users = [
              ("student1","Александр Иванов","student",cid,"school123"),
              ("student2","Мария Смирнова","student",cid,"school123"),
              ("teacher1","Ирина Орлова","teacher",None,"school123"),
              ("teacher2","Николай Белов","teacher",None,"school123"),
              ("teacher3","Анна Кузнецова","teacher",None,"school123"),
              ("admin1","Елена Смирнова","admin",None,"school123"),
              ("parent1","Родитель Александра","parent",None,"school123")]
            for u in users:
                c.execute("INSERT OR IGNORE INTO users(username,full_name,role,class_id,password_hash) VALUES(?,?,?,?,?)",
                          (u[0],u[1],u[2],u[3],hash_pw(u[4])))
            ids={r["username"]:r["id"] for r in c.execute("SELECT id,username FROM users")}
            for s in ["Математика","Русский язык","История","Английский язык","Физика"]:
                c.execute("INSERT OR IGNORE INTO subjects(name) VALUES(?)",(s,))
            for r in ["108","214","305","401"]:
                c.execute("INSERT OR IGNORE INTO rooms(name) VALUES(?)",(r,))
            subs={r["name"]:r["id"] for r in c.execute("SELECT * FROM subjects")}
            rooms={r["name"]:r["id"] for r in c.execute("SELECT * FROM rooms")}
            # Педагогические квалификации для демо-алгоритма.
            for teacher, subjects in {
              "teacher1":["Математика","Английский язык"],
              "teacher2":["Русский язык","История","Физика"],
              "teacher3":["Математика","История"]
            }.items():
                for s in subjects:
                    c.execute("INSERT OR IGNORE INTO teacher_subjects VALUES(?,?)",(ids[teacher],subs[s]))
            if c.execute("SELECT COUNT(*) FROM lessons").fetchone()[0]==0:
                demo=[
                  (0,1,"Математика","teacher1","214","08:30","09:15"),
                  (0,2,"Русский язык","teacher2","108","09:25","10:10"),
                  (0,3,"История","teacher2","305","10:30","11:15"),
                  (1,1,"Английский язык","teacher1","214","08:30","09:15"),
                  (1,2,"Физика","teacher2","401","09:25","10:10"),
                  (2,1,"Математика","teacher1","214","08:30","09:15"),
                  (2,2,"История","teacher2","305","09:25","10:10"),
                  (3,1,"Русский язык","teacher2","108","08:30","09:15"),
                  (3,2,"Физика","teacher2","401","09:25","10:10"),
                  (4,1,"Английский язык","teacher1","214","08:30","09:15")]
                for wd,no,s,t,r,st,en in demo:
                    c.execute("""INSERT OR IGNORE INTO lessons(class_id,subject_id,teacher_id,room_id,weekday,lesson_no,start_time,end_time)
                    VALUES(?,?,?,?,?,?,?,?)""",(cid,subs[s],ids[t],rooms[r],wd,no,st,en))
            # Демо-связь родителя с ребёнком.
            c.execute("INSERT OR IGNORE INTO parent_links(parent_id,student_id) VALUES(?,?)",(ids["parent1"],ids["student1"]))
            if c.execute("SELECT COUNT(*) FROM announcements").fetchone()[0] == 0:
                admin_id = ids["admin1"]
                c.execute("INSERT INTO announcements(author_id,title,body,audience,created_at) VALUES(?,?,?,?,?)",
                          (admin_id,"Добро пожаловать в YaSchool","Это демонстрационное школьное объявление. Здесь администрация публикует важные новости.","all",datetime.now().isoformat(timespec="seconds")))
            if c.execute("SELECT COUNT(*) FROM grades").fetchone()[0] == 0:
                for username, subject, value, teacher in [
                    ("student1","Математика",5,"teacher1"),("student1","Русский язык",4,"teacher2"),
                    ("student2","История",5,"teacher2"),("student2","Английский язык",4,"teacher1")]:
                    sid=c.execute("SELECT id FROM users WHERE username=?",(username,)).fetchone()[0]
                    subid=c.execute("SELECT id FROM subjects WHERE name=?",(subject,)).fetchone()[0]
                    tid=c.execute("SELECT id FROM users WHERE username=?",(teacher,)).fetchone()[0]
                    c.execute("INSERT INTO grades(student_id,teacher_id,subject_id,grade,comment,created_at) VALUES(?,?,?,?,?,?)",
                              (sid,tid,subid,value,"Демонстрационная оценка",datetime.now().isoformat(timespec="seconds")))
            if c.execute("SELECT COUNT(*) FROM homework").fetchone()[0] == 0:
                tid=ids["teacher1"]; subid=subs["Математика"]
                c.execute("INSERT INTO homework(teacher_id,class_id,subject_id,title,description,due_date,created_at) VALUES(?,?,?,?,?,?,?)",
                          (tid,cid,subid,"Повторение темы","Решить задания из учебника (демо-задание).","2027-01-15",datetime.now().isoformat(timespec="seconds")))
            if c.execute("SELECT COUNT(*) FROM school_events").fetchone()[0] == 0:
                c.execute("INSERT INTO school_events(author_id,title,description,event_date,event_type,audience,created_at) VALUES(?,?,?,?,?,?,?)",
                          (ids["admin1"],"Школьный день открытых дверей","Демонстрационное событие календаря.","2027-02-10","event","all",datetime.now().isoformat(timespec="seconds")))
    
        admin_username = os.environ.get("YASCHOOL_ADMIN_USERNAME", "").strip()
        admin_password = os.environ.get("YASCHOOL_ADMIN_PASSWORD", "")
        admin_name = os.environ.get("YASCHOOL_ADMIN_FULL_NAME", "").strip()
        if admin_username and admin_password and admin_name:
            existing = c.execute("SELECT id FROM users WHERE username=?", (admin_username,)).fetchone()
            if existing:
                c.execute("UPDATE users SET full_name=?, role='admin', class_id=NULL, password_hash=?, active=1 WHERE username=?",
                          (admin_name, hash_pw(admin_password), admin_username))
                c.execute("DELETE FROM auth_sessions WHERE user_id=?", (existing["id"],))
            else:
                c.execute("INSERT INTO users(username,full_name,role,password_hash,active) VALUES(?,?, 'admin', ?, 1)",
                          (admin_username, admin_name, hash_pw(admin_password)))
        teacher_username = os.environ.get("YASCHOOL_TEACHER_USERNAME", "").strip()
        teacher_password = os.environ.get("YASCHOOL_TEACHER_PASSWORD", "")
        teacher_name = os.environ.get("YASCHOOL_TEACHER_FULL_NAME", "").strip()
        if teacher_username and teacher_password and teacher_name:
            existing = c.execute("SELECT id FROM users WHERE username=?", (teacher_username,)).fetchone()
            if existing:
                c.execute("UPDATE users SET full_name=?, role='teacher', class_id=NULL, password_hash=?, active=1 WHERE username=?",
                          (teacher_name, hash_pw(teacher_password), teacher_username))
                c.execute("DELETE FROM auth_sessions WHERE user_id=?", (existing["id"],))
            else:
                c.execute("INSERT INTO users(username,full_name,role,password_hash,active) VALUES(?,?, 'teacher', ?, 1)",
                          (teacher_username, teacher_name, hash_pw(teacher_password)))
        student_username = os.environ.get("YASCHOOL_STUDENT_USERNAME", "").strip()
        student_password = os.environ.get("YASCHOOL_STUDENT_PASSWORD", "")
        student_name = os.environ.get("YASCHOOL_STUDENT_FULL_NAME", "").strip()
        student_class = os.environ.get("YASCHOOL_STUDENT_CLASS", "11В").strip().upper()
        if student_username and student_password and student_name and student_class:
            class_row = c.execute("SELECT id FROM classes WHERE name=?", (student_class,)).fetchone()
            if class_row and class_grade(student_class) in range(5, 12):
                existing = c.execute("SELECT id FROM users WHERE username=?", (student_username,)).fetchone()
                if existing:
                    c.execute("UPDATE users SET full_name=?, role='student', class_id=?, password_hash=?, active=1 WHERE username=?",
                              (student_name, class_row["id"], hash_pw(student_password), student_username))
                    c.execute("DELETE FROM auth_sessions WHERE user_id=?", (existing["id"],))
                else:
                    c.execute("INSERT INTO users(username,full_name,role,class_id,password_hash,active) VALUES(?,?,'student',?,?,1)",
                              (student_username, student_name, class_row["id"], hash_pw(student_password)))
        c.commit()

def user_from_token(handler):
    token=handler.headers.get("Authorization","").removeprefix("Bearer ").strip()
    if not token:return None
    token_hash=hashlib.sha256(token.encode()).hexdigest()
    with conn() as c:
        session=c.execute("SELECT user_id,expires_at FROM auth_sessions WHERE token_hash=?",(token_hash,)).fetchone()
        if not session:return None
        if session["expires_at"]<=time.time():
            c.execute("DELETE FROM auth_sessions WHERE token_hash=?",(token_hash,));c.commit();return None
        r=c.execute("""SELECT u.id,u.username,u.full_name,u.role,u.class_id,cl.name class_name
                       FROM users u LEFT JOIN classes cl ON cl.id=u.class_id
                       WHERE u.id=? AND u.active=1""",(session["user_id"],)).fetchone()
        if not r:
            return None
        if r["role"] == "student" and class_grade(r["class_name"]) not in range(5, 12):
            SESSIONS.pop(token, None)
            return None
        return dict(r)

PAGE = r"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>YaSchool 22.0</title><style>
:root{color-scheme:light;--page:#f3f6fb;--surface:#fff;--text:#19263c;--muted:#718096;--border:#e4eaf3;--input:#fff;--soft:#f6f8ff;--button-soft:#eaf0ff;--button-soft-text:#315fd2;--table-line:#edf1f6;--notice:#f1f5ff;--notice-text:#52658c;--tag:#fff4dc;--tag-text:#96630c;--danger:#fff0f1;--danger-text:#bf4b58;--shadow:#263b5c0b}
.calendar-head{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:12px 0}.calendar-month{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px;margin:10px 0 18px}.calendar-day{min-height:62px;border:1px solid var(--border);border-radius:8px;padding:6px;background:var(--soft);font-size:12px}.calendar-day b{display:block}.calendar-day.today{outline:2px solid #5688ff}.calendar-day.selected{border:2px solid #315fc4;background:var(--button-soft)}.calendar-day{cursor:pointer}.calendar-day.selected{border:2px solid #315fc4;background:var(--button-soft)}.calendar-day.has-event{background:var(--notice);border-color:#7297ed}.calendar-weekday{font-weight:700;text-align:center;color:var(--muted);font-size:11px;padding:4px 0}.calendar-day button{padding:2px 5px;font-size:10px;margin-top:3px}.calendar-day.empty{visibility:hidden}@media(max-width:600px){.calendar-day{min-height:48px;padding:4px;font-size:11px}.calendar-day .day-label{display:none}.calendar-head button{font-size:11px;padding:7px}}
:root[data-theme="dark"]{color-scheme:dark;--page:#101722;--surface:#192433;--text:#e7edf7;--muted:#a3b1c5;--border:#2c3b50;--input:#111c2a;--soft:#202e41;--button-soft:#263a58;--button-soft-text:#c2d5ff;--table-line:#2b394c;--notice:#202f46;--notice-text:#c0d0e8;--tag:#493b20;--tag-text:#ffda8b;--danger:#482a32;--danger-text:#ffb8c2;--shadow:#0005}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--text);font:15px system-ui,Arial;transition:background .18s,color .18s}header{background:var(--surface);border-bottom:1px solid var(--border);padding:15px 5%;display:flex;justify-content:space-between;align-items:center;gap:12px}.brand{font-size:22px;font-weight:850;color:#5688ff}.wrap{max-width:1100px;margin:25px auto;padding:0 16px}.card{background:var(--surface);border:1px solid var(--border);border-radius:16px;padding:19px;margin-bottom:15px;box-shadow:0 8px 24px var(--shadow)}h1{font-size:25px;margin:0 0 5px}h2{font-size:18px;margin:0 0 12px}.muted{color:var(--muted);font-size:13px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}.stat{background:var(--soft);padding:14px;border-radius:12px}.stat b{display:block;font-size:25px}input,select,textarea{width:100%;padding:10px;border:1px solid var(--border);border-radius:9px;margin:5px 0 12px;font:inherit;background:var(--input);color:var(--text)}button{border:0;border-radius:9px;background:#356df3;color:#fff;padding:9px 13px;font-weight:700;cursor:pointer;margin:2px}button.alt{background:var(--button-soft);color:var(--button-soft-text)}button.red{background:var(--danger);color:var(--danger-text)}button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:2px solid #6794ff;outline-offset:2px}.tabs{display:flex;gap:7px;overflow-x:auto;overflow-y:hidden;margin:12px 0 18px;padding:10px 8px;position:sticky;top:0;z-index:30;background:var(--page);border:1px solid var(--border);border-radius:14px;scrollbar-width:thin;box-shadow:0 5px 18px var(--shadow);-webkit-overflow-scrolling:touch;overscroll-behavior-x:contain}.tabs button{white-space:nowrap;flex:0 0 auto;min-height:40px;padding:9px 13px;border-radius:10px;font-size:13px;font-weight:650;transition:background .15s,transform .15s}.tabs button:focus-visible{outline:3px solid #6d9cff;outline-offset:2px}.tabs button:active{transform:scale(.98)}.tabs button:nth-child(5),.tabs button:nth-child(9),.tabs button:nth-child(13),.tabs button:nth-child(17){margin-left:8px;border-left:2px solid var(--border)}.tabs .on{background:#315fc4;color:#fff;box-shadow:0 3px 9px #315fc433}.tabs button.hidden{display:none!important}@media(min-width:900px){.tabs{flex-wrap:wrap;overflow:visible;position:sticky;top:0}.tabs button{flex:0 1 auto}}@media(max-width:600px){.tabs{top:0;margin:8px -2px 14px;padding:7px 6px;border-radius:11px}.tabs button{min-height:42px;padding:10px 12px;font-size:12px}.tabs button:nth-child(5),.tabs button:nth-child(9),.tabs button:nth-child(13),.tabs button:nth-child(17){margin-left:3px}}table{width:100%;border-collapse:collapse;min-width:650px}td,th{text-align:left;padding:10px;border-bottom:1px solid var(--table-line);font-size:13px}.scroll{overflow:auto}.hidden{display:none}.tag{background:var(--tag);color:var(--tag-text);border-radius:20px;padding:4px 8px;font-size:11px}.notice{background:var(--notice);padding:11px;border-radius:10px;color:var(--notice-text);font-size:12px;margin:10px 0}.candidate{padding:12px;border:1px solid var(--border);border-radius:11px;margin:8px 0}.ok{color:#36b879}hr{border:0;border-top:1px solid var(--border)}@media(max-width:600px){header{padding:13px 16px}.wrap{margin:16px auto}.card{padding:14px}}
.candidate{background:var(--surface);box-shadow:0 2px 10px var(--shadow)}.candidate p{line-height:1.5}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px;align-items:stretch}.grid>.candidate{margin:0}.card h2{line-height:1.3}.muted{line-height:1.45}
/* YaSchool: mobile-first school dashboard, inspired by familiar school apps without copying their proprietary interface. */
header{position:sticky;top:0;z-index:40;backdrop-filter:blur(14px);background:color-mix(in srgb,var(--surface) 92%,transparent);border-bottom:1px solid var(--border)}
.brand{font-weight:850;letter-spacing:-.4px}
.wrap{max-width:1180px;padding:0 16px}
.card{border:1px solid var(--border);border-radius:18px;box-shadow:0 8px 28px var(--shadow)}
.dashboard-grid{grid-template-columns:repeat(4,minmax(0,1fr))}
.dashboard-grid .candidate{padding:16px;border-radius:16px}
.dashboard-grid .candidate b{font-size:15px}
.dashboard-grid button{width:100%;margin:8px 0 0}
.tab>.card>h2{font-size:23px;letter-spacing:-.45px}
.tabs{background:var(--surface);border:1px solid var(--border);box-shadow:0 4px 18px var(--shadow)}
.tabs button{border-radius:12px}
.tabs .on{background:#315fc4}
@media(min-width:900px){.wrap{padding:0 24px}.tabs{top:68px}}
@media(max-width:760px){
 body{padding-bottom:calc(94px + env(safe-area-inset-bottom))}
 header{padding:10px 14px}
 header .muted{display:none}
 .wrap{margin:12px auto;padding:0 12px}
 .tabs{position:fixed;left:8px;right:8px;bottom:calc(8px + env(safe-area-inset-bottom));top:auto;margin:0;padding:7px;z-index:100;border-radius:18px;display:flex;flex-wrap:nowrap;overflow-x:auto;gap:5px;box-shadow:0 8px 30px #0002;scrollbar-width:none}
 .tabs::-webkit-scrollbar{display:none}
 .tabs button{flex:0 0 auto;min-width:66px;min-height:54px;padding:7px 10px;margin:0!important;border:0!important;border-radius:12px;font-size:11px;white-space:nowrap}
 .tabs button:nth-child(n){margin-left:0}
 .tabs .on{background:var(--button-soft);color:var(--button-soft-text);box-shadow:none}
 .tabs button.hidden{display:none!important}
 .dashboard-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .dashboard-grid .candidate{padding:12px}
 .dashboard-grid button{font-size:11px;padding:8px 6px}
 .card{padding:14px;border-radius:16px}
 .tab>.card>h2{font-size:20px}
}
@media(max-width:390px){.tabs button{min-width:60px;padding:6px 7px;font-size:10px}.dashboard-grid{gap:7px}}
/* Academic diary layout */
.academic-summary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:12px 0 18px}.academic-summary .candidate{display:flex;flex-direction:column;gap:7px}.academic-summary strong{font-size:1.55rem}.grade-entry-main{display:flex;align-items:center;justify-content:space-between;gap:12px}.grade-mark{display:inline-flex;align-items:center;justify-content:center;min-width:42px;height:42px;border-radius:13px;font-size:1.25rem;font-weight:800;background:var(--button-soft)}.homework-meta{display:flex;flex-wrap:wrap;gap:8px;color:var(--muted);font-size:.9rem}.grade-entry p{margin:5px 0}@media(max-width:520px){.academic-summary{gap:7px}.academic-summary .candidate{padding:10px 8px}.academic-summary strong{font-size:1.25rem}.grade-mark{min-width:38px;height:38px}}

/* Weekly timetable cards */
.schedule-day{margin:14px 0;padding:12px;border:1px solid var(--border);border-radius:16px;background:var(--card)}.schedule-day h3{margin:0 0 10px}.schedule-today{border-color:var(--accent,#5688ff)}.schedule-lesson{display:flex;align-items:center;gap:12px;padding:11px 0;border-top:1px solid var(--border)}.schedule-number{display:flex;align-items:center;justify-content:center;flex:0 0 36px;height:36px;border-radius:11px;background:var(--button-soft);font-weight:800}.schedule-detail{display:flex;flex-direction:column;gap:3px;min-width:0}.schedule-detail span,.schedule-detail small{color:var(--muted)}

/* YaSchool authentication refresh: responsive, accessible and original styling. */
#login{position:relative;overflow:hidden;padding:clamp(20px,4vw,34px)!important;margin:clamp(24px,8vh,76px) auto!important;border-radius:24px!important;border:1px solid var(--border);box-shadow:0 22px 65px var(--shadow)}
#login:before{content:"";display:block;height:5px;position:absolute;left:0;right:0;top:0;background:linear-gradient(90deg,#315fc4,#6c9cff,#8a72e8)}
#login>div:first-child{display:grid!important;grid-template-columns:1fr 1fr;gap:8px!important;padding:5px;background:var(--soft);border:1px solid var(--border);border-radius:14px;margin-bottom:24px}
#login>div:first-child button{min-height:44px;margin:0;border-radius:10px;font-size:14px}
#login h1{font-size:clamp(23px,5vw,29px);letter-spacing:-.7px;margin-bottom:8px}
#login h2{margin-top:20px}
#login .notice{border:1px solid var(--border);border-radius:12px;padding:12px 14px;line-height:1.55}
#login label{display:block;font-size:13px;font-weight:700;margin:12px 0 3px;color:var(--text)}
#login input,#login select{min-height:46px;border-radius:11px;padding:11px 13px;margin:4px 0 8px}
#login button{min-height:44px}
#login #loginButton{width:100%;margin:12px 0 6px;min-height:48px;font-size:15px;box-shadow:0 5px 14px #356df333}
#login button:disabled{opacity:.65;cursor:wait}
#login [data-password-target]{flex:0 0 auto;min-width:78px}
#login #err,#login #regStatus{min-height:20px;margin-top:8px}
#login .muted{line-height:1.5}
@media(max-width:520px){#login{margin:18px 0!important;padding:20px 16px!important;border-radius:19px!important}#login h1{font-size:24px}#login>div:first-child{margin-bottom:20px}}
\n/* Mobile login fit: keep the complete sign-in card inside the phone viewport, including browser safe areas. */\n#login{width:min(100%,400px)!important;max-width:400px!important;margin:clamp(8px,2.5vh,20px) auto!important;padding:clamp(16px,3.5vw,26px)!important;max-height:calc(100dvh - 24px - env(safe-area-inset-top) - env(safe-area-inset-bottom));overflow-y:auto;overscroll-behavior:contain}\n#login>div:first-child{margin-bottom:14px!important}\n#login h1{font-size:clamp(21px,5vw,25px);margin-bottom:5px}\n#login h2{margin-top:12px}\n#login label{margin:8px 0 2px}\n#login input,#login select{min-height:42px;padding:9px 11px;margin:3px 0 6px}\n#login #loginButton{min-height:44px;margin:8px 0 4px}\n@media(max-width:520px){#login{width:100%!important;max-width:400px!important;margin:8px auto!important;padding:16px 14px!important;border-radius:16px!important}#login>div:first-child button{min-height:40px}#login .notice{padding:9px 11px;margin:7px 0;font-size:12px}#login .muted{font-size:12px}}\n@media(max-height:700px){#login{margin:5px auto!important;padding-top:13px!important;padding-bottom:13px!important}#login>div:first-child{margin-bottom:9px!important}#login h2{margin-top:8px}#login label{margin-top:6px}}

/* Role-aware navigation: five compact destinations for families, searchable-feeling catalog for teachers. */
@media(max-width:760px){
 .tabs button[data-tab]:not([data-tab="dashboard"]):not([data-tab="schedule"]):not([data-tab="diary"]):not([data-tab="notifications"]):not([data-tab="settings"]){display:none!important}
 .tabs button[data-tab="dashboard"],.tabs button[data-tab="schedule"],.tabs button[data-tab="diary"],.tabs button[data-tab="notifications"],.tabs button[data-tab="settings"]{flex:1 1 0;min-width:0;padding:7px 3px;font-size:11px;white-space:normal;line-height:1.15}
 .teacher-catalog-dock{position:fixed;left:12px;right:12px;bottom:calc(10px + env(safe-area-inset-bottom));z-index:120}
 .teacher-catalog-button{width:100%;min-height:56px;display:flex;align-items:center;justify-content:center;gap:12px;border-radius:17px;font-size:15px;box-shadow:0 8px 28px #0003}
 .teacher-catalog-button span:first-child{font-size:22px}
 .teacher-catalog-menu{position:absolute;left:0;right:0;bottom:calc(100% + 9px);max-height:min(65vh,520px);overflow:auto;padding:12px;border:1px solid var(--border);border-radius:18px;background:var(--surface);box-shadow:0 12px 40px #0003}
}
.teacher-navigation{display:none!important}
.teacher-catalog-dock{position:fixed;left:50%;transform:translateX(-50%);bottom:calc(12px + env(safe-area-inset-bottom));width:min(440px,calc(100% - 24px));z-index:120}
.teacher-catalog-button{width:100%;min-height:56px;display:flex;align-items:center;justify-content:center;gap:12px;border-radius:17px;font-size:15px;box-shadow:0 8px 28px #0003}
.teacher-catalog-button span:first-child{font-size:22px}
.teacher-catalog-menu{position:absolute;left:0;right:0;bottom:calc(100% + 9px);max-height:min(65vh,520px);overflow:auto;padding:12px;border:1px solid var(--border);border-radius:18px;background:var(--surface);box-shadow:0 12px 40px #0003}
.teacher-catalog-heading{display:flex;align-items:center;justify-content:space-between;padding:2px 2px 9px;border-bottom:1px solid var(--border)}
.teacher-catalog-items{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;padding-top:10px}
.teacher-catalog-items button{margin:0;min-height:44px;text-align:left;white-space:normal;background:var(--button-soft);color:var(--button-soft-text);font-size:12px;line-height:1.25}
.teacher-catalog-items button[aria-current="page"]{background:#315fc4;color:#fff}
@media(max-width:380px){.teacher-catalog-items{grid-template-columns:1fr}}

/* Keep whole words intact: wrap text only between words, never between letters. */
html,body,#app,#login,.wrap,.card,.tab,.candidate,.notice,
h1,h2,h3,h4,p,span,label,small,strong,b,td,th,li,
button,input,select,textarea,.muted,.tag,.teacher-catalog-menu{
  word-break:normal!important;
  overflow-wrap:normal!important;
  hyphens:none!important;
}

/* YaSchool mobile diary refresh */
.academic-shortcuts{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:12px 0 18px}.academic-shortcut{display:flex;align-items:center;justify-content:center;gap:9px;min-height:54px;border:1px solid var(--border);border-radius:16px;background:var(--surface);color:var(--text);font-weight:700}.academic-shortcut span{font-size:20px;color:var(--accent)}.academic-period{margin:18px -14px 14px;padding:12px 16px;text-align:center;background:var(--soft);color:var(--muted);font-weight:600}.academic-subject-card{background:var(--surface);border:1px solid var(--border);border-radius:20px;padding:16px;margin:12px 0}.academic-subject-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:14px;font-weight:700}.grade-chip-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:9px}.grade-chip{display:flex;align-items:center;justify-content:center;min-height:54px;border:1px solid #315b83;border-radius:13px;color:var(--text);font-size:18px;font-weight:700}.grade-chip.grade-5{border-color:#258bd9}.grade-chip.grade-2,.grade-chip.grade-1{border-color:#a64b55}.academic-average-card{display:flex;align-items:center;gap:14px;padding:18px;border-radius:20px;background:var(--surface);border:1px solid var(--border);margin:12px 0}.academic-average-number{font-size:34px;font-weight:800}.academic-average-label{color:var(--muted)}.final-grade-row{display:flex;align-items:center;gap:14px;padding:13px 0;border-bottom:1px solid var(--table-line)}.final-grade-mark{width:58px;height:58px;flex:0 0 58px;border:1px solid #315b83;border-radius:15px;display:grid;place-items:center;font-size:21px;font-weight:700}.schedule-day{margin:12px 0;padding:14px;border:1px solid var(--border);border-radius:18px;background:var(--surface)}.schedule-day h3{margin:0 0 12px}.schedule-day.schedule-today{border-color:var(--accent)}.schedule-lesson{display:flex;gap:12px;align-items:center;padding:11px 0;border-bottom:1px solid var(--table-line)}.schedule-lesson:last-child{border-bottom:0}.schedule-number{width:32px;height:32px;flex:0 0 32px;border-radius:10px;background:var(--soft);display:grid;place-items:center;color:var(--muted);font-weight:700}.schedule-detail{display:flex;flex-direction:column;gap:3px;min-width:0}.schedule-detail span,.schedule-detail small{color:var(--muted)}@media(max-width:420px){.grade-chip-grid{grid-template-columns:repeat(5,minmax(0,1fr));gap:8px}.grade-chip{min-height:50px}.academic-shortcuts{gap:7px}.academic-shortcut{font-size:13px}}
</style></head><body><header><div class="brand">◈ YaSchool</div><div style="display:flex;align-items:center;gap:10px"><div class="muted" id="userlabel">Электронная школа · YaSchool</div><button class="alt" id="themeToggle" type="button" data-theme-toggle aria-label="Включить тёмный режим" aria-pressed="false" title="Переключить оформление">Тёмный режим</button></div></header>
<div class="wrap"><section id="login" class="card" style="max-width:430px;margin:55px auto"><div style="display:flex;gap:8px"><button id="showLogin" type="button" onclick="showAuth('loginForm')">Вход</button><button class="alt" id="showRegister" type="button" onclick="showAuth('registerForm')">Регистрация</button></div><div id="loginForm"><h1>Вход в YaSchool</h1><p class="muted">Электронный дневник и школьная платформа</p><div class="notice">1–4 классы: вход только для родителей. 5–11 классы: вход для родителей и учеников.</div><label>Логин</label><input id="username" autocomplete="username"><label>Пароль</label><div style="display:flex;gap:6px;align-items:center"><input id="password" type="password" autocomplete="current-password" style="flex:1;min-width:0"><button class="alt" type="button" data-password-target="password" aria-pressed="false">Показать</button></div><button id="loginButton" type="button">Войти</button><p class="muted" id="err" role="status" aria-live="polite">Введите данные, выданные администратором школы.</p></div><div id="registerForm" class="hidden"><h1>Регистрация в YaSchool</h1><p class="muted">Заполните данные, выберите роль и укажите класс, если он требуется.</p><hr><h2>Создать аккаунт</h2><p class="muted">Учителя получают доступ сразу. Ученики и родители — после одобрения учителя.</p><label>ФИО</label><input id="regFullName" maxlength="100"><label>Логин</label><input id="regUsername" maxlength="40"><label>Пароль (не менее 10 символов)</label><div style="display:flex;gap:6px;align-items:center"><input id="regPassword" type="password" minlength="10" maxlength="128" style="flex:1;min-width:0"><button class="alt" type="button" data-password-target="regPassword" aria-pressed="false">Показать</button></div><label>Роль</label><select id="regRole" onchange="toggleRegClass()"><option value="parent">Родитель</option><option value="student">Ученик (5–11 класс)</option><option value="teacher">Учитель</option></select><div id="regClassWrap"><label>Класс ребёнка (например, 9А)</label><input id="regClass" maxlength="3" autocomplete="off"><p class="muted">Укажите класс ребёнка для проверки заявки. Связь с аккаунтом ребёнка оформляет администрация школы.</p></div><button class="alt" onclick="submitRegistration()">Создать аккаунт / отправить заявку</button><p class="muted" id="regStatus" role="status" aria-live="polite"></p><p class="muted">Демонстрационные учётные записи предназначены только для тестирования. Не используйте их для реальных школьных данных.</p></div></section>
<section id="app" class="hidden"><div class="card"><div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap"><div><h1 id="hello">YaSchool</h1><div id="role" class="muted"></div><div id="readonlyNotice" class="muted hidden" style="margin-top:8px;padding:10px 12px;border-radius:10px;background:var(--surface);border:1px solid var(--border)">Режим просмотра: вы можете смотреть школьную информацию, но не изменять оценки, расписание и задания.</div></div><button class="alt" onclick="logout()">Выйти</button></div><div class="tabs" role="navigation" aria-label="Основная навигация"><button class="on" type="button" aria-current="page" data-tab="dashboard" title="Главная" aria-controls="dashboard">Главная</button><button class="alt" type="button" data-tab="schedule" title="Расписание" aria-controls="schedule">Расписание</button><button class="alt" type="button" data-tab="diary" title="Дневник" aria-controls="diary">Дневник</button><button class="alt" type="button" data-tab="teachers" title="Учителя гимназии" aria-controls="teachers">Учителя гимназии</button><button class="alt" type="button" data-tab="subjects" title="Учебные предметы" aria-controls="subjects">Учебные предметы</button><button class="alt" type="button" data-tab="calendar" title="Календарь" aria-controls="calendar">Календарь</button><button class="alt" type="button" data-tab="announcements" title="Объявления" aria-controls="announcements">Объявления</button><button class="alt" type="button" data-tab="notifications" title="Уведомления" aria-controls="notifications">Уведомления</button><button class="alt" type="button" data-tab="messages" title="Сообщения" aria-controls="messages">Сообщения</button><button class="alt" type="button" data-tab="materials" title="Материалы" aria-controls="materials">Материалы</button><button class="alt" type="button" data-tab="progress" title="Мой прогресс" aria-controls="progress">Мой прогресс</button><button class="alt" type="button" data-tab="attendance" title="Посещаемость" aria-controls="attendance">Посещаемость</button><button class="alt" type="button" data-tab="assessments" title="Тестирование" aria-controls="assessments">Тестирование</button><button class="alt" type="button" data-tab="finals" title="Итоговые оценки" aria-controls="finals">Итоговые оценки</button><button class="alt" type="button" data-tab="absence" title="Отсутствие учителя" aria-controls="absence">Отсутствие учителя</button><button class="alt" type="button" data-tab="requests" title="Заявки и замены" aria-controls="requests">Заявки и замены</button><button class="alt" type="button" data-tab="reports" title="Отчёты" aria-controls="reports">Отчёты</button><button class="alt" type="button" data-tab="adminpanel" title="Управление школой" aria-controls="adminpanel">Управление школой</button><button class="alt" type="button" data-tab="settings" title="Мой профиль" aria-controls="settings">Мой профиль</button></div></div>
<div id="teacherCatalogDock" class="teacher-catalog-dock hidden">
  <button id="teacherCatalogToggle" type="button" class="teacher-catalog-button" aria-expanded="false" aria-controls="teacherCatalogMenu">
    <span aria-hidden="true">☷</span><span>Каталог разделов</span><span class="catalog-chevron" aria-hidden="true">⌃</span>
  </button>
  <div id="teacherCatalogMenu" class="teacher-catalog-menu hidden" role="dialog" aria-label="Каталог разделов">
    <div class="teacher-catalog-heading"><b>Разделы YaSchool</b><button type="button" class="alt" id="teacherCatalogClose" aria-label="Закрыть каталог">✕</button></div>
    <div id="teacherCatalogItems" class="teacher-catalog-items"></div>
  </div>
</div>
<div id="dashboard" class="tab"><div class="card"><h2>Главная</h2><p class="muted" id="dashboardGreeting">Ваша школьная жизнь — в одном месте.</p><div class="grid dashboard-grid"><div class="candidate"><b>Расписание</b><p class="muted">Уроки и изменения на неделю.</p><button type="button" class="alt" onclick="openYaTab('schedule')">Открыть расписание</button></div><div class="candidate"><b>Дневник</b><p class="muted">Оценки, средний балл и домашние задания.</p><button type="button" class="alt" onclick="openYaTab('diary')">Открыть дневник</button></div><div class="candidate"><b>Календарь</b><p class="muted">Контрольные, мероприятия и важные даты.</p><button type="button" class="alt" onclick="openYaTab('calendar')">Открыть календарь</button></div><div class="candidate"><b>Уведомления</b><p class="muted">Новые оценки и школьные сообщения.</p><button type="button" class="alt" onclick="openYaTab('notifications')">Все уведомления</button></div></div><h3>Ближайшие события</h3><div id="dashboardEvents" class="muted">Загрузка…</div><h3>Последние уведомления</h3><div id="dashboardNotifications" class="muted">Загрузка…</div></div></div>\n<div id="subjects" class="tab hidden"><div class="card"><h2>Справочник учебных предметов</h2><p class="muted">Расширенный каталог для настройки расписания, дневника и учебных планов. В Сетевом городе школы могут добавлять собственные предметы, модули, языки и элективные курсы, поэтому фактический список зависит от учебного плана.</p><input id="subjectSearch" placeholder="Поиск предмета или курса" oninput="renderSubjectCatalog()"><div id="subjectCatalogList"></div><p class="muted">Каталог — стартовый справочник YaSchool, а не официальная синхронизация с аккаунтом СГО.</p></div></div>
<div id="teachers" class="tab hidden"><div class="card"><h2>Педагогический состав МОБУГ №2 им. И. С. Колесникова</h2><p class="muted">Справочник собран по общедоступным источникам. Текущая нагрузка и фотографии должны быть подтверждены администрацией. Поиск по ФИО, должности или предмету.</p><input id="teacherSearch" placeholder="Найти учителя или предмет" oninput="renderSchoolTeachers()"><div id="schoolTeacherList" class="grid"></div><p class="muted">Фотографии не подставляются из случайных источников. Их можно добавить после получения официальных школьных портретов и разрешения на публикацию.</p></div></div>
<div id="schedule" class="tab hidden"><div class="card"><h2>Расписание вашего класса</h2><div class="scroll" id="timetable"></div></div></div>
<div id="progress" class="tab hidden"><div class="card"><h2>Учебный прогресс</h2><p class="muted">Сводка оценок, посещаемости, домашних заданий и тестирования.</p><div id="progressChildPicker" class="hidden"><label>Ученик</label><select id="progressChild"></select></div><div id="progressData">Загрузка…</div></div></div><div id="absence" class="tab hidden"><div class="card"><h2>Сообщить об отсутствии</h2><p class="muted">Учитель может отметить отсутствие и выбрать уроки, которые нужно заменить.</p><div id="absenceForm"><label>Дата</label><input id="absDate" type="date"><label>Уроки</label><div id="lessonChoices">Загрузка...</div><label>Комментарий для администрации</label><textarea id="absNote" rows="2" placeholder="Например: личные обстоятельства (не указывайте лишние личные/медицинские сведения)"></textarea><button onclick="submitAbsence()">Отправить администрации</button></div><p id="absenceDenied" class="muted hidden">Форма доступна только учителям.</p></div></div>
<div id="requests" class="tab hidden"><div class="card"><h2>Заявки и предложения замен</h2><div id="teacherRegPanel" class="hidden"><h3>Заявки на регистрацию</h3><p class="muted">Учитель проверяет и принимает или отклоняет новые аккаунты.</p><div id="teacherRegistrationList"></div></div><div id="requestList"></div></div></div>
<div id="notifications" class="tab hidden"><div class="card"><h2>Уведомления</h2><div class="row" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px"><button class="alt" onclick="loadNotifications('all')">Все</button><button class="alt" onclick="loadNotifications('unread')">Непрочитанные</button><button class="alt" onclick="markNotificationsRead()">Отметить все прочитанными</button></div><div id="noticeSummary" class="muted"></div><div id="noticeList"></div></div></div>
<div id="settings" class="tab hidden"><div class="card"><h2>Мой профиль и безопасность</h2><div id="profileInfo" class="candidate">Загрузка профиля…</div><h3>Изменить пароль</h3><p class="muted">Используйте уникальный пароль длиной не менее 10 символов.</p><label>Текущий пароль</label><div style="display:flex;gap:6px;align-items:center"><input id="currentPassword" type="password" autocomplete="current-password" style="flex:1;min-width:0"><button class="alt" type="button" data-password-target="currentPassword" aria-pressed="false">Показать</button></div><label>Новый пароль</label><div style="display:flex;gap:6px;align-items:center"><input id="newPasswordSelf" type="password" autocomplete="new-password" style="flex:1;min-width:0"><button class="alt" type="button" data-password-target="newPasswordSelf" aria-pressed="false">Показать</button></div><label>Повторите новый пароль</label><div style="display:flex;gap:6px;align-items:center"><input id="repeatPasswordSelf" type="password" autocomplete="new-password" style="flex:1;min-width:0"><button class="alt" type="button" data-password-target="repeatPasswordSelf" aria-pressed="false">Показать</button></div><button onclick="changeOwnPassword()">Обновить пароль</button><p id="passwordStatus" class="muted"></p></div></div>
<div id="messages" class="tab hidden"><div class="card"><h2>Внутренние сообщения</h2><p class="muted">Общайтесь по учебным вопросам. Доступные адресаты зависят от роли.</p><label>Кому</label><select id="peer"></select><div id="messageThread" style="max-height:360px;overflow:auto"></div><label>Сообщение</label><textarea id="messageBody" rows="3" maxlength="2000" placeholder="Введите сообщение"></textarea><button onclick="sendMessage()">Отправить</button></div></div>
<div id="announcements" class="tab hidden"><div class="card"><h2>Школьные объявления</h2><div id="announcementList"></div><div id="announcementComposer" class="hidden"><hr><h3>Опубликовать объявление</h3><label>Заголовок</label><input id="annTitle" maxlength="120"><label>Текст</label><textarea id="annBody" rows="3" maxlength="5000"></textarea><label>Аудитория</label><select id="annAudience"><option value="all">Все пользователи</option><option value="student">Ученики</option><option value="parent">Родители</option><option value="teacher">Учителя</option></select><button onclick="publishAnnouncement()">Опубликовать</button></div></div></div>
<div id="diary" class="tab hidden"><div class="card"><h2>Оценки</h2><div class="academic-shortcuts"><button type="button" class="academic-shortcut" onclick="openYaTab('progress')"><span>◷</span>Статистика</button><button type="button" class="academic-shortcut" onclick="openYaTab('finals')"><span>▣</span>Итоговые</button></div><div class="academic-period">Текущий учебный период</div><div id="childPicker" class="hidden"><label>Ребёнок</label><select id="childSelect"></select></div><div class="candidate" id="gradeFilters"><h3>Поиск и фильтры оценок</h3><div class="grid"><div><label for="gradeSearch">Предмет или комментарий</label><input id="gradeSearch" aria-label="Поиск оценок по предмету или комментарию" maxlength="100" placeholder="Например, математика или контрольная" oninput="renderAcademic(lastAcademicData)"></div><div><label for="gradeDateFrom">С даты</label><input id="gradeDateFrom" type="date" onchange="renderAcademic(lastAcademicData)"></div><div><label for="gradeDateTo">По дату</label><input id="gradeDateTo" type="date" onchange="renderAcademic(lastAcademicData)"></div></div><button type="button" class="alt" onclick="clearGradeFilters()">Сбросить фильтры</button><span class="muted" id="gradeFilterSummary" aria-live="polite"></span></div><div id="academicData"></div><div id="homeworkData"></div><div id="submissionPanel" class="candidate"><h3>Сдача домашних заданий</h3><div id="submissionList"></div><div id="submissionComposer" class="hidden"><label>Задание</label><select id="submissionHomework"></select><label>Ответ ученика</label><textarea id="submissionAnswer" rows="4" maxlength="5000" placeholder="Напишите ответ или кратко опишите выполненную работу"></textarea><button onclick="submitHomework()">Отправить на проверку</button></div><div id="reviewComposer" class="hidden"><hr><h3>Проверка работ</h3><div id="reviewList"></div></div></div><div id="gradeComposer" class="hidden"><hr><h3>Выставить оценку</h3><label>Ученик</label><select id="gradeStudent"></select><label>Предмет</label><select id="gradeSubject"></select><label>Оценка</label><select id="gradeValue"><option>5</option><option>4</option><option>3</option><option>2</option><option>1</option></select><label>Комментарий</label><input id="gradeComment" maxlength="250"><button onclick="saveGrade()">Сохранить оценку</button></div><div id="homeworkComposer" class="hidden"><hr><h3>Добавить домашнее задание</h3><label>Класс</label><select id="hwClass" required></select><label>Предмет</label><select id="hwSubject"></select><label>Название</label><input id="hwTitle" maxlength="120"><label>Описание</label><textarea id="hwDescription" maxlength="2000"></textarea><label>Срок сдачи</label><input id="hwDue" type="date"><button onclick="saveHomework()">Опубликовать задание</button></div></div></div>
<div id="assessments" class="tab hidden"><div class="card"><h2>Онлайн-тестирование</h2><p class="muted">Тесты для класса, автоматическая проверка вариантов ответа и ограничение числа попыток.</p><div id="assessmentList"></div><div id="assessmentComposer" class="candidate hidden"><h3>Создать тест</h3><div class="grid"><div><label>Название</label><input id="assessmentTitle" maxlength="120" placeholder="Например, Дроби и проценты"></div><div><label>Класс (внутренний номер)</label><input id="assessmentClass" type="number" min="1" value="1"></div><div><label>Предмет</label><select id="assessmentSubject"></select></div><div><label>Количество попыток</label><select id="assessmentAttempts"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option></select></div></div><label>Описание</label><textarea id="assessmentDescription" maxlength="1000"></textarea><label>Срок (необязательно, формат ГГГГ-ММ-ДДTЧЧ:ММ)</label><input id="assessmentDue" placeholder="2027-01-15T18:00"><label>Вопросы в формате JSON</label><textarea id="assessmentQuestions" rows="9">[{"text":"Сколько будет 2 + 2?","options":["3","4","5"],"correct_index":1},{"text":"Сколько будет 5 × 3?","options":["8","15","20"],"correct_index":1}]</textarea><button onclick="createAssessment()">Опубликовать тест</button></div><div id="assessmentAnalytics" class="candidate hidden"></div></div></div>
<div id="calendar" class="tab hidden"><div class="card"><h2>Календарь школы</h2><div class="calendar-head"><button class="alt" onclick="shiftCalendarMonth(-1)">← Предыдущий</button><b id="calendarMonthTitle">Месяц</b><button class="alt" onclick="shiftCalendarMonth(1)">Следующий →</button></div><div id="calendarMonthGrid" class="calendar-month"></div><div class="grid"><div><label>Показать события</label><select id="eventFilter" onchange="loadCalendar()"><option value="all">Все события</option><option value="exam">Контрольные и экзамены</option><option value="event">Мероприятия</option><option value="holiday">Каникулы и выходные</option></select></div><div><label>Начиная с даты</label><input id="eventFrom" type="date" onchange="loadCalendar()"></div></div><div id="eventList"></div><hr><h3>Переносы уроков</h3><div id="lessonChangeList"></div><div id="lessonChangeComposer" class="hidden"><h3>Оформить перенос урока</h3><label>Урок</label><select id="changeLesson"></select><div class="grid"><div><label>Исходная дата</label><input id="changeOldDate" type="date"></div><div><label>Новая дата</label><input id="changeNewDate" type="date"></div></div><label>Причина или пояснение</label><input id="changeNote" maxlength="250" placeholder="Например: перенос из-за школьного мероприятия"><button onclick="saveLessonChange()">Сохранить перенос и уведомить участников</button><div id="changeStatus" class="muted"></div></div><div id="eventComposer" class="hidden"><hr><h3 id="eventComposerTitle">Добавить событие</h3><input id="eventId" type="hidden"><label>Название</label><input id="eventTitle" maxlength="120"><label>Описание</label><textarea id="eventDescription" maxlength="1500"></textarea><label>Дата</label><input id="eventDate" type="date"><label>Тип</label><select id="eventType"><option value="event">Мероприятие</option><option value="exam">Экзамен / контрольная</option><option value="holiday">Каникулы / выходной</option></select><button id="eventSaveButton" onclick="saveEvent()">Добавить в календарь</button> <button class="alt" id="eventCancelButton" onclick="cancelEventEdit()" style="display:none">Отменить редактирование</button></div></div></div>
<div id="attendance" class="tab hidden"><div class="card"><h2>Посещаемость</h2><label>Дата</label><input id="attDate" type="date"><label>Урок</label><select id="attLesson"></select><div id="attRows"></div><div id="attEditor" class="hidden"><hr><h3>Отметить ученика</h3><label>Ученик</label><select id="attStudent"></select><label>Статус</label><select id="attStatus"><option value="present">Присутствует</option><option value="absent">Отсутствует</option><option value="late">Опоздал</option><option value="excused">Уважительная причина</option></select><label>Минут опоздания</label><input id="attMinutes" type="number" min="0" max="300" value="0"><label>Комментарий</label><input id="attNote" maxlength="250"><button onclick="saveAttendance()">Сохранить отметку</button></div><p class="muted">Записи доступны только в пределах прав вашей роли.</p></div></div><div id="reports" class="tab hidden"><div class="card"><h2>Сводные отчёты</h2><div id="reportData"></div><button onclick="loadReports()">Обновить</button> <button class="alt" onclick="downloadReport('xlsx')">Скачать Excel</button> <button class="alt" onclick="downloadReport('pdf')">Скачать PDF</button><p class="muted">Сводка не заменяет официальную итоговую аттестацию.</p></div></div><div id="finals" class="tab hidden"><div class="card"><h2>Четвертные и годовые оценки</h2><div id="finalGradeList"></div><div id="finalGradeEditor" class="hidden"><hr><h3>Выставить итоговую оценку</h3><label>Ученик</label><select id="finalStudent"></select><label>Предмет</label><select id="finalSubject"></select><label>Период</label><select id="finalPeriod"><option>1 четверть</option><option>2 четверть</option><option>3 четверть</option><option>4 четверть</option><option>год</option></select><label>Учебный год</label><input id="finalYear" value="2026/2027" maxlength="9"><label>Оценка</label><select id="finalValue"><option>5</option><option>4</option><option>3</option><option>2</option><option>1</option></select><label>Комментарий</label><input id="finalComment" maxlength="250"><button onclick="saveFinalGrade()">Сохранить итог</button></div><p class="muted">Итоги в демонстрационной системе не заменяют официальные документы школы.</p></div></div><div id="materials" class="tab hidden"><div class="card"><h2>Учебные материалы</h2><div id="materialList"></div><div id="materialComposer" class="hidden"><hr><h3>Добавить ссылку на материал</h3><label>Класс</label><select id="matClass" required></select><label>Предмет</label><select id="matSubject"></select><label>Название</label><input id="matTitle" maxlength="120"><label>Описание</label><input id="matDescription" maxlength="500"><label>Ссылка на ресурс (https://)</label><input id="matUrl" type="url" placeholder="https://..."><button onclick="saveMaterial()">Добавить материал</button></div></div></div>
</section></div>
<div id="adminpanel" class="tab hidden"><div class="card"><h2>Управление школой</h2><p class="muted">Создание классов и учётных записей, назначение учеников в классы, просмотр статуса профилей. Доступно только администрации.</p><div id="adminDenied" class="muted hidden">Раздел доступен только администрации.</div><div id="adminTools" class="hidden"><h3>Управление расписанием</h3><p class="muted">Изменять расписание, звонки и запускать автоматическое перераспределение может только администрация школы. Учителя, ученики и родители имеют доступ только к просмотру. Автораспределение оптимизирует уже внесённые уроки: перед запуском внесите полную недельную нагрузку, назначения учителей и кабинеты. Система проверяет занятость класса, учителя и кабинета.</p><div class="grid"><div><label>Класс</label><select id="ttClass"></select></div><div><label>Предмет</label><select id="ttSubject"></select></div><div><label>Учитель</label><select id="ttTeacher"></select></div><div><label>Кабинет</label><select id="ttRoom"></select></div><div><label>День недели</label><select id="ttWeekday"><option value="0">Понедельник</option><option value="1">Вторник</option><option value="2">Среда</option><option value="3">Четверг</option><option value="4">Пятница</option></select></div><div><label>Номер урока</label><select id="ttLessonNo"><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option><option value="6">6</option><option value="7">7</option><option value="8">8</option><option value="9">9</option><option value="10">10</option></select></div><div><label>Начало</label><input id="ttStart" type="time" value="08:30"></div><div><label>Окончание</label><input id="ttEnd" type="time" value="09:15"></div></div><div class="candidate"><h3>Постоянные звонки</h3><p class="muted">Единая сетка времени. Для 1-го класса длительность уроков и большая динамическая пауза учитываются отдельно по периоду учебного года.</p><div class="grid"><div><label>Начало занятий</label><input id="bellStart" type="time" value="08:00"></div><div><label>Урок, минут (2–11 классы)</label><input id="bellDuration" type="number" min="35" max="45" value="45"></div><div><label>Обычная перемена, минут</label><input id="bellShort" type="number" min="10" max="30" value="10"></div><div><label>Большая перемена после урока</label><select id="bellAfter"><option value="2">2-го</option><option value="3" selected>3-го</option></select></div><div><label>Большая перемена, минут</label><input id="bellLong" type="number" min="20" max="30" value="20"></div></div><button class="alt" onclick="saveBellSettings()">Сохранить звонки и пересчитать время</button><button onclick="autoArrangeTimetable()">Автоматически распределить расписание на неделю</button><p id="autoScheduleStatus" class="muted"></p></div>
<button id="ttSaveButton" onclick="saveTimetableLesson()">Добавить урок</button> <button class="alt" id="ttCancelButton" onclick="cancelTimetableEdit()" style="display:none">Отменить редактирование</button><div id="ttStatus" class="muted"></div><div id="ttAdminList"></div><hr><h3>Классы</h3><div class="grid"><div><label>Название нового класса</label><input id="newClassName" maxlength="30" placeholder="Например, 10Б"><button onclick="createClass()">Создать класс</button></div><div><label>Список классов</label><div id="classList"></div></div></div><hr><h3>Новая учётная запись</h3><div class="grid"><div><label>Логин</label><input id="newUsername" maxlength="40" autocomplete="off"></div><div><label>ФИО</label><input id="newFullName" maxlength="100"></div><div><label>Роль</label><select id="newRole"><option value="student">Ученик</option><option value="teacher">Учитель</option><option value="parent">Родитель</option><option value="admin">Администрация</option></select></div><div><label>Класс (для ученика)</label><select id="newClass"></select></div><div><label>Временный пароль</label><div style="display:flex;gap:6px;align-items:center"><input id="newPassword" type="password" minlength="10" autocomplete="new-password" style="flex:1;min-width:0"><button class="alt" type="button" data-password-target="newPassword" aria-pressed="false">Показать</button></div></div></div><button onclick="createPerson()">Создать пользователя</button><hr><h3>Связи родителей и детей</h3><p class="muted">Один родитель может быть связан с несколькими учениками. Доступ к дневнику выдаётся только после назначения связи.</p><div class="grid"><div><label>Родитель</label><select id="linkParent"></select></div><div><label>Ученик</label><select id="linkStudent"></select></div></div><button onclick="addParentLink()">Связать родителя и ученика</button><div id="parentLinks"></div><hr><h3>Предметные квалификации учителей</h3><div class="grid"><div><label>Учитель</label><select id="qualTeacher"></select></div><div><label>Предмет</label><select id="qualSubject"></select></div></div><button onclick="addQualification()">Назначить предмет</button><div id="qualificationList"></div><hr><h3>Пользователи и профили</h3><label>Фильтр по роли</label><select id="peopleFilter" onchange="loadAdmin()"><option value="all">Все роли</option><option value="student">Ученики</option><option value="teacher">Учителя</option><option value="parent">Родители</option><option value="admin">Администрация</option></select><div id="adminPeople"></div><hr><h3>Журнал аудита</h3><p class="muted">Последние административные и системные действия. Пароли и содержимое личных сообщений в журнал не записываются.</p><div class="grid"><div><label>Поиск по действию или деталям</label><input id="auditFilter" maxlength="80" placeholder="Например: user_created" oninput="renderAudit()"></div><div><label>Количество записей</label><select id="auditLimit" onchange="loadAdminAudit()"><option value="50">50</option><option value="100" selected>100</option><option value="200">200</option></select></div></div><div id="auditList"></div><hr><h3>Резервная копия базы</h3><p class="muted">Скачайте копию базы данных SQLite. Храните файл в безопасном месте: он содержит учебные и учётные данные демонстрационной системы.</p><button class="alt" onclick="downloadBackup()">Скачать резервную копию</button><div id="backupStatus" class="muted"></div></div></div></div>
<script>
function applyTheme(theme){const dark=theme==='dark';document.documentElement.dataset.theme=dark?'dark':'light';document.documentElement.style.colorScheme=dark?'dark':'light';const b=document.getElementById('themeToggle');if(b){b.textContent=dark?'Светлый режим':'Тёмный режим';b.setAttribute('aria-label',dark?'Включить светлый режим':'Включить тёмный режим');b.setAttribute('aria-pressed',dark?'true':'false')}try{window.localStorage.setItem('yaschool-theme',dark?'dark':'light')}catch(e){}}
function toggleTheme(){const current=document.documentElement.dataset.theme||'light';applyTheme(current==='dark'?'light':'dark')}
function togglePassword(id,button){const field=document.getElementById(id);if(!field)return;const visible=field.type==='password';field.type=visible?'text':'password';if(button){button.textContent=visible?'Скрыть':'Показать';button.setAttribute('aria-pressed',visible?'true':'false');button.setAttribute('aria-label',visible?'Скрыть пароль':'Показать пароль')}field.focus()}
(function(){let t='light';try{t=window.localStorage.getItem('yaschool-theme')||'light'}catch(e){}document.documentElement.dataset.theme=t==='dark'?'dark':'light';document.documentElement.style.colorScheme=t==='dark'?'dark':'light'})();
let token="",me=null,auditRows=[],editingTimetableLessonId=null,calendarRows=[],selectedCalendarDate='',timetableAdminRows=[],calendarMonth=new Date();const $=id=>document.getElementById(id);
document.addEventListener('DOMContentLoaded',()=>{applyTheme(document.documentElement.dataset.theme||'light');document.querySelectorAll('[data-theme-toggle]').forEach(b=>b.addEventListener('click',toggleTheme));document.querySelectorAll('[data-password-target]').forEach(b=>b.addEventListener('click',()=>togglePassword(b.dataset.passwordTarget,b)));const loginButton=document.getElementById('loginButton');if(loginButton)loginButton.addEventListener('click',login);const showLoginButton=document.getElementById('showLogin');if(showLoginButton)showLoginButton.addEventListener('click',()=>showAuth('loginForm'));const showRegisterButton=document.getElementById('showRegister');if(showRegisterButton)showRegisterButton.addEventListener('click',()=>showAuth('registerForm'));const roleSelect=document.getElementById('regRole');if(roleSelect)roleSelect.addEventListener('change',toggleRegClass);const catalogToggle=document.getElementById("teacherCatalogToggle");if(catalogToggle)catalogToggle.addEventListener("click",toggleTeacherCatalog);const catalogClose=document.getElementById("teacherCatalogClose");if(catalogClose)catalogClose.addEventListener("click",closeTeacherCatalog);document.addEventListener("keydown",e=>{if(e.key==="Escape")closeTeacherCatalog()});const passwordInput=document.getElementById('password');if(passwordInput)passwordInput.addEventListener('keydown',e=>{if(e.key==='Enter')login()});const usernameInput=document.getElementById('username');if(usernameInput)usernameInput.addEventListener('keydown',e=>{if(e.key==='Enter')document.getElementById('password')?.focus()});});
function offlineCacheKey(path){return "yaschool-offline:"+String(token||"").slice(-16)+":"+path}
function clearOfflineCache(){try{const prefix="yaschool-offline:"+String(token||"").slice(-16)+":";for(let i=localStorage.length-1;i>=0;i--){const key=localStorage.key(i);if(key&&key.startsWith(prefix))localStorage.removeItem(key)}}catch(e){}}
async function api(path,method="GET",body=null){if(me&&["student","parent"].includes(me.role)&&method!=="GET"&& !["/api/logout","/api/profile/password","/api/notifications/read"].includes(path))throw Error("Для вашего аккаунта доступен только просмотр. Изменения доступны учителям.");if(method!=="GET"&&!navigator.onLine)throw Error("Нет интернета. Изменения не отправлены. Подключитесь к сети и повторите попытку.");let r;try{r=await fetch(path,{method,headers:{"Content-Type":"application/json","Authorization":"Bearer "+token},body:body?JSON.stringify(body):null})}catch(networkError){if(method==="GET"&&token){try{let cached=localStorage.getItem(offlineCacheKey(path));if(cached){let saved=JSON.parse(cached);saved.__offline=true;if($("role")&&me)$("role").textContent="Роль: "+({student:"ученик · только просмотр",teacher:"учитель · просмотр и редактирование",admin:"администрация",parent:"родитель · только просмотр"}[me.role])+" · офлайн, сохранённые данные";return saved}}catch(e){}}throw Error("Нет соединения. Для этого раздела пока нет сохранённых данных.")}let d={};try{d=await r.json()}catch(e){d={error:"Сервер вернул некорректный ответ"}}if(r.status===401&&token&&me){clearOfflineCache();token="";me=null;try{localStorage.removeItem("yaschool-auth-token")}catch(e){}$("app").classList.add("hidden");$("login").classList.remove("hidden");$("err").textContent="Сеанс завершён. Войдите снова."}if(!r.ok)throw Error(d.error||"Ошибка");if(method==="GET"&&token){try{localStorage.setItem(offlineCacheKey(path),JSON.stringify(d));if($("role")&&me)$("role").textContent="Роль: "+({student:"ученик · только просмотр",teacher:"учитель · просмотр и редактирование",admin:"администрация",parent:"родитель · только просмотр"}[me.role])+(navigator.onLine?"":" · офлайн") }catch(e){}}return d}
let schoolTeacherRows=[];
async function loadTeacherDirectory(){try{let d=await api('/api/school/teachers');schoolTeacherRows=d.rows||[];renderSchoolTeachers()}catch(e){$('schoolTeacherList').textContent=e.message}}
function renderSchoolTeachers(){let q=($('teacherSearch')?.value||'').trim().toLocaleLowerCase('ru');let rows=schoolTeacherRows.filter(x=>(x.name+' '+x.role+' '+(x.subjects||[]).join(' ')).toLocaleLowerCase('ru').includes(q));$('schoolTeacherList').innerHTML=rows.map(x=>{let initials=x.name.split(' ').slice(0,2).map(y=>y[0]).join('');return `<div class="candidate"><div style="display:flex;gap:12px;align-items:center"><div aria-label="Фото пока не опубликовано" style="width:54px;height:54px;flex:0 0 54px;border-radius:50%;display:grid;place-items:center;background:var(--button-soft);color:var(--button-soft-text);font-weight:800;font-size:18px">${escapeHtml(initials)}</div><div><b>${escapeHtml(x.name)}</b><div class="muted">${escapeHtml(x.role)}</div></div></div><p><b>Предметы:</b> ${escapeHtml((x.subjects||[]).join(', ')||'Не указаны')}</p><p class="muted">${escapeHtml(x.bio||'Описание уточняется')}</p><span class="tag">Открытые источники · требует подтверждения</span></div>`}).join('')||'<p class="muted">По запросу ничего не найдено.</p>'}
let subjectCatalogRows=[];
async function loadSubjectCatalog(){try{let r=await fetch("/api/subjects");let d=await r.json();if(!r.ok)throw Error(d.error||"Не удалось загрузить каталог");subjectCatalogRows=d.categories||[];renderSubjectCatalog()}catch(e){$("subjectCatalogList").textContent=e.message}}
function renderSubjectCatalog(){let q=($("subjectSearch")?.value||"").trim().toLocaleLowerCase("ru");let groups=subjectCatalogRows.map(g=>({...g,subjects:g.subjects.filter(x=>x.toLocaleLowerCase("ru").includes(q))})).filter(g=>g.subjects.length);$("subjectCatalogList").innerHTML=groups.map(g=>`<section class="candidate"><h3>${escapeHtml(g.category)}</h3><div class="grid">${g.subjects.map(x=>`<span class="tag">${escapeHtml(x)}</span>`).join("")}</div></section>`).join("")||"<p class=\"muted\">Ничего не найдено.</p>"}
function togglePassword(id,button){const field=$(id);if(!field)return;const visible=field.type==="password";field.type=visible?"text":"password";button.textContent=visible?"Скрыть":"Показать";button.setAttribute("aria-pressed",visible?"true":"false");button.setAttribute("aria-label",visible?"Скрыть пароль":"Показать пароль")}
function showAuth(which){$("loginForm").classList.toggle("hidden",which!=="loginForm");$("registerForm").classList.toggle("hidden",which!=="registerForm");$("showLogin").classList.toggle("alt",which!=="loginForm");$("showRegister").classList.toggle("alt",which!=="registerForm")}
function toggleRegClass(){let role=$("regRole").value,wrap=$("regClassWrap"),field=$("regClass"),label=wrap.querySelector("label");let needsClass=["student","parent"].includes(role);wrap.classList.toggle("hidden",!needsClass);field.required=needsClass;field.placeholder=role==="parent"?"Например, 4Б":"Например, 9А";label.textContent=role==="parent"?"Класс ребёнка (например, 4Б)":"Класс (например, 9А)";if(role==="teacher")field.value=""}
async function submitRegistration(){const button=document.querySelector("#registerForm button[onclick=\"submitRegistration()\"]");const out=$("regStatus");let payload={full_name:$("regFullName").value.trim(),username:$("regUsername").value.trim(),password:$("regPassword").value,role:$("regRole").value,class_name:$("regClass").value.trim().toUpperCase()};out.textContent="";if(!payload.full_name){out.textContent="Укажите фамилию, имя и отчество.";return}if(!/^[A-Za-z0-9_.-]{3,40}$/.test(payload.username)){out.textContent="Логин: 3–40 символов, латинские буквы, цифры, точка, дефис или подчёркивание.";return}if(payload.password.length<10||payload.password.length>128){out.textContent="Пароль должен содержать от 10 до 128 символов.";return}if(["student","parent"].includes(payload.role)&&! /^(?:[1-9]|10|11)[АБВГДЕЖЗ]$/.test(payload.class_name)){out.textContent="Укажите класс от 1А до 11З.";return}if(payload.role==="student"&&Number(payload.class_name.match(/^\d+/)[0])<5){out.textContent="Ученикам доступна регистрация только для 5–11 классов. Для 1–4 классов зарегистрируйте родительский аккаунт.";return}if(button){button.disabled=true;button.textContent="Отправляем…"}try{let r=await fetch("/api/register-request",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});let d=await r.json();if(!r.ok)throw Error(d.error||"Ошибка регистрации");out.textContent=payload.role==="teacher"?"Регистрация успешна! Теперь можно войти.":"Заявка отправлена. Дождитесь одобрения учителем.";$("regPassword").value=""}catch(e){out.textContent=e.message}finally{if(button){button.disabled=false;button.textContent="Создать аккаунт / отправить заявку"}}}
function configureRoleNavigation(){
  if(!me)return;
  const family=["student","parent"].includes(me.role);
  const familyTabs=new Set(["dashboard","schedule","diary","notifications","settings"]);
  document.querySelectorAll(".tabs [data-tab]").forEach(b=>{
    const id=b.dataset.tab;
    const restricted=(family&&!familyTabs.has(id))||(me.role==="teacher"&&id==="adminpanel")||(me.role!=="admin"&&id==="adminpanel");
    b.classList.toggle("hidden",restricted);
  });
  document.querySelector(".tabs")?.classList.toggle("teacher-navigation",me.role==="teacher");
  const dock=$("teacherCatalogDock");
  if(dock)dock.classList.toggle("hidden",me.role!=="teacher");
  if(me.role==="teacher")buildTeacherCatalog();
  if(family){
    const active=document.querySelector('.tabs [data-tab].on');
    if(!active||!familyTabs.has(active.dataset.tab))openYaTab("dashboard");
  }
}
function buildTeacherCatalog(){
  const list=$("teacherCatalogItems");if(!list)return;
  list.replaceChildren();
  document.querySelectorAll('.tabs [data-tab]').forEach(source=>{
    if(source.classList.contains("hidden"))return;
    const item=document.createElement("button");
    item.type="button";item.textContent=source.textContent.trim();item.dataset.openTab=source.dataset.tab;
    item.setAttribute("aria-label","Открыть раздел: "+source.textContent.trim());
    item.addEventListener("click",()=>{closeTeacherCatalog();openYaTab(source.dataset.tab)});
    list.appendChild(item);
  });
}
function closeTeacherCatalog(){
  $("teacherCatalogMenu")?.classList.add("hidden");
  $("teacherCatalogToggle")?.setAttribute("aria-expanded","false");
}
function toggleTeacherCatalog(){
  const menu=$("teacherCatalogMenu"),button=$("teacherCatalogToggle");if(!menu||!button)return;
  const opening=menu.classList.contains("hidden");
  menu.classList.toggle("hidden",!opening);button.setAttribute("aria-expanded",opening?"true":"false");
  if(opening)buildTeacherCatalog();
}
async function login(){const button=$("loginButton");const err=$("err");if(button){button.disabled=true;button.textContent="Входим…"}if(err)err.textContent="Проверяем данные…";try{let d=await api("/api/login","POST",{username:$("username").value.trim(),password:$("password").value});token=d.token;try{localStorage.setItem("yaschool-auth-token",token);localStorage.setItem(offlineCacheKey("/api/me"),JSON.stringify({user:d.user}))}catch(e){}me=d.user;$("login").classList.add("hidden");$("app").classList.remove("hidden");$("userlabel").textContent=me.full_name;$("hello").textContent="Здравствуйте, "+me.full_name;$("role").textContent="Роль: "+({student:"ученик · только просмотр",teacher:"учитель · просмотр и редактирование",admin:"администрация",parent:"родитель · только просмотр"}[me.role]);$("readonlyNotice").classList.toggle("hidden",!["student","parent"].includes(me.role));document.querySelectorAll("[data-tab]").forEach(b=>{b.classList.toggle("hidden",(["student","parent"].includes(me.role)&&["absence","requests","messages"].includes(b.dataset.tab))||(me.role!=="admin"&&b.dataset.tab==="adminpanel"))});configureRoleNavigation();$("absenceForm").classList.toggle("hidden",me.role!=="teacher");$("absenceDenied").classList.toggle("hidden",me.role==="teacher");$("teacherRegPanel").classList.toggle("hidden",me.role!=="teacher");if(me.role==="teacher")await loadTeacherRegistrations();await refresh()}catch(e){if(err)err.textContent=e&&e.message?e.message:"Не удалось выполнить вход. Проверьте подключение и повторите попытку."}finally{if(button){button.disabled=false;button.textContent="Войти"}}}
async function restoreSession(){try{let saved=localStorage.getItem("yaschool-auth-token");if(!saved)return;token=saved;let r;try{r=await fetch("/api/me",{headers:{"Authorization":"Bearer "+token}})}catch(networkError){let cached=localStorage.getItem(offlineCacheKey("/api/me"));if(!cached)throw networkError;let d=JSON.parse(cached);me=d.user;showRestoredOfflineSession();return}if(!r.ok){localStorage.removeItem("yaschool-auth-token");token="";return}let d=await r.json();me=d.user;try{localStorage.setItem(offlineCacheKey("/api/me"),JSON.stringify(d))}catch(e){}showRestoredOfflineSession()}catch(e){token="";$("err").textContent="Не удалось восстановить сеанс. Подключитесь к интернету и войдите снова."}}
function showRestoredOfflineSession(){ $("login").classList.add("hidden");$("app").classList.remove("hidden");$("userlabel").textContent=me.full_name;$("hello").textContent="Здравствуйте, "+me.full_name;$("role").textContent="Роль: "+({student:"ученик · только просмотр",teacher:"учитель · просмотр и редактирование",admin:"администрация",parent:"родитель · только просмотр"}[me.role])+(navigator.onLine?"":" · офлайн");$("readonlyNotice").classList.toggle("hidden",!["student","parent"].includes(me.role));document.querySelectorAll("[data-tab]").forEach(b=>{b.classList.toggle("hidden",["teachers","subjects","calendar","announcements","messages","materials","progress","attendance","assessments","finals","absence","requests","reports","adminpanel"].includes(b.dataset.tab)&&["student","parent"].includes(me.role));});loadDashboard();}
window.addEventListener("load",restoreSession);
async function logout(){try{await api("/api/logout","POST",{})}catch(e){}clearOfflineCache();token="";try{localStorage.removeItem("yaschool-auth-token")}catch(e){}me=null;$("app").classList.add("hidden");$("login").classList.remove("hidden")}
function openYaTab(id){let b=document.querySelector('[data-tab="'+id+'"]');if(b)b.click()}
async function loadDashboard(){try{$("dashboardGreeting").textContent="Здравствуйте, "+(me?.full_name||"участник YaSchool")+"! Здесь собраны основные разделы школы.";let today=new Date();let from=today.toISOString().slice(0,10);let to=new Date(today.getFullYear(),today.getMonth()+1,0).toISOString().slice(0,10);let [ev,no]=await Promise.all([api("/api/events?from="+from+"&to="+to),api("/api/notifications")]);let events=(ev.rows||[]).filter(x=>x.event_date>=from).sort((a,b)=>a.event_date.localeCompare(b.event_date)).slice(0,5);$("dashboardEvents").innerHTML=events.map(x=>'<div class="candidate"><b>'+escapeHtml(x.title)+'</b><p class="muted">'+escapeHtml(x.event_date)+' · '+escapeHtml(x.type_label||"Событие")+'</p>'+escapeHtml(x.description||"")+'</div>').join("")||'<p class="muted">Ближайших событий пока нет.</p>';let notices=(no.rows||[]).slice(0,5);$("dashboardNotifications").innerHTML=notices.map(x=>'<div class="candidate"><b>'+escapeHtml(x.title)+'</b><p>'+escapeHtml(x.body)+'</p><span class="muted">'+escapeHtml(x.created_at||"")+'</span></div>').join("")||'<p class="muted">Новых уведомлений нет.</p>'}catch(e){$("dashboardEvents").textContent="Не удалось загрузить события: "+e.message;$("dashboardNotifications").textContent="Не удалось загрузить уведомления."}}
document.querySelectorAll("[data-tab]").forEach(b=>b.onclick=()=>{let id=b.dataset.tab;document.querySelectorAll(".tab").forEach(x=>x.classList.add("hidden"));$(id).classList.remove("hidden");document.querySelectorAll("[data-tab]").forEach(x=>{x.classList.remove("on");x.classList.add("alt");x.removeAttribute("aria-current")});b.classList.add("on");b.classList.remove("alt");b.setAttribute("aria-current","page");try{sessionStorage.setItem("yaschool-active-tab",id)}catch(e){}b.scrollIntoView({behavior:"smooth",block:"nearest",inline:"nearest"});if(id==="dashboard")loadDashboard();if(id==="teachers")loadTeacherDirectory();if(id==="subjects")loadSubjectCatalog();if(id==="adminpanel")loadAdmin();if(id==="requests"&&me.role==="teacher")loadTeacherRegistrations();if(id==="assessments")loadAssessments();if(id==="settings")loadProfile();if(id==="attendance")loadAttendance();if(id==="reports")loadReports();if(id==="notifications")loadNotifications()});
async function refresh(){await loadLessons();await loadProgress();await loadRequests();await loadNotifications();await loadPeople();await loadAnnouncements();await loadAcademic();await loadCalendar();await loadMaterials();await loadProfile();if(["teacher","admin"].includes(me.role))await loadReports();await loadFinalGrades();await loadAssessments();if(me)loadDashboard()}
async function loadProgress(studentId=null){try{let picker=$('progressChildPicker');if(['teacher','admin'].includes(me.role)&&!studentId){picker.classList.remove('hidden');let people=me.role==='admin'?await api('/api/admin/people'):await api('/api/people');let rows=people.rows.filter(x=>x.role==='student'||x.role_label==='ученик');$('progressChild').innerHTML=rows.map(x=>`<option value="${x.id}">${escapeHtml(x.full_name)}</option>`).join('');if(!rows.length){$('progressData').textContent='Нет доступных учеников.';return}$('progressChild').onchange=()=>loadProgress(+$('progressChild').value);studentId=+$('progressChild').value}else if(me.role==='parent'){picker.classList.remove('hidden')}let q=studentId?'?student_id='+studentId:'';let d=await api('/api/progress'+q);if(me.role==='parent'){$('progressChild').innerHTML=(d.children||[]).map(x=>`<option value="${x.id}" ${d.student&&x.id===d.student.id?'selected':''}>${escapeHtml(x.full_name)}</option>`).join('');$('progressChild').onchange=()=>loadProgress(+$('progressChild').value)}if(!d.student){$('progressData').textContent='Нет связанных учеников. Обратитесь к администрации школы, чтобы связать родительский аккаунт с ребёнком.';return}let g=d.grades.map(x=>`<div class="candidate"><b>${escapeHtml(x.subject)}</b> · средний балл: <b>${x.average??'—'}</b> · оценок: ${x.count}</div>`).join('');let a=d.attendance,h=d.homework,t=d.tests;let trend=d.grade_trend||[];let bars=trend.length?`<div class="candidate"><div style="display:flex;align-items:end;gap:8px;height:130px;padding:8px 0;border-bottom:1px solid var(--border)">${trend.map(x=>`<div title="${escapeHtml(x.month)}: ${x.average} (${x.count} оценок)" style="flex:1;min-width:0;height:${Math.max(4,Number(x.average||0)*20)}%;background:var(--accent);border-radius:5px 5px 0 0"></div>`).join('')}</div><div style="display:flex;gap:8px">${trend.map(x=>`<span class="muted" style="flex:1;text-align:center;font-size:11px">${escapeHtml(x.month.slice(5))}</span>`).join('')}</div>${trend.map(x=>`<p class="muted">${escapeHtml(x.month)}: <b>${x.average}</b> · ${x.count} оценок</p>`).join('')}</div>`:'<p class="muted">Для динамики пока недостаточно оценок с датами.</p>';let terms=Object.entries(d.term_comparison||{}).map(([subject,items])=>{let name=(d.grades.find(x=>String(x.subject_id)===subject)||{}).subject||'Предмет';return `<div class="candidate"><b>${escapeHtml(name)}</b><p>${items.map(x=>escapeHtml(x.school_year+' · '+x.period+': '+x.grade)).join(' | ')}</p></div>`}).join('');$('progressData').innerHTML=`<h3>${escapeHtml(d.student.full_name)}</h3><div class="grid"><div class="stat"><b>${d.overall_average??'—'}</b>Средний балл</div><div class="stat"><b>${a.present}</b>Присутствий</div><div class="stat"><b>${a.absent}</b>Пропусков</div><div class="stat"><b>${h.reviewed}/${h.total}</b>Работ проверено</div><div class="stat"><b>${t.completed}</b>Тестов пройдено</div><div class="stat"><b>${t.average_percent??'—'}%</b>Средний результат тестов</div></div><h3>По предметам</h3>${g||'<p class="muted">Оценок пока нет.</p>'}<h3>Динамика среднего балла (до 12 месяцев)</h3>${bars}<h3>Итоговые оценки по четвертям</h3>${terms||'<p class="muted">Итоговые оценки пока не выставлены.</p>'}<h3>Домашние задания</h3><p class="muted">Сдано: ${h.submitted} · На проверке: ${h.pending} · Возвращено: ${h.returned}</p>`}catch(e){$('progressData').textContent=e.message}}
async function loadLessons(){
let chosen=$("attDate").value||new Date().toISOString().slice(0,10);let d=await api("/api/lessons?date="+chosen);let days=["Понедельник","Вторник","Среда","Четверг","Пятница"];
let weekday=new Date(chosen+"T12:00:00").getDay()-1;
$("timetable").innerHTML=days.map((day,i)=>{let rows=d.rows.filter(x=>x.weekday===i).sort((a,b)=>a.lesson_no-b.lesson_no);return '<section class="schedule-day'+(weekday===i?' schedule-today':'')+'"><h3>'+day+(weekday===i?' · выбранный день':'')+'</h3>'+(rows.length?rows.map(x=>'<article class="schedule-lesson"><span class="schedule-number">'+Number(x.lesson_no)+'</span><div class="schedule-detail"><b>'+escapeHtml(x.subject)+'</b><span>'+escapeHtml(x.start_time)+'–'+escapeHtml(x.end_time)+'</span><small>'+escapeHtml(x.teacher)+(x.room?' · каб. '+escapeHtml(x.room):'')+'</small>'+(x.substitute?'<span class="tag">Замена: '+escapeHtml(x.substitute)+'</span>':'')+'</div></article>').join(''):'<p class="muted">Уроков нет</p>')+'</section>'}).join('');
let mine=d.rows.filter(x=>me.role==="teacher"&&x.teacher_id===me.id);$("lessonChoices").innerHTML=mine.length?mine.map(x=>'<label style="display:block"><input type="checkbox" style="width:auto" value="'+Number(x.id)+'"> '+days[x.weekday]+', '+x.lesson_no+'-й урок · '+escapeHtml(x.subject)+'</label>').join(""):"<span class='muted'>На выбранной неделе у вас нет уроков в демо-расписании.</span>";
let available=d.rows.filter(x=>x.weekday===weekday&&(me.role==="admin"||(me.role==="teacher"&&(x.teacher_id===me.id||x.substitute_teacher_id===me.id))));$("attLesson").innerHTML=available.map(x=>'<option value="'+Number(x.id)+'">'+x.lesson_no+'-й урок · '+escapeHtml(x.subject)+'</option>').join("");$("attEditor").classList.toggle("hidden",!( ["teacher","admin"].includes(me.role)));
if(["teacher","admin"].includes(me.role)){let people=await api("/api/people");let kids=people.rows.filter(x=>x.role_label==="ученик");$("attStudent").innerHTML=kids.map(x=>'<option value="'+Number(x.id)+'">'+escapeHtml(x.full_name)+'</option>').join("")}await loadAttendance();
}
async function loadAttendance(){let day=$("attDate").value||new Date().toISOString().slice(0,10);let lid=+$('attLesson').value||0;let d=await api('/api/attendance?date='+day+(lid?'&lesson_id='+lid:''));$('attRows').innerHTML=d.rows.map(r=>`<div class="candidate">${escapeHtml(r.student)} · ${r.lesson_no}-й урок · ${escapeHtml(r.subject)} — <b>${({present:'присутствует',absent:'отсутствует',late:'опоздал',excused:'уважительная причина'})[r.status]}</b>${r.status==='late'?' ('+r.minutes_late+' мин.)':''}</div>`).join('')||'<p class="muted">Записей за выбранную дату пока нет.</p>'}
async function saveAttendance(){try{await api('/api/attendance','POST',{lesson_id:+$('attLesson').value,student_id:+$('attStudent').value,attendance_date:$('attDate').value,status:$('attStatus').value,minutes_late:+$('attMinutes').value,note:$('attNote').value});await loadAttendance();alert('Отметка сохранена')}catch(e){alert(e.message)}}
async function loadReports(){if(!me||!['teacher','admin'].includes(me.role)){$('reportData').innerHTML='<p class="muted">Отчёты доступны учителям и администрации.</p>';return}let d=await api('/api/reports');let a=d.grades.map(x=>`<div class="candidate">${escapeHtml(x.student)} · ${escapeHtml(x.subject)}: <b>${x.average}</b> (оценок: ${x.count})</div>`).join('');let b=d.attendance.map(x=>`<div class="candidate">${escapeHtml(x.student)} · ${{present:'присутствует',absent:'отсутствует',late:'опоздал',excused:'уважительная причина'}[x.status]}: <b>${x.count}</b></div>`).join('');$('reportData').innerHTML='<h3>Средний балл</h3>'+(a||'Нет оценок')+'<h3>Посещаемость</h3>'+(b||'Нет отметок');let z=await api('/api/analytics');$('reportData').innerHTML+='<h3>Сводка по классу</h3><div class="grid"><div class="stat"><b>'+z.students+'</b>учеников</div><div class="stat"><b>'+(z.grades.average??'—')+'</b>средний балл</div><div class="stat"><b>'+z.attendance.missed_or_late+'</b>пропусков и опозданий</div></div><h3>По предметам</h3>'+z.subjects.map(x=>'<div class="candidate">'+escapeHtml(x.subject)+' · средний балл: <b>'+(x.average??'—')+'</b> · оценок: '+x.count+'</div>').join('')}
$('attDate').value=new Date().toISOString().slice(0,10);$('attDate').addEventListener('change',loadLessons);$('attLesson').addEventListener('change',loadAttendance);
async function submitAbsence(){try{let ids=[...document.querySelectorAll("#lessonChoices input:checked")].map(x=>+x.value);await api("/api/absence","POST",{absence_date:$("absDate").value,lesson_ids:ids,note:$("absNote").value});$("absNote").value="";alert("Заявка отправлена администрации");await loadRequests()}catch(e){alert(e.message)}}
async function loadRequests(){let d=await api("/api/requests");$("requestList").innerHTML=d.rows.length?d.rows.map(r=>`<div class="candidate"><b>${r.teacher}</b> · ${r.absence_date} <span class="tag">${r.status_label}</span><p class="muted">${r.lesson_summary}</p>${r.note?`<p>${r.note}</p>`:""}${r.proposals.map(p=>`<div class="candidate"><b>${p.lesson}</b> · предлагаемый заместитель: <b>${p.candidate}</b><br><span class="muted">${p.reason}</span>${me.role==="admin"&&r.status==="pending"?`<br><button onclick="approve(${r.id},${p.id})">Утвердить замену</button>`:""}${p.status==="approved"?"<span class='ok'> · Утверждена</span>":""}</div>`).join("")}${(r.swaps||[]).map(p=>'<div class="candidate"><b>Обмен предметами:</b> '+p.lesson+' ↔ '+p.swap_lesson+(me.role==="admin"&&r.status==="pending"&&p.status==="proposed"?' <button onclick="approveSwap('+r.id+','+p.id+')">Утвердить обмен</button>':'')+(p.status==="approved"?' <span class="ok">Обмен утверждён</span>':'')+'</div>').join("")}${me.role==="admin"&&r.status==="pending"?`<button class="red" onclick="reject(${r.id})">Отклонить заявку</button>`:""}</div>`).join(""):"<p class='muted'>Заявок пока нет.</p>"}
async function approve(requestId,proposalId){try{await api("/api/approve","POST",{request_id:requestId,proposal_id:proposalId});await refresh();alert("Замена утверждена только на указанную дату")}catch(e){alert(e.message)}}
async function approveSwap(requestId,proposalId){try{await api("/api/approve-swap","POST",{request_id:requestId,proposal_id:proposalId});await refresh();alert("Обмен уроками утверждён только на указанные даты")}catch(e){alert(e.message)}}
async function reject(id){try{await api("/api/reject","POST",{request_id:id});await refresh()}catch(e){alert(e.message)}}
async function loadNotifications(filter='all'){try{let d=await api('/api/notifications'+(filter==='unread'?'?unread=1':''));$('noticeSummary').textContent='Непрочитанных: '+d.unread+' · Всего: '+d.total;$('noticeList').innerHTML=d.rows.length?d.rows.map(n=>`<div class="candidate" style="${n.is_read?'opacity:.72':'border-color:#9bb7ff'}"><b>${escapeHtml(n.title)}</b> ${n.is_read?'':'<span class="tag">Новое</span>'}<p>${escapeHtml(n.body)}</p><span class="muted">${escapeHtml(n.created_at)}</span>${n.is_read?'':`<p><button class="alt" onclick="markNotificationRead(${n.id},'${filter}')">Отметить прочитанным</button></p>`}</div>`).join(''):'<p class="muted">'+(filter==='unread'?'Непрочитанных уведомлений нет.':'Уведомлений пока нет.')+'</p>'}catch(e){$('noticeList').textContent=e.message}}
async function markNotificationRead(id,filter='all'){try{await api('/api/notifications/read','POST',{notification_id:id});await loadNotifications(filter)}catch(e){alert(e.message)}}
async function markNotificationsRead(){try{await api('/api/notifications/read','POST',{});await loadNotifications()}catch(e){alert(e.message)}}
async function loadProfile(){try{let d=await api('/api/profile');$('profileInfo').innerHTML='<b>'+escapeHtml(d.full_name)+'</b><p class="muted">Логин: '+escapeHtml(d.username)+' · Роль: '+escapeHtml(d.role_label)+(d.class_name?' · Класс: '+escapeHtml(d.class_name):'')+'</p><p class="muted">Учётная запись: '+(d.active?'активна':'отключена')+'</p>'}catch(e){$('profileInfo').textContent=e.message}}
async function changeOwnPassword(){let old=$('currentPassword').value,pw=$('newPasswordSelf').value,repeat=$('repeatPasswordSelf').value,out=$('passwordStatus');if(pw!==repeat){out.textContent='Новые пароли не совпадают.';return}try{await api('/api/profile/password','POST',{current_password:old,new_password:pw});$('currentPassword').value='';$('newPasswordSelf').value='';$('repeatPasswordSelf').value='';out.textContent='Пароль успешно изменён.'}catch(e){out.textContent=e.message}}
async function loadPeople(){let d=await api("/api/people");$("peer").innerHTML=d.rows.map(p=>`<option value="${p.id}">${p.full_name} · ${p.role_label}</option>`).join("");if(d.rows.length)await loadThread()}
async function loadThread(){let peer=+$("peer").value;if(!peer)return;let d=await api("/api/messages?peer_id="+peer);$("messageThread").innerHTML=d.rows.map(m=>`<div class="candidate" style="background:${m.mine?"#f1f5ff":"#f8fafc"}"><b>${m.mine?"Вы":m.sender}</b><p style="white-space:pre-wrap">${escapeHtml(m.body)}</p><span class="muted">${m.created_at}</span></div>`).join("")||"<p class='muted'>Пока нет сообщений.</p>";$("messageThread").scrollTop=$("messageThread").scrollHeight}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
$("peer").addEventListener("change",loadThread);
async function sendMessage(){try{let body=$("messageBody").value.trim(),peer_id=+$("peer").value;if(!body)return;await api("/api/messages","POST",{peer_id,body});$("messageBody").value="";await loadThread()}catch(e){alert(e.message)}}
async function loadAnnouncements(){let d=await api("/api/announcements");$("announcementList").innerHTML=d.rows.map(a=>`<div class="candidate"><b>${escapeHtml(a.title)}</b><p style="white-space:pre-wrap">${escapeHtml(a.body)}</p><span class="muted">${escapeHtml(a.author)} · ${a.created_at} · ${a.audience_label}</span></div>`).join("")||"<p class='muted'>Объявлений пока нет.</p>";$("announcementComposer").classList.toggle("hidden",!["admin","teacher"].includes(me.role))}
async function publishAnnouncement(){try{await api("/api/announcements","POST",{title:$("annTitle").value,body:$("annBody").value,audience:$("annAudience").value});$("annTitle").value="";$("annBody").value="";await loadAnnouncements();alert("Объявление опубликовано")}catch(e){alert(e.message)}}
async function loadAcademic(){let d=await api("/api/academic");$("childPicker").classList.toggle("hidden",me.role!=="parent");if(me.role==="parent"){$("childSelect").innerHTML=d.children.map(c=>`<option value="${c.id}">${escapeHtml(c.full_name)}</option>`).join("");$("childSelect").onchange=()=>loadChildAcademic(+$("childSelect").value);if(d.children.length)await loadChildAcademic(d.children[0].id)}else{renderAcademic(d)}$("gradeComposer").classList.toggle("hidden",me.role!=="teacher"&&me.role!=="admin");$("homeworkComposer").classList.toggle("hidden",me.role!=="teacher"&&me.role!=="admin");await loadSubmissions();if(me.role==="teacher"||me.role==="admin"){let p=await api("/api/people");let kids=p.rows.filter(x=>x.role_label==="ученик");$("gradeStudent").innerHTML=kids.map(x=>`<option value="${x.id}">${escapeHtml(x.full_name)}</option>`).join("");$("gradeStudent").onchange=()=>loadChildAcademic(+$("gradeStudent").value);if(kids.length)await loadChildAcademic(kids[0].id);let subjects=d.subjects||[];["gradeSubject","hwSubject","matSubject"].forEach(id=>$(id).innerHTML=subjects.map(s=>`<option value="${s.id}">${escapeHtml(s.name)}</option>`).join(""));let classes=d.classes||[];["hwClass","matClass"].forEach(id=>{$(id).innerHTML=classes.map(x=>`<option value="${x.id}">${escapeHtml(x.name)}</option>`).join("");$(id).disabled=!classes.length});$("materialComposer").classList.remove("hidden");$("eventComposer").classList.remove("hidden")}}
async function loadChildAcademic(id){let d=await api("/api/academic?student_id="+id);renderAcademic(d)}
let lastAcademicData=null;
function clearGradeFilters(){["gradeSearch","gradeDateFrom","gradeDateTo"].forEach(id=>{let el=$(id);if(el)el.value=""});if(lastAcademicData)renderAcademic(lastAcademicData)}
function renderAcademic(d){
lastAcademicData=d;let grades=d.grades||[],avgs=d.subject_averages||[],homework=d.homework||[],canEdit=['teacher','admin'].includes(me.role);
let q=($("gradeSearch")?.value||"").trim().toLocaleLowerCase("ru"),from=$("gradeDateFrom")?.value||"",to=$("gradeDateTo")?.value||"";
let visibleGrades=grades.filter(g=>{let dt=String(g.created_at||"").slice(0,10),hay=(String(g.subject||"")+" "+String(g.comment||"")).toLocaleLowerCase("ru");return (!q||hay.includes(q))&&(!from||dt>=from)&&(!to||dt<=to)});
let ids=new Set(visibleGrades.map(g=>String(g.subject_id))),visibleAverages=avgs.filter(a=>(!q||String(a.subject||"").toLocaleLowerCase("ru").includes(q))&&(!from&&!to||ids.has(String(a.subject_id))));
$("gradeFilterSummary").textContent="Показано оценок: "+visibleGrades.length+" из "+grades.length;
let nums=visibleAverages.map(a=>Number(a.average)).filter(Number.isFinite),overall=nums.length?(nums.reduce((x,y)=>x+y,0)/nums.length).toFixed(1).replace(".",","):"—";
let cards=visibleAverages.map(a=>{let items=visibleGrades.filter(g=>g.subject_id===a.subject_id).sort((x,y)=>String(x.created_at||"").localeCompare(String(y.created_at||"")));let chips=items.map(g=>'<span class="grade-chip grade-'+Number(g.grade)+'">'+Number(g.grade)+'</span>').join("");return '<section class="academic-subject-card"><div class="academic-subject-head"><span>'+escapeHtml(a.subject)+'</span><span class="muted">'+(a.average==null?"—":Number(a.average).toFixed(1).replace(".",","))+'</span></div><div class="grade-chip-grid">'+(chips||'<span class="muted">Оценок пока нет</span>')+'</div></section>'}).join("");
let gradeCards=visibleGrades.slice().sort((a,b)=>String(b.created_at||"").localeCompare(String(a.created_at||""))).map(g=>'<div class="candidate"><b>'+escapeHtml(g.subject)+'</b> · <b>'+Number(g.grade)+'</b><p class="muted">'+escapeHtml(g.teacher||"Учитель")+' · '+escapeHtml(g.created_at||"")+'</p>'+(g.comment?'<p>'+escapeHtml(g.comment)+'</p>':"")+(canEdit?'<button class="alt" onclick="editGrade('+Number(g.id)+','+Number(g.grade)+')">Изменить оценку</button>':"")+'</div>').join("");
$("academicData").innerHTML='<div class="academic-average-card"><strong class="academic-average-number">'+overall+'</strong><div><b>Все предметы</b><div class="academic-average-label">средний балл</div></div></div><h3>Успеваемость по предметам</h3>'+(cards||'<p class="muted">Оценок пока нет.</p>')+'<details class="candidate"><summary>Последние оценки списком</summary>'+(gradeCards||'<p class="muted">Оценок пока нет.</p>')+'</details>';
$("homeworkData").innerHTML='<h3>Домашние задания</h3>'+(homework.map(h=>{let state={submitted:"Отправлено на проверку",reviewed:"Проверено учителем",returned:"Нужно доработать"}[h.submission_status]||"Не выполнено";return '<div class="candidate"><b>'+escapeHtml(h.title)+'</b><p>'+escapeHtml(h.description||"")+'</p><p class="muted">'+escapeHtml(h.subject)+' · Срок: '+escapeHtml(h.due_date||"не указан")+'</p><span class="tag">'+state+'</span>'+(h.teacher_comment?'<p><b>Комментарий учителя:</b> '+escapeHtml(h.teacher_comment)+'</p>':"")+'</div>'}).join("")||'<p class="muted">Домашних заданий пока нет.</p>');
}
async function editGrade(id,current){let value=prompt('Новая оценка (1–5):',String(current));if(value===null)return;let grade=Number(value);if(!Number.isInteger(grade)||grade<1||grade>5){alert('Оценка должна быть целым числом от 1 до 5');return}try{let studentId=Number($('gradeStudent').value);if(me.role==='student'||me.role==='parent')throw Error('Изменять оценки могут только учителя');let d=await api('/api/academic?student_id='+studentId);let row=(d.grades||[]).find(x=>x.id===id);if(!row)throw Error('Не удалось определить ученика и предмет оценки');await api('/api/grades','POST',{grade_id:id,student_id:studentId,subject_id:row.subject_id,grade,comment:row.comment||''});await loadAcademic();alert('Оценка изменена, уведомление отправлено')}catch(e){alert(e.message)}}
async function loadSubmissions(){try{let d=await api('/api/homework/submissions');let labels={submitted:'На проверке',reviewed:'Проверено',returned:'Нужно доработать'};$('submissionList').innerHTML=d.rows.map(x=>`<div class="candidate"><b>${escapeHtml(x.homework_title)}</b> · ${escapeHtml(x.student_name||'Вы')}<p style="white-space:pre-wrap">${escapeHtml(x.answer)}</p><span class="tag">${labels[x.status]||x.status}</span>${x.teacher_comment?`<p><b>Комментарий учителя:</b> ${escapeHtml(x.teacher_comment)}</p>`:''}<div class="muted">Отправлено: ${escapeHtml(x.submitted_at)}</div></div>`).join('')||'<p class="muted">Отправленных работ пока нет.</p>';if(me.role==='student'){$('submissionComposer').classList.remove('hidden');$('reviewComposer').classList.add('hidden');$('submissionHomework').innerHTML=d.homework.map(h=>`<option value="${h.id}">${escapeHtml(h.title)} · ${escapeHtml(h.subject)} · до ${h.due_date}</option>`).join('');$('submissionComposer').classList.toggle('hidden',!d.homework.length)}else if(['teacher','admin'].includes(me.role)){$('submissionComposer').classList.add('hidden');$('reviewComposer').classList.remove('hidden');$('reviewList').innerHTML=d.rows.filter(x=>x.status==='submitted').map(x=>`<div class="candidate"><b>${escapeHtml(x.homework_title)}</b> · ${escapeHtml(x.student_name)}<p style="white-space:pre-wrap">${escapeHtml(x.answer)}</p><label>Комментарий</label><input id="reviewComment${x.id}" maxlength="500"><button onclick="reviewSubmission(${x.id},'reviewed')">Проверено</button><button class="alt" onclick="reviewSubmission(${x.id},'returned')">Вернуть на доработку</button></div>`).join('')||'<p class="muted">Новых работ на проверку нет.</p>'}else{$('submissionComposer').classList.add('hidden');$('reviewComposer').classList.add('hidden')}}catch(e){$('submissionList').textContent=e.message}}
async function submitHomework(){try{await api('/api/homework/submit','POST',{homework_id:+$('submissionHomework').value,answer:$('submissionAnswer').value});$('submissionAnswer').value='';await loadSubmissions();alert('Работа отправлена учителю')}catch(e){alert(e.message)}}
async function reviewSubmission(id,status){try{await api('/api/homework/review','POST',{submission_id:id,status,teacher_comment:$('reviewComment'+id).value});await loadSubmissions();alert('Результат проверки сохранён')}catch(e){alert(e.message)}}
async function saveGrade(){try{await api("/api/grades","POST",{student_id:+$("gradeStudent").value,subject_id:+$("gradeSubject").value,grade:+$("gradeValue").value,comment:$("gradeComment").value});$("gradeComment").value="";await loadAcademic();alert("Оценка сохранена")}catch(e){alert(e.message)}}
async function saveHomework(){try{if(!$("hwClass").value)throw Error("Сначала выберите класс");await api("/api/homework","POST",{class_id:+$("hwClass").value,subject_id:+$("hwSubject").value,title:$("hwTitle").value,description:$("hwDescription").value,due_date:$("hwDue").value});$("hwTitle").value="";$("hwDescription").value="";await loadAcademic();alert("Задание опубликовано, уведомления отправлены ученикам и родителям")}catch(e){alert(e.message)}}
async function loadAssessments(){try{let d=await api('/api/assessments');let labels=[];if(me.role==='student'){$('assessmentComposer').classList.add('hidden');$('assessmentAnalytics').classList.add('hidden');$('assessmentList').innerHTML=d.rows.map(a=>`<div class="candidate"><b>${escapeHtml(a.title)}</b> · ${escapeHtml(a.subject)}<p>${escapeHtml(a.description||'')}</p><span class="muted">Попыток: ${a.attempts}/${a.max_attempts} · ${a.due_at?'Срок: '+escapeHtml(a.due_at):'Без срока'}</span>${a.remaining_attempts>0?`<div id="quiz${a.id}">${a.questions.map((q,i)=>`<div class="candidate"><b>${i+1}. ${escapeHtml(q.text)}</b>${q.options.map((o,j)=>`<label style="display:block"><input style="width:auto;margin:5px" type="radio" name="q${a.id}_${i}" value="${j}"> ${escapeHtml(o)}</label>`).join('')}</div>`).join('')}<button onclick="submitAssessment(${a.id},${a.questions.length})">Отправить ответы</button></div>`:'<p class="tag">Попытки закончились</p>'}</div>`).join('')||'<p class="muted">Для вашего класса пока нет тестов.</p>'}else{$('assessmentComposer').classList.remove('hidden');$('assessmentClass').value=me.class_id||1;let ac=await api('/api/academic');$('assessmentSubject').innerHTML=ac.subjects.map(x=>`<option value="${x.id}">${escapeHtml(x.name)}</option>`).join('');$('assessmentList').innerHTML=d.rows.map(a=>`<div class="candidate"><b>${escapeHtml(a.title)}</b> · ${escapeHtml(a.class_name)} · ${escapeHtml(a.subject)}<p class="muted">Попыток: ${a.attempt_count} · Средний результат: ${a.average_percent??'—'}%</p><button class="alt" onclick="loadAssessmentAttempts(${a.id})">Результаты учеников</button></div>`).join('')||'<p class="muted">Создайте первый тест.</p>'}}catch(e){$('assessmentList').textContent=e.message}}
async function createAssessment(){try{let questions=JSON.parse($('assessmentQuestions').value);await api('/api/assessments','POST',{title:$('assessmentTitle').value,description:$('assessmentDescription').value,class_id:+$('assessmentClass').value,subject_id:+$('assessmentSubject').value,max_attempts:+$('assessmentAttempts').value,due_at:$('assessmentDue').value,questions});$('assessmentTitle').value='';await loadAssessments();alert('Тест опубликован')}catch(e){alert(e.message.includes('JSON')?'Проверьте формат JSON вопросов: '+e.message:e.message)}}
async function submitAssessment(id,count){try{let answers=[];for(let i=0;i<count;i++){let chosen=document.querySelector(`input[name="q${id}_${i}"]:checked`);if(!chosen)throw Error('Ответьте на каждый вопрос');answers.push(+chosen.value)}let r=await api('/api/assessments/submit','POST',{assessment_id:id,answers});$('quiz'+id).innerHTML=`<p class="ok"><b>Результат: ${r.score}/${r.total} (${r.percent}%).</b></p>`;await loadAssessments()}catch(e){alert(e.message)}}
async function loadAssessmentAttempts(id){try{let d=await api('/api/assessments/attempts?assessment_id='+id);$('assessmentAnalytics').classList.remove('hidden');$('assessmentAnalytics').innerHTML='<h3>Результаты теста</h3>'+(d.rows.map(x=>`<div class="candidate">${escapeHtml(x.student)} · ${x.score}/${x.total} · ${Math.round(100*x.score/x.total)}% · попытка ${x.attempt_no}<p class="muted">${escapeHtml(x.submitted_at)}</p></div>`).join('')||'Пока никто не прошёл тест.')}catch(e){alert(e.message)}}
async function loadCalendar(){let params=new URLSearchParams();if($("eventFilter").value!=="all")params.set("type",$("eventFilter").value);let first=new Date(calendarMonth.getFullYear(),calendarMonth.getMonth(),1);params.set("from",first.toISOString().slice(0,10));params.set("to",new Date(calendarMonth.getFullYear(),calendarMonth.getMonth()+1,0).toISOString().slice(0,10));let d=await api("/api/events?"+params.toString());calendarRows=d.rows;renderCalendarMonth();let shown=selectedCalendarDate?d.rows.filter(e=>e.event_date===selectedCalendarDate):d.rows;$("eventList").innerHTML=shown.map(e=>{let controls=(me.role==="admin"||e.author_id===me.id)?`<div><button class="alt" onclick="editEventById(${e.id})">Изменить</button> <button class="red" onclick="deleteEvent(${e.id})">Удалить</button></div>`:"";return `<div class="candidate"><b>${escapeHtml(e.title)}</b> · ${e.event_date}<p>${escapeHtml(e.description)}</p><span class="muted">${e.type_label} · ${escapeHtml(e.author)}</span>${controls}</div>`}).join("")||"<p class='muted'>В этом месяце событий нет.</p>";$("eventComposer").classList.toggle("hidden",!["admin","teacher"].includes(me.role));await loadLessonChanges()}
function shiftCalendarMonth(delta){calendarMonth=new Date(calendarMonth.getFullYear(),calendarMonth.getMonth()+delta,1);loadCalendar()}
function selectCalendarDay(date){selectedCalendarDate=selectedCalendarDate===date?"":date;$("eventFrom").value=selectedCalendarDate;loadCalendar()}
function renderCalendarMonth(){let y=calendarMonth.getFullYear(),m=calendarMonth.getMonth(),names=["Январь","Февраль","Март","Апрель","Май","Июнь","Июль","Август","Сентябрь","Октябрь","Ноябрь","Декабрь"];$("calendarMonthTitle").textContent=names[m]+" "+y;let offset=(new Date(y,m,1).getDay()+6)%7,total=new Date(y,m+1,0).getDate(),today=new Date().toISOString().slice(0,10),html=["Пн","Вт","Ср","Чт","Пт","Сб","Вс"].map(x=>`<div class="calendar-weekday">${x}</div>`).join("");for(let i=0;i<offset;i++)html+='<div class="calendar-day empty"></div>';for(let day=1;day<=total;day++){let ds=`${y}-${String(m+1).padStart(2,'0')}-${String(day).padStart(2,'0')}`,items=calendarRows.filter(e=>e.event_date===ds),cls="calendar-day"+(ds===today?" today":"")+(ds===selectedCalendarDate?" selected":"")+(items.length?" has-event":"");html+=`<div class="${cls}" role="button" tabindex="0" aria-pressed="${ds===selectedCalendarDate}" onclick="selectCalendarDay(&quot;${ds}&quot;)" onkeydown="if(event.key===&quot;Enter&quot;||event.key===&quot; &quot;){event.preventDefault();selectCalendarDay(&quot;${ds}&quot;)}"><b>${day}</b>${items.length?`<span class="tag">${items.length} событ.</span><div class="day-label">${escapeHtml(items[0].title.slice(0,18))}</div>`:""}</div>`}$("calendarMonthGrid").innerHTML=html}
async function loadLessonChanges(){try{let d=await api('/api/lesson-changes');$('lessonChangeList').innerHTML=d.rows.map(x=>`<div class="candidate"><b>${escapeHtml(x.class_name)} · ${escapeHtml(x.subject)}</b><p>${x.original_date} → <b>${x.new_date}</b> · ${escapeHtml(x.start_time)}–${escapeHtml(x.end_time)}</p><p class="muted">Учитель: ${escapeHtml(x.teacher)} · ${escapeHtml(x.note||'Без пояснения')}</p>${me.role==='admin'?`<button class="red" onclick="deleteLessonChange(${x.id})">Отменить перенос</button>`:''}</div>`).join('')||'<p class="muted">Переносов пока нет.</p>';if(me.role==='admin'){$('lessonChangeComposer').classList.remove('hidden');let t=await api('/api/admin/timetable');$('changeLesson').innerHTML=t.lessons.map(x=>`<option value="${x.id}">${escapeHtml(x.class_name)} · ${escapeHtml(x.subject)} · ${x.lesson_no}-й урок</option>`).join('')}}catch(e){$('lessonChangeList').textContent=e.message}}
async function saveLessonChange(){try{await api('/api/lesson-changes','POST',{action:'create',lesson_id:+$('changeLesson').value,original_date:$('changeOldDate').value,new_date:$('changeNewDate').value,note:$('changeNote').value});$('changeStatus').textContent='Перенос сохранён. Ученики, родители и учитель получили уведомления.';$('changeNote').value='';await loadLessonChanges()}catch(e){$('changeStatus').textContent=e.message}}
async function deleteLessonChange(id){if(!confirm('Отменить этот перенос?'))return;try{await api('/api/lesson-changes','POST',{action:'delete',change_id:id});await loadLessonChanges()}catch(e){alert(e.message)}}
function editEventById(id){let e=calendarRows.find(x=>x.id===id);if(!e)return;$("eventId").value=e.id;$("eventTitle").value=e.title;$("eventDescription").value=e.description;$("eventDate").value=e.event_date;$("eventType").value=e.event_type;$("eventComposerTitle").textContent="Изменить событие";$("eventSaveButton").textContent="Сохранить изменения";$("eventCancelButton").style.display="inline-block";$("eventComposer").scrollIntoView({behavior:"smooth",block:"center"})}
function cancelEventEdit(){$("eventId").value="";$("eventTitle").value="";$("eventDescription").value="";$("eventDate").value="";$("eventType").value="event";$("eventComposerTitle").textContent="Добавить событие";$("eventSaveButton").textContent="Добавить в календарь";$("eventCancelButton").style.display="none"}
async function saveEvent(){try{let id=$("eventId").value;await api("/api/events","POST",{action:id?"update":"create",event_id:id?+id:undefined,title:$("eventTitle").value,description:$("eventDescription").value,event_date:$("eventDate").value,event_type:$("eventType").value});cancelEventEdit();await loadCalendar();alert(id?"Изменения сохранены":"Событие добавлено")}catch(e){alert(e.message)}}
async function deleteEvent(id){if(!confirm("Удалить это событие из школьного календаря?"))return;try{await api("/api/events","POST",{action:"delete",event_id:id});await loadCalendar()}catch(e){alert(e.message)}}
async function loadMaterials(){let d=await api("/api/materials");$("materialList").innerHTML=d.rows.map(m=>`<div class="candidate"><b>${escapeHtml(m.title)}</b><p>${escapeHtml(m.description)}</p><span class="muted">${escapeHtml(m.subject)} · ${escapeHtml(m.class_name||"Класс не указан")}</span><p><a href="${escapeHtml(m.resource_url)}" target="_blank" rel="noopener noreferrer">Открыть материал ↗</a></p></div>`).join("")||"<p class='muted'>Материалов пока нет.</p>";$("materialComposer").classList.toggle("hidden",!["admin","teacher"].includes(me.role))}
async function saveMaterial(){try{if(!$("matClass").value)throw Error("Сначала выберите класс");await api("/api/materials","POST",{class_id:+$("matClass").value,subject_id:+$("matSubject").value,title:$("matTitle").value,description:$("matDescription").value,resource_url:$("matUrl").value});$("matTitle").value="";$("matDescription").value="";$("matUrl").value="";await loadMaterials();alert("Материал добавлен")}catch(e){alert(e.message)}}

async function loadFinalGrades(){try{let d=await api('/api/term-grades');$('finalGradeList').innerHTML=d.rows.map(x=>`<div class="candidate"><b>${escapeHtml(x.student)}</b> · ${escapeHtml(x.subject)} — <b>${x.final_grade}</b><p class="muted">${escapeHtml(x.period)} · ${escapeHtml(x.school_year)} · ${escapeHtml(x.comment||'')}</p></div>`).join('')||'<p class="muted">Итоговых оценок пока нет.</p>';if(me.role==='admin'){$('finalGradeEditor').classList.remove('hidden');let p=await api('/api/people');let kids=p.rows.filter(x=>x.role_label==='ученик');$('finalStudent').innerHTML=kids.map(x=>`<option value="${x.id}">${escapeHtml(x.full_name)}</option>`).join('');let a=await api('/api/academic');$('finalSubject').innerHTML=a.subjects.map(x=>`<option value="${x.id}">${escapeHtml(x.name)}</option>`).join('')}else{$('finalGradeEditor').classList.add('hidden')}}catch(e){$('finalGradeList').textContent=e.message}}
async function saveFinalGrade(){try{await api('/api/term-grades','POST',{student_id:+$('finalStudent').value,subject_id:+$('finalSubject').value,period:$('finalPeriod').value,school_year:$('finalYear').value,final_grade:+$('finalValue').value,comment:$('finalComment').value});await loadFinalGrades();alert('Итоговая оценка сохранена')}catch(e){alert(e.message)}}
async function downloadReport(kind){try{let r=await fetch('/api/export.'+kind,{headers:{'Authorization':'Bearer '+token}});if(!r.ok){let d=await r.json();throw Error(d.error||'Ошибка экспорта')}let blob=await r.blob(),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='YaSchool_report.'+kind;a.click();URL.revokeObjectURL(url)}catch(e){alert(e.message)}}

async function loadTeacherRegistrations(){if(me.role!=="teacher")return;try{let d=await api("/api/teacher/registration-requests");$("teacherRegistrationList").innerHTML=d.rows.map(x=>"<div class='candidate'><b>"+escapeHtml(x.full_name)+"</b> · "+escapeHtml(x.username)+" · "+({student:"Ученик",parent:"Родитель",teacher:"Учитель"}[x.role]||x.role)+" · "+escapeHtml(x.class_name||"без класса")+"<p><button onclick='reviewTeacherRegistration("+x.id+",\"approve\")'>Одобрить</button> <button class='red' onclick='reviewTeacherRegistration("+x.id+",\"reject\")'>Отклонить</button></p></div>").join("")||"Новых заявок нет"}catch(e){$("teacherRegistrationList").textContent=e.message}}
async function reviewTeacherRegistration(id,action){try{await api("/api/teacher/registration-review","POST",{user_id:id,action});await loadTeacherRegistrations()}catch(e){alert(e.message)}}
async function loadAdmin(){if(me.role!=="admin"){$("adminDenied").classList.remove("hidden");$("adminTools").classList.add("hidden");return}$("adminDenied").classList.add("hidden");$("adminTools").classList.remove("hidden");let d=await api("/api/admin/people"),cl=await api("/api/admin/classes");$("classList").innerHTML=cl.rows.map(x=>`<div class="candidate">${escapeHtml(x.name)} · учеников: ${x.student_count}</div>`).join("")||"Нет классов";$("newClass").innerHTML='<option value="">Не назначать</option>'+cl.rows.map(x=>`<option value="${x.id}">${escapeHtml(x.name)}</option>`).join("");let role=$("peopleFilter").value;let rows=d.rows.filter(x=>role==="all"||x.role===role);let labels={student:"Ученик",teacher:"Учитель",parent:"Родитель",admin:"Администрация"};$("adminPeople").innerHTML=rows.map(x=>`<div class="candidate"><b>${escapeHtml(x.full_name)}</b> · ${labels[x.role]} · ${x.class_name?escapeHtml(x.class_name):"без класса"} · ${x.active?"Активен":"Отключён"}<div class="grid"><div><label>Класс</label><select id="personClass${x.id}"><option value="">Без класса</option>${cl.rows.map(c=>`<option value="${c.id}" ${x.class_id===c.id?"selected":""}>${escapeHtml(c.name)}</option>`).join("")}</select></div><div><label>Статус</label><select id="personActive${x.id}"><option value="1" ${x.active?"selected":""}>Активен</option><option value="0" ${!x.active?"selected":""}>Отключён</option></select></div></div><button class="alt" onclick="updatePerson(${x.id},'${x.role}')">Сохранить профиль</button></div>`).join("")||"Пользователей нет";await loadAdminRelations();await loadAdminAudit();await loadTimetableAdmin()}
async function loadTimetableAdmin(){try{let d=await api('/api/admin/timetable');timetableAdminRows=d.lessons;let cfg=d.settings||{};$('bellStart').value=cfg.start_time||'08:00';$('bellDuration').value=cfg.lesson_minutes||45;$('bellShort').value=cfg.short_break_minutes||10;$('bellAfter').value=cfg.long_break_after||3;$('bellLong').value=cfg.long_break_minutes||20;let fill=(id,rows,label)=>$(id).innerHTML=rows.map(x=>`<option value="${x.id}">${escapeHtml(x[label])}</option>`).join('');fill('ttClass',d.classes,'name');fill('ttSubject',d.subjects,'name');fill('ttTeacher',d.teachers,'full_name');$('ttRoom').innerHTML='<option value="">Без кабинета</option>'+d.rooms.map(x=>`<option value="${x.id}">${escapeHtml(x.name)}</option>`).join('');$('ttAdminList').innerHTML=d.lessons.map(x=>`<div class="candidate"><b>${escapeHtml(x.class_name)} · ${['Понедельник','Вторник','Среда','Четверг','Пятница'][x.weekday]} · ${x.lesson_no}-й урок</b><p>${escapeHtml(x.subject)} · ${escapeHtml(x.teacher)} · ${escapeHtml(x.room||'без кабинета')} · ${x.start_time}–${x.end_time}</p><button class="alt" onclick="editTimetableLesson(${x.id})">Изменить</button> <button class="red" onclick="deleteTimetableLesson(${x.id})">Удалить урок</button></div>`).join('')||'<p class="muted">Уроки пока не добавлены.</p>'}catch(e){$('ttStatus').textContent=e.message}}
async function saveBellSettings(){try{let d=await api('/api/admin/timetable-settings','POST',{start_time:$('bellStart').value,lesson_minutes:+$('bellDuration').value,short_break_minutes:+$('bellShort').value,long_break_after:+$('bellAfter').value,long_break_minutes:+$('bellLong').value});$('autoScheduleStatus').textContent='Звонки сохранены. Пересчитано уроков: '+d.updated_lessons+'.';await loadTimetableAdmin();await loadLessons()}catch(e){$('autoScheduleStatus').textContent=e.message}}
async function autoArrangeTimetable(){if(!confirm('Перераспределить существующие уроки по неделе? Предметы, учителя и недельное количество сохранятся.'))return;try{$('autoScheduleStatus').textContent='Идёт расчёт…';let d=await api('/api/admin/timetable/auto-arrange','POST',{});$('autoScheduleStatus').textContent=d.message+' Изменено уроков: '+(d.lessons||0)+'. Улучшающих перестановок: '+d.improvements+'. Уведомлений: '+(d.notified||0)+'.';await loadTimetableAdmin();await loadLessons()}catch(e){$('autoScheduleStatus').textContent=e.message}}
function editTimetableLesson(id){let x=timetableAdminRows.find(item=>item.id===id);if(!x)return;editingTimetableLessonId=x.id;$('ttClass').value=x.class_id;$('ttSubject').value=x.subject_id;$('ttTeacher').value=x.teacher_id;$('ttRoom').value=x.room_id||'';$('ttWeekday').value=x.weekday;$('ttLessonNo').value=x.lesson_no;$('ttStart').value=x.start_time;$('ttEnd').value=x.end_time;$('ttSaveButton').textContent='Сохранить изменения';$('ttCancelButton').style.display='inline-block';$('ttStatus').textContent='Редактирование урока №'+x.id;$('ttClass').scrollIntoView({behavior:'smooth',block:'center'})}
function cancelTimetableEdit(){editingTimetableLessonId=null;$('ttSaveButton').textContent='Добавить урок';$('ttCancelButton').style.display='none';$('ttStatus').textContent='Режим добавления нового урока.'}
async function saveTimetableLesson(){try{let action=editingTimetableLessonId?'update':'create',payload={action,lesson_id:editingTimetableLessonId||undefined,class_id:+$('ttClass').value,subject_id:+$('ttSubject').value,teacher_id:+$('ttTeacher').value,room_id:$('ttRoom').value?+$('ttRoom').value:null,weekday:+$('ttWeekday').value,lesson_no:+$('ttLessonNo').value,start_time:$('ttStart').value,end_time:$('ttEnd').value};let d=await api('/api/admin/lessons','POST',payload);$('ttStatus').textContent=(action==='update'?'Изменения расписания сохранены.':'Урок добавлен.')+' Уведомлено пользователей: '+(d.notified||0)+'.';cancelTimetableEdit();await loadTimetableAdmin();await loadLessons()}catch(e){$('ttStatus').textContent=e.message}}
async function deleteTimetableLesson(id){if(!confirm('Удалить урок из расписания?'))return;try{let d=await api('/api/admin/lessons','POST',{action:'delete',lesson_id:id});if(editingTimetableLessonId===id)cancelTimetableEdit();$('ttStatus').textContent='Урок удалён. Уведомлено пользователей: '+(d.notified||0)+'.';await loadTimetableAdmin();await loadLessons()}catch(e){$('ttStatus').textContent=e.message}}
async function loadAdminAudit(){try{let d=await api('/api/admin/audit?limit='+($('auditLimit')?.value||100));auditRows=d.rows||[];renderAudit()}catch(e){$('auditList').textContent=e.message}}
function renderAudit(){let q=($('auditFilter')?.value||'').trim().toLowerCase();let rows=auditRows.filter(x=>(x.action+' '+x.details+' '+x.actor).toLowerCase().includes(q));$('auditList').innerHTML=rows.map(x=>`<div class="candidate"><b>${escapeHtml(x.action)}</b> · ${escapeHtml(x.actor)}<p class="muted">${escapeHtml(x.created_at)}</p><div>${escapeHtml(x.details)}</div></div>`).join('')||'<p class="muted">Нет подходящих записей.</p>'}
async function downloadBackup(){try{$('backupStatus').textContent='Подготовка копии…';let r=await fetch('/api/admin/backup',{headers:{'Authorization':'Bearer '+token}});if(!r.ok){let d=await r.json();throw Error(d.error||'Не удалось создать копию')}let blob=await r.blob(),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='YaSchool_backup_'+new Date().toISOString().slice(0,10)+'.db';document.body.appendChild(a);a.click();a.remove();URL.revokeObjectURL(url);$('backupStatus').textContent='Резервная копия подготовлена.';await loadAdminAudit()}catch(e){$('backupStatus').textContent=e.message}}
async function createClass(){try{await api('/api/admin/classes','POST',{name:$('newClassName').value});$('newClassName').value='';await loadAdmin();alert('Класс создан')}catch(e){alert(e.message)}}
async function createPerson(){try{await api('/api/admin/people','POST',{username:$('newUsername').value,full_name:$('newFullName').value,role:$('newRole').value,class_id:$('newClass').value||null,password:$('newPassword').value});$('newUsername').value='';$('newFullName').value='';$('newPassword').value='';await loadAdmin();alert('Учётная запись создана')}catch(e){alert(e.message)}}
async function updatePerson(id,role){try{let class_id=$('personClass'+id).value||null,active=$('personActive'+id).value==='1';await api('/api/admin/people/update','POST',{user_id:id,role,class_id,active});await loadAdmin();alert('Профиль обновлён')}catch(e){alert(e.message)}}
async function loadAdminRelations(){let d=await api('/api/admin/relations');let parents=d.people.filter(x=>x.role==='parent'),students=d.people.filter(x=>x.role==='student'),teachers=d.people.filter(x=>x.role==='teacher');$('linkParent').innerHTML=parents.map(x=>`<option value="${x.id}">${escapeHtml(x.full_name)}</option>`).join('');$('linkStudent').innerHTML=students.map(x=>`<option value="${x.id}">${escapeHtml(x.full_name)} · ${escapeHtml(x.class_name||'без класса')}</option>`).join('');$('qualTeacher').innerHTML=teachers.map(x=>`<option value="${x.id}">${escapeHtml(x.full_name)}</option>`).join('');$('qualSubject').innerHTML=d.subjects.map(x=>`<option value="${x.id}">${escapeHtml(x.name)}</option>`).join('');$('parentLinks').innerHTML=d.links.map(x=>`<div class="candidate">${escapeHtml(x.parent)} → ${escapeHtml(x.student)} <button class="red" onclick="removeParentLink(${x.parent_id},${x.student_id})">Удалить связь</button></div>`).join('')||'Связей пока нет';$('qualificationList').innerHTML=d.qualifications.map(x=>`<div class="candidate">${escapeHtml(x.teacher)} · ${escapeHtml(x.subject)} <button class="red" onclick="removeQualification(${x.teacher_id},${x.subject_id})">Удалить</button></div>`).join('')||'Квалификации не назначены'}
async function addParentLink(){try{await api('/api/admin/relations/link','POST',{parent_id:+$('linkParent').value,student_id:+$('linkStudent').value});await loadAdminRelations();alert('Связь добавлена')}catch(e){alert(e.message)}}
async function removeParentLink(parent_id,student_id){try{await api('/api/admin/relations/unlink','POST',{parent_id,student_id});await loadAdminRelations()}catch(e){alert(e.message)}}
async function addQualification(){try{await api('/api/admin/relations/qualification','POST',{teacher_id:+$('qualTeacher').value,subject_id:+$('qualSubject').value});await loadAdminRelations();alert('Квалификация назначена')}catch(e){alert(e.message)}}
async function removeQualification(teacher_id,subject_id){try{await api('/api/admin/relations/unqualification','POST',{teacher_id,subject_id});await loadAdminRelations()}catch(e){alert(e.message)}}
$("absDate").value=new Date().toISOString().slice(0,10);
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    server_version = "YaSchool"
    sys_version = ""

    def sendj(self, status, obj):
        b=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(b)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Permissions-Policy","camera=(), microphone=(), geolocation=()")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        self.send_header("Cross-Origin-Opener-Policy","same-origin")
        self.end_headers()
        self.wfile.write(b)
    def body(self):
        """Read a bounded JSON object; reject ambiguous or oversized requests."""
        if self.headers.get("Transfer-Encoding"):
            raise ValueError("Передача тела запроса в таком формате не поддерживается")
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            raise ValueError("Ожидается JSON-запрос")
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            raise ValueError("Не указан размер запроса")
        try:
            n = int(raw_length)
        except (TypeError, ValueError):
            raise ValueError("Некорректный размер запроса")
        if n < 0 or n > MAX_REQUEST_BODY_BYTES:
            raise ValueError("Размер запроса превышает допустимый предел")
        raw = self.rfile.read(n)
        if len(raw) != n:
            raise ValueError("Запрос передан не полностью")
        value = json.loads(raw or b"{}")
        if not isinstance(value, dict):
            raise ValueError("Тело запроса должно быть JSON-объектом")
        return value
    def require(self):
        u=user_from_token(self)
        if not u:self.sendj(401,{"error":"Войдите в систему"})
        return u
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/healthz":
            try:
                with conn() as c:
                    c.execute("SELECT 1").fetchone()
                self.sendj(200,{"status":"ok","service":"yaschool"})
            except sqlite3.Error:
                self.sendj(503,{"status":"unavailable","service":"yaschool"})
            return
        if path=="/":
            b=PAGE.encode();self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Content-Length",str(len(b)));self.send_header("X-Content-Type-Options","nosniff");self.send_header("Referrer-Policy","same-origin");self.send_header("X-Frame-Options","DENY");self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'");self.send_header("Permissions-Policy","camera=(), microphone=(), geolocation=()");self.send_header("Cross-Origin-Resource-Policy","same-origin");self.send_header("Cross-Origin-Opener-Policy","same-origin");self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(b);return
        if path=="/api/school/teachers":
            self.sendj(200,{"school":"МОБУГ №2 им. И. С. Колесникова, г. Новокубанск","rows":[dict(x,verified=False,photo_url=None) for x in SCHOOL_TEACHERS],"source_note":"Открытые муниципальные и профессиональные публикации; требуется сверка администрацией школы."}); return
        if path=="/api/subjects":
            self.sendj(200,{"categories":SUBJECT_CATALOG,"source_note":"Базовый расширенный каталог YaSchool по учебным предметам и курсам, встречающимся в конфигурациях СГО. Это не выгрузка закрытой базы СГО: конкретный перечень, сокращения и обязательность задаются школой и учебным планом."}); return
        u=self.require()
        if not u:return
        with conn() as c:
            if path=="/api/me": self.sendj(200,{"user":u}); return
            if path=="/api/teacher/registration-requests":
                if u["role"]!="teacher": self.sendj(403,{"error":"Только учитель может просматривать заявки"}); return
                rows=c.execute("""SELECT id,username,full_name,role,class_id FROM users
                    WHERE active=0 AND role IN ('student','parent') AND class_id IN
                    (SELECT DISTINCT class_id FROM lessons WHERE teacher_id=?)
                    ORDER BY id""",(u["id"],)).fetchall()
                out=[]
                for x in rows:
                    cl=c.execute("SELECT name FROM classes WHERE id=?",(x["class_id"],)).fetchone() if x["class_id"] else None
                    out.append({"id":x["id"],"username":x["username"],"full_name":x["full_name"],"role":x["role"],"class_name":cl["name"] if cl else ""})
                self.sendj(200,{"rows":out}); return
            if path=="/api/lessons":
                qs=parse_qs(urlparse(self.path).query)
                try: selected=date.fromisoformat(qs.get("date",[date.today().isoformat()])[0])
                except ValueError: selected=date.today()
                rows=c.execute("""SELECT l.id,l.class_id,l.weekday,l.lesson_no,l.start_time,l.end_time,
                    s.name subject,t.full_name teacher,t.id teacher_id,r.name room
                    FROM lessons l JOIN subjects s ON s.id=l.subject_id
                    JOIN users t ON t.id=l.teacher_id LEFT JOIN rooms r ON r.id=l.room_id
                    ORDER BY l.weekday,l.lesson_no""").fetchall()
                if u["role"] == "student":
                    rows = [x for x in rows if x["class_id"] == u["class_id"]]
                elif u["role"] == "parent":
                    allowed_classes = {x["class_id"] for x in c.execute("SELECT st.class_id FROM parent_links p JOIN users st ON st.id=p.student_id WHERE p.parent_id=? AND st.class_id IS NOT NULL", (u["id"],)).fetchall()}
                    rows = [x for x in rows if x["class_id"] in allowed_classes]
                elif u["role"] == "teacher":
                    rows = [x for x in rows if x["teacher_id"] == u["id"]]
                out=[]
                # Обычные уроки выбранного дня, кроме тех, которые перенесены с этой даты.
                for x in rows:
                    moved=c.execute("""SELECT id,new_date,note FROM lesson_date_changes
                        WHERE lesson_id=? AND original_date=?""",(x["id"],selected.isoformat())).fetchone()
                    if x["weekday"]!=selected.weekday() or moved:
                        continue
                    d=dict(x);d["substitute"]=None;d["substitute_teacher_id"]=None
                    d["schedule_date"]=selected.isoformat();d["is_moved"]=False;d["change_note"]=""
                    sub=c.execute("SELECT u.id,u.full_name FROM lesson_substitutions z JOIN users u ON u.id=z.substitute_teacher_id WHERE z.lesson_id=? AND z.substitution_date=?",(x["id"],selected.isoformat())).fetchone()
                    if sub:d["substitute"]=sub["full_name"];d["substitute_teacher_id"]=sub["id"]
                    out.append(d)
                # Уроки, перенесённые НА выбранную дату, добавляются даже если это другой день недели.
                moved_rows=c.execute("""SELECT l.id,l.class_id,l.weekday,l.lesson_no,l.start_time,l.end_time,
                    s.name subject,t.full_name teacher,t.id teacher_id,r.name room,
                    x.note change_note
                    FROM lesson_date_changes x JOIN lessons l ON l.id=x.lesson_id
                    JOIN subjects s ON s.id=l.subject_id JOIN users t ON t.id=l.teacher_id
                    LEFT JOIN rooms r ON r.id=l.room_id
                    WHERE x.new_date=? ORDER BY l.start_time,l.lesson_no""",(selected.isoformat(),)).fetchall()
                for x in moved_rows:
                    d=dict(x);d["substitute"]=None;d["substitute_teacher_id"]=None
                    d["schedule_date"]=selected.isoformat();d["is_moved"]=True
                    sub=c.execute("SELECT u.id,u.full_name FROM lesson_substitutions z JOIN users u ON u.id=z.substitute_teacher_id WHERE z.lesson_id=? AND z.substitution_date=?",(x["id"],selected.isoformat())).fetchone()
                    if sub:d["substitute"]=sub["full_name"];d["substitute_teacher_id"]=sub["id"]
                    out.append(d)
                out.sort(key=lambda item:(item["start_time"],item["lesson_no"]))
                self.sendj(200,{"rows":out,"date":selected.isoformat()})
            elif path=="/api/requests":
                if u["role"]!="admin":
                    rows=c.execute("SELECT * FROM absence_requests WHERE teacher_id=? ORDER BY id DESC",(u["id"],)).fetchall()
                else: rows=c.execute("SELECT * FROM absence_requests ORDER BY id DESC").fetchall()
                result=[]
                for r in rows:
                    ids=[int(v) for v in r["lesson_ids"].split(",") if v]
                    lesson_rows=[]
                    for lid in ids:
                        l=c.execute("""SELECT l.id,l.weekday,l.lesson_no,s.name subject,l.start_time,l.end_time
                          FROM lessons l JOIN subjects s ON s.id=l.subject_id WHERE l.id=?""",(lid,)).fetchone()
                        if l:lesson_rows.append(dict(l))
                    proposals=[]
                    for l in lesson_rows:
                        p=c.execute("""SELECT z.id,z.status,u.full_name candidate FROM substitutions z
                          JOIN users u ON u.id=z.substitute_teacher_id WHERE z.absence_request_id=? AND z.lesson_id=?""",(r["id"],l["id"])).fetchone()
                        if p:
                            proposals.append({"id":p["id"],"status":p["status"],"candidate":p["full_name"],
                              "lesson":f'{l["lesson_no"]}-й урок · {l["subject"]}',"reason":"Предметная квалификация и отсутствие конфликта в этом слоте проверены"})
                    teacher=c.execute("SELECT full_name FROM users WHERE id=?",(r["teacher_id"],)).fetchone()
                    daynames=["Пн","Вт","Ср","Чт","Пт"]
                    summary=", ".join(f'{daynames[l["weekday"]]}: {l["lesson_no"]}. {l["subject"]}' for l in lesson_rows)
                    swaps=[]
                    for l in lesson_rows:
                        found=c.execute("""SELECT p.id,p.status,l2.weekday,l2.lesson_no,s2.name subject,u2.full_name teacher
                          FROM lesson_swap_proposals p JOIN lessons l2 ON l2.id=p.swap_lesson_id
                          JOIN subjects s2 ON s2.id=l2.subject_id JOIN users u2 ON u2.id=l2.teacher_id
                          WHERE p.absence_request_id=? AND p.absent_lesson_id=?""",(r["id"],l["id"])).fetchall()
                        for sp in found:
                            swaps.append({"id":sp["id"],"status":sp["status"],"lesson":f'{l["lesson_no"]}-й урок · {l["subject"]}',"swap_lesson":f'{sp["lesson_no"]}-й урок · {sp["subject"]} ({sp["teacher"]})',"target_weekday":sp["weekday"]})
                    result.append({"id":r["id"],"teacher":teacher["full_name"],"absence_date":r["absence_date"],
                      "status":r["status"],"status_label":{"pending":"Ожидает решения","approved":"Обработана","rejected":"Отклонена"}[r["status"]],
                      "lesson_summary":summary,"note":r["note"],"proposals":proposals,"swaps":swaps})
                self.sendj(200,{"rows":result})
            elif path=="/api/academic":
                query=urlparse(self.path).query
                requested=None
                if "student_id=" in query:
                    try:requested=int(query.split("student_id=")[-1].split("&")[0])
                    except ValueError:requested=-1
                if u["role"]=="student": student_id=u["id"]
                elif u["role"]=="parent":
                    links=c.execute("SELECT student_id FROM parent_links WHERE parent_id=?",(u["id"],)).fetchall()
                    allowed_ids=[x["student_id"] for x in links]
                    student_id=requested if requested in allowed_ids else (allowed_ids[0] if allowed_ids else -1)
                    children=c.execute("SELECT u.id,u.full_name FROM parent_links p JOIN users u ON u.id=p.student_id WHERE p.parent_id=?",(u["id"],)).fetchall()
                elif u["role"]=="teacher":
                    student_id=requested if requested and c.execute("SELECT id FROM users WHERE id=? AND role='student'",(requested,)).fetchone() else -1
                else:
                    student_id=requested
                grades=[];homework=[]
                if student_id:
                    st=c.execute("SELECT id,class_id FROM users WHERE id=? AND role='student'",(student_id,)).fetchone()
                    if st and (u["role"]=="admin" or u["role"]=="teacher" and c.execute("SELECT 1 FROM lessons WHERE teacher_id=? AND class_id=? LIMIT 1",(u["id"],st["class_id"])).fetchone() or u["role"]=="student" and student_id==u["id"] or u["role"]=="parent" and student_id in [x["student_id"] for x in c.execute("SELECT student_id FROM parent_links WHERE parent_id=?",(u["id"],)).fetchall()]):
                        grades=[dict(x) for x in c.execute("""SELECT g.id,g.subject_id,g.grade,g.comment,g.created_at,s.name subject,t.full_name teacher FROM grades g
                          JOIN subjects s ON s.id=g.subject_id JOIN users t ON t.id=g.teacher_id WHERE g.student_id=? ORDER BY g.id DESC""",(student_id,)).fetchall()]
                        subject_averages=[dict(x) for x in c.execute("""SELECT s.id subject_id,s.name subject,COUNT(g.id) count,ROUND(AVG(g.grade),2) average
                          FROM subjects s LEFT JOIN grades g ON g.subject_id=s.id AND g.student_id=?
                          WHERE s.id IN (SELECT subject_id FROM lessons WHERE class_id=?) OR g.id IS NOT NULL
                          GROUP BY s.id ORDER BY s.name""",(student_id,st["class_id"])).fetchall()]
                        homework=[dict(x) for x in c.execute("""SELECT h.id,h.title,h.description,h.due_date,s.name subject,
                          hs.status submission_status,hs.submitted_at,hs.teacher_comment
                          FROM homework h JOIN subjects s ON s.id=h.subject_id
                          LEFT JOIN homework_submissions hs ON hs.homework_id=h.id AND hs.student_id=?
                          WHERE h.class_id=? ORDER BY h.due_date,h.id""",(student_id,st["class_id"])).fetchall()]
                if u["role"]=="teacher":
                    subjects=[dict(x) for x in c.execute("SELECT DISTINCT s.id,s.name FROM subjects s JOIN lessons l ON l.subject_id=s.id WHERE l.teacher_id=? ORDER BY s.name",(u["id"],)).fetchall()]
                    classes=[dict(x) for x in c.execute("SELECT DISTINCT cl.id,cl.name FROM classes cl JOIN lessons l ON l.class_id=cl.id WHERE l.teacher_id=? ORDER BY cl.name",(u["id"],)).fetchall()]
                elif u["role"]=="admin":
                    subjects=[dict(x) for x in c.execute("SELECT id,name FROM subjects ORDER BY name").fetchall()]
                    classes=[dict(x) for x in c.execute("SELECT id,name FROM classes ORDER BY name").fetchall()]
                else:
                    subjects=[];classes=[]
                result={"grades":grades,"homework":homework,"subjects":subjects,"classes":classes,"subject_averages":subject_averages if student_id and 'subject_averages' in locals() else []}
                if u["role"]=="parent":result["children"]=[dict(x) for x in children]
                self.sendj(200,result)
            elif path=="/api/attendance":
                qs=parse_qs(urlparse(self.path).query)
                try: day=date.fromisoformat(qs.get("date",[date.today().isoformat()])[0]).isoformat()
                except ValueError:self.sendj(400,{"error":"Некорректная дата"});return
                try:lesson_id=int(qs.get("lesson_id",["0"])[0] or 0)
                except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный номер урока"});return
                baseq="SELECT a.*,st.full_name student,l.lesson_no,s.name subject FROM attendance a JOIN users st ON st.id=a.student_id JOIN lessons l ON l.id=a.lesson_id JOIN subjects s ON s.id=l.subject_id WHERE a.attendance_date=?"
                args=[day]
                if u["role"] in ("teacher","admin"):
                    if lesson_id:baseq+=" AND a.lesson_id=?";args.append(lesson_id)
                    if u["role"]=="teacher":baseq+=" AND (l.teacher_id=? OR EXISTS(SELECT 1 FROM lesson_substitutions z WHERE z.lesson_id=l.id AND z.substitution_date=? AND z.substitute_teacher_id=?))";args.extend([u["id"],day,u["id"]])
                elif u["role"]=="student":baseq+=" AND a.student_id=?";args.append(u["id"])
                elif u["role"]=="parent":baseq+=" AND a.student_id IN (SELECT student_id FROM parent_links WHERE parent_id=?)";args.append(u["id"])
                else:baseq+=" AND 1=0"
                rows=c.execute(baseq+" ORDER BY l.lesson_no,st.full_name",args).fetchall()
                self.sendj(200,{"rows":[dict(r) for r in rows],"date":day})
            elif path=="/api/reports":
                if u["role"] not in ("teacher","admin"):
                    self.sendj(403,{"error":"Отчёты доступны учителям и администрации"});return
                grade_scope=" WHERE g.student_id IN (SELECT DISTINCT st.id FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.role='student' AND l.teacher_id=?)" if u["role"]=="teacher" else ""
                att_scope=" WHERE a.student_id IN (SELECT DISTINCT st.id FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.role='student' AND l.teacher_id=?)" if u["role"]=="teacher" else ""
                args=(u["id"],) if u["role"]=="teacher" else ()
                grades=c.execute("SELECT st.full_name student,s.name subject,ROUND(AVG(g.grade),2) average,COUNT(*) count FROM grades g JOIN users st ON st.id=g.student_id JOIN subjects s ON s.id=g.subject_id"+grade_scope+" GROUP BY st.id,s.id ORDER BY st.full_name,s.name",args).fetchall()
                attendance=c.execute("SELECT st.full_name student,a.status,COUNT(*) count FROM attendance a JOIN users st ON st.id=a.student_id"+att_scope+" GROUP BY st.id,a.status ORDER BY st.full_name,a.status",args).fetchall()
                self.sendj(200,{"grades":[dict(x) for x in grades],"attendance":[dict(x) for x in attendance]})
            elif path=="/api/term-grades":
                if u["role"]=="student": filt="WHERE tg.student_id=?"; args=(u["id"],)
                elif u["role"]=="parent": filt="WHERE tg.student_id IN (SELECT student_id FROM parent_links WHERE parent_id=?)"; args=(u["id"],)
                elif u["role"]=="teacher": filt="WHERE tg.student_id IN (SELECT DISTINCT st.id FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.role='student' AND l.teacher_id=?)"; args=(u["id"],)
                elif u["role"]=="admin": filt=""; args=()
                else: self.sendj(403,{"error":"Нет доступа"}); return
                rows=c.execute("SELECT tg.*,st.full_name student,s.name subject FROM term_grades tg JOIN users st ON st.id=tg.student_id JOIN subjects s ON s.id=tg.subject_id "+filt+" ORDER BY st.full_name,s.name,tg.id",args).fetchall()
                self.sendj(200,{"rows":[dict(x) for x in rows]})
            elif path in ("/api/export.xlsx","/api/export.pdf"):
                if u["role"] not in ("teacher","admin"):
                    self.sendj(403,{"error":"Экспорт доступен учителям и администрации"}); return
                grade_scope=" WHERE g.student_id IN (SELECT DISTINCT st.id FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.role='student' AND l.teacher_id=?)" if u["role"]=="teacher" else ""
                att_scope=" WHERE a.student_id IN (SELECT DISTINCT st.id FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.role='student' AND l.teacher_id=?)" if u["role"]=="teacher" else ""
                final_scope=" WHERE tg.student_id IN (SELECT DISTINCT st.id FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.role='student' AND l.teacher_id=?)" if u["role"]=="teacher" else ""
                args=(u["id"],) if u["role"]=="teacher" else ()
                grade_rows=c.execute("SELECT st.full_name student,s.name subject,ROUND(AVG(g.grade),2) average,COUNT(*) count FROM grades g JOIN users st ON st.id=g.student_id JOIN subjects s ON s.id=g.subject_id"+grade_scope+" GROUP BY st.id,s.id ORDER BY st.full_name,s.name",args).fetchall()
                att_rows=c.execute("SELECT st.full_name student,a.status,COUNT(*) count FROM attendance a JOIN users st ON st.id=a.student_id"+att_scope+" GROUP BY st.id,a.status ORDER BY st.full_name,a.status",args).fetchall()
                final_rows=c.execute("SELECT st.full_name student,s.name subject,tg.period,tg.school_year,tg.final_grade FROM term_grades tg JOIN users st ON st.id=tg.student_id JOIN subjects s ON s.id=tg.subject_id"+final_scope+" ORDER BY st.full_name,s.name,tg.period",args).fetchall()
                if path.endswith('.xlsx'):
                    from openpyxl import Workbook
                    from openpyxl.styles import Font, PatternFill
                    wb=Workbook(); ws=wb.active; ws.title='Средний балл'; ws.append(['Ученик','Предмет','Средний балл','Количество оценок'])
                    for row in grade_rows: ws.append(list(row))
                    ws2=wb.create_sheet('Посещаемость');ws2.append(['Ученик','Статус','Количество'])
                    for row in att_rows:ws2.append(list(row))
                    ws3=wb.create_sheet('Итоговые оценки');ws3.append(['Ученик','Предмет','Период','Учебный год','Оценка'])
                    for row in final_rows:ws3.append(list(row))
                    for sh in wb.worksheets:
                        sh.freeze_panes='A2';sh.auto_filter.ref=sh.dimensions
                        for cell in sh[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='274C77')
                        for col in sh.columns:
                            letter=col[0].column_letter;sh.column_dimensions[letter].width=min(38,max(14,max(len(str(x.value or '')) for x in col)+2))
                    out=io.BytesIO();wb.save(out);payload=out.getvalue();ctype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';name='YaSchool_report.xlsx'
                else:
                    from reportlab.lib.pagesizes import A4
                    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
                    from reportlab.lib import colors
                    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
                    from reportlab.pdfbase import pdfmetrics
                    from reportlab.pdfbase.ttfonts import TTFont
                    out=io.BytesIO();doc=SimpleDocTemplate(out,pagesize=A4);styles=getSampleStyleSheet()
                    font_path=str(Path(__file__).with_name('DejaVuSans.ttf'))
                    if Path(font_path).exists():pdfmetrics.registerFont(TTFont('DejaVu',font_path));styles['Normal'].fontName='DejaVu';styles['Title'].fontName='DejaVu'
                    story=[Paragraph('YaSchool — сводный отчёт',styles['Title']),Spacer(1,12),Paragraph('Средний балл по предметам',styles['Heading2'])]
                    data=[['Ученик','Предмет','Средний','Оценок']]+[[str(x['student']),str(x['subject']),str(x['average']),str(x['count'])] for x in grade_rows]
                    t=Table(data,repeatRows=1);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#274C77')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.4,colors.grey),('FONTSIZE',(0,0),(-1,-1),8)]));story.extend([t,Spacer(1,14),Paragraph('Посещаемость',styles['Heading2'])])
                    data=[['Ученик','Статус','Количество']]+[[str(x['student']),str(x['status']),str(x['count'])] for x in att_rows];t=Table(data,repeatRows=1);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#274C77')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.4,colors.grey),('FONTSIZE',(0,0),(-1,-1),8)]));story.extend([t,Spacer(1,14),Paragraph('Итоговые оценки',styles['Heading2'])])
                    data=[['Ученик','Предмет','Период','Год','Оценка']]+[[str(x['student']),str(x['subject']),str(x['period']),str(x['school_year']),str(x['final_grade'])] for x in final_rows];t=Table(data,repeatRows=1);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#274C77')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.4,colors.grey),('FONTSIZE',(0,0),(-1,-1),7)]));story.append(t);doc.build(story);payload=out.getvalue();ctype='application/pdf';name='YaSchool_report.pdf'
                self.send_response(200);self.send_header('Content-Type',ctype);self.send_header('Content-Disposition',f'attachment; filename="{name}"');self.send_header('Content-Length',str(len(payload)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(payload)
            elif path=="/api/events":
                qs=parse_qs(urlparse(self.path).query);filters=["e.audience IN ('all',?)"];args=[u["role"]]
                event_type=qs.get("type",[""])[0]
                if event_type in ("event","exam","holiday"):filters.append("e.event_type=?");args.append(event_type)
                from_date=qs.get("from",[""])[0]
                if from_date:
                    try:from_date=date.fromisoformat(from_date).isoformat()
                    except ValueError:self.sendj(400,{"error":"Некорректная дата фильтра"});return
                    filters.append("e.event_date>=?");args.append(from_date)
                to_date=qs.get("to",[""])[0]
                if to_date:
                    try:to_date=date.fromisoformat(to_date).isoformat()
                    except ValueError:self.sendj(400,{"error":"Некорректная конечная дата фильтра"});return
                    filters.append("e.event_date<=?");args.append(to_date)
                rows=c.execute("SELECT e.*,u.full_name author FROM school_events e JOIN users u ON u.id=e.author_id WHERE "+" AND ".join(filters)+" ORDER BY e.event_date,e.id",args).fetchall()
                labels={"event":"Мероприятие","exam":"Контрольная / экзамен","holiday":"Каникулы / выходной"}
                self.sendj(200,{"rows":[{"id":r["id"],"author_id":r["author_id"],"author":r["author"],"title":r["title"],"description":r["description"],"event_date":r["event_date"],"event_type":r["event_type"],"type_label":labels.get(r["event_type"],"Событие")} for r in rows]})
            elif path=="/api/lesson-changes":
                if u["role"]=="admin":
                    scope="1=1";args=[]
                elif u["role"]=="teacher":
                    scope="l.teacher_id=?";args=[u["id"]]
                elif u["role"]=="student":
                    scope="l.class_id=(SELECT class_id FROM users WHERE id=?)";args=[u["id"]]
                else:
                    scope="l.class_id IN (SELECT st.class_id FROM parent_links pl JOIN users st ON st.id=pl.student_id WHERE pl.parent_id=?)";args=[u["id"]]
                rows=c.execute(f"""SELECT x.id,x.original_date,x.new_date,x.note,cl.name class_name,s.name subject,l.lesson_no,l.start_time,l.end_time,t.full_name teacher
                  FROM lesson_date_changes x JOIN lessons l ON l.id=x.lesson_id JOIN classes cl ON cl.id=l.class_id JOIN subjects s ON s.id=l.subject_id JOIN users t ON t.id=l.teacher_id
                  WHERE {scope} ORDER BY x.new_date,x.original_date""",args).fetchall()
                self.sendj(200,{"rows":[dict(r) for r in rows]})
            elif path=="/api/materials":
                if u["role"]=="admin":
                    rows=c.execute("""SELECT m.*,s.name subject,cl.name class_name FROM learning_materials m JOIN subjects s ON s.id=m.subject_id JOIN classes cl ON cl.id=m.class_id ORDER BY m.id DESC""").fetchall()
                elif u["role"]=="teacher":
                    rows=c.execute("""SELECT m.*,s.name subject,cl.name class_name FROM learning_materials m JOIN subjects s ON s.id=m.subject_id JOIN classes cl ON cl.id=m.class_id WHERE m.class_id IN (SELECT class_id FROM lessons WHERE teacher_id=?) ORDER BY m.id DESC""",(u["id"],)).fetchall()
                elif u["role"]=="student":
                    rows=c.execute("""SELECT m.*,s.name subject,cl.name class_name FROM learning_materials m JOIN subjects s ON s.id=m.subject_id JOIN classes cl ON cl.id=m.class_id WHERE m.class_id=? ORDER BY m.id DESC""",(u["class_id"],)).fetchall()
                elif u["role"]=="parent":
                    rows=c.execute("""SELECT m.*,s.name subject,cl.name class_name FROM learning_materials m JOIN subjects s ON s.id=m.subject_id JOIN classes cl ON cl.id=m.class_id WHERE m.class_id IN (SELECT st.class_id FROM parent_links pl JOIN users st ON st.id=pl.student_id WHERE pl.parent_id=?) ORDER BY m.id DESC""",(u["id"],)).fetchall()
                else: rows=[]
                self.sendj(200,{"rows":[{"title":r["title"],"description":r["description"],"resource_url":r["resource_url"],"subject":r["subject"],"class_name":r["class_name"]} for r in rows]})
            elif path=="/api/admin/audit":
                if u["role"]!="admin":self.sendj(403,{"error":"Доступ только для администрации"});return
                try:limit=max(1,min(200,int(parse_qs(urlparse(self.path).query).get("limit",["100"])[0])))
                except ValueError:limit=100
                rows=c.execute("""SELECT a.action,a.details,a.created_at,COALESCE(u.full_name,'Система') actor
                  FROM audit_log a LEFT JOIN users u ON u.id=a.actor_id ORDER BY a.id DESC LIMIT ?""",(limit,)).fetchall()
                self.sendj(200,{"rows":[dict(x) for x in rows]})
            elif path=="/api/admin/backup":
                if u["role"]!="admin":self.sendj(403,{"error":"Резервную копию может скачать только администрация"});return
                audit(c,u["id"],"database_backup_created","Администратор скачал резервную копию базы данных")
                c.commit()
                temp_path=None
                try:
                    with tempfile.NamedTemporaryFile(prefix="yaschool_backup_",suffix=".db",delete=False) as tmp:temp_path=Path(tmp.name)
                    dest=sqlite3.connect(str(temp_path))
                    c.backup(dest)
                    dest.close()
                    payload=temp_path.read_bytes()
                finally:
                    if temp_path and temp_path.exists():temp_path.unlink()
                self.send_response(200);self.send_header("Content-Type","application/octet-stream")
                self.send_header("Content-Disposition","attachment; filename=YaSchool_backup.db")
                self.send_header("Content-Length",str(len(payload)));self.send_header("Cache-Control","no-store")
                self.end_headers();self.wfile.write(payload)
            elif path=="/api/admin/relations":
                if u["role"]!="admin":self.sendj(403,{"error":"Доступ только для администрации"});return
                people=c.execute("SELECT u.id,u.full_name,u.role,cl.name class_name FROM users u LEFT JOIN classes cl ON cl.id=u.class_id WHERE u.active=1 ORDER BY u.full_name").fetchall()
                links=c.execute("SELECT p.parent_id,p.student_id,a.full_name parent,b.full_name student FROM parent_links p JOIN users a ON a.id=p.parent_id JOIN users b ON b.id=p.student_id ORDER BY a.full_name,b.full_name").fetchall()
                quals=c.execute("SELECT ts.teacher_id,ts.subject_id,u.full_name teacher,s.name subject FROM teacher_subjects ts JOIN users u ON u.id=ts.teacher_id JOIN subjects s ON s.id=ts.subject_id ORDER BY u.full_name,s.name").fetchall()
                subjects=c.execute("SELECT id,name FROM subjects ORDER BY name").fetchall()
                self.sendj(200,{"people":[dict(x) for x in people],"links":[dict(x) for x in links],"qualifications":[dict(x) for x in quals],"subjects":[dict(x) for x in subjects]})
            elif path=="/api/admin/timetable":
                if u["role"]!="admin":self.sendj(403,{"error":"Конструктор расписания доступен администрации"});return
                classes=c.execute("SELECT id,name FROM classes ORDER BY name").fetchall()
                subjects=c.execute("SELECT id,name FROM subjects ORDER BY name").fetchall()
                teachers=c.execute("SELECT id,full_name FROM users WHERE role='teacher' AND active=1 ORDER BY full_name").fetchall()
                rooms=c.execute("SELECT id,name FROM rooms ORDER BY name").fetchall()
                lessons=c.execute("""SELECT l.id,l.class_id,l.subject_id,l.teacher_id,l.room_id,l.weekday,l.lesson_no,l.start_time,l.end_time,cl.name class_name,s.name subject,t.full_name teacher,r.name room
                  FROM lessons l JOIN classes cl ON cl.id=l.class_id JOIN subjects s ON s.id=l.subject_id JOIN users t ON t.id=l.teacher_id LEFT JOIN rooms r ON r.id=l.room_id
                  ORDER BY l.weekday,l.lesson_no,cl.name""").fetchall()
                settings=c.execute("SELECT start_time,lesson_minutes,short_break_minutes,long_break_after,long_break_minutes FROM timetable_settings WHERE id=1").fetchone()
                self.sendj(200,{"classes":[dict(x) for x in classes],"subjects":[dict(x) for x in subjects],"teachers":[dict(x) for x in teachers],"rooms":[dict(x) for x in rooms],"lessons":[dict(x) for x in lessons],"settings":dict(settings) if settings else {"start_time":"08:00","lesson_minutes":45,"short_break_minutes":10,"long_break_after":3,"long_break_minutes":20}})
            elif path=="/api/admin/classes":
                if u["role"]!="admin":self.sendj(403,{"error":"Только администрация может управлять классами"});return
                rows=c.execute("SELECT cl.id,cl.name,COUNT(us.id) student_count FROM classes cl LEFT JOIN users us ON us.class_id=cl.id AND us.role='student' AND us.active=1 GROUP BY cl.id ORDER BY cl.name").fetchall()
                self.sendj(200,{"rows":[dict(r) for r in rows]})
            elif path=="/api/admin/people":
                if u["role"]!="admin":self.sendj(403,{"error":"Доступ только для администрации"});return
                rows=c.execute("SELECT us.id,us.full_name,us.role,us.class_id,cl.name class_name,us.active FROM users us LEFT JOIN classes cl ON cl.id=us.class_id ORDER BY us.role,us.full_name").fetchall()
                self.sendj(200,{"rows":[dict(r) for r in rows]})
            elif path=="/api/people":
                # Скрываем логины; выдаём только имена и роли, с которыми разрешён контакт.
                allowed={"student":["teacher","admin"],"parent":["teacher","admin"],
                         "teacher":["student","parent","admin"],"admin":["student","teacher","parent"]}
                roles=allowed.get(u["role"],[])
                marks=",".join("?" for _ in roles)
                if u["role"]=="teacher":
                    rows=c.execute("""SELECT DISTINCT p.id,p.full_name,p.role FROM users p
                      WHERE p.active=1 AND p.id<>? AND (
                        (p.role='student' AND EXISTS(SELECT 1 FROM lessons l WHERE l.teacher_id=? AND l.class_id=p.class_id))
                        OR (p.role='parent' AND EXISTS(SELECT 1 FROM parent_links pl JOIN users st ON st.id=pl.student_id
                          JOIN lessons l ON l.class_id=st.class_id WHERE pl.parent_id=p.id AND l.teacher_id=?))
                      ) ORDER BY p.role,p.full_name""",(u["id"],u["id"],u["id"])).fetchall()
                else:
                    rows=c.execute(f"SELECT id,full_name,role FROM users WHERE active=1 AND role IN ({marks}) AND id<>? ORDER BY role,full_name",
                                   (*roles,u["id"])).fetchall() if roles else []
                labels={"student":"ученик","teacher":"учитель","admin":"администрация","parent":"родитель"}
                self.sendj(200,{"rows":[{"id":r["id"],"full_name":r["full_name"],"role_label":labels[r["role"]]} for r in rows]})
            elif path=="/api/messages":
                peer=int(urlparse(self.path).query.split("peer_id=")[-1].split("&")[0] or 0)
                allowed={"student":["teacher","admin"],"parent":["teacher","admin"],
                         "teacher":["student","parent","admin"],"admin":["student","teacher","parent"]}
                target=c.execute("SELECT id,role FROM users WHERE id=? AND active=1",(peer,)).fetchone()
                if not target or target["role"] not in allowed.get(u["role"],[]):
                    self.sendj(403,{"error":"Переписка с этим адресатом недоступна"});return
                rows=c.execute("""SELECT m.*,s.full_name sender FROM direct_messages m
                  JOIN users s ON s.id=m.sender_id
                  WHERE (m.sender_id=? AND m.recipient_id=?) OR (m.sender_id=? AND m.recipient_id=?)
                  ORDER BY m.id LIMIT 200""",(u["id"],peer,peer,u["id"])).fetchall()
                c.execute("UPDATE direct_messages SET is_read=1 WHERE sender_id=? AND recipient_id=?",(peer,u["id"]))
                self.sendj(200,{"rows":[{"sender":r["sender"],"body":r["body"],"created_at":r["created_at"],"mine":r["sender_id"]==u["id"]} for r in rows]})
            elif path=="/api/announcements":
                rows=c.execute("""SELECT a.*,u.full_name author FROM announcements a JOIN users u ON u.id=a.author_id
                  WHERE a.active=1 AND (a.audience='all' OR a.audience=?) ORDER BY a.id DESC LIMIT 100""",(u["role"],)).fetchall()
                labels={"all":"все","student":"ученики","parent":"родители","teacher":"учителя"}
                self.sendj(200,{"rows":[{"title":r["title"],"body":r["body"],"author":r["author"],
                  "created_at":r["created_at"],"audience_label":labels.get(r["audience"],"все")} for r in rows]})
            elif path=="/api/homework/submissions":
                if u["role"]=="student":
                    rows=c.execute("""SELECT hs.*,h.title homework_title,s.name subject,h.due_date,NULL student_name FROM homework_submissions hs JOIN homework h ON h.id=hs.homework_id JOIN subjects s ON s.id=h.subject_id WHERE hs.student_id=? ORDER BY hs.submitted_at DESC""",(u["id"],)).fetchall()
                    homework=c.execute("SELECT h.id,h.title,s.name subject,h.due_date FROM homework h JOIN subjects s ON s.id=h.subject_id WHERE h.class_id=(SELECT class_id FROM users WHERE id=?) AND h.due_date>=date('now','-30 day') ORDER BY h.due_date",(u["id"],)).fetchall()
                elif u["role"] in ("teacher","admin"):
                    q="""SELECT hs.*,h.title homework_title,s.name subject,h.due_date,st.full_name student_name FROM homework_submissions hs JOIN homework h ON h.id=hs.homework_id JOIN subjects s ON s.id=h.subject_id JOIN users st ON st.id=hs.student_id"""
                    args=[]
                    if u["role"]=="teacher":q+=" WHERE h.teacher_id=?";args=[u["id"]]
                    rows=c.execute(q+" ORDER BY CASE hs.status WHEN 'submitted' THEN 0 ELSE 1 END,hs.submitted_at DESC",args).fetchall();homework=[]
                elif u["role"]=="parent":
                    rows=c.execute("""SELECT hs.*,h.title homework_title,s.name subject,h.due_date,st.full_name student_name FROM homework_submissions hs JOIN homework h ON h.id=hs.homework_id JOIN subjects s ON s.id=h.subject_id JOIN users st ON st.id=hs.student_id WHERE hs.student_id IN (SELECT student_id FROM parent_links WHERE parent_id=?) ORDER BY hs.submitted_at DESC""",(u["id"],)).fetchall();homework=[]
                else:rows=[];homework=[]
                self.sendj(200,{"rows":[dict(x) for x in rows],"homework":[dict(x) for x in homework]})
            elif path=="/api/assessments":
                if u["role"]=="student":
                    rows=c.execute("""SELECT a.id,a.title,a.description,a.due_at,a.max_attempts,s.name subject,
                      (SELECT COUNT(*) FROM assessment_attempts t WHERE t.assessment_id=a.id AND t.student_id=?) attempts
                      FROM assessments a JOIN subjects s ON s.id=a.subject_id WHERE a.active=1 AND a.class_id=?
                      ORDER BY CASE WHEN a.due_at='' THEN 1 ELSE 0 END,a.due_at,a.id DESC""",(u["id"],u["class_id"])).fetchall()
                    out=[]
                    for r in rows:
                        item=dict(r); item["questions"]=json.loads(c.execute("SELECT questions_json FROM assessments WHERE id=?",(r["id"],)).fetchone()[0])
                        for q in item["questions"]: q.pop("correct_index",None)
                        item["remaining_attempts"]=max(0,item["max_attempts"]-item["attempts"]);out.append(item)
                    self.sendj(200,{"rows":out})
                elif u["role"] in ("teacher","admin"):
                    q="""SELECT a.id,a.title,a.description,a.due_at,a.max_attempts,a.active,cl.name class_name,s.name subject,
                      COUNT(t.id) attempt_count,ROUND(AVG(CASE WHEN t.total>0 THEN 100.0*t.score/t.total END),1) average_percent
                      FROM assessments a JOIN classes cl ON cl.id=a.class_id JOIN subjects s ON s.id=a.subject_id
                      LEFT JOIN assessment_attempts t ON t.assessment_id=a.id"""
                    args=[]
                    if u["role"]=="teacher":q+=" WHERE a.author_id=?";args=[u["id"]]
                    q+=" GROUP BY a.id ORDER BY a.id DESC"
                    self.sendj(200,{"rows":[dict(r) for r in c.execute(q,args).fetchall()]})
                else:self.sendj(403,{"error":"Раздел тестирования недоступен"})
            elif path=="/api/assessments/attempts":
                if u["role"] not in ("teacher","admin"):self.sendj(403,{"error":"Недостаточно прав"});return
                try:aid=int(parse_qs(urlparse(self.path).query).get("assessment_id",["0"])[0])
                except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный идентификатор теста"});return
                q="""SELECT t.id,t.attempt_no,t.score,t.total,t.submitted_at,u.full_name student
                  FROM assessment_attempts t JOIN assessments a ON a.id=t.assessment_id JOIN users u ON u.id=t.student_id WHERE a.id=?"""
                args=[aid]
                if u["role"]=="teacher":q+=" AND a.author_id=?";args.append(u["id"])
                q+=" ORDER BY t.submitted_at DESC"
                self.sendj(200,{"rows":[dict(r) for r in c.execute(q,args).fetchall()]})
            elif path=="/api/analytics":
                if u["role"] not in ("teacher","admin"):self.sendj(403,{"error":"Аналитика доступна учителям и администрации"});return
                try:class_id=int(parse_qs(urlparse(self.path).query).get("class_id",["0"])[0])
                except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный идентификатор класса"});return
                if u["role"]=="teacher":
                    owned=c.execute("SELECT DISTINCT class_id FROM lessons WHERE teacher_id=?",(u["id"],)).fetchall()
                    allowed=[x[0] for x in owned]
                    if not allowed:self.sendj(403,{"error":"У вас пока нет назначенных классов для аналитики"});return
                    if class_id and class_id not in allowed:self.sendj(403,{"error":"Нет доступа к этому классу"});return
                    if not class_id:class_id=allowed[0]
                params=[];where=""
                if class_id:where=" WHERE u.class_id=?";params=[class_id]
                totals=c.execute("SELECT COUNT(*) students FROM users u WHERE u.role='student' AND u.active=1"+(" AND u.class_id=?" if class_id else ""),params).fetchone()[0]
                grades=c.execute("SELECT COUNT(*) n,ROUND(AVG(g.grade),2) avg_grade, SUM(CASE WHEN g.grade>=4 THEN 1 ELSE 0 END) good FROM grades g JOIN users u ON u.id=g.student_id"+(" WHERE u.class_id=?" if class_id else ""),params).fetchone()
                att=c.execute("SELECT COUNT(*) n,SUM(CASE WHEN a.status IN ('absent','late') THEN 1 ELSE 0 END) misses FROM attendance a JOIN users u ON u.id=a.student_id"+(" WHERE u.class_id=?" if class_id else ""),params).fetchone()
                by_subject=c.execute("SELECT s.name subject,COUNT(g.id) count,ROUND(AVG(g.grade),2) average FROM grades g JOIN subjects s ON s.id=g.subject_id JOIN users u ON u.id=g.student_id"+(" WHERE u.class_id=?" if class_id else "")+" GROUP BY s.id ORDER BY s.name",params).fetchall()
                self.sendj(200,{"students":totals,"grades":{"count":grades["n"],"average":grades["avg_grade"],"good_count":grades["good"] or 0},"attendance":{"count":att["n"],"missed_or_late":att["misses"] or 0},"subjects":[dict(x) for x in by_subject]})
            elif path=="/api/profile":
                row=c.execute("SELECT u.username,u.full_name,u.role,u.active,cl.name class_name FROM users u LEFT JOIN classes cl ON cl.id=u.class_id WHERE u.id=?",(u["id"],)).fetchone()
                labels={"student":"ученик","teacher":"учитель","admin":"администрация","parent":"родитель"}
                self.sendj(200,{**dict(row),"role_label":labels.get(row["role"],row["role"])})
            elif path=="/api/progress":
                qs=parse_qs(urlparse(self.path).query)
                try:requested=int(qs.get("student_id",["0"])[0] or 0)
                except ValueError:self.sendj(400,{"error":"Некорректный ID ученика"});return
                if u["role"]=="student":
                    sid=u["id"]
                    if requested and requested!=sid:self.sendj(403,{"error":"Можно просматривать только собственный прогресс"});return
                elif u["role"]=="parent":
                    children=c.execute("SELECT st.id,st.full_name FROM parent_links p JOIN users st ON st.id=p.student_id WHERE p.parent_id=? AND st.active=1 ORDER BY st.full_name",(u["id"],)).fetchall()
                    if not children:self.sendj(200,{"children":[],"student":None,"grades":[],"attendance":{"present":0,"absent":0,"late":0,"excused":0},"homework":{"total":0,"submitted":0,"pending":0,"reviewed":0,"returned":0},"tests":{"completed":0,"average_percent":None},"overall_average":None});return
                    sid=requested or children[0]["id"]
                    if sid not in [x["id"] for x in children]:self.sendj(403,{"error":"Нет доступа к данным этого ученика"});return
                elif u["role"]=="teacher":
                    sid=requested
                    if not sid:self.sendj(400,{"error":"Укажите ученика"});return
                    allowed=c.execute("SELECT 1 FROM users st JOIN lessons l ON l.class_id=st.class_id WHERE st.id=? AND st.role='student' AND l.teacher_id=? LIMIT 1",(sid,u["id"])).fetchone()
                    if not allowed:self.sendj(403,{"error":"Ученик не относится к вашим классам"});return
                    children=[]
                elif u["role"]=="admin":
                    sid=requested
                    if not sid:self.sendj(400,{"error":"Укажите ID ученика"});return
                    children=[]
                else:self.sendj(403,{"error":"Недостаточно прав"});return
                student=c.execute("SELECT id,full_name FROM users WHERE id=? AND role='student' AND active=1",(sid,)).fetchone()
                if not student:self.sendj(404,{"error":"Ученик не найден"});return
                grades=c.execute("SELECT s.id subject_id,s.name subject,COUNT(g.id) count,ROUND(AVG(g.grade),2) average FROM grades g JOIN subjects s ON s.id=g.subject_id WHERE g.student_id=? GROUP BY s.id ORDER BY s.name",(sid,)).fetchall()
                overall=c.execute("SELECT ROUND(AVG(grade),2) FROM grades WHERE student_id=?",(sid,)).fetchone()[0]
                grade_trend=c.execute("SELECT substr(created_at,1,7) month,COUNT(*) count,ROUND(AVG(grade),2) average FROM grades WHERE student_id=? AND length(created_at)>=7 GROUP BY substr(created_at,1,7) ORDER BY month DESC LIMIT 12",(sid,)).fetchall()
                grade_trend=list(reversed(grade_trend))
                term_comparison=c.execute("SELECT subject_id,period,school_year,final_grade FROM term_grades WHERE student_id=? ORDER BY school_year,CASE period WHEN '1 четверть' THEN 1 WHEN '2 четверть' THEN 2 WHEN '3 четверть' THEN 3 WHEN '4 четверть' THEN 4 ELSE 5 END",(sid,)).fetchall()
                term_comparison_by_subject={}
                for item in term_comparison:
                    term_comparison_by_subject.setdefault(str(item['subject_id']),[]).append({"period":item['period'],"school_year":item['school_year'],"grade":item['final_grade']})
                att=c.execute("SELECT status,COUNT(*) n FROM attendance WHERE student_id=? GROUP BY status",(sid,)).fetchall()
                attendance={k:0 for k in ("present","absent","late","excused")}
                attendance.update({x["status"]:x["n"] for x in att})
                hw=c.execute("SELECT hs.status,COUNT(*) n FROM homework_submissions hs WHERE hs.student_id=? GROUP BY hs.status",(sid,)).fetchall()
                homework={"total":0,"submitted":0,"pending":0,"reviewed":0,"returned":0}
                for x in hw:
                    homework[x["status"]]=x["n"];homework["total"]+=x["n"]
                attempts=c.execute("SELECT COUNT(*) completed,ROUND(AVG(CASE WHEN total>0 THEN score*100.0/total END),1) average_percent FROM assessment_attempts WHERE student_id=?",(sid,)).fetchone()
                payload={"student":dict(student),"children":[dict(x) for x in children] if u["role"]=="parent" else [],"grades":[dict(x) for x in grades],"overall_average":overall,"grade_trend":[dict(x) for x in grade_trend],"term_comparison":term_comparison_by_subject,"attendance":attendance,"homework":homework,"tests":{"completed":attempts["completed"],"average_percent":attempts["average_percent"]}}
                self.sendj(200,payload)
            elif path=="/api/notifications":
                qs=parse_qs(urlparse(self.path).query)
                unread_only=qs.get("unread",["0"])[0] in ("1","true","yes")
                query="SELECT id,title,body,created_at,is_read FROM notifications WHERE user_id=?"
                args=[u["id"]]
                if unread_only: query+=" AND is_read=0"
                rows=c.execute(query+" ORDER BY id DESC LIMIT 100",args).fetchall()
                unread=c.execute("SELECT COUNT(*) FROM notifications WHERE user_id=? AND is_read=0",(u["id"],)).fetchone()[0]
                total=c.execute("SELECT COUNT(*) FROM notifications WHERE user_id=?",(u["id"],)).fetchone()[0]
                self.sendj(200,{"rows":[dict(x) for x in rows],"unread":unread,"total":total})
            else:self.sendj(404,{"error":"Маршрут не найден"})
    def do_POST(self):
        path=urlparse(self.path).path
        try:data=self.body()
        except Exception:self.sendj(400,{"error":"Некорректный запрос"});return
        if path=="/api/register-request":
            client_ip=self.client_address[0];now=time.monotonic();attempts=REGISTRATION_ATTEMPTS[client_ip]
            while attempts and now-attempts[0]>3600:attempts.popleft()
            if len(attempts)>=5:self.sendj(429,{"error":"Слишком много попыток регистрации с этого подключения. Попробуйте позже."});return
            attempts.append(now)
            full_name=str(data.get("full_name","")).strip();username=str(data.get("username","")).strip();password=str(data.get("password",""));role=str(data.get("role",""));class_name=str(data.get("class_name","")).strip().upper()
            if not full_name or len(full_name)>100 or not re.fullmatch(r"[A-Za-z0-9_.-]{3,40}",username) or len(password)<10 or len(password)>128 or role not in ("student","parent","teacher"):
                self.sendj(400,{"error":"Проверьте ФИО, логин, пароль (10–128 символов) и роль."});return
            class_id=None
            if role in ("student","parent"):
                if not re.fullmatch(r"(?:[1-9]|10|11)[АБВГДЕЖЗ]",class_name):
                    self.sendj(400,{"error":"Укажите класс от 1А до 11З (буквы А–З)."});return
                if role=="student" and class_grade(class_name) not in range(5,12):
                    self.sendj(400,{"error":"Ученикам разрешены только классы 5–11. Для 1–4 классов доступ только родителям."});return
                with conn() as c:
                    cl=c.execute("SELECT id FROM classes WHERE name=?",(class_name,)).fetchone()
                    if not cl:self.sendj(400,{"error":"Класс не найден."});return
                    class_id=cl["id"]
            with conn() as c:
                if c.execute("SELECT 1 FROM users WHERE username=?",(username,)).fetchone():self.sendj(409,{"error":"Логин уже занят."});return
                c.execute("INSERT INTO users(username,full_name,role,class_id,password_hash,active) VALUES(?,?,?,?,?,?)",(username,full_name,role,class_id,hash_pw(password),1 if role == "teacher" else 0));c.commit()
            self.sendj(201,{"ok":True});return
        if path=="/api/login":
            client_ip=self.client_address[0]
            now=time.monotonic()
            failures=LOGIN_FAILURES[client_ip]
            while failures and now-failures[0]>LOGIN_WINDOW_SECONDS:
                failures.popleft()
            if len(failures)>=LOGIN_LIMIT:
                self.sendj(429,{"error":"Слишком много неудачных попыток. Повторите позже."});return
            with conn() as c:
                # Remove expired rows opportunistically so the session table stays bounded.
                c.execute("DELETE FROM auth_sessions WHERE expires_at<=?", (time.time(),))
                r=c.execute("""SELECT u.*,cl.name class_name FROM users u
                               LEFT JOIN classes cl ON cl.id=u.class_id
                               WHERE u.username=? AND u.active=1""",(str(data.get("username",""))[:100],)).fetchone()
                if not r or not check_pw(str(data.get("password",""))[:128],r["password_hash"]):
                    failures.append(now)
                    self.sendj(401,{"error":"Неверный логин или пароль"});return
                if r["role"] == "student" and class_grade(r["class_name"]) not in range(5, 12):
                    failures.append(now)
                    self.sendj(403,{"error":"Для 1–4 классов вход ученика отключён. Доступ предоставляется только родителям."});return
                LOGIN_FAILURES.pop(client_ip,None)
                tok=secrets.token_urlsafe(32);expires=time.time()+SESSION_TTL_SECONDS
                c.execute("INSERT INTO auth_sessions(token_hash,user_id,expires_at,created_at) VALUES(?,?,?,?)",(hashlib.sha256(tok.encode()).hexdigest(),r["id"],expires,datetime.now().isoformat(timespec="seconds")));c.commit()
                self.sendj(200,{"token":tok,"user":{"id":r["id"],"full_name":r["full_name"],"role":r["role"],"class_name":r["class_name"]}})
            return
        u=self.require()
        if not u:return
        if path=="/api/teacher/registration-review":
            if u["role"]!="teacher": self.sendj(403,{"error":"Только учитель может принимать заявки"}); return
            try: user_id=int(data.get("user_id",0))
            except (TypeError,ValueError): self.sendj(400,{"error":"Некорректный ID заявки"}); return
            action=str(data.get("action",""))
            with conn() as c:
                pending=c.execute("""SELECT id FROM users WHERE id=? AND active=0 AND role IN ('student','parent')
                    AND class_id IN (SELECT DISTINCT class_id FROM lessons WHERE teacher_id=?)""",(user_id,u["id"])).fetchone()
                if not pending: self.sendj(404,{"error":"Заявка не найдена или уже обработана"}); return
                if action=="approve":
                    c.execute("UPDATE users SET active=1 WHERE id=?",(user_id,)); audit(c,u["id"],"registration_approved",f"user={user_id}")
                elif action=="reject":
                    c.execute("DELETE FROM users WHERE id=?",(user_id,)); audit(c,u["id"],"registration_rejected",f"user={user_id}")
                else: self.sendj(400,{"error":"Неизвестное действие"}); return
                c.commit(); self.sendj(200,{"ok":True}); return
        # Ученики и родители имеют режим просмотра школьных данных.
        # Разрешены только выход, смена собственного пароля и отметка личных уведомлений.
        if u["role"] in ("student","parent") and path not in (
            "/api/logout", "/api/profile/password", "/api/notifications/read"
        ):
            self.sendj(403,{"error":"Для вашего аккаунта доступен только просмотр. Изменения доступны учителям."})
            return
        try:
            with conn() as c:
                if path=="/api/profile/password":
                    current=str(data.get("current_password",""));new=str(data.get("new_password",""))
                    row=c.execute("SELECT password_hash FROM users WHERE id=? AND active=1",(u["id"],)).fetchone()
                    if not row or not check_pw(current,row["password_hash"]):
                        self.sendj(400,{"error":"Текущий пароль указан неверно"});return
                    if len(new)<10 or len(new)>128 or new==current:
                        self.sendj(400,{"error":"Новый пароль должен содержать 10–128 символов и отличаться от текущего"});return
                    c.execute("UPDATE users SET password_hash=? WHERE id=?",(hash_pw(new),u["id"]))
                    current_token=self.headers.get("Authorization","").removeprefix("Bearer ").strip()
                    current_hash=hashlib.sha256(current_token.encode()).hexdigest() if current_token else ""
                    c.execute("DELETE FROM auth_sessions WHERE user_id=? AND token_hash<>?",(u["id"],current_hash))
                    audit(c,u["id"],"password_changed","Пользователь изменил собственный пароль; остальные сеансы завершены")
                    c.commit();self.sendj(200,{"ok":True});return
                elif path=="/api/notifications/read":
                    if data.get("notification_id") is not None:
                        try: notification_id=int(data.get("notification_id"))
                        except (TypeError,ValueError): self.sendj(400,{"error":"Некорректный ID уведомления"});return
                        cur=c.execute("UPDATE notifications SET is_read=1 WHERE id=? AND user_id=? AND is_read=0",(notification_id,u["id"]))
                        if cur.rowcount==0:
                            exists=c.execute("SELECT 1 FROM notifications WHERE id=? AND user_id=?",(notification_id,u["id"])).fetchone()
                            if not exists:self.sendj(404,{"error":"Уведомление не найдено"});return
                        audit(c,u["id"],"notification_marked_read",f"Уведомление {notification_id} отмечено прочитанным")
                    else:
                        c.execute("UPDATE notifications SET is_read=1 WHERE user_id=? AND is_read=0",(u["id"],))
                        audit(c,u["id"],"notifications_marked_read","Все уведомления отмечены прочитанными")
                    c.commit();self.sendj(200,{"ok":True});return
                if path=="/api/admin/timetable-settings":
                    if u["role"]!="admin":self.sendj(403,{"error":"Настройки звонков доступны только администрации"});return
                    start=str(data.get("start_time","08:00")); duration=int(data.get("lesson_minutes",45))
                    short_break=int(data.get("short_break_minutes",10)); long_after=int(data.get("long_break_after",3))
                    long_break=int(data.get("long_break_minutes",20))
                    if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]",start) or start<"08:00" or duration not in range(35,46) or short_break<10 or short_break>30 or long_after not in (2,3) or long_break not in range(20,31):
                        self.sendj(400,{"error":"Начало не ранее 08:00; урок 35–45 минут; перемена 10–30 минут; большая перемена 20–30 минут"});return
                    cfg={"start_time":start,"lesson_minutes":duration,"short_break_minutes":short_break,"long_break_after":long_after,"long_break_minutes":long_break}
                    rows=c.execute("SELECT l.id,l.lesson_no,cl.name class_name FROM lessons l JOIN classes cl ON cl.id=l.class_id").fetchall()
                    changes=[]
                    for row in rows:
                        grade=class_grade(row["class_name"]); mins=duration
                        if grade==1: mins=35 if date.today().month in (9,10,11,12) else 40
                        start_min=int(start[:2])*60+int(start[3:])
                        for no in range(1,int(row["lesson_no"])):
                            start_min+=mins+(40 if grade==1 and no==2 else (long_break if no==long_after else short_break))
                        end_min=start_min+mins
                        if end_min>19*60:
                            self.sendj(400,{"error":"Занятия выйдут за пределы 19:00. Уменьшите длительность или измените начало."});return
                        st=f"{start_min//60:02d}:{start_min%60:02d}"; en=f"{end_min//60:02d}:{end_min%60:02d}"
                        changes.append((st,en,row["id"]))
                    c.execute("INSERT INTO timetable_settings(id,start_time,lesson_minutes,short_break_minutes,long_break_after,long_break_minutes,updated_by,updated_at) VALUES(1,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET start_time=excluded.start_time,lesson_minutes=excluded.lesson_minutes,short_break_minutes=excluded.short_break_minutes,long_break_after=excluded.long_break_after,long_break_minutes=excluded.long_break_minutes,updated_by=excluded.updated_by,updated_at=excluded.updated_at",
                      (start,duration,short_break,long_after,long_break,u["id"],datetime.now().isoformat(timespec="seconds")))
                    c.executemany("UPDATE lessons SET start_time=?,end_time=? WHERE id=?",changes)
                    audit(c,u["id"],"timetable_bells_updated",json.dumps(cfg,ensure_ascii=False))
                    c.commit();self.sendj(200,{"ok":True,"settings":cfg,"updated_lessons":len(changes)});return
                if path=="/api/admin/timetable/auto-arrange":
                    if u["role"]!="admin":self.sendj(403,{"error":"Автораспределение доступно только администрации"});return
                    rows=[dict(x) for x in c.execute("""SELECT l.id,l.class_id,l.subject_id,l.teacher_id,l.room_id,l.weekday,l.lesson_no,l.start_time,l.end_time,
                        cl.name class_name,s.name subject FROM lessons l JOIN classes cl ON cl.id=l.class_id JOIN subjects s ON s.id=l.subject_id""").fetchall()]
                    if not rows:self.sendj(400,{"error":"Сначала внесите недельную нагрузку классов и назначьте квалификацию учителям."});return
                    # Validate every assigned teacher and subject before optimization.
                    for lesson in rows:
                        valid_teacher=c.execute("SELECT 1 FROM users WHERE id=? AND role='teacher' AND active=1",(lesson["teacher_id"],)).fetchone()
                        qualified=c.execute("SELECT 1 FROM teacher_subjects WHERE teacher_id=? AND subject_id=?",(lesson["teacher_id"],lesson["subject_id"])).fetchone()
                        if not valid_teacher:
                            self.sendj(400,{"error":f'Класс {lesson["class_name"]}: назначенный учитель неактивен или не найден. Исправьте назначение перед распределением.'});return
                        if not qualified:
                            self.sendj(400,{"error":f'Класс {lesson["class_name"]}: у назначенного учителя нет квалификации по предмету «{lesson["subject"]}». Исправьте назначение перед распределением.'});return
                    # Refuse to optimize a timetable that already contains teacher or room collisions.
                    teacher_slots={}
                    room_slots={}
                    for lesson in rows:
                        slot=(lesson["weekday"],lesson["lesson_no"])
                        teacher_key=(lesson["teacher_id"],)+slot
                        if teacher_key in teacher_slots:
                            self.sendj(400,{"error":"Конфликт расписания: учитель "+str(teacher_slots[teacher_key])+" и класс "+str(lesson["class_name"])+" назначены на одно время. Исправьте конфликт вручную перед оптимизацией."});return
                        teacher_slots[teacher_key]=lesson["class_name"]
                        if lesson["room_id"] is not None:
                            room_key=(lesson["room_id"],)+slot
                            if room_key in room_slots:
                                self.sendj(400,{"error":"Конфликт кабинета: классы "+str(room_slots[room_key])+" и "+str(lesson["class_name"])+" используют один кабинет одновременно. Исправьте конфликт перед оптимизацией."});return
                            room_slots[room_key]=lesson["class_name"]
                    weekly={1:25,2:25,3:25,4:25,5:35,6:35,7:35,8:35,9:40,10:40,11:40}
                    by_class=defaultdict(list)
                    for x in rows:by_class[x["class_id"]].append(x)
                    for cid,items in by_class.items():
                        grade=class_grade(items[0]["class_name"])
                        if len(items)>weekly.get(grade,34):
                            self.sendj(400,{"error":f'Класс {items[0]["class_name"]}: {len(items)} уроков превышают недельный максимум для пятидневки ({weekly.get(grade,34)}).'});return
                        if grade<=4: daily_min,daily_max=4,5
                        elif grade<=8: daily_min,daily_max=5,7
                        else: daily_min,daily_max=7,8
                        if len(items)<daily_min*5:
                            self.sendj(400,{"error":f'Класс {items[0]["class_name"]}: для равномерного распределения нужно не менее {daily_min*5} уроков в неделю (сейчас {len(items)}). Добавьте недостающие уроки.'});return
                        daily=defaultdict(list)
                        for x in items:daily[x["weekday"]].append(x)
                        daily_max=5 if grade<=4 else (7 if grade<=8 else 8)
                        over=[]
                        for day,lessons in daily.items():
                            if len(lessons)>daily_max: over.append(day)
                        if over:
                            self.sendj(400,{"error":f'Класс {items[0]["class_name"]}: превышено допустимое число уроков в день. Проверьте нагрузку.'});return
                    cfgrow=c.execute("SELECT * FROM timetable_settings WHERE id=1").fetchone()
                    cfg=dict(cfgrow) if cfgrow else {"start_time":"08:00","lesson_minutes":45,"short_break_minutes":10,"long_break_after":3,"long_break_minutes":20}
                    weights={"математ":5,"алгебр":5,"геометр":5,"физик":5,"хими":5,"русск":4,"иностран":4,"англий":4,"истори":3,"литерат":3,"биолог":3,"географ":3,"информат":3,"обществ":3,"физическ":1,"музык":1,"изобраз":1,"технолог":2,"труд":2}
                    def difficulty(name):
                        low=name.lower()
                        for key,val in weights.items():
                            if key in low:return val
                        return 3
                    def free_slots(test_rows):
                        teachers=set();rooms=set()
                        for z in test_rows:
                            k=(z["weekday"],z["lesson_no"],z["teacher_id"])
                            if k in teachers:return False
                            teachers.add(k)
                            if z["room_id"] is not None:
                                rk=(z["weekday"],z["lesson_no"],z["room_id"])
                                if rk in rooms:return False
                                rooms.add(rk)
                        return True
                    def score(test_rows):
                        total=0.0; cls=defaultdict(list); tch=defaultdict(list)
                        for z in test_rows:cls[z["class_id"]].append(z);tch[z["teacher_id"]].append(z)
                        for cid,items in cls.items():
                            days=defaultdict(list)
                            for z in items:days[z["weekday"]].append(z)
                            grade=class_grade(items[0]["class_name"])
                            if grade<=4: daily_min,daily_max=4,5
                            elif grade<=8: daily_min,daily_max=5,7
                            else: daily_min,daily_max=7,8
                            daycounts=[]
                            for day in range(5):
                                arr=sorted(days[day],key=lambda q:q["lesson_no"]);daycounts.append(len(arr))
                                if len(arr)<daily_min: total+=(daily_min-len(arr))**2*140
                                if len(arr)>daily_max: total+=(len(arr)-daily_max)**2*140
                                load=sum(difficulty(q["subject"]) for q in arr)
                                total+=len(arr)*len(arr)*1.6+load*load*0.035
                                # Prefer compact school days without gaps between lessons.
                                if arr:
                                    occupied_numbers={q["lesson_no"] for q in arr}
                                    total+=max(0,max(occupied_numbers)-min(occupied_numbers)+1-len(occupied_numbers))*14
                                seen=defaultdict(int)
                                for pos,z in enumerate(arr):
                                    d=difficulty(z["subject"]);seen[z["subject"]]+=1
                                    total+=max(0,z["lesson_no"]-3)*d*0.16
                                    # Repeated lessons of the same subject should be spread out.
                                    if seen[z["subject"]]>1:total+=9.0
                                    if pos and d>=4 and difficulty(arr[pos-1]["subject"])>=4:total+=2.2
                            if min(daycounts[2],daycounts[3])>min(daycounts):total+=(min(daycounts[2],daycounts[3])-min(daycounts))*2
                        for tid,items in tch.items():
                            days=defaultdict(list)
                            for z in items:days[z["weekday"]].append(z["lesson_no"])
                            for vals in days.values():
                                if vals:total+=max(0,max(vals)-min(vals)+1-len(set(vals)))*0.22
                        return total
                    original_slots={z["id"]:(z["weekday"],z["lesson_no"]) for z in rows}
                    rng=random.Random(42);best=score(rows);accepted=0;groups=list(by_class.values())
                    for _ in range(min(3500,max(500,len(rows)*18))):
                        group=groups[rng.randrange(len(groups))]
                        if len(group)<2:continue
                        a,b=rng.sample(group,2)
                        if (a["weekday"],a["lesson_no"])==(b["weekday"],b["lesson_no"]):continue
                        old=(a["weekday"],a["lesson_no"],b["weekday"],b["lesson_no"])
                        a["weekday"],a["lesson_no"],b["weekday"],b["lesson_no"]=b["weekday"],b["lesson_no"],a["weekday"],a["lesson_no"]
                        if free_slots(rows):
                            new=score(rows)
                            if new<best-0.001:best=new;accepted+=1;continue
                        a["weekday"],a["lesson_no"],b["weekday"],b["lesson_no"]=old
                    # Never report success with an invalid five-day distribution.
                    for cid,items in by_class.items():
                        grade=class_grade(items[0]["class_name"])
                        if grade<=4: daily_min,daily_max=4,5
                        elif grade<=8: daily_min,daily_max=5,7
                        else: daily_min,daily_max=7,8
                        daycounts=[sum(1 for z in items if z["weekday"]==day) for day in range(5)]
                        if any(count<daily_min or count>daily_max for count in daycounts):
                            self.sendj(400,{"error":f'Класс {items[0]["class_name"]}: не удалось распределить нагрузку в пределах {daily_min}–{daily_max} уроков на каждый день. Проверьте назначение учителей и недельную нагрузку.'});return
                    changed_rows=[z for z in rows if original_slots[z["id"]]!=(z["weekday"],z["lesson_no"])]
                    if changed_rows:
                        # SQLite enforces UNIQUE(class_id, weekday, lesson_no) immediately.
                        # Apply each permutation through an unused slot so swaps cannot
                        # fail merely because one destination is still occupied.
                        targets={z["id"]:(z["weekday"],z["lesson_no"]) for z in changed_rows}
                        by_id={z["id"]:z for z in rows}
                        for cid,items in by_class.items():
                            pending={z["id"]:targets[z["id"]] for z in items if z["id"] in targets}
                            if not pending:continue
                            occupied={(z["weekday"],z["lesson_no"]):z["id"] for z in items}
                            while pending:
                                movable=next((lid for lid,(day,no) in pending.items() if (day,no) not in occupied),None)
                                if movable is None:
                                    # Break a cycle by parking one lesson in a genuinely free slot.
                                    movable=next(iter(pending))
                                    spare=next(((day,no) for day in range(5) for no in range(1,11) if (day,no) not in occupied),None)
                                    if spare is None:
                                        self.sendj(400,{"error":f'Для класса {items[0]["class_name"]} не найдено свободное техническое место для перестановки.'});return
                                    old_slot=next(slot for slot,lid in occupied.items() if lid==movable)
                                    c.execute("UPDATE lessons SET weekday=?,lesson_no=? WHERE id=?",(spare[0],spare[1],movable))
                                    del occupied[old_slot];occupied[spare]=movable
                                    continue
                                day,no=pending.pop(movable)
                                old_slot=next(slot for slot,lid in occupied.items() if lid==movable)
                                z=by_id[movable];grade=class_grade(z["class_name"]);mins=cfg["lesson_minutes"]
                                if grade==1:mins=35 if date.today().month in (9,10,11,12) else 40
                                start_min=int(cfg["start_time"][:2])*60+int(cfg["start_time"][3:])
                                for number in range(1,no):
                                    start_min+=mins+(40 if grade==1 and number==2 else (cfg["long_break_minutes"] if number==cfg["long_break_after"] else cfg["short_break_minutes"]))
                                end_min=start_min+mins
                                if end_min>19*60:
                                    self.sendj(400,{"error":"После перестановки уроки выйдут за пределы 19:00. Измените звонки."});return
                                c.execute("UPDATE lessons SET weekday=?,lesson_no=?,start_time=?,end_time=? WHERE id=?",(day,no,f"{start_min//60:02d}:{start_min%60:02d}",f"{end_min//60:02d}:{end_min%60:02d}",movable))
                                del occupied[old_slot];occupied[(day,no)]=movable
                    notified=0
                    if changed_rows:
                        now=datetime.now().isoformat(timespec="seconds")
                        class_ids=sorted({int(z["class_id"]) for z in changed_rows})
                        teacher_ids=sorted({int(z["teacher_id"]) for z in changed_rows})
                        recipient_ids=set()
                        if class_ids:
                            marks=",".join("?" for _ in class_ids)
                            recipient_ids.update(x["id"] for x in c.execute("SELECT id FROM users WHERE active=1 AND role='student' AND class_id IN ("+marks+")",class_ids).fetchall())
                            recipient_ids.update(x["parent_id"] for x in c.execute("SELECT DISTINCT pl.parent_id FROM parent_links pl JOIN users st ON st.id=pl.student_id JOIN users pa ON pa.id=pl.parent_id WHERE pa.active=1 AND pa.role='parent' AND st.active=1 AND st.role='student' AND st.class_id IN ("+marks+")",class_ids).fetchall())
                        if teacher_ids:
                            marks=",".join("?" for _ in teacher_ids)
                            recipient_ids.update(x["id"] for x in c.execute("SELECT id FROM users WHERE active=1 AND role='teacher' AND id IN ("+marks+")",teacher_ids).fetchall())
                        c.executemany("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",[(uid,"Расписание обновлено","В расписании вашего класса или ваших уроков произошли изменения. Откройте раздел «Расписание», чтобы увидеть актуальную версию.",now) for uid in sorted(recipient_ids)])
                        notified=len(recipient_ids)
                    audit(c,u["id"],"timetable_auto_arranged",f"lessons={len(rows)}; swaps={accepted}")
                    c.commit();self.sendj(200,{"ok":True,"lessons":len(changed_rows),"improvements":accepted,"notified":notified,"message":"Расписание оптимизировано: предметы, учителя и недельное количество уроков сохранены." if changed_rows else "Расписание уже сбалансировано: изменений не потребовалось."});return
                if path=="/api/admin/lessons":
                    if u["role"]!="admin":self.sendj(403,{"error":"Изменять расписание может только администрация"});return
                    action=str(data.get("action","create"))
                    if action=="delete":
                        try:lesson_id=int(data.get("lesson_id",0))
                        except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный ID урока"});return
                        affected=c.execute("SELECT class_id,teacher_id FROM lessons WHERE id=?",(lesson_id,)).fetchone()
                        if not affected:self.sendj(404,{"error":"Урок не найден"});return
                        c.execute("DELETE FROM lesson_substitutions WHERE lesson_id=?",(lesson_id,))
                        c.execute("DELETE FROM lessons WHERE id=?",(lesson_id,))
                        notified=notify_timetable_change(c,[affected["class_id"]],[affected["teacher_id"]],"Урок удалён из расписания. Откройте раздел «Расписание», чтобы увидеть актуальную версию.")
                        audit(c,u["id"],"timetable_lesson_deleted",f"lesson_id={lesson_id}; notified={notified}")
                        c.commit();self.sendj(200,{"ok":True,"notified":notified});return
                    if action not in ("create","update"):self.sendj(400,{"error":"Неизвестное действие"});return
                    try:
                        class_id=int(data.get("class_id"));subject_id=int(data.get("subject_id"));teacher_id=int(data.get("teacher_id"))
                        room_id=int(data["room_id"]) if data.get("room_id") not in (None,"") else None
                        weekday=int(data.get("weekday"));lesson_no=int(data.get("lesson_no"))
                    except (TypeError,ValueError,KeyError):self.sendj(400,{"error":"Проверьте класс, предмет, учителя, день и номер урока"});return
                    start=str(data.get("start_time",""));end=str(data.get("end_time",""))
                    if weekday not in range(5) or lesson_no not in range(1,11) or not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]",start) or not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]",end) or start>=end:
                        self.sendj(400,{"error":"Укажите будний день, урок 1–10 и корректный интервал времени"});return
                    if not c.execute("SELECT 1 FROM classes WHERE id=?",(class_id,)).fetchone() or not c.execute("SELECT 1 FROM subjects WHERE id=?",(subject_id,)).fetchone():
                        self.sendj(400,{"error":"Выбранный класс или предмет не существует"});return
                    if not c.execute("SELECT 1 FROM users WHERE id=? AND role='teacher' AND active=1",(teacher_id,)).fetchone():
                        self.sendj(400,{"error":"Выбранный учитель неактивен или не существует"});return
                    if not c.execute("SELECT 1 FROM teacher_subjects WHERE teacher_id=? AND subject_id=?",(teacher_id,subject_id)).fetchone():
                        self.sendj(400,{"error":"У учителя не назначена квалификация по этому предмету"});return
                    if room_id is not None and not c.execute("SELECT 1 FROM rooms WHERE id=?",(room_id,)).fetchone():
                        self.sendj(400,{"error":"Кабинет не найден"});return
                    lesson_id=None
                    old_affected=None
                    if action=="update":
                        try:lesson_id=int(data.get("lesson_id",0))
                        except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный ID урока"});return
                        old_affected=c.execute("SELECT class_id,teacher_id FROM lessons WHERE id=?",(lesson_id,)).fetchone()
                        if not old_affected:self.sendj(404,{"error":"Урок не найден"});return
                    conflicts=[]
                    for field,value,label in (("class_id",class_id,"У класса уже есть урок в этом слоте"),("teacher_id",teacher_id,"У учителя уже есть урок в этом слоте")):
                        q=f"SELECT 1 FROM lessons WHERE {field}=? AND weekday=? AND lesson_no=?";args=[value,weekday,lesson_no]
                        if lesson_id:q+=" AND id<>?";args.append(lesson_id)
                        if c.execute(q,args).fetchone():conflicts.append(label)
                    if room_id is not None:
                        q="SELECT 1 FROM lessons WHERE room_id=? AND weekday=? AND lesson_no=?";args=[room_id,weekday,lesson_no]
                        if lesson_id:q+=" AND id<>?";args.append(lesson_id)
                        if c.execute(q,args).fetchone():conflicts.append("Кабинет уже занят в этом слоте")
                    if conflicts:self.sendj(409,{"error":"; ".join(conflicts)});return
                    try:
                        if action=="create":
                            cur=c.execute("INSERT INTO lessons(class_id,subject_id,teacher_id,room_id,weekday,lesson_no,start_time,end_time) VALUES(?,?,?,?,?,?,?,?)",(class_id,subject_id,teacher_id,room_id,weekday,lesson_no,start,end));lesson_id=cur.lastrowid
                        else:c.execute("UPDATE lessons SET class_id=?,subject_id=?,teacher_id=?,room_id=?,weekday=?,lesson_no=?,start_time=?,end_time=? WHERE id=?",(class_id,subject_id,teacher_id,room_id,weekday,lesson_no,start,end,lesson_id))
                    except sqlite3.IntegrityError:
                        self.sendj(409,{"error":"Такой урок уже существует или нарушены ограничения расписания"});return
                    affected_classes=[class_id]+([old_affected["class_id"]] if old_affected else [])
                    affected_teachers=[teacher_id]+([old_affected["teacher_id"]] if old_affected else [])
                    notified=notify_timetable_change(c,affected_classes,affected_teachers,"Урок добавлен или изменён в расписании. Откройте раздел «Расписание», чтобы увидеть актуальную версию.")
                    audit(c,u["id"],"timetable_lesson_"+action,f"lesson_id={lesson_id}; class_id={class_id}; weekday={weekday}; lesson_no={lesson_no}; notified={notified}")
                    c.commit();self.sendj(201 if action=="create" else 200,{"ok":True,"lesson_id":lesson_id,"notified":notified});return
                if path=="/api/admin/classes":
                    if u["role"]!="admin":self.sendj(403,{"error":"Только администрация может создавать классы"});return
                    name=str(data.get("name","")).strip()
                    if not re.fullmatch(r"(?:[1-9]|1[01])[А-ЯЁ]",name):self.sendj(400,{"error":"Класс должен быть от 1А до 11З. Допустимые буквы: А, Б, В, Г, Д, Е, Ж, З."});return
                    try:c.execute("INSERT INTO classes(name) VALUES(?)",(name,))
                    except sqlite3.IntegrityError:self.sendj(409,{"error":"Такой класс уже существует"});return
                    audit(c,u["id"],"class_created",name);c.commit();self.sendj(201,{"ok":True});return
                elif path=="/api/admin/people":
                    if u["role"]!="admin":self.sendj(403,{"error":"Только администрация может создавать пользователей"});return
                    username=str(data.get("username","")).strip();full_name=str(data.get("full_name","")).strip();role=str(data.get("role",""));password=str(data.get("password",""));raw_class=data.get("class_id")
                    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,40}",username) or not full_name or len(full_name)>100 or role not in ("student","teacher","parent","admin") or len(password)<10 or len(password)>128:self.sendj(400,{"error":"Проверьте логин, ФИО, роль и пароль (не менее 10 символов)"});return
                    class_id=int(raw_class) if raw_class not in (None,"") else None
                    if role!="student":class_id=None
                    class_row=c.execute("SELECT name FROM classes WHERE id=?",(class_id,)).fetchone() if class_id else None
                    if role=="student" and (not class_row or class_grade(class_row["name"]) not in range(5,12)):
                        self.sendj(400,{"error":"Учётные записи учеников создаются только для 5–11 классов. Для 1–4 классов создайте аккаунт родителя."});return
                    if class_id and not class_row:self.sendj(400,{"error":"Выбранный класс не найден"});return
                    try:c.execute("INSERT INTO users(username,full_name,role,class_id,password_hash,active) VALUES(?,?,?,?,?,1)",(username,full_name,role,class_id,hash_pw(password)))
                    except sqlite3.IntegrityError:self.sendj(409,{"error":"Логин уже занят"});return
                    new_id=c.execute("SELECT id FROM users WHERE username=?",(username,)).fetchone()[0]
                    audit(c,u["id"],"user_created",f"user={new_id}; role={role}");c.commit();self.sendj(201,{"ok":True,"user_id":new_id});return
                elif path=="/api/admin/people/update":
                    if u["role"]!="admin":self.sendj(403,{"error":"Только администрация может изменять профили"});return
                    uid=int(data.get("user_id",0));role=str(data.get("role",""));active=1 if data.get("active") else 0;raw_class=data.get("class_id")
                    target=c.execute("SELECT id,role FROM users WHERE id=?",(uid,)).fetchone()
                    if not target or target["role"]!=role or role not in ("student","teacher","parent","admin"):self.sendj(400,{"error":"Пользователь не найден или роль не совпадает"});return
                    class_id=int(raw_class) if raw_class not in (None,"") else None
                    if role!="student":class_id=None
                    class_row=c.execute("SELECT name FROM classes WHERE id=?",(class_id,)).fetchone() if class_id else None
                    if role=="student" and (not class_row or class_grade(class_row["name"]) not in range(5,12)):
                        self.sendj(400,{"error":"Ученика можно назначить только в 5–11 класс. Для 1–4 классов используйте родительский аккаунт."});return
                    if class_id and not class_row:self.sendj(400,{"error":"Класс не найден"});return
                    if uid==u["id"] and not active:self.sendj(400,{"error":"Нельзя отключить собственную учётную запись"});return
                    c.execute("UPDATE users SET class_id=?,active=? WHERE id=?",(class_id,active,uid));audit(c,u["id"],"user_profile_updated",f"user={uid}; active={active}; class={class_id}");c.commit();self.sendj(200,{"ok":True});return
                if path.startswith("/api/admin/relations/"):
                    if u["role"]!="admin":self.sendj(403,{"error":"Доступ только для администрации"});return
                    action=path.rsplit("/",1)[-1]
                    if action in ("link","unlink"):
                        pid=int(data.get("parent_id",0));sid=int(data.get("student_id",0))
                        valid=c.execute("SELECT COUNT(*) FROM users WHERE (id=? AND role='parent' AND active=1) OR (id=? AND role='student' AND active=1)",(pid,sid)).fetchone()[0]
                        if valid!=2:self.sendj(400,{"error":"Выберите действующего родителя и ученика"});return
                        if action=="link":
                            c.execute("INSERT OR IGNORE INTO parent_links(parent_id,student_id) VALUES(?,?)",(pid,sid));audit(c,u["id"],"parent_child_linked",f"parent={pid}; student={sid}")
                        else:
                            c.execute("DELETE FROM parent_links WHERE parent_id=? AND student_id=?",(pid,sid));audit(c,u["id"],"parent_child_unlinked",f"parent={pid}; student={sid}")
                    elif action in ("qualification","unqualification"):
                        tid=int(data.get("teacher_id",0));subid=int(data.get("subject_id",0))
                        if not c.execute("SELECT 1 FROM users WHERE id=? AND role='teacher' AND active=1",(tid,)).fetchone() or not c.execute("SELECT 1 FROM subjects WHERE id=?",(subid,)).fetchone():self.sendj(400,{"error":"Выберите действующего учителя и существующий предмет"});return
                        if action=="qualification":
                            c.execute("INSERT OR IGNORE INTO teacher_subjects(teacher_id,subject_id) VALUES(?,?)",(tid,subid));audit(c,u["id"],"teacher_qualification_added",f"teacher={tid}; subject={subid}")
                        else:
                            used=c.execute("SELECT 1 FROM lessons WHERE teacher_id=? AND subject_id=? LIMIT 1",(tid,subid)).fetchone()
                            if used:self.sendj(409,{"error":"Нельзя удалить квалификацию: учитель уже ведёт этот предмет в расписании"});return
                            c.execute("DELETE FROM teacher_subjects WHERE teacher_id=? AND subject_id=?",(tid,subid));audit(c,u["id"],"teacher_qualification_removed",f"teacher={tid}; subject={subid}")
                    else:self.sendj(404,{"error":"Операция не найдена"});return
                    c.commit();self.sendj(200,{"ok":True});return
                if path=="/api/attendance":
                    if u["role"] not in ("teacher","admin"):self.sendj(403,{"error":"Отмечать посещаемость могут учителя и администрация"});return
                    try:
                        lid=int(data.get("lesson_id",0));sid=int(data.get("student_id",0));mins=int(data.get("minutes_late",0))
                        day=date.fromisoformat(str(data.get("attendance_date",""))).isoformat()
                    except (TypeError,ValueError):
                        self.sendj(400,{"error":"Укажите корректные урок, ученика, дату и минуты опоздания"});return
                    status=str(data.get("status",""));note=str(data.get("note",""))[:250]
                    lesson=c.execute("SELECT * FROM lessons WHERE id=?",(lid,)).fetchone();student=c.execute("SELECT id,class_id FROM users WHERE id=? AND role='student' AND active=1",(sid,)).fetchone()
                    if not lesson or not student or student["class_id"]!=lesson["class_id"] or status not in ("present","absent","late","excused") or mins<0 or mins>300:self.sendj(400,{"error":"Проверьте урок, ученика и статус"});return
                    if u["role"]=="teacher":
                        ok=lesson["teacher_id"]==u["id"] or c.execute("SELECT 1 FROM lesson_substitutions WHERE lesson_id=? AND substitution_date=? AND substitute_teacher_id=?",(lid,day,u["id"])).fetchone()
                        if not ok:self.sendj(403,{"error":"Можно отмечать только свои уроки или утверждённые замены"});return
                    if date.fromisoformat(day).weekday()!=lesson["weekday"]:self.sendj(400,{"error":"Дата не соответствует дню недели урока"});return
                    if status!="late":mins=0
                    c.execute("INSERT INTO attendance(lesson_id,student_id,attendance_date,status,minutes_late,note,marked_by,created_at) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(lesson_id,student_id,attendance_date) DO UPDATE SET status=excluded.status,minutes_late=excluded.minutes_late,note=excluded.note,marked_by=excluded.marked_by,created_at=excluded.created_at",(lid,sid,day,status,mins,note,u["id"],datetime.now().isoformat(timespec="seconds")))
                    audit(c,u["id"],"attendance_saved",f"lesson={lid}; student={sid}; date={day}; status={status}");c.commit();self.sendj(201,{"ok":True});return
                if path=="/api/term-grades":
                    if u["role"]!="admin":self.sendj(403,{"error":"Итоговые оценки может утверждать только администрация"});return
                    try:
                        sid=int(data.get("student_id",0));subid=int(data.get("subject_id",0));grade=int(data.get("final_grade",0))
                    except (TypeError,ValueError):
                        self.sendj(400,{"error":"Проверьте ученика, предмет и итоговую оценку"});return
                    period=str(data.get("period",""));year=str(data.get("school_year","" )).strip();comment=str(data.get("comment",""))[:250]
                    if not c.execute("SELECT id FROM users WHERE id=? AND role='student' AND active=1",(sid,)).fetchone() or not c.execute("SELECT id FROM subjects WHERE id=?",(subid,)).fetchone() or period not in ("1 четверть","2 четверть","3 четверть","4 четверть","год") or not re.fullmatch(r"20\d{2}/20\d{2}",year) or grade not in range(1,6):self.sendj(400,{"error":"Проверьте ученика, предмет, период, учебный год и оценку"});return
                    c.execute("INSERT INTO term_grades(student_id,subject_id,period,school_year,final_grade,comment,created_by,created_at) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(student_id,subject_id,period,school_year) DO UPDATE SET final_grade=excluded.final_grade,comment=excluded.comment,created_by=excluded.created_by,created_at=excluded.created_at",(sid,subid,period,year,grade,comment,u["id"],datetime.now().isoformat(timespec="seconds")))
                    audit(c,u["id"],"term_grade_saved",f"student={sid}; subject={subid}; period={period}; year={year}");c.commit();self.sendj(201,{"ok":True})
                elif path=="/api/assessments":
                    if u["role"] not in ("teacher","admin"):self.sendj(403,{"error":"Создавать тесты могут учителя и администрация"});return
                    title=str(data.get("title"," ")).strip();desc=str(data.get("description","" )).strip();questions=data.get("questions")
                    try:
                        class_id=int(data.get("class_id",u["class_id"] or 0));subject_id=int(data.get("subject_id",0))
                        max_attempts=int(data.get("max_attempts",1));due=str(data.get("due_at","" )).strip()
                    except (TypeError,ValueError):
                        self.sendj(400,{"error":"Проверьте класс, предмет, число попыток и срок"});return
                    if not title or len(title)>120 or len(desc)>1000 or not c.execute("SELECT 1 FROM classes WHERE id=?",(class_id,)).fetchone() or not c.execute("SELECT 1 FROM subjects WHERE id=?",(subject_id,)).fetchone() or not isinstance(questions,list) or not 1<=len(questions)<=30 or max_attempts not in range(1,6):self.sendj(400,{"error":"Проверьте название, класс, предмет, 1–30 вопросов и число попыток (1–5)"});return
                    clean=[]
                    for q in questions:
                        if not isinstance(q,dict):self.sendj(400,{"error":"Некорректный вопрос"});return
                        text=str(q.get("text"," ")).strip();opts=q.get("options");ci=q.get("correct_index")
                        if not text or len(text)>500 or not isinstance(opts,list) or not 2<=len(opts)<=6 or any(not isinstance(x,str) or not x.strip() or len(x)>200 for x in opts) or type(ci) is not int or ci<0 or ci>=len(opts):self.sendj(400,{"error":"Каждый вопрос должен иметь 2–6 вариантов и правильный вариант"});return
                        clean.append({"text":text,"options":[x.strip() for x in opts],"correct_index":ci})
                    if u["role"]=="teacher" and not c.execute("SELECT 1 FROM lessons WHERE teacher_id=? AND class_id=? AND subject_id=?",(u["id"],class_id,subject_id)).fetchone():self.sendj(403,{"error":"Можно создавать тесты только для своего предмета и класса"});return
                    if due:
                        try:datetime.fromisoformat(due)
                        except ValueError:self.sendj(400,{"error":"Срок должен быть в формате ISO, например 2027-01-15T18:00"});return
                    now=datetime.now().isoformat(timespec="seconds")
                    cur=c.execute("INSERT INTO assessments(author_id,class_id,subject_id,title,description,questions_json,due_at,max_attempts,created_at) VALUES(?,?,?,?,?,?,?,?,?)",(u["id"],class_id,subject_id,title,desc,json.dumps(clean,ensure_ascii=False),due,max_attempts,now))
                    audit(c,u["id"],"assessment_created",f"assessment={cur.lastrowid}; class={class_id}; questions={len(clean)}")
                    c.commit();self.sendj(201,{"ok":True,"assessment_id":cur.lastrowid});return
                elif path=="/api/assessments/submit":
                    if u["role"]!="student":self.sendj(403,{"error":"Тест может проходить только ученик"});return
                    try:aid=int(data.get("assessment_id",0))
                    except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный идентификатор теста"});return
                    answers=data.get("answers")
                    a=c.execute("SELECT * FROM assessments WHERE id=? AND class_id=? AND active=1",(aid,u["class_id"])).fetchone()
                    if not a:self.sendj(404,{"error":"Тест не найден для вашего класса"});return
                    if a["due_at"] and datetime.now().isoformat(timespec="minutes")>a["due_at"]:self.sendj(400,{"error":"Срок прохождения теста истёк"});return
                    qs=json.loads(a["questions_json"])
                    if not isinstance(answers,list) or len(answers)!=len(qs) or any(type(x) is not int or x<0 or x>=len(q["options"]) for x,q in zip(answers,qs)):self.sendj(400,{"error":"Ответьте на каждый вопрос допустимым вариантом"});return
                    used=c.execute("SELECT COUNT(*) FROM assessment_attempts WHERE assessment_id=? AND student_id=?",(aid,u["id"])).fetchone()[0]
                    if used>=a["max_attempts"]:self.sendj(409,{"error":"Попытки прохождения закончились"});return
                    score=sum(1 for answer,q in zip(answers,qs) if answer==q["correct_index"]);now=datetime.now().isoformat(timespec="seconds")
                    c.execute("INSERT INTO assessment_attempts(assessment_id,student_id,attempt_no,answers_json,score,total,submitted_at) VALUES(?,?,?,?,?,?,?)",(aid,u["id"],used+1,json.dumps(answers),score,len(qs),now))
                    pct=round(score*100/len(qs));c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",(a["author_id"],"Ученик прошёл тест",f"{u['full_name']}: {a['title']} — {score}/{len(qs)} ({pct}%)",now))
                    audit(c,u["id"],"assessment_submitted",f"assessment={aid}; score={score}/{len(qs)}")
                    c.commit();self.sendj(201,{"ok":True,"score":score,"total":len(qs),"percent":pct,"attempt":used+1});return
                elif path=="/api/homework/submit":
                    if u["role"]!="student":self.sendj(403,{"error":"Сдавать работу может только ученик"});return
                    try:hid=int(data.get("homework_id",0))
                    except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный идентификатор задания"});return
                    answer=str(data.get("answer","")).strip()
                    hw=c.execute("SELECT id,class_id,teacher_id,title FROM homework WHERE id=? AND class_id=?",(hid,u["class_id"])).fetchone()
                    if not hw:self.sendj(404,{"error":"Задание не найдено для вашего класса"});return
                    if not answer or len(answer)>5000:self.sendj(400,{"error":"Ответ должен содержать от 1 до 5000 символов"});return
                    now=datetime.now().isoformat(timespec="seconds")
                    c.execute("INSERT INTO homework_submissions(homework_id,student_id,answer,submitted_at) VALUES(?,?,?,?) ON CONFLICT(homework_id,student_id) DO UPDATE SET answer=excluded.answer,status='submitted',teacher_comment='',submitted_at=excluded.submitted_at,reviewed_at=NULL",(hid,u["id"],answer,now))
                    c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",(hw["teacher_id"],"Новая работа ученика",f'{u["full_name"]}: {hw["title"]}',now))
                    audit(c,u["id"],"homework_submitted",f"homework={hid}");c.commit();self.sendj(201,{"ok":True})
                elif path=="/api/homework/review":
                    if u["role"] not in ("teacher","admin"):self.sendj(403,{"error":"Проверять работы могут учителя и администрация"});return
                    try:sid=int(data.get("submission_id",0))
                    except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный идентификатор работы"});return
                    status=str(data.get("status",""));comment=str(data.get("teacher_comment","")).strip()
                    if status not in ("reviewed","returned") or len(comment)>500:self.sendj(400,{"error":"Некорректный результат проверки"});return
                    row=c.execute("SELECT hs.id,hs.student_id,h.teacher_id,h.title FROM homework_submissions hs JOIN homework h ON h.id=hs.homework_id WHERE hs.id=?",(sid,)).fetchone()
                    if not row:self.sendj(404,{"error":"Работа не найдена"});return
                    if u["role"]=="teacher" and row["teacher_id"]!=u["id"]:self.sendj(403,{"error":"Можно проверять только работы по своим заданиям"});return
                    now=datetime.now().isoformat(timespec="seconds")
                    c.execute("UPDATE homework_submissions SET status=?,teacher_comment=?,reviewed_at=? WHERE id=?",(status,comment,now,sid))
                    c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",(row["student_id"],"Домашняя работа проверена",("Работа принята." if status=="reviewed" else "Работа возвращена на доработку.")+((" Комментарий: "+comment) if comment else ""),now))
                    audit(c,u["id"],"homework_reviewed",f"submission={sid}; status={status}");c.commit();self.sendj(200,{"ok":True})
                elif path=="/api/grades":
                    if u["role"] not in ("teacher","admin"):self.sendj(403,{"error":"Недостаточно прав"});return
                    try:
                        sid=int(data.get("student_id",0));subid=int(data.get("subject_id",0));grade=int(data.get("grade",0))
                        grade_id=int(data.get("grade_id",0) or 0)
                    except (TypeError,ValueError):
                        self.sendj(400,{"error":"Проверьте ученика, предмет и оценку"});return
                    student=c.execute("SELECT id,class_id,full_name FROM users WHERE id=? AND role='student' AND active=1",(sid,)).fetchone()
                    subject=c.execute("SELECT id,name FROM subjects WHERE id=?",(subid,)).fetchone()
                    if not student or not subject or grade not in range(1,6):self.sendj(400,{"error":"Проверьте ученика, предмет и оценку"});return
                    if u["role"]=="teacher" and not c.execute("SELECT id FROM lessons WHERE teacher_id=? AND class_id=? AND subject_id=?",(u["id"],student["class_id"],subid)).fetchone():
                        self.sendj(403,{"error":"Вы можете выставлять и изменять оценки только по своему предмету и классу"});return
                    now=datetime.now().isoformat(timespec="seconds")
                    if grade_id:
                        existing=c.execute("SELECT id,student_id,teacher_id,subject_id,grade FROM grades WHERE id=?",(grade_id,)).fetchone()
                        if not existing:self.sendj(404,{"error":"Оценка не найдена"});return
                        if existing["student_id"]!=sid or existing["subject_id"]!=subid:self.sendj(400,{"error":"Ученик и предмет не совпадают с выбранной оценкой"});return
                        if u["role"]=="teacher" and existing["teacher_id"]!=u["id"]:
                            self.sendj(403,{"error":"Изменять можно только оценки, выставленные вами"});return
                        old_grade=existing["grade"]
                        c.execute("UPDATE grades SET grade=?,comment=?,created_at=? WHERE id=?",(grade,str(data.get("comment",""))[:250],now,grade_id))
                        audit(c,u["id"],"grade_changed",f"grade_id={grade_id}; student={sid}; subject={subid}; old={old_grade}; new={grade}")
                        title="Оценка изменена"
                        body=f"Учитель изменил оценку по предмету «{subject['name']}»: {old_grade} → {grade}."
                        status=200
                    else:
                        cur=c.execute("INSERT INTO grades(student_id,teacher_id,subject_id,grade,comment,created_at) VALUES(?,?,?,?,?,?)",
                              (sid,u["id"],subid,grade,str(data.get("comment",""))[:250],now))
                        grade_id=cur.lastrowid
                        audit(c,u["id"],"grade_added",f"student={sid}; subject={subid}; grade={grade}")
                        title="Выставлена новая оценка"
                        body=f"По предмету «{subject['name']}» выставлена оценка: {grade}."
                        status=201
                    recipients={sid}
                    recipients.update(x["parent_id"] for x in c.execute("SELECT pl.parent_id FROM parent_links pl JOIN users pa ON pa.id=pl.parent_id WHERE pl.student_id=? AND pa.active=1 AND pa.role='parent'",(sid,)).fetchall())
                    c.executemany("INSERT INTO notifications(user_id,title,body,created_at,is_read) VALUES(?,?,?,?,0)",[(rid,title,body,now) for rid in recipients if rid!=u["id"]])
                    c.commit();self.sendj(status,{"ok":True,"grade_id":grade_id,"changed":bool(data.get("grade_id"))})
                elif path=="/api/homework":
                    if u["role"] not in ("teacher","admin"):self.sendj(403,{"error":"Недостаточно прав"});return
                    title=str(data.get("title","")).strip();desc=str(data.get("description","")).strip()
                    try:
                        due=date.fromisoformat(str(data.get("due_date",""))).isoformat()
                        class_id=int(data.get("class_id",0));subid=int(data.get("subject_id",0))
                    except (TypeError,ValueError):
                        self.sendj(400,{"error":"Укажите корректные класс, предмет и срок сдачи"});return
                    sub=c.execute("SELECT id,name FROM subjects WHERE id=?",(subid,)).fetchone()
                    target=c.execute("SELECT id,name FROM classes WHERE id=?",(class_id,)).fetchone()
                    if not title or len(title)>120 or len(desc)>2000 or not sub or not target:
                        self.sendj(400,{"error":"Проверьте класс, предмет, название и описание задания"});return
                    if u["role"]=="teacher" and not c.execute("SELECT id FROM lessons WHERE teacher_id=? AND class_id=? AND subject_id=?",(u["id"],class_id,subid)).fetchone():
                        self.sendj(403,{"error":"Вы можете задавать работу только своему предмету в классе, где ведёте уроки"});return
                    now=datetime.now().isoformat(timespec="seconds")
                    cur=c.execute("INSERT INTO homework(teacher_id,class_id,subject_id,title,description,due_date,created_at) VALUES(?,?,?,?,?,?,?)",
                              (u["id"],class_id,subid,title,desc,due,now))
                    recipients=c.execute("SELECT id FROM users WHERE active=1 AND ((role='student' AND class_id=?) OR (role='parent' AND id IN (SELECT pl.parent_id FROM parent_links pl JOIN users st ON st.id=pl.student_id WHERE st.active=1 AND st.role='student' AND st.class_id=?)))",(class_id,class_id)).fetchall()
                    body=f'Новое домашнее задание по предмету «{sub["name"]}»: {title}. Срок сдачи: {due}.'
                    c.executemany("INSERT INTO notifications(user_id,title,body,created_at,is_read) VALUES(?,?,?,?,0)",[(x["id"],"Новое домашнее задание",body,now) for x in recipients])
                    audit(c,u["id"],"homework_published",f"homework={cur.lastrowid}; class={class_id}; subject={subid}")
                    c.commit();self.sendj(201,{"ok":True,"homework_id":cur.lastrowid,"notified":len(recipients)})
                elif path=="/api/lesson-changes":
                    if u["role"]!="admin":self.sendj(403,{"error":"Оформлять и отменять переносы может только администрация"});return
                    action=str(data.get("action","create"))
                    if action=="delete":
                        try:change_id=int(data.get("change_id",0))
                        except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный номер переноса"});return
                        row=c.execute("SELECT x.*,l.class_id,l.subject_id,l.teacher_id,s.name subject,cl.name class_name,l.lesson_no FROM lesson_date_changes x JOIN lessons l ON l.id=x.lesson_id JOIN subjects s ON s.id=l.subject_id JOIN classes cl ON cl.id=l.class_id WHERE x.id=?",(change_id,)).fetchone()
                        if not row:self.sendj(404,{"error":"Перенос не найден"});return
                        c.execute("DELETE FROM lesson_date_changes WHERE id=?",(change_id,))
                        now=datetime.now().isoformat(timespec="seconds");body=f"Перенос урока {row['subject']} ({row['class_name']}, {row['lesson_no']}-й урок) на {row['new_date']} отменён."
                        recipients=c.execute("SELECT id FROM users WHERE active=1 AND (id=? OR (role='student' AND class_id=?) OR (role='parent' AND id IN (SELECT pl.parent_id FROM parent_links pl JOIN users st ON st.id=pl.student_id JOIN users pa ON pa.id=pl.parent_id WHERE st.active=1 AND st.role='student' AND pa.active=1 AND pa.role='parent' AND st.class_id=?)))",(row['teacher_id'],row['class_id'],row['class_id'])).fetchall()
                        c.executemany("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",[(r['id'],"Перенос урока отменён",body,now) for r in recipients if r['id']!=u['id']])
                        audit(c,u['id'],"lesson_change_cancelled",f"change_id={change_id}");c.commit();self.sendj(200,{"ok":True});return
                    if action!="create":self.sendj(400,{"error":"Неизвестное действие"});return
                    try:lesson_id=int(data.get("lesson_id",0));old=date.fromisoformat(str(data.get("original_date",""))).isoformat();new=date.fromisoformat(str(data.get("new_date",""))).isoformat()
                    except (TypeError,ValueError):self.sendj(400,{"error":"Укажите урок и обе корректные даты"});return
                    lesson=c.execute("SELECT l.*,cl.name class_name,s.name subject,t.full_name teacher FROM lessons l JOIN classes cl ON cl.id=l.class_id JOIN subjects s ON s.id=l.subject_id JOIN users t ON t.id=l.teacher_id WHERE l.id=?",(lesson_id,)).fetchone()
                    if not lesson:self.sendj(404,{"error":"Урок не найден"});return
                    if date.fromisoformat(old).weekday()!=lesson['weekday'] or old==new:self.sendj(400,{"error":"Исходная дата должна совпадать с днём урока, а новая дата — отличаться"});return
                    if c.execute("SELECT 1 FROM lesson_date_changes WHERE lesson_id=? AND original_date=?",(lesson_id,old)).fetchone():self.sendj(409,{"error":"Для этого урока на выбранную дату перенос уже оформлен"});return
                    note=str(data.get("note","" )).strip()[:250];now=datetime.now().isoformat(timespec="seconds")
                    c.execute("INSERT INTO lesson_date_changes(lesson_id,original_date,new_date,note,changed_by,created_at) VALUES(?,?,?,?,?,?)",(lesson_id,old,new,note,u['id'],now))
                    body=f"Урок {lesson['subject']} ({lesson['class_name']}, {lesson['lesson_no']}-й урок) перенесён с {old} на {new}."+(" Причина: "+note if note else "")
                    recipients=c.execute("SELECT id FROM users WHERE active=1 AND (id=? OR (role='student' AND class_id=?) OR (role='parent' AND id IN (SELECT pl.parent_id FROM parent_links pl JOIN users st ON st.id=pl.student_id JOIN users pa ON pa.id=pl.parent_id WHERE st.active=1 AND st.role='student' AND pa.active=1 AND pa.role='parent' AND st.class_id=?)))",(lesson['teacher_id'],lesson['class_id'],lesson['class_id'])).fetchall()
                    c.executemany("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",[(r['id'],"Изменение расписания",body,now) for r in recipients if r['id']!=u['id']])
                    audit(c,u['id'],"lesson_date_changed",f"lesson_id={lesson_id}; old={old}; new={new}");c.commit();self.sendj(201,{"ok":True})
                elif path=="/api/events":
                    if u["role"] not in ("teacher","admin"):self.sendj(403,{"error":"Недостаточно прав"});return
                    action=str(data.get("action","create"));
                    try:event_id=int(data.get("event_id",0)) if action in ("update","delete") else 0
                    except (TypeError,ValueError):self.sendj(400,{"error":"Некорректный номер события"});return
                    if action not in ("create","update","delete"):self.sendj(400,{"error":"Неизвестное действие"});return
                    existing=c.execute("SELECT id,author_id FROM school_events WHERE id=?",(event_id,)).fetchone() if event_id else None
                    if action in ("update","delete"):
                        if not existing:self.sendj(404,{"error":"Событие не найдено"});return
                        if u["role"]!="admin" and existing["author_id"]!=u["id"]:self.sendj(403,{"error":"Можно изменять только собственные события"});return
                    if action=="delete":
                        c.execute("DELETE FROM school_events WHERE id=?",(event_id,));audit(c,u["id"],"school_event_deleted",f"event_id={event_id}");c.commit();self.sendj(200,{"ok":True});return
                    title=str(data.get("title","")).strip();desc=str(data.get("description","")).strip();kind=str(data.get("event_type","event"))
                    try:event_date=date.fromisoformat(str(data.get("event_date",""))).isoformat()
                    except ValueError:self.sendj(400,{"error":"Укажите корректную дату события"});return
                    if not title or len(title)>120 or len(desc)>1500 or kind not in ("event","exam","holiday"):self.sendj(400,{"error":"Проверьте название, описание и тип события"});return
                    if action=="create":
                        cur=c.execute("INSERT INTO school_events(author_id,title,description,event_date,event_type,audience,created_at) VALUES(?,?,?,?,?,?,?)",(u["id"],title,desc,event_date,kind,"all",datetime.now().isoformat(timespec="seconds")));event_id=cur.lastrowid
                        audit(c,u["id"],"school_event_created",f"event_id={event_id}; type={kind}; date={event_date}")
                        notice_title="Новое событие в школьном календаре"
                    else:
                        c.execute("UPDATE school_events SET title=?,description=?,event_date=?,event_type=? WHERE id=?",(title,desc,event_date,kind,event_id))
                        audit(c,u["id"],"school_event_updated",f"event_id={event_id}; type={kind}; date={event_date}")
                        notice_title="Изменение школьного календаря"
                    notice_body=f"{title} · {event_date}"
                    c.execute("INSERT INTO notifications(user_id,title,body,created_at,is_read) SELECT id,?,?,?,0 FROM users WHERE active=1 AND id<>?",(notice_title,notice_body,datetime.now().isoformat(timespec="seconds"),u["id"]))
                    c.commit();self.sendj(201 if action=="create" else 200,{"ok":True,"event_id":event_id})
                elif path=="/api/materials":
                    if u["role"] not in ("teacher","admin"):self.sendj(403,{"error":"Недостаточно прав"});return
                    title=str(data.get("title","")).strip();desc=str(data.get("description","")).strip();url=str(data.get("resource_url","")).strip()
                    try:subid=int(data.get("subject_id",0));class_id=int(data.get("class_id",0))
                    except (TypeError,ValueError):self.sendj(400,{"error":"Выберите корректные класс и предмет"});return
                    sub=c.execute("SELECT id FROM subjects WHERE id=?",(subid,)).fetchone()
                    target=c.execute("SELECT id,name FROM classes WHERE id=?",(class_id,)).fetchone()
                    if not title or len(title)>120 or len(desc)>500 or not sub or not target or not url.startswith("https://") or len(url)>1000:
                        self.sendj(400,{"error":"Укажите класс, название, предмет и безопасную ссылку https://"});return
                    if u["role"]=="teacher" and not c.execute("SELECT id FROM lessons WHERE teacher_id=? AND class_id=? AND subject_id=?",(u["id"],class_id,subid)).fetchone():
                        self.sendj(403,{"error":"Можно добавлять материалы только по своему предмету в классе, где вы ведёте уроки"});return
                    now=datetime.now().isoformat(timespec="seconds")
                    cur=c.execute("INSERT INTO learning_materials(author_id,class_id,subject_id,title,description,resource_url,created_at) VALUES(?,?,?,?,?,?,?)",
                              (u["id"],class_id,subid,title,desc,url,now))
                    recipients=c.execute("SELECT id FROM users WHERE active=1 AND ((role='student' AND class_id=?) OR (role='parent' AND id IN (SELECT pl.parent_id FROM parent_links pl JOIN users st ON st.id=pl.student_id JOIN users pa ON pa.id=pl.parent_id WHERE st.active=1 AND st.role='student' AND pa.active=1 AND pa.role='parent' AND st.class_id=?)))",(class_id,class_id)).fetchall()
                    body=f'Новый учебный материал по предмету «{sub["name"]}»: {title}.'
                    c.executemany("INSERT INTO notifications(user_id,title,body,created_at,is_read) VALUES(?,?,?,?,0)",[(x["id"],"Новый учебный материал",body,now) for x in recipients])
                    audit(c,u["id"],"learning_material_published",f"material={cur.lastrowid}; class={class_id}; subject={subid}")
                    c.commit();self.sendj(201,{"ok":True,"material_id":cur.lastrowid,"notified":len(recipients)})
                elif path=="/api/messages":
                    peer=int(data.get("peer_id",0));body=str(data.get("body","")).strip()
                    allowed={"student":["teacher","admin"],"parent":["teacher","admin"],
                             "teacher":["student","parent","admin"],"admin":["student","teacher","parent"]}
                    target=c.execute("SELECT id,role FROM users WHERE id=? AND active=1",(peer,)).fetchone()
                    if not target or target["role"] not in allowed.get(u["role"],[]):
                        self.sendj(403,{"error":"Нельзя отправить сообщение этому пользователю"});return
                    if not body or len(body)>2000:self.sendj(400,{"error":"Сообщение должно содержать от 1 до 2000 символов"});return
                    now=datetime.now().isoformat(timespec="seconds")
                    c.execute("INSERT INTO direct_messages(sender_id,recipient_id,body,created_at) VALUES(?,?,?,?)",(u["id"],peer,body,now))
                    c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",
                              (peer,"Новое сообщение",f"Новое сообщение от {u['full_name']}",now))
                    audit(c,u["id"],"message_sent",f"recipient={peer}")
                    c.commit();self.sendj(201,{"ok":True})
                elif path=="/api/announcements":
                    if u["role"] not in ("admin","teacher"):self.sendj(403,{"error":"Публиковать объявления могут учителя и администрация"});return
                    title=str(data.get("title","")).strip();body=str(data.get("body","")).strip()
                    audience=str(data.get("audience","all"))
                    if not title or len(title)>120 or not body or len(body)>5000 or audience not in ("all","student","parent","teacher"):
                        self.sendj(400,{"error":"Проверьте заголовок, текст и аудиторию объявления"});return
                    now=datetime.now().isoformat(timespec="seconds")
                    c.execute("INSERT INTO announcements(author_id,title,body,audience,created_at) VALUES(?,?,?,?,?)",(u["id"],title,body,audience,now))
                    roles=["student","teacher","admin","parent"] if audience=="all" else [audience]
                    marks=",".join("?" for _ in roles)
                    recipients=c.execute(f"SELECT id FROM users WHERE active=1 AND role IN ({marks})",roles).fetchall()
                    for rec in recipients:
                        if rec["id"]!=u["id"]:
                            c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",(rec["id"],"Новое школьное объявление",title,now))
                    audit(c,u["id"],"announcement_published",title[:100])
                    c.commit();self.sendj(201,{"ok":True})
                elif path=="/api/logout":
                    raw=self.headers.get("Authorization","").removeprefix("Bearer ").strip();c.execute("DELETE FROM auth_sessions WHERE token_hash=?",(hashlib.sha256(raw.encode()).hexdigest(),));c.commit();self.sendj(200,{"ok":True})
                elif path=="/api/absence":
                    if u["role"]!="teacher":self.sendj(403,{"error":"Заявку может отправить только учитель"});return
                    day=date.fromisoformat(str(data.get("absence_date","")))
                    if day<date.today():self.sendj(400,{"error":"Дата не может быть в прошлом"});return
                    ids=data.get("lesson_ids",[])
                    if not isinstance(ids,list) or not ids:self.sendj(400,{"error":"Выберите хотя бы один урок"});return
                    valid=[]
                    for raw in ids:
                        lid=int(raw)
                        lesson=c.execute("SELECT id FROM lessons WHERE id=? AND teacher_id=?",(lid,u["id"])).fetchone()
                        if not lesson:self.sendj(403,{"error":"Выбран урок, который не относится к вашему расписанию"});return
                        valid.append(str(lid))
                    cur=c.execute("INSERT INTO absence_requests(teacher_id,absence_date,lesson_ids,note,created_at) VALUES(?,?,?,?,?)",
                      (u["id"],day.isoformat(),",".join(valid),str(data.get("note",""))[:400],datetime.now().isoformat(timespec="seconds")))
                    rid=cur.lastrowid
                    admins=c.execute("SELECT id FROM users WHERE role='admin' AND active=1").fetchall()
                    for a in admins:
                        c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",
                          (a["id"],"Новая заявка об отсутствии",f'{u["full_name"]}: {day.isoformat()}, уроки {", ".join(valid)}',datetime.now().isoformat(timespec="seconds")))
                    audit(c,u["id"],"absence_submitted",f"request={rid}")
                    c.commit();generate_proposals();self.sendj(201,{"ok":True})
                elif path=="/api/approve":
                    if u["role"]!="admin":self.sendj(403,{"error":"Только администрация может утверждать замену"});return
                    rid=int(data["request_id"]);pid=int(data["proposal_id"])
                    req=c.execute("SELECT * FROM absence_requests WHERE id=? AND status='pending'",(rid,)).fetchone()
                    prop=c.execute("SELECT * FROM substitutions WHERE id=? AND absence_request_id=? AND status='proposed'",(pid,rid)).fetchone()
                    if not req or not prop:self.sendj(404,{"error":"Заявка или предложение уже обработаны"});return
                    c.execute("UPDATE substitutions SET status='approved',approved_by=? WHERE id=?",(u["id"],pid))
                    # Замена действует только на календарную дату; постоянное расписание не меняется.
                    c.execute("INSERT INTO lesson_substitutions(lesson_id,substitution_date,substitute_teacher_id,approved_by,created_at) VALUES(?,?,?,?,?) ON CONFLICT(lesson_id,substitution_date) DO UPDATE SET substitute_teacher_id=excluded.substitute_teacher_id,approved_by=excluded.approved_by,created_at=excluded.created_at",(prop["lesson_id"],req["absence_date"],prop["substitute_teacher_id"],u["id"],datetime.now().isoformat(timespec="seconds")))
                    remaining=c.execute("SELECT COUNT(*) FROM substitutions WHERE absence_request_id=? AND status='proposed'",(rid,)).fetchone()[0]+c.execute("SELECT COUNT(*) FROM lesson_swap_proposals WHERE absence_request_id=? AND status='proposed'",(rid,)).fetchone()[0]
                    if remaining==0:c.execute("UPDATE absence_requests SET status='approved',reviewed_by=? WHERE id=?",(u["id"],rid))
                    recipients=c.execute("SELECT id FROM users WHERE role IN ('student','parent','teacher') AND active=1").fetchall()
                    subname=c.execute("SELECT full_name FROM users WHERE id=?",(prop["substitute_teacher_id"],)).fetchone()["full_name"]
                    for rec in recipients:
                        c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",
                          (rec["id"],"Обновление расписания",f"Утверждена замена учителя: {subname}. Проверьте расписание.",datetime.now().isoformat(timespec="seconds")))
                    audit(c,u["id"],"substitution_approved",f"request={rid}; proposal={pid}")
                    c.commit();self.sendj(200,{"ok":True})
                elif path=="/api/approve-swap":
                    if u["role"]!="admin":self.sendj(403,{"error":"Только администрация может утверждать обмен уроками"});return
                    rid=int(data["request_id"]);pid=int(data["proposal_id"])
                    req=c.execute("SELECT * FROM absence_requests WHERE id=? AND status='pending'",(rid,)).fetchone()
                    prop=c.execute("SELECT * FROM lesson_swap_proposals WHERE id=? AND absence_request_id=? AND status='proposed'",(pid,rid)).fetchone()
                    if not req or not prop:self.sendj(404,{"error":"Заявка или предложение обмена уже обработаны"});return
                    a=c.execute("SELECT * FROM lessons WHERE id=?",(prop["absent_lesson_id"],)).fetchone()
                    b=c.execute("SELECT * FROM lessons WHERE id=?",(prop["swap_lesson_id"],)).fetchone()
                    if not a or not b or a["class_id"]!=b["class_id"]:self.sendj(409,{"error":"Уроки изменились, обмен недоступен"});return
                    original=date.fromisoformat(req["absence_date"])
                    target=original+timedelta(days=b["weekday"]-original.weekday())
                    if target<=original or target.weekday()>4:self.sendj(409,{"error":"Для обмена нужен более поздний учебный день той же недели"});return
                    if c.execute("SELECT 1 FROM lesson_date_changes WHERE (lesson_id=? AND original_date=?) OR (lesson_id=? AND original_date=?)",(a["id"],original.isoformat(),b["id"],target.isoformat())).fetchone():
                        self.sendj(409,{"error":"Один из уроков уже перенесён на эту дату"});return
                    c.execute("INSERT INTO lesson_date_changes(lesson_id,original_date,new_date,note,changed_by,created_at) VALUES(?,?,?,?,?,?)",(a["id"],original.isoformat(),target.isoformat(),"Обмен уроками из-за отсутствия учителя",u["id"],datetime.now().isoformat(timespec="seconds")))
                    c.execute("INSERT INTO lesson_date_changes(lesson_id,original_date,new_date,note,changed_by,created_at) VALUES(?,?,?,?,?,?)",(b["id"],target.isoformat(),original.isoformat(),"Обмен уроками из-за отсутствия учителя",u["id"],datetime.now().isoformat(timespec="seconds")))
                    c.execute("UPDATE lesson_swap_proposals SET status='approved',approved_by=? WHERE id=?",(u["id"],pid))
                    pending_sub=c.execute("SELECT COUNT(*) FROM substitutions WHERE absence_request_id=? AND status='proposed'",(rid,)).fetchone()[0]
                    pending_swap=c.execute("SELECT COUNT(*) FROM lesson_swap_proposals WHERE absence_request_id=? AND status='proposed'",(rid,)).fetchone()[0]
                    if pending_sub+pending_swap==0:c.execute("UPDATE absence_requests SET status='approved',reviewed_by=? WHERE id=?",(u["id"],rid))
                    student_ids=c.execute("SELECT id FROM users WHERE class_id=? AND role='student' AND active=1",(a["class_id"],)).fetchall()
                    recipients={x["id"] for x in student_ids}
                    for x in c.execute("SELECT p.parent_id FROM parent_links p JOIN users st ON st.id=p.student_id JOIN users pa ON pa.id=p.parent_id WHERE st.active=1 AND st.role='student' AND pa.active=1 AND pa.role='parent' AND st.class_id=?",(a["class_id"],)).fetchall():recipients.add(x["parent_id"])
                    for uid in recipients:
                        c.execute("INSERT INTO notifications(user_id,title,body,created_at) VALUES(?,?,?,?)",(uid,"Изменение расписания","Два предмета поменялись местами на указанную дату из-за отсутствия учителя. Проверьте расписание.",datetime.now().isoformat(timespec="seconds")))
                    audit(c,u["id"],"lesson_swap_approved",f"request={rid}; proposal={pid}")
                    c.commit();self.sendj(200,{"ok":True})
                elif path=="/api/reject":
                    if u["role"]!="admin":self.sendj(403,{"error":"Только администрация может отклонять заявки"});return
                    rid=int(data["request_id"])
                    cur=c.execute("UPDATE absence_requests SET status='rejected',reviewed_by=? WHERE id=? AND status='pending'",(u["id"],rid))
                    if not cur.rowcount:self.sendj(404,{"error":"Заявка не найдена или уже обработана"});return
                    c.execute("DELETE FROM substitutions WHERE absence_request_id=? AND status='proposed'",(rid,));c.execute("UPDATE lesson_swap_proposals SET status='rejected' WHERE absence_request_id=? AND status='proposed'",(rid,))
                    audit(c,u["id"],"absence_rejected",f"request={rid}")
                    c.commit();self.sendj(200,{"ok":True})
                else:self.sendj(404,{"error":"Маршрут не найден"})
        except (ValueError,KeyError,TypeError):
            self.sendj(400,{"error":"Проверьте введённые данные"})
    def log_message(self,fmt,*args):print("[YaSchool]",fmt%args)

def generate_proposals():
    """Подбирает педагогов с нужной квалификацией и без совпадающего урока.
    Нагрузка считается по числу назначенных уроков; при равенстве — по имени.
    """
    with conn() as c:
        pending=c.execute("SELECT * FROM absence_requests WHERE status='pending'").fetchall()
        for req in pending:
            for raw in req["lesson_ids"].split(","):
                if not raw:continue
                lid=int(raw)
                if c.execute("SELECT id FROM substitutions WHERE absence_request_id=? AND lesson_id=?",(req["id"],lid)).fetchone():continue
                lesson=c.execute("SELECT * FROM lessons WHERE id=?",(lid,)).fetchone()
                if not lesson:continue
                candidates=c.execute("""SELECT u.id,u.full_name,COUNT(l2.id) load_count
                  FROM users u JOIN teacher_subjects ts ON ts.teacher_id=u.id
                  LEFT JOIN lessons l2 ON l2.teacher_id=u.id
                    AND l2.weekday=? AND l2.lesson_no=?
                  WHERE u.role='teacher' AND u.active=1 AND ts.subject_id=?
                    AND u.id<>?
                    AND NOT EXISTS (SELECT 1 FROM lesson_substitutions zs JOIN lessons zl ON zl.id=zs.lesson_id WHERE zs.substitute_teacher_id=u.id AND zs.substitution_date=? AND zl.weekday=? AND zl.lesson_no=?)
                  GROUP BY u.id,u.full_name
                  HAVING COUNT(l2.id)=0
                  ORDER BY (SELECT COUNT(*) FROM lessons lx WHERE lx.teacher_id=u.id),u.full_name""",
                  (lesson["weekday"],lesson["lesson_no"],lesson["subject_id"],req["teacher_id"],req["absence_date"],lesson["weekday"],lesson["lesson_no"])).fetchall()
                if candidates:
                    c.execute("INSERT OR IGNORE INTO substitutions(absence_request_id,lesson_id,substitute_teacher_id,status,created_at) VALUES(?,?,?,'proposed',?)",
                      (req["id"],lid,candidates[0]["id"],datetime.now().isoformat(timespec="seconds")))
                else:
                    absent_day=date.fromisoformat(req["absence_date"])
                    targets=c.execute("SELECT * FROM lessons WHERE class_id=? AND weekday>? AND lesson_no=? ORDER BY weekday",(lesson["class_id"],absent_day.weekday(),lesson["lesson_no"])).fetchall()
                    for target in targets:
                        target_date=absent_day+timedelta(days=target["weekday"]-absent_day.weekday())
                        if c.execute("SELECT 1 FROM lesson_date_changes WHERE (lesson_id=? AND original_date=?) OR (lesson_id=? AND original_date=?)",(lid,absent_day.isoformat(),target["id"],target_date.isoformat())).fetchone():continue
                        if c.execute("SELECT 1 FROM lessons WHERE teacher_id=? AND weekday=? AND lesson_no=?",(lesson["teacher_id"],target["weekday"],lesson["lesson_no"])).fetchone():continue
                        if c.execute("SELECT 1 FROM lessons WHERE teacher_id=? AND weekday=? AND lesson_no=?",(target["teacher_id"],absent_day.weekday(),target["lesson_no"])).fetchone():continue
                        room_a=lesson["room_id"];room_b=target["room_id"]
                        if room_a is not None and c.execute("SELECT 1 FROM lessons WHERE room_id=? AND weekday=? AND lesson_no=?",(room_a,target["weekday"],lesson["lesson_no"])).fetchone():continue
                        if room_b is not None and c.execute("SELECT 1 FROM lessons WHERE room_id=? AND weekday=? AND lesson_no=?",(room_b,absent_day.weekday(),target["lesson_no"])).fetchone():continue
                        c.execute("INSERT OR IGNORE INTO lesson_swap_proposals(absence_request_id,absent_lesson_id,swap_lesson_id,status,created_at) VALUES(?,?,?,'proposed',?)",(req["id"],lid,target["id"],datetime.now().isoformat(timespec="seconds")))
                        break
        c.commit()

if __name__=="__main__":
    init_db()
    generate_proposals()
    print(f"YaSchool 19.0: http://{HOST}:{PORT}")
    print("Демо: admin1, teacher1, teacher2, teacher3 / пароль school123")
    try:ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
    except KeyboardInterrupt:print("Сервер остановлен.")
