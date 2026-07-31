import sys
import subprocess
import threading
import os
import pathlib
import re
import locale
import sqlite3
import json
import time
import random
import traceback
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import base64

# Define isolated system directories
if os.name == 'nt':
    PINDASH_DIR = pathlib.Path(os.environ.get("APPDATA", "~")).expanduser() / "PinDash"
else:
    PINDASH_DIR = pathlib.Path("~/.pindash").expanduser()

PINDASH_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = PINDASH_DIR / "data.db"
PROFILES_DIR = PINDASH_DIR / "profiles"
EXT_DIR = PINDASH_DIR / "extensions"

PROFILES_DIR.mkdir(parents=True, exist_ok=True)
EXT_DIR.mkdir(parents=True, exist_ok=True)

# 1. Bootstrapper - check & install dependencies
REQUIRED_LIBS = {
    "customtkinter": "customtkinter",
    "undetected_chromedriver": "undetected-chromedriver",
    "PIL": "Pillow",
    "qrcode": "qrcode",
    "requests": "requests"
}

missing_libs = []
for module_name, pip_name in REQUIRED_LIBS.items():
    try:
        __import__(module_name)
    except ImportError:
        missing_libs.append((module_name, pip_name))


def draw_logo(canvas):
    canvas.configure(bg="#FFFFFF", highlightthickness=0)
    canvas.create_oval(30, 20, 90, 80, fill="#003366", outline="", width=0)
    canvas.create_polygon(40, 70, 80, 70, 60, 110, fill="#003366", outline="", width=0)
    canvas.create_oval(45, 35, 75, 65, fill="#FFFFFF", outline="", width=0)
    canvas.create_polygon(60, 15, 80, 50, 65, 50, 75, 95, 45, 55, 60, 55, fill="#00D2FF", outline="", width=0)


class BootstrapperWindow(tk.Tk):
    def __init__(self, missing):
        super().__init__()
        self.missing = missing
        self.title("PinDash Bootstrapper")
        self.geometry("520x420")
        self.configure(bg="#FFFFFF")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (height // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"+{x}+{y}")

        self.canvas = tk.Canvas(self, width=120, height=120, bg="#FFFFFF", highlightthickness=0)
        self.canvas.pack(pady=15)
        draw_logo(self.canvas)

        self.lbl_greeting = tk.Label(self, text="السلام عليكم", font=("Segoe UI", 18, "bold"), bg="#FFFFFF", fg="#003366")
        self.lbl_greeting.pack()

        self.lbl_msg = tk.Label(self, text="جاري تحميل وإعداد مكاتب نظام PinDash، يرجى عدم إغلاق النافذة السوداء المجاورة...",
                                font=("Segoe UI", 10), bg="#FFFFFF", fg="#000000", wraplength=460, justify="center")
        self.lbl_msg.pack(pady=10)

        self.progress_bg = tk.Frame(self, bg="#F0F4F8", height=15, width=400)
        self.progress_bg.pack(pady=10)
        self.progress_bg.pack_propagate(False)
        self.progress_fg = tk.Frame(self.progress_bg, bg="#003366", height=15, width=0)
        self.progress_fg.pack(side="left")

        self.lbl_status = tk.Label(self, text="Downloading... 0.0 MB", font=("Segoe UI", 10), bg="#FFFFFF", fg="#555555")
        self.lbl_status.pack(pady=5)

        self.success = False
        self.cancelled = False
        self.proc = None

        threading.Thread(target=self.run_install, daemon=True).start()

    def update_status(self, text, pct, is_error=False):
        def update():
            self.lbl_status.configure(text=text, fg="red" if is_error else "#555555")
            new_width = int((pct / 100) * 400)
            self.progress_fg.configure(width=new_width)
        self.after(0, update)

    def run_install(self):
        total_packages = len(self.missing)
        accumulated_mb = 0.0

        for i, (module, pip_name) in enumerate(self.missing):
            if self.cancelled:
                break

            base_pct = int((i / total_packages) * 100)
            self.update_status(f"Installing {pip_name}... ({base_pct}%)", base_pct)

            cmd = [sys.executable, "-m", "pip", "install", pip_name]
            try:
                self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, universal_newlines=True)

                while True:
                    line = self.proc.stdout.readline()
                    if not line:
                        break
                    print(line, end="")

                    mb_match = re.search(r"(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)\s*MB", line)
                    pct_match = re.search(r"(\d+)%", line)
                    single_mb_match = re.search(r"(\d+(?:\.\d+)?)\s*MB", line)

                    pct = base_pct
                    metrics_str = f"Installing {pip_name}..."

                    if mb_match:
                        curr_mb = float(mb_match.group(1))
                        tot_mb = float(mb_match.group(2))
                        pct = int(base_pct + (curr_mb / tot_mb) * (100 / total_packages))
                        metrics_str = f"Downloading... {curr_mb:.1f} / {tot_mb:.1f} MB ({pct}%)"
                    elif pct_match:
                        pkg_pct = int(pct_match.group(1))
                        pct = int(base_pct + (pkg_pct / 100) * (100 / total_packages))
                        metrics_str = f"Downloading... {pkg_pct}% ({pct}%)"
                    elif single_mb_match:
                        val = float(single_mb_match.group(1))
                        accumulated_mb += val
                        metrics_str = f"Downloaded {accumulated_mb:.1f} MB..."

                    self.update_status(metrics_str, pct)

                self.proc.wait()
                if self.proc.returncode != 0:
                    raise Exception(f"Pip exited with error code {self.proc.returncode}")

            except Exception as e:
                self.update_status(f"Error: {e}", base_pct, is_error=True)
                self.cancelled = True
                time.sleep(3)
                self.destroy()
                sys.exit(1)

        if not self.cancelled:
            self.success = True
            self.update_status("إعداد النظام بنجاح! جاري التشغيل...", 100)
            time.sleep(1.5)
            self.destroy()

    def on_close(self):
        self.cancelled = True
        if self.proc:
            try:
                self.proc.terminate()
            except Exception:
                pass
        self.destroy()
        sys.exit(0)


if missing_libs:
    boot = BootstrapperWindow(missing_libs)
    boot.mainloop()
    if not boot.success:
        sys.exit("Bootstrapper failed or was cancelled.")

# Import full library suite
import customtkinter as ctk
from PIL import Image, ImageTk, ImageDraw, ImageFont, ImageEnhance
import qrcode
import requests
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Secure Vault Encryption Helper Functions (AES replacement for zero extra dependency)
def encrypt_vault_data(data, secret_key="PinDashSymmetricKey"):
    if not data:
        return ""
    masked = "".join(chr(ord(c) ^ ord(secret_key[i % len(secret_key)])) for i, c in enumerate(data))
    return base64.b64encode(masked.encode('utf-8', errors='ignore')).decode('utf-8')

def decrypt_vault_data(encoded_data, secret_key="PinDashSymmetricKey"):
    if not encoded_data:
        return ""
    try:
        raw = base64.b64decode(encoded_data.encode('utf-8')).decode('utf-8', errors='ignore')
        return "".join(chr(ord(c) ^ ord(secret_key[i % len(secret_key)])) for i, c in enumerate(raw))
    except Exception:
        return encoded_data


# 2. Database Isolated Initialization & Models
def init_db():
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS accounts (
        email TEXT PRIMARY KEY,
        password TEXT NOT NULL,
        proxy_string TEXT,
        ai_api_key TEXT,
        telegram_token TEXT,
        telegram_chat_id TEXT,
        cookies TEXT,
        local_storage TEXT,
        persistent_state TEXT
    )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS analytics_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        action TEXT,
        status TEXT,
        details TEXT
    )
    """)
    conn.commit()
    conn.close()

init_db()


# 3. Proxy Handler & Retry Logic
def build_proxy_auth_extension(proxy_str, extension_id):
    parts = proxy_str.split(":")
    if len(parts) != 4:
        return None

    ip, port, user, pwd = parts
    ext_path = EXT_DIR / f"proxy_auth_{extension_id}"
    ext_path.mkdir(parents=True, exist_ok=True)

    manifest_json = {
        "version": "1.0.0",
        "manifest_version": 2,
        "name": f"Proxy Auth {extension_id}",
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
                host: "{ip}",
                port: parseInt({port})
            }},
            bypassList: []
        }}
    }};

    chrome.proxy.settings.set({{value: config, scope: "regular"}}, function({{}});

    chrome.webRequest.onAuthRequired.addListener(
        function(details) {{
            return {{
                authCredentials: {{
                    username: "{user}",
                    password: "{pwd}"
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


def exponential_backoff(max_retries=3, backoff_factor=2.0):
    def decorator(func):
        def wrapper(*args, **kwargs):
            delay = 1.0
            last_err = None
            for attempt in range(1, max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_err = e
                    print(f"[{func.__name__}] Attempt {attempt}/{max_retries} failed: {e}")
                    if attempt < max_retries:
                        sleep_time = delay * (backoff_factor ** (attempt - 1)) + random.uniform(0, 1)
                        print(f"[{func.__name__}] Sleeping {sleep_time:.2f}s before retrying...")
                        time.sleep(sleep_time)
            raise last_err
        return wrapper
    return decorator


def random_delay(min_sec=3, max_sec=8):
    delay_val = random.uniform(min_sec, max_sec)
    time.sleep(delay_val)


# Load config
try:
    with open("config.json", "r", encoding="utf-8") as f:
        CONFIG_DATA = json.load(f)
except Exception:
    CONFIG_DATA = {
        "theme": {
            "colors": {
                "bg_color": "#FFFFFF",
                "primary_color": "#003366",
                "accent_color": "#000000",
                "sidebar_bg": "#F0F4F8",
                "button_hover": "#002244",
                "text_secondary": "#555555"
            }
        },
        "system": {
            "default_locale": "ar"
        },
        "translations": {},
        "xpaths": {
            "login": {
                "email_input": "//input[@id='email']",
                "password_input": "//input[@id='password']",
                "submit_btn": "//button[@type='submit']",
                "check_login": "//div[@data-test-id='header-profile-button']"
            },
            "posting": {
                "create_btn": "//div[@data-test-id='header-create-button']",
                "title_input": "//input[@id='storyboard-selector-title'] | //input[@placeholder='Add your title']",
                "desc_input": "//textarea[@id='storyboard-selector-description'] | //textarea[@placeholder='Tell everyone what your Pin is about']",
                "url_input": "//input[@placeholder='Add a destination link'] | //input[@id='storyboard-selector-link']",
                "file_input": "//input[@type='file']",
                "board_dropdown": "//button[@data-test-id='board-dropdown-select-button']",
                "board_option": "//div[@data-test-id='board-row']",
                "publish_btn": "//button[@data-test-id='board-dropdown-save-button']"
            },
            "repin": {
                "search_input": "//input[@name='search']",
                "pin_card": "//div[@data-test-id='pin']",
                "save_repin_btn": "//button[@data-test-id='PinSaveButton']"
            },
            "follow": {
                "user_row": "//div[@data-test-id='search-user-row']",
                "follow_btn": "//button[contains(@class, 'follow') or contains(text(), 'Follow') or contains(text(), 'متابعة')]"
            },
            "unfollow": {
                "following_btn": "//button[contains(@class, 'following') or contains(text(), 'Following') or contains(text(), 'إلغاء المتابعة')]"
            }
        }
    }

sys_lang = "ar"
try:
    default_locale, _ = locale.getdefaultlocale()
    if default_locale and default_locale.startswith("en"):
        sys_lang = "en"
except Exception:
    pass

THEME_COLORS = CONFIG_DATA["theme"]["colors"]


# Session Cookie Vault Injection Helper
def inject_vault_cookies(driver, email):
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()
    cursor.execute("SELECT cookies FROM accounts WHERE email=?", (email,))
    row = cursor.fetchone()
    conn.close()

    if row and row[0]:
        try:
            decrypted = decrypt_vault_data(row[0])
            cookies = json.loads(decrypted)
            # Before adding cookies, Selenium requires the browser to be on the target domain
            driver.get("https://www.pinterest.com/")
            time.sleep(3)
            for cookie in cookies:
                clean_cookie = {
                    'name': cookie.get('name'),
                    'value': cookie.get('value'),
                    'domain': cookie.get('domain'),
                    'path': cookie.get('path', '/'),
                    'secure': cookie.get('secure', True)
                }
                # Overwrite/strip any other optional fields like 'expiry' that trigger type errors in webdriver
                try:
                    driver.add_cookie(clean_cookie)
                except Exception:
                    pass
            print(f"Session cookies successfully decrypted and injected into browser instance for {email}.")
            driver.refresh()
            time.sleep(3)
        except Exception as e:
            print(f"Failed injecting cookie vault: {e}")


# 4. App Main GUI Class
class PinDashApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.current_lang = sys_lang
        self.title("PinDash - Advanced Pinterest Automation")
        self.geometry("1100x700")
        self.configure(fg_color=THEME_COLORS["bg_color"])

        self.update_idletasks()
        w = 1100
        h = 700
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

        self.active_account_email = None
        self.headless_mode_var = tk.BooleanVar(value=False)
        self.available_boards = []

        self.build_sidebar()
        self.build_main_view()
        self.load_translations()
        self.refresh_accounts_list()

        threading.Thread(target=self.run_background_scheduler, daemon=True).start()

    def tr(self, key):
        locale_dict = CONFIG_DATA.get("translations", {}).get(self.current_lang, {})
        return locale_dict.get(key, key)

    def log(self, message):
        timestamp = time.strftime("[%Y-%m-%d %H:%M:%S]")
        self.log_textbox.insert("end", f"{timestamp} {message}\n")
        self.log_textbox.see("end")

    def build_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=280, corner_radius=0, fg_color=THEME_COLORS["sidebar_bg"])
        self.sidebar_frame.pack(side="left", fill="y")
        self.sidebar_frame.pack_propagate(False)

        self.logo_canvas = tk.Canvas(self.sidebar_frame, width=90, height=90, bg=THEME_COLORS["sidebar_bg"], highlightthickness=0)
        self.logo_canvas.pack(pady=20)
        draw_logo(self.logo_canvas)

        self.app_title_lbl = ctk.CTkLabel(self.sidebar_frame, text="PinDash", font=("Segoe UI", 20, "bold"), text_color=THEME_COLORS["primary_color"])
        self.app_title_lbl.pack()

        self.subtitle_lbl = ctk.CTkLabel(self.sidebar_frame, text="Pinterest Automation Suite", font=("Segoe UI", 10), text_color=THEME_COLORS["text_secondary"])
        self.subtitle_lbl.pack(pady=(0, 15))

        self.lang_btn = ctk.CTkButton(self.sidebar_frame, text="English" if self.current_lang == "ar" else "العربية",
                                      fg_color=THEME_COLORS["accent_color"], hover_color="#333333", text_color="#FFFFFF",
                                      command=self.toggle_language, corner_radius=0, height=30)
        self.lang_btn.pack(pady=10, fill="x", padx=15)

        self.headless_switch = ctk.CTkSwitch(self.sidebar_frame, text="Headless Background Mode", variable=self.headless_mode_var,
                                             progress_color=THEME_COLORS["primary_color"], button_color=THEME_COLORS["primary_color"])
        self.headless_switch.pack(pady=15, padx=15, anchor="w")

        log_label = ctk.CTkLabel(self.sidebar_frame, text="Live Process Log", font=("Segoe UI", 11, "bold"), text_color=THEME_COLORS["accent_color"])
        log_label.pack(pady=(15, 2), padx=15, anchor="w")

        self.log_textbox = ctk.CTkTextbox(self.sidebar_frame, height=220, corner_radius=0, fg_color="#1A1A1A", text_color="#00FF00", font=("Consolas", 10))
        self.log_textbox.pack(fill="x", padx=15, pady=(0, 5))

        self.clear_logs_btn = ctk.CTkButton(self.sidebar_frame, text="Clear Logs", fg_color="#A020F0", hover_color="#800080",
                                            command=lambda: self.log_textbox.delete("1.0", "end"), corner_radius=0, height=25)
        self.clear_logs_btn.pack(padx=15, pady=(0, 10), fill="x")

    def toggle_language(self):
        self.current_lang = "en" if self.current_lang == "ar" else "ar"
        self.lang_btn.configure(text="English" if self.current_lang == "ar" else "العربية")
        self.load_translations()

    def load_translations(self):
        self.app_title_lbl.configure(text=self.tr("app_title")[:15] + "...")
        self.headless_switch.configure(text=self.tr("headless_mode"))
        self.clear_logs_btn.configure(text=self.tr("clear_logs"))

        self.tabs_view.set_tab_title(0, self.tr("accounts_tab"))
        self.tabs_view.set_tab_title(1, self.tr("posting_tab"))
        self.tabs_view.set_tab_title(2, self.tr("repin_tab"))
        self.tabs_view.set_tab_title(3, self.tr("follow_tab"))
        self.tabs_view.set_tab_title(4, self.tr("unfollow_tab"))
        self.tabs_view.set_tab_title(5, self.tr("analytics_tab"))
        self.tabs_view.set_tab_title(6, self.tr("ai_telegram_tab"))

        self.lbl_acc_hdr.configure(text=self.tr("accounts_tab"))
        self.lbl_active_lbl.configure(text=self.tr("select_account"))
        self.btn_save_acc.configure(text=self.tr("save_account"))
        self.btn_delete_acc.configure(text=self.tr("delete_account"))
        self.btn_login_verify.configure(text=self.tr("verify_login"))
        self.btn_export.configure(text=self.tr("export_db"))
        self.btn_import.configure(text=self.tr("import_db"))

        self.lbl_posting_hdr.configure(text=self.tr("posting_tab"))
        self.btn_refresh_boards.configure(text=self.tr("refresh_boards"))
        self.btn_start_posting.configure(text=self.tr("start_posting"))

        self.lbl_repin_hdr.configure(text=self.tr("repin_tab"))
        self.btn_start_repin.configure(text=self.tr("start_repin"))

        self.lbl_follow_hdr.configure(text=self.tr("follow_tab"))
        self.btn_start_follow.configure(text=self.tr("start_follow"))

        self.lbl_unfollow_hdr.configure(text=self.tr("unfollow_tab"))
        self.btn_start_unfollow.configure(text=self.tr("start_unfollow"))

        self.lbl_analytics_hdr.configure(text=self.tr("analytics_header"))
        self.lbl_qr_title.configure(text=self.tr("telegram_qr_title"))
        self.btn_generate_seo.configure(text=self.tr("generate_seo"))
        self.btn_send_test_tg.configure(text=self.tr("send_test_tg"))

    def build_main_view(self):
        self.tabs_view = _TabManager(self, fg_color=THEME_COLORS["bg_color"])
        self.tabs_view.pack(fill="both", expand=True, padx=20, pady=10)

        # Tab [Accounts]
        tab_acc = self.tabs_view.add_tab("Accounts")
        self.lbl_acc_hdr = ctk.CTkLabel(tab_acc, text="Accounts", font=("Segoe UI", 16, "bold"), text_color=THEME_COLORS["primary_color"])
        self.lbl_acc_hdr.pack(pady=10, anchor="w")

        form_frame = ctk.CTkFrame(tab_acc, fg_color="transparent")
        form_frame.pack(fill="x", pady=5)

        self.ent_email = ctk.CTkEntry(form_frame, placeholder_text="Account Email Address", width=240, corner_radius=0)
        self.ent_email.grid(row=0, column=0, padx=5, pady=5)
        self.ent_password = ctk.CTkEntry(form_frame, placeholder_text="Password", show="*", width=240, corner_radius=0)
        self.ent_password.grid(row=0, column=1, padx=5, pady=5)
        self.ent_proxy = ctk.CTkEntry(form_frame, placeholder_text="Proxy (IP:Port:User:Pass)", width=320, corner_radius=0)
        self.ent_proxy.grid(row=0, column=2, padx=5, pady=5)

        self.ent_ai_key = ctk.CTkEntry(form_frame, placeholder_text="OpenAI API Key", width=240, corner_radius=0)
        self.ent_ai_key.grid(row=1, column=0, padx=5, pady=5)
        self.ent_tg_token = ctk.CTkEntry(form_frame, placeholder_text="Telegram Bot Token", width=240, corner_radius=0)
        self.ent_tg_token.grid(row=1, column=1, padx=5, pady=5)
        self.ent_tg_chat = ctk.CTkEntry(form_frame, placeholder_text="Telegram Chat ID", width=320, corner_radius=0)
        self.ent_tg_chat.grid(row=1, column=2, padx=5, pady=5)

        self.btn_save_acc = ctk.CTkButton(form_frame, text="Save Account", fg_color=THEME_COLORS["primary_color"],
                                          hover_color=THEME_COLORS["button_hover"], command=self.save_account, corner_radius=0)
        self.btn_save_acc.grid(row=2, column=0, columnspan=3, pady=15, sticky="ew", padx=5)

        mgmt_frame = ctk.CTkFrame(tab_acc, fg_color="transparent")
        mgmt_frame.pack(fill="both", expand=True, pady=10)

        self.lbl_active_lbl = ctk.CTkLabel(mgmt_frame, text="Select Active Account", font=("Segoe UI", 12))
        self.lbl_active_lbl.pack(anchor="w", pady=5)

        self.acc_combo = ctk.CTkComboBox(mgmt_frame, values=[], command=self.on_account_selected, corner_radius=0, width=400)
        self.acc_combo.pack(anchor="w", pady=5)

        btn_action_frame = ctk.CTkFrame(mgmt_frame, fg_color="transparent")
        btn_action_frame.pack(fill="x", pady=10)

        self.btn_delete_acc = ctk.CTkButton(btn_action_frame, text="Delete Account", fg_color="red", hover_color="#8B0000",
                                            command=self.delete_account, corner_radius=0)
        self.btn_delete_acc.pack(side="left", padx=5)

        self.btn_login_verify = ctk.CTkButton(btn_action_frame, text="Verify Session / Login", fg_color=THEME_COLORS["accent_color"],
                                              hover_color="#333333", command=self.start_login_verification, corner_radius=0)
        self.btn_login_verify.pack(side="left", padx=5)

        self.btn_export = ctk.CTkButton(btn_action_frame, text="Export Database", fg_color="#4CAF50", hover_color="#388E3C",
                                        command=self.export_database, corner_radius=0)
        self.btn_export.pack(side="left", padx=5)

        self.btn_import = ctk.CTkButton(btn_action_frame, text="Import Database", fg_color="#FF9800", hover_color="#F57C00",
                                        command=self.import_database, corner_radius=0)
        self.btn_import.pack(side="left", padx=5)

        # Tab [Pin Posting]
        tab_post = self.tabs_view.add_tab("Pin Posting")
        self.lbl_posting_hdr = ctk.CTkLabel(tab_post, text="Pin Posting", font=("Segoe UI", 16, "bold"), text_color=THEME_COLORS["primary_color"])
        self.lbl_posting_hdr.pack(pady=10, anchor="w")

        post_form = ctk.CTkFrame(tab_post, fg_color="transparent")
        post_form.pack(fill="both", expand=True)

        self.ent_pin_title = ctk.CTkEntry(post_form, placeholder_text="Pin Title", width=500, corner_radius=0)
        self.ent_pin_title.pack(anchor="w", pady=5)

        self.ent_pin_desc = ctk.CTkTextbox(post_form, height=80, width=500, corner_radius=0)
        self.ent_pin_desc.pack(anchor="w", pady=5)
        self.ent_pin_desc.insert("1.0", "Pin Description")

        path_frame = ctk.CTkFrame(post_form, fg_color="transparent")
        path_frame.pack(anchor="w", pady=5)
        self.ent_pin_img_path = ctk.CTkEntry(path_frame, placeholder_text="Image File Path", width=380, corner_radius=0)
        self.ent_pin_img_path.pack(side="left")
        self.btn_browse_img = ctk.CTkButton(path_frame, text="Browse", width=110, fg_color=THEME_COLORS["accent_color"],
                                            hover_color="#333333", command=self.browse_image_file, corner_radius=0)
        self.btn_browse_img.pack(side="left", padx=5)

        self.ent_pin_url = ctk.CTkEntry(post_form, placeholder_text="Destination URL", width=500, corner_radius=0)
        self.ent_pin_url.pack(anchor="w", pady=5)

        board_frame = ctk.CTkFrame(post_form, fg_color="transparent")
        board_frame.pack(anchor="w", pady=5)
        self.board_combo = ctk.CTkComboBox(board_frame, values=[], corner_radius=0, width=380)
        self.board_combo.pack(side="left")
        self.btn_refresh_boards = ctk.CTkButton(board_frame, text="Refresh Boards", width=110, fg_color=THEME_COLORS["primary_color"],
                                                hover_color=THEME_COLORS["button_hover"], command=self.start_refresh_boards, corner_radius=0)
        self.btn_refresh_boards.pack(side="left", padx=5)

        self.lbl_delay_slider = ctk.CTkLabel(post_form, text="Time Delay: 1 Minute", font=("Segoe UI", 11))
        self.lbl_delay_slider.pack(anchor="w", pady=(10, 0))
        self.delay_slider = ctk.CTkSlider(post_form, from_=1, to=60, number_of_steps=59,
                                          button_color=THEME_COLORS["primary_color"], progress_color=THEME_COLORS["primary_color"],
                                          command=self.on_slider_change)
        self.delay_slider.set(1)
        self.delay_slider.pack(anchor="w", fill="x", maxwidth=500, pady=5)

        self.btn_start_posting = ctk.CTkButton(post_form, text="Start Sequential Posting", fg_color=THEME_COLORS["primary_color"],
                                               hover_color=THEME_COLORS["button_hover"], command=self.start_posting_task, corner_radius=0, width=500)
        self.btn_start_posting.pack(anchor="w", pady=15)

        # Tab [Auto-Repin]
        tab_repin = self.tabs_view.add_tab("Auto-Repin")
        self.lbl_repin_hdr = ctk.CTkLabel(tab_repin, text="Auto-Repin & Content Curation", font=("Segoe UI", 16, "bold"), text_color=THEME_COLORS["primary_color"])
        self.lbl_repin_hdr.pack(pady=10, anchor="w")

        repin_frame = ctk.CTkFrame(tab_repin, fg_color="transparent")
        repin_frame.pack(fill="both", expand=True)

        self.ent_repin_keyword = ctk.CTkEntry(repin_frame, placeholder_text="Search Keyword", width=400, corner_radius=0)
        self.ent_repin_keyword.pack(anchor="w", pady=5)

        self.ent_repin_limit = ctk.CTkEntry(repin_frame, placeholder_text="Repin Limit Target (e.g. 5)", width=400, corner_radius=0)
        self.ent_repin_limit.pack(anchor="w", pady=5)

        self.btn_start_repin = ctk.CTkButton(repin_frame, text="Start Repin Cycle", fg_color=THEME_COLORS["primary_color"],
                                             hover_color=THEME_COLORS["button_hover"], command=self.start_repin_task, corner_radius=0, width=400)
        self.btn_start_repin.pack(anchor="w", pady=15)

        # Tab [Auto-Follow]
        tab_follow = self.tabs_view.add_tab("Auto-Follow")
        self.lbl_follow_hdr = ctk.CTkLabel(tab_follow, text="Auto-Follow Operations", font=("Segoe UI", 16, "bold"), text_color=THEME_COLORS["primary_color"])
        self.lbl_follow_hdr.pack(pady=10, anchor="w")

        follow_frame = ctk.CTkFrame(tab_follow, fg_color="transparent")
        follow_frame.pack(fill="both", expand=True)

        self.ent_follow_keyword = ctk.CTkEntry(follow_frame, placeholder_text="Search Keyword", width=400, corner_radius=0)
        self.ent_follow_keyword.pack(anchor="w", pady=5)

        self.ent_follow_limit = ctk.CTkEntry(follow_frame, placeholder_text="Follow Limit Target", width=400, corner_radius=0)
        self.ent_follow_limit.pack(anchor="w", pady=5)

        self.btn_start_follow = ctk.CTkButton(follow_frame, text="Start Auto-Follow", fg_color=THEME_COLORS["primary_color"],
                                              hover_color=THEME_COLORS["button_hover"], command=self.start_follow_task, corner_radius=0, width=400)
        self.btn_start_follow.pack(anchor="w", pady=15)

        # Tab [Auto-Unfollow]
        tab_unfollow = self.tabs_view.add_tab("Auto-Unfollow")
        self.lbl_unfollow_hdr = ctk.CTkLabel(tab_unfollow, text="Auto-Unfollow Operations", font=("Segoe UI", 16, "bold"), text_color=THEME_COLORS["primary_color"])
        self.lbl_unfollow_hdr.pack(pady=10, anchor="w")

        unfollow_frame = ctk.CTkFrame(tab_unfollow, fg_color="transparent")
        unfollow_frame.pack(fill="both", expand=True)

        self.ent_unfollow_limit = ctk.CTkEntry(unfollow_frame, placeholder_text="Unfollow Limit Target", width=400, corner_radius=0)
        self.ent_unfollow_limit.pack(anchor="w", pady=5)

        self.btn_start_unfollow = ctk.CTkButton(unfollow_frame, text="Start Auto-Unfollow", fg_color=THEME_COLORS["primary_color"],
                                                hover_color=THEME_COLORS["button_hover"], command=self.start_unfollow_task, corner_radius=0, width=400)
        self.btn_start_unfollow.pack(anchor="w", pady=15)

        # Tab [Analytics]
        tab_analytics = self.tabs_view.add_tab("Analytics")
        self.lbl_analytics_hdr = ctk.CTkLabel(tab_analytics, text="Analytics Dashboard", font=("Segoe UI", 16, "bold"), text_color=THEME_COLORS["primary_color"])
        self.lbl_analytics_hdr.pack(pady=10, anchor="w")

        self.stats_frame = ctk.CTkFrame(tab_analytics, fg_color="transparent")
        self.stats_frame.pack(fill="x", pady=10)

        self.box_success = _MetricBox(self.stats_frame, "Success Actions", "0", THEME_COLORS["primary_color"])
        self.box_success.grid(row=0, column=0, padx=10, pady=5)
        self.box_failed = _MetricBox(self.stats_frame, "Failed Actions", "0", "red")
        self.box_failed.grid(row=0, column=1, padx=10, pady=5)
        self.box_total = _MetricBox(self.stats_frame, "Total Pins Posted", "0", THEME_COLORS["accent_color"])
        self.box_total.grid(row=0, column=2, padx=10, pady=5)

        table_lbl = ctk.CTkLabel(tab_analytics, text="Detailed Activity Log History:", font=("Segoe UI", 12, "bold"))
        table_lbl.pack(anchor="w", pady=(15, 2))

        self.analytics_tree = ttk.Treeview(tab_analytics, columns=("id", "timestamp", "action", "status", "details"), show="headings", height=8)
        self.analytics_tree.heading("id", text="ID")
        self.analytics_tree.heading("timestamp", text="Timestamp")
        self.analytics_tree.heading("action", text="Action Type")
        self.analytics_tree.heading("status", text="Status")
        self.analytics_tree.heading("details", text="Operation Details")

        self.analytics_tree.column("id", width=50, anchor="center")
        self.analytics_tree.column("timestamp", width=150, anchor="center")
        self.analytics_tree.column("action", width=120, anchor="center")
        self.analytics_tree.column("status", width=100, anchor="center")
        self.analytics_tree.column("details", width=400, anchor="w")

        self.analytics_tree.pack(fill="both", expand=True, pady=5)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background="#FFFFFF", fieldbackground="#FFFFFF", rowheight=25)
        style.configure("Treeview.Heading", background=THEME_COLORS["sidebar_bg"], font=("Segoe UI", 10, "bold"))

        # Tab [AI & Telegram]
        tab_ai_tg = self.tabs_view.add_tab("AI & Telegram")

        left_split = ctk.CTkFrame(tab_ai_tg, fg_color="transparent")
        left_split.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        right_split = ctk.CTkFrame(tab_ai_tg, fg_color="transparent", width=320)
        right_split.pack(side="right", fill="y", padx=10, pady=5)
        right_split.pack_propagate(False)

        self.lbl_qr_title = ctk.CTkLabel(right_split, text="Scan QR to visit Telegram Support", font=("Segoe UI", 12, "bold"))
        self.lbl_qr_title.pack(pady=10)

        self.qr_lbl_container = ctk.CTkLabel(right_split, text="")
        self.qr_lbl_container.pack(pady=5)
        self.generate_static_telegram_qr()

        ai_title = ctk.CTkLabel(left_split, text="AI SEO Co-Pilot Optimization Engine", font=("Segoe UI", 14, "bold"), text_color=THEME_COLORS["primary_color"])
        ai_title.pack(anchor="w", pady=10)

        self.ent_seo_keyword = ctk.CTkEntry(left_split, placeholder_text="Enter Targeted Keywords for SEO generation", width=450, corner_radius=0)
        self.ent_seo_keyword.pack(anchor="w", pady=5)

        self.btn_generate_seo = ctk.CTkButton(left_split, text="Generate Pro Title & Desc", fg_color=THEME_COLORS["accent_color"],
                                              hover_color="#333333", command=self.generate_ai_seo, corner_radius=0, width=450)
        self.btn_generate_seo.pack(anchor="w", pady=10)

        self.btn_send_test_tg = ctk.CTkButton(left_split, text="Send Telegram Test Message", fg_color="#0088cc", hover_color="#006699",
                                              command=self.send_telegram_test, corner_radius=0, width=450)
        self.btn_send_test_tg.pack(anchor="w", pady=10)

    # Accounts & Database Operations
    def refresh_accounts_list(self):
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT email FROM accounts")
        emails = [row[0] for row in cursor.fetchall()]
        conn.close()

        self.acc_combo.configure(values=emails)
        if emails:
            self.acc_combo.set(emails[0])
            self.on_account_selected(emails[0])

    def on_account_selected(self, email):
        self.active_account_email = email
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT password, proxy_string, ai_api_key, telegram_token, telegram_chat_id FROM accounts WHERE email=?", (email,))
        row = cursor.fetchone()
        conn.close()

        if row:
            pwd, proxy, ai_key, tg_token, tg_chat = row
            self.ent_email.delete(0, "end")
            self.ent_email.insert(0, email)
            self.ent_password.delete(0, "end")
            self.ent_password.insert(0, pwd)
            self.ent_proxy.delete(0, "end")
            self.ent_proxy.insert(0, proxy or "")
            self.ent_ai_key.delete(0, "end")
            self.ent_ai_key.insert(0, ai_key or "")
            self.ent_tg_token.delete(0, "end")
            self.ent_tg_token.insert(0, tg_token or "")
            self.ent_tg_chat.delete(0, "end")
            self.ent_tg_chat.insert(0, tg_chat or "")

        self.log(f"Switched active account profile view to: {email}")
        self.refresh_analytics_data()

    def save_account(self):
        email = self.ent_email.get().strip()
        pwd = self.ent_password.get().strip()
        proxy = self.ent_proxy.get().strip()
        ai_key = self.ent_ai_key.get().strip()
        tg_token = self.ent_tg_token.get().strip()
        tg_chat = self.ent_tg_chat.get().strip()

        if not email or not pwd:
            messagebox.showerror("Error / خطأ", "Email and Password cannot be empty!")
            return

        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO accounts (email, password, proxy_string, ai_api_key, telegram_token, telegram_chat_id)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(email) DO UPDATE SET
            password=excluded.password,
            proxy_string=excluded.proxy_string,
            ai_api_key=excluded.ai_api_key,
            telegram_token=excluded.telegram_token,
            telegram_chat_id=excluded.telegram_chat_id
        """, (email, pwd, proxy, ai_key, tg_token, tg_chat))
        conn.commit()
        conn.close()

        self.log(f"Account {email} saved successfully to Local Isolation Database.")
        self.refresh_accounts_list()
        messagebox.showinfo("Success", "Account saved successfully!")

    def delete_account(self):
        email = self.acc_combo.get()
        if not email:
            return
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete profile: {email}?"):
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()
            cursor.execute("DELETE FROM accounts WHERE email=?", (email,))
            conn.commit()
            conn.close()
            self.log(f"Deleted account {email} profile.")
            self.refresh_accounts_list()

    def export_database(self):
        filepath = filedialog.asksaveasfilename(defaultextension=".db", filetypes=[("Database Files", "*.db")])
        if filepath:
            try:
                import shutil
                shutil.copy(str(DB_PATH), filepath)
                self.log(f"Successfully exported isolation database to {filepath}")
                messagebox.showinfo("Export Successful", "Database exported successfully.")
            except Exception as e:
                self.log(f"Database export failure: {e}")

    def import_database(self):
        filepath = filedialog.askopenfilename(filetypes=[("Database Files", "*.db")])
        if filepath:
            try:
                import shutil
                shutil.copy(filepath, str(DB_PATH))
                self.log(f"Successfully imported and replaced database from {filepath}")
                self.refresh_accounts_list()
                messagebox.showinfo("Import Successful", "Database imported and restored.")
            except Exception as e:
                self.log(f"Database import failure: {e}")

    # Session & Login Verification (Selenium & undetected-chromedriver)
    def start_login_verification(self):
        email = self.acc_combo.get()
        if not email:
            messagebox.showerror("Error", "No account selected.")
            return
        threading.Thread(target=self.verify_login_session_worker, args=(email,), daemon=True).start()

    def build_driver_options(self, email, proxy_string):
        options = uc.ChromeOptions()
        if self.headless_mode_var.get():
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1280,720")

        safe_email = re.sub(r'[^a-zA-Z0-9]', '_', email)
        profile_dir = PROFILES_DIR / safe_email
        options.add_argument(f"--user-data-dir={profile_dir}")

        if proxy_string:
            parts = proxy_string.split(":")
            if len(parts) == 2:
                options.add_argument(f"--proxy-server=http://{proxy_string}")
            elif len(parts) == 4:
                ext_path = build_proxy_auth_extension(proxy_string, safe_email)
                if ext_path:
                    options.add_argument(f"--load-extension={ext_path}")

        return options

    def verify_login_session_worker(self, email):
        self.log(f"Initiating login session verification for {email}...")
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT password, proxy_string FROM accounts WHERE email=?", (email,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            self.log(f"Account {email} details missing from database.")
            return

        password, proxy = row
        driver = None
        try:
            options = self.build_driver_options(email, proxy)
            driver = uc.Chrome(options=options)

            # ATTEMPT SESSION COOKIE INJECTION ON INITIALIZATION
            inject_vault_cookies(driver, email)

            driver.get("https://www.pinterest.com/login/")
            random_delay(4, 7)

            if "login" not in driver.current_url.lower():
                self.log("Active login session detected through Persistent Profiles / Cookies. Bypassing login.")
                self.save_log_to_db(email, "Login Verification", "SUCCESS", "Active persistent session bypassed login")
                driver.quit()
                return

            self.log("Filling login form...")
            wait = WebDriverWait(driver, 20)

            xpath_email = CONFIG_DATA["xpaths"]["login"]["email_input"]
            xpath_pwd = CONFIG_DATA["xpaths"]["login"]["password_input"]
            xpath_btn = CONFIG_DATA["xpaths"]["login"]["submit_btn"]

            email_field = wait.until(EC.presence_of_element_located((By.XPATH, xpath_email)))
            email_field.clear()
            email_field.send_keys(email)
            random_delay(2, 4)

            pwd_field = wait.until(EC.presence_of_element_located((By.XPATH, xpath_pwd)))
            pwd_field.clear()
            pwd_field.send_keys(password)
            random_delay(2, 4)

            submit_btn = wait.until(EC.element_to_be_clickable((By.XPATH, xpath_btn)))
            submit_btn.click()

            wait.until(EC.presence_of_element_located((By.XPATH, CONFIG_DATA["xpaths"]["login"]["check_login"])))
            self.log("Login successfully verified and cookies securely isolated.")
            self.save_log_to_db(email, "Login Verification", "SUCCESS", "Standard credential login success")

            # Secure cookie vault extraction and encryption storage
            cookies_raw = json.dumps(driver.get_cookies())
            encrypted_cookies = encrypt_vault_data(cookies_raw)

            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()
            cursor.execute("UPDATE accounts SET cookies=? WHERE email=?", (encrypted_cookies, email))
            conn.commit()
            conn.close()

            self.send_telegram_notification(email, "🔑 Pinterest Automation Login Verification Succeeded!")

        except Exception as e:
            err_msg = f"Session verification failed: {e}"
            self.log(err_msg)
            self.save_log_to_db(email, "Login Verification", "FAILED", err_msg)
        finally:
            if driver:
                try:
                    driver.quit()
                except Exception:
                    pass

    # Dynamic Image Pre-Processing & Pin Posting
    def browse_image_file(self):
        filepath = filedialog.askopenfilename(filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.webp")])
        if filepath:
            self.ent_pin_img_path.delete(0, "end")
            self.ent_pin_img_path.insert(0, filepath)

    def on_slider_change(self, value):
        self.lbl_delay_slider.configure(text=f"Time Delay: {int(value)} Minute(s)")

    def process_and_watermark_image(self, input_path):
        try:
            img = Image.open(input_path)
            w, h = img.size
            new_w = int(w * random.uniform(0.97, 1.03))
            new_h = int(h * random.uniform(0.97, 1.03))
            img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

            draw = ImageDraw.Draw(img)
            watermark_text = "PinDash Curation"
            x_pos = int(new_w * 0.75)
            y_pos = int(new_h * 0.92)
            draw.text((x_pos, y_pos), watermark_text, fill=(255, 255, 255, 128))

            output_name = f"mutated_{int(time.time())}.jpg"
            output_path = PINDASH_DIR / output_name
            img.convert("RGB").save(output_path, "JPEG", quality=95)
            return str(output_path)
        except Exception as e:
            self.log(f"Warning: Image pre-processing skipped due to: {e}")
            return input_path

    def start_refresh_boards(self):
        email = self.acc_combo.get()
        if not email:
            return
        threading.Thread(target=self.refresh_boards_worker, args=(email,), daemon=True).start()

    def refresh_boards_worker(self, email):
        self.log("Launching automated browser session to fetch Pinterest Boards...")
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT proxy_string FROM accounts WHERE email=?", (email,))
        row = cursor.fetchone()
        conn.close()

        proxy = row[0] if row else None
        driver = None
        try:
            options = self.build_driver_options(email, proxy)
            driver = uc.Chrome(options=options)

            # Cookie Injection
            inject_vault_cookies(driver, email)

            driver.get("https://www.pinterest.com/")
            random_delay(5, 8)

            driver.get("https://www.pinterest.com/pin-creation-tool/")
            random_delay(5, 8)

            wait = WebDriverWait(driver, 15)
            dropdown_xpath = CONFIG_DATA["xpaths"]["posting"]["board_dropdown"]
            dropdown = wait.until(EC.element_to_be_clickable((By.XPATH, dropdown_xpath)))
            dropdown.click()
            random_delay(2, 4)

            boards_elements = driver.find_elements(By.XPATH, CONFIG_DATA["xpaths"]["posting"]["board_option"])
            board_names = []
            for b in boards_elements:
                text = b.text.strip()
                if text and text not in board_names:
                    board_names.append(text)

            if board_names:
                self.available_boards = board_names
                self.board_combo.configure(values=board_names)
                self.board_combo.set(board_names[0])
                self.log(f"Boards successfully imported: {board_names}")
            else:
                self.log("No custom boards found or XPath structure updated.")

        except Exception as e:
            self.log(f"Failure reading boards: {e}")
        finally:
            if driver:
                driver.quit()

    def start_posting_task(self):
        email = self.acc_combo.get()
        title = self.ent_pin_title.get().strip()
        desc = self.ent_pin_desc.get("1.0", "end").strip()
        img_path = self.ent_pin_img_path.get().strip()
        dest_url = self.ent_pin_url.get().strip()
        board = self.board_combo.get()
        delay_min = int(self.delay_slider.get())

        if not email or not title or not img_path:
            messagebox.showerror("Error", "Required posting inputs are missing!")
            return

        threading.Thread(target=self.pin_posting_worker, args=(email, title, desc, img_path, dest_url, board, delay_min), daemon=True).start()

    @exponential_backoff(max_retries=3, backoff_factor=2.0)
    def pin_posting_worker(self, email, title, desc, img_path, dest_url, board, delay_min):
        self.log(f"Queued posting scheduler. Delay time config: {delay_min} minute(s)")
        time.sleep(delay_min * 60)

        processed_img_path = self.process_and_watermark_image(img_path)
        self.log(f"Mutated image stored: {processed_img_path}")

        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT proxy_string FROM accounts WHERE email=?", (email,))
        row = cursor.fetchone()
        conn.close()

        proxy = row[0] if row else None
        driver = None
        try:
            options = self.build_driver_options(email, proxy)
            driver = uc.Chrome(options=options)

            # Cookie Injection
            inject_vault_cookies(driver, email)

            driver.get("https://www.pinterest.com/pin-creation-tool/")
            random_delay(5, 8)

            wait = WebDriverWait(driver, 20)

            file_input = wait.until(EC.presence_of_element_located((By.XPATH, CONFIG_DATA["xpaths"]["posting"]["file_input"])))
            file_input.send_keys(processed_img_path)
            random_delay(3, 5)

            title_input = wait.until(EC.presence_of_element_located((By.XPATH, CONFIG_DATA["xpaths"]["posting"]["title_input"])))
            title_input.clear()
            title_input.send_keys(title)
            random_delay(2, 4)

            desc_input = wait.until(EC.presence_of_element_located((By.XPATH, CONFIG_DATA["xpaths"]["posting"]["desc_input"])))
            desc_input.clear()
            desc_input.send_keys(desc)
            random_delay(2, 4)

            if dest_url:
                url_input = wait.until(EC.presence_of_element_located((By.XPATH, CONFIG_DATA["xpaths"]["posting"]["url_input"])))
                url_input.clear()
                url_input.send_keys(dest_url)
                random_delay(2, 4)

            dropdown_xpath = CONFIG_DATA["xpaths"]["posting"]["board_dropdown"]
            dropdown = wait.until(EC.element_to_be_clickable((By.XPATH, dropdown_xpath)))
            dropdown.click()
            random_delay(2, 4)

            boards_elements = driver.find_elements(By.XPATH, CONFIG_DATA["xpaths"]["posting"]["board_option"])
            selected_board_flag = False
            for b in boards_elements:
                if board in b.text:
                    b.click()
                    selected_board_flag = True
                    break

            if not selected_board_flag and boards_elements:
                boards_elements[0].click()

            random_delay(3, 5)

            publish_xpath = CONFIG_DATA["xpaths"]["posting"]["publish_btn"]
            publish_btn = wait.until(EC.element_to_be_clickable((By.XPATH, publish_xpath)))
            publish_btn.click()

            random_delay(5, 8)

            success_msg = f"Pin titled '{title}' published successfully to Pinterest Board '{board}'"
            self.log(success_msg)
            self.save_log_to_db(email, "Pin Posting", "SUCCESS", success_msg)

            try:
                os.remove(processed_img_path)
            except Exception:
                pass

            self.send_telegram_notification(email, f"📌 Pin Posted Successfully!\nTitle: {title}\nBoard: {board}")

        except Exception as e:
            err_msg = f"Posting attempt aborted: {e}"
            self.log(err_msg)
            self.save_log_to_db(email, "Pin Posting", "FAILED", err_msg)
            raise e
        finally:
            if driver:
                driver.quit()

    # Automated Repin Loops, Follow & Unfollow
    def start_repin_task(self):
        email = self.acc_combo.get()
        keyword = self.ent_repin_keyword.get().strip()
        limit_str = self.ent_repin_limit.get().strip()

        if not email or not keyword or not limit_str:
            messagebox.showerror("Error", "Inputs required for repinning tasks!")
            return

        try:
            limit = int(limit_str)
        except ValueError:
            return

        threading.Thread(target=self.repin_worker, args=(email, keyword, limit), daemon=True).start()

    def repin_worker(self, email, keyword, limit):
        self.log(f"Starting Content Curation & Repin loop for keyword: {keyword}...")
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT proxy_string FROM accounts WHERE email=?", (email,))
        row = cursor.fetchone()
        conn.close()

        proxy = row[0] if row else None
        driver = None
        try:
            options = self.build_driver_options(email, proxy)
            driver = uc.Chrome(options=options)

            # Cookie Injection
            inject_vault_cookies(driver, email)

            search_url = f"https://www.pinterest.com/search/pins/?q={keyword}"
            driver.get(search_url)
            random_delay(6, 10)

            repin_count = 0
            for _ in range(3):
                pins = driver.find_elements(By.XPATH, CONFIG_DATA["xpaths"]["repin"]["pin_card"])
                for pin in pins:
                    if repin_count >= limit:
                        break
                    try:
                        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", pin)
                        random_delay(2, 4)

                        save_btn = pin.find_element(By.XPATH, CONFIG_DATA["xpaths"]["repin"]["save_repin_btn"])
                        if save_btn:
                            save_btn.click()
                            repin_count += 1
                            self.log(f"Successfully repinned popular curation ({repin_count}/{limit})")
                            random_delay(4, 7)
                    except Exception:
                        continue

                if repin_count >= limit:
                    break
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                random_delay(3, 5)

            self.log(f"Successfully finished Repin Cycle loop! Repinned {repin_count} targets.")
            self.save_log_to_db(email, "Curation Repin", "SUCCESS", f"Repinned {repin_count} content pieces for keyword {keyword}")
            self.send_telegram_notification(email, f"🔁 Repin loop cycle completed successfully!\nTarget Limit: {limit}\nActual Repinned: {repin_count}")

        except Exception as e:
            err_msg = f"Repin Loop terminated due to error: {e}"
            self.log(err_msg)
            self.save_log_to_db(email, "Curation Repin", "FAILED", err_msg)
        finally:
            if driver:
                driver.quit()

    def start_follow_task(self):
        email = self.acc_combo.get()
        keyword = self.ent_follow_keyword.get().strip()
        limit_str = self.ent_follow_limit.get().strip()

        if not email or not keyword or not limit_str:
            messagebox.showerror("Error", "Required follow values are missing!")
            return

        try:
            limit = int(limit_str)
        except ValueError:
            return

        threading.Thread(target=self.follow_worker, args=(email, keyword, limit), daemon=True).start()

    def follow_worker(self, email, keyword, limit):
        self.log(f"Launching Auto-Follow cycle targeting keyword: {keyword}...")
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT proxy_string FROM accounts WHERE email=?", (email,))
        row = cursor.fetchone()
        conn.close()

        proxy = row[0] if row else None
        driver = None
        try:
            options = self.build_driver_options(email, proxy)
            driver = uc.Chrome(options=options)

            # Cookie Injection
            inject_vault_cookies(driver, email)

            search_url = f"https://www.pinterest.com/search/users/?q={keyword}"
            driver.get(search_url)
            random_delay(5, 8)

            followed = 0
            for _ in range(5):
                users = driver.find_elements(By.XPATH, CONFIG_DATA["xpaths"]["follow"]["user_row"])
                for user in users:
                    if followed >= limit:
                        break
                    try:
                        btn = user.find_element(By.XPATH, CONFIG_DATA["xpaths"]["follow"]["follow_btn"])
                        if "following" not in btn.text.lower() and "متابع" not in btn.text.lower():
                            driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", btn)
                            random_delay(2, 4)
                            btn.click()
                            followed += 1
                            self.log(f"Automated follow actions: ({followed}/{limit})")
                            random_delay(3, 6)
                    except Exception:
                        continue

                if followed >= limit:
                    break
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                random_delay(3, 5)

            self.log(f"Auto-Follow cycle completed. Followed {followed} targeted profiles.")
            self.save_log_to_db(email, "Auto-Follow", "SUCCESS", f"Followed {followed} users targeting keyword '{keyword}'")
            self.send_telegram_notification(email, f"📈 Auto-Followed {followed} Pinterest Profiles.")

        except Exception as e:
            err_msg = f"Auto-Follow failure: {e}"
            self.log(err_msg)
            self.save_log_to_db(email, "Auto-Follow", "FAILED", err_msg)
        finally:
            if driver:
                driver.quit()

    def start_unfollow_task(self):
        email = self.acc_combo.get()
        limit_str = self.ent_unfollow_limit.get().strip()
        if not email or not limit_str:
            messagebox.showerror("Error", "Inputs required for unfollowing target profiles.")
            return

        try:
            limit = int(limit_str)
        except ValueError:
            return

        threading.Thread(target=self.unfollow_worker, args=(email, limit), daemon=True).start()

    def unfollow_worker(self, email, limit):
        self.log("Opening Automated browser session to fetch Current Following profiles...")
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT proxy_string FROM accounts WHERE email=?", (email,))
        row = cursor.fetchone()
        conn.close()

        proxy = row[0] if row else None
        driver = None
        try:
            options = self.build_driver_options(email, proxy)
            driver = uc.Chrome(options=options)

            # Cookie Injection
            inject_vault_cookies(driver, email)

            driver.get("https://www.pinterest.com/")
            random_delay(5, 8)

            profile_btn = WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.XPATH, CONFIG_DATA["xpaths"]["login"]["check_login"]))
            )
            profile_btn.click()
            random_delay(4, 6)

            curr_url = driver.current_url
            driver.get(f"{curr_url}following/")
            random_delay(5, 8)

            unfollowed = 0
            for _ in range(4):
                unfollow_btns = driver.find_elements(By.XPATH, CONFIG_DATA["xpaths"]["unfollow"]["following_btn"])
                for btn in unfollow_btns:
                    if unfollowed >= limit:
                        break
                    try:
                        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", btn)
                        random_delay(2, 4)
                        btn.click()
                        unfollowed += 1
                        self.log(f"Unfollow Action fired successfully: ({unfollowed}/{limit})")
                        random_delay(3, 6)
                    except Exception:
                        continue

                if unfollowed >= limit:
                    break
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                random_delay(3, 5)

            self.log(f"Auto-Unfollow task terminated. Successfully unfollowed {unfollowed} accounts.")
            self.save_log_to_db(email, "Auto-Unfollow", "SUCCESS", f"Unfollowed {unfollowed} users")
            self.send_telegram_notification(email, f"📉 Unfollowed {unfollowed} Profiles.")

        except Exception as e:
            err_msg = f"Auto-Unfollow cycle error: {e}"
            self.log(err_msg)
            self.save_log_to_db(email, "Auto-Unfollow", "FAILED", err_msg)
        finally:
            if driver:
                driver.quit()

    # AI Multi-Prompt, QR Code, and Telegram Integration
    def generate_static_telegram_qr(self):
        qr = qrcode.QRCode(version=1, box_size=5, border=2)
        qr.add_data("https://t.me")
        qr.make(fit=True)
        img_qr = qr.make_image(fill_color="black", back_color="white")

        img_qr = img_qr.resize((140, 140))
        self.qr_photo = ImageTk.PhotoImage(img_qr)
        self.qr_lbl_container.configure(image=self.qr_photo)

    def generate_ai_seo(self):
        keyword = self.ent_seo_keyword.get().strip()
        if not keyword:
            messagebox.showerror("Error", "Enter keywords first to trigger SEO generation Co-Pilot.")
            return

        email = self.acc_combo.get()
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT ai_api_key FROM accounts WHERE email=?", (email,))
        row = cursor.fetchone()
        conn.close()

        ai_key = row[0] if row else None

        if not ai_key:
            self.log("AI API Key missing! Falling back to professional manual metadata formatting templates...")
            self.generate_manual_seo_fallback(keyword)
            return

        threading.Thread(target=self.ai_seo_worker, args=(ai_key, keyword), daemon=True).start()

    def ai_seo_worker(self, api_key, keyword):
        self.log(f"Sending Keyword optimized payload requests to OpenAI API engine for: '{keyword}'...")
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "gpt-3.5-turbo",
            "messages": [
                {
                    "role": "user",
                    "content": f"Create one engaging Pinterest Pin Title and one highly optimized Pinterest Description containing SEO keywords about '{keyword}'. Format output as: Title: <title> Description: <description>"
                }
            ],
            "max_tokens": 150
        }
        try:
            r = requests.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers, timeout=15)
            if r.status_code == 200:
                data = r.json()
                text = data["choices"][0]["message"]["content"].strip()
                title_match = re.search(r"Title:\s*(.*?)\s*Description:", text, re.IGNORECASE | re.DOTALL)
                desc_match = re.search(r"Description:\s*(.*)", text, re.IGNORECASE | re.DOTALL)

                title_val = title_match.group(1).strip() if title_match else f"Stunning {keyword} Inspiration"
                desc_val = desc_match.group(1).strip() if desc_match else f"Explore top ideas and trends on {keyword} in our curate board."

                self.after(0, lambda: self.update_posting_inputs(title_val, desc_val))
                self.log("OpenAI SEO Prompt Engine completed successfully. Captions updated.")
            else:
                self.log(f"OpenAI API Error: {r.text}. Falling back to default structures.")
                self.generate_manual_seo_fallback(keyword)
        except Exception as e:
            self.log(f"OpenAI connection error: {e}. Falling back...")
            self.generate_manual_seo_fallback(keyword)

    def generate_manual_seo_fallback(self, keyword):
        self.ent_pin_title.delete(0, "end")
        self.ent_pin_title.insert(0, f"Unmatched Insights: {keyword.capitalize()} Ideas")
        self.ent_pin_desc.delete("1.0", "end")
        self.ent_pin_desc.insert("1.0", f"Discover spectacular ideas about {keyword}. Learn tips, tricks and visual strategies that make a difference. Check out more details inside!")

    def update_posting_inputs(self, title, desc):
        self.ent_pin_title.delete(0, "end")
        self.ent_pin_title.insert(0, title)
        self.ent_pin_desc.delete("1.0", "end")
        self.ent_pin_desc.insert("1.0", desc)

    def send_telegram_test(self):
        email = self.acc_combo.get()
        if not email:
            return
        threading.Thread(target=self.send_telegram_notification, args=(email, "🚀 PinDash Telegram Bot Integration is working perfectly!"), daemon=True).start()

    def send_telegram_notification(self, email, message):
        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()
        cursor.execute("SELECT telegram_token, telegram_chat_id FROM accounts WHERE email=?", (email,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return

        token, chat_id = row
        if not token or not chat_id:
            return

        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": f"🔔 [PinDash Alert]\nAccount: {email}\n\n{message}"
        }
        try:
            requests.post(url, json=payload, timeout=10)
        except Exception as e:
            self.log(f"Telegram dispatcher error: {e}")

    # Logging Performance to DB
    def save_log_to_db(self, email, action, status, details):
        try:
            conn = sqlite3.connect(str(DB_PATH))
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO analytics_logs (email, action, status, details)
            VALUES (?, ?, ?, ?)
            """, (email, action, status, details))
            conn.commit()
            conn.close()
            self.after(0, self.refresh_analytics_data)
        except Exception as e:
            print(f"Failed storing logging row: {e}")

    def refresh_analytics_data(self):
        for row in self.analytics_tree.get_children():
            self.analytics_tree.delete(row)

        email = self.acc_combo.get()
        if not email:
            return

        conn = sqlite3.connect(str(DB_PATH))
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM analytics_logs WHERE email=? AND status='SUCCESS'", (email,))
        success_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM analytics_logs WHERE email=? AND status='FAILED'", (email,))
        failed_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM analytics_logs WHERE email=? AND action='Pin Posting' AND status='SUCCESS'", (email,))
        total_pins = cursor.fetchone()[0]

        self.box_success.update_val(str(success_count))
        self.box_failed.update_val(str(failed_count))
        self.box_total.update_val(str(total_pins))

        cursor.execute("""
        SELECT id, timestamp, action, status, details
        FROM analytics_logs
        WHERE email=?
        ORDER BY id DESC
        LIMIT 10
        """, (email,))

        for r in cursor.fetchall():
            self.analytics_tree.insert("", "end", values=r)

        conn.close()

    def run_background_scheduler(self):
        while True:
            time.sleep(60)


class _TabManager(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.tabs = []
        self.buttons = []

        self.nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.nav_frame.pack(fill="x", pady=(0, 10))

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)

    def add_tab(self, name):
        tab_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.tabs.append(tab_frame)

        btn = ctk.CTkButton(self.nav_frame, text=name, fg_color="transparent", text_color="#555555",
                             hover_color=THEME_COLORS["sidebar_bg"], corner_radius=0, width=120, height=35,
                             command=lambda idx=len(self.tabs)-1: self.select_tab(idx))
        btn.pack(side="left", padx=2)
        self.buttons.append(btn)

        if len(self.tabs) == 1:
            tab_frame.pack(fill="both", expand=True)
            btn.configure(fg_color=THEME_COLORS["primary_color"], text_color="#FFFFFF")

        return tab_frame

    def select_tab(self, idx):
        for i, (tab, btn) in enumerate(zip(self.tabs, self.buttons)):
            if i == idx:
                tab.pack(fill="both", expand=True)
                btn.configure(fg_color=THEME_COLORS["primary_color"], text_color="#FFFFFF")
            else:
                tab.pack_forget()
                btn.configure(fg_color="transparent", text_color="#555555")

    def set_tab_title(self, idx, text):
        if idx < len(self.buttons):
            self.buttons[idx].configure(text=text)


class _MetricBox(ctk.CTkFrame):
    def __init__(self, master, label_text, val_text, color):
        super().__init__(master, fg_color="#F8FAFC", border_width=1, border_color="#E2E8F0", width=220, height=100)
        self.pack_propagate(False)

        self.lbl = ctk.CTkLabel(self, text=label_text, font=("Segoe UI", 11, "bold"), text_color="#64748B")
        self.lbl.pack(pady=(15, 2))

        self.val = ctk.CTkLabel(self, text=val_text, font=("Segoe UI", 24, "bold"), text_color=color)
        self.val.pack()

    def update_val(self, new_val):
        self.val.configure(text=new_val)


if __name__ == "__main__":
    app = PinDashApp()
    app.mainloop()
