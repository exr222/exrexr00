import unittest
import json
import sqlite3
import os
import pathlib
from PIL import Image
# Import functions directly from app
from app import (
    encrypt_vault_data,
    decrypt_vault_data,
    PINDASH_DIR,
    DB_PATH,
    init_db,
    CONFIG_DATA
)

class TestPinDashCore(unittest.TestCase):
    def setUp(self):
        # Ensure database is initialized
        init_db()

    def test_config_loading(self):
        self.assertIn("theme", CONFIG_DATA)
        self.assertIn("translations", CONFIG_DATA)
        self.assertIn("ar", CONFIG_DATA["translations"])
        self.assertIn("en", CONFIG_DATA["translations"])

    def test_symmetric_vault_encryption(self):
        original_cookie = '[{"name": "session", "value": "xyz123_pinterest_token"}]'
        encrypted = encrypt_vault_data(original_cookie)
        self.assertNotEqual(original_cookie, encrypted)

        decrypted = decrypt_vault_data(encrypted)
        self.assertEqual(original_cookie, decrypted)

    def test_database_operations(self):
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()

        # Test inserting an account
        test_email = "test_architect@pindash.com"
        cursor.execute("DELETE FROM accounts WHERE email=?", (test_email,))
        cursor.execute("""
            INSERT INTO accounts (email, password, proxy_string, ai_api_key, telegram_token, telegram_chat_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (test_email, "securepass123", "127.0.0.1:8080", "sk-proj-test", "bot123", "chat456"))
        conn.commit()

        # Verify insertion
        cursor.execute("SELECT password, proxy_string FROM accounts WHERE email=?", (test_email,))
        row = cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "securepass123")
        self.assertEqual(row[1], "127.0.0.1:8080")

        # Cleanup
        cursor.execute("DELETE FROM accounts WHERE email=?", (test_email,))
        conn.commit()
        conn.close()

    def test_image_preprocessing_pipeline(self):
        # Create a tiny dummy image
        img_path = PINDASH_DIR / "test_dummy.png"
        img = Image.new("RGB", (200, 200), color="red")
        img.save(img_path)

        self.assertTrue(img_path.exists())

        try:
            import random
            from PIL import ImageDraw

            # Replicate process_and_watermark_image logic to verify Pillow runs fine
            img_test = Image.open(str(img_path))
            w, h = img_test.size
            new_w = int(w * random.uniform(0.97, 1.03))
            new_h = int(h * random.uniform(0.97, 1.03))
            img_resized = img_test.resize((new_w, new_h), Image.Resampling.LANCZOS)

            draw = ImageDraw.Draw(img_resized)
            draw.text((10, 10), "Test Watermark", fill=(255, 255, 255, 128))

            mutated_path = PINDASH_DIR / "mutated_test.jpg"
            img_resized.convert("RGB").save(mutated_path, "JPEG", quality=95)

            self.assertTrue(mutated_path.exists())

            # Clean up
            os.remove(str(img_path))
            os.remove(str(mutated_path))
        except Exception as e:
            self.fail(f"Image pipeline failed: {e}")

if __name__ == "__main__":
    unittest.main()
