"""Build a self-contained single-page site for the Novel / Isochroma project."""
from pathlib import Path
import base64
import io
import json

from PIL import Image

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "index.html"
MANIFEST_JSON = json.dumps(
    json.loads((ROOT / "dist/manifest.json").read_text()),
    separators=(",", ":")).replace("</", "<\\/")


def data_uri(path: Path, quality=88, max_size=None):
    im = Image.open(path).convert("RGB")
    if max_size and max(im.size) > max_size:
        im.thumbnail((max_size, max_size), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=quality, method=6)
    raw = buf.getvalue()
    print(f"{path.name:28s} {len(raw)/1024:7.1f} KB webp -> {len(raw)*1.34/1024:7.1f} KB b64")
    return "data:image/webp;base64," + base64.b64encode(raw).decode("ascii")


ORIG = data_uri(ROOT / "out/site/render_original.png", 91)
SHIP = data_uri(ROOT / "out/site/render_ship.png", 91)
STRIPS = data_uri(ROOT / "out/site/render_map.png", 91)
IMG_HIDE = data_uri(ROOT / "out/novel/hidetree_render.png", 86)
IMG_SEAM = data_uri(ROOT / "out/novel/seamhider_render.png", 86)
IMG_RIGID = data_uri(ROOT / "out/novel/rigidnet_render.png", 88)
IMG_HIDE_ATLAS = data_uri(ROOT / "out/novel/hidetree_atlas.png", 86, max_size=640)
IMG_SEAM_ATLAS = data_uri(ROOT / "out/novel/seamhider_atlas.png", 86, max_size=640)
IMG_RIGID_ATLAS = data_uri(ROOT / "out/novel/rigidnet_atlas.png", 86, max_size=640)
IMG_RIGID_ATLAS_CROP = data_uri(ROOT / "out/novel/rigidnet_atlas_crop.png", 86)
IMG_READABLE = data_uri(ROOT / "out/novel/readable_render.png", 88)
IMG_READABLE_ATLAS = data_uri(ROOT / "out/novel/anatomy3_atlas_labeled_2048.png", 88)
IMG_PATTERN_ATLAS = data_uri(ROOT / "out/novel/pattern_atlas_labeled_1024.png", 84)
IMG_PAPER_ATLAS = data_uri(ROOT / "out/novel/paperdoll_atlas_labeled_1024.png", 84)

# ---------------------------------------------------------------- Case 002
C2 = ROOT / "out/case002"
C2_METHODS = [
    ("hidetree", "HideTree", "Winner",
     "One branched seam, peeled into a disk. The cut that folds an animal flattens a cabinet: "
     "1 island, lowest Î”E, 0.0009% overlap."),
    ("conformal", "Conformal", "Clean",
     "Feature-cluster charts + ABF. Best PSNR of the batch; hairline seams on the top panel."),
    ("partkit", "PartKit", "Clean",
     "Spatial k-means parts + ABF. Eight charts, Î”E 0.0061, one seam across the shelf."),
    ("rigidnet", "RigidNet", "Exact",
     "Rigidly unfolded patches: zero flips and exact edge lengths, but 7,888 charts and a 7.5 MB atlas."),
    ("seamhider", "SeamHider", "Good",
     "Colour-gradient seams + ABF. Nearly hides the cuts, 0.0016% UV overlap."),
    ("panels", "Panels", "Readable",
     "Normal-cluster panels named TOP / FRONT / +X, ABF per panel. Most readable, largest Î”E."),
    ("fiveview", "FiveView", "Killed",
     "Six orthographic view projections. Overlaps at silhouettes: 8% UV overlap, 69k flips."),
]
C2_SRC = data_uri(C2 / "source_render.png", 88)
_cards = []
for _m, _label, _verdict, _desc in C2_METHODS:
    _rep = json.loads((C2 / f"{_m}_report.json").read_text())
    _r = data_uri(C2 / f"{_m}_render.png", 86)
    _a = data_uri(C2 / f"{_m}_atlas.png", 84, max_size=640)
    _tone = {"Winner": "gold", "Killed": "red"}.get(_verdict, "dim")
    _cards.append(f"""        <figure class="render">
          <img class="zoom" src="{_r}" alt="{_label} render on the cabinet">
          <figcaption><span class="tag {_tone}">{_verdict}</span><strong>{_label}</strong>
            <span class="desc">{_desc}</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· {_rep['charts']} charts</span></div>
            <img class="zoom" src="{_a}" data-cap="{_label} UV atlas Â· {_rep['charts']} charts"
                 alt="{_label} UV atlas" tabindex="0">
          </div>
        </figure>""")
C2_CARDS = "\n".join(_cards)

_rows = []
for _m, _label, _verdict, _desc in sorted(
        C2_METHODS, key=lambda t: json.loads((C2 / f"{t[0]}_report.json").read_text())["dE"]["mean"]):
    _rep = json.loads((C2 / f"{_m}_report.json").read_text())
    _cls = "ok" if _rep["dE"]["mean"] < 0.01 else ""
    _rows.append(
        f"        <tr><td>{_label}</td><td class=\"num\">{_rep['charts']:,}</td>"
        f"<td class=\"num {_cls}\">{_rep['dE']['mean']:.4f}</td>"
        f"<td class=\"num\">{_rep['psnr']:.1f} dB</td>"
        f"<td class=\"num\">{_rep['uvl_flips']:,}</td>"
        f"<td class=\"num\">{_rep['uv_overlap']*100:.3f}%</td>"
        f"<td class=\"num\">{_rep['atlas_kb']/1024:.1f} MB</td>"
        f"<td class=\"num\">{_rep['glb_mb']} MB</td></tr>")
C2_TABLE = "\n".join(_rows)
IMG_ORDER_WHOLE = data_uri(C2 / "whole150_render.png", 86)
IMG_ORDER_WHOLE_ATLAS = data_uri(C2 / "whole150_atlas.png", 84, max_size=640)
IMG_ORDER_PARTS = data_uri(C2 / "parts150_render.png", 86)
IMG_ORDER_PARTS_ATLAS = data_uri(C2 / "parts150_atlas.png", 84, max_size=640)
IMG_ORDER_BOX = data_uri(C2 / "boxparts150_render.png", 86)
IMG_ORDER_BOX_ATLAS = data_uri(C2 / "boxparts150_atlas.png", 84, max_size=640)
IMG_K10_1K = data_uri(C2 / "k10_hidetree_1024_render.png", 86)
IMG_K10_1K_ATLAS = data_uri(C2 / "k10_hidetree_1024_atlas.png", 84, max_size=512)
IMG_K10_2K = data_uri(C2 / "k10_hidetree_2048_render.png", 86)
IMG_K10_2K_ATLAS = data_uri(C2 / "k10_hidetree_2048_atlas.png", 84, max_size=512)
IMG_K10_4K = data_uri(C2 / "k10_hidetree_4096_render.png", 86)
IMG_K10_4K_ATLAS = data_uri(C2 / "k10_hidetree_4096_atlas.png", 84, max_size=512)
IMG_K150 = data_uri(C2 / "k150_hidetree_4096_render.png", 86)
IMG_K150_ATLAS = data_uri(C2 / "k150_hidetree_4096_atlas.png", 84, max_size=640)
IMG_CURV_CAB = data_uri(C2 / "cabinet_150_curvature_4096_render.png", 86)
IMG_CURV_CAB_ATLAS = data_uri(C2 / "cabinet_150_curvature_4096_atlas.png", 84, max_size=640)
IMG_CURV_HIPPO = data_uri(C2 / "hippo_150_curvature_4096_render.png", 86)
IMG_CURV_HIPPO_ATLAS = data_uri(C2 / "hippo_150_curvature_4096_atlas.png", 84, max_size=640)
IMG_SWEEP = data_uri(C2 / "hippo_sweep_150_4096_render.png", 86)
IMG_SWEEP_ATLAS = data_uri(C2 / "hippo_sweep_150_4096_atlas.png", 84, max_size=512)
IMG_STRIPE = data_uri(C2 / "hippo_stripe_150_4096_render.png", 86)
IMG_STRIPE_ATLAS = data_uri(C2 / "hippo_stripe_150_4096_atlas.png", 84, max_size=512)
IMG_REPAIR = data_uri(C2 / "hippo_conformal_repair_150_4096_render.png", 86)
IMG_REPAIR_ATLAS = data_uri(C2 / "hippo_conformal_repair_150_4096_atlas.png", 84, max_size=640)
IMG_PAINTBALL = data_uri(C2 / "cabinet_paintball3_150_4096_render.png", 86)
IMG_PAINTBALL_ATLAS = data_uri(C2 / "paintball3_atlas_1024.png", 84)
IMG_PB4 = data_uri(C2 / "cabinet_paintball3_c24_k6_render.png", 86)
IMG_PB4_ATLAS = data_uri(C2 / "paintball4_atlas_1024.png", 84)
IMG_PF_CAB = data_uri(C2 / "cabinet_portfolio_150_4096_render.png", 86)
IMG_PF_HIPPO = data_uri(C2 / "hippo_portfolio_150_4096_render.png", 86)
IMG_DUSTOFF = data_uri(C2 / "hippo_dustoff_compare.png", 84)
IMG_DUSTOFF_ATLAS = data_uri(C2 / "hippo_dustoff_atlas_1024.png", 86)

C3 = ROOT / "out/case003"
IMG_C3_SRC = data_uri(C3 / "source_render.png", 88)
IMG_C3_PB = data_uri(C3 / "c3_paintball_render.png", 86)
IMG_C3_ATLAS = data_uri(C3 / "paintball_atlas_1024.png", 84)
IMG_PB_EXPLAINER = data_uri(C3 / "paintball_explainer.png", 86)
IMG_HIPPO_FRAG = data_uri(C3 / "hippo_fragmentation.png", 86)

C4 = ROOT / "out/case004"
IMG_HYBRID = data_uri(C4 / "hybrid_explainer.png", 84)
IMG_HYBRID_RENDER = data_uri(C4 / "hybrid_c64_render.png", 86)
IMG_HYBRID_ATLAS = data_uri(C4 / "hybrid_atlas_1024.png", 86)
IMG_PARETO = data_uri(C4 / "pareto.png", 90)
IMG_PARETO_ATLASES = data_uri(C4 / "pareto_atlases.png", 86)
IMG_EYE = data_uri(C4 / "perceptual.png", 90)
IMG_EYE_CONTACT = data_uri(C4 / "eye_contact.png", 84)
IMG_EYE_ATLASES = data_uri(C4 / "eye_atlases.png", 86)
IMG_REEB = data_uri(C4 / "reeb_explainer.png", 84)
IMG_REEB_ATLAS = data_uri(C4 / "reeb_atlas_1024.png", 86)

SUMM = ROOT / "out/summary"
IMG_SUM_WINNERS = data_uri(SUMM / "winners.png", 84)
IMG_SUM_TRADEOFF = data_uri(SUMM / "tradeoff.png", 90)
IMG_SUM_ROADMAP = data_uri(SUMM / "roadmap.png", 88)

C5 = ROOT / "out/case005"
IMG_H10 = data_uri(C5 / "hippo10_hybrid_render.png", 86)
IMG_H10_ATLAS = data_uri(C5 / "hippo10_hybrid_atlas_1024.png", 86)
IMG_CAB_EYE = data_uri(C5 / "cabinet_eye_contact.png", 84)
IMG_CAB_EYE_CHART = data_uri(C5 / "cabinet_perceptual.png", 90)

C6 = ROOT / "out/case006"
IMG_XATLAS = data_uri(C6 / "xatlas_compare.png", 84)
IMG_BOUNDARY = data_uri(C6 / "boundary_metric.png", 90)
IMG_CAMCURVE = data_uri(C6 / "camera_curve.png", 90)
IMG_DEFORM = data_uri(C6 / "deform_compare.png", 84)
IMG_HUMAN = data_uri(C6 / "human_study/sheet.png", 84)

C7 = ROOT / "out/case007"
IMG_PAN_RENDERS = data_uri(C7 / "panorama_renders.png", 84)
IMG_PAN_ATLASES = data_uri(C7 / "panorama_atlases.png", 84)
IMG_PAN_QUALITY = data_uri(C7 / "panorama_quality.png", 90)

C8 = ROOT / "out/case008"
IMG_LDP_LAYERS = data_uri(C8 / "ldp_layers.png", 84)
IMG_LDP_RENDERS = data_uri(C8 / "ldp_renders.png", 84)
IMG_LDP_ATLASES = data_uri(C8 / "ldp_atlases.png", 84)
IMG_LDP_QUALITY = data_uri(C8 / "ldp_quality.png", 90)
IMG_FINAL = data_uri(ROOT / "out/final/final_portfolio.png", 84)

C9 = ROOT / "out/case009"
IMG_VCOL_COMPARE = data_uri(C9 / "vcol_compare.png", 84)
IMG_VCOL_BYTES = data_uri(C9 / "vcol_bytes.png", 90)
IMG_VCOL_BREAKDOWN = data_uri(C9 / "vcol_breakdown.png", 90)
IMG_REFCHAIN = data_uri(C9 / "reference_chain.png", 90)
IMG_COMPRESS = data_uri(C9 / "compress_pareto.png", 90)
IMG_TRANSFER = data_uri(C9 / "transfer" / "transfer_ablation.png", 90)

C10 = ROOT / "out/splat/chest"
IMG_COV_INITIAL = data_uri(C10 / "initial_views.png", 88)
IMG_COV_CURVE = data_uri(C10 / "coverage_curve.png", 92)
IMG_COV_CAM = data_uri(C10 / "camera_positions.png", 92)
IMG_COV_CUT = data_uri(C10 / "coverage_cutaway.png", 86)
IMG_COV_OVER = data_uri(C10 / "coverage_overlay.png", 86)
IMG_SMART_RENDERS = data_uri(ROOT / "out/splat/smart_vs_greedy.png", 88)
IMG_SMART_GROUPS = data_uri(ROOT / "out/splat/smart_groups.png", 92)
IMG_REGION_BEFORE = data_uri(ROOT / "out/splat/splat_region_before.png", 90)
IMG_REGION_AFTER = data_uri(ROOT / "out/splat/splat_region_after.png", 90)
IMG_REGION_PART = data_uri(ROOT / "out/splat/splat_region_part.png", 88)
IMG_REGION_35 = data_uri(ROOT / "out/splat/splat_region_35.png", 90)

MESH_B64 = base64.b64encode((ROOT / "out/site/preview_mesh.bin").read_bytes()).decode("ascii")
ATLAS_PNG = "data:image/png;base64," + base64.b64encode(
    (ROOT / "out/isochroma/atlas_512_map.png").read_bytes()).decode("ascii")
print(f"{'preview_mesh.bin':28s} {len(MESH_B64)/1024:7.0f} KB b64")
print(f"{'atlas_512_map.png':28s} {len(ATLAS_PNG)/1024:7.0f} KB b64")

TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Splat Unwrap â€” MeesaJarJar's UV Lab</title>
<meta name="description" content="Splat Unwrap: MeesaJarJar's measured UV lab. 18 validated GLBs, atlas vs vertex colour, compressed atlases, error decomposition, and the full paper.">
<style>
:root{
  --bg:#0a0b0d; --panel:#101215; --panel2:#14171b; --line:#24282e;
  --text:#e9e7e2; --muted:#96999e; --dim:#6f747a;
  --gold:#d9a05b; --gold2:#f2c98f; --cyan:#79b4c6; --red:#c8796a; --green:#8fb996;
  --mono:'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  --sans:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;
}
*{box-sizing:border-box}
html{scroll-behavior:auto}
body{margin:0;background:var(--bg);color:var(--text);font-family:var(--sans);
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
body::before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
  background:
    radial-gradient(1100px 620px at 78% -8%,rgba(217,160,91,.11),transparent 62%),
    radial-gradient(900px 520px at -5% 28%,rgba(121,180,198,.055),transparent 60%);
}
body::after{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.35;
  background-image:linear-gradient(rgba(255,255,255,.022) 1px,transparent 1px),
                   linear-gradient(90deg,rgba(255,255,255,.022) 1px,transparent 1px);
  background-size:64px 64px;mask-image:linear-gradient(to bottom,#000,transparent 70%)}
.wrap{max-width:1180px;margin:0 auto;padding:0 28px;position:relative;z-index:1}
a{color:inherit}
img{max-width:100%}
figure{margin:0}
.mono{font-family:var(--mono)}
::selection{background:rgba(217,160,91,.28)}

/* top bar */
.topbar{position:sticky;top:0;z-index:40;background:rgba(10,11,13,.78);
  backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);border-bottom:1px solid var(--line)}
.topbar .wrap{display:flex;align-items:center;justify-content:space-between;height:62px;gap:26px}
.brand{font-family:var(--mono);font-size:.82rem;letter-spacing:.24em;text-decoration:none;
  color:var(--text);white-space:nowrap}
.brand b{color:var(--gold);font-weight:500}
.brand span{color:var(--dim);margin-left:.55em;letter-spacing:.14em;font-size:.62rem}
.menu-toggle{display:none;font-family:var(--mono);font-size:.62rem;letter-spacing:.12em;
  text-transform:uppercase;color:var(--text);background:transparent;border:1px solid var(--line);
  border-radius:999px;padding:8px 14px;cursor:pointer;white-space:nowrap}
.menu-toggle:hover{border-color:var(--gold);color:var(--gold2)}
.side-nav{display:none}
.side-title{font-family:var(--mono);font-size:.55rem;letter-spacing:.22em;text-transform:uppercase;
  color:var(--dim);padding:0 10px;margin-bottom:10px}
.side-nav a{display:flex;gap:8px;align-items:baseline;padding:5px 8px 5px 10px;
  font-family:var(--mono);font-size:.58rem;letter-spacing:.08em;text-transform:uppercase;
  color:var(--muted);text-decoration:none;border-left:1px solid transparent;
  line-height:1.35;transition:color .18s,border-color .18s,background .18s}
.side-nav a .n{color:var(--dim);font-size:.52rem;min-width:15px;text-align:right}
.side-nav a:hover{color:var(--text)}
.side-nav a.active{color:var(--gold2);border-left-color:var(--gold);
  background:linear-gradient(90deg,rgba(217,160,91,.09),transparent)}
.nav-backdrop{position:fixed;inset:0;background:rgba(0,0,0,.62);z-index:65;opacity:0;
  pointer-events:none;transition:opacity .25s}
.nav-backdrop.show{opacity:1;pointer-events:auto}
.side-close{display:none;position:absolute;top:18px;right:14px;width:34px;height:34px;
  border:1px solid var(--line);border-radius:50%;background:transparent;color:var(--muted);
  font-size:1.1rem;line-height:1;cursor:pointer}
.side-close:hover{color:var(--text);border-color:var(--gold)}
section[id]{scroll-margin-top:78px}
@media (min-width:1200px){
  .wrap{padding-left:190px}
  .topbar .wrap,footer .wrap{padding-left:28px}
  .side-nav{display:block;position:fixed;top:84px;bottom:22px;
    left:calc((100vw - 1180px)/2 + 14px);width:152px;overflow-y:auto;z-index:35;
    padding:8px 4px 10px 0;border-right:1px solid var(--line);
    scrollbar-width:thin;scrollbar-color:var(--line) transparent}
  .side-nav::-webkit-scrollbar{width:4px}
  .side-nav::-webkit-scrollbar-thumb{background:var(--line);border-radius:2px}
}
@media (max-width:1199px){
  .menu-toggle{display:inline-flex;align-items:center}
  .side-nav{display:block;position:fixed;top:0;left:0;bottom:0;width:min(84vw,310px);
    background:rgba(10,11,13,.98);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);
    border-right:1px solid var(--line);z-index:70;padding:80px 16px 24px;overflow-y:auto;
    transform:translateX(-104%);transition:transform .28s ease;
    box-shadow:30px 0 80px rgba(0,0,0,.45)}
  .side-nav.open{transform:none}
  .side-nav a{font-size:.68rem;padding:8px 10px}
  .side-title{font-size:.6rem;padding:0 10px}
  .side-close{display:block}
  body.nav-open{overflow:hidden}
}

/* hero */
.hero{padding-top:80px;display:grid;grid-template-columns:1.12fr .88fr;gap:58px;align-items:center}
.eyebrow{font-family:var(--mono);font-size:.66rem;letter-spacing:.19em;text-transform:uppercase;
  color:var(--gold);display:flex;align-items:center;gap:12px}
.eyebrow::before{content:"";width:26px;height:1px;background:var(--gold);display:inline-block}
h1{font-size:clamp(3rem,6.3vw,5.7rem);line-height:.94;letter-spacing:-.052em;margin:20px 0 26px;
  font-weight:600}
h1 em{font-style:normal;color:var(--gold)}
.lede{font-size:1.06rem;color:#c8c6c1;max-width:570px;line-height:1.72;margin:0}
.lede b{color:var(--text);font-weight:500}
.hero-figure{position:relative;border-radius:18px;overflow:hidden;border:1px solid #2b2f35;
  background:#171717;box-shadow:0 32px 80px -40px rgba(0,0,0,.9)}
.hero-figure img{display:block;width:100%;aspect-ratio:1;object-fit:cover}
.hero-figure::after{content:"";position:absolute;inset:0;pointer-events:none;
  background:linear-gradient(to top,rgba(10,11,13,.82),transparent 42%)}
.hero-badge{position:absolute;left:16px;bottom:15px;z-index:2;display:flex;align-items:center;gap:9px;
  font-family:var(--mono);font-size:.61rem;letter-spacing:.1em;text-transform:uppercase;color:#e7e2d8}
.hero-badge i{width:7px;height:7px;border-radius:50%;background:var(--gold);
  box-shadow:0 0 0 4px rgba(217,160,91,.13)}
.stats{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid var(--line);
  border-bottom:1px solid var(--line);margin-top:58px}
.stat{padding:22px 22px 22px 0;border-right:1px solid var(--line)}
.stat:last-child{border-right:0}
.stat .v{font-family:var(--mono);font-size:1.42rem;color:var(--gold2);letter-spacing:-.02em}
.stat .k{font-family:var(--mono);font-size:.58rem;letter-spacing:.14em;text-transform:uppercase;
  color:var(--muted);margin-top:9px;line-height:1.5}

/* sections */
section{padding:76px 0;border-top:1px solid var(--line)}
.sec-head{display:grid;grid-template-columns:170px 1fr;gap:30px;margin-bottom:38px}
.sec-num{font-family:var(--mono);font-size:.64rem;letter-spacing:.16em;color:var(--gold);padding-top:9px}
h2{font-size:clamp(1.9rem,3.5vw,2.95rem);line-height:1.06;letter-spacing:-.038em;margin:0 0 14px;
  font-weight:600}
.sub{color:var(--muted);max-width:760px;line-height:1.72;margin:0;font-size:1rem}
.split{display:grid;grid-template-columns:1.03fr .97fr;gap:46px;align-items:start}
.split>*,.budget>*,.sec-head>*,.atlas-figure>*{min-width:0}
.hero>*,.renders>*,.atlas-figure>*{min-width:0}
.hero-figure,.render,.atlas-figure{min-width:0}
.hero-figure img,.render img,.atlas-figure img{min-width:0;max-width:100%}
html,body{overflow-x:hidden}
.table-scroll{overflow-x:auto;-webkit-overflow-scrolling:touch;max-width:100%}
p{line-height:1.72}
.body p{color:#bdbab4;font-size:.96rem;margin:0 0 16px}
.body p b{color:var(--text);font-weight:500}
.body p:last-child{margin-bottom:0}

/* data */
table.data{width:100%;border-collapse:collapse;font-size:.88rem}
table.data th,table.data td{text-align:left;padding:11px 12px;border-bottom:1px solid var(--line);
  vertical-align:top}
table.data th{font-family:var(--mono);font-size:.58rem;letter-spacing:.13em;text-transform:uppercase;
  color:var(--muted);font-weight:400}
table.data td:first-child{color:var(--muted);width:38%}
table.data td.num{font-family:var(--mono);color:var(--gold2);text-align:right;white-space:nowrap}
table.data tr:last-child td{border-bottom:0}
.callout{border:1px solid var(--line);border-left:3px solid var(--gold);background:var(--panel);
  padding:17px 20px;border-radius:0 10px 10px 0;color:#cfccc6;font-size:.9rem;line-height:1.65}
.callout strong{color:var(--text);font-weight:500}
.callout.warn{border-left-color:var(--red)}
.callout.cyan{border-left-color:var(--cyan)}

/* luma bar */
.luma-wrap{margin-top:26px}
.luma{display:flex;height:38px;border-radius:8px;overflow:hidden;border:1px solid var(--line)}
.luma i{display:block;height:100%}
.luma .a{width:75%;background:linear-gradient(90deg,#070809,#141210)}
.luma .b{width:20%;background:linear-gradient(90deg,#2a1d15,#4a3222)}
.luma .c{width:5%;background:linear-gradient(90deg,#a97b45,#efcf9d)}
.luma-legend{display:flex;justify-content:space-between;gap:12px;margin-top:9px;
  font-family:var(--mono);font-size:.58rem;letter-spacing:.08em;color:var(--dim)}
.luma-legend b{color:var(--muted);font-weight:400}

/* kills */
.kills{display:grid;grid-template-columns:1fr 1fr;gap:15px}
.kill{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:22px;
  transition:transform .3s,border-color .3s}
.kill:hover{transform:translateY(-2px);border-color:#3a3f46}
.kill .top{display:flex;justify-content:space-between;align-items:center;margin-bottom:15px}
.badge{font-family:var(--mono);font-size:.55rem;letter-spacing:.11em;text-transform:uppercase;
  padding:4px 8px;border-radius:999px;border:1px solid;white-space:nowrap}
.badge.red{color:#e6a293;border-color:#5a2f29;background:#2a1714}
.badge.gold{color:var(--gold2);border-color:#5a4429;background:#241b11}
.badge.cyan{color:#a9d3df;border-color:#2c4b54;background:#122126}
.badge.dim{color:var(--muted);border-color:var(--line);background:#17191c}
.kill h3{margin:0 0 8px;font-size:1.06rem;letter-spacing:-.01em}
.kill p{margin:0;color:var(--muted);font-size:.86rem;line-height:1.62}
.kill .killer{margin-top:15px;padding-top:12px;border-top:1px solid var(--line);
  font-family:var(--mono);font-size:.64rem;line-height:1.6;color:#b9b6b0}
.grave-note{margin-top:24px;font-family:var(--mono);font-size:.68rem;line-height:1.7;
  color:var(--dim);letter-spacing:.02em}

/* atlas demo */
.atlas-demo{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:22px;
  position:sticky;top:86px}
.demo-top{display:flex;justify-content:space-between;align-items:center;
  font-family:var(--mono);font-size:.56rem;letter-spacing:.12em;color:var(--dim);margin-bottom:4px}
.demo-label{font-family:var(--mono);font-size:.56rem;letter-spacing:.12em;text-transform:uppercase;
  color:var(--muted);margin:16px 0 8px}
.ramp{height:44px;border-radius:6px;border:1px solid #2a2a2a}
.ramp.global{background:linear-gradient(90deg,#080706,#1b110b 20%,#4a2c1b 42%,#9a6a3f 66%,#d7b07a 84%,#f1d8ab)}
.map2d{width:132px;height:132px;border-radius:8px;border:1px solid #2a2a2a;
  background:
    radial-gradient(circle at 68% 32%,#f1e3c8 0 7%,transparent 8%),
    radial-gradient(circle at 38% 62%,#6b4327 0 18%,transparent 19%),
    radial-gradient(circle at 72% 72%,#4b4640 0 20%,transparent 21%),
    linear-gradient(135deg,#0b0908,#3a2418 35%,#a06a34 62%,#d9b07a 100%);
  box-shadow:inset 0 0 30px rgba(0,0,0,.35)}
.local-ramps{display:grid;grid-template-columns:repeat(7,1fr);gap:6px}
.local-ramps i{height:15px;border-radius:3px;border:1px solid #262626;
  background:linear-gradient(90deg,#1a100a,#8f6239,#d8b582)}
.local-ramps i:nth-child(2){background:linear-gradient(90deg,#11100e,#5c5148,#c7beb2)}
.local-ramps i:nth-child(3){background:linear-gradient(90deg,#1c1209,#a06a34,#f0cf92)}
.local-ramps i:nth-child(4){background:linear-gradient(90deg,#0d0d0d,#3e3a35,#a59c8f)}
.local-ramps i:nth-child(5){background:linear-gradient(90deg,#170f0a,#7a4d2a,#d6a66d)}
.local-ramps i:nth-child(6){background:linear-gradient(90deg,#100c09,#5c3d25,#b98a58)}
.local-ramps i:nth-child(7){background:linear-gradient(90deg,#0b0b0b,#4b4640,#cbc3b6)}
.circles{display:flex;gap:12px}
.circles i{width:62px;height:62px;border-radius:50%;border:1px solid #2c2c2c;
  background:radial-gradient(circle at 36% 34%,#e2bd8b,#8a5a30 54%,#22140c)}
.circles i:nth-child(2){background:radial-gradient(circle at 40% 35%,#d8d9d5,#7d858a 55%,#1c2226)}
.circles i:nth-child(3){background:radial-gradient(circle at 38% 32%,#d9b47b,#77512e 56%,#1d1209)}
.demo-foot{margin-top:18px;padding-top:14px;border-top:1px solid var(--line);
  font-family:var(--mono);font-size:.58rem;line-height:1.65;color:var(--dim);letter-spacing:.03em}

/* steps */
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:34px}
.step{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px}
.step .n{font-family:var(--mono);font-size:.58rem;letter-spacing:.12em;color:var(--gold)}
.step h4{margin:10px 0 6px;font-size:.94rem;font-weight:500}
.step p{margin:0;color:var(--muted);font-size:.8rem;line-height:1.55}

/* code */
pre.code{background:#0b0d10;border:1px solid var(--line);border-radius:12px;padding:18px 18px;
  overflow:auto;max-width:100%;font-family:var(--mono);font-size:.75rem;line-height:1.75;color:#cfd3d8;
  position:relative;margin:16px 0 0}
pre.code .c{color:#68727c}
pre.code .k{color:var(--gold2)}
pre.code .g{color:var(--green)}
.copy{position:absolute;top:10px;right:10px;font-family:var(--mono);font-size:.54rem;
  letter-spacing:.08em;text-transform:uppercase;color:var(--muted);background:#15181c;
  border:1px solid var(--line);border-radius:6px;padding:5px 8px;cursor:pointer}
.copy:hover{color:var(--text);border-color:#3a3f46}

/* renders */
.renders{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.renders.four{grid-template-columns:repeat(4,1fr)}
.renders.two{grid-template-columns:repeat(2,1fr)}
.render{margin:0;background:var(--panel);border:1px solid var(--line);border-radius:14px;
  overflow:hidden;transition:border-color .3s}
.render:hover{border-color:#3a3f46}
.render img{display:block;width:100%;aspect-ratio:1;object-fit:cover;cursor:zoom-in;
  transition:transform .6s cubic-bezier(.2,.7,.2,1)}
.render:hover img{transform:scale(1.022)}
.render figcaption{padding:14px 15px 16px;border-top:1px solid var(--line);display:flex;
  flex-direction:column;gap:5px}
.render .tag{font-family:var(--mono);font-size:.54rem;letter-spacing:.13em;text-transform:uppercase;
  color:var(--gold)}
.render .tag.bad{color:#d99a8b}
.render strong{font-size:.9rem;font-weight:500}
.render .desc{font-size:.76rem;color:var(--muted);line-height:1.5}
.render .uvstrip{border-top:1px solid var(--line);padding:12px 14px 14px;background:#0b0d0f;
  overflow:hidden}
.render .uvtag{display:flex;justify-content:space-between;gap:10px;font-family:var(--mono);
  font-size:.52rem;letter-spacing:.12em;text-transform:uppercase;color:var(--dim);margin-bottom:8px}
.render .uvstrip img{display:block;width:100%;aspect-ratio:1;object-fit:cover;border-radius:8px;
  border:1px solid #232323;background:#000;cursor:zoom-in;transition:transform .6s cubic-bezier(.2,.7,.2,1)}
.render:hover .uvstrip img{transform:scale(1.015)}

/* metrics */
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:11px;margin:26px 0 22px}
.metric{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}
.metric .v{font-family:var(--mono);font-size:1.3rem;color:var(--gold2)}
.metric .k{font-family:var(--mono);font-size:.54rem;letter-spacing:.11em;text-transform:uppercase;
  color:var(--muted);margin-top:7px;line-height:1.5}

/* atlas figure */
.atlas-figure{display:grid;grid-template-columns:320px 1fr;gap:28px;align-items:center;
  background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px;margin-top:26px}
.atlas-figure.wide{grid-template-columns:minmax(0,1.45fr) minmax(0,1fr)}
.atlas-figure img{display:block;width:100%;border-radius:9px;border:1px solid #242424;
  background:#000;cursor:zoom-in}
.atlas-copy .tag{font-family:var(--mono);font-size:.55rem;letter-spacing:.13em;color:var(--gold);
  text-transform:uppercase}
.atlas-copy h3{margin:9px 0 10px;font-size:1.12rem;font-weight:500;letter-spacing:-.01em}
.atlas-copy p{margin:0;color:var(--muted);font-size:.86rem;line-height:1.65}
.atlas-copy .mini{display:flex;gap:18px;margin-top:16px;padding-top:14px;border-top:1px solid var(--line);
  font-family:var(--mono);font-size:.6rem;color:var(--dim)}
.atlas-copy .mini b{display:block;color:var(--gold2);font-size:.9rem;font-weight:400;margin-bottom:3px}

/* paint editor */
.paint-cta{display:inline-flex;align-items:center;gap:12px;margin-top:22px;padding:12px 16px;
  border:1px solid #5a4429;background:#241b11;border-radius:10px;text-decoration:none;
  font-family:var(--mono);font-size:.64rem;letter-spacing:.08em;text-transform:uppercase;color:var(--gold2)}
.paint-cta b{color:var(--gold);font-size:1rem;line-height:1}
.paint-cta:hover{border-color:var(--gold);background:#2c2013}
.editor{display:grid;grid-template-columns:minmax(0,1.04fr) minmax(0,.96fr);gap:15px;align-items:stretch}
.paint-panel{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:13px;min-width:0}
.toolbar{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:9px}
.tool{width:34px;height:34px;display:grid;place-items:center;background:#15181c;border:1px solid var(--line);
  border-radius:8px;color:var(--muted);cursor:pointer;padding:0}
.tool svg{width:17px;height:17px}
.tool:hover{color:var(--text);border-color:#3a3f46}
.tool.active{color:var(--gold2);border-color:#5a4429;background:#241b11}
.size{display:flex;align-items:center;gap:7px;margin-left:auto;font-family:var(--mono);font-size:.54rem;
  letter-spacing:.08em;text-transform:uppercase;color:var(--dim)}
.size input{width:82px;accent-color:var(--gold)}
.size b{color:var(--muted);font-weight:400;min-width:15px;text-align:right}
.palette{display:flex;align-items:center;gap:5px;flex-wrap:wrap;margin-bottom:10px}
.sw{width:21px;height:21px;border-radius:5px;border:1px solid #333;cursor:pointer;padding:0;transition:transform .15s}
.sw:hover{transform:translateY(-1px)}
.sw.active{outline:2px solid var(--gold2);outline-offset:1px;border-color:#000}
#color{width:27px;height:23px;padding:0;border:1px solid #333;border-radius:5px;background:#15181c;cursor:pointer}
.canvas-stack{position:relative;aspect-ratio:1;background:#000;border:1px solid #2b2f35;border-radius:10px;overflow:hidden}
.canvas-stack canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
#atlasCanvas{cursor:crosshair;touch-action:none}
#maskCanvas{pointer-events:none;opacity:0;transition:opacity .2s}
#maskCanvas.on{opacity:1}
.brush-cursor{position:absolute;border:1px solid rgba(255,255,255,.92);border-radius:50%;
  box-shadow:0 0 0 1px rgba(0,0,0,.55);pointer-events:none;display:none;transform:translate(-50%,-50%);z-index:3}
.paint-foot{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-top:9px}
.btn{font-family:var(--mono);font-size:.55rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);
  background:#15181c;border:1px solid var(--line);border-radius:7px;padding:7px 9px;cursor:pointer}
.btn:hover{color:var(--text);border-color:#3a3f46}
.btn:disabled{opacity:.35;cursor:default}
.check{display:flex;align-items:center;gap:6px;margin-left:auto;font-family:var(--mono);font-size:.54rem;
  letter-spacing:.07em;text-transform:uppercase;color:var(--dim);cursor:pointer;white-space:nowrap}
.check input{accent-color:var(--gold)}
.paint-status{font-family:var(--mono);font-size:.53rem;color:var(--dim);letter-spacing:.04em}
.view-panel{position:relative;min-height:480px;background:radial-gradient(560px 420px at 52% 36%,#2b2c2f,#17181b 72%);
  border:1px solid var(--line);border-radius:16px;overflow:hidden;min-width:0}
#glCanvas{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:grab}
#glCanvas:active{cursor:grabbing}
.view-hud{position:absolute;top:12px;left:12px;display:flex;align-items:center;gap:7px;
  font-family:var(--mono);font-size:.54rem;letter-spacing:.1em;text-transform:uppercase;color:#c9c6bf;
  background:rgba(10,11,13,.55);border:1px solid #2a2e34;border-radius:999px;padding:5px 9px;pointer-events:none}
.view-hud i{width:6px;height:6px;border-radius:50%;background:var(--green)}
.view-hint{position:absolute;bottom:12px;left:12px;font-family:var(--mono);font-size:.54rem;
  color:var(--dim);letter-spacing:.04em;pointer-events:none}
.view-fallback{position:absolute;inset:0;display:none;place-items:center;text-align:center;padding:20px;
  color:var(--muted);font-size:.8rem;line-height:1.6}
.view-fallback.on{display:grid}
.atlas-copy-row{display:grid;grid-template-columns:1fr auto;gap:26px;align-items:center;
  background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:20px;margin-top:15px}
.atlas-copy-row .mini{display:flex;gap:22px;padding-top:0;border-top:0;margin-top:0}
.atlas-copy-row .mini b{display:block;color:var(--gold2);font-size:1.05rem;font-weight:400;margin-bottom:3px}

/* selection + adjustments */
.tool-sep{width:1px;height:22px;background:var(--line);margin:0 2px;align-self:center}
.select-overlay{pointer-events:none;z-index:2}
.adjust{background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:11px;
  margin-top:10px;opacity:.65;transition:opacity .2s}
.adjust.active{opacity:1}
.adjust-head{display:flex;justify-content:space-between;gap:10px;font-family:var(--mono);
  font-size:.58rem;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.adjust-head span:last-child{color:var(--gold2);text-transform:none;letter-spacing:.02em;font-size:.58rem}
.sliders{display:grid;grid-template-columns:repeat(4,1fr);gap:9px 10px;margin-top:10px}
.sliders label{display:flex;flex-direction:column;gap:4px;font-family:var(--mono);font-size:.52rem;
  letter-spacing:.07em;text-transform:uppercase;color:var(--dim);min-width:0}
.sliders .row{display:flex;align-items:center;gap:5px;min-width:0}
.sliders input[type=range]{width:100%;min-width:0;accent-color:var(--gold)}
.sliders b{font-weight:400;color:var(--muted);font-size:.53rem;min-width:22px;text-align:right}
.adjust-actions{display:flex;align-items:center;gap:5px;margin-top:11px;flex-wrap:wrap}
.adjust-actions .hint{font-family:var(--mono);font-size:.51rem;color:var(--dim);line-height:1.5;
  margin-right:auto;max-width:190px}
.adjust-actions .btn{padding:5px 7px;font-size:.52rem}
.adjust-actions .btn:disabled{opacity:.3;cursor:default}
.paint-note{font-family:var(--mono);font-size:.55rem;line-height:1.65;color:var(--dim);margin:9px 2px 0}

/* baseline */
.baseline-table td{font-family:var(--mono);font-size:.78rem}
.baseline-table td.bad{color:#e0a294}
.baseline-table td.ok{color:var(--green)}
.status{display:inline-flex;align-items:center;gap:8px;font-family:var(--mono);font-size:.6rem;
  letter-spacing:.1em;text-transform:uppercase;color:#e6a293;border:1px solid #5a2f29;
  background:#2a1714;padding:5px 9px;border-radius:999px;margin-bottom:18px}
.status i{width:6px;height:6px;border-radius:50%;background:#e6a293}

/* method 2 */
.budget{display:grid;grid-template-columns:1.02fr .98fr;gap:44px;align-items:start}
.big-compare{display:grid;grid-template-columns:1fr auto 1fr;gap:16px;align-items:center;
  background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px 20px;
  margin-bottom:22px}
.big-compare .v{font-family:var(--mono);font-size:1.55rem;color:var(--gold2)}
.big-compare .k{font-family:var(--mono);font-size:.55rem;letter-spacing:.1em;text-transform:uppercase;
  color:var(--muted);margin-top:6px}
.big-compare .vs{font-family:var(--mono);font-size:.62rem;color:var(--dim)}
.decisions{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:26px}
.decision{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px}
.decision .badge{display:inline-block;margin-bottom:12px}
.decision h4{margin:0 0 7px;font-size:.92rem;font-weight:500}
.decision p{margin:0;color:var(--muted);font-size:.8rem;line-height:1.55}

/* files */
.files{display:grid;grid-template-columns:1fr 1fr;gap:0 34px}
.file{display:flex;justify-content:space-between;gap:18px;padding:11px 0;border-bottom:1px solid var(--line)}
.file code{font-family:var(--mono);font-size:.72rem;color:#cfd3d8;white-space:nowrap}
.file span{font-size:.76rem;color:var(--muted);text-align:right;line-height:1.5}

/* footer */
footer{border-top:1px solid var(--line);padding:34px 0 54px;color:var(--dim);
  font-family:var(--mono);font-size:.62rem;letter-spacing:.07em}
footer .wrap{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}
footer a{color:var(--muted);text-decoration:none}
footer a:hover{color:var(--gold)}

/* lightbox */
.lightbox{position:fixed;inset:0;z-index:100;display:none;place-items:center;padding:4vw;
  background:rgba(5,6,7,.93);backdrop-filter:blur(8px)}
.lightbox.on{display:grid}
.lightbox img{max-width:92vw;max-height:80vh;border-radius:10px;border:1px solid #333;
  box-shadow:0 30px 80px rgba(0,0,0,.6)}
.lightbox .cap{margin-top:14px;font-family:var(--mono);font-size:.64rem;color:var(--muted);
  text-align:center;max-width:720px;line-height:1.6}
.lb-close{position:absolute;top:18px;right:22px;width:38px;height:38px;border-radius:50%;
  border:1px solid #3a3f46;background:#15181c;color:var(--text);font-size:1rem;cursor:pointer}
.lb-close:hover{border-color:var(--gold);color:var(--gold)}

@media (max-width:980px){
  .hero{grid-template-columns:1fr;gap:36px;padding-top:58px}
  .hero-figure{max-width:520px}
  .sec-head{grid-template-columns:1fr;gap:10px}
  .sec-num{padding-top:0}
  .split,.budget{grid-template-columns:1fr;gap:30px}
  .atlas-demo{position:static}
  .kills{grid-template-columns:1fr}
  .steps{grid-template-columns:1fr 1fr}
  .renders{grid-template-columns:1fr}
 .renders.four{grid-template-columns:1fr}
 .renders.two{grid-template-columns:1fr}
  .atlas-figure{grid-template-columns:1fr}
 .atlas-figure.wide{grid-template-columns:1fr}
  .atlas-figure img{max-width:360px;margin:0 auto}
  .editor{grid-template-columns:1fr}
  .view-panel{min-height:420px}
  .atlas-copy-row{grid-template-columns:1fr;gap:18px}
  .decisions,.files{grid-template-columns:1fr}
  .metrics{grid-template-columns:1fr 1fr}
  nav{display:none}
}
@media (max-width:620px){
  .wrap{padding:0 20px}
  .stats{grid-template-columns:1fr 1fr}
  .stat:nth-child(2){border-right:0}
  .stat:nth-child(-n+2){border-bottom:1px solid var(--line)}
  .steps{grid-template-columns:1fr}
  .big-compare{grid-template-columns:1fr;text-align:left}
  .big-compare .vs{display:none}
  .luma-legend{flex-direction:column;gap:4px}
  .file{flex-direction:column;gap:3px}
  .file span{text-align:left}
  .file code{white-space:normal;word-break:break-all}
  table.data.wide{min-width:600px}
  pre.code{font-size:.68rem}
  .size{margin-left:0}
  .check{margin-left:0}
  .view-panel{min-height:360px}
  .sliders{grid-template-columns:1fr 1fr}
  .adjust-actions .hint{max-width:100%;width:100%}
  .tool-sep{display:none}
}
@media (prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  *{transition:none!important;animation:none!important}
}
</style>
</head>
<body>

<header class="topbar">
  <div class="wrap">
    <a class="brand" href="#top"><b>SPLAT UNWRAP</b><span>/ MEESAJARJAR</span></a>
    <button class="menu-toggle" id="menu-toggle" aria-controls="side-nav" aria-expanded="false">Sections</button>
  </div>
</header>

<aside class="side-nav" id="side-nav" aria-label="Sections">
  <div class="side-title">Sections</div>
  <button class="side-close" id="side-close" aria-label="Close sections">Ã—</button>
  <a href="#asset"><span class="n">01</span><span>Asset</span></a>
  <a href="#graveyard"><span class="n">02</span><span>Prior art</span></a>
  <a href="#isochroma"><span class="n">03</span><span>Method</span></a>
  <a href="#results"><span class="n">04</span><span>Results</span></a>
  <a href="#paint"><span class="n">05</span><span>Paint</span></a>
  <a href="#baseline"><span class="n">06</span><span>Baseline</span></a>
  <a href="#method2"><span class="n">07</span><span>Method 02</span></a>
  <a href="#experiments"><span class="n">08</span><span>Tests</span></a>
  <a href="#readable"><span class="n">09</span><span>Readable</span></a>
  <a href="#case002"><span class="n">10</span><span>Case 002</span></a>
  <a href="#splat10k"><span class="n">11</span><span>Budget</span></a>
  <a href="#round5"><span class="n">12</span><span>Round 5</span></a>
  <a href="#round6"><span class="n">13</span><span>Round 6</span></a>
  <a href="#round7"><span class="n">14</span><span>Round 7</span></a>
  <a href="#round8"><span class="n">15</span><span>Round 8</span></a>
  <a href="#paintball"><span class="n">16</span><span>Paintball</span></a>
  <a href="#dustoff"><span class="n">17</span><span>DustOff</span></a>
  <a href="#case003"><span class="n">18</span><span>Case 003</span></a>
  <a href="#injective"><span class="n">19</span><span>Injective</span></a>
  <a href="#pareto"><span class="n">20</span><span>Pareto</span></a>
  <a href="#eye"><span class="n">21</span><span>Eye test</span></a>
  <a href="#reeb"><span class="n">22</span><span>Reeb</span></a>
  <a href="#round11"><span class="n">23</span><span>Round 11</span></a>
  <a href="#panorama"><span class="n">24</span><span>Panorama</span></a>
  <a href="#ldp"><span class="n">25</span><span>Layers</span></a>
  <a href="#controls"><span class="n">26</span><span>Controls</span></a>
  <a href="#coverage"><span class="n">27</span><span>Coverage</span></a>
  <a href="#summary"><span class="n">28</span><span>Summary</span></a>
  <a href="#status"><span class="n">29</span><span>Status</span></a>
  <a href="#files"><span class="n">30</span><span>Files</span></a>
  <a href="#paper"><span class="n">31</span><span>Paper</span></a>
  <a href="#eli5"><span class="n">32</span><span>ELI5</span></a>
</aside>
<div class="nav-backdrop" id="nav-backdrop"></div>

<main id="top">

  <!-- HERO -->
  <div class="wrap hero">
    <div>
      <div class="eyebrow">MeesaJarJar Â· Splat Unwrap Â· Case 001</div>
      <h1>Unwrap the <em>appearance</em>,<br>not the mesh.</h1>
      <p class="lede">A 5.75-million-triangle GLB with <b>no UVs and no texture</b>. Its entire
        look is one unlit per-vertex color field. Isochroma turns that field into a
        <b>512Â² atlas of 97 KB</b>, at a mean OKLab error of 0.0051.</p>
      <p style="margin:16px 0 0;font-size:.82rem;color:var(--muted)">
        <a href="https://github.com/MeesaJarJar/SplatUnwrap" style="color:var(--gold2)">GitHub</a>
        Â· <a href="https://meesajarjar.github.io/SplatUnwrap/" style="color:var(--gold2)">Live site</a>
        Â· <a href="#paper" style="color:var(--gold2)">Paper</a>
      </p>
    </div>
    <figure class="hero-figure">
      <img src="__IMG_STRIPS__" alt="The Royal Hippogriff rendered with the Isochroma 512 atlas">
      <div class="hero-badge"><i></i> Isochroma Â· 512Â² Â· 97 KB</div>
    </figure>
  </div>

  <div class="wrap stats">
    <div class="stat"><div class="v">5.75M</div><div class="k">triangles Â· no UVs</div></div>
    <div class="stat"><div class="v">99.42%</div><div class="k">color variance on one axis</div></div>
    <div class="stat"><div class="v">97 KB</div><div class="k">single diffuse atlas</div></div>
    <div class="stat"><div class="v">0.0051</div><div class="k">mean OKLab Î”E</div></div>
  </div>

  <!-- ASSET -->
  <section id="asset">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">01 / THE ASSET</div>
        <div>
          <h2>The file is not a textured model.</h2>
          <p class="sub">The brief said â€œUV mapped diffuse textureâ€. The GLB has no
            <code class="mono">TEXCOORD_0</code>, no images, no textures. Appearance is a
            <code class="mono">COLOR_0</code> attribute on 2.87M vertices, rendered unlit.</p>
        </div>
      </div>

      <div class="split">
        <div class="body">
          <p>A traditional pipeline would unwrap 5.75M triangles and bake the vertex colors into
            one image. At 4K that is roughly <b>2.9 texels per triangle</b> â€” and the UV map itself
            (two floats per vertex) is about <b>23 MB</b>, larger than a 2K diffuse texture.</p>
          <p>The color field is extremely dark and extremely compressible:
            <b>75% of vertices have luma below 0.02</b>, while a small set of accents â€” the beak,
            talons, eyes and feather highlights â€” carries almost all of the chroma.</p>
          <p>That is not a texture problem. It is an <b>encoding problem</b>.</p>
          <div class="luma-wrap">
            <div class="luma"><i class="a"></i><i class="b"></i><i class="c"></i></div>
            <div class="luma-legend">
              <span><b>75%</b> luma &lt; 0.02</span>
              <span><b>20%</b> midtones</span>
              <span><b>5%</b> accents</span>
            </div>
          </div>
        </div>
        <div>
          <div class="table-scroll">
          <table class="data">
            <tr><th>property</th><th>value</th></tr>
            <tr><td>vertices / triangles</td><td class="num">2,872,955 / 5,753,588</td></tr>
            <tr><td>UVs</td><td class="num">none</td></tr>
            <tr><td>textures / images</td><td class="num">none</td></tr>
            <tr><td>appearance</td><td class="num">COLOR_0, float32</td></tr>
            <tr><td>material</td><td class="num">KHR_materials_unlit</td></tr>
            <tr><td>topology</td><td class="num">1 component Â· ~156 genus</td></tr>
            <tr><td>mean RGB</td><td class="num">0.040 / 0.027 / 0.018</td></tr>
            <tr><td>UV map cost (2 floats)</td><td class="num">â‰ˆ 23 MB</td></tr>
          </table>
          </div>
          <div class="callout" style="margin-top:18px">
            <strong>The inversion:</strong> the map costs more than the texture it indexes.
            That fact drives both methods on this page.
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- GRAVEYARD -->
  <section id="graveyard">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">02 / PRIOR ART</div>
        <div>
          <h2>Four ideas died before implementation.</h2>
          <p class="sub">The lab rule is novelty. Each mechanism was scanned against the literature
            before any code was written. All four were already published or shipped â€” so they were
            killed, not shipped with a new name.</p>
        </div>
      </div>

      <div class="kills">
        <article class="kill">
          <div class="top"><span class="badge red">Killed</span><span class="mono" style="font-size:.58rem;color:var(--dim)">IDEA 01</span></div>
          <h3>Fisher Atlas</h3>
          <p>Flatten the textureâ€™s structure tensor (<span class="mono">Jáµ€J</span>) instead of the
            geometric metric, so texel density follows image information.</p>
          <div class="killer">Sander, Gortler, Snyder, Hoppe Â· <em>Signal-Specialized
            Parametrization</em> Â· EGSR 2002 â€” still shipping in Microsoft UVAtlas.</div>
        </article>

        <article class="kill">
          <div class="top"><span class="badge red">Killed</span><span class="mono" style="font-size:.58rem;color:var(--dim)">IDEA 02</span></div>
          <h3>Griffith Atlas</h3>
          <p>Treat seam placement as quasi-static brittle fracture: cracks nucleate where the
            energy-release rate beats a material toughness.</p>
          <div class="killer">Weill-Duflos et al. Â· GMP 2023 â€” the Ambrosioâ€“Tortorelli functional
            <em>is</em> Griffith fracture, applied to UV cuts, with spatially varying toughness.</div>
        </article>

        <article class="kill">
          <div class="top"><span class="badge red">Killed</span><span class="mono" style="font-size:.58rem;color:var(--dim)">IDEA 03</span></div>
          <h3>Kohonen Atlas</h3>
          <p>UV = the 2D self-organizing-map coordinate of the vertex color; the atlas is the SOM
            codebook.</p>
          <div class="killer"><span class="mono">trimesh.visual.color.color_to_uv</span> (shipped) Â·
            NeuQuant 1994 Â· Chang et al. 2006 Â· palette texturing.</div>
        </article>

        <article class="kill">
          <div class="top"><span class="badge red">Killed</span><span class="mono" style="font-size:.58rem;color:var(--dim)">IDEA 04</span></div>
          <h3>Self-Portrait Atlas</h3>
          <p>Unwrap by rendering the mesh from selected viewpoints and packing the projections as
            charts.</p>
          <div class="killer">Waechter et al. Â· ECCV 2014 Â· DÃ©coret et al., Billboard Clouds,
            SIGGRAPH 2003 Â· Blender Smart UV Project.</div>
        </article>
      </div>

      <div class="grave-note">The obvious mechanisms are gone. What remains is asset-specific encoding.<br>
        Four mechanisms killed Â· one method shipped Â· one method designed.</div>
    </div>
  </section>

  <!-- ISOCHROMA -->
  <section id="isochroma">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">03 / METHOD 01</div>
        <div>
          <h2>Isochroma</h2>
          <p class="sub">The UV map is a coordinate in colour space. The body gets a 2D map;
            the accents get local curves and charts.</p>
        </div>
      </div>

      <div class="split">
        <div class="body">
          <p>In OKLab, <b>99.42% of the colour variance lies on one axis</b>. The first shipped
            version used only that 1D curve. It passed the mean Î”E and <b>failed the eye</b>: the
            gray horse body and the gold eagle head share lightness, so the curve averaged them
            into brown.</p>
          <p>The shipped version replaces the body curve with a <b>192Ã—192 2D principal-colour
            map</b>. A vertexâ€™s UV is its first two principal components in OKLab; each texel
            stores the mean colour of the vertices that land there. The map reconstructs the body
            at mean Î”E <b>0.0028</b> (p95 0.0083) instead of 0.0079.</p>
          <p>Accents â€” the gold beak, yellow talons, eyes, feather highlights â€” fall outside the
            mapâ€™s support. They become full-resolution ARAP charts with Tutte boundaries. When a
            chart has holes or handles, no disk flattening exists; that chart gets a
            <b>local 1D curve</b> instead. The atlas is one 2D body map, 21 local ramps, three
            charts.</p>
          <p>The local 1D triangles are degenerate. This is valid for <b>unlit / diffuse-only</b>
            assets only; normal, AO and lightmap baking need a different method.</p>
          <div class="callout cyan" style="margin-top:18px">
            <strong>Why 2D?</strong> The 1D curve explains 99.4% of the variance, but the remaining
            0.6% is hue: gray versus gold. The map carries that hue without a spatial unwrap. The
            local curves remain 1D because their accents are genuinely 1D ramps.
          </div>
        </div>

        <div class="atlas-demo">
          <div class="demo-top"><span>WHAT THE ATLAS CONTAINS</span><span>512 Ã— 512</span></div>
          <div class="demo-label">2D body colour map Â· 192 Ã— 192</div>
          <div class="map2d"></div>
          <div class="demo-label">Local accent curves Ã— 21</div>
          <div class="local-ramps"><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>
          <div class="demo-label">2D charts Ã— 3</div>
          <div class="circles"><i></i><i></i><i></i></div>
          <div class="demo-foot">97 KB Â· 1.18% of faces use charts<br>
            the body is a 2D colour lookup</div>
        </div>
      </div>

      <div class="steps">
        <div class="step"><div class="n">STEP 01</div><h4>OKLab</h4>
          <p>Convert the linear vertex colors to a perceptually uniform space.</p></div>
        <div class="step"><div class="n">STEP 02</div><h4>PCA-2 â†’ map</h4>
          <p>Project the body colours to two axes; bin them into a 192Â² colour map.</p></div>
        <div class="step"><div class="n">STEP 03</div><h4>Residual charts</h4>
          <p>Tutte + ARAP for genuine 2D; local 1D curves when topology refuses.</p></div>
        <div class="step"><div class="n">STEP 04</div><h4>Pack + bake</h4>
          <p>One 2D body map, 21 local ramps, three charts; bake the 2D faces on the GPU.</p></div>
      </div>

      <pre class="code"><button class="copy">copy</button><span class="c"># the whole parameterization, in three lines</span>
(u,v)  = (PC1(c_v), PC2(c_v))       <span class="c"># body: 2D principal colour coordinates</span>
texel(u,v) = mean colour             <span class="c"># 192 Ã— 192 body map</span>
residual = â€– c_v âˆ’ map(u,v) â€–       <span class="c"># &gt; Ï„ â†’ ARAP chart or local curve</span></pre>
    </div>
  </section>

  <!-- RESULTS -->
  <section id="results">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">04 / RESULTS</div>
        <div>
          <h2>The eye is the metric.</h2>
          <p class="sub">The 1D body curve passes the mean and fails the eye: the gray body reads
            brown. The 2D body map restores the hue; local curves keep the gold accents. Same
            camera, same 512Â² atlas.</p>
        </div>
      </div>

      <div class="renders">
        <figure class="render">
          <img class="zoom" src="__IMG_ORIG__" alt="Original vertex-colored hippogriff">
          <figcaption><span class="tag">Ground truth</span><strong>Original vertex color</strong>
            <span class="desc">5.75M triangles Â· 2.87M color samples Â· no UVs</span></figcaption>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_SHIP__" alt="1D body only, with the gray body reading brown">
          <figcaption><span class="tag bad">Retired</span><strong>1D body only</strong>
            <span class="desc">Passes the mean, fails the eye: the gray body reads brown and the
              gold beak loses its hue.</span></figcaption>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_STRIPS__" alt="Isochroma with the 2D body map and local curves">
          <figcaption><span class="tag">Shipped Â· 512Â²</span><strong>2D map + local curves</strong>
            <span class="desc">One 192Â² body map, 21 local ramps, three charts. 97 KB.</span></figcaption>
        </figure>
      </div>

      <div class="metrics">
        <div class="metric"><div class="v">0.0051</div><div class="k">mean Î”E OKLab</div></div>
        <div class="metric"><div class="v">0.0127</div><div class="k">Î”E p95</div></div>
        <div class="metric"><div class="v">47.1 dB</div><div class="k">PSNR Â· linear RGB</div></div>
        <div class="metric"><div class="v">97 KB</div><div class="k">atlas PNG Â· 512Â²</div></div>
      </div>

      <div class="split" style="gap:34px">
        <div class="table-scroll">
        <table class="data">
          <tr><th>metric</th><th>value</th></tr>
          <tr><td>Î”E mean</td><td class="num">0.00506</td></tr>
          <tr><td>Î”E p50 / p95 / p99</td><td class="num">0.0035 / 0.0127 / 0.0317</td></tr>
          <tr><td>PSNR (linear RGB)</td><td class="num">47.08 dB</td></tr>
          <tr><td>atlas</td><td class="num">512Â² Â· 97 KB</td></tr>
          <tr><td>chart coverage</td><td class="num">1.18% of faces</td></tr>
          <tr><td>charts</td><td class="num">1 Ã— body map Â· 3 Ã— 2D Â· 21 Ã— local 1D</td></tr>
          <tr><td>GLB</td><td class="num">126.7 MB (geometry unchanged)</td></tr>
        </table>
        </div>
        <div>
          <div class="callout"><strong>The 1D curve passed the mean and failed the eye.</strong>
            It scored Î”E 0.0095 â€” respectable â€” while turning the gray body brown and the gold beak
            dull. The 2D body map halves the error and restores the hue. This is why the lab
            requires a render, not just a number.</div>
          <div class="callout" style="margin-top:12px"><strong>Honest novelty:</strong> 2D palette
            / SOM texturing is known. The 2D principal-colour map is a pragmatic correction to the
            1D version and sits close to that prior art. The remaining claim is the <em>hybrid</em>:
            one 2D body map + local 1D accent curves + spatial ARAP charts, chosen per region.
            It is an asset-specific encoding, not a general unwrap.</div>
        </div>
      </div>

      <a class="paint-cta" href="#paint"><span>Paint this atlas yourself</span><b>â†“</b></a>
    </div>
  </section>

  <!-- PAINT -->
  <section id="paint">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">05 / PAINT</div>
        <div>
          <h2>Paint the atlas. Watch it land on the model.</h2>
          <p class="sub">The 512Â² canvas is the real texture, not a mock-up. Paint the 2D body
            colour map, the local ramps and the accent charts; the 3D hippogriff on the right
            updates live. Select with the marquee, lasso or wand, then grade hue, saturation,
            lightness or levels. Toggle UV coverage to tint the texels the mesh actually uses â€”
            the black is unused space. The 3D view is a 220k-triangle preview of the
            5.75M-triangle asset; the texture it samples is the real 512Â² atlas.</p>
        </div>
      </div>

      <div class="editor">
        <div class="paint-panel">
          <div class="toolbar" role="toolbar" aria-label="Paint tools">
            <button class="tool active" data-tool="brush" title="Brush" aria-label="Brush">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20l4-1 9-9-3-3-9 9-1 4z"/><path d="M14 6l3 3"/></svg>
            </button>
            <button class="tool" data-tool="pencil" title="Pencil (1 px)" aria-label="Pencil">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20l1-5L16 4l4 4L9 19l-5 1z"/><path d="M14 6l4 4"/></svg>
            </button>
            <button class="tool" data-tool="eraser" title="Restore original pixels" aria-label="Eraser">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M7 17l7-7 5 5-7 7H7z"/><path d="M4 20h16"/></svg>
            </button>
            <button class="tool" data-tool="fill" title="Fill" aria-label="Fill">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11l7-7 9 9-7 7-9-9z"/><path d="M20 15c0 2-1 3-2 3s-2-1-2-3 2-4 2-4 2 2 2 4z"/></svg>
            </button>
            <button class="tool" data-tool="picker" title="Pick color" aria-label="Color picker">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20l3-1 9-9-2-2-9 9-1 3z"/><path d="M15 5l4 4"/></svg>
            </button>
            <span class="tool-sep"></span>
            <button class="tool" data-tool="rect" title="Rectangular selection (Shift add Â· Alt subtract)" aria-label="Rectangular selection">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="1" stroke-dasharray="3 2"/></svg>
            </button>
            <button class="tool" data-tool="lasso" title="Lasso selection" aria-label="Lasso selection">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 15c-2-5 2-10 7-10s8 4 6 8-7 5-10 3-2-5 2-6 6 1 5 3"/></svg>
            </button>
            <button class="tool" data-tool="wand" title="Magic wand (select similar colour)" aria-label="Magic wand">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20l9-9"/><path d="M14 4l1 3 3 1-3 1-1 3-1-3-3-1 3-1z"/></svg>
            </button>
            <button class="tool" data-tool="bodymap" title="Select the 2D body map (192Â²)" aria-label="Select body map">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="1"/><path d="M4 10h16M4 15h16M10 4v16M15 4v16"/></svg>
            </button>
            <span class="size"><span id="sizeLabel">SIZE</span> <input id="size" type="range" min="1" max="40" value="8" aria-label="Brush size"><b id="sizeVal">8</b></span>
          </div>

          <div class="palette" aria-label="Color palette">
            <button class="sw" data-color="#080808" style="background:#080808" title="Black"></button>
            <button class="sw" data-color="#1b110b" style="background:#1b110b" title="Dark brown"></button>
            <button class="sw" data-color="#3a2418" style="background:#3a2418" title="Umber"></button>
            <button class="sw" data-color="#6b4327" style="background:#6b4327" title="Brown"></button>
            <button class="sw" data-color="#a06a34" style="background:#a06a34" title="Ochre"></button>
            <button class="sw" data-color="#c79a63" style="background:#c79a63" title="Tan"></button>
            <button class="sw" data-color="#e8d3a8" style="background:#e8d3a8" title="Cream"></button>
            <button class="sw active" data-color="#d9a05b" style="background:#d9a05b" title="Gold"></button>
            <button class="sw" data-color="#f1e3c8" style="background:#f1e3c8" title="Highlight"></button>
            <button class="sw" data-color="#4b4640" style="background:#4b4640" title="Stone"></button>
            <button class="sw" data-color="#8a8f92" style="background:#8a8f92" title="Grey"></button>
            <button class="sw" data-color="#c9cbc7" style="background:#c9cbc7" title="Light grey"></button>
            <button class="sw" data-color="#7a2e22" style="background:#7a2e22" title="Rust"></button>
            <button class="sw" data-color="#b04a32" style="background:#b04a32" title="Red ochre"></button>
            <button class="sw" data-color="#79b4c6" style="background:#79b4c6" title="Cyan"></button>
            <button class="sw" data-color="#ffffff" style="background:#ffffff" title="White"></button>
            <input id="color" type="color" value="#d9a05b" title="Custom color" aria-label="Custom color">
          </div>

          <div class="canvas-stack">
            <canvas id="atlasCanvas" width="512" height="512" aria-label="Paintable atlas texture"></canvas>
            <canvas id="maskCanvas" width="512" height="512" aria-hidden="true"></canvas>
            <canvas id="selectCanvas" width="512" height="512" class="select-overlay" aria-hidden="true"></canvas>
            <div id="brushCursor" class="brush-cursor"></div>
          </div>

          <div class="paint-foot">
            <button class="btn" id="undo" disabled>Undo</button>
            <button class="btn" id="redo" disabled>Redo</button>
            <button class="btn" id="reset">Reset</button>
            <button class="btn" id="download">Download PNG</button>
            <label class="check"><input id="uvcoverage" type="checkbox"> UV coverage</label>
            <span class="paint-status" id="paintStatus">512 Ã— 512</span>
          </div>

          <div class="adjust" id="adjustPanel">
            <div class="adjust-head"><span>Adjust selection</span><span id="selInfo">no selection</span></div>
            <div class="sliders">
              <label>Hue<span class="row"><input id="adjHue" type="range" min="-180" max="180" value="0"><b id="adjHueV">0Â°</b></span></label>
              <label>Saturation<span class="row"><input id="adjSat" type="range" min="-100" max="100" value="0"><b id="adjSatV">0</b></span></label>
              <label>Lightness<span class="row"><input id="adjLight" type="range" min="-50" max="50" value="0"><b id="adjLightV">0</b></span></label>
              <label>Contrast<span class="row"><input id="adjCon" type="range" min="-50" max="50" value="0"><b id="adjConV">0</b></span></label>
              <label>Black<span class="row"><input id="adjBlack" type="range" min="0" max="40" value="0"><b id="adjBlackV">0</b></span></label>
              <label>White<span class="row"><input id="adjWhite" type="range" min="60" max="100" value="100"><b id="adjWhiteV">100</b></span></label>
              <label>Gamma<span class="row"><input id="adjGamma" type="range" min="50" max="200" value="100"><b id="adjGammaV">1.0</b></span></label>
            </div>
            <div class="adjust-actions">
              <span class="hint" id="adjHint">Pick a selection tool, then drag on the atlas.</span>
              <button class="btn" id="adjBody">Body map</button>
              <button class="btn" id="adjAll">All</button>
              <button class="btn" id="adjNone">None</button>
              <button class="btn" id="adjCancel" disabled>Cancel</button>
              <button class="btn" id="adjApply" disabled>Apply</button>
            </div>
          </div>
          <p class="paint-note">The body map is colour-indexed: selecting a patch of it recolours every
            vertex in that colour range. The circular charts are spatial: selecting one recolours
            that body part. Shift adds to a selection; Alt subtracts.</p>
        </div>

        <div class="view-panel">
          <canvas id="glCanvas"></canvas>
          <div class="view-hud"><i></i> Live texture</div>
          <div class="view-hint">drag to orbit Â· wheel to zoom</div>
          <div class="view-fallback" id="glFallback">WebGL is not available in this browser.</div>
        </div>
      </div>

      <div class="atlas-copy-row">
        <div class="atlas-copy">
          <span class="tag">The atlas Â· actual pixels</span>
          <h3>A map of colours, plus curves.</h3>
          <p>Top-left: a 192Ã—192 2D principal-colour map of the body â€” UV is colour, not
            position. Around it: 21 local accent ramps and three circular 2D charts (Tutte
            boundary). The black is unused space â€” the encoding does not need it.</p>
        </div>
        <div class="mini">
          <div><b>97 KB</b>PNG</div>
          <div><b>512Â²</b>texels</div>
          <div><b>0.08%</b>of asset bytes</div>
        </div>
      </div>
    </div>
  </section>

  <!-- BASELINE -->
  <section id="baseline">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">06 / BASELINE</div>
        <div>
          <h2>The controls are broken.</h2>
          <p class="sub">A fair traditional control would be a modern unwrapper at matched texel
            budgets. Blenderâ€™s automatic packers fail catastrophically on this mesh, so the
            rateâ€“distortion claim is deliberately marked as unproven.</p>
        </div>
      </div>

      <div class="status"><i></i> Blocked Â· awaiting xatlas</div>

      <div class="table-scroll">
      <table class="data baseline-table wide">
        <tr><th>control</th><th>charts / islands</th><th>UV area used</th><th>Î”E @512Â²</th><th>Î”E @4K</th></tr>
        <tr><td>Blender Smart UV Project</td><td>41,869</td><td class="bad">0.67%</td><td class="bad">0.124</td><td class="bad">0.060</td></tr>
        <tr><td>Angle-based unwrap + 60Â° auto-seams</td><td>many</td><td class="bad">tiny</td><td class="bad">0.135</td><td class="bad">0.150</td></tr>
        <tr><td style="color:var(--gold2)">Isochroma 512Â²</td><td>1 map + 24 charts</td><td class="ok">56.0%</td><td class="ok">0.0051</td><td class="ok">â€”</td></tr>
      </table>
      </div>

      <div class="callout warn" style="margin-top:22px">
        <strong>41,869 islands and 0.67% atlas utilization is a packing failure, not an unwrap.</strong>
        Increasing texture resolution barely helps because the islands never get enough texels.
        These numbers are shown for transparency, not as a win. A credible control needs xatlas
        (or PartUV) â€” a state change that is waiting for approval.
      </div>
    </div>
  </section>

  <!-- METHOD 02 -->
  <section id="method2">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">07 / METHOD 02</div>
        <div>
          <h2>Budget Atlas</h2>
          <p class="sub">The texture is 0.08% of the asset. The geometry is the problem. Method 02
            asks what mesh + UV + texture fits a perceptual byte budget â€” and produces a
            conventional, non-overlapping atlas.</p>
        </div>
      </div>

      <div class="budget">
        <div>
          <div class="big-compare">
            <div><div class="v">126.7 MB</div><div class="k">geometry Â· 5.75M tris</div></div>
            <div class="vs">vs</div>
            <div><div class="v">97 KB</div><div class="k">diffuse atlas</div></div>
          </div>
          <div class="body">
            <p>The delivered asset is <b>99.95% geometry</b>. A 5.75M-triangle mesh for a smooth
              hippogriff is over-tessellated by roughly two orders of magnitude. Any honest
              optimization of the asset has to be allowed to remove triangles.</p>
            <p>The method searches face count <span class="mono">F</span>, atlas size
              <span class="mono">W</span>, and UV layout jointly. The output is a traditional
              spatial unwrap â€” the opposite end of the representation spectrum from Isochroma.</p>
          </div>
          <div class="decisions">
            <div class="decision">
              <span class="badge gold">Decision 01</span>
              <h4>Install xatlas?</h4>
              <p>Small pip dependency; gives a credible modern baseline for both methods.</p>
            </div>
            <div class="decision">
              <span class="badge red">Decision 02</span>
              <h4>Change topology?</h4>
              <p>Budget Atlas simplifies the mesh. Without this, Method 02 needs a different,
                geometry-preserving angle.</p>
            </div>
          </div>
        </div>

        <div>
          <pre class="code"><button class="copy">copy</button><span class="c"># objective</span>
minimize   B_geom(F) + B_uv(F) + B_tex(W)
subject to Î”E(render, original) â‰¤ Ï„
over       F  <span class="c"># face count</span>
           W  <span class="c"># atlas resolution</span>
           UV <span class="c"># layout / seams / packing</span>

<span class="c"># search</span>
5.75M â†’ 1M â†’ 250k â†’ 100k â†’ 50k â†’ 25k faces
512  â†’ 1K â†’ 2K â†’ 4K atlas
measure Î”E + bytes, keep the Pareto frontier</pre>
          <div class="callout" style="margin-top:14px">
            <strong>Why it is new:</strong> appearance-preserving simplification and UV
            optimization exist separately. A joint geometry / UV / texture rateâ€“distortion search
            for a diffuse atlas does not, as far as the scan found.
          </div>
          <div class="callout cyan" style="margin-top:12px">
            <strong>Prediction:</strong> at Î”E â‰ˆ 0.01, a 50k-triangle mesh with a 1K atlas lands
            around 2â€“5 MB â€” a 25â€“60Ã— asset reduction with no visible difference at normal viewing
            distance.
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- LAB TESTS -->
  <section id="experiments">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">08 / LAB TESTS</div>
        <div>
          <h2>One seam, hidden seams,<br>and exact isometry.</h2>
          <p class="sub">Three unwrap experiments on the same 300k retopo. Two fail loudly. One
            beats every previous atlas on Î”E and PSNR â€” and pays for it in islands.</p>
        </div>
      </div>

      <p class="lede" style="max-width:72ch;margin:0 0 26px">The hypothesis: slit the animal down
        the spine, open it like a hide, and let it relax flat. Topologically that is sound â€” a
        sphere cut along one arc <em>is</em> a disk. Geometrically it is not: the 4Ï€ of Gaussian
        curvature has to go somewhere. Each test moves it to a different place.</p>

      <div class="renders">
        <figure class="render">
          <img class="zoom" src="__IMG_HIDE__" alt="HideTree single-seam unwrap with speckled, folded texture">
          <figcaption><span class="tag bad">Killed</span><strong>HideTree Â· 1 island</strong>
            <span class="desc">Spine + four legs + two wing roots. The split is a valid disk â€” one
              boundary loop, 1,658 vertices â€” but ABF then folds 58,923 faces. Î”E 0.107.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 1 island</span></div>
            <img class="zoom" src="__IMG_HIDE_ATLAS__" data-cap="HideTree UV atlas Â· one island, 58,923 flipped faces"
                 alt="HideTree UV atlas: a single large island with folded overlap" tabindex="0">
          </div>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_SEAM__" alt="SeamHider appearance-aware seams with a smeared wing">
          <figcaption><span class="tag bad">Killed</span><strong>SeamHider Â· 8 islands</strong>
            <span class="desc">Chart growth penalised by colour gradient, so seams follow colour
              edges. The charts go lopsided and texel density collapses. Î”E 0.081.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 8 islands</span></div>
            <img class="zoom" src="__IMG_SEAM_ATLAS__" data-cap="SeamHider UV atlas Â· 8 islands, cuts bent onto colour edges"
                 alt="SeamHider UV atlas: eight uneven chart rectangles" tabindex="0">
          </div>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_RIGID__" alt="RigidNet clean, detailed rigidly unfolded atlas">
          <figcaption><span class="tag">Winner</span><strong>RigidNet Â· 9,715 islands</strong>
            <span class="desc">Near-planar patches unfolded edge by edge. Every UV edge keeps its
              3D length. Zero flips, Î”E 0.0063, PSNR 40.1 dB.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 9,715 islands</span></div>
            <img class="zoom" src="__IMG_RIGID_ATLAS__" data-cap="RigidNet UV atlas Â· 9,715 rigidly unfolded patches"
                 alt="RigidNet UV atlas: thousands of small chart rectangles" tabindex="0">
          </div>
        </figure>
      </div>

      <div class="metrics">
        <div class="metric"><div class="v">0.0063</div><div class="k">mean Î”E OKLab</div></div>
        <div class="metric"><div class="v">40.1 dB</div><div class="k">PSNR Â· linear RGB</div></div>
        <div class="metric"><div class="v">100%</div><div class="k">faces at the median area density</div></div>
        <div class="metric"><div class="v">0</div><div class="k">flipped UV faces</div></div>
      </div>

      <div class="table-scroll">
      <table class="data baseline-table wide">
        <tr><th>method</th><th>islands</th><th>Î”E</th><th>PSNR</th><th>flipped faces</th>
          <th>Â±5% area</th><th>UV overlap</th><th>atlas</th><th>GLB</th></tr>
        <tr><td style="color:var(--gold2)">RigidNet Â· winner</td><td class="num">9,715</td>
          <td class="num ok">0.0063</td><td class="num ok">40.1 dB</td><td class="num ok">0</td>
          <td class="num ok">100%</td><td class="num">1.1%</td><td class="num">7.1 MB</td>
          <td class="num">17.3 MB</td></tr>
        <tr><td>PartKit K=8 Â· shipped</td><td class="num">8</td><td class="num">0.0385</td>
          <td class="num">27.4 dB</td><td class="num">3,512</td><td class="num">0.9%</td>
          <td class="num ok">0.8%</td><td class="num">2.6 MB</td><td class="num">9.3 MB</td></tr>
        <tr><td>SeamHider</td><td class="num">8</td><td class="num bad">0.0815</td>
          <td class="num bad">25.0 dB</td><td class="num bad">5,423</td><td class="num bad">1.0%</td>
          <td class="num bad">5.5%</td><td class="num">2.4 MB</td><td class="num">9.1 MB</td></tr>
        <tr><td>HideTree Â· one seam</td><td class="num">1</td><td class="num bad">0.1070</td>
          <td class="num bad">24.2 dB</td><td class="num bad">58,923</td><td class="num bad">0.2%</td>
          <td class="num bad">5.7%</td><td class="num">3.4 MB</td><td class="num">10.1 MB</td></tr>
      </table>
      </div>

      <div class="atlas-figure">
        <img class="zoom" src="__IMG_RIGID_ATLAS_CROP__" alt="1:1 crop of the RigidNet atlas showing thousands of small chart rectangles">
        <div class="atlas-copy">
          <div class="tag">The price Â· 1:1 crop</div>
          <h3>9,715 charts Â· 7.1 MB of atlas.</h3>
          <p>Rigid unfolding is exact because every patch is small enough to be flat. That is also
            why the island count explodes: the average patch is 31 faces. At 4K each chart still
            gets enough texels, but the atlas is 2.7Ã— the shipped PartKit atlas and the GLB is
            1.9Ã— larger.</p>
          <div class="mini">
            <div><b>31</b>faces / patch Â· avg</div>
            <div><b>7.1 MB</b>4096Â² PNG</div>
            <div><b>17.3 MB</b>GLB</div>
          </div>
        </div>
      </div>

      <div class="callout warn" style="margin-top:22px">
        <strong>The one-seam idea is half right.</strong> A branched seam really does turn the
        hippogriff into a single disk â€” measured, not assumed. But with one boundary the flattening
        has nowhere to put the curvature, so ABF folds a fifth of the mesh. Exact isometry is the
        only method here that beats the shipped PartKit on both Î”E and the eye; it does so by
        refusing to compromise on length and paying 9,715 seams instead.
      </div>

      <p class="grave-note">Î”E and PSNR are sampled from the baked atlas at face centroids.
        â€œÂ±5% areaâ€ is the fraction of faces whose UV/3D area ratio is within Â±5% of the mesh median;
        a rigid unfold is exactly 100%. â€œUV overlapâ€ is measured by additive rasterisation at 2048Â²,
        not inferred from flipped faces. Code: <span class="mono">novel/core.py</span>.</p>
    </div>
  </section>

  <!-- READABLE -->
  <section id="readable">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">09 / READABLE ATLAS</div>
        <div>
          <h2>A UV map a human can read.</h2>
          <p class="sub">Sixteen named charts â€” head, neck, torso, wings, legs, tail â€” laid out in
            rows. The layout is the method: you can point at an island and say what it is.</p>
        </div>
      </div>

      <div class="atlas-figure wide">
        <img class="zoom" src="__IMG_READABLE_ATLAS__" alt="Labelled UV atlas with sixteen named body-part charts">
        <div class="atlas-copy">
          <div class="tag">Winner Â· 16 charts</div>
          <h3>Anatomy is the packing algorithm.</h3>
          <p>Seeds are placed at the nose, along the spine, under each foot and at each wingtip,
            then grown geodesically so every chart is one body part. Each part is unwrapped with
            ABF; any chart whose UVs self-overlap is split and re-unwrapped until the atlas is
            clean. Labels are drawn on a preview copy â€” the shipped atlas is the same layout
            without text.</p>
          <div class="mini">
            <div><b>16</b>named charts</div>
            <div><b>0.0268</b>mean Î”E</div>
            <div><b>0.01%</b>UV overlap</div>
          </div>
        </div>
      </div>

      <div class="renders" style="margin-top:26px">
        <figure class="render">
          <img class="zoom" src="__IMG_READABLE__" alt="Readable-atlas render: clean hippogriff with detailed feathers">
          <figcaption><span class="tag">Shipped layout</span><strong>Readable Â· 16 charts</strong>
            <span class="desc">Character-sheet atlas: torso left and right, chest, rump, head,
              neck, tail, both wings and four legs. Î”E 0.0268, PSNR 29.2 dB.</span></figcaption>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_PATTERN_ATLAS__" alt="Pattern atlas: tidy rectangular charts with folded contents">
          <figcaption><span class="tag bad">Killed</span><strong>Pattern Â· 12 charts</strong>
            <span class="desc">Cylindrical unroll gives the tidiest rectangles of the batch, but
              non-tube parts fold: 31% UV overlap and 76,676 flipped faces.</span></figcaption>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_PAPER_ATLAS__" alt="Paper-doll atlas: left and right halves projected from the side">
          <figcaption><span class="tag bad">Killed</span><strong>Paper-doll Â· 17 charts</strong>
            <span class="desc">Cut at the sagittal plane and projected from the side. Compact
              rectangles, but silhouettes fold: 42% overlap and 90,914 flipped faces.</span></figcaption>
        </figure>
      </div>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>method</th><th>charts</th><th>Î”E</th><th>PSNR</th><th>flipped faces</th>
          <th>UV overlap</th><th>atlas</th><th>readable?</th></tr>
        <tr><td style="color:var(--gold2)">Readable Â· ABF + repair</td><td class="num">16</td>
          <td class="num ok">0.0268</td><td class="num ok">29.2 dB</td><td class="num">4,253</td>
          <td class="num ok">0.01%</td><td class="num">2.2 MB</td><td class="num ok">named rows</td></tr>
        <tr><td>PartKit K=8 Â· shipped</td><td class="num">8</td><td class="num">0.0385</td>
          <td class="num">27.4 dB</td><td class="num">3,512</td><td class="num">0.77%</td>
          <td class="num">2.6 MB</td><td class="num bad">unnamed</td></tr>
        <tr><td>RigidNet Â· quality ceiling</td><td class="num">9,715</td><td class="num ok">0.0063</td>
          <td class="num ok">40.1 dB</td><td class="num ok">0</td><td class="num">1.1%</td>
          <td class="num">7.1 MB</td><td class="num bad">unreadable</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:22px">
        <strong>Readable wins on everything except raw image error.</strong> Sixteen named charts
        beat the shipped PartKit on Î”E (0.0268 vs 0.0385), PSNR (29.2 vs 27.4 dB) and UV overlap
        (0.01% vs 0.77%) â€” with twice the charts. RigidNet still wins on measured quality, but it
        is a 9,715-piece puzzle; this is the atlas you can hand to an artist.
      </div>

      <p class="grave-note">Also tested and killed: a â€œrugâ€ packer that places each chart at its
        body position (reads as a diagonal scatter, not an animal) and a per-part cylindrical
        unroll (compact rectangles, folded contents). Shipped file:
        <span class="mono">out/novel/readable.glb</span> Â· code:
        <span class="mono">novel/anatomy.py</span>.</p>
    </div>
  </section>

  <!-- CASE 002 -->
  <section id="case002">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">10 / CASE 002</div>
        <div>
          <h2>Same seven methods.<br>An antique cabinet.</h2>
          <p class="sub">A 5.9M-triangle ComfyUI output with vertex colour and no UVs. Hard
            surfaces invert the ranking: the one-seam peel that failed on the hippogriff wins
            here.</p>
        </div>
      </div>

      <div class="atlas-figure wide">
        <img class="zoom" src="__C2_SRC__" alt="Source render of the antique cabinet">
        <div class="atlas-copy">
          <div class="tag">Input</div>
          <h3>5.9M triangles, no UVs.</h3>
          <p>Voxel remesh at <span class="mono">0.0028</span> â†’ 300k-triangle retopo â†’ vertex
            colour transferred from the source. No per-asset tuning: the same seven unwrappers
            and the same 4096Â² bake.</p>
          <div class="mini">
            <div><b>5.9M</b>source tris</div>
            <div><b>300k</b>retopo</div>
            <div><b>7</b>methods</div>
          </div>
        </div>
      </div>

      <div class="renders four" style="margin-top:26px">
__C2_CARDS__
      </div>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>method</th><th>charts</th><th>Î”E</th><th>PSNR</th><th>flipped faces</th>
          <th>UV overlap</th><th>atlas</th><th>GLB</th></tr>
__C2_TABLE__
      </table>
      </div>

      <div class="callout" style="margin-top:22px">
        <strong>HideTree wins on a hard surface.</strong> A cabinet is close to developable, so a
        single branched seam opens it almost flat: 1 island, Î”E 0.0059, PSNR 39.3 dB and 0.0009%
        UV overlap. The same method on the hippogriff folded 20% of the mesh. The geometry, not
        the algorithm, decides.
      </div>

      <p class="grave-note">All runs share the retopo, the 4096Â² bake and the atlas repair from
        Case 001. Î”E/PSNR sampled at face centroids; UV overlap by additive rasterisation at
        2048Â². Files: <span class="mono">out/case002/</span> Â· code:
        <span class="mono">novel/case002.py</span>.</p>

      <h3 style="margin:40px 0 6px;font-size:1.35rem;font-weight:500">Order test: cut first,
        retopo each part.</h3>
      <p class="sub" style="max-width:70ch;margin-bottom:20px">The same 150k-triangle budget,
        two orders: decimate the whole object then split it, or split it and decimate each part
        independently. The split order is the one that needs a weld pass.</p>

      <div class="renders">
        <figure class="render">
          <img class="zoom" src="__IMG_ORDER_WHOLE__" alt="Whole-object 150k retopo render">
          <figcaption><span class="tag">Reference</span><strong>Whole â†’ split Â· 150k</strong>
            <span class="desc">One watertight retopo, then eight PartKit charts. Boundary 0,
              Î”E 0.0067, 6.6 MB.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 8 charts</span></div>
            <img class="zoom" src="__IMG_ORDER_WHOLE_ATLAS__" data-cap="Whole-object retopo, eight charts"
                 alt="Whole-object retopo UV atlas" tabindex="0">
          </div>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_ORDER_PARTS__" alt="Per-part 150k retopo render">
          <figcaption><span class="tag gold">Prototype</span><strong>Split â†’ retopo each Â· 150k</strong>
            <span class="desc">Eight parts decimated separately. Î”E 0.0063 â€” slightly better â€”
              but 25.6 units of open boundary and 7.2 MB.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 8 charts</span></div>
            <img class="zoom" src="__IMG_ORDER_PARTS_ATLAS__" data-cap="Per-part retopo, eight charts"
                 alt="Per-part retopo UV atlas" tabindex="0">
          </div>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_ORDER_BOX__" alt="Box-unwrapped per-part cabinet with speckled mouldings">
          <figcaption><span class="tag dim">Box unwrap</span><strong>Split â†’ retopo â†’ box Â· 150k</strong>
            <span class="desc">Dominant-axis projection per part, six sides. Zero flips, but
              depth overlaps speckle the carved mouldings. Î”E 0.0169.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 48 charts</span></div>
            <img class="zoom" src="__IMG_ORDER_BOX_ATLAS__" data-cap="Box unwrap, 48 side charts"
                 alt="Box unwrap UV atlas" tabindex="0">
          </div>
        </figure>
      </div>

      <div class="table-scroll" style="margin-top:20px">
      <table class="data baseline-table wide">
        <tr><th>order</th><th>charts</th><th>Î”E</th><th>PSNR</th><th>flipped faces</th>
          <th>UV overlap</th><th>open boundary</th><th>atlas</th><th>GLB</th></tr>
        <tr><td>whole â†’ split</td><td class="num">8</td><td class="num">0.0067</td>
          <td class="num">39.2 dB</td><td class="num">429</td><td class="num">0.06%</td>
          <td class="num ok">0</td><td class="num">3.2 MB</td><td class="num">6.6 MB</td></tr>
        <tr><td>split â†’ retopo each Â· ABF</td><td class="num">8</td><td class="num ok">0.0063</td>
          <td class="num">39.1 dB</td><td class="num">430</td><td class="num ok">0.04%</td>
          <td class="num bad">25.6</td><td class="num">3.7 MB</td><td class="num">7.2 MB</td></tr>
        <tr><td>split â†’ retopo each Â· box</td><td class="num">48</td><td class="num bad">0.0169</td>
          <td class="num bad">28.2 dB</td><td class="num ok">0</td><td class="num bad">4.30%</td>
          <td class="num bad">25.6</td><td class="num">3.6 MB</td><td class="num">7.5 MB</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:18px">
        <strong>It works, with a topology bill â€” and box unwrap loses to ABF here.</strong>
        Cutting first and retopoing each part is about 6% better on Î”E at the same triangle
        budget, and the seams still meet within 0.00013 at p95 â€” no visible cracks. But the merged
        mesh is no longer watertight (25.6 units of open boundary), and the files are ~10% larger.
        Box unwrap is the robust fallback: zero flips and 48 tidy side charts, but projecting
        different depths onto the same side overlaps the carved mouldings (4.3% UV overlap) and
        more than doubles Î”E. Voxel-remeshing each part is not an option either: it closes the cut
        rim, removes the seam, and ABF shatters into 73,356 islands.
      </div>
    </div>
  </section>

  <!-- SPLAT TO 10K -->
  <section id="splat10k">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">11 / POLY BUDGET</div>
        <div>
          <h2>From 10k to 150k.</h2>
          <p class="sub">The target moved up. At 150k with a 4K atlas, six of seven unwrappers
            work. The extra triangles buy shape, not colour.</p>
        </div>
      </div>

      <div class="table-scroll">
      <table class="data baseline-table wide">
        <tr><th>stage</th><th>tool</th><th>what it gives you</th><th>note</th></tr>
        <tr><td>mesh from splats</td><td>MILo</td><td>differentiable mesh, ~10Ã— fewer vertices</td>
          <td>SIGGRAPH Asia 2025 Â· code</td></tr>
        <tr><td></td><td>Gaussian Wrapping</td><td>watertight, textured, thin structures</td>
          <td>ECCV 2026 Â· code + meshes</td></tr>
        <tr><td></td><td>MeshSplatting</td><td>connected opaque mesh, vertex RGB</td>
          <td>CVPR 2026 Â· +0.69 dB over MILo</td></tr>
        <tr><td></td><td>SuGaR</td><td>UV-textured OBJ</td><td>older Â· nvdiffrast bake</td></tr>
        <tr><td></td><td>splat2mesh</td><td>xatlas UV + multi-view bake â†’ USD</td>
          <td>Apache-2.0</td></tr>
        <tr><td>AI retopo</td><td>QuadGPT Â· QuadLink Â· PolyFlow</td>
          <td>quad / quad-dominant topology from cloud or mesh</td>
          <td>none takes splats directly</td></tr>
        <tr><td>host</td><td>Blender 5.3</td><td>imports PLY / SPZ splats</td>
          <td>remesh + bake, no splat export</td></tr>
      </table>
      </div>

      <p class="lede" style="max-width:74ch;margin:26px 0 4px">The gap: none of these lands at 10k
        with a UV atlas. MILo and MeshSplatting output dense vertex-colour meshes; Gaussian
        Wrapping outputs a watertight mesh that still has to be decimated, cut and baked. That
        last stage is what we can measure â€” and it is where the budget is won or lost.</p>

      <h3 style="margin:34px 0 6px;font-size:1.35rem;font-weight:500">The floor: 10k</h3>
      <p class="sub" style="max-width:70ch;margin-bottom:20px">Same 9,998-triangle retopo, three
        atlas sizes. HideTree (one seam) because it won Case 002.</p>

      <div class="renders">
        <figure class="render">
          <img class="zoom" src="__IMG_K10_1K__" alt="10k cabinet with a 1K atlas">
          <figcaption><span class="tag dim">1K</span><strong>10k Â· 1024Â²</strong>
            <span class="desc">Î”E 0.0092 Â· PSNR 36.6 dB Â· 0.5 MB GLB. Soft, but shippable for a
              background prop.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>1024Â² Â· 1 chart</span></div>
            <img class="zoom" src="__IMG_K10_1K_ATLAS__" data-cap="10k HideTree Â· 1024Â² atlas"
                 alt="1K atlas" tabindex="0">
          </div>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_K10_2K__" alt="10k cabinet with a 2K atlas">
          <figcaption><span class="tag gold">Knee</span><strong>10k Â· 2048Â²</strong>
            <span class="desc">Î”E 0.0058 Â· PSNR 38.5 dB Â· 1.1 MB GLB. The best quality per
              byte.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>2048Â² Â· 1 chart</span></div>
            <img class="zoom" src="__IMG_K10_2K_ATLAS__" data-cap="10k HideTree Â· 2048Â² atlas"
                 alt="2K atlas" tabindex="0">
          </div>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_K10_4K__" alt="10k cabinet with a 4K atlas">
          <figcaption><span class="tag dim">4K</span><strong>10k Â· 4096Â²</strong>
            <span class="desc">Î”E 0.0038 Â· PSNR 40.0 dB Â· 2.7 MB GLB. Diminishing returns on a
              10k mesh.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 1 chart</span></div>
            <img class="zoom" src="__IMG_K10_4K_ATLAS__" data-cap="10k HideTree Â· 4096Â² atlas"
                 alt="4K atlas" tabindex="0">
          </div>
        </figure>
      </div>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>unwrap</th><th>atlas</th><th>Î”E</th><th>PSNR</th><th>flipped faces</th>
          <th>atlas KB</th><th>GLB</th></tr>
        <tr><td>HideTree</td><td class="num">4096Â²</td><td class="num ok">0.0038</td>
          <td class="num">40.0 dB</td><td class="num">152</td><td class="num">2,422</td>
          <td class="num">2.7 MB</td></tr>
        <tr><td>Panels</td><td class="num">2048Â²</td><td class="num ok">0.0053</td>
          <td class="num ok">41.3 dB</td><td class="num">100</td><td class="num">1,002</td>
          <td class="num">1.3 MB</td></tr>
        <tr><td>HideTree</td><td class="num">2048Â²</td><td class="num ok">0.0058</td>
          <td class="num">38.5 dB</td><td class="num">152</td><td class="num">860</td>
          <td class="num ok">1.1 MB</td></tr>
        <tr><td>PartKit K=8</td><td class="num">2048Â²</td><td class="num">0.0062</td>
          <td class="num ok">43.0 dB</td><td class="num">146</td><td class="num">970</td>
          <td class="num">1.2 MB</td></tr>
        <tr><td>HideTree</td><td class="num">1024Â²</td><td class="num">0.0092</td>
          <td class="num">36.6 dB</td><td class="num">152</td><td class="num">304</td>
          <td class="num ok">0.5 MB</td></tr>
        <tr><td>Conformal</td><td class="num">2048Â²</td><td class="num bad">0.0098</td>
          <td class="num">38.0 dB</td><td class="num">95</td><td class="num">1,008</td>
          <td class="num">1.3 MB</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>2K is the knee at 10k.</strong> At 10k triangles, 2048Â² gives Î”E 0.0058 and a
        1.1 MB GLB. 4096Â² buys 0.002 Î”E for +1.6 MB; 1024Â² halves the file but visibly softens
        the carved trim. 10k is viable â€” the mesh, not the splat extractor, sets the floor.
      </div>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">The target: 150k</h3>
      <p class="sub" style="max-width:70ch;margin-bottom:20px">At 150k the atlas has to move to
        4K, otherwise texel density drops below the 10k/2K result. The carved mouldings come
        back; the colour error barely moves.</p>

      <div class="renders two">
        <figure class="render">
          <img class="zoom" src="__IMG_K10_2K__" alt="10k cabinet at 2K">
          <figcaption><span class="tag dim">10k Â· 2K</span><strong>1.1 MB Â· Î”E 0.0058</strong>
            <span class="desc">Soft silhouette and smoothed carving, but the colour and the
              overall read survive. 1 chart.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>2048Â² Â· 1 chart</span></div>
            <img class="zoom" src="__IMG_K10_2K_ATLAS__" data-cap="10k HideTree Â· 2048Â² atlas"
                 alt="10k 2K atlas" tabindex="0">
          </div>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_K150__" alt="150k cabinet at 4K">
          <figcaption><span class="tag gold">150k Â· 4K</span><strong>6.9 MB Â· Î”E 0.0056</strong>
            <span class="desc">Carved trim and door frame return. Almost the same colour error
              as 10k/2K, 6Ã— the file. 1 chart.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 1 chart</span></div>
            <img class="zoom" src="__IMG_K150_ATLAS__" data-cap="150k HideTree Â· 4096Â² atlas"
                 alt="150k 4K atlas" tabindex="0">
          </div>
        </figure>
      </div>

      <div class="table-scroll" style="margin-top:22px">
      <table class="data baseline-table wide">
        <tr><th>unwrap</th><th>charts</th><th>Î”E</th><th>PSNR</th><th>flipped faces</th>
          <th>UV overlap</th><th>atlas</th><th>GLB</th></tr>
        <tr><td>RigidNet</td><td class="num">4,650</td><td class="num ok">0.0054</td>
          <td class="num">37.6 dB</td><td class="num ok">0</td><td class="num">0.71%</td>
          <td class="num">6.5 MB</td><td class="num bad">11.7 MB</td></tr>
        <tr><td style="color:var(--gold2)">HideTree</td><td class="num">1</td>
          <td class="num ok">0.0057</td><td class="num">40.4 dB</td><td class="num">442</td>
          <td class="num ok">0.001%</td><td class="num">3.5 MB</td><td class="num ok">6.9 MB</td></tr>
        <tr><td>PartKit K=8</td><td class="num">8</td><td class="num">0.0068</td>
          <td class="num">39.2 dB</td><td class="num">427</td><td class="num">0.06%</td>
          <td class="num">3.2 MB</td><td class="num">6.6 MB</td></tr>
        <tr><td>SeamHider</td><td class="num">8</td><td class="num">0.0073</td>
          <td class="num ok">41.7 dB</td><td class="num">488</td><td class="num">0.02%</td>
          <td class="num">3.9 MB</td><td class="num">7.3 MB</td></tr>
        <tr><td>Conformal</td><td class="num">8</td><td class="num">0.0093</td>
          <td class="num">36.0 dB</td><td class="num">393</td><td class="num">0.07%</td>
          <td class="num">3.4 MB</td><td class="num">6.8 MB</td></tr>
        <tr><td>Panels</td><td class="num">8</td><td class="num">0.0097</td>
          <td class="num">39.0 dB</td><td class="num">305</td><td class="num">0.02%</td>
          <td class="num">2.9 MB</td><td class="num">6.4 MB</td></tr>
        <tr><td>FiveView</td><td class="num">6</td><td class="num bad">0.0368</td>
          <td class="num bad">25.0 dB</td><td class="num bad">45,886</td><td class="num bad">13.3%</td>
          <td class="num">3.5 MB</td><td class="num">6.9 MB</td></tr>
      </table>
      </div>

      <div class="callout cyan" style="margin-top:20px">
        <strong>150k works for six of seven.</strong> RigidNet wins Î”E at 0.0054 but costs
        11.7 MB and 4,650 charts; HideTree is within 0.0002 for 6.9 MB and one island. FiveView
        still fails. Colour barely moves versus 10k/2K â€” 0.0058 at 1.1 MB â€” so the 150k budget is
        for silhouette and carved detail, not texture fidelity.
      </div>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">Round 3: curvature splitter</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">Instead of semantic parts, grow
        charts with a cost of |Gaussian curvature|, so seams land on ridges and the charts stay
        near-developable. Same 150k / 4K budget.</p>

      <div class="renders two">
        <figure class="render">
          <img class="zoom" src="__IMG_CURV_CAB__" alt="Cabinet curvature-split unwrap">
          <figcaption><span class="tag gold">Winner Â· cabinet</span><strong>Curvature Â· 12 charts</strong>
            <span class="desc">Î”E 0.0053 Â· PSNR 40.4 dB Â· 181 flips Â· 0.06% overlap. The cleanest
              cabinet at 150k, and the fewest flips of any ABF method.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 12 charts</span></div>
            <img class="zoom" src="__IMG_CURV_CAB_ATLAS__" data-cap="Cabinet curvature split Â· 12 charts"
                 alt="Cabinet curvature atlas" tabindex="0">
          </div>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_CURV_HIPPO__" alt="Hippogriff curvature split with speckled back">
          <figcaption><span class="tag bad">Fails the eye</span><strong>Curvature Â· hippogriff</strong>
            <span class="desc">Î”E 0.0298 â€” best of the 150k organic runs â€” but 6.96% UV overlap
              speckles the back and wing. The metric and the render disagree.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 12 charts</span></div>
            <img class="zoom" src="__IMG_CURV_HIPPO_ATLAS__" data-cap="Hippogriff curvature split Â· 12 charts"
                 alt="Hippogriff curvature atlas" tabindex="0">
          </div>
        </figure>
      </div>

      <div class="table-scroll" style="margin-top:22px">
      <table class="data baseline-table wide">
        <tr><th>asset</th><th>unwrap</th><th>charts</th><th>Î”E</th><th>PSNR</th>
          <th>flips</th><th>UV overlap</th><th>GLB</th></tr>
        <tr><td>cabinet</td><td style="color:var(--gold2)">Curvature</td><td class="num">12</td>
          <td class="num ok">0.0053</td><td class="num">40.4 dB</td><td class="num ok">181</td>
          <td class="num ok">0.06%</td><td class="num">7.3 MB</td></tr>
        <tr><td>cabinet</td><td>HideTree</td><td class="num">1</td><td class="num">0.0057</td>
          <td class="num">40.4 dB</td><td class="num">442</td><td class="num ok">0.001%</td>
          <td class="num ok">6.9 MB</td></tr>
        <tr><td>cabinet</td><td>PartKit</td><td class="num">8</td><td class="num">0.0068</td>
          <td class="num">39.2 dB</td><td class="num">427</td><td class="num">0.06%</td>
          <td class="num">6.6 MB</td></tr>
        <tr><td>hippogriff</td><td style="color:var(--gold2)">Curvature</td><td class="num">12</td>
          <td class="num">0.0298</td><td class="num">26.9 dB</td><td class="num">779</td>
          <td class="num bad">6.96%</td><td class="num">5.9 MB</td></tr>
        <tr><td>hippogriff</td><td>PartKit</td><td class="num">8</td><td class="num">0.0328</td>
          <td class="num">27.7 dB</td><td class="num">1,884</td><td class="num ok">0.78%</td>
          <td class="num">6.3 MB</td></tr>
        <tr><td>hippogriff</td><td>HideTree</td><td class="num">1</td><td class="num bad">0.1036</td>
          <td class="num bad">24.3 dB</td><td class="num bad">33,849</td><td class="num bad">4.64%</td>
          <td class="num">6.5 MB</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:18px">
        <strong>Curvature is the hard-surface winner, not the universal one.</strong> On the
        cabinet it beats every previous method: Î”E 0.0053, 12 charts, 181 flips, 0.06% overlap.
        On the hippogriff it wins the table (0.0298) but 6.96% overlap turns the back into
        speckles. Same method, opposite verdicts: curvature for boxes, Readable/PartKit for
        organics.
      </div>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">Round 4: sweep / rings</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">The ring diagram, implemented
        literally: a curve skeleton, a frame per branch, and (arc length, angle) as UV. Ten
        branches â€” head, neck, torso, tail, four legs, two wings.</p>

      <div class="renders two">
        <figure class="render">
          <img class="zoom" src="__IMG_SWEEP__" alt="Hippogriff ring-sweep unwrap with a smeared wing">
          <figcaption><span class="tag bad">Fails</span><strong>Sweep Â· 10 branches</strong>
            <span class="desc">Î”E 0.0542 Â· PSNR 26.3 dB Â· 55,901 flips Â· 17.3% UV overlap.
              The wing sits above the torso at the same angle, so (s, Î¸) is not injective.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 10 branches</span></div>
            <img class="zoom" src="__IMG_SWEEP_ATLAS__" data-cap="Sweep unwrap Â· 10 branches"
                 alt="Sweep UV atlas" tabindex="0">
          </div>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_STRIPE__" alt="Stripe unwrap with heavy speckle">
          <figcaption><span class="tag bad">Fails</span><strong>Stripe Â· geodesic u + harmonic v</strong>
            <span class="desc">Surface-conforming loops from geodesic distance, angular coordinate
              from a Laplace solve on the cut disk. Î”E 0.103 Â· 73,903 flips Â· 71.4% overlap.</span></figcaption>
          <div class="uvstrip">
            <div class="uvtag"><span>UV atlas</span><span>4096Â² Â· 1 chart</span></div>
            <img class="zoom" src="__IMG_STRIPE_ATLAS__" data-cap="Stripe unwrap Â· cut disk"
                 alt="Stripe UV atlas" tabindex="0">
          </div>
        </figure>
      </div>

      <div class="callout warn" style="margin-top:18px">
        <strong>Surface loops are not a UV map.</strong> Geodesic <span class="mono">u</span>
        produces the loops, but the angular coordinate is the problem: axial <span class="mono">v</span>
        gives 54.8% overlap, a medial-axis <span class="mono">v</span> gives 17.3%, and a harmonic
        <span class="mono">v</span> on the cut disk gives 71.4% â€” 73,903 flips. A stripe field is
        a direction field, not a parameterization. Turning it into UV means cutting at every
        singularity (QuadWild / Instant Meshes territory), which is a different toolchain.
      </div>

      <pre class="code" style="margin-top:22px"><span class="c"># the pipeline that lands at either budget</span>
splats  â†’  MILo / Gaussian Wrapping / MeshSplatting
        â†’  decimate to 150k (4K atlas) or 10k (2K atlas)
        â†’  unwrap                     <span class="c"># HideTree for boxy, Readable for organic</span>
        â†’  bake 4096Â² / 2048Â²         <span class="c"># from the dense mesh or the splats</span>
        â†’  GLB                        <span class="c"># 6.9 MB @150k Â· 1.1 MB @10k</span></pre>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">The 10k hippogriff</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">The hybrid at 10k / 2K: 88 charts,
        1.3 MB. Better colour than the 10k conformal, with visible seams because the perimeter is a
        larger fraction of a coarse mesh.</p>

      <div class="renders two">
        <figure class="render">
          <img class="zoom" src="__IMG_H10__" alt="10k hippogriff hybrid render">
          <figcaption><span class="tag gold">10k</span><strong>Hybrid 64 @ 2K</strong>
            <span class="desc">Î”E 0.01353 Â· 33.48 dB Â· 88 charts Â· 152 islands Â· 1.3 MB. The
              10k conformal is 0.01559 / 31.64 dB / 0.9 MB.</span></figcaption>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_H10_ATLAS__" alt="10k hippogriff hybrid UV atlas">
          <figcaption><span class="tag">UV map</span><strong>2048Â² atlas</strong>
            <span class="desc">88 charts, 25.7% UV coverage, 0.19% overlap. At 10k the chart
              perimeter is 11.8% of the edge length; that is the budget's cost, not a method
              failure.</span></figcaption>
        </figure>
      </div>

      <p class="grave-note">Files: <span class="mono">out/case005/hippo10_hybrid_c64_2048.glb</span>;
        code: <span class="mono">novel/hybrid.py</span>, <span class="mono">novel/make_10k_conformal.py</span>.</p>

      <p class="grave-note">Caveat: no splat file was available in this workspace, so the
        splat-to-mesh stage is surveyed, not executed. The 10k half is measured on the dense
        cabinet mesh as a stand-in for what MILo or Gaussian Wrapping would hand over. Files:
        <span class="mono">out/case002/k10_hidetree_{1024,2048,4096}.glb</span> Â· code:
        <span class="mono">novel/budget10k.py</span>.</p>
    </div>
  </section>

  <!-- ROUND 5 -->
  <section id="round5">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">12 / ROUND 5</div>
        <div>
          <h2>Four ideas. One winner.</h2>
          <p class="sub">Universal overlap repair, source-resolution bake, perceptual texel
            allocation, and cone cuts. Measured at 150k / 4K, one variable at a time.</p>
        </div>
      </div>

      <div class="renders two">
        <figure class="render">
          <img class="zoom" src="__IMG_REPAIR__" alt="Repaired conformal hippogriff, clean wing and back">
          <figcaption><span class="tag gold">Winner</span><strong>Conformal + RepairAny Â· 150k</strong>
            <span class="desc">Î”E 0.0170 Â· PSNR 31.0 dB Â· 14 charts Â· 5.8 MB. Raw conformal was
              0.0482; repair pays most where the raw charts overlap.</span></figcaption>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_REPAIR_ATLAS__" alt="Repaired conformal hippogriff UV atlas">
          <figcaption><span class="tag">Atlas</span><strong>14 charts Â· 4096Â²</strong>
            <span class="desc">Two charts split, then split again; every remaining chart is below
              0.4% self-overlap.</span></figcaption>
        </figure>
      </div>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>idea</th><th>test</th><th>before</th><th>after</th><th>verdict</th></tr>
        <tr><td>RepairAny</td><td>hippo conformal 150k/4K</td>
          <td class="num">Î”E 0.0482</td><td class="num ok">Î”E 0.0170</td><td class="ok">win</td></tr>
        <tr><td>RepairAny</td><td>hippo curvature 150k/4K</td>
          <td class="num">Î”E 0.0298 Â· 6.96% overlap</td>
          <td class="num ok">Î”E 0.0181 Â· 0.0064%</td><td class="ok">win</td></tr>
        <tr><td>RepairAny</td><td>hippo partkit 150k/4K</td>
          <td class="num">Î”E 0.0328</td><td class="num ok">Î”E 0.0187</td><td class="ok">win</td></tr>
        <tr><td>RepairAny</td><td>cabinet partkit 150k/4K</td>
          <td class="num">Î”E 0.00676</td><td class="num">Î”E 0.00666</td><td class="bad">neutral</td></tr>
        <tr><td>RepairAny</td><td>cabinet conformal 150k/4K</td>
          <td class="num">Î”E 0.00925</td><td class="num">Î”E 0.00945</td><td class="bad">neutral</td></tr>
        <tr><td>SplatBake</td><td>cabinet 10k/2K</td><td class="num">Î”E 0.0058</td>
          <td class="num bad">Î”E 0.0288</td><td class="bad">fail</td></tr>
        <tr><td>PerceptualAlloc</td><td>cabinet 150k/4K</td><td class="num">Î”E 0.00532</td>
          <td class="num">Î”E 0.00538</td><td class="bad">wash</td></tr>
        <tr><td>PerceptualAlloc</td><td>hippo 150k/4K</td><td class="num">Î”E 0.02976</td>
          <td class="num">Î”E 0.02910</td><td class="bad">wash</td></tr>
        <tr><td>ConeCut</td><td>cabinet 150k/4K</td><td class="num">Î”E 0.00532</td>
          <td class="num bad">Î”E 0.0523 Â· 4.25% overlap</td><td class="bad">fail</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>RepairAny is a default for organic, neutral for hard-surface.</strong> On the
        hippogriff every ABF method improved: conformal 0.0482 â†’ <strong>0.0170</strong>,
        curvature 0.0298 â†’ 0.0181, PartKit 0.0328 â†’ 0.0187. On the cabinet it is a wash
        (PartKit 0.00676 â†’ 0.00666, conformal 0.00925 â†’ 0.00945), so curvature raw remains the
        cabinet best at 0.0053. The honest default is guarded: run raw, run repair, keep the
        lower Î”E.
      </div>

      <div class="callout warn" style="margin-top:14px">
        <strong>The other three failed for specific reasons.</strong> SplatBake queries the
        nearest source vertex per texel, which crosses thin panels and picks the wrong side
        (0.0288 vs the proxy bake's 0.0058) â€” a normal-aware closest-surface query is needed, and
        the 300k proxy is already better for smooth colour. PerceptualAlloc weights texels by
        colour variance, but Î”E is area-weighted, so moving texels onto detailed charts does not
        pay (0.00538 vs 0.00532). ConeCut cuts a geodesic MST through curvature peaks and ABFs
        the disk; without the flat-cone metric it simply folds (0.0523, 4.25% overlap).
      </div>

      <p class="grave-note">Files: <span class="mono">out/case002/hippo_conformal_repair_150_4096.glb</span>,
        <span class="mono">hippo_curv_repair_150_4096.glb</span>,
        <span class="mono">cabinet_partkit_repair4_150_4096.glb</span>,
        <span class="mono">cabinet_splatbake_10_2048.glb</span>,
        <span class="mono">cabinet_alloc_150_4096.glb</span>,
        <span class="mono">cabinet_conecut_150_4096.glb</span>. Code:
        <span class="mono">novel/repair.py</span>, <span class="mono">repair_matrix.py</span>,
        <span class="mono">splatbake.py</span>, <span class="mono">alloc.py</span>,
        <span class="mono">conecut.py</span>.</p>
    </div>
  </section>

  <!-- ROUND 6 -->
  <section id="round6">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">13 / ROUND 6</div>
        <div>
          <h2>Two ideas.<br>Two iterations each.</h2>
          <p class="sub">The first versions failed. The second versions are competitive â€” one
            beats uniform allocation, one lands the highest PSNR on the cabinet.</p>
        </div>
      </div>

      <div class="renders two">
        <figure class="render">
          <img class="zoom" src="__IMG_PAINTBALL__" alt="Paintball v3 cabinet render, clean carved trim">
          <figcaption><span class="tag gold">Paintball v3</span><strong>Visibility seeds + repair Â· 150k</strong>
            <span class="desc">Î”E 0.00676 Â· PSNR 41.7 dB Â· 25 charts Â· 0.008% overlap Â· 7.1 MB.
              Best PSNR on the cabinet; curvature still wins on Î”E (0.0053).</span></figcaption>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_PAINTBALL_ATLAS__" alt="Paintball v3 atlas with 25 charts">
          <figcaption><span class="tag">Atlas</span><strong>25 charts Â· 4096Â²</strong>
            <span class="desc">Camera-seeded regions, then ABF with overlap splitting. The
              fragmentation of v1 is gone.</span></figcaption>
        </figure>
      </div>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>idea</th><th>iteration</th><th>test</th><th>result</th><th>verdict</th></tr>
        <tr><td>Auction</td><td>v1 Â· per-chart bids</td><td>cabinet 150k/2K</td>
          <td class="num">Î”E 0.00929 vs uniform 0.00832</td><td class="bad">fail</td></tr>
        <tr><td>Auction</td><td>v2 Â· global descent</td><td>cabinet 150k/2K</td>
          <td class="num ok">Î”E 0.00771 vs uniform 0.00832</td><td class="ok">win</td></tr>
        <tr><td>Paintball</td><td>v1 Â· per-face argmax</td><td>cabinet 150k/4K</td>
          <td class="num">Î”E 0.1077 Â· 1,920 charts Â· 30% coverage</td><td class="bad">fail</td></tr>
        <tr><td>Paintball</td><td>v2 Â· region growing</td><td>cabinet 150k/4K</td>
          <td class="num">Î”E 0.0248 Â· 24 charts Â· 4.0% overlap</td><td class="bad">improved</td></tr>
        <tr><td>Paintball</td><td>v3 Â· grow + repair</td><td>cabinet 150k/4K</td>
          <td class="num ok">Î”E 0.00676 Â· PSNR 41.7 Â· 25 charts Â· 0.008%</td><td class="ok">win</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>Auction v2: stop bidding locally, measure the whole atlas.</strong> Coordinate
        descent over chart weights, re-packing and re-baking every candidate, beat uniform by
        <strong>7.3%</strong> at 2K (0.00832 â†’ 0.00771). Coarse steps found the split, a fine
        pass shaved the rest. It is slower â€” ~50 bakes â€” but it optimizes the actual objective.
      </div>

      <div class="callout" style="margin-top:14px">
        <strong>Paintball v3: grow the regions, then repair them.</strong> v1's per-face argmax
        fragmented into 1,920 slivers; v2 grew 24 visibility-weighted regions but still overlapped
        4%. v3 keeps the camera-seeded regions and runs the ABF overlap repair: <strong>0.1077 â†’
        0.00676</strong>, PSNR <strong>41.7 dB</strong>, 0.008% overlap. It is the best PSNR on the
        cabinet, though curvature's 0.0053 still wins on Î”E.
      </div>

      <p class="grave-note">Files: <span class="mono">out/case002/cabinet_paintball3_150_4096.glb</span>,
        <span class="mono">cabinet_paintball_150_4096.glb</span> (v1),
        <span class="mono">cabinet_auction2_150_2048.glb</span>. Code:
        <span class="mono">novel/paintball.py</span>, <span class="mono">paintball2.py</span>,
        <span class="mono">auction.py</span>, <span class="mono">auction2.py</span>.</p>
    </div>
  </section>

  <!-- ROUND 7 -->
  <section id="round7">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">14 / ROUND 7</div>
        <div>
          <h2>Rapid iteration:<br>the paintball gets sharper.</h2>
          <p class="sub">Camera sweep, a curvature term in the growth cost, and both methods
            moved to the hippogriff. The hard-surface PSNR record moves again.</p>
        </div>
      </div>

      <div class="renders two">
        <figure class="render">
          <img class="zoom" src="__IMG_PB4__" alt="Paintball v4 cabinet render">
          <figcaption><span class="tag gold">Best PSNR</span><strong>Paintball v4 Â· 24 cameras</strong>
            <span class="desc">Visibility growth + curvature penalty + ABF repair. Î”E 0.00653 Â·
              PSNR 42.3 dB Â· 25 charts Â· 0.007% overlap Â· 7.1 MB.</span></figcaption>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_PB4_ATLAS__" alt="Paintball v4 atlas">
          <figcaption><span class="tag">Atlas</span><strong>25 charts Â· 4096Â²</strong>
            <span class="desc">The curvature term pushes boundaries off the carved ridges; the
              24-camera shell gives each chart a head-on view.</span></figcaption>
        </figure>
      </div>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>experiment</th><th>result</th><th>verdict</th></tr>
        <tr><td>Paintball v4 Â· 24 cams + curvature</td>
          <td class="num ok">Î”E 0.00653 Â· PSNR 42.3 dB Â· 25 charts</td><td class="ok">new best PSNR</td></tr>
        <tr><td>Paintball Â· 12 cams</td><td class="num">Î”E 0.01417 Â· PSNR 34.6 dB Â· 12 charts</td>
          <td class="bad">under-fit</td></tr>
        <tr><td>Paintball Â· hippogriff 24 cams</td>
          <td class="num">Î”E 0.02573 Â· PSNR 30.8 dB Â· 26 charts</td>
          <td class="bad">behind conformal+repair 0.0170</td></tr>
        <tr><td>Auction v2 Â· hippogriff 2K</td>
          <td class="num ok">Î”E 0.01977 vs uniform 0.02045</td><td class="ok">+3.3%</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>24 cameras is the knee; 12 under-fits.</strong> The 12-camera shell collapses to
        wide, oblique charts (Î”E 0.0142). At 24, a curvature penalty in the growth cost keeps
        seams off the carved ridges and lifts PSNR from 41.7 to <strong>42.3 dB</strong> â€” the
        highest on the cabinet, though curvature still wins Î”E at 0.0053.
      </div>

      <div class="callout" style="margin-top:14px">
        <strong>On the hippogriff, paintball is good but not the winner.</strong> 26 camera-seeded
        charts give Î”E 0.0257 / 30.8 dB, behind conformal + RepairAny at 0.0170. The camera hybrid
        favours surfaces where a head-on view exists for most faces; the organic torso still needs
        the ABF/repair route. Auction transfers too: +3.3% at 2K, and still a low-texel-budget
        tool only.
      </div>

      <p class="grave-note">Files: <span class="mono">out/case002/cabinet_paintball3_c24_k6_150_4096.glb</span>,
        <span class="mono">hippo_paintball3_c24_k6_150_4096.glb</span>,
        <span class="mono">hippo_auction2_150_2048.glb</span>. Code:
        <span class="mono">novel/paintball2.py</span>, <span class="mono">auction2.py</span>.</p>
    </div>
  </section>

  <!-- ROUND 8 -->
  <section id="round8">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">15 / ROUND 8</div>
        <div>
          <h2>The portfolio:<br>best chart, not best method.</h2>
          <p class="sub">Run paintball and the best geometric unwrap, measure every chart, keep
            the winner per region, backfill the rest. One atlas, one mesh.</p>
        </div>
      </div>

      <div class="renders two">
        <figure class="render">
          <img class="zoom" src="__IMG_PF_CAB__" alt="Cabinet portfolio render">
          <figcaption><span class="tag gold">Cabinet Â· 0.00421</span><strong>10 paintball + 12 curvature</strong>
            <span class="desc">Î”E 0.00421 Â· PSNR 44.18 dB Â· 22 charts Â· 7.1 MB. Beats both
              parents (paintball 0.00653, curvature 0.00532) and the render is clean.</span></figcaption>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_PF_HIPPO__" alt="Hippogriff portfolio render with speckles">
          <figcaption><span class="tag bad">Hippogriff Â· metrics win</span><strong>14 paintball + 14 conformal</strong>
            <span class="desc">Î”E 0.01308 Â· PSNR 33.1 dB Â· best numbers, but the wing root and
              leg show speckles. Conformal+repair stays the clean organic.</span></figcaption>
        </figure>
      </div>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>asset</th><th>paintball</th><th>backfill</th><th>portfolio</th><th>verdict</th></tr>
        <tr><td>cabinet</td><td class="num">0.00653 Â· 42.3 dB</td>
          <td class="num">curvature 0.00532 Â· 40.4 dB</td>
          <td class="num ok">0.00421 Â· 44.18 dB</td><td class="ok">best, clean</td></tr>
        <tr><td>hippogriff</td><td class="num">0.0571 Â· this run</td>
          <td class="num">conformal+repair 0.0170 Â· 31.0 dB</td>
          <td class="num">0.01308 Â· 33.1 dB</td><td class="bad">best numbers, speckles</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>Cabinet: the portfolio is the new overall winner.</strong> 10 paintball charts
        survived the per-chart comparison, 12 curvature charts filled the rest. Î”E 0.00421 and
        44.18 dB beat every single method, and the render is clean. This is the best asset the lab
        has produced at 150k.
      </div>

      <div class="callout warn" style="margin-top:14px">
        <strong>Hippogriff: metrics and eye disagree again.</strong> 14 paintball + 14 conformal
        charts give 0.01308 / 33.1 dB, better than either parent, but subsetting the conformal
        charts leaves fragmented UV islands (8,991) and visible speckles at the wing root and
        leg. Conformal + RepairAny (0.0170) is still the clean organic deliverable.
      </div>

      <div class="callout warn" style="margin-top:14px">
        <strong>The clean-up iterations failed, for a precise reason.</strong> Re-unwrapping the
        backfill subsets changed nothing (0.01310, still 8,991 islands) â€” the subsets are
        disconnected components, not stale UVs, and ABF unwraps each component separately. A
        common-partition retry (same chart, choose projection vs ABF) was worse: projection
        scores 0.0382 vs ABF 0.0170 on the hippogriff, and 0.0672 vs 0.0053 on the cabinet, so
        only one chart switches. Splitting and mixing are both dead ends; the next fix is
        boundary fusion at the partition level.
      </div>

      <p class="grave-note">Files: <span class="mono">out/case002/cabinet_portfolio_150_4096.glb</span>,
        <span class="mono">hippo_portfolio_150_4096.glb</span>. Code:
        <span class="mono">novel/portfolio.py</span>. The next iteration should re-unwrap the
        backfilled subsets instead of reusing the parent chart's UVs.</p>
    </div>
  </section>

  <!-- PAINTBALL EXPLAINER -->
  <section id="paintball">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">16 / HOW IT WORKS</div>
        <div>
          <h2>The paintball, step by step.</h2>
          <p class="sub">Built from the actual 00009 run, not an illustration: cameras, visibility,
            one region, and the atlas it becomes.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_PB_EXPLAINER__" alt="Paintball atlas explainer: fire, assign, grow, bake"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Fire â†’ Assign â†’ Grow â†’ Bake.</strong>
          24 cameras on a shell paint the surface; each face belongs to the camera that sees it
          best; regions grow with a curvature penalty; each region is a zero-stretch camera image.
        </figcaption>
      </figure>

      <div class="metrics" style="margin-top:22px">
        <div class="metric"><div class="v">24</div><div class="k">cameras on a Fibonacci shell</div></div>
        <div class="metric"><div class="v">27</div><div class="k">charts after repair</div></div>
        <div class="metric"><div class="v">45.91 dB</div><div class="k">PSNR Â· cabinet 00009</div></div>
        <div class="metric"><div class="v">0.005%</div><div class="k">UV overlap</div></div>
      </div>

      <div class="decisions">
        <div class="decision">
          <span class="badge gold">01 Â· Fire</span>
          <h4>Cameras, not charts</h4>
          <p>Ray-cast from 24 fixed viewpoints. The first surface hit records the camera, the pixel
            and the depth. That is the â€œpaintballâ€: a ray that sticks where it lands.</p>
        </div>
        <div class="decision">
          <span class="badge gold">02 Â· Assign</span>
          <h4>Visibility decides ownership</h4>
          <p>An ID-buffer pass tells which camera actually sees each face. Faces go to the most
            head-on, unoccluded camera, so charts are never textured from the back side.</p>
        </div>
        <div class="decision">
          <span class="badge gold">03 Â· Grow</span>
          <h4>Regions, then a repair</h4>
          <p>Regions grow on the surface with a curvature penalty, keeping seams off carved ridges.
            Any region that still self-overlaps is split and re-unwrapped with ABF.</p>
        </div>
        <div class="decision">
          <span class="badge gold">04 Â· Bake</span>
          <h4>One atlas, zero stretch</h4>
          <p>Each region is an image plane, so there is no stretch inside a chart. All 27 are
            packed into one 4096Â² atlas and baked in one pass.</p>
        </div>
      </div>

      <div class="callout" style="margin-top:18px">
        <strong>Why it wins on hard surfaces.</strong> A camera image is an exact projection:
        distances inside a chart are preserved better than any flattening. The cost is seams at
        visibility boundaries â€” which is why the curvature-weighted growth and the ABF repair
        matter. On the hippogriff, where the torso has no single head-on view, the same method
        falls behind conformal + RepairAny.
      </div>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">The failure mode</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">Same 24 cameras applied to the
        hippogriff. Ownership splits the torso across cameras, and mixing paintball with the
        conformal backfill leaves 8,991 UV islands.</p>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_HIPPO_FRAG__" alt="Why paintball fails on the hippogriff: 8,991 UV islands"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Fire â†’ Assign â†’ One region â†’ Fragment.</strong>
          The torso is split across many cameras; a single camera chart cannot cover it; mixing the
          two partitions leaves 8,991 disconnected UV islands and the speckles seen in Case 002.
        </figcaption>
      </figure>

      <div class="callout warn" style="margin-top:16px">
        <strong>The visualization is the argument.</strong> On the cabinet the camera boundaries
        land on flat panels, so paintball wins. On the hippogriff the same boundaries cut the torso
        into bands, and a per-face mix with conformal turns the remainder into Swiss cheese. The
        method is not bad; the shape is not camera-shaped.
      </div>
    </div>
  </section>

  <!-- DUSTOFF -->
  <section id="dustoff">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">17 / DUSTOFF</div>
        <div>
          <h2>The dust is<br>the price.</h2>
          <p class="sub">The hippogriff portfolio's 8,991 islands are 9,241 faces in seven connected
            clusters. We tried to absorb them, and we tried to stitch them back. Both roads end at
            the same place.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_DUSTOFF__" alt="Hippogriff portfolio, DustOff absorb, and conformal repair side by side"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Same camera, same 150k / 4K budget.</strong>
          Left: the portfolio, Î”E 0.0131 with 8,991 islands. Centre: DustOff absorb, Î”E 0.0176 with
          14 islands. Right: conformal + repair, Î”E 0.0170 with 14 islands. The clean versions are
          the same picture.
        </figcaption>
      </figure>

      <div class="metrics" style="margin-top:22px">
        <div class="metric"><div class="v">8,991 â†’ 14</div><div class="k">UV islands after absorption</div></div>
        <div class="metric"><div class="v">7.79% â†’ 1.20%</div><div class="k">seam length</div></div>
        <div class="metric"><div class="v">0.0131 â†’ 0.0176</div><div class="k">Î”E, the price of clean</div></div>
        <div class="metric"><div class="v">7</div><div class="k">dust clusters, all connected</div></div>
      </div>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>method</th><th>islands</th><th>seam length</th><th>Î”E</th><th>PSNR</th><th>GLB</th><th>verdict</th></tr>
        <tr><td style="color:var(--gold2)">Portfolio</td><td class="num">8,991</td>
          <td class="num">7.79%</td><td class="num ok">0.0131</td><td class="num ok">33.1 dB</td>
          <td class="num">6.7 MB</td><td>lowest Î”E, fragmented</td></tr>
        <tr><td>DustOff absorb</td><td class="num ok">14</td><td class="num ok">1.20%</td>
          <td class="num">0.0176</td><td class="num">30.8 dB</td><td class="num">5.9 MB</td>
          <td>clean, no better than conformal</td></tr>
        <tr><td>Conformal + repair</td><td class="num ok">14</td><td class="num ok">1.19%</td>
          <td class="num">0.0170</td><td class="num">31.0 dB</td><td class="num">5.8 MB</td>
          <td>clean winner</td></tr>
        <tr><td>DustOff stitch (attempt)</td><td class="num">21</td><td class="num">â€”</td>
          <td class="num bad">invalid</td><td class="num">â€”</td><td class="num">â€”</td>
          <td>6â€“43% overlap per cluster</td></tr>
      </table>
      </div>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_DUSTOFF_ATLAS__" alt="DustOff UV atlas"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The clean atlas.</strong>
          Absorbing the dust removes the 8,177 orphan islands and leaves 14 UV islands â€” but the
          colour is conformal's, not paintball's.
        </figcaption>
      </figure>

      <div class="callout warn" style="margin-top:20px">
        <strong>Stitching recreates the overlap that repair removed.</strong> The dust fragments are
        the non-overlapping pieces of paintball charts that self-overlapped. Rigidly aligning them
        back along their shared edges gives 6â€“43% UV overlap per cluster â€” the original chart, and
        the reason it was split. Absorbing them instead re-solves their parameterisation and lands
        on conformal, to within 0.0006 Î”E.
      </div>

      <div class="callout" style="margin-top:14px">
        <strong>The 0.0131 is a fragmentation-constrained optimum.</strong> The islands are not
        debris around the result; they are the mechanism that produces it. There is no clean version
        of this atlas at 0.0131 with the current methods. The next target is a paintball that is
        overlap-free by construction â€” grow charts in UV space under an occupancy constraint, so
        repair never has to split them.
      </div>

      <p class="grave-note">Tools: <span class="mono">novel/seam_audit.py</span> (islands, seam
        length, seam-vs-interior colour and normal statistics, atlas utilisation),
        <span class="mono">novel/dustoff.py</span> (absorption),
        <span class="mono">novel/dustoff_stitch.py</span> (rigid stitching; the guarded run falls
        back to the original 8,991 islands). Files:
        <span class="mono">out/case002/hippo_dustoff_150_4096.glb</span>,
        <span class="mono">hippo_dustoff_stitch_150_4096.glb</span>,
        <span class="mono">hippo_dustoff_compare.png</span>.</p>
    </div>
  </section>

  <!-- CASE 003 -->
  <section id="case003">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">18 / CASE 003</div>
        <div>
          <h2>A second splat,<br>same cabinet.</h2>
          <p class="sub"><span class="mono">ComfyUI_00009_.glb</span> is another reconstruction of
            the same scene. Geometry and colour differ just enough to flip the winner.</p>
        </div>
      </div>

      <div class="renders two">
        <figure class="render">
          <img class="zoom" src="__IMG_C3_SRC__" alt="Second splat reconstruction of the cabinet">
          <figcaption><span class="tag">Input</span><strong>Splat mesh 00009</strong>
            <span class="desc">5.9M triangles, 2.93M vertices, vertex colour, no UVs. Same scene
              as Case 002, different triangles and a different colour field.</span></figcaption>
        </figure>
        <figure class="render">
          <img class="zoom" src="__IMG_C3_PB__" alt="Paintball v4 unwrap of the second splat mesh">
          <figcaption><span class="tag gold">Winner</span><strong>Paintball v4 Â· 27 charts</strong>
            <span class="desc">Î”E 0.00324 Â· PSNR 45.91 dB Â· 0.005% overlap Â· 7.5 MB. The best
              number in the lab, and the render is clean.</span></figcaption>
        </figure>
      </div>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>method</th><th>charts</th><th>Î”E</th><th>PSNR</th><th>UV overlap</th><th>GLB</th></tr>
        <tr><td style="color:var(--gold2)">Paintball v4</td><td class="num">27</td>
          <td class="num ok">0.00324</td><td class="num ok">45.91 dB</td>
          <td class="num ok">0.005%</td><td class="num">7.5 MB</td></tr>
        <tr><td>Portfolio</td><td class="num">28</td><td class="num">0.00353</td>
          <td class="num">44.12 dB</td><td class="num ok">0.005%</td><td class="num">7.3 MB</td></tr>
        <tr><td>Curvature</td><td class="num">12</td><td class="num">0.00491</td>
          <td class="num">40.15 dB</td><td class="num">0.111%</td><td class="num">7.5 MB</td></tr>
        <tr><td>Conformal</td><td class="num">8</td><td class="num">0.00563</td>
          <td class="num">42.56 dB</td><td class="num">0.042%</td><td class="num">6.4 MB</td></tr>
      </table>
      </div>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_C3_ATLAS__" alt="Cabinet 00009 paintball UV atlas"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The 27-chart UV map.</strong>
          Camera regions on the hard surface pack into a 4096Â² atlas with 0.005% overlap. The
          layout is clean because the cabinet's panels are camera-shaped.
        </figcaption>
      </figure>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">The eye agrees</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">Eight views, each asset against its
        own reconstruction source. The perceptual ranking matches the Î”E ranking, including the
        winner flip between the two cabinet reconstructions.</p>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_CAB_EYE__" alt="Cabinet 00009 and 00008 source vs unwrapped renders"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Source vs asset.</strong>
          Top: 00009 source and paintball. Bottom: 00008 source and portfolio. Paintball is closer
          to its source than the portfolio is to its own.
        </figcaption>
      </figure>

      <figure style="margin:22px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_CAB_EYE_CHART__" alt="Cabinet SSIM and LPIPS bars"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          SSIM and LPIPS for 00009 paintball, curvature and conformal, plus the 00008 portfolio.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:20px">
      <table class="data baseline-table wide">
        <tr><th>asset</th><th>SSIM â†‘</th><th>LPIPS â†“</th><th>Î”E â†“</th><th>PSNR â†‘</th></tr>
        <tr><td style="color:var(--gold2)">00009 paintball</td><td class="num ok">0.9879</td>
          <td class="num ok">0.0150</td><td class="num">0.00324</td><td class="num">45.91 dB</td></tr>
        <tr><td>00009 curvature</td><td class="num">0.9859</td><td class="num">0.0207</td>
          <td class="num">0.00491</td><td class="num">40.15 dB</td></tr>
        <tr><td>00009 conformal</td><td class="num">0.9867</td><td class="num">0.0184</td>
          <td class="num">0.00563</td><td class="num">42.56 dB</td></tr>
        <tr><td>00008 portfolio</td><td class="num">0.9847</td><td class="num">0.0183</td>
          <td class="num">0.00421</td><td class="num">44.18 dB</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:18px">
        <strong>The eye confirms the winner flip.</strong> 00009 paintball wins both SSIM and LPIPS,
        so the 45.91 dB asset is also the perceptual winner. The 00008 portfolio is fourth on LPIPS
        despite 44.18 dB â€” another case where the aggregate Î”E hides the boundary work.
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>The winner flips with the reconstruction.</strong> On mesh 00008 the mixed
        portfolio won (0.00421) and pure paintball was 0.00653. On mesh 00009 paintball wins
        outright (0.00324, 45.91 dB) and the portfolio is worse (0.00353) because the curvature
        backfill is now the weak method. Same object, different splat extraction, different
        ranking â€” the method choice is asset-specific, not universal.
      </div>

      <p class="grave-note">Files: <span class="mono">out/case003/c3_paintball_150_4096.glb</span>,
        <span class="mono">c3_portfolio_150_4096.glb</span>,
        <span class="mono">c3_curvature_150_4096.glb</span>,
        <span class="mono">c3_conformal_150_4096.glb</span>. Code:
        <span class="mono">novel/case003.py</span>.</p>
    </div>
  </section>

  <!-- INJECTIVE -->
  <section id="injective">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">19 / INJECTIVE</div>
        <div>
          <h2>Paintball without<br>the dust.</h2>
          <p class="sub">The raw camera regions are split under a UV occupancy constraint. Visible
            faces keep their camera projection; occluded faces keep conformal. No repair, and no
            8,991 islands.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_HYBRID__" alt="Injective hybrid: raw cameras, visible faces, atlas, result"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Raw â†’ injective â†’ pack â†’ result.</strong>
          The 64 camera regions are connected but their projections fold. Visible faces are kept
          as camera charts, overlap-free by construction; the occluded remainder uses the 14-island
          conformal parameterisation.
        </figcaption>
      </figure>

      <div class="metrics" style="margin-top:22px">
        <div class="metric"><div class="v">334</div><div class="k">charts Â· 1,668 islands</div></div>
        <div class="metric"><div class="v">0.01037</div><div class="k">Î”E Â· 35.56 dB</div></div>
        <div class="metric"><div class="v">0.038%</div><div class="k">UV overlap</div></div>
        <div class="metric"><div class="v">5.24%</div><div class="k">seam length</div></div>
      </div>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>method</th><th>charts</th><th>UV islands</th><th>seam</th><th>Î”E</th><th>PSNR</th><th>GLB</th></tr>
        <tr><td>Portfolio</td><td class="num">28</td><td class="num">8,991</td>
          <td class="num">7.79%</td><td class="num">0.01310</td><td class="num">33.1 dB</td>
          <td class="num">6.7 MB</td></tr>
        <tr><td>Conformal + repair</td><td class="num ok">14</td><td class="num ok">14</td>
          <td class="num ok">1.19%</td><td class="num">0.01700</td><td class="num">31.0 dB</td>
          <td class="num ok">5.8 MB</td></tr>
        <tr><td style="color:var(--gold2)">Hybrid 64</td><td class="num">334</td>
          <td class="num">1,668</td><td class="num">5.24%</td>
          <td class="num ok">0.01037</td><td class="num ok">35.56 dB</td><td class="num">7.3 MB</td></tr>
      </table>
      </div>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_HYBRID_ATLAS__" alt="Hybrid 64 UV atlas"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The UV map behind the 334 charts.</strong>
          Every visible chart is a camera image; the 14 large conformal charts hold the occluded
          remainder. The atlas is 4096Â² and 44% covered.
        </figcaption>
      </figure>

      <div class="callout" style="margin-top:20px">
        <strong>It dominates the portfolio on all three.</strong> Î”E 0.01037 versus 0.01310,
        seam 5.24% versus 7.79%, islands 1,668 versus 8,991. The cost is chart count: 334 against
        the portfolio's 28 and conformal's 14. Conformal still owns the low-seam corner.
      </div>

      <p class="grave-note">Code: <span class="mono">novel/hybrid.py</span>; asset:
        <span class="mono">out/case004/hippo_hybrid_c64_d05_150_4096.glb</span>. Site:
        <span class="mono">#injective</span>.</p>
    </div>
  </section>

  <!-- PARETO -->
  <section id="pareto">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">20 / PARETO</div>
        <div>
          <h2>The colour /<br>seam front.</h2>
          <p class="sub">Sweeping the camera count from 16 to 64 traces the trade-off instead of
            guessing a single method. The 64-camera point is the knee.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_PARETO__" alt="Î”E versus seam length for the camera sweep"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Lower-left is better.</strong>
          The hybrid points trace the front; the portfolio sits up and to the right, dominated.
          Conformal owns the low-seam corner at 1.19% / 0.0170.
        </figcaption>
      </figure>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_PARETO_ATLASES__" alt="Five hybrid atlases from 16 to 64 cameras"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Five atlases, 16 â†’ 64 cameras.</strong>
          The chart count barely moves; the packing and the visible coverage do. The 64-camera
          atlas is the densest and the darkest â€” more of the surface is covered by camera charts.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>cameras</th><th>charts</th><th>UV islands</th><th>seam</th><th>Î”E</th><th>PSNR</th></tr>
        <tr><td>16</td><td class="num">308</td><td class="num">1,564</td><td class="num ok">4.84%</td><td class="num">0.01402</td><td class="num">31.6 dB</td></tr>
        <tr><td>24</td><td class="num">343</td><td class="num">1,710</td><td class="num">5.05%</td><td class="num">0.01411</td><td class="num">31.8 dB</td></tr>
        <tr><td>32</td><td class="num">328</td><td class="num">1,746</td><td class="num">5.20%</td><td class="num">0.01289</td><td class="num">33.0 dB</td></tr>
        <tr><td>48</td><td class="num">350</td><td class="num">1,722</td><td class="num">5.49%</td><td class="num">0.01124</td><td class="num ok">36.9 dB</td></tr>
        <tr><td style="color:var(--gold2)">64</td><td class="num">334</td><td class="num">1,668</td><td class="num">5.24%</td><td class="num ok">0.01037</td><td class="num">35.6 dB</td></tr>
      </table>
      </div>

      <div class="callout warn" style="margin-top:20px">
        <strong>This is a sweep, not a proof of the front.</strong> The camera count is one axis.
        The next axis is a seam tax inside the camera growth, which should move the boundaries onto
        creases without changing the projection. The 64-camera point already dominates the
        portfolio; the open question is whether a seam-taxed 64 can reach conformal's seam budget
        without losing the colour.
      </div>

      <p class="grave-note">Code: <span class="mono">novel/pareto_plot.py</span>; raw sweep:
        <span class="mono">out/case004/hybrid_sweep.json</span>. Site: <span class="mono">#pareto</span>.</p>
    </div>
  </section>

  <!-- EYE TEST -->
  <section id="eye">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">21 / EYE TEST</div>
        <div>
          <h2>Eight views,<br>two metrics.</h2>
          <p class="sub">Centroid Î”E has disagreed with the eye before. This is the first multi-view
            check: eight turntable views, SSIM and LPIPS against the source render.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_EYE_CONTACT__" alt="Portfolio, conformal and hybrid from the same turntable view"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Same view, same light.</strong>
          Portfolio, conformal and the 64-camera hybrid. The hybrid keeps more feather detail and
          has the highest SSIM and lowest LPIPS of the three.
        </figcaption>
      </figure>

      <figure style="margin:22px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_EYE__" alt="SSIM and LPIPS bar charts"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          The hybrid wins both. The naive gutter fill (right-most bar) is slightly worse: filling
          the black atlas with nearest colour lowers SSIM and raises LPIPS.
        </figcaption>
      </figure>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_EYE_ATLASES__" alt="Hybrid atlas before and after the gutter fill"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The same UV map, before and after the fill.</strong>
          The fill smears chart colours into the black gutters; the dark smears are why Î”E rises to
          0.01674 and LPIPS to 0.0162. The unfilled atlas is the better texture.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>method</th><th>SSIM â†‘</th><th>LPIPS â†“</th><th>Î”E â†“</th><th>PSNR â†‘</th></tr>
        <tr><td>Portfolio</td><td class="num">0.9729</td><td class="num">0.0303</td><td class="num">0.01310</td><td class="num">33.1 dB</td></tr>
        <tr><td>Conformal + repair</td><td class="num">0.9680</td><td class="num">0.0350</td><td class="num">0.01700</td><td class="num">31.0 dB</td></tr>
        <tr><td style="color:var(--gold2)">Hybrid 64</td><td class="num ok">0.9799</td><td class="num ok">0.0154</td><td class="num ok">0.01037</td><td class="num ok">35.6 dB</td></tr>
        <tr><td>Hybrid 64 + gutter fill</td><td class="num">0.9774</td><td class="num">0.0162</td><td class="num">0.01674</td><td class="num">35.6 dB</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>The hybrid is the first asset that wins on every axis we measure.</strong> Î”E,
        PSNR, SSIM, LPIPS, chart count and overlap all favour it over the portfolio; conformal keeps
        the seam and file-size corners. The gutter fill is rejected: a brightness threshold treats
        the dark fur as background, lifting Î”E to 0.01674. The next version needs the chart coverage
        mask, not a black threshold.
      </div>

      <p class="grave-note">Code: <span class="mono">tools/render_views.py</span>,
        <span class="mono">novel/render_eval.py</span>, <span class="mono">novel/atlas_fill.py</span>;
        data: <span class="mono">out/case004/perceptual.json</span>. Site: <span class="mono">#eye</span>.</p>
    </div>
  </section>

  <!-- REEB -->
  <section id="reeb">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">22 / REEB</div>
        <div>
          <h2>Topology first.</h2>
          <p class="sub">A geodesic field and a height Reeb profile give nine named anatomical
            parts. Each part is unwrapped, then overlap-repaired.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_REEB__" alt="Reeb anatomy: field, branches, named parts, result"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Field â†’ branches â†’ named parts â†’ atlas.</strong>
          The height profile shows the four legs merging into the body. The geodesic Voronoi gives
          tail, nose, four legs, two wings and torso; ABF alone overlapped the torso, the repair
          pass fixes it.
        </figcaption>
      </figure>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_REEB_ATLAS__" alt="Reeb anatomy UV atlas"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The Reeb UV map.</strong>
          Fifteen charts, eighteen islands, 1.11% seam. The large charts are the torso, wings and
          legs â€” the anatomy is visible in the layout, not just in the labels.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>method</th><th>charts</th><th>UV islands</th><th>seam</th><th>Î”E</th><th>PSNR</th><th>GLB</th></tr>
        <tr><td>Conformal + repair</td><td class="num">14</td><td class="num">14</td>
          <td class="num">1.19%</td><td class="num ok">0.01700</td><td class="num">31.0 dB</td><td class="num">5.8 MB</td></tr>
        <tr><td>Reeb anatomy</td><td class="num">15</td><td class="num">18</td>
          <td class="num ok">1.11%</td><td class="num">0.01795</td><td class="num">30.8 dB</td><td class="num">6.4 MB</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>The cleanest organic atlas, with names.</strong> 1.11% seam and 18 islands, slightly
        better than conformal on seam and slightly worse on Î”E. It is the first atlas whose charts
        are anatomical parts rather than camera accidents â€” and the first one you can label.
      </div>

      <p class="grave-note">Code: <span class="mono">novel/reeb.py</span>; asset:
        <span class="mono">out/case004/hippo_reeb_150_4096.glb</span>. Site: <span class="mono">#reeb</span>.</p>
    </div>
  </section>

  <!-- ROUND 11 -->
  <section id="round11">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">23 / ROUND 11</div>
        <div>
          <h2>The holes,<br>measured.</h2>
          <p class="sub">The audit list, worked through. The biggest finding is the baseline:
            xatlas beats the lab's colour on both assets â€” and the cabinet result is a near-tie
            with 73Ã— the charts.</p>
        </div>
      </div>

      <h3 style="margin:10px 0 6px;font-size:1.35rem;font-weight:500">1. The baseline we never ran</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">xatlas on the same 150k meshes,
        same 4096Â² bake, same metrics. This is the comparison the lab was missing.</p>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_XATLAS__" alt="xatlas baseline renders and UV atlases"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">xatlas, both assets.</strong>
          The renders are clean; the atlases show why: 2,382 and 1,986 charts. Colour wins,
          structure loses.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:22px">
      <table class="data baseline-table wide">
        <tr><th>asset</th><th>method</th><th>charts</th><th>seam</th><th>Î”E</th><th>PSNR</th><th>GLB</th></tr>
        <tr><td>hippogriff</td><td style="color:var(--gold2)">xatlas</td><td class="num">2,382</td>
          <td class="num">10.30%</td><td class="num ok">0.00307</td><td class="num ok">48.38 dB</td>
          <td class="num">8.6 MB</td></tr>
        <tr><td>hippogriff</td><td>hybrid 64 + MaxRects</td><td class="num ok">334</td>
          <td class="num">5.24%</td><td class="num">0.00963</td><td class="num">35.71 dB</td>
          <td class="num">8.7 MB</td></tr>
        <tr><td>cabinet</td><td style="color:var(--gold2)">xatlas</td><td class="num">1,986</td>
          <td class="num">â€”</td><td class="num ok">0.00266</td><td class="num ok">46.17 dB</td>
          <td class="num">8.4 MB</td></tr>
        <tr><td>cabinet</td><td>paintball v4</td><td class="num ok">27</td>
          <td class="num ok">0.39%</td><td class="num">0.00324</td><td class="num">45.91 dB</td>
          <td class="num">7.1 MB</td></tr>
      </table>
      </div>

      <div class="callout warn" style="margin-top:18px">
        <strong>The standard baseline wins colour.</strong> xatlas is 3Ã— better on the hippogriff
        (0.00307 vs 0.00963) and slightly better on the cabinet (0.00266 vs 0.00324), with 0.0002%
        overlap and zero flips. On the cabinet that is a 0.0006 Î”E gain for 1,986 charts instead of
        27. The lab's custom methods are not colour-competitive; their value is structure, seam
        budget and readability.
      </div>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">2. Boundary error</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">The centroid metric sampled the
        middle of each face. This samples near all three corners and averages the per-corner
        errors, so seams and chart edges are included.</p>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_BOUNDARY__" alt="Centroid versus near-edge Delta E"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Centroid vs near-edge.</strong>
          xatlas stays lowest at the edges too. Its edge/centroid ratio is the highest (3.4Ã—)
          because the centroid is so low; conformal and Reeb have smaller ratios but higher
          absolute error.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:20px">
      <table class="data baseline-table wide">
        <tr><th>method</th><th>centroid Î”E</th><th>near-edge Î”E</th><th>edge p95</th></tr>
        <tr><td style="color:var(--gold2)">xatlas</td><td class="num ok">0.00307</td>
          <td class="num ok">0.01044</td><td class="num ok">0.03726</td></tr>
        <tr><td>hybrid + MaxRects</td><td class="num">0.00963</td><td class="num">0.01561</td>
          <td class="num">0.05269</td></tr>
        <tr><td>hybrid</td><td class="num">0.01037</td><td class="num">0.01596</td>
          <td class="num">0.05436</td></tr>
        <tr><td>conformal</td><td class="num">0.01700</td><td class="num">0.02108</td>
          <td class="num">0.09095</td></tr>
        <tr><td>Reeb</td><td class="num">0.01795</td><td class="num">0.02241</td>
          <td class="num">0.11201</td></tr>
      </table>
      </div>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">3. The camera curve</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">8 to 128 cameras, 150k / 4K.
        Î”E bottoms out near 96, then rises at 128; the chart count is flat. 64 is the practical
        knee, 96 is a marginal gain.</p>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_CAMCURVE__" alt="Camera count versus Delta E and chart count"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">More cameras do not buy structure.</strong>
          8 cameras: 314 charts / Î”E 0.01394. 64: 334 / 0.01037. 96: 316 / 0.01019. 128: 359 /
          0.01122. The visible coverage saturates; extra cameras only add fragments.
        </figcaption>
      </figure>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">4. Reeb backfill</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">The 5.24% seam lives in the
        conformal backfill. Replacing it with the Reeb anatomy charts moves the seam but loses
        colour â€” a trade, not a win.</p>

      <div class="table-scroll">
      <table class="data baseline-table wide">
        <tr><th>backfill</th><th>charts</th><th>UV islands</th><th>seam</th><th>Î”E</th><th>PSNR</th></tr>
        <tr><td>conformal + repair</td><td class="num">335</td><td class="num">1,675</td>
          <td class="num">5.24%</td><td class="num ok">0.01037</td><td class="num ok">35.56 dB</td></tr>
        <tr><td>Reeb anatomy</td><td class="num">335</td><td class="num">1,675</td>
          <td class="num ok">4.97%</td><td class="num">0.01282</td><td class="num">34.30 dB</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:18px">
        <strong>0.27 points of seam for 0.0025 Î”E.</strong> The Reeb backfill is a valid trade for
        a cleaner atlas, not a free improvement. The conformal backfill remains the colour choice.
      </div>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">5. Deformation</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">A 45Â° twist, not a rig. This is a
        smoke test for seam tearing, not an animation result.</p>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_DEFORM__" alt="Hybrid and conformal at rest and 45 degree twist"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Rest and 45Â° twist.</strong>
          No visible tearing at this angle for either asset. The 334-chart hybrid survives a
          simple deform; a skinned character with blendshapes is still untested.
        </figcaption>
      </figure>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">6. Production</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">Texture compression, validation,
        and the shippable folder.</p>

      <div class="table-scroll">
      <table class="data baseline-table wide">
        <tr><th>atlas</th><th>size</th><th>PSNR</th><th>SSIM</th><th>note</th></tr>
        <tr><td>PNG</td><td class="num">5.15 MB</td><td class="num">99.0</td><td class="num">1.0000</td><td>reference</td></tr>
        <tr><td style="color:var(--gold2)">JPEG q90</td><td class="num ok">1.35 MB</td><td class="num">45.93</td><td class="num">0.9839</td><td>GLB 8.7 â†’ 4.9 MB</td></tr>
        <tr><td>JPEG q80</td><td class="num">0.91 MB</td><td class="num">43.96</td><td class="num">0.9778</td><td>smaller, softer</td></tr>
        <tr><td>WebP q90</td><td class="num">0.65 MB</td><td class="num">45.89</td><td class="num">0.9825</td><td>needs EXT_texture_webp</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:18px">
        <strong>JPEG is the production win.</strong> The 8.7 MB PNG colour asset becomes 4.9 MB
        with SSIM 0.9798 â†’ 0.9795 and LPIPS 0.0151 â†’ 0.0152. Î”E rises 0.00963 â†’ 0.01202, another
        case where the aggregate colour metric moves more than the eye. All eight `dist/` GLBs pass
        the Khronos validator with 0 errors / 0 warnings.
      </div>

      <p class="grave-note">Production still open: PBR (normal/roughness/AO), tangents, KTX2/BC7,
        LOD chain, engine import. `dist/` has 18 assets, `choose.py`, `requirements.txt`,
        `Makefile`, and `tests/smoke.py`; the validator report is `out/case006/validation.json`.</p>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">7. Human study</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">A blinded Aâ€“D protocol, ready to
        run. No human ratings are claimed.</p>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_HUMAN__" alt="Blinded A-D preference sheet"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Blinded sheet.</strong>
          A = hybrid + MaxRects, B = xatlas, C = conformal, D = Reeb. The protocol, key and
          `votes.csv` are in `out/case006/human_study/`. The study has not been run.
        </figcaption>
      </figure>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">8. Splat front-end</h3>
      <div class="callout warn">
        <strong>Still blocked.</strong> The ComfyUI GLBs are mesh reconstructions, not Gaussian
        splats. No PLY/SPZ or CUDA stack is available, so MILo, SuGaR, Gaussian Wrapping and
        MeshSplatting remain surveyed, not measured. The requirements and extraction steps are in
        <span class="mono">out/case006/SPLAT.md</span>.
      </div>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">9. What changed</h3>
      <div class="callout">
        <strong>The leaderboard changed.</strong> xatlas is the max-colour winner on both assets;
        the hybrid + MaxRects is the balanced colour asset; cabinet paintball remains the
        production compromise (27 charts, 0.39% seam); conformal is the cleanest; Reeb is the most
        readable; JPEG is the compact download. The project's claim is no longer "best unwrapper" â€”
        it is "the measured colour / structure / readability trade-off, plus the baselines."
      </div>

      <p class="grave-note">Code: <span class="mono">novel/xatlas_baseline.py</span>,
        <span class="mono">novel/boundary_metric.py</span>,
        <span class="mono">novel/round11_figures.py</span>,
        <span class="mono">novel/human_sheet.py</span>,
        <span class="mono">tools/deform_glb.py</span>,
        <span class="mono">tools/validate_glb.js</span>. Site: <span class="mono">#round11</span>.</p>
    </div>
  </section>

  <!-- PANORAMA -->
  <section id="panorama">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">24 / PANORAMA</div>
        <div>
          <h2>The view<br>from inside.</h2>
          <p class="sub">One interior centre, rays in every direction, equirectangular UV. It is a
            star-shaped parameterisation: a one-chart miracle on a sphere or closed box, and a folded
            mess on a limbed character or an open cabinet.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_PAN_QUALITY__" alt="Panorama UV overlap and Delta E by variation"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The shape decides everything.</strong>
          Sphere and closed box: under 3% overlap, Î”E â‰ˆ 0.001. Hippogriff and cabinet from one
          centre: 96â€“97% overlap. Multi-centre helps, but only to 20%.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:22px">
      <table class="data baseline-table wide">
        <tr><th>variation</th><th>charts</th><th>UV overlap</th><th>Î”E</th><th>PSNR</th><th>GLB</th></tr>
        <tr><td style="color:var(--gold2)">sphere Â· single</td><td class="num">1</td>
          <td class="num ok">0.16%</td><td class="num ok">0.00115</td><td class="num ok">46.35 dB</td>
          <td class="num">1.5 MB</td></tr>
        <tr><td style="color:var(--gold2)">closed box Â· single</td><td class="num">1</td>
          <td class="num">3.04%</td><td class="num ok">0.000925</td><td class="num ok">55.15 dB</td>
          <td class="num">0.2 MB</td></tr>
        <tr><td>hippogriff Â· single</td><td class="num">1</td><td class="num bad">96.57%</td>
          <td class="num bad">0.07150</td><td class="num">24.11 dB</td><td class="num">6.1 MB</td></tr>
        <tr><td>cabinet Â· single</td><td class="num">1</td><td class="num bad">97.48%</td>
          <td class="num bad">0.19477</td><td class="num">13.66 dB</td><td class="num">7.4 MB</td></tr>
        <tr><td>hippogriff Â· multi 8</td><td class="num">16</td><td class="num">20.51%</td>
          <td class="num">0.03752</td><td class="num">27.19 dB</td><td class="num">7.8 MB</td></tr>
        <tr><td>hippogriff Â· parts 8</td><td class="num ok">9</td><td class="num bad">41.86%</td>
          <td class="num">0.05496</td><td class="num">25.53 dB</td><td class="num">5.6 MB</td></tr>
      </table>
      </div>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">The condition</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">The map is a bijection only when the
        surface is <strong>star-shaped</strong> from the centre: every ray hits it exactly once. The
        valid centres are the surface's <strong>kernel</strong>. Ray-casting the actual assets:</p>

      <div class="metrics" style="margin-bottom:22px">
        <div class="metric"><div class="v">100%</div><div class="k">sphere / closed box first-hit</div></div>
        <div class="metric"><div class="v">25.7%</div><div class="k">hippogriff first-hit</div></div>
        <div class="metric"><div class="v">30.7%</div><div class="k">cabinet first-hit</div></div>
        <div class="metric"><div class="v">1.3â€“28%</div><div class="k">Reeb parts first-hit</div></div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_PAN_RENDERS__" alt="Six panorama variations rendered"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Six variations.</strong>
          Sphere and box are clean; the single-centre hippogriff/cabinet speckle; the multi-centre
          hippogriff improves but does not clean; the part-level version is worse.
        </figcaption>
      </figure>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_PAN_ATLASES__" alt="Six panorama UV atlases"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The same six UV maps.</strong>
          Sphere: a checker panorama. Box: six face bands. Single-centre real assets: folded, dark
          bands. Multi-centre: 16 overlapping patches. Parts: 9 patches, still folded.
        </figcaption>
      </figure>

      <div class="decisions" style="margin-top:28px">
        <div class="decision">
          <span class="badge gold">01 Â· Star-shaped</span>
          <h4>One chart is real</h4>
          <p>A sphere or closed box gets 1 chart, 1 wrap seam, 2 poles and under 3% overlap.
            Î”E â‰ˆ 0.001. This is the cleanest possible structural result â€” better than xatlas's
            2,382 charts, if the shape allows it.</p>
        </div>
        <div class="decision">
          <span class="badge gold">02 Â· Limbed</span>
          <h4>One centre folds</h4>
          <p>The hippogriff is first-hit from only 25.7% of the centroid. A single panorama
            overwrites the other 74%; 96.6% UV overlap. The cabinet is 30.7% / 97.5% because of
            the open door and interior.</p>
        </div>
        <div class="decision">
          <span class="badge gold">03 Â· Poles</span>
          <h4>Equirectangular has two singularities</h4>
          <p>The top and bottom of the panorama collapse to points; the box's top face shows the
            artifact. A cube map (6 gnomonic faces) removes the poles at the cost of six charts.</p>
        </div>
        <div class="decision">
          <span class="badge gold">04 Â· Fix</span>
          <h4>Convex parts or many centres</h4>
          <p>The multi-centre prototype reaches 16 charts but 20.5% overlap; the part-level version
            is 9 charts / 41.9%. A true convex decomposition plus per-part panorama, or many more
            centres with connected assignment and UV welding, is the next version.</p>
        </div>
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>Verdict: a structural specialist, not a replacement.</strong> The inside-out
        panorama is the best possible unwrap for a star-shaped prop â€” one chart, one island, no
        visibility selection. It is not a colour win on the hippogriff or cabinet, and the
        multi-centre version is not yet competitive with xatlas or the hybrid. The next honest test
        is a convex-decomposition + panorama run, not more single-centre variants.
      </div>

      <p class="grave-note">Code: <span class="mono">novel/panorama.py</span> (single, multi,
        part assignment), <span class="mono">novel/panorama_diag.py</span> (star-shapedness),
        <span class="mono">novel/panorama_figures.py</span>. Assets:
        <span class="mono">out/case007/pan_*_4096.glb</span>. Site: <span class="mono">#panorama</span>.</p>
    </div>
  </section>

  <!-- LDP -->
  <section id="ldp">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">25 / LAYERS</div>
        <div>
          <h2>Every hit,<br>not just the first.</h2>
          <p class="sub">The inside-out panorama kept only the nearest surface. The layered depth
            panorama keeps every crossing along each ray. Each depth rank is a radial graph â€” so
            each layer is injective even when the whole surface is not star-shaped.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_LDP_LAYERS__" alt="One ray with depth ranks and the six-rank hippogriff map"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">One ray, several crossings.</strong>
          Each face gets a ray to its centroid; the number of crossings in front is its depth rank.
          The map shows the six ranks after smoothing and connected cleanup. They are not concentric
          shells â€” they interleave at thin parts, which is exactly where the residual seams live.
        </figcaption>
      </figure>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_LDP_QUALITY__" alt="Layered panorama charts, overlap and Delta E"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The layer count is the structure.</strong>
          One chart on a sphere, six on the hippogriff and cabinet, thirty-six for the cube-map
          hippogriff. Overlap stays low; the colour error is the projection distortion, not folding.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:22px">
      <table class="data baseline-table wide">
        <tr><th>variation</th><th>charts</th><th>islands</th><th>seam</th><th>overlap</th><th>Î”E</th><th>PSNR</th><th>GLB</th></tr>
        <tr><td style="color:var(--gold2)">sphere Â· eq</td><td class="num">1</td><td class="num">â€”</td>
          <td class="num">â€”</td><td class="num ok">0.16%</td><td class="num ok">0.00115</td>
          <td class="num ok">46.35 dB</td><td class="num">1.5 MB</td></tr>
        <tr><td style="color:var(--gold2)">box Â· cube</td><td class="num">6</td><td class="num">â€”</td>
          <td class="num">â€”</td><td class="num ok">0.00%</td><td class="num ok">0.000925</td>
          <td class="num ok">55.15 dB</td><td class="num ok">0.1 MB</td></tr>
        <tr><td>hippogriff Â· LDP eq</td><td class="num ok">6</td><td class="num ok">187</td>
          <td class="num">3.91%</td><td class="num">3.14%</td><td class="num ok">0.01620</td>
          <td class="num">31.46 dB</td><td class="num">6.0 MB</td></tr>
        <tr><td>hippogriff Â· LDP cube</td><td class="num">36</td><td class="num">2,104</td>
          <td class="num">8.61%</td><td class="num">2.99%</td><td class="num">0.01608</td>
          <td class="num">32.43 dB</td><td class="num">6.7 MB</td></tr>
        <tr><td>cabinet Â· LDP eq</td><td class="num ok">6</td><td class="num ok">71</td>
          <td class="num ok">1.69%</td><td class="num ok">1.51%</td><td class="num">0.01341</td>
          <td class="num">28.31 dB</td><td class="num">5.8 MB</td></tr>
        <tr><td>hippogriff Â· single</td><td class="num">1</td><td class="num">27</td>
          <td class="num">â€”</td><td class="num bad">96.57%</td><td class="num bad">0.07150</td>
          <td class="num">24.11 dB</td><td class="num">6.1 MB</td></tr>
      </table>
      </div>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">The cleanup is the story</h3>
      <p class="sub" style="max-width:72ch;margin-bottom:20px">The raw per-face depth rank is noisy.
        Majority smoothing and connected-component cleanup absorb the small fragments:</p>

      <div class="table-scroll">
      <table class="data baseline-table wide">
        <tr><th>stage</th><th>UV islands</th><th>seam</th><th>Î”E</th></tr>
        <tr><td>raw depth ranks</td><td class="num bad">7,206</td><td class="num bad">13.77%</td><td class="num">0.01737</td></tr>
        <tr><td>+ 3 smoothing passes</td><td class="num">1,900</td><td class="num">7.83%</td><td class="num">0.01673</td></tr>
        <tr><td style="color:var(--gold2)">+ connected cleanup</td><td class="num ok">187</td><td class="num ok">3.91%</td><td class="num ok">0.01620</td></tr>
      </table>
      </div>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_LDP_RENDERS__" alt="Layered depth panorama renders"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The results.</strong>
          Sphere: one chart. Box: cube-map, six clean charts. Hippogriff LDP: six charts, visible
          cracks at the rank boundaries but no speckles. Hippogriff single: the failure.
        </figcaption>
      </figure>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_LDP_ATLASES__" alt="Layered depth panorama UV atlases"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The six UV maps.</strong>
          Sphere checker, box cube faces, the cleaned six-rank hippogriff, the 36-chart cube
          variant, the cleaned cabinet, and the single-centre failure for comparison.
        </figcaption>
      </figure>

      <div class="decisions" style="margin-top:28px">
        <div class="decision">
          <span class="badge gold">01 Â· Depth</span>
          <h4>Every crossing becomes a layer</h4>
          <p>A single panorama loses 74% of the hippogriff. LDP keeps the first, second and third
            hits; each rank is a radial graph, so each chart is injective by construction.</p>
        </div>
        <div class="decision">
          <span class="badge gold">02 Â· Cleanup</span>
          <h4>7,206 â†’ 187 islands</h4>
          <p>The raw ranks are noisy at thin parts. Three smoothing passes plus connected
            component absorption cut the dust by 97%; seam 13.77 â†’ 3.91%, Î”E 0.01737 â†’ 0.01620.</p>
        </div>
        <div class="decision">
          <span class="badge gold">03 Â· Cube</span>
          <h4>The box is perfect</h4>
          <p>Six cube faces, 0% overlap, Î”E 0.000925, 0.1 MB. The cube map removes the poles.
            On the hippogriff the cube variant is 36 charts and 8.61% seam â€” the equirectangular
            six-rank version is better.</p>
        </div>
        <div class="decision">
          <span class="badge gold">04 Â· Verdict</span>
          <h4>A six-chart organic alternative</h4>
          <p>LDP beats conformal on Î”E (0.01620 vs 0.0170) and chart count (6 vs 14), but loses
            on seam (3.91% vs 1.19%). xatlas still wins colour. The cracks live at the interleaved
            rank boundaries, not in the projection.</p>
        </div>
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>What it changes.</strong> This is the first inside-out method that is competitive
        on an organic asset: six charts, 187 islands, Î”E 0.01620, 3.91% seam. It is not the colour
        winner â€” xatlas is 0.00307 with 2,382 charts; conformal is 0.0170 with 14 charts and 1.19%
        seam. LDP sits between them: fewer charts than conformal, better colour, more seam. On the
        cabinet, LDP is 6 charts / 1.69% seam / 0.01341; paintball remains the colour winner at
        0.00324 / 0.39% with 27 charts.
      </div>

      <div class="callout warn" style="margin-top:14px">
        <strong>The remaining cracks are a welding problem, not a projection problem.</strong> The
        six ranks are depth sets, not concentric shells; they interleave at thin wings and legs.
        Per-vertex UV welding across each rank, or a hybrid LDP layer + xatlas/ABF colour bake, is
        the next version. The layer count is already the structural win.
      </div>

      <p class="grave-note">Code: <span class="mono">novel/layered.py</span> (per-face layers,
        smoothing, cleanup, cube charts), <span class="mono">novel/ldp_figures.py</span>. Assets:
        <span class="mono">out/case008/ldp_*_4096.glb</span>. Site: <span class="mono">#ldp</span>.</p>
    </div>
  </section>

  <!-- CONTROLS -->
  <section id="controls">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">26 / CONTROLS</div>
        <div>
          <h2>The atlas<br>is not the detail.</h2>
          <p class="sub">At 10k and 150k the colour is already in the retopo's vertices. The atlas
            re-encodes it and adds bake error. Raw, the 8-bit vertex is 3â€“6Ã— smaller; the 16-bit
            barycentric control is the quality ceiling. Compressed, the atlas wins bytes again â€” but
            it still adds no detail.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_VCOL_COMPARE__" alt="Atlas versus vertex colour at 150k, 10k and cabinet"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Same geometry, two representations.</strong>
          The atlas and the vertex-colour GLB are visually indistinguishable at 150k and in the
          cabinet. At 10k both are limited by the mesh, not the encoding.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:22px">
      <table class="data baseline-table wide">
        <tr><th>asset</th><th>atlas</th><th>vertex</th><th>ratio</th><th>atlas SSIM / LPIPS</th><th>vertex SSIM / LPIPS</th></tr>
        <tr><td>hippogriff 150k</td><td class="num">8.71 MB</td><td class="num ok">3.00 MB</td>
          <td class="num">2.9Ã—</td><td class="num">0.9798 / 0.0151</td>
          <td class="num ok">0.9806 / 0.0135</td></tr>
        <tr><td>hippogriff 150k, 16-bit bary</td><td class="num">8.71 MB</td><td class="num ok">3.30 MB</td>
          <td class="num">2.6Ã—</td><td class="num">0.9798 / 0.0151</td>
          <td class="num ok">0.9919 / 0.0116</td></tr>
        <tr><td>hippogriff 10k</td><td class="num">1.25 MB</td><td class="num ok">0.20 MB</td>
          <td class="num">6.3Ã—</td><td class="num">0.9482 / 0.0559</td>
          <td class="num">0.9480 / 0.0590</td></tr>
        <tr><td>hippogriff 10k, 16-bit bary</td><td class="num">1.25 MB</td><td class="num ok">0.22 MB</td>
          <td class="num">5.7Ã—</td><td class="num">0.9482 / 0.0559</td>
          <td class="num ok">0.9539 / 0.0565</td></tr>
        <tr><td>cabinet 150k</td><td class="num">7.47 MB</td><td class="num ok">3.00 MB</td>
          <td class="num">2.5Ã—</td><td class="num">0.9879 / 0.0150</td>
          <td class="num ok">0.9875 / 0.0132</td></tr>
        <tr><td>cabinet 150k, wedge</td><td class="num">7.47 MB</td><td class="num bad">9.00 MB</td>
          <td class="num bad">0.83Ã—</td><td class="num">0.9879 / 0.0150</td>
          <td class="num bad">0.9835 / 0.0193</td></tr>
      </table>
      </div>

      <h4 style="margin:30px 0 6px;font-size:1.05rem;font-weight:500">The 8-bit control was under-specified</h4>
      <p style="color:var(--muted);font-size:.88rem;line-height:1.7;max-width:80ch;margin:0 0 16px">
        The first vertex control used nearest-vertex colour and 8-bit <em>linear</em> COLOR_0. Both
        choices cost quality: surface-barycentric transfer removes the 0.014 transfer error, and
        16-bit encoding removes a 0.019 quantization error that PSNR barely sees. The corrected
        control is 16-bit barycentric â€” 0.0091 direct Î”E at 150k, the best of any representation.
      </p>

      <figure style="margin:0 0 16px;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_TRANSFER__" alt="Transfer and 8-bit encoding error"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Transfer is fixable; 8-bit is not free.</strong>
          Barycentric transfer is exact in float, but 8-bit linear COLOR_0 re-introduces 0.029 of
          error at face centroids. 16-bit removes it.
        </figcaption>
      </figure>

      <div class="table-scroll">
      <table class="data baseline-table wide">
        <tr><th>vertex control</th><th>MB</th><th>direct Î”E</th><th>PSNR</th><th>SSIM / LPIPS</th></tr>
        <tr><td>150k, 8-bit, nearest vertex</td><td class="num">3.00</td>
          <td class="num">0.0328</td><td class="num">36.67</td><td class="num">0.9806 / 0.0135</td></tr>
        <tr><td>150k, 16-bit, nearest vertex</td><td class="num">3.30</td>
          <td class="num">0.0140</td><td class="num">36.69</td><td class="num">0.9832 / 0.0123</td></tr>
        <tr><td class="ok">150k, 16-bit, barycentric</td><td class="num ok">3.30</td>
          <td class="num ok">0.0091</td><td class="num ok">40.26</td>
          <td class="num ok">0.9919 / 0.0116</td></tr>
        <tr><td>10k, 8-bit, nearest vertex</td><td class="num">0.20</td>
          <td class="num">0.0411</td><td class="num">31.75</td><td class="num">0.9480 / 0.0590</td></tr>
        <tr><td class="ok">10k, 16-bit, barycentric</td><td class="num ok">0.22</td>
          <td class="num ok">0.0261</td><td class="num ok">32.03</td>
          <td class="num ok">0.9539 / 0.0565</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:14px">
        <strong>Decimator check.</strong> Open3D QEM from the source at 10k improves direct Î”E
        0.0261 â†’ 0.0218 and PSNR 32.0 â†’ 33.2, but worsens SSIM 0.9539 â†’ 0.9271 and LPIPS
        0.0565 â†’ 0.0757; Chamfer is 0.00712 vs 0.00699. The voxel retopo stays the better perceptual
        base. The decimator is a trade-off, not a free win.
      </div>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_VCOL_BYTES__" alt="SSIM and LPIPS versus GLB size"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The rateâ€“quality front.</strong>
          Squares are atlases, triangles packed atlases, circles 8-bit vertex colour, purple diamonds
          16-bit barycentric vertex colour. The packed atlas sits far left; the barycentric vertex
          is the quality ceiling at 3.3 MB.
        </figcaption>
      </figure>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_VCOL_BREAKDOWN__" alt="GLB byte breakdown"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Where the bytes go.</strong>
          The 150k atlas is 5.15 MB of texture plus 0.70 MB of UV; the vertex control replaces both
          with 0.30 MB of color. Indices and positions dominate the rest.
        </figcaption>
      </figure>

      <div class="callout warn" style="margin-top:20px">
        <strong>Uncompressed, the atlas is a byte loss. Compressed, it is the byte winner â€” but never
        a detail win.</strong>
        The atlas buys painting/mips/per-face detail and a path to PBR; it does not add colour detail
        beyond the retopo's vertex colours. Raw, the 8.7 MB atlas loses to the 3.0 MB vertex GLB.
        With WebP90 + Draco at 2K it wins: 0.64 MB at the same SSIM/LPIPS. At 5.75M the regime is
        different again: the UVs are 23 MB and the source colour is 8.6 MB, so the â€œ97 KB atlasâ€ is
        not the asset either â€” the UV map is two-thirds of the colour it replaces.
      </div>

      <h3 style="margin:36px 0 6px;font-size:1.35rem;font-weight:500">The reference chain</h3>
      <p style="color:var(--muted);font-size:.9rem;line-height:1.7;max-width:80ch;margin:0 0 16px">
        The lab's Î”E is retopo-relative: baked atlas sampled at face centroids vs the retopo's own
        vertex colours. That is the right bake metric, but it is not source-relative. Measuring the
        exact closest point on the dense source surface and interpolating its colour gives the
        missing term â€” and the missing term is the largest one.
      </p>

      <figure style="margin:0 0 20px;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_REFCHAIN__" alt="Colour error decomposition from source to retopo to atlas"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The retopo, not the unwrap, sets the floor.</strong>
          Transfer is source surface â†’ retopo vertex colour; bake is retopo â†’ atlas; direct is
          source â†’ atlas. The 150k transfer is 0.0140, above the best bake (0.0031). xatlas is
          nearly all transfer error; the hybrid adds 0.0096 of bake.
        </figcaption>
      </figure>

      <div class="table-scroll">
      <table class="data baseline-table wide">
        <tr><th>case</th><th>transfer</th><th>bake</th><th>direct</th><th>direct PSNR</th><th>direct p95</th></tr>
        <tr><td>150k hybrid</td><td class="num">0.01396</td><td class="num">0.00963</td>
          <td class="num">0.01935</td><td class="num">33.23 dB</td><td class="num">0.0717</td></tr>
        <tr><td>150k xatlas</td><td class="num">0.01396</td><td class="num ok">0.00307</td>
          <td class="num ok">0.01475</td><td class="num ok">36.50 dB</td><td class="num">0.0564</td></tr>
        <tr><td>150k six-chart</td><td class="num">0.01396</td><td class="num">0.01620</td>
          <td class="num">0.02381</td><td class="num">30.58 dB</td><td class="num">0.0991</td></tr>
        <tr><td>10k hybrid</td><td class="num">0.02765</td><td class="num">0.01353</td>
          <td class="num">0.03184</td><td class="num">30.47 dB</td><td class="num">0.1257</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:18px">
        <strong>What this changes.</strong> The atlas bake is small; the retopo colour transfer is
        not. At 150k the transfer alone (0.0140) exceeds the hybrid's bake (0.0096), and xatlas â€”
        the best atlas â€” is almost entirely transfer error. The first vertex control did not fix
        that: 8-bit linear COLOR_0 added 0.019 of quantization, so its direct Î”E is 0.0328, worse
        than the atlas's 0.0194. The corrected control uses surface-barycentric transfer and 16-bit
        colour: 0.0091 direct at 3.3 MB, the best of any representation. The atlas is not adding
        detail beyond the colours it was baked from; it is adding bake error. The vertex control was
        adding quantization error â€” both are fixable, and the 16-bit barycentric version is the
        quality ceiling.
      </div>

      <div class="callout" style="margin-top:14px">
        <strong>Rebake check.</strong> Re-baking the hybrid through the same UV layout with
        barycentric colours improves direct Î”E 0.0226 â†’ 0.0186 and SSIM 0.9798 â†’ 0.9871, but LPIPS
        stays 0.0160 and the bake still adds ~0.0096. The atlas cannot reach the 16-bit vertex
        control's 0.0091 because the bake is a second lossy step. Even a 2K WebP + Draco rebake
        (0.65 MB) lands at 0.9873 / 0.0161, not at 0.9919 / 0.0116. That is the cleanest statement
        of what the atlas is: a compressed, paintable approximation, not the quality ceiling.
      </div>

      <div class="callout" style="margin-top:14px">
        <strong>What the tables mean.</strong> The Î”E numbers elsewhere on this page are
        retopo-relative bake error. The source-relative numbers here are the honest ones: transfer +
        bake + interaction. The SSIM/LPIPS numbers are source-relative renders. The vertex control
        removes the bake but not the transfer; no representation can beat the retopo it is built on.
      </div>

      <h3 style="margin:36px 0 6px;font-size:1.35rem;font-weight:500">Compression changes the byte answer</h3>
      <p style="color:var(--muted);font-size:.9rem;line-height:1.7;max-width:80ch;margin:0 0 16px">
        The vertex-colour comparison was run on raw GLBs. With standard texture and geometry
        compression the atlas wins on bytes again. WebP90 (a standard glTF texture format) plus Draco
        (standard mesh compression) at 2K is visually tied to the 4K PNG atlas and 13.6Ã— smaller.
      </p>

      <figure style="margin:0 0 20px;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_COMPRESS__" alt="SSIM and LPIPS versus GLB size for compressed atlas variants"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Left is cheaper; up is better.</strong>
          Circles are atlas variants, diamonds the vertex controls. The compressed atlas sits left of
          the vertex control at the same perceptual quality; the 10k packed point is 0.10 MB.
        </figcaption>
      </figure>

      <div class="table-scroll">
      <table class="data baseline-table wide">
        <tr><th>variant</th><th>MB</th><th>SSIM</th><th>LPIPS</th><th>vs uncompressed</th><th>note</th></tr>
        <tr><td>hippo 150k, 4K PNG</td><td class="num">8.71</td><td class="num">0.9798</td>
          <td class="num">0.0151</td><td class="num">â€”</td><td>original</td></tr>
        <tr><td>150k, 4K WebP90</td><td class="num">4.21</td><td class="num">0.9795</td>
          <td class="num">0.0152</td><td class="num">0.9994</td><td>texture only</td></tr>
        <tr><td>150k, 4K PNG + Draco</td><td class="num">5.52</td><td class="num">0.9797</td>
          <td class="num">0.0151</td><td class="num">0.9998</td><td>geometry only</td></tr>
        <tr><td>150k, 2K PNG</td><td class="num">7.32</td><td class="num">0.9805</td>
          <td class="num">0.0150</td><td class="num">0.9995</td><td>4K is oversampled</td></tr>
        <tr><td class="ok">150k, 2K WebP90 + Draco</td><td class="num ok">0.64</td>
          <td class="num ok">0.9799</td><td class="num ok">0.0154</td><td class="num">0.9987</td>
          <td>packed point</td></tr>
        <tr><td>150k, 1K WebP90 + Draco</td><td class="num">0.49</td><td class="num">0.9793</td>
          <td class="num">0.0161</td><td class="num">0.9968</td><td>near-tie</td></tr>
        <tr><td>150k, 512 WebP90 + Draco</td><td class="num">0.42</td><td class="num">0.9769</td>
          <td class="num">0.0201</td><td class="num">0.9940</td><td>visible softness</td></tr>
        <tr><td>hippo 10k, 2K PNG</td><td class="num">1.25</td><td class="num">0.9482</td>
          <td class="num">0.0559</td><td class="num">â€”</td><td>original</td></tr>
        <tr><td class="ok">10k, 1K WebP90 + Draco</td><td class="num ok">0.10</td>
          <td class="num ok">0.9474</td><td class="num ok">0.0553</td><td class="num">0.9978</td>
          <td>packed point</td></tr>
        <tr><td>cabinet, 4K PNG</td><td class="num">7.47</td><td class="num">0.9879</td>
          <td class="num">0.0150</td><td class="num">â€”</td><td>original</td></tr>
        <tr><td class="ok">cabinet, 2K WebP90 + Draco</td><td class="num ok">0.59</td>
          <td class="num ok">0.9868</td><td class="num ok">0.0161</td><td class="num">0.9979</td>
          <td>packed point</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:18px">
        <strong>The fair byte comparison.</strong> At 150k: packed atlas 0.64 MB vs vertex 3.00 MB,
        at SSIM 0.9799 / LPIPS 0.0154 vs 0.9806 / 0.0135. At 10k: 0.10 MB vs 0.20 MB, at
        0.9474 / 0.0553 vs 0.9480 / 0.0590. Cabinet: 0.59 MB vs 3.00 MB. The atlas is the byte
        winner once compressed. It is not the quality winner: the 16-bit barycentric vertex is
        0.9919 / 0.0116 at 3.3 MB. The real front is packed atlas 0.64 MB / 0.9799, or vertex16
        3.3 MB / 0.9919.
      </div>

      <div class="callout" style="margin-top:14px">
        <strong>Caveats.</strong> Draco needs a decoder and WebP needs <span class="mono">EXT_texture_webp</span>;
        both are standard glTF extensions and Blender imports them, but they are not free in every
        engine. WebP is CPU-decoded, not GPU-compressed, so GPU memory is 4â€“8Ã— the file size; KTX2/BC7
        would fix that and was not tested (no <span class="mono">toktx</span>). Mip-aware bake and
        chart-mask dilation are still open; the 512 point shows the softness floor.
      </div>

      <h3 style="margin:36px 0 6px;font-size:1.35rem;font-weight:500">Still open from the review</h3>
      <div class="table-scroll" style="margin-top:12px">
      <table class="data baseline-table wide">
        <tr><th>control</th><th>status</th><th>note</th></tr>
        <tr><td>Vertex colour 8/16-bit + wedge</td><td style="color:var(--gold2)">done</td>
          <td>8-bit 3.0 MB direct 0.0328; 16-bit bary 3.3 MB direct 0.0091; packed atlas 0.64 MB</td></tr>
        <tr><td>Budget-matched bytes Pareto</td><td style="color:var(--gold2)">done</td>
          <td>raw 150k vertex wins; compressed atlas wins (0.64 vs 3.0 MB) at tied quality</td></tr>
        <tr><td>Reference decomposition</td><td style="color:var(--gold2)">done</td>
          <td>sourceâ†’retopo 0.0140 (150k) / 0.0276 (10k); best bake 0.0031; direct 0.0148â€“0.0318</td></tr>
        <tr><td>SOTA seam baselines</td><td style="color:var(--muted)">open</td>
          <td>OptCuts/Autocuts/Seamster/UVAtlas/PartUV not run; xatlas is a packer, not seam SOTA</td></tr>
        <tr><td>Decimator + colour-transfer ablation</td><td style="color:var(--gold2)">done</td>
          <td>bary transfer 0.0140â†’0; QEM improves Î”E but worsens SSIM/LPIPS; voxel retopo stays</td></tr>
        <tr><td>Isochroma ablations</td><td style="color:var(--muted)">open</td>
          <td>Body map fixed 192Â²; 2K run is 0.0091 vs 512Â² 0.0051; sweep not done</td></tr>
        <tr><td>Method 02 50k/1K point</td><td style="color:var(--muted)">not measured</td>
          <td>Joint geometry/UV/texture search is still a design document</td></tr>
        <tr><td>Standard compression</td><td style="color:var(--gold2)">done</td>
          <td>WebP90 + Draco: 0.64 MB at 150k, 0.10 MB at 10k, 0.59 MB cabinet; 0 errors / 0 warnings;
            KTX2/BC7 not tested</td></tr>
        <tr><td>Mip/dilation correctness</td><td style="color:var(--muted)">open</td>
          <td>Chart-mask dilation, mip-aware bake, engine mip test not done</td></tr>
        <tr><td>PBR / normals / de-lighting</td><td style="color:var(--muted)">open</td>
          <td>Diffuse is radiance, not albedo; no NORMAL/TANGENT in the GLBs</td></tr>
        <tr><td>Animation / human / engine</td><td style="color:var(--muted)">open</td>
          <td>45Â° twist only; human protocol unrun; no Three.js/Unity/Unreal test</td></tr>
        <tr><td>Held-out assets / error bars / timing</td><td style="color:var(--muted)">open</td>
          <td>Two assets, one seed, one decimator; no per-method timing table</td></tr>
        <tr><td>Data-driven build / run manifest</td><td style="color:var(--muted)">partial</td>
          <td>This control fixes the drift; numbers are still hand-copied into HTML</td></tr>
      </table>
      </div>

      <p class="grave-note">Code: <span class="mono">novel/vcol_glb.py</span>,
        <span class="mono">novel/build_vcol.py</span>, <span class="mono">novel/vcol_eval.py</span>,
        <span class="mono">novel/controls_figures.py</span>. Assets:
        <span class="mono">out/case009/vcol/*.glb</span>; shipped in
        <span class="mono">dist/</span> as the <span class="mono">vertex</span> goal. Site:
        <span class="mono">#controls</span>.</p>
    </div>
  </section>

  <!-- COVERAGE -->
  <section id="coverage">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">27 / COVERAGE</div>
        <div>
          <h2>Did every splat<br>get seen?</h2>
          <p class="sub">A multi-view generator can only reconstruct what the cameras saw. This audit
            gives every surface Gaussian a unique ID, renders it through a depth buffer, and finds
            the ones that never survived a single view. A greedy planner then adds cameras until
            the visible surface is covered.</p>
        </div>
      </div>

      <p style="color:var(--muted);line-height:1.75;font-size:.92rem;max-width:88ch">
        The test asset is the open treasure chest splat: 240,399 high-opacity Gaussians. We collapse
        them to 12 mm surface voxels (32,676 representatives) and keep only voxels that touch
        outside-connected air, so Gaussians buried inside the wood are not counted as missing
        surface. The baseline is the 15-view turntable below â€” the same kind of multi-view set that
        produced the holes in the generated chest.
      </p>

      <figure style="margin:20px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_COV_INITIAL__" alt="Fifteen-view turntable of the chest splat"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">15 views, 57.7% of the visible surface.</strong>
          The outside reads well, but the inside of the lid, the inner back wall and the cavity
          corners are either hidden or seen only at grazing angles. Those are the regions the
          generator has to invent.
        </figcaption>
      </figure>

      <div style="display:grid;grid-template-columns:1fr;gap:26px;margin-top:26px">
        <figure style="background:var(--panel);border:1px solid var(--line);border-radius:16px;
          overflow:hidden">
          <img class="zoom" src="__IMG_COV_CURVE__" alt="Coverage versus number of rendered views"
               style="display:block;width:100%">
          <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
            color:var(--muted);line-height:1.6">
            <strong style="color:var(--text);font-weight:500">The curve has a ceiling.</strong>
            +30 views reach 83.0%; +53 reach 87.3%, which is 95.1% of the reachable surface. The
            older orbit/ring candidate set tops out at 91.9%; the ComfyUI node below adds
            surface-normal and free-space cameras and reaches 100% of the potentially visible
            voxels.
          </figcaption>
        </figure>
        <figure style="background:var(--panel);border:1px solid var(--line);border-radius:16px;
          overflow:hidden;max-width:640px;margin:0 auto">
          <img class="zoom" src="__IMG_COV_CAM__" alt="Top view of initial and planned camera positions"
               style="display:block;width:100%">
          <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
            color:var(--muted);line-height:1.6">
            <strong style="color:var(--text);font-weight:500">Where the new cameras go.</strong>
            Gold are the 15 initial turntable views; cyan are the 53 planned views. The planner
            places cameras inside the chest footprint and at oblique angles aimed at uncovered
            surface points.
          </figcaption>
        </figure>
      </div>

      <figure style="margin:26px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_COV_OVER__" alt="Ghosted chest with never-seen surface in red"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">90% see-through, failures in red.</strong>
          The left panel is the normal render. The next two show the same camera with the model at
          10% opacity and every never-seen surface sample in red. Left: 15 views. Right: 68 views.
          The red patches are where the multi-view set has no information.
        </figcaption>
      </figure>

      <figure style="margin:26px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_COV_CUT__" alt="Rendered cutaway and never-seen surface samples before and after planning"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Rendered cut, then the failures.</strong>
          The left panel is the rendered chest with the near half cut away. The next two use the
          same camera and cut; red samples were never seen by any view. Left: 15 views. Right: 68
          views. The remaining red is the inner back/bottom of the chest, not a display artifact.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:22px">
      <table class="data baseline-table wide">
        <tr><th>views</th><th>coverage of potentially visible surface</th><th>what changed</th></tr>
        <tr><td>15</td><td class="num">57.7%</td><td>5 Ã— 3 turntable baseline</td></tr>
        <tr><td>45</td><td class="num">83.0%</td><td>+30 greedy views; 90.4% of reachable</td></tr>
        <tr><td>68</td><td class="num ok">87.3%</td><td>+53 greedy views; 95.1% of reachable; target met</td></tr>
        <tr><td class="ok">17 Â· ComfyUI node</td><td class="num ok">97.2%</td>
          <td>surface-normal + free-space cameras; 100% of visible voxels</td></tr>
        <tr><td class="ok">6 Â· greedy Â· dist 1.0</td><td class="num ok">96.1%</td>
          <td>no baseline; next-best-view</td></tr>
        <tr><td class="ok">6 Â· smart Ã—10 Â· dist 1.0</td><td class="num ok">96.5%</td>
          <td>best randomized group; range 94.5â€“96.5%</td></tr>
        <tr><td>6 Â· uniform random Â· dist 0.7</td><td class="num bad">73â€“78%</td>
          <td>random placement alone is weak</td></tr>
        <tr><td>332 candidates</td><td class="num">91.9%</td><td>older orbit/ring candidate ceiling</td></tr>
        <tr><td>buried</td><td class="num bad">8.1%</td><td>old candidate set only; not a physical limit</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:18px">
        <strong>So: yes, this is verifiable â€” but â€œall Gaussiansâ€ is the wrong target.</strong>
        The older orbit/ring candidate set misses about 8% and tops out at 91.9%. That was a
        candidate-set limit, not a physical one: the ComfyUI node adds surface-normal and
        free-space cameras and reaches <strong>100% of the potentially visible voxels</strong> on
        the chest in 17 views. The useful target is still the visible surface, not buried/back-facing
        Gaussians.
      </div>

      <div class="callout" style="margin-top:14px">
        <strong>How the planner works.</strong> Candidate cameras come from three sources: an
        exterior orbit (24 azimuths Ã— 6 elevations), surface-targeted rings around each uncovered
        cluster, and free-space positions inside the chest aimed at the nearest uncovered voxel.
        Every candidate is rendered once through the ID buffer; a greedy set cover then picks the
        camera with the largest number of previously unseen voxels. The loop stops at 95% of the
        candidate-reachable surface, when the gain falls below a threshold, or when the candidate
        list is exhausted.
      </div>

      <div class="callout" style="margin-top:14px">
        <strong>ComfyUI node.</strong> The same audit is packaged as
        <span class="mono">JarJar: Splat Coverage Views</span> in
        <a href="https://github.com/MeesaJarJar/ComfyUI-MeesaJarJar" style="color:var(--gold2)">ComfyUI-MeesaJarJar</a>.
        Drop in a splat PLY, set <span class="mono">target_coverage=0.95</span>, and connect the
        IMAGE batch to Save Image or the multi-view generator. It renders with ComfyUI's own
        anisotropic splat rasterizer, so the outputs are actual splat views, not point proxies.
      </div>

      <h3 style="margin:32px 0 10px;font-size:1.05rem;letter-spacing:.01em;color:var(--text)">
        Greedy vs smart: where six cameras go</h3>
      <p style="color:var(--muted);font-size:.9rem;line-height:1.7;margin:0 0 16px">
        Neither mode uses a turntable. The node exposes two searches over the same arbitrary camera
        pool. <strong style="color:var(--text);font-weight:500">Greedy</strong> takes the single
        highest-gain camera, adds it, and repeats. <strong style="color:var(--text);font-weight:500">Smart</strong>
        builds ten different groups and keeps the best one.
      </p>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_SMART_RENDERS__"
             alt="Six rendered chest views from greedy and smart camera modes"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Same six-view budget, two searches.</strong>
          Top: greedy next-best-view, <span class="mono">96.1%</span> surface coverage. Bottom: smart
          mode, best of ten randomized groups, <span class="mono">96.5%</span>. Both runs use
          <span class="mono">min_camera_distance = 1.0</span>, <span class="mono">splat_scale = 1.0</span>,
          <span class="mono">sharpen = 2.0</span>. Six coverage-optimal cameras are close-ups: with that
          budget the planner spends views on surface area, not on beauty framing. Raise
          <span class="mono">min_camera_distance</span> for whole-object views and coverage drops (table
          below).
        </figcaption>
      </figure>

      <figure style="margin:18px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_SMART_GROUPS__"
             alt="Bar chart of coverage for ten randomized smart camera groups of six views"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Ten groups, 6 cameras each, seed 0.</strong>
          Every group is a randomized greedy set: at each step it samples among the ten highest-gain
          candidates, weighted by gain. Scores span <span class="mono">94.5â€“96.5%</span>; group 4 wins
          and is the set rendered above (group 6 ties it at 96.5%; group 4 is scanned first). Greedy's
          <span class="mono">96.1%</span> sits inside this spread, so best-of-10 buys
          <span class="mono">+0.4 pt</span> here: smart is a stochastic refinement of greedy, not a
          different regime. Uniform random placement only reaches <span class="mono">73â€“78%</span> â€”
          random cameras duplicate viewpoints instead of closing gaps.
        </figcaption>
      </figure>

      <div class="callout" style="margin-top:18px">
        <strong>What smart mode actually randomizes.</strong> The candidate pool is fixed
        (exterior orbit, surface-normal views, cluster rings, free-space interior cameras). Each
        group starts with nothing covered and, for each of the <span class="mono">max_views</span>
        slots, samples among the top ten remaining-gain candidates with probability proportional to
        gain. The group is scored by the union of its cameras' visible surface voxels; the highest
        score wins. So the randomness explores whole camera sets, while every set stays
        coverage-driven. <span class="mono">seed</span> makes the search reproducible, and
        <span class="mono">smart_groups</span> trades time for quality.

        <table class="data baseline-table" style="margin-top:12px">
          <tr><th>greedy, 6 views Â· min_camera_distance</th><th>0.7</th><th>1.0</th>
            <th>1.6</th><th>2.2</th></tr>
          <tr><td>coverage of visible surface</td><td class="num ok">96.4%</td>
            <td class="num ok">96.1%</td><td class="num">83.7%</td>
            <td class="num bad">71.9%</td></tr>
        </table>
        Six cameras can have coverage or whole-object framing, not both. At
        <span class="mono">1.6</span> the views look like product shots and coverage falls to 83.7%;
        at <span class="mono">2.2</span> it is 71.9%. The 95%+ six-view results are macro views.
        More views at a larger distance is the way to get both.
      </div>

      <h3 style="margin:34px 0 10px;font-size:1.05rem;letter-spacing:.01em;color:var(--text)">
        Beyond coverage: cut, backfill, replace</h3>
      <p style="color:var(--muted);font-size:.9rem;line-height:1.7;margin:0 0 16px">
        Coverage answers â€œwhat was never seen.â€ The harder question is what to do
        about a <em>bad</em> part. The gaussian editor treats a splat as primitive
        surgery, not a mesh: paint the part, lift the mask into 3D, cut it with a
        collar, rebuild the hole with a gaussian skin graft, and attach a generated
        replacement.
      </p>

      <table style="width:100%;border-collapse:collapse;margin:0 0 8px">
        <tr>
          <td style="width:50%;padding:0 6px 0 0;vertical-align:top">
            <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
              border-radius:14px;overflow:hidden">
              <img class="zoom" src="__IMG_REGION_BEFORE__" alt="Chest front bail handle before replacement"
                   style="display:block;width:100%">
              <figcaption style="padding:10px 14px;font-size:.78rem;color:var(--muted)">
                Before: the original bail handle and its plate.
              </figcaption>
            </figure>
          </td>
          <td style="width:50%;padding:0 0 0 6px;vertical-align:top">
            <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
              border-radius:14px;overflow:hidden">
              <img class="zoom" src="__IMG_REGION_AFTER__" alt="Chest front with the generated replacement handle"
                   style="display:block;width:100%">
              <figcaption style="padding:10px 14px;font-size:.78rem;color:var(--muted)">
                After: a Flux 2 drop pull with a solid backplate; the wood stays.
              </figcaption>
            </figure>
          </td>
        </tr>
      </table>

      <figure style="margin:18px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <table style="width:100%;border-collapse:collapse">
          <tr>
            <td style="width:46%;vertical-align:middle;padding:18px">
              <img class="zoom" src="__IMG_REGION_PART__" alt="Generated isolated brass bail handle on white"
                   style="display:block;width:100%">
              <div style="font-size:.76rem;color:var(--muted);margin-top:8px;text-align:center">
                Prompt â†’ part image, 1024Â², 4 steps.
              </div>
            </td>
            <td style="vertical-align:middle;padding:0 18px 18px 0">
              <img class="zoom" src="__IMG_REGION_35__" alt="Fitted replacement handle at 35 degrees"
                   style="display:block;width:100%;border-radius:10px">
              <div style="font-size:.76rem;color:var(--muted);margin-top:8px">
                35Â° view after fit: horizontal, seated on the panel, old loop gone.
              </div>
            </td>
          </tr>
        </table>
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">One graph, no manual part handling.</strong>
          Flux 2 Klein 4B â†’ BiRefNet â†’ TripoSplat (64,800 gaussians) â†’ silhouette fit â†’
          save. <span class="mono">protrusion</span> peels the metal and leaves the wood;
          the solid backplate covers the small hole (IoU <span class="mono">0.81</span>).
          End-to-end: <span class="mono">77.3 s</span> cold, <span class="mono">325,169</span>
          final gaussians, fit in <span class="mono">0.4 s</span>.
        </figcaption>
      </figure>

      <div class="callout" style="margin-top:18px">
        <strong>What is gaussian-native here.</strong> Selection is depth-tested front
        splats plus anisotropic 3D growth with colour affinity. The cut keeps a frozen
        collar. Backfill is a feathered graft of collar-shaped gaussians on a fitted
        plane, coloured from an inpainted plate. Attachment maps the TripoSplat frame
        (<span class="mono">+x</span> front, <span class="mono">+y</span> up,
        <span class="mono">+z</span> width) onto the hole normal, anchors scale on the
        hole extents, and searches silhouette IoU. None of it needs a UV atlas or a mesh.
      </div>

      <div class="table-scroll" style="margin-top:16px">
        <table class="data baseline-table wide">
          <tr><th>operation</th><th>measurement</th><th>result</th></tr>
          <tr><td>region select</td><td>262k splats, 768Â²</td><td class="num ok">0.4â€“0.5 s</td></tr>
          <tr><td>hole backfill</td><td>graft alpha coverage</td><td class="num ok">1.000</td></tr>
          <tr><td>region retexture</td><td>PSNR vs channel-rolled targets</td><td class="num ok">23.08 dB</td></tr>
          <tr><td>texel split</td><td>4,050 â†’ 29,908 children</td><td class="num ok">7.38Ã— density</td></tr>
          <tr><td>arbitrary-view bake</td><td>262k Ã— 8 views, PSNR</td><td class="num ok">0.55 s Â· 26.09 dB</td></tr>
          <tr><td>prompt replacement</td><td>Flux 2 + TripoSplat + fit</td><td class="num ok">77.3 s Â· IoU 0.81</td></tr>
        </table>
      </div>

      <div class="callout" style="margin-top:16px">
        <strong>Failures worth keeping.</strong> The first demo looked smudged
        because the cut removed the wood, not just the handle. <span class="mono">protrusion</span>
        peels only the proud hardware and keeps the wood; a solid backplate then
        covers the small hole. A prompt for â€œornate brass handleâ€ alone produced a
        wall plate; â€œisolated, front view, solid backplateâ€ fixed it. SD1.5 asked to
        remove a handle invents a new hasp instead of bare wood, so a generative
        plate still beats the heuristic graft. Local differentiable fitting reaches
        <span class="mono">46.5 dB</span> on the fit view but only
        <span class="mono">35.8 dB</span> held out: it repairs the image, not the
        per-splat parameters.
      </div>

      <p class="grave-note">Code: <span class="mono">novel/splat_render.py</span> (ID-buffer point
        rasterizer), <span class="mono">novel/splat_coverage.py</span> (audit + greedy planner),
        <span class="mono">novel/splat_coverage_figures.py</span>,
        <span class="mono">novel/splat_coverage_overlay.py</span> (ghost overlay),
        <span class="mono">novel/splat_cutaway.py</span> (rendered cut). Committed result:
        <span class="mono">splat/chest_coverage.json</span> with per-view
        <span class="mono">eye</span>/<span class="mono">target</span> poses; usage in
        <span class="mono">splat/README.md</span>. Run:
        <span class="mono">python novel/splat_coverage.py --input chest.ply --max-new 60</span>.
        Site: <span class="mono">#coverage</span>.</p>
    </div>
  </section>

  <!-- SUMMARY -->
  <section id="summary">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">28 / SUMMARY</div>
        <div>
          <h2>The portfolio,<br>one trade-off.</h2>
          <p class="sub">The lab's result is not one unwrapper. It is a map of which method wins
            which goal, and a short list of what is still worth doing.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_SUM_WINNERS__" alt="The four winning assets"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The atlas portfolio, one per goal.</strong>
          Cabinet paintball for hard-surface colour, hybrid 64 for organic colour and perception,
          conformal for the cleanest/smallest atlas, Reeb for named anatomical charts.
        </figcaption>
      </figure>

      <div class="table-scroll" style="margin-top:24px">
      <table class="data baseline-table wide">
        <tr><th>goal</th><th>asset</th><th>Î”E</th><th>PSNR</th><th>charts</th><th>seam</th><th>size</th></tr>
        <tr><td>cabinet, 150k</td><td>00009 paintball</td><td class="num ok">0.00324</td>
          <td class="num ok">45.91 dB</td><td class="num">27</td><td class="num ok">0.39%</td>
          <td class="num">7.1 MB</td></tr>
        <tr><td>cabinet, 10k</td><td>HideTree 2K</td><td class="num">0.0058</td>
          <td class="num">38.5 dB</td><td class="num">â€”</td><td class="num">â€”</td>
          <td class="num ok">1.1 MB</td></tr>
        <tr><td>hippogriff, 10k</td><td style="color:var(--gold2)">hybrid 64 @2K</td>
          <td class="num">0.01353</td><td class="num">33.48 dB</td><td class="num">88</td>
          <td class="num">11.80%</td><td class="num ok">1.3 MB</td></tr>
        <tr><td>hippogriff, max colour</td><td style="color:var(--gold2)">xatlas</td>
          <td class="num ok">0.00307</td><td class="num ok">48.38 dB</td><td class="num">2,382</td>
          <td class="num">10.30%</td><td class="num">8.6 MB</td></tr>
        <tr><td>hippogriff, colour</td><td style="color:var(--gold2)">hybrid + MaxRects</td>
          <td class="num ok">0.00963</td><td class="num ok">35.71 dB</td><td class="num">334</td>
          <td class="num">5.24%</td><td class="num">8.7 MB</td></tr>
        <tr><td>hippogriff, compact</td><td>hybrid + JPEG90</td><td class="num">0.01202</td>
          <td class="num">35.66 dB</td><td class="num">334</td><td class="num">5.24%</td>
          <td class="num ok">4.9 MB</td></tr>
        <tr><td>hippogriff, bytes</td><td style="color:var(--gold2)">vertex 8-bit</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">0</td><td class="num">0</td>
          <td class="num ok">3.0 MB</td></tr>
        <tr><td>hippogriff, clean</td><td>conformal + repair</td><td class="num">0.0170</td>
          <td class="num">31.0 dB</td><td class="num ok">14</td><td class="num ok">1.19%</td>
          <td class="num ok">5.8 MB</td></tr>
        <tr><td>hippogriff, 6-chart</td><td style="color:var(--gold2)">LDP eq</td>
          <td class="num ok">0.01620</td><td class="num">31.46 dB</td><td class="num ok">6</td>
          <td class="num">3.91%</td><td class="num">6.0 MB</td></tr>
        <tr><td>hippogriff, readable</td><td>Reeb anatomy</td><td class="num">0.01795</td>
          <td class="num">30.8 dB</td><td class="num ok">15</td><td class="num ok">1.11%</td>
          <td class="num">6.4 MB</td></tr>
        <tr><td>512Â², tiny</td><td>Isochroma</td><td class="num ok">0.0051</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">â€”</td>
          <td class="num ok">97 KB</td></tr>
      </table>
      </div>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_SUM_TRADEOFF__" alt="Delta E versus seam length for the whole lab"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The map.</strong> Bubble area is chart
          count. The cabinet sits in the colour corner; the hybrid is the organic knee; conformal,
          Reeb and DustOff occupy the clean corner; the old portfolio is up and to the right,
          fragmented.
        </figcaption>
      </figure>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">Choose by goal</h3>
      <p style="color:var(--muted);font-size:.9rem;line-height:1.7;max-width:80ch;margin:0 0 14px">
        The same manifest <span class="mono">choose.py</span> reads. Pick an asset, budget and goal;
        the card shows the shipped file, its method and its source-relative numbers where available.
        Download links are relative to this page (<span class="mono">dist/</span>).
      </p>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;
        background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px">
        <label style="font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)">
          asset
          <select id="ch-asset" style="display:block;width:100%;margin-top:6px;padding:8px;
            background:var(--bg);color:var(--text);border:1px solid var(--line);
            border-radius:8px;font:inherit"></select>
        </label>
        <label style="font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)">
          budget
          <select id="ch-budget" style="display:block;width:100%;margin-top:6px;padding:8px;
            background:var(--bg);color:var(--text);border:1px solid var(--line);
            border-radius:8px;font:inherit"></select>
        </label>
        <label style="font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)">
          goal
          <select id="ch-goal" style="display:block;width:100%;margin-top:6px;padding:8px;
            background:var(--bg);color:var(--text);border:1px solid var(--line);
            border-radius:8px;font:inherit"></select>
        </label>
      </div>
      <div id="chooser-result" style="margin-top:14px"></div>
      <script type="application/json" id="asset-data">__MANIFEST_JSON__</script>
      <script>
      (function () {
        const data = Object.values(JSON.parse(document.getElementById("asset-data").textContent));
        const sel = {
          asset: document.getElementById("ch-asset"),
          budget: document.getElementById("ch-budget"),
          goal: document.getElementById("ch-goal")
        };
        const state = { asset: "hippogriff", budget: "150k", goal: "packed" };
        const out = document.getElementById("chooser-result");
        function uniq(key) { return [...new Set(data.map(d => d[key]))].sort(); }
        function fill(key) {
          const values = uniq(key);
          sel[key].innerHTML = values.map(v =>
            `<option value="${v}"${v === state[key] ? " selected" : ""}>${v}</option>`).join("");
        }
        function render() {
          const rows = data.filter(d => d.asset === state.asset &&
            d.budget === state.budget && d.goal === state.goal);
          if (!rows.length) {
            out.innerHTML = `<div class="callout" style="margin:0">No shipped asset for that
              combination. Try another goal.</div>`;
            return;
          }
          const d = rows[0];
          const de = d.de == null ? "â€”" : d.de.toFixed(5);
          const ps = d.psnr == null ? "â€”" : d.psnr.toFixed(2) + " dB";
          out.innerHTML = `<div style="background:var(--panel);border:1px solid var(--line);
            border-radius:14px;padding:16px 18px">
            <div style="display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;
              align-items:baseline">
              <div><span style="color:var(--gold2);font-size:.72rem;letter-spacing:.08em;
                text-transform:uppercase">${d.goal}</span>
                <div style="font-size:1.05rem;margin-top:2px">${d.method}</div></div>
              <div style="color:var(--muted);font-size:.82rem">${d.mb.toFixed(2)} MB Â· Î”E ${de} Â·
                ${ps} Â· ${d.charts ?? 0} charts Â· seam ${d.seam == null ? "â€”" : d.seam + "%"}</div>
            </div>
            <p style="color:var(--muted);font-size:.85rem;line-height:1.6;margin:10px 0 8px">
              ${d.note || ""}</p>
            <a href="dist/${d.file}" download style="color:var(--gold2);font-size:.82rem">
              ${d.file} â†“</a>
          </div>`;
        }
        for (const key of Object.keys(sel)) {
          fill(key);
          sel[key].addEventListener("change", e => {
            state[key] = e.target.value;
            if (key === "asset") {
              const budgets = [...new Set(data.filter(d => d.asset === state.asset)
                .map(d => d.budget))].sort();
              if (!budgets.includes(state.budget)) state.budget = budgets[0];
              fill("budget");
            }
            render();
          });
        }
        render();
      })();
      </script>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">The six lessons</h3>
      <div class="decisions">
        <div class="decision">
          <span class="badge gold">01 Â· Measure</span>
          <h4>Î”E is blind to seams</h4>
          <p>The portfolio scored 0.0131 with 8,991 islands and 7.79% seam. The hybrid scores 0.0104
            with 1,668 islands, 5.24% seam, and wins SSIM 0.980 / LPIPS 0.015. The centroid metric
            never sampled the edges.</p>
        </div>
        <div class="decision">
          <span class="badge gold">02 Â· Structure</span>
          <h4>Fragmentation can be the mechanism</h4>
          <p>DustOff proved the 0.0131 cannot be cleaned: absorbing lands on conformal, stitching
            recreates the 6â€“43% overlap that repair removed. The islands were the price of the
            colour, not debris around it.</p>
        </div>
        <div class="decision">
          <span class="badge gold">03 Â· Construct</span>
          <h4>Visibility is the paintball guarantee</h4>
          <p>A visible face is a height field, so its camera projection is injective. Split the raw
            camera regions, keep the visible faces as charts, give the occluded remainder to
            conformal: no repair, no dust.</p>
        </div>
        <div class="decision">
          <span class="badge gold">04 Â· Choose</span>
          <h4>No single winner</h4>
          <p>Hybrid for colour, conformal for seam/size, Reeb for names. The cabinet and hippogriff
            rank methods differently, and the cabinet's winner flips between two reconstructions of
            the same scene.</p>
        </div>
        <div class="decision">
          <span class="badge gold">05 Â· Baseline</span>
          <h4>xatlas wins colour</h4>
          <p>The standard baseline beats the lab's colour on both assets: 0.00307 vs 0.00963 on
            the hippogriff, 0.00266 vs 0.00324 on the cabinet. The lab's value is the structure /
            clean / readable trade-off, not the lowest Î”E.</p>
        </div>
        <div class="decision">
          <span class="badge gold">06 Â· Encode</span>
          <h4>The atlas trades quality for bytes</h4>
          <p>Packed atlas 0.64 MB at SSIM 0.9799; 16-bit barycentric vertex 3.3 MB at 0.9919.
            The atlas wins bytes, the vertex16 wins quality. The 8-bit vertex was encoding-limited,
            not representation-limited.</p>
        </div>
      </div>

      <figure style="margin:24px 0 0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_SUM_ROADMAP__" alt="Six moves roadmap"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">Six moves.</strong> Two are cheap, one
          is the method gamble, two are polish, one is shipping. The 10k budget and the cabinet eye
          test close the original brief; chart fusion is the last structural bet.
        </figcaption>
      </figure>

      <h3 style="margin:38px 0 6px;font-size:1.35rem;font-weight:500">Development log</h3>
      <div class="table-scroll" style="margin-top:12px">
      <table class="data baseline-table wide">
        <tr><th>move</th><th>status</th><th>result</th></tr>
        <tr><td>10k hybrid at 2K</td><td style="color:var(--gold2)">done</td>
          <td>88 charts Â· Î”E 0.01353 Â· 33.48 dB Â· 1.3 MB</td></tr>
        <tr><td>Cabinet eye test</td><td style="color:var(--gold2)">done</td>
          <td>paintball 0.9879 / 0.0150; 00008 portfolio 0.9847 / 0.0183</td></tr>
        <tr><td>Chart fusion</td><td style="color:#b5544a">negative</td>
          <td>980 merges accepted, 688 charts, but chained transforms drift; Î”E 0.156 and pack collapse</td></tr>
        <tr><td>Seam tax at 64</td><td style="color:var(--muted)">no effect</td>
          <td>5.24% â†’ 5.29%; the seams live in the conformal backfill, not the camera boundaries</td></tr>
        <tr><td>Atlas packing</td><td style="color:var(--gold2)">done</td>
          <td>MaxRects: UV coverage 26.8 â†’ 46.6%, Î”E 0.01037 â†’ 0.00963, 8.7 MB</td></tr>
        <tr><td>xatlas baseline</td><td style="color:var(--gold2)">done</td>
          <td>hippo 0.00307 / 48.38 dB, cabinet 0.00266 / 46.17 dB; 2,382 / 1,986 charts</td></tr>
        <tr><td>Boundary metric</td><td style="color:var(--gold2)">done</td>
          <td>xatlas lowest at edges too; hybrid 0.01596, conformal 0.02108 near-edge</td></tr>
        <tr><td>Camera curve</td><td style="color:var(--gold2)">done</td>
          <td>8 â†’ 128; Î”E bottoms at 96 (0.01019), 128 worse; chart count flat</td></tr>
        <tr><td>Reeb backfill</td><td style="color:#b5544a">negative</td>
          <td>seam 5.24 â†’ 4.97%, Î”E 0.01037 â†’ 0.01282</td></tr>
        <tr><td>Inside-out panorama</td><td style="color:#b5544a">specialist</td>
          <td>1 chart on sphere/box; 96.6/97.5% overlap on hippo/cabinet; multi 8 20.5%</td></tr>
        <tr><td>Layered depth</td><td style="color:var(--gold2)">win</td>
          <td>6 charts Â· 187 islands Â· 3.91% seam Â· Î”E 0.01620; box cube 6 charts / 0% overlap</td></tr>
        <tr><td>Vertex colour control</td><td style="color:var(--gold2)">done</td>
          <td>3.0 MB at 150k, 0.20 MB at 10k; atlas is a re-encoding; SSIM tied or better</td></tr>
        <tr><td>Bytes front</td><td style="color:var(--gold2)">done</td>
          <td>raw vertex wins; compressed atlas 0.64 vs 3.0 MB at tied quality</td></tr>
        <tr><td>Compression</td><td style="color:var(--gold2)">done</td>
          <td>WebP90 + Draco: 0.64 MB 150k, 0.10 MB 10k, 0.59 MB cabinet; tied SSIM/LPIPS</td></tr>
        <tr><td>Deformation</td><td style="color:var(--gold2)">done</td>
          <td>45Â° twist, no visible tearing at this angle; not a rig</td></tr>
        <tr><td>Human study</td><td style="color:var(--muted)">protocol</td>
          <td>blinded Aâ€“D sheet + votes.csv; not run</td></tr>
        <tr><td>Splat front-end</td><td style="color:#b5544a">blocked</td>
          <td>no PLY/SPZ or CUDA; surveyed only</td></tr>
        <tr><td>Ship</td><td style="color:var(--gold2)">done</td>
          <td>18 assets + JPEG compact + vertex + vertex16 + packed + <span class="mono">choose.py</span>; validator 0 errors / 0 warnings</td></tr>
      </table>
      </div>

      <div class="callout warn" style="margin-top:20px">
        <strong>Stop list.</strong> No more portfolio tuning â€” fragmentation is the mechanism. No
        more cameras beyond 96 â€” 128 is worse and the chart count is flat. No more cabinet method
        search â€” paintball is 0.00324 / 45.91 dB with 27 charts; xatlas wins 0.0006 Î”E with 73Ã—
        the charts. No splat front-end without a real splat file and CUDA.
      </div>

      <div class="callout" style="margin-top:14px">
        <strong>Bottom line.</strong> Atlas colour is solved by xatlas. Raw, the 8-bit vertex control
        is 3â€“6Ã— smaller but encoding-limited; the 16-bit barycentric control is the quality winner
        (0.0091 direct, SSIM 0.9919) at 3.3 MB. Compressed, the atlas wins bytes â€” 0.64 MB vs 3.0 MB
        at 150k â€” at SSIM 0.9799, so it trades quality for bytes, not detail for detail. The lab's
        contribution is the measured trade-off: hybrid + MaxRects balanced, LDP six-chart, conformal
        clean, Reeb readable, paintball cabinet, JPEG compact, WebP + Draco packed, 10k game.
        Remaining: the review's SOTA seams, decimator, Isochroma ablations, Method 02, KTX2/BC7,
        mips, PBR/engine, animation, human study, and the splat front-end.
      </div>

      <p class="grave-note">Visuals: <span class="mono">novel/summary_figures.py</span>. All numbers
        are in the section tables above; the winners are also in the README. Site:
        <span class="mono">#summary</span>.</p>
    </div>
  </section>

  <!-- STATUS -->
  <section id="status">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">29 / STATUS</div>
        <div>
          <h2>The project,<br>closed.</h2>
          <p class="sub">Every thread is shipped, measured, or explicitly blocked. Eighteen assets,
            one decision table, and a clear line between what the lab solved and what it did not.</p>
        </div>
      </div>

      <figure style="margin:0;background:var(--panel);border:1px solid var(--line);
        border-radius:16px;overflow:hidden">
        <img class="zoom" src="__IMG_FINAL__" alt="Final portfolio: cabinet paintball, xatlas, hybrid, LDP, conformal, Reeb"
             style="display:block;width:100%">
        <figcaption style="padding:14px 18px;border-top:1px solid var(--line);font-size:.82rem;
          color:var(--muted);line-height:1.6">
          <strong style="color:var(--text);font-weight:500">The final portfolio.</strong>
          Cabinet paintball, xatlas max colour, hybrid + MaxRects, LDP six-chart, conformal clean,
          Reeb readable. One asset per goal, all shipped.
        </figcaption>
      </figure>

      <h3 style="margin:34px 0 6px;font-size:1.35rem;font-weight:500">What ships</h3>
      <div class="table-scroll" style="margin-top:12px">
      <table class="data baseline-table wide">
        <tr><th>goal</th><th>file</th><th>method</th><th>Î”E</th><th>PSNR</th><th>charts</th><th>seam</th><th>size</th></tr>
        <tr><td>cabinet colour</td><td class="mono">cabinet_150k.glb</td><td>paintball</td>
          <td class="num ok">0.00324</td><td class="num ok">45.91 dB</td><td class="num">27</td>
          <td class="num ok">0.39%</td><td class="num">7.1 MB</td></tr>
        <tr><td>cabinet game</td><td class="mono">cabinet_10k.glb</td><td>HideTree 2K</td>
          <td class="num">0.0058</td><td class="num">38.5 dB</td><td class="num">â€”</td>
          <td class="num">â€”</td><td class="num ok">1.1 MB</td></tr>
        <tr><td>hippo max colour</td><td class="mono">hippo_150k_maxcolour.glb</td><td>xatlas</td>
          <td class="num ok">0.00307</td><td class="num ok">48.38 dB</td><td class="num">2,382</td>
          <td class="num">10.30%</td><td class="num">8.6 MB</td></tr>
        <tr><td>hippo colour</td><td class="mono">hippo_150k_colour.glb</td><td>hybrid + MaxRects</td>
          <td class="num ok">0.00963</td><td class="num ok">35.71 dB</td><td class="num">334</td>
          <td class="num">5.24%</td><td class="num">8.7 MB</td></tr>
        <tr><td>hippo compact</td><td class="mono">hippo_150k_colour_jpeg.glb</td><td>hybrid + JPEG90</td>
          <td class="num">0.01202</td><td class="num">35.66 dB</td><td class="num">334</td>
          <td class="num">5.24%</td><td class="num ok">4.9 MB</td></tr>
        <tr><td>hippo six-chart</td><td class="mono">hippo_150k_sixchart.glb</td><td>LDP</td>
          <td class="num">0.01620</td><td class="num">31.46 dB</td><td class="num ok">6</td>
          <td class="num">3.91%</td><td class="num">6.0 MB</td></tr>
        <tr><td>hippo clean</td><td class="mono">hippo_150k_clean.glb</td><td>conformal</td>
          <td class="num">0.0170</td><td class="num">31.0 dB</td><td class="num ok">14</td>
          <td class="num ok">1.19%</td><td class="num ok">5.8 MB</td></tr>
        <tr><td>hippo readable</td><td class="mono">hippo_150k_readable.glb</td><td>Reeb</td>
          <td class="num">0.01795</td><td class="num">30.8 dB</td><td class="num ok">15</td>
          <td class="num ok">1.11%</td><td class="num">6.4 MB</td></tr>
        <tr><td>hippo game</td><td class="mono">hippo_10k.glb</td><td>hybrid @2K</td>
          <td class="num">0.01353</td><td class="num">33.48 dB</td><td class="num">88</td>
          <td class="num">11.80%</td><td class="num ok">1.3 MB</td></tr>
        <tr><td>hippo vertex</td><td class="mono">hippo_150k_vertex.glb</td><td>COLOR_0 8-bit</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">0</td>
          <td class="num">0</td><td class="num ok">3.0 MB</td></tr>
        <tr><td>hippo vertex16</td><td class="mono">hippo_150k_vertex16.glb</td><td>bary + 16-bit</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">0</td>
          <td class="num">0</td><td class="num ok">3.3 MB</td></tr>
        <tr><td>hippo vertex 10k</td><td class="mono">hippo_10k_vertex.glb</td><td>COLOR_0 8-bit</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">0</td>
          <td class="num">0</td><td class="num ok">0.20 MB</td></tr>
        <tr><td>hippo vertex16 10k</td><td class="mono">hippo_10k_vertex16.glb</td><td>bary + 16-bit</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">0</td>
          <td class="num">0</td><td class="num ok">0.22 MB</td></tr>
        <tr><td>cabinet vertex</td><td class="mono">cabinet_150k_vertex.glb</td><td>COLOR_0</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">0</td>
          <td class="num">0</td><td class="num ok">3.0 MB</td></tr>
        <tr><td>cabinet vertex 10k</td><td class="mono">cabinet_10k_vertex.glb</td><td>COLOR_0</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">0</td>
          <td class="num">0</td><td class="num ok">0.20 MB</td></tr>
        <tr><td>hippo packed</td><td class="mono">hippo_150k_packed.glb</td><td>WebP + Draco @2K</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">334</td>
          <td class="num">5.24%</td><td class="num ok">0.64 MB</td></tr>
        <tr><td>hippo packed 10k</td><td class="mono">hippo_10k_packed.glb</td><td>WebP + Draco @1K</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">88</td>
          <td class="num">11.80%</td><td class="num ok">0.10 MB</td></tr>
        <tr><td>cabinet packed</td><td class="mono">cabinet_150k_packed.glb</td><td>WebP + Draco @2K</td>
          <td class="num">â€”</td><td class="num">â€”</td><td class="num">27</td>
          <td class="num">0.39%</td><td class="num ok">0.59 MB</td></tr>
      </table>
      </div>

      <h3 style="margin:34px 0 6px;font-size:1.35rem;font-weight:500">Thread status</h3>
      <div class="table-scroll" style="margin-top:12px">
      <table class="data baseline-table wide">
        <tr><th>thread</th><th>status</th><th>outcome</th></tr>
        <tr><td>Isochroma + traditional methods</td><td style="color:var(--gold2)">done</td>
          <td>512Â² colour study; HideTree/PartKit/SeamHider/FiveView/Readable/RigidNet compared</td></tr>
        <tr><td>Cabinet 00008 / 00009, 10k / 150k</td><td style="color:var(--gold2)">done</td>
          <td>00009 paintball 0.00324 / 45.91 dB; 10k HideTree 0.0058 / 1.1 MB</td></tr>
        <tr><td>Seam audit + DustOff</td><td style="color:#b5544a">done / negative</td>
          <td>portfolio 8,991 islands / 7.79% seam; absorb lands on conformal; stitch overlaps</td></tr>
        <tr><td>Injective hybrid + MaxRects + JPEG</td><td style="color:var(--gold2)">shipped</td>
          <td>0.00963 / 35.71 / 334 charts; JPEG 4.9 MB at near-identical SSIM/LPIPS</td></tr>
        <tr><td>Eye tests + boundary + camera + deformation</td><td style="color:var(--gold2)">done</td>
          <td>xatlas wins perception; 96 cameras is the knee; 45Â° twist survives</td></tr>
        <tr><td>Reeb anatomy</td><td style="color:var(--gold2)">shipped</td>
          <td>15 named charts, 1.11% seam, Î”E 0.01795</td></tr>
        <tr><td>xatlas baseline</td><td style="color:var(--gold2)">done</td>
          <td>max colour 0.00307 / 48.38; 2,382 charts; the baseline the lab was missing</td></tr>
        <tr><td>Panorama (single / multi)</td><td style="color:#b5544a">specialist</td>
          <td>1 chart on sphere/box; 96.6/97.5% overlap on hippo/cabinet; multi 8 20.5%</td></tr>
        <tr><td>Layered depth panorama</td><td style="color:var(--gold2)">shipped</td>
          <td>6 charts, 187 islands, 3.91% seam, Î”E 0.01620; box cube 6 charts / 0% overlap</td></tr>
        <tr><td>Vertex-colour control</td><td style="color:var(--gold2)">shipped</td>
          <td>8-bit NN 3.0 MB direct 0.0328; 16-bit bary 3.3 MB direct 0.0091 / SSIM 0.9919</td></tr>
        <tr><td>Transfer + encoding ablation</td><td style="color:var(--gold2)">done</td>
          <td>barycentric removes 0.014 transfer; 8-bit linear COLOR_0 adds 0.019; 16-bit fixes it</td></tr>
        <tr><td>Budget-matched bytes front</td><td style="color:var(--gold2)">done</td>
          <td>raw vertex wins; compressed atlas 0.64 vs 3.0 MB at tied quality</td></tr>
        <tr><td>Compression</td><td style="color:var(--gold2)">shipped</td>
          <td>WebP90 + Draco: 0.64 MB 150k, 0.10 MB 10k, 0.59 MB cabinet; 0 errors / 0 warnings</td></tr>
        <tr><td>Reference decomposition</td><td style="color:var(--gold2)">done</td>
          <td>transfer 0.0140; best bake 0.0031; atlas direct 0.0148â€“0.0318; vertex16 0.0091</td></tr>
        <tr><td>Sphere covering / ellipsoid / equal-area</td><td style="color:var(--muted)">closed</td>
          <td>Not built: LDP's depth ranks already cover the surface; cube map tested on the box;
            equal-area is a refinement, not a new capability</td></tr>
        <tr><td>Human study</td><td style="color:var(--muted)">protocol</td>
          <td>Blinded Aâ€“D sheet + votes.csv; not run, no human ratings claimed</td></tr>
        <tr><td>Splat front-end</td><td style="color:#b5544a">blocked</td>
          <td>No PLY/SPZ or CUDA; MILo/SuGaR/Gaussian Wrapping surveyed, not measured</td></tr>
        <tr><td>PBR / LOD / engine import</td><td style="color:var(--muted)">open</td>
          <td>Diffuse-only GLBs; normal/roughness/AO, tangents, KTX2/BC7, LOD chain, engine test</td></tr>
      </table>
      </div>

      <div class="callout" style="margin-top:20px">
        <strong>The method search is closed â€” and the atlas premise is revised twice.</strong> Raw,
        the 8-bit vertex control is 3â€“6Ã— smaller than the atlas, but its linear encoding costs
        quality. The 16-bit barycentric control is the fidelity winner (direct Î”E 0.0091, SSIM
        0.9919) at 3.3 MB. Compressed, the atlas wins bytes again â€” 0.64 MB at SSIM 0.9799 â€” but not
        quality. It buys compression, painting and mips, never detail. xatlas owns atlas colour;
        paintball owns the cabinet; hybrid + MaxRects is the balanced atlas; LDP the six-chart
        structural alternative; conformal the cleanest; Reeb the most readable; JPEG the compact;
        WebP + Draco the packed; the 10k hybrid the game asset; vertex8 and vertex16 the
        encoding controls.
      </div>

      <div class="callout warn" style="margin-top:14px">
        <strong>What is explicitly not solved.</strong> The atlas is not a quality win at these
        budgets; its 334-chart hybrid still has a 5.24% seam and LDP still has 3.91% with
        rank-boundary cracks. Neither is animation-proven, PBR-mapped, or engine-tested. The splat
        premise is unvalidated, no human has ranked the assets, and the review's SOTA seam,
        decimator, Isochroma-ablation, Method 02, KTX2/BC7, mip-aware bake and held-out tests remain
        open. Those are stated limits, not hidden ones.
      </div>

      <h3 style="margin:34px 0 6px;font-size:1.35rem;font-weight:500">Reproduce</h3>
      <pre class="code"><span class="c"># install, rebuild, choose</span>
python -m pip install -r requirements.txt
python build_dist.py
python tools/build_site.py
python tests/smoke.py
python choose.py --list
python choose.py --asset hippogriff --budget 150k --goal packed

<span class="c"># compression ladder (needs network for npx)</span>
npx @gltf-transform/cli webp --quality 90 in.glb tmp.glb
npx @gltf-transform/cli draco tmp.glb out.glb</pre>

      <p class="grave-note"><span class="mono">dist/</span> has 18 GLBs, manifest, README and
        validation.json (18/18, 0 errors, 0 warnings). <span class="mono">index.html</span> is
        self-contained. Repo tag <span class="mono">v1.7</span>. Site: <span class="mono">#status</span>.</p>
    </div>
  </section>

  <!-- FILES -->
  <section id="files">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">30 / REPRODUCE</div>
        <div>
          <h2>Everything is on disk.</h2>
          <p class="sub">All paths are under <span class="mono">D:\repos\Novel</span>. The method
            is a Python pipeline; the renders and atlas are checked in under <span class="mono">out/</span>.</p>
        </div>
      </div>

      <div class="split" style="gap:40px">
        <div class="files">
          <div class="file"><code>README.md</code><span>charter, results, caveats</span></div>
          <div class="file"><code>ideas/01-isochroma.md</code><span>method dossier</span></div>
          <div class="file"><code>ideas/02-budget-atlas.md</code><span>method 02 design</span></div>
          <div class="file"><code>isochroma/pipeline.py</code><span>the method</span></div>
          <div class="file"><code>common/arap.py</code><span>Tutte + ARAP</span></div>
          <div class="file"><code>common/mesh.py</code><span>GLB, color, topology</span></div>
          <div class="file"><code>baselines/</code><span>Blender controls + RD eval</span></div>
          <div class="file"><code>out/isochroma/</code><span>atlas, GLB, renders</span></div>
          <div class="file"><code>novel/core.py</code><span>peel / seamless / rigid-net tests</span></div>
          <div class="file"><code>out/novel/rigidnet.glb</code><span>winner Â· 9,715 islands</span></div>
          <div class="file"><code>out/novel/readable.glb</code><span>human-readable Â· 16 named charts</span></div>
          <div class="file"><code>novel/anatomy.py</code><span>semantic charts + overlap repair</span></div>
          <div class="file"><code>out/case002/</code><span>cabinet Â· 7 unwraps + atlases</span></div>
          <div class="file"><code>novel/case002.py</code><span>runs every method on a new GLB</span></div>
          <div class="file"><code>out/site/preview_mesh.bin</code><span>220k-tri WebGL preview</span></div>
          <div class="file"><code>tools/build_preview_mesh.py</code><span>UV-island decimation</span></div>
        </div>
        <div>
          <pre class="code"><button class="copy">copy</button><span class="c"># Isochroma, full-res 5.75M mesh, 512 atlas</span>
python D:\repos\Novel\isochroma\pipeline.py `
  --atlas 512 --tau 0.05 --dilate 2 --min-faces 30

<span class="c"># render the result</span>
&amp; "C:\Program Files\Blender Foundation\Blender 5.1\blender.EXE" `
  -b --python D:\repos\Novel\tools\render_glb.py -- `
  D:\repos\Novel\out\isochroma\hippogriff_isochroma_512_map.glb `
  D:\repos\Novel\out\isochroma\render_map.png

<span class="c"># unwrap experiments (300k retopo, 4096 atlas)</span>
python D:\repos\Novel\novel\core.py hidetree
python D:\repos\Novel\novel\core.py seamhider --k 8
python D:\repos\Novel\novel\core.py rigidnet --mode spatial --k 256 --tag _k256r

<span class="c"># readable anatomical atlas</span>
python D:\repos\Novel\novel\anatomy.py anatomy3

<span class="c"># case 002: cabinet, all seven methods</span>
python D:\repos\Novel\novel\case002.py hidetree
python D:\repos\Novel\novel\case002.py conformal
python D:\repos\Novel\novel\case002.py partkit

<span class="c"># rebuild the interactive page + preview mesh</span>
python D:\repos\Novel\tools\build_preview_mesh.py
python D:\repos\Novel\tools\build_site.py</pre>
          <div class="callout" style="margin-top:14px">
            <strong>Output:</strong> <span class="mono">out/isochroma/hippogriff_isochroma_512_map.glb</span>
            â€” 5.75M triangles, one 512Â² diffuse atlas, 126.7 MB. The original 138 MB GLB is unchanged.
          </div>
        </div>
      </div>
    </div>
  </section>

  <!-- PAPER -->
  <section id="paper">
    <div class="wrap">
      <div class="sec-head">
        <div class="sec-num">31 / PAPER</div>
        <div>
          <h2>Splat Unwrap</h2>
          <p class="sub">A measured study of colour-preserving UV atlases for vertex-coloured
            meshes. Technical report, 28 November 2026.</p>
        </div>
      </div>

      <div style="background:var(--panel);border:1px solid var(--line);border-radius:16px;
        padding:22px 24px;max-width:86ch">
        <div style="font-size:1.25rem;font-weight:600">MeesaJarJar</div>
        <div style="color:var(--muted);font-size:.88rem;margin-top:2px">Independent researcher Â·
          Splat Unwrap</div>
        <div style="color:var(--muted);font-size:.82rem;margin-top:8px">
          <a href="https://github.com/MeesaJarJar/SplatUnwrap" style="color:var(--gold2)">github.com/MeesaJarJar/SplatUnwrap</a>
          Â· <a href="https://meesajarjar.github.io/SplatUnwrap/" style="color:var(--gold2)">meesajarjar.github.io/SplatUnwrap</a>
          Â· 28 November 2026
        </div>
      </div>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">Abstract</h3>
      <div style="background:var(--panel);border-left:3px solid var(--gold);
        border-radius:0 12px 12px 0;padding:18px 22px;max-width:88ch">
        <p style="color:var(--muted);line-height:1.75;font-size:.9rem;margin:0">
          Texture atlases are usually justified as a compact, paintable representation of
          appearance. This report tests that justification on large, untextured, vertex-coloured
          meshes where a single diffuse atlas is the only target. The testbed is a
          5.75-million-triangle hippogriff with no UVs and no textures, plus a 5.9-million-triangle
          cabinet. We compare more than twenty unwrapping and encoding strategies: colour-aware
          Isochroma charts, traditional segmentation and flattening, conformal and Reeb atlases,
          paintball visibility charts, layered depth panoramas, xatlas, hybrid + MaxRects, JPEG,
          WebP + Draco, and 8/16-bit vertex-colour controls. Every result is reported with
          retopo-relative and source-relative OKLab Î”E, PSNR, SSIM, LPIPS, seam length, chart count
          and GLB bytes. The central result is a correction. At 10k and 150k the atlas is baked from
          the retopo's own vertex colours, and the retopo colour transfer (Î”E 0.0140) is larger than
          the best atlas bake (0.0031). Raw 8-bit vertex colour is 3â€“6Ã— smaller, but its linear
          encoding is lossy; 16-bit barycentric vertex colour is the quality ceiling (direct Î”E
          0.0091, SSIM 0.9919). With standard WebP + Draco compression the atlas wins bytes again
          (0.64 MB vs 3.0 MB at 150k, SSIM 0.9799), so the atlas is a compression and painting
          choice, not a detail win. Eighteen validated GLBs and the full measurement pipeline are
          released.
        </p>
      </div>
      <p style="color:var(--muted);font-size:.86rem;line-height:1.7;margin-top:14px">
        <strong style="color:var(--text)">Keywords:</strong> UV unwrapping Â· texture atlases Â·
        vertex colour Â· perceptual metrics Â· glTF Â· compression Â· Gaussian splatting
      </p>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">1. Introduction</h3>
      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch">
        Modern asset pipelines increasingly produce dense meshes whose appearance is carried by
        per-vertex colour rather than by a texture. The Royal Hippogriff used here is one example:
        5.75 million triangles, no <span class="mono">TEXCOORD_0</span>, no images, one unlit
        <span class="mono">COLOR_0</span> field. The practical question is whether a single diffuse
        atlas is worth building for such an asset, and at what budget.
      </p>
      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch">
        The lab's original bet was that the atlas is the representation: if the colour field is
        low-dimensional, a small atlas should preserve it. That bet produced Isochroma, a
        colour-curve method that reaches a 512Â² / 97 KB atlas at Î”E 0.0051 on the 5.75M source.
        The later control experiments changed the conclusion. At the 10k and 150k game budgets the
        atlas is not the asset; it is a re-encoding of colours that already live on the retopo's
        vertices. The interesting question is therefore not "which unwrap wins" but "which
        representation wins at a given byte budget, and what error does each step add".
      </p>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">2. Contributions</h3>
      <ol style="color:var(--muted);line-height:1.8;font-size:.9rem;max-width:88ch">
        <li><strong style="color:var(--text)">Isochroma.</strong> A colour-aware atlas method that
          builds charts from iso-colour structure and packs them into a single 512Â² diffuse map;
          97 KB at Î”E 0.0051 on the 5.75M source.</li>
        <li><strong style="color:var(--text)">A measured portfolio.</strong> More than twenty
          unwrapping and encoding strategies on two assets at 10k and 150k, including xatlas,
          hybrid + MaxRects, paintball, layered depth panoramas, conformal, Reeb and named
          anatomical charts.</li>
        <li><strong style="color:var(--text)">Source-relative decomposition.</strong> A separation
          of retopo colour transfer, atlas bake and encoding error, measured against the dense
          source surface rather than against the retopo alone.</li>
        <li><strong style="color:var(--text)">Vertex-colour controls.</strong> 8-bit and 16-bit
          <span class="mono">COLOR_0</span> assets, per-corner wedge colours for hard edges, and
          surface-barycentric transfer instead of nearest-vertex transfer.</li>
        <li><strong style="color:var(--text)">A bytes-vs-quality Pareto.</strong> Texture-size and
          codec sweeps (4K/2K/1K/512, PNG/JPEG/WebP, Draco) that identify the packed atlas point:
          0.64 MB at 150k, 0.10 MB at 10k, 0.59 MB for the cabinet.</li>
        <li><strong style="color:var(--text)">Negative and ablation results.</strong> Chart fusion,
          seam tax, Reeb backfill, and a decimator ablation that improves Î”E but worsens
          SSIM/LPIPS.</li>
        <li><strong style="color:var(--text)">Reproducibility.</strong> Eighteen validated GLBs,
          a machine-readable manifest, a CLI and web chooser, validation reports, and tagged
          releases.</li>
      </ol>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">3. Method</h3>
      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch">
        The pipeline has five stages. (1) Build a retopo at the target triangle budget by voxel
        remeshing and quadric decimation. (2) Transfer source colour to the retopo, either by
        nearest source vertex or by exact closest-point barycentric interpolation. (3) Segment the
        surface into charts and flatten them, using the methods under test. (4) Pack the charts and
        bake a single diffuse atlas. (5) Encode the result as a GLB and measure it.
      </p>
      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch">
        Colour error is reported as mean OKLab Î”E, with a 95th percentile; image quality is
        reported as PSNR, SSIM and LPIPS against the source render; structure is reported as chart
        count, seam length as a fraction of total edge length, and UV overlap. Bytes are split into
        texture, UV, index, position and colour. The source-relative decomposition samples the exact
        closest point on the 149,859-triangle source surface and interpolates its vertex colours, so
        transfer, bake and encoding can be separated rather than conflated.
      </p>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">4. Results</h3>
      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch">
        xatlas produces the lowest atlas Î”E on both assets, but at a structural cost: 2,382 charts
        and 10.3% seam on the hippogriff, 1,986 charts on the cabinet. Hybrid + MaxRects is the
        balanced organic atlas; paintball is the cabinet production choice; LDP is the six-chart
        structural alternative; conformal is the cleanest; Reeb is the most readable.
      </p>
      <div class="table-scroll" style="margin-top:14px">
      <table class="data baseline-table wide">
        <tr><th>method</th><th>asset</th><th>Î”E</th><th>PSNR</th><th>charts</th><th>seam</th><th>size</th></tr>
        <tr><td>xatlas</td><td>hippo 150k</td><td class="num ok">0.00307</td><td class="num ok">48.38</td><td class="num">2,382</td><td class="num">10.30%</td><td class="num">8.6 MB</td></tr>
        <tr><td>hybrid + MaxRects</td><td>hippo 150k</td><td class="num">0.00963</td><td class="num">35.71</td><td class="num">334</td><td class="num">5.24%</td><td class="num">8.7 MB</td></tr>
        <tr><td>JPEG90</td><td>hippo 150k</td><td class="num">0.01202</td><td class="num">35.66</td><td class="num">334</td><td class="num">5.24%</td><td class="num ok">4.9 MB</td></tr>
        <tr><td>layered depth panorama</td><td>hippo 150k</td><td class="num">0.01620</td><td class="num">31.46</td><td class="num ok">6</td><td class="num">3.91%</td><td class="num">6.0 MB</td></tr>
        <tr><td>conformal + repair</td><td>hippo 150k</td><td class="num">0.01700</td><td class="num">31.0</td><td class="num ok">14</td><td class="num ok">1.19%</td><td class="num ok">5.8 MB</td></tr>
        <tr><td>Reeb anatomy</td><td>hippo 150k</td><td class="num">0.01795</td><td class="num">30.8</td><td class="num ok">15</td><td class="num ok">1.11%</td><td class="num">6.4 MB</td></tr>
        <tr><td>paintball v4</td><td>cabinet 150k</td><td class="num ok">0.00324</td><td class="num ok">45.91</td><td class="num">27</td><td class="num ok">0.39%</td><td class="num">7.1 MB</td></tr>
        <tr><td>hybrid @2K</td><td>hippo 10k</td><td class="num">0.01353</td><td class="num">33.48</td><td class="num">88</td><td class="num">11.80%</td><td class="num ok">1.3 MB</td></tr>
      </table>
      </div>

      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch;margin-top:20px">
        The vertex and compression controls change the ranking. Raw 8-bit vertex colour is
        3â€“6Ã— smaller than the uncompressed atlas, but its direct Î”E is worse because 8-bit
        <em>linear</em> <span class="mono">COLOR_0</span> loses precision in dark values. 16-bit
        barycentric vertex colour removes both the transfer error and the quantization error and
        becomes the quality ceiling. WebP + Draco restores the atlas on bytes while leaving its
        quality below the vertex16 point.
      </p>
      <div class="table-scroll" style="margin-top:14px">
      <table class="data baseline-table wide">
        <tr><th>representation</th><th>size</th><th>direct Î”E</th><th>PSNR</th><th>SSIM / LPIPS</th></tr>
        <tr><td>hippo 150k atlas, 4K PNG</td><td class="num">8.71 MB</td><td class="num">0.0194</td><td class="num">33.23</td><td class="num">0.9798 / 0.0151</td></tr>
        <tr><td>hippo 150k packed, 2K WebP + Draco</td><td class="num ok">0.64 MB</td><td class="num">â€”</td><td class="num">â€”</td><td class="num">0.9799 / 0.0154</td></tr>
        <tr><td>hippo 150k vertex, 8-bit nearest</td><td class="num">3.00 MB</td><td class="num">0.0328</td><td class="num">36.67</td><td class="num">0.9806 / 0.0135</td></tr>
        <tr><td class="ok">hippo 150k vertex16, barycentric</td><td class="num ok">3.30 MB</td><td class="num ok">0.0091</td><td class="num ok">40.26</td><td class="num ok">0.9919 / 0.0116</td></tr>
        <tr><td>hippo 10k packed, 1K WebP + Draco</td><td class="num ok">0.10 MB</td><td class="num">â€”</td><td class="num">â€”</td><td class="num">0.9474 / 0.0553</td></tr>
        <tr><td class="ok">hippo 10k vertex16, barycentric</td><td class="num ok">0.22 MB</td><td class="num ok">0.0261</td><td class="num ok">32.03</td><td class="num ok">0.9539 / 0.0565</td></tr>
        <tr><td>cabinet 150k packed, 2K WebP + Draco</td><td class="num ok">0.59 MB</td><td class="num">â€”</td><td class="num">â€”</td><td class="num">0.9868 / 0.0161</td></tr>
      </table>
      </div>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">5. Error decomposition</h3>
      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch">
        Measuring against the retopo's own vertex colours hides the error that is already in the
        retopo. The exact source-surface measurement separates the chain. Transfer is source
        surface â†’ retopo vertex colour; bake is retopo â†’ atlas; direct is source â†’ atlas. At 150k
        the transfer alone (0.0140) exceeds the hybrid bake (0.0096); xatlas is almost entirely
        transfer error. Re-baking the hybrid with barycentric colours improves direct Î”E from
        0.0226 to 0.0186 and SSIM from 0.9798 to 0.9871, but the bake adds ~0.0096 and cannot reach
        the vertex16 control's 0.0091.
      </p>
      <div class="table-scroll" style="margin-top:14px">
      <table class="data baseline-table wide">
        <tr><th>case</th><th>transfer</th><th>bake</th><th>direct</th><th>direct PSNR</th><th>p95</th></tr>
        <tr><td>150k hybrid</td><td class="num">0.01396</td><td class="num">0.00963</td><td class="num">0.01935</td><td class="num">33.23</td><td class="num">0.0717</td></tr>
        <tr><td>150k xatlas</td><td class="num">0.01396</td><td class="num ok">0.00307</td><td class="num ok">0.01475</td><td class="num ok">36.50</td><td class="num">0.0564</td></tr>
        <tr><td>150k six-chart</td><td class="num">0.01396</td><td class="num">0.01620</td><td class="num">0.02381</td><td class="num">30.58</td><td class="num">0.0991</td></tr>
        <tr><td>10k hybrid</td><td class="num">0.02765</td><td class="num">0.01353</td><td class="num">0.03184</td><td class="num">30.47</td><td class="num">0.1257</td></tr>
      </table>
      </div>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">6. Discussion and limitations</h3>
      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch">
        The practical reading is a two-point frontier. If the constraint is bytes, the packed atlas
        wins: 0.64 MB at 150k, 0.10 MB at 10k, 0.59 MB for the cabinet, at SSIM 0.9799 / 0.9474 /
        0.9868. If the constraint is fidelity, the 16-bit barycentric vertex control wins: 0.0091
        direct Î”E and 0.9919 SSIM at 3.3 MB. The atlas is the right choice when the asset must be
        painted, mip-mapped, or imported into a texture-based engine; the vertex control is the
        right choice for unlit or vertex-colour pipelines. The uncompressed atlas is not a byte
        win at these budgets.
      </p>
      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch">
        The limits are explicit. Only two assets are tested, with one seed and one decimator; there
        are no held-out assets or error bars. No human ranking has been run, only a blinded
        protocol. The SOTA seam methods (OptCuts, Autocuts, Seamster, UVAtlas, PartUV) are surveyed
        but not run; xatlas is a packer/unwrapper, not a seam-SOTA baseline. The assets are diffuse
        only: no normal, tangent, roughness or AO maps; no KTX2/BC7; no mip-aware bake or
        chart-mask dilation; no engine import, animation or LOD chain. The 5.75M Isochroma atlas
        is 97 KB, but its UVs are 23 MB, so the atlas is not the asset at that scale either. The
        splat front-end remains blocked on PLY/SPZ data and CUDA in the lab; the separate splat
        conversion in this repo's history is a surface reconstruction, not a splat renderer.
      </p>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">7. Conclusion</h3>
      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch">
        A single diffuse atlas is a good compression format and a good painting surface, but it is
        not a source of detail. On vertex-coloured assets the retopo transfer sets the colour floor;
        the bake adds a second loss; 8-bit linear vertex colour adds a third. Fixing the transfer
        and the encoding makes the vertex representation the fidelity ceiling, while standard
        texture and mesh compression makes the atlas the byte winner. The measured frontier â€”
        packed atlas at 0.64 MB, vertex16 at 3.3 MB â€” is more useful than a single â€œbestâ€ method,
        and it is the result this lab publishes.
      </p>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">Data and code availability</h3>
      <p style="color:var(--muted);line-height:1.75;font-size:.9rem;max-width:88ch">
        Code, assets and the self-contained site are at
        <a href="https://github.com/MeesaJarJar/SplatUnwrap" style="color:var(--gold2)">github.com/MeesaJarJar/SplatUnwrap</a>.
        The live page is
        <a href="https://meesajarjar.github.io/SplatUnwrap/" style="color:var(--gold2)">meesajarjar.github.io/SplatUnwrap</a>.
        The 18 shipped GLBs, <span class="mono">manifest.json</span>, <span class="mono">README.md</span>
        and <span class="mono">validation.json</span> are in <span class="mono">dist/</span>;
        <span class="mono">choose.py</span> is the CLI chooser and <span class="mono">#summary</span>
        is the web chooser. Rebuild with <span class="mono">python build_dist.py</span>,
        <span class="mono">python tools/build_site.py</span> and
        <span class="mono">python tests/smoke.py</span>.
      </p>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">References</h3>
      <ol style="color:var(--muted);font-size:.78rem;line-height:1.6;max-width:92ch;padding-left:22px">
        <li>Khronos Group. <em>glTF 2.0 Specification</em>. 2024. https://www.khronos.org/gltf/</li>
        <li>Young, J. <em>xatlas: Mesh parameterization / UV unwrapping library</em>. https://github.com/jpcy/xatlas</li>
        <li>CastaÃ±o, I. <em>thekla_atlas</em>. https://github.com/Thekla/thekla_atlas</li>
        <li>JylÃ¤nki, J. (2010). <em>A Thousand Ways to Pack the Bin â€“ A Practical Approach to Two-Dimensional Rectangle Bin Packing</em>.</li>
        <li>LÃ©vy, B., Petitjean, S., Ray, N., &amp; Maillot, J. (2002). Least squares conformal maps for automatic texture atlas generation. <em>ACM TOG</em> 21(3), SIGGRAPH.</li>
        <li>Sheffer, A., &amp; de Sturler, E. (2001). Parameterization of faceted surfaces for meshing using angle-based flattening. <em>Engineering with Computers</em> 17.</li>
        <li>Sheffer, A., LÃ©vy, B., Mogilnitsky, M., &amp; Bogomyakov, A. (2005). ABF++: fast and robust angle based flattening. <em>ACM TOG</em> 24(2).</li>
        <li>Liu, L., Zhang, L., Xu, Y., Gotsman, C., &amp; Gortler, S. J. (2008). A local/global approach to mesh parameterization. <em>SGP</em>.</li>
        <li>Zhou, K., SÃ½kora, D., &amp; Kavan, L. (2004). Iso-charts: stretch-driven mesh parameterization using spectral analysis. <em>SGP</em>.</li>
        <li>Sheffer, A., &amp; Hart, J. C. (2002). Seamster: inconspicuous low-distortion texture seam layout. <em>IEEE Visualization</em>, 291â€“298.</li>
        <li>Li, M., Kaufman, D. M., Kim, V. G., Solomon, J., &amp; Sheffer, A. (2018). OptCuts: joint optimization of surface cuts and parameterization. <em>ACM TOG</em> 37(6), SIGGRAPH Asia.</li>
        <li>Poranne, R., Tarini, M., Huber, S., Panozzo, D., &amp; Sorkine-Hornung, O. (2017). Autocuts: simultaneous distortion and cut optimization for UV mapping. <em>ACM TOG</em> 36(6), SIGGRAPH Asia.</li>
        <li>Microsoft. <em>UVAtlas: Chart-based UV Atlas Generation Library</em>. https://github.com/microsoft/UVAtlas</li>
        <li>Wang, Z., Wei, X., Shi, R., Zhang, X., Su, H., &amp; Liu, M. (2025). PartUV: part-based UV unwrapping of 3D meshes. <em>arXiv:2511.16659</em>.</li>
        <li>Zhang, R., Isola, P., Efros, A. A., Shechtman, E., &amp; Wang, O. (2018). The unreasonable effectiveness of deep features as a perceptual metric. <em>CVPR</em>.</li>
        <li>Wang, Z., Bovik, A. C., Sheikh, H. R., &amp; Simoncelli, E. P. (2004). Image quality assessment: from error visibility to structural similarity. <em>IEEE TIP</em> 13(4).</li>
        <li>Ottosson, B. (2020). <em>A perceptual color space for image processing</em> (Oklab). https://bottosson.github.io/posts/oklab/</li>
        <li>Kazhdan, M., &amp; Hoppe, H. (2013). Screened Poisson surface reconstruction. <em>ACM TOG</em> 32(3).</li>
        <li>Zhou, Q.-Y., Park, J., &amp; Koltun, V. (2018). Open3D: a modern library for 3D data processing. <em>arXiv:1801.09847</em>.</li>
        <li>Blender Foundation. <em>Blender 5.1</em>. https://www.blender.org</li>
        <li>Google. <em>Draco: 3D Graphics Compression</em>. https://github.com/google/draco</li>
        <li>Google. <em>WebP</em>. https://developers.google.com/speed/webp</li>
        <li>Kerbl, B., Kopanas, G., LeimkÃ¼hler, T., &amp; Drettakis, G. (2023). 3D Gaussian splatting for real-time radiance field rendering. <em>ACM TOG</em> 42(4).</li>
        <li>GuÃ©don, A., &amp; Lepetit, V. (2024). SuGaR: surface-aligned Gaussian splatting for efficient 3D mesh reconstruction and high-quality mesh rendering. <em>CVPR</em>.</li>
        <li>Huang, B., Yu, Z., Chen, A., Geiger, A., &amp; Gao, S. (2024). 2D Gaussian splatting for geometrically accurate radiance fields. <em>SIGGRAPH</em>.</li>
        <li>Cignoni, P., Callieri, M., Corsini, M., Dellepiane, M., Ganovelli, F., &amp; Ranzuglia, G. (2008). MeshLab: an open-source mesh processing tool. <em>Eurographics Italian Chapter</em>.</li>
        <li>Khronos Group. <em>glTF Validator</em>. https://github.com/KhronosGroup/glTF-Validator</li>
        <li>MeesaJarJar (2026). <em>Splat Unwrap: a measured study of colour-preserving UV atlases for vertex-coloured meshes</em>. https://github.com/MeesaJarJar/SplatUnwrap</li>
      </ol>

      <h3 style="margin:34px 0 8px;font-size:1.35rem;font-weight:500">Cite this work</h3>
      <pre class="code">@techreport{meesajarjar2026splatunwrap,
  title  = {Splat Unwrap: A Measured Study of Colour-Preserving UV Atlases for Vertex-Coloured Meshes},
  author = {MeesaJarJar},
  year   = {2026},
  month  = {November},
  note   = {Technical report},
  url    = {https://github.com/MeesaJarJar/SplatUnwrap}
}</pre>
    </div>
  </section>

  <!-- ELI5 -->
  <section id="eli5">
    <div class="wrap">
      <div style="max-width:88ch;background:var(--panel);border-left:3px solid var(--gold);
        border-radius:0 14px 14px 0;padding:20px 24px;margin:10px 0 40px">
        <div style="font-family:var(--mono);font-size:.58rem;letter-spacing:.2em;
          text-transform:uppercase;color:var(--gold);margin-bottom:8px">ELI5 Â· the whole lab in one paragraph</div>
        <p style="color:var(--muted);line-height:1.8;font-size:.95rem;margin:0">
          Picture a huge 3D model whose colour is stored as millions of tiny coloured dots on its
          corners, with no picture wrapped around it. We tried to turn those dots into one normal
          texture. The texture is brilliant for making the file small after compression (0.64 MB
          instead of 3 MB of dots) and for painting or game engines, but it cannot add detail that
          was never in the dots; it actually adds a little error. So use the packed texture when you
          need a tiny, paintable, engine-friendly file, and use 16-bit vertex colour when you want
          the closest possible match to the original.
        </p>
      </div>
    </div>
  </section>

</main>

<footer>
  <div class="wrap">
    <div>SPLAT UNWRAP Â· MEESAJARJAR Â· 2026</div>
    <div><a href="https://github.com/MeesaJarJar/SplatUnwrap" target="_blank" rel="noopener">github.com/MeesaJarJar/SplatUnwrap</a>
      Â· Method 01 shipped Â· Method 02 designed Â· 18 assets</div>
    <div><a href="https://meesajarjar.github.io/SplatUnwrap/" target="_blank" rel="noopener">Live site</a>
      Â· <a href="#paper">Paper</a> Â· <a href="#top">Back to top â†‘</a></div>
  </div>
</footer>

<div class="lightbox" id="lightbox" aria-hidden="true">
  <button class="lb-close" aria-label="Close">Ã—</button>
  <div>
    <img id="lb-img" alt="">
    <div class="cap" id="lb-cap"></div>
  </div>
</div>

<script>
(function(){
  // section rail + mobile drawer
  var sideNav = document.getElementById('side-nav');
  var sideLinks = Array.prototype.slice.call(document.querySelectorAll('.side-nav a'));
  var sections = sideLinks.map(function(a){ return document.querySelector(a.getAttribute('href')); });
  var menuBtn = document.getElementById('menu-toggle');
  var backdrop = document.getElementById('nav-backdrop');
  var sideClose = document.getElementById('side-close');

  function setMenu(open){
    if(!sideNav) return;
    sideNav.classList.toggle('open', open);
    if(backdrop) backdrop.classList.toggle('show', open);
    document.body.classList.toggle('nav-open', open);
    if(menuBtn) menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  if(menuBtn) menuBtn.addEventListener('click', function(){
    setMenu(!sideNav.classList.contains('open'));
  });
  if(backdrop) backdrop.addEventListener('click', function(){ setMenu(false); });
  if(sideClose) sideClose.addEventListener('click', function(){ setMenu(false); });

  function setActive(){
    var y = window.scrollY + 120, best = 0;
    for (var i=0;i<sections.length;i++){
      if (sections[i] && sections[i].offsetTop <= y) best = i;
    }
    if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4){
      best = sections.length - 1;
    }
    sideLinks.forEach(function(a,i){ a.classList.toggle('active', i===best); });
    var act = sideLinks[best];
    if (act && sideNav){
      var ar = act.getBoundingClientRect(), nr = sideNav.getBoundingClientRect();
      if (ar.top < nr.top + 8 || ar.bottom > nr.bottom - 8){
        sideNav.scrollTop += ar.top - nr.top - 40;
      }
    }
  }
  window.addEventListener('scroll', setActive, {passive:true});
  setActive();

  // eased scroll for every same-page anchor
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function smoothTo(hash){
    var target = document.querySelector(hash);
    if(!target) return;
    var start = window.pageYOffset;
    var end = target.getBoundingClientRect().top + start - 74;
    if(reduce){ window.scrollTo(0, end); setActive(); return; }
    var dist = end - start;
    var dur = Math.min(950, Math.max(320, Math.abs(dist) * 0.55));
    var t0 = null;
    function step(ts){
      if(t0 === null) t0 = ts;
      var p = Math.min(1, (ts - t0) / dur);
      var e = p < 0.5 ? 4*p*p*p : 1 - Math.pow(-2*p+2, 3)/2;
      window.scrollTo(0, start + dist * e);
      if(p < 1) requestAnimationFrame(step);
      else setActive();
    }
    requestAnimationFrame(step);
  }
  document.querySelectorAll('a[href^="#"]').forEach(function(a){
    a.addEventListener('click', function(ev){
      var href = a.getAttribute('href');
      if(!href || href.length < 2) return;
      var target = document.querySelector(href);
      if(!target) return;
      ev.preventDefault();
      smoothTo(href);
      history.replaceState(null, '', href);
      if(sideNav && sideNav.classList.contains('open')) setMenu(false);
    });
  });

  // lightbox
  var lb = document.getElementById('lightbox');
  var lbImg = document.getElementById('lb-img');
  var lbCap = document.getElementById('lb-cap');
  function openLB(img){
    lbImg.src = img.src;
    lbImg.alt = img.alt || '';
    var fig = img.closest('figure');
    var cap = fig ? fig.querySelector('figcaption') : null;
    var label = img.getAttribute('data-cap');
    lbCap.textContent = label || (cap ? cap.textContent.replace(/\s+/g,' ').trim() : (img.alt||''));
    lb.classList.add('on');
    lb.setAttribute('aria-hidden','false');
    document.body.style.overflow = 'hidden';
  }
  function closeLB(){
    lb.classList.remove('on');
    lb.setAttribute('aria-hidden','true');
    document.body.style.overflow = '';
  }
  document.querySelectorAll('img.zoom').forEach(function(img){
    img.addEventListener('click', function(){ openLB(img); });
    img.addEventListener('keydown', function(e){ if(e.key==='Enter') openLB(img); });
    img.setAttribute('tabindex','0');
  });
  lb.addEventListener('click', function(e){ if(e.target===lb || e.target.classList.contains('lb-close')) closeLB(); });
  document.addEventListener('keydown', function(e){ if(e.key==='Escape') closeLB(); });

  // copy buttons
  document.querySelectorAll('.copy').forEach(function(btn){
    btn.addEventListener('click', function(){
      var pre = btn.closest('pre');
      var text = pre ? pre.innerText.replace(/^copy\s*/i,'') : '';
      navigator.clipboard.writeText(text).then(function(){
        var old = btn.textContent; btn.textContent = 'copied';
        setTimeout(function(){ btn.textContent = old; }, 1200);
      }).catch(function(){});
    });
  });
})();
</script>

<script>
(function(){
"use strict";
var MESH_B64 = "__MESH_B64__";
var ATLAS_PNG = "__ATLAS_PNG__";
var S = 512;

/* ---------------- preview mesh ---------------- */
function decodeMesh(b64){
  var bin = Uint8Array.from(atob(b64), function(c){ return c.charCodeAt(0); });
  var dv = new DataView(bin.buffer);
  var magic = String.fromCharCode(dv.getUint8(0),dv.getUint8(1),dv.getUint8(2),dv.getUint8(3));
  if(magic !== "NVP1") throw new Error("bad preview mesh");
  var nv = dv.getUint32(4,true), nf = dv.getUint32(8,true);
  var mn = [dv.getFloat32(12,true),dv.getFloat32(16,true),dv.getFloat32(20,true)];
  var mx = [dv.getFloat32(24,true),dv.getFloat32(28,true),dv.getFloat32(32,true)];
  var off = 36;
  var pq = new Uint16Array(bin.buffer, off, nv*3); off += nv*6;
  var uq = new Uint16Array(bin.buffer, off, nv*2); off += nv*4;
  off = (off + 3) & ~3;
  var idx = new Uint32Array(bin.buffer, off, nf*3);
  var c = [(mn[0]+mx[0])/2,(mn[1]+mx[1])/2,(mn[2]+mx[2])/2];
  var span = Math.max(mx[0]-mn[0],mx[1]-mn[1],mx[2]-mn[2]) || 1;
  var pos = new Float32Array(nv*3), uv = new Float32Array(nv*2);
  for(var i=0;i<nv;i++){
    pos[3*i]   = ((mn[0]+pq[3*i]/65535*(mx[0]-mn[0]))-c[0])/span;
    pos[3*i+1] = ((mn[1]+pq[3*i+1]/65535*(mx[1]-mn[1]))-c[1])/span;
    pos[3*i+2] = ((mn[2]+pq[3*i+2]/65535*(mx[2]-mn[2]))-c[2])/span;
    uv[2*i] = uq[2*i]/65535;
    uv[2*i+1] = uq[2*i+1]/65535;
  }
  return {pos:pos,uv:uv,idx:idx,nv:nv,nf:nf};
}
var mesh = null;
try { mesh = decodeMesh(MESH_B64); } catch(e){ console.error("mesh", e); }

/* ---------------- dom ---------------- */
var atlas = document.getElementById("atlasCanvas");
var actx = atlas.getContext("2d", {willReadFrequently:true});
var mask = document.getElementById("maskCanvas");
var mctx = mask.getContext("2d");
var selectCanvas = document.getElementById("selectCanvas");
var sctx = selectCanvas.getContext("2d");
var cursor = document.getElementById("brushCursor");
var statusEl = document.getElementById("paintStatus");
var sizeInput = document.getElementById("size");
var sizeVal = document.getElementById("sizeVal");
var sizeLabel = document.getElementById("sizeLabel");
var colorInput = document.getElementById("color");
var coverage = document.getElementById("uvcoverage");
var undoBtn = document.getElementById("undo");
var redoBtn = document.getElementById("redo");
var adjustPanel = document.getElementById("adjustPanel");
var selInfo = document.getElementById("selInfo");
var adjHint = document.getElementById("adjHint");
var adjApply = document.getElementById("adjApply");
var adjCancel = document.getElementById("adjCancel");

var original = null;
var tool = "brush", color = "#d9a05b";
var brushSize = 8, wandTol = 32;
var drawing = false, lastX = 0, lastY = 0;
var undoStack = [], redoStack = [];
var texDirty = true;

/* selection + adjustment state */
var BODY_MAP = 192;
var selMask = null, selCount = 0;
var selIdx = null, selAlpha = null, selL = null, selA = null, selB = null;
var adjustBase = null, adjDirty = false, adjustQueued = false;
var selDragging = false, selStart = null, selEnd = null, lassoPts = [], selMode = "replace";
var smask = document.createElement("canvas");
smask.width = smask.height = S;
var smctx = smask.getContext("2d", {willReadFrequently:true});

/* ---------------- atlas load ---------------- */
var img = new Image();
img.onload = function(){
  actx.clearRect(0,0,S,S);
  actx.drawImage(img,0,0,S,S);
  original = actx.getImageData(0,0,S,S);
  if(mesh) buildMask();
  initGL();
  setStatus("ready Â· 512 Ã— 512");
};
img.onerror = function(){ setStatus("atlas failed to load"); };
img.src = ATLAS_PNG;

/* ---------------- helpers ---------------- */
function setStatus(t){ statusEl.textContent = t; }
function hexToRgb(h){
  h = h.replace("#","");
  if(h.length === 3) h = h[0]+h[0]+h[1]+h[1]+h[2]+h[2];
  return [parseInt(h.slice(0,2),16),parseInt(h.slice(2,4),16),parseInt(h.slice(4,6),16)];
}
function rgbToHex(r,g,b){
  return "#" + [r,g,b].map(function(v){ return v.toString(16).padStart(2,"0"); }).join("");
}
function ptr(e){
  var r = atlas.getBoundingClientRect();
  return {x:(e.clientX-r.left)*S/r.width, y:(e.clientY-r.top)*S/r.height};
}
function toolSize(){ return tool === "pencil" ? 1 : brushSize; }
function pushUndo(){
  if(undoStack.length >= 20) undoStack.shift();
  undoStack.push(actx.getImageData(0,0,S,S));
  redoStack.length = 0;
  syncUndo();
}
function syncUndo(){
  undoBtn.disabled = !undoStack.length;
  redoBtn.disabled = !redoStack.length;
}
function commit(){ texDirty = true; }

/* ---------------- painting ---------------- */
function stroke(x0,y0,x1,y1){
  var s = toolSize();
  actx.strokeStyle = color; actx.fillStyle = color;
  actx.lineWidth = s; actx.lineCap = "round"; actx.lineJoin = "round";
  actx.beginPath(); actx.moveTo(x0,y0); actx.lineTo(x1,y1); actx.stroke();
  if(x0 === x1 && y0 === y1){
    actx.beginPath(); actx.arc(x1,y1,Math.max(0.5,s/2),0,Math.PI*2); actx.fill();
  }
}
function erase(x0,y0,x1,y1){
  if(!original) return;
  var r = toolSize()/2;
  var minX = Math.max(0,Math.floor(Math.min(x0,x1)-r-1));
  var maxX = Math.min(S,Math.ceil(Math.max(x0,x1)+r+1));
  var minY = Math.max(0,Math.floor(Math.min(y0,y1)-r-1));
  var maxY = Math.min(S,Math.ceil(Math.max(y0,y1)+r+1));
  var w = maxX-minX, h = maxY-minY;
  if(w <= 0 || h <= 0) return;
  var data = actx.getImageData(minX,minY,w,h);
  var d = data.data, o = original.data;
  var dx = x1-x0, dy = y1-y0, len2 = dx*dx+dy*dy;
  for(var y=0;y<h;y++){
    var gy = minY+y;
    for(var x=0;x<w;x++){
      var gx = minX+x;
      var t = len2 > 0 ? ((gx-x0)*dx+(gy-y0)*dy)/len2 : 0;
      t = Math.max(0,Math.min(1,t));
      var px = x0+t*dx, py = y0+t*dy;
      if((gx-px)*(gx-px)+(gy-py)*(gy-py) <= r*r){
        var j = (gy*S+gx)*4, k = (y*w+x)*4;
        d[k]=o[j]; d[k+1]=o[j+1]; d[k+2]=o[j+2]; d[k+3]=255;
      }
    }
  }
  actx.putImageData(data,minX,minY);
}
function fill(x,y){
  x = Math.floor(x); y = Math.floor(y);
  if(x<0||y<0||x>=S||y>=S) return;
  var data = actx.getImageData(0,0,S,S);
  var d = data.data;
  var i0 = (y*S+x)*4;
  var sr = d[i0], sg = d[i0+1], sb = d[i0+2];
  var rgb = hexToRgb(color), fr = rgb[0], fg = rgb[1], fb = rgb[2];
  if(Math.abs(sr-fr)+Math.abs(sg-fg)+Math.abs(sb-fb) < 6) return;
  var tol = 30;
  var seen = new Uint8Array(S*S);
  var stack = [y*S+x];
  seen[y*S+x] = 1;
  while(stack.length){
    var p = stack.pop(), i = p*4;
    if(Math.abs(d[i]-sr)>tol || Math.abs(d[i+1]-sg)>tol || Math.abs(d[i+2]-sb)>tol) continue;
    d[i]=fr; d[i+1]=fg; d[i+2]=fb; d[i+3]=255;
    var px = p%S, py = (p/S)|0;
    if(px>0 && !seen[p-1]){ seen[p-1]=1; stack.push(p-1); }
    if(px<S-1 && !seen[p+1]){ seen[p+1]=1; stack.push(p+1); }
    if(py>0 && !seen[p-S]){ seen[p-S]=1; stack.push(p-S); }
    if(py<S-1 && !seen[p+S]){ seen[p+S]=1; stack.push(p+S); }
  }
  actx.putImageData(data,0,0);
}
function pick(x,y){
  x = Math.floor(x); y = Math.floor(y);
  if(x<0||y<0||x>=S||y>=S) return;
  var d = actx.getImageData(x,y,1,1).data;
  setColor(rgbToHex(d[0],d[1],d[2]));
  setStatus("picked " + rgbToHex(d[0],d[1],d[2]));
}

/* ---------------- selection ---------------- */
function isSelectTool(t){ return t==="rect"||t==="lasso"||t==="wand"||t==="bodymap"; }

function setAdjustEnabled(on){
  adjustPanel.classList.toggle("active", on);
  var inputs = adjustPanel.querySelectorAll(".sliders input");
  for(var i=0;i<inputs.length;i++) inputs[i].disabled = !on;
  if(on){
    adjHint.textContent = "Adjust hue, saturation or levels; the 3D view updates live.";
  } else {
    adjApply.disabled = true;
    adjCancel.disabled = true;
    selInfo.textContent = "no selection";
    adjHint.textContent = "Pick a selection tool, then drag on the atlas.";
  }
}
function setAdjustButtons(on){ adjApply.disabled = !on; adjCancel.disabled = !on; }

function renderSelection(){
  sctx.clearRect(0,0,S,S);
  if(!selMask) return;
  var out = new Uint8ClampedArray(S*S*4);
  for(var y=0;y<S;y++){
    for(var x=0;x<S;x++){
      var i=y*S+x, a=selMask[i];
      if(!a) continue;
      var edge = x===0||x===S-1||y===0||y===S-1||
                 !selMask[i-1]||!selMask[i+1]||!selMask[i-S]||!selMask[i+S];
      var j=i*4;
      out[j]=242; out[j+1]=201; out[j+2]=143;
      out[j+3]= edge ? 220 : 44;
    }
  }
  sctx.putImageData(new ImageData(out,S,S),0,0);
}

function resetAdjustSliders(){
  var vals = [["adjHue",0],["adjSat",0],["adjLight",0],["adjCon",0],
              ["adjBlack",0],["adjWhite",100],["adjGamma",100]];
  for(var i=0;i<vals.length;i++) document.getElementById(vals[i][0]).value = vals[i][1];
  updateAdjLabels();
  setAdjustButtons(false);
}
function updateAdjLabels(){
  document.getElementById("adjHueV").textContent = document.getElementById("adjHue").value+"Â°";
  document.getElementById("adjSatV").textContent = document.getElementById("adjSat").value;
  document.getElementById("adjLightV").textContent = document.getElementById("adjLight").value;
  document.getElementById("adjConV").textContent = document.getElementById("adjCon").value;
  document.getElementById("adjBlackV").textContent = document.getElementById("adjBlack").value;
  document.getElementById("adjWhiteV").textContent = document.getElementById("adjWhite").value;
  document.getElementById("adjGammaV").textContent = (document.getElementById("adjGamma").value/100).toFixed(1);
}

function finishSelection(){
  var data = smctx.getImageData(0,0,S,S).data;
  selMask = new Uint8ClampedArray(S*S);
  selCount = 0;
  for(var i=0;i<S*S;i++){
    var a=data[i*4+3];
    selMask[i]=a;
    if(a) selCount++;
  }
  if(!selCount){
    selMask=null;
    sctx.clearRect(0,0,S,S);
    setAdjustEnabled(false);
    adjustBase=null; selIdx=null; adjDirty=false;
    resetAdjustSliders();
    setStatus("no selection");
    return;
  }
  selInfo.textContent = selCount.toLocaleString()+" px";
  setAdjustEnabled(true);
  adjustBase=null; selIdx=null; adjDirty=false;
  resetAdjustSliders();
  renderSelection();
  setStatus(selCount.toLocaleString()+" px selected");
}

function applySelectionShape(mode, draw){
  smctx.save();
  if(mode==="replace") smctx.clearRect(0,0,S,S);
  smctx.globalCompositeOperation = mode==="sub" ? "destination-out" : "source-over";
  smctx.fillStyle = "#ffffff";
  draw(smctx);
  smctx.restore();
  finishSelection();
}

function clearSelectionInternal(){
  smctx.clearRect(0,0,S,S);
  selMask=null; selCount=0;
  sctx.clearRect(0,0,S,S);
  setAdjustEnabled(false);
  adjustBase=null; selIdx=null; adjDirty=false;
  resetAdjustSliders();
}
function selectAll(){ applySelectionShape("replace", function(c){ c.fillRect(0,0,S,S); }); }
function selectBodyMap(){ applySelectionShape(selMode, function(c){ c.fillRect(0,0,BODY_MAP,BODY_MAP); }); }
function clearSelection(){
  if(adjDirty) applyAdjust();
  clearSelectionInternal();
  setStatus("deselected");
}

function drawRectPreview(a,b){
  sctx.clearRect(0,0,S,S);
  var x=Math.min(a.x,b.x), y=Math.min(a.y,b.y);
  var w=Math.abs(a.x-b.x), h=Math.abs(a.y-b.y);
  sctx.save();
  sctx.strokeStyle="rgba(255,255,255,.95)";
  sctx.lineWidth=1;
  sctx.setLineDash([4,3]);
  sctx.strokeRect(x+.5,y+.5,w,h);
  sctx.restore();
}
function drawLassoPreview(){
  if(lassoPts.length<2) return;
  sctx.clearRect(0,0,S,S);
  sctx.save();
  sctx.strokeStyle="rgba(255,255,255,.95)";
  sctx.lineWidth=1;
  sctx.setLineDash([4,3]);
  sctx.beginPath();
  sctx.moveTo(lassoPts[0].x,lassoPts[0].y);
  for(var i=1;i<lassoPts.length;i++) sctx.lineTo(lassoPts[i].x,lassoPts[i].y);
  sctx.stroke();
  sctx.restore();
}
function wandSelect(x,y){
  x=Math.floor(x); y=Math.floor(y);
  if(x<0||y<0||x>=S||y>=S) return;
  var data=actx.getImageData(0,0,S,S).data;
  var i0=(y*S+x)*4;
  var sr=data[i0], sg=data[i0+1], sb=data[i0+2];
  var seen=new Uint8Array(S*S);
  var sel=new Uint8Array(S*S);
  var stack=[y*S+x]; seen[y*S+x]=1;
  while(stack.length){
    var p=stack.pop(), i=p*4;
    if(Math.abs(data[i]-sr)>wandTol||Math.abs(data[i+1]-sg)>wandTol||Math.abs(data[i+2]-sb)>wandTol) continue;
    sel[p]=1;
    var px=p%S, py=(p/S)|0;
    if(px>0&&!seen[p-1]){seen[p-1]=1;stack.push(p-1);}
    if(px<S-1&&!seen[p+1]){seen[p+1]=1;stack.push(p+1);}
    if(py>0&&!seen[p-S]){seen[p-S]=1;stack.push(p-S);}
    if(py<S-1&&!seen[p+S]){seen[p+S]=1;stack.push(p+S);}
  }
  var tmp=document.createElement("canvas"); tmp.width=tmp.height=S;
  var tctx=tmp.getContext("2d");
  var mdata=tctx.createImageData(S,S);
  for(var p2=0;p2<S*S;p2++){
    if(sel[p2]){ var j=p2*4; mdata.data[j]=255;mdata.data[j+1]=255;mdata.data[j+2]=255;mdata.data[j+3]=255; }
  }
  tctx.putImageData(mdata,0,0);
  smctx.save();
  if(selMode==="replace") smctx.clearRect(0,0,S,S);
  smctx.globalCompositeOperation = selMode==="sub" ? "destination-out" : "source-over";
  smctx.drawImage(tmp,0,0);
  smctx.restore();
  finishSelection();
}

/* ---------------- adjustments ---------------- */
function adjVals(){
  return {
    hue: (+document.getElementById("adjHue").value)*Math.PI/180,
    sat: 1 + (+document.getElementById("adjSat").value)/100,
    light: (+document.getElementById("adjLight").value)/100*0.5,
    con: 1 + (+document.getElementById("adjCon").value)/100,
    black: (+document.getElementById("adjBlack").value)/100,
    white: (+document.getElementById("adjWhite").value)/100,
    gamma: (+document.getElementById("adjGamma").value)/100
  };
}
function srgbToLinear(c){ return c<=0.04045 ? c/12.92 : Math.pow((c+0.055)/1.055,2.4); }
function linearToSrgb(c){ c=Math.max(0,Math.min(1,c)); return c<=0.0031308 ? c*12.92 : 1.055*Math.pow(c,1/2.4)-0.055; }
function rgbToOklab(r,g,b){
  var l=0.4122214708*r+0.5363325363*g+0.0514459929*b;
  var m=0.2119034982*r+0.6806995451*g+0.1073969566*b;
  var s=0.0883024619*r+0.2817188376*g+0.6299787005*b;
  var l_=Math.cbrt(l), m_=Math.cbrt(m), s_=Math.cbrt(s);
  return [0.2104542553*l_+0.7936177850*m_-0.0040720468*s_,
          1.9779984951*l_-2.4285922050*m_+0.4505937099*s_,
          0.0259040371*l_+0.7827717662*m_-0.8086757660*s_];
}
function oklabToRgb(L,a,b){
  var l_=L+0.3963377774*a+0.2158037573*b;
  var m_=L-0.1055613458*a-0.0638541728*b;
  var s_=L-0.0894841775*a-1.2914855480*b;
  var l=l_*l_*l_, m=m_*m_*m_, s=s_*s_*s_;
  return [ 4.0767416621*l-3.3077115913*m+0.2309699292*s,
          -1.2684380046*l+2.6097574011*m-0.3413193965*s,
          -0.0041960863*l-0.7034186147*m+1.7076147010*s ];
}
function captureAdjustBase(){
  adjustBase=actx.getImageData(0,0,S,S);
  var d=adjustBase.data;
  var idx=[], al=[], LL=[], AA=[], BB=[];
  for(var p=0;p<S*S;p++){
    var a=selMask[p];
    if(!a) continue;
    var j=p*4;
    var r=srgbToLinear(d[j]/255), g=srgbToLinear(d[j+1]/255), b=srgbToLinear(d[j+2]/255);
    var lab=rgbToOklab(r,g,b);
    idx.push(p); al.push(a/255); LL.push(lab[0]); AA.push(lab[1]); BB.push(lab[2]);
  }
  selIdx=Int32Array.from(idx); selAlpha=Float32Array.from(al);
  selL=Float32Array.from(LL); selA=Float32Array.from(AA); selB=Float32Array.from(BB);
}
function applyAdjustment(){
  if(!selCount) return;
  if(!adjustBase) captureAdjustBase();
  if(!adjustBase) return;
  var v=adjVals();
  var img=new ImageData(new Uint8ClampedArray(adjustBase.data),S,S);
  var d=img.data, base=adjustBase.data;
  var wl=Math.max(0.001, v.white-v.black);
  for(var k=0;k<selIdx.length;k++){
    var p=selIdx[k], j=p*4;
    var L=selL[k]+v.light;
    L=(L-0.5)*v.con+0.5;
    L=(L-v.black)/wl;
    if(L<0) L=0;
    L=Math.pow(L, 1/Math.max(0.1,v.gamma));
    var a=selA[k], b=selB[k];
    var C=Math.sqrt(a*a+b*b)*v.sat;
    var h=Math.atan2(b,a)+v.hue;
    var rgb=oklabToRgb(L, C*Math.cos(h), C*Math.sin(h));
    var nr=linearToSrgb(rgb[0])*255, ng=linearToSrgb(rgb[1])*255, nb=linearToSrgb(rgb[2])*255;
    var al=selAlpha[k];
    d[j]   = Math.round(base[j]  +(nr-base[j])*al);
    d[j+1] = Math.round(base[j+1]+(ng-base[j+1])*al);
    d[j+2] = Math.round(base[j+2]+(nb-base[j+2])*al);
    d[j+3] = 255;
  }
  actx.putImageData(img,0,0);
  texDirty=true; adjDirty=true;
  setAdjustButtons(true);
  adjHint.textContent="Live preview. Apply to commit, Cancel to revert.";
}
function queueAdjust(){
  updateAdjLabels();
  if(adjustQueued) return;
  adjustQueued=true;
  requestAnimationFrame(function(){ adjustQueued=false; applyAdjustment(); });
}
function applyAdjust(){
  if(!adjDirty) return;
  if(adjustBase){
    if(undoStack.length>=20) undoStack.shift();
    undoStack.push(adjustBase);
    redoStack.length=0;
    syncUndo();
  }
  adjustBase=null; selIdx=null; adjDirty=false;
  resetAdjustSliders();
  adjHint.textContent="Applied. Adjust again or deselect.";
  setStatus("adjustment applied");
  texDirty=true;
}
function cancelAdjust(){
  if(adjustBase) actx.putImageData(adjustBase,0,0);
  adjustBase=null; selIdx=null; adjDirty=false;
  resetAdjustSliders();
  adjHint.textContent="Reverted. Pick a selection tool or adjust again.";
  setStatus("adjustment cancelled");
  texDirty=true;
}

/* ---------------- pointer ---------------- */
atlas.addEventListener("pointerdown", function(e){
  if(!original) return;
  e.preventDefault();
  try{ atlas.setPointerCapture(e.pointerId); }catch(_){}
  var p = ptr(e);
  if(isSelectTool(tool)){
    if(adjDirty) applyAdjust();
    selMode = e.shiftKey ? "add" : (e.altKey ? "sub" : "replace");
    if(tool === "bodymap"){ selectBodyMap(); return; }
    if(tool === "wand"){ wandSelect(p.x,p.y); return; }
    if(tool === "rect"){ selDragging=true; selStart=p; selEnd=p; sctx.clearRect(0,0,S,S); return; }
    if(tool === "lasso"){ selDragging=true; lassoPts=[p]; sctx.clearRect(0,0,S,S); return; }
    return;
  }
  if(selCount){ if(adjDirty) applyAdjust(); clearSelectionInternal(); }
  if(tool === "picker"){ pick(p.x,p.y); return; }
  pushUndo();
  if(tool === "fill"){ fill(p.x,p.y); commit(); return; }
  drawing = true; lastX = p.x; lastY = p.y;
  if(tool === "eraser") erase(p.x,p.y,p.x,p.y);
  else stroke(p.x,p.y,p.x,p.y);
  commit();
});
atlas.addEventListener("pointermove", function(e){
  if(isSelectTool(tool)) cursor.style.display = "none";
  else moveCursor(e);
  var p = ptr(e);
  if(selDragging){
    if(tool === "rect"){ selEnd=p; drawRectPreview(selStart,p); }
    else if(tool === "lasso"){ lassoPts.push(p); drawLassoPreview(); }
    return;
  }
  if(!drawing) return;
  if(tool === "eraser") erase(lastX,lastY,p.x,p.y);
  else stroke(lastX,lastY,p.x,p.y);
  lastX = p.x; lastY = p.y;
  commit();
});
window.addEventListener("pointerup", function(){
  if(selDragging){
    selDragging=false;
    if(tool === "rect" && selStart && selEnd){
      var x=Math.min(selStart.x,selEnd.x), y=Math.min(selStart.y,selEnd.y);
      var w=Math.abs(selStart.x-selEnd.x), h=Math.abs(selStart.y-selEnd.y);
      if(w<1) w=1;
      if(h<1) h=1;
      applySelectionShape(selMode, function(c){ c.fillRect(x,y,w,h); });
    } else if(tool === "lasso" && lassoPts.length>2){
      applySelectionShape(selMode, function(c){
        c.beginPath();
        c.moveTo(lassoPts[0].x,lassoPts[0].y);
        for(var i=1;i<lassoPts.length;i++) c.lineTo(lassoPts[i].x,lassoPts[i].y);
        c.closePath();
        c.fill();
      });
    }
    selStart=null; selEnd=null; lassoPts=[];
    return;
  }
  drawing=false;
});
atlas.addEventListener("pointerleave", function(){ cursor.style.display = "none"; });

function moveCursor(e){
  var r = atlas.getBoundingClientRect();
  var d = Math.max(6, toolSize()*r.width/S);
  cursor.style.width = d+"px"; cursor.style.height = d+"px";
  cursor.style.left = (e.clientX-r.left)+"px";
  cursor.style.top = (e.clientY-r.top)+"px";
  cursor.style.display = "block";
}

/* ---------------- tools / colors ---------------- */
document.querySelectorAll(".tool").forEach(function(b){
  b.addEventListener("click", function(){
    document.querySelectorAll(".tool").forEach(function(x){ x.classList.remove("active"); });
    b.classList.add("active");
    tool = b.dataset.tool;
    if(isSelectTool(tool)){
      cursor.style.display = "none";
      if(tool === "wand"){
        sizeLabel.textContent = "TOL";
        sizeInput.min = 1; sizeInput.max = 80; sizeInput.value = wandTol;
        sizeVal.textContent = wandTol;
        setStatus("wand Â· tolerance " + wandTol);
      } else {
        sizeLabel.textContent = "SIZE";
        sizeInput.min = 1; sizeInput.max = 40; sizeInput.value = brushSize;
        sizeVal.textContent = brushSize;
        setStatus(tool + " selection");
      }
    } else {
      sizeLabel.textContent = "SIZE";
      sizeInput.min = 1; sizeInput.max = 40; sizeInput.value = brushSize;
      sizeVal.textContent = brushSize;
      setStatus(tool + (tool === "pencil" ? " Â· 1 px" : " Â· "+brushSize+" px"));
    }
  });
});
function setColor(c){
  color = c;
  colorInput.value = c;
  document.querySelectorAll(".sw").forEach(function(s){
    s.classList.toggle("active", s.dataset.color.toLowerCase() === c.toLowerCase());
  });
}
document.querySelectorAll(".sw").forEach(function(s){
  s.addEventListener("click", function(){ setColor(s.dataset.color); });
});
colorInput.addEventListener("input", function(e){ setColor(e.target.value); });
sizeInput.addEventListener("input", function(){
  var v = +sizeInput.value;
  sizeVal.textContent = v;
  if(tool === "wand"){ wandTol = v; setStatus("wand Â· tolerance "+v); }
  else { brushSize = v; setStatus(tool + " Â· " + v + " px"); }
});
coverage.addEventListener("change", function(){ mask.classList.toggle("on", coverage.checked); });

/* selection / adjustment controls */
["adjHue","adjSat","adjLight","adjCon","adjBlack","adjWhite","adjGamma"].forEach(function(id){
  document.getElementById(id).addEventListener("input", queueAdjust);
});
adjApply.addEventListener("click", applyAdjust);
adjCancel.addEventListener("click", cancelAdjust);
document.getElementById("adjBody").addEventListener("click", function(){
  if(adjDirty) applyAdjust();
  selMode = "replace"; selectBodyMap();
});
document.getElementById("adjAll").addEventListener("click", function(){
  if(adjDirty) applyAdjust();
  selMode = "replace"; selectAll();
});
document.getElementById("adjNone").addEventListener("click", clearSelection);
setAdjustEnabled(false);
resetAdjustSliders();

undoBtn.addEventListener("click", function(){
  if(adjustBase){ cancelAdjust(); return; }
  if(!undoStack.length) return;
  redoStack.push(actx.getImageData(0,0,S,S));
  actx.putImageData(undoStack.pop(),0,0);
  adjustBase=null; adjDirty=false; resetAdjustSliders();
  commit(); syncUndo(); setStatus("undo");
});
redoBtn.addEventListener("click", function(){
  if(adjustBase){ cancelAdjust(); return; }
  if(!redoStack.length) return;
  undoStack.push(actx.getImageData(0,0,S,S));
  actx.putImageData(redoStack.pop(),0,0);
  adjustBase=null; adjDirty=false; resetAdjustSliders();
  commit(); syncUndo(); setStatus("redo");
});
document.getElementById("reset").addEventListener("click", function(){
  if(!original) return;
  if(adjustBase) cancelAdjust();
  clearSelectionInternal();
  pushUndo();
  actx.putImageData(original,0,0);
  commit(); setStatus("reset to shipped atlas");
});
document.getElementById("download").addEventListener("click", function(){
  atlas.toBlob(function(blob){
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "hippogriff-atlas-painted.png";
    a.click();
    setTimeout(function(){ URL.revokeObjectURL(a.href); }, 2000);
  }, "image/png");
});

/* ---------------- uv coverage mask ---------------- */
function buildMask(){
  mctx.clearRect(0,0,S,S);
  mctx.fillStyle = "rgba(121,180,198,0.17)";
  var uv = mesh.uv, idx = mesh.idx;
  mctx.beginPath();
  var n = 0;
  for(var f=0; f<mesh.nf; f++){
    var a = idx[3*f], b = idx[3*f+1], c = idx[3*f+2];
    mctx.moveTo(uv[2*a]*S, uv[2*a+1]*S);
    mctx.lineTo(uv[2*b]*S, uv[2*b+1]*S);
    mctx.lineTo(uv[2*c]*S, uv[2*c+1]*S);
    mctx.closePath();
    if((++n) % 1200 === 0){ mctx.fill(); mctx.beginPath(); }
  }
  mctx.fill();
}

/* ---------------- webgl ---------------- */
var GL = null;
var yaw = 0.92, pitch = 0.20, dist = 1.85;

function initGL(){
  var canvas = document.getElementById("glCanvas");
  var gl = canvas.getContext("webgl", {antialias:true, alpha:true});
  if(!gl){
    document.getElementById("glFallback").classList.add("on");
    return;
  }
  if(!gl.getExtension("OES_element_index_uint")){
    var ff = document.getElementById("glFallback");
    ff.classList.add("on");
    ff.textContent = "WebGL 32-bit indices are not supported in this browser.";
    return;
  }
  try{
    var vs = "attribute vec3 aPos; attribute vec2 aUV; uniform mat4 uMVP; varying vec2 vUV;" +
             "void main(){ vUV=aUV; gl_Position=uMVP*vec4(aPos,1.0); }";
    var fs = "precision mediump float; varying vec2 vUV; uniform sampler2D uTex;" +
             "void main(){ vec4 c=texture2D(uTex,vUV); gl_FragColor=vec4(c.rgb,1.0); }";
    function sh(t,s){
      var o = gl.createShader(t);
      gl.shaderSource(o,s); gl.compileShader(o);
      if(!gl.getShaderParameter(o,gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o));
      return o;
    }
    var prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, vs));
    gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, fs));
    gl.bindAttribLocation(prog, 0, "aPos");
    gl.bindAttribLocation(prog, 1, "aUV");
    gl.linkProgram(prog);
    if(!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));

    var posBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
    gl.bufferData(gl.ARRAY_BUFFER, mesh.pos, gl.STATIC_DRAW);
    var uvBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, uvBuf);
    gl.bufferData(gl.ARRAY_BUFFER, mesh.uv, gl.STATIC_DRAW);
    var idxBuf = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, mesh.idx, gl.STATIC_DRAW);

    var tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, atlas);
    texDirty = false;

    GL = {gl:gl, canvas:canvas, prog:prog, posBuf:posBuf, uvBuf:uvBuf, idxBuf:idxBuf,
          tex:tex, uMVP:gl.getUniformLocation(prog,"uMVP"), uTex:gl.getUniformLocation(prog,"uTex")};
    bindOrbit(canvas);
    requestAnimationFrame(loop);
  }catch(e){
    console.error(e);
    var f = document.getElementById("glFallback");
    f.classList.add("on");
    f.textContent = "WebGL error: " + e.message;
  }
}

function bindOrbit(canvas){
  var drag = false, px = 0, py = 0;
  canvas.addEventListener("pointerdown", function(e){
    drag = true; px = e.clientX; py = e.clientY;
    try{ canvas.setPointerCapture(e.pointerId); }catch(_){}
  });
  canvas.addEventListener("pointermove", function(e){
    if(!drag) return;
    yaw -= (e.clientX-px)*0.008;
    pitch += (e.clientY-py)*0.008;
    pitch = Math.max(-1.35, Math.min(1.35, pitch));
    px = e.clientX; py = e.clientY;
  });
  canvas.addEventListener("pointerup", function(){ drag = false; });
  canvas.addEventListener("pointercancel", function(){ drag = false; });
  canvas.addEventListener("wheel", function(e){
    e.preventDefault();
    dist *= Math.exp(e.deltaY*0.0012);
    dist = Math.max(1.25, Math.min(4.2, dist));
  }, {passive:false});
}

function perspective(f,a,n,z){
  var t = 1/Math.tan(f/2), nf = 1/(n-z);
  return new Float32Array([t/a,0,0,0, 0,t,0,0, 0,0,(z+n)*nf,-1, 0,0,2*z*n*nf,0]);
}
function lookAt(e,c,u){
  var zx=e[0]-c[0], zy=e[1]-c[1], zz=e[2]-c[2];
  var zl=Math.hypot(zx,zy,zz)||1; zx/=zl; zy/=zl; zz/=zl;
  var xx=u[1]*zz-u[2]*zy, xy=u[2]*zx-u[0]*zz, xz=u[0]*zy-u[1]*zx;
  var xl=Math.hypot(xx,xy,xz)||1; xx/=xl; xy/=xl; xz/=xl;
  var yx=zy*xz-zz*xy, yy=zz*xx-zx*xz, yz=zx*xy-zy*xx;
  return new Float32Array([xx,yx,zx,0, xy,yy,zy,0, xz,yz,zz,0,
    -(xx*e[0]+xy*e[1]+xz*e[2]), -(yx*e[0]+yy*e[1]+yz*e[2]), -(zx*e[0]+zy*e[1]+zz*e[2]), 1]);
}
function mul(a,b){
  var o = new Float32Array(16);
  for(var c=0;c<4;c++) for(var r=0;r<4;r++){
    o[c*4+r] = a[r]*b[c*4] + a[4+r]*b[c*4+1] + a[8+r]*b[c*4+2] + a[12+r]*b[c*4+3];
  }
  return o;
}
function loop(){
  if(!GL) return;
  var gl = GL.gl, canvas = GL.canvas;
  var dpr = Math.min(2, window.devicePixelRatio || 1);
  var w = Math.max(1, Math.round(canvas.clientWidth*dpr));
  var h = Math.max(1, Math.round(canvas.clientHeight*dpr));
  if(canvas.width !== w || canvas.height !== h){ canvas.width = w; canvas.height = h; }
  gl.viewport(0,0,w,h);
  gl.clearColor(0,0,0,0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  if(texDirty){
    gl.bindTexture(gl.TEXTURE_2D, GL.tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, atlas);
    texDirty = false;
  }
  gl.enable(gl.DEPTH_TEST);
  gl.disable(gl.CULL_FACE);
  gl.useProgram(GL.prog);
  var eye = [Math.sin(yaw)*Math.cos(pitch)*dist, Math.sin(pitch)*dist, Math.cos(yaw)*Math.cos(pitch)*dist];
  var m = mul(perspective(45*Math.PI/180, w/h, 0.01, 100),
              lookAt(eye, [0,0,0], [0,1,0]));
  gl.uniformMatrix4fv(GL.uMVP, false, m);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, GL.tex);
  gl.uniform1i(GL.uTex, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, GL.posBuf);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, GL.uvBuf);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, GL.idxBuf);
  gl.drawElements(gl.TRIANGLES, mesh.idx.length, gl.UNSIGNED_INT, 0);
  requestAnimationFrame(loop);
}
})();
</script>
</body>
</html>
"""

html = (TEMPLATE
        .replace("__IMG_ORIG__", ORIG)
        .replace("__IMG_SHIP__", SHIP)
        .replace("__IMG_STRIPS__", STRIPS)
        .replace("__IMG_HIDE__", IMG_HIDE)
        .replace("__IMG_SEAM__", IMG_SEAM)
        .replace("__IMG_RIGID__", IMG_RIGID)
        .replace("__IMG_HIDE_ATLAS__", IMG_HIDE_ATLAS)
        .replace("__IMG_SEAM_ATLAS__", IMG_SEAM_ATLAS)
        .replace("__IMG_RIGID_ATLAS__", IMG_RIGID_ATLAS)
        .replace("__IMG_RIGID_ATLAS_CROP__", IMG_RIGID_ATLAS_CROP)
        .replace("__IMG_READABLE__", IMG_READABLE)
        .replace("__IMG_READABLE_ATLAS__", IMG_READABLE_ATLAS)
        .replace("__IMG_PATTERN_ATLAS__", IMG_PATTERN_ATLAS)
        .replace("__IMG_PAPER_ATLAS__", IMG_PAPER_ATLAS)
        .replace("__C2_SRC__", C2_SRC)
        .replace("__C2_CARDS__", C2_CARDS)
        .replace("__C2_TABLE__", C2_TABLE)
        .replace("__IMG_ORDER_WHOLE__", IMG_ORDER_WHOLE)
        .replace("__IMG_ORDER_WHOLE_ATLAS__", IMG_ORDER_WHOLE_ATLAS)
        .replace("__IMG_ORDER_PARTS__", IMG_ORDER_PARTS)
        .replace("__IMG_ORDER_PARTS_ATLAS__", IMG_ORDER_PARTS_ATLAS)
        .replace("__IMG_ORDER_BOX__", IMG_ORDER_BOX)
        .replace("__IMG_ORDER_BOX_ATLAS__", IMG_ORDER_BOX_ATLAS)
        .replace("__IMG_K10_1K__", IMG_K10_1K)
        .replace("__IMG_K10_1K_ATLAS__", IMG_K10_1K_ATLAS)
        .replace("__IMG_K10_2K__", IMG_K10_2K)
        .replace("__IMG_K10_2K_ATLAS__", IMG_K10_2K_ATLAS)
        .replace("__IMG_K10_4K__", IMG_K10_4K)
        .replace("__IMG_K10_4K_ATLAS__", IMG_K10_4K_ATLAS)
        .replace("__IMG_K150__", IMG_K150)
        .replace("__IMG_K150_ATLAS__", IMG_K150_ATLAS)
        .replace("__IMG_CURV_CAB__", IMG_CURV_CAB)
        .replace("__IMG_CURV_CAB_ATLAS__", IMG_CURV_CAB_ATLAS)
        .replace("__IMG_CURV_HIPPO__", IMG_CURV_HIPPO)
        .replace("__IMG_CURV_HIPPO_ATLAS__", IMG_CURV_HIPPO_ATLAS)
        .replace("__IMG_SWEEP__", IMG_SWEEP)
        .replace("__IMG_SWEEP_ATLAS__", IMG_SWEEP_ATLAS)
        .replace("__IMG_STRIPE__", IMG_STRIPE)
        .replace("__IMG_STRIPE_ATLAS__", IMG_STRIPE_ATLAS)
        .replace("__IMG_REPAIR__", IMG_REPAIR)
        .replace("__IMG_REPAIR_ATLAS__", IMG_REPAIR_ATLAS)
        .replace("__IMG_PAINTBALL__", IMG_PAINTBALL)
        .replace("__IMG_PAINTBALL_ATLAS__", IMG_PAINTBALL_ATLAS)
        .replace("__IMG_PB4__", IMG_PB4)
        .replace("__IMG_PB4_ATLAS__", IMG_PB4_ATLAS)
        .replace("__IMG_PF_CAB__", IMG_PF_CAB)
        .replace("__IMG_PF_HIPPO__", IMG_PF_HIPPO)
        .replace("__IMG_C3_SRC__", IMG_C3_SRC)
        .replace("__IMG_C3_PB__", IMG_C3_PB)
        .replace("__IMG_C3_ATLAS__", IMG_C3_ATLAS)
        .replace("__IMG_PB_EXPLAINER__", IMG_PB_EXPLAINER)
        .replace("__IMG_HIPPO_FRAG__", IMG_HIPPO_FRAG)
        .replace("__IMG_DUSTOFF__", IMG_DUSTOFF)
        .replace("__IMG_DUSTOFF_ATLAS__", IMG_DUSTOFF_ATLAS)
        .replace("__IMG_HYBRID__", IMG_HYBRID)
        .replace("__IMG_HYBRID_RENDER__", IMG_HYBRID_RENDER)
        .replace("__IMG_PARETO__", IMG_PARETO)
        .replace("__IMG_EYE__", IMG_EYE)
        .replace("__IMG_EYE_CONTACT__", IMG_EYE_CONTACT)
        .replace("__IMG_REEB__", IMG_REEB)
        .replace("__IMG_HYBRID_ATLAS__", IMG_HYBRID_ATLAS)
        .replace("__IMG_PARETO_ATLASES__", IMG_PARETO_ATLASES)
        .replace("__IMG_EYE_ATLASES__", IMG_EYE_ATLASES)
        .replace("__IMG_REEB_ATLAS__", IMG_REEB_ATLAS)
        .replace("__IMG_SUM_WINNERS__", IMG_SUM_WINNERS)
        .replace("__IMG_SUM_TRADEOFF__", IMG_SUM_TRADEOFF)
        .replace("__IMG_SUM_ROADMAP__", IMG_SUM_ROADMAP)
        .replace("__IMG_H10__", IMG_H10)
        .replace("__IMG_H10_ATLAS__", IMG_H10_ATLAS)
        .replace("__IMG_CAB_EYE__", IMG_CAB_EYE)
        .replace("__IMG_CAB_EYE_CHART__", IMG_CAB_EYE_CHART)
        .replace("__IMG_XATLAS__", IMG_XATLAS)
        .replace("__IMG_BOUNDARY__", IMG_BOUNDARY)
        .replace("__IMG_CAMCURVE__", IMG_CAMCURVE)
        .replace("__IMG_DEFORM__", IMG_DEFORM)
        .replace("__IMG_HUMAN__", IMG_HUMAN)
        .replace("__IMG_PAN_QUALITY__", IMG_PAN_QUALITY)
        .replace("__IMG_PAN_RENDERS__", IMG_PAN_RENDERS)
        .replace("__IMG_PAN_ATLASES__", IMG_PAN_ATLASES)
        .replace("__IMG_LDP_LAYERS__", IMG_LDP_LAYERS)
        .replace("__IMG_LDP_RENDERS__", IMG_LDP_RENDERS)
        .replace("__IMG_LDP_ATLASES__", IMG_LDP_ATLASES)
        .replace("__IMG_LDP_QUALITY__", IMG_LDP_QUALITY)
        .replace("__IMG_FINAL__", IMG_FINAL)
        .replace("__IMG_VCOL_COMPARE__", IMG_VCOL_COMPARE)
        .replace("__IMG_VCOL_BYTES__", IMG_VCOL_BYTES)
        .replace("__IMG_VCOL_BREAKDOWN__", IMG_VCOL_BREAKDOWN)
        .replace("__IMG_REFCHAIN__", IMG_REFCHAIN)
        .replace("__IMG_COMPRESS__", IMG_COMPRESS)
        .replace("__IMG_TRANSFER__", IMG_TRANSFER)
        .replace("__IMG_COV_INITIAL__", IMG_COV_INITIAL)
        .replace("__IMG_COV_CURVE__", IMG_COV_CURVE)
        .replace("__IMG_COV_CAM__", IMG_COV_CAM)
        .replace("__IMG_COV_CUT__", IMG_COV_CUT)
        .replace("__IMG_COV_OVER__", IMG_COV_OVER)
        .replace("__IMG_SMART_RENDERS__", IMG_SMART_RENDERS)
        .replace("__IMG_SMART_GROUPS__", IMG_SMART_GROUPS)
        .replace("__IMG_REGION_BEFORE__", IMG_REGION_BEFORE)
        .replace("__IMG_REGION_AFTER__", IMG_REGION_AFTER)
        .replace("__IMG_REGION_PART__", IMG_REGION_PART)
        .replace("__IMG_REGION_35__", IMG_REGION_35)
        .replace("__MANIFEST_JSON__", MANIFEST_JSON)
        .replace("__MESH_B64__", MESH_B64)
        .replace("__ATLAS_PNG__", ATLAS_PNG))

OUT.write_text(html, encoding="utf-8")
print(f"\nwrote {OUT} ({OUT.stat().st_size/1024/1024:.2f} MB)")

