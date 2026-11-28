"""Optional real-browser verification. Requires requirements-browser.txt and Chrome.

Run: python scripts/browser_check.py --url http://127.0.0.1:8741
"""

import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8741")
    parser.add_argument("--screenshot", default="docs/screenshot.png")
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1100}, device_scale_factor=1)
        errors, external = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page.on(
            "request",
            lambda req: external.append(req.url)
            if not req.url.startswith(args.url) and not req.url.startswith("blob:")
            else None,
        )
        page.goto(args.url)
        expect(page.locator("#status")).to_contain_text("Known demo ready")
        page.locator("#nominal").click()
        expect(page.locator("#status")).to_contain_text(
            "No-fault reference: completed", timeout=20000
        )
        page.locator("#run").click()
        expect(page.locator("#status")).to_contain_text("Fault case: collision")
        page.locator("#play").click()
        page.wait_for_timeout(200)
        assert float(page.locator("#timeline").input_value()) > 0
        page.locator("#timeline").evaluate(
            "el => { el.value = 2; el.dispatchEvent(new Event('input')); }"
        )
        expect(page.locator("#time")).to_contain_text("2.00")
        page.locator("#reduce").click()
        expect(page.locator("#status")).to_contain_text("Simplified: 3 → 1", timeout=20000)
        assert int(page.locator("#metric-attempts").inner_text()) > 2
        page.locator("#compare").click()
        expect(page.locator("#status")).to_contain_text("baseline collision; robust completed")
        expect(page.locator("#robust-view")).to_be_visible()
        assert page.locator("#world-baseline").evaluate("c => c.width > 100 && c.height > 100")
        with page.expect_download() as download:
            page.locator("#export").click()
        exported = json.loads(Path(download.value.path()).read_text())
        assert len(exported["scenario"]["faults"]) == 1
        page.locator("#campaign").click()
        expect(page.locator("#status")).to_contain_text("Campaign finished", timeout=20000)
        assert page.locator("#results tr").count() == 8
        screenshot = Path(args.screenshot)
        screenshot.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(screenshot), full_page=True)
        # Imported cases are validated by a real no-fault run.
        page.locator("#file").set_input_files(
            {
                "name": "case.json",
                "mimeType": "application/json",
                "buffer": json.dumps(exported).encode(),
            }
        )
        expect(page.locator("#status")).to_contain_text("Case validated")
        page.locator("summary").click()
        page.locator("#scenario-editor").fill("{broken")
        page.locator("#apply").click()
        expect(page.locator("#error")).to_be_visible()
        page.locator("#reset").click()
        expect(page.locator("#error")).to_be_hidden()
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#compare").click()
        expect(page.locator("#status")).to_contain_text("baseline collision; robust completed")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("#world-robust")).to_be_visible()
        page.screenshot(path=str(screenshot.with_name("screenshot-mobile.png")), full_page=True)
        page.locator("#count").fill("64")
        page.locator("#campaign").click()
        expect(page.locator("#cancel")).to_be_visible()
        page.locator("#cancel").click()
        expect(page.locator("#error")).to_contain_text("cancelled", timeout=20000)
        assert not errors, errors
        assert not external, external
        browser.close()
        print("Browser PASS: nominal, collision, playback/scrub, reduction, comparison, campaign,")
        print(
            "export/import, validation error, cancel, mobile sizing; "
            "no console errors/network assets."
        )


if __name__ == "__main__":
    main()
