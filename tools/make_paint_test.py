from pathlib import Path

p = Path(r"D:\repos\Novel")
h = (p / "index.html").read_text(encoding="utf-8")
inject = """<script>
window.addEventListener("load", function(){
  document.documentElement.style.scrollBehavior = "auto";
  var e = document.getElementById("paint");
  if(e) e.scrollIntoView();
});
</script></body>"""
(p / "work" / "paint_test.html").write_text(h.replace("</body>", inject), encoding="utf-8")
print("wrote", (p / "work" / "paint_test.html").stat().st_size)
