import base64
import html
from datetime import datetime

from database import get_connection, read_frame


def book_availability_frame():
    """Trả về DataFrame danh sách sách kèm số lượng bản còn có thể mượn."""
    return read_frame(
        """
        SELECT
            b.*,
            b.quantity - COALESCE((
                SELECT COUNT(*)
                FROM Loans l
                WHERE l.book_id = b.book_id
                  AND l.status IN ('Pending', 'Approved', 'Overdue')
            ), 0) AS available
        FROM Books b
        ORDER BY b.category, b.title
        """
    )

def recommendation_books(user_email: str, limit: int = 4):
    """Gợi ý sách dựa trên lịch sử mượn hoặc các sách được đánh giá cao."""
    df = read_frame(
        """
        SELECT
            b.*,
            COALESCE(AVG(r.rating), 0) AS avg_rating,
            COUNT(r.review_id) AS review_count
        FROM Books b
        LEFT JOIN BookReviews r ON r.book_id = b.book_id
        WHERE b.book_id NOT IN (
            SELECT book_id
            FROM Loans
            WHERE LOWER(user_email) = LOWER(?)
              AND status IN ('Pending', 'Approved', 'Overdue')
        )
        GROUP BY b.book_id
        ORDER BY avg_rating DESC, review_count DESC, b.title ASC
        LIMIT ?
        """,
        (user_email, limit),
    )
    return df


def save_book_review(book_id: str, reviewer_name: str, rating: int, comment: str) -> None:
    """Lưu đánh giá và nhận xét của người đọc cho một đầu sách."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO BookReviews (book_id, reviewer_name, rating, comment, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (book_id, reviewer_name.strip(), int(rating), comment.strip(), now),
        )


def book_cover_data_uri(title: str, author: str, category: str = "") -> str:
    """Tạo ảnh bìa sách dạng SVG data URI để hiển thị trực tiếp trên thẻ sách."""
    safe_title = html.escape((title or "Sách thư viện")[:36])
    safe_author = html.escape((author or "")[:28])
    safe_category = html.escape((category or "KH&CNGD")[:24])

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="240" height="320" viewBox="0 0 240 320">
        <defs>
            <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#1e3a8a"/>
                <stop offset="100%" stop-color="#3b82f6"/>
            </linearGradient>
        </defs>
        <rect width="240" height="320" rx="12" fill="url(#bg)"/>
        <rect x="16" y="16" width="208" height="288" rx="8" fill="none" stroke="rgba(255,255,255,0.35)" stroke-width="2"/>
        <text x="120" y="56" font-family="Arial, sans-serif" font-size
