import os
import sqlite3
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DB_PATH = os.getenv("YASCHOOL_DB", "/tmp/yaschool.db")
TOKEN_SECRET = os.getenv("YASCHOOL_SECRET", "change-this-secret-before-production").encode()
app = FastAPI(title="YaSchool API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          username TEXT UNIQUE NOT NULL,
          salt TEXT NOT NULL,
          password_hash TEXT NOT NULL,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS timetable(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL,
          weekday INTEGER NOT NULL,
          lesson_no INTEGER NOT NULL,
          subject TEXT NOT NULL,
          room TEXT DEFAULT '',
          teacher TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS homework(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL,
          subject TEXT NOT NULL,
          description TEXT NOT NULL,
          due_date TEXT DEFAULT '',
          done INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS grades(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL,
          subject TEXT NOT NULL,
          grade TEXT NOT NULL,
          date TEXT NOT NULL,
          note TEXT DEFAULT ''
        );
        """)

@app.on_event("startup")
def startup():
    init_db()

def password_hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()

def make_token(user_id: int) -> str:
    expires = int((datetime.now(timezone.utc) + timedelta(days=14)).timestamp())
    body = f"{user_id}.{expires}"
    sig = hmac.new(TOKEN_SECRET, body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"

def current_user(authorization: Optional[str]) -> int:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Требуется вход")
    try:
        user_id, expires, sig = authorization[7:].split(".")
        body = f"{user_id}.{expires}"
        expected = hmac.new(TOKEN_SECRET, body.encode(), hashlib.sha256).hexdigest()
        if int(expires) < int(datetime.now(timezone.utc).timestamp()) or not hmac.compare_digest(sig, expected):
            raise ValueError()
        return int(user_id)
    except Exception:
        raise HTTPException(401, "Сессия недействительна. Войдите снова.")

class AuthData(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)

class Lesson(BaseModel):
    weekday: int = Field(ge=1, le=7)
    lesson_no: int = Field(ge=1, le=12)
    subject: str = Field(min_length=1, max_length=80)
    room: str = Field(default="", max_length=30)
    teacher: str = Field(default="", max_length=80)

class Homework(BaseModel):
    subject: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=1000)
    due_date: str = Field(default="", max_length=20)

class Grade(BaseModel):
    subject: str = Field(min_length=1, max_length=80)
    grade: str = Field(min_length=1, max_length=10)
    date: str = Field(default_factory=lambda: datetime.now().date().isoformat())
    note: str = Field(default="", max_length=200)

@app.get("/health")
def health():
    return {"status": "ok", "service": "YaSchool API"}

@app.post("/api/register")
def register(data: AuthData):
    salt = secrets.token_hex(16)
    hashed = password_hash(data.password, salt)
    try:
        with db() as c:
            cur = c.execute(
                "INSERT INTO users(username,salt,password_hash,created_at) VALUES(?,?,?,?)",
                (data.username.lower(), salt, hashed, datetime.now(timezone.utc).isoformat()),
            )
            user_id = cur.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Это имя пользователя уже занято")
    return {"token": make_token(user_id), "username": data.username.lower()}

@app.post("/api/login")
def login(data: AuthData):
    with db() as c:
        row = c.execute("SELECT * FROM users WHERE username=?", (data.username.lower(),)).fetchone()
    if not row or not hmac.compare_digest(password_hash(data.password, row["salt"]), row["password_hash"]):
        raise HTTPException(401, "Неверное имя пользователя или пароль")
    return {"token": make_token(row["id"]), "username": row["username"]}

@app.get("/api/me")
def me(authorization: Optional[str] = Header(default=None)):
    uid = current_user(authorization)
    with db() as c:
        row = c.execute("SELECT username FROM users WHERE id=?", (uid,)).fetchone()
    if not row:
        raise HTTPException(401, "Пользователь не найден")
    return {"username": row["username"]}

@app.get("/api/timetable")
def get_timetable(authorization: Optional[str] = Header(default=None)):
    uid = current_user(authorization)
    with db() as c:
        rows = c.execute("SELECT weekday,lesson_no,subject,room,teacher FROM timetable WHERE user_id=? ORDER BY weekday,lesson_no", (uid,)).fetchall()
    return [dict(x) for x in rows]

@app.post("/api/timetable")
def add_lesson(data: Lesson, authorization: Optional[str] = Header(default=None)):
    uid = current_user(authorization)
    with db() as c:
        c.execute("INSERT INTO timetable(user_id,weekday,lesson_no,subject,room,teacher) VALUES(?,?,?,?,?,?)",
                  (uid,data.weekday,data.lesson_no,data.subject,data.room,data.teacher))
    return {"ok": True}

@app.get("/api/homework")
def get_homework(authorization: Optional[str] = Header(default=None)):
    uid = current_user(authorization)
    with db() as c:
        rows = c.execute("SELECT id,subject,description,due_date,done FROM homework WHERE user_id=? ORDER BY due_date,id", (uid,)).fetchall()
    return [dict(x) for x in rows]

@app.post("/api/homework")
def add_homework(data: Homework, authorization: Optional[str] = Header(default=None)):
    uid = current_user(authorization)
    with db() as c:
        cur = c.execute("INSERT INTO homework(user_id,subject,description,due_date) VALUES(?,?,?,?)",
                        (uid,data.subject,data.description,data.due_date))
    return {"id": cur.lastrowid, "ok": True}

@app.post("/api/homework/{item_id}/done")
def complete_homework(item_id: int, authorization: Optional[str] = Header(default=None)):
    uid = current_user(authorization)
    with db() as c:
        cur = c.execute("UPDATE homework SET done=1 WHERE id=? AND user_id=?", (item_id,uid))
    if not cur.rowcount:
        raise HTTPException(404, "Задание не найдено")
    return {"ok": True}

@app.get("/api/grades")
def get_grades(authorization: Optional[str] = Header(default=None)):
    uid = current_user(authorization)
    with db() as c:
        rows = c.execute("SELECT id,subject,grade,date,note FROM grades WHERE user_id=? ORDER BY date DESC,id DESC", (uid,)).fetchall()
    return [dict(x) for x in rows]

@app.post("/api/grades")
def add_grade(data: Grade, authorization: Optional[str] = Header(default=None)):
    uid = current_user(authorization)
    with db() as c:
        cur = c.execute("INSERT INTO grades(user_id,subject,grade,date,note) VALUES(?,?,?,?,?)",
                        (uid,data.subject,data.grade,data.date,data.note))
    return {"id": cur.lastrowid, "ok": True}
