import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

width = int(sys.argv[1]) if len(sys.argv) > 1 else 1440
height = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
selector = sys.argv[3] if len(sys.argv) > 3 else "#experiments"
name = sys.argv[4] if len(sys.argv) > 4 else "check_section"

out = Path(r"D:\repos\Novel\out\site") / f"{name}.png"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": width, "height": height}, device_scale_factor=1,
                    is_mobile=width < 600, has_touch=width < 600)
    pg.goto(Path(r"D:\repos\Novel\index.html").as_uri())
    pg.wait_for_timeout(900)
    el = pg.query_selector(selector)
    el.scroll_into_view_if_needed()
    pg.wait_for_timeout(500)
    el.screenshot(path=str(out))
    print("wrote", out)
    b.close()
