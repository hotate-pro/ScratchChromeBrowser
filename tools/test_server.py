#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, "tools")
from chromium_server import create_browser_pool, HTTPSServer
pool = create_browser_pool(http_port=8765)
print("Browser pool created")
pool.start()
print("Server started")
# pool.server は存在しないので、HTTPSServer を直接作成
server = HTTPSServer(pool)
print("Is running:", server.is_running)
try:
    print("Waiting for server...")
    server.wait(10.0)
    print("Server ready")
    print("HTTP URL:", server.http_url)
    print("WS URL:", server.ws_url)
    print("CDP URL:", server.cdp_url)
finally:
    pool.stop()
    server.stop()
    print("Server stopped")