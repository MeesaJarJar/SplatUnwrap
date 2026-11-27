"""Layer map, galleries and quality chart for the layered depth panorama."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/case008"
BG = "#0a0b0d"; TEXT = "#e9e7e2"; MUTED = "#8e9299"; GOLD = "#d9a05b"

PANELS = [
    ("../case007/pan_sphere_render.png", "SPHERE · 1 CHART",
     "ΔE 0.00115 · 0.16% overlap", "../case007/pan_sphere_atlas_1024.png"),
    ("ldp_box_cube_4096_render.png", "BOX · CUBE · 6 CHARTS",
     "ΔE 0.000925 · 0.00% overlap", "ldp_box_cube_4096_atlas_1024.png"),
    ("ldp_hippo_eq_c1_render.png", "HIPPO · LDP · 6 CHARTS",
     "ΔE 0.01620 · 3.91% seam · 187 islands", "ldp_hippo_eq_c1_atlas_1024.png"),
    ("ldp_hippo_cube_s3_4096_render.png", "HIPPO · LDP CUBE · 36 CHARTS",
     "ΔE 0.01608 · 2.99% overlap · 8.61% seam", "ldp_hippo_cube_s3_4096_atlas_1024.png"),
    ("ldp_cabinet_eq_c1_render.png", "CABINET · LDP · 6 CHARTS",
     "ΔE 0.01341 · 1.69% seam · 71 islands", "ldp_cabinet_eq_c1_atlas_1024.png"),
    ("../case007/pan_hippo_single_render.png", "HIPPO · SINGLE · FAILURE",
     "ΔE 0.07150 · 96.57% overlap", "../case007/pan_hippo_single_4096_atlas_1024.png"),
]


def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except Exception:
        return ImageFont.load_default()


def sheet(paths, out, size=600, cap=64):
    canvas = Image.new("RGB", (size * 2, (size + cap) * 3), (10, 11, 13))
    d = ImageDraw.Draw(canvas)
    for i, (path, title, sub) in enumerate(paths):
        r, c = divmod(i, 2)
        x, y = c * size, r * (size + cap)
        im = Image.open(OUT / path).convert("RGB").resize((size, size), Image.LANCZOS)
        canvas.paste(im, (x, y + cap))
        d.text((x + 14, y + 12), title, fill=(217, 160, 91), font=font(15))
        d.text((x + 14, y + 36), sub, fill=(142, 146, 153), font=font(11))
    canvas.save(out, optimize=True)
    print("wrote", out, canvas.size)


def screen(p, cam=(1.0, 0.55, 1.0), up=(0, 1, 0)):
    f = -np.asarray(cam, float)
    f /= np.linalg.norm(f)
    up = np.asarray(up, float)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return np.stack([p @ r, p @ u], 1), p @ f


def layer_map():
    import sys
    sys.path.insert(0, str(ROOT))
    from novel.layered import cleanup_layers, smooth_labels

    d = np.load(ROOT / "work/hippo_150000.npz")
    pos, tri = d["pos"], d["tri"]
    ld = np.load(ROOT / "work/ldp_hippo_layers.npz")
    layer = smooth_labels(ld["layer"], tri, int(ld["nlayers"]), 3)
    layer = cleanup_layers(layer, tri)
    nlayers = int(layer.max()) + 1
    cent = pos[tri].mean(1)
    xy, depth = screen(cent)
    order = np.argsort(depth)
    pal = plt.cm.tab10(np.arange(6) % 10)

    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#22252a",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 2, figsize=(12, 5.2), dpi=150)
    for ax in axs:
        ax.set_facecolor(BG)
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color("#22252a")

    ax = axs[0]
    th = np.linspace(-1.2, 1.2, 160)
    for r, c in [(1.0, "#b5544a"), (0.7, "#5a7fb5"), (0.45, "#5f8f6f")]:
        ax.plot(r * np.cos(th), r * np.sin(th), color=c, lw=2)
    ax.plot([0, 1.25], [0, 0], color=TEXT, lw=1)
    ax.scatter([0], [0], s=70, c=GOLD, zorder=5)
    for r, c, lab in [(0.45, "#5f8f6f", "L0"), (0.7, "#5a7fb5", "L1"),
                      (1.0, "#b5544a", "L2")]:
        ax.scatter([r], [0], s=55, c=c, zorder=5)
        ax.text(r + 0.03, 0.06, lab, color=c, fontsize=10)
    ax.text(0, -0.17, "centre", color=MUTED, fontsize=9, ha="center")
    ax.text(1.12, 1.04, "one ray, three crossings", color=MUTED,
            fontsize=9, ha="right")
    ax.set_aspect("equal")
    ax.set_title("THE RAY", loc="left", color=GOLD, fontsize=13,
                 fontweight="bold", pad=12)

    ax = axs[1]
    ax.scatter(xy[order, 0], xy[order, 1], s=0.6,
               c=pal[layer[order] % 10], linewidths=0)
    ax.set_aspect("equal"); ax.set_box_aspect(1)
    ax.set_title("THE SIX DEPTH RANKS", loc="left", color=GOLD, fontsize=13,
                 fontweight="bold", pad=12)
    ax.text(0.0, -0.13, "Depth rank per face after smoothing + cleanup; the ranks "
            "interleave at thin parts.", transform=ax.transAxes, color=MUTED,
            fontsize=8.5, va="top")
    handles = [plt.Line2D([], [], marker="o", ls="", color=pal[i % 10],
                          label=f"L{i}") for i in range(nlayers)]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.04),
              fontsize=8, frameon=False, labelcolor=MUTED, ncol=6,
              handletextpad=0.3, columnspacing=0.8)

    fig.suptitle("LAYERED DEPTH PANORAMA", x=0.03, y=1.0, ha="left",
                 color=GOLD, fontsize=18, fontweight="bold")
    fig.tight_layout()
    out = OUT / "ldp_layers.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", out)


def quality():
    names = ["sphere", "box\ncube", "hippo\neq", "hippo\ncube", "cabinet\neq", "hippo\nsingle"]
    charts = [1, 6, 6, 36, 6, 1]
    overlap = [0.16, 0.00, 3.14, 2.99, 1.51, 96.57]
    de = [0.00115, 0.000925, 0.01620, 0.01608, 0.01341, 0.07150]
    cols = [GOLD, GOLD, "#5f8f6f", "#5a7fb5", "#5f8f6f", "#b5544a"]
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                         "text.color": TEXT, "axes.edgecolor": "#2a2d33",
                         "font.family": "DejaVu Sans"})
    fig, axs = plt.subplots(1, 3, figsize=(14, 4.8), dpi=150)
    for ax in axs:
        ax.set_facecolor(BG)
        ax.tick_params(colors=MUTED, labelsize=8)
        ax.grid(axis="y", color="#1a1c20", lw=0.6)
    for ax, vals, title, fmt in [
            (axs[0], charts, "CHARTS", "{:.0f}"),
            (axs[1], overlap, "UV OVERLAP %", "{:.2f}"),
            (axs[2], de, "ΔE", "{:.4f}")]:
        ax.bar(range(6), vals, color=cols, width=0.62)
        ax.set_xticks(range(6)); ax.set_xticklabels(names, color=MUTED, fontsize=8)
        ax.set_title(title, loc="left", color=GOLD, fontsize=11, pad=8)
        for i, v in enumerate(vals):
            ax.text(i, v, fmt.format(v), ha="center", va="bottom",
                    color=TEXT, fontsize=7)
    fig.suptitle("LAYERED PANORAMA QUALITY", x=0.03, y=1.0, ha="left",
                 color=GOLD, fontsize=17, fontweight="bold")
    fig.text(0.03, 0.93, "One chart on a sphere; six on the hippogriff; the single "
             "centre still fails.", color=MUTED, fontsize=8)
    fig.tight_layout()
    out = OUT / "ldp_quality.png"
    fig.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    print("wrote", out)


def main():
    sheet([(p, t, s) for p, t, s, _ in PANELS], OUT / "ldp_renders.png")
    sheet([(a, t, s) for _, t, s, a in PANELS], OUT / "ldp_atlases.png")
    layer_map()
    quality()


if __name__ == "__main__":
    main()
