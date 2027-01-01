#!/usr/bin/env python3
import sys,os,time,json,urllib.request
sys.path.insert(0,"tools")
from chromium_server import ChromiumPool, TabSession
p = ChromiumPool()
p.start()
try:
    if p.proc is not None:
        print("CDP server started")
        print(f"CDP port: {p.cdp_port}")
        # Get WebSocket URL from CDP
        base = f"http://127.0.0.1:{p.cdp_port}"
        resp = urllib.request.urlopen(f"{base}/json/version")
        data = json.loads(resp.read().decode())
        ws_url = data.get("webSocketDebuggerUrl", f"ws://127.0.0.1:{p.cdp_port}")
        print(f"WebSocket URL: {ws_url}")
        session = TabSession("t1", ws_url, p)
        try:
            print("Navigating to https://www.yahoo.co.jp/...")
            start = time.time()
            session.navigate("https://www.yahoo.co.jp/", wait_sec=10.0)
            print(f"Success ({time.time()-start:.2f}s)")
            print(f"Title: {session.title}")
            print(f"URL: {session.url}")
            png = session.capture_png()
            print(f"Screenshot: {png.size[0]}x{png.size[1]}")
            png.save("output/yahoo_japan.png","PNG")
            print("Saved screenshot")
        except Exception as e:
            print(f"Error: {type(e).__name__}: {e}")
finally:
    p.stop()
    print("CDP server stopped")