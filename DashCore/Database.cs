using System;
using System.IO;
using System.Data;
using Microsoft.Data.Sqlite;

namespace DashCore
{
    public static class Database
    {
        private static string? _dbPath;

        public static string GetDatabasePath()
        {
            if (_dbPath == null)
            {
                // Enforce isolation by targeting AppData\Roaming\DashCore_System
                string appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
                string dashDir = Path.Combine(appData, "DashCore_System");

                if (!Directory.Exists(dashDir))
                {
                    Directory.CreateDirectory(dashDir);
                }

                _dbPath = Path.Combine(dashDir, "data.db");
            }
            return _dbPath;
        }

        public static string GetConnectionString()
        {
            return $"Data Source={GetDatabasePath()}";
        }

        public static void InitializeDatabase()
        {
            string dbPath = GetDatabasePath();
            bool isNew = !File.Exists(dbPath);

            using (var conn = new SqliteConnection(GetConnectionString()))
            {
                conn.Open();

                // 1. Create profiles table
                string createProfiles = @"
                    CREATE TABLE IF NOT EXISTS profiles (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        proxy TEXT,
                        email TEXT,
                        password TEXT,
                        status TEXT DEFAULT 'active',
                        last_run TEXT
                    );";
                ExecuteNonQuery(conn, createProfiles);

                // 2. Create tasks table
                string createTasks = @"
                    CREATE TABLE IF NOT EXISTS tasks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        status TEXT,
                        last_run TEXT
                    );";
                ExecuteNonQuery(conn, createTasks);

                // 3. Create RSS feeds and items tables
                string createRssFeeds = @"
                    CREATE TABLE IF NOT EXISTS rss_feeds (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        url TEXT UNIQUE NOT NULL,
                        name TEXT,
                        last_fetched TEXT,
                        frequency_minutes INTEGER DEFAULT 60
                    );";
                ExecuteNonQuery(conn, createRssFeeds);

                string createRssItems = @"
                    CREATE TABLE IF NOT EXISTS rssf_items (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        feed_url TEXT,
                        title TEXT,
                        link TEXT UNIQUE,
                        description TEXT,
                        pub_date TEXT,
                        media_url TEXT,
                        queued_status TEXT DEFAULT 'pending'
                    );";
                ExecuteNonQuery(conn, createRssItems);

                // 4. Create calendar table
                string createCalendar = @"
                    CREATE TABLE IF NOT EXISTS calendar (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        campaign_id TEXT UNIQUE,
                        scheduled_time TEXT,
                        title TEXT,
                        description TEXT,
                        media_url TEXT,
                        status TEXT DEFAULT 'pending'
                    );";
                ExecuteNonQuery(conn, createCalendar);

                // 5. Create settings table for API keys, proxy configurations, selected theme
                string createSettings = @"
                    CREATE TABLE IF NOT EXISTS settings (
                        key TEXT PRIMARY KEY,
                        value TEXT
                    );";
                ExecuteNonQuery(conn, createSettings);

                // Insert default values if newly created
                if (isNew)
                {
                    ExecuteNonQuery(conn, "INSERT OR IGNORE INTO settings (key, value) VALUES ('telegram_token', '');");
                    ExecuteNonQuery(conn, "INSERT OR IGNORE INTO settings (key, value) VALUES ('telegram_chat', '');");
                    ExecuteNonQuery(conn, "INSERT OR IGNORE INTO settings (key, value) VALUES ('openai_key', '');");
                    ExecuteNonQuery(conn, "INSERT OR IGNORE INTO settings (key, value) VALUES ('theme', 'Deep Blue');");
                    ExecuteNonQuery(conn, "INSERT OR IGNORE INTO settings (key, value) VALUES ('language', 'en');");

                    // Seed demo data
                    ExecuteNonQuery(conn, "INSERT OR IGNORE INTO profiles (name, proxy, email, password, status) VALUES ('Demo Profile', '127.0.0.1:8080:user:pass', 'demo@dashcore.com', 'securepass123', 'active');");
                    ExecuteNonQuery(conn, "INSERT OR IGNORE INTO calendar (campaign_id, scheduled_time, title, description, media_url, status) VALUES ('camp_001', '2026-08-01 12:00:00', 'DashCore Launch Day', 'Launching the most advanced automation suite.', 'temp_images/test_canvas.jpg', 'pending');");
                }
            }
        }

        private static void ExecuteNonQuery(SqliteConnection conn, string sql)
        {
            using (var cmd = new SqliteCommand(sql, conn))
            {
                cmd.ExecuteNonQuery();
            }
        }
    }
}
