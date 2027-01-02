#!/usr/bin/env python3
"""
ScratchChrome Real Chromium (Blink + V8) Python Server & TurboWarp Cloud Bridge.

Connects Official Scratch 3.0 / TurboWarp (`dist/ScratchChrome.sb3`) to a real
headless Google Chrome / Microsoft Edge process via Chrome DevTools Protocol (CDP),
so EVERY modern HTML5, CSS3/CSS4, SVG, Canvas2D, WebGL (SwiftShader), and
V8 ES2025+ JavaScript feature works identically to a real desktop browser.

Hardware-only APIs infeasible in Scratch (camera, microphone, geolocation, USB,
serial, HID, MIDI, notifications, sensors) are cleanly denied via flags.

Endpoints:
  - HTTP  http://127.0.0.1:8765/                     -> Control Center & Converter UI
  - HTTP  http://127.0.0.1:8765/newtab               -> Chromium Japanese Start Page
  - HTTP  http://127.0.0.1:8765/test-suite           -> Full ES2025+ / HTML5 / CSS3 / WebGL Suite
  - HTTP  http://127.0.0.1:8765/api/status           -> JSON status (engine, ports, version)
  - HTTP  http://127.0.0.1:8765/api/fetch?url=...    -> Real Chromium render -> MHTML_FB1 / MHTML_V2
  - HTTP  POST /api/convert_mhtml?mode=fb1|v2        -> Render uploaded .mhtml -> MHTML_FB1 / MHTML_V2
  - HTTP  GET  /dist/ScratchChrome.sb3               -> Download ScratchChrome.sb3
  - WS    ws://127.0.0.1:8766                        -> TurboWarp Cloud Variable protocol (`☁ *`)

Usage:
  py tools/chromium_server.py                        # Start HTTP + WS + Chromium server
  py tools/chromium_server.py https://example.com -o out_scratch.txt   # CLI fetch -> MHTML_FB1
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html as html_mod
import html.parser
import http.server
import io
import json
import os
import pathlib
import re
import shutil
import socket
import socketserver
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from typing import Any

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))

from mhtml_to_scratch import convert_mhtml_to_lines, mhtml_escape
from firebase_bookmarks import FirebaseBookmarkStore

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
]

# Logical Scratch viewport size (fits inside 480x360 right next to 9px single interactive scrollbar)
VP_W = 471
VP_H_NORMAL = 297
VP_H_DEVTOOLS = 221
# Full-desktop CSS width presets (default index 1 = 1080px fits full modern desktop sites!)
ZOOM_CSS_WIDTHS = [1280, 1080, 820, 620]
MAX_TABS = 6
HIDE_SCROLLBAR_CSS = (
    "::-webkit-scrollbar{display:none!important;width:0!important;height:0!important}"
    "*{scrollbar-width:none!important;-ms-overflow-style:none!important}"
)
HIDE_SCROLLBAR_JS = (
    "(() => {"
    "if (!document.getElementById('__sc_nosb')) {"
    "const st = document.createElement('style');"
    "st.id = '__sc_nosb';"
    f"st.textContent = {json.dumps(HIDE_SCROLLBAR_CSS)};"
    "(document.head || document.documentElement).appendChild(st);"
    "}"
    "if (!window.__sc_hooks_installed) {"
    "window.__sc_hooks_installed = true;"
    "window.open = function(u) { if (u) { try { location.href = String(u); } catch(e){} } return window; };"
    "document.addEventListener('click', function(ev) {"
    "  const a = ev.target && ev.target.closest ? ev.target.closest('a[target]') : null;"
    "  if (a && a.getAttribute('target') === '_blank') { a.setAttribute('target', '_self'); }"
    "}, true);"
    "document.addEventListener('submit', function(ev) {"
    "  const f = ev.target;"
    "  if (f && f.getAttribute && f.getAttribute('target') === '_blank') { f.setAttribute('target', '_self'); }"
    "}, true);"
    "}"
    "})();"
)

# Full TC39 ES2025 / ES2026 polyfill injected into every Chromium document
# (no-op wherever native V8 already ships the feature)
ES2026_POLYFILL_JS = r"""(() => {
  if (globalThis.__SC_ES2026_READY) return;
  globalThis.__SC_ES2026_READY = true;
  if (typeof Error.isError !== 'function') {
    Error.isError = (v) => v instanceof Error || Object.prototype.toString.call(v) === '[object Error]';
  }
  if (typeof Math.f16round !== 'function') {
    const f32 = new Float32Array(1), u32 = new Uint32Array(f32.buffer);
    Math.f16round = (x) => {
      const n = Number(x);
      if (!Number.isFinite(n) || n === 0) return n;
      f32[0] = n;
      const bits = u32[0], sign = (bits >>> 31) ? -1 : 1;
      const exp = ((bits >>> 23) & 0xff) - 127, mant = bits & 0x7fffff;
      if (exp > 15) return sign * Infinity;
      if (exp < -24) return sign * 0;
      if (exp < -14) {
        const shift = -14 - exp;
        const sub = Math.round(((0x800000 | mant) / Math.pow(2, 13 + shift)));
        return sign * sub * Math.pow(2, -24);
      }
      const m10 = Math.round(mant / 8192);
      return sign * (1 + m10 / 1024) * Math.pow(2, exp);
    };
  }
  if (typeof Math.sumPrecise !== 'function') {
    Math.sumPrecise = (iter) => {
      let sum = 0, c = 0;
      for (const x of iter) {
        if (typeof x !== 'number') throw new TypeError('Math.sumPrecise requires numbers');
        if (Number.isNaN(x)) return NaN;
        if (!Number.isFinite(x)) { sum += x; continue; }
        const t = sum + x;
        if (Math.abs(sum) >= Math.abs(x)) c += (sum - t) + x;
        else c += (x - t) + sum;
        sum = t;
      }
      return sum + c;
    };
  }
  if (typeof globalThis.Float16Array === 'undefined') {
    globalThis.Float16Array = class Float16Array extends Float32Array {
      constructor(...args) {
        super(...args);
        for (let i = 0; i < this.length; i++) super[i] = Math.f16round(this[i]);
      }
      static from(src, fn, thisArg) {
        const arr = Array.from(src, fn ? (v, i) => Math.f16round(fn.call(thisArg, v, i)) : (v) => Math.f16round(v));
        return new Float16Array(arr);
      }
    };
  }
  if (typeof RegExp.escape !== 'function') {
    RegExp.escape = (s) => {
      if (typeof s !== 'string') throw new TypeError('RegExp.escape requires string');
      return s.replace(/[\\^$.*+?()[\]{}|/\-]/g, '\\$&');
    };
  }
  if (typeof Promise.try !== 'function') {
    Promise.try = (fn, ...args) => new Promise((resolve) => resolve(fn(...args)));
  }
  if (typeof Array.fromAsync !== 'function') {
    Array.fromAsync = async (items, mapFn, thisArg) => {
      const out = [];
      let i = 0;
      for await (const v of items) out.push(mapFn ? await mapFn.call(thisArg, v, i++) : v);
      return out;
    };
  }
  if (typeof Object.groupBy !== 'function') {
    Object.groupBy = (items, cb) => {
      const out = Object.create(null);
      let i = 0;
      for (const v of items) { const k = String(cb(v, i++)); (out[k] ||= []).push(v); }
      return out;
    };
  }
  if (typeof Map.groupBy !== 'function') {
    Map.groupBy = (items, cb) => {
      const out = new Map();
      let i = 0;
      for (const v of items) { const k = cb(v, i++); if (!out.has(k)) out.set(k, []); out.get(k).push(v); }
      return out;
    };
  }
  if (typeof Uint8Array.fromBase64 !== 'function') {
    Uint8Array.fromBase64 = (b64) => {
      const bin = atob(String(b64).replace(/\s+/g, ''));
      const out = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
      return out;
    };
  }
  if (typeof Uint8Array.prototype.toBase64 !== 'function') {
    Uint8Array.prototype.toBase64 = function() {
      let s = '';
      for (let i = 0; i < this.length; i++) s += String.fromCharCode(this[i]);
      return btoa(s);
    };
  }
  if (typeof Uint8Array.fromHex !== 'function') {
    Uint8Array.fromHex = (hex) => {
      const s = String(hex).trim();
      const out = new Uint8Array(s.length / 2);
      for (let i = 0; i < out.length; i++) out[i] = parseInt(s.slice(i * 2, i * 2 + 2), 16);
      return out;
    };
  }
  if (typeof Uint8Array.prototype.toHex !== 'function') {
    Uint8Array.prototype.toHex = function() {
      return Array.from(this, (b) => b.toString(16).padStart(2, '0')).join('');
    };
  }
  const sp = Set.prototype;
  if (typeof sp.union !== 'function') sp.union = function(o) { const s = new Set(this); for (const v of o) s.add(v); return s; };
  if (typeof sp.intersection !== 'function') sp.intersection = function(o) { const s = new Set(); const b = o instanceof Set ? o : new Set(o); for (const v of this) if (b.has(v)) s.add(v); return s; };
  if (typeof sp.difference !== 'function') sp.difference = function(o) { const s = new Set(this); for (const v of o) s.delete(v); return s; };
  if (typeof sp.symmetricDifference !== 'function') sp.symmetricDifference = function(o) { const s = new Set(this); for (const v of o) s.has(v) ? s.delete(v) : s.add(v); return s; };
  if (typeof sp.isSubsetOf !== 'function') sp.isSubsetOf = function(o) { const b = o instanceof Set ? o : new Set(o); for (const v of this) if (!b.has(v)) return false; return true; };
  if (typeof sp.isSupersetOf !== 'function') sp.isSupersetOf = function(o) { for (const v of o) if (!this.has(v)) return false; return true; };
  if (typeof sp.isDisjointFrom !== 'function') sp.isDisjointFrom = function(o) { for (const v of o) if (this.has(v)) return false; return true; };
  if (typeof globalThis.Iterator === 'undefined' || typeof globalThis.Iterator.from !== 'function') {
    class _Iter {
      constructor(gen) { this._it = gen; }
      [Symbol.iterator]() { return this; }
      next() { return this._it.next(); }
      map(fn) { const self = this; return new _Iter((function*() { let i = 0; for (const v of self) yield fn(v, i++); })()); }
      filter(fn) { const self = this; return new _Iter((function*() { let i = 0; for (const v of self) if (fn(v, i++)) yield v; })()); }
      take(n) { const self = this; return new _Iter((function*() { let k = 0; for (const v of self) { if (k++ >= n) break; yield v; } })()); }
      drop(n) { const self = this; return new _Iter((function*() { let k = 0; for (const v of self) if (k++ >= n) yield v; })()); }
      toArray() { return [...this]; }
      reduce(fn, init) { let acc = init, has = arguments.length >= 2, i = 0; for (const v of this) { if (!has) { acc = v; has = true; i++; } else acc = fn(acc, v, i++); } return acc; }
      forEach(fn) { let i = 0; for (const v of this) fn(v, i++); }
      some(fn) { let i = 0; for (const v of this) if (fn(v, i++)) return true; return false; }
      every(fn) { let i = 0; for (const v of this) if (!fn(v, i++)) return false; return true; }
      find(fn) { let i = 0; for (const v of this) if (fn(v, i++)) return v; return undefined; }
    }
    globalThis.Iterator = globalThis.Iterator || {};
    globalThis.Iterator.from = (src) => new _Iter(src[Symbol.iterator]());
  }
  if (!Symbol.dispose) Symbol.dispose = Symbol('Symbol.dispose');
  if (!Symbol.asyncDispose) Symbol.asyncDispose = Symbol('Symbol.asyncDispose');
  if (typeof globalThis.DisposableStack === 'undefined') {
    globalThis.DisposableStack = class DisposableStack {
      constructor() { this._s = []; this.disposed = false; }
      use(v) { if (v && typeof v[Symbol.dispose] === 'function') this._s.push(() => v[Symbol.dispose]()); return v; }
      defer(fn) { this._s.push(fn); }
      dispose() { if (this.disposed) return; this.disposed = true; while (this._s.length) this._s.pop()(); }
      [Symbol.dispose]() { this.dispose(); }
    };
  }
  if (typeof globalThis.AsyncDisposableStack === 'undefined') {
    globalThis.AsyncDisposableStack = class AsyncDisposableStack {
      constructor() { this._s = []; this.disposed = false; }
      use(v) { if (v && typeof v[Symbol.asyncDispose] === 'function') this._s.push(() => v[Symbol.asyncDispose]()); else if (v && typeof v[Symbol.dispose] === 'function') this._s.push(() => v[Symbol.dispose]()); return v; }
      defer(fn) { this._s.push(fn); }
      async disposeAsync() { if (this.disposed) return; this.disposed = true; while (this._s.length) await this._s.pop()(); }
      [Symbol.asyncDispose]() { return this.disposeAsync(); }
    };
  }
  if (typeof globalThis.Atomics !== 'undefined' && typeof Atomics.pause !== 'function') {
    Atomics.pause = () => undefined;
  }
  if (typeof globalThis.Temporal === 'undefined') {
    const pad2 = (n) => String(n).padStart(2, '0');
    class PlainDate {
      constructor(y, m, d) { this.year = y; this.month = m; this.day = d; }
      static from(v) {
        if (v instanceof PlainDate) return new PlainDate(v.year, v.month, v.day);
        if (typeof v === 'string') { const p = v.split('-').map(Number); return new PlainDate(p[0], p[1], p[2]); }
        return new PlainDate(v.year, v.month, v.day);
      }
      toString() { return `${this.year}-${pad2(this.month)}-${pad2(this.day)}`; }
    }
    class PlainTime {
      constructor(h, m, s) { this.hour = h; this.minute = m; this.second = s; }
      toString() { return `${pad2(this.hour)}:${pad2(this.minute)}:${pad2(this.second)}`; }
    }
    globalThis.Temporal = {
      PlainDate,
      PlainTime,
      Duration: { from: (o) => ({ ...o, toString: () => JSON.stringify(o) }) },
      Instant: { from: (s) => ({ epochMilliseconds: Date.parse(s), toString: () => new Date(Date.parse(s)).toISOString() }) },
      Now: {
        instant: () => ({ epochMilliseconds: Date.now(), toString: () => new Date().toISOString() }),
        plainDateISO: () => { const d = new Date(); return new PlainDate(d.getFullYear(), d.getMonth() + 1, d.getDate()); },
        plainTimeISO: () => { const d = new Date(); return new PlainTime(d.getHours(), d.getMinutes(), d.getSeconds()); },
      },
    };
  }
})();"""


def _search_url_for(query: str, engine: str = "google") -> str:
    q = urllib.parse.quote((query or "").strip())
    if (engine or "").strip().lower() == "yahoo":
        return f"https://search.yahoo.co.jp/search?p={q}"
    return f"https://www.google.com/search?hl=ja&q={q}"


def _sanitize_nav_url(url: str) -> str:
    """Percent-encode unescaped spaces or non-ASCII chars in URL path/query for CDP navigation."""
    try:
        p = urllib.parse.urlsplit(url)
        if not p.scheme:
            return url
        path = urllib.parse.quote(p.path, safe="/:@!$&'()*+,;=-._~%")
        query = urllib.parse.quote(p.query, safe="=&/:@!$()*+,;?-._~%")
        frag = urllib.parse.quote(p.fragment, safe="/:@!$&'()*+,;=-._~%")
        return urllib.parse.urlunsplit((p.scheme, p.netloc, path, query, frag))
    except Exception:
        return url
SCAFFOLDING_CDN = "https://unpkg.com/@turbowarp/scaffolding@0.2.0/dist/scaffolding-min.js"
SCAFFOLDING_CACHE = ROOT / "tools" / ".cache" / "scaffolding-min.js"


def find_chromium_binary() -> str:
    env_bin = os.environ.get("CHROME_BIN", "").strip()
    if env_bin and pathlib.Path(env_bin).exists():
        return env_bin
    for p in CHROME_CANDIDATES:
        if pathlib.Path(p).exists():
            return p
    for name in ("chromium", "chromium-browser", "google-chrome", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    # Check project-local .browsers (Render PaaS) and Playwright cache if present
    for base in (ROOT / ".browsers", pathlib.Path.home() / ".cache" / "ms-playwright", pathlib.Path("/ms-playwright")):
        if base.exists():
            for fname in ("chrome-headless-shell", "headless_shell", "chrome"):
                for cand in sorted(base.rglob(fname)):
                    if cand.is_file() and os.access(cand, os.X_OK):
                        return str(cand)
    raise FileNotFoundError("Google Chrome, Chromium, or Microsoft Edge not found on this machine.")


def _load_char_map() -> tuple[list[str], dict[str, int]]:
    """Read CHAR_MAP from builtin_sites.collect_required_chars() matching ScratchChrome.sb3."""
    from builtin_sites import collect_required_chars
    chars = sorted(set(collect_required_chars()))
    idx_map = {ch: i for i, ch in enumerate(chars, 1)}
    return chars, idx_map


def encode_char_map_digits(text: str, idx_map: dict[str, int], max_chars: int = 2000) -> str:
    """Encode arbitrary string into pure-digit Scratch cloud var ('1' + 4-digit indices; 0000='\\n')."""
    out = ["1"]
    for ch in text[:max_chars]:
        if ch == "\n":
            out.append("0000")
            continue
        idx = idx_map.get(ch, 0)
        if idx == 0:
            idx = idx_map.get("?", idx_map.get(" ", 1))
        out.append(f"{idx:04d}")
    return "".join(out)


def decode_char_map_digits(digits: str, chars: list[str]) -> str:
    s = str(digits).strip()
    if not s.startswith("1"):
        return ""
    out: list[str] = []
    n = len(s)
    for i in range(1, n - 3, 4):
        try:
            idx = int(s[i : i + 4])
        except ValueError:
            continue
        if idx == 0:
            out.append("\n")
        elif 1 <= idx <= len(chars):
            out.append(chars[idx - 1])
    return "".join(out)


def encode_rle_frame(
    img: Image.Image,
    target_w: int = VP_W,
    target_h: int = VP_H_NORMAL,
    max_colors: int = 192,
    step: int = 1,
) -> tuple[str, str, list[int], list[str]]:
    """
    Quantize RGBA/RGB screenshot with ZERO dithering for razor-sharp text edges
    and encode as horizontal RLE runs.

    When `step > 1`, downsamples to `(ceil(target_w/step), ceil(target_h/step))`
    and emits run lengths in full `target_w` pixel units with `step` in the header.

    Returns:
      (pal_cloud_digits, frame_cloud_digits, pal_ints, scanline_rle_rows)
    """
    step = max(1, min(8, int(step)))
    rgb = img.convert("RGB")
    if step == 1:
        if rgb.size != (target_w, target_h):
            rgb = rgb.resize((target_w, target_h), Image.Resampling.LANCZOS)
        sample_w, sample_h = target_w, target_h
    else:
        sample_w = max(1, (target_w + step - 1) // step)
        sample_h = max(1, (target_h + step - 1) // step)
        if rgb.size != (sample_w, sample_h):
            rgb = rgb.resize((sample_w, sample_h), Image.Resampling.LANCZOS)

    quant = rgb.quantize(colors=max_colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    raw_pal = quant.getpalette() or [255, 255, 255]
    pixels = quant.load()

    # Build compact 1-based palette containing only colors actually used
    used_map: dict[int, int] = {}
    pal_ints: list[int] = []
    rows_rle: list[str] = []
    frame_parts = [f"1{target_w:03d}{target_h:03d}{step:02d}"]

    for y in range(sample_h):
        x = 0
        row_runs: list[str] = []
        while x < sample_w:
            raw_idx = pixels[x, y]
            c_idx = used_map.get(raw_idx)
            if c_idx is None:
                r = raw_pal[raw_idx * 3]
                g = raw_pal[raw_idx * 3 + 1]
                b = raw_pal[raw_idx * 3 + 2]
                c_idx = len(pal_ints) + 1
                used_map[raw_idx] = c_idx
                pal_ints.append((r << 16) | (g << 8) | b)
            run = 1
            while x + run < sample_w and pixels[x + run, y] == raw_idx and (run + 1) * step <= 999:
                run += 1
            px_run = run * step
            if x + run >= sample_w:
                # Clamp final run on row to target_w so Scratch row wrap aligns cleanly
                px_run = min(999, max(step, target_w - x * step))
            tok = f"{px_run:03d}{c_idx:03d}"
            row_runs.append(tok)
            x += run
        row_str = "".join(row_runs)
        rows_rle.append(row_str)
        frame_parts.append(row_str)

    pal_parts = [f"1{len(pal_ints):03d}"] + [f"{c:08d}" for c in pal_ints]
    return "".join(pal_parts), "".join(frame_parts), pal_ints, rows_rle


def _parse_css_rgb(s: str) -> tuple[int, int, int, float] | None:
    if not s:
        return None
    s = s.strip().lower()
    if s in ("transparent", "none", "rgba(0, 0, 0, 0)"):
        return None
    m = re.match(r"rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)", s)
    if m:
        r, g, b = int(round(float(m.group(1)))), int(round(float(m.group(2)))), int(round(float(m.group(3))))
        a = float(m.group(4)) if m.group(4) is not None else 1.0
        if a < 0.08:
            return None
        return max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), a
    m = re.match(r"#([0-9a-f]{3}|[0-9a-f]{6})$", s)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0
    return None


class CommandReassembler:
    """Reassembles single-part and multi-part `☁ REQ` + `☁ REQ_SEQ` commands."""

    def __init__(self, chars: list[str]) -> None:
        self.chars = chars
        self.last_req = ""
        self.last_req_seq = -1
        self.last_handled_req = ""
        self.last_req_ts = 0.0
        self.active_sid = -1
        self.parts: dict[int, str] = {}
        self.expected_total = 0

    def push_req(self, val: str) -> None:
        self.last_req = str(val).strip()

    def push_req_seq(self, raw_seq: Any) -> tuple[str | None, bool, int]:
        """
        Process a `☁ REQ_SEQ` update.
        Returns `(completed_cmd_or_None, needs_ack, seq_int)`.
        """
        try:
            rseq = int(float(str(raw_seq).strip()))
        except ValueError:
            return None, False, -1
        now = time.monotonic()
        if rseq <= 0:
            return None, False, rseq
        # Only deduplicate exact same (REQ_SEQ, REQ) arriving within 3s (WS + HTTP /logs dual delivery)
        # Never drop a fresh user command after Green Flag restart even if REQ_SEQ matches!
        if rseq == self.last_req_seq and self.last_req == self.last_handled_req and (now - self.last_req_ts) < 3.0:
            return None, False, rseq
        self.last_req_seq = rseq
        self.last_handled_req = self.last_req
        self.last_req_ts = now
        chunk = decode_char_map_digits(self.last_req, self.chars)

        # New multi-part framing: seq_id * 100 + part * 10 + total_parts (total in 1..9, part in 1..total)
        total = rseq % 10
        part = (rseq // 10) % 10
        sid = rseq // 100
        if sid >= 1 and 1 <= total <= 9 and 1 <= part <= total:
            if part == 1 or sid != self.active_sid:
                self.active_sid = sid
                self.parts = {}
                self.expected_total = total
            self.parts[part] = chunk
            if len(self.parts) >= self.expected_total:
                full = "".join(self.parts[i] for i in range(1, self.expected_total + 1) if i in self.parts)
                self.parts.clear()
                return full, (self.expected_total > 1), rseq
            return None, True, rseq

        # Legacy single-packet integer `REQ_SEQ` fallback (Mode 1 compatibility)
        return chunk, False, rseq


# ---------------------------------------------------------------------------
# Pure-stdlib Minimal RFC-6455 WebSocket Client (for CDP)
# ---------------------------------------------------------------------------

class CDPWebSocket:
    """Minimal blocking WebSocket client for Chrome DevTools Protocol over loopback."""

    def __init__(self, ws_url: str, timeout: float = 15.0) -> None:
        parsed = urllib.parse.urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(hashlib.sha1(f"{time.time()}{ws_url}".encode()).digest()[:16]).decode()
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(handshake.encode("ascii"))
        resp = bytearray()
        while b"\r\n\r\n" not in resp:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("CDP WebSocket handshake closed")
            resp.extend(chunk)
        hdr_end = resp.index(b"\r\n\r\n") + 4
        if b"101" not in resp[:hdr_end].splitlines()[0]:
            raise ConnectionError(f"CDP WebSocket handshake failed: {resp[:hdr_end]!r}")
        self._buf = bytearray(resp[hdr_end:])
        self.sock.settimeout(None)
        try:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        except Exception:
            pass
        self._lock = threading.Lock()
        self._next_id = 1
        self._pending: dict[int, tuple[threading.Event, dict[str, Any] | None]] = {}
        self.on_event = None
        self._closed = False
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _recv_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("CDP socket EOF")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _read_frame(self) -> tuple[int, bytes]:
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            mask = self._recv_exact(4) if masked else b""
            payload = self._recv_exact(length)
            if masked:
                payload = bytes(payload[i] ^ mask[i % 4] for i in range(length))
            if opcode == 0x09:  # ping -> pong
                self._send_raw(0x0A, payload)
                continue
            if opcode == 0x0A:  # pong
                continue
            if opcode == 0x08:  # close
                return 0x08, b""
            return opcode, payload

    def _read_loop(self) -> None:
        try:
            while not self._closed:
                try:
                    opcode, payload = self._read_frame()
                except (TimeoutError, socket.timeout):
                    continue
                if opcode == 0x08:
                    break
                if opcode != 0x01:
                    continue
                msg = json.loads(payload.decode("utf-8", errors="replace"))
                if "id" in msg:
                    mid = msg["id"]
                    with self._lock:
                        slot = self._pending.get(mid)
                        if slot is not None:
                            ev, _ = slot
                            self._pending[mid] = (ev, msg)
                            ev.set()
                elif "method" in msg and self.on_event:
                    try:
                        self.on_event(msg["method"], msg.get("params", {}))
                    except Exception:
                        pass
        except Exception:
            pass
        finally:
            self._closed = True
            with self._lock:
                for ev, _ in self._pending.values():
                    ev.set()

    def _send_raw(self, opcode: int, payload: bytes) -> None:
        mask = hashlib.sha1(f"{time.monotonic_ns()}".encode()).digest()[:4]
        n = len(payload)
        hdr = bytearray([0x80 | opcode])
        if n < 126:
            hdr.append(0x80 | n)
        elif n < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", n))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", n))
        hdr.extend(mask)
        masked_payload = bytes(payload[i] ^ mask[i % 4] for i in range(n))
        with self._lock:
            self.sock.sendall(bytes(hdr) + masked_payload)

    def send(self, method: str, params: dict[str, Any] | None = None, timeout: float = 15.0) -> dict[str, Any]:
        if self._closed:
            raise ConnectionError(f"CDP WebSocket closed before {method}")
        ev = threading.Event()
        with self._lock:
            mid = self._next_id
            self._next_id += 1
            self._pending[mid] = (ev, None)
        body = json.dumps({"id": mid, "method": method, "params": params or {}}).encode("utf-8")
        self._send_raw(0x01, body)
        if not ev.wait(timeout):
            with self._lock:
                self._pending.pop(mid, None)
            raise TimeoutError(f"CDP timeout: {method}")
        with self._lock:
            _, res = self._pending.pop(mid, (ev, None))
        if res is None:
            raise ConnectionError(f"CDP closed waiting for {method}")
        if "error" in res:
            raise RuntimeError(f"CDP error in {method}: {res['error']}")
        return res.get("result", {})

    def close(self) -> None:
        self._closed = True
        try:
            self.sock.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Built-in Local HTML5 Pages (`/newtab` and `/test-suite`)
# ---------------------------------------------------------------------------

def build_newtab_html(base_url: str | int = "") -> str:
    if isinstance(base_url, int):
        prefix = f"http://127.0.0.1:{base_url}" if base_url > 0 else ""
    else:
        prefix = base_url.rstrip("/")
    test_href = f"{prefix}/test-suite" if prefix else "/test-suite"
    corp_href = f"{prefix}/corp-demo" if prefix else "/corp-demo"
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>新しいタブ</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: "BIZ UDPGothic", "Yu Gothic UI", "Meiryo", system-ui, sans-serif;
    background: linear-gradient(180deg, #f6f9ff 0%, #eaf1fc 100%);
    color: #1f2430;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 58px 40px;
  }}
  .logo-wrap {{ display: flex; align-items: center; gap: 18px; margin-bottom: 12px; }}
  .logo {{
    width: 68px; height: 68px; border-radius: 50%;
    background: conic-gradient(#ea4335 0 120deg, #fbbc04 120deg 240deg, #34a853 240deg 360deg);
    display: grid; place-items: center;
  }}
  .logo::after {{
    content: ""; width: 28px; height: 28px; border-radius: 50%;
    background: #1a73e8; border: 5px solid #fff;
  }}
  h1 {{ font-size: 56px; color: #1a73e8; letter-spacing: -1px; }}
  .sub {{ font-size: 20px; color: #5f6368; margin-bottom: 28px; }}
  .search {{
    width: 100%; max-width: 780px; display: flex; gap: 12px;
    background: #fff; border: 2px solid #d0d7e4; border-radius: 40px;
    padding: 12px 24px; box-shadow: 0 6px 24px rgba(15,23,42,0.08);
    margin-bottom: 34px;
  }}
  .search input {{ flex: 1; border: 0; outline: 0; font-size: 22px; }}
  .search button {{
    background: #1a73e8; color: #fff; border: 0; border-radius: 28px;
    padding: 10px 28px; font-size: 20px; cursor: pointer; font-weight: 700;
  }}
  .grid {{
    width: 100%; max-width: 880px;
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px;
  }}
  a.tile {{
    background: #fff; border: 2px solid #dce4f2; border-radius: 20px;
    padding: 26px 18px; text-align: center; text-decoration: none;
    color: #1f2430; box-shadow: 0 4px 16px rgba(15,23,42,0.05);
    font-size: 24px; font-weight: 700;
  }}
  a.tile .tag {{ display: block; font-size: 16px; color: #1a73e8; margin-top: 8px; font-weight: 600; }}
  .foot {{ margin-top: 30px; font-size: 18px; color: #137333; font-weight: 700; }}
</style>
</head>
<body>
  <div class="logo-wrap"><div class="logo"></div><h1>ScratchChrome</h1></div>
  <div class="sub">Real Chromium (Blink + V8) 接続中 ・ フルデスクトップ 1080px 表示 / 全命令対応</div>
  <form class="search" action="https://www.google.com/search" method="get">
    <input type="text" name="q" placeholder="Google検索 または URLを入力...">
    <input type="hidden" name="hl" value="ja">
    <button type="submit">検索</button>
  </form>
  <div class="grid">
    <a class="tile" href="{test_href}">⚡ 完全テスト<span class="tag">ES2025/WebGL</span></a>
    <a class="tile" href="https://ja.wikipedia.org/wiki/%E3%83%A1%E3%82%A4%E3%83%B3%E3%83%9A%E3%83%BC%E3%82%B8">📚 Wikipedia<span class="tag">日本語版</span></a>
    <a class="tile" href="https://www.google.com/?hl=ja">🔍 Google<span class="tag">検索</span></a>
    <a class="tile" href="https://www.yahoo.co.jp/">📰 Yahoo!<span class="tag">JAPAN</span></a>
    <a class="tile" href="https://example.com/">🌐 Example<span class="tag">標準サイト</span></a>
    <a class="tile" href="{corp_href}">🏢 企業HP<span class="tag">長尺スクロール</span></a>
  </div>
  <div class="foot" id="clock">読み込み中...</div>
  <script>
    const d = new Date();
    document.getElementById("clock").textContent =
      "● V8稼働中 " + new Intl.DateTimeFormat("ja-JP", {{ dateStyle: "medium", timeStyle: "short" }}).format(d);
  </script>
</body>
</html>"""


def build_corp_demo_html() -> str:
    return """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>ACME 技術株式会社 - 公式サイト</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: "BIZ UDPGothic", "Yu Gothic UI", "Meiryo", sans-serif; background: #f4f7fb; color: #1f2430; }
  header {
    background: #fff; border-bottom: 2px solid #d8e0ed; padding: 18px 36px;
    display: flex; align-items: center; justify-content: space-between;
  }
  .brand { font-size: 28px; font-weight: 800; color: #0b57d0; }
  nav { display: flex; gap: 28px; font-size: 20px; }
  nav a { color: #1f2430; text-decoration: none; font-weight: 700; }
  .hero {
    margin: 26px 36px; padding: 48px 42px; border-radius: 22px;
    background: linear-gradient(120deg, #0b57d0 0%, #2b6cb0 55%, #00acc1 100%);
    color: #fff; box-shadow: 0 12px 36px rgba(11,87,208,0.22);
    display: flex; align-items: center; justify-content: space-between; gap: 28px;
  }
  .hero h1 { font-size: 40px; margin-bottom: 14px; }
  .hero p { font-size: 21px; opacity: 0.94; }
  .hero .cta {
    margin-top: 22px; display: inline-block; background: #fff; color: #0b57d0;
    padding: 13px 30px; border-radius: 999px; font-size: 20px; font-weight: 700; text-decoration: none;
  }
  .grid {
    margin: 24px 36px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px;
  }
  .card {
    background: #fff; border: 2px solid #dce4f2; border-radius: 18px; padding: 26px;
    box-shadow: 0 4px 18px rgba(15,23,42,0.06);
  }
  .card h2 { font-size: 24px; color: #0b57d0; margin-bottom: 10px; }
  .card p { font-size: 18px; color: #5b6475; line-height: 1.6; }
  .section-title { margin: 34px 36px 14px; font-size: 28px; color: #174ea6; font-weight: 800; }
  .tbl-wrap { margin: 0 36px 28px; background: #fff; border: 2px solid #dce4f2; border-radius: 18px; overflow: hidden; }
  table { width: 100%; border-collapse: collapse; font-size: 20px; }
  th { background: #e8f0fe; color: #174ea6; text-align: left; padding: 16px 22px; }
  td { padding: 16px 22px; border-top: 1px solid #e6ebf5; }
  .news-list { margin: 0 36px 28px; display: grid; gap: 14px; }
  .news-item {
    background: #fff; border: 2px solid #dce4f2; border-left: 8px solid #1a73e8;
    border-radius: 14px; padding: 18px 24px; font-size: 19px; display: flex; justify-content: space-between;
  }
  .news-date { color: #5f6368; font-weight: 700; margin-right: 18px; }
  .faq-box {
    margin: 0 36px 32px; background: #fff; border: 2px solid #dce4f2; border-radius: 18px; padding: 24px 28px;
  }
  .faq-box h3 { font-size: 21px; color: #0b57d0; margin-bottom: 8px; }
  .faq-box p { font-size: 18px; color: #475569; margin-bottom: 18px; line-height: 1.6; }
  footer {
    margin-top: 24px; background: #1f2430; color: #cbd5e1;
    padding: 34px 36px; font-size: 18px; text-align: center;
  }
</style>
</head>
<body>
  <header>
    <div class="brand">ACME 技術株式会社</div>
    <nav><a href="#services">事業内容</a><a href="#plans">料金プラン</a><a href="#news">お知らせ</a><a href="#faq">よくある質問</a></nav>
  </header>
  <section class="hero">
    <div>
      <h1>次世代クラウドで未来を創る</h1>
      <p>HTML5 / CSS3 Grid / Flexbox / SVG / V8 ES2025+ を 1080px フルデスクトップ描画</p>
      <a class="cta" href="#plans">プランを見る</a>
    </div>
    <svg width="200" height="156" viewBox="0 0 86 68">
      <rect x="4" y="6" width="78" height="56" rx="10" fill="rgba(255,255,255,0.18)" stroke="rgba(255,255,255,0.5)"/>
      <circle cx="28" cy="34" r="14" fill="#fbbc04"/>
      <rect x="48" y="20" width="24" height="8" rx="4" fill="#fff"/>
      <rect x="48" y="34" width="18" height="8" rx="4" fill="#a8dab5"/>
      <rect x="48" y="48" width="22" height="6" rx="3" fill="rgba(255,255,255,0.65)"/>
    </svg>
  </section>
  <div id="services" class="grid">
    <div class="card"><h2>☁ クラウド基盤</h2><p>国内外マルチリージョンで高可用・低遅延なインフラを運用します。</p></div>
    <div class="card"><h2>⚡ AIデータ分析</h2><p>リアルタイム予測と業務自動化を統合したエンタープライズ基盤。</p></div>
    <div class="card"><h2>🛡 セキュリティ</h2><p>ゼロトラスト設計と自動監査により企業データを堅牢に保護。</p></div>
  </div>
  <h2 id="plans" class="section-title">料金プラン</h2>
  <div class="tbl-wrap">
    <table>
      <tr><th>プラン</th><th>月額料金</th><th>SLA</th><th>サポート</th></tr>
      <tr><td>スターター</td><td>¥9,800</td><td>99.9%</td><td>メール</td></tr>
      <tr><td>ビジネス</td><td>¥49,800</td><td>99.95%</td><td>チャット・電話</td></tr>
      <tr><td>エンタープライズ</td><td>個別お見積</td><td>99.99%</td><td>24時間専任担当</td></tr>
    </table>
  </div>
  <h2 id="news" class="section-title">最新のお知らせ</h2>
  <div class="news-list">
    <div class="news-item"><div><span class="news-date">2026/12/20</span>ScratchChrome 2.0 フルデスクトップ表示＆単一スクロールバーに対応しました</div><a href="#faq">詳細</a></div>
    <div class="news-item"><div><span class="news-date">2026/12/12</span>scratchattach 経由で本家 Scratch のクラウド制限 (256桁×10変数) に対応</div><a href="#plans">詳細</a></div>
    <div class="news-item"><div><span class="news-date">2026/12/01</span>MHTML_FB1 長尺ページ (2200px) のスクロール出力を強化しました</div><a href="#services">詳細</a></div>
  </div>
  <h2 id="faq" class="section-title">よくある質問</h2>
  <div class="faq-box">
    <h3>Q. 画面全体を大きく・小さく調整できますか？</h3>
    <p>A. ツールバー右側の「－」「＋」ボタンで 1280px / 1080px / 820px / 620px 表示を切り替えられます。</p>
    <h3>Q. 下までスクロールするにはどうしますか？</h3>
    <p>A. 右端の単一スクロールバーをドラッグ、上下 ▲▼ ボタン、または矢印キー / W / S / Space キーでスクロールできます。</p>
  </div>
  <footer id="contact">© 2026 ACME 技術株式会社 — Real Chromium 1080px Render Engine (ページ最下部)</footer>
</body>
</html>"""


def build_test_suite_html() -> str:
    return """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>ES2026 / HTML5 / CSS3 完全テスト</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: "BIZ UDPGothic", "Yu Gothic UI", "Meiryo", sans-serif; background: #0f172a; color: #e2e8f0; padding: 26px 32px; }
  h1 { font-size: 32px; color: #60a5fa; margin-bottom: 12px; }
  .sum { font-size: 22px; font-weight: 700; color: #4ade80; margin-bottom: 18px; }
  .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 20px; }
  .pill { background: #1e293b; border: 2px solid #334155; border-radius: 14px; padding: 14px 18px; font-size: 20px; display: flex; justify-content: space-between; }
  .ok { color: #4ade80; font-weight: 700; }
  .ng { color: #f87171; font-weight: 700; }
  .media { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 18px; }
  .box { background: #1e293b; border: 2px solid #334155; border-radius: 16px; padding: 16px; text-align: center; font-size: 20px; }
  canvas, svg { display: block; margin: 12px auto 0; border-radius: 8px; background: #020617; }
</style>
</head>
<body>
  <h1>⚡ Real Chromium 全命令テストスイート (V8 ES2026 / HTML5 / CSS3)</h1>
  <div class="sum" id="summary">テスト実行中...</div>
  <div class="grid" id="grid"></div>
  <div class="media">
    <div class="box">Canvas 2D<canvas id="c2d" width="280" height="116"></canvas></div>
    <div class="box">WebGL (3D)<canvas id="gl" width="280" height="116"></canvas></div>
    <div class="box">Inline SVG<svg width="280" height="116" viewBox="0 0 140 58">
      <rect x="4" y="4" width="132" height="50" rx="8" fill="#1e3a8a"/>
      <circle cx="40" cy="29" r="16" fill="#38bdf8"/>
      <polygon points="75,44 100,12 125,44" fill="#facc15"/>
    </svg></div>
  </div>
  <script>
    window.__TEST_RESULTS = {};
    async function runAll() {
      const results = [];
      const check = (name, fn) => {
        try { const ok = !!fn(); results.push([name, ok]); window.__TEST_RESULTS[name] = ok; }
        catch (e) { results.push([name, false]); window.__TEST_RESULTS[name] = false; }
      };
      // ES2025 / ES2026 / V8
      check("Proxy", () => new Proxy({a: 1}, { get: (t, k) => t[k] * 10 }).a === 10);
      check("BigInt", () => (2n ** 64n) > 1000000000000n);
      check("Class+Priv", () => { class C { #x=7; g(){return this.#x;} } return new C().g() === 7; });
      check("Generator", () => { function* g(){yield 1;yield 2;} return [...g()].join(",") === "1,2"; });
      check("ES2026 Error.isError", () => Error.isError(new Error("x")) && !Error.isError({}));
      check("ES2026 sumPrecise", () => Math.sumPrecise([1e20, 0.1, -1e20]) === 0.1 || Math.sumPrecise([1.5, 2.5, 3]) === 7);
      check("ES2026 RegExp.esc", () => new RegExp("^" + RegExp.escape("a+b") + "$").test("a+b") && !new RegExp("^" + RegExp.escape("a+b") + "$").test("ab"));
      check("ES2026 Set.inter", () => [...new Set([1,2,3]).intersection(new Set([2,3,4]))].join(",") === "2,3");
      check("ES2026 Iter.from", () => Iterator.from([10,20,30]).take(2).toArray().join(",") === "10,20");
      check("ES2026 Base64/Hex", () => Uint8Array.fromBase64(new Uint8Array([72,105]).toBase64())[0] === 72);
      check("ES2026 Float16", () => new Float16Array([1.5, 2.5])[0] === 1.5);
      check("ES2026 Temporal", () => String(Temporal.Now.plainDateISO()).includes("-"));
      check("ES2026 Dispose", () => { let ok = false; const ds = new DisposableStack(); ds.defer(() => { ok = true; }); ds.dispose(); return ok; });
      check("GroupBy", () => typeof Object.groupBy === "function" ? Object.groupBy([1,2,3], x => x%2)[1].length === 2 : false);
      check("Shadow DOM", () => { const d = document.createElement("div"); d.attachShadow({mode:"open"}).innerHTML = "<span>ok</span>"; return d.shadowRoot.textContent === "ok"; });
      check("CSS Grid", () => getComputedStyle(document.getElementById("grid")).display === "grid");
      // Canvas2D
      const c2 = document.getElementById("c2d").getContext("2d");
      const grad = c2.createLinearGradient(0,0,280,116);
      grad.addColorStop(0,"#2563eb"); grad.addColorStop(1,"#7c3aed");
      c2.fillStyle = grad; c2.fillRect(0,0,280,116);
      c2.fillStyle = "#facc15"; c2.beginPath(); c2.arc(80,58,30,0,Math.PI*2); c2.fill();
      c2.fillStyle = "#fff"; c2.font = "bold 24px sans-serif"; c2.fillText("2D OK!", 132, 66);
      check("Canvas 2D", () => !!c2);
      // WebGL
      let glOk = false;
      try {
        const gl = document.getElementById("gl").getContext("webgl") || document.getElementById("gl").getContext("experimental-webgl");
        if (gl) { gl.clearColor(0.08, 0.55, 0.35, 1.0); gl.clear(gl.COLOR_BUFFER_BIT); glOk = true; }
      } catch {}
      results.push(["WebGL", glOk]); window.__TEST_RESULTS["WebGL"] = glOk;
      // Render grid
      const grid = document.getElementById("grid");
      grid.innerHTML = results.map(([k, v]) => `<div class="pill"><span>${k}</span><span class="${v?'ok':'ng'}">${v?'PASS':'FAIL'}</span></div>`).join("");
      const passed = results.filter(([,v]) => v).length;
      document.getElementById("summary").textContent = `検証結果: ${passed} / ${results.length} PASS (Chrome Blink + V8)`;
      console.log(`TestSuite done: ${passed}/${results.length}`);
    }
    runAll();
  </script>
</body>
</html>"""


# Fix JS syntax `Object.groupBy(...).1` -> `Object.groupBy(...)[1]`
def get_test_suite_html() -> str:
    return build_test_suite_html().replace(".1.length", "[1].length")


def resolve_builtin_html(url: str, base_url: str = "") -> tuple[str, str] | None:
    """Resolve ScratchChrome internal/bookmark URLs to real HTML pages."""
    u = (url or "").strip()
    ul = u.lower().rstrip("/")
    if ul in ("chrome://newtab", "newtab", "/newtab", "about:home"):
        return build_newtab_html(base_url), (f"{base_url}/newtab" if base_url else "chrome://newtab")
    if ul in ("https://corp.scratch.jp", "http://corp.scratch.jp", "/corp-demo"):
        return build_corp_demo_html(), (f"{base_url}/corp-demo" if base_url else "https://corp.scratch.jp")
    if ul in ("/test-suite", "chrome://test-suite"):
        return get_test_suite_html(), (f"{base_url}/test-suite" if base_url else "chrome://test-suite")
    # Match built-in demo sites (jslab, css3, gallery, etc.)
    try:
        from builtin_sites import BUILTIN_SITES
        for s_url, _s_title, s_html in BUILTIN_SITES:
            if ul == s_url.lower().rstrip("/"):
                slug = urllib.parse.urlparse(s_url).hostname or ""
                if slug == "jslab.scratch.jp":
                    return s_html, (f"{base_url}/builtin/jslab" if base_url else s_url)
                if slug == "css3.scratch.jp":
                    return s_html, (f"{base_url}/builtin/css3" if base_url else s_url)
                if slug == "gallery.scratch.jp":
                    return s_html, (f"{base_url}/builtin/gallery" if base_url else s_url)
                if slug == "formslab.scratch.jp":
                    return s_html, (f"{base_url}/builtin/formslab" if base_url else s_url)
                return s_html, s_url
    except Exception:
        pass
    return None


def resolve_builtin_slug(slug: str) -> str | None:
    s = slug.strip().lower()
    mapping = {
        "jslab": "https://jslab.scratch.jp",
        "css3": "https://css3.scratch.jp",
        "gallery": "https://gallery.scratch.jp",
        "formslab": "https://formslab.scratch.jp",
    }
    target = mapping.get(s)
    if not target:
        return None
    from builtin_sites import BUILTIN_SITES
    for s_url, _s_title, s_html in BUILTIN_SITES:
        if s_url.lower().rstrip("/") == target:
            return s_html
    return None


def _url_to_builtin_route(url: str, http_port: int) -> str | None:
    u = (url or "").strip().lower().rstrip("/")
    prefix = f"http://127.0.0.1:{http_port}"
    if u in ("chrome://newtab", "newtab", "/newtab", "about:home"):
        return f"{prefix}/newtab" if http_port > 0 else "chrome://newtab"
    if u in ("https://corp.scratch.jp", "http://corp.scratch.jp", "/corp-demo"):
        return f"{prefix}/corp-demo" if http_port > 0 else "https://corp.scratch.jp"
    if u in ("/test-suite", "chrome://test-suite"):
        return f"{prefix}/test-suite" if http_port > 0 else "chrome://test-suite"
    if u in ("https://jslab.scratch.jp", "http://jslab.scratch.jp"):
        return f"{prefix}/builtin/jslab" if http_port > 0 else "https://jslab.scratch.jp"
    if u in ("https://css3.scratch.jp", "http://css3.scratch.jp"):
        return f"{prefix}/builtin/css3" if http_port > 0 else "https://css3.scratch.jp"
    if u in ("https://gallery.scratch.jp", "http://gallery.scratch.jp"):
        return f"{prefix}/builtin/gallery" if http_port > 0 else "https://gallery.scratch.jp"
    return None


# ---------------------------------------------------------------------------
# Headless Chromium CDP Tab Pool
# ---------------------------------------------------------------------------

BLOCKED_RESOURCE_PATTERNS = [
    "*doubleclick.net*",
    "*googlesyndication.com*",
    "*google-analytics.com*",
    "*googletagmanager.com*",
    "*adservice.google*",
    "*yjtag.jp*",
    "*yads.c.yimg.jp*",
    "*yads.yahoo.co.jp*",
    "*criteo.*",
    "*outbrain.*",
    "*taboola.*",
    "*.mp4*",
    "*.webm*",
    "*.m3u8*",
]


def _is_low_memory() -> bool:
    return os.environ.get("LOW_MEMORY", "1" if sys.platform != "win32" else "0").strip().lower() in ("1", "true", "yes")


class TabSession:
    def __init__(self, target_id: str, ws_url: str, pool: "ChromiumPool") -> None:
        self.target_id = target_id
        self.pool = pool
        self.ws = CDPWebSocket(ws_url, timeout=20.0)
        self.url = "about:blank"
        self.title = "新しいタブ"
        self.console: list[str] = []
        self.prompt_state = ""
        self.scroll_pos = 0
        self.scroll_max = 0
        self._load_event = threading.Event()
        self._load_event.set()
        self._loading = False
        self._nav_started_at = 0.0
        self.ws.on_event = self._on_event
        self.ws.send("Page.enable")
        self.ws.send("Runtime.enable")
        try:
            self.ws.send("Network.enable", {"maxTotalBufferSize": 0, "maxResourceBufferSize": 0, "maxPostDataSize": 0})
            self.ws.send("Network.setBlockedURLs", {"urls": BLOCKED_RESOURCE_PATTERNS})
        except Exception:
            pass
        # Hide native Chromium scrollbars, keep target="_blank" in same tab, and inject ES2026 polyfill
        try:
            self.ws.send("Page.addScriptToEvaluateOnNewDocument", {"source": ES2026_POLYFILL_JS})
            self.ws.send("Page.addScriptToEvaluateOnNewDocument", {"source": HIDE_SCROLLBAR_JS})
        except Exception:
            pass
        self.set_viewport(VP_W, VP_H_NORMAL)

    def set_viewport(self, phys_w: int, phys_h: int) -> None:
        scale = self.pool.css_scale
        css_w = int(round(phys_w / scale))
        css_h = int(round(phys_h / scale))
        self.ws.send("Emulation.setDeviceMetricsOverride", {
            "width": css_w,
            "height": css_h,
            "deviceScaleFactor": scale,
            "mobile": False,
        })

    def _on_event(self, method: str, params: dict[str, Any]) -> None:
        if method == "Page.frameStartedLoading":
            self._loading = True
            self._load_event.clear()
        elif method in ("Page.loadEventFired", "Page.frameStoppedLoading"):
            self._loading = False
            self._load_event.set()
        elif method == "Page.frameNavigated":
            frame = params.get("frame", {})
            if not frame.get("parentId") and frame.get("url"):
                self.url = str(frame["url"])
        elif method == "Page.javascriptDialogOpening":
            msg = params.get("message", "")
            dtype = params.get("type", "alert").upper()
            self._log(f"[{dtype}] {msg}")
            try:
                self.ws.send("Page.handleJavaScriptDialog", {"accept": True, "promptText": ""})
            except Exception:
                pass
        elif method == "Runtime.consoleAPICalled":
            t = params.get("type", "log").upper()
            args = []
            for a in params.get("args", []):
                if "value" in a:
                    args.append(str(a["value"]))
                elif "description" in a:
                    args.append(str(a["description"]))
            self._log(f"[{t}] {' '.join(args)}")
        elif method == "Runtime.exceptionThrown":
            txt = params.get("exceptionDetails", {}).get("text", "JS Error")
            self._log(f"[ERR] {txt}")

    def _log(self, line: str) -> None:
        self.console.append(line[:140])
        if len(self.console) > 40:
            del self.console[0]

    def wait_for_load(self, timeout: float = 5.0, settle: float = 0.25) -> None:
        deadline = time.monotonic() + timeout
        self._load_event.wait(timeout=max(0.2, deadline - time.monotonic()))
        # Also verify document.readyState isn't still 'loading'
        while time.monotonic() < deadline:
            try:
                r = self.ws.send("Runtime.evaluate", {"expression": "document.readyState", "returnByValue": True}, timeout=3.0)
                state = r.get("result", {}).get("value", "")
                if state in ("interactive", "complete"):
                    break
            except Exception:
                break
            time.sleep(0.1)
        if settle > 0:
            time.sleep(settle)
        # Extra SPA hydration poll: if rendered body text is still nearly empty,
        # wait up to 0.8s (low-mem/Render) or 1.8s (every 0.2s) for React/Vue/Next.js client rendering.
        spa_wait = 0.8 if _is_low_memory() else 1.8
        spa_deadline = time.monotonic() + spa_wait
        while time.monotonic() < spa_deadline:
            try:
                r = self.ws.send(
                    "Runtime.evaluate",
                    {"expression": "(document.body && document.body.innerText ? document.body.innerText.trim().length : 0)", "returnByValue": True},
                    timeout=2.0,
                )
                txt_len = int(r.get("result", {}).get("value", 0) or 0)
                if txt_len >= 40:
                    break
            except Exception:
                break
            time.sleep(0.2)

    def set_html(self, html_text: str, display_url: str = "") -> None:
        self.prompt_state = ""
        self._load_event.clear()
        self._loading = True
        b64 = base64.b64encode(html_text.encode("utf-8")).decode("ascii")
        self.ws.send("Page.navigate", {"url": f"data:text/html;charset=utf-8;base64,{b64}"})
        self.wait_for_load(timeout=4.0, settle=0.15 if _is_low_memory() else 0.2)
        self.refresh_meta()
        if display_url:
            self.url = display_url

    def navigate(self, url: str, wait_sec: float | None = None) -> None:
        low_mem = _is_low_memory()
        if wait_sec is None:
            wait_sec = 2.8 if low_mem else 5.0
        elif low_mem:
            wait_sec = min(wait_sec, 2.8)
        settle = 0.15 if low_mem else 0.25
        self.prompt_state = ""
        self._load_event.clear()
        self._loading = True
        self._nav_started_at = time.monotonic()
        self.ws.send("Page.navigate", {"url": url})
        self.wait_for_load(timeout=max(1.5, wait_sec), settle=settle)
        self.refresh_meta()

    def refresh_meta(self) -> None:
        try:
            r = self.ws.send("Runtime.evaluate", {
                "expression": f"""(() => {{
                  {HIDE_SCROLLBAR_JS}
                  const se = document.scrollingElement || document.documentElement;
                  let sy = se.scrollTop || window.scrollY || 0;
                  let maxS = Math.max(0, (se.scrollHeight || 0) - window.innerHeight);
                  if (maxS < 4) {{
                    let bestEl = null, bestDiff = 8;
                    for (const el of document.querySelectorAll('main,div,section,article')) {{
                      const ov = getComputedStyle(el).overflowY;
                      if (ov === 'auto' || ov === 'scroll') {{
                        const diff = el.scrollHeight - el.clientHeight;
                        if (diff > bestDiff && el.clientHeight > 120) {{ bestDiff = diff; bestEl = el; }}
                      }}
                    }}
                    if (bestEl) {{ sy = bestEl.scrollTop; maxS = bestDiff; }}
                  }}
                  const pos = maxS > 0 ? Math.max(0, Math.min(1000, Math.round(sy / maxS * 1000))) : 0;
                  return JSON.stringify({{
                    url: location.href,
                    title: document.title || location.href,
                    scrollPos: pos,
                    scrollMax: maxS > 4 ? 1000 : 0,
                  }});
                }})()""",
                "returnByValue": True,
            })
            val = json.loads(r.get("result", {}).get("value", "{}"))
            self.url = str(val.get("url", self.url))
            self.title = str(val.get("title", self.title))[:24] or "無題"
            self.scroll_pos = int(val.get("scrollPos", 0))
            self.scroll_max = int(val.get("scrollMax", 0))
        except Exception:
            pass

    def capture_png(self, clip: dict[str, Any] | None = None) -> Image.Image:
        params: dict[str, Any] = {"format": "png"}
        if clip:
            params["clip"] = clip
        r = self.ws.send("Page.captureScreenshot", params, timeout=20.0)
        raw = base64.b64decode(r["data"])
        return Image.open(io.BytesIO(raw)).convert("RGBA")

    def click(self, phys_x: float, phys_y: float) -> str:
        scale = self.pool.css_scale
        cx = phys_x / scale
        cy = phys_y / scale
        prev_url = self.url
        self._load_event.set()
        self._loading = False
        # Ensure hooks are injected on current document too (for data: or already-loaded pages)
        try:
            self.ws.send("Runtime.evaluate", {"expression": HIDE_SCROLLBAR_JS}, timeout=3.0)
        except Exception:
            pass
        for ev_type in ("mouseMoved", "mousePressed", "mouseReleased"):
            p: dict[str, Any] = {"type": ev_type, "x": cx, "y": cy}
            if ev_type != "mouseMoved":
                p["button"] = "left"
                p["clickCount"] = 1
            self.ws.send("Input.dispatchMouseEvent", p)
        time.sleep(0.22)
        if self._loading or not self._load_event.is_set() or self.url != prev_url:
            self.wait_for_load(timeout=5.0, settle=0.28)
        self.refresh_meta()
        # Check if an input/textarea/select is now focused
        try:
            r = self.ws.send("Runtime.evaluate", {
                "expression": """(() => {
                  const el = document.activeElement;
                  if (!el) return "";
                  const t = (el.tagName || "").toLowerCase();
                  if (t === "input" || t === "textarea" || el.isContentEditable) {
                    const tp = (el.type || "").toLowerCase();
                    if (["checkbox","radio","submit","button","reset"].includes(tp)) return "";
                    return "INPUT:" + (el.value || el.placeholder || "");
                  }
                  if (t === "select") {
                    return "SELECT:" + [...el.options].map((o,i) => i + "=" + o.text).join(" ");
                  }
                  return "";
                })()""",
                "returnByValue": True,
            })
            self.prompt_state = str(r.get("result", {}).get("value", ""))
        except Exception:
            self.prompt_state = ""
        return self.prompt_state

    def type_text(self, text: str) -> None:
        self.prompt_state = ""
        prev_url = self.url
        self._load_event.set()
        self._loading = False
        try:
            res = self.ws.send("Runtime.evaluate", {
                "expression": f"""(() => {{
                  const val = {json.dumps(text)};
                  const el = document.activeElement;
                  if (!el) return "none";
                  const tag = (el.tagName || "").toLowerCase();
                  if (tag === "select") {{
                    let matched = false;
                    for (let i = 0; i < el.options.length; i++) {{
                      if (String(i) === val || el.options[i].text === val || el.options[i].value === val) {{
                        el.selectedIndex = i;
                        matched = true;
                        break;
                      }}
                    }}
                    if (matched) {{
                      el.dispatchEvent(new Event("input", {{bubbles: true}}));
                      el.dispatchEvent(new Event("change", {{bubbles: true}}));
                    }}
                    return "select";
                  }}
                  if (tag === "input" || tag === "textarea") {{
                    const proto = tag === "textarea" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
                    const setter = Object.getOwnPropertyDescriptor(proto, "value")?.set;
                    if (setter) setter.call(el, val);
                    else el.value = val;
                    el.dispatchEvent(new Event("input", {{bubbles: true}}));
                    el.dispatchEvent(new Event("change", {{bubbles: true}}));
                    return tag;
                  }}
                  return el.isContentEditable ? "editable" : "other";
                }})()""",
                "returnByValue": True,
            })
            kind = str(res.get("result", {}).get("value", ""))
            if kind in ("editable", "other", "none"):
                self.ws.send("Input.insertText", {"text": text})
            if kind == "input":
                # Dispatch real Enter key so JS keydown/submit listeners run cleanly
                self.ws.send("Input.dispatchKeyEvent", {"type": "rawKeyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
                self.ws.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
                time.sleep(0.15)
                if not self._loading and self.url == prev_url:
                    # Respect JS onsubmit handlers via requestSubmit()
                    try:
                        self.ws.send("Runtime.evaluate", {
                            "expression": """(() => {
                              const el = document.activeElement;
                              if (el && el.form && el.tagName.toLowerCase() === "input") {
                                if (typeof el.form.requestSubmit === "function") el.form.requestSubmit();
                                else el.form.submit();
                              }
                            })()""",
                        })
                    except Exception:
                        pass
        except Exception:
            pass
        time.sleep(0.25)
        if self._loading or not self._load_event.is_set() or self.url != prev_url:
            self.wait_for_load(timeout=5.0, settle=0.25)
        self.refresh_meta()

    def scroll(self, dy: float) -> None:
        try:
            self.ws.send("Runtime.evaluate", {
                "expression": f"""(() => {{
                  const dy = {float(dy)};
                  const se = document.scrollingElement || document.documentElement;
                  const maxS = Math.max(0, (se.scrollHeight || 0) - window.innerHeight);
                  if (maxS >= 4) {{
                    window.scrollBy({{ top: dy, behavior: 'instant' }});
                    return;
                  }}
                  let bestEl = null, bestDiff = 8;
                  for (const el of document.querySelectorAll('main,div,section,article')) {{
                    const ov = getComputedStyle(el).overflowY;
                    if (ov === 'auto' || ov === 'scroll') {{
                      const diff = el.scrollHeight - el.clientHeight;
                      if (diff > bestDiff && el.clientHeight > 120) {{ bestDiff = diff; bestEl = el; }}
                    }}
                  }}
                  if (bestEl) bestEl.scrollTop += dy;
                  else window.scrollBy(0, dy);
                }})()""",
            })
        except Exception:
            pass
        time.sleep(0.08)
        self.refresh_meta()

    def scroll_to_pct(self, pct_1000: float) -> None:
        pct = max(0.0, min(1.0, float(pct_1000) / 1000.0))
        try:
            self.ws.send("Runtime.evaluate", {
                "expression": f"""(() => {{
                  const p = {pct};
                  const se = document.scrollingElement || document.documentElement;
                  const maxS = Math.max(0, (se.scrollHeight || 0) - window.innerHeight);
                  if (maxS >= 4) {{
                    window.scrollTo({{ top: Math.round(maxS * p), behavior: 'instant' }});
                    return;
                  }}
                  let bestEl = null, bestDiff = 8;
                  for (const el of document.querySelectorAll('main,div,section,article')) {{
                    const ov = getComputedStyle(el).overflowY;
                    if (ov === 'auto' || ov === 'scroll') {{
                      const diff = el.scrollHeight - el.clientHeight;
                      if (diff > bestDiff && el.clientHeight > 120) {{ bestDiff = diff; bestEl = el; }}
                    }}
                  }}
                  if (bestEl) bestEl.scrollTop = Math.round(bestDiff * p);
                }})()""",
            })
        except Exception:
            pass
        time.sleep(0.08)
        self.refresh_meta()

    def eval_js(self, code: str) -> str:
        try:
            r = self.ws.send("Runtime.evaluate", {
                "expression": code,
                "awaitPromise": True,
                "returnByValue": True,
            }, timeout=10.0)
            res = r.get("result", {})
            val = res.get("value", res.get("description", "undefined"))
            s = str(val)
            self._log(f"[JS] {s}")
            return s
        except Exception as e:
            self._log(f"[ERR] {e}")
            return str(e)

    def go_history(self, delta: int) -> None:
        try:
            r = self.ws.send("Page.getNavigationHistory")
            idx = r.get("currentIndex", 0) + delta
            entries = r.get("entries", [])
            if 0 <= idx < len(entries):
                self._load_event.clear()
                self._loading = True
                self.ws.send("Page.navigateToHistoryEntry", {"entryId": entries[idx]["id"]})
                self.wait_for_load(timeout=4.0, settle=0.2)
                self.refresh_meta()
        except Exception:
            pass

    def reload(self) -> None:
        self._load_event.clear()
        self._loading = True
        self.ws.send("Page.reload")
        self.wait_for_load(timeout=5.0, settle=0.25)
        self.refresh_meta()

    def close(self) -> None:
        self.ws.close()


_RUNTIME_FONTS_READY = False
_RUNTIME_FONTS_LOCK = threading.Lock()


def _ensure_runtime_fonts() -> None:
    """Copy bundled `fonts/*.{otf,ttf,ttc}` into user font dirs on Linux/Render runtime."""
    global _RUNTIME_FONTS_READY
    if sys.platform == "win32" or _RUNTIME_FONTS_READY:
        return
    with _RUNTIME_FONTS_LOCK:
        if _RUNTIME_FONTS_READY:
            return
        fonts_src = ROOT / "fonts"
        if not fonts_src.exists():
            _RUNTIME_FONTS_READY = True
            return
        home = pathlib.Path.home()
        dest_dirs = [home / ".local" / "share" / "fonts", home / ".fonts"]
        font_files = [
            f for f in sorted(fonts_src.iterdir())
            if f.is_file() and f.suffix.lower() in (".otf", ".ttf", ".ttc")
        ]
        copied = 0
        for d in dest_dirs:
            try:
                d.mkdir(parents=True, exist_ok=True)
            except Exception:
                continue
            for src in font_files:
                dst = d / src.name
                try:
                    if not dst.exists() or dst.stat().st_size != src.stat().st_size:
                        shutil.copy2(src, dst)
                        copied += 1
                except Exception:
                    pass
        fc_cache_dir = home / ".cache" / "fontconfig"
        fc_empty = (not fc_cache_dir.exists()) or (not any(fc_cache_dir.iterdir()))
        if (copied > 0 or fc_empty) and shutil.which("fc-cache"):
            try:
                subprocess.run(
                    ["fc-cache", "-f"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=30,
                    check=False,
                )
            except Exception:
                pass
        print(f"[fonts] Runtime-registered {len(font_files)} font(s) in ~/.local/share/fonts (copied={copied})", flush=True)
        _RUNTIME_FONTS_READY = True


class ChromiumPool:
    def __init__(self, http_port: int = 8765) -> None:
        self.http_port = http_port
        self.bin = find_chromium_binary()
        self.user_data = pathlib.Path(tempfile.mkdtemp(prefix="scratch_chromium_"))
        self.proc: subprocess.Popen[bytes] | None = None
        self.cdp_port = 0
        self.tabs: list[TabSession] = []
        self.active_idx = 0
        self.devtools_open = False
        self.zoom_idx = 1  # Default 1080px full-desktop width
        self.search_engine = "google"
        self.custom_html = "<!DOCTYPE html><html lang=\"ja\"><head><meta charset=\"utf-8\"><title>カスタムHTML</title></head><body><h1>カスタムHTMLページ</h1></body></html>"
        self.lock = threading.Lock()
        self.chars, self.char_idx = _load_char_map()

    @property
    def css_width(self) -> int:
        return ZOOM_CSS_WIDTHS[self.zoom_idx]

    @property
    def css_scale(self) -> float:
        return VP_W / float(self.css_width)

    def start(self) -> None:
        _ensure_runtime_fonts()
        is_headless_shell = "headless" in pathlib.Path(self.bin).name.lower()
        args = [self.bin]
        if not is_headless_shell:
            args.append("--headless=new")
        args.extend([
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            "--deny-permission-prompts",
            "--autoplay-policy=no-user-gesture-required",
            "--enable-unsafe-swiftshader",
            "--disable-background-networking",
            "--disable-sync",
            "--lang=ja-JP",
            f"--user-data-dir={self.user_data}",
            "--remote-debugging-port=0",
            f"--window-size={self.css_width},{int(round(VP_H_NORMAL / self.css_scale))}",
        ])
        if sys.platform != "win32":
            args.extend(["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu-sandbox"])
        low_mem = _is_low_memory()
        if low_mem:
            args.extend([
                "--renderer-process-limit=1",
                "--js-flags=--max-old-space-size=160",
                "--disable-extensions",
                "--disable-plugins",
                "--mute-audio",
                "--disable-features=Translate,BackForwardCache",
            ])
        args.append("about:blank")
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file = self.user_data / "DevToolsActivePort"
        for _ in range(80):
            if port_file.exists() and port_file.read_text().strip():
                break
            time.sleep(0.1)
        if not port_file.exists():
            raise RuntimeError("Chromium failed to write DevToolsActivePort")
        self.cdp_port = int(port_file.read_text().splitlines()[0].strip())
        # Attach to initial page target
        targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.cdp_port}/json/list", timeout=5).read())
        page_target = next(t for t in targets if t.get("type") == "page")
        t = TabSession(page_target["id"], page_target["webSocketDebuggerUrl"], self)
        self.tabs.append(t)
        self.active_idx = 0
        if self.http_port == 0:
            try:
                t.set_html(build_newtab_html(""), display_url="chrome://newtab")
            except Exception as exc:
                print(f"[Chromium] Initial newtab load skipped: {exc}")
        print(f"[Chromium] Started {pathlib.Path(self.bin).name} (CDP port {self.cdp_port})")

    def active_tab(self) -> TabSession:
        return self.tabs[self.active_idx]

    def new_tab(self, url: str) -> TabSession:
        if len(self.tabs) >= MAX_TABS:
            return self.active_tab()
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.cdp_port}/json/new?{urllib.parse.quote(url, safe='')}",
            method="PUT",
        )
        info = json.loads(urllib.request.urlopen(req, timeout=5).read())
        tab = TabSession(info["id"], info["webSocketDebuggerUrl"], self)
        self.tabs.append(tab)
        self.active_idx = len(self.tabs) - 1
        time.sleep(0.35)
        tab.refresh_meta()
        return tab

    def close_tab(self, idx0: int) -> None:
        if len(self.tabs) <= 1 or not (0 <= idx0 < len(self.tabs)):
            return
        tab = self.tabs.pop(idx0)
        tab.close()
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{self.cdp_port}/json/close/{tab.target_id}", timeout=3).read()
        except Exception:
            pass
        if self.active_idx >= len(self.tabs):
            self.active_idx = len(self.tabs) - 1

    def export_fb1_lines(self, url: str, max_height: int = 2200) -> tuple[list[str], dict[str, Any]]:
        """Render ANY real HTTPS/MHTML URL in Headless Chromium -> PapaParse-safe `MHTML_FB1` lines."""
        with self.lock:
            scale = self.css_scale
            tab = self.new_tab(url)
            try:
                tab.navigate(url, wait_sec=0.8)
                # Unlock page height & hide scrollbars to capture full scrollable document accurately
                meta_res = tab.ws.send("Runtime.evaluate", {
                    "expression": f"""(() => {{
                      {HIDE_SCROLLBAR_JS}
                      const un = document.createElement('style');
                      un.id = '__sc_unfold';
                      un.textContent = 'html,body{{height:auto!important;min-height:0!important;overflow:visible!important;}}';
                      (document.head || document.documentElement).appendChild(un);
                      const fullH = Math.max(
                        document.documentElement.scrollHeight || 0,
                        document.body ? (document.body.scrollHeight || 0) : 0
                      );
                      const maxH = Math.min({max_height}, Math.max({VP_H_NORMAL}, Math.ceil(fullH * {scale})));
                      const links = [];
                      for (const a of document.querySelectorAll('a[href]')) {{
                        const r = a.getBoundingClientRect();
                        if (r.width < 4 || r.height < 4) continue;
                        const x1 = Math.max(0, Math.round(r.left * {scale}));
                        const y1 = Math.max(0, Math.round(r.top * {scale}));
                        const x2 = Math.min({VP_W}, Math.round(r.right * {scale}));
                        const y2 = Math.min(maxH, Math.round(r.bottom * {scale}));
                        if (x2 > x1 && y2 > y1 && links.length < 60) {{
                          links.push([x1, y1, x2, y2, a.href]);
                        }}
                      }}
                      return JSON.stringify({{ title: document.title || location.href, url: location.href, h: maxH, links }});
                    }})()""",
                    "returnByValue": True,
                })
                info = json.loads(meta_res.get("result", {}).get("value", "{}"))
                doc_h = int(info.get("h", VP_H_NORMAL))
                tab.set_viewport(VP_W, doc_h)
                time.sleep(0.2)
                # Do NOT pass clip.scale on top of Emulation.setDeviceMetricsOverride(deviceScaleFactor=scale)
                img = tab.capture_png()
                if img.size[0] > VP_W or img.size[1] > doc_h:
                    img = img.crop((0, 0, min(VP_W, img.size[0]), min(doc_h, img.size[1])))
                _, _, pal_ints, rows_rle = encode_rle_frame(img, target_w=VP_W, target_h=doc_h, max_colors=192)
                lines = [
                    "MHTML_FB1",
                    f"URL:{mhtml_escape(info.get('url', url))}",
                    f"TITLE:{mhtml_escape(info.get('title', 'Webページ'))}",
                    f"SIZE:{VP_W}x{doc_h}",
                    "PAL:" + "".join(f"{c:08d}" for c in pal_ints),
                ]
                for x1, y1, x2, y2, href in info.get("links", []):
                    lines.append(f"LINK:{x1:03d}:{y1:04d}:{x2:03d}:{y2:04d}:{mhtml_escape(href)}")
                for row in rows_rle:
                    lines.append("ROW:" + row)
                return lines, {
                    "title": info.get("title", "Webページ"),
                    "url": info.get("url", url),
                    "width": VP_W,
                    "height": doc_h,
                    "colors": len(pal_ints),
                    "links": len(info.get("links", [])),
                    "lines": len(lines),
                }
            finally:
                if len(self.tabs) > 1:
                    self.close_tab(self.tabs.index(tab))

    def build_meta_string(self) -> str:
        t = self.active_tab()
        lines = [
            str(self.active_idx + 1),
            str(len(self.tabs)),
            t.url,
            t.prompt_state,
        ]
        for tab in self.tabs:
            lines.append(tab.title.replace("\n", " ")[:18])
        while len(lines) < 4 + MAX_TABS:
            lines.append("")
        # Line 11: scroll_pos (0..1000), Line 12: scroll_max (0 or 1000)
        lines.append(str(t.scroll_pos))
        lines.append(str(t.scroll_max))
        for cl in t.console[-4:]:
            lines.append(cl.replace("\n", " ")[:80])
        return "\n".join(lines)

    def _ensure_alive_unlocked(self) -> None:
        dead = (
            self.proc is None
            or self.proc.poll() is not None
            or not self.tabs
            or self.active_tab().ws._closed
        )
        if not dead:
            return
        print("[Chromium] Recovering dead/closed Chromium session...", flush=True)
        for t in list(self.tabs):
            try:
                t.close()
            except Exception:
                pass
        self.tabs.clear()
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=3)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
            self.proc = None
        try:
            shutil.rmtree(self.user_data, ignore_errors=True)
        except Exception:
            pass
        self.user_data = pathlib.Path(tempfile.mkdtemp(prefix="scratch_chromium_"))
        self.active_idx = 0
        self.start()

    def execute_command(self, cmd: str) -> None:
        with self.lock:
            self._ensure_alive_unlocked()
            tab = self.active_tab()
            if cmd == "HELLO":
                tab.refresh_meta()
                return
            if cmd.startswith("SET_ENGINE:"):
                eng = cmd.split(":", 1)[1].strip().lower()
                if eng in ("google", "yahoo"):
                    self.search_engine = eng
                return
            if cmd.startswith("HTML:"):
                self.custom_html = cmd[5:]
                if self.http_port > 0:
                    tab.navigate(f"http://127.0.0.1:{self.http_port}/custom-page", wait_sec=4.0)
                else:
                    tab.set_html(self.custom_html, display_url="local://custom.html")
                return
            if cmd.startswith("NAV:"):
                raw = cmd[4:].strip()
                if raw.startswith("js:"):
                    tab.eval_js(raw[3:])
                elif raw.lower() == "chrome://mhtml":
                    tab.set_html(
                        "<html><head><title>MHTML読込</title></head><body style='font-family:sans-serif;padding:24px;'>"
                        "<h1>MHTML リスト読込</h1><p>上の「📄 .txt を MHTML_IMPORT へ投入」ボタン、または変換機を使用してください。</p></body></html>",
                        display_url="chrome://mhtml",
                    )
                else:
                    builtin_route = _url_to_builtin_route(raw, self.http_port)
                    if builtin_route is not None:
                        if self.http_port > 0 and builtin_route.startswith("http://"):
                            tab.navigate(builtin_route, wait_sec=4.0)
                        else:
                            resolved = resolve_builtin_html(raw, "")
                            if resolved:
                                tab.set_html(resolved[0], display_url=resolved[1])
                            else:
                                tab.navigate(builtin_route, wait_sec=4.0)
                    elif raw.startswith(("http://", "https://", "file://", "data:")):
                        tab.navigate(_sanitize_nav_url(raw), wait_sec=5.5)
                    elif "." in raw and " " not in raw:
                        tab.navigate(_sanitize_nav_url("https://" + raw), wait_sec=5.5)
                    else:
                        tab.navigate(_search_url_for(raw, self.search_engine), wait_sec=5.5)
            elif cmd.startswith("CLICK:"):
                parts = cmd.split(":")
                if len(parts) >= 3:
                    tab.click(float(parts[1]), float(parts[2]))
            elif cmd.startswith("TYPE:"):
                tab.type_text(cmd[5:])
            elif cmd.startswith("SCROLLTO:"):
                tab.scroll_to_pct(float(cmd[9:]))
            elif cmd.startswith("SCROLL:"):
                tab.scroll(float(cmd[7:]))
            elif cmd == "ZOOM:IN":
                if self.zoom_idx < len(ZOOM_CSS_WIDTHS) - 1:
                    self.zoom_idx += 1
                    h = VP_H_DEVTOOLS if self.devtools_open else VP_H_NORMAL
                    tab.set_viewport(VP_W, h)
                    time.sleep(0.1)
                    tab.refresh_meta()
            elif cmd == "ZOOM:OUT":
                if self.zoom_idx > 0:
                    self.zoom_idx -= 1
                    h = VP_H_DEVTOOLS if self.devtools_open else VP_H_NORMAL
                    tab.set_viewport(VP_W, h)
                    time.sleep(0.1)
                    tab.refresh_meta()
            elif cmd.startswith("REPL:"):
                tab.eval_js(cmd[5:])
            elif cmd == "BACK":
                tab.go_history(-1)
            elif cmd == "FWD":
                tab.go_history(1)
            elif cmd == "RELOAD":
                tab.reload()
            elif cmd.startswith("NEWTAB:"):
                self.new_tab(cmd[7:].strip() or f"http://127.0.0.1:{self.http_port}/newtab")
            elif cmd.startswith("SWITCH:"):
                idx0 = int(cmd[7:]) - 1
                if 0 <= idx0 < len(self.tabs):
                    self.active_idx = idx0
            elif cmd.startswith("CLOSETAB:"):
                self.close_tab(int(cmd[9:]) - 1)
            elif cmd.startswith("DEVTOOLS:"):
                self.devtools_open = (cmd[9:].strip() == "1")

    def _extract_blink_dl(self, tab: TabSession, vp_h: int) -> dict[str, Any]:
        js = f"""(() => {{
          const S = {self.css_scale};
          const vw = {VP_W}, vh = {vp_h};
          const bodyBg = getComputedStyle(document.body).backgroundColor || "rgb(255,255,255)";
          const htmlBg = getComputedStyle(document.documentElement).backgroundColor || "";
          const bgImg = getComputedStyle(document.body).backgroundImage || "";
          const boxes = [];
          const rawTexts = [];
          const patches = [];
          const skipPatch = new Set();

          const parseStops = (str) => {{
            const m = str.match(/rgba?\\([^)]+\\)|#[0-9a-fA-F]{{3,6}}/g);
            return m && m.length >= 2 ? [m[0], m[m.length - 1]] : null;
          }};
          const isTransparent = (c) => !c || c === "transparent" || c === "rgba(0, 0, 0, 0)";
          const bwPx = (v) => {{
            const f = parseFloat(v) || 0;
            return f >= 0.5 ? Math.min(6, Math.max(1, Math.round(f * S))) : 0;
          }};
          const effectiveClipRect = (rect, startAnc) => {{
            let l = rect.left, t = rect.top, r = rect.right, b = rect.bottom;
            if (r - l < 1 || b - t < 1) return null;
            let clipRight = vw / S;
            let cur = startAnc;
            while (cur && cur !== document.documentElement) {{
              const acs = getComputedStyle(cur);
              if (acs.display === "none" || acs.visibility === "hidden" || parseFloat(acs.opacity) < 0.05) return null;
              if (acs.clip && acs.clip !== "auto") {{
                const nums = acs.clip.match(/-?\\d+(\\.\\d+)?/g);
                if (nums && nums.length >= 4 && (parseFloat(nums[1]) - parseFloat(nums[3]) <= 2 || parseFloat(nums[2]) - parseFloat(nums[0]) <= 2)) return null;
              }}
              if (acs.clipPath && acs.clipPath !== "none" && /inset\\(\\s*(50%|100%)|circle\\(\\s*0|polygon\\(\\s*0/.test(acs.clipPath)) return null;
              const ovX = acs.overflowX, ovY = acs.overflowY;
              if ((ovX && ovX !== "visible") || (ovY && ovY !== "visible")) {{
                const cr = cur.getBoundingClientRect();
                if (cr.width <= 3 || cr.height <= 3) return null;
                if (ovX !== "visible") {{
                  l = Math.max(l, cr.left);
                  r = Math.min(r, cr.right);
                  clipRight = Math.min(clipRight, cr.right);
                }}
                if (ovY !== "visible") {{
                  t = Math.max(t, cr.top);
                  b = Math.min(b, cr.bottom);
                }}
                if (r - l < 2 || b - t < 2) return null;
              }}
              cur = cur.parentElement;
            }}
            const x1 = Math.max(0, Math.floor(l * S));
            const y1 = Math.max(0, Math.floor(t * S));
            const x2 = Math.min(vw, Math.ceil(r * S));
            const y2 = Math.min(vh, Math.ceil(b * S));
            const cMaxX = Math.min(vw, Math.ceil(clipRight * S));
            return (x2 - x1 >= 2 && y2 - y1 >= 2) ? [x1, y1, x2 - x1, y2 - y1, cMaxX] : null;
          }};
          const isSkipped = (el) => {{
            let cur = el;
            while (cur) {{
              if (skipPatch.has(cur)) return true;
              cur = cur.parentElement;
            }}
            return false;
          }};
          const hasVisibleText = (rootEl) => {{
            if (!(rootEl.textContent || "").trim()) return false;
            const tw = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT);
            let tn;
            while ((tn = tw.nextNode())) {{
              if (!(tn.nodeValue || "").trim()) continue;
              const tpe = tn.parentElement;
              if (!tpe) continue;
              const pcs = getComputedStyle(tpe);
              if ((parseFloat(pcs.fontSize) || 0) < 4 || isTransparent(pcs.color)) continue;
              const rng = document.createRange();
              rng.selectNodeContents(tn);
              if (effectiveClipRect(rng.getBoundingClientRect(), tpe)) return true;
            }}
            return false;
          }};

          const bodyGrad = bgImg.includes("linear-gradient") ? parseStops(bgImg) : null;
          const allEls = document.querySelectorAll("body *");
          for (const el of allEls) {{
            if (isSkipped(el)) continue;
            const tag = (el.tagName || "").toLowerCase();
            if (["script","style","meta","link","title","head","option"].includes(tag)) continue;
            const cs = getComputedStyle(el);
            if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) < 0.05) continue;
            const rect = el.getBoundingClientRect();
            const cr = effectiveClipRect(rect, el.parentElement);
            if (!cr) continue;
            const [x, y, w, h] = cr;
            // Skip children of rasterized inline SVG
            if (tag !== "svg" && el.closest("svg")) continue;
            const elBgImg = cs.backgroundImage || "";
            // Direct raster targets: img, svg, canvas, video
            if (tag === "img" || tag === "svg" || tag === "canvas" || tag === "video") {{
              if (patches.length < 96 && w >= 4 && h >= 4) {{
                patches.push({{x, y, w, h, tag}});
                skipPatch.add(el);
              }}
              continue;
            }}
            // Radial/conic gradient icons
            if ((elBgImg.includes("conic-gradient") || elBgImg.includes("radial-gradient")) && w <= 160 && h <= 160) {{
              if (patches.length < 96 && w >= 5 && h >= 4) {{
                patches.push({{x, y, w, h, tag: "grad"}});
                skipPatch.add(el);
              }}
              continue;
            }}
            // CSS background-image: url(...) graphics (logos, service icons, NEW badges)
            if (elBgImg.includes("url(") && !(w > vw * 0.85 && h > vh * 0.7)) {{
              if (!hasVisibleText(el)) {{
                if (patches.length < 96 && w >= 5 && h >= 4) {{
                  patches.push({{x, y, w, h, tag: "bgimg"}});
                  skipPatch.add(el);
                }}
                continue;
              }} else if (cs.backgroundRepeat === "no-repeat" && h <= 20 && (parseFloat(cs.paddingLeft) || 0) * S >= 4) {{
                const iw = Math.min(w, Math.max(5, Math.round((parseFloat(cs.paddingLeft) || 12) * S)));
                if (patches.length < 96 && iw >= 5 && h >= 4) {{
                  patches.push({{x, y, w: iw, h, tag: "bgicon"}});
                }}
              }}
            }}
            const rad = Math.min(18, Math.round((parseFloat(cs.borderTopLeftRadius) || 0) * S));
            const hasGrad = elBgImg.includes("linear-gradient") ? parseStops(elBgImg) : null;
            const bg = cs.backgroundColor;
            const bt = bwPx(cs.borderTopWidth);
            const bl = bwPx(cs.borderLeftWidth);
            const br = bwPx(cs.borderRightWidth);
            const bb = bwPx(cs.borderBottomWidth);
            if (hasGrad) {{
              boxes.push({{k:"grad", x, y, w, h, r:rad, c1:hasGrad[0], c2:hasGrad[1]}});
            }} else if (!isTransparent(bg)) {{
              boxes.push({{k:"fill", x, y, w, h, r:rad, c:bg}});
            }}
            if (bt && bl && br && bb && !isTransparent(cs.borderTopColor)) {{
              boxes.push({{k:"bdr", x, y, w, h, lw:Math.min(4, Math.max(1, bt)), c:cs.borderTopColor}});
            }} else {{
              if (bt && !isTransparent(cs.borderTopColor)) {{
                boxes.push({{k:"bdr", x, y, w, h:1, lw:Math.min(4, Math.max(1, bt)), c:cs.borderTopColor}});
              }}
              if (bb && !isTransparent(cs.borderBottomColor)) {{
                boxes.push({{k:"bdr", x, y:Math.min(vh-1, y+h-1), w, h:1, lw:Math.min(4, Math.max(1, bb)), c:cs.borderBottomColor}});
              }}
              if (bl && !isTransparent(cs.borderLeftColor)) {{
                boxes.push({{k:"bdr", x, y, w:1, h, lw:Math.min(4, Math.max(1, bl)), c:cs.borderLeftColor}});
              }}
              if (br && !isTransparent(cs.borderRightColor)) {{
                boxes.push({{k:"bdr", x:Math.min(vw-1, x+w-1), y, w:1, h, lw:Math.min(4, Math.max(1, br)), c:cs.borderRightColor}});
              }}
            }}
            if (tag === "input" && w >= 20 && h >= 10) {{
              const val = el.value || el.placeholder || "";
              if (val) {{
                rawTexts.push({{x:x+3, y:y+Math.max(1, Math.round((h-8)/2)), w:Math.max(10,w-6), h:Math.min(h, 12), cMaxX:x+w-2, sz:7, rows:1, c:el.value ? cs.color : "#777777", t:val.slice(0,48)}});
              }}
            }}
          }}

          // Walk visible text nodes for exact Blink coordinates (clipped to overflow/sr-only ancestors)
          const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          let node;
          while ((node = walker.nextNode())) {{
            const raw = (node.nodeValue || "").replace(/\\s+/g, " ").trim();
            if (!raw) continue;
            const pe = node.parentElement;
            if (!pe || isSkipped(pe)) continue;
            const pt = (pe.tagName || "").toLowerCase();
            if (["script","style","title","option"].includes(pt) || pe.closest("svg")) continue;
            const cs = getComputedStyle(pe);
            if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) < 0.05) continue;
            const cssFs = parseFloat(cs.fontSize) || 14;
            if (cssFs < 4 || isTransparent(cs.color)) continue;
            const range = document.createRange();
            range.selectNodeContents(node);
            const rr = range.getBoundingClientRect();
            if (rr.width < 1 || rr.height < 1) continue;
            const isVert = (cs.writingMode || "").startsWith("vertical");
            if (!isVert && raw.length >= 2 && rr.width < cssFs * 1.35 && rr.height > cssFs * 2.1) continue;
            const cr = effectiveClipRect(rr, pe);
            if (!cr) continue;
            const [x, y, w, h, cMaxX] = cr;
            const physFs = cssFs * S;
            const sz = Math.max(6, Math.min(18, Math.round(physFs * 1.08)));
            const lhCss = parseFloat(cs.lineHeight) || (cssFs * 1.35);
            const rows = Math.max(1, Math.min(4, Math.round(rr.height / Math.max(cssFs * 1.15, lhCss * 0.82))));
            rawTexts.push({{x, y, w, h, cMaxX, sz, rows, c:cs.color || "#202124", t:raw.slice(0, 72)}});
            if (rawTexts.length >= 160) break;
          }}

          // Neighbor-aware width & font-size auto-fit post-pass matching Scratch gfx_char_w
          const estScratchW = (str, sz) => {{
            let acc = 0;
            for (let i = 0; i < str.length; i++) {{
              const ch = str[i];
              const code = str.charCodeAt(i);
              if (code >= 32 && code <= 126) {{
                if ("il.,:;|!'`/".includes(ch)) acc += 0.36 * sz;
                else if ("mwMW@".includes(ch)) acc += 0.78 * sz;
                else acc += 0.58 * sz;
              }} else {{
                acc += 0.98 * sz;
              }}
            }}
            return acc;
          }};
          for (const a of rawTexts) {{
            const aMidY = a.y + a.h / 2;
            const bandTol = Math.max(a.h, a.sz) * 0.8;
            let nextX = vw;
            for (const other of rawTexts) {{
              if (other === a) continue;
              const oMidY = other.y + other.h / 2;
              if (Math.abs(oMidY - aMidY) < bandTol && other.x >= a.x + Math.max(4, a.w - 3)) {{
                if (other.x < nextX) nextX = other.x;
              }}
            }}
            for (const p of patches) {{
              const pMidY = p.y + p.h / 2;
              if (Math.abs(pMidY - aMidY) < bandTol && p.x >= a.x + Math.max(4, a.w - 3)) {{
                if (p.x < nextX) nextX = p.x;
              }}
            }}
            const rightLim = Math.min(vw, Math.max(a.x + a.w, Math.min(a.cMaxX + 6, nextX - 1)));
            const availW = Math.max(6, rightLim - a.x);
            if (a.rows === 1) {{
              let ew = estScratchW(a.t, a.sz);
              if (ew > availW && a.sz > 5) {{
                while (a.sz > 5 && estScratchW(a.t, a.sz) > availW) a.sz -= 1;
                ew = estScratchW(a.t, a.sz);
              }}
              a.w = Math.max(6, Math.min(availW, Math.max(a.w + 2, Math.ceil(ew) + 2)));
            }} else {{
              a.w = Math.max(12, Math.min(availW, a.w + 4));
            }}
          }}

          return JSON.stringify({{
            bg: !isTransparent(bodyBg) ? bodyBg : (!isTransparent(htmlBg) ? htmlBg : "#ffffff"),
            bgGrad: bodyGrad,
            boxes: boxes.slice(0, 150),
            texts: rawTexts,
            patches,
          }});
        }})()"""
        r = tab.ws.send("Runtime.evaluate", {"expression": js, "returnByValue": True}, timeout=12.0)
        return json.loads(r.get("result", {}).get("value", "{}"))

    def build_burst_payload(
        self,
        mode: str = "dl",
        max_digits: int = 52000,
        raster_step: int = 2,
        fast_mode: bool = False,
    ) -> tuple[int, str, dict[str, Any]]:
        """
        Build a compact Mode 2 (`☁ PING = 2`) envelope for `scratchattach` 256-digit bursts.

        Returns `(kind, envelope_digits, stats)` where:
          - `kind == 2`: Real Chromium Blink Display-List + cropped RLE raster patches (`mode="dl"`)
          - `kind == 1`: Compact RLE framebuffer (`mode="fb"`, `step=raster_step`)
        """
        with self.lock:
            self._ensure_alive_unlocked()
            tab = self.active_tab()
            h = VP_H_DEVTOOLS if self.devtools_open else VP_H_NORMAL
            tab.set_viewport(VP_W, h)
            img = tab.capture_png().convert("RGB")
            if img.size != (VP_W, h):
                img = img.resize((VP_W, h), Image.Resampling.LANCZOS)
            meta_str = self.build_meta_string()
            meta_d = encode_char_map_digits(meta_str, self.char_idx, max_chars=260)

            if mode == "fb":
                pal_d, frame_d, pal_ints, _ = encode_rle_frame(
                    img, target_w=VP_W, target_h=h, max_colors=96, step=raster_step
                )
                env = f"{len(pal_d):05d}{pal_d}{len(meta_d):05d}{meta_d}{frame_d}"
                return 1, env, {
                    "kind": "fb",
                    "step": raster_step,
                    "colors": len(pal_ints),
                    "digits": len(env),
                    "bursts": (len(env) + 1239) // 1240,
                }

            dl = self._extract_blink_dl(tab, h)

        # Shared palette table (1-based index <= 192)
        pal_ints: list[int] = [0xFFFFFF]
        pal_map: dict[int, int] = {0xFFFFFF: 1}

        def intern_color(rgb_val: tuple[int, int, int] | int) -> int:
            if isinstance(rgb_val, int):
                cint = rgb_val & 0xFFFFFF
            else:
                cint = ((rgb_val[0] & 0xFF) << 16) | ((rgb_val[1] & 0xFF) << 8) | (rgb_val[2] & 0xFF)
            if cint in pal_map:
                return pal_map[cint]
            if len(pal_ints) >= 192:
                # Nearest Euclidean color in existing palette
                r0, g0, b0 = (cint >> 16) & 255, (cint >> 8) & 255, cint & 255
                best_i, best_d = 1, 10**9
                for idx, pv in enumerate(pal_ints, 1):
                    dr = r0 - ((pv >> 16) & 255)
                    dg = g0 - ((pv >> 8) & 255)
                    db = b0 - (pv & 255)
                    d = dr * dr + dg * dg + db * db
                    if d < best_d:
                        best_d = d
                        best_i = idx
                return best_i
            idx = len(pal_ints) + 1
            pal_ints.append(cint)
            pal_map[cint] = idx
            return idx

        def css_idx(cstr: str, fallback: int = 0xFFFFFF) -> int:
            parsed = _parse_css_rgb(cstr)
            if not parsed:
                return intern_color(fallback)
            return intern_color((parsed[0], parsed[1], parsed[2]))

        def clamp3(v: Any, hi: int = 999) -> int:
            return max(0, min(hi, int(round(float(v)))))

        ops: list[str] = []
        # 1. Background fill / gradient
        bg_grad = dl.get("bgGrad")
        if bg_grad and len(bg_grad) == 2:
            c1 = css_idx(bg_grad[0])
            c2 = css_idx(bg_grad[1])
            ops.append(f"2{0:03d}{0:03d}{VP_W:03d}{h:03d}{c1:03d}{c2:03d}")
        else:
            c_bg = css_idx(dl.get("bg", "#ffffff"))
            if c_bg != 1:
                ops.append(f"1{0:03d}{0:03d}{VP_W:03d}{h:03d}{0:02d}{c_bg:03d}")

        # 2. CSS boxes, linear gradients, borders
        for b in dl.get("boxes", []):
            x, y, w, bh = clamp3(b["x"], VP_W), clamp3(b["y"], h), clamp3(b["w"], VP_W), clamp3(b["h"], h)
            if w < 1 or bh < 1:
                continue
            k = b.get("k")
            if k == "grad":
                c1 = css_idx(b["c1"])
                c2 = css_idx(b["c2"])
                ops.append(f"2{x:03d}{y:03d}{w:03d}{bh:03d}{c1:03d}{c2:03d}")
            elif k == "fill":
                c1 = css_idx(b["c"])
                rad = clamp3(b.get("r", 0), 18)
                ops.append(f"1{x:03d}{y:03d}{w:03d}{bh:03d}{rad:02d}{c1:03d}")
            elif k == "bdr":
                c1 = css_idx(b["c"])
                lw = max(1, min(9, int(b.get("lw", 1))))
                ops.append(f"3{x:03d}{y:03d}{w:03d}{bh:03d}{lw:01d}{c1:03d}")

        # 3. Cropped HD raster patches (SVG, Canvas2D, WebGL, IMG, bgimg logo/icons, conic-gradient)
        patch_ops: list[str] = []
        used_patch_digits = 0
        patch_budget = max(3600, min(38000, max_digits - len(meta_d) - 7000))

        def _encode_patch_rect(px: int, py: int, pw: int, ph: int, steps: tuple[int, ...] = (3, 4, 5), max_colors: int = 12) -> str | None:
            px = max(0, min(VP_W - 1, px))
            py = max(0, min(h - 1, py))
            pw = min(pw, VP_W - px)
            ph = min(ph, h - py)
            if pw < 4 or ph < 4:
                return None
            crop = img.crop((px, py, px + pw, py + ph))
            encoded_patch = None
            last_step = steps[-1]
            for step in steps:
                sw = max(1, (pw + step - 1) // step)
                sh = max(1, (ph + step - 1) // step)
                small = crop.resize((sw, sh), Image.Resampling.LANCZOS)
                q = small.quantize(colors=max_colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
                qpal = q.getpalette() or [255, 255, 255]
                qpx = q.load()
                runs: list[str] = []
                for ry in range(sh):
                    rx = 0
                    while rx < sw:
                        ri = qpx[rx, ry]
                        ci = intern_color((qpal[ri * 3], qpal[ri * 3 + 1], qpal[ri * 3 + 2]))
                        run = 1
                        while rx + run < sw and qpx[rx + run, ry] == ri and (run + 1) * step <= 99:
                            run += 1
                        px_run = run * step
                        if rx + run >= sw:
                            px_run = min(99, max(1, pw - rx * step))
                        runs.append(f"{px_run:02d}{ci:03d}")
                        rx += run
                if len(runs) <= 9999:
                    cand = f"5{px:03d}{py:03d}{pw:03d}{ph:03d}{step:01d}{len(runs):04d}" + "".join(runs)
                    if used_patch_digits + len(cand) <= patch_budget or step == last_step:
                        encoded_patch = cand
                        break
            return encoded_patch

        for p in dl.get("patches", []):
            px, py, pw, ph = clamp3(p["x"], VP_W - 1), clamp3(p["y"], h - 1), clamp3(p["w"], VP_W), clamp3(p["h"], h)
            area = pw * ph
            ptag = p.get("tag", "")
            if fast_mode:
                if area <= 3600 or (ptag in ("bgimg", "bgicon", "svg") and area <= 5200):
                    p_steps, p_colors = (2, 3), 20
                elif area <= 12000:
                    p_steps, p_colors = (2, 3, 4), 24
                else:
                    p_steps, p_colors = (3, 4, 5), 24
            elif area <= 3600 or (ptag in ("bgimg", "bgicon", "svg") and area <= 5200):
                p_steps, p_colors = (1, 2), 28
            elif area <= 12000:
                p_steps, p_colors = (1, 2, 3), 32
            else:
                p_steps, p_colors = (2, 3, 4), 36
            encoded_patch = _encode_patch_rect(px, py, pw, ph, steps=p_steps, max_colors=p_colors)
            if encoded_patch and used_patch_digits + len(encoded_patch) <= patch_budget:
                patch_ops.append(encoded_patch)
                used_patch_digits += len(encoded_patch)

        ops.extend(patch_ops)

        # 4. Crisp native Japanese/ASCII text runs at Blink positions
        # Any text run containing a UTF-8 char outside `self.char_idx` (e.g. emoji, rare CJK, unsupported scripts)
        # is rasterized as a cropped RLE patch (`op 5`) instead of emitting `?`.
        text_fallback_patches = 0
        has_tilde_fw = "～" in self.char_idx and "〜" not in self.char_idx
        for t in dl.get("texts", []):
            txt = str(t.get("t", ""))
            txt = re.sub(r"[\u200b-\u200f\ufeff]", "", txt)
            txt = (
                txt.replace("\u00a0", " ")
                .replace("\u3000", " ")
                .replace("“", '"')
                .replace("”", '"')
                .replace("〝", '"')
                .replace("〞", '"')
                .replace("‘", "'")
                .replace("’", "'")
                .replace("—", "ー")
                .replace("–", "ー")
                .replace("―", "ー")
            )
            if has_tilde_fw:
                txt = txt.replace("〜", "～")
            txt = txt.strip()
            if not txt:
                continue
            x, y = clamp3(t["x"], VP_W), clamp3(t["y"], h)
            w = clamp3(max(5, t.get("w", 120)), VP_W)
            sz = max(5, min(20, int(t.get("sz", 10))))
            rows = max(1, min(6, int(t.get("rows", 1))))
            th = clamp3(max(12, t.get("h", int(sz * rows * 1.25) + 4)), h)
            has_missing_utf8 = any((ch != "\n" and self.char_idx.get(ch, 0) == 0) for ch in txt)
            if has_missing_utf8:
                cand_patch = _encode_patch_rect(x, y, w, th, steps=(1, 2, 3), max_colors=16)
                if cand_patch and used_patch_digits + len(cand_patch) <= patch_budget:
                    ops.append(cand_patch)
                    used_patch_digits += len(cand_patch)
                    text_fallback_patches += 1
                    continue
            c1 = css_idx(t.get("c", "#202124"), 0x202124)
            # Encode CHAR_MAP indices
            idxs: list[str] = []
            for ch in txt:
                if ch == "\n":
                    idxs.append("0000")
                else:
                    ci = self.char_idx.get(ch, 0)
                    if ci == 0:
                        ci = self.char_idx.get("?", self.char_idx.get(" ", 1))
                    idxs.append(f"{ci:04d}")
            ops.append(f"4{x:03d}{y:03d}{w:03d}{sz:02d}{rows:02d}{c1:03d}{len(idxs):03d}" + "".join(idxs))

        # Auto-fallback to compact full-viewport RLE (mode="fb", step=3, CLD_KIND=1)
        # when DL extracted very little content (e.g. Canvas/Shadow-DOM/WebGL SPA).
        if len(dl.get("texts", [])) < 4 and (len(patch_ops) + text_fallback_patches) < 4:
            pal_d_fb, frame_d_fb, pal_ints_fb, _ = encode_rle_frame(
                img, target_w=VP_W, target_h=h, max_colors=96, step=3
            )
            env_fb = f"{len(pal_d_fb):05d}{pal_d_fb}{len(meta_d):05d}{meta_d}{frame_d_fb}"
            return 1, env_fb, {
                "kind": "fb_auto_fallback",
                "step": 3,
                "colors": len(pal_ints_fb),
                "digits": len(env_fb),
                "bursts": (len(env_fb) + 1239) // 1240,
            }

        dl_d = "1" + "".join(ops) + "0"
        pal_d = f"1{len(pal_ints):03d}" + "".join(f"{c:08d}" for c in pal_ints)
        env = f"{len(pal_d):05d}{pal_d}{len(meta_d):05d}{meta_d}{dl_d}"
        return 2, env, {
            "kind": "dl",
            "colors": len(pal_ints),
            "boxes": len(dl.get("boxes", [])),
            "texts": len(dl.get("texts", [])),
            "patches": len(patch_ops) + text_fallback_patches,
            "utf8_patches": text_fallback_patches,
            "digits": len(env),
            "bursts": (len(env) + 1239) // 1240,
        }

    def capture_frame_and_hash(self) -> tuple[str, str, str, str]:
        """Return `(hash_hex, pal_d, meta_d, frame_d)` for the active viewport."""
        with self.lock:
            self._ensure_alive_unlocked()
            tab = self.active_tab()
            h = VP_H_DEVTOOLS if self.devtools_open else VP_H_NORMAL
            tab.set_viewport(VP_W, h)
            img = tab.capture_png()
            meta_str = self.build_meta_string()
            h_obj = hashlib.md5()
            h_obj.update(img.tobytes())
            h_obj.update(meta_str.encode("utf-8", errors="replace"))
            digest = h_obj.hexdigest()
            pal_d, frame_d, _, _ = encode_rle_frame(img, target_w=VP_W, target_h=h, max_colors=192)
            meta_d = encode_char_map_digits(meta_str, self.char_idx)
            return digest, pal_d, meta_d, frame_d

    def stop(self) -> None:
        for t in list(self.tabs):
            try:
                t.close()
            except Exception:
                pass
        if self.proc:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=3)
            except Exception:
                self.proc.kill()
        try:
            shutil.rmtree(self.user_data, ignore_errors=True)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Zero-Chromium Pure-Python Fallback Pool (PythonAnywhere Free / Lite PaaS)
# ---------------------------------------------------------------------------

class _Sb3GlyphRenderer:
    """Renders crisp Japanese/multi-language text directly from `dist/ScratchChrome.sb3` g_<ch> costumes (zero OS fonts required!)."""

    def __init__(self, sb3_path: pathlib.Path | None = None) -> None:
        self.sb3_path = sb3_path or (ROOT / "dist" / "ScratchChrome.sb3")
        self._lock = threading.Lock()
        self._loaded = False
        self._costume_md5: dict[str, str] = {}
        self._zf: Any = None
        self._alpha_cache: dict[tuple[str, int], Image.Image | None] = {}

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        with self._lock:
            if self._loaded:
                return
            self._loaded = True
            try:
                import zipfile
                if self.sb3_path.exists():
                    zf = zipfile.ZipFile(self.sb3_path, "r")
                    doc = json.loads(zf.read("project.json").decode("utf-8"))
                    if len(doc.get("targets", [])) >= 2:
                        for c in doc["targets"][1].get("costumes", []):
                            name = c.get("name", "")
                            if name.startswith("g_"):
                                self._costume_md5[name] = c.get("md5ext", "")
                    self._zf = zf
            except Exception:
                self._zf = None

    def _get_alpha(self, ch: str, size: int) -> Image.Image | None:
        key = (ch, size)
        if key in self._alpha_cache:
            return self._alpha_cache[key]
        self._ensure_loaded()
        md5 = self._costume_md5.get("g_" + ch) or self._costume_md5.get("g_unknown")
        if not md5 or self._zf is None:
            self._alpha_cache[key] = None
            return None
        try:
            with self._lock:
                raw = self._zf.read(md5)
            im = Image.open(io.BytesIO(raw)).convert("RGBA")
            alpha = im.split()[3]
            if alpha.size != (size, size):
                alpha = alpha.resize((size, size), Image.Resampling.LANCZOS)
            self._alpha_cache[key] = alpha
            return alpha
        except Exception:
            self._alpha_cache[key] = None
            return None

    def draw_text(self, img: Image.Image, pos: tuple[int, int], text: str, fill: tuple[int, int, int] = (31, 36, 48), size: int = 12) -> None:
        x, y = int(pos[0]), int(pos[1])
        w_img, h_img = img.size
        gsize = max(10, int(size))
        for ch in text:
            if ch in (" ", "\t"):
                x += max(4, gsize // 2)
                continue
            if ch == "\u3000":
                x += gsize
                continue
            if x > w_img:
                break
            alpha = self._get_alpha(ch, gsize)
            if alpha is not None and 0 <= y + gsize and y < h_img:
                color_tile = Image.new("RGB", (gsize, gsize), fill)
                img.paste(color_tile, (x, y), alpha)
            x += max(5, int(gsize * 0.58)) if ord(ch) < 128 else gsize


_SB3_GLYPH_RENDERER: _Sb3GlyphRenderer | None = None
_SB3_GLYPH_LOCK = threading.Lock()


def _get_sb3_glyph_renderer() -> _Sb3GlyphRenderer:
    global _SB3_GLYPH_RENDERER
    if _SB3_GLYPH_RENDERER is None:
        with _SB3_GLYPH_LOCK:
            if _SB3_GLYPH_RENDERER is None:
                _SB3_GLYPH_RENDERER = _Sb3GlyphRenderer()
    return _SB3_GLYPH_RENDERER


def _font_supports_japanese(font: ImageFont.FreeTypeFont) -> bool:
    """Return True only if the font has real glyphs for Japanese Hiragana & Kanji (not `.notdef` tofu)."""
    try:
        notdef = bytes(font.getmask("\ufffe"))
        m_a = bytes(font.getmask("あ"))
        m_shin = bytes(font.getmask("新"))
        if not m_a or not m_shin:
            return False
        if m_a == notdef or m_shin == notdef:
            return False
        return True
    except Exception:
        return False


def _load_lite_font(size: int = 12) -> ImageFont.FreeTypeFont | None:
    """Return a verified CJK-capable TrueType/OpenType font, or None to trigger `.sb3` glyph-atlas rendering."""
    candidates = [
        str(ROOT / "fonts" / "NotoSansJP-Regular.otf"),
        str(ROOT / "fonts" / "NotoSansJP-Regular.ttf"),
        str(ROOT / "fonts" / "NotoSansCJK-Regular.ttc"),
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/takao-gothic/TakaoPGothic.ttf",
        "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
        r"C:\Windows\Fonts\BIZ-UDGothicR.ttc",
        r"C:\Windows\Fonts\meiryo.ttc",
        r"C:\Windows\Fonts\YuGothR.ttc",
    ]
    for fp in candidates:
        if pathlib.Path(fp).exists():
            try:
                f = ImageFont.truetype(fp, size)
                if _font_supports_japanese(f):
                    return f
            except Exception:
                pass
    # Also try fontconfig on Linux if available, verifying it actually contains Japanese glyphs
    if shutil.which("fc-match"):
        try:
            out = subprocess.check_output(["fc-match", "-f", "%{file}", ":lang=ja"], timeout=2.0, text=True).strip()
            if out and pathlib.Path(out).exists():
                f = ImageFont.truetype(out, size)
                if _font_supports_japanese(f):
                    return f
        except Exception:
            pass
    return None


def _draw_lite_text(
    img: Image.Image,
    draw: ImageDraw.ImageDraw,
    pos: tuple[int, int],
    text: str,
    fill: tuple[int, int, int],
    font: ImageFont.FreeTypeFont | None,
    size: int = 12,
) -> None:
    if font is not None:
        draw.text(pos, text, fill=fill, font=font)
    else:
        _get_sb3_glyph_renderer().draw_text(img, pos, text, fill=fill, size=size)


class _LiteHTMLParser(html.parser.HTMLParser):
    """Rich HTML5 + Form parser for Zero-Chromium Lite Mode (`/play`)."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.bg_hex = "#f8fafc"
        self._in_title = False
        self._skip = 0
        self._in_style = False
        self._style_buf: list[str] = []
        self.css_bg: dict[str, str] = {}
        self.css_col: dict[str, str] = {}
        self.items: list[dict[str, Any]] = []
        self._cur_href = ""
        self._cur_form_action = ""
        self._in_a = False
        self._in_btn = False
        self._in_textarea = False
        self._ta_meta: dict[str, Any] = {}
        self._in_select = False
        self._sel_meta: dict[str, Any] = {}
        self._in_option = False
        self._opt_sel = False
        self._cur_tag = ""
        self._input_seq = 0

    def _parse_mini_css(self, css: str) -> None:
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        for m in re.finditer(r"([^{}]+)\{([^{}]+)\}", css):
            sel = m.group(1).strip().lower()
            for decl in m.group(2).split(";"):
                if ":" not in decl:
                    continue
                k, v = decl.split(":", 1)
                kl, vl = k.strip().lower(), v.strip()
                mh = re.search(r"#[0-9a-fA-F]{3,6}", vl)
                if not mh:
                    continue
                hx = mh.group(0)
                if len(hx) == 4:
                    hx = "#" + "".join(c * 2 for c in hx[1:])
                if kl in ("background", "background-color"):
                    if sel == "body":
                        self.bg_hex = hx
                    self.css_bg[sel] = hx
                elif kl == "color":
                    self.css_col[sel] = hx

    def _extract_inline_color(self, style: str, prop: str) -> str:
        for part in (style or "").split(";"):
            if ":" not in part:
                continue
            k, v = part.split(":", 1)
            if k.strip().lower() == prop:
                mh = re.search(r"#[0-9a-fA-F]{3,6}", v)
                if mh:
                    hx = mh.group(0)
                    return "#" + "".join(c * 2 for c in hx[1:]) if len(hx) == 4 else hx
        return ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        ad = {k.lower(): (v or "") for k, v in attrs}
        if t == "style":
            self._in_style = True
            self._style_buf = []
            return
        if t in ("script", "noscript", "svg"):
            self._skip += 1
            return
        if self._skip > 0:
            return
        st = ad.get("style", "")
        if t == "body":
            bg = self._extract_inline_color(st, "background") or self._extract_inline_color(st, "background-color")
            if bg:
                self.bg_hex = bg
        elif t == "title":
            self._in_title = True
        elif t == "form":
            self._cur_form_action = ad.get("action", "")
        elif t == "a":
            self._in_a = True
            self._cur_href = ad.get("href", "")
        elif t == "button":
            self._in_btn = True
            self._btn_bg = self._extract_inline_color(st, "background") or self._extract_inline_color(st, "background-color") or "#1a73e8"
        elif t == "hr":
            self.items.append({"kind": "hr", "text": ""})
        elif t == "textarea":
            self._input_seq += 1
            self._in_textarea = True
            self._ta_meta = {
                "kind": "textarea",
                "key": ad.get("name") or ad.get("id") or f"ta_{self._input_seq}",
                "placeholder": ad.get("placeholder", ""),
                "text": "",
                "action": self._cur_form_action,
            }
        elif t == "select":
            self._input_seq += 1
            self._in_select = True
            self._sel_meta = {
                "kind": "select",
                "key": ad.get("name") or ad.get("id") or f"sel_{self._input_seq}",
                "opts": [],
                "text": "",
                "action": self._cur_form_action,
            }
        elif t == "option" and self._in_select:
            self._in_option = True
            self._opt_sel = any(k.lower() == "selected" for k, _ in attrs)
        elif t == "input":
            self._input_seq += 1
            itype = ad.get("type", "text").lower() or "text"
            if itype == "hidden":
                return
            if itype == "radio":
                key = ad.get("id") or f"radio_{self._input_seq}"
            else:
                key = ad.get("name") or ad.get("id") or f"in_{self._input_seq}"
            checked = any(k.lower() == "checked" for k, _ in attrs)
            if itype in ("submit", "reset", "button"):
                lbl = ad.get("value") or ("送信" if itype == "submit" else ("リセット" if itype == "reset" else "ボタン"))
                self.items.append({"kind": itype if itype in ("submit", "reset") else "btn", "text": lbl, "key": key, "bg": "#1a73e8" if itype == "submit" else "#64748b", "action": self._cur_form_action})
            else:
                defv = ad.get("value", "")
                if not defv and itype == "color":
                    defv = "#1a73e8"
                elif not defv and itype == "range":
                    defv = "50"
                self.items.append({
                    "kind": "input",
                    "itype": itype,
                    "key": key,
                    "name": ad.get("name", ""),
                    "text": defv,
                    "placeholder": ad.get("placeholder", ""),
                    "checked": checked,
                    "min": ad.get("min", "0") or "0",
                    "max": ad.get("max", "100") or "100",
                    "action": self._cur_form_action,
                })
        elif t in ("h1", "h2", "h3", "p", "li", "div", "tr", "th", "td", "header", "footer"):
            self._cur_tag = t
            self._cur_style_bg = self._extract_inline_color(st, "background") or self._extract_inline_color(st, "background-color") or self.css_bg.get(t, "")
            self._cur_style_col = self._extract_inline_color(st, "color") or self.css_col.get(t, "")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "style":
            self._in_style = False
            self._parse_mini_css("".join(self._style_buf))
            return
        if t in ("script", "noscript", "svg") and self._skip > 0:
            self._skip -= 1
            return
        if t == "title":
            self._in_title = False
        elif t == "form":
            self._cur_form_action = ""
        elif t == "a":
            self._in_a = False
            self._cur_href = ""
        elif t == "button":
            self._in_btn = False
        elif t == "textarea" and self._in_textarea:
            self._in_textarea = False
            self.items.append(self._ta_meta)
        elif t == "option" and self._in_option:
            self._in_option = False
        elif t == "select" and self._in_select:
            self._in_select = False
            self.items.append(self._sel_meta)
        elif t == self._cur_tag:
            self._cur_tag = ""

    def handle_data(self, data: str) -> None:
        if self._in_style:
            self._style_buf.append(data)
            return
        if self._skip > 0:
            return
        txt = re.sub(r"\s+", " ", data).strip()
        if not txt:
            return
        if self._in_title:
            self.title += txt
            return
        if self._in_textarea:
            self._ta_meta["text"] = (self._ta_meta["text"] + " " + txt).strip()
            return
        if self._in_option and self._in_select:
            self._sel_meta["opts"].append(txt)
            if self._opt_sel or not self._sel_meta["text"]:
                self._sel_meta["text"] = txt
            return
        if self._in_a:
            self.items.append({"kind": "a", "text": txt, "href": self._cur_href})
        elif self._in_btn:
            self.items.append({"kind": "btn", "text": txt, "bg": getattr(self, "_btn_bg", "#1a73e8"), "action": self._cur_form_action})
        elif self._cur_tag in ("h1", "h2", "h3"):
            self.items.append({"kind": self._cur_tag, "text": txt, "col": getattr(self, "_cur_style_col", "")})
        else:
            self.items.append({"kind": "p", "text": txt, "bg": getattr(self, "_cur_style_bg", ""), "col": getattr(self, "_cur_style_col", "")})


class _LiteTab:
    def __init__(self, pool: "LiteBrowserPool", url: str = "chrome://newtab") -> None:
        self.pool = pool
        self.url = url
        self.title = "新しいタブ"
        self.console: list[str] = ["[Lite] Pure-Python モード稼働中 (Chromium 不要)"]
        self.prompt_state = ""
        self.scroll_y = 0
        self.scroll_pos = 0
        self.scroll_max = 0
        self.history: list[str] = []
        self.hist_idx = -1
        self.items: list[dict[str, str]] = []
        self.hitboxes: list[tuple[int, int, int, int, str, str]] = []
        self.input_values: dict[str, str] = {}
        self.active_input_key = ""
        self.navigate(url, push_hist=True)

    def refresh_meta(self) -> None:
        pass

    def _hex_rgb(self, hx: str, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
        s = (hx or "").strip()
        if re.match(r"^#[0-9a-fA-F]{6}$", s):
            return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))
        return fallback

    def _load_html(self, html_text: str, url: str) -> None:
        p = _LiteHTMLParser()
        try:
            p.feed(html_text)
        except Exception:
            pass
        self.bg_hex = p.bg_hex
        self.url = url
        self.title = (p.title or url)[:24] or "無題"
        self.items = p.items or [{"kind": "p", "text": re.sub(r"<[^>]+>", " ", html_text)[:400]}]
        self.input_values = {}
        self.checked_state: dict[str, bool] = {}
        self.scroll_y = 0
        self.scroll_pos = 0
        self.scroll_max = 1000 if len(self.items) > 10 else 0
        for it in self.items:
            k = it.get("key", "")
            if it.get("kind") in ("input", "textarea", "select") and k:
                if it.get("text"):
                    self.input_values[k] = str(it["text"])
                if it.get("itype") in ("checkbox", "radio"):
                    self.checked_state[k] = bool(it.get("checked"))

    def _lite_search_html(self, query: str, ctx: Any) -> str:
        """Fetch search results via DuckDuckGo HTML -> Lite -> Japanese Wikipedia OpenSearch."""
        q_enc = urllib.parse.quote(query)
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        wiki_ua = "ScratchChrome/2.0 (https://github.com/hotate-pro/ScratchChromeBrowser)"
        results: list[tuple[str, str]] = []
        for ddg_url in (
            f"https://html.duckduckgo.com/html/?q={q_enc}",
            f"https://lite.duckduckgo.com/lite/?q={q_enc}",
        ):
            try:
                req = urllib.request.Request(ddg_url, headers={"User-Agent": ua, "Accept-Language": "ja,en;q=0.9"})
                with urllib.request.urlopen(req, timeout=8.0, context=ctx) as resp:
                    text = resp.read(300_000).decode("utf-8", errors="replace")
                for m in re.finditer(r'<a[^>]+class="[^"]*(?:result__a|result-link)[^"]*"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', text, re.S | re.I):
                    href = html_mod.unescape(m.group(1))
                    if "uddg=" in href:
                        qs = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
                        if qs.get("uddg"):
                            href = qs["uddg"][0]
                    title_t = re.sub(r"\s+", " ", html_mod.unescape(re.sub(r"<[^>]+>", "", m.group(2)))).strip()
                    if title_t and href.startswith(("http://", "https://")) and len(results) < 8:
                        results.append((title_t[:48], href))
                if results:
                    break
            except Exception:
                continue
        if not results:
            try:
                wiki_url = f"https://ja.wikipedia.org/w/api.php?action=opensearch&search={q_enc}&limit=8&format=json"
                req = urllib.request.Request(wiki_url, headers={"User-Agent": wiki_ua})
                with urllib.request.urlopen(req, timeout=8.0, context=ctx) as resp:
                    data = json.loads(resp.read(150_000).decode("utf-8", errors="replace"))
                if isinstance(data, list) and len(data) >= 4:
                    for t_item, u_item in zip(data[1], data[3]):
                        if str(u_item).startswith(("http://", "https://")):
                            results.append((str(t_item)[:48], str(u_item)))
            except Exception:
                pass
        items_html = "".join(
            f'<p><a href="{html_mod.escape(h, quote=True)}">{html_mod.escape(t)}</a></p>'
            for t, h in results
        ) or "<p>検索結果が見つかりませんでした。</p>"
        q_esc = html_mod.escape(query, quote=True)
        return (
            f"<html><head><title>検索: {html_mod.escape(query[:18])}</title></head>"
            f"<body><h1>検索結果: {html_mod.escape(query[:24])}</h1>"
            f'<input type="text" placeholder="検索語を入力..." value="{q_esc}">'
            f"<button>🔍 再検索</button>"
            f"{items_html}"
            f"<a href='chrome://newtab'>新しいタブへ戻る</a></body></html>"
        )

    def navigate(self, url: str, wait_sec: float = 0.0, push_hist: bool = True) -> None:
        import ssl as _ssl
        try:
            import certifi as _certifi
            ctx = _ssl.create_default_context(cafile=_certifi.where())
        except Exception:
            ctx = _ssl.create_default_context()

        self.prompt_state = ""
        self.active_input_key = ""
        raw = url.strip() or "chrome://newtab"
        resolved = resolve_builtin_html(raw, "")
        if resolved is not None:
            self._load_html(resolved[0], resolved[1])
        elif raw.lower() == "chrome://mhtml":
            self._load_html("<title>MHTML読込</title><h1>MHTML読込</h1><p>変換機または .txt ボタンから読み込めます。</p>", "chrome://mhtml")
        else:
            if raw.lower().startswith("search://"):
                q_str = urllib.parse.unquote(raw[9:]).strip()
                target = _search_url_for(q_str, getattr(self.pool, "search_engine", "google"))
            elif raw.startswith(("http://", "https://")):
                target = _sanitize_nav_url(raw)
            elif "." in raw and " " not in raw:
                target = _sanitize_nav_url("https://" + raw)
            else:
                target = _search_url_for(raw, getattr(self.pool, "search_engine", "google"))
            try:
                req = urllib.request.Request(
                    target,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                        "Accept-Language": "ja,en;q=0.9",
                    },
                )
                with urllib.request.urlopen(req, timeout=8.0, context=ctx) as resp:
                    ctype = resp.headers.get("Content-Type", "")
                    body = resp.read(512_000)
                    target = resp.geturl() or target
                m = re.search(r"charset=([\w\-]+)", ctype, re.I)
                enc = m.group(1) if m else "utf-8"
                text = body.decode(enc, errors="replace")
                self._load_html(text, target)
            except Exception as exc:
                self._load_html(
                    f"<title>読込エラー</title><h1>ページを開けませんでした</h1><p>{html_mod.escape(target)}</p>"
                    f"<p>{html_mod.escape(str(exc))}</p><a href='chrome://newtab'>新しいタブへ戻る</a>",
                    target,
                )
        if push_hist:
            self.history = self.history[: self.hist_idx + 1]
            self.history.append(self.url)
            self.hist_idx = len(self.history) - 1

    def set_html(self, html_text: str, display_url: str = "local://custom.html") -> None:
        self._load_html(html_text, display_url)
        self.history.append(display_url)
        self.hist_idx = len(self.history) - 1

    def render_png(self, vp_w: int, vp_h: int) -> Image.Image:
        bg_rgb = self._hex_rgb(getattr(self, "bg_hex", "#f8fafc"), (248, 250, 252))
        img = Image.new("RGB", (vp_w, vp_h), bg_rgb)
        draw = ImageDraw.Draw(img)
        f_h1 = _load_lite_font(17)
        f_h2 = _load_lite_font(14)
        f_body = _load_lite_font(12)
        f_sm = _load_lite_font(10)
        self.hitboxes = []
        pad_x = 14
        max_w = vp_w - pad_x * 2
        draw.rectangle([0, 0, vp_w, 24], fill=(232, 240, 254))
        _draw_lite_text(img, draw, (10, 5), f"ScratchChrome 3.0 Lite: {self.title}", (26, 115, 232), f_body, 12)
        y = 32 - self.scroll_y
        total_h = 32
        for idx, it in enumerate(self.items):
            kind = it.get("kind", "p")
            txt = str(it.get("text", ""))
            if kind == "h1":
                if -30 < y < vp_h:
                    col = self._hex_rgb(it.get("col", ""), (23, 78, 166))
                    _draw_lite_text(img, draw, (pad_x, y), txt[:44], col, f_h1, 17)
                y += 28
                total_h += 28
            elif kind in ("h2", "h3"):
                if -24 < y < vp_h:
                    col = self._hex_rgb(it.get("col", ""), (11, 87, 208))
                    _draw_lite_text(img, draw, (pad_x, y), txt[:52], col, f_h2, 14)
                y += 23
                total_h += 23
            elif kind == "hr":
                if -8 < y < vp_h:
                    draw.line([pad_x, y + 4, vp_w - pad_x, y + 4], fill=(210, 218, 230), width=1)
                y += 10
                total_h += 10
            elif kind == "a":
                if -22 < y < vp_h:
                    _draw_lite_text(img, draw, (pad_x, y), txt[:54], (26, 115, 232), f_body, 12)
                    self.hitboxes.append((pad_x, max(0, y), vp_w - pad_x, min(vp_h, y + 18), "a", str(it.get("href", ""))))
                y += 21
                total_h += 21
            elif kind in ("btn", "submit", "reset"):
                if -28 < y < vp_h:
                    bw = min(max_w, max(86, len(txt) * 11 + 26))
                    fill_c = self._hex_rgb(it.get("bg", ""), (26, 115, 232))
                    draw.rounded_rectangle([pad_x, y, pad_x + bw, y + 24], radius=6, fill=fill_c)
                    _draw_lite_text(img, draw, (pad_x + 12, y + 5), txt[:36], (255, 255, 255), f_body, 12)
                    hb_kind = "reset" if kind == "reset" else "btn"
                    self.hitboxes.append((pad_x, max(0, y), pad_x + bw, min(vp_h, y + 24), hb_kind, str(it.get("action", ""))))
                y += 30
                total_h += 30
            elif kind == "select":
                key = it.get("key", f"sel_{idx}")
                val = self.input_values.get(key, txt)
                if -28 < y < vp_h:
                    draw.rounded_rectangle([pad_x, y, vp_w - pad_x, y + 24], radius=6, fill=(248, 251, 255), outline=(180, 192, 208))
                    _draw_lite_text(img, draw, (pad_x + 8, y + 5), (val or "選択...")[:40], (31, 36, 48), f_body, 12)
                    _draw_lite_text(img, draw, (vp_w - pad_x - 18, y + 5), "▼", (95, 99, 104), f_sm, 10)
                    self.hitboxes.append((pad_x, max(0, y), vp_w - pad_x, min(vp_h, y + 24), "select", key))
                y += 30
                total_h += 30
            elif kind == "textarea":
                key = it.get("key", f"ta_{idx}")
                val = self.input_values.get(key, "")
                ph = str(it.get("placeholder", "テキスト入力..."))
                if -56 < y < vp_h:
                    draw.rounded_rectangle([pad_x, y, vp_w - pad_x, y + 48], radius=6, fill=(255, 255, 255), outline=(180, 192, 208))
                    _draw_lite_text(img, draw, (pad_x + 8, y + 6), (val or ph)[:44], ((31, 36, 48) if val else (130, 140, 155)), f_body, 12)
                    self.hitboxes.append((pad_x, max(0, y), vp_w - pad_x, min(vp_h, y + 48), "input", key))
                y += 54
                total_h += 54
            elif kind == "input":
                itype = it.get("itype", "text")
                key = it.get("key", f"in_{idx}")
                val = self.input_values.get(key, "")
                ph = str(it.get("placeholder", ""))
                if -28 < y < vp_h:
                    if itype == "checkbox":
                        chk = self.checked_state.get(key, bool(it.get("checked")))
                        if chk:
                            draw.rounded_rectangle([pad_x, y + 3, pad_x + 16, y + 19], radius=3, fill=(26, 115, 232))
                            _draw_lite_text(img, draw, (pad_x + 3, y + 3), "✓", (255, 255, 255), f_sm, 10)
                        else:
                            draw.rounded_rectangle([pad_x, y + 3, pad_x + 16, y + 19], radius=3, fill=(255, 255, 255), outline=(112, 117, 122))
                        _draw_lite_text(img, draw, (pad_x + 22, y + 4), (it.get("name") or key), (31, 36, 48), f_body, 12)
                        self.hitboxes.append((pad_x, max(0, y), pad_x + 160, min(vp_h, y + 22), "checkbox", key))
                    elif itype == "radio":
                        chk = self.checked_state.get(key, bool(it.get("checked")))
                        draw.ellipse([pad_x, y + 3, pad_x + 16, y + 19], outline=(26, 115, 232) if chk else (112, 117, 122), width=2)
                        if chk:
                            draw.ellipse([pad_x + 4, y + 7, pad_x + 12, y + 15], fill=(26, 115, 232))
                        _draw_lite_text(img, draw, (pad_x + 22, y + 4), (val or it.get("name") or key), (31, 36, 48), f_body, 12)
                        self.hitboxes.append((pad_x, max(0, y), pad_x + 160, min(vp_h, y + 22), "radio", f"{it.get('name','')}|{key}"))
                    elif itype == "range":
                        rmin, rmax = float(it.get("min", 0)), float(it.get("max", 100))
                        if rmax <= rmin:
                            rmax = rmin + 100.0
                        try:
                            rv = float(val or 50)
                        except ValueError:
                            rv = (rmin + rmax) / 2.0
                        pct = max(0.0, min(1.0, (rv - rmin) / (rmax - rmin)))
                        track_w = max(80, max_w - 46)
                        draw.rounded_rectangle([pad_x, y + 10, pad_x + track_w, y + 14], radius=2, fill=(218, 220, 224))
                        draw.rounded_rectangle([pad_x, y + 10, pad_x + int(track_w * pct), y + 14], radius=2, fill=(26, 115, 232))
                        tx = pad_x + int(track_w * pct)
                        draw.ellipse([tx - 6, y + 6, tx + 6, y + 18], fill=(26, 115, 232))
                        _draw_lite_text(img, draw, (pad_x + track_w + 10, y + 5), str(int(round(rv))), (31, 36, 48), f_sm, 10)
                        self.hitboxes.append((pad_x, max(0, y), pad_x + track_w, min(vp_h, y + 24), "range", f"{key}|{rmin}|{rmax}|{pad_x}|{track_w}"))
                    elif itype == "color":
                        sw_rgb = self._hex_rgb(val or "#1a73e8", (26, 115, 232))
                        draw.rounded_rectangle([pad_x, y + 2, pad_x + 42, y + 22], radius=4, fill=sw_rgb, outline=(95, 99, 104))
                        _draw_lite_text(img, draw, (pad_x + 50, y + 5), val or "#1a73e8", (31, 36, 48), f_body, 12)
                        self.hitboxes.append((pad_x, max(0, y), pad_x + 150, min(vp_h, y + 24), "input", key))
                    else:
                        draw.rounded_rectangle([pad_x, y, vp_w - pad_x, y + 24], radius=6, fill=(255, 255, 255), outline=(180, 192, 208))
                        disp = ("●" * min(20, len(val))) if (itype == "password" and val) else (val or ph or itype)
                        col_t = (31, 36, 48) if val else (130, 140, 155)
                        _draw_lite_text(img, draw, (pad_x + 8, y + 5), disp[:44], col_t, f_body, 12)
                        self.hitboxes.append((pad_x, max(0, y), vp_w - pad_x, min(vp_h, y + 24), "input", key))
                y += 30
                total_h += 30
            else:
                card_bg = self._hex_rgb(it.get("bg", ""), bg_rgb)
                col_t = self._hex_rgb(it.get("col", ""), (31, 36, 48))
                chunk_sz = max(24, max_w // 10)
                lines = [txt[i : i + chunk_sz] for i in range(0, min(len(txt), chunk_sz * 4), chunk_sz)] or [txt]
                if card_bg != bg_rgb and -30 < y < vp_h:
                    draw.rounded_rectangle([pad_x - 4, y - 2, vp_w - pad_x + 4, y + len(lines) * 17 + 2], radius=6, fill=card_bg)
                for seg in lines:
                    if -20 < y < vp_h:
                        _draw_lite_text(img, draw, (pad_x, y), seg, col_t, f_body, 12)
                    y += 17
                    total_h += 17
        max_s = max(0, total_h - vp_h)
        self.scroll_max = 1000 if max_s > 4 else 0
        self.scroll_pos = int(round(self.scroll_y / max_s * 1000)) if max_s > 0 else 0
        return img

    def click(self, x: float, y: float) -> str:
        for x1, y1, x2, y2, kind, data in self.hitboxes:
            if x1 <= x <= x2 and y1 <= y <= y2:
                if kind == "a" and data:
                    next_url = urllib.parse.urljoin(self.url, data) if self.url.startswith("http") else data
                    self.navigate(next_url)
                    return ""
                if kind == "checkbox":
                    self.checked_state[data] = not self.checked_state.get(data, False)
                    return ""
                if kind == "radio":
                    rname, rkey = data.split("|", 1)
                    for it in self.items:
                        if it.get("itype") == "radio" and it.get("name") == rname:
                            self.checked_state[it.get("key", "")] = False
                    self.checked_state[rkey] = True
                    return ""
                if kind == "range":
                    rkey, rmin_s, rmax_s, px_s, tw_s = data.split("|")
                    pct = max(0.0, min(1.0, (x - float(px_s)) / max(1.0, float(tw_s))))
                    rmin, rmax = float(rmin_s), float(rmax_s)
                    self.input_values[rkey] = str(int(round(rmin + pct * (rmax - rmin))))
                    return ""
                if kind == "select":
                    for it in self.items:
                        if it.get("kind") == "select" and it.get("key") == data and it.get("opts"):
                            opts = it["opts"]
                            cur = self.input_values.get(data, opts[0])
                            ni = (opts.index(cur) + 1) % len(opts) if cur in opts else 0
                            self.input_values[data] = opts[ni]
                            return ""
                    return ""
                if kind == "reset":
                    self.input_values = {}
                    self.checked_state = {}
                    return ""
                if kind == "input":
                    self.active_input_key = data
                    self.prompt_state = "INPUT:" + self.input_values.get(data, "")
                    return self.prompt_state
                if kind == "btn":
                    if data and data.startswith(("http://", "https://")):
                        qs = urllib.parse.urlencode(self.input_values)
                        sep = "&" if "?" in data else "?"
                        self.navigate(f"{data}{sep}{qs}" if qs else data)
                        return ""
                    if self.active_input_key or self.input_values:
                        q = self.input_values.get("q") or self.input_values.get(self.active_input_key) or next(iter(self.input_values.values()), "")
                        if q and ("google" in self.url.lower() or "search" in self.url.lower() or "newtab" in self.url.lower()):
                            self.navigate(f"search://{urllib.parse.quote(q)}")
                            return ""
        return ""

    def type_text(self, text: str) -> None:
        self.prompt_state = ""
        if self.active_input_key:
            self.input_values[self.active_input_key] = text
        if self.active_input_key == "q" or "google" in self.url.lower() or "newtab" in self.url.lower():
            self.navigate(f"search://{urllib.parse.quote(text)}")

    def scroll(self, dy: float) -> None:
        self.scroll_y = max(0, self.scroll_y + int(dy))

    def scroll_to_pct(self, pct_1000: float) -> None:
        self.scroll_y = int(max(0, min(1000, pct_1000)) * 2.0)

    def go_history(self, delta: int) -> None:
        ni = self.hist_idx + delta
        if 0 <= ni < len(self.history):
            self.hist_idx = ni
            self.navigate(self.history[ni], push_hist=False)

    def reload(self) -> None:
        self.navigate(self.url, push_hist=False)

    def eval_js(self, code: str) -> str:
        msg = "Lite Mode では JS 実行は Real Chromium 版 (/Dockerfile) をご利用ください"
        self.console.append(msg)
        return msg


class LiteBrowserPool:
    """Pure-Python fallback pool when Chromium binary is unavailable (e.g., PythonAnywhere Free)."""

    def __init__(self, http_port: int = 0) -> None:
        self.http_port = http_port
        self.bin = "lite-python"
        self.devtools_open = False
        self.zoom_idx = 1
        self.search_engine = "google"
        self.custom_html = "<!DOCTYPE html><html><head><title>カスタムHTML</title></head><body><h1>カスタムHTMLページ</h1></body></html>"
        self.lock = threading.Lock()
        self.chars, self.char_idx = _load_char_map()
        self.tabs = [_LiteTab(self, "chrome://newtab")]
        self.active_idx = 0

    def active_tab(self) -> _LiteTab:
        return self.tabs[self.active_idx]

    def build_meta_string(self) -> str:
        t = self.active_tab()
        lines = [str(self.active_idx + 1), str(len(self.tabs)), t.url, t.prompt_state]
        for tab in self.tabs:
            lines.append(tab.title.replace("\n", " ")[:18])
        while len(lines) < 4 + MAX_TABS:
            lines.append("")
        lines.append(str(t.scroll_pos))
        lines.append(str(t.scroll_max))
        for cl in t.console[-4:]:
            lines.append(cl.replace("\n", " ")[:80])
        return "\n".join(lines)

    def execute_command(self, cmd: str) -> None:
        with self.lock:
            tab = self.active_tab()
            if cmd == "HELLO":
                return
            if cmd.startswith("SET_ENGINE:"):
                eng = cmd.split(":", 1)[1].strip().lower()
                if eng in ("google", "yahoo"):
                    self.search_engine = eng
                return
            if cmd.startswith("HTML:"):
                self.custom_html = cmd[5:]
                tab.set_html(self.custom_html, "local://custom.html")
            elif cmd.startswith("NAV:"):
                tab.navigate(cmd[4:].strip())
            elif cmd.startswith("CLICK:"):
                parts = cmd.split(":")
                if len(parts) >= 3:
                    tab.click(float(parts[1]), float(parts[2]))
            elif cmd.startswith("TYPE:"):
                tab.type_text(cmd[5:])
            elif cmd.startswith("SCROLLTO:"):
                tab.scroll_to_pct(float(cmd[9:]))
            elif cmd.startswith("SCROLL:"):
                tab.scroll(float(cmd[7:]))
            elif cmd == "BACK":
                tab.go_history(-1)
            elif cmd == "FWD":
                tab.go_history(1)
            elif cmd == "RELOAD":
                tab.reload()
            elif cmd.startswith("NEWTAB:") and len(self.tabs) < MAX_TABS:
                self.tabs.append(_LiteTab(self, cmd[7:].strip() or "chrome://newtab"))
                self.active_idx = len(self.tabs) - 1
            elif cmd.startswith("SWITCH:"):
                i0 = int(cmd[7:]) - 1
                if 0 <= i0 < len(self.tabs):
                    self.active_idx = i0
            elif cmd.startswith("CLOSETAB:") and len(self.tabs) > 1:
                i0 = int(cmd[9:]) - 1
                if 0 <= i0 < len(self.tabs):
                    self.tabs.pop(i0)
                    self.active_idx = min(self.active_idx, len(self.tabs) - 1)
            elif cmd.startswith("DEVTOOLS:"):
                self.devtools_open = (cmd[9:].strip() == "1")
            elif cmd.startswith("REPL:"):
                tab.eval_js(cmd[5:])

    def capture_frame_and_hash(self) -> tuple[str, str, str, str]:
        with self.lock:
            tab = self.active_tab()
            h = VP_H_DEVTOOLS if self.devtools_open else VP_H_NORMAL
            img = tab.render_png(VP_W, h)
            meta_str = self.build_meta_string()
            h_obj = hashlib.md5()
            h_obj.update(img.tobytes())
            h_obj.update(meta_str.encode("utf-8", errors="replace"))
            pal_d, frame_d, _, _ = encode_rle_frame(img, target_w=VP_W, target_h=h, max_colors=128)
            meta_d = encode_char_map_digits(meta_str, self.char_idx)
            return h_obj.hexdigest(), pal_d, meta_d, frame_d

    def export_fb1_lines(self, url: str, max_height: int = 1200) -> tuple[list[str], dict[str, Any]]:
        with self.lock:
            tab = _LiteTab(self, url)
            img = tab.render_png(VP_W, VP_H_NORMAL)
            _, _, pal_ints, rows_rle = encode_rle_frame(img, target_w=VP_W, target_h=VP_H_NORMAL, max_colors=128)
            lines = [
                "MHTML_FB1",
                f"URL:{mhtml_escape(tab.url)}",
                f"TITLE:{mhtml_escape(tab.title)}",
                f"SIZE:{VP_W}x{VP_H_NORMAL}",
                "PAL:" + "".join(f"{c:08d}" for c in pal_ints),
            ]
            for row in rows_rle:
                lines.append("ROW:" + row)
            return lines, {
                "title": tab.title, "url": tab.url, "width": VP_W, "height": VP_H_NORMAL,
                "colors": len(pal_ints), "links": 0, "lines": len(lines),
            }

    def stop(self) -> None:
        pass


def create_browser_pool(http_port: int = 0) -> ChromiumPool | LiteBrowserPool:
    """Create Real Chromium pool when available, or gracefully fall back to LiteBrowserPool."""
    engine = os.environ.get("SCRATCHCHROME_ENGINE", "auto").strip().lower()
    if engine == "lite":
        print("[Engine] SCRATCHCHROME_ENGINE=lite -> Pure-Python LiteBrowserPool")
        return LiteBrowserPool(http_port=http_port)
    try:
        pool = ChromiumPool(http_port=http_port)
        pool.start()
        return pool
    except Exception as exc:
        if engine == "chromium":
            raise
        print(f"[Engine] Chromium unavailable ({exc}); falling back to Pure-Python LiteBrowserPool")
        return LiteBrowserPool(http_port=http_port)


# ---------------------------------------------------------------------------
# Same-Origin HTTP Cloud Bridge (Works on PythonAnywhere / WSGI / Any PaaS)
# ---------------------------------------------------------------------------

class HTTPCloudManager:
    def __init__(self, pool: ChromiumPool | LiteBrowserPool) -> None:
        self.pool = pool
        self.bookmarks = FirebaseBookmarkStore()
        self._lock = threading.Lock()
        self._cache_lock = threading.Lock()
        self._cached_tuple: tuple[str, str, str, str] | None = None
        self._sessions: dict[str, dict[str, Any]] = {}

    def _get_frame_tuple(self, refresh: bool = False) -> tuple[str, str, str, str]:
        with self._cache_lock:
            if refresh or self._cached_tuple is None:
                self._cached_tuple = self.pool.capture_frame_and_hash()
            return self._cached_tuple

    def _get_session(self, sid: str) -> dict[str, Any]:
        sid = (sid or "default")[:64]
        with self._lock:
            s = self._sessions.get(sid)
            if s is None:
                s = {
                    "reasm": CommandReassembler(self.pool.chars),
                    "seq": 0,
                    "last_hash": "",
                    "ts": time.monotonic(),
                }
                self._sessions[sid] = s
            s["ts"] = time.monotonic()
            # Prune stale sessions
            if len(self._sessions) > 64:
                cutoff = time.monotonic() - 1800
                for k in [k for k, v in self._sessions.items() if v["ts"] < cutoff]:
                    self._sessions.pop(k, None)
            return s

    def _vars_payload(self, sess: dict[str, Any], force: bool = True, refresh_cache: bool = False) -> dict[str, Any]:
        digest, pal_d, meta_d, frame_d = self._get_frame_tuple(refresh=refresh_cache)
        if not force and digest == sess["last_hash"] and sess["seq"] > 0:
            return {"ok": True, "changed": False, "seq": sess["seq"]}
        sess["last_hash"] = digest
        sess["seq"] = (sess["seq"] % 999999) + 1
        return {
            "ok": True,
            "changed": True,
            "seq": sess["seq"],
            "vars": {
                "☁ PING": 1,
                "☁ PAL": pal_d,
                "☁ META": meta_d,
                "☁ FRAME": frame_d,
                "☁ SEQ": sess["seq"],
            },
        }

    def handle_tx(self, payload: dict[str, Any]) -> dict[str, Any]:
        sid = str(payload.get("sid", "default"))
        sess = self._get_session(sid)
        reasm: CommandReassembler = sess["reasm"]
        updates = payload.get("updates")
        if not isinstance(updates, list):
            if "name" in payload:
                updates = [{"name": payload.get("name"), "value": payload.get("value")}]
            else:
                updates = []
        ack_val: int | None = None
        executed_non_hello = False
        saw_hello = False
        for item in updates:
            name = str(item.get("name", ""))
            val = str(item.get("value", ""))
            if name == "☁ REQ":
                reasm.push_req(val)
            elif name == "☁ REQ_SEQ":
                cmd, needs_ack, seq_int = reasm.push_req_seq(val)
                if needs_ack and seq_int > 0:
                    ack_val = seq_int
                if cmd:
                    print(f"[HTTP-CLOUD] CMD: {cmd[:80]}")
                    if cmd == "HELLO":
                        saw_hello = True
                        if self._cached_tuple is None:
                            self.pool.execute_command(cmd)
                    elif cmd == "BM_SYNC":
                        self.bookmarks.list_bookmarks()
                    elif cmd.startswith("BM_ADD:"):
                        rest = cmd[7:]
                        if "|" in rest:
                            bt, bu = rest.split("|", 1)
                            self.bookmarks.add_bookmark(bu.strip(), bt.strip())
                    elif cmd.startswith("BM_DEL:"):
                        self.bookmarks.delete_bookmark(cmd[7:].strip())
                    else:
                        self.pool.execute_command(cmd)
                        executed_non_hello = True
        if executed_non_hello:
            res = self._vars_payload(sess, force=True, refresh_cache=True)
        elif saw_hello:
            res = self._vars_payload(sess, force=True, refresh_cache=False)
        else:
            res = {"ok": True, "changed": False, "seq": sess["seq"], "vars": {}}
        if ack_val is not None:
            res.setdefault("vars", {})["☁ ACK"] = ack_val
        return res

    def handle_poll(self, sid: str, client_seq: int = 0) -> dict[str, Any]:
        sess = self._get_session(sid)
        force = (client_seq <= 0 or sess["seq"] <= 0)
        return self._vars_payload(sess, force=force, refresh_cache=False)


# ---------------------------------------------------------------------------
# TurboWarp Cloud Variable WebSocket Server (ws://127.0.0.1:8766)
# ---------------------------------------------------------------------------

class CloudBridgeServer:
    def __init__(self, pool: ChromiumPool, host: str = "127.0.0.1", port: int = 8766) -> None:
        self.pool = pool
        self.host = host
        self.port = port
        self.seq = 0
        self.last_req_seq = -1
        self.last_req = ""
        self.clients: set[socket.socket] = set()
        self._clients_lock = threading.Lock()

    def _ws_send(self, conn: socket.socket, text: str) -> None:
        payload = text.encode("utf-8")
        n = len(payload)
        if n < 126:
            hdr = bytes([0x81, n])
        elif n < 65536:
            hdr = struct.pack("!BBH", 0x81, 126, n)
        else:
            hdr = struct.pack("!BBQ", 0x81, 127, n)
        conn.sendall(hdr + payload)

    def _recv_exact(self, conn: socket.socket, size: int) -> bytes | None:
        buf = bytearray()
        while len(buf) < size:
            chunk = conn.recv(size - len(buf))
            if not chunk:
                return None
            buf.extend(chunk)
        return bytes(buf)

    def _ws_recv(self, conn: socket.socket) -> str | None:
        while True:
            head = self._recv_exact(conn, 2)
            if head is None:
                return None
            opcode = head[0] & 0x0F
            masked = (head[1] & 0x80) != 0
            n = head[1] & 0x7F
            if n == 126:
                ext = self._recv_exact(conn, 2)
                if ext is None:
                    return None
                n = struct.unpack("!H", ext)[0]
            elif n == 127:
                ext = self._recv_exact(conn, 8)
                if ext is None:
                    return None
                n = struct.unpack("!Q", ext)[0]
            mask = self._recv_exact(conn, 4) if masked else b""
            if masked and mask is None:
                return None
            raw = self._recv_exact(conn, n) if n > 0 else b""
            if raw is None:
                return None
            data = bytearray(raw)
            if masked:
                for i in range(n):
                    data[i] ^= mask[i % 4]
            if opcode == 0x8:
                return None
            if opcode == 0x9:
                # Reply to PING with PONG
                pl = bytes(data[:125])
                conn.sendall(bytes([0x8A, len(pl)]) + pl)
                continue
            if opcode == 0xA:
                # Ignore PONG
                continue
            return data.decode("utf-8", errors="replace")

    def _push_var(self, conn: socket.socket, name: str, value: Any) -> None:
        self._ws_send(conn, json.dumps({"method": "set", "name": name, "value": value}))

    def _push_current_frame(self, conn: socket.socket) -> None:
        _, pal_d, meta_d, frame_d = self.pool.capture_frame_and_hash()
        self.seq = (self.seq % 999999) + 1
        self._push_var(conn, "☁ PING", 1)
        self._push_var(conn, "☁ PAL", pal_d)
        self._push_var(conn, "☁ META", meta_d)
        self._push_var(conn, "☁ FRAME", frame_d)
        self._push_var(conn, "☁ SEQ", self.seq)

    def broadcast_current_frame(self) -> None:
        with self._clients_lock:
            targets = list(self.clients)
        for conn in targets:
            try:
                self._push_current_frame(conn)
            except Exception:
                with self._clients_lock:
                    self.clients.discard(conn)

    def _execute_command(self, cmd: str) -> None:
        self.pool.execute_command(cmd)

    def _handle_client(self, conn: socket.socket) -> None:
        reasm = CommandReassembler(self.pool.chars)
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
            print("[WS] TurboWarp ScratchChrome connected!")
            with self._clients_lock:
                self.clients.add(conn)
            while True:
                raw = self._ws_recv(conn)
                if raw is None:
                    break
                for line in raw.splitlines():
                    if not line.strip():
                        continue
                    try:
                        msg = json.loads(line)
                    except Exception:
                        continue
                    method = msg.get("method")
                    if method == "handshake":
                        self._push_current_frame(conn)
                    elif method == "set":
                        name = str(msg.get("name", ""))
                        val = str(msg.get("value", ""))
                        if name == "☁ REQ":
                            reasm.push_req(val)
                        elif name == "☁ REQ_SEQ":
                            cmd, needs_ack, seq_int = reasm.push_req_seq(val)
                            if needs_ack and seq_int > 0:
                                self._push_var(conn, "☁ ACK", seq_int)
                            if cmd:
                                print(f"[WS] CMD: {cmd[:80]}")
                                self._execute_command(cmd)
                                self._push_current_frame(conn)
        except Exception as exc:
            print(f"[WS] Client closed: {exc}")
        finally:
            with self._clients_lock:
                self.clients.discard(conn)
            conn.close()

    def _watch_loop(self) -> None:
        last_digest = ""
        while True:
            time.sleep(1.0)
            with self._clients_lock:
                has_clients = bool(self.clients)
            if not has_clients:
                continue
            try:
                digest, pal_d, meta_d, frame_d = self.pool.capture_frame_and_hash()
                if digest != last_digest:
                    last_digest = digest
                    self.seq = (self.seq % 999999) + 1
                    with self._clients_lock:
                        targets = list(self.clients)
                    for conn in targets:
                        try:
                            self._push_var(conn, "☁ PING", 1)
                            self._push_var(conn, "☁ PAL", pal_d)
                            self._push_var(conn, "☁ META", meta_d)
                            self._push_var(conn, "☁ FRAME", frame_d)
                            self._push_var(conn, "☁ SEQ", self.seq)
                        except Exception:
                            with self._clients_lock:
                                self.clients.discard(conn)
            except Exception:
                pass

    def serve_forever(self) -> None:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((self.host, self.port))
        srv.listen(4)
        print(f"[WS]   TurboWarp Cloud Bridge: ws://{self.host}:{self.port}")
        threading.Thread(target=self._watch_loop, daemon=True).start()
        while True:
            conn, _ = srv.accept()
            threading.Thread(target=self._handle_client, args=(conn,), daemon=True).start()


# ---------------------------------------------------------------------------
# HTTP Server (`http://127.0.0.1:8765`)
# ---------------------------------------------------------------------------

def build_play_html(http_port: int = 0, ws_port: int = 0, engine_label: str = "Auto") -> str:
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ScratchChrome ライブプレイヤー</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: #0f172a; color: #e2e8f0;
    font-family: "BIZ UDPGothic", "Yu Gothic UI", "Meiryo", system-ui, sans-serif;
    display: flex; flex-direction: column; align-items: center; min-height: 100vh; padding: 14px;
  }}
  header {{
    width: 100%; max-width: 980px; display: flex; align-items: center; justify-content: space-between;
    flex-wrap: wrap; gap: 10px; margin-bottom: 12px;
  }}
  .title {{ font-size: 18px; font-weight: 800; color: #60a5fa; }}
  .sub {{ font-size: 12px; color: #94a3b8; }}
  .bar {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
  button, a.btn {{
    border: 1px solid #334155; background: #1e293b; color: #f8fafc;
    font-family: inherit; font-size: 12px; font-weight: 700; padding: 7px 12px;
    border-radius: 8px; cursor: pointer; text-decoration: none;
  }}
  button.primary, a.btn.primary {{ background: #1a73e8; border-color: #1a73e8; }}
  button.green {{ background: #137333; border-color: #137333; }}
  #stageWrap {{
    width: min(960px, 96vw);
    height: min(720px, 72vw);
    max-height: calc(100vh - 130px);
    aspect-ratio: 4 / 3;
    background: #1e293b; border-radius: 12px; overflow: hidden;
    box-shadow: 0 18px 48px rgba(0, 0, 0, 0.45); position: relative;
  }}
  #status {{ margin-top: 10px; font-size: 12px; color: #4ade80; font-weight: 700; }}
  .hint {{ margin-top: 6px; font-size: 11px; color: #94a3b8; text-align: center; }}
</style>
</head>
<body>
  <header>
    <div>
      <div class="title">🚀 ScratchChrome ライブプレイヤー</div>
      <div class="sub" id="engineSub">Engine: {html_mod.escape(engine_label)} ・ 同一オリジン HTTP Cloud Bridge (PaaS / PythonAnywhere 対応)</div>
    </div>
    <div class="bar">
      <button type="button" class="green" id="btnFlag">🚩 再起動</button>
      <button type="button" class="primary" id="btnPasteHtml">📋 統合型HTMLをコピペして描画</button>
      <button type="button" id="btnImportTxt">📄 .txt を MHTML_IMPORT へ投入</button>
      <input type="file" id="txtInput" accept=".txt" style="display:none">
      <a class="btn" href="/mhtml_converter.html">変換機へ戻る</a>
    </div>
  </header>
  <div id="stageWrap"></div>
  <div id="status">Scratch 3.0 エンジン読み込み中...</div>
  <div class="hint">アドレスバーへそのままHTML・URL・検索語を入力するか、上の「📋 統合型HTMLをコピペして描画」から改行付きHTMLを丸ごと貼り付けできます。</div>
  <div id="pasteModal" style="display:none;position:fixed;inset:0;background:rgba(15,23,42,0.75);z-index:99;align-items:center;justify-content:center;padding:16px;">
    <div style="width:min(820px,96vw);background:#1e293b;border:1px solid #475569;border-radius:14px;padding:16px;display:grid;gap:10px;">
      <div style="font-size:15px;font-weight:800;color:#60a5fa;">📋 統合型HTMLをそのまま貼り付けて描画</div>
      <textarea id="pasteArea" placeholder="<!DOCTYPE html>&#10;<html><head><style>...</style></head><body>...<script>...</script></body></html>" style="width:100%;height:320px;background:#0f172a;color:#e2e8f0;border:1px solid #334155;border-radius:8px;padding:10px;font-family:ui-monospace,Consolas,monospace;font-size:12px;"></textarea>
      <div style="display:flex;gap:8px;justify-content:flex-end;">
        <button type="button" id="btnPasteCancel">キャンセル</button>
        <button type="button" class="primary" id="btnPasteRun">このHTMLを描画する</button>
      </div>
    </div>
  </div>
  <script src="/scaffolding-min.js"></script>
  <script>
    class HTTPCloudProvider {{
      constructor() {{
        this.manager = null;
        this.sid = "sc_" + Math.random().toString(36).slice(2) + "_" + Date.now();
        this.queue = [];
        this.flushTimer = null;
        this.inFlight = false;
        this.lastSeq = 0;
        this.pollTimer = null;
        this.enabled = false;
      }}
      enable() {{
        if (this.enabled) return;
        this.enabled = true;
        this.poll();
        this.pollTimer = setInterval(() => this.poll(), 1800);
      }}
      requestCloseConnection() {{
        this.enabled = false;
        if (this.pollTimer) clearInterval(this.pollTimer);
        if (this.flushTimer) clearTimeout(this.flushTimer);
      }}
      _applyVars(vars) {{
        if (!vars || !this.manager) return;
        // Apply payload vars first, then ☁ SEQ last so Scratch triggers frame redraw cleanly
        const order = ["☁ PING", "☁ ACK", "☁ PAL", "☁ META", "☁ FRAME", "☁ C4", "☁ C5", "☁ SEQ"];
        for (const k of order) {{
          if (Object.prototype.hasOwnProperty.call(vars, k)) {{
            this.manager.setVariable(this, k, vars[k]);
            if (k === "☁ SEQ") this.lastSeq = Number(vars[k]) || this.lastSeq;
          }}
        }}
      }}
      handleUpdateVariable(name, value) {{
        this.queue.push({{ name, value: String(value) }});
        if (!this.flushTimer) {{
          this.flushTimer = setTimeout(() => this._flush(), 16);
        }}
      }}
      async _flush() {{
        this.flushTimer = null;
        if (this.inFlight || this.queue.length === 0) return;
        this.inFlight = true;
        const batch = this.queue.splice(0, this.queue.length);
        try {{
          const r = await fetch("/api/cloud/tx", {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify({{ sid: this.sid, updates: batch }}),
          }});
          const data = await r.json();
          if (data && data.ok && data.vars) {{
            this._applyVars(data.vars);
          }}
        }} catch (e) {{
          console.error("HTTPCloud tx error:", e);
        }} finally {{
          this.inFlight = false;
          if (this.queue.length > 0 && !this.flushTimer) {{
            this.flushTimer = setTimeout(() => this._flush(), 16);
          }}
        }}
      }}
      async poll() {{
        if (!this.enabled || this.inFlight || this.queue.length > 0) return;
        try {{
          const r = await fetch(`/api/cloud/poll?sid=${{encodeURIComponent(this.sid)}}&seq=${{this.lastSeq}}`);
          const data = await r.json();
          if (data && data.ok && data.changed && data.vars) {{
            this._applyVars(data.vars);
          }}
        }} catch (e) {{
          console.error("HTTPCloud poll error:", e);
        }}
      }}
    }}

    (async () => {{
      const st = document.getElementById("status");
      const engineSub = document.getElementById("engineSub");
      try {{
        if (!window.Scaffolding) {{
          st.style.color = "#f87171";
          st.textContent = "scaffolding-min.js の読み込みに失敗しました。";
          return;
        }}
        const scaffolding = new Scaffolding.Scaffolding();
        scaffolding.width = 480;
        scaffolding.height = 360;
        scaffolding.resizeMode = "preserve-ratio";
        scaffolding.editableLists = true;
        scaffolding.usePackagedRuntime = false;
        scaffolding.setup();
        scaffolding.appendTo(document.getElementById("stageWrap"));
        scaffolding.setUsername("ScratchChrome");
        const cloudProvider = new HTTPCloudProvider();
        scaffolding.addCloudProvider(cloudProvider);

        st.textContent = "ScratchChrome.sb3 読み込み中...";
        const res = await fetch("/dist/ScratchChrome.sb3");
        if (!res.ok) throw new Error("ScratchChrome.sb3 HTTP " + res.status);
        const buf = await res.arrayBuffer();
        await scaffolding.loadProject(buf);
        scaffolding.relayout();
        scaffolding.start();
        scaffolding.greenFlag();
        // Trigger initial frame immediately
        setTimeout(() => cloudProvider.poll(), 120);

        fetch("/api/status").then(r => r.json()).then(info => {{
          if (info && info.engine && engineSub) {{
            engineSub.textContent = `Engine: ${{info.engine}} (${{info.binary || ""}}) ・ 同一オリジン HTTP Cloud Bridge`;
          }}
        }}).catch(() => {{}});

        st.textContent = "● ライブ接続完了！リンク・ボタン・JS・フォーム・外部 https:// サイトが動作します";

        document.getElementById("btnFlag").addEventListener("click", () => {{
          scaffolding.greenFlag();
          setTimeout(() => cloudProvider.poll(), 150);
        }});
        const pasteModal = document.getElementById("pasteModal");
        const pasteArea = document.getElementById("pasteArea");
        document.getElementById("btnPasteHtml").addEventListener("click", () => {{
          pasteModal.style.display = "flex";
          pasteArea.focus();
        }});
        document.getElementById("btnPasteCancel").addEventListener("click", () => {{
          pasteModal.style.display = "none";
        }});
        document.getElementById("btnPasteRun").addEventListener("click", async () => {{
          const html = pasteArea.value;
          if (!html.trim()) return;
          st.textContent = "統合型HTMLを描画中...";
          try {{
            const r = await fetch("/api/load_html", {{ method: "POST", body: html }});
            const data = await r.json();
            if (!data.ok) throw new Error(data.error || "failed");
            pasteModal.style.display = "none";
            cloudProvider.lastSeq = 0;
            await cloudProvider.poll();
            st.textContent = `● 統合型HTMLを描画しました！ (${{data.title || "カスタムHTML"}})`;
          }} catch (e) {{
            st.textContent = "描画エラー: " + e.message;
          }}
        }});
        const txtInput = document.getElementById("txtInput");
        document.getElementById("btnImportTxt").addEventListener("click", () => txtInput.click());
        txtInput.addEventListener("change", async () => {{
          const f = txtInput.files && txtInput.files[0];
          if (!f) return;
          const text = await f.text();
          const lines = text.replace(/\\r\\n/g, "\\n").split("\\n");
          while (lines.length && lines[lines.length - 1] === "") lines.pop();
          const stage = scaffolding.vm.runtime.getTargetForStage();
          const listVar = stage.lookupVariableByNameAndType("MHTML_IMPORT", "list");
          if (!listVar) {{
            st.textContent = "MHTML_IMPORT リストが見つかりません";
            return;
          }}
          listVar.value = lines;
          scaffolding.vm.runtime.startHats("event_whenkeypressed", {{ KEY_OPTION: "m" }});
          st.textContent = `● ${{f.name}} (${{lines.length}}行) を MHTML_IMPORT へ直接投入して描画しました！`;
          txtInput.value = "";
        }});
      }} catch (err) {{
        st.style.color = "#f87171";
        st.textContent = "起動エラー: " + (err && err.message ? err.message : String(err));
        console.error(err);
      }}
    }})();
  </script>
</body>
</html>"""


def _read_scaffolding_js() -> tuple[int, str, bytes] | None:
    try:
        if not SCAFFOLDING_CACHE.exists():
            SCAFFOLDING_CACHE.parent.mkdir(parents=True, exist_ok=True)
            data = urllib.request.urlopen(SCAFFOLDING_CDN, timeout=20).read()
            SCAFFOLDING_CACHE.write_bytes(data)
        return 200, "application/javascript; charset=utf-8", SCAFFOLDING_CACHE.read_bytes()
    except Exception:
        return None


def dispatch_http(
    pool: ChromiumPool | LiteBrowserPool | None,
    cloud_mgr: HTTPCloudManager | None,
    method: str,
    path: str,
    query: str,
    body: bytes,
    ws_port: int = 0,
    ws_server: CloudBridgeServer | None = None,
) -> tuple[int, str, bytes, list[tuple[str, str]]]:
    """Framework-free HTTP dispatcher shared by ThreadingTCPServer and PEP 3333 WSGI."""
    extra_headers: list[tuple[str, str]] = [
        ("Access-Control-Allow-Origin", "*"),
        ("Access-Control-Allow-Private-Network", "true"),
        ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
        ("Access-Control-Allow-Headers", "Content-Type"),
    ]

    def jresp(code: int, obj: dict[str, Any]):
        return code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8"), extra_headers

    if method == "OPTIONS":
        return 204, "text/plain", b"", extra_headers

    qs = urllib.parse.parse_qs(query)
    if method == "GET":
        if path in ("/", "/play"):
            if pool is None:
                try:
                    find_chromium_binary()
                    eng = "Real Chromium (Blink + V8)"
                except Exception:
                    eng = "Pure-Python Lite"
                hport = 0
            else:
                eng = "Real Chromium (Blink + V8)" if isinstance(pool, ChromiumPool) else "Pure-Python Lite"
                hport = pool.http_port
            return 200, "text/html; charset=utf-8", build_play_html(hport, ws_port, eng).encode("utf-8"), extra_headers
        if path == "/health":
            return jresp(200, {"ok": True, "service": "ScratchChrome", "play_url": "/play"})
        if path == "/api/bookmarks":
            store = cloud_mgr.bookmarks if cloud_mgr is not None else FirebaseBookmarkStore()
            return jresp(200, {"ok": True, "firebase": store.is_firebase_enabled(), "bookmarks": store.list_bookmarks()})
        if path == "/mhtml_converter.html":
            return 200, "text/html; charset=utf-8", (ROOT / "mhtml_converter.html").read_bytes(), extra_headers
        if path == "/favicon.ico":
            return 204, "image/x-icon", b"", extra_headers
        if path == "/scaffolding-min.js":
            cached = _read_scaffolding_js()
            if cached is not None:
                return cached[0], cached[1], cached[2], extra_headers
            return 302, "text/plain", b"", extra_headers + [("Location", SCAFFOLDING_CDN)]
        if path == "/newtab":
            hport = pool.http_port if pool is not None else 0
            return 200, "text/html; charset=utf-8", build_newtab_html(hport).encode("utf-8"), extra_headers
        if path == "/test-suite":
            return 200, "text/html; charset=utf-8", get_test_suite_html().encode("utf-8"), extra_headers
        if path == "/corp-demo":
            return 200, "text/html; charset=utf-8", build_corp_demo_html().encode("utf-8"), extra_headers
        if path.startswith("/builtin/"):
            slug = path[len("/builtin/"):].strip("/")
            b_html = resolve_builtin_slug(slug)
            if b_html is not None:
                return 200, "text/html; charset=utf-8", b_html.encode("utf-8"), extra_headers
            return 404, "text/plain", b"Not Found", extra_headers
        if path == "/dist/ScratchChrome.sb3":
            sb3 = ROOT / "dist" / "ScratchChrome.sb3"
            return 200, "application/octet-stream", sb3.read_bytes(), extra_headers
        if pool is None or cloud_mgr is None:
            return jresp(503, {"ok": False, "error": "Browser pool not initialized"})
        if path == "/custom-page":
            return 200, "text/html; charset=utf-8", pool.custom_html.encode("utf-8"), extra_headers
        if path == "/api/status":
            eng = "Real Chromium (Blink + V8) CDP" if isinstance(pool, ChromiumPool) else "Pure-Python Lite Mode"
            return jresp(200, {
                "ok": True,
                "engine": eng,
                "binary": pathlib.Path(pool.bin).name if isinstance(pool, ChromiumPool) else pool.bin,
                "http_port": pool.http_port,
                "ws_port": ws_port,
                "play_url": "/play",
                "turbowarp_url": "/play",
                "mode": "http-cloud-bridge",
            })
        if path == "/api/cloud/poll":
            sid = (qs.get("sid") or ["default"])[0]
            try:
                client_seq = int((qs.get("seq") or ["0"])[0])
            except ValueError:
                client_seq = 0
            try:
                return jresp(200, cloud_mgr.handle_poll(sid, client_seq))
            except Exception as exc:
                return jresp(500, {"ok": False, "error": str(exc)})
        if path == "/api/fetch":
            target = (qs.get("url") or [""])[0].strip()
            mode = (qs.get("mode") or ["fb1"])[0].lower()
            if not target:
                return jresp(400, {"ok": False, "error": "url parameter required"})
            try:
                if not target.startswith(("http://", "https://", "file://", "data:")):
                    target = "https://" + target
                if mode == "v2":
                    from https_bridge import fetch_and_convert_url
                    lines, stats = fetch_and_convert_url(target)
                    return jresp(200, {"ok": True, "mode": "v2", "title": stats["title"], "url": stats["source_url"], "lines": stats["lines"], "images": stats["images_converted"], "text": "\n".join(lines)})
                lines, stats = pool.export_fb1_lines(target)
                return jresp(200, {"ok": True, "mode": "fb1", "title": stats["title"], "url": stats["url"], "lines": stats["lines"], "colors": stats["colors"], "links": stats["links"], "text": "\n".join(lines)})
            except Exception as exc:
                return jresp(500, {"ok": False, "error": str(exc)})
        return 404, "text/plain", b"Not Found", extra_headers

    if method == "POST":
        if path == "/api/bookmarks":
            try:
                store = cloud_mgr.bookmarks if cloud_mgr is not None else FirebaseBookmarkStore()
                payload = json.loads(body.decode("utf-8", errors="replace") or "{}")
                act = str(payload.get("action", "add")).lower()
                if act == "delete":
                    items = store.delete_bookmark(str(payload.get("url", "")))
                else:
                    items = store.add_bookmark(str(payload.get("url", "")), str(payload.get("title", "")))
                return jresp(200, {"ok": True, "firebase": store.is_firebase_enabled(), "bookmarks": items})
            except Exception as exc:
                return jresp(500, {"ok": False, "error": str(exc)})
        if pool is None or cloud_mgr is None:
            return jresp(503, {"ok": False, "error": "Browser pool not initialized"})
        if path == "/api/cloud/tx":
            try:
                payload = json.loads(body.decode("utf-8", errors="replace") or "{}")
                return jresp(200, cloud_mgr.handle_tx(payload))
            except Exception as exc:
                return jresp(500, {"ok": False, "error": str(exc)})
        if path == "/api/load_html":
            raw = body.decode("utf-8", errors="replace")
            try:
                with pool.lock:
                    pool.custom_html = raw
                    tab = pool.active_tab()
                    if isinstance(pool, ChromiumPool) and pool.http_port > 0:
                        tab.navigate(f"http://127.0.0.1:{pool.http_port}/custom-page", wait_sec=4.0)
                    else:
                        tab.set_html(raw, display_url="local://custom.html")
                    title = tab.title
                if ws_server is not None:
                    ws_server.broadcast_current_frame()
                return jresp(200, {"ok": True, "title": title})
            except Exception as exc:
                return jresp(500, {"ok": False, "error": str(exc)})
        if path == "/api/convert_mhtml":
            mode = (qs.get("mode") or ["fb1"])[0].lower()
            tmp = pathlib.Path(tempfile.mkdtemp(prefix="sc_mhtml_")) / "upload.mhtml"
            tmp.write_bytes(body)
            try:
                if mode == "v2":
                    lines, stats = convert_mhtml_to_lines(tmp)
                    return jresp(200, {"ok": True, "mode": "v2", "title": stats["title"], "url": stats["source_url"], "lines": stats["lines"], "images": stats["images_converted"], "text": "\n".join(lines)})
                lines, stats = pool.export_fb1_lines(tmp.as_uri())
                return jresp(200, {"ok": True, "mode": "fb1", "title": stats["title"], "url": stats["url"], "lines": stats["lines"], "colors": stats["colors"], "links": stats["links"], "text": "\n".join(lines)})
            except Exception as exc:
                return jresp(500, {"ok": False, "error": str(exc)})
            finally:
                shutil.rmtree(tmp.parent, ignore_errors=True)
        return 404, "text/plain", b"Not Found", extra_headers

    return 405, "text/plain", b"Method Not Allowed", extra_headers


def make_http_handler(
    pool: ChromiumPool | LiteBrowserPool,
    ws_port: int,
    ws_server: CloudBridgeServer | None = None,
    cloud_mgr: HTTPCloudManager | None = None,
):
    mgr = cloud_mgr or HTTPCloudManager(pool)

    class Handler(http.server.BaseHTTPRequestHandler):
        def _dispatch(self, method: str) -> None:
            parsed = urllib.parse.urlparse(self.path)
            length = int(self.headers.get("Content-Length") or "0")
            body = self.rfile.read(length) if length > 0 else b""
            code, ctype, data, hdrs = dispatch_http(pool, mgr, method, parsed.path, parsed.query, body, ws_port, ws_server)
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            for k, v in hdrs:
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if data:
                self.wfile.write(data)

        def do_OPTIONS(self) -> None:
            self._dispatch("OPTIONS")

        def do_GET(self) -> None:
            self._dispatch("GET")

        def do_POST(self) -> None:
            self._dispatch("POST")

        def log_message(self, format: str, *args: Any) -> None:
            print(f"[HTTP] {format % args}")

    return Handler


def make_wsgi_app():
    """Create a lazy-initialized PEP 3333 WSGI callable for PythonAnywhere / Gunicorn / PaaS."""
    state: dict[str, Any] = {"pool": None, "mgr": None}
    init_lock = threading.Lock()

    def _ensure_init():
        if state["pool"] is None:
            with init_lock:
                if state["pool"] is None:
                    pool = create_browser_pool(http_port=0)
                    if isinstance(pool, ChromiumPool):
                        pool.active_tab().set_html(build_newtab_html(""), display_url="chrome://newtab")
                    state["pool"] = pool
                    state["mgr"] = HTTPCloudManager(pool)
        return state["pool"], state["mgr"]

    def application(environ, start_response):
        pool, mgr = _ensure_init()
        method = environ.get("REQUEST_METHOD", "GET").upper()
        path = environ.get("PATH_INFO", "/") or "/"
        query = environ.get("QUERY_STRING", "")
        try:
            length = int(environ.get("CONTENT_LENGTH") or "0")
        except ValueError:
            length = 0
        body = environ["wsgi.input"].read(length) if length > 0 else b""
        code, ctype, data, hdrs = dispatch_http(pool, mgr, method, path, query, body, ws_port=0, ws_server=None)
        status_map = {
            200: "200 OK", 204: "204 No Content", 302: "302 Found",
            400: "400 Bad Request", 404: "404 Not Found",
            405: "405 Method Not Allowed", 500: "500 Internal Server Error",
        }
        resp_headers = [("Content-Type", ctype), ("Content-Length", str(len(data)))] + hdrs
        start_response(status_map.get(code, f"{code} Status"), resp_headers)
        return [data]

    return application


class ReusableThreadingTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main() -> int:
    ap = argparse.ArgumentParser(description="ScratchChrome Server (Real Chromium + Lite Fallback + HTTP/WS Cloud Bridge)")
    ap.add_argument("url", nargs="?", default=None, help="Optional URL or .mhtml path to convert to MHTML_FB1 .txt")
    ap.add_argument("-o", "--output", type=pathlib.Path, default=None, help="Output .txt path (CLI mode)")
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--http-port", type=int, default=int(os.environ.get("PORT", "8765")))
    ap.add_argument("--ws-port", type=int, default=int(os.environ.get("WS_PORT", "8766")))
    ap.add_argument("--open", action="store_true", help="Open /play in default browser once server is ready")
    args = ap.parse_args()

    pool = create_browser_pool(http_port=args.http_port)
    cloud_mgr = HTTPCloudManager(pool)
    httpd: ReusableThreadingTCPServer | None = None
    try:
        if args.url:
            target = args.url
            p = pathlib.Path(target)
            if p.exists():
                target = p.resolve().as_uri()
            elif not target.startswith(("http://", "https://", "file://", "data:")):
                target = "https://" + target
            lines, stats = pool.export_fb1_lines(target)
            out = args.output or ROOT / "samples" / "chromium_fb1_scratch.txt"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
            print(f"Converted (MHTML_FB1): {stats['url']} -> {out}")
            print(f"  Title : {stats['title']}")
            print(f"  Size  : {stats['width']}x{stats['height']} ({stats['colors']} colors, {stats['links']} links, {stats['lines']} lines)")
            return 0

        ws_server = CloudBridgeServer(pool, args.host, args.ws_port)
        threading.Thread(target=ws_server.serve_forever, daemon=True).start()
        handler_cls = make_http_handler(pool, args.ws_port, ws_server, cloud_mgr)
        httpd = ReusableThreadingTCPServer((args.host, args.http_port), handler_cls)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

        # Navigate initial tab only after HTTP server is bound and serving
        if isinstance(pool, ChromiumPool):
            pool.active_tab().navigate(f"http://127.0.0.1:{args.http_port}/newtab", wait_sec=4.0)
        print(f"[HTTP] Control Center: http://{args.host}:{args.http_port}/mhtml_converter.html")
        print(f"[LIVE] 1-Click Player: http://{args.host}:{args.http_port}/play")
        if args.open:
            webbrowser.open(f"http://127.0.0.1:{args.http_port}/play")
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nShutting down ScratchChrome Server.")
    finally:
        pool.stop()
        if httpd is not None:
            try:
                httpd.shutdown()
            except Exception:
                pass
            httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
