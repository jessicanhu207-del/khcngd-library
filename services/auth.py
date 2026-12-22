import re
from datetime import datetime

from config import ADMIN_EMAIL
from database import get_connection


def valid_student_email(email: str) -> bool:
  """Kiểm tra email sinh viên HUST hợp lệ (@sis.hust.edu.vn)."""
  if not email:
    return False
  normalized = email.strip().lower()
  pattern = r"^[a-z0-9._-]+@sis\.hust\.edu\.vn$"
  return bool(re.match(pattern, normalized))


def register_user(email: str, name: str = "", student_id: str = "") -> dict:
  """Đăng ký hoặc cập nhật thông tin người dùng khi đăng nhập."""
  normalized_email = email.strip().lower()
  role = "admin" if normalized_email == ADMIN_EMAIL.lower() else "student"
  now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

  with get_connection() as connection:
    existing = connection.execute(
        "SELECT * FROM Users WHERE LOWER(email) = ?",
        (normalized_email,),
    ).fetchone()

    if existing:
      return dict(existing)

    connection.execute(
        """
            INSERT INTO Users (email, name, student_id, role, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
        (normalized_email, name.strip(), student_id.strip(), role, now),
    )
    created = connection.execute(
        "SELECT * FROM Users WHERE LOWER(email) = ?",
        (normalized_email,),
    ).fetchone()
    return dict(created)
