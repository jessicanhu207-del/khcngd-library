import os
from pathlib import Path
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
