import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import streamlit_app


class CirculationWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path_patch = patch.object(
            streamlit_app, "DB_PATH", Path(self.temp_dir.name) / "library.db"
        )
        self.db_path_patch.start()
        self.environment_patch = patch.dict(os.environ, {}, clear=False)
        self.environment_patch.start()
        os.environ.pop("LIBRARY_ADMIN_CODE", None)
        os.environ.pop("LIBRARY_DEMO_MODE", None)
        os.environ.pop("LIBRARY_ADMIN_EMAIL", None)
        streamlit_app.initialize()
        with streamlit_app.connect() as db:
            cursor = db.execute(
                """INSERT INTO users(member_code,full_name,email,role,member_type)
                   VALUES('TEST-1','Test Reader','test@example.edu','reader','student')"""
            )
            self.user_id = cursor.lastrowid
            self.book = db.execute("SELECT id,available_copies FROM books LIMIT 1").fetchone()
            cursor = db.execute(
                """INSERT INTO borrow_records(user_id,status,requested_at)
                   VALUES(?,'requested',?)""",
                (self.user_id, datetime.now().isoformat(timespec="seconds")),
            )
            self.record_id = cursor.lastrowid
            db.execute(
                "INSERT INTO borrow_details(borrow_record_id,book_id) VALUES(?,?)",
                (self.record_id, self.book["id"]),
            )

    def tearDown(self):
        self.environment_patch.stop()
        self.db_path_patch.stop()
        self.temp_dir.cleanup()

    def test_approval_sets_fourteen_day_due_date_and_return_restores_stock(self):
        streamlit_app.approve_record(self.record_id)

        with streamlit_app.connect() as db:
            record = db.execute(
                "SELECT status,approved_at,due_at FROM borrow_records WHERE id=?",
                (self.record_id,),
            ).fetchone()
            book = db.execute(
                "SELECT available_copies FROM books WHERE id=?", (self.book["id"],)
            ).fetchone()
        self.assertEqual(record["status"], "borrowing")
        self.assertEqual(
            datetime.fromisoformat(record["due_at"]) - datetime.fromisoformat(record["approved_at"]),
            timedelta(days=14),
        )
        self.assertEqual(book["available_copies"], self.book["available_copies"] - 1)

        streamlit_app.return_record(self.record_id)
        with streamlit_app.connect() as db:
            record = db.execute(
                "SELECT status FROM borrow_records WHERE id=?", (self.record_id,)
            ).fetchone()
            book = db.execute(
                "SELECT available_copies FROM books WHERE id=?", (self.book["id"],)
            ).fetchone()
        self.assertEqual(record["status"], "returned")
        self.assertEqual(book["available_copies"], self.book["available_copies"])

    def test_approval_cannot_be_applied_twice(self):
        streamlit_app.approve_record(self.record_id)
        with self.assertRaises(ValueError):
            streamlit_app.approve_record(self.record_id)
        with streamlit_app.connect() as db:
            book = db.execute(
                "SELECT available_copies FROM books WHERE id=?", (self.book["id"],)
            ).fetchone()
        self.assertEqual(book["available_copies"], self.book["available_copies"] - 1)


class AuthenticationAndCatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path_patch = patch.object(
            streamlit_app, "DB_PATH", Path(self.temp_dir.name) / "library.db"
        )
        self.db_path_patch.start()
        self.environment_patch = patch.dict(os.environ, {}, clear=False)
        self.environment_patch.start()
        os.environ.pop("LIBRARY_ADMIN_CODE", None)
        os.environ.pop("LIBRARY_DEMO_MODE", None)
        os.environ.pop("LIBRARY_ADMIN_EMAIL", None)
        streamlit_app.initialize()

    def tearDown(self):
        self.environment_patch.stop()
        self.db_path_patch.stop()
        self.temp_dir.cleanup()

    def test_seeded_member_codes_authenticate_without_password(self):
        student = streamlit_app.authenticate_member(" 20210001 ")
        lecturer = streamlit_app.authenticate_member("gv001")

        self.assertEqual(student["role"], "reader")
        self.assertEqual(student["member_type"], "student")
        self.assertEqual(lecturer["role"], "reader")
        self.assertEqual(lecturer["member_type"], "lecturer")
        self.assertIsNone(streamlit_app.authenticate_member("UNKNOWN"))

    def test_demo_admin_is_opt_in_and_routes_as_staff(self):
        self.assertIsNone(streamlit_app.authenticate_member("ADMIN01"))
        with streamlit_app.connect() as db:
            streamlit_app.seed_demo_users(db, include_demo_admin=True)

        admin = streamlit_app.authenticate_member(" admin01 ")
        self.assertEqual(admin["role"], "admin")
        self.assertEqual(admin["member_type"], "staff")

    def test_configured_admin_code_can_be_rotated(self):
        with streamlit_app.connect() as db:
            streamlit_app.seed_demo_users(db, admin_code="CB-PRIVATE-OLD")
            streamlit_app.seed_demo_users(db, admin_code="CB-PRIVATE-NEW")

        self.assertIsNone(streamlit_app.authenticate_member("CB-PRIVATE-OLD"))
        self.assertEqual(
            streamlit_app.authenticate_member("CB-PRIVATE-NEW")["role"], "admin"
        )

    def test_configured_admin_code_cannot_use_public_demo_codes(self):
        with streamlit_app.connect() as db:
            with self.assertRaises(ValueError):
                streamlit_app.seed_demo_users(db, admin_code="ADMIN01")

    def test_legacy_password_accounts_are_deactivated_during_migration(self):
        with streamlit_app.connect() as db:
            db.execute(
                "ALTER TABLE users ADD COLUMN password_hash TEXT NOT NULL DEFAULT 'legacy-hash'"
            )
            db.execute(
                """INSERT INTO users(member_code,full_name,email,role,member_type,password_hash)
                   VALUES('OLD-SELF-REGISTERED','Old Account','old@example.edu',
                          'reader','student','legacy-hash')"""
            )
        streamlit_app.initialize()

        with streamlit_app.connect() as db:
            row = db.execute(
                "SELECT is_active FROM users WHERE member_code='OLD-SELF-REGISTERED'"
            ).fetchone()
            columns = {
                column["name"] for column in db.execute("PRAGMA table_info(users)")
            }
        self.assertEqual(row["is_active"], 0)
        self.assertNotIn("password_hash", columns)
        self.assertIsNone(streamlit_app.authenticate_member("OLD-SELF-REGISTERED"))

    def test_sidebar_catalog_counts_and_search_filter_books(self):
        categories = streamlit_app.list_categories_with_counts()
        technology = next(row for row in categories if row["name"] == "Công nghệ giáo dục")
        self.assertEqual(technology["book_count"], 2)

        results = streamlit_app.search_books("E-learning", technology["id"])
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["book_code"], "KHGD-CNGD-001")

    def test_borrow_request_enforces_three_book_limit(self):
        with streamlit_app.connect() as db:
            user_id = db.execute(
                """INSERT INTO users(member_code,full_name,email,role,member_type)
                   VALUES('SV-2','Reader Two','reader2@example.edu','reader','student')"""
            ).lastrowid
            book_ids = [
                row["id"] for row in db.execute("SELECT id FROM books ORDER BY id LIMIT 4")
            ]
        with self.assertRaises(ValueError):
            streamlit_app.create_borrow_request(user_id, book_ids)


class LoginPageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path_patch = patch.object(
            streamlit_app, "DB_PATH", Path(self.temp_dir.name) / "library.db"
        )
        self.db_path_patch.start()
        self.environment_patch = patch.dict(os.environ, {}, clear=False)
        self.environment_patch.start()
        os.environ.pop("LIBRARY_ADMIN_CODE", None)
        os.environ.pop("LIBRARY_DEMO_MODE", None)
        streamlit_app.initialize()

    def tearDown(self):
        self.environment_patch.stop()
        self.db_path_patch.stop()
        self.temp_dir.cleanup()

    def test_login_page_has_only_member_code_and_routes_seeded_reader(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(str(Path(streamlit_app.__file__))).run()
        self.assertEqual(len(app.text_input), 1)
        self.assertEqual(
            app.text_input[0].label, "Mã số sinh viên / mã cán bộ"
        )

        app.text_input[0].set_value("20210001")
        app.button[0].click().run()
        expected_user = streamlit_app.authenticate_member("20210001")
        self.assertEqual(app.session_state["user_id"], expected_user["id"])

    def test_login_page_shows_required_error_for_unknown_code(self):
        from streamlit.testing.v1 import AppTest

        app = AppTest.from_file(str(Path(streamlit_app.__file__))).run()
        app.text_input[0].set_value("NOT-IN-ROSTER")
        app.button[0].click().run()
        self.assertEqual(
            app.error[0].value,
            "Mã số không thuộc danh sách của khoa KH&CNGD",
        )


if __name__ == "__main__":
    unittest.main()
