import streamlit as st

from config import ADMIN_EMAIL, CATEGORIES, configured_admin_access_code
from database import get_connection, read_frame
from services.auth import register_user, valid_student_email
from services.books import book_availability_frame
from services.loans import cancel_loan, display_status, update_loan_status
from ui.components import (
    render_book_cards,
    render_fine_payment,
    show_book_detail,
    show_due_reminders,
)
from ui.styles import status_cell_style


def login_screen() -> None:
    """Màn hình đăng nhập sinh viên HUST hoặc quản trị viên thư viện."""
    st.title("Thư viện Khoa Khoa học và Công nghệ Giáo dục")
    st.caption("Đăng nhập bằng email sinh viên `@sis.hust.edu.vn` hoặc tài khoản quản trị.")

    tab_student, tab_admin = st.tabs(["Sinh viên", "Quản trị viên"])

    with tab_student:
        with st.form("student_login_form"):
            email = st.text_input("Email sinh viên HUST", placeholder="ten.bk25xxxxx@sis.hust.edu.vn")
            name = st.text_input("Họ và tên", placeholder="Nguyễn Văn A")
            student_id = st.text_input("MSSV", placeholder="2025xxxxxx")
            submitted = st.form_submit_button("Đăng nhập")

            if submitted:
                if not valid_student_email(email):
                    st.error("Vui lòng nhập email sinh viên hợp lệ có đuôi @sis.hust.edu.vn.")
                else:
                    user = register_user(email=email, name=name, student_id=student_id)
                    st.session_state["user"] = user
                    st.session_state["page"] = "library"
                    st.rerun()

    with tab_admin:
        with st.form("admin_login_form"):
            email = st.text_input("Email quản trị", value=ADMIN_EMAIL)
            access_code = st.text_input("Mã truy cập quản trị", type="password")
            submitted = st.form_submit_button("Đăng nhập Admin")

            if submitted:
                expected_code = configured_admin_access_code()
                if email.strip().lower() != ADMIN_EMAIL.lower():
                    st.error("Email không khớp với tài khoản quản trị viên.")
                elif expected_code and access_code.strip() != expected_code:
                    st.error("Mã truy cập quản trị không chính xác.")
                else:
                    user = register_user(email=email, name="Quản trị viên Thư viện")
                    user["role"] = "admin"
                    st.session_state["user"] = user
                    st.session_state["page"] = "admin_loans"
                    st.rerun()


def student_library(user: dict) -> None:
    """Trang tra cứu, gợi ý và đăng ký mượn sách cho sinh viên."""
    user_email = user["email"]
    show_due_reminders(user_email)

    selected_book_id = st.session_state.get("selected_book_id")
    books_df = book_availability_frame()

    if selected_book_id:
        if st.button("← Quay lại danh sách sách"):
            st.session_state.pop("selected_book_id", None)
            st.rerun()

        matched = books_df[books_df["book_id"] == selected_book_id]
        if not matched.empty:
            show_book_detail(matched.iloc[0].to_dict(), user_email, reviewer_name=user.get("name", ""))
            return
        st.session_state.pop("selected_book_id", None)

    st.subheader("Danh mục sách")
    col_q, col_cat = st.columns([2, 1])
    with col_q:
        keyword = st.text_input("Tìm kiếm theo tên sách hoặc tác giả", placeholder="Nhập từ khóa...")
    with col_cat:
        category_options = ["Tất cả"] + sorted(
            set(CATEGORIES) | set(books_df["category"].dropna().astype(str).tolist())
        )
        selected_cat = st.selectbox("Thể loại", category_options)

    filtered = books_df.copy()
    if keyword.strip():
        kw = keyword.strip().lower()
        filtered = filtered[
            filtered["title"].fillna("").str.lower().str.contains(kw)
            | filtered["author"].fillna("").str.lower().str.contains(kw)
        ]
    if selected_cat != "Tất cả":
        filtered = filtered[filtered["category"] == selected_cat]

    render_book_cards(filtered, user_email=user_email, cols_per_row=3, show_recs=True)


def student_history(user: dict) -> None:
    """Trang lịch sử mượn sách, hủy yêu cầu chờ duyệt và thanh toán tiền phạt."""
    user_email = user["email"]
    show_due_reminders(user_email)

    st.subheader("Lịch sử mượn sách")
    loans_df = read_frame(
        """
        SELECT
            l.loan_id,
            b.title,
            b.author,
            l.borrow_date,
            l.due_date,
            l.return_date,
            l.status,
            l.fine_amount
        FROM Loans l
        JOIN Books b ON b.book_id = l.book_id
        WHERE LOWER(l.user_email) = LOWER(?)
        ORDER BY l.loan_id DESC
        """,
        (user_email,),
    )

    if loans_df.empty:
        st.info("Bạn chưa có phiếu mượn sách nào.")
    else:
        view_df = loans_df.copy()
        view_df["Trạng thái"] = view_df["status"].apply(display_status)
        styled = view_df[["loan_id", "title", "borrow_date", "due_date", "return_date", "Trạng thái", "fine_amount"]].style.map(
            status_cell_style, subset=["Trạng thái"]
        )
        st.dataframe(styled, use_container_width=True, hide_index=True)

        pending_ids = loans_df[loans_df["status"] == "Pending"]["loan_id"].tolist()
        if pending_ids:
            col_id, col_btn = st.columns([2, 1])
            with col_id:
                loan_to_cancel = st.selectbox("Chọn phiếu chờ duyệt để hủy", pending_ids)
            with col_btn:
                if st.button("Hủy yêu cầu", use_container_width=True):
                    ok, msg = cancel_loan(int(loan_to_cancel), user_email)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    st.divider()
    st.subheader("Thanh toán tiền phạt quá hạn")
    render_fine_payment(user_email)


def admin_loans_page() -> None:
    """Trang quản trị duyệt, từ chối, đánh dấu trả sách và quá hạn."""
    st.subheader("Quản lý phiếu mượn")
    loans_df = read_frame(
        """
        SELECT
            l.loan_id,
            l.user_email,
            b.title,
            l.borrow_date,
            l.due_date,
            l.return_date,
            l.status,
            l.fine_amount
        FROM Loans l
        JOIN Books b ON b.book_id = l.book_id
        ORDER BY l.loan_id DESC
        """
    )

    if loans_df.empty:
        st.info("Chưa có phiếu mượn nào trong hệ thống.")
        return

    view_df = loans_df.copy()
    view_df["Trạng thái"] = view_df["status"].apply(display_status)
    st.dataframe(
        view_df[["loan_id", "user_email", "title", "borrow_date", "due_date", "return_date", "Trạng thái", "fine_amount"]].style.map(
            status_cell_style, subset=["Trạng thái"]
        ),
        use_container_width=True,
        hide_index=True,
    )

    col_id, col_status, col_btn = st.columns([1, 2, 1])
    with col_id:
        loan_id = st.selectbox("Mã phiếu", loans_df["loan_id"].tolist())
    with col_status:
        new_status = st.selectbox("Trạng thái mới", ["Approved", "Returned", "Rejected", "Overdue"])
    with col_btn:
        if st.button("Cập nhật", use_container_width=True):
            ok, msg = update_loan_status(int(loan_id), new_status)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)


def admin_books_page() -> None:
    """Trang quản trị thêm đầu sách mới và xem tồn kho."""
    st.subheader("Quản lý danh mục sách")
    with st.form("add_book_form"):
        c1, c2 = st.columns(2)
        with c1:
            book_id = st.text_input("Mã sách (book_id)", placeholder="BK001")
            title = st.text_input("Tên sách")
            author = st.text_input("Tác giả")
        with c2:
            category = st.selectbox("Thể loại", CATEGORIES)
            quantity = st.number_input("Số lượng bản", min_value=1, max_value=500, value=3)
            location = st.text_input("Vị trí kệ", placeholder="Kệ A2")
        description = st.text_area("Mô tả ngắn")
        submitted = st.form_submit_button("Thêm sách")

        if submitted:
            if not book_id.strip() or not title.strip() or not author.strip():
                st.error("Vui lòng nhập đầy đủ mã sách, tên sách và tác giả.")
            else:
                with get_connection() as connection:
                    connection.execute(
                        """
                        INSERT OR REPLACE INTO Books (book_id, title, author, category, quantity, description, location)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            book_id.strip(),
                            title.strip(),
                            author.strip(),
                            category,
                            int(quantity),
                            description.strip(),
                            location.strip(),
                        ),
                    )
                st.success(f"Đã lưu sách '{title.strip()}'.")
                st.rerun()

    st.dataframe(book_availability_frame(), use_container_width=True, hide_index=True)


def admin_payments_page() -> None:
    """Trang quản trị xác nhận thanh toán tiền phạt của sinh viên."""
    st.subheader("Quản lý thanh toán tiền phạt")
    payments_df = read_frame(
        """
        SELECT payment_id, payment_code, user_email, loan_id, amount, status, note, created_at
        FROM Payments
        ORDER BY payment_id DESC
        """
    )

    if payments_df.empty:
        st.info("Chưa có giao dịch thanh toán tiền phạt nào.")
        return

    st.dataframe(payments_df, use_container_width=True, hide_index=True)

    pending_df = payments_df[payments_df["status"] == "Pending"]
    if pending_df.empty:
        return

    payment_id = st.selectbox("Chọn phiếu thanh toán chờ xác nhận", pending_df["payment_id"].tolist())
    if st.button("Xác nhận đã thanh toán"):
        with get_connection() as connection:
            row = connection.execute(
                "SELECT loan_id FROM Payments WHERE payment_id = ?",
                (int(payment_id),),
            ).fetchone()
            connection.execute(
                "UPDATE Payments SET status = 'Paid' WHERE payment_id = ?",
                (int(payment_id),),
            )
            if row:
                connection.execute(
                    "UPDATE Loans SET fine_amount = 0 WHERE loan_id = ?",
                    (row["loan_id"],),
                )
        st.success("Đã xác nhận thanh toán và cập nhật tiền phạt.")
        st.rerun()
