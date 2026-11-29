from pathlib import Path
from playwright.sync_api import sync_playwright

URL = Path(r"D:\repos\Novel\index.html").as_uri()
errors = []

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    pg.goto(URL)
    pg.wait_for_timeout(700)
    pg.click('.side-nav a[href="#controls"]')
    pg.wait_for_timeout(1300)
    y = pg.evaluate("window.scrollY")
    top = pg.evaluate("document.querySelector('#controls').getBoundingClientRect().top")
    active = pg.evaluate("document.querySelector('.side-nav a.active').textContent")
    print("desktop scrollY", round(y), "controls top", round(top), "active", repr(active.strip()))

    pg.click('.side-nav a[href="#coverage"]')
    pg.wait_for_timeout(1300)
    top3 = pg.evaluate("document.querySelector('#coverage').getBoundingClientRect().top")
    active3 = pg.evaluate("document.querySelector('.side-nav a.active').textContent")
    print("coverage top", round(top3), "active", repr(active3.strip()))

    pg.click('.side-nav a[href="#eli5"]')
    pg.wait_for_timeout(1300)
    top2 = pg.evaluate("document.querySelector('#eli5').getBoundingClientRect().top")
    active2 = pg.evaluate("document.querySelector('.side-nav a.active').textContent")
    print("eli5 top", round(top2), "active", repr(active2.strip()))

    pg.set_viewport_size({"width": 500, "height": 900})
    pg.reload()
    pg.wait_for_timeout(700)
    pg.click("#menu-toggle")
    pg.wait_for_timeout(400)
    opened = pg.evaluate("document.getElementById('side-nav').classList.contains('open')")
    backdrop = pg.evaluate("document.getElementById('nav-backdrop').classList.contains('show')")
    print("mobile open", opened, "backdrop", backdrop)
    pg.click('.side-nav a[href="#paper"]')
    pg.wait_for_timeout(1300)
    closed = pg.evaluate("!document.getElementById('side-nav').classList.contains('open')")
    y2 = pg.evaluate("window.scrollY")
    print("mobile closed", closed, "scrollY", round(y2))
    print("errors", errors)
    b.close()
