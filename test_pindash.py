import unittest
import os
import sqlite3
import pathlib
from app import DatabaseService, ProxyEngine, ImageProcessor, get_appdata_dir

class TestPinDashEngines(unittest.TestCase):
    def setUp(self):
        # Create a temp DB inside test sandbox
        self.test_dir = pathlib.Path("./test_sandbox_run")
        self.test_dir.mkdir(exist_ok=True)
        self.test_db_path = self.test_dir / "test_data.db"

        self.db = DatabaseService(db_path=self.test_db_path)

    def tearDown(self):
        # Clean up test DB
        if self.test_db_path.exists():
            os.remove(self.test_db_path)
        if self.test_dir.exists():
            try:
                self.test_dir.rmdir()
            except Exception:
                pass

    def test_database_initialization(self):
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [t[0] for t in cursor.fetchall()]
        conn.close()

        self.assertIn("accounts", tables)
        self.assertIn("metrics", tables)

    def test_database_save_and_retrieve_account(self):
        email = "test@pindash.pro"
        self.db.save_account(
            email=email,
            password="secure_password_123",
            proxy="127.0.0.1:8080:usr:pwd",
            ai_key="sk-testkey",
            tg_token="bot_token",
            tg_chat_id="chat_id_1"
        )

        acc = self.db.get_account(email)
        self.assertIsNotNone(acc)
        self.assertEqual(acc["email"], email)
        self.assertEqual(acc["password"], "secure_password_123")
        self.assertEqual(acc["proxy"], "127.0.0.1:8080:usr:pwd")
        self.assertEqual(acc["ai_key"], "sk-testkey")

        # Test deletion
        self.db.delete_account(email)
        acc_deleted = self.db.get_account(email)
        self.assertIsNone(acc_deleted)

    def test_proxy_parser(self):
        proxy_plain = "192.168.1.1:8080"
        proxy_auth = "192.168.1.1:8080:user123:pass456"

        info_plain = ProxyEngine.parse_proxy_string(proxy_plain)
        self.assertEqual(info_plain["ip"], "192.168.1.1")
        self.assertEqual(info_plain["port"], 8080)
        self.assertIsNone(info_plain["user"])

        info_auth = ProxyEngine.parse_proxy_string(proxy_auth)
        self.assertEqual(info_auth["ip"], "192.168.1.1")
        self.assertEqual(info_auth["port"], 8080)
        self.assertEqual(info_auth["user"], "user123")
        self.assertEqual(info_auth["pass"], "pass456")

if __name__ == '__main__':
    unittest.main()
