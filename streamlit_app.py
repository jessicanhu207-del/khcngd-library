import html
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from seed import seed_demo_users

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
    st.set_page_config(page_title="Thư viện KH&CNGD", layout="wide")
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700;800;900&display=swap');
        html, body, [class*="st-"]:not([data-testid="stIconMaterial"]):not([data-testid="stIconMaterial"] *):not([class*="material-symbols"]), button, input, textarea, select {
          font-family: "Nunito", "Segoe UI", sans-serif !important;
          color: #451A03;
        }
        .stApp { background: #FFFBEB; }
        [data-testid="stHeader"] { background: rgba(255, 251, 235, .96); }
        [data-testid="stMainBlockContainer"] { padding-top: 2rem; padding-bottom: 3rem; }
        h1, h2, h3, h4 {
          color: #9D174D !important; letter-spacing: -.02em; font-weight: 800;
        }
        p, label, li, [data-testid="stCaptionContainer"] {
          color: #451A03; line-height: 1.65;
        }
        [data-testid="stCaptionContainer"] { color: #7C2D12; }
        [data-testid="stSidebar"] {
          background: #FCE7F3;
          border-right: 3px solid #F472B6;
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 { color: #9D174D !important; }
        .sidebar-welcome {
          padding: 13px 15px; margin: 8px 0 12px; border-radius: 16px;
          color: #451A03; background: #FDE047; border: 2px solid #EC4899;
          box-shadow: 0 5px 13px rgba(157, 23, 77, .12);
          font-size: 1rem; font-weight: 900; line-height: 1.45;
        }
        .sidebar-member {
          display: block; margin-top: 3px; color: #451A03;
          font-size: .82rem; font-weight: 700;
        }
        [data-testid="stMetric"] {
          background: #FFFFFF; border: 2px solid #F472B6; padding: 18px;
          border-radius: 16px; box-shadow: 0 6px 16px rgba(157, 23, 77, .1);
        }
        .hero {
          background: linear-gradient(120deg, #FDE047 0%, #F9A8D4 100%);
          border: 2px solid #EC4899; border-radius: 20px;
          padding: 27px 32px; margin-bottom: 24px;
          box-shadow: 0 10px 24px rgba(157, 23, 77, .14);
        }
        .hero small { color:#451A03; letter-spacing:.12em; font-weight:900; }
        .hero h1 { margin:10px 0 8px; color:#451A03 !important; }
        .hero p { color:#451A03; margin-bottom:0; font-weight:600; }
        .sticker-row { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:10px; }
        .sticker {
          display:inline-flex; align-items:center; gap:5px; padding:5px 11px;
          color:#9D174D; background:#FFFFFF; border:1px solid #EC4899;
          border-radius:999px; font-size:.78rem; font-weight:700;
          box-shadow:0 3px 8px rgba(157,23,77,.12);
        }
        [data-testid="stForm"] {
          background:#FFFFFF; border:2px solid #F472B6; border-radius:20px;
          padding:24px; box-shadow:0 12px 28px rgba(157,23,77,.12);
        }
        [data-testid="stColumn"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"] {
          background:#FFFFFF !important; border:2px solid #F472B6 !important;
          border-radius:16px !important; padding:10px;
          box-shadow:0 5px 14px rgba(157,23,77,.1);
          transition:transform .22s ease, box-shadow .22s ease;
        }
        [data-testid="stColumn"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:hover {
          transform:translateY(-6px) scale(1.01);
          box-shadow:0 15px 28px rgba(236,72,153,.28);
        }
        [data-testid="stColumn"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"] > div {
          background:#FFFFFF !important; border:0 !important; border-radius:14px;
        }
        [data-testid="stTextInput"] input,
        [data-testid="stTextArea"] textarea,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div {
          color:#451A03 !important; background:#FFFFFF !important;
          border:2px solid #EC4899 !important; border-radius:12px !important;
          min-height:48px;
        }
        [data-testid="stSelectbox"] [role="group"] { color:#451A03 !important; background:#FFFFFF !important; border:2px solid #EC4899 !important; border-radius:12px !important; min-height:48px; } [data-testid="stSelectbox"] [data-baseweb="select"] span, [data-testid="stSelectbox"] [data-baseweb="select"] input { color:#451A03 !important; } [data-testid="stSelectbox"] input[role="combobox"] { color:#451A03 !important; background:transparent !important; border:0 !important; } [data-testid="stSelectbox"] [data-baseweb="select"] input::placeholder, [data-testid="stTextInput"] input::placeholder { color:#6B7280 !important; opacity:1; } [data-baseweb="popover"], [data-baseweb="menu"], [role="listbox"] { background:#FFFFFF !important; color:#451A03 !important; } [data-baseweb="menu"] [role="option"], [role="listbox"] [role="option"] { background:#FFFFFF !important; color:#451A03 !important; } [data-baseweb="menu"] [role="option"]:hover, [role="listbox"] [role="option"]:hover { background:#FCE7F3 !important; color:#451A03 !important; } .stButton > button, [data-testid="stFormSubmitButton"] > button {
          color:#FFFFFF !important; background:#EC4899 !important;
          border:2px solid #EC4899 !important; border-radius:14px;
          min-height:48px; font-weight:900;
          transition:transform .18s ease, box-shadow .18s ease, background .18s ease;
        }
        .stButton > button p, [data-testid="stFormSubmitButton"] > button p, .stButton > button span, [data-testid="stFormSubmitButton"] > button span { color:#FFFFFF !important; font-weight:900; } .stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
          color:#FFFFFF !important; background:#F59E0B !important;
          border-color:#F59E0B !important; transform:translateY(-2px);
          box-shadow:0 7px 16px rgba(245,158,11,.3);
        }
        [data-testid="stSidebar"] .stButton > button {
          color:#9D174D !important; background:#FFFFFF !important;
          border:2px solid #DB2777 !important; min-height:42px;
        }
        [data-testid="stSidebar"] .stButton > button:hover {
          color:#9D174D !important; background:#FDE7F3 !important;
          border-color:#DB2777 !important;
        }
        [data-testid="stSidebar"] .stButton > button p, [data-testid="stSidebar"] .stButton > button span { color:#9D174D !important; } [data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioOption"] {
          display:flex; align-items:center; margin:7px 0; padding:10px 12px;
          background:#FFFFFF; border:2px solid #F472B6; border-radius:14px;
          min-height:44px; transition:background .16s ease, transform .16s ease;
        }
        [data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioOption"]:hover {
          background:#FBCFE8;
        }
        [data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioOption"][data-selected="true"] {
          background:#DB2777 !important; border-color:#DB2777 !important;
          color:#FFFFFF !important;
        }
        [data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioOption"][data-selected="true"] p,
        [data-testid="stSidebar"] [data-testid="stRadio"] [data-testid="stRadioOption"][data-selected="true"] span {
          color:#FFFFFF !important; font-weight:900;
        }
        [data-testid="stHorizontalBlock"] { gap:1.15rem; }
        @media (max-width: 700px) {
          .hero { padding:22px 20px; }
          [data-testid="stColumn"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"] { padding:7px; }
        }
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


def authenticate_member(member_code):
    normalized_code = member_code.strip().upper()
    if not normalized_code:
        return None
    with connect() as db:
        row = db.execute(
            """SELECT id,member_code,full_name,email,role,member_type
               FROM users WHERE UPPER(member_code)=? AND is_active=1""",
            (normalized_code,),
        ).fetchone()
    return dict(row) if row else None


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
        user_columns = {
            row["name"] for row in db.execute("PRAGMA table_info(users)").fetchall()
        }
        if "password_hash" in user_columns:
            db.execute("UPDATE users SET is_active=0")
            db.execute("ALTER TABLE users DROP COLUMN password_hash")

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

        try:
            admin_code = st.secrets.get("LIBRARY_ADMIN_CODE", "")
        except StreamlitSecretNotFoundError:
            admin_code = os.environ.get("LIBRARY_ADMIN_CODE", "")
        demo_admin_enabled = os.environ.get("LIBRARY_DEMO_MODE", "").strip() == "1"
        seed_demo_users(
            db,
            include_demo_admin=demo_admin_enabled,
            admin_code=admin_code,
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


def authentication_page():
    st.markdown(
        '<div class="hero">'
        
        
        '<small>THƯ VIỆN KHOA KH&CNGD</small>'
        '<h1>Không gian tri thức dành cho người học</h1>'
        '<p>Nhập mã đã có trong danh sách của khoa để tiếp tục.</p></div>',
        unsafe_allow_html=True,
    )
    _, form_column, _ = st.columns([1, 1.5, 1])
    with form_column:
        st.subheader("Đăng nhập thư viện")
        with st.form("login_form"):
            member_code = st.text_input(
                "Mã số sinh viên / mã cán bộ",
                placeholder="Nhập MSSV hoặc MCB",
            )
            submitted = st.form_submit_button(
                "Đăng nhập", type="primary", use_container_width=True
            )
        if submitted:
            user = authenticate_member(member_code)
            if user:
                st.session_state.user_id = user["id"]
                st.rerun()
            st.error("Mã số không thuộc danh sách của khoa KH&CNGD")


def list_categories_with_counts():
    with connect() as db:
        rows = db.execute(
            """SELECT c.id,c.name,COUNT(b.id) AS book_count
               FROM categories c
               LEFT JOIN books b ON b.category_id=c.id AND b.is_active=1
               GROUP BY c.id,c.name ORDER BY c.name"""
        ).fetchall()
    return [dict(row) for row in rows]


def search_books(search="", category_id=None, availability="all"):
    sql = """SELECT b.*,c.name AS category_name FROM books b
             JOIN categories c ON c.id=b.category_id WHERE b.is_active=1"""
    params = []
    search = search.strip()
    if search:
        sql += " AND (b.title LIKE ? OR b.author LIKE ? OR b.book_code LIKE ?)"
        params.extend([f"%{search}%"] * 3)
    if category_id is not None:
        sql += " AND b.category_id=?"
        params.append(category_id)
    if availability == "available":
        sql += " AND b.available_copies>0"
    elif availability == "unavailable":
        sql += " AND b.available_copies=0"
    sql += " ORDER BY b.title"
    with connect() as db:
        rows = db.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


def create_borrow_request(user_id, book_ids):
    if not isinstance(book_ids, (list, tuple, set)):
        raise ValueError("Danh sách sách không hợp lệ.")
    book_ids = list(dict.fromkeys(book_ids))
    if not 1 <= len(book_ids) <= 3:
        raise ValueError("Mỗi phiếu mượn phải có từ 1 đến 3 cuốn khác nhau.")
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        user = db.execute(
            "SELECT role,is_active FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if not user or not user["is_active"] or user["role"] != "reader":
            raise ValueError("Tài khoản này không có quyền đăng ký mượn sách.")
        for book_id in book_ids:
            book = db.execute(
                "SELECT available_copies,is_active FROM books WHERE id=?", (book_id,)
            ).fetchone()
            if not book or not book["is_active"] or book["available_copies"] < 1:
                raise ValueError("Có sách không còn khả dụng; hãy tải lại danh sách.")
        cursor = db.execute(
            "INSERT INTO borrow_records(user_id,status,requested_at) VALUES(?,'requested',?)",
            (user_id, datetime.now().isoformat(timespec="seconds")),
        )
        for book_id in book_ids:
            db.execute(
                "INSERT INTO borrow_details(borrow_record_id,book_id) VALUES(?,?)",
                (cursor.lastrowid, book_id),
            )
        return cursor.lastrowid


def catalog_page(user):
    st.markdown(
        '<div class="hero">'
        
        
        '<small>TRUNG TÂM HỌC LIỆU · KH&CNGD</small>'
        '<h1>Khám phá tri thức phục vụ học tập</h1>'
        '<p>Tài liệu về Công nghệ giáo dục, Quản lý giáo dục, Tâm lý học và Phương pháp giảng dạy.</p></div>',
        unsafe_allow_html=True,
    )
    categories = list_categories_with_counts()
    category_by_id = {category["id"]: category for category in categories}
    total_titles = sum(category["book_count"] for category in categories)
    category_options = [None] + [category["id"] for category in categories]
    with st.sidebar:
        st.subheader("Mục lục chuyên ngành")
        category_id = st.radio(
            "Danh mục",
            category_options,
            format_func=lambda selected: (
                f"Tất cả đầu sách ({total_titles})"
                if selected is None
                else f"{category_by_id[selected]['name']} ({category_by_id[selected]['book_count']})"
            ),
            key="catalog_category",
            label_visibility="collapsed",
        )
    search_col, availability_col = st.columns([4, 1])
    search = search_col.text_input(
        "Tìm kiếm sách",
        placeholder="Nhập tên sách, tác giả hoặc mã sách...",
        key="catalog_search",
    )
    availability_label = availability_col.selectbox(
        "Tình trạng kho",
        ["Tất cả", "Còn sách", "Hết sách"],
        key="catalog_availability",
    )
    availability = {
        "Tất cả": "all",
        "Còn sách": "available",
        "Hết sách": "unavailable",
    }[availability_label]
    books = search_books(search, category_id, availability)
    st.subheader(f"Danh sách sách · {len(books)} đầu sách")

    selected_ids = set(st.session_state.get("selected_book_ids", []))
    if user and user["role"] == "reader" and selected_ids:
        st.info(f"Đã chọn {len(selected_ids)} cuốn (tối đa 3 cuốn mỗi phiếu).")
        submit_col, clear_col = st.columns([1, 5])
        if submit_col.button("Gửi phiếu đăng ký mượn", type="primary"):
            try:
                create_borrow_request(user["id"], sorted(selected_ids))
                st.session_state.selected_book_ids = []
                st.success("Đã gửi phiếu đăng ký mượn.")
                st.rerun()
            except ValueError as error:
                st.error(str(error))
        if clear_col.button("Xóa lựa chọn"):
            st.session_state.selected_book_ids = []
            st.rerun()

    if not books:
        st.info("Không tìm thấy đầu sách phù hợp với tiêu chí đã chọn.")
        return
    columns = st.columns(3)
    for index, book in enumerate(books):
        with columns[index % len(columns)]:
            with st.container(border=True):
                if book["cover_image_url"]:
                    st.image(book["cover_image_url"], use_container_width=True)
                else:
                    st.markdown(
                        '<div style="height:150px;display:grid;place-items:center;'
                        'background:linear-gradient(135deg,#FDE047,#F9A8D4);border-radius:16px;'
                        'font-size:52px">📖</div>',
                        unsafe_allow_html=True,
                    )
                st.caption(f"{book['category_name']}")
                st.subheader(book["title"])
                st.write(f"**Tác giả:** {book['author']}")
                st.write(
                    f"**Còn trong kho:** {book['available_copies']} / {book['total_copies']}"
                )
                with st.expander("Xem chi tiết"):
                    st.write(f"**Mã sách:** {book['book_code']}")
                    if book["isbn"]:
                        st.write(f"**ISBN:** {book['isbn']}")
                    if book["publisher"]:
                        st.write(f"**Nhà xuất bản:** {book['publisher']}")
                    if book["published_year"]:
                        st.write(f"**Năm xuất bản:** {book['published_year']}")
                    st.write(book["description"] or "Chưa có mô tả cho đầu sách này.")
                if user and user["role"] == "reader":
                    if book["available_copies"] < 1:
                        st.button("Đã hết sách", key=f"borrow_{book['id']}", disabled=True)
                    else:
                        is_selected = book["id"] in selected_ids
                        if st.button(
                            "Bỏ khỏi phiếu" if is_selected else "Đăng ký mượn",
                            key=f"borrow_{book['id']}",
                        ):
                            if is_selected:
                                selected_ids.remove(book["id"])
                            elif len(selected_ids) >= 3:
                                st.warning("Mỗi phiếu mượn tối đa 3 cuốn.")
                            else:
                                selected_ids.add(book["id"])
                            st.session_state.selected_book_ids = sorted(selected_ids)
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
    labels = ["Tổng đầu sách", "Đang mượn", "Phiếu quá hạn", "Chờ duyệt"]
    for col, label, value in zip(cols, labels, metrics):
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
    user = get_user()
    if not user:
        authentication_page()
        return

    staff = user and user["role"] in ("admin", "librarian")
    with st.sidebar:
        st.title("Thư viện KH&CNGD")
        role_labels = {"admin": "Quản trị viên", "librarian": "Thủ thư", "reader": "Độc giả"}
        display_name = html.escape(user["full_name"])
        display_code = html.escape(user["member_code"])
        display_role = html.escape(role_labels.get(user["role"], user["role"]))
        st.markdown(
            '<div class="sidebar-welcome">'
            f'Xin chào, {display_name}'
            f'<span class="sidebar-member">{display_code} · {display_role}</span>'
            '</div>',
            unsafe_allow_html=True,
        )
        if st.button("Đăng xuất", use_container_width=True):
            st.session_state.pop("user_id", None)
            st.session_state.pop("app_navigation", None)
            st.session_state.pop("selected_book_ids", None)
            st.rerun()
        st.divider()
        if staff:
            pages = ["Trang quản trị", "Quản lý kho", "Phiếu mượn"]
        else:
            pages = ["Thư viện", "Lịch sử mượn"]
        page = st.radio("Điều hướng", pages, key="app_navigation")

    st.title("📚 Thư viện Khoa Khoa học và Công nghệ Giáo dục")
    if page == "Thư viện":
        catalog_page(user)
    elif page == "Lịch sử mượn":
        circulation_page(user)
    elif page == "Trang quản trị":
        dashboard_page()
        st.subheader("Phiếu mượn và trả")
        circulation_page(user)
    elif page == "Quản lý kho":
        book_management_page()
    elif page == "Phiếu mượn":
        circulation_page(user)


if __name__ == "__main__":
    try:
        main()
    except (sqlite3.Error, ValueError) as error:
        st.error(f"Không thể hoàn tất thao tác: {error}")
