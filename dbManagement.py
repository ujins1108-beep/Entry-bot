import sqlite3
from datetime import datetime, timezone
import os

DB_path = "D:/WORK/database/Entry/userData.db"

def get_connection():
    conn = sqlite3.connect(DB_path)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')
    return conn

def init_db():
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                nickname TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute('CREATE INDEX IF NOT EXISTS idx_nickname ON users(nickname)')
        conn.commit()
    finally:
        conn.close()

def old_upsert_user(user_id: str, nickname: str):
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO users(user_id, nickname, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                nickname = excluded.nickname,
                updated_at = excluded.updated_at
        """, (user_id, nickname, now))

    except:
        conn.close()

def upsert_user(user_list: list):
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()

    data_to_insert = []

    for user_id, nickname in user_list:
        data_to_insert.append((user_id, nickname, now))

    try:
        conn.executemany("""
            INSERT INTO users(user_id, nickname, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                nickname = excluded.nickname,
                updated_at = excluded.updated_at
        """, (data_to_insert))

        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def find_user_by_nickname(nickname: str):
    with get_connection() as conn:
        row = conn.execute("""
                SELECT * FROM users WHERE nickname = ? ORDER BY updated_at DESC LIMIT 1
        """, (nickname,)).fetchone()

    conn.close()

    if row != None:
        return dict(row)
    else:
        return None

def get_random_user():
    conn = get_connection()

    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM users ORDER BY RANDOM() LIMIT 1
        """)
        return cursor.fetchone()
    finally:
        conn.close()

#commit() 코드 추가하기 (중요)
