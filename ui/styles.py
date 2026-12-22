import streamlit as st


def status_cell_style(value: str) -> str:
    """Trả về chuỗi CSS tô màu ô trạng thái trong bảng dữ liệu (pandas Styler)."""
    text = str(value or "").strip().lower()
    if text in ("đang mượn", "approved", "đã duyệt", "đã thanh toán", "paid", "đã trả", "returned"):
        return "background-color: #dcfce7; color: #166534; font-weight: 600;"
    if text in ("chờ duyệt", "pending", "chờ xác nhận"):
        return "background-color: #fef9c3; color: #854d0e; font-weight: 600;"
    if text in ("quá hạn", "overdue", "từ chối", "rejected"):
        return "background-color: #fee2e2; color: #991b1b; font-weight: 600;"
    if text in ("đã hủy", "cancelled"):
        return "background-color: #f3f4f6; color: #4b5563; font-weight: 600;"
    return ""


def apply_styles() -> None:
    """Áp dụng toàn bộ CSS tùy chỉnh cho giao diện Thư viện KH&CNGD."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1200px;
        }
        .book-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 12px;
            padding: 14px;
            margin-bottom: 12px;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }
        .book-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 14px rgba(0, 0, 0, 0.08);
        }
        .book-cover {
            width: 100%;
            border-radius: 8px;
            margin-bottom: 10px;
            object-fit: cover;
        }
        .book-title {
            font-size: 1rem;
            font-weight: 700;
            color: #111827;
            margin: 0 0 4px 0;
            line-height: 1.35;
        }
        .book-meta {
            font-size: 0.85rem;
            color: #4b5563;
            margin: 0 0 6px 0;
        }
        .badge {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            background: #eff6ff;
            color: #1d4ed8;
            margin-right: 4px;
        }
        .badge-ok { background: #dcfce7; color: #166534; }
        .badge-warn { background: #fef9c3; color: #854d0e; }
        .badge-danger { background: #fee2e2; color: #991b1b; }
        .reminder-box {
            background: #fffbeb;
            border-left: 4px solid #f59e0b;
            border-radius: 6px;
            padding: 10px 14px;
            margin-bottom: 12px;
            color: #78350f;
            font-size: 0.9rem;
        }
        div.stButton > button {
            border-radius: 8px;
            font-weight: 600;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
