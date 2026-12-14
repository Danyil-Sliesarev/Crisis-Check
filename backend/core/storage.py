
import sqlite3
from pathlib import Path


DATABASE_TABLES = """
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    region TEXT NOT NULL,
    status TEXT NOT NULL CHECK (
        status IN ('Potvrdené', 'Nepotvrdené', 'Vyvrátené')
    ),
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    published_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    email TEXT,
    salt BLOB NOT NULL,
    password_hash BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query TEXT NOT NULL,
    checked_at TEXT NOT NULL,
    matched_alert_id INTEGER,
    user_id INTEGER REFERENCES users(id),
    FOREIGN KEY (matched_alert_id) REFERENCES alerts(id)
);
"""


ALERT_FIELDS = [
    "title",
    "description",
    "category",
    "region",
    "status",
    "source_name",
    "source_url",
    "published_at"
]


class Storage:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row

        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(DATABASE_TABLES)
        self.add_history_owner()
        self.add_account_email()

    def add_history_owner(self):
        columns = self.conn.execute("PRAGMA table_info(checks)").fetchall()
        if any(column["name"] == "user_id" for column in columns):
            return
        with self.conn:
            self.conn.execute("BEGIN IMMEDIATE")
            columns = self.conn.execute("PRAGMA table_info(checks)").fetchall()
            if all(column["name"] != "user_id" for column in columns):
                self.conn.execute("ALTER TABLE checks ADD COLUMN user_id INTEGER REFERENCES users(id)")

    def add_account_email(self):
        columns = self.conn.execute("PRAGMA table_info(users)").fetchall()
        if all(column["name"] != "email" for column in columns):
            with self.conn:
                self.conn.execute("BEGIN IMMEDIATE")
                columns = self.conn.execute("PRAGMA table_info(users)").fetchall()
                if all(column["name"] != "email" for column in columns):
                    self.conn.execute("ALTER TABLE users ADD COLUMN email TEXT")
        self.conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique ON users(email)")

    def close(self):
        self.conn.close()

    def add_alert(self, alert):
        columns = ", ".join(ALERT_FIELDS)
        placeholders = ", ".join(["?"] * len(ALERT_FIELDS))
        values = [alert[field] for field in ALERT_FIELDS]

        sql = f"""
            INSERT INTO alerts ({columns})
            VALUES ({placeholders})
        """

        with self.conn:
            cursor = self.conn.execute(sql, values)

        return cursor.lastrowid

    def remember_alert(self, alert: dict) -> int:
        with self.conn:
            self.conn.execute("BEGIN IMMEDIATE")
            existing = self.conn.execute(
                """SELECT id FROM alerts
                   WHERE title = ? AND region = ? AND source_url = ? AND published_at = ?
                     AND source_name = ?""",
                (alert["title"], alert["region"], alert["source_url"], alert["published_at"], alert["source_name"]),
            ).fetchone()
            if existing:
                return existing["id"]
            return self.add_alert(alert)

    def log_check(self, query, alert_id, timestamp, user_id: int | None = None):
        sql = """
            INSERT INTO checks (
                query,
                checked_at,
                matched_alert_id,
                user_id
            )
            VALUES (?, ?, ?, ?)
        """

        with self.conn:
            self.conn.execute(
                sql,
                (query, timestamp, alert_id, user_id)
            )

    def history(self, user_id: int | None = None):
        sql = """
            SELECT
                checks.id, checks.query, checks.checked_at, checks.matched_alert_id,
                alerts.title AS matched_title
            FROM checks
            LEFT JOIN alerts
                ON alerts.id = checks.matched_alert_id AND alerts.source_name NOT LIKE 'DEMO%'
            WHERE checks.user_id IS ?
            ORDER BY checks.id DESC
        """

        cursor = self.conn.execute(sql, (user_id,))

        return cursor.fetchall()
