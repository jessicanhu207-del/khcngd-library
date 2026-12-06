import hashlib
import hmac
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("LIBRARY_DB_PATH", ROOT / "streamlit_library.db"))
STATUSES = {
    "requested": "Chờ duyệt",
    "borrowing": "Đang mượn",
    "returned": "Đã trả",
    "overdue": "Quá hạn",
    "rejected": "Từ chối",
}

def setup_ui():
    st.set_page_config(page_title="Thư viện KH&CNGD", page_icon="📚", layout="wide")
    st.markdown(
        """
        <style>
        .stApp { background: #fffafb; }
        [data-testid="stHeader"] { background: rgba(255,255,255,.86); }
        h1, h2, h3 { color: #71364e; }
        [data-testid="stMetric"] {
          background: white; border: 1px solid #efdee5; padding: 18px;
          border-radius: 14px;
        }
        .hero {
          background: linear-gradient(120deg,#fdeaf1,#fff);
          border: 1px solid #efdee5; border-radius: 22px;
          padding: 30px 34px; margin-bottom: 20px;
        }
        .hero small { color:#a93d69; letter-spacing:.14em; font-weight:800; }
        .hero h1 { margin:8px 0; font-family:Georgia,serif; }
        .hero p { color:#75676d; margin-bottom:0; }
        </style>
        """,
        unsafe_allow_html=True,
    )


@contextmanager
def connect():
    connection = sqlite3.connect(DB_PATH, timeout=20)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA busy_timeout=20000")
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 150_000).hex()
    return salt + "$" + digest


def verify_password(password, encoded):
    try:
        salt, expected = encoded.split("$", 1)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 150_000).hex()
        return hmac.compare_digest(actual, expected)
    except (ValueError, AttributeError):
        return False


def initialize():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              member_code TEXT NOT NULL UNIQUE,
              full_name TEXT NOT NULL,
              email TEXT NOT NULL UNIQUE,
              password_hash TEXT NOT NULL,
              role TEXT NOT NULL CHECK(role IN ('admin','librarian','reader')),
              member_type TEXT NOT NULL CHECK(member_type IN ('student','lecturer','staff')),
              is_active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS categories (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              name TEXT NOT NULL UNIQUE,
              description TEXT
            );
            CREATE TABLE IF NOT EXISTS books (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              book_code TEXT NOT NULL UNIQUE,
              isbn TEXT UNIQUE,
              title TEXT NOT NULL,
              author TEXT NOT NULL,
              publisher TEXT,
              published_year INTEGER,
              description TEXT,
              cover_image_url TEXT,
              total_copies INTEGER NOT NULL DEFAULT 1,
              available_copies INTEGER NOT NULL DEFAULT 1,
              category_id INTEGER NOT NULL REFERENCES categories(id),
              is_active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS borrow_records (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER NOT NULL REFERENCES users(id),
              status TEXT NOT NULL CHECK(status IN ('requested','borrowing','returned','overdue','rejected')),
              requested_at TEXT NOT NULL,
              approved_at TEXT,
              due_at TEXT,
              returned_at TEXT,
              note TEXT
            );
            CREATE TABLE IF NOT EXISTS borrow_details (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              borrow_record_id INTEGER NOT NULL REFERENCES borrow_records(id) ON DELETE CASCADE,
              book_id INTEGER NOT NULL REFERENCES books(id),
              quantity INTEGER NOT NULL DEFAULT 1,
              UNIQUE(borrow_record_id, book_id)
            );
            """
        )
        categories = [
            ("Công nghệ giáo dục", "Ứng dụng công nghệ số, học liệu số và môi trường học tập."),
            ("Quản lý giáo dục", "Quản trị nhà trường, chính sách và hoạt động giáo dục."),
            ("Tâm lý học", "Tâm lý học giáo dục, phát triển người học và tham vấn học đường."),
            ("Phương pháp giảng dạy", "Lý luận dạy học, phương pháp và kiểm tra đánh giá."),
        ]
        for name, description in categories:
            db.execute(
                "INSERT OR IGNORE INTO categories(name,description) VALUES (?,?)",
                (name, description),
            )
        if db.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 0:
            sample_books = [
                ("KHGD-CNGD-001", "9786040001001", "Thiết kế bài giảng E-learning",
                 "Nguyễn Văn Hùng", "NXB Đại học Quốc gia Hà Nội", 2022,
                 "Nguyên tắc thiết kế, xây dựng và đánh giá bài giảng học trực tuyến.", 8, "Công nghệ giáo dục"),
                ("KHGD-CNGD-002", "9786040001002", "Cơ sở công nghệ giáo dục",
                 "Trần Thị Minh", "NXB Giáo dục Việt Nam", 2021,
                 "Tổng quan công nghệ giáo dục và mô hình ứng dụng trong dạy học.", 5, "Công nghệ giáo dục"),
                ("KHGD-QLGD-001", "9786040001003", "Quản lý giáo dục trong nhà trường",
                 "Phạm Quốc Bảo", "NXB Đại học Sư phạm", 2020,
                 "Nguyên lý và nghiệp vụ quản lý hoạt động giáo dục.", 6, "Quản lý giáo dục"),
                ("KHGD-TLH-001", "9786040001004", "Tâm lý học lứa tuổi và tâm lý học sư phạm",
                 "Lê Thị Thanh", "NXB Đại học Sư phạm", 2019,
                 "Đặc điểm phát triển tâm lý người học và ứng dụng sư phạm.", 7, "Tâm lý học"),
                ("KHGD-PPGD-001", "9786040001005", "Lý luận dạy học đại học",
                 "Đặng Thành Hưng", "NXB Đại học Sư phạm", 2023,
                 "Cơ sở lý luận, tổ chức dạy học và đánh giá kết quả học tập.", 10, "Phương pháp giảng dạy"),
                ("KHGD-PPGD-002", "9786040001006", "Phương pháp dạy học phát huy tính tích cực",
                 "Nguyễn Lăng Bình", "NXB Giáo dục Việt Nam", 2021,
                 "Các phương pháp dạy học tích cực và hướng dẫn vận dụng.", 4, "Phương pháp giảng dạy"),
            ]
            for code, isbn, title, author, publisher, year, description, copies, category in sample_books:
                category_id = db.execute(
                    "SELECT id FROM categories WHERE name=?", (category,)
                ).fetchone()["id"]
                db.execute(
                    """INSERT INTO books(book_code,isbn,title,author,publisher,published_year,
                       description,total_copies,available_copies,category_id)
                       VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (code, isbn, title, author, publisher, year, description, copies, copies, category_id),
                )
        # Provision a librarian through Streamlit Cloud Secrets; no public default password.
        try:
            admin_password = st.secrets.get("LIBRARY_ADMIN_PASSWORD", "")
            admin_email = st.secrets.get("LIBRARY_ADMIN_EMAIL", "thuthu@khcngd.edu.vn")
        except StreamlitSecretNotFoundError:
            admin_password = os.environ.get("LIBRARY_ADMIN_PASSWORD", "")
            admin_email = os.environ.get("LIBRARY_ADMIN_EMAIL", "thuthu@khcngd.edu.vn")
        if admin_password and not db.execute(
            "SELECT 1 FROM users WHERE role IN ('admin','librarian') LIMIT 1"
        ).fetchone():
            db.execute(
                """INSERT INTO users(member_code,full_name,email,password_hash,role,member_type)
                   VALUES(?,?,?,?, 'admin','staff')""",
                ("CB-THU-THU", "Thủ thư KH&CNGD", admin_email.lower(), hash_password(admin_password)),
            )


def mark_overdue(db):
    db.execute(
        "UPDATE borrow_records SET status='overdue' "
        "WHERE status='borrowing' AND due_at < ?",
        (datetime.now().isoformat(timespec="seconds"),),
    )


def get_user():
    user_id = st.session_state.get("user_id")
    if not user_id:
        return None
    with connect() as db:
        row = db.execute(
            "SELECT id,member_code,full_name,email,role,member_type FROM users "
            "WHERE id=? AND is_active=1",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def login_panel():
    with st.sidebar:
        st.title("Thư viện KH&CNGD")
        user = get_user()
        if user:
            st.success(f"Xin chào, {user['full_name']}")
            st.caption(f"Mã: {user['member_code']} · {user['role']}")
            if st.button("Đăng xuất", use_container_width=True):
                st.session_state.pop("user_id", None)
                st.rerun()
            return user

        login_tab, register_tab = st.tabs(["Đăng nhập", "Đăng ký"])
        with login_tab:
            with st.form("login_form"):
                email = st.text_input("Email")
                password = st.text_input("Mật khẩu", type="password")
                submit = st.form_submit_button("Đăng nhập", use_container_width=True)
            if submit:
                with connect() as db:
                    row = db.execute(
                        "SELECT id,password_hash FROM users WHERE email=? AND is_active=1",
                        (email.strip().lower(),),
                    ).fetchone()
                if row and verify_password(password, row["password_hash"]):
                    st.session_state.user_id = row["id"]
                    st.rerun()
                st.error("Email hoặc mật khẩu không đúng.")
        with register_tab:
            with st.form("register_form"):
                member_code = st.text_input("Mã sinh viên/cán bộ")
                full_name = st.text_input("Họ và tên")
                email = st.text_input("Email")
                member_type = st.selectbox(
                    "Đối tượng", ["student", "lecturer", "staff"],
                    format_func=lambda value: {
                        "student": "Sinh viên", "lecturer": "Giảng viên", "staff": "Cán bộ"
                    }[value],
                )
                password = st.text_input("Mật khẩu (ít nhất 8 ký tự)", type="password")
                submit = st.form_submit_button("Tạo tài khoản", use_container_width=True)
            if submit:
                if not all((member_code.strip(), full_name.strip(), email.strip())) or len(password) < 8:
                    st.error("Nhập đủ thông tin và mật khẩu tối thiểu 8 ký tự.")
                else:
                    try:
                        with connect() as db:
                            cursor = db.execute(
                                """INSERT INTO users(member_code,full_name,email,password_hash,role,member_type)
                                   VALUES(?,?,?,?, 'reader', ?)""",
                                (member_code.strip(), full_name.strip(), email.strip().lower(),
                                 hash_password(password), member_type),
                            )
                            st.session_state.user_id = cursor.lastrowid
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("Mã số hoặc email đã được đăng ký.")
        st.divider()
        st.caption("Thư viện Khoa Khoa học và Công nghệ Giáo dục")
        return None


def catalog_page(user):
    st.markdown(
        '<div class="hero"><small>TRUNG TÂM HỌC LIỆU · KH&CNGD</small>'
        '<h1>Khám phá tri thức phục vụ học tập</h1>'
        '<p>Tài liệu về Công nghệ giáo dục, Quản lý giáo dục, Tâm lý học và Phương pháp giảng dạy.</p></div>',
        unsafe_allow_html=True,
    )
    with connect() as db:
        categories = db.execute("SELECT id,name FROM categories ORDER BY name").fetchall()
    col1, col2, col3 = st.columns([3, 2, 1])
    search = col1.text_input("Tìm sách", placeholder="Tên sách, tác giả hoặc mã sách")
    category_name = col2.selectbox("Chuyên ngành", ["Tất cả"] + [row["name"] for row in categories])
    available_only = col3.selectbox("Trạng thái", ["Tất cả", "Còn sách", "Hết sách"])
    sql = """SELECT b.*,c.name AS category_name FROM books b
             JOIN categories c ON c.id=b.category_id WHERE b.is_active=1"""
    params = []
    if search.strip():
        sql += " AND (b.title LIKE ? OR b.author LIKE ? OR b.book_code LIKE ?)"
        params.extend([f"%{search.strip()}%"] * 3)
    if category_name != "Tất cả":
        sql += " AND c.name=?"
        params.append(category_name)
    if available_only == "Còn sách":
        sql += " AND b.available_copies>0"
    elif available_only == "Hết sách":
        sql += " AND b.available_copies=0"
    sql += " ORDER BY b.title"
    with connect() as db:
        books = db.execute(sql, params).fetchall()
    st.subheader(f"Tài liệu chuyên ngành · {len(books)} đầu sách")
    selected = []
    columns = st.columns(3)
    for index, book in enumerate(books):
        with columns[index % 3]:
            with st.container(border=True):
                if book["cover_image_url"]:
                    st.image(book["cover_image_url"], use_container_width=True)
                st.caption(book["category_name"])
                st.markdown(f"### {book['title']}")
                st.write(f"Tác giả: {book['author']}")
                if book["published_year"]:
                    st.caption(f"{book['publisher'] or ''} · {book['published_year']}")
                st.write(f"Còn **{book['available_copies']}** / {book['total_copies']} cuốn")
                if book["description"]:
                    with st.expander("Mô tả"):
                        st.write(book["description"])
                if user and user["role"] == "reader" and book["available_copies"] > 0:
                    if st.checkbox("Chọn mượn", key=f"pick_{book['id']}"):
                        selected.append(book["id"])
                elif not user:
                    st.caption("Đăng nhập để đăng ký mượn.")
    if user and user["role"] == "reader" and selected:
        st.info(f"Đã chọn {len(selected)} cuốn. Tối đa 3 cuốn mỗi phiếu.")
        if st.button("Gửi đăng ký mượn", type="primary"):
            if len(selected) > 3:
                st.error("Mỗi phiếu mượn tối đa 3 cuốn.")
            else:
                with connect() as db:
                    db.execute("BEGIN IMMEDIATE")
                    for book_id in selected:
                        available = db.execute(
                            "SELECT available_copies,is_active FROM books WHERE id=?", (book_id,)
                        ).fetchone()
                        if not available or not available["is_active"] or available["available_copies"] < 1:
                            st.error("Một hoặc nhiều sách vừa hết. Hãy tải lại trang.")
                            st.stop()
                    cursor = db.execute(
                        "INSERT INTO borrow_records(user_id,status,requested_at) VALUES(?,'requested',?)",
                        (user["id"], datetime.now().isoformat(timespec="seconds")),
                    )
                    for book_id in selected:
                        db.execute(
                            "INSERT INTO borrow_details(borrow_record_id,book_id) VALUES(?,?)",
                            (cursor.lastrowid, book_id),
                        )
                st.success("Đã gửi phiếu đăng ký mượn.")
                st.rerun()


def records_for_user(user):
    with connect() as db:
        mark_overdue(db)
        if user["role"] in ("admin", "librarian"):
            records = db.execute(
                """SELECT r.*,u.full_name,u.member_code FROM borrow_records r
                   JOIN users u ON u.id=r.user_id ORDER BY r.requested_at DESC"""
            ).fetchall()
        else:
            records = db.execute(
                "SELECT * FROM borrow_records WHERE user_id=? ORDER BY requested_at DESC",
                (user["id"],),
            ).fetchall()
        result = []
        for record in records:
            item = dict(record)
            item["details"] = db.execute(
                """SELECT b.id,b.title,b.author,d.quantity FROM borrow_details d
                   JOIN books b ON b.id=d.book_id WHERE d.borrow_record_id=?""",
                (item["id"],),
            ).fetchall()
            result.append(item)
        return result


def circulation_page(user):
    records = records_for_user(user)
    if not records:
        st.info("Chưa có phiếu mượn.")
        return
    for record in records:
        books = ", ".join(book["title"] for book in record["details"])
        with st.container(border=True):
            col1, col2, col3 = st.columns([1, 4, 2])
            col1.markdown(f"**Phiếu #{record['id']}**")
            col2.write(books)
            due = record.get("due_at")
            col3.markdown(f"**{STATUSES.get(record['status'], record['status'])}**")
            col3.caption(f"Hẹn trả: {due[:10] if due else 'Chưa duyệt'}")
            if user["role"] in ("admin", "librarian") and record["status"] == "requested":
                if col3.button("Duyệt phiếu", key=f"approve_{record['id']}"):
                    approve_record(record["id"])
                    st.rerun()
            elif user["role"] in ("admin", "librarian") and record["status"] in ("borrowing", "overdue"):
                if col3.button("Xác nhận trả", key=f"return_{record['id']}"):
                    return_record(record["id"])
                    st.rerun()
            if record.get("full_name"):
                col2.caption(f"Độc giả: {record['full_name']} · {record['member_code']}")


def approve_record(record_id):
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        record = db.execute("SELECT status FROM borrow_records WHERE id=?", (record_id,)).fetchone()
        if not record or record["status"] != "requested":
            raise ValueError("Phiếu không còn ở trạng thái chờ duyệt.")
        details = db.execute(
            """SELECT d.book_id,d.quantity,b.available_copies FROM borrow_details d
               JOIN books b ON b.id=d.book_id WHERE d.borrow_record_id=?""",
            (record_id,),
        ).fetchall()
        if any(book["available_copies"] < book["quantity"] for book in details):
            raise ValueError("Không đủ sách hiện có để duyệt phiếu.")
        approved = datetime.now()
        due = approved + timedelta(days=14)
        db.execute(
            "UPDATE borrow_records SET status='borrowing',approved_at=?,due_at=? WHERE id=?",
            (approved.isoformat(timespec="seconds"), due.isoformat(timespec="seconds"), record_id),
        )
        for book in details:
            db.execute(
                "UPDATE books SET available_copies=available_copies-? WHERE id=?",
                (book["quantity"], book["book_id"]),
            )


def return_record(record_id):
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        record = db.execute("SELECT status FROM borrow_records WHERE id=?", (record_id,)).fetchone()
        if not record or record["status"] not in ("borrowing", "overdue"):
            raise ValueError("Phiếu chưa ở trạng thái đang mượn.")
        details = db.execute(
            "SELECT book_id,quantity FROM borrow_details WHERE borrow_record_id=?", (record_id,)
        ).fetchall()
        db.execute(
            "UPDATE borrow_records SET status='returned',returned_at=? WHERE id=?",
            (datetime.now().isoformat(timespec="seconds"), record_id),
        )
        for book in details:
            db.execute(
                "UPDATE books SET available_copies=MIN(total_copies,available_copies+?) WHERE id=?",
                (book["quantity"], book["book_id"]),
            )


def dashboard_page():
    with connect() as db:
        mark_overdue(db)
        metrics = [
            db.execute("SELECT COUNT(*) FROM books WHERE is_active=1").fetchone()[0],
            db.execute("SELECT COUNT(*) FROM borrow_records WHERE status IN ('borrowing','overdue')").fetchone()[0],
            db.execute("SELECT COUNT(*) FROM borrow_records WHERE status='overdue'").fetchone()[0],
            db.execute("SELECT COUNT(*) FROM borrow_records WHERE status='requested'").fetchone()[0],
        ]
    cols = st.columns(4)
    for col, label, value in zip(cols, ["Tổng đầu sách", "Đang mượn", "Phiếu quá hạn", "Chờ duyệt"], metrics):
        col.metric(label, value)


def book_management_page():
    with connect() as db:
        categories = db.execute("SELECT id,name FROM categories ORDER BY name").fetchall()
        books = db.execute(
            """SELECT b.*,c.name AS category_name FROM books b
               JOIN categories c ON c.id=b.category_id WHERE b.is_active=1 ORDER BY b.title"""
        ).fetchall()
    with st.expander("Thêm đầu sách"):
        with st.form("add_book"):
            code = st.text_input("Mã sách")
            isbn = st.text_input("ISBN")
            title = st.text_input("Tên sách")
            author = st.text_input("Tác giả")
            category_id = st.selectbox("Chuyên ngành", categories, format_func=lambda c: c["name"])
            publisher = st.text_input("Nhà xuất bản")
            year = st.number_input("Năm xuất bản", min_value=0, max_value=2200, value=2025)
            copies = st.number_input("Số lượng", min_value=1, value=1)
            description = st.text_area("Mô tả")
            cover = st.text_input("URL ảnh bìa")
            submitted = st.form_submit_button("Thêm sách", type="primary")
        if submitted:
            try:
                with connect() as db:
                    db.execute(
                        """INSERT INTO books(book_code,isbn,title,author,publisher,published_year,
                           description,cover_image_url,total_copies,available_copies,category_id)
                           VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                        (code.strip(), isbn.strip() or None, title.strip(), author.strip(),
                         publisher.strip() or None, int(year) or None, description.strip() or None,
                         cover.strip() or None, int(copies), int(copies), category_id["id"]),
                    )
                st.success("Đã thêm sách.")
                st.rerun()
            except sqlite3.IntegrityError:
                st.error("Mã sách hoặc ISBN đã tồn tại; hãy kiểm tra dữ liệu.")
    st.dataframe(
        [
            {
                "Mã sách": book["book_code"],
                "Tên sách": book["title"],
                "Tác giả": book["author"],
                "Chuyên ngành": book["category_name"],
                "Còn/Tổng": f"{book['available_copies']}/{book['total_copies']}",
            }
            for book in books
        ],
        use_container_width=True,
        hide_index=True,
    )
    if books:
        books_by_id = {book["id"]: book for book in books}
        selected_id = st.selectbox(
            "Chọn sách để sửa hoặc xóa",
            list(books_by_id),
            format_func=lambda book_id: books_by_id[book_id]["title"],
        )
        selected = books_by_id[selected_id]
        with st.form(f"edit_book_{selected['id']}"):
            title = st.text_input("Tên sách", value=selected["title"])
            author = st.text_input("Tác giả", value=selected["author"])
            total = st.number_input(
                "Tổng số bản", min_value=1,
                value=max(1, selected["total_copies"]), key=f"total_{selected['id']}"
            )
            category = st.selectbox(
                "Chuyên ngành", categories,
                index=next(i for i, item in enumerate(categories) if item["id"] == selected["category_id"]),
                format_func=lambda c: c["name"],
            )
            save = st.form_submit_button("Lưu thay đổi")
        if save:
            borrowed = selected["total_copies"] - selected["available_copies"]
            if total < borrowed:
                st.error("Tổng số bản không thể nhỏ hơn số đang được mượn.")
            else:
                with connect() as db:
                    db.execute(
                        """UPDATE books SET title=?,author=?,total_copies=?,available_copies=?,category_id=?
                           WHERE id=?""",
                        (title.strip(), author.strip(), int(total), int(total)-borrowed,
                         category["id"], selected["id"]),
                    )
                st.success("Đã cập nhật sách.")
                st.rerun()
        if st.button("Xóa sách đã chọn", key=f"delete_{selected['id']}"):
            with connect() as db:
                active = db.execute(
                    """SELECT 1 FROM borrow_details d JOIN borrow_records r ON r.id=d.borrow_record_id
                       WHERE d.book_id=? AND r.status IN ('requested','borrowing','overdue') LIMIT 1""",
                    (selected["id"],),
                ).fetchone()
                if active:
                    db.execute("UPDATE books SET is_active=0 WHERE id=?", (selected["id"],))
                else:
                    db.execute("DELETE FROM books WHERE id=?", (selected["id"],))
            st.success("Đã xóa hoặc ẩn đầu sách.")
            st.rerun()


def main():
    setup_ui()
    initialize()
    user = login_panel()
    st.title("📚 Thư viện Khoa Khoa học và Công nghệ Giáo dục")
    staff = user and user["role"] in ("admin", "librarian")
    pages = ["Tra cứu sách"]
    if user:
        pages.append("Lịch sử mượn")
    if staff:
        pages.extend(["Thống kê", "Quản lý kho"])
    page = st.radio("Điều hướng", pages, horizontal=True, label_visibility="collapsed")
    if page == "Tra cứu sách":
        catalog_page(user)
    elif page == "Lịch sử mượn":
        circulation_page(user)
    elif page == "Thống kê":
        dashboard_page()
        st.subheader("Phiếu mượn và trả")
        circulation_page(user)
    elif page == "Quản lý kho":
        book_management_page()


if __name__ == "__main__":
    try:
        main()
    except (sqlite3.Error, ValueError) as error:
        st.error(f"Không thể hoàn tất thao tác: {error}")
