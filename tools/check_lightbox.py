from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.goto(Path(r"D:\repos\Novel\index.html").as_uri())
    pg.wait_for_timeout(800)
    imgs = pg.query_selector_all("#experiments .uvstrip img")
    print("atlas thumbs", len(imgs))
    for i, im in enumerate(imgs):
        im.scroll_into_view_if_needed()
        im.click()
        pg.wait_for_timeout(250)
        print(i, "cap:", pg.inner_text("#lb-cap")[:80])
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(150)
    b.close()
