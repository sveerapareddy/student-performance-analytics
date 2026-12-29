"""Run against the local Streamlit server. Save responsive screenshots for the README."""

from pathlib import Path
from playwright.sync_api import expect, sync_playwright

OUT = Path("outputs")
OUT.mkdir(exist_ok=True)
ROOT = "http://127.0.0.1:8501/"
expect.set_options(timeout=25000)


def click(page, text):
    page.get_by_text(text, exact=True).first.click()


def snapshot(page, name):
    page.evaluate("document.fonts.ready")
    page.mouse.move(1, 1)
    page.screenshot(path=OUT / f"{name}.png", animations="disabled")
    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
    assert page.evaluate("""() => {
        const region = document.querySelector('[data-testid="stMain"]');
        return region && region.scrollWidth <= region.clientWidth + 2;
    }"""), "Horizontal overflow"


def download(page, caption):
    with page.expect_download(timeout=15000) as result:
        click(page, caption)
    return result.value.path().read_text(encoding="utf-8-sig")


def check(page, mobile):
    expect(page.locator(".js-plotly-plot")).to_have_count(2)
    expect(page.get_by_text("Numbers behind the charts",exact=True)).to_be_visible()
    snapshot(page,"mobile" if mobile else "overview")
    if mobile:
        return
    rows = download(page,"Download table")
    assert "212" in rows and "305" in rows
    page.locator('[data-testid="stSelectbox"]').first.locator('[data-baseweb="select"]').click()
    page.get_by_role("option",name="Recorded absences").first.click()
    expect(page.get_by_text("Recorded absences · Hover",exact=False)).to_be_visible()
    assert "244" in download(page,"Download table")
    click(page,"Models")
    expect(page.get_by_text("Score cutoff",exact=True)).to_be_visible()
    expect(page.locator(".js-plotly-plot")).to_have_count(1)
    snapshot(page,"models")
    assert "Random forest" in download(page,"Download table")
    click(page,"Audit")
    expect(page.get_by_text("Does recall vary by school?",exact=True)).to_be_visible()
    expect(page.locator(".js-plotly-plot")).to_have_count(2)
    snapshot(page,"audit")
    click(page,"Methods")
    expect(page.get_by_text("A practical next study",exact=True)).to_be_visible()
    assert '"test_n": 130' in download(page,"Download aggregate results")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for size, mobile in [((1380,1030),False), ((390,844),True)]:
                page = browser.new_page(viewport=dict(width=size[0],height=size[1]), reduced_motion="reduce")
                page.set_default_timeout(22000)
                try:
                    page.goto(ROOT)
                    check(page, mobile)
                except Exception:
                    page.screenshot(path=OUT/"diagnostic.png")
                    print(page.locator("body").inner_text()[:2500])
                    raise
                finally:
                    page.close()
        finally:
            browser.close()
