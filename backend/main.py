"""
Digital Memory Index — FastAPI Backend Server
Main entry point for the Python backend service.
"""

import os
import sys
import json
import logging
import threading
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel
from typing import Optional, List

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import Database
from search_engine import SearchEngine
from tagger import Tagger
from trackers.file_tracker import FileTracker
from trackers.clipboard_tracker import ClipboardTracker
from trackers.browser_tracker import BrowserTracker
from trackers.screenshot_tracker import ScreenshotTracker

# ---- Logging ----
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger('MemoryIndex')

# ---- Global State ----
db = Database()
search_engine = SearchEngine(db)
tagger = Tagger(db)

file_tracker = FileTracker(db)
clipboard_tracker = ClipboardTracker(db)
browser_tracker = BrowserTracker(db)
screenshot_tracker = ScreenshotTracker(db)

tracking_paused = False


def start_all_trackers():
    global tracking_paused
    if tracking_paused:
        return
    file_tracker.start()
    clipboard_tracker.start()
    browser_tracker.start()
    screenshot_tracker.start()
    logger.info("All trackers started")


def stop_all_trackers():
    file_tracker.stop()
    clipboard_tracker.stop()
    browser_tracker.stop()
    screenshot_tracker.stop()
    logger.info("All trackers stopped")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start trackers on startup, stop on shutdown."""
    start_all_trackers()
    # Rebuild search index on startup
    threading.Thread(target=search_engine.rebuild_index, daemon=True).start()
    yield
    stop_all_trackers()


# ---- FastAPI App ----
app = FastAPI(
    title="Digital Memory Index",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---- Models ----
class SettingsUpdate(BaseModel):
    paused: Optional[bool] = None
    ignored_apps: Optional[List[str]] = None
    screenshot_interval: Optional[int] = None


class DeleteRequest(BaseModel):
    hours: Optional[int] = None
    days: Optional[int] = None
    all_data: Optional[bool] = False


# ---- API Routes ----

@app.get("/api/search")
async def search(q: str = Query(..., min_length=1)):
    """Natural language search across all tracked data."""
    results = search_engine.search(q)
    return {"query": q, "results": results, "count": len(results)}


@app.get("/api/timeline")
async def timeline(date: Optional[str] = None):
    """Get timeline events for a specific date."""
    events = db.get_timeline(date_str=date)
    
    # Group by time of day
    morning = []    # 5:00 - 11:59
    afternoon = []  # 12:00 - 16:59
    evening = []    # 17:00 - 20:59
    night = []      # 21:00 - 4:59
    
    for event in events:
        try:
            hour = int(event['timestamp'][11:13])
            if 5 <= hour < 12:
                morning.append(event)
            elif 12 <= hour < 17:
                afternoon.append(event)
            elif 17 <= hour < 21:
                evening.append(event)
            else:
                night.append(event)
        except (ValueError, IndexError):
            morning.append(event)
    
    return {
        "date": date or datetime.now().strftime('%Y-%m-%d'),
        "events": events,
        "grouped": {
            "morning": morning,
            "afternoon": afternoon,
            "evening": evening,
            "night": night,
        },
        "total": len(events)
    }


@app.get("/api/stats")
async def stats():
    """Get aggregated statistics."""
    return db.get_stats()


@app.get("/api/status")
async def status():
    """Get current tracking status."""
    return {
        "tracking_paused": tracking_paused,
        "trackers": {
            "file": file_tracker.is_running,
            "clipboard": clipboard_tracker.is_running,
            "browser": browser_tracker.is_running,
            "screenshot": screenshot_tracker.is_running,
        },
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/api/settings")
async def update_settings(settings: SettingsUpdate):
    """Update tracking settings."""
    global tracking_paused

    if settings.paused is not None:
        tracking_paused = settings.paused
        if tracking_paused:
            stop_all_trackers()
            logger.info("Tracking paused by user")
        else:
            start_all_trackers()
            logger.info("Tracking resumed by user")
        db.set_setting('tracking_paused', str(tracking_paused))

    if settings.ignored_apps is not None:
        db.set_setting('ignored_apps', json.dumps(settings.ignored_apps))

    if settings.screenshot_interval is not None:
        db.set_setting('screenshot_interval', str(settings.screenshot_interval))
        screenshot_tracker.interval = settings.screenshot_interval

    return {"status": "ok", "paused": tracking_paused}


@app.post("/api/delete")
async def delete_data(req: DeleteRequest):
    """Delete tracked data by time range."""
    result = db.delete_data(hours=req.hours, days=req.days, all_data=req.all_data)
    if result:
        # Rebuild search index after deletion
        threading.Thread(target=search_engine.rebuild_index, daemon=True).start()
        return {"status": "ok", "message": "Data deleted successfully"}
    raise HTTPException(status_code=400, detail="Invalid delete parameters")


@app.post("/api/reindex")
async def reindex():
    """Manually trigger search index rebuild."""
    threading.Thread(target=search_engine.rebuild_index, daemon=True).start()
    return {"status": "ok", "message": "Reindexing started"}


@app.get("/api/screenshot/{filename}")
async def get_screenshot(filename: str):
    """Serve a screenshot image."""
    from database import SCREENSHOTS_DIR
    filepath = os.path.join(SCREENSHOTS_DIR, filename)
    if os.path.exists(filepath):
        return FileResponse(filepath, media_type="image/jpeg")
    raise HTTPException(status_code=404, detail="Screenshot not found")


# ---- Main ----
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=5678, log_level="info")
