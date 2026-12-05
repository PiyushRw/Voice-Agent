"""Exercise the built frontend against a disposable local text workspace."""
from multiprocessing import get_context
import os
from pathlib import Path
import socket
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from urllib.error import URLError
from urllib.request import urlopen

import uvicorn
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check_workspace(url):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url)

        expect(page.get_by_text("Shared demo:", exact=True)).to_be_visible()
        expect(page.get_by_role("button", name="Start voice call")).to_have_count(0)
        page.get_by_role("button", name="Start text chat").click()
        expect(page.get_by_text("TEXT DEMO · LOCAL", exact=True)).to_be_visible()
        transcript = page.get_by_role("log", name="Call transcript")
        expect(transcript.get_by_text("Hi there!", exact=False)).to_be_visible()
        page.get_by_role("button", name="Ask about pricing").click()
        question = "What is the pricing for Professional?"
        expect(transcript.get_by_text(question, exact=True)).to_be_visible()
        expect(transcript.get_by_text("₹2,999", exact=False)).to_be_visible()
        expect(page.get_by_text("Sources · pricing.md", exact=True)).to_be_visible()

        for width in (1440, 390):
            page.set_viewport_size({"width": width, "height": 900})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            for control in (transcript, page.get_by_role("button", name="Send", exact=True)):
                box = control.bounding_box()
                assert box and box["x"] >= 0 and box["x"] + box["width"] <= width

        page.get_by_role("button", name="End call").click()
        expect(page.get_by_text("Call summary · neutral", exact=True)).to_be_visible()
        expect(page.get_by_text(f"Customer discussed: {question}", exact=True)).to_be_visible()
        page.get_by_role("button", name="Call history").click()
        page.get_by_role("button", name="Text demo").click()
        expect(page.get_by_role("log", name="Call transcript").get_by_text(question)).to_be_visible()
        assert not errors, errors
        browser.close()


def serve(listener, data):
    sys.path.insert(0, str(ROOT))
    os.environ.update(DATA_DIR=data, SALES_MODE="demo", APP_ACCESS_KEY="", ALLOW_SHARED_DEMO="true",
                      PYTHON_DOTENV_DISABLED="1", LANGSMITH_TRACING="false")
    config = uvicorn.Config("backend.main:app", log_level="warning", workers=1)
    uvicorn.Server(config).run(sockets=[listener])


def main():
    if not (ROOT / "frontend/dist/index.html").is_file():
        raise SystemExit("Build the frontend with npm --prefix frontend run build first.")
    with TemporaryDirectory(prefix="voice-agent-smoke-") as data:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            url = f"http://127.0.0.1:{listener.getsockname()[1]}"
            server = get_context("spawn").Process(target=serve, args=(listener, data), daemon=True)
            server.start()
        try:
            deadline = monotonic() + 30
            while True:
                try:
                    with urlopen(f"{url}/api/health", timeout=1):
                        break
                except (URLError, TimeoutError):
                    if not server.is_alive() or monotonic() >= deadline:
                        raise RuntimeError("Local demo server did not become ready") from None
                    sleep(0.2)
            check_workspace(url)
        finally:
            server.terminate()
            server.join()
    print("Browser smoke passed: text-only workspace, pricing reply and source, summary, history (1440px/390px).")


if __name__ == "__main__":
    main()
