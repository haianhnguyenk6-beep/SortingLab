"""Run against a disposable checkout. Benchmarks overwrite local results."""
import csv
import sys
import threading
from pathlib import Path

from dashboard import server


def capture(page, selector, rows, name):
    panel = page.locator(selector)
    panel.wait_for(timeout=120000)
    panel.evaluate("el => el.scrollIntoView({block:'center'})")
    page.screenshot(path=f"captures/{name}.png")
    assert len(rows) == 6
    for index, key in enumerate(("median_ms", "peak_kb")):
        card = panel.locator("section").nth(index)
        expected = sorted(rows, key=lambda r: float(r[key]))
        for i, row in enumerate(expected):
            line = card.locator("[data-algorithm]").nth(i)
            assert line.get_attribute("data-algorithm") == row["algorithm"]
            value = line.locator("strong").inner_text().replace(".", "").replace(",", ".")
            assert abs(float(value)-float(row[key])) <= float(row[key])*0.000051
    details = panel.locator("xpath=following-sibling::details[1]")
    details.locator("summary").click()
    assert details.evaluate("el => el.open")


def check():
    from playwright.sync_api import sync_playwright
    Path("captures").mkdir(exist_ok=True)
    with server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler) as http:
        threading.Thread(target=http.serve_forever, daemon=True).start()
        with sync_playwright() as pw:
            options = dict(channel="chrome") if sys.platform == "win32" else dict(executable_path="/usr/bin/chromium")
            browser = pw.chromium.launch(**options)
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.on("pageerror", lambda error: print(error))
            page.set_default_timeout(120000)
            base = f"http://127.0.0.1:{http.server_port}"
            page.goto(base)
            with page.expect_response("**/api/demo?*") as response:
                page.click("#run")
            capture(page, "#demoBars", response.value.json()["rows"], "experiment")
            page.goto(base + "/real-data")
            page.select_option("#local-dataset", "superstore")
            page.click("form.source-action button")
            page.select_option("[name=column]", "Sales")
            page.select_option("[name=limit]", "1000")
            page.click("form[action='/benchmark'] button")
            page.wait_for_url("**/powerbi")
            with server.OUTPUT.open(encoding="utf-8-sig") as stream:
                capture(page, "#latestMetrics", list(csv.DictReader(stream)), "real-life")
            browser.close()
        http.shutdown()


if __name__ == "__main__":
    if "batch" in sys.argv:
        rows, missing = server.run_all_datasets()
        print(len(rows), missing, [(r["algorithm"], r["status"]) for r in rows if r["status"] != "ok"])
        assert not missing and len(rows) == 54
        assert all(r["status"] in ("ok", "skipped") for r in rows)
        assert server.benchmark_excel_bytes(server.BATCH_OUTPUT).startswith(b"PK")
    else:
        check()
