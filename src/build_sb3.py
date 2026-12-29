#!/usr/bin/env python3
"""
Builds dist/ScratchChrome.sb3 — Official Scratch 3.0 Japanese Multi-Tab Browser.
"""
from __future__ import annotations

import io
import pathlib
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from browser_ui import build_browser_ui
from builtin_sites import collect_required_chars
from engine_gfx import build_gfx_engine
from engine_html_css import build_html_css_engine
from engine_js import build_js_engine
from font_gen import generate_all_assets
from sb3_builder import ProjectBuilder


def make_backdrop_png() -> bytes:
    thumb_path = ROOT / "dist" / "thumbnail.png"
    buf = io.BytesIO()
    if thumb_path.exists():
        img = Image.open(thumb_path).convert("RGBA")
        if img.size != (480, 360):
            img = img.resize((480, 360), Image.Resampling.LANCZOS)
        img.save(buf, format="PNG", optimize=True)
    else:
        Image.new("RGBA", (480, 360), (255, 255, 255, 255)).save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def main() -> int:
    proj = ProjectBuilder()
    # Stage backdrop
    proj.stage.add_costume_bytes("backdrop1", make_backdrop_png(), ext="png", cx=240, cy=180, bitmap_res=1)

    # Main browser sprite
    sp = proj.add_sprite("ScratchChrome")
    sp.visible = False

    print("Generating Japanese glyph costumes & raster image assets...")
    req_chars = collect_required_chars()
    # Populate ordered CHAR_MAP list for Cloud Bridge numeric encoding/decoding
    sorted_chars = sorted(set(req_chars))
    proj.stage.add_list("CHAR_MAP", sorted_chars)
    glyphs, images = generate_all_assets(sorted_chars)
    for name, data, cx, cy, bres in images:
        sp.add_costume_bytes(name, data, ext="png", cx=cx, cy=cy, bitmap_res=bres)
    for name, data, cx, cy, bres in glyphs:
        sp.add_costume_bytes(name, data, ext="png", cx=cx, cy=cy, bitmap_res=bres)
    print(f"  Generated {len(glyphs)} glyph costumes + {len(images)} image costumes")

    print("Compiling Scratch 3.0 engines...")
    build_gfx_engine(sp)
    build_html_css_engine(sp)
    build_js_engine(sp)
    build_browser_ui(sp)

    out_path = ROOT / "dist" / "ScratchChrome.sb3"
    stats = proj.save_sb3(out_path)
    print(f"Saved: {out_path}")
    print(f"  project.json : {stats['project_json_bytes']:,} B ({stats['project_json_bytes']/5_000_000*100:.1f}% of 5 MB Scratch cap)")
    print(f"  .sb3 archive : {stats['sb3_bytes']:,} B")
    print(f"  assets       : {stats['assets']:,}")
    print(f"  blocks       : {stats['blocks']:,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
