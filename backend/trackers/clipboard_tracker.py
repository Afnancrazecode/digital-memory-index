"""
Digital Memory Index — Clipboard Monitor
Monitors clipboard changes and categorizes content.
"""

import threading
import time
import re
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Category patterns
URL_PATTERN = re.compile(r'https?://[^\s]+|www\.[^\s]+')
CODE_INDICATORS = [
    re.compile(r'(def |class |function |import |from |const |let |var |return |if\s*\(|for\s*\()'),
    re.compile(r'[{}\[\]();].*[{}\[\]();]'),
    re.compile(r'=>|->|::|&&|\|\|'),
]
NUMBER_PATTERN = re.compile(r'^\s*[\d.,\s%$€£₹+-]+\s*$')
EMAIL_PATTERN = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+')


def classify_clipboard(text):
    """Classify clipboard text into a category."""
    if not text or not text.strip():
        return 'random'

    text_stripped = text.strip()

    # URL check
    if URL_PATTERN.search(text_stripped):
        return 'url'

    # Email check
    if EMAIL_PATTERN.search(text_stripped):
        return 'url'

    # Number / finance check
    if NUMBER_PATTERN.match(text_stripped):
        return 'number'

    # Code check
    code_score = sum(1 for pattern in CODE_INDICATORS if pattern.search(text_stripped))
    if code_score >= 2 or (code_score >= 1 and len(text_stripped) > 50):
        return 'code'

    # If short text (< 200 chars), likely a note
    if len(text_stripped) < 200:
        return 'note'

    return 'random'


def detect_language(text):
    """Simple language detection based on character analysis."""
    if not text:
        return 'unknown'
    # Check for common non-Latin scripts
    ascii_ratio = sum(1 for c in text if ord(c) < 128) / max(len(text), 1)
    if ascii_ratio > 0.8:
        return 'en'
    return 'other'


class ClipboardTracker:
    """Monitors clipboard for changes and logs content."""

    def __init__(self, db, poll_interval=2.0):
        self.db = db
        self.poll_interval = poll_interval
        self._running = False
        self._thread = None
        self._last_content = None

    def _get_clipboard_text(self):
        """Get current clipboard text using win32 API."""
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            try:
                if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                    data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
                    return data
            finally:
                win32clipboard.CloseClipboard()
        except Exception:
            pass

        # Fallback to pyperclip
        try:
            import pyperclip
            return pyperclip.paste()
        except Exception:
            return None

    def _is_password_like(self, text):
        """Heuristic to skip potential passwords."""
        if not text:
            return False
        text = text.strip()
        if len(text) < 6 or len(text) > 64:
            return False
        # No spaces, has mix of upper/lower/digits/special chars
        if ' ' not in text:
            has_upper = any(c.isupper() for c in text)
            has_lower = any(c.islower() for c in text)
            has_digit = any(c.isdigit() for c in text)
            has_special = any(not c.isalnum() for c in text)
            if sum([has_upper, has_lower, has_digit, has_special]) >= 3:
                return True
        return False

    def _monitor_loop(self):
        """Main monitoring loop."""
        while self._running:
            try:
                content = self._get_clipboard_text()
                if content and content != self._last_content:
                    self._last_content = content

                    # Skip potential passwords
                    if self._is_password_like(content):
                        logger.debug("Skipped password-like clipboard content")
                        continue

                    # Skip very large content (>10KB)
                    if len(content) > 10240:
                        content = content[:10240] + '... [truncated]'

                    category = classify_clipboard(content)
                    language = detect_language(content)

                    self.db.insert_clipboard_event(
                        content=content,
                        language=language,
                        category=category,
                        timestamp=datetime.now().astimezone().isoformat()
                    )
                    logger.info(f"Clipboard event: {category} ({len(content)} chars)")

            except Exception as e:
                logger.error(f"Clipboard tracker error: {e}")

            time.sleep(self.poll_interval)

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        logger.info("Clipboard tracker started")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Clipboard tracker stopped")

    @property
    def is_running(self):
        return self._running
