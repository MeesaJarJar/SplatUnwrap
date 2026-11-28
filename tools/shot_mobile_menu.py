from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path(r"D:\repos\Novel\out\site\check_mobile_menu.png")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 500, "height": 900}, is_mobile=True, has_touch=True)
    pg.goto(Path(r"D:\repos\Novel\index.html").as_uri())
    pg.wait_for_timeout(700)
    pg.click("#menu-toggle")
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(out))
    print("wrote", out)
    b.close()
