#!/usr/bin/env python3
"""
Download compact open-source multi-language fonts into `fonts/` during PaaS build
(no Dockerfile / apt-get required on Render free Python runtime).
"""
from __future__ import annotations

import pathlib
import ssl
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS_DIR = ROOT / "fonts"

# Official Google Noto CJK / Noto Sans releases (SIL OFL 1.1)
FONT_URLS = [
    (
        "NotoSansCJK-Regular.ttc",
        "https://github.com/notofonts/noto-cjk/raw/main/Sans/OTC/NotoSansCJK-Regular.ttc",
    ),
    (
        "NotoSans-Regular.ttf",
        "https://github.com/notofonts/latin-greek-cyrillic/raw/main/fonts/NotoSans/hinted/ttf/NotoSans-Regular.ttf",
    ),
]


def main() -> int:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = ssl.create_default_context()

    for fname, url in FONT_URLS:
        dest = FONTS_DIR / fname
        if dest.exists() and dest.stat().st_size > 100_000:
            print(f"[fonts] Already exists: {dest.name} ({dest.stat().st_size:,} B)", flush=True)
            continue
        try:
            print(f"[fonts] Downloading {fname}...", flush=True)
            req = urllib.request.Request(url, headers={"User-Agent": "ScratchChrome/2.0"})
            with urllib.request.urlopen(req, timeout=60, context=ctx) as resp:
                data = resp.read()
            if len(data) < 50_000:
                print(f"[fonts] Skipped {fname}: response too small ({len(data)} B)", flush=True)
                continue
            dest.write_bytes(data)
            print(f"[fonts] Saved {dest.name} ({len(data):,} B)", flush=True)
        except Exception as exc:
            print(f"[fonts] Warning: failed to download {fname}: {exc}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
