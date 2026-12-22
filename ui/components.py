import html
import io
from datetime import datetime

import qrcode
import streamlit as st

from config import FINE_PER_DAY, bank_qr_settings
from database import read_frame
from services.books import book_cover_data_uri, recommendation_books, save_book_review
from services.loans import due_soon_loans, request_loan
from services.payments import create_fine_payment, student_fines, vietqr_payload


def show_due_reminders(user_email: str) -> None:
    """Hiển thị cảnh báo sách sắp đến hạn hoặc đã quá hạn của sinh viên."""
    df = due_soon_loans(user_email, days=3)
    if df is None or df.empty:
        return

    today_str = datetime.now().strftime("%Y-%m-%d")
    lines = []
    for _, row in df.iterrows():
        due_str = str(row.get("due_date") or "")[:10]
        title = html.escape(str(row.get("title") or ""))
        if due_str and due_str < today_str:
            lines.append(f"• <b>{title}</b>: đã quá hạn (hạn {due_str})")
        else:
            lines.append(f"• <b>{title}</b>: sắp đến hạn (hạn {due_str})")

    st.markdown(
        f'<div class="reminder-box"><b>Nhắc hạn trả sách:</b><br>{"<br>".join(lines)}</div>',
        unsafe_allow_html=True,
    )


def show_book_detail(book_row: dict, user_email: str, reviewer_name: str = "") -> None:
    """Hiển thị thông tin chi tiết sách, nút mượn và khu vực đánh giá."""
    book_id = book_row["book_id"]
    title = book_row["title"]
    author = book_row["author"]
    category = book_row.get("category", "")
    available = int(book_row.get("available", 0))

    col_img, col_info = st.columns([1, 2])
    with col_img:
        cover_uri = book_cover_data_uri(title, author, category)
        st.image(cover_uri, use_container_width=True)

    with col_info:
        st.subheader(title)
        st.write(f"**Tác giả:** {author}")
        st.write(f"**Thể loại:** {category}")
        if book_row.get("publisher"):
            st.write(f"**Nhà xuất bản:** {book_row['publisher']} ({book_row.get('publish_year') or 'N/A'})")
        if book_row.get("location"):
            st.write(f"**Vị trí kệ:** {book_row['location']}")
        st.write(f"**Số bản có thể mượn:** {available} / {book_row.get('quantity', available)}")
        if book_row.get("description"):
            st.write(book_row["description"])

        if st.button("Đăng ký mượn sách", key=f"borrow_detail_{book_id}", disabled=available <= 0):
            ok, msg = request_loan(user_email, book_id)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    st.divider()
    st.markdown("### Đánh giá từ bạn đọc")
    reviews = read_frame(
        """
        SELECT reviewer_name, rating, comment, created_at
        FROM BookReviews
        WHERE book_id = ?
        ORDER BY review_id DESC
        """,
        (book_id,),
    )
    if reviews.empty:
        st.caption("Chưa có đánh giá nào cho cuốn sách này.")
    else:
        for _, rev in reviews.iterrows():
            stars = "★" * int(rev["rating"] or 0) + "☆" * max(0, 5 - int(rev["rating"] or 0))
            st.write(f"**{rev['reviewer_name']}** · {stars} · *{rev['created_at']}*")
            if rev["comment"]:
                st.write(rev["comment"])

    with st.form(f"review_form_{book_id}"):
        name_input = st.text_input("Tên hiển thị", value=reviewer_name or user_email.split("@")[0])
        rating = st.slider("Số sao", min_value=1, max_value=5, value=5)
        comment = st.text_area("Nhận xét của bạn")
        submitted = st.form_submit_button("Gửi đánh giá")
        if submitted:
            save_book_review(book_id, name_input or "Sinh viên", rating, comment)
            st.success("Đã lưu đánh giá.")
            st.rerun()


def render_fine_payment(user_email: str) -> None:
    """Hiển thị danh sách tiền phạt quá hạn, mã VietQR và tạo phiếu thanh toán."""
    fines_df = student_fines(user_email)
    if fines_df is None or fines_df.empty:
        st.info("Bạn hiện không có khoản phạt quá hạn nào.")
        return

    st.dataframe(
        fines_df[["loan_id", "title", "due_date", "status", "overdue_days", "calculated_fine"]],
        use_container_width=True,
        hide_index=True,
    )

    total_fine = int(fines_df["calculated_fine"].sum())
    st.metric("Tổng tiền phạt ước tính", f"{total_fine:,} VNĐ".replace(",", "."))

    loan_options = {
        f"#{int(r['loan_id'])} - {r['title']} ({int(r['calculated_fine']):,}đ)": int(r["loan_id"])
        for _, r in fines_df.iterrows()
        if int(r["calculated_fine"]) > 0
    }
    if not loan_options:
        return

    selected_label = st.selectbox("Chọn phiếu mượn cần thanh toán", list(loan_options.keys()))
    selected_loan_id = loan_options[selected_label]
    selected_amount = int(
        fines_df.loc[fines_df["loan_id"] == selected_loan_id, "calculated_fine"].iloc[0]
    )

    bank = bank_qr_settings()
    add_info = f"PHAT LOAN {selected_loan_id}"
    if bank["bin"] and bank["account"]:
        payload = vietqr_payload(bank["bin"], bank["account"], selected_amount, add_info)
        qr_img = qrcode.make(payload)
        buf = io.BytesIO()
        qr_img.save(buf, format="PNG")
        st.image(
            buf.getvalue(),
            caption=f"Quét VietQR · {bank.get('account_name') or bank['account']} · {selected_amount:,}đ".replace(",", "."),
            width=240,
        )
    else:
        st.caption(f"Mức phạt áp dụng: {FINE_PER_DAY:,}đ/ngày. Chưa cấu hình BANK_BIN / BANK_ACCOUNT để sinh VietQR.".replace(",", "."))

    note = st.text_input("Ghi chú chuyển khoản (tùy chọn)", key=f"pay_note_{selected_loan_id}")
    if st.button("Xác nhận đã chuyển khoản / Tạo phiếu thanh toán", key=f"pay_btn_{selected_loan_id}"):
        ok, msg, _ = create_fine_payment(user_email, selected_loan_id, selected_amount, note)
        if ok:
            st.success(msg)
            st.rerun()
        else:
            st.error(msg)


def render_book_cards(books_df, user_email: str, cols_per_row: int = 3, show_recs: bool = False) -> None:
    """Hiển thị lưới thẻ sách và (tùy chọn) khu vực gợi ý sách."""
    if show_recs:
        recs = recommendation_books(user_email, limit=cols_per_row)
        if recs is not None and not recs.empty:
            st.markdown("### Gợi ý cho bạn")
            rec_cols = st.columns(cols_per_row)
            for idx, (_, row) in enumerate(recs.iterrows()):
                with rec_cols[idx % cols_per_row]:
                    st.markdown(
                        f'<div class="book-card"><div class="book-title">{html.escape(str(row["title"]))}</div>'
                        f'<div class="book-meta">{html.escape(str(row["author"]))}</div></div>',
                        unsafe_allow_html=True,
                    )

    if books_df is None or books_df.empty:
        st.info("Không tìm thấy cuốn sách nào phù hợp.")
        return

    rows = [r for _, r in books_df.iterrows()]
    for start in range(0, len(rows), cols_per_row):
        cols = st.columns(cols_per_row)
        for offset, row in enumerate(rows[start : start + cols_per_row]):
            with cols[offset]:
                avail = int(row.get("available", 0))
                badge_cls = "badge-ok" if avail > 0 else "badge-danger"
                badge_txt = f"Còn {avail} bản" if avail > 0 else "Hết sách"
                cover = book_cover_data_uri(row["title"], row["author"], row.get("category", ""))

                st.markdown(
                    f"""
                    <div class="book-card">
                        <img class="book-cover" src="{cover}" alt="{html.escape(str(row['title']))}" />
                        <span class="badge {badge_cls}">{badge_txt}</span>
                        <span class="badge">{html.escape(str(row.get('category', '')))}</span>
                        <div class="book-title">{html.escape(str(row['title']))}</div>
                        <div class="book-meta">{html.escape(str(row['author']))}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Chi tiết", key=f"detail_{row['book_id']}", use_container_width=True):
                        st.session_state["selected_book_id"] = row["book_id"]
                        st.rerun()
                with c2:
                    if st.button(
                        "Mượn",
                        key=f"borrow_{row['book_id']}",
                        disabled=avail <= 0,
                        use_container_width=True,
                    ):
                        ok, msg = request_loan(user_email, row["book_id"])
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
