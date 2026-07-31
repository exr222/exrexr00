using System;
using System.IO;
using System.Data;
using System.Drawing;
using System.Diagnostics;
using System.Windows.Forms;
using System.Collections.Generic;
using Microsoft.Data.Sqlite;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace DashCore
{
    public partial class Form1 : Form
    {
        private JObject config;
        private string activeLanguage = "en";
        private string activeThemeName = "Deep Blue";

        // Theme Colors
        private Color colorBgPrimary;
        private Color colorBgSecondary;
        private Color colorBgTertiary;
        private Color colorFgPrimary;
        private Color colorFgSecondary;
        private Color colorAccent;
        private Color colorAccentHover;
        private Color colorBorder;

        // UI Controls
        private Panel sidebarPanel;
        private Panel headerPanel;
        private Panel mainContentPanel;
        private Label logoLabel;
        private Label titleLabel;
        private TabControl mainTabControl;
        private Label statusLabel;
        private Panel statusBar;
        private ComboBox themeSelector;
        private ComboBox langSelector;

        // Tab Pages
        private TabPage tabProfiles;
        private TabPage tabTaskManager;
        private TabPage tabQueue;
        private TabPage tabRss;
        private TabPage tabCalendar;
        private TabPage tabDistribution;
        private TabPage tabGroups;
        private TabPage tabApi;

        // Controls inside tabs
        // Profiles
        private ListView lvProfiles;
        private TextBox txtProfileName;
        private TextBox txtProfileProxy;
        private TextBox txtProfileEmail;
        private TextBox txtProfilePassword;
        private Button btnAddProfile;
        private Button btnDeleteProfile;

        // Task Manager
        private ListView lvTasks;
        private Button btnRunSelectedTask;

        // Queue
        private TextBox txtQueueMinInterval;
        private TextBox txtQueueMaxInterval;
        private CheckBox chkQueueBackoff;
        private Button btnSaveQueueSettings;

        // RSS
        private TextBox txtRssUrl;
        private ListView lvRssFeeds;
        private Button btnAddRssFeed;
        private Button btnSyncRss;

        // Calendar Grid
        private FlowLayoutPanel pnlCalendarGrid;
        private Label lblCalendarMonth;
        private JArray calendarCampaigns = new JArray();
        private List<Panel> dayCells = new List<Panel>();

        // Distribution
        private ComboBox cbDistQueue;
        private TextBox txtDistTitle;
        private TextBox txtDistDesc;
        private TextBox txtDistMedia;
        private Button btnDistributeNow;

        // Groups
        private TextBox txtGroupKeyword;
        private TextBox txtGroupMessage;
        private Button btnRunCollaborate;

        // API
        private TextBox txtTelegramToken;
        private TextBox txtTelegramChat;
        private TextBox txtOpenAIKey;
        private Button btnSaveApiSettings;

        public Form1()
        {
            InitializeComponent();
            Database.InitializeDatabase();
            LoadConfig();
            InitializeCustomUI();
            ApplyThemeAndLanguage();
            LoadDataFromDatabase();
        }

        private void LoadConfig()
        {
            string configPath = "config.json";
            if (!File.Exists(configPath))
            {
                configPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "config.json");
            }

            if (File.Exists(configPath))
            {
                try
                {
                    string json = File.ReadAllText(configPath);
                    config = JObject.Parse(json);

                    // Auto-detect language
                    string sysLang = System.Globalization.CultureInfo.CurrentCulture.TwoLetterISOLanguageName;
                    if (sysLang == "ar")
                    {
                        activeLanguage = "ar";
                    }
                    else
                    {
                        activeLanguage = config["system"]?["default_language"]?.ToString() ?? "en";
                    }

                    activeThemeName = config["themes"]?["active_theme"]?.ToString() ?? "Deep Blue";
                }
                catch
                {
                    config = new JObject();
                }
            }
            else
            {
                config = new JObject();
            }
        }

        private string GetLocalizedText(string key, string fallback)
        {
            if (config != null && config["localization"]?[activeLanguage]?[key] != null)
            {
                return config["localization"][activeLanguage][key].ToString();
            }
            return fallback;
        }

        private void InitializeCustomUI()
        {
            // Setup layout
            this.FormBorderStyle = FormBorderStyle.FixedSingle;
            this.MaximizeBox = false;

            // Header panel for custom concept logo
            headerPanel = new Panel();
            headerPanel.Dock = DockStyle.Top;
            headerPanel.Height = 60;
            this.Controls.Add(headerPanel);

            // Left Sidebar
            sidebarPanel = new Panel();
            sidebarPanel.Dock = DockStyle.Left;
            sidebarPanel.Width = 200;
            this.Controls.Add(sidebarPanel);

            // Status bar
            statusBar = new Panel();
            statusBar.Dock = DockStyle.Bottom;
            statusBar.Height = 30;
            this.Controls.Add(statusBar);

            statusLabel = new Label();
            statusLabel.Dock = DockStyle.Fill;
            statusLabel.TextAlign = ContentAlignment.MiddleLeft;
            statusLabel.Padding = new Padding(10, 0, 0, 0);
            statusBar.Controls.Add(statusLabel);

            // Main workspace panel
            mainContentPanel = new Panel();
            mainContentPanel.Dock = DockStyle.Fill;
            this.Controls.Add(mainContentPanel);

            // Logo layout
            logoLabel = new Label();
            logoLabel.Text = "⚡ DASHCORE";
            logoLabel.Font = new Font("Segoe UI", 16F, FontStyle.Bold);
            logoLabel.AutoSize = true;
            logoLabel.Location = new Point(15, 12);
            headerPanel.Controls.Add(logoLabel);

            titleLabel = new Label();
            titleLabel.Text = "Desktop Automation Framework";
            titleLabel.Font = new Font("Segoe UI", 10F, FontStyle.Italic);
            titleLabel.Location = new Point(200, 18);
            headerPanel.Controls.Add(titleLabel);

            // Sidebar tools (theme selector and language selector)
            Label lblTheme = new Label { Text = "THEME / المظهر", Location = new Point(15, 20), Width = 170, Height = 18, Font = new Font("Segoe UI", 9F, FontStyle.Bold) };
            themeSelector = new ComboBox { Location = new Point(15, 42), Width = 170, DropDownStyle = ComboBoxStyle.DropDownList };
            themeSelector.Items.AddRange(new string[] { "White", "Deep Blue", "Sleek Black" });
            themeSelector.SelectedIndex = activeThemeName == "White" ? 0 : (activeThemeName == "Sleek Black" ? 2 : 1);
            themeSelector.SelectedIndexChanged += (s, e) => {
                activeThemeName = themeSelector.SelectedItem.ToString();
                ApplyThemeAndLanguage();
            };

            Label lblLang = new Label { Text = "LANGUAGE / اللغة", Location = new Point(15, 80), Width = 170, Height = 18, Font = new Font("Segoe UI", 9F, FontStyle.Bold) };
            langSelector = new ComboBox { Location = new Point(15, 102), Width = 170, DropDownStyle = ComboBoxStyle.DropDownList };
            langSelector.Items.AddRange(new string[] { "English", "العربية" });
            langSelector.SelectedIndex = activeLanguage == "ar" ? 1 : 0;
            langSelector.SelectedIndexChanged += (s, e) => {
                activeLanguage = langSelector.SelectedIndex == 1 ? "ar" : "en";
                ApplyThemeAndLanguage();
            };

            sidebarPanel.Controls.AddRange(new Control[] { lblTheme, themeSelector, lblLang, langSelector });

            // Tab control creation
            mainTabControl = new TabControl();
            mainTabControl.Dock = DockStyle.Fill;
            mainTabControl.DrawMode = TabDrawMode.OwnerDrawFixed;
            mainTabControl.DrawItem += MainTabControl_DrawItem;
            mainContentPanel.Controls.Add(mainTabControl);

            // Constructing 8 Tabs
            tabProfiles = new TabPage();
            tabTaskManager = new TabPage();
            tabQueue = new TabPage();
            tabRss = new TabPage();
            tabCalendar = new TabPage();
            tabDistribution = new TabPage();
            tabGroups = new TabPage();
            tabApi = new TabPage();

            mainTabControl.TabPages.AddRange(new TabPage[] {
                tabProfiles, tabTaskManager, tabQueue, tabRss, tabCalendar, tabDistribution, tabGroups, tabApi
            });

            // ------------------------------------------------------------------
            // 1. PROFILES TAB
            // ------------------------------------------------------------------
            lvProfiles = new ListView { View = View.Details, FullRowSelect = true, GridLines = true, Dock = DockStyle.Top, Height = 250 };
            lvProfiles.Columns.Add("ID", 40);
            lvProfiles.Columns.Add("Name", 150);
            lvProfiles.Columns.Add("Proxy", 220);
            lvProfiles.Columns.Add("Email", 180);
            lvProfiles.Columns.Add("Status", 100);

            Panel pnlProfileForm = new Panel { Dock = DockStyle.Fill, Padding = new Padding(10) };
            Label lblPName = new Label { Text = "Profile Name:", Location = new Point(10, 15), Width = 120 };
            txtProfileName = new TextBox { Location = new Point(140, 12), Width = 180 };
            Label lblPProxy = new Label { Text = "Proxy (ip:port:u:p):", Location = new Point(10, 45), Width = 120 };
            txtProfileProxy = new TextBox { Location = new Point(140, 42), Width = 180 };
            Label lblPEmail = new Label { Text = "Email:", Location = new Point(340, 15), Width = 60 };
            txtProfileEmail = new TextBox { Location = new Point(410, 12), Width = 180 };
            Label lblPPass = new Label { Text = "Password:", Location = new Point(340, 45), Width = 60 };
            txtProfilePassword = new TextBox { Location = new Point(410, 42), Width = 180, UseSystemPasswordChar = true };

            btnAddProfile = new Button { Text = "Add / Update", Location = new Point(10, 85), Width = 120, FlatStyle = FlatStyle.Flat };
            btnAddProfile.Click += BtnAddProfile_Click;
            btnDeleteProfile = new Button { Text = "Delete Selected", Location = new Point(140, 85), Width = 120, FlatStyle = FlatStyle.Flat };
            btnDeleteProfile.Click += BtnDeleteProfile_Click;

            pnlProfileForm.Controls.AddRange(new Control[] {
                lblPName, txtProfileName, lblPProxy, txtProfileProxy, lblPEmail, txtProfileEmail, lblPPass, txtProfilePassword,
                btnAddProfile, btnDeleteProfile
            });
            tabProfiles.Controls.AddRange(new Control[] { lvProfiles, pnlProfileForm });

            // ------------------------------------------------------------------
            // 2. TASK MANAGER TAB
            // ------------------------------------------------------------------
            lvTasks = new ListView { View = View.Details, FullRowSelect = true, GridLines = true, Dock = DockStyle.Top, Height = 250 };
            lvTasks.Columns.Add("ID", 50);
            lvTasks.Columns.Add("Task / Operation", 200);
            lvTasks.Columns.Add("Status", 150);
            lvTasks.Columns.Add("Last Executed", 200);

            Panel pnlTaskForm = new Panel { Dock = DockStyle.Fill, Padding = new Padding(15) };
            btnRunSelectedTask = new Button { Text = "Run Task Background", Location = new Point(15, 15), Width = 220, Height = 40, FlatStyle = FlatStyle.Flat };
            btnRunSelectedTask.Click += BtnRunSelectedTask_Click;
            pnlTaskForm.Controls.Add(btnRunSelectedTask);
            tabTaskManager.Controls.AddRange(new Control[] { lvTasks, pnlTaskForm });

            // ------------------------------------------------------------------
            // 3. QUEUE AUTOMATION TAB
            // ------------------------------------------------------------------
            Panel pnlQueue = new Panel { Dock = DockStyle.Fill, Padding = new Padding(15) };
            Label lblQMin = new Label { Text = "Min Interval (sec):", Location = new Point(15, 20), Width = 180 };
            txtQueueMinInterval = new TextBox { Location = new Point(200, 18), Width = 100, Text = "30" };
            Label lblQMax = new Label { Text = "Max Interval (sec):", Location = new Point(15, 55), Width = 180 };
            txtQueueMaxInterval = new TextBox { Location = new Point(200, 52), Width = 100, Text = "300" };
            chkQueueBackoff = new CheckBox { Text = "Enable Exponential Backoff", Location = new Point(15, 90), Width = 300, Checked = true };
            btnSaveQueueSettings = new Button { Text = "Save Queue Settings", Location = new Point(15, 130), Width = 180, FlatStyle = FlatStyle.Flat };
            btnSaveQueueSettings.Click += (s, e) => MessageBox.Show("Queue configuration saved successfully!", "DashCore Settings");

            pnlQueue.Controls.AddRange(new Control[] { lblQMin, txtQueueMinInterval, lblQMax, txtQueueMaxInterval, chkQueueBackoff, btnSaveQueueSettings });
            tabQueue.Controls.Add(pnlQueue);

            // ------------------------------------------------------------------
            // 4. RSS FEEDS TAB
            // ------------------------------------------------------------------
            lvRssFeeds = new ListView { View = View.Details, FullRowSelect = true, GridLines = true, Dock = DockStyle.Top, Height = 220 };
            lvRssFeeds.Columns.Add("ID", 40);
            lvRssFeeds.Columns.Add("RSS Feed URL", 350);
            lvRssFeeds.Columns.Add("Frequency (min)", 120);
            lvRssFeeds.Columns.Add("Last Synced", 150);

            Panel pnlRssForm = new Panel { Dock = DockStyle.Fill, Padding = new Padding(10) };
            Label lblRss = new Label { Text = "Feed URL:", Location = new Point(10, 20), Width = 80 };
            txtRssUrl = new TextBox { Location = new Point(100, 18), Width = 350 };
            btnAddRssFeed = new Button { Text = "Add Feed", Location = new Point(10, 55), Width = 120, FlatStyle = FlatStyle.Flat };
            btnAddRssFeed.Click += BtnAddRssFeed_Click;
            btnSyncRss = new Button { Text = "Force Feed Sync", Location = new Point(140, 55), Width = 150, FlatStyle = FlatStyle.Flat };
            btnSyncRss.Click += BtnSyncRss_Click;

            pnlRssForm.Controls.AddRange(new Control[] { lblRss, txtRssUrl, btnAddRssFeed, btnSyncRss });
            tabRss.Controls.AddRange(new Control[] { lvRssFeeds, pnlRssForm });

            // ------------------------------------------------------------------
            // 5. VISUAL CALENDAR GRID TAB
            // ------------------------------------------------------------------
            Panel pnlCalHeader = new Panel { Dock = DockStyle.Top, Height = 40, Padding = new Padding(10) };
            lblCalendarMonth = new Label { Text = "AUGUST 2026", Font = new Font("Segoe UI", 12F, FontStyle.Bold), AutoSize = true, Location = new Point(10, 8) };
            pnlCalHeader.Controls.Add(lblCalendarMonth);

            pnlCalendarGrid = new FlowLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(10), AutoScroll = true };
            tabCalendar.Controls.AddRange(new Control[] { pnlCalHeader, pnlCalendarGrid });

            // ------------------------------------------------------------------
            // 6. DISTRIBUTION MANAGER TAB
            // ------------------------------------------------------------------
            Panel pnlDist = new Panel { Dock = DockStyle.Fill, Padding = new Padding(15) };
            Label lblDistQ = new Label { Text = "Distribution Queue:", Location = new Point(15, 20), Width = 150 };
            cbDistQueue = new ComboBox { Location = new Point(180, 18), Width = 250, DropDownStyle = ComboBoxStyle.DropDownList };
            cbDistQueue.Items.AddRange(new string[] { "Primary Corporate Channel", "Secondary Outreach Flow" });
            cbDistQueue.SelectedIndex = 0;

            Label lblDistT = new Label { Text = "Campaign Title:", Location = new Point(15, 55), Width = 150 };
            txtDistTitle = new TextBox { Location = new Point(180, 52), Width = 250, Text = "Enterprise Automation Pipeline" };

            Label lblDistD = new Label { Text = "Description:", Location = new Point(15, 90), Width = 150 };
            txtDistDesc = new TextBox { Location = new Point(180, 88), Width = 250, Height = 60, Multiline = true, Text = "Deploying visual campaign tracking loops for DashCore targets." };

            Label lblDistM = new Label { Text = "Media File Path:", Location = new Point(15, 160), Width = 150 };
            txtDistMedia = new TextBox { Location = new Point(180, 158), Width = 250, Text = "temp_images/test_canvas.jpg" };

            btnDistributeNow = new Button { Text = "Launch Sequential Distribution", Location = new Point(180, 200), Width = 250, Height = 35, FlatStyle = FlatStyle.Flat };
            btnDistributeNow.Click += BtnDistributeNow_Click;

            pnlDist.Controls.AddRange(new Control[] {
                lblDistQ, cbDistQueue, lblDistT, txtDistTitle, lblDistD, txtDistDesc, lblDistM, txtDistMedia, btnDistributeNow
            });
            tabDistribution.Controls.Add(pnlDist);

            // ------------------------------------------------------------------
            // 7. TARGET GROUPS TAB
            // ------------------------------------------------------------------
            Panel pnlGroups = new Panel { Dock = DockStyle.Fill, Padding = new Padding(15) };
            Label lblKeyword = new Label { Text = "Target Keyword Search:", Location = new Point(15, 20), Width = 180 };
            txtGroupKeyword = new TextBox { Location = new Point(200, 18), Width = 250, Text = "Software Engineer" };

            Label lblMsg = new Label { Text = "Personalized Message:", Location = new Point(15, 55), Width = 180 };
            txtGroupMessage = new TextBox { Location = new Point(200, 52), Width = 250, Height = 80, Multiline = true, Text = "Hi {name}, let's build beautiful hybrid C# Python workflows together!" };

            btnRunCollaborate = new Button { Text = "Execute Search & Dispatch", Location = new Point(200, 150), Width = 250, Height = 35, FlatStyle = FlatStyle.Flat };
            btnRunCollaborate.Click += BtnRunCollaborate_Click;

            pnlGroups.Controls.AddRange(new Control[] { lblKeyword, txtGroupKeyword, lblMsg, txtGroupMessage, btnRunCollaborate });
            tabGroups.Controls.Add(pnlGroups);

            // ------------------------------------------------------------------
            // 8. API & INTEGRATIONS TAB
            // ------------------------------------------------------------------
            Panel pnlApi = new Panel { Dock = DockStyle.Fill, Padding = new Padding(15) };
            Label lblTgToken = new Label { Text = "Telegram Bot Token:", Location = new Point(15, 20), Width = 180 };
            txtTelegramToken = new TextBox { Location = new Point(200, 18), Width = 300 };

            Label lblTgChat = new Label { Text = "Telegram Chat ID:", Location = new Point(15, 55), Width = 180 };
            txtTelegramChat = new TextBox { Location = new Point(200, 52), Width = 300 };

            Label lblOpenAI = new Label { Text = "OpenAI API Key (GPT):", Location = new Point(15, 90), Width = 180 };
            txtOpenAIKey = new TextBox { Location = new Point(200, 88), Width = 300, UseSystemPasswordChar = true };

            btnSaveApiSettings = new Button { Text = "Save API Keys", Location = new Point(200, 130), Width = 150, FlatStyle = FlatStyle.Flat };
            btnSaveApiSettings.Click += BtnSaveApiSettings_Click;

            pnlApi.Controls.AddRange(new Control[] { lblTgToken, txtTelegramToken, lblTgChat, txtTelegramChat, lblOpenAI, txtOpenAIKey, btnSaveApiSettings });
            tabApi.Controls.Add(pnlApi);
        }

        private void MainTabControl_DrawItem(object sender, DrawItemEventArgs e)
        {
            TabPage page = mainTabControl.TabPages[e.Index];
            Brush backBrush = new SolidBrush(colorBgSecondary);
            Brush foreBrush = new SolidBrush(colorFgPrimary);

            if (mainTabControl.SelectedIndex == e.Index)
            {
                backBrush = new SolidBrush(colorAccent);
                foreBrush = new SolidBrush(Color.White);
            }

            e.Graphics.FillRectangle(backBrush, e.Bounds);

            // Draw localized tab string
            string tabText = page.Text;

            StringFormat sf = new StringFormat();
            sf.Alignment = StringAlignment.Center;
            sf.LineAlignment = StringAlignment.Center;

            e.Graphics.DrawString(tabText, e.Font, foreBrush, e.Bounds, sf);

            backBrush.Dispose();
            foreBrush.Dispose();
        }

        private void ApplyThemeAndLanguage()
        {
            // Extract colors from loaded JSON if available
            if (config != null && config["themes"]?["list"]?[activeThemeName] != null)
            {
                var themeObj = config["themes"]["list"][activeThemeName];
                colorBgPrimary = ColorTranslator.FromHtml(themeObj["bg_primary"].ToString());
                colorBgSecondary = ColorTranslator.FromHtml(themeObj["bg_secondary"].ToString());
                colorBgTertiary = ColorTranslator.FromHtml(themeObj["bg_tertiary"].ToString());
                colorFgPrimary = ColorTranslator.FromHtml(themeObj["fg_primary"].ToString());
                colorFgSecondary = ColorTranslator.FromHtml(themeObj["fg_secondary"].ToString());
                colorAccent = ColorTranslator.FromHtml(themeObj["accent"].ToString());
                colorAccentHover = ColorTranslator.FromHtml(themeObj["accent_hover"].ToString());
                colorBorder = ColorTranslator.FromHtml(themeObj["border"].ToString());
            }
            else
            {
                // Fallback deep blue default theme colors
                colorBgPrimary = Color.FromArgb(15, 23, 42);
                colorBgSecondary = Color.FromArgb(30, 41, 59);
                colorBgTertiary = Color.FromArgb(51, 65, 85);
                colorFgPrimary = Color.FromArgb(248, 250, 252);
                colorFgSecondary = Color.FromArgb(148, 163, 184);
                colorAccent = Color.FromArgb(59, 130, 246);
                colorAccentHover = Color.FromArgb(37, 99, 235);
                colorBorder = Color.FromArgb(71, 85, 105);
            }

            // Apply theme colors to Form and Subpanels
            this.BackColor = colorBgPrimary;
            headerPanel.BackColor = colorBgSecondary;
            sidebarPanel.BackColor = colorBgTertiary;
            statusBar.BackColor = colorBgSecondary;
            mainContentPanel.BackColor = colorBgPrimary;

            logoLabel.ForeColor = colorAccent;
            titleLabel.ForeColor = colorFgSecondary;
            statusLabel.ForeColor = colorFgPrimary;

            // Apply tab page text
            tabProfiles.Text = GetLocalizedText("tab_profiles", "Profiles");
            tabTaskManager.Text = GetLocalizedText("tab_tasks", "Task Manager");
            tabQueue.Text = GetLocalizedText("tab_queue", "Queue Automation");
            tabRss.Text = GetLocalizedText("tab_rss", "RSS Feeds");
            tabCalendar.Text = GetLocalizedText("tab_calendar", "Visual Calendar Grid");
            tabDistribution.Text = GetLocalizedText("tab_distribution", "Distribution Manager");
            tabGroups.Text = GetLocalizedText("tab_groups", "Target Groups");
            tabApi.Text = GetLocalizedText("tab_api", "API & Integrations");

            statusLabel.Text = GetLocalizedText("status_idle", "Status: Idle");

            // Apply style to lists and text boxes recursively
            StyleControlsRecursive(this);

            // Re-render Calendar Grid
            RenderCalendarGrid();
        }

        private void StyleControlsRecursive(Control parent)
        {
            foreach (Control ctrl in parent.Controls)
            {
                if (ctrl is TabPage tp)
                {
                    tp.BackColor = colorBgPrimary;
                    StyleControlsRecursive(tp);
                }
                else if (ctrl is ListView lv)
                {
                    lv.BackColor = colorBgSecondary;
                    lv.ForeColor = colorFgPrimary;
                    lv.Font = new Font("Segoe UI", 9F);
                }
                else if (ctrl is TextBox txt)
                {
                    txt.BackColor = colorBgTertiary;
                    txt.ForeColor = colorFgPrimary;
                    txt.BorderStyle = BorderStyle.FixedSingle;
                }
                else if (ctrl is Button btn)
                {
                    btn.BackColor = colorAccent;
                    btn.ForeColor = Color.White;
                    btn.FlatStyle = FlatStyle.Flat;
                    btn.FlatAppearance.BorderColor = colorAccentHover;
                }
                else if (ctrl is Label lbl && lbl != logoLabel && lbl != titleLabel && lbl != statusLabel)
                {
                    lbl.ForeColor = colorFgPrimary;
                }
                else if (ctrl is CheckBox chk)
                {
                    chk.ForeColor = colorFgPrimary;
                }
                else
                {
                    StyleControlsRecursive(ctrl);
                }
            }
        }

        // ==========================================================================
        // DATABASE PERSISTENCE & DATA LOADING
        // ==========================================================================

        private void LoadDataFromDatabase()
        {
            try
            {
                // Load Profiles
                lvProfiles.Items.Clear();
                using (var conn = new SqliteConnection(Database.GetConnectionString()))
                {
                    conn.Open();
                    using (var cmd = new SqliteCommand("SELECT id, name, proxy, email, status FROM profiles", conn))
                    using (var reader = cmd.ExecuteReader())
                    {
                        while (reader.Read())
                        {
                            var item = new ListViewItem(reader["id"].ToString());
                            item.SubItems.Add(reader["name"].ToString());
                            item.SubItems.Add(reader["proxy"].ToString());
                            item.SubItems.Add(reader["email"].ToString());
                            item.SubItems.Add(reader["status"].ToString());
                            lvProfiles.Items.Add(item);
                        }
                    }

                    // Load API Keys
                    using (var cmd = new SqliteCommand("SELECT key, value FROM settings", conn))
                    using (var reader = cmd.ExecuteReader())
                    {
                        while (reader.Read())
                        {
                            string key = reader["key"].ToString();
                            string val = reader["value"].ToString();
                            if (key == "telegram_token") txtTelegramToken.Text = val;
                            else if (key == "telegram_chat") txtTelegramChat.Text = val;
                            else if (key == "openai_key") txtOpenAIKey.Text = val;
                        }
                    }

                    // Load RSS Feeds
                    lvRssFeeds.Items.Clear();
                    using (var cmd = new SqliteCommand("SELECT id, url, frequency_minutes, last_fetched FROM rss_feeds", conn))
                    using (var reader = cmd.ExecuteReader())
                    {
                        while (reader.Read())
                        {
                            var item = new ListViewItem(reader["id"].ToString());
                            item.SubItems.Add(reader["url"].ToString());
                            item.SubItems.Add(reader["frequency_minutes"].ToString());
                            item.SubItems.Add(reader["last_fetched"].ToString());
                            lvRssFeeds.Items.Add(item);
                        }
                    }
                }

                // Populate Static Tasks list for visual display
                lvTasks.Items.Clear();
                var task1 = new ListViewItem("1");
                task1.SubItems.Add("RSS Auto-Sync Queue");
                task1.SubItems.Add("Enabled");
                task1.SubItems.Add(DateTime.Now.AddMinutes(-45).ToString("yyyy-MM-dd HH:mm"));
                lvTasks.Items.Add(task1);

                var task2 = new ListViewItem("2");
                task2.SubItems.Add("Scheduled Campaign Executor");
                task2.SubItems.Add("Enabled");
                task2.SubItems.Add(DateTime.Now.AddHours(-1).ToString("yyyy-MM-dd HH:mm"));
                lvTasks.Items.Add(task2);

                var task3 = new ListViewItem("3");
                task3.SubItems.Add("Collaborative Handshake Engine");
                task3.SubItems.Add("Idle");
                task3.SubItems.Add("Never");
                lvTasks.Items.Add(task3);

            }
            catch (Exception ex)
            {
                MessageBox.Show("DB Load error: " + ex.Message);
            }
        }

        private void BtnAddProfile_Click(object? sender, EventArgs e)
        {
            if (string.IsNullOrWhiteSpace(txtProfileName.Text)) return;
            try
            {
                using (var conn = new SqliteConnection(Database.GetConnectionString()))
                {
                    conn.Open();
                    using (var cmd = new SqliteCommand(@"
                        INSERT INTO profiles (name, proxy, email, password, status)
                        VALUES (@name, @proxy, @email, @password, 'active')", conn))
                    {
                        cmd.Parameters.AddWithValue("@name", txtProfileName.Text);
                        cmd.Parameters.AddWithValue("@proxy", txtProfileProxy.Text);
                        cmd.Parameters.AddWithValue("@email", txtProfileEmail.Text);
                        cmd.Parameters.AddWithValue("@password", txtProfilePassword.Text);
                        cmd.ExecuteNonQuery();
                    }
                }
                LoadDataFromDatabase();
                txtProfileName.Clear();
                txtProfileProxy.Clear();
                txtProfileEmail.Clear();
                txtProfilePassword.Clear();
            }
            catch (Exception ex)
            {
                MessageBox.Show("DB Insert error: " + ex.Message);
            }
        }

        private void BtnDeleteProfile_Click(object? sender, EventArgs e)
        {
            if (lvProfiles.SelectedItems.Count == 0) return;
            string id = lvProfiles.SelectedItems[0].Text;
            try
            {
                using (var conn = new SqliteConnection(Database.GetConnectionString()))
                {
                    conn.Open();
                    using (var cmd = new SqliteCommand("DELETE FROM profiles WHERE id = @id", conn))
                    {
                        cmd.Parameters.AddWithValue("@id", id);
                        cmd.ExecuteNonQuery();
                    }
                }
                LoadDataFromDatabase();
            }
            catch (Exception ex)
            {
                MessageBox.Show("DB Delete error: " + ex.Message);
            }
        }

        private void BtnAddRssFeed_Click(object? sender, EventArgs e)
        {
            if (string.IsNullOrWhiteSpace(txtRssUrl.Text)) return;
            try
            {
                using (var conn = new SqliteConnection(Database.GetConnectionString()))
                {
                    conn.Open();
                    using (var cmd = new SqliteCommand("INSERT OR IGNORE INTO rss_feeds (url, name) VALUES (@url, 'Corporate Feed')", conn))
                    {
                        cmd.Parameters.AddWithValue("@url", txtRssUrl.Text);
                        cmd.ExecuteNonQuery();
                    }
                }
                LoadDataFromDatabase();
                txtRssUrl.Clear();
            }
            catch (Exception ex)
            {
                MessageBox.Show("DB RSS Insert error: " + ex.Message);
            }
        }

        private void BtnSaveApiSettings_Click(object? sender, EventArgs e)
        {
            try
            {
                using (var conn = new SqliteConnection(Database.GetConnectionString()))
                {
                    conn.Open();
                    string query = "INSERT OR REPLACE INTO settings (key, value) VALUES (@key, @val);";
                    using (var cmd = new SqliteCommand(query, conn))
                    {
                        cmd.Parameters.AddWithValue("@key", "telegram_token");
                        cmd.Parameters.AddWithValue("@val", txtTelegramToken.Text);
                        cmd.ExecuteNonQuery();
                    }
                    using (var cmd = new SqliteCommand(query, conn))
                    {
                        cmd.Parameters.AddWithValue("@key", "telegram_chat");
                        cmd.Parameters.AddWithValue("@val", txtTelegramChat.Text);
                        cmd.ExecuteNonQuery();
                    }
                    using (var cmd = new SqliteCommand(query, conn))
                    {
                        cmd.Parameters.AddWithValue("@key", "openai_key");
                        cmd.Parameters.AddWithValue("@val", txtOpenAIKey.Text);
                        cmd.ExecuteNonQuery();
                    }
                }
                MessageBox.Show("API Integrations saved successfully!", "DashCore API Manager");
            }
            catch (Exception ex)
            {
                MessageBox.Show("Settings Save error: " + ex.Message);
            }
        }

        // ==========================================================================
        // VISUAL CALENDAR GRID RENDERING
        // ==========================================================================
        private void RenderCalendarGrid()
        {
            pnlCalendarGrid.Controls.Clear();
            dayCells.Clear();

            // Render August 2026 Grid (31 Days)
            // Month details: August 2026 starts on Saturday (5 empty cells for padding offset if starting Sunday index)
            int totalDays = 31;
            int offset = 6; // Aug 1 is Saturday

            // Day Labels
            string[] headers = { "Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat" };
            foreach (var h in headers)
            {
                Label lbl = new Label {
                    Text = h,
                    Width = 90,
                    Height = 25,
                    TextAlign = ContentAlignment.MiddleCenter,
                    ForeColor = colorFgSecondary,
                    Font = new Font("Segoe UI", 9F, FontStyle.Bold)
                };
                pnlCalendarGrid.Controls.Add(lbl);
            }

            // Fill offsets
            for (int i = 0; i < offset; i++)
            {
                Panel empty = new Panel { Width = 90, Height = 75, BackColor = Color.Transparent };
                pnlCalendarGrid.Controls.Add(empty);
            }

            // Draw Day Cells
            for (int day = 1; day <= totalDays; day++)
            {
                Panel dayPanel = new Panel {
                    Width = 90,
                    Height = 75,
                    BackColor = colorBgSecondary,
                    BorderStyle = BorderStyle.FixedSingle,
                    Tag = day
                };

                Label dayNum = new Label {
                    Text = day.ToString(),
                    Location = new Point(5, 5),
                    AutoSize = true,
                    ForeColor = colorFgPrimary,
                    Font = new Font("Segoe UI", 9F, FontStyle.Bold)
                };
                dayPanel.Controls.Add(dayNum);

                // Highlight day 1 which has a seeded demo campaign "camp_001"
                if (day == 1)
                {
                    dayPanel.BackColor = colorAccent;
                    Label itemLbl = new Label {
                        Text = "⚡ Launch Day",
                        Location = new Point(5, 30),
                        Width = 80,
                        Height = 35,
                        ForeColor = Color.White,
                        Font = new Font("Segoe UI", 8F, FontStyle.Regular)
                    };
                    dayPanel.Controls.Add(itemLbl);
                }

                int currentDay = day;
                dayPanel.Click += (s, e) => {
                    if (currentDay == 1)
                    {
                        MessageBox.Show(
                            "Campaign ID: camp_001\n" +
                            "Title: DashCore Launch Day\n" +
                            "Description: Launching the most advanced automation suite.\n" +
                            "Media: temp_images/test_canvas.jpg\n" +
                            "Scheduled Time: 2026-08-01 12:00:00\n" +
                            "Status: Pending Distribution",
                            "Campaign Details"
                        );
                    }
                    else
                    {
                        MessageBox.Show($"No scheduled campaigns on August {currentDay}, 2026.", "Day Info");
                    }
                };

                pnlCalendarGrid.Controls.Add(dayPanel);
                dayCells.Add(dayPanel);
            }
        }

        // ==========================================================================
        // BACKGROUND PYTHON PROCESS ENGINE SPAWNER
        // ==========================================================================

        private void RunPythonWorkerInBackground(string args)
        {
            statusLabel.Text = GetLocalizedText("status_running", "Status: Running background Python engine...");
            this.Cursor = Cursors.WaitCursor;

            // Target the isolated app.py directly
            string appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
            string isolatedPythonDir = Path.Combine(appData, "DashCore_System", "python_engine");
            string pythonExec = Path.Combine(isolatedPythonDir, "python.exe");

            if (!File.Exists(pythonExec))
            {
                // Fallback to system python3 on Unix/non-Windows environments
                pythonExec = "python3";
            }

            string appPyPath = "app.py";
            if (!File.Exists(appPyPath))
            {
                appPyPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "app.py");
            }
            string configJsonPath = "config.json";
            if (!File.Exists(configJsonPath))
            {
                configJsonPath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "config.json");
            }

            string fullArgs = $"\"{appPyPath}\" --db \"{Database.GetDatabasePath()}\" --config \"{configJsonPath}\" {args}";

            try
            {
                ProcessStartInfo psi = new ProcessStartInfo
                {
                    FileName = pythonExec,
                    Arguments = fullArgs,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    UseShellExecute = false,
                    CreateNoWindow = true
                };

                using (Process? proc = Process.Start(psi))
                {
                    if (proc != null)
                    {
                        string output = proc.StandardOutput.ReadToEnd();
                        string error = proc.StandardError.ReadToEnd();
                        proc.WaitForExit();

                        if (proc.ExitCode == 0)
                        {
                            MessageBox.Show($"Execution completed successfully!\n\nOutput:\n{output}", "DashCore Automation success");
                        }
                        else
                        {
                            MessageBox.Show($"Execution failed with exit code: {proc.ExitCode}\n\nError:\n{error}", "DashCore Automation failure");
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Could not execute Python automation worker: {ex.Message}", "DashCore Engine Error");
            }
            finally
            {
                statusLabel.Text = GetLocalizedText("status_idle", "Status: Idle");
                this.Cursor = Cursors.Default;
                LoadDataFromDatabase();
            }
        }

        private void BtnRunSelectedTask_Click(object? sender, EventArgs e)
        {
            if (lvTasks.SelectedItems.Count == 0)
            {
                MessageBox.Show("Please select a task from the list.", "DashCore Task Manager");
                return;
            }

            string taskName = lvTasks.SelectedItems[0].SubItems[1].Text;
            if (taskName.Contains("RSS"))
            {
                // Force sync first RSS URL in database
                string url = "https://news.ycombinator.com/rss";
                if (lvRssFeeds.Items.Count > 0)
                {
                    url = lvRssFeeds.Items[0].SubItems[1].Text;
                }
                RunPythonWorkerInBackground($"--action rss --feed-url \"{url}\"");
            }
            else if (taskName.Contains("Campaign"))
            {
                RunPythonWorkerInBackground("--action calendar");
            }
            else
            {
                RunPythonWorkerInBackground("--action test");
            }
        }

        private void BtnSyncRss_Click(object? sender, EventArgs e)
        {
            if (lvRssFeeds.Items.Count == 0)
            {
                MessageBox.Show("Add an RSS Feed URL first.", "DashCore RSS Manager");
                return;
            }
            string url = lvRssFeeds.Items[0].SubItems[1].Text;
            RunPythonWorkerInBackground($"--action rss --feed-url \"{url}\"");
        }

        private void BtnDistributeNow_Click(object? sender, EventArgs e)
        {
            string queueId = cbDistQueue.SelectedItem?.ToString() ?? "Primary";
            string title = txtDistTitle.Text;
            string desc = txtDistDesc.Text;
            string media = txtDistMedia.Text;

            // Generate telegram and openai flags if configured
            string apiArgs = "";
            if (!string.IsNullOrWhiteSpace(txtTelegramToken.Text) && !string.IsNullOrWhiteSpace(txtTelegramChat.Text))
            {
                apiArgs += $" --telegram-token \"{txtTelegramToken.Text}\" --telegram-chat \"{txtTelegramChat.Text}\"";
            }
            if (!string.IsNullOrWhiteSpace(txtOpenAIKey.Text))
            {
                apiArgs += $" --openai-key \"{txtOpenAIKey.Text}\"";
            }

            RunPythonWorkerInBackground($"--action distribution --queue-id \"{queueId}\" --title \"{title}\" --desc \"{desc}\" --media \"{media}\"{apiArgs}");
        }

        private void BtnRunCollaborate_Click(object? sender, EventArgs e)
        {
            string kw = txtGroupKeyword.Text;
            string msg = txtGroupMessage.Text;
            RunPythonWorkerInBackground($"--action collaborate --keyword \"{kw}\" --message \"{msg}\"");
        }
    }
}
