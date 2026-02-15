"""
Digital Memory Index — Screenshot + OCR Tracker
Captures screenshots periodically and extracts text using Tesseract OCR.
"""

import os
import threading
import time
import logging
from datetime import datetime

try:
    from PIL import ImageGrab, Image
except ImportError:
    ImageGrab = None
    Image = None

try:
    import pytesseract
except ImportError:
    pytesseract = None

try:
    import win32gui
    import win32process
    import psutil
except ImportError:
    win32gui = None

logger = logging.getLogger(__name__)

SCREENSHOTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'screenshots')


def get_active_window_app():
    """Get the name of the foreground application."""
    if not win32gui:
        return 'Unknown'
    try:
        hwnd = win32gui.GetForegroundWindow()
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        proc = psutil.Process(pid)
        return proc.name()
    except Exception:
        return 'Unknown'


def get_active_window_title():
    """Get the title of the foreground window."""
    if not win32gui:
        return ''
    try:
        hwnd = win32gui.GetForegroundWindow()
        return win32gui.GetWindowText(hwnd)
    except Exception:
        return ''


class ScreenshotTracker:
    """Captures screenshots periodically & on app switches, runs OCR."""

    def __init__(self, db, interval=600, low_res_width=960):
        self.db = db
        self.interval = interval  # Default: 10 minutes
        self.low_res_width = low_res_width
        self._running = False
        self._thread = None
        self._last_app = None
        self._app_check_interval = 5  # Check active app every 5 seconds
        os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

    def _capture_screenshot(self):
        """Capture, compress, and save a screenshot."""
        if not ImageGrab:
            logger.warning("Pillow not available — cannot capture screenshots")
            return None, None

        try:
            # Capture full screen
            screenshot = ImageGrab.grab()

            # Resize to low resolution
            width, height = screenshot.size
            ratio = self.low_res_width / width
            new_height = int(height * ratio)
            screenshot = screenshot.resize((self.low_res_width, new_height), Image.LANCZOS)

            # Save as compressed JPEG
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"screenshot_{timestamp}.jpg"
            filepath = os.path.join(SCREENSHOTS_DIR, filename)
            screenshot.save(filepath, 'JPEG', quality=50, optimize=True)

            # Run OCR
            ocr_text = ''
            if pytesseract:
                try:
                    ocr_text = pytesseract.image_to_string(screenshot)
                    ocr_text = ocr_text.strip()
                except Exception as e:
                    logger.warning(f"OCR failed: {e}")

            return filepath, ocr_text

        except Exception as e:
            logger.error(f"Screenshot capture failed: {e}")
            return None, None

    def _take_and_save(self):
        """Take a screenshot and save to database."""
        filepath, ocr_text = self._capture_screenshot()
        if filepath:
            active_app = get_active_window_app()
            self.db.insert_screenshot_event(
                image_path=filepath,
                ocr_text=ocr_text,
                active_app=active_app,
                timestamp=datetime.now().astimezone().isoformat()
            )
            logger.info(f"Screenshot saved: {filepath} (OCR: {len(ocr_text)} chars)")

    def _monitor_loop(self):
        """Main monitoring loop — periodic + app-switch triggers."""
        last_periodic = time.time()

        while self._running:
            try:
                now = time.time()
                current_app = get_active_window_app()
                should_capture = False

                # Periodic capture (every self.interval seconds)
                if (now - last_periodic) >= self.interval:
                    should_capture = True
                    last_periodic = now

                # App switch capture
                if current_app != self._last_app and self._last_app is not None:
                    # Only capture on "major" app switches (ignore system processes)
                    minor_apps = {'explorer.exe', 'SearchUI.exe', 'ShellExperienceHost.exe', 'RuntimeBroker.exe'}
                    if current_app not in minor_apps and self._last_app not in minor_apps:
                        should_capture = True
                        last_periodic = now  # Reset periodic timer

                self._last_app = current_app

                if should_capture:
                    self._take_and_save()

            except Exception as e:
                logger.error(f"Screenshot tracker error: {e}")

            time.sleep(self._app_check_interval)

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        logger.info("Screenshot tracker started")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Screenshot tracker stopped")

    @property
    def is_running(self):
        return self._running
