# 🧠 Digital Memory Index

**Personal Life Search Engine** — Search your digital past with natural language.

Digital Memory Index is a privacy-first desktop application that continuously tracks your digital activities and lets you search through them using natural language queries. Everything stays local on your machine.

![Electron](https://img.shields.io/badge/Electron-28-47848F?logo=electron&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ Features

- **🔍 Natural Language Search** — Find anything you've done using everyday language ("that PDF I opened yesterday", "code I copied last week")
- **📁 File Tracking** — Logs files you open, with file type and application info
- **📋 Clipboard History** — Saves everything you copy, with auto-categorization
- **🌐 Browser History** — Reads Chrome & Edge browsing history
- **📸 Periodic Screenshots** — Takes screenshots with OCR text extraction
- **📊 Activity Stats** — Visual dashboard of your digital activity
- **⏱ Timeline View** — Browse your activity day by day
- **🔒 Privacy First** — 100% local, offline storage. No cloud. No telemetry.
- **🗑 Data Control** — Delete data by time range or wipe everything

## 🛠 Tech Stack

| Layer     | Technology                        |
|-----------|-----------------------------------|
| Frontend  | Electron 28, HTML/CSS/JS          |
| Backend   | Python, FastAPI, Uvicorn          |
| Database  | SQLite (WAL mode)                 |
| Search    | Whoosh (full-text search engine)  |
| OCR       | Tesseract (via pytesseract)       |

## 🚀 Getting Started

### Prerequisites

- [Node.js](https://nodejs.org/) (v18+)
- [Python](https://www.python.org/) (v3.10+)
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) (optional, for screenshot OCR)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/digital-memory-index.git
   cd digital-memory-index
   ```

2. **Install Node dependencies**
   ```bash
   npm install
   ```

3. **Set up Python environment**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   # source .venv/bin/activate   # macOS/Linux
   pip install -r backend/requirements.txt
   ```

4. **Run the app**
   ```bash
   npm start
   ```

## 📂 Project Structure

```
digital-memory-index/
├── electron/           # Electron main & preload scripts
│   ├── main.js
│   └── preload.js
├── backend/            # Python FastAPI backend
│   ├── main.py         # API server entry point
│   ├── database.py     # SQLite database layer
│   ├── search_engine.py
│   ├── tagger.py       # Auto-tagging engine
│   └── trackers/       # Activity trackers
│       ├── file_tracker.py
│       ├── clipboard_tracker.py
│       ├── browser_tracker.py
│       └── screenshot_tracker.py
├── ui/                 # Frontend HTML/CSS/JS
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   └── pages/
├── data/               # Local data (gitignored)
├── package.json
└── README.md
```

## ⚙️ Configuration

The app stores settings in the SQLite database. You can configure:

- **Tracking toggle** — Pause/resume all tracking
- **Screenshot interval** — How often screenshots are captured
- **Ignored apps** — Apps to exclude from tracking
- **Data retention** — Delete old data by time range

## 🔐 Privacy

- All data is stored **locally** in `data/memory_index.db`
- No network requests are made (except for local `localhost` API)
- Screenshots and OCR text never leave your machine
- You can delete all data at any time from the Settings page

## 📄 License

This project is licensed under the MIT License.
