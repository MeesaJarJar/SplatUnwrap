"""Build the distributable zip for the traditional auto-unwraps.

Files are added under flat names; the lab README is rewritten so its relative links
work at the archive root.
"""
import json
import zipfile
from pathlib import Path

ROOT = Path(r"D:\repos\Novel")
OUT = ROOT / "out/traditional"
ZIP = OUT / "hippogriff_8island_unwraps.zip"

FILES = [
    "hippogriff_retopo_8islands.glb",
    "hippogriff_retopo_8islands_atlas.png",
    "hippogriff_retopo_8islands_render.png",
    "fiveview.glb", "fiveview_atlas.png", "fiveview_render.png", "fiveview_report.json",
    "conformal.glb", "conformal_atlas.png", "conformal_render.png", "conformal_report.json",
    "partkit_atlas.png", "partkit_render.png", "partkit_report.json",
    "partkit_k5_report.json", "partkit_k8_report.json", "partkit_k12_report.json",
    "compare.png",
]


def readme() -> str:
    text = (ROOT / "traditional/README.md").read_text(encoding="utf-8")
    text = text.replace("](../out/traditional/", "](").replace("`out/traditional/", "`")
    text = text.replace("`{partkit,fiveview,conformal}.glb`",
                        "`hippogriff_retopo_8islands.glb`, `fiveview.glb`, `conformal.glb`")
    header = (
        "# Royal Hippogriff - retopo UV unwrap package\n\n"
        "Double-click `hippogriff_retopo_8islands.glb` or drop it into any glTF viewer to see the\n"
        "shipped result: a 299,982-triangle retopo with 8 UV islands and one 4096x4096 diffuse atlas.\n\n"
        "| file | what it is |\n|---|---|\n"
        "| `hippogriff_retopo_8islands.glb` | **shipped result** - PartKit, 8 islands, unlit 4K atlas |\n"
        "| `hippogriff_retopo_8islands_atlas.png` / `_render.png` | the atlas and a Blender render |\n"
        "| `fiveview.glb`, `conformal.glb` | the other two prototypes, 5 islands each |\n"
        "| `compare.png` | renders + atlases side by side |\n"
        "| `partkit_k{5,8,12}_report.json` | the island-budget sweep behind the 8-island choice |\n\n"
        "---\n\n"
    )
    return header + text


def main() -> None:
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("README.md", readme())
        for name in FILES:
            p = OUT / name
            if not p.exists():
                raise SystemExit(f"missing {p}")
            z.write(p, name)
    sizes = {i.filename: i.file_size for i in zipfile.ZipFile(ZIP).infolist()}
    print(f"{ZIP}  {ZIP.stat().st_size / 1048576:.1f} MB")
    for n, s in sizes.items():
        print(f"  {n:<40} {s / 1048576:6.2f} MB")


if __name__ == "__main__":
    main()
