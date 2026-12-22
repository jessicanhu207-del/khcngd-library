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


def configured_admin_access_code():
  environment_code = os.environ.get("ADMIN_ACCESS_CODE", "").strip()
  if environment_code:
    return environment_code
  try:
    return str(st.secrets.get("ADMIN_ACCESS_CODE", "")).strip()
  except StreamlitSecretNotFoundError:
    return ""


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
        "bin": (
            str(
                st.secrets.get("BANK_BIN", environment_settings["bin"])
            ).strip()
        ),
        "account": (
            str(
                st.secrets.get("BANK_ACCOUNT", environment_settings["account"])
            ).strip()
        ),
        "account_name": (
            str(
                st.secrets.get(
                    "BANK_ACCOUNT_NAME", environment_settings["account_name"]
                )
            ).strip()
        ),
    }
  except StreamlitSecretNotFoundError:
    return environment_settings
