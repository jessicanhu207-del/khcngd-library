import streamlit as st

from config import ADMIN_EMAIL
from database import initialize_database
from ui.pages import (
    admin_books_page,
    admin_loans_page,
    admin_payments_page,
    login_screen,
    student_history,
    student_library,
)
from ui.styles import apply_styles

st.set_page_config(
    page_title="Thư viện KH&CNGD",
    page_icon="📚",
    layout="wide",
)

apply_styles()
initialize_database()

user = st.session_state.get("user")
if not user:
    login_screen()
    st.stop()

role = user.get("role", "student")
is_admin = role == "admin" or str(user.get("email", "")).lower() == ADMIN_EMAIL.lower()

with st.sidebar:
    st.markdown(f"**{user.get('name') or user.get('email')}**")
    st.caption(user.get("email", ""))

    if is_admin:
        nav_options = {
            "admin_loans": "Quản lý phiếu mượn",
            "admin_books": "Quản lý sách",
            "admin_payments": "Thanh toán phạt",
        }
    else:
        nav_options = {
            "library": "Danh mục sách",
            "history": "Lịch sử & Phạt",
        }

    default_page = st.session_state.get("page")
    if default_page not in nav_options:
        default_page = next(iter(nav_options))

    selected_page = st.radio(
        "Điều hướng",
        options=list(nav_options.keys()),
        index=list(nav_options.keys()).index(default_page),
        format_func=lambda key: nav_options[key],
    )
    st.session_state["page"] = selected_page

    if st.button("Đăng xuất", use_container_width=True):
        st.session_state.clear()
        st.rerun()

if is_admin:
    if selected_page == "admin_books":
        admin_books_page()
    elif selected_page == "admin_payments":
        admin_payments_page()
    else:
        admin_loans_page()
else:
    if selected_page == "history":
        student_history(user)
    else:
        student_library(user)
