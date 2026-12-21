
import sqlite3
import hashlib
import secrets
import re
import json
from pathlib import Path

# 資料庫會建立在 storage.py 同一個資料夾
DB_PATH = Path(__file__).resolve().parent / "lifeopt.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_data (
                user_id INTEGER PRIMARY KEY,
                data TEXT NOT NULL DEFAULT '{}',
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)


def validate_email(email):
    email = email.strip()

    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    if not re.match(pattern, email):
        raise ValueError("電子郵件格式不正確")

    return email.lower()


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        310000
    ).hex()


def register(email, password):
    init_db()

    email = validate_email(email)

    if len(password) < 10:
        raise ValueError("密碼至少需要10個字元")

    salt = secrets.token_hex(16)
    password_hash = hash_password(password, salt)

    try:
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (email, password_hash, salt)
                VALUES (?, ?, ?)
                """,
                (email, password_hash, salt)
            )

            user_id = cursor.lastrowid

            conn.execute(
                """
                INSERT INTO user_data (user_id, data)
                VALUES (?, ?)
                """,
                (user_id, "{}")
            )

        return user_id

    except sqlite3.IntegrityError:
        raise ValueError("這個電子郵件已經註冊過了")


def login(email, password):
    init_db()

    email = validate_email(email)

    with get_connection() as conn:
        user = conn.execute(
            """
            SELECT id, password_hash, salt
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

    if user is None:
        raise ValueError("帳號或密碼錯誤")

    entered_hash = hash_password(password, user["salt"])

    if not secrets.compare_digest(
        entered_hash,
        user["password_hash"]
    ):
        raise ValueError("帳號或密碼錯誤")

    return user["id"]


def load(user_id):
    init_db()

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT data
            FROM user_data
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()

    if row is None:
        return {}

    return json.loads(row["data"])


def save(user_id, data):
    init_db()

    serialized = json.dumps(
        data,
        ensure_ascii=False
    )

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO user_data (user_id, data)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET data = excluded.data
            """,
            (user_id, serialized)
        )


def logout():
    # 登出狀態由 Streamlit session_state 管理
    return None


# 啟動時建立資料庫
init_db()
