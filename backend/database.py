"""
Digital Memory Index — Database Layer
SQLite database manager for storing all tracked events.
Uses standard sqlite3 (sqlcipher can be added later for encryption).
"""

import sqlite3
import os
import threading
from datetime import datetime, timedelta
from contextlib import contextmanager

DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
DB_PATH = os.path.join(DB_DIR, 'memory_index.db')
SCREENSHOTS_DIR = os.path.join(DB_DIR, 'screenshots')


class Database:
    """Thread-safe SQLite database manager."""

    def __init__(self, db_path=None):
        self.db_path = db_path or DB_PATH
        self._local = threading.local()
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
        self._init_schema()

    def _get_conn(self):
        if not hasattr(self._local, 'conn') or self._local.conn is None:
            self._local.conn = sqlite3.connect(self.db_path)
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA journal_mode=WAL")
            self._local.conn.execute("PRAGMA synchronous=NORMAL")
        return self._local.conn

    @contextmanager
    def connection(self):
        conn = self._get_conn()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def _init_schema(self):
        with self.connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS file_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_name TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_type TEXT,
                    app_name TEXT,
                    timestamp TEXT NOT NULL,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS clipboard_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    language TEXT DEFAULT 'en',
                    category TEXT DEFAULT 'random',
                    timestamp TEXT NOT NULL,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS browser_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    title TEXT,
                    domain TEXT,
                    duration_seconds INTEGER DEFAULT 0,
                    browser TEXT DEFAULT 'chrome',
                    timestamp TEXT NOT NULL,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS screenshot_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    image_path TEXT NOT NULL,
                    ocr_text TEXT,
                    active_app TEXT,
                    timestamp TEXT NOT NULL,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    tag TEXT NOT NULL,
                    created_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_file_timestamp ON file_events(timestamp);
                CREATE INDEX IF NOT EXISTS idx_clipboard_timestamp ON clipboard_events(timestamp);
                CREATE INDEX IF NOT EXISTS idx_browser_timestamp ON browser_events(timestamp);
                CREATE INDEX IF NOT EXISTS idx_screenshot_timestamp ON screenshot_events(timestamp);
                CREATE INDEX IF NOT EXISTS idx_tags_event ON tags(event_type, event_id);
            """)

    # ---- Insert methods ----

    def insert_file_event(self, file_name, file_path, file_type, app_name, timestamp=None):
        ts = timestamp or datetime.now().astimezone().isoformat()
        with self.connection() as conn:
            cursor = conn.execute(
                "INSERT INTO file_events (file_name, file_path, file_type, app_name, timestamp) VALUES (?, ?, ?, ?, ?)",
                (file_name, file_path, file_type, app_name, ts)
            )
            return cursor.lastrowid

    def insert_clipboard_event(self, content, language='en', category='random', timestamp=None):
        ts = timestamp or datetime.now().astimezone().isoformat()
        with self.connection() as conn:
            cursor = conn.execute(
                "INSERT INTO clipboard_events (content, language, category, timestamp) VALUES (?, ?, ?, ?)",
                (content, language, category, ts)
            )
            return cursor.lastrowid

    def insert_browser_event(self, url, title, domain, duration_seconds=0, browser='chrome', timestamp=None):
        ts = timestamp or datetime.now().astimezone().isoformat()
        with self.connection() as conn:
            cursor = conn.execute(
                "INSERT INTO browser_events (url, title, domain, duration_seconds, browser, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
                (url, title, domain, duration_seconds, browser, ts)
            )
            return cursor.lastrowid

    def insert_screenshot_event(self, image_path, ocr_text, active_app=None, timestamp=None):
        ts = timestamp or datetime.now().astimezone().isoformat()
        with self.connection() as conn:
            cursor = conn.execute(
                "INSERT INTO screenshot_events (image_path, ocr_text, active_app, timestamp) VALUES (?, ?, ?, ?)",
                (image_path, ocr_text, active_app, ts)
            )
            return cursor.lastrowid

    def insert_tag(self, event_id, event_type, tag):
        with self.connection() as conn:
            conn.execute(
                "INSERT INTO tags (event_id, event_type, tag) VALUES (?, ?, ?)",
                (event_id, event_type, tag)
            )

    # ---- Query methods ----

    def get_timeline(self, date_str=None, limit=200):
        """Get all events for a given date, sorted by time."""
        target_date = date_str or datetime.now().strftime('%Y-%m-%d')
        events = []

        with self.connection() as conn:
            # File events
            rows = conn.execute(
                "SELECT id, file_name as title, file_path as detail, file_type, app_name, timestamp FROM file_events WHERE timestamp LIKE ? ORDER BY timestamp",
                (f"{target_date}%",)
            ).fetchall()
            for r in rows:
                events.append({
                    'id': r['id'], 'type': 'file', 'title': f"Opened {r['title']}",
                    'detail': r['detail'], 'extra': r['app_name'], 'timestamp': r['timestamp']
                })

            # Clipboard events
            rows = conn.execute(
                "SELECT id, content, category, timestamp FROM clipboard_events WHERE timestamp LIKE ? ORDER BY timestamp",
                (f"{target_date}%",)
            ).fetchall()
            for r in rows:
                preview = r['content'][:120] + ('...' if len(r['content']) > 120 else '')
                events.append({
                    'id': r['id'], 'type': 'clipboard', 'title': f"Copied {r['category']}",
                    'detail': preview, 'extra': r['category'], 'timestamp': r['timestamp']
                })

            # Browser events
            rows = conn.execute(
                "SELECT id, title, url, domain, browser, timestamp FROM browser_events WHERE timestamp LIKE ? ORDER BY timestamp",
                (f"{target_date}%",)
            ).fetchall()
            for r in rows:
                events.append({
                    'id': r['id'], 'type': 'browser', 'title': r['title'] or r['url'],
                    'detail': r['url'], 'extra': r['domain'], 'timestamp': r['timestamp']
                })

            # Screenshot events
            rows = conn.execute(
                "SELECT id, image_path, ocr_text, active_app, timestamp FROM screenshot_events WHERE timestamp LIKE ? ORDER BY timestamp",
                (f"{target_date}%",)
            ).fetchall()
            for r in rows:
                preview = (r['ocr_text'] or '')[:120]
                events.append({
                    'id': r['id'], 'type': 'screenshot', 'title': f"Screenshot — {r['active_app'] or 'Desktop'}",
                    'detail': preview, 'extra': r['image_path'], 'timestamp': r['timestamp']
                })

        events.sort(key=lambda e: e['timestamp'])
        return events[:limit]

    def get_stats(self):
        """Get aggregated statistics."""
        with self.connection() as conn:
            stats = {}
            stats['total_files'] = conn.execute("SELECT COUNT(*) FROM file_events").fetchone()[0]
            stats['total_clipboard'] = conn.execute("SELECT COUNT(*) FROM clipboard_events").fetchone()[0]
            stats['total_browser'] = conn.execute("SELECT COUNT(*) FROM browser_events").fetchone()[0]
            stats['total_screenshots'] = conn.execute("SELECT COUNT(*) FROM screenshot_events").fetchone()[0]
            stats['total_events'] = stats['total_files'] + stats['total_clipboard'] + stats['total_browser'] + stats['total_screenshots']

            # Top domains
            rows = conn.execute(
                "SELECT domain, COUNT(*) as cnt FROM browser_events WHERE domain IS NOT NULL GROUP BY domain ORDER BY cnt DESC LIMIT 10"
            ).fetchall()
            stats['top_domains'] = [{'domain': r['domain'], 'count': r['cnt']} for r in rows]

            # Top file types
            rows = conn.execute(
                "SELECT file_type, COUNT(*) as cnt FROM file_events WHERE file_type IS NOT NULL GROUP BY file_type ORDER BY cnt DESC LIMIT 10"
            ).fetchall()
            stats['top_file_types'] = [{'type': r['file_type'], 'count': r['cnt']} for r in rows]

            # Top apps
            rows = conn.execute(
                "SELECT app_name, COUNT(*) as cnt FROM file_events WHERE app_name IS NOT NULL GROUP BY app_name ORDER BY cnt DESC LIMIT 10"
            ).fetchall()
            stats['top_apps'] = [{'app': r['app_name'], 'count': r['cnt']} for r in rows]

            # Tag distribution
            rows = conn.execute(
                "SELECT tag, COUNT(*) as cnt FROM tags GROUP BY tag ORDER BY cnt DESC LIMIT 15"
            ).fetchall()
            stats['tag_distribution'] = [{'tag': r['tag'], 'count': r['cnt']} for r in rows]

            # Activity by hour (today)
            today = datetime.now().strftime('%Y-%m-%d')
            activity_by_hour = []
            for table in ['file_events', 'clipboard_events', 'browser_events', 'screenshot_events']:
                rows = conn.execute(
                    f"SELECT substr(timestamp, 12, 2) as hour, COUNT(*) as cnt FROM {table} WHERE timestamp LIKE ? GROUP BY hour",
                    (f"{today}%",)
                ).fetchall()
                for r in rows:
                    activity_by_hour.append({'hour': r['hour'], 'count': r['cnt']})

            # Aggregate by hour
            hour_map = {}
            for item in activity_by_hour:
                h = item['hour']
                hour_map[h] = hour_map.get(h, 0) + item['count']
            stats['activity_by_hour'] = [{'hour': h, 'count': c} for h, c in sorted(hour_map.items())]

            return stats

    def delete_data(self, hours=None, days=None, all_data=False):
        """Delete data by time range."""
        with self.connection() as conn:
            if all_data:
                for table in ['file_events', 'clipboard_events', 'browser_events', 'screenshot_events', 'tags']:
                    conn.execute(f"DELETE FROM {table}")
                return True

            if hours:
                cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
            elif days:
                cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            else:
                return False

            for table in ['file_events', 'clipboard_events', 'browser_events', 'screenshot_events']:
                conn.execute(f"DELETE FROM {table} WHERE timestamp >= ?", (cutoff,))
            return True

    # ---- Settings ----

    def get_setting(self, key, default=None):
        with self.connection() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return row['value'] if row else default

    def set_setting(self, key, value):
        with self.connection() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                (key, str(value))
            )

    def get_all_events_for_indexing(self):
        """Get all events for search indexing."""
        events = []
        with self.connection() as conn:
            rows = conn.execute("SELECT id, file_name, file_path, file_type, app_name, timestamp FROM file_events").fetchall()
            for r in rows:
                events.append({
                    'id': f"file_{r['id']}", 'type': 'file',
                    'content': f"{r['file_name']} {r['file_path']} {r['file_type'] or ''} {r['app_name'] or ''}",
                    'title': r['file_name'], 'timestamp': r['timestamp']
                })

            rows = conn.execute("SELECT id, content, category, timestamp FROM clipboard_events").fetchall()
            for r in rows:
                events.append({
                    'id': f"clipboard_{r['id']}", 'type': 'clipboard',
                    'content': r['content'],
                    'title': f"Clipboard ({r['category']})", 'timestamp': r['timestamp']
                })

            rows = conn.execute("SELECT id, url, title, domain, timestamp FROM browser_events").fetchall()
            for r in rows:
                events.append({
                    'id': f"browser_{r['id']}", 'type': 'browser',
                    'content': f"{r['title'] or ''} {r['url']} {r['domain'] or ''}",
                    'title': r['title'] or r['url'], 'timestamp': r['timestamp']
                })

            rows = conn.execute("SELECT id, ocr_text, active_app, image_path, timestamp FROM screenshot_events").fetchall()
            for r in rows:
                events.append({
                    'id': f"screenshot_{r['id']}", 'type': 'screenshot',
                    'content': f"{r['ocr_text'] or ''} {r['active_app'] or ''}",
                    'title': f"Screenshot — {r['active_app'] or 'Desktop'}",
                    'detail': r['image_path'],
                    'timestamp': r['timestamp']
                })
        return events
