import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
h = Path(r"D:\repos\Novel\index.html").read_text(encoding="utf-8")
print("size MB", round(len(h.encode()) / 1048576, 2))
print("sections open/close", h.count("<section"), h.count("</section>"))
print("ids", re.findall(r'<section id="([^"]+)"', h))
print("nav", re.findall(r'<a href="#([^"]+)">([^<]+)</a>', h[h.index("<nav>"):h.index("</nav>")]))
print("figures", h.count('class="render"'), "zoom imgs", h.count('class="zoom"'))
print("placeholders", re.findall(r"__[A-Z_]+__", h))
print("scripts", h.count("<script"), h.count("</script>"))
print("atlas imgs", h.count('class="atlas-figure"'))
