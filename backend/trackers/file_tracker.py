"""
Digital Memory Index — File Activity Tracker
Monitors file system events using watchdog and tracks which files are opened.
"""

import os
import threading
import time
import logging
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

try:
    import psutil
except ImportError:
    psutil = None

logger = logging.getLogger(__name__)

TRACKED_EXTENSIONS = {
    '.pdf', '.docx', '.doc', '.txt', '.md', '.rtf',
    '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.svg', '.webp',
    '.py', '.js', '.ts', '.html', '.css', '.java', '.c', '.cpp', '.h',
    '.json', '.xml', '.yaml', '.yml', '.csv', '.xlsx', '.xls',
    '.pptx', '.ppt', '.mp4', '.mp3', '.wav', '.zip', '.rar',
}

MONITORED_DIRS = [
    os.path.expanduser('~/Desktop'),
    os.path.expanduser('~/Documents'),
    os.path.expanduser('~/Downloads'),
    os.path.expanduser('~/Pictures'),
    os.path.expanduser('~/Videos'),
]


def get_app_for_file(file_path):
    """Try to find which application opened a file using psutil."""
    if not psutil:
        return 'Unknown'
    try:
        for proc in psutil.process_iter(['pid', 'name', 'open_files']):
            try:
                open_files = proc.info.get('open_files')
                if open_files:
                    for f in open_files:
                        if os.path.normpath(f.path) == os.path.normpath(file_path):
                            return proc.info['name']
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                continue
    except Exception:
        pass
    return 'Unknown'


class FileEventHandler(FileSystemEventHandler):
    """Handles file system events and logs them to the database."""

    def __init__(self, db, ignored_apps=None):
        super().__init__()
        self.db = db
        self.ignored_apps = set(ignored_apps or [])
        self._recent = {}  # Debounce: path -> last_logged_time
        self._debounce_seconds = 30

    def _should_track(self, path):
        _, ext = os.path.splitext(path)
        if ext.lower() not in TRACKED_EXTENSIONS:
            return False
        # Debounce: don't re-log same file within 30 seconds
        now = time.time()
        if path in self._recent and (now - self._recent[path]) < self._debounce_seconds:
            return False
        self._recent[path] = now
        return True

    def on_modified(self, event):
        if event.is_directory:
            return
        self._handle(event.src_path)

    def on_created(self, event):
        if event.is_directory:
            return
        self._handle(event.src_path)

    def _handle(self, path):
        try:
            if not self._should_track(path):
                return
            file_name = os.path.basename(path)
            _, ext = os.path.splitext(path)
            file_type = ext.lstrip('.').lower() if ext else 'unknown'
            app_name = get_app_for_file(path)

            if app_name in self.ignored_apps:
                return

            self.db.insert_file_event(
                file_name=file_name,
                file_path=path,
                file_type=file_type,
                app_name=app_name,
                timestamp=datetime.now().astimezone().isoformat()
            )
            logger.info(f"File event: {file_name} ({file_type}) via {app_name}")
        except Exception as e:
            logger.error(f"File tracker error: {e}")


class FileTracker:
    """Manages file system monitoring across configured directories."""

    def __init__(self, db, ignored_apps=None):
        self.db = db
        self.ignored_apps = ignored_apps or []
        self.observer = None
        self._running = False

    def start(self):
        if self._running:
            return
        self.observer = Observer()
        handler = FileEventHandler(self.db, self.ignored_apps)

        for dir_path in MONITORED_DIRS:
            if os.path.exists(dir_path):
                self.observer.schedule(handler, dir_path, recursive=True)
                logger.info(f"Watching directory: {dir_path}")

        self.observer.start()
        self._running = True
        logger.info("File tracker started")

    def stop(self):
        if self.observer and self._running:
            self.observer.stop()
            self.observer.join(timeout=5)
            self._running = False
            logger.info("File tracker stopped")

    @property
    def is_running(self):
        return self._running
