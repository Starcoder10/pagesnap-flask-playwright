import os
import time
import uuid
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, render_template, request, send_from_directory, url_for
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).resolve().parent
CAPTURES_DIR = BASE_DIR / "static" / "captures"
CAPTURES_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)


def normalize_url(raw_url: str) -> str:
    """Ensure the user-provided URL has a valid http/https scheme."""
    cleaned = raw_url.strip()
    if not cleaned:
        raise ValueError("Please enter a website URL.")

    if not cleaned.startswith(("http://", "https://")):
        cleaned = f"https://{cleaned}"

    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Please enter a valid http:// or https:// URL.")

    return cleaned


def capture_webpage(url: str, full_page: bool = False) -> dict:
    """Use Playwright (headless Chromium) to visit a URL, extract metadata, and save PNG + PDF."""
    capture_id = uuid.uuid4().hex[:10]
    png_filename = f"{capture_id}.png"
    pdf_filename = f"{capture_id}.pdf"
    png_path = CAPTURES_DIR / png_filename
    pdf_path = CAPTURES_DIR / pdf_filename

    start_time = time.perf_counter()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        try:
            response = page.goto(url, wait_until="load", timeout=20000)
            elapsed_ms = round((time.perf_counter() - start_time) * 1000)

            title = page.title() or "(No page title)"
            final_url = page.url
            status_code = response.status if response else None
            link_count = page.locator("a").count()
            heading_text = ""
            if page.locator("h1").count() > 0:
                heading_text = page.locator("h1").first.inner_text().strip()

            page.screenshot(path=str(png_path), full_page=full_page)
            page.pdf(path=str(pdf_path), format="A4", print_background=True)
        finally:
            context.close()
            browser.close()

    return {
        "capture_id": capture_id,
        "requested_url": url,
        "final_url": final_url,
        "title": title,
        "heading": heading_text,
        "status_code": status_code,
        "load_time_ms": elapsed_ms,
        "link_count": link_count,
        "full_page": full_page,
        "png_filename": png_filename,
        "pdf_filename": pdf_filename,
        "png_url": url_for("static", filename=f"captures/{png_filename}"),
        "pdf_download_url": url_for("download_capture", filename=pdf_filename),
        "png_download_url": url_for("download_capture", filename=png_filename),
    }


@app.route("/", methods=["GET", "POST"])
def index():
    """Render the home page and handle Playwright capture requests."""
    result = None
    error = None
    entered_url = ""
    full_page = False

    if request.method == "POST":
        entered_url = request.form.get("url", "")
        full_page = request.form.get("full_page") == "on"

        try:
            target_url = normalize_url(entered_url)
            result = capture_webpage(target_url, full_page=full_page)
        except ValueError as exc:
            error = str(exc)
        except PlaywrightTimeoutError:
            error = "The website took too long to respond (timed out after 20 seconds)."
        except Exception as exc:
            error = f"Could not capture that page: {exc}"

    return render_template(
        "index.html",
        result=result,
        error=error,
        entered_url=entered_url,
        full_page=full_page,
    )


@app.route("/download/<path:filename>")
def download_capture(filename: str):
    """Serve captured PNG or PDF files as a download."""
    return send_from_directory(CAPTURES_DIR, filename, as_attachment=True)


@app.route("/health")
def health():
    """Simple health-check route for Flask."""
    return {"status": "ok", "framework": "flask", "automation": "playwright"}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=True)
