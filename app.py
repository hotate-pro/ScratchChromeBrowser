#!/usr/bin/env python3
"""
Standalone PaaS HTTP launcher (Render, Railway, Fly.io, Koyeb, Replit).
Reads PORT (default 8765) and HOST (default 0.0.0.0).
"""
from __future__ import annotations

import os
import pathlib
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))

from chromium_server import (
    ChromiumPool,
    HTTPCloudManager,
    ReusableThreadingTCPServer,
    create_browser_pool,
    make_http_handler,
)


def main() -> int:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8765"))
    pool = create_browser_pool(http_port=port)
    cloud_mgr = HTTPCloudManager(pool)
    handler_cls = make_http_handler(pool, ws_port=0, ws_server=None, cloud_mgr=cloud_mgr)
    httpd = ReusableThreadingTCPServer((host, port), handler_cls)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    if isinstance(pool, ChromiumPool):
        pool.active_tab().navigate(f"http://127.0.0.1:{port}/newtab", wait_sec=4.0)
    print(f"[ScratchChrome PaaS] Serving on http://{host}:{port}/play")
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        pool.stop()
        try:
            httpd.shutdown()
        except Exception:
            pass
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
