import threading
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import app


class ServerThread(threading.Thread):
    """Run the Flask app in a background thread for automated Playwright testing."""

    def __init__(self, flask_app):
        super().__init__(daemon=True)
        self.server = make_server("127.0.0.1", 0, flask_app, threaded=True)
        self.port = self.server.server_port

    def run(self):
        self.server.serve_forever()

    def shutdown(self):
        self.server.shutdown()


def test_flask_and_playwright_end_to_end():
    server = ServerThread(app)
    server.start()
    base_url = f"http://127.0.0.1:{server.port}"

    try:
        # Verify the server is listening
        with urlopen(f"{base_url}/health", timeout=5) as resp:
            assert resp.status == 200

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            # 1. Load the Flask homepage
            page.goto(base_url, wait_until="load")
            assert "PageSnap Web Inspector" in page.locator("h1").inner_text()

            # 2. Submit the Flask app's own /health URL so the test works even offline
            page.fill("#url-input", f"{base_url}/health")
            page.click("#capture-btn")

            # 3. Verify Flask rendered the Playwright capture results and screenshot
            page.wait_for_selector("#results", timeout=30000)
            assert "200" in page.locator("#results").inner_text()
            img_src = page.locator(".screenshot-frame img").get_attribute("src")
            assert img_src and img_src.endswith(".png")

            browser.close()

        print("PASS: Flask + Playwright end-to-end test succeeded.")
    finally:
        server.shutdown()
        time.sleep(0.1)


if __name__ == "__main__":
    test_flask_and_playwright_end_to_end()
