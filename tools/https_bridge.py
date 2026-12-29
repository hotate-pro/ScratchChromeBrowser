#!/usr/bin/env python3
"""
Python Real HTTPS Website Fetcher & TurboWarp Cloud WebSocket Bridge for ScratchChrome.

Features:
  1. CLI mode:
       py tools/https_bridge.py https://example.com -o out_scratch.txt
     Fetches a real HTTPS site, inlines linked CSS & images, converts to PapaParse-safe MHTML_V2.
  2. Server mode (default when no URL arg is given, or started via `start_https_bridge.bat`):
       - Local HTTP server on http://127.0.0.1:8765
           * Serves `mhtml_converter.html`
           * GET /api/status -> JSON status
           * GET /api/fetch?url=https://... -> fetches & returns MHTML_V2 text + stats JSON
       - TurboWarp Cloud WebSocket server on ws://127.0.0.1:8766 (pure stdlib RFC-6455)
           * Optional live bridge for `☁ REQ` / `☁ RES` cloud variables
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import http.server
import json
import pathlib
import socket
import socketserver
import ssl
import struct
import sys
import threading
import urllib.parse
import urllib.request
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from mhtml_to_scratch import convert_html_to_lines

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"


def _http_get(url: str, timeout: int = 12) -> tuple[str, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "ja,en;q=0.8"})
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        ctype = (resp.headers.get("Content-Type") or "application/octet-stream").lower()
        return ctype, resp.read()


def fetch_and_convert_url(url: str, img_w: int = 32, img_h: int = 20, max_images: int = 8) -> tuple[list[str], dict[str, Any]]:
    import re
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    ctype, raw = _http_get(url)
    charset = None
    m = re.search(r"charset=([^\s;]+)", ctype)
    if m:
        charset = m.group(1).strip().strip('"\'')
    html_text = raw.decode(charset or "utf-8", errors="replace")

    parts_by_loc: dict[str, tuple[str, bytes]] = {}
    # Inline up to 6 external stylesheets
    for href in re.findall(r'<link[^>]+rel=["\']?stylesheet["\']?[^>]+href=["\']([^"\']+)["\']', html_text, flags=re.I)[:6]:
        abs_css = urllib.parse.urljoin(url, href)
        try:
            ct, data = _http_get(abs_css, timeout=6)
            parts_by_loc[href] = ("text/css", data)
            parts_by_loc[abs_css] = ("text/css", data)
        except Exception:
            continue

    # Inline up to max_images <img> assets
    for src in re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', html_text, flags=re.I)[: max_images * 2]:
        if src.startswith("data:"):
            continue
        abs_img = urllib.parse.urljoin(url, src)
        try:
            ct, data = _http_get(abs_img, timeout=6)
            if ct.startswith("image/"):
                parts_by_loc[src] = (ct.split(";")[0], data)
                parts_by_loc[abs_img] = (ct.split(";")[0], data)
        except Exception:
            continue

    return convert_html_to_lines(
        html_text=html_text,
        source_url=url,
        parts_by_loc=parts_by_loc,
        img_w=img_w,
        img_h=img_h,
        max_images=max_images,
    )


class _BridgeHTTPHandler(http.server.BaseHTTPRequestHandler):
    def _send_json(self, code: int, obj: dict[str, Any]) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", "/mhtml_converter.html"):
            html_path = ROOT / "mhtml_converter.html"
            data = html_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if parsed.path == "/api/status":
            self._send_json(200, {"ok": True, "bridge": "ScratchChrome HTTPS Bridge 1.0"})
            return
        if parsed.path == "/api/fetch":
            qs = urllib.parse.parse_qs(parsed.query)
            target = (qs.get("url") or [""])[0].strip()
            if not target:
                self._send_json(400, {"ok": False, "error": "url parameter required"})
                return
            try:
                img_w = max(4, min(64, int((qs.get("img_w") or ["32"])[0])))
                img_h = max(4, min(48, int((qs.get("img_h") or ["20"])[0])))
                max_images = max(0, min(20, int((qs.get("max_images") or ["8"])[0])))
                lines, stats = fetch_and_convert_url(target, img_w=img_w, img_h=img_h, max_images=max_images)
                self._send_json(200, {
                    "ok": True,
                    "title": stats["title"],
                    "url": stats["source_url"],
                    "images": stats["images_converted"],
                    "lines": stats["lines"],
                    "text": "\n".join(lines),
                })
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[HTTP] {format % args}")


def _ws_send(conn: socket.socket, text: str) -> None:
    payload = text.encode("utf-8")
    n = len(payload)
    if n < 126:
        header = bytes([0x81, n])
    elif n < 65536:
        header = struct.pack("!BBH", 0x81, 126, n)
    else:
        header = struct.pack("!BBQ", 0x81, 127, n)
    conn.sendall(header + payload)


def _ws_recv(conn: socket.socket) -> str | None:
    head = conn.recv(2)
    if len(head) < 2:
        return None
    opcode = head[0] & 0x0F
    if opcode == 8:
        return None
    masked = (head[1] & 0x80) != 0
    n = head[1] & 0x7F
    if n == 126:
        n = struct.unpack("!H", conn.recv(2))[0]
    elif n == 127:
        n = struct.unpack("!Q", conn.recv(8))[0]
    mask = conn.recv(4) if masked else b""
    data = bytearray()
    while len(data) < n:
        chunk = conn.recv(n - len(data))
        if not chunk:
            return None
        data.extend(chunk)
    if masked:
        for i in range(n):
            data[i] ^= mask[i % 4]
    return data.decode("utf-8", errors="replace")


def _handle_ws_client(conn: socket.socket) -> None:
    try:
        req = conn.recv(4096).decode("utf-8", errors="replace")
        key = ""
        for line in req.splitlines():
            if line.lower().startswith("sec-websocket-key:"):
                key = line.split(":", 1)[1].strip()
        if not key:
            conn.close()
            return
        accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        conn.sendall((
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
        ).encode())
        print("[WS] TurboWarp cloud client connected")
        while True:
            raw = _ws_recv(conn)
            if raw is None:
                break
            for line in raw.splitlines():
                if not line.strip():
                    continue
                try:
                    msg = json.loads(line)
                    if msg.get("method") == "set" and "REQ" in str(msg.get("name", "")):
                        print(f"[WS] Received cloud request len={len(str(msg.get('value', '')))}")
                except Exception:
                    continue
    except Exception:
        pass
    finally:
        conn.close()


def _run_ws_server(host: str, port: int) -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((host, port))
    srv.listen(4)
    print(f"[WS]   TurboWarp Cloud server listening on ws://{host}:{port}")
    while True:
        conn, _ = srv.accept()
        threading.Thread(target=_handle_ws_client, args=(conn,), daemon=True).start()


def main() -> int:
    ap = argparse.ArgumentParser(description="ScratchChrome HTTPS Bridge & CLI Converter")
    ap.add_argument("url", nargs="?", default=None, help="HTTPS URL to fetch & convert (omit to start bridge server)")
    ap.add_argument("-o", "--output", type=pathlib.Path, default=None, help="Output .txt file (CLI mode)")
    ap.add_argument("--http-port", type=int, default=8765)
    ap.add_argument("--ws-port", type=int, default=8766)
    args = ap.parse_args()

    if args.url:
        lines, stats = fetch_and_convert_url(args.url)
        out = args.output or ROOT / "samples" / "fetched_scratch.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
        print(f"Fetched & converted: {stats['source_url']} -> {out}")
        print(f"  Title : {stats['title']}")
        print(f"  Images: {stats['images_converted']}")
        print(f"  Lines : {stats['lines']}")
        return 0

    threading.Thread(target=_run_ws_server, args=("127.0.0.1", args.ws_port), daemon=True).start()
    print(f"[HTTP] Open http://127.0.0.1:{args.http_port}/mhtml_converter.html in Chrome/Edge")
    with socketserver.TCPServer(("127.0.0.1", args.http_port), _BridgeHTTPHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down HTTPS bridge.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
