from pathlib import Path

p = Path(r"D:\repos\Novel")
h = (p / "index.html").read_text(encoding="utf-8")
inject = r"""<script>
(function(){
  function go(){
    var st = document.getElementById("paintStatus");
    if(!st || st.textContent.indexOf("ready") < 0){ setTimeout(go, 100); return; }
    document.documentElement.style.scrollBehavior = "auto";
    var sec = document.getElementById("paint");
    if(sec) sec.scrollIntoView();
    var sw = document.querySelector('.sw[data-color="#ffffff"]');
    if(sw) sw.click();
    var si = document.getElementById("size");
    si.value = 40;
    si.dispatchEvent(new Event("input", {bubbles:true}));
    var c = document.getElementById("atlasCanvas");
    var r = c.getBoundingClientRect();
    function ev(type, x, y){
      c.dispatchEvent(new PointerEvent(type, {bubbles:true, cancelable:true,
        pointerId:1, isPrimary:true, clientX:x, clientY:y, button:0, buttons:1}));
    }
    var y = r.top + r.height * (24/512);
    ev("pointerdown", r.left + r.width*0.28, y);
    for(var i=1;i<=12;i++){
      ev("pointermove", r.left + r.width*(0.28 + 0.44*i/12), y);
    }
    window.dispatchEvent(new PointerEvent("pointerup", {bubbles:true, pointerId:1, isPrimary:true}));
    document.title = "PAINT TEST";
  }
  setTimeout(go, 400);
})();
</script></body>"""
(p / "work" / "paint_interact.html").write_text(h.replace("</body>", inject), encoding="utf-8")
print("wrote", (p / "work" / "paint_interact.html").stat().st_size)
