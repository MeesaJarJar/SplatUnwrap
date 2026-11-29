"""Smoke test: the dist assets, the chooser, and the site are present and usable."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import trimesh


def main():
    dist = ROOT / "dist"
    manifest = json.loads((dist / "manifest.json").read_text())
    assert manifest, "empty manifest"
    for name, meta in manifest.items():
        p = dist / name
        assert p.exists(), f"missing {name}"
        assert p.stat().st_size > 100_000, f"tiny {name}"
        m = trimesh.load(p, process=False)
        if hasattr(m, "geometry"):
            m = list(m.geometry.values())[0]
        assert len(m.faces) > 0, f"no faces in {name}"
    print(f"assets ok: {len(manifest)}")

    out = subprocess.run([sys.executable, str(ROOT / "choose.py"), "--list"],
                         capture_output=True, text=True, check=True).stdout
    assert "hippo_150k_colour.glb" in out
    assert "hippo_150k_maxcolour.glb" in out
    print("chooser ok")

    html = ROOT / "index.html"
    assert html.exists(), "index.html missing"
    text = html.read_text(encoding="utf-8")
    for anchor in ("id=\"summary\"", "id=\"round11\"", "id=\"panorama\"",
                   "id=\"ldp\"", "id=\"controls\"", "id=\"status\"",
                   "id=\"injective\"", "id=\"paper\"", "id=\"eli5\"", "id=\"coverage\""):
        assert anchor in text, f"missing {anchor}"
    print("site ok")
    print("PASS")


if __name__ == "__main__":
    main()
