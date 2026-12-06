import os
from pathlib import Path


DEMO_USERS = (
    {
        "member_code": "20210001",
        "full_name": "Nguyễn Minh Anh",
        "email": "sinhvien-demo@khcngd.example",
        "role": "reader",
        "member_type": "student",
    },
    {
        "member_code": "GV001",
        "full_name": "Trần Thu Hà",
        "email": "giangvien-demo@khcngd.example",
        "role": "reader",
        "member_type": "lecturer",
    },
)

DEMO_ADMIN = {
    "member_code": "ADMIN01",
    "full_name": "Thủ thư thử nghiệm",
    "email": "thuthu-demo@khcngd.example",
    "role": "admin",
    "member_type": "staff",
}


def _upsert_user(db, user):
    existing = db.execute(
        "SELECT id FROM users WHERE member_code=? OR email=?",
        (user["member_code"], user["email"]),
    ).fetchall()
    if len(existing) > 1:
        raise ValueError("Dữ liệu mẫu trùng với nhiều tài khoản trong bảng users.")
    if existing:
        db.execute(
            """UPDATE users SET member_code=:member_code,full_name=:full_name,
               email=:email,role=:role,member_type=:member_type,is_active=1
               WHERE id=:id""",
            {**user, "id": existing[0]["id"]},
        )
        return
    db.execute(
        """INSERT INTO users(member_code,full_name,email,role,member_type)
           VALUES(:member_code,:full_name,:email,:role,:member_type)""",
        user,
    )


def seed_demo_users(db, include_demo_admin=False, admin_code=""):
    for user in DEMO_USERS:
        _upsert_user(db, user)

    normalized_admin_code = admin_code.strip().upper()
    demo_codes = {
        user["member_code"] for user in DEMO_USERS + (DEMO_ADMIN,)
    }
    if normalized_admin_code and normalized_admin_code in demo_codes:
        raise ValueError("Mã thủ thư cấu hình không được trùng mã mẫu của độc giả.")

    if include_demo_admin:
        _upsert_user(db, DEMO_ADMIN)
    if normalized_admin_code:
        admin = {
            "member_code": normalized_admin_code,
            "full_name": "Thủ thư KH&CNGD",
            "email": "thuthu@khcngd.edu.vn",
            "role": "admin",
            "member_type": "staff",
        }
        _upsert_user(db, admin)


if __name__ == "__main__":
    os.environ["LIBRARY_DEMO_MODE"] = "1"
    import streamlit_app

    streamlit_app.DB_PATH = Path(
        os.environ.get(
            "LIBRARY_DB_PATH",
            Path(__file__).resolve().parent / "streamlit_library.db",
        )
    )
    streamlit_app.initialize()
    print("Đã tạo dữ liệu mẫu: ADMIN01, 20210001 và GV001.")
