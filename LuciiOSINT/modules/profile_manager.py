import sqlite3
import json
import os
from datetime import datetime
from pathlib import Path


class ProfileManager:
    def __init__(self, db_path: str = "~/.luciiosint/data/profiles.db"):
        db_path = str(Path(db_path).expanduser())
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self._init_db()

    def _init_db(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS targets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alias TEXT UNIQUE NOT NULL,
                created_at TEXT,
                updated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS intel (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_id INTEGER,
                source TEXT,
                category TEXT,
                data TEXT,
                found_at TEXT,
                FOREIGN KEY (target_id) REFERENCES targets(id)
            );
            CREATE TABLE IF NOT EXISTS manual_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target_id INTEGER,
                note TEXT,
                added_at TEXT,
                FOREIGN KEY (target_id) REFERENCES targets(id)
            );
        """)
        self.conn.commit()

    def create_target(self, alias: str) -> int:
        now = datetime.now().isoformat()
        try:
            cur = self.conn.execute(
                "INSERT INTO targets (alias, created_at, updated_at) VALUES (?, ?, ?)",
                (alias, now, now)
            )
            self.conn.commit()
            return cur.lastrowid
        except sqlite3.IntegrityError:
            return self.get_target_id(alias)

    def get_target_id(self, alias: str):
        cur = self.conn.execute("SELECT id FROM targets WHERE alias = ?", (alias,))
        row = cur.fetchone()
        return row[0] if row else None

    def save_intel(self, target_id: int, source: str, category: str, data):
        self.conn.execute(
            "INSERT INTO intel (target_id, source, category, data, found_at) VALUES (?, ?, ?, ?, ?)",
            (target_id, source, category, json.dumps(data), datetime.now().isoformat())
        )
        self.conn.commit()

    def save_note(self, target_id: int, note: str):
        self.conn.execute(
            "INSERT INTO manual_notes (target_id, note, added_at) VALUES (?, ?, ?)",
            (target_id, note, datetime.now().isoformat())
        )
        self.conn.commit()

    def get_all_intel(self, target_id: int) -> list:
        cur = self.conn.execute(
            "SELECT source, category, data, found_at FROM intel WHERE target_id = ? ORDER BY found_at DESC",
            (target_id,)
        )
        return [
            {"source": r[0], "category": r[1], "data": json.loads(r[2]), "found_at": r[3]}
            for r in cur.fetchall()
        ]

    def get_notes(self, target_id: int) -> list:
        cur = self.conn.execute(
            "SELECT note, added_at FROM manual_notes WHERE target_id = ? ORDER BY added_at DESC",
            (target_id,)
        )
        return [{"note": r[0], "added_at": r[1]} for r in cur.fetchall()]

    def list_targets(self) -> list:
        cur = self.conn.execute("SELECT alias, created_at FROM targets ORDER BY created_at DESC")
        return [{"alias": r[0], "created_at": r[1]} for r in cur.fetchall()]
