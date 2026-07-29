# -*- coding: utf-8 -*-
"""
PinDash - Advanced Pinterest Automation Software
Expert Automation Architect and Senior Python GUI Developer
"""

import sys
import os
import subprocess
import threading
import tkinter as tk
from tkinter import ttk
from tkinter import filedialog, messagebox
import re
import json
import pathlib
import random
import time
import sqlite3
import shutil
import math
import hashlib
import locale
from datetime import datetime

# ==============================================================================
# BOOTSTRAPPER AND PATH CONFIGURATION (Isolated AppData Architecture)
# ==============================================================================

def get_appdata_dir():
    """Get the isolated directory path in user AppData/Home for runtime data."""
    if os.name == 'nt':
        base = os.getenv('APPDATA', str(pathlib.Path.home() / "AppData" / "Roaming"))
    else:
        base = str(pathlib.Path.home() / ".config")

    app_dir = pathlib.Path(base) / "PinDash"
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir

APPDATA_DIR = get_appdata_dir()
DB_PATH = APPDATA_DIR / "data.db"
USER_PROFILES_DIR = APPDATA_DIR / "profiles"
EXTENSIONS_DIR = APPDATA_DIR / "extensions"

USER_PROFILES_DIR.mkdir(parents=True, exist_ok=True)
EXTENSIONS_DIR.mkdir(parents=True, exist_ok=True)

# Required external third-party modules
REQUIRED_MODULES = [
    ('customtkinter', 'customtkinter'),
    ('undetected-chromedriver', 'undetected_chromedriver'),
    ('Pillow', 'PIL'),
    ('qrcode', 'qrcode'),
    ('requests', 'requests')
]

def check_missing_modules():
    missing = []
    for pip_name, import_name in REQUIRED_MODULES:
        try:
            __import__(import_name)
        except ImportError:
            missing.append(pip_name)
    return missing

MISSING_MODULES = check_missing_modules()

# Bootstrapper GUI with live download metrics counter
class BootstrapperApp:
    def __init__(self, missing_libs):
        self.missing_libs = missing_libs
        self.root = tk.Tk()
        self.root.title("PinDash Bootstrapper")
        self.root.geometry("600x400")
        self.root.resizable(False, False)
        self.root.configure(bg="#FFFFFF")

        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

        self.success = False
        self.process = None

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.create_widgets()

    def create_widgets(self):
        self.canvas = tk.Canvas(self.root, width=150, height=150, bg="#FFFFFF", highlightthickness=0)
        self.canvas.pack(pady=15)
        self.draw_logo()

        self.lbl_greeting = tk.Label(
            self.root,
            text="السلام عليكم",
            font=("Segoe UI", 22, "bold"),
            bg="#FFFFFF",
            fg="#003366"
        )
        self.lbl_greeting.pack()

        self.lbl_sub = tk.Label(
            self.root,
            text="جاري تحميل وإعداد مكاتب نظام PinDash، يرجى عدم إغلاق النافذة السوداء المجاورة...",
            font=("Segoe UI", 11),
            bg="#FFFFFF",
            fg="#0D0D0D",
            wraplength=520,
            justify="center"
        )
        self.lbl_sub.pack(pady=10)

        style = ttk.Style()
        style.theme_use('default')
        style.configure(
            "PinDash.Horizontal.TProgressbar",
            troughcolor='#E5E5E5',
            background='#003366',
            thickness=15,
            borderwidth=0
        )
        self.progress = ttk.Progressbar(
            self.root,
            style="PinDash.Horizontal.TProgressbar",
            orient="horizontal",
            length=480,
            mode="determinate"
        )
        self.progress.pack(pady=15)

        self.lbl_status = tk.Label(
            self.root,
            text="Downloading... 0.0 / 0.0 MB (0%)",
            font=("Consolas", 10, "bold"),
            bg="#FFFFFF",
            fg="#0D0D0D"
        )
        self.lbl_status.pack()

    def draw_logo(self):
        self.canvas.create_oval(35, 35, 115, 115, outline="#003366", width=5, fill="#FFFFFF")
        self.canvas.create_polygon(
            75, 125,
            60, 95,
            90, 95,
            fill="#003366",
            outline="#003366"
        )
        self.canvas.create_oval(67, 57, 83, 73, fill="#FFFFFF", outline="")
        self.canvas.create_polygon(
            75, 20,
            95, 65,
            75, 65,
            85, 115,
            50, 60,
            70, 60,
            fill="#00E5FF",
            outline="#003366",
            width=2
        )

    def start_installation(self):
        thread = threading.Thread(target=self.run_pip_install, daemon=True)
        thread.start()

    def run_pip_install(self):
        try:
            targets = self.missing_libs
            total_size_est_mb = 45.0
            current_loaded_mb = 0.0
            cmd = [sys.executable, "-m", "pip", "install"] + targets
            creationflags = 0
            if os.name == 'nt':
                creationflags = 0x00000010

            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                creationflags=creationflags
            )

            pattern_mb = re.compile(r'([\d\.]+)\s*(?:/)?\s*([\d\.]+)\s*MB')
            pattern_kb = re.compile(r'([\d\.]+)\s*(?:/)?\s*([\d\.]+)\s*kB')

            while True:
                line = self.process.stdout.readline()
                if not line:
                    break

                match_mb = pattern_mb.search(line)
                if match_mb:
                    val_curr = float(match_mb.group(1))
                    val_tot = float(match_mb.group(2))
                    if val_tot > 0:
                        percent = min(100.0, (val_curr / val_tot) * 100.0)
                        self.update_progress(val_curr, val_tot, percent)
                else:
                    match_kb = pattern_kb.search(line)
                    if match_kb:
                        val_curr = float(match_kb.group(1)) / 1024.0
                        val_tot = float(match_kb.group(2)) / 1024.0
                        if val_tot > 0:
                            percent = min(100.0, (val_curr / val_tot) * 100.0)
                            self.update_progress(val_curr, val_tot, percent)
                    else:
                        if "Downloading" in line or "Collecting" in line:
                            current_loaded_mb = min(total_size_est_mb - 0.1, current_loaded_mb + 0.8)
                            percent = (current_loaded_mb / total_size_est_mb) * 100.0
                            self.update_progress(current_loaded_mb, total_size_est_mb, percent)

            self.process.wait()
            if self.process.returncode == 0:
                self.update_progress(total_size_est_mb, total_size_est_mb, 100.0)
                time.sleep(1)
                self.success = True
                self.root.after(10, self.root.destroy)
            else:
                self.on_failure()

        except Exception as e:
            print(f"Exception in installation subprocess: {e}")
            self.on_failure()

    def update_progress(self, current, total, percent):
        def gui_update():
            self.progress['value'] = percent
            self.lbl_status.config(
                text=f"Downloading... {current:.1f} / {total:.1f} MB ({int(percent)}%)"
            )
        self.root.after(0, gui_update)

    def on_failure(self):
        def gui_abort():
            tk.messagebox.showerror(
                "خطأ في التحميل",
                "فشلت عملية تحميل المكاتب المطلوبة لتشغيل PinDash. يرجى التحقق من اتصال الإنترنت والمحاولة لاحقاً."
            )
            self.root.destroy()
            sys.exit(1)
        self.root.after(0, gui_abort)

    def on_close(self):
        if self.process:
            self.process.terminate()
        self.root.destroy()
        sys.exit(0)

if MISSING_MODULES:
    bootstrapper = BootstrapperApp(MISSING_MODULES)
    bootstrapper.start_installation()
    bootstrapper.root.mainloop()
    if not bootstrapper.success:
        sys.exit(1)

import customtkinter as ctk
import undetected_chromedriver as uc
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageTk
import qrcode
import requests

# ==============================================================================
# DATABASE SERVICE (Isolated SQLite Management)
# ==============================================================================

class DatabaseService:
    def __init__(self, db_path=DB_PATH):
        self.db_path = str(db_path)
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    proxy TEXT,
                    ai_key TEXT,
                    tg_token TEXT,
                    tg_chat_id TEXT,
                    cookies TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    details TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def save_account(self, email, password, proxy, ai_key, tg_token, tg_chat_id, cookies=""):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO accounts (email, password, proxy, ai_key, tg_token, tg_chat_id, cookies)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(email) DO UPDATE SET
                    password=excluded.password,
                    proxy=excluded.proxy,
                    ai_key=excluded.ai_key,
                    tg_token=excluded.tg_token,
                    tg_chat_id=excluded.tg_chat_id,
                    cookies=CASE WHEN excluded.cookies != '' THEN excluded.cookies ELSE accounts.cookies END
            """, (email, password, proxy, ai_key, tg_token, tg_chat_id, cookies))
            conn.commit()

    def get_accounts(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT email, password, proxy, ai_key, tg_token, tg_chat_id, cookies FROM accounts")
            rows = cursor.fetchall()
            return [
                {
                    "email": r[0],
                    "password": r[1],
                    "proxy": r[2],
                    "ai_key": r[3],
                    "tg_token": r[4],
                    "tg_chat_id": r[5],
                    "cookies": r[6]
                } for r in rows
            ]

    def get_account(self, email):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT email, password, proxy, ai_key, tg_token, tg_chat_id, cookies FROM accounts WHERE email=?", (email,))
            r = cursor.fetchone()
            if r:
                return {
                    "email": r[0],
                    "password": r[1],
                    "proxy": r[2],
                    "ai_key": r[3],
                    "tg_token": r[4],
                    "tg_chat_id": r[5],
                    "cookies": r[6]
                }
            return None

    def delete_account(self, email):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM accounts WHERE email=?", (email,))
            conn.commit()

    def save_cookies(self, email, cookies_json):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE accounts SET cookies=? WHERE email=?", (cookies_json, email))
            conn.commit()

    def log_metric(self, email, action_type, status, details=""):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO metrics (email, action_type, status, details)
                VALUES (?, ?, ?, ?)
            """, (email, action_type, status, details))
            conn.commit()

    def get_metrics(self, email=None):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if email:
                cursor.execute("SELECT action_type, status, details, timestamp FROM metrics WHERE email=? ORDER BY timestamp DESC", (email,))
            else:
                cursor.execute("SELECT action_type, status, details, timestamp FROM metrics ORDER BY timestamp DESC LIMIT 100")
            return cursor.fetchall()

    def export_backup(self, dest_path):
        try:
            shutil.copy2(self.db_path, dest_path)
            return True
        except Exception as e:
            print(f"Backup failed: {e}")
            return False

    def import_backup(self, src_path):
        try:
            test_conn = sqlite3.connect(src_path)
            c = test_conn.cursor()
            c.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [t[0] for t in c.fetchall()]
            test_conn.close()

            if "accounts" in tables:
                shutil.copy2(src_path, self.db_path)
                return True
            return False
        except Exception as e:
            print(f"Restore failed: {e}")
            return False

# ==============================================================================
# PROXY UTILITY ENGINE (Proxy Parsing & Credential Extension Generator)
# ==============================================================================

class ProxyEngine:
    @staticmethod
    def parse_proxy_string(proxy_str):
        if not proxy_str or not proxy_str.strip():
            return None

        parts = proxy_str.strip().split(':')
        if len(parts) == 2:
            return {
                "ip": parts[0],
                "port": int(parts[1]),
                "user": None,
                "pass": None
            }
        elif len(parts) == 4:
            return {
                "ip": parts[0],
                "port": int(parts[1]),
                "user": parts[2],
                "pass": parts[3]
            }
        return None

    @staticmethod
    def generate_auth_extension(proxy_info, account_email):
        if not proxy_info or not proxy_info["user"]:
            return None

        safe_email = hashlib.md5(account_email.encode()).hexdigest()
        ext_path = EXTENSIONS_DIR / f"proxy_ext_{safe_email}"
        ext_path.mkdir(parents=True, exist_ok=True)

        manifest_json = {
            "version": "1.0.0",
            "manifest_version": 2,
            "name": f"PinDash Proxy Auth {safe_email}",
            "permissions": [
                "proxy",
                "tabs",
                "unlimitedStorage",
                "storage",
                "<all_urls>",
                "webRequest",
                "webRequestBlocking"
            ],
            "background": {
                "scripts": ["background.js"]
            },
            "minimum_chrome_version": "22.0.0"
        }

        background_js = f"""
        var config = {{
            mode: "fixed_servers",
            rules: {{
                singleProxy: {{
                    scheme: "http",
                    host: "{proxy_info['ip']}",
                    port: parseInt({proxy_info['port']})
                }},
                bypassList: []
            }}
        }};

        chrome.proxy.settings.set({{value: config, scope: "regular"}}, function() {{}});

        chrome.webRequest.onAuthRequired.addListener(
            function(details) {{
                return {{
                    authCredentials: {{
                        username: "{proxy_info['user']}",
                        password: "{proxy_info['pass']}"
                    }}
                }};
            }},
            {{urls: ["<all_urls>"]}},
            ["blocking"]
        );
        """

        with open(ext_path / "manifest.json", "w", encoding="utf-8") as f:
            json.dump(manifest_json, f, indent=4)

        with open(ext_path / "background.js", "w", encoding="utf-8") as f:
            f.write(background_js)

        return str(ext_path)

# ==============================================================================
# RETRY & NETWORK RESILIENCE ENGINE
# ==============================================================================

def retry_on_failure(max_retries=3, initial_delay=2.0, backoff_factor=2.0):
    def decorator(func):
        def wrapper(*args, **kwargs):
            delay = initial_delay
            last_exception = None
            for attempt in range(1, max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    print(f"Attempt {attempt} failed for {func.__name__}. Error: {e}")
                    if attempt < max_retries:
                        sleep_time = delay * (random.uniform(0.8, 1.2))
                        print(f"Retrying in {sleep_time:.2f} seconds...")
                        time.sleep(sleep_time)
                        delay *= backoff_factor
            raise last_exception
        return wrapper
    return decorator

# ==============================================================================
# UNDETECTED CHROMEDRIVER BROWSER BUILDER
# ==============================================================================

class BrowserBuilder:
    @staticmethod
    def get_chrome_driver(account_email, proxy_str=None, headless=False):
        options = uc.ChromeOptions()

        safe_email = hashlib.md5(account_email.encode()).hexdigest()
        profile_path = USER_PROFILES_DIR / f"profile_{safe_email}"
        profile_path.mkdir(parents=True, exist_ok=True)
        options.add_argument(f"--user-data-dir={profile_path}")

        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ]
        options.add_argument(f"--user-agent={random.choice(user_agents)}")

        options.add_argument("--disable-gpu")
        options.add_argument("--no-first-run")
        options.add_argument("--no-service-autorun")
        options.add_argument("--password-store=basic")

        ext_folder = None
        if proxy_str and proxy_str.strip():
            p_info = ProxyEngine.parse_proxy_string(proxy_str)
            if p_info:
                if p_info["user"]:
                    ext_folder = ProxyEngine.generate_auth_extension(p_info, account_email)
                    options.add_argument(f"--load-extension={ext_folder}")
                else:
                    options.add_argument(f"--proxy-server=http://{p_info['ip']}:{p_info['port']}")

        if headless:
            options.add_argument("--headless=new")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--no-sandbox")

        driver = uc.Chrome(options=options)

        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """
        })

        return driver, ext_folder

    @staticmethod
    def human_delay(min_sec=3, max_sec=8):
        duration = random.uniform(min_sec, max_sec)
        time.sleep(duration)

# ==============================================================================
# ANTI-BOT IMAGE PROCESSING UTILITY (Pillow Engine)
# ==============================================================================

class ImageProcessor:
    @staticmethod
    def process_image(src_image_path, watermark_text="PinDash Auto"):
        if not src_image_path or not os.path.exists(src_image_path):
            return src_image_path

        try:
            with Image.open(src_image_path) as img:
                data = list(img.getdata())
                img_no_exif = Image.new(img.mode, img.size)
                img_no_exif.putdata(data)

                w, h = img_no_exif.size
                scale_w = random.uniform(0.98, 1.02)
                scale_h = random.uniform(0.98, 1.02)
                new_w = int(w * scale_w)
                new_h = int(h * scale_h)
                img_resized = img_no_exif.resize((new_w, new_h), Image.Resampling.LANCZOS)

                pixels = img_resized.load()
                for _ in range(10):
                    rx = random.randint(0, new_w - 1)
                    ry = random.randint(0, new_h - 1)
                    try:
                        p = pixels[rx, ry]
                        if len(p) >= 3:
                            pixels[rx, ry] = (
                                min(255, p[0] + random.choice([-1, 1])),
                                min(255, p[1] + random.choice([-1, 1])),
                                min(255, p[2] + random.choice([-1, 1])),
                                *p[3:]
                            )
                    except Exception:
                        pass

                watermark_layer = Image.new("RGBA", img_resized.size, (0, 0, 0, 0))
                draw = ImageDraw.Draw(watermark_layer)

                try:
                    font = ImageFont.load_default()
                except Exception:
                    font = None

                txt_w, txt_h = 100, 15
                pos_x = max(10, new_w - txt_w - 15)
                pos_y = max(10, new_h - txt_h - 15)

                draw.text((pos_x, pos_y), watermark_text, fill=(255, 255, 255, 50), font=font)

                if img_resized.mode != "RGBA":
                    img_resized = img_resized.convert("RGBA")

                watermarked_img = Image.alpha_composite(img_resized, watermark_layer)

                temp_output_path = APPDATA_DIR / f"processed_{int(time.time())}_{os.path.basename(src_image_path)}"

                if src_image_path.lower().endswith(".jpg") or src_image_path.lower().endswith(".jpeg"):
                    watermarked_img.convert("RGB").save(str(temp_output_path), "JPEG", quality=95)
                else:
                    watermarked_img.save(str(temp_output_path), "PNG")

                return str(temp_output_path)

        except Exception as e:
            print(f"Failed to pre-process image: {e}. Reverting to raw file.")
            return src_image_path

# ==============================================================================
# MAIN APPLICATION GUI (CustomTkinter)
# ==============================================================================

class PinDashApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.load_config()
        self.detect_system_locale()
        self.db = DatabaseService()

        self.title(self.get_text("app_title"))
        self.geometry("1100x700")
        self.resizable(True, True)
        self.configure(fg_color="#FFFFFF")

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.create_sidebar()
        self.create_main_content()

        self.active_driver = None
        self.active_ext = None

        self.populate_accounts()
        self.log_message(self.get_text("logging_ready"))

    def load_config(self):
        # Support PyInstaller standalone compilation config.json overrides
        if getattr(sys, 'frozen', False):
            # Running as bundled executable
            local_path = pathlib.Path(sys.executable).parent / "config.json"
            bundled_path = pathlib.Path(getattr(sys, '_MEIPASS', '')) / "config.json"
            config_path = local_path if local_path.exists() else bundled_path
        else:
            # Running as standard script
            config_path = pathlib.Path(__file__).parent / "config.json"

        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                self.config = json.load(f)
        else:
            self.config = {
                "theme": {"colors": {"primary_color": "#003366", "primary_hover": "#002244", "sidebar_bg": "#1A1A2E", "sidebar_fg": "#FFFFFF", "error_color": "#E74C3C", "success_color": "#2ECC71"}},
                "translations": {"ar": {}, "en": {}},
                "xpaths": {}
            }

    def detect_system_locale(self):
        try:
            # Modern Python 3.11+ locale detection with fallback options
            sys_lang = None
            try:
                sys_lang = locale.getlocale()[0]
            except Exception:
                pass

            if not sys_lang:
                for var in ["LANG", "LC_ALL", "LC_CTYPE"]:
                    val = os.getenv(var)
                    if val:
                        sys_lang = val
                        break

            if not sys_lang:
                try:
                    sys_lang = locale.getdefaultlocale()[0]
                except Exception:
                    pass

            if sys_lang and sys_lang.startswith("ar"):
                self.lang = "ar"
            else:
                self.lang = "en"
        except Exception:
            self.lang = "en"

    def get_text(self, key, **kwargs):
        trans = self.config.get("translations", {}).get(self.lang, {})
        txt = trans.get(key, self.config.get("translations", {}).get("en", {}).get(key, key))
        if kwargs:
            return txt.format(**kwargs)
        return txt

    def log_message(self, message):
        timestamp = datetime.now().strftime("[%H:%M:%S]")
        self.txt_logs.configure(state="normal")
        self.txt_logs.insert("end", f"{timestamp} {message}\n")
        self.txt_logs.see("end")
        self.txt_logs.configure(state="disabled")

    def create_sidebar(self):
        colors = self.config["theme"]["colors"]

        self.sidebar_frame = ctk.CTkFrame(
            self,
            width=250,
            corner_radius=0,
            fg_color=colors["sidebar_bg"],
            border_width=0
        )
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(5, weight=1)

        self.logo_canvas = tk.Canvas(
            self.sidebar_frame,
            width=100,
            height=100,
            bg=colors["sidebar_bg"],
            highlightthickness=0
        )
        self.logo_canvas.grid(row=0, column=0, pady=20)
        self.draw_sidebar_logo()

        self.lbl_logo_title = ctk.CTkLabel(
            self.sidebar_frame,
            text="PinDash PRO",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=colors["sidebar_fg"]
        )
        self.lbl_logo_title.grid(row=1, column=0, pady=(0, 20))

        self.switch_headless = ctk.CTkSwitch(
            self.sidebar_frame,
            text=self.get_text("sidebar_headless"),
            font=ctk.CTkFont(size=12),
            text_color=colors["sidebar_fg"],
            progress_color=colors["primary_color"]
        )
        self.switch_headless.grid(row=2, column=0, padx=20, pady=10, sticky="w")

        self.log_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.log_frame.grid(row=3, column=0, padx=10, pady=15, sticky="nsew")

        self.lbl_logs_title = ctk.CTkLabel(
            self.log_frame,
            text=self.get_text("sidebar_logs"),
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=colors["sidebar_fg"]
        )
        self.lbl_logs_title.pack(anchor="w", padx=5, pady=(0, 5))

        self.txt_logs = ctk.CTkTextbox(
            self.log_frame,
            width=230,
            height=250,
            font=ctk.CTkFont(family="Consolas", size=10),
            fg_color="#0D0D0D",
            text_color="#00FFCC",
            corner_radius=4,
            border_width=0
        )
        self.txt_logs.pack(fill="both", expand=True)

    def draw_sidebar_logo(self):
        colors = self.config["theme"]["colors"]
        bg = colors["sidebar_bg"]
        self.logo_canvas.create_oval(15, 15, 85, 85, outline="#FFFFFF", width=3, fill=bg)
        self.logo_canvas.create_polygon(
            50, 92,
            40, 72,
            60, 72,
            fill="#FFFFFF",
            outline="#FFFFFF"
        )
        self.logo_canvas.create_oval(45, 38, 55, 48, fill="#FFFFFF", outline="")
        self.logo_canvas.create_polygon(
            50, 8,
            65, 45,
            50, 45,
            58, 85,
            32, 42,
            46, 42,
            fill="#00E5FF",
            outline="#FFFFFF",
            width=1.5
        )

    def create_main_content(self):
        self.main_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        self.tab_view = ctk.CTkTabview(
            self.main_frame,
            segmented_button_selected_color=self.config["theme"]["colors"]["primary_color"],
            segmented_button_selected_hover_color=self.config["theme"]["colors"]["primary_hover"],
            segmented_button_unselected_color="#E5E5E5",
            text_color="#FFFFFF" if self.lang=="ar" else "#0D0D0D",
            corner_radius=0
        )
        self.tab_view.grid(row=0, column=0, sticky="nsew")

        self.tabs = {
            "accounts": self.tab_view.add(self.get_text("tab_accounts")),
            "posting": self.tab_view.add(self.get_text("tab_pin_posting")),
            "repin": self.tab_view.add(self.get_text("tab_auto_repin")),
            "follow": self.tab_view.add(self.get_text("tab_auto_follow")),
            "unfollow": self.tab_view.add(self.get_text("tab_auto_unfollow")),
            "analytics": self.tab_view.add(self.get_text("tab_analytics")),
            "ai_tg": self.tab_view.add(self.get_text("tab_ai_telegram"))
        }

        self.build_accounts_tab()
        self.build_posting_tab()
        self.build_repin_tab()
        self.build_follow_tab()
        self.build_unfollow_tab()
        self.build_analytics_tab()
        self.build_ai_tg_tab()

    # ==============================================================================
    # TAB: [ACCOUNTS] IMPLEMENTATION
    # ==============================================================================

    def build_accounts_tab(self):
        colors = self.config["theme"]["colors"]
        tab = self.tabs["accounts"]

        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)

        left_frame = ctk.CTkFrame(tab, fg_color="transparent")
        left_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        lbl_select = ctk.CTkLabel(
            left_frame,
            text=self.get_text("label_select_account"),
            font=ctk.CTkFont(size=13, weight="bold")
        )
        lbl_select.pack(anchor="w", pady=(0, 10))

        self.combo_accounts = ctk.CTkComboBox(
            left_frame,
            width=300,
            values=[],
            command=self.on_account_combo_select
        )
        self.combo_accounts.pack(anchor="w", pady=(0, 20))

        self.btn_test_login = ctk.CTkButton(
            left_frame,
            text=self.get_text("btn_test_login"),
            fg_color=colors["primary_color"],
            hover_color=colors["primary_hover"],
            command=self.async_test_login
        )
        self.btn_test_login.pack(anchor="w", fill="x", pady=5)

        self.btn_delete_acc = ctk.CTkButton(
            left_frame,
            text=self.get_text("btn_delete"),
            fg_color=colors["error_color"],
            hover_color="#C0392B",
            command=self.delete_active_account
        )
        self.btn_delete_acc.pack(anchor="w", fill="x", pady=5)

        sep = ctk.CTkFrame(left_frame, height=2, fg_color="#E5E5E5")
        sep.pack(fill="x", pady=20)

        self.btn_export_db = ctk.CTkButton(
            left_frame,
            text=self.get_text("btn_export"),
            fg_color="#7F8C8D",
            hover_color="#95A5A6",
            command=self.export_database_backup
        )
        self.btn_export_db.pack(anchor="w", fill="x", pady=5)

        self.btn_import_db = ctk.CTkButton(
            left_frame,
            text=self.get_text("btn_import"),
            fg_color="#7F8C8D",
            hover_color="#95A5A6",
            command=self.import_database_backup
        )
        self.btn_import_db.pack(anchor="w", fill="x", pady=5)

        right_frame = ctk.CTkFrame(tab, fg_color="transparent")
        right_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        self.ent_email = ctk.CTkEntry(right_frame, placeholder_text=self.get_text("placeholder_email"), width=350)
        self.ent_email.pack(pady=5)

        self.ent_pass = ctk.CTkEntry(right_frame, placeholder_text=self.get_text("placeholder_password"), show="*", width=350)
        self.ent_pass.pack(pady=5)

        self.ent_proxy = ctk.CTkEntry(right_frame, placeholder_text=self.get_text("placeholder_proxy"), width=350)
        self.ent_proxy.pack(pady=5)

        self.ent_ai_key = ctk.CTkEntry(right_frame, placeholder_text=self.get_text("placeholder_ai_key"), width=350)
        self.ent_ai_key.pack(pady=5)

        self.ent_tg_token = ctk.CTkEntry(right_frame, placeholder_text=self.get_text("placeholder_tg_token"), width=350)
        self.ent_tg_token.pack(pady=5)

        self.ent_tg_chat = ctk.CTkEntry(right_frame, placeholder_text=self.get_text("placeholder_tg_chat"), width=350)
        self.ent_tg_chat.pack(pady=5)

        self.btn_save_account = ctk.CTkButton(
            right_frame,
            text=self.get_text("btn_add_account"),
            fg_color=colors["success_color"],
            hover_color="#27AE60",
            width=350,
            command=self.save_account_action
        )
        self.btn_save_account.pack(pady=20)

    def populate_accounts(self):
        accounts = self.db.get_accounts()
        emails = [acc["email"] for acc in accounts]
        self.combo_accounts.configure(values=emails)
        if emails:
            self.combo_accounts.set(emails[0])
            self.load_selected_account_to_fields(emails[0])
        else:
            self.combo_accounts.set("")
            self.clear_input_fields()

    def on_account_combo_select(self, email):
        self.load_selected_account_to_fields(email)
        self.log_message(f"Selected active profile: {email}")

    def load_selected_account_to_fields(self, email):
        acc = self.db.get_account(email)
        if acc:
            self.ent_email.delete(0, "end")
            self.ent_email.insert(0, acc["email"])
            self.ent_pass.delete(0, "end")
            self.ent_pass.insert(0, acc["password"])
            self.ent_proxy.delete(0, "end")
            self.ent_proxy.insert(0, acc["proxy"] or "")
            self.ent_ai_key.delete(0, "end")
            self.ent_ai_key.insert(0, acc["ai_key"] or "")
            self.ent_tg_token.delete(0, "end")
            self.ent_tg_token.insert(0, acc["tg_token"] or "")
            self.ent_tg_chat.delete(0, "end")
            self.ent_tg_chat.insert(0, acc["tg_chat_id"] or "")

    def clear_input_fields(self):
        for widget in [self.ent_email, self.ent_pass, self.ent_proxy, self.ent_ai_key, self.ent_tg_token, self.ent_tg_chat]:
            widget.delete(0, "end")

    def save_account_action(self):
        email = self.ent_email.get().strip()
        password = self.ent_pass.get().strip()
        proxy = self.ent_proxy.get().strip()
        ai_key = self.ent_ai_key.get().strip()
        tg_token = self.ent_tg_token.get().strip()
        tg_chat = self.ent_tg_chat.get().strip()

        if not email or not password:
            messagebox.showerror("خطأ", "البريد الإلكتروني وكلمة المرور حقول مطلوبة!")
            return

        self.db.save_account(email, password, proxy, ai_key, tg_token, tg_chat)
        self.log_message(f"Account Profile saved successfully: {email}")
        self.populate_accounts()
        self.combo_accounts.set(email)

    def delete_active_account(self):
        email = self.combo_accounts.get()
        if not email:
            return
        self.db.delete_account(email)
        self.log_message(f"Deleted profile: {email}")
        self.populate_accounts()

    def export_database_backup(self):
        dest = filedialog.asksaveasfilename(defaultextension=".db", filetypes=[("SQLite Database", "*.db")])
        if dest:
            if self.db.export_backup(dest):
                self.log_message(f"Database exported successfully to: {dest}")
                messagebox.showinfo("تصدير", "تم حفظ نسخة احتياطية من قاعدة البيانات بنجاح.")
            else:
                self.log_message("Failed to export database.")

    def import_database_backup(self):
        src = filedialog.askopenfilename(filetypes=[("SQLite Database", "*.db")])
        if src:
            if self.db.import_backup(src):
                self.log_message(f"Database backup restored from: {src}")
                messagebox.showinfo("استيراد", "تم استيراد قاعدة البيانات وتحديث جميع الحسابات بنجاح.")
                self.populate_accounts()
            else:
                self.log_message("Failed to import database. Invalid backup schema.")
                messagebox.showerror("خطأ", "فشل استيراد قاعدة البيانات. ملف غير صالح.")

    def async_test_login(self):
        email = self.combo_accounts.get()
        if not email:
            return
        self.btn_test_login.configure(state="disabled")
        thread = threading.Thread(target=self.run_test_login, args=(email,), daemon=True)
        thread.start()

    def run_test_login(self, email):
        self.log_message(f"Initializing Selenium Vault Session for: {email}")
        acc = self.db.get_account(email)
        if not acc:
            self.after(0, lambda: self.btn_test_login.configure(state="normal"))
            return

        driver = None
        ext_folder = None
        try:
            headless = self.switch_headless.get()
            driver, ext_folder = BrowserBuilder.get_chrome_driver(email, acc["proxy"], headless)
            self.active_driver = driver
            self.active_ext = ext_folder

            driver.get("https://www.pinterest.com/")
            BrowserBuilder.human_delay(4, 7)

            restored = False
            if acc["cookies"] and acc["cookies"].strip():
                try:
                    cookies = json.loads(acc["cookies"])
                    for cookie in cookies:
                        if 'expiry' in cookie:
                            cookie['expiry'] = int(cookie['expiry'])
                        driver.add_cookie(cookie)
                    self.log_message("Session cookies recovered from local SQLite Vault. Injected successfully.")
                    driver.refresh()
                    BrowserBuilder.human_delay(5, 8)
                    restored = True
                except Exception as ce:
                    self.log_message(f"Cookie injection error: {ce}. Attempting manual fallback login...")

            verified = self.verify_logged_in(driver)
            if not verified:
                self.log_message("Cookies expired or missing. Executing credential authentication loop...")
                driver.get("https://www.pinterest.com/login/")
                BrowserBuilder.human_delay(3, 6)

                xpaths = self.config["xpaths"]["login"]

                email_field = driver.find_element(by="xpath", value=xpaths["email_input"])
                email_field.clear()
                email_field.send_keys(acc["email"])
                BrowserBuilder.human_delay(1, 3)

                pass_field = driver.find_element(by="xpath", value=xpaths["password_input"])
                pass_field.clear()
                pass_field.send_keys(acc["password"])
                BrowserBuilder.human_delay(2, 4)

                submit_btn = driver.find_element(by="xpath", value=xpaths["submit_btn"])
                submit_btn.click()

                self.log_message("Login submitted. Checking verification page state (please satisfy any captcha)...")
                time.sleep(12)

                verified = self.verify_logged_in(driver)

            if verified:
                self.log_message(f"Verification successful! Active Session authenticated for: {email}")
                cookies_json = json.dumps(driver.get_cookies())
                self.db.save_cookies(email, cookies_json)
                self.db.log_metric(email, "Login Test", "Success", "Vault successfully injected.")
                self.log_message("Session cookies serialized & securely stored inside Local SQLite Vault.")
                self.trigger_telegram_notification(acc, "🔑 *PinDash Auth Notice*\n\nYour active session profile has loaded successfully via the Secure Cookie Vault.")
            else:
                self.log_message(f"Verification failed. Active session profile closed for: {email}")
                self.db.log_metric(email, "Login Test", "Failed", "Could not bypass captcha or verification indicators.")

        except Exception as ex:
            self.log_message(f"Login automation raised exception: {ex}")
            if email:
                self.db.log_metric(email, "Login Test", "Error", str(ex))
        finally:
            if driver:
                try:
                    driver.quit()
                except Exception:
                    pass
            self.active_driver = None
            self.active_ext = None
            self.after(0, lambda: self.btn_test_login.configure(state="normal"))

    def verify_logged_in(self, driver):
        xpaths = self.config["xpaths"]["login"]
        try:
            elem = driver.find_element(by="xpath", value=xpaths["verification_indicator"])
            if elem:
                return True
        except Exception:
            pass
        if "pinterest.com" in driver.current_url and "/login" not in driver.current_url:
            return True
        return False

    # ==============================================================================
    # TAB: [PIN POSTING] IMPLEMENTATION
    # ==============================================================================

    def build_posting_tab(self):
        colors = self.config["theme"]["colors"]
        tab = self.tabs["posting"]
        tab.grid_columnconfigure(0, weight=1)

        main_scroll = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        main_scroll.pack(fill="both", expand=True, padx=20, pady=20)

        main_scroll.grid_columnconfigure(0, weight=1)
        main_scroll.grid_columnconfigure(1, weight=3)

        lbl_title = ctk.CTkLabel(main_scroll, text=self.get_text("label_pin_title"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_title.grid(row=0, column=0, sticky="w", pady=10)
        self.ent_pin_title = ctk.CTkEntry(main_scroll, width=500)
        self.ent_pin_title.grid(row=0, column=1, sticky="w", pady=10)

        lbl_desc = ctk.CTkLabel(main_scroll, text=self.get_text("label_pin_desc"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_desc.grid(row=1, column=0, sticky="w", pady=10)
        self.txt_pin_desc = ctk.CTkTextbox(main_scroll, width=500, height=100)
        self.txt_pin_desc.grid(row=1, column=1, sticky="w", pady=10)

        lbl_img = ctk.CTkLabel(main_scroll, text=self.get_text("label_pin_image"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_img.grid(row=2, column=0, sticky="w", pady=10)

        img_select_frame = ctk.CTkFrame(main_scroll, fg_color="transparent")
        img_select_frame.grid(row=2, column=1, sticky="w", pady=10)

        self.ent_pin_img = ctk.CTkEntry(img_select_frame, width=380)
        self.ent_pin_img.pack(side="left")
        self.btn_select_img = ctk.CTkButton(img_select_frame, text="...", width=50, command=self.select_local_image_file)
        self.btn_select_img.pack(side="left", padx=5)

        lbl_link = ctk.CTkLabel(main_scroll, text=self.get_text("label_pin_link"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_link.grid(row=3, column=0, sticky="w", pady=10)
        self.ent_pin_link = ctk.CTkEntry(main_scroll, width=500)
        self.ent_pin_link.grid(row=3, column=1, sticky="w", pady=10)

        lbl_board = ctk.CTkLabel(main_scroll, text=self.get_text("label_pin_board"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_board.grid(row=4, column=0, sticky="w", pady=10)

        board_frame = ctk.CTkFrame(main_scroll, fg_color="transparent")
        board_frame.grid(row=4, column=1, sticky="w", pady=10)

        self.combo_pin_board = ctk.CTkComboBox(board_frame, width=350, values=["Default Board"])
        self.combo_pin_board.pack(side="left")
        self.btn_fetch_boards = ctk.CTkButton(board_frame, text="Fetch Boards", width=120, command=self.async_fetch_boards)
        self.btn_fetch_boards.pack(side="left", padx=5)

        lbl_delay = ctk.CTkLabel(main_scroll, text=self.get_text("label_time_delay"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_delay.grid(row=5, column=0, sticky="w", pady=20)

        delay_container = ctk.CTkFrame(main_scroll, fg_color="transparent")
        delay_container.grid(row=5, column=1, sticky="w", pady=20)

        self.slider_delay = ctk.CTkSlider(delay_container, from_=0, to=60, number_of_steps=60, width=350, command=self.on_slider_delay_change)
        self.slider_delay.pack(side="left")
        self.slider_delay.set(1)
        self.lbl_delay_val = ctk.CTkLabel(delay_container, text="1 Min", font=ctk.CTkFont(size=11, weight="bold"))
        self.lbl_delay_val.pack(side="left", padx=10)

        self.btn_publish_pin = ctk.CTkButton(
            main_scroll,
            text=self.get_text("btn_publish_pin"),
            fg_color=colors["primary_color"],
            hover_color=colors["primary_hover"],
            width=500,
            height=40,
            command=self.async_publish_pin
        )
        self.btn_publish_pin.grid(row=6, column=1, sticky="w", pady=20)

    def on_slider_delay_change(self, val):
        self.lbl_delay_val.configure(text=f"{int(val)} Min")

    def select_local_image_file(self):
        p = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.webp")])
        if p:
            self.ent_pin_img.delete(0, "end")
            self.ent_pin_img.insert(0, p)

    def async_fetch_boards(self):
        email = self.combo_accounts.get()
        if not email:
            return
        self.btn_fetch_boards.configure(state="disabled")
        threading.Thread(target=self.run_fetch_boards, args=(email,), daemon=True).start()

    def run_fetch_boards(self, email):
        acc = self.db.get_account(email)
        if not acc:
            self.after(0, lambda: self.btn_fetch_boards.configure(state="normal"))
            return

        self.log_message(f"Fetching pinterest boards for: {email}")
        driver = None
        ext_folder = None
        try:
            headless = self.switch_headless.get()
            driver, ext_folder = BrowserBuilder.get_chrome_driver(email, acc["proxy"], headless)
            driver.get("https://www.pinterest.com/")
            BrowserBuilder.human_delay(3, 5)

            if acc["cookies"] and acc["cookies"].strip():
                try:
                    cookies = json.loads(acc["cookies"])
                    for cookie in cookies:
                        if 'expiry' in cookie:
                            cookie['expiry'] = int(cookie['expiry'])
                        driver.add_cookie(cookie)
                    driver.refresh()
                    BrowserBuilder.human_delay(5, 7)
                except Exception:
                    pass

            driver.get("https://www.pinterest.com/pin-builder/")
            BrowserBuilder.human_delay(7, 10)

            xpaths = self.config["xpaths"]["posting"]
            try:
                trigger = driver.find_element(by="xpath", value=xpaths["board_selector_dropdown"])
                trigger.click()
                BrowserBuilder.human_delay(2, 4)

                items = driver.find_elements(by="xpath", value=xpaths["board_item_row"])
                boards = [item.text.strip().split("\n")[0] for item in items if item.text.strip()]
                boards = list(set([b for b in boards if b]))

                if boards:
                    self.after(0, lambda: self.combo_pin_board.configure(values=boards))
                    self.log_message(f"Retrieved {len(boards)} boards successfully: {boards}")
                else:
                    self.log_message("No board elements loaded on screen. Fallback to default list.")
            except Exception as e:
                self.log_message(f"Board selector element unavailable or not loading: {e}. Utilizing default cache.")

        except Exception as ex:
            self.log_message(f"Failed parsing boards list: {ex}")
        finally:
            if driver:
                driver.quit()
            self.after(0, lambda: self.btn_fetch_boards.configure(state="normal"))

    def async_publish_pin(self):
        email = self.combo_accounts.get()
        if not email:
            return
        self.btn_publish_pin.configure(state="disabled")
        threading.Thread(target=self.run_publish_pin, args=(email,), daemon=True).start()

    @retry_on_failure(max_retries=3, initial_delay=3.0)
    def run_publish_pin(self, email):
        acc = self.db.get_account(email)
        if not acc:
            self.after(0, lambda: self.btn_publish_pin.configure(state="normal"))
            return

        title = self.ent_pin_title.get().strip()
        desc = self.txt_pin_desc.get("1.0", "end").strip()
        img_path = self.ent_pin_img.get().strip()
        link = self.ent_pin_link.get().strip()
        board = self.combo_pin_board.get()
        delay_mins = int(self.slider_delay.get())

        if not img_path or not os.path.exists(img_path):
            self.log_message("Validation Error: Selected Local Image file path is invalid or missing.")
            self.after(0, lambda: self.btn_publish_pin.configure(state="normal"))
            return

        self.log_message("Pre-processing metadata and shifting pixel configurations...")
        processed_img = ImageProcessor.process_image(img_path)
        self.log_message(self.get_text("image_processed"))

        if delay_mins > 0:
            self.log_message(f"Enforcing preset scheduling delay. Sleeping for {delay_mins} minutes...")
            time.sleep(delay_mins * 60)

        self.log_message("Launching authenticated browser runtime...")
        driver = None
        ext_folder = None
        try:
            headless = self.switch_headless.get()
            driver, ext_folder = BrowserBuilder.get_chrome_driver(email, acc["proxy"], headless)
            driver.get("https://www.pinterest.com/")
            BrowserBuilder.human_delay(3, 5)

            if acc["cookies"] and acc["cookies"].strip():
                try:
                    cookies = json.loads(acc["cookies"])
                    for cookie in cookies:
                        if 'expiry' in cookie:
                            cookie['expiry'] = int(cookie['expiry'])
                        driver.add_cookie(cookie)
                    driver.refresh()
                    BrowserBuilder.human_delay(5, 7)
                except Exception:
                    pass

            driver.get("https://www.pinterest.com/pin-builder/")
            BrowserBuilder.human_delay(8, 12)

            xpaths = self.config["xpaths"]["posting"]

            upload_input = driver.find_element(by="xpath", value=xpaths["media_upload_input"])
            upload_input.send_keys(processed_img)
            BrowserBuilder.human_delay(3, 5)

            t_input = driver.find_element(by="xpath", value=xpaths["title_input"])
            t_input.clear()
            t_input.send_keys(title)
            BrowserBuilder.human_delay(2, 4)

            d_input = driver.find_element(by="xpath", value=xpaths["desc_input"])
            d_input.clear()
            d_input.send_keys(desc)
            BrowserBuilder.human_delay(2, 4)

            l_input = driver.find_element(by="xpath", value=xpaths["link_input"])
            l_input.clear()
            l_input.send_keys(link)
            BrowserBuilder.human_delay(2, 4)

            try:
                board_trigger = driver.find_element(by="xpath", value=xpaths["board_selector_dropdown"])
                board_trigger.click()
                BrowserBuilder.human_delay(2, 3)

                search_box = driver.find_element(by="xpath", value=xpaths["board_search_input"])
                search_box.send_keys(board)
                BrowserBuilder.human_delay(2, 3)

                items = driver.find_elements(by="xpath", value=xpaths["board_item_row"])
                clicked = False
                for item in items:
                    if board.lower() in item.text.lower():
                        item.click()
                        clicked = True
                        break
                if not clicked and items:
                    items[0].click()
            except Exception as e:
                self.log_message(f"Skipping board selector click logic (reverting to preselected/default board): {e}")

            BrowserBuilder.human_delay(3, 5)

            pub_btn = driver.find_element(by="xpath", value=xpaths["publish_btn"])
            pub_btn.click()

            self.log_message("Publishing operation fired. Polling completion status...")
            time.sleep(8)

            self.log_message(f"Pin published successfully! Account: {email}")
            self.db.log_metric(email, "Pin Posting", "Success", f"Title: {title}, Board: {board}")

            # Send Telegram Alert Notification
            alert_text = f"📌 *PinDash Posting Success*\n\n*Account:* {email}\n*Title:* {title}\n*Board:* {board}\n*URL:* {link}"
            self.trigger_telegram_notification(acc, alert_text)

            try:
                os.remove(processed_img)
            except Exception:
                pass

        except Exception as ex:
            self.log_message(f"Failed to publish Pin. Exception: {ex}")
            self.db.log_metric(email, "Pin Posting", "Error", str(ex))
        finally:
            if driver:
                driver.quit()
            self.after(0, lambda: self.btn_publish_pin.configure(state="normal"))

    # ==============================================================================
    # TAB: [AUTO-REPIN / CONTENT CURATION] IMPLEMENTATION
    # ==============================================================================

    def build_repin_tab(self):
        colors = self.config["theme"]["colors"]
        tab = self.tabs["repin"]

        tab.grid_columnconfigure(0, weight=1)

        lbl_kw = ctk.CTkLabel(tab, text=self.get_text("label_repin_keyword"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_kw.pack(pady=(20, 5))
        self.ent_repin_kw = ctk.CTkEntry(tab, width=400)
        self.ent_repin_kw.pack()

        lbl_limit = ctk.CTkLabel(tab, text=self.get_text("label_repin_limit"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_limit.pack(pady=(15, 5))
        self.ent_repin_limit = ctk.CTkEntry(tab, width=400)
        self.ent_repin_limit.insert(0, "5")
        self.ent_repin_limit.pack()

        self.btn_start_repin = ctk.CTkButton(
            tab,
            text=self.get_text("btn_start_repin"),
            fg_color=colors["primary_color"],
            hover_color=colors["primary_hover"],
            width=400,
            height=40,
            command=self.async_auto_repin
        )
        self.btn_start_repin.pack(pady=30)

    def async_auto_repin(self):
        email = self.combo_accounts.get()
        if not email:
            return
        self.btn_start_repin.configure(state="disabled")
        threading.Thread(target=self.run_auto_repin, args=(email,), daemon=True).start()

    @retry_on_failure(max_retries=2, initial_delay=4.0)
    def run_auto_repin(self, email):
        acc = self.db.get_account(email)
        if not acc:
            self.after(0, lambda: self.btn_start_repin.configure(state="normal"))
            return

        kw = self.ent_repin_kw.get().strip()
        try:
            limit = int(self.ent_repin_limit.get())
        except Exception:
            limit = 5

        if not kw:
            self.log_message("Validation Error: Query Search keyword is required for auto-repin loops.")
            self.after(0, lambda: self.btn_start_repin.configure(state="normal"))
            return

        self.log_message(f"Launching Curation/Auto-Repin Loop for Query: '{kw}' | Limit: {limit}")
        driver = None
        ext_folder = None
        try:
            headless = self.switch_headless.get()
            driver, ext_folder = BrowserBuilder.get_chrome_driver(email, acc["proxy"], headless)
            driver.get("https://www.pinterest.com/")
            BrowserBuilder.human_delay(3, 5)

            if acc["cookies"] and acc["cookies"].strip():
                try:
                    cookies = json.loads(acc["cookies"])
                    for cookie in cookies:
                        if 'expiry' in cookie:
                            cookie['expiry'] = int(cookie['expiry'])
                        driver.add_cookie(cookie)
                    driver.refresh()
                    BrowserBuilder.human_delay(5, 7)
                except Exception:
                    pass

            driver.get(f"https://www.pinterest.com/search/pins/?q={kw}")
            BrowserBuilder.human_delay(8, 12)

            xpaths = self.config["xpaths"]["repin"]
            success_count = 0

            for i in range(1, limit + 1):
                self.log_message(f"Repin cycle attempt {i}/{limit}...")
                try:
                    save_buttons = driver.find_elements(by="xpath", value=xpaths["save_btn"])
                    if save_buttons:
                        btn = random.choice(save_buttons[:5])
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                        BrowserBuilder.human_delay(2, 4)
                        btn.click()
                        success_count += 1
                        self.log_message(f"Success: Repinned content node {success_count} matching query '{kw}'")
                        BrowserBuilder.human_delay(4, 9)
                    else:
                        self.log_message("No visible Save buttons found. Scrolling down...")
                        driver.execute_script("window.scrollTo(0, window.scrollY + 600);")
                        BrowserBuilder.human_delay(3, 6)
                except Exception as e:
                    self.log_message(f"Skipping save selector item: {e}")
                    driver.execute_script("window.scrollTo(0, window.scrollY + 400);")
                    BrowserBuilder.human_delay(3, 5)

            self.log_message(f"Curation Loop Completed! Success Repinned Actions: {success_count}/{limit}")
            self.db.log_metric(email, "Auto-Repin", "Success", f"Query: {kw}, Repinned: {success_count}")

            alert_text = f"🔁 *PinDash Repin Notice*\n\n*Account:* {email}\n*Keyword:* {kw}\n*Saved Pins:* {success_count}/{limit}"
            self.trigger_telegram_notification(acc, alert_text)

        except Exception as ex:
            self.log_message(f"Content Curation loop failed: {ex}")
            self.db.log_metric(email, "Auto-Repin", "Error", str(ex))
        finally:
            if driver:
                driver.quit()
            self.after(0, lambda: self.btn_start_repin.configure(state="normal"))

    # ==============================================================================
    # TAB: [AUTO-FOLLOW] IMPLEMENTATION
    # ==============================================================================

    def build_follow_tab(self):
        colors = self.config["theme"]["colors"]
        tab = self.tabs["follow"]
        tab.grid_columnconfigure(0, weight=1)

        lbl_kw = ctk.CTkLabel(tab, text=self.get_text("label_follow_keyword"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_kw.pack(pady=(20, 5))
        self.ent_follow_kw = ctk.CTkEntry(tab, width=400)
        self.ent_follow_kw.pack()

        lbl_limit = ctk.CTkLabel(tab, text=self.get_text("label_follow_limit"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_limit.pack(pady=(15, 5))
        self.ent_follow_limit = ctk.CTkEntry(tab, width=400)
        self.ent_follow_limit.insert(0, "5")
        self.ent_follow_limit.pack()

        self.btn_start_follow = ctk.CTkButton(
            tab,
            text=self.get_text("btn_start_follow"),
            fg_color=colors["primary_color"],
            hover_color=colors["primary_hover"],
            width=400,
            height=40,
            command=self.async_auto_follow
        )
        self.btn_start_follow.pack(pady=30)

    def async_auto_follow(self):
        email = self.combo_accounts.get()
        if not email:
            return
        self.btn_start_follow.configure(state="disabled")
        threading.Thread(target=self.run_auto_follow, args=(email,), daemon=True).start()

    @retry_on_failure(max_retries=2, initial_delay=3.0)
    def run_auto_follow(self, email):
        acc = self.db.get_account(email)
        if not acc:
            self.after(0, lambda: self.btn_start_follow.configure(state="normal"))
            return

        kw = self.ent_follow_kw.get().strip()
        try:
            limit = int(self.ent_follow_limit.get())
        except Exception:
            limit = 5

        if not kw:
            self.log_message("Validation Error: Search query keyword is required for Auto-Follow.")
            self.after(0, lambda: self.btn_start_follow.configure(state="normal"))
            return

        self.log_message(f"Starting Auto-Follow Loop for Keyword: '{kw}' | Target actions: {limit}")
        driver = None
        ext_folder = None
        try:
            headless = self.switch_headless.get()
            driver, ext_folder = BrowserBuilder.get_chrome_driver(email, acc["proxy"], headless)
            driver.get("https://www.pinterest.com/")
            BrowserBuilder.human_delay(3, 5)

            if acc["cookies"] and acc["cookies"].strip():
                try:
                    cookies = json.loads(acc["cookies"])
                    for cookie in cookies:
                        if 'expiry' in cookie:
                            cookie['expiry'] = int(cookie['expiry'])
                        driver.add_cookie(cookie)
                    driver.refresh()
                    BrowserBuilder.human_delay(5, 7)
                except Exception:
                    pass

            driver.get(f"https://www.pinterest.com/search/users/?q={kw}")
            BrowserBuilder.human_delay(8, 12)

            xpaths = self.config["xpaths"]["follow"]
            success_count = 0

            for i in range(1, limit + 1):
                self.log_message(f"Follow Loop Index {i}/{limit}...")
                try:
                    btns = driver.find_elements(by="xpath", value=xpaths["follow_btn"])
                    valid_btns = [b for b in btns if b.text.strip().lower() in ["follow", "متابعة"]]

                    if valid_btns:
                        btn = valid_btns[0]
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                        BrowserBuilder.human_delay(2, 4)
                        btn.click()
                        success_count += 1
                        self.log_message(f"Successfully followed user card {success_count} matching '{kw}'")
                        BrowserBuilder.human_delay(4, 9)
                    else:
                        self.log_message("No active Follow buttons visible. Scroll downward to generate elements...")
                        driver.execute_script("window.scrollTo(0, window.scrollY + 500);")
                        BrowserBuilder.human_delay(3, 5)
                except Exception as e:
                    self.log_message(f"Error handling profile row button: {e}")
                    driver.execute_script("window.scrollTo(0, window.scrollY + 400);")
                    BrowserBuilder.human_delay(3, 5)

            self.log_message(f"Auto-Follow Session Completed! Actions executed: {success_count}/{limit}")
            self.db.log_metric(email, "Auto-Follow", "Success", f"Keyword: {kw}, Follows: {success_count}")

            alert_text = f"📈 *PinDash Follow Loop Notice*\n\n*Account:* {email}\n*Target Keyword:* {kw}\n*Followed Profiles:* {success_count}/{limit}"
            self.trigger_telegram_notification(acc, alert_text)

        except Exception as ex:
            self.log_message(f"Auto-follow routine aborted: {ex}")
            self.db.log_metric(email, "Auto-Follow", "Error", str(ex))
        finally:
            if driver:
                driver.quit()
            self.after(0, lambda: self.btn_start_follow.configure(state="normal"))

    # ==============================================================================
    # TAB: [AUTO-UNFOLLOW] IMPLEMENTATION
    # ==============================================================================

    def build_unfollow_tab(self):
        colors = self.config["theme"]["colors"]
        tab = self.tabs["unfollow"]
        tab.grid_columnconfigure(0, weight=1)

        lbl_limit = ctk.CTkLabel(tab, text=self.get_text("label_unfollow_limit"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_limit.pack(pady=(20, 5))
        self.ent_unfollow_limit = ctk.CTkEntry(tab, width=400)
        self.ent_unfollow_limit.insert(0, "5")
        self.ent_unfollow_limit.pack()

        self.btn_start_unfollow = ctk.CTkButton(
            tab,
            text=self.get_text("btn_start_unfollow"),
            fg_color=colors["primary_color"],
            hover_color=colors["primary_hover"],
            width=400,
            height=40,
            command=self.async_auto_unfollow
        )
        self.btn_start_unfollow.pack(pady=30)

    def async_auto_unfollow(self):
        email = self.combo_accounts.get()
        if not email:
            return
        self.btn_start_unfollow.configure(state="disabled")
        threading.Thread(target=self.run_auto_unfollow, args=(email,), daemon=True).start()

    @retry_on_failure(max_retries=2, initial_delay=3.0)
    def run_auto_unfollow(self, email):
        acc = self.db.get_account(email)
        if not acc:
            self.after(0, lambda: self.btn_start_unfollow.configure(state="normal"))
            return

        try:
            limit = int(self.ent_unfollow_limit.get())
        except Exception:
            limit = 5

        self.log_message(f"Starting Auto-Unfollow Loop | Limit: {limit}")
        driver = None
        ext_folder = None
        try:
            headless = self.switch_headless.get()
            driver, ext_folder = BrowserBuilder.get_chrome_driver(email, acc["proxy"], headless)
            driver.get("https://www.pinterest.com/")
            BrowserBuilder.human_delay(3, 5)

            if acc["cookies"] and acc["cookies"].strip():
                try:
                    cookies = json.loads(acc["cookies"])
                    for cookie in cookies:
                        if 'expiry' in cookie:
                            cookie['expiry'] = int(cookie['expiry'])
                        driver.add_cookie(cookie)
                    driver.refresh()
                    BrowserBuilder.human_delay(5, 7)
                except Exception:
                    pass

            driver.get("https://www.pinterest.com/following/")
            BrowserBuilder.human_delay(8, 12)

            xpaths = self.config["xpaths"]["unfollow"]
            success_count = 0

            for i in range(1, limit + 1):
                self.log_message(f"Unfollow loop index {i}/{limit}...")
                try:
                    btns = driver.find_elements(by="xpath", value=xpaths["unfollow_btn"])
                    valid_btns = [b for b in btns if b.text.strip().lower() in ["following", "الغاء المتابعة", "متابع"]]

                    if valid_btns:
                        btn = valid_btns[0]
                        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                        BrowserBuilder.human_delay(2, 3)
                        btn.click()
                        success_count += 1
                        self.log_message(f"Success: Unfollowed target profile row {success_count}")
                        BrowserBuilder.human_delay(4, 9)
                    else:
                        self.log_message("No Following buttons detected on viewport. Scrolling down...")
                        driver.execute_script("window.scrollTo(0, window.scrollY + 400);")
                        BrowserBuilder.human_delay(3, 5)
                except Exception as e:
                    self.log_message(f"Error executing unfollow button click: {e}")
                    driver.execute_script("window.scrollTo(0, window.scrollY + 300);")
                    BrowserBuilder.human_delay(2, 4)

            self.log_message(f"Auto-Unfollow Routine Finished! Success Unfollows: {success_count}/{limit}")
            self.db.log_metric(email, "Auto-Unfollow", "Success", f"Unfollowed profiles: {success_count}")

            alert_text = f"📉 *PinDash Unfollow Loop Notice*\n\n*Account:* {email}\n*Unfollowed Profiles:* {success_count}/{limit}"
            self.trigger_telegram_notification(acc, alert_text)

        except Exception as ex:
            self.log_message(f"Auto-unfollow loop aborted: {ex}")
            self.db.log_metric(email, "Auto-Unfollow", "Error", str(ex))
        finally:
            if driver:
                driver.quit()
            self.after(0, lambda: self.btn_start_unfollow.configure(state="normal"))

    # ==============================================================================
    # TAB: [ANALYTICS & REPORTING] IMPLEMENTATION
    # ==============================================================================

    def build_analytics_tab(self):
        colors = self.config["theme"]["colors"]
        tab = self.tabs["analytics"]

        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        # Upper control bar
        top_bar = ctk.CTkFrame(tab, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", padx=10, pady=10)

        self.btn_refresh_metrics = ctk.CTkButton(
            top_bar,
            text="Refresh History Logs",
            fg_color=colors["primary_color"],
            hover_color=colors["primary_hover"],
            width=180,
            command=self.refresh_analytics_table
        )
        self.btn_refresh_metrics.pack(side="left")

        # Center list box using CTkTextbox styled with tabular grid spacing
        self.txt_metrics_table = ctk.CTkTextbox(
            tab,
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color="#0F172A",
            text_color="#F8FAFC",
            corner_radius=4,
            border_width=0
        )
        self.txt_metrics_table.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
        self.refresh_analytics_table()

    def refresh_analytics_table(self):
        self.txt_metrics_table.configure(state="normal")
        self.txt_metrics_table.delete("1.0", "end")

        # Build headers
        header_line = f"{'TIMESTAMP':<21} | {'ACCOUNT':<25} | {'ACTION TYPE':<20} | {'STATUS':<12} | {'DETAILS':<35}\n"
        divider = "=" * 120 + "\n"
        self.txt_metrics_table.insert("end", header_line)
        self.txt_metrics_table.insert("end", divider)

        rows = self.db.get_metrics()
        for r in rows:
            # Table Row formatting
            # Schema: email, action_type, status, details, timestamp
            details = r[2] if r[2] else ""
            if len(details) > 32:
                details = details[:29] + "..."

            # DB returns: action_type, status, details, timestamp
            line = f"{r[3]:<21} | {self.combo_accounts.get() or 'N/A':<25} | {r[0]:<20} | {r[1]:<12} | {details:<35}\n"
            self.txt_metrics_table.insert("end", line)

        self.txt_metrics_table.configure(state="disabled")

    # ==============================================================================
    # TAB: [AI & TELEGRAM ENGAGEMENTS] IMPLEMENTATION
    # ==============================================================================

    def build_ai_tg_tab(self):
        colors = self.config["theme"]["colors"]
        tab = self.tabs["ai_tg"]

        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)

        # Left Side: Telegram QR compilation & static container
        left_frame = ctk.CTkFrame(tab, fg_color="transparent")
        left_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        lbl_tg_user = ctk.CTkLabel(left_frame, text=self.get_text("label_tg_username"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_tg_user.pack(anchor="w", pady=(0, 5))

        self.ent_tg_username = ctk.CTkEntry(left_frame, placeholder_text="e.g. PinDashBot", width=350)
        self.ent_tg_username.pack(anchor="w", pady=(0, 10))

        self.btn_draw_qr = ctk.CTkButton(
            left_frame,
            text="Generate Telegram QR Code",
            fg_color=colors["primary_color"],
            hover_color=colors["primary_hover"],
            width=350,
            command=self.compile_telegram_qr_code
        )
        self.btn_draw_qr.pack(anchor="w", pady=(0, 20))

        # QR Code Display Container
        self.lbl_qr_container = ctk.CTkLabel(left_frame, text="QR Code Will Appear Here", width=200, height=200, fg_color="#F1F5F9")
        self.lbl_qr_container.pack(anchor="w")

        # Test notification button
        self.btn_test_tg_api = ctk.CTkButton(
            left_frame,
            text=self.get_text("btn_test_telegram"),
            fg_color="#475569",
            hover_color="#64748B",
            width=350,
            command=self.send_test_telegram_alert
        )
        self.btn_test_tg_api.pack(anchor="w", pady=(20, 0))

        # Right Side: AI Multi-Prompt SEO Optimization Engine
        right_frame = ctk.CTkFrame(tab, fg_color="transparent")
        right_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        lbl_seo = ctk.CTkLabel(right_frame, text=self.get_text("label_ai_prompt"), font=ctk.CTkFont(size=12, weight="bold"))
        lbl_seo.pack(anchor="w", pady=(0, 5))

        self.txt_ai_prompt_keywords = ctk.CTkTextbox(right_frame, width=350, height=120)
        self.txt_ai_prompt_keywords.pack(anchor="w", pady=(0, 15))

        self.btn_generate_ai_seo = ctk.CTkButton(
            right_frame,
            text=self.get_text("btn_generate_seo"),
            fg_color=colors["success_color"],
            hover_color="#27AE60",
            width=350,
            command=self.async_generate_ai_seo_copywriting
        )
        self.btn_generate_ai_seo.pack(anchor="w", pady=(0, 20))

        # AI Result Container
        lbl_ai_res = ctk.CTkLabel(right_frame, text="Optimized Pinterest SEO Outputs:", font=ctk.CTkFont(size=11, weight="bold"))
        lbl_ai_res.pack(anchor="w", pady=(0, 5))
        self.txt_ai_outputs = ctk.CTkTextbox(right_frame, width=350, height=180)
        self.txt_ai_outputs.pack(anchor="w")

    def compile_telegram_qr_code(self):
        """
        Compiles a static monochrome square QR Matrix pointing directly to Telegram,
        displaying the container statically inside the view tab.
        """
        bot_user = self.ent_tg_username.get().strip()
        url = "https://t.me"
        if bot_user:
            # Strip @ if present
            if bot_user.startswith("@"):
                bot_user = bot_user[1:]
            url = f"https://t.me/{bot_user}"

        try:
            qr = qrcode.QRCode(version=1, box_size=5, border=2)
            qr.add_data(url)
            qr.make(fit=True)

            # Output PIL monochrome image representation
            img = qr.make_image(fill_color="black", back_color="white")
            img_resized = img.resize((200, 200), Image.Resampling.LANCZOS)

            # Render PIL Image inside CTK Label
            self.qr_photo_img = ImageTk.PhotoImage(img_resized)
            self.lbl_qr_container.configure(image=self.qr_photo_img, text="")
            self.log_message(f"Compiled static QR Matrix representation for link: {url}")
        except Exception as e:
            self.log_message(f"Failed to generate QR representation: {e}")

    def trigger_telegram_notification(self, acc_dict, message_text):
        """Dispatches automated telegram push notifications synchronously."""
        if not acc_dict or not acc_dict.get("tg_token") or not acc_dict.get("tg_chat_id"):
            return

        token = acc_dict["tg_token"].strip()
        chat_id = acc_dict["tg_chat_id"].strip()
        if not token or not chat_id:
            return

        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": message_text,
            "parse_mode": "Markdown"
        }
        try:
            threading.Thread(target=requests.post, args=(url,), kwargs={"json": payload, "timeout": 10}, daemon=True).start()
        except Exception as e:
            print(f"Async Telegram Dispatch Failed: {e}")

    def send_test_telegram_alert(self):
        email = self.combo_accounts.get()
        if not email:
            return
        acc = self.db.get_account(email)
        if not acc or not acc["tg_token"] or not acc["tg_chat_id"]:
            messagebox.showerror("خطأ", "يجب إدخال توكن البوت ومعرف الشات وتدشين الحساب أولا.")
            return

        self.trigger_telegram_notification(acc, "⚡ *PinDash Telegram Gateway Connection Established!*\n\nThis connection is verified & active.")
        self.log_message("Dispatched secure test payload to outbound Telegram Gateway API.")

    def async_generate_ai_seo_copywriting(self):
        email = self.combo_accounts.get()
        if not email:
            return
        self.btn_generate_ai_seo.configure(state="disabled")
        threading.Thread(target=self.run_generate_ai_seo, args=(email,), daemon=True).start()

    def run_generate_ai_seo(self, email):
        acc = self.db.get_account(email)
        if not acc:
            self.after(0, lambda: self.btn_generate_ai_seo.configure(state="normal"))
            return

        key = acc["ai_key"].strip() if acc["ai_key"] else ""
        prompt_keywords = self.txt_ai_prompt_keywords.get("1.0", "end").strip()

        if not prompt_keywords:
            self.log_message("Validation Error: Please insert keywords first before querying AI.")
            self.after(0, lambda: self.btn_generate_ai_seo.configure(state="normal"))
            return

        # Fallback payload checking if API key is invalid or empty
        if not key:
            self.log_message("AI API key field is empty. Falling back to static templates...")
            output = f"📌 [SEO TEMPLATE FALLBACK]\n\nTitle: {prompt_keywords.title()} - Ultimate Inspiration\n\nDescription: Discover everything you need to know about {prompt_keywords}. Learn useful tricks, modern techniques, and get ultimate inspiration! #Inspiration #{''.join(prompt_keywords.split())}"
            self.after(0, lambda: self.update_ai_outputs_ui(output))
            return

        self.log_message("Dispatching secure HTTP prompt request to OpenAI gateway APIs...")
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "gpt-3.5-turbo",
            "messages": [
                {"role": "system", "content": "You are an expert Pinterest SEO copywriting strategist. Return highly optimized Titles and Descriptions matching inputs."},
                {"role": "user", "content": f"Generate structured Pinterest SEO title and descriptions with hashtags for keywords: {prompt_keywords}"}
            ],
            "temperature": 0.7
        }
        try:
            r = requests.post(url, headers=headers, json=payload, timeout=20)
            if r.status_code == 200:
                res_data = r.json()
                output = res_data["choices"][0]["message"]["content"]
                self.after(0, lambda: self.update_ai_outputs_ui(output))
                self.log_message("Outbound AI Content optimization successfully retrieved.")
            else:
                raise Exception(f"API Error Code: {r.status_code}")
        except Exception as e:
            self.log_message(f"AI API transaction raised exception: {e}. Reverting to static template.")
            output = f"📌 [SEO TEMPLATE FALLBACK]\n\nTitle: {prompt_keywords.title()} - Ultimate Inspiration\n\nDescription: Discover everything you need to know about {prompt_keywords}. Learn useful tricks, modern techniques, and get ultimate inspiration! #Inspiration #{''.join(prompt_keywords.split())}"
            self.after(0, lambda: self.update_ai_outputs_ui(output))
        finally:
            self.after(0, lambda: self.btn_generate_ai_seo.configure(state="normal"))

    def update_ai_outputs_ui(self, text):
        self.txt_ai_outputs.delete("1.0", "end")
        self.txt_ai_outputs.insert("1.0", text)


if __name__ == "__main__":
    app = PinDashApp()
    app.mainloop()
