from datetime import date, datetime, timedelta

from config import FINE_PER_DAY
from database import get_connection, read_frame


def display_status(status: str) -> str:
    """Chuyển trạng thái mượn sách từ mã tiếng Anh sang nhãn tiếng Việt."""
    mapping = {
        "Pending": "Chờ duyệt",
        "Approved": "Đang mượn",
        "Returned": "Đã trả",
        "Rejected": "Từ chối",
        "Cancelled": "Đã hủy",
        "Overdue": "Quá hạn",
    }
    return mapping.get(status, status or "Không xác định")


def due_soon_loans(user_email: str, days: int = 3):
    """Lấy danh sách sách sắp đến hạn hoặc đã quá hạn của sinh viên."""
    today = date.today().isoformat()
    soon_limit = (date.today() + timedelta(days=days)).isoformat()

    return read_frame(
        """
        SELECT
            l.loan_id,
            l.book_id,
            b.title,
            l.due_date,
            l.status
        FROM Loans l
        JOIN Books b ON b.book_id = l.book_id
        WHERE LOWER(l.user_email) = LOWER(?)
          AND l.status IN ('Approved', 'Overdue')
          AND l.due_date IS NOT NULL
          AND l.due_date <= ?
        ORDER BY l.due_date ASC
        """,
        (user_email, soon_limit),
    )


def request_loan(user_email: str, book_id: str, loan_days: int = 14) -> tuple[bool, str]:
    """Tạo yêu cầu mượn sách mới cho sinh viên."""
    normalized_email = user_email.strip().lower()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    borrow_date = date.today().isoformat()
    due_date = (date.today() + timedelta(days=loan_days)).isoformat()

    with get_connection() as connection:
        book = connection.execute(
            "SELECT title, quantity FROM Books WHERE book_id = ?",
            (book_id,),
        ).fetchone()
        if not book:
            return False, "Không tìm thấy sách trong hệ thống."

        active_count = connection.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM Loans
            WHERE book_id = ?
              AND status IN ('Pending', 'Approved', 'Overdue')
            """,
            (book_id,),
        ).fetchone()["cnt"]

        if active_count >= book["quantity"]:
            return False, f"Sách '{book['title']}' hiện đã hết bản có thể mượn."

        existing = connection.execute(
            """
            SELECT loan_id
            FROM Loans
            WHERE LOWER(user_email) = ?
              AND book_id = ?
              AND status IN ('Pending', 'Approved', 'Overdue')
            """,
            (normalized_email, book_id),
        ).fetchone()
        if existing:
            return False, "Bạn đã có yêu cầu hoặc đang mượn cuốn sách này."

        connection.execute(
            """
            INSERT INTO Loans (user_email, book_id, request_date, borrow_date, due_date, status, fine_amount)
            VALUES (?, ?, ?, ?, ?, 'Pending', 0)
            """,
            (normalized_email, book_id, now, borrow_date, due_date),
        )

    return True, f"Đã gửi yêu cầu mượn sách '{book['title']}' thành công."


def update_loan_status(loan_id: int, new_status: str) -> tuple[bool, str]:
    """Cập nhật trạng thái phiếu mượn (Admin duyệt, từ chối, đánh dấu đã trả hoặc quá hạn)."""
    today_str = date.today().isoformat()

    with get_connection() as connection:
        loan = connection.execute(
            "SELECT * FROM Loans WHERE loan_id = ?",
            (loan_id,),
        ).fetchone()
        if not loan:
            return False, "Không tìm thấy phiếu mượn."

        fine_amount = loan["fine_amount"] or 0
        return_date = loan["return_date"]

        if new_status == "Approved":
            connection.execute(
                """
                UPDATE Loans
                SET status = 'Approved', borrow_date = ?
                WHERE loan_id = ?
                """,
                (today_str, loan_id),
            )
        elif new_status == "Returned":
            return_date = today_str
            if loan["due_date"]:
                due = date.fromisoformat(loan["due_date"][:10])
                overdue_days = max(0, (date.today() - due).days)
                fine_amount = overdue_days * FINE_PER_DAY

            connection.execute(
                """
                UPDATE Loans
                SET status = 'Returned', return_date = ?, fine_amount = ?
                WHERE loan_id = ?
                """,
                (return_date, fine_amount, loan_id),
            )
        elif new_status in ("Rejected", "Overdue", "Cancelled"):
            connection.execute(
                "UPDATE Loans SET status = ? WHERE loan_id = ?",
                (new_status, loan_id),
            )
        else:
            return False, f"Trạng thái không hợp lệ: {new_status}"

    return True, f"Đã cập nhật phiếu #{loan_id} sang '{display_status(new_status)}'."


def cancel_loan(
