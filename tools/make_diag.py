from pathlib import Path
import re

root = Path(r"D:\repos\Novel")
html = (root / "index.html").read_text(encoding="utf-8")
script = """
<script>
window.addEventListener('load', function(){
  var vw = window.innerWidth;
  var bad = [];
  document.querySelectorAll('*').forEach(function(e){
    var r = e.getBoundingClientRect();
    if (r.right > vw + 1 || r.left < -1) {
      bad.push(e.tagName + (e.className ? '.' + String(e.className).replace(/\\s+/g,'.') : '') +
               ' L' + Math.round(r.left) + ' R' + Math.round(r.right) + ' W' + Math.round(r.width));
    }
  });
  var d = document.createElement('div');
  d.id = 'DIAG';
  d.textContent = 'VIEWPORT=' + vw + ' SCROLLW=' + document.documentElement.scrollWidth +
                  ' BAD=' + bad.slice(0, 30).join(' || ');
  document.body.appendChild(d);
});
</script>
"""
html = html.replace("</body>", script + "</body>")
(root / "work" / "diag.html").write_text(html, encoding="utf-8")
print("wrote diag")
