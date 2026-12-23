"""Render the README screenshots from the built-in fictional library only."""
import os
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "screenshots"
ZONE = "America/New_York"


def capture(page, name):
    page.mouse.move(1, 1)
    page.screenshot(path=OUT / f"{name}.png", animations="disabled")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw, subprocess.Popen(
        [sys.executable, "-B", "run.py", "view", "--demo", "--no-browser"],
        cwd=ROOT, env={**os.environ, "TZ": ZONE}, stdout=subprocess.PIPE, text=True
    ) as server:
        try:
            link = next(line.strip() for line in server.stdout if line.startswith("http://127.0.0.1:"))
            browser = pw.chromium.launch(channel="chrome")
            page = browser.new_page(viewport={"width": 1120, "height": 690}, device_scale_factor=2,
                                    locale="en-US", timezone_id=ZONE, reduced_motion="reduce")
            page.clock.set_fixed_time("2026-12-23T15:00:00-05:00")
            page.goto(link)
            expect(page.locator("#mode")).to_have_text("Sample data")
            expect(page.locator("#name")).to_have_text("Maya Chen")
            expect(page.locator("#details")).to_contain_text("28,461")
            page.locator("#showTimeline").click()
            expect(page.locator("#rail")).to_be_in_viewport()
            expect(page.locator("#rows img")).to_be_in_viewport()
            for scheme in ("light", "dark"):
                page.emulate_media(color_scheme=scheme)
                expect(page.locator("#rows img")).to_be_in_viewport()
                capture(page, "conversation-" + scheme)
            page.set_viewport_size({"width": 1060, "height": 384})
            page.locator("#allMedia").click()
            expect(page.locator("#mediaPane .enlarge img")).to_have_count(3)
            expect(page.locator("#mediaPane .playBadge")).to_have_text(["0:04", "0:04"])
            for scheme in ("dark", "light"):
                page.emulate_media(color_scheme=scheme)
                capture(page, "media-" + scheme)
            browser.close()
        finally:
            server.terminate()


if __name__ == "__main__":
    main()
