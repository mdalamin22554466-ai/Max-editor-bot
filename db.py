import os
import sqlite3

DB_PATH = os.getenv("DB_PATH") or "bot.db"
db = sqlite3.connect(DB_PATH, isolation_level=None)  # autocommit
db.executescript("""
CREATE TABLE IF NOT EXISTS warnings(chat_id INT, user_id INT, count INT, PRIMARY KEY(chat_id, user_id));
CREATE TABLE IF NOT EXISTS subs(user_id INT PRIMARY KEY, expires REAL);
CREATE TABLE IF NOT EXISTS posts(id INTEGER PRIMARY KEY, send_at REAL, every_min INT, text TEXT);
CREATE TABLE IF NOT EXISTS pending(chat_id INT, user_id INT, msg_id INT, deadline REAL, PRIMARY KEY(chat_id, user_id));
CREATE TABLE IF NOT EXISTS payments(charge_id TEXT PRIMARY KEY, user_id INT, stars INT);
CREATE TABLE IF NOT EXISTS reminded(user_id INT, expires REAL, PRIMARY KEY(user_id, expires));
CREATE TABLE IF NOT EXISTS stats(name TEXT PRIMARY KEY, n INT);
CREATE TABLE IF NOT EXISTS ai_usage(user_id INT, day TEXT, n INT, PRIMARY KEY(user_id, day));
CREATE TABLE IF NOT EXISTS queue(id INTEGER PRIMARY KEY, send_at REAL, every_min INT, from_chat INT, msg_id INT, button TEXT);
CREATE TABLE IF NOT EXISTS vip(user_id INT PRIMARY KEY);
""")


def bump(name: str):
    db.execute("INSERT INTO stats VALUES(?,1) ON CONFLICT(name) DO UPDATE SET n=n+1", (name,))


def add_warning(chat_id: int, user_id: int) -> int:
    return db.execute(
        "INSERT INTO warnings VALUES(?,?,1) ON CONFLICT(chat_id,user_id) "
        "DO UPDATE SET count=count+1 RETURNING count", (chat_id, user_id)).fetchone()[0]
