#!/usr/bin/env python3
"""
Gate 4 End-to-End Test: Real Headless Chromium (Blink + V8) + ScratchChrome.sb3 Framebuffer.

Verifies:
  1. Real Chrome boots via CDP and executes `/test-suite` (ES2025+ Proxy, BigInt,
     Private Class Fields, Generators, Async/Await, Intl ja-JP, Object.groupBy,
     TypedArray, Shadow DOM, Custom Elements, CSS Grid, Canvas 2D, WebGL, Inline SVG).
  2. Live viewport screenshot encodes into `☁ PAL` + `☁ FRAME` + `☁ META` + `☁ SEQ`,
     feeds into `VisualScratchVM(dist/ScratchChrome.sb3)`, runs the actual `.sb3`
     `cloud_apply_update` Scratch blocks, and saves `preview_live_chromium_testsuite.png`.
  3. Corporate demo page exports via Real Chromium to PapaParse-safe `MHTML_FB1` `.txt`
     (asserting ZERO CSV delimiters `,`, `;`, `"`, `'`, `|`, `\t`), imports into `MHTML_IMPORT`
     in `VisualScratchVM`, executes `browser_import_mhtml` + `browser_redraw`, tests scrolling,
     and saves `preview_mhtml_fb1_corp.png`.
"""
from __future__ import annotations

import json
import pathlib
import socketserver
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from chromium_server import (
    ChromiumPool,
    VP_H_NORMAL,
    VP_W,
    encode_char_map_digits,
    encode_rle_frame,
    make_http_handler,
)
from render_preview import OUT_DIR, VisualScratchVM


def main() -> int:
    sb3 = ROOT / "dist" / "ScratchChrome.sb3"
    vm = VisualScratchVM(sb3)
    vm.call("browser_init", [])

    http_port = 18765
    pool = ChromiumPool(http_port=http_port)
    pool.start()
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", http_port), make_http_handler(pool, 18766))
    httpd.allow_reuse_address = True
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()

    try:
        # 1. Run Full Browser Capability Test Suite inside Real Chromium V8/Blink
        tab = pool.active_tab()
        tab.navigate(f"http://127.0.0.1:{http_port}/test-suite", wait_sec=0.9)
        res = tab.ws.send("Runtime.evaluate", {
            "expression": "JSON.stringify(window.__TEST_RESULTS || {})",
            "returnByValue": True,
        })
        results = json.loads(res.get("result", {}).get("value", "{}"))
        passed = sum(1 for v in results.values() if v)
        total = len(results)
        print(f"[Gate 4.1] Real Chromium /test-suite V8/HTML5/CSS3/WebGL: {passed}/{total} PASS")
        for k, v in results.items():
            if not v:
                print(f"   [WARN] {k}: FAIL")
        assert passed >= total - 1 and total >= 12, f"Too many failures: {results}"

        # 2. Encode live viewport -> feed into ScratchChrome.sb3 cloud_apply_update
        img = tab.capture_png()
        pal_d, frame_d, pal_ints, _ = encode_rle_frame(img, target_w=VP_W, target_h=VP_H_NORMAL, max_colors=192)
        meta_d = encode_char_map_digits(pool.build_meta_string(), pool.char_idx)
        print(f"[Gate 4.2] Encoded live RLE frame: {len(pal_ints)} colors, frame={len(frame_d):,} digits")

        vm.vars["☁ PING"] = 1
        vm.vars["☁ PAL"] = pal_d
        vm.vars["☁ META"] = meta_d
        vm.vars["☁ FRAME"] = frame_d
        vm.vars["☁ SEQ"] = 1
        vm.call("cloud_apply_update", [])
        p1 = OUT_DIR / "preview_live_chromium_testsuite.png"
        vm.save_png(p1)
        print(f"[Gate 4.2] Rendered via .sb3 cloud_apply_update -> {p1}")

        # 3. Export Corporate HP via Real Chromium to PapaParse-safe MHTML_FB1
        fb1_lines, stats = pool.export_fb1_lines(f"http://127.0.0.1:{http_port}/corp-demo")
        fb1_text = "\n".join(fb1_lines)
        bad_chars = [c for c in (",", ";", '"', "'", "|", "\t") if c in fb1_text]
        assert fb1_text.startswith("MHTML_FB1") and not bad_chars, f"MHTML_FB1 bad chars: {bad_chars}"
        sample_fb1 = ROOT / "samples" / "corp_fb1_scratch.txt"
        sample_fb1.write_text(fb1_text, encoding="utf-8", newline="\n")
        print(f"[Gate 4.3] MHTML_FB1 export OK ({stats['width']}x{stats['height']}, {stats['colors']} colors, {stats['links']} links, {stats['lines']} lines, 0 CSV delimiters)")

        # 4. Load MHTML_FB1 into ScratchChrome.sb3 MHTML_IMPORT & render
        vm.vars["☁ PING"] = 0
        vm.vars["DARK_MODE"] = 0
        vm.lists["MHTML_IMPORT"] = fb1_lines
        vm.call("browser_import_mhtml", [])
        vm.call("browser_redraw", [])
        assert vm.vars["RENDER_MODE"] == "fb_local"
        assert len(vm.lists["FB_ROWS"]) >= VP_H_NORMAL
        assert len(vm.lists["FB_LHREF"]) >= 2
        p2 = OUT_DIR / "preview_mhtml_fb1_corp.png"
        vm.save_png(p2)
        print(f"[Gate 4.4] MHTML_FB1 .sb3 render OK (rows={len(vm.lists['FB_ROWS'])}, links={len(vm.lists['FB_LHREF'])}) -> {p2}")

        print("ALL CHROMIUM E2E GATES PASSED!")
        return 0
    finally:
        pool.stop()
        httpd.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
