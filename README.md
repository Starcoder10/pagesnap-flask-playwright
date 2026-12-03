# PageSnap — Flask + Playwright Web Inspector

A beginner-friendly website built with **Flask** and **Playwright**.

## What It Does
1. **Flask** serves the web interface, handles form submissions, and serves generated files.
2. **Playwright** launches a headless Chromium browser in the background whenever you submit a URL, loads the page, extracts metadata (title, HTTP status, load time, link count, `<h1>`), and generates a **PNG screenshot** and **PDF** download.

## Setup & Run

```powershell
# 1. Create and activate a virtual environment (or use uv)
python -m venv .venv
.venv\Scripts\activate

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Download Playwright's Chromium browser (one-time setup)
playwright install chromium

# 4. Run the Flask website
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

## Run the Automated Playwright Test

```powershell
python test_app.py
```
