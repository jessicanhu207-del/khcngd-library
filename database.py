import sqlite3
from contextlib import contextmanager
import pandas as pd

from config import ADMIN_EMAIL, DB_PATH


@contextmanager
def get_connection():
    """Tạo kết nối SQLite an toàn với context manager."""
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def read_frame(query, parameters=()):
    """Chạy câu truy vấn SELECT và trả về pandas DataFrame."""
    with get_connection() as connection:
        return pd.read_sql_query(query, connection, params=parameters)


def initialize_database():
    """Khởi tạo các bảng SQLite nếu chưa tồn tại."""
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS Users (
                email TEXT PRIMARY KEY,
                name TEXT DEFAULT '',
                student_id TEXT DEFAULT '',
                role TEXT NOT NULL DEFAULT 'student',
                created_at TEXT
            );

            CREATE TABLE IF NOT EXISTS Books (
                book_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                category TEXT NOT NULL,
                publisher TEXT DEFAULT '',
                publish_year INTEGER,
                quantity INTEGER NOT NULL DEFAULT 1,
                description TEXT DEFAULT '',
                location TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS Loans (
                loan_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_email TEXT NOT NULL,
                book_id TEXT NOT NULL,
                request_date TEXT,
                borrow_date TEXT,
                due_date TEXT,
                return_date TEXT,
                status TEXT NOT NULL DEFAULT 'Pending',
                fine_amount INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_email) REFERENCES Users(email),
                FOREIGN KEY (book_id) REFERENCES Books(book_id)
            );

            CREATE TABLE IF NOT EXISTS BookReviews (
                review_id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id TEXT NOT NULL,
                reviewer_name TEXT NOT NULL,
                rating INTEGER NOT NULL,
                comment TEXT DEFAULT '',
                created_at TEXT,
                FOREIGN KEY (book_id) REFERENCES Books(book_id)
            );

            CREATE TABLE IF NOT EXISTS Payments (
                payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                payment_code TEXT UNIQUE,
                user_email TEXT NOT NULL,
                loan_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                note TEXT DEFAULT '',
                created_at TEXT,
                FOREIGN KEY (user_email) REFERENCES Users(email),
                FOREIGN KEY (loan_id) REFERENCES Loans(loan_id)
            );

            CREATE TABLE IF NOT EXISTS NewsEvents (
                news_id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT DEFAULT 'Thông báo',
                content TEXT NOT NULL,
                image_url TEXT,
                created_at TEXT
            );

            CREATE TABLE IF NOT EXISTS AppMetadata (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            """
        )

        # Đảm bảo tài khoản Admin luôn tồn tại
        connection.execute(
            """
            INSERT OR IGNORE INTO Users (email, name, role)
            VALUES (?, 'Quản trị viên Thư viện', 'admin')
            """,
            (ADMIN_EMAIL.lower(),),
        )
