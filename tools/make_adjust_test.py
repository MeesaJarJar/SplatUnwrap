from pathlib import Path

p = Path(r"D:\repos\Novel")
h = (p / "index.html").read_text(encoding="utf-8")
inject = """<script>
(function(){
  function go(){
    var st = document.getElementById("paintStatus");
    if(!st || st.textContent.indexOf("ready") < 0){ setTimeout(go, 100); return; }
    document.documentElement.style.scrollBehavior = "auto";
    var sec = document.getElementById("paint");
    if(sec) sec.scrollIntoView();
    document.getElementById("adjBody").click();
    var hue = document.getElementById("adjHue");
    hue.value = 120;
    hue.dispatchEvent(new Event("input", {bubbles:true}));
    document.title = "ADJUST TEST";
  }
  setTimeout(go, 500);
})();
</script></body>"""
(p / "work" / "paint_adjust_test.html").write_text(h.replace("</body>", inject), encoding="utf-8")
print("wrote", (p / "work" / "paint_adjust_test.html").stat().st_size)
