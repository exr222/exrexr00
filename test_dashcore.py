#!/usr/bin/env python3
import os
import json
import unittest
import sqlite3
import subprocess

class TestDashCoreHybrid(unittest.TestCase):
    def setUp(self):
        self.config_path = "DashCore/config.json"
        self.db_path = "test_data.db"
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_config_integrity(self):
        """Verify that config.json contains required bilingual, schema, themes, and locator properties."""
        self.assertTrue(os.path.exists(self.config_path), "config.json does not exist!")
        with open(self.config_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Verify localization keys
        self.assertIn("localization", data)
        self.assertIn("en", data["localization"])
        self.assertIn("ar", data["localization"])
        self.assertIn("app_title", data["localization"]["en"])
        self.assertIn("app_title", data["localization"]["ar"])

        # Verify themes
        self.assertIn("themes", data)
        self.assertIn("Deep Blue", data["themes"]["list"])
        self.assertIn("Sleek Black", data["themes"]["list"])

        # Verify resilient locators
        self.assertIn("automation", data)
        self.assertIn("resilient_locators", data["automation"])
        locators = data["automation"]["resilient_locators"]
        self.assertIn("login_email", locators)
        self.assertIn("login_password", locators)
        self.assertIn("connect_button", locators)

    def test_sqlite_schema_via_python_sandbox(self):
        """Simulate creating tables on the DB and verifying key relational schemas."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Test creating profiles table schema
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                proxy TEXT,
                email TEXT,
                password TEXT,
                status TEXT DEFAULT 'active'
            );
        """)

        # Test inserting sample profile
        cursor.execute("INSERT INTO profiles (name, email, password) VALUES ('Integration Test Profile', 'test@dashcore.com', 'testpass')")
        conn.commit()

        cursor.execute("SELECT name, email FROM profiles WHERE email = 'test@dashcore.com'")
        row = cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "Integration Test Profile")
        self.assertEqual(row[1], "test@dashcore.com")

        conn.close()

    def test_python_worker_integration_run(self):
        """Execute Python automation engine self-test in the background and verify image output."""
        # Execute python3 DashCore/app.py --action test --config DashCore/config.json
        cmd = ["python3", "DashCore/app.py", "--action", "test", "--config", self.config_path]
        result = subprocess.run(cmd, capture_output=True, text=True)

        self.assertEqual(result.returncode, 0, f"Python worker failed: {result.stderr}")
        self.assertIn("Engine self-test completed successfully", result.stdout)

        # Verify that dynamic Pillow processing created the output image
        expected_img = "temp_images/test_canvas.jpg"
        self.assertTrue(os.path.exists(expected_img), "Pillow failed to generate output image!")

if __name__ == "__main__":
    unittest.main()
