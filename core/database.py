import sqlite3
import datetime
from tkinter import messagebox, simpledialog as tk, simpledialog
import os
import sys

def get_data_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = get_data_dir()

class Database:
    def __init__(self, db_path=None):
        if db_path is None:
            db_path = os.path.join(DATA_DIR, "papers.db")
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self.create_tables()


    def create_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS papers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT UNIQUE,
                authors TEXT,
                abstract TEXT,
                url TEXT,
                source TEXT,
                direction TEXT,
                push_date TEXT,
                is_favorite INTEGER DEFAULT 0,
                deleted INTEGER DEFAULT 0
            )
        ''')
        self.conn.commit()

    def get_today_pushed_by_direction(self, direction):
        today = datetime.date.today().isoformat()
        self.cursor.execute(
            "SELECT * FROM papers WHERE push_date = ? AND direction = ? AND deleted = 0",
            (today, direction)
        )
        return self.cursor.fetchall()

    def save_paper(self, title, authors, abstract, url, source, direction):
        today = datetime.date.today().isoformat()
        try:
            self.cursor.execute('''
                INSERT INTO papers (title, authors, abstract, url, source, direction, push_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (title, authors, abstract, url, source, direction, today))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def toggle_favorite(self, title):
        self.cursor.execute("UPDATE papers SET is_favorite = 1 - is_favorite WHERE title = ?", (title,))
        self.conn.commit()

    def delete_paper_by_title(self, title):
        self.cursor.execute("UPDATE papers SET deleted = 1 WHERE title = ? AND deleted = 0", (title,))
        self.conn.commit()
        return self.cursor.rowcount > 0

    def get_favorites_by_direction(self, direction):
        self.cursor.execute(
            "SELECT * FROM papers WHERE direction LIKE ? AND is_favorite = 1",
            ('%' + direction + '%',)
        )
        return self.cursor.fetchall()