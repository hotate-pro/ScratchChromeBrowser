#!/usr/bin/env python3
"""
Download compact open-source multi-language fonts into `fonts/` during PaaS build
(no Dockerfile / apt-get required on Render free Python runtime).
"""
from __future__ import annotations

import os
import pathlib
import shutil
import ssl
import subprocess
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS_DIR = ROOT / "fonts"
BROWSERS_DIR = ROOT / ".browsers"

# Official Google Noto Sans JP static font (SIL OFL 1.1, ~4.5 MB — fast & reliable on Render)
FONT_URLS = [
    (
        "NotoSansJP-Regular.otf",
        "https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/SubsetOTF/JP/NotoSansJP-Regular.otf",
    ),
]


def _install_font_for_chromium(src_path: pathlib.Path) -> None:
    if sys.platform == "win32":
        return
    try:
        user_fonts = pathlib.Path.home() / ".local" / "share" / "fonts"
        user_fonts.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_path, user_fonts / src_path.name)
        if shutil.which("fc-cache"):
            subprocess.run(["fc-cache", "-f"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        print(f"[fonts] Registered {src_path.name} in {user_fonts}", flush=True)
    except Exception as exc:
        print(f"[fonts] Warning: could not register font for fontconfig: {exc}", flush=True)


def _install_playwright_chromium_shell() -> None:
    if sys.platform == "win32":
        return
    try:
        BROWSERS_DIR.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ)
        env["PLAYWRIGHT_BROWSERS_PATH"] = str(BROWSERS_DIR)
        print(f"[chromium] Installing Playwright chromium-headless-shell into {BROWSERS_DIR}...", flush=True)
        r = subprocess.run(
            [sys.executable, "-m", "playwright", "install", "chromium", "--only-shell"],
            env=env,
            timeout=240,
            check=False,
        )
        if r.returncode == 0:
            print("[chromium] chromium-headless-shell ready!", flush=True)
        else:
            print(f"[chromium] Warning: playwright install exited {r.returncode} (Lite mode fallback remains active)", flush=True)
    except Exception as exc:
        print(f"[chromium] Warning: failed to install headless shell: {exc}", flush=True)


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
            _install_font_for_chromium(dest)
            continue
        try:
            print(f"[fonts] Downloading {fname}...", flush=True)
            req = urllib.request.Request(url, headers={"User-Agent": "ScratchChrome/3.1"})
            with urllib.request.urlopen(req, timeout=60, context=ctx) as resp:
                data = resp.read()
            if len(data) < 50_000:
                print(f"[fonts] Skipped {fname}: response too small ({len(data)} B)", flush=True)
                continue
            dest.write_bytes(data)
            print(f"[fonts] Saved {dest.name} ({len(data):,} B)", flush=True)
            _install_font_for_chromium(dest)
        except Exception as exc:
            print(f"[fonts] Warning: failed to download {fname}: {exc}", flush=True)

    _install_playwright_chromium_shell()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
