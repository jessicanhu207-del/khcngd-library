import re
import uuid
from datetime import date, datetime

from config import FINE_PER_DAY
from database import get_connection, read_frame


def _crc16_ccitt(payload: str) -> str:
    """Tính mã kiểm tra CRC16-CCITT (chuẩn EMVCo/VietQR)."""
    crc = 0xFFFF
    for ch in payload.encode("utf-8"):
        crc ^= ch << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def vietqr_tlv(tag: str, value: str) -> str:
    """Đóng gói một trường dữ liệu theo định dạng Tag-Length-Value của VietQR."""
    val = str(value)
    return f"{tag}{len(val):02d}{val}"


def vietqr_payload(
    bank_bin: str,
    account_number: str,
    amount: int,
    add_info: str = "",
) -> str:
    """Tạo chuỗi payload chuẩn VietQR (EMVCo) để sinh mã QR chuyển khoản."""
    clean_bin = re.sub(r"\D", "", str(bank_bin))
    clean_account = str(account_number).strip()
    clean_info = re.sub(r"[^A-Za-z0-9 ]", "", str(add_info)).strip()[:25]

    merchant_account_info = (
        vietqr_tlv("00", "A000000727")
        + vietqr_tlv(
            "01",
            vietqr_tlv("00", clean_bin) + vietqr_tlv("01", clean_account),
        )
        + vietqr_tlv("02", "QRIBFTTA")
    )

    parts = [
        vietqr_tlv("00", "01"),  # Payload Format Indicator
        vietqr_tlv("01", "12"),  # Dynamic QR
        vietqr_tlv("38", merchant_account_info),
        vietqr_tlv("53", "704"),  # VND
    ]

    if int(amount) > 0:
        parts.append(vietqr_tlv("54", str(int(amount))))

    parts.append(vietqr_tlv("58", "VN"))  # Country Code

    if clean_info:
        parts.append(vietqr_tlv("62", vietqr_tlv("08", clean_info)))

    raw_payload = "".join(parts) + "6304"
    return raw_payload + _crc16_ccitt(raw_payload)


def student_fines(user_email: str):
    """Lấy danh sách các khoản phạt quá hạn của sinh viên."""
    today = date.today()
    df = read_frame(
        """
        SELECT
            l.loan_id,
            l.book_id,
            b.title,
            l.due_date,
            l.return_date,
            l.status,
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


def create_fine_payment(
    user_email: str,
    loan_id: int,
    amount: int,
    note: str = "",
) -> tuple[bool, str, str]:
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
