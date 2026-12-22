import uuid
from datetime import date, datetime

from config import FINE_PER_DAY
from database import get_connection, read_frame


def student_fines(user_email: str):
    """Lấy danh sách các khoản phạt quá hạn của sinh viên."""
    today = date.today()
    df = read_frame(
        """
        SELECT l.loan_id, l.book_id, b.title, l.due_date, l.return_date, l.status,
               COALESCE(l.fine_amount, 0) AS fine_amount
        FROM Loans l
        JOIN Books b ON b.book_id = l.book_id
        WHERE LOWER(l.user_email) = LOWER(?)
          AND (
              COALESCE(l.fine_amount, 0) > 0
              OR (l.status IN ('Approved', 'Overdue') AND l.due_date < ?)
          )
        ORDER BY l.due_date ASC
        """,
        (user_email, today.isoformat()),
    )
    if df.empty:
        return df

    computed_fines = []
    overdue_days_list = []
    for _, row in df.iterrows():
        fine = int(row["fine_amount"] or 0)
        overdue_days = 0
        if row["due_date"]:
            due = date.fromisoformat(str(row["due_date"])[:10])
            end_date = (
                date.fromisoformat(str(row["return_date"])[:10])
                if row["status"] == "Returned" and row["return_date"]
                else today
            )
            overdue_days = max(0, (end_date - due).days)
            if fine == 0 and overdue_days > 0:
                fine = overdue_days * FINE_PER_DAY
        overdue_days_list.append(overdue_days)
        computed_fines.append(fine)

    df["overdue_days"] = overdue_days_list
    df["calculated_fine"] = computed_fines
    return df


def create_fine_payment(user_email: str, loan_id: int, amount: int, note: str = "") -> tuple[bool, str, str]:
    """Tạo phiếu ghi nhận thanh toán tiền phạt cho một phiếu mượn."""
    if int(amount) <= 0:
        return False, "Số tiền thanh toán phải lớn hơn 0.", ""

    payment_code = f"FINE-{uuid.uuid4().hex[:8].upper()}"
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection() as connection:
        loan = connection.execute(
            """
            SELECT loan_id
            FROM Loans
            WHERE loan_id = ? AND LOWER(user_email) = LOWER(?)
            """,
            (loan_id, user_email),
        ).fetchone()
        if not loan:
            return False, "Không tìm thấy phiếu mượn tương ứng.", ""

        connection.execute(
            """
            INSERT INTO Payments (payment_code, user_email, loan_id, amount, status, note, created_at)
            VALUES (?, ?, ?, ?, 'Pending', ?, ?)
            """,
            (payment_code, user_email.strip().lower(), loan_id, int(amount), note.strip(), now),
        )

    return True, f"Đã tạo mã thanh toán {payment_code}.", payment_code
