"""Render hero.html to the README's hero, docs/assets/hero-{dark,light}.png.

    uv run --with playwright python docs/assets/src/record_hero.py

Uses Google Chrome ($CHROME, else macOS's path). Not a test.
"""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME)
    for theme in ("dark", "light"):
        page = browser.new_page(viewport={"width": 1200, "height": 560}, device_scale_factor=4 / 3)
        page.goto(f"{(HERE / 'hero.html').as_uri()}?theme={theme}")
        page.wait_for_timeout(300)
        page.screenshot(path=HERE.parent / f"hero-{theme}.png")
        page.close()
    browser.close()
