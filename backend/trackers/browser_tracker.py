"""
Digital Memory Index — Browser History Tracker
Reads Chrome and Edge browsing history from their SQLite databases.
"""

import os
import shutil
import sqlite3
import threading
import time
import logging
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

# Chrome timestamps use a different epoch: Jan 1, 1601 (in UTC)
CHROME_EPOCH = datetime(1601, 1, 1, tzinfo=timezone.utc)


def chrome_time_to_datetime(chrome_timestamp):
    """Convert Chrome's microsecond timestamp (UTC) to local datetime."""
    try:
        if chrome_timestamp and chrome_timestamp > 0:
            utc_dt = CHROME_EPOCH + timedelta(microseconds=chrome_timestamp)
            # Convert to local timezone so .isoformat() includes the offset
            return utc_dt.astimezone()
    except (OverflowError, OSError):
        pass
    return None


def get_browser_history_paths():
    """Get paths to browser history databases."""
    local_app_data = os.environ.get('LOCALAPPDATA', '')
    paths = {}

    # Chrome
    chrome_path = os.path.join(local_app_data, 'Google', 'Chrome', 'User Data', 'Default', 'History')
    if os.path.exists(chrome_path):
        paths['chrome'] = chrome_path

    # Edge
    edge_path = os.path.join(local_app_data, 'Microsoft', 'Edge', 'User Data', 'Default', 'History')
    if os.path.exists(edge_path):
        paths['edge'] = edge_path

    return paths


class BrowserTracker:
    """Reads browser history periodically and logs new entries."""

    def __init__(self, db, poll_interval=60):
        self.db = db
        self.poll_interval = poll_interval
        self._running = False
        self._thread = None
        self._last_check = {}  # browser -> last timestamp checked
        self._temp_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'temp')
        os.makedirs(self._temp_dir, exist_ok=True)

    def _read_history(self, browser_name, db_path):
        """Read new entries from a browser history database."""
        temp_path = os.path.join(self._temp_dir, f'{browser_name}_history_copy')
        events = []

        try:
            # Copy the database to avoid lock conflicts with the browser
            shutil.copy2(db_path, temp_path)

            conn = sqlite3.connect(temp_path)
            conn.row_factory = sqlite3.Row

            # Get entries newer than our last check
            last_ts = self._last_check.get(browser_name, 0)

            rows = conn.execute("""
                SELECT url, title, last_visit_time, visit_count
                FROM urls
                WHERE last_visit_time > ?
                ORDER BY last_visit_time DESC
                LIMIT 100
            """, (last_ts,)).fetchall()

            max_time = last_ts
            for row in rows:
                visit_time = row['last_visit_time']
                if visit_time > max_time:
                    max_time = visit_time

                dt = chrome_time_to_datetime(visit_time)
                if not dt:
                    continue

                url = row['url']
                title = row['title'] or ''
                domain = urlparse(url).netloc if url else ''

                events.append({
                    'url': url,
                    'title': title,
                    'domain': domain,
                    'browser': browser_name,
                    'timestamp': dt.isoformat()
                })

            self._last_check[browser_name] = max_time
            conn.close()

        except Exception as e:
            logger.error(f"Error reading {browser_name} history: {e}")
        finally:
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception:
                pass

        return events

    def _monitor_loop(self):
        """Main monitoring loop."""
        while self._running:
            try:
                browser_paths = get_browser_history_paths()

                for browser_name, db_path in browser_paths.items():
                    events = self._read_history(browser_name, db_path)
                    for event in events:
                        self.db.insert_browser_event(
                            url=event['url'],
                            title=event['title'],
                            domain=event['domain'],
                            browser=event['browser'],
                            timestamp=event['timestamp']
                        )
                    if events:
                        logger.info(f"Browser tracker: logged {len(events)} new {browser_name} entries")

            except Exception as e:
                logger.error(f"Browser tracker error: {e}")

            time.sleep(self.poll_interval)

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        logger.info("Browser tracker started")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Browser tracker stopped")

    @property
    def is_running(self):
        return self._running
