import base64
import html
import io
import json
import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import qrcode
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "library.db"
ADMIN_EMAIL = "nhu.bk2511929@sis.hust.edu.vn"
FINE_PER_DAY = 5000
CATEGORIES = [
    "Công nghệ giáo dục",
    "Quản lý giáo dục",
    "Tâm lý học",
    "Phương pháp giảng dạy",
]

BOOKS = [
    ("EDT001", "Cơ sở công nghệ giáo dục", "Nguyễn Văn Khôi", CATEGORIES[0], "Đại học Bách khoa Hà Nội", 2022, 6, "A1-01", "Tổng quan nền tảng, mô hình và xu hướng ứng dụng công nghệ trong giáo dục."),
    ("EDT002", "Thiết kế bài giảng E-learning tương tác", "Trần Thị Hương", CATEGORIES[0], "Giáo dục Việt Nam", 2021, 5, "A1-02", "Hướng dẫn xây dựng bài giảng trực tuyến có tương tác và đánh giá người học."),
    ("EDT003", "Ứng dụng trí tuệ nhân tạo trong dạy học", "Lê Minh Tuấn", CATEGORIES[0], "Đại học Quốc gia Hà Nội", 2024, 4, "A1-03", "Các ứng dụng AI hỗ trợ thiết kế nội dung, cá nhân hóa và đánh giá trong dạy học."),
    ("EDT004", "Hệ thống quản lý học tập LMS và học liệu số", "Phạm Thu Hà", CATEGORIES[0], "Thông tin và Truyền thông", 2023, 8, "A1-04", "Kiến trúc LMS, quản trị khóa học và phát triển học liệu số."),
    ("EDT005", "Thiết kế đồ họa và đa phương tiện giáo dục", "Đỗ Quốc Bảo", CATEGORIES[0], "Lao động", 2020, 5, "A1-05", "Nguyên tắc thiết kế hình ảnh, âm thanh và video phục vụ mục tiêu học tập."),
    ("EDT006", "Thực tế ảo và mô phỏng trong đào tạo kỹ thuật", "Nguyễn Hoàng Nam", CATEGORIES[0], "Khoa học và Kỹ thuật", 2022, 3, "A1-06", "Thiết kế môi trường thực tế ảo và mô phỏng cho đào tạo thực hành kỹ thuật."),
    ("EDM001", "Khoa học quản lý giáo dục đại cương", "Bùi Thị Lan", CATEGORIES[1], "Đại học Sư phạm", 2020, 7, "B1-01", "Những khái niệm, nguyên tắc và chức năng nền tảng của quản lý giáo dục."),
    ("EDM002", "Quản trị nhà trường trong kỷ nguyên số", "Phan Văn Đức", CATEGORIES[1], "Giáo dục Việt Nam", 2023, 5, "B1-02", "Quản trị nhà trường dựa trên dữ liệu, công nghệ và đổi mới sáng tạo."),
    ("EDM003", "Đảm bảo và kiểm định chất lượng giáo dục", "Vũ Thị Mai", CATEGORIES[1], "Đại học Quốc gia Hà Nội", 2021, 6, "B1-03", "Quy trình tự đánh giá, kiểm định và cải tiến chất lượng cơ sở giáo dục."),
    ("EDM004", "Chính sách và pháp luật giáo dục Việt Nam", "Nguyễn Đức Thành", CATEGORIES[1], "Chính trị Quốc gia Sự thật", 2022, 4, "B1-04", "Hệ thống chính sách và quy định pháp luật hiện hành trong lĩnh vực giáo dục."),
    ("EDM005", "Quản lý dự án và phát triển chương trình đào tạo", "Trần Ngọc Anh", CATEGORIES[1], "Đại học Bách khoa Hà Nội", 2024, 8, "B1-05", "Phương pháp quản lý dự án và thiết kế, phát triển chương trình đào tạo."),
    ("PSY001", "Tâm lý học lứa tuổi và tâm lý học sư phạm", "Nguyễn Thị Ánh", CATEGORIES[2], "Đại học Sư phạm", 2020, 7, "C1-01", "Đặc điểm phát triển tâm lý theo lứa tuổi và vận dụng trong hoạt động sư phạm."),
    ("PSY002", "Tâm lý học đại cương", "Phạm Minh Hằng", CATEGORIES[2], "Giáo dục Việt Nam", 2021, 9, "C1-02", "Các quá trình, trạng thái và thuộc tính tâm lý cơ bản của con người."),
    ("PSY003", "Tâm lý học nhận thức và quá trình học tập", "Lê Hoàng Phúc", CATEGORIES[2], "Đại học Quốc gia Hà Nội", 2023, 5, "C1-03", "Cơ chế nhận thức, ghi nhớ và các yếu tố tâm lý ảnh hưởng đến học tập."),
    ("PSY004", "Tham vấn và hỗ trợ tâm lý học đường", "Đặng Thu Trang", CATEGORIES[2], "Đại học Sư phạm", 2022, 4, "C1-04", "Kỹ năng nhận diện nhu cầu và hỗ trợ sức khỏe tâm lý trong trường học."),
    ("PSY005", "Tâm lý học quản lý và lãnh đạo giáo dục", "Hoàng Quốc Việt", CATEGORIES[2], "Lao động", 2020, 6, "C1-05", "Các khía cạnh tâm lý trong lãnh đạo, tạo động lực và quản lý tổ chức giáo dục."),
    ("PED001", "Lý luận dạy học đại học", "Nguyễn Văn Cường", CATEGORIES[3], "Đại học Sư phạm", 2021, 8, "D1-01", "Cơ sở lý luận, nguyên tắc và phương pháp tổ chức dạy học ở bậc đại học."),
    ("PED002", "Phương pháp dạy học phát huy tính tích cực", "Lê Thị Thanh", CATEGORIES[3], "Giáo dục Việt Nam", 2022, 5, "D1-02", "Các phương pháp dạy học lấy người học làm trung tâm và phát huy năng lực."),
    ("PED003", "Kiểm tra và đánh giá kết quả học tập", "Trần Văn Bình", CATEGORIES[3], "Đại học Quốc gia Hà Nội", 2023, 7, "D1-03", "Thiết kế công cụ và vận dụng các phương pháp đánh giá kết quả học tập."),
    ("PED004", "Kỹ năng thuyết trình và giao tiếp sư phạm", "Phạm Thùy Dương", CATEGORIES[3], "Lao động", 2020, 6, "D1-04", "Rèn luyện kỹ năng giao tiếp, trình bày và xử lý tình huống sư phạm."),
    ("PED005", "Phương pháp nghiên cứu khoa học giáo dục", "Đỗ Quang Huy", CATEGORIES[3], "Đại học Bách khoa Hà Nội", 2024, 4, "D1-05", "Quy trình, phương pháp và kỹ thuật thực hiện nghiên cứu khoa học giáo dục."),
    ("PED006", "Thiết kế hoạt động trải nghiệm và dạy học dự án", "Nguyễn Thu Phương", CATEGORIES[3], "Giáo dục Việt Nam", 2022, 9, "D1-06", "Thiết kế hoạt động trải nghiệm và triển khai dạy học dự án theo mục tiêu."),
]


@contextmanager
def get_connection():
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


def initialize_database():
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS Users (
                email TEXT PRIMARY KEY COLLATE NOCASE,
                display_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('Admin', 'Reader')),
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS Books (
                book_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                category TEXT NOT NULL,
                publisher TEXT NOT NULL,
                publication_year INTEGER NOT NULL,
                total_quantity INTEGER NOT NULL CHECK (total_quantity >= 0),
                current_quantity INTEGER NOT NULL CHECK (current_quantity >= 0),
                damaged_quantity INTEGER NOT NULL DEFAULT 0 CHECK (damaged_quantity >= 0),
                lost_quantity INTEGER NOT NULL DEFAULT 0 CHECK (lost_quantity >= 0),
                shelf_location TEXT NOT NULL,
                description TEXT NOT NULL,
                CHECK (current_quantity <= total_quantity)
            );
            CREATE TABLE IF NOT EXISTS Loans (
                loan_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_email TEXT NOT NULL COLLATE NOCASE,
                book_id TEXT NOT NULL,
                requested_at TEXT NOT NULL,
                status TEXT NOT NULL CHECK (
                    status IN ('Chờ duyệt', 'Đang mượn', 'Đã trả', 'Từ chối', 'Đã hủy')
                ),
                borrowed_at TEXT,
                due_date TEXT,
                returned_at TEXT,
                fine_amount INTEGER NOT NULL DEFAULT 0 CHECK (fine_amount >= 0),
                FOREIGN KEY (user_email) REFERENCES Users(email),
                FOREIGN KEY (book_id) REFERENCES Books(book_id)
            );
            CREATE TABLE IF NOT EXISTS BookContent (
                book_id TEXT PRIMARY KEY,
                chapters_json TEXT NOT NULL,
                sample_excerpt TEXT NOT NULL,
                FOREIGN KEY (book_id) REFERENCES Books(book_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS BookReviews (
                review_id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id TEXT NOT NULL,
                user_email TEXT,
                reviewer_name TEXT NOT NULL,
                rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                comment TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (book_id) REFERENCES Books(book_id) ON DELETE CASCADE,
                FOREIGN KEY (user_email) REFERENCES Users(email)
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_book_reviews_user
                ON BookReviews(book_id, user_email) WHERE user_email IS NOT NULL;
            CREATE TABLE IF NOT EXISTS Payments (
                payment_id TEXT PRIMARY KEY,
                user_email TEXT NOT NULL COLLATE NOCASE,
                purpose TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK (amount > 0),
                transfer_content TEXT NOT NULL,
                status TEXT NOT NULL CHECK (
                    status IN ('Chờ thanh toán', 'Chờ đối soát', 'Đã xác nhận', 'Từ chối')
                ),
                requested_at TEXT NOT NULL,
                confirmed_at TEXT,
                reconciled_at TEXT,
                FOREIGN KEY (user_email) REFERENCES Users(email)
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_payments_one_pending_fine
                ON Payments(user_email)
                WHERE purpose = 'Phạt quá hạn'
                    AND status IN ('Chờ thanh toán', 'Chờ đối soát');
            CREATE TABLE IF NOT EXISTS NewsEvents (
                news_id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                body TEXT NOT NULL,
                event_date TEXT,
                author_email TEXT NOT NULL,
                published INTEGER NOT NULL DEFAULT 1 CHECK (published IN (0, 1)),
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS AppMetadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_loans_email_status
                ON Loans(user_email, status);
            CREATE INDEX IF NOT EXISTS idx_loans_book_status
                ON Loans(book_id, status);
            """
        )
        loan_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(Loans)")
        }
        if "borrowed_at" not in loan_columns:
            connection.execute("ALTER TABLE Loans ADD COLUMN borrowed_at TEXT")
            connection.execute(
                """
                UPDATE Loans
                SET borrowed_at = date(due_date, '-14 days')
                WHERE borrowed_at IS NULL AND due_date IS NOT NULL
                    AND status IN ('Đang mượn', 'Đã trả')
                """
            )
        if "fine_amount" not in loan_columns:
            connection.execute(
                "ALTER TABLE Loans ADD COLUMN fine_amount INTEGER NOT NULL DEFAULT 0"
            )
            connection.execute(
                """
                UPDATE Loans
                SET fine_amount = MAX(
                    0, CAST(julianday(date(returned_at)) - julianday(due_date) AS INTEGER)
                ) * 5000
                WHERE status = 'Đã trả' AND returned_at IS NOT NULL AND due_date IS NOT NULL
                """
            )
        book_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(Books)")
        }
        for column in ("damaged_quantity", "lost_quantity"):
            if column not in book_columns:
                connection.execute(
                    f"ALTER TABLE Books ADD COLUMN {column} INTEGER NOT NULL DEFAULT 0"
                )
        seeded = connection.execute(
            "SELECT 1 FROM AppMetadata WHERE key = 'catalog_seeded'"
        ).fetchone()
        if seeded is None:
            book_count = connection.execute("SELECT COUNT(*) FROM Books").fetchone()[0]
            if book_count == 0:
                connection.executemany(
                    """
                    INSERT INTO Books (
                        book_id, title, author, category, publisher, publication_year,
                        total_quantity, current_quantity, shelf_location, description
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [(*book[:7], book[6], *book[7:]) for book in BOOKS],
                )
            connection.execute(
                "INSERT INTO AppMetadata (key, value) VALUES ('catalog_seeded', '1')"
            )
        content_blueprints = {
            row["book_id"]: (row["title"], row["category"], row["description"])
            for row in connection.execute("SELECT book_id, title, category, description FROM Books")
        }
        for book_id, (title, category, description) in content_blueprints.items():
            chapters = [
                f"Chương 1. Khái niệm và nền tảng của {title}",
                f"Chương 2. Nguyên tắc và phương pháp tiếp cận",
                f"Chương 3. Thiết kế, tổ chức và triển khai",
                f"Chương 4. Ứng dụng trong {category.lower()}",
                "Chương 5. Đánh giá, thực hành và định hướng phát triển",
            ]
            excerpt = (
                f"{title} đặt ra câu hỏi làm thế nào để chuyển hóa kiến thức thành "
                f"những trải nghiệm học tập có ý nghĩa. {description} "
                "Khi bắt đầu thiết kế một hoạt động giáo dục, người dạy cần xác định "
                "mục tiêu, đặc điểm người học và bằng chứng cho thấy việc học đã diễn ra. "
                "Từ đó, phương pháp và công cụ được lựa chọn như một phần của cùng "
                "một kế hoạch, thay vì những thành tố rời rạc.\n\n"
                "Đoạn đọc thử này được biên soạn minh họa cho hệ thống, không phải "
                "trích nguyên văn từ ấn phẩm."
            )
            connection.execute(
                """
                INSERT OR IGNORE INTO BookContent (book_id, chapters_json, sample_excerpt)
                VALUES (?, ?, ?)
                """,
                (book_id, json.dumps(chapters, ensure_ascii=False), excerpt),
            )
        reviews_seeded = connection.execute(
            "SELECT 1 FROM AppMetadata WHERE key = 'sample_reviews_seeded'"
        ).fetchone()
        if reviews_seeded is None:
            review_count = connection.execute(
                "SELECT COUNT(*) FROM BookReviews"
            ).fetchone()[0]
            sample_reviews = [
                ("EDT001", "Sinh viên KH&CNGD", 5, "Trình bày nền tảng dễ theo dõi, hữu ích khi bắt đầu tìm hiểu ngành."),
                ("EDT003", "Độc giả thử nghiệm", 4, "Các ví dụ ứng dụng gợi mở nhiều ý tưởng cho thiết kế hoạt động học."),
                ("EDM002", "Sinh viên KH&CNGD", 5, "Nội dung quản trị số gần với những vấn đề thực tế ở nhà trường."),
                ("PSY001", "Độc giả thử nghiệm", 4, "Phần liên hệ sư phạm giúp kiến thức tâm lý dễ vận dụng hơn."),
                ("PED003", "Sinh viên KH&CNGD", 5, "Có ích khi xây dựng tiêu chí và công cụ đánh giá kết quả học tập."),
            ]
            if review_count == 0:
                connection.executemany(
                    """
                    INSERT INTO BookReviews (
                        book_id, reviewer_name, rating, comment, created_at
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        (book_id, reviewer, rating, comment, "2026-12-01T10:00")
                        for book_id, reviewer, rating, comment in sample_reviews
                        if book_id in content_blueprints
                    ],
                )
            connection.execute(
                "INSERT INTO AppMetadata (key, value) VALUES ('sample_reviews_seeded', '1')"
            )
        news_seeded = connection.execute(
            "SELECT 1 FROM AppMetadata WHERE key = 'sample_news_seeded'"
        ).fetchone()
        if news_seeded is None:
            news_count = connection.execute(
                "SELECT COUNT(*) FROM NewsEvents"
            ).fetchone()[0]
            sample_news = [
                (
                    "Chào mừng bạn đến với thư viện KH&CNGD",
                    "Thông báo",
                    "Tra cứu danh mục chuyên ngành, đọc thử nội dung minh họa và gửi đánh giá sách ngay trên hệ thống.",
                    None,
                ),
                (
                    "Bổ sung sách mới về công nghệ giáo dục",
                    "Sách mới",
                    "Danh mục đã cập nhật các chủ đề học liệu số, trí tuệ nhân tạo và thiết kế trải nghiệm học tập.",
                    None,
                ),
                (
                    "Góc chia sẻ phương pháp học tập và nghiên cứu",
                    "Sự kiện",
                    "Theo dõi bảng tin để cập nhật các buổi sinh hoạt học thuật và hoạt động đọc sách của khoa.",
                    "2027-01-15",
                ),
            ]
            if news_count == 0:
                connection.executemany(
                    """
                    INSERT INTO NewsEvents (
                        title, category, body, event_date, author_email, published, created_at
                    ) VALUES (?, ?, ?, ?, ?, 1, ?)
                    """,
                    [
                        (*item, ADMIN_EMAIL, "2026-12-01T09:00")
                        for item in sample_news
                    ],
                )
            connection.execute(
                "INSERT INTO AppMetadata (key, value) VALUES ('sample_news_seeded', '1')"
            )


def read_frame(query, parameters=()):
    with get_connection() as connection:
        return pd.read_sql_query(query, connection, params=parameters)


def register_user(email):
    local_part = email.split("@", 1)[0]
    role = "Admin" if email.casefold() == ADMIN_EMAIL else "Reader"
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO Users (email, display_name, role, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET
                display_name = excluded.display_name,
                role = excluded.role
            """,
            (email, local_part, role, datetime.now().isoformat(timespec="seconds")),
        )
    return role


def configured_admin_oidc():
    try:
        auth_settings = st.secrets.get("auth", {})
    except StreamlitSecretNotFoundError:
        return False
    if not hasattr(auth_settings, "get"):
        return False
    required_settings = (
        "redirect_uri",
        "cookie_secret",
        "client_id",
        "client_secret",
        "server_metadata_url",
    )
    return all(str(auth_settings.get(key, "")).strip() for key in required_settings)


def is_verified_admin_identity(email, email_verified):
    return (
        email_verified is True
        and str(email or "").strip().casefold() == ADMIN_EMAIL
    )


def is_oidc_user_logged_in():
    return configured_admin_oidc() and bool(
        getattr(st.user, "is_logged_in", False)
    )


def is_verified_admin_logged_in():
    if not is_oidc_user_logged_in():
        return False
    return is_verified_admin_identity(
        st.user.get("email", ""),
        st.user.get("email_verified"),
    )


def valid_student_email(value):
    email = value.strip()
    pattern = r"^[A-Za-z0-9][A-Za-z0-9._+-]*@sis\.hust\.edu\.vn$"
    if not re.fullmatch(pattern, email, flags=re.IGNORECASE):
        return None
    local_part = email.split("@", 1)[0]
    if ".." in local_part or local_part.endswith("."):
        return None
    return email.casefold()


def display_status(status, due_date):
    if status == "Đang mượn" and due_date and due_date < date.today().isoformat():
        return "Quá hạn"
    return status


def due_soon_loans(email):
    loans = read_frame(
        """
        SELECT b.title, l.borrowed_at, l.due_date
        FROM Loans l JOIN Books b ON b.book_id = l.book_id
        WHERE l.user_email = ? AND l.status = 'Đang mượn'
            AND l.due_date IS NOT NULL
        ORDER BY l.due_date
        """,
        (email,),
    )
    reminders = []
    today = date.today()
    for loan in loans.itertuples():
        due_date = date.fromisoformat(loan.due_date)
        days_left = (due_date - today).days
        if days_left <= 3:
            reminders.append(
                {
                    "title": loan.title,
                    "borrowed_at": loan.borrowed_at,
                    "due_date": due_date,
                    "days_left": days_left,
                    "days_late": max(0, -days_left),
                }
            )
    return reminders


def show_due_reminders(email):
    reminders = due_soon_loans(email)
    if not reminders:
        return
    st.markdown("### Nhắc hạn trả sách")
    for reminder in reminders:
        due_date = reminder["due_date"].strftime("%d/%m/%Y")
        if reminder["days_left"] < 0:
            fine = reminder["days_late"] * FINE_PER_DAY
            message = (
                f"**{reminder['title']}** đã quá hạn {reminder['days_late']} ngày "
                f"(hạn {due_date}). Phạt tạm tính: **{fine:,} VNĐ**."
            )
            st.error(message)
        elif reminder["days_left"] == 0:
            message = f"**{reminder['title']}** đến hạn trả hôm nay ({due_date})."
            st.warning(message)
        else:
            message = (
                f"**{reminder['title']}** còn {reminder['days_left']} ngày đến hạn "
                f"trả ({due_date})."
            )
            st.warning(message)


def status_cell_style(status):
    styles = {
        "Chờ duyệt": "background-color: #FFE2E5; color: #881337; font-weight: 700;",
        "Đang mượn": "background-color: #FDA4AF; color: #4C0519; font-weight: 700;",
        "Quá hạn": "background-color: #BE123C; color: #FFFFFF; font-weight: 700;",
        "Đã trả": "background-color: #FFF4F6; color: #881337; font-weight: 700;",
        "Từ chối": "background-color: #FB7185; color: #4C0519; font-weight: 700;",
        "Đã hủy": "background-color: #FFE2E5; color: #4C0519; font-weight: 700;",
    }
    return styles.get(status, "")


def recommendation_books(email, category=None, exclude_book_id=None, limit=3):
    if category is None:
        preferred = read_frame(
            """
            SELECT b.category, COUNT(*) AS loan_count
            FROM Loans l JOIN Books b ON b.book_id = l.book_id
            WHERE l.user_email = ?
            GROUP BY b.category ORDER BY loan_count DESC, b.category LIMIT 1
            """,
            (email,),
        )
        category = preferred.iloc[0]["category"] if not preferred.empty else None
    query = """
        SELECT b.book_id, b.title, b.author, b.category,
               COALESCE(AVG(r.rating), 0) AS average_rating
        FROM Books b
        LEFT JOIN BookReviews r ON r.book_id = b.book_id
    """
    parameters = []
    where = []
    if category:
        where.append("b.category = ?")
        parameters.append(category)
    if exclude_book_id:
        where.append("b.book_id != ?")
        parameters.append(exclude_book_id)
    if where:
        query += " WHERE " + " AND ".join(where)
    query += " GROUP BY b.book_id ORDER BY average_rating DESC, b.title LIMIT ?"
    parameters.append(limit)
    return read_frame(query, tuple(parameters))


def book_cover_data_uri(title, category):
    title_lines = [title[index : index + 24] for index in range(0, len(title), 24)][:3]
    title_markup = "".join(
        f'<text x="24" y="{118 + index * 30}" font-size="21" font-weight="700">'
        f"{html.escape(line)}</text>"
        for index, line in enumerate(title_lines)
    )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="420" viewBox="0 0 300 420">'
        '<rect width="300" height="420" rx="18" fill="#FFF4F6"/>'
        '<rect x="14" y="14" width="272" height="392" rx="14" fill="#FFE2E5" stroke="#FB7185" stroke-width="3"/>'
        '<path d="M25 42h250" stroke="#E11D48" stroke-width="5"/>'
        '<text x="24" y="82" font-size="15" font-weight="600" fill="#881337">'
        f"{html.escape(category)}</text>"
        f'<g fill="#4C0519" font-family="sans-serif">{title_markup}</g>'
        '<text x="24" y="370" font-size="14" fill="#881337">THƯ VIỆN KH&amp;CNGD</text>'
        "</svg>"
    )
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def save_book_review(email, book_id, rating, comment):
    clean_comment = comment.strip()
    if not clean_comment:
        return False, "Vui lòng nhập nhận xét trước khi gửi."
    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        existing = connection.execute(
            "SELECT review_id FROM BookReviews WHERE book_id = ? AND user_email = ?",
            (book_id, email),
        ).fetchone()
        if existing:
            connection.execute(
                """
                UPDATE BookReviews SET rating = ?, comment = ?, created_at = ?
                WHERE review_id = ?
                """,
                (
                    int(rating),
                    clean_comment,
                    datetime.now().isoformat(timespec="minutes"),
                    existing["review_id"],
                ),
            )
        else:
            connection.execute(
                """
                INSERT INTO BookReviews (
                    book_id, user_email, reviewer_name, rating, comment, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    book_id,
                    email,
                    email.split("@", 1)[0],
                    int(rating),
                    clean_comment,
                    datetime.now().isoformat(timespec="minutes"),
                ),
            )
    return True, "Đã lưu đánh giá của bạn."


@st.dialog("Xem chi tiết & Đọc thử", width="large")
def show_book_detail(email, book_id):
    book = read_frame("SELECT * FROM Books WHERE book_id = ?", (book_id,))
    if book.empty:
        st.error("Không tìm thấy đầu sách.")
        return
    book = book.iloc[0]
    content = read_frame(
        "SELECT chapters_json, sample_excerpt FROM BookContent WHERE book_id = ?",
        (book_id,),
    )
    left, right = st.columns([1, 2])
    with left:
        cover = book_cover_data_uri(book["title"], book["category"])
        st.markdown(
            f'<img src="{cover}" alt="Bìa minh họa {html.escape(book["title"])}" '
            'style="width:100%;max-width:280px;border-radius:16px;border:1px solid #FB7185">',
            unsafe_allow_html=True,
        )
    with right:
        st.subheader(book["title"])
        st.write(f"**Tác giả:** {book['author']}")
        st.write(f"**Chuyên ngành:** {book['category']}")
        st.write(f"**Nhà xuất bản:** {book['publisher']} · {int(book['publication_year'])}")
        st.write(f"**Vị trí kệ:** {book['shelf_location']}")
        st.write(f"**Thông tin tóm tắt:** {book['description']}")
    st.subheader("Mục lục các chương chính")
    if not content.empty:
        for chapter in json.loads(content.iloc[0]["chapters_json"]):
            st.markdown(f"- {chapter}")
    st.subheader("Đọc thử vài trang đầu")
    st.info("Đoạn đọc thử được biên soạn minh họa cho hệ thống, không phải trích nguyên văn sách.")
    if not content.empty:
        st.markdown(
            f"<div style='background:#FFF4F6;border:1px solid #FDA4AF;border-radius:12px;"
            f"padding:22px;font-size:16px;line-height:1.65;color:#4C0519;white-space:pre-wrap'>"
            f"{html.escape(content.iloc[0]['sample_excerpt'])}</div>",
            unsafe_allow_html=True,
        )
    st.subheader("Đánh giá từ người đọc")
    reviews = read_frame(
        """
        SELECT reviewer_name, rating, comment, created_at
        FROM BookReviews WHERE book_id = ? ORDER BY created_at DESC, review_id DESC
        """,
        (book_id,),
    )
    average = float(reviews["rating"].mean()) if not reviews.empty else 0
    st.metric("Điểm trung bình", f"{average:.1f} / 5", f"{len(reviews)} đánh giá")
    for review in reviews.itertuples():
        st.markdown(f"**{'★' * int(review.rating)}{'☆' * (5 - int(review.rating))}** · {review.reviewer_name}")
        st.write(review.comment)
        st.caption(review.created_at)
    with st.form(f"review_{book_id}"):
        rating = st.select_slider("Đánh giá sao", options=[1, 2, 3, 4, 5], value=5)
        comment = st.text_area("Nhận xét của bạn", max_chars=1000)
        submitted = st.form_submit_button("Gửi đánh giá", width="stretch")
    if submitted:
        success, message = save_book_review(email, book_id, rating, comment)
        (st.success if success else st.error)(message)
        if success:
            st.rerun()
    suggestions = recommendation_books(email, category=book["category"], exclude_book_id=book_id)
    if not suggestions.empty:
        st.subheader("Có thể bạn cũng thích")
        st.write(" · ".join(suggestions["title"].tolist()))


def student_fines(email):
    loans = read_frame(
        """
        SELECT loan_id, book_id, status, due_date, returned_at, fine_amount
        FROM Loans
        WHERE user_email = ? AND (
            status = 'Đang mượn' OR (status = 'Đã trả' AND fine_amount > 0)
        )
        """,
        (email,),
    )
    balances = []
    today = date.today()
    for loan in loans.itertuples():
        amount = int(loan.fine_amount or 0)
        overdue_days = 0
        if loan.status == "Đang mượn" and loan.due_date:
            overdue_days = max(0, (today - date.fromisoformat(loan.due_date)).days)
            amount += overdue_days * FINE_PER_DAY
        if amount:
            balances.append(
                {
                    "loan_id": loan.loan_id,
                    "book_id": loan.book_id,
                    "overdue_days": overdue_days,
                    "amount": amount,
                }
            )
    accrued = sum(row["amount"] for row in balances)
    paid = read_frame(
        """
        SELECT COALESCE(SUM(amount), 0) AS total FROM Payments
        WHERE user_email = ? AND purpose = 'Phạt quá hạn' AND status = 'Đã xác nhận'
        """,
        (email,),
    ).iloc[0]["total"]
    return balances, max(0, accrued - int(paid))


def vietqr_tlv(tag, value):
    value = str(value)
    if len(value) > 99:
        raise ValueError(f"Giá trị QR cho trường {tag} dài quá giới hạn.")
    return f"{tag}{len(value):02d}{value}"


def vietqr_payload(bank_bin, account, account_name, amount, transfer_content):
    bank_bin = str(bank_bin).strip()
    account = str(account).strip()
    if not re.fullmatch(r"\d{6}", bank_bin) or not re.fullmatch(r"\d{6,20}", account):
        raise ValueError("Mã BIN ngân hàng hoặc số tài khoản nhận chưa hợp lệ.")
    merchant_account = (
        vietqr_tlv("00", "A000000727")
        + vietqr_tlv("01", bank_bin)
        + vietqr_tlv("02", account)
    )
    additional_data = vietqr_tlv("08", transfer_content)
    payload = (
        vietqr_tlv("00", "01")
        + vietqr_tlv("01", "12")
        + vietqr_tlv("38", merchant_account)
        + vietqr_tlv("53", "704")
        + vietqr_tlv("54", int(amount))
        + vietqr_tlv("58", "VN")
        + vietqr_tlv("59", str(account_name).strip()[:25])
        + vietqr_tlv("62", additional_data)
        + "6304"
    )
    crc = 0xFFFF
    for byte in payload.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return payload + f"{crc:04X}"


def bank_qr_settings():
    environment_settings = {
        "bin": os.environ.get("BANK_BIN", "").strip(),
        "account": os.environ.get("BANK_ACCOUNT", "").strip(),
        "account_name": os.environ.get("BANK_ACCOUNT_NAME", "").strip(),
    }
    if all(environment_settings.values()):
        return environment_settings
    try:
        return {
            "bin": str(st.secrets.get("BANK_BIN", environment_settings["bin"])).strip(),
            "account": str(st.secrets.get("BANK_ACCOUNT", environment_settings["account"])).strip(),
            "account_name": str(
                st.secrets.get("BANK_ACCOUNT_NAME", environment_settings["account_name"])
            ).strip(),
        }
    except StreamlitSecretNotFoundError:
        return environment_settings


def create_fine_payment(email, amount):
    if int(amount) <= 0:
        raise ValueError("Số tiền thanh toán phải lớn hơn 0.")
    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        existing = connection.execute(
            """
            SELECT payment_id FROM Payments
            WHERE user_email = ? AND purpose = 'Phạt quá hạn'
                AND status IN ('Chờ thanh toán', 'Chờ đối soát')
            ORDER BY requested_at DESC LIMIT 1
            """,
            (email,),
        ).fetchone()
        if existing:
            return str(existing["payment_id"])
        payment_id = uuid.uuid4().hex[:12].upper()
        connection.execute(
            """
            INSERT INTO Payments (
                payment_id, user_email, purpose, amount, transfer_content,
                status, requested_at
            ) VALUES (?, ?, 'Phạt quá hạn', ?, ?, 'Chờ thanh toán', ?)
            """,
            (
                payment_id,
                email,
                int(amount),
                email,
                datetime.now().isoformat(timespec="minutes"),
            ),
        )
    return payment_id


def render_fine_payment(email):
    balances, outstanding = student_fines(email)
    if outstanding <= 0:
        return
    st.subheader("Đóng phạt quá hạn")
    st.warning(f"Phí phạt tạm tính còn phải thanh toán: **{outstanding:,} VNĐ** (5.000 VNĐ/ngày/cuốn).")
    pending = read_frame(
        """
        SELECT payment_id, amount, transfer_content, status
        FROM Payments WHERE user_email = ? AND purpose = 'Phạt quá hạn'
            AND status IN ('Chờ thanh toán', 'Chờ đối soát')
        ORDER BY requested_at DESC LIMIT 1
        """,
        (email,),
    )
    if pending.empty:
        if st.button("Tạo mã QR thanh toán", key="create_fine_qr"):
            payment_id = create_fine_payment(email, outstanding)
            st.session_state.fine_payment_id = payment_id
            st.rerun()
        return
    payment = pending.iloc[0]
    st.write(f"Mã thanh toán: {payment['payment_id']} · {int(payment['amount']):,} VNĐ")
    if payment["status"] == "Chờ đối soát":
        st.info("Đã ghi nhận xác nhận chuyển khoản. Vui lòng chờ thủ thư đối soát.")
        return
    bank = bank_qr_settings()
    if not all(bank.values()):
        st.error(
            "Chưa cấu hình tài khoản nhận tiền. Thủ thư cần khai báo BANK_BIN, "
            "BANK_ACCOUNT và BANK_ACCOUNT_NAME trong Streamlit Secrets."
        )
        return
    try:
        payload = vietqr_payload(
            bank["bin"],
            bank["account"],
            bank["account_name"],
            int(payment["amount"]),
            payment["transfer_content"],
        )
    except ValueError as error:
        st.error(str(error))
        return
    qr_image = qrcode.make(payload)
    image_buffer = io.BytesIO()
    qr_image.save(image_buffer, format="PNG")
    st.image(image_buffer.getvalue(), caption="Quét mã bằng ứng dụng ngân hàng")
    st.caption(f"Nội dung chuyển khoản: {payment['transfer_content']}")
    if st.button("Xác nhận đã chuyển khoản", key=f"confirm_payment_{payment['payment_id']}"):
        with get_connection() as connection:
            connection.execute(
                """
                UPDATE Payments SET status = 'Chờ đối soát', confirmed_at = ?
                WHERE payment_id = ? AND user_email = ? AND status = 'Chờ thanh toán'
                """,
                (
                    datetime.now().isoformat(timespec="minutes"),
                    payment["payment_id"],
                    email,
                ),
            )
        st.success("Đã gửi yêu cầu đối soát cho thủ thư.")
        st.rerun()
    payment_history = read_frame(
        """
        SELECT payment_id, amount, status, requested_at, reconciled_at
        FROM Payments WHERE user_email = ? AND purpose = 'Phạt quá hạn'
        ORDER BY requested_at DESC LIMIT 10
        """,
        (email,),
    )
    if not payment_history.empty:
        st.caption("Lịch sử thanh toán phí phạt")
        st.dataframe(payment_history, hide_index=True, width="stretch")


def request_loan(email, book_id):
    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        active = connection.execute(
            """
            SELECT book_id, COUNT(*) AS count
            FROM Loans
            WHERE user_email = ? AND status IN ('Chờ duyệt', 'Đang mượn')
            GROUP BY book_id
            """,
            (email,),
        ).fetchall()
        active_count = sum(row["count"] for row in active)
        if active_count >= 3:
            return False, "Bạn đã đạt giới hạn 3 cuốn đang mượn hoặc chờ duyệt."
        if any(row["book_id"] == book_id for row in active):
            return False, "Bạn đã có yêu cầu hoặc đang mượn đầu sách này."
        book = connection.execute(
            "SELECT current_quantity FROM Books WHERE book_id = ?", (book_id,)
        ).fetchone()
        if book is None:
            return False, "Không tìm thấy đầu sách này."
        pending_count = connection.execute(
            "SELECT COUNT(*) FROM Loans WHERE book_id = ? AND status = 'Chờ duyệt'",
            (book_id,),
        ).fetchone()[0]
        if book["current_quantity"] - pending_count <= 0:
            return False, "Sách hiện đã được đăng ký hết. Vui lòng chọn đầu sách khác."
        connection.execute(
            """
            INSERT INTO Loans (user_email, book_id, requested_at, status)
            VALUES (?, ?, ?, 'Chờ duyệt')
            """,
            (email, book_id, datetime.now().isoformat(timespec="minutes")),
        )
    return True, "Yêu cầu mượn đã được gửi đến thủ thư."


def update_loan_status(loan_id, status):
    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        loan = connection.execute(
            "SELECT book_id, status, due_date, fine_amount FROM Loans WHERE loan_id = ?",
            (loan_id,),
        ).fetchone()
        if loan is None:
            return False, "Không tìm thấy phiếu mượn."
        if status == "Đang mượn":
            if loan["status"] != "Chờ duyệt":
                return False, "Phiếu này không còn ở trạng thái chờ duyệt."
            book = connection.execute(
                "SELECT current_quantity FROM Books WHERE book_id = ?",
                (loan["book_id"],),
            ).fetchone()
            if book is None or book["current_quantity"] < 1:
                return False, "Kho không còn sách để duyệt phiếu này."
            borrowed_at = date.today()
            due_date = (borrowed_at + timedelta(days=14)).isoformat()
            connection.execute(
                "UPDATE Books SET current_quantity = current_quantity - 1 WHERE book_id = ?",
                (loan["book_id"],),
            )
            connection.execute(
                "UPDATE Loans SET status = ?, borrowed_at = ?, due_date = ? WHERE loan_id = ?",
                (status, borrowed_at.isoformat(), due_date, loan_id),
            )
        elif status == "Đã trả":
            if loan["status"] != "Đang mượn":
                return False, "Chỉ có thể xác nhận trả với phiếu đang mượn."
            overdue_days = 0
            if loan["due_date"]:
                overdue_days = max(
                    0, (date.today() - date.fromisoformat(loan["due_date"])).days
                )
            fine_amount = int(loan["fine_amount"] or 0) + overdue_days * FINE_PER_DAY
            connection.execute(
                """
                UPDATE Books
                SET current_quantity = MIN(
                    total_quantity - damaged_quantity - lost_quantity,
                    current_quantity + 1
                )
                WHERE book_id = ?
                """,
                (loan["book_id"],),
            )
            connection.execute(
                """
                UPDATE Loans SET status = ?, returned_at = ?, fine_amount = ?
                WHERE loan_id = ?
                """,
                (
                    status,
                    datetime.now().isoformat(timespec="minutes"),
                    fine_amount,
                    loan_id,
                ),
            )
        else:
            if loan["status"] != "Chờ duyệt":
                return False, "Chỉ có thể từ chối phiếu đang chờ duyệt."
            connection.execute(
                "UPDATE Loans SET status = ? WHERE loan_id = ?", (status, loan_id)
            )
    return True, "Đã cập nhật phiếu mượn."


def cancel_loan(loan_id, email):
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE Loans SET status = 'Đã hủy'
            WHERE loan_id = ? AND user_email = ? AND status = 'Chờ duyệt'
            """,
            (loan_id, email),
        )
    return cursor.rowcount == 1


def apply_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Quicksand:wght@400;500;600;700&display=swap');
        :root { color-scheme: light; }
        html { font-size: 16px; }
        html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"],
        [data-testid="stSidebar"], p, label, h1, h2, h3, h4, li, input, textarea,
        button, [data-testid="stMarkdownContainer"], [data-testid="stText"],
        [data-testid="stCaptionContainer"], [data-testid="stMetricValue"],
        [data-testid="stMetricLabel"], span:not([data-testid="stIconMaterial"]):not(.material-symbols-rounded):not(.material-icons) {
            font-family: 'Quicksand', sans-serif !important;
            font-size: 16px !important;
        }
        .stApp, [data-testid="stAppViewContainer"] { background: #FFF4F6; color: #4C0519; }
        [data-testid="stHeader"] { background: #FFF4F6; }
        section[data-testid="stSidebar"] {
            background: #FFE2E5;
            border-right: 1px solid #FDA4AF;
        }
        h1, h2, h3, h4 { color: #881337 !important; font-weight: 700 !important; }
        h1 { font-size: 32px !important; }
        h2 { font-size: 24px !important; }
        h3 { font-size: 20px !important; }
        h4 { font-size: 18px !important; }
        [data-testid="stCaptionContainer"] { font-size: 14px !important; }
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
            font-size: 16px !important;
            font-weight: 600;
        }
        p, label, li, [data-testid="stMarkdownContainer"] { color: #4C0519; }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: #FFFFFF;
            border: 1.5px solid #FB7185 !important;
            border-radius: 16px !important;
            box-shadow: 0 5px 16px rgba(190, 18, 60, 0.08);
        }
        .stButton > button, [data-testid="stFormSubmitButton"] > button {
            color: #FFFFFF !important;
            background: #E11D48 !important;
            border: 1px solid #E11D48 !important;
            border-radius: 10px !important;
            font-weight: 700 !important;
            font-size: 16px !important;
        }
        .stButton > button *, [data-testid="stFormSubmitButton"] > button * {
            color: #FFFFFF !important;
            font-weight: 700 !important;
            font-size: 16px !important;
        }
        .stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
            background: #BE123C !important;
            border-color: #BE123C !important;
        }
        input, textarea, [data-baseweb="input"] > div, [data-baseweb="select"] > div {
            background: #FFFFFF !important;
            color: #4C0519 !important;
            border-color: #FB7185 !important;
            border-radius: 9px !important;
        }
        input::placeholder, textarea::placeholder { color: #881337 !important; opacity: 0.85; }
        [data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1.5px solid #FB7185;
            border-radius: 16px;
            padding: 14px;
            box-shadow: 0 5px 16px rgba(190, 18, 60, 0.08);
        }
        [data-testid="stMetricValue"] { color: #881337; }
        [data-testid="stExpander"] { border-color: #FDA4AF; border-radius: 10px; }
        [data-testid="stDataFrame"] { border: 1px solid #FDA4AF; border-radius: 10px; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def login_screen():
    st.markdown("<br>", unsafe_allow_html=True)
    _, center, _ = st.columns([1, 1.2, 1])
    with center:
        st.markdown(
            "<div style='text-align:center;font-size:3rem'>📚</div>",
            unsafe_allow_html=True,
        )
        st.title("Thư viện KH&CNGD")
        st.caption("Hệ thống quản lý mượn trả sách · Đại học Bách khoa Hà Nội")
        with st.container(border=True):
            st.subheader("Đăng nhập")
            st.write("Sử dụng email sinh viên Bách khoa để tiếp tục.")
            with st.form("login_form"):
                email_input = st.text_input(
                    "Email sinh viên", placeholder="ten.sinhvien@sis.hust.edu.vn"
                )
                submitted = st.form_submit_button("Đăng nhập", width="stretch")
            if submitted:
                email = valid_student_email(email_input)
                if email is None:
                    st.error(
                        "Vui lòng sử dụng email sinh viên Bách khoa có đuôi @sis.hust.edu.vn để đăng nhập"
                    )
                elif email == ADMIN_EMAIL:
                    st.session_state.pending_admin_email = email
                    st.rerun()
                else:
                    st.session_state.email = email
                    st.session_state.role = register_user(email)
                    st.rerun()
            if st.session_state.get("pending_admin_email") == ADMIN_EMAIL:
                st.divider()
                st.subheader("Xác thực thủ thư")
                if not configured_admin_oidc():
                    st.error(
                        "Chưa cấu hình đăng nhập Google OpenID Connect. "
                        "Hãy thiết lập mục [auth] trong Streamlit secrets "
                        "theo hướng dẫn trong README."
                    )
                else:
                    st.write(
                        "Đăng nhập bằng tài khoản Google HUST đã xác minh "
                        f"địa chỉ {ADMIN_EMAIL}."
                    )
                    st.button(
                        "Đăng nhập thủ thư bằng Google",
                        on_click=st.login,
                        key="admin_oidc_login",
                        width="stretch",
                    )
                if st.button("Quay lại đăng nhập", key="cancel_admin_login"):
                    st.session_state.pop("pending_admin_email", None)
                    st.rerun()


def book_availability_frame():
    return read_frame(
        """
        SELECT b.*, MAX(0, b.current_quantity - COALESCE(p.pending_count, 0))
            AS available_to_request
        FROM Books b
        LEFT JOIN (
            SELECT book_id, COUNT(*) AS pending_count
            FROM Loans WHERE status = 'Chờ duyệt' GROUP BY book_id
        ) p ON p.book_id = b.book_id
        ORDER BY b.category, b.title
        """
    )


def render_book_cards(email, books):
    for start in range(0, len(books), 3):
        columns = st.columns(3)
        for column, (_, book) in zip(columns, books.iloc[start : start + 3].iterrows()):
            with column:
                with st.container(border=True):
                    st.markdown(
                        "<div style='height:9px;border-radius:8px;background:#FDA4AF;margin-bottom:12px'></div>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"### {book['title']}")
                    st.caption(f"Mã sách: {book['book_id']}")
                    st.write(f"**Tác giả:** {book['author']}")
                    st.markdown(f"#### {book['category']}")
                    st.write(
                        f"**Còn có thể đăng ký:** {int(book['available_to_request'])} / {int(book['total_quantity'])}"
                    )
                    if st.button(
                        "Xem chi tiết & Đọc thử",
                        key=f"detail_{book['book_id']}",
                        width="stretch",
                    ):
                        show_book_detail(email, book["book_id"])
                    with st.expander("Mô tả và vị trí kệ"):
                        st.write(book["description"])
                        st.write(f"**Nhà xuất bản:** {book['publisher']}")
                        st.write(f"**Năm xuất bản:** {int(book['publication_year'])}")
                        st.write(f"**Vị trí kệ:** {book['shelf_location']}")
                    if st.button(
                        "Đăng ký mượn",
                        key=f"request_{book['book_id']}",
                        width="stretch",
                        disabled=int(book["available_to_request"]) <= 0,
                    ):
                        success, message = request_loan(email, book["book_id"])
                        if success:
                            st.success(message)
                        else:
                            st.error(message)
                        st.rerun()


def student_library(email, selected_category):
    st.title("Thư viện")
    st.write("Tra cứu và đăng ký mượn tài liệu chuyên ngành.")
    st.caption("Thời hạn mượn tối đa: 14 ngày kể từ ngày nhận sách.")
    books = book_availability_frame()
    col_search, col_stock = st.columns([2, 1])
    with col_search:
        search = st.text_input(
            "Tìm kiếm", placeholder="Tên sách, tác giả hoặc mã sách..."
        ).strip().casefold()
    with col_stock:
        stock_filter = st.selectbox("Tình trạng kho", ["Tất cả", "Còn sách", "Hết sách"])

    filtered = books.copy()
    if selected_category != "Tất cả đầu sách":
        filtered = filtered[filtered["category"] == selected_category]
    if search:
        searchable = (
            filtered["title"].fillna("")
            + " "
            + filtered["author"].fillna("")
            + " "
            + filtered["book_id"].fillna("")
        ).str.casefold()
        filtered = filtered[searchable.str.contains(search, regex=False)]
    if stock_filter == "Còn sách":
        filtered = filtered[filtered["available_to_request"] > 0]
    elif stock_filter == "Hết sách":
        filtered = filtered[filtered["available_to_request"] <= 0]

    st.caption(f"Hiển thị {len(filtered)} đầu sách")
    if filtered.empty:
        st.info("Không tìm thấy đầu sách phù hợp.")
        return
    if selected_category == "Tất cả đầu sách":
        for category in CATEGORIES:
            category_books = filtered[filtered["category"] == category]
            if category_books.empty:
                continue
            st.markdown(
                f"## Chuyên ngành: {category} ({len(category_books)} cuốn)"
            )
            render_book_cards(email, category_books)
    else:
        render_book_cards(email, filtered)
    suggestions = recommendation_books(email)
    if not suggestions.empty:
        st.markdown("## Có thể bạn cũng thích")
        st.caption("Gợi ý dựa trên chuyên ngành bạn thường mượn và đánh giá từ độc giả.")
        st.write(
            " · ".join(
                f"{row.title} ({row.category})"
                for row in suggestions.itertuples()
            )
        )


def student_history(email):
    st.title("Lịch sử mượn")
    st.caption("Đang mượn hoặc chờ duyệt")
    history = read_frame(
        """
        SELECT l.loan_id, b.book_id, b.title, b.author, l.requested_at,
               l.status, l.borrowed_at, l.due_date, l.returned_at, l.fine_amount
        FROM Loans l JOIN Books b ON b.book_id = l.book_id
        WHERE l.user_email = ?
        ORDER BY l.loan_id DESC
        """,
        (email,),
    )
    if history.empty:
        st.info("Bạn chưa có phiếu mượn nào.")
        render_fine_payment(email)
        return
    active = history[history["status"].isin(["Chờ duyệt", "Đang mượn"])].copy()
    completed = history[history["status"] == "Đã trả"].copy()
    closed = history[history["status"].isin(["Từ chối", "Đã hủy"])].copy()

    def render_history_table(records):
        if records.empty:
            st.caption("Chưa có phiếu nào trong mục này.")
            return
        display = records.copy()
        display["Trạng thái"] = [
            display_status(row.status, row.due_date)
            for row in records.itertuples()
        ]
        fines = []
        for row in records.itertuples():
            amount = int(row.fine_amount or 0)
            if row.status == "Đang mượn" and row.due_date:
                late_days = max(
                    0, (date.today() - date.fromisoformat(row.due_date)).days
                )
                amount += late_days * FINE_PER_DAY
            fines.append(f"{amount:,} VNĐ" if amount else "—")
        display["Phạt tạm tính"] = fines
        display = display.rename(
            columns={
                "book_id": "Mã sách",
                "title": "Tên sách",
                "author": "Tác giả",
                "requested_at": "Ngày đăng ký",
                "borrowed_at": "Ngày lấy sách",
                "due_date": "Hạn trả",
                "returned_at": "Ngày trả",
            }
        )
        history_table = display[
            [
                "Mã sách",
                "Tên sách",
                "Tác giả",
                "Ngày đăng ký",
                "Ngày lấy sách",
                "Hạn trả",
                "Ngày trả",
                "Trạng thái",
                "Phạt tạm tính",
            ]
        ].style.map(status_cell_style, subset=["Trạng thái"])
        st.dataframe(history_table, hide_index=True, width="stretch")

    render_history_table(active)
    st.subheader("Lịch sử các sách đã đọc xong")
    render_history_table(completed)
    if not closed.empty:
        st.subheader("Yêu cầu đã đóng")
        render_history_table(closed)
    pending = active[active["status"] == "Chờ duyệt"]
    if not pending.empty:
        st.subheader("Yêu cầu đang chờ")
        for loan in pending.itertuples():
            left, right = st.columns([4, 1])
            left.write(f"**{loan.title}** · Đăng ký {loan.requested_at}")
            if right.button("Hủy yêu cầu", key=f"cancel_{loan.loan_id}"):
                if cancel_loan(loan.loan_id, email):
                    st.success("Đã hủy yêu cầu mượn.")
                else:
                    st.error("Không thể hủy phiếu này.")
                st.rerun()
    render_fine_payment(email)


def student_news():
    st.title("Tin tức & Sự kiện")
    news = read_frame(
        """
        SELECT title, category, body, event_date, created_at
        FROM NewsEvents WHERE published = 1
        ORDER BY COALESCE(event_date, created_at) DESC, news_id DESC
        """
    )
    if news.empty:
        st.info("Chưa có tin tức hoặc sự kiện.")
        return
    for item in news.itertuples():
        with st.container(border=True):
            st.markdown(f"### {item.title}")
            date_label = item.event_date or item.created_at[:10]
            st.caption(f"{item.category} · {date_label}")
            st.write(item.body)


def admin_news_tab():
    st.subheader("Đăng tin mới")
    with st.form("create_news_form", clear_on_submit=True):
        title = st.text_input("Tiêu đề")
        category = st.selectbox("Loại tin", ["Thông báo", "Sách mới", "Sự kiện"])
        has_event_date = st.checkbox("Tin có ngày tổ chức")
        event_date = st.date_input("Ngày tổ chức", value=date.today())
        body = st.text_area("Nội dung", max_chars=5000)
        published = st.checkbox("Đăng công khai cho độc giả", value=True)
        submitted = st.form_submit_button("Đăng tin")
    if submitted:
        if not title.strip() or not body.strip():
            st.error("Vui lòng nhập tiêu đề và nội dung.")
        else:
            with get_connection() as connection:
                connection.execute(
                    """
                    INSERT INTO NewsEvents (
                        title, category, body, event_date, author_email,
                        published, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        title.strip(),
                        category,
                        body.strip(),
                        event_date.isoformat() if has_event_date else None,
                        ADMIN_EMAIL,
                        int(published),
                        datetime.now().isoformat(timespec="minutes"),
                    ),
                )
            st.success("Đã lưu tin tức/sự kiện.")
            st.rerun()

    st.subheader("Tin đã đăng")
    news = read_frame(
        """
        SELECT news_id, title, category, event_date, published
        FROM NewsEvents ORDER BY news_id DESC
        """
    )
    for item in news.itertuples():
        left, right = st.columns([4, 1])
        state = "Đã đăng" if item.published else "Bản nháp"
        left.write(f"**{item.title}** · {item.category} · {state}")
        if right.button("Xóa tin", key=f"delete_news_{item.news_id}"):
            with get_connection() as connection:
                connection.execute("DELETE FROM NewsEvents WHERE news_id = ?", (item.news_id,))
            st.rerun()


def admin_reports_tab():
    st.subheader("Lượt mượn và trả theo ngày")
    daily = read_frame(
        """
        SELECT day,
               SUM(borrowed_count) AS 'Lượt mượn',
               SUM(returned_count) AS 'Lượt trả'
        FROM (
            SELECT substr(borrowed_at, 1, 10) AS day, COUNT(*) AS borrowed_count, 0 AS returned_count
            FROM Loans
            WHERE borrowed_at IS NOT NULL AND status IN ('Đang mượn', 'Đã trả')
            GROUP BY substr(borrowed_at, 1, 10)
            UNION ALL
            SELECT substr(returned_at, 1, 10) AS day, 0 AS borrowed_count, COUNT(*) AS returned_count
            FROM Loans WHERE returned_at IS NOT NULL GROUP BY substr(returned_at, 1, 10)
        )
        GROUP BY day ORDER BY day
        """
    )
    if daily.empty:
        st.info("Chưa có dữ liệu mượn trả để vẽ biểu đồ.")
    else:
        st.bar_chart(daily.set_index("day"), color=["#E11D48", "#FDA4AF"])

    st.subheader("Tổng lượt mượn và trả theo tháng")
    monthly = daily.copy()
    if not monthly.empty:
        monthly["Tháng"] = monthly["day"].str.slice(0, 7)
        monthly = monthly.groupby("Tháng", as_index=False)[["Lượt mượn", "Lượt trả"]].sum()
        st.bar_chart(monthly.set_index("Tháng"), color=["#E11D48", "#FDA4AF"])

    st.subheader("Top 5 đầu sách được đăng ký nhiều nhất")
    top_books = read_frame(
        """
        SELECT b.book_id AS 'Mã sách', b.title AS 'Tên sách',
               SUM(CASE WHEN l.status IN ('Đang mượn', 'Đã trả') THEN 1 ELSE 0 END) AS 'Lượt mượn'
        FROM Books b LEFT JOIN Loans l ON l.book_id = b.book_id
        GROUP BY b.book_id ORDER BY SUM(CASE WHEN l.status IN ('Đang mượn', 'Đã trả') THEN 1 ELSE 0 END) DESC, b.title LIMIT 5
        """
    )
    st.dataframe(top_books, hide_index=True, width="stretch")

    st.subheader("Độc giả đang quá hạn và phí phạt tạm tính")
    overdue = read_frame(
        """
        SELECT l.user_email AS 'Email độc giả', b.title AS 'Tên sách',
               l.due_date AS 'Hạn trả',
               CAST(julianday(?) - julianday(l.due_date) AS INTEGER) AS 'Số ngày quá hạn',
               CAST(julianday(?) - julianday(l.due_date) AS INTEGER) * ? AS 'Phạt tạm tính (VNĐ)'
        FROM Loans l JOIN Books b ON b.book_id = l.book_id
        WHERE l.status = 'Đang mượn' AND l.due_date < ?
        ORDER BY l.due_date
        """,
        (date.today().isoformat(), date.today().isoformat(), FINE_PER_DAY, date.today().isoformat()),
    )
    if overdue.empty:
        st.success("Hiện không có phiếu quá hạn.")
    else:
        st.dataframe(overdue, hide_index=True, width="stretch")

    st.subheader("Tình trạng và hao hụt tài liệu")
    stock = read_frame(
        """
        SELECT COALESCE(SUM(total_quantity), 0) AS total,
               COALESCE(SUM(damaged_quantity), 0) AS damaged,
               COALESCE(SUM(lost_quantity), 0) AS lost,
               COALESCE(SUM(total_quantity - damaged_quantity - lost_quantity), 0) AS usable
        FROM Books
        """
    ).iloc[0]
    stock_metrics = st.columns(4)
    for column, label, value in zip(
        stock_metrics,
        ["Tổng bản sách", "Nguyên vẹn/đang lưu thông", "Hư hỏng", "Thất lạc"],
        [int(stock.total), int(stock.usable), int(stock.damaged), int(stock.lost)],
    ):
        column.metric(label, value)
    shrinkage = (int(stock.damaged) + int(stock.lost)) / int(stock.total) if int(stock.total) else 0
    st.metric("Tỷ lệ hao hụt", f"{shrinkage:.1%}")

    books = read_frame("SELECT book_id, title, total_quantity FROM Books ORDER BY title")
    if not books.empty:
        options = {
            f"{row.book_id} · {row.title}": row.book_id
            for row in books.itertuples(index=False)
        }
        selected_label = st.selectbox("Cập nhật tình trạng đầu sách", list(options))
        selected_id = options[selected_label]
        existing = read_frame(
            "SELECT damaged_quantity, lost_quantity FROM Books WHERE book_id = ?",
            (selected_id,),
        ).iloc[0]
        with st.form(f"condition_{selected_id}"):
            damaged = st.number_input(
                "Số cuốn hư hỏng",
                min_value=0,
                max_value=int(books.loc[books["book_id"] == selected_id, "total_quantity"].iloc[0]),
                value=int(existing.damaged_quantity),
            )
            lost = st.number_input(
                "Số cuốn thất lạc",
                min_value=0,
                max_value=int(books.loc[books["book_id"] == selected_id, "total_quantity"].iloc[0]),
                value=int(existing.lost_quantity),
            )
            save_condition = st.form_submit_button("Lưu tình trạng")
        if save_condition:
            book = read_frame(
                "SELECT total_quantity, current_quantity FROM Books WHERE book_id = ?",
                (selected_id,),
            ).iloc[0]
            borrowed_count = int(
                read_frame(
                    "SELECT COUNT(*) AS count FROM Loans WHERE book_id = ? AND status = 'Đang mượn'",
                    (selected_id,),
                ).iloc[0]["count"]
            )
            if int(damaged) + int(lost) + int(book.current_quantity) + borrowed_count > int(book.total_quantity):
                st.error("Số lượng hư hỏng/thất lạc vượt quá kho chưa được mượn.")
            else:
                with get_connection() as connection:
                    connection.execute(
                        """
                        UPDATE Books SET damaged_quantity = ?, lost_quantity = ?
                        WHERE book_id = ?
                        """,
                        (int(damaged), int(lost), selected_id),
                    )
                st.success("Đã cập nhật tình trạng sách.")
                st.rerun()


def admin_dashboard():
    st.title("Quản lý thư viện")
    st.write("Khu vực quản trị dành cho thủ thư.")
    stats = read_frame(
        """
        SELECT
            (SELECT COUNT(*) FROM Books) AS total_books,
            (SELECT COUNT(*) FROM Loans WHERE status = 'Đang mượn') AS borrowed,
            (SELECT COUNT(*) FROM Loans WHERE status = 'Chờ duyệt') AS pending,
            (SELECT COUNT(*) FROM Loans
             WHERE status = 'Đang mượn' AND due_date < ?) AS overdue
        """,
        (date.today().isoformat(),),
    ).iloc[0]
    metrics = st.columns(4)
    for column, label, value in zip(
        metrics,
        ["Tổng đầu sách", "Sách đang mượn", "Phiếu chờ duyệt", "Phiếu quá hạn"],
        [int(stats.total_books), int(stats.borrowed), int(stats.pending), int(stats.overdue)],
    ):
        column.metric(label, value)

    approvals, inventory, readers, reports, news_tab = st.tabs(
        [
            "Duyệt mượn - Trả sách",
            "Quản lý kho sách",
            "Lịch sử truy cập độc giả",
            "Thống kê & Báo cáo",
            "Tin tức & Sự kiện",
        ]
    )
    with approvals:
        st.subheader("Phiếu chờ duyệt")
        pending = read_frame(
            """
            SELECT l.loan_id, l.user_email, b.title, b.book_id, l.requested_at
            FROM Loans l JOIN Books b ON b.book_id = l.book_id
            WHERE l.status = 'Chờ duyệt' ORDER BY l.requested_at
            """
        )
        if pending.empty:
            st.info("Hiện không có phiếu chờ duyệt.")
        for loan in pending.itertuples():
            with st.container(border=True):
                st.write(f"**{loan.title}** · {loan.book_id}")
                st.write(f"Độc giả: {loan.user_email} · Đăng ký: {loan.requested_at}")
                approve_col, reject_col = st.columns(2)
                if approve_col.button(
                    "Duyệt cho mượn", key=f"approve_{loan.loan_id}", width="stretch"
                ):
                    success, message = update_loan_status(loan.loan_id, "Đang mượn")
                    (st.success if success else st.error)(message)
                    st.rerun()
                if reject_col.button(
                    "Từ chối", key=f"reject_{loan.loan_id}", width="stretch"
                ):
                    success, message = update_loan_status(loan.loan_id, "Từ chối")
                    (st.success if success else st.error)(message)
                    st.rerun()

        st.subheader("Sách đang được mượn")
        borrowed = read_frame(
            """
            SELECT l.loan_id, l.user_email, b.title, b.book_id,
                   l.borrowed_at, l.due_date
            FROM Loans l JOIN Books b ON b.book_id = l.book_id
            WHERE l.status = 'Đang mượn'
            ORDER BY l.due_date
            """
        )
        if borrowed.empty:
            st.info("Hiện không có sách đang được mượn.")
        for loan in borrowed.itertuples():
            left, right = st.columns([4, 1])
            status = display_status("Đang mượn", loan.due_date)
            left.write(
                f"**{loan.title}** · {loan.user_email} · "
                f"Ngày lấy: {loan.borrowed_at} · Hạn trả: {loan.due_date} · {status}"
            )
            if right.button("Xác nhận đã trả", key=f"return_{loan.loan_id}"):
                success, message = update_loan_status(loan.loan_id, "Đã trả")
                (st.success if success else st.error)(message)
                st.rerun()

        st.subheader("Thanh toán chờ đối soát")
        payments = read_frame(
            """
            SELECT payment_id, user_email, amount, transfer_content, confirmed_at
            FROM Payments WHERE status = 'Chờ đối soát'
            ORDER BY confirmed_at
            """
        )
        if payments.empty:
            st.info("Không có khoản thanh toán nào chờ đối soát.")
        for payment in payments.itertuples():
            left, verify_col, reject_col = st.columns([4, 1, 1])
            left.write(
                f"**{payment.payment_id}** · {payment.user_email} · "
                f"{int(payment.amount):,} VNĐ · {payment.transfer_content}"
            )
            if verify_col.button("Đã nhận", key=f"verify_payment_{payment.payment_id}"):
                with get_connection() as connection:
                    connection.execute(
                        """
                        UPDATE Payments SET status = 'Đã xác nhận', reconciled_at = ?
                        WHERE payment_id = ? AND status = 'Chờ đối soát'
                        """,
                        (datetime.now().isoformat(timespec="minutes"), payment.payment_id),
                    )
                st.success("Đã xác nhận thanh toán.")
                st.rerun()
            if reject_col.button("Từ chối", key=f"reject_payment_{payment.payment_id}"):
                with get_connection() as connection:
                    connection.execute(
                        "UPDATE Payments SET status = 'Từ chối' WHERE payment_id = ? AND status = 'Chờ đối soát'",
                        (payment.payment_id,),
                    )
                st.rerun()

    with inventory:
        st.subheader("Thêm đầu sách")
        with st.form("add_book_form", clear_on_submit=True):
            new_id = st.text_input("Mã sách")
            new_title = st.text_input("Tên sách")
            new_author = st.text_input("Tác giả")
            new_category = st.selectbox("Chuyên ngành", CATEGORIES)
            new_publisher = st.text_input("Nhà xuất bản")
            new_year = st.number_input("Năm xuất bản", min_value=1900, max_value=2100, value=date.today().year)
            new_total = st.number_input("Số lượng", min_value=1, max_value=10000, value=3)
            new_damaged = st.number_input("Số cuốn hư hỏng", min_value=0, max_value=10000, value=0)
            new_lost = st.number_input("Số cuốn thất lạc", min_value=0, max_value=10000, value=0)
            new_shelf = st.text_input("Vị trí kệ")
            new_description = st.text_area("Mô tả")
            add_submitted = st.form_submit_button("Thêm sách")
        if add_submitted:
            fields = [
                new_id.strip(),
                new_title.strip(),
                new_author.strip(),
                new_publisher.strip(),
                new_shelf.strip(),
                new_description.strip(),
            ]
            if not all(fields):
                st.error("Vui lòng điền đầy đủ thông tin đầu sách.")
            else:
                try:
                    with get_connection() as connection:
                        connection.execute(
                            """
                            INSERT INTO Books (
                                book_id, title, author, category, publisher,
                                publication_year,                                 total_quantity, current_quantity, damaged_quantity,
                                lost_quantity,
                                shelf_location, description
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                new_id.strip().upper(),
                                new_title.strip(),
                                new_author.strip(),
                                new_category,
                                new_publisher.strip(),
                                int(new_year),
                                int(new_total),
                                int(new_total) - int(new_damaged) - int(new_lost),
                                int(new_damaged),
                                int(new_lost),
                                new_shelf.strip(),
                                new_description.strip(),
                            ),
                        )
                    st.success("Đã thêm đầu sách.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Mã sách đã tồn tại hoặc số lượng hư hỏng/thất lạc vượt tổng kho.")

        st.subheader("Chỉnh sửa hoặc xóa sách")
        books = read_frame("SELECT * FROM Books ORDER BY category, title")
        if books.empty:
            st.info("Kho sách chưa có đầu sách.")
        else:
            book_options = {
                f"{row.book_id} · {row.title}": row
                for row in books.itertuples(index=False)
            }
            selected_label = st.selectbox("Chọn đầu sách", list(book_options))
            selected = book_options[selected_label]
            with st.form(f"edit_book_{selected.book_id}"):
                edit_total = st.number_input(
                    "Tổng số lượng",
                    min_value=0,
                    max_value=10000,
                    value=int(selected.total_quantity),
                )
                edit_current = st.number_input(
                    "Số lượng hiện có",
                    min_value=0,
                    max_value=10000,
                    value=int(selected.current_quantity),
                )
                edit_damaged = st.number_input(
                    "Số cuốn hư hỏng",
                    min_value=0,
                    max_value=10000,
                    value=int(selected.damaged_quantity),
                )
                edit_lost = st.number_input(
                    "Số cuốn thất lạc",
                    min_value=0,
                    max_value=10000,
                    value=int(selected.lost_quantity),
                )
                save_book = st.form_submit_button("Lưu số lượng")
            if save_book:
                borrowed_count = read_frame(
                    "SELECT COUNT(*) AS count FROM Loans WHERE book_id = ? AND status = 'Đang mượn'",
                    (selected.book_id,),
                ).iloc[0]["count"]
                if edit_current > edit_total:
                    st.error("Số lượng hiện có không thể lớn hơn tổng số lượng.")
                elif edit_total < int(borrowed_count) + int(edit_current) + int(edit_damaged) + int(edit_lost):
                    st.error(
                        "Tổng số lượng phải bao gồm sách đang mượn, hiện có, hư hỏng và thất lạc."
                    )
                else:
                    with get_connection() as connection:
                        connection.execute(
                            """
                            UPDATE Books
                            SET total_quantity = ?, current_quantity = ?,
                                damaged_quantity = ?, lost_quantity = ?
                            WHERE book_id = ?
                            """,
                            (
                                int(edit_total),
                                int(edit_current),
                                int(edit_damaged),
                                int(edit_lost),
                                selected.book_id,
                            ),
                        )
                    st.success("Đã cập nhật số lượng.")
                    st.rerun()
            if st.button("Xóa đầu sách", key=f"delete_{selected.book_id}"):
                loan_count = read_frame(
                    "SELECT COUNT(*) AS count FROM Loans WHERE book_id = ?",
                    (selected.book_id,),
                ).iloc[0]["count"]
                if int(loan_count):
                    st.error("Không thể xóa sách đã có lịch sử phiếu mượn.")
                else:
                    with get_connection() as connection:
                        connection.execute(
                            "DELETE FROM Books WHERE book_id = ?", (selected.book_id,)
                        )
                    st.success("Đã xóa đầu sách.")
                    st.rerun()

        st.subheader("Danh mục sách")
        st.dataframe(
            books[
                [
                    "book_id",
                    "title",
                    "author",
                    "category",
                    "total_quantity",
                    "current_quantity",
                    "damaged_quantity",
                    "lost_quantity",
                    "shelf_location",
                ]
            ].rename(
                columns={
                    "book_id": "Mã sách",
                    "title": "Tên sách",
                    "author": "Tác giả",
                    "category": "Chuyên ngành",
                    "total_quantity": "Tổng số",
                    "current_quantity": "Hiện có",
                    "damaged_quantity": "Hư hỏng",
                    "lost_quantity": "Thất lạc",
                    "shelf_location": "Vị trí kệ",
                }
            ),
            hide_index=True,
            width="stretch",
        )

    with readers:
        st.subheader("Độc giả đã đăng nhập")
        reader_frame = read_frame(
            """
            SELECT u.email AS 'Email', u.display_name AS 'Tên hiển thị',
                   u.created_at AS 'Lần đăng nhập đầu',
                   SUM(CASE WHEN l.status = 'Đang mượn' THEN 1 ELSE 0 END)
                       AS 'Sách đang mượn'
            FROM Users u
            LEFT JOIN Loans l ON l.user_email = u.email
            WHERE u.role = 'Reader'
            GROUP BY u.email, u.display_name, u.created_at
            ORDER BY u.created_at DESC
            """
        )
        if reader_frame.empty:
            st.info("Chưa có độc giả đăng nhập.")
        else:
            st.dataframe(reader_frame, hide_index=True, width="stretch")

    with reports:
        admin_reports_tab()

    with news_tab:
        admin_news_tab()


def main():
    st.set_page_config(
        page_title="Thư viện KH&CNGD",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    initialize_database()
    apply_styles()
    authenticated_admin = is_verified_admin_logged_in()
    if (
        st.session_state.get("email", "").casefold() == ADMIN_EMAIL
        and not authenticated_admin
    ):
        st.session_state.pop("email", None)
        st.session_state.pop("role", None)
    if authenticated_admin and st.session_state.get("email") != ADMIN_EMAIL:
        st.session_state.email = ADMIN_EMAIL
        st.session_state.role = register_user(ADMIN_EMAIL)
        st.session_state.pop("pending_admin_email", None)
    if not st.session_state.get("email"):
        login_screen()
        return

    email = st.session_state.email
    role = "Admin" if authenticated_admin else "Reader"
    st.session_state.role = role
    with st.sidebar:
        st.markdown("## Thư viện KH&CNGD")
        st.write("Xin chào")
        st.markdown(f"**{email}**")
        st.caption("Quản trị viên / Thủ thư" if role == "Admin" else "Độc giả / Sinh viên")
        if st.button("Đăng xuất", width="stretch"):
            st.session_state.pop("email", None)
            st.session_state.pop("role", None)
            st.session_state.pop("pending_admin_email", None)
            if is_oidc_user_logged_in():
                st.logout()
            else:
                st.rerun()
        st.divider()
        if role == "Admin":
            st.caption("Điều hướng")
            page = "Quản trị thư viện"
        else:
            page = st.radio(
                "Điều hướng",
                ["Thư viện", "Lịch sử mượn", "Tin tức & Sự kiện"],
            )
            books = book_availability_frame()
            counts = books.groupby("category").size().to_dict()
            category_options = ["Tất cả đầu sách"] + CATEGORIES
            labels = {
                "Tất cả đầu sách": f"Tất cả đầu sách ({len(books)})",
                **{
                    category: f"{category} ({counts.get(category, 0)})"
                    for category in CATEGORIES
                },
            }
            selected_category = st.radio(
                "Mục lục chuyên ngành",
                category_options,
                format_func=lambda value: labels[value],
                disabled=page != "Thư viện",
            )

    if role == "Reader":
        show_due_reminders(email)

    if role == "Admin":
        admin_dashboard()
    elif page == "Thư viện":
        student_library(email, selected_category)
    elif page == "Lịch sử mượn":
        student_history(email)
    else:
        student_news()


if __name__ == "__main__":
    main()
