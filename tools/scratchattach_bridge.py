#!/usr/bin/env python3
"""
ScratchChrome `scratchattach` Live Bridge — Official Scratch (scratch.mit.edu) & TurboWarp Cloud!

Connects Real Headless Chromium (Blink + V8 + WebGL) to `dist/ScratchChrome.sb3`
through `scratchattach`, strictly honoring Official Scratch cloud constraints:
  - Max 10 cloud variables (`PING`, `REQ`, `REQ_SEQ`, `ACK`, `SEQ`, `PAL`, `META`, `FRAME`, `C4`, `C5`)
  - Max 256 digits (0-9 only) per cloud variable update
  - Safe pacing for `scratch.mit.edu` rate limits (~10 updates/sec)

Supported Backends:
  1. Official Scratch (`scratch.mit.edu`):
       py tools/scratchattach_bridge.py --platform scratch --project-id <ID>
     Reads credentials from environment variables (`SCRATCH_SESSION_ID` + `SCRATCH_USERNAME`,
     or `SCRATCH_USERNAME` + `SCRATCH_PASSWORD`), optional local `.env` (gitignored),
     or interactive terminal `getpass.getpass()`. Never logs or stores secrets in chat.
  2. TurboWarp Public Cloud (no Scratch login required!):
       py tools/scratchattach_bridge.py --platform turbowarp --project-id <ID>

Render Modes (`--render-mode`):
  - `dl` (default): Real Chromium Blink Display-List + cropped RLE patches (`<img>`/`<svg>`/`<canvas>`/`WebGL`).
    Loads a full styled page in ~3-6 bursts (~2-4s on scratch.mit.edu, ~0.2s on TurboWarp).
  - `fb`: Compact full-viewport RLE bitmap (`--raster-step 2..4`).
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import getpass
import html as html_mod
import html.parser
import http.server
import inspect
import json
import os
import pathlib
import re
import socketserver
import ssl
import sys
import threading
import time
import urllib.parse
import urllib.request
from typing import Any, Callable

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))

from chromium_server import (
    ChromiumPool,
    CommandReassembler,
    HTTPCloudManager,
    LiteBrowserPool,
    _load_char_map,
    dispatch_http,
    encode_char_map_digits,
    make_http_handler,
)
from mhtml_to_scratch import _image_bytes_to_data_px, _image_bytes_to_data_rle
from firebase_bookmarks import FirebaseBookmarkStore

# Exact 5 burst data channel variable names (without "☁ " prefix for scratchattach)
DATA_CHANNELS = ("PAL", "META", "FRAME", "C4", "C5")
CHUNK_PAYLOAD_DIGITS = 255  # '1' guard + 255 payload = 256 digits (100% of Scratch cap!)
BURST_PAYLOAD_DIGITS = CHUNK_PAYLOAD_DIGITS * len(DATA_CHANNELS)  # 1,275 digits/burst
PING_REANNOUNCE_INTERVAL = float(os.environ.get("PING_REANNOUNCE_INTERVAL", "180"))
PING_TOGGLE_DELAY = 0.15
STARTUP_CATCHUP_MAX_AGE_MS = 30_000
STARTUP_CATCHUP_FUTURE_SKEW_MS = 5_000


def validate_cloud_value(name: str, value: Any) -> str:
    s = str(value)
    if not s or len(s) > 256 or not s.isdigit():
        raise ValueError(
            f"Official Scratch cloud constraint violated on '{name}': len={len(s)}, isdigit={s.isdigit()}"
        )
    return s


def normalize_var_name(name: str) -> str:
    return str(name).removeprefix("☁ ").strip()


def find_pending_startup_request(
    entries: list[dict[str, Any]],
    now_ms: int,
    max_age_ms: int = STARTUP_CATCHUP_MAX_AGE_MS,
) -> tuple[tuple[int, str], tuple[int, str]] | None:
    """Return a pending REQ/REQ_SEQ pair only when both events are recent in wall-clock time."""
    latest_reply_ts = max(
        (
            int(entry.get("timestamp", 0) or 0)
            for entry in entries
            if normalize_var_name(entry.get("name", "")) in ("SEQ", "ACK")
        ),
        default=0,
    )
    latest_req_seq: tuple[int, str] | None = None
    latest_req: tuple[int, str] | None = None
    for entry in sorted(entries, key=lambda item: int(item.get("timestamp", 0) or 0), reverse=True):
        event_ts = int(entry.get("timestamp", 0) or 0)
        age_ms = now_ms - event_ts
        if age_ms < -STARTUP_CATCHUP_FUTURE_SKEW_MS or age_ms > max_age_ms:
            continue
        if event_ts <= latest_reply_ts:
            continue
        event_name = normalize_var_name(entry.get("name", ""))
        if event_name == "REQ_SEQ" and latest_req_seq is None:
            latest_req_seq = (event_ts, str(entry.get("value", "")))
        elif event_name == "REQ" and latest_req is None and latest_req_seq is not None and event_ts <= latest_req_seq[0]:
            latest_req = (event_ts, str(entry.get("value", "")))
        if latest_req is not None and latest_req_seq is not None:
            break
    if latest_req is None or latest_req_seq is None:
        return None
    return latest_req, latest_req_seq


def load_dotenv(path: pathlib.Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


class ScratchAttachCloudAdapter:
    """
    Wraps a real `scratchattach` cloud connection (`TwCloud` or `ScratchCloud`)
    and enforces strict 256-digit pure-numeric validation on every `set_var`.
    """

    def __init__(
        self,
        cloud: Any,
        var_delay: float = 0.0,
        project_id: str = "",
        is_official_scratch: bool = False,
        write_verified: bool = True,
    ) -> None:
        self.cloud = cloud
        self.var_delay = var_delay
        self.project_id = str(project_id).strip()
        self.is_official_scratch = is_official_scratch
        self.write_verified = write_verified
        self._callback: Callable[..., None] | None = None
        self._callback_accepts_user = False
        self._events = None
        self._lock = threading.Lock()
        self._last_sent: dict[str, str] = {}
        self._stop_logs = threading.Event()
        self._logs_thread: threading.Thread | None = None

    def set_var(self, name: str, value: Any) -> None:
        clean = normalize_var_name(name)
        sval = validate_cloud_value(clean, value)
        with self._lock:
            if clean not in ("SEQ", "ACK", "PING") and self._last_sent.get(clean) == sval:
                return
            try:
                self.cloud.set_var(clean, sval)
            except Exception as exc:
                print(f"[scratchattach] Write WS error on {clean} ({exc}); reconnecting once...", flush=True)
                self.cloud.reconnect()
                self.cloud.set_var(clean, sval)
            self._last_sent[clean] = sval
            if self.var_delay > 0:
                time.sleep(self.var_delay)

    def set_vars_batch(self, mapping: dict[str, Any], force: bool = False) -> int:
        """Atomically batch-send multiple cloud vars using scratchattach `set_vars`."""
        clean_map: dict[str, str] = {}
        with self._lock:
            for name, value in mapping.items():
                clean = normalize_var_name(name)
                sval = validate_cloud_value(clean, value)
                if not force and clean not in ("SEQ", "ACK", "PING") and self._last_sent.get(clean) == sval:
                    continue
                clean_map[clean] = sval
            if not clean_map:
                return 0
            try:
                if hasattr(self.cloud, "set_vars"):
                    self.cloud.set_vars(clean_map, intelligent_waits=True)
                else:
                    for k, v in clean_map.items():
                        self.cloud.set_var(k, v)
            except Exception as exc:
                print(f"[scratchattach] Batch write WS error ({exc}); reconnecting once...", flush=True)
                self.cloud.reconnect()
                if hasattr(self.cloud, "set_vars"):
                    self.cloud.set_vars(clean_map, intelligent_waits=True)
                else:
                    for k, v in clean_map.items():
                        self.cloud.set_var(k, v)
            self._last_sent.update(clean_map)
            if self.var_delay > 0:
                time.sleep(self.var_delay)
            return len(clean_map)

    def _poll_scratch_logs_loop(self) -> None:
        """Backup 0.75s HTTP `/logs` listener for Official scratch.mit.edu so dropped WS packets are never missed."""
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()
        url = f"https://clouddata.scratch.mit.edu/logs?projectid={self.project_id}&limit=15&offset=0"
        last_ts = 0
        seen_keys: set[tuple[int, str, str]] = set()
        initialized = False
        poll_count = 0
        poll_error_count = 0
        diag_error_count = 0
        last_observed: dict[str, tuple[int, str]] = {}
        last_sample100: dict[str, tuple[int, str]] = {}
        while not self._stop_logs.is_set():
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 ScratchChrome/2.0"})
                with urllib.request.urlopen(req, timeout=6, context=ctx) as resp:
                    entries = json.loads(resp.read(120_000).decode("utf-8", errors="replace"))
                poll_count += 1
                if isinstance(entries, list):
                    latest_by_name: dict[str, tuple[int, str]] = {}
                    for entry in entries:
                        observed_ts = int(entry.get("timestamp", 0) or 0)
                        observed_name = normalize_var_name(entry.get("name", ""))
                        if observed_name not in ("PING", "SEQ", "ACK", "PAL", "META", "FRAME", "C4", "C5"):
                            continue
                        observed_value = str(entry.get("value", ""))
                        previous = latest_by_name.get(observed_name)
                        if previous is None or observed_ts > previous[0]:
                            latest_by_name[observed_name] = (observed_ts, observed_value)
                    for observed_name in ("PING", "PAL", "META", "FRAME", "C4", "C5", "SEQ", "ACK"):
                        observed = latest_by_name.get(observed_name)
                        if observed is not None and last_observed.get(observed_name) != observed:
                            if observed_name in ("PING", "SEQ", "ACK"):
                                observed_text = observed[1]
                            else:
                                observed_text = f"<{len(observed[1])} digits>"
                            print(
                                f"[scratchattach] HTTP /logs OBS {observed_name}={observed_text} "
                                f"ts={observed[0]} entries={len(entries)}",
                                flush=True,
                            )
                            last_observed[observed_name] = observed
                    if poll_count == 1 or poll_count % 20 == 0:
                        newest_ts = max(
                            (int(entry.get("timestamp", 0) or 0) for entry in entries),
                            default=0,
                        )
                        print(
                            f"[scratchattach] HTTP /logs poll ok count={poll_count} "
                            f"entries={len(entries)} newest_ts={newest_ts}",
                            flush=True,
                        )
                    # Read-only wider sample: determine whether the 15-entry callback
                    # window is dropping ACKs when several cloud updates arrive quickly.
                    if poll_count % 5 == 0:
                        try:
                            sample_url = url.replace("&limit=15&", "&limit=100&")
                            sample_req = urllib.request.Request(
                                sample_url,
                                headers={"User-Agent": "Mozilla/5.0 ScratchChrome/2.0"},
                            )
                            with urllib.request.urlopen(sample_req, timeout=6, context=ctx) as sample_resp:
                                sample_entries = json.loads(
                                    sample_resp.read(240_000).decode("utf-8", errors="replace")
                                )
                            if isinstance(sample_entries, list):
                                sample_latest: dict[str, tuple[int, str]] = {}
                                for entry in sample_entries:
                                    sample_ts = int(entry.get("timestamp", 0) or 0)
                                    sample_name = normalize_var_name(entry.get("name", ""))
                                    if sample_name not in ("PING", "SEQ", "ACK", "PAL", "META", "FRAME", "C4", "C5"):
                                        continue
                                    sample_value = str(entry.get("value", ""))
                                    previous = sample_latest.get(sample_name)
                                    if previous is None or sample_ts > previous[0]:
                                        sample_latest[sample_name] = (sample_ts, sample_value)
                                for sample_name in ("PING", "PAL", "META", "FRAME", "C4", "C5", "SEQ", "ACK"):
                                    sample_value = sample_latest.get(sample_name)
                                    if sample_value is not None and last_sample100.get(sample_name) != sample_value:
                                        if sample_name in ("PING", "SEQ", "ACK"):
                                            sample_text = sample_value[1]
                                        else:
                                            sample_text = f"<{len(sample_value[1])} digits>"
                                        print(
                                            f"[scratchattach] HTTP /logs sample100 OBS {sample_name}="
                                            f"{sample_text} ts={sample_value[0]} "
                                            f"entries={len(sample_entries)}",
                                            flush=True,
                                        )
                                        last_sample100[sample_name] = sample_value
                        except Exception as sample_exc:
                            diag_error_count += 1
                            if diag_error_count == 1 or diag_error_count % 20 == 0:
                                print(
                                    f"[scratchattach] HTTP /logs sample100 error #{diag_error_count}: "
                                    f"{type(sample_exc).__name__}: {str(sample_exc)[:180]}",
                                    flush=True,
                                )
                if isinstance(entries, list) and entries:
                    if not initialized:
                        max_ts = max(int(e.get("timestamp", 0) or 0) for e in entries)
                        last_ts = max_ts
                        initialized = True
                        for e in entries:
                            ev_ts = int(e.get("timestamp", 0) or 0)
                            ev_name = normalize_var_name(e.get("name", ""))
                            ev_val = str(e.get("value", ""))
                            seen_keys.add((ev_ts, ev_name, ev_val))
                        # Startup catch-up must use wall-clock age, not age relative to
                        # the newest log entry (which may itself be days old).
                        now_ms = int(time.time() * 1000)
                        latest_cloud_age_ms = now_ms - max_ts
                        pending_request = find_pending_startup_request(entries, now_ms)
                        if pending_request is not None and self._callback:
                            latest_req, latest_req_seq = pending_request
                            print(f"[scratchattach] Startup catch-up: replaying recent REQ_SEQ={latest_req_seq[1]}", flush=True)
                            self._callback("REQ", latest_req[1])
                            self._callback("REQ_SEQ", latest_req_seq[1])
                        elif latest_cloud_age_ms > STARTUP_CATCHUP_MAX_AGE_MS:
                            print(
                                f"[scratchattach] Startup catch-up skipped stale cloud history "
                                f"(newest age={latest_cloud_age_ms}ms; limit={STARTUP_CATCHUP_MAX_AGE_MS}ms).",
                                flush=True,
                            )
                    else:
                        new_items: list[tuple[int, str, str, str]] = []
                        for e in entries:
                            ev_ts = int(e.get("timestamp", 0) or 0)
                            ev_name = normalize_var_name(e.get("name", ""))
                            ev_val = str(e.get("value", ""))
                            ev_user = str(e.get("user", "") or "")
                            key = (ev_ts, ev_name, ev_val)
                            if ev_ts >= last_ts and key not in seen_keys:
                                new_items.append((ev_ts, ev_name, ev_val, ev_user))
                        new_items.sort(key=lambda item: (item[0], 0 if item[1] == "REQ" else 1))
                        for ev_ts, ev_name, ev_val, ev_user in new_items:
                            seen_keys.add((ev_ts, ev_name, ev_val))
                            if ev_ts > last_ts:
                                last_ts = ev_ts
                            if ev_name in ("REQ", "REQ_SEQ", "ACK") and self._callback:
                                if ev_name == "ACK":
                                    print(
                                        f"[scratchattach] HTTP /logs RX ACK={ev_val} ts={ev_ts}",
                                        flush=True,
                                    )
                                self._emit_callback(ev_name, ev_val, ev_user)
                        if len(seen_keys) > 200:
                            seen_keys = {k for k in seen_keys if k[0] >= last_ts - 5000}
                elif not initialized:
                    initialized = True
            except Exception as exc:
                poll_error_count += 1
                if poll_error_count == 1 or poll_error_count % 20 == 0:
                    print(
                        f"[scratchattach] HTTP /logs poll error #{poll_error_count}: "
                        f"{type(exc).__name__}: {str(exc)[:180]}",
                        flush=True,
                    )
            self._stop_logs.wait(timeout=0.75)

    def _emit_callback(self, var_name: str, val: str, user: str = "") -> None:
        cb = self._callback
        if not cb:
            return
        if self._callback_accepts_user:
            cb(var_name, val, user)
        else:
            cb(var_name, val)

    def on_set(self, callback: Callable[..., None]) -> None:
        self._callback = callback
        try:
            sig = inspect.signature(callback)
            params = list(sig.parameters.values())
            self._callback_accepts_user = (
                len(params) >= 3
                or any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in params)
            )
        except (TypeError, ValueError):
            self._callback_accepts_user = False
        events = self.cloud.events()
        self._events = events

        @events.event
        def on_set(activity: Any) -> None:
            var_name = normalize_var_name(getattr(activity, "var", ""))
            val = str(getattr(activity, "value", ""))
            user = str(getattr(activity, "user", "") or "")
            if var_name in ("ACK", "REQ", "REQ_SEQ"):
                print(f"[scratchattach] CloudEvents RX {var_name}={val[:80]} user={user or '-'}", flush=True)
            self._emit_callback(var_name, val, user)

        @events.event
        def on_ready() -> None:
            print("[scratchattach] Cloud event listener ready.", flush=True)

        @events.event
        def on_reconnect() -> None:
            # scratchattach calls this after its CloudEvents reader reconnects.
            # Re-announce PING so Scratch projects that remained at PING=0 wake up.
            print("[scratchattach] Cloud event stream reconnected; scheduling PING re-announcement.", flush=True)
            if self._callback:
                self._callback("_CLOUD_RECONNECTED", "")

        events.start(thread=True, ignore_exceptions=True)

        if self.is_official_scratch and self.project_id and self._logs_thread is None:
            self._stop_logs.clear()
            self._logs_thread = threading.Thread(target=self._poll_scratch_logs_loop, daemon=True)
            self._logs_thread.start()
            print(f"[scratchattach] HTTP /logs backup listener active (project_id={self.project_id}, 0.75s).", flush=True)

    def close(self) -> None:
        self._stop_logs.set()
        if self._events is not None:
            try:
                self._events.stop()
            except Exception:
                pass
        if self.cloud is not None:
            try:
                self.cloud.disconnect()
            except Exception:
                pass


SCRATCH_CLOUD_VARS = ("PING", "REQ", "REQ_SEQ", "ACK", "SEQ", "PAL", "META", "FRAME", "C4", "C5")


def ensure_scratch_cloud_vars_registered(cloud: Any, project_id: str, verify_logs: bool = True) -> bool:
    """
    Re-register all 10 cloud variables on Official `clouddata.scratch.mit.edu`.
    External `.sb3` / `project.json` API uploads often leave cloud variables unlinked
    until `method: create` (or `method: rename` -> `<VAR>_R` -> `<VAR>`) is sent over WS.
    """
    pid = str(project_id).strip()
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = ssl.create_default_context()

    def _latest_ping_ts() -> int:
        try:
            url = f"https://clouddata.scratch.mit.edu/logs?projectid={pid}&limit=10&offset=0"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 ScratchChrome/2.0"})
            entries = json.loads(urllib.request.urlopen(req, timeout=6, context=ctx).read().decode("utf-8", errors="replace"))
            if isinstance(entries, list):
                return max((int(e.get("timestamp", 0) or 0) for e in entries if normalize_var_name(e.get("name", "")) == "PING"), default=0)
        except Exception:
            pass
        return 0

    try:
        if not getattr(cloud, "active_connection", False):
            cloud.connect()
        before_ts = _latest_ping_ts() if verify_logs else 0

        if not verify_logs:
            return True

        # Step 1: Test simple PING 3 -> 2 write FIRST before sending create/rename packets
        # (avoids unnecessary rate-limiting when cloud vars are already bound on scratch.mit.edu).
        cloud.set_var("PING", "3")
        time.sleep(0.15)
        cloud.set_var("PING", "2")
        time.sleep(1.5)
        if _latest_ping_ts() > before_ts:
            print(f"[scratchattach] Cloud vars verified active on scratch.mit.edu via simple set_var (project_id={pid}).", flush=True)
            return True

        # Step 2: Send `method: create` for all 10 cloud variables
        print(f"[scratchattach] Simple PING write not yet seen on {pid}; sending WS create packets...", flush=True)
        for vname in SCRATCH_CLOUD_VARS:
            pkt = {
                "method": "create",
                "user": cloud.username,
                "project_id": pid,
                "name": "☁ " + vname,
                "value": "2" if vname == "PING" else "0",
            }
            cloud._send_packet(pkt)
            time.sleep(0.11)

        # Verify write with a PING 3 -> 2 toggle
        cloud.set_var("PING", "3")
        time.sleep(0.15)
        cloud.set_var("PING", "2")
        time.sleep(1.5)
        if _latest_ping_ts() > before_ts:
            print(f"[scratchattach] Cloud vars verified active on scratch.mit.edu after create (project_id={pid}).", flush=True)
            return True

        # Step 3: Rename trick (`☁ <VAR>` -> `☁ <VAR>_R` -> `☁ <VAR>`) to force re-binding
        print(f"[scratchattach] Cloud vars still quiet on {pid}; running WS rename re-bind...", flush=True)
        for vname in SCRATCH_CLOUD_VARS:
            old_n = "☁ " + vname
            tmp_n = old_n + "_R"
            cloud._send_packet({"method": "rename", "user": cloud.username, "project_id": pid, "name": old_n, "new_name": tmp_n})
            time.sleep(0.12)
            cloud._send_packet({"method": "rename", "user": cloud.username, "project_id": pid, "name": tmp_n, "new_name": old_n})
            time.sleep(0.12)

        cloud.set_var("PING", "3")
        time.sleep(0.15)
        cloud.set_var("PING", "2")
        time.sleep(1.5)
        ok = _latest_ping_ts() > before_ts
        print(f"[scratchattach] Cloud var rename re-bind result for {pid}: ok={ok}", flush=True)
        return ok
    except Exception as exc:
        print(f"[scratchattach] Cloud var registration check warning: {exc}", flush=True)
        return False


def verify_official_scratch_session(session: Any, expected_username: str = "") -> str:
    """Verify the session cookie/login against Scratch before opening the cloud websocket."""
    token_username = str(getattr(session, "username", "") or "").strip()
    expected = str(expected_username or "").strip()
    if not token_username:
        raise RuntimeError("Scratch session token did not contain an account username.")
    if expected and token_username.casefold() != expected.casefold():
        raise RuntimeError("SCRATCH_USERNAME does not match the account encoded in SCRATCH_SESSION_ID.")

    try:
        verified = session.update()
    except Exception as exc:
        raise RuntimeError(f"Scratch session validation request failed: {type(exc).__name__}: {str(exc)[:160]}") from exc
    if verified == "429":
        raise RuntimeError("Scratch session validation was rate-limited (HTTP 429); refusing an unverified cloud login.")
    if verified is not True:
        raise RuntimeError("Scratch rejected or could not validate SCRATCH_SESSION_ID.")

    actual_username = str(getattr(session, "username", "") or "").strip()
    if not actual_username:
        raise RuntimeError("Scratch session validation returned no account username.")
    if expected and actual_username.casefold() != expected.casefold():
        raise RuntimeError("Authenticated Scratch account does not match SCRATCH_USERNAME.")
    if bool(getattr(session, "banned", False)):
        raise RuntimeError("The authenticated Scratch account is banned and cannot be used for cloud writes.")
    if bool(getattr(session, "new_scratcher", False)):
        raise RuntimeError("The authenticated Scratch account is still a New Scratcher and cannot use cloud variables.")

    return actual_username


def connect_scratchattach_cloud(
    platform: str,
    project_id: str,
    var_delay: float | None = None,
) -> ScratchAttachCloudAdapter:
    import scratchattach as sa

    load_dotenv(ROOT / ".env")
    pid = str(project_id).strip()
    if not pid.isdigit():
        raise ValueError(f"project_id must be numeric, got: {pid!r}")

    if platform == "turbowarp":
        cloud = sa.get_tw_cloud(pid, purpose="ScratchChrome Live Chromium Bridge")
        delay = 0.0 if var_delay is None else var_delay
        print(f"[scratchattach] Connected to TurboWarp public cloud (project_id={pid}, fast-batch=on)", flush=True)
        return ScratchAttachCloudAdapter(cloud, var_delay=delay, project_id=pid, is_official_scratch=False)

    if platform == "scratch":
        session_id = os.environ.get("SCRATCH_SESSION_ID", "").strip()
        username = os.environ.get("SCRATCH_USERNAME", "").strip()
        password = os.environ.get("SCRATCH_PASSWORD", "")

        session = None
        verified_username = ""
        if session_id:
            clean_sid = session_id.strip().strip('"')
            quoted_sid = f'"{clean_sid}"'
            try:
                cand_session = sa.login_by_id(quoted_sid, username=username or None)
                verified_username = verify_official_scratch_session(cand_session, expected_username=username)
                session = cand_session
            except Exception as sess_exc:
                if username and password:
                    print(
                        f"[scratchattach] SCRATCH_SESSION_ID verification failed ({sess_exc}); "
                        "falling back to SCRATCH_USERNAME + SCRATCH_PASSWORD login...",
                        flush=True,
                    )
                else:
                    raise
        if session is None:
            if username and password:
                session = sa.login(username, password)
                verified_username = verify_official_scratch_session(session, expected_username=username)
            else:
                print("\n=== Official Scratch (scratch.mit.edu) ログイン ===")
                print("※ 認証情報はローカル接続のみに使用し、保存・表示されません。")
                username = username or input("Scratch ユーザー名 (Scratcher必須): ").strip()
                mode = input("認証方式 [1] パスワード  [2] scratchsessionsid Cookie (default=1): ").strip() or "1"
                if mode == "2":
                    session_id = getpass.getpass("scratchsessionsid (入力非表示): ").strip()
                    clean_sid = session_id.strip().strip('"')
                    quoted_sid = f'"{clean_sid}"'
                    session = sa.login_by_id(quoted_sid, username=username or None)
                else:
                    password = getpass.getpass("Scratch パスワード (入力非表示): ")
                    session = sa.login(username, password)
                verified_username = verify_official_scratch_session(session, expected_username=username)

        print(
            f"[scratchattach] Official Scratch session verified (account={verified_username}, "
            f"Scratcher={not bool(getattr(session, 'new_scratcher', False))}, banned=False).",
            flush=True,
        )
        cloud = session.connect_cloud(pid)
        registration_verified = ensure_scratch_cloud_vars_registered(cloud, pid, verify_logs=True)
        if not registration_verified:
            if not getattr(cloud, "active_connection", False):
                raise RuntimeError(
                    "Scratch cloud WebSocket disconnected during variable registration."
                )
            print(
                "[scratchattach] Cloud variable activity was not confirmed via HTTP /logs; "
                "keeping the active WebSocket and continuing with runtime PING/CloudEvents recovery.",
                flush=True,
            )
        default_delay = float(os.environ.get("SCRATCH_VAR_DELAY", "0.11"))
        delay = max(0.10, default_delay) if var_delay is None else max(0.10, var_delay)
        print(
            f"[scratchattach] Connected to Official scratch.mit.edu cloud "
            f"(project_id={pid}, batch-cooldown={delay}s, write_verified={registration_verified})",
            flush=True,
        )
        return ScratchAttachCloudAdapter(
            cloud,
            var_delay=delay,
            project_id=pid,
            is_official_scratch=True,
            write_verified=registration_verified,
        )

    raise ValueError(f"Unknown platform: {platform!r}")


_ALLOWED_CSS_PROPS = {
    "background", "background-color", "color", "border", "border-radius",
    "padding", "margin", "text-align", "font-size", "display",
    "grid-template-columns", "flex-direction", "gap",
}


def _sanitize_inline_style(raw_style: str) -> str:
    if not raw_style:
        return ""
    out: list[str] = []
    for part in raw_style.split(";"):
        if ":" not in part:
            continue
        k, v = part.split(":", 1)
        kl = k.strip().lower()
        vl = v.strip()
        if kl in _ALLOWED_CSS_PROPS and vl and len(vl) <= 48 and "url(" not in vl.lower():
            out.append(f"{kl}:{vl}")
    return ";".join(out)


def _fetch_image_data_px(img_url: str, ctx: ssl.SSLContext, ua: str, max_w: int = 52, max_h: int = 36) -> tuple[str, int, int] | None:
    try:
        req = urllib.request.Request(img_url, headers={"User-Agent": ua, "Accept": "image/*,*/*;q=0.8"})
        with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "svg" in ctype or "gif" in ctype and img_url.lower().endswith(".gif") and "spacer" in img_url.lower():
                return None
            raw = resp.read(2_000_000)
        res = _image_bytes_to_data_rle(raw, w=max_w, h=max_h, max_colors=28)
        if not res:
            res = _image_bytes_to_data_px(raw, w=min(24, max_w), h=min(18, max_h))
        if not res:
            return None
        uri, dw, dh = res
        # Scale nicely for clear visibility inside the 480x360 Scratch viewport
        scale = 2 if max(dw, dh) <= 72 else 1
        dw = min(220, dw * scale)
        dh = min(150, dh * scale)
        return uri, dw, dh
    except Exception:
        return None


_BOILERPLATE_TEXTS = {
    "skip to content", "コンテンツにスキップ", "メインメニュー", "ナビゲーションに移動",
    "検索に移動", "main menu", "navigation menu", "toggle navigation",
}


_CSS_NAMED_COLORS: dict[str, str] = {
    "white": "#ffffff", "black": "#000000", "red": "#ff0000", "green": "#008000",
    "blue": "#0000ff", "yellow": "#ffff00", "cyan": "#00ffff", "magenta": "#ff00ff",
    "gray": "#808080", "grey": "#808080", "silver": "#c0c0c0", "maroon": "#800000",
    "olive": "#808000", "lime": "#00ff00", "aqua": "#00ffff", "teal": "#008080",
    "navy": "#000080", "fuchsia": "#ff00ff", "purple": "#800080", "orange": "#ffa500",
    "pink": "#ffc0cb", "brown": "#a52a2a", "gold": "#ffd700", "crimson": "#dc143c",
    "indigo": "#4b0082", "violet": "#ee82ee", "coral": "#ff7f50", "salmon": "#fa8072",
    "tomato": "#ff6347", "khaki": "#f0e68c", "plum": "#dda0dd", "orchid": "#da70d6",
    "ivory": "#fffff0", "beige": "#f5f5dc", "linen": "#faf0e6", "snow": "#fffafa",
    "azure": "#f0ffff", "lavender": "#e6e6fa", "aliceblue": "#f0f8ff",
    "whitesmoke": "#f5f5f5", "lightgray": "#d3d3d3", "lightgrey": "#d3d3d3",
    "darkgray": "#a9a9a9", "darkgrey": "#a9a9a9", "dimgray": "#696969",
    "slategray": "#708090", "slategrey": "#708090", "steelblue": "#4682b4",
    "royalblue": "#4169e1", "dodgerblue": "#1e90ff", "deepskyblue": "#00bfff",
    "skyblue": "#87ceeb", "lightblue": "#add8e6", "darkblue": "#00008b",
    "midnightblue": "#191970", "forestgreen": "#228b22", "seagreen": "#2e8b57",
    "darkgreen": "#006400", "lightgreen": "#90ee90", "darkred": "#8b0000",
    "firebrick": "#b22222", "chocolate": "#d2691e", "tan": "#d2b48c",
    "rebeccapurple": "#663399", "transparent": "transparent",
}


def _normalize_css_color(val: str) -> str:
    """Normalize CSS color (rgb/rgba/hsl/named/#rgb) into #rrggbb for Scratch & Pillow."""
    s = (val or "").strip().lower()
    if not s or s == "transparent":
        return s
    if s in _CSS_NAMED_COLORS:
        return _CSS_NAMED_COLORS[s]
    m = re.match(r"#([0-9a-f]{3})$", s)
    if m:
        h = m.group(1)
        return "#" + "".join(c * 2 for c in h)
    m = re.match(r"#([0-9a-f]{6})([0-9a-f]{2})?$", s)
    if m:
        return "#" + m.group(1)
    m = re.match(r"rgba?\(\s*([\d.]+)\s*[,\s]\s*([\d.]+)\s*[,\s]\s*([\d.]+)(?:\s*[,/]\s*([\d.]+))?\s*\)", s)
    if m:
        r, g, b = int(float(m.group(1))), int(float(m.group(2))), int(float(m.group(3)))
        a = float(m.group(4)) if m.group(4) is not None else 1.0
        if a < 0.08:
            return "transparent"
        if a < 0.99:
            r = int(round(r * a + 255 * (1 - a)))
            g = int(round(g * a + 255 * (1 - a)))
            b = int(round(b * a + 255 * (1 - a)))
        return f"#{max(0, min(255, r)):02x}{max(0, min(255, g)):02x}{max(0, min(255, b)):02x}"
    m = re.match(r"hsla?\(\s*([\d.]+)\s*,\s*([\d.]+)%\s*,\s*([\d.]+)%", s)
    if m:
        import colorsys
        h = (float(m.group(1)) % 360.0) / 360.0
        sat = max(0.0, min(1.0, float(m.group(2)) / 100.0))
        lit = max(0.0, min(1.0, float(m.group(3)) / 100.0))
        r, g, b = colorsys.hls_to_rgb(h, lit, sat)
        return f"#{int(round(r * 255)):02x}{int(round(g * 255)):02x}{int(round(b * 255)):02x}"
    return s


def _resolve_css_vars(val: str, root_vars: dict[str, str], depth: int = 0) -> str:
    if depth > 4 or "var(" not in val:
        return val

    def _repl(m: re.Match[str]) -> str:
        inner = m.group(1)
        if "," in inner:
            vname, fb = inner.split(",", 1)
            return root_vars.get(vname.strip(), fb.strip())
        return root_vars.get(inner.strip(), "")

    out = re.sub(r"var\(\s*([^()]+)\s*\)", _repl, val)
    return _resolve_css_vars(out, root_vars, depth + 1) if "var(" in out else out


class _CSSCascadeEngine:
    """Lightweight CSS3 cascade & `:root var(--x)` resolver for Chrome-identical layouts."""

    def __init__(self, css_texts: list[str]) -> None:
        self.root_vars: dict[str, str] = {}
        self.rules: list[tuple[tuple[int, int, int], str, dict[str, str]]] = []
        for raw in css_texts:
            self._parse_stylesheet((raw or "")[:65536])

    def _parse_stylesheet(self, raw_css: str) -> None:
        css = re.sub(r"/\*.*?\*/", "", raw_css, flags=re.S)
        css = re.sub(r"@(?:keyframes|font-face|supports|import|charset|namespace)[^{;]*(?:\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}|;)", "", css, flags=re.I)
        # First pass: collect :root custom properties
        for m in re.finditer(r":root\s*\{([^{}]+)\}", css, flags=re.I):
            for decl in m.group(1).split(";"):
                if ":" not in decl:
                    continue
                k, v = decl.split(":", 1)
                ks = k.strip()
                if ks.startswith("--"):
                    self.root_vars[ks] = v.strip()
        # Second pass: rules
        for m in re.finditer(r"([^{}]+)\{([^{}]+)\}", css):
            sels = re.sub(r"\s+", " ", m.group(1)).strip()
            if not sels or sels.startswith("@"):
                continue
            decls: dict[str, str] = {}
            for part in m.group(2).split(";"):
                if ":" not in part:
                    continue
                k, v = part.split(":", 1)
                kl = k.strip().lower()
                if kl not in _ALLOWED_CSS_PROPS and kl not in ("flex-direction", "border-top", "width"):
                    continue
                vl = _resolve_css_vars(v.strip(), self.root_vars)
                if not vl or "url(" in vl.lower():
                    continue
                if kl in ("color", "background-color", "border-color"):
                    vl = _normalize_css_color(vl)
                elif kl == "background" and "linear-gradient" not in vl.lower():
                    vl = _normalize_css_color(vl)
                elif kl == "grid-template-columns":
                    mr = re.search(r"repeat\(\s*(\d+)", vl, flags=re.I)
                    if mr:
                        vl = mr.group(1)
                    else:
                        toks = [t for t in vl.split() if t]
                        if len(toks) >= 2:
                            vl = str(len(toks))
                elif kl == "font-size":
                    mf = re.match(r"([\d.]+)\s*(rem|em|px)", vl, flags=re.I)
                    if mf:
                        num = float(mf.group(1))
                        unit = mf.group(2).lower()
                        if unit in ("rem", "em"):
                            num *= 16.0
                        vl = f"{int(round(max(9, min(32, num))))}px"
                decls[kl] = vl
            if not decls:
                continue
            for sel in sels.split(","):
                s = sel.strip()
                if not s or ":" in s or "::" in s:
                    continue
                spec = (s.count("#"), s.count("."), 1 if re.match(r"^[a-zA-Z]", s) else 0)
                self.rules.append((spec, s, decls))

    def build_compact_css(self, max_chars: int = 1600) -> str:
        """Emit clean normalized CSS rules compact enough for Scratch's CSS3 engine."""
        out: list[str] = []
        used = 0
        # Keep simple selectors first + body
        ordered = sorted(self.rules, key=lambda r: (0 if r[1].lower() in ("body", "header", "nav", "main", "footer", "h1", "h2", "a", "button") else 1, -r[0][0], -r[0][1]))
        for _spec, sel, decls in ordered:
            # Skip complex attribute/child selectors that Scratch CSS parser doesn't need
            if "[" in sel or len(sel) > 36:
                continue
            body = ";".join(f"{k}:{v}" for k, v in decls.items() if k != "display" or v.lower() != "none")
            if not body:
                continue
            rule = f"{sel}{{{body}}}"
            if used + len(rule) > max_chars:
                break
            out.append(rule)
            used += len(rule)
        return "".join(out)


_EXT_CSS_CACHE: dict[str, tuple[float, str]] = {}
_EXT_CSS_LOCK = threading.Lock()


def _fetch_external_css(html_text: str, base_url: str, ctx: ssl.SSLContext, ua: str, max_files: int = 3) -> list[str]:
    """Fetch up to 3 main external `<link rel="stylesheet">` CSS files in parallel with 60s cache."""
    hrefs: list[str] = []
    for m in re.finditer(r"<link\b[^>]+>", html_text, flags=re.I):
        tag = m.group(0)
        if not re.search(r'rel=["\']?stylesheet', tag, flags=re.I):
            continue
        mh = re.search(r'href=["\']([^"\']+)["\']', tag, flags=re.I)
        if not mh:
            continue
        u = urllib.parse.urljoin(base_url, html_mod.unescape(mh.group(1).strip()))
        ul = u.lower()
        if any(skip in ul for skip in ("fonts.googleapis", "fontawesome", "bootstrap-icons", "material-icons", "favicon")):
            continue
        if u.startswith(("http://", "https://")) and u not in hrefs:
            hrefs.append(u)
        if len(hrefs) >= max_files:
            break
    if not hrefs:
        return []

    def _one(css_url: str) -> str:
        now = time.monotonic()
        with _EXT_CSS_LOCK:
            hit = _EXT_CSS_CACHE.get(css_url)
            if hit and now - hit[0] < 60.0:
                return hit[1]
        try:
            req = urllib.request.Request(css_url, headers={"User-Agent": ua, "Accept": "text/css,*/*;q=0.1"})
            with urllib.request.urlopen(req, timeout=3.5, context=ctx) as resp:
                data = resp.read(120_000)
                if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                    import gzip
                    data = gzip.decompress(data)
            txt = data.decode("utf-8", errors="replace")
            with _EXT_CSS_LOCK:
                _EXT_CSS_CACHE[css_url] = (now, txt)
                if len(_EXT_CSS_CACHE) > 48:
                    _EXT_CSS_CACHE.pop(next(iter(_EXT_CSS_CACHE)), None)
            return txt
        except Exception:
            return ""

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(hrefs)) as pool:
        return [c for c in pool.map(_one, hrefs) if c]


def _extract_structured_fallback_html(raw_html: str, base_url: str) -> str:
    """Universal 4-tier extractor for JS/SSR sites: Next.js __NEXT_DATA__, JSON-LD, OpenGraph/Twitter, noscript."""
    parts: list[str] = []
    title = ""
    mt = re.search(r"<title[^>]*>(.*?)</title>", raw_html, flags=re.S | re.I)
    if mt:
        title = html_mod.unescape(re.sub(r"<[^>]+>", "", mt.group(1))).strip()

    # 1. Next.js <script id="__NEXT_DATA__">
    mn = re.search(r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>', raw_html, flags=re.S | re.I)
    if mn:
        try:
            nd = json.loads(mn.group(1).strip())
            found_texts: list[str] = []

            def _walk(obj: Any, depth: int = 0) -> None:
                if depth > 6 or len(found_texts) >= 24:
                    return
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        kl = str(k).lower()
                        if isinstance(v, str) and kl in ("title", "headline", "name", "description", "summary", "body", "excerpt", "content", "subtitle"):
                            t = re.sub(r"<[^>]+>", " ", v)
                            t = re.sub(r"\s+", " ", t).strip()
                            if len(t) >= 8 and t not in found_texts:
                                found_texts.append(t[:180])
                        elif kl == "url" and isinstance(v, str) and v.startswith(("http://", "https://")) and not v.endswith((".js", ".css")):
                            if len(found_texts) < 24:
                                parts.append(f'<p><a href="{html_mod.escape(v, quote=True)}">{html_mod.escape(v[:52])}</a></p>')
                        else:
                            _walk(v, depth + 1)
                elif isinstance(obj, list):
                    for it in obj[:16]:
                        _walk(it, depth + 1)

            _walk(nd)
            if found_texts:
                parts.insert(0, f"<h1>{html_mod.escape(title or found_texts[0][:60])}</h1>")
                for ft in found_texts[:16]:
                    parts.append(f"<p>{html_mod.escape(ft)}</p>")
        except Exception:
            pass

    # 2. Schema.org JSON-LD <script type="application/ld+json">
    if not parts:
        for mj in re.finditer(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', raw_html, flags=re.S | re.I):
            try:
                jd = json.loads(mj.group(1).strip())
                items = jd if isinstance(jd, list) else [jd]
                for it in items[:8]:
                    if not isinstance(it, dict):
                        continue
                    hl = str(it.get("headline") or it.get("name") or "").strip()
                    desc = str(it.get("description") or it.get("articleBody") or "").strip()
                    if hl:
                        parts.append(f"<h2>{html_mod.escape(hl[:90])}</h2>")
                    if desc:
                        parts.append(f"<p>{html_mod.escape(desc[:260])}</p>")
                    url_j = str(it.get("url") or "").strip()
                    if url_j.startswith(("http://", "https://")):
                        parts.append(f'<a href="{html_mod.escape(url_j, quote=True)}">元ページを開く</a>')
            except Exception:
                continue

    # 3. OpenGraph / Twitter Card meta tags
    if not parts:
        og_t = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', raw_html, flags=re.I)
        og_d = re.search(r'<meta[^>]+(?:property=["\']og:description["\']|name=["\']description["\'])[^>]+content=["\']([^"\']+)["\']', raw_html, flags=re.I)
        tw_t = re.search(r'<meta[^>]+name=["\']twitter:title["\'][^>]+content=["\']([^"\']+)["\']', raw_html, flags=re.I)
        if og_t or tw_t:
            t_use = html_mod.unescape((og_t or tw_t).group(1)).strip()
            parts.append(f"<h1>{html_mod.escape(t_use[:90])}</h1>")
            if not title:
                title = t_use
        if og_d:
            d_use = html_mod.unescape(og_d.group(1)).strip()
            parts.append(f"<p>{html_mod.escape(d_use[:280])}</p>")

    if not parts:
        return ""
    return (
        f"<html><head><title>{html_mod.escape((title or base_url)[:32])}</title>"
        f"<style>body{{background:#f8fafc;color:#1f2430;padding:8px;}}p{{background:#ffffff;border:1px solid #e2e8f0;border-radius:6px;padding:6px;margin:4px;}}</style>"
        f"</head><body>{''.join(parts)}<a href=\"chrome://newtab\">ホームへ戻る</a></body></html>"
    )


def _sanitize_style_block(raw_css: str) -> str:
    """Parse CSS rules cleanly with `:root var(--x)` resolution and color normalization."""
    eng = _CSSCascadeEngine([raw_css])
    return eng.build_compact_css(max_chars=1400)


def _visible_text_len(html_fragment: str) -> int:
    """Measure visible text length after stripping script/style/svg blocks and HTML tags."""
    s = re.sub(r"<(script|style|svg|noscript)\b[^>]*>.*?</\1>", " ", html_fragment or "", flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html_mod.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    return len(s)


def _extract_main_html(html_text: str) -> str:
    """For heavy modern sites (GitHub, Wikipedia, news), prioritize main article content over nav menus."""
    # Extract <title> and key <meta> tags so metadata is never lost when slicing to <main>/<article>
    m_title = re.search(r"<title[^>]*>.*?</title>", html_text, flags=re.S | re.I)
    title_tag = m_title.group(0) if m_title else ""
    meta_tags = "".join(re.findall(r"<meta\b[^>]+>", html_text, flags=re.I)[:40])
    # Extract first <form> containing a text/search input or textarea so site search stays usable
    search_form = ""
    for fm in re.finditer(r"<form\b[^>]*>.*?</form>", html_text, flags=re.S | re.I):
        fhtml = fm.group(0)
        if re.search(r'(type=["\']?(search|text)|name=["\']?(q|query|search|s|p|keyword)["\']?|<textarea)', fhtml, flags=re.I):
            if len(fhtml) <= 4500:
                search_form = fhtml
                break
    # Pick best main content container ONLY if it contains real visible text (>= 80 chars)
    for pat in (
        r"<article\b[^>]*>.*?</article>",
        r"<main\b[^>]*>.*?</main>",
        r'<div[^>]+id=["\'](?:mw-content-text|readme|main-content|content)["\'][^>]*>.*?</div>\s*(?:</div>|</main>|<!--)',
    ):
        m = re.search(pat, html_text, flags=re.S | re.I)
        if m and _visible_text_len(m.group(0)) >= 80:
            return f"<html><head>{title_tag}{meta_tags}</head><body>{search_form}{m.group(0)}</body></html>"
    return html_text


def _is_search_form_url(url: str) -> bool:
    u = url.lower()
    return any(h in u for h in ("google.com/search", "google.co.jp/search", "bing.com/search", "search.yahoo.co.jp/search", "duckduckgo.com"))


class _CompactHTMLParser(html.parser.HTMLParser):
    """Converts any real-world webpage into clean, interactive HTML (forms, inputs, tables, images!) for Scratch."""

    def __init__(
        self,
        base_url: str,
        max_chars: int = 4800,
        max_images: int = 2,
        image_fetcher: Callable[[str], tuple[str, int, int] | None] | None = None,
    ) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.max_chars = max_chars
        self.max_images = max_images
        self.image_fetcher = image_fetcher
        self.images_added = 0
        self.title = ""
        self.meta_desc = ""
        self.og_title = ""
        self.og_desc = ""
        self._alt_texts: list[str] = []
        self.body_bg = ""
        self._in_title = False
        self._in_style = False
        self._style_buf: list[str] = []
        self._skip = 0
        self._out: list[str] = []
        self._out_len = 0
        self._block_tag = ""
        self._block_buf: list[str] = []
        self._block_oc = ""
        self._block_style = ""
        self._in_a = False
        self._a_href = ""
        self._a_text: list[str] = []
        self._emitted_blocks = 0
        self._seen_texts: set[str] = set()
        self._in_script = False
        self._script_buf: list[str] = []
        self._inline_scripts: list[str] = []
        # Form/input tracking for interactive search & submit in Scratch!
        self._form_seq = 0
        self._in_form = False
        self._form_action = ""
        self._form_input_id = ""
        self._form_param = "q"
        self._form_submitted = False
        self._in_textarea = False
        self._ta_id = ""
        self._ta_placeholder = ""
        self._ta_buf: list[str] = []
        self._in_pre = False
        self._pre_buf: list[str] = []

    def _emit(self, piece: str) -> None:
        if not piece or self._out_len >= self.max_chars:
            return
        self._out.append(piece)
        self._out_len += len(piece)

    def _form_submit_prefix(self) -> str:
        act = self._form_action or self.base_url
        if _is_search_form_url(act) or _is_search_form_url(self.base_url):
            return "search://"
        sep = "&" if "?" in act else "?"
        return f"{act}{sep}{self._form_param}="

    def _flush_block(self) -> None:
        if not self._block_tag:
            return
        txt = re.sub(r"\s+", " ", "".join(self._block_buf)).strip()
        tag, oc, sty = self._block_tag, self._block_oc, self._block_style
        self._block_tag = ""
        self._block_buf = []
        self._block_oc = ""
        self._block_style = ""
        if not txt:
            return
        tl = txt.lower()
        if tl in _BOILERPLATE_TEXTS:
            return
        if tl in self._seen_texts and len(txt) < 40 and tag != "button":
            return
        self._seen_texts.add(tl)
        style_attr = f' style="{html_mod.escape(sty, quote=True)}"' if sty else ""
        if tag == "button":
            if self._in_form and self._form_input_id and (not oc or "submit" in oc.lower()):
                oc = f"form_submit:{self._form_submit_prefix()}|{self._form_input_id}"
                self._form_submitted = True
            if oc and len(oc) <= 120:
                self._emit(f'<button onclick="{html_mod.escape(oc, quote=True)}"{style_attr}>{html_mod.escape(txt[:60])}</button>')
            else:
                self._emit(f"<button{style_attr}>{html_mod.escape(txt[:60])}</button>")
        elif tag in ("h1", "h2", "h3"):
            self._emit(f"<{tag}{style_attr}>{html_mod.escape(txt[:100])}</{tag}>")
        elif tag in ("th", "td"):
            self._emit(f"<{tag}>{html_mod.escape(txt[:60])}</{tag}>")
        else:
            self._emit(f"<p{style_attr}>{html_mod.escape(txt[:160])}</p>")
        self._emitted_blocks += 1

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        ad = {k.lower(): (v or "") for k, v in attrs}
        if t == "script":
            if not ad.get("src", "").strip() and len(self._inline_scripts) < 2:
                self._in_script = True
                self._script_buf = []
            else:
                self._skip += 1
            return
        if t == "style":
            self._in_style = True
            return
        if t in ("noscript", "svg", "iframe", "footer"):
            self._skip += 1
            return
        if self._skip > 0:
            return
        if t == "body":
            bg = ad.get("bgcolor", "").strip()
            st = _sanitize_inline_style(ad.get("style", ""))
            if bg and not self.body_bg:
                self.body_bg = bg
            elif "background:" in st or "background-color:" in st:
                for p in st.split(";"):
                    if p.startswith(("background:", "background-color:")):
                        self.body_bg = p.split(":", 1)[1].strip()
        elif t == "title":
            self._in_title = True
        elif t == "form":
            self._flush_block()
            self._in_form = True
            raw_act = ad.get("action", "").strip()
            self._form_action = urllib.parse.urljoin(self.base_url, raw_act) if raw_act else self.base_url
            self._form_input_id = ""
            self._form_param = "q"
            self._form_submitted = False
        elif t == "textarea":
            self._flush_block()
            self._form_seq += 1
            self._in_textarea = True
            self._ta_id = ad.get("id", "").strip() or f"f{self._form_seq}"
            nm = ad.get("name", "").strip()
            if self._in_form and nm:
                self._form_param = nm
            self._ta_placeholder = ad.get("placeholder", "") or ad.get("title", "") or ad.get("aria-label", "") or "入力..."
            self._ta_buf = []
            if self._in_form and not self._form_input_id:
                self._form_input_id = self._ta_id
        elif t == "input":
            itype = (ad.get("type", "text") or "text").strip().lower()
            if itype == "hidden":
                return
            self._flush_block()
            if itype in ("submit", "button"):
                lbl = ad.get("value", "").strip() or ad.get("aria-label", "").strip() or "検索 / 送信"
                if self._in_form and self._form_input_id:
                    oc = f"form_submit:{self._form_submit_prefix()}|{self._form_input_id}"
                    self._form_submitted = True
                    self._emit(f'<button onclick="{html_mod.escape(oc, quote=True)}">{html_mod.escape(lbl[:40])}</button>')
                else:
                    self._emit(f"<button>{html_mod.escape(lbl[:40])}</button>")
            elif itype in ("text", "search", "url", "email", "password", "number"):
                self._form_seq += 1
                fid = ad.get("id", "").strip() or f"f{self._form_seq}"
                nm = ad.get("name", "").strip()
                if self._in_form and nm and not self._form_input_id:
                    self._form_param = nm
                if self._in_form and not self._form_input_id:
                    self._form_input_id = fid
                ph = ad.get("placeholder", "") or ad.get("title", "") or ad.get("aria-label", "") or "検索・入力..."
                val = ad.get("value", "")
                self._emit(
                    f'<input id="{html_mod.escape(fid, quote=True)}" type="text" '
                    f'placeholder="{html_mod.escape(ph[:40], quote=True)}" '
                    f'value="{html_mod.escape(val[:60], quote=True)}">'
                )
            elif itype in ("checkbox", "radio"):
                chk = " checked" if "checked" in ad else ""
                self._emit(f'<input type="{itype}"{chk}>')
        elif t == "hr":
            self._flush_block()
            self._emit("<hr>")
        elif t == "pre":
            self._flush_block()
            self._in_pre = True
            self._pre_buf = []
        elif t == "table":
            self._flush_block()
            self._emit("<table>")
        elif t == "tr":
            self._flush_block()
            self._emit("<tr>")
        if t == "meta":
            mname = ad.get("name", "").strip().lower()
            mprop = ad.get("property", "").strip().lower()
            mcontent = re.sub(r"\s+", " ", ad.get("content", "")).strip()
            if mcontent:
                if mname == "description" and not self.meta_desc:
                    self.meta_desc = mcontent[:240]
                elif mprop == "og:title" and not self.og_title:
                    self.og_title = mcontent[:80]
                elif mprop == "og:description" and not self.og_desc:
                    self.og_desc = mcontent[:240]
            return
        if t == "img":
            alt = re.sub(r"\s+", " ", ad.get("alt", "")).strip()
            if alt and len(self._alt_texts) < 12 and alt not in self._alt_texts:
                self._alt_texts.append(alt[:80])
            src = ad.get("src", "").strip()
            if src and self.image_fetcher and len(getattr(self, "_img_queue", [])) < self.max_images and not src.startswith("data:"):
                w_attr = re.sub(r"\D", "", ad.get("width", ""))
                h_attr = re.sub(r"\D", "", ad.get("height", ""))
                if (w_attr and int(w_attr) < 24) or (h_attr and int(h_attr) < 24):
                    return
                abs_src = urllib.parse.urljoin(self.base_url, src)
                if not hasattr(self, "_img_queue"):
                    self._img_queue: list[tuple[str, str]] = []
                if any(u == abs_src for _, u in self._img_queue):
                    return
                self._flush_block()
                token = f"__SC_IMG_{len(self._img_queue)}__"
                self._img_queue.append((token, abs_src))
                self._emit(token)
                self.images_added += 1
        elif t == "a":
            href = ad.get("href", "").strip()
            if href and not href.startswith(("javascript:", "mailto:", "#")):
                self._flush_block()
                abs_href = urllib.parse.urljoin(self.base_url, href)
                self._in_a = True
                self._a_href = abs_href
                self._a_text = []
        elif t in ("h1", "h2", "h3", "p", "li", "button", "th", "td", "summary"):
            self._flush_block()
            self._block_tag = t if t != "summary" else "h3"
            self._block_buf = []
            self._block_oc = ad.get("onclick", "").strip() if t == "button" else ""
            sty = _sanitize_inline_style(ad.get("style", ""))
            al = ad.get("align", "").strip().lower()
            if al in ("center", "right", "left") and "text-align" not in sty:
                sty = (sty + ";" if sty else "") + f"text-align:{al}"
            self._block_style = sty

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "script":
            if self._in_script:
                code = re.sub(r"\s+", " ", "".join(self._script_buf)).strip()
                if 0 < len(code) <= 600:
                    self._inline_scripts.append(code)
                self._in_script = False
                self._script_buf = []
            elif self._skip > 0:
                self._skip -= 1
            return
        if t == "style":
            self._in_style = False
            return
        if t in ("noscript", "svg", "iframe", "footer"):
            if self._skip > 0:
                self._skip -= 1
            return
        if self._skip > 0:
            return
        if t == "title":
            self._in_title = False
        elif t == "textarea" and self._in_textarea:
            val = re.sub(r"\s+", " ", "".join(self._ta_buf)).strip()
            self._emit(
                f'<input id="{html_mod.escape(self._ta_id, quote=True)}" type="text" '
                f'placeholder="{html_mod.escape(self._ta_placeholder[:40], quote=True)}" '
                f'value="{html_mod.escape(val[:60], quote=True)}">'
            )
            self._in_textarea = False
        elif t == "form" and self._in_form:
            self._flush_block()
            if self._form_input_id and not self._form_submitted:
                oc = f"form_submit:{self._form_submit_prefix()}|{self._form_input_id}"
                self._emit(f'<button onclick="{html_mod.escape(oc, quote=True)}">🔍 検索 / 送信</button>')
            self._in_form = False
        elif t == "pre" and self._in_pre:
            code = re.sub(r"\s+", " ", "".join(self._pre_buf)).strip()
            if code:
                self._emit(f'<p style="background:#f1f5f9;border:1px solid #cbd5e1;padding:4px;">{html_mod.escape(code[:180])}</p>')
            self._in_pre = False
        elif t == "table":
            self._flush_block()
            self._emit("</table>")
        elif t == "tr":
            self._flush_block()
            self._emit("</tr>")
        elif t == "a" and self._in_a:
            txt = re.sub(r"\s+", " ", "".join(self._a_text)).strip()
            if txt and self._a_href:
                self._emit(f'<a href="{html_mod.escape(self._a_href, quote=True)}">{html_mod.escape(txt[:60])}</a>')
            self._in_a = False
            self._a_href = ""
            self._a_text = []
        elif t == self._block_tag or (t == "summary" and self._block_tag == "h3"):
            self._flush_block()

    def handle_data(self, data: str) -> None:
        if self._in_script:
            self._script_buf.append(data)
            return
        if self._in_style:
            if sum(len(s) for s in self._style_buf) < 1200:
                self._style_buf.append(data)
            return
        if self._skip > 0:
            return
        if self._in_textarea:
            self._ta_buf.append(data)
            return
        if self._in_pre:
            self._pre_buf.append(data)
            return
        txt = re.sub(r"\s+", " ", data).strip()
        if not txt:
            return
        if self._in_title:
            self.title += txt
            return
        if self._in_a:
            self._a_text.append(txt + " ")
            return
        if self._block_tag:
            self._block_buf.append(txt + " ")
        elif self._emitted_blocks < 60:
            if txt.lower() in _BOILERPLATE_TEXTS:
                return
            self._emit(f"<p>{html_mod.escape(txt[:140])}</p>")
            self._emitted_blocks += 1

    def _resolve_images(self, html_str: str) -> str:
        queue = getattr(self, "_img_queue", None)
        if not queue or not self.image_fetcher:
            return html_str
        n_imgs = len(queue)
        if n_imgs <= 2:
            mw, mh = 56, 40
        elif n_imgs <= 6:
            mw, mh = 44, 32
        elif n_imgs <= 14:
            mw, mh = 34, 24
        else:
            mw, mh = 26, 20

        def _call_fetcher(url_item: str) -> tuple[str, int, int] | None:
            try:
                return self.image_fetcher(url_item, mw, mh)  # type: ignore[misc]
            except TypeError:
                return self.image_fetcher(url_item)

        results: dict[str, str] = {}
        if len(queue) == 1:
            tok, u = queue[0]
            fetched = _call_fetcher(u)
            if fetched is not None:
                uri, dw, dh = fetched
                results[tok] = f'<img src="{uri}" width="{dw}" height="{dh}">'
            else:
                results[tok] = ""
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(queue))) as ipool:
                futs = {ipool.submit(_call_fetcher, u): tok for tok, u in queue}
                for fut in concurrent.futures.as_completed(futs):
                    tok = futs[fut]
                    try:
                        fetched = fut.result()
                        if fetched is not None:
                            uri, dw, dh = fetched
                            results[tok] = f'<img src="{uri}" width="{dw}" height="{dh}">'
                        else:
                            results[tok] = ""
                    except Exception:
                        results[tok] = ""
        for tok, tag in results.items():
            html_str = html_str.replace(tok, tag)
        return html_str

    def build(self) -> tuple[str, str]:
        self._flush_block()
        title = (self.title or self.og_title or self.base_url).strip()[:32]
        body = self._resolve_images("".join(self._out))
        if not body:
            parts: list[str] = []
            heading = (self.og_title or self.title).strip()
            desc = (self.meta_desc or self.og_desc).strip()
            if heading:
                parts.append(f"<h2>{html_mod.escape(heading)}</h2>")
            if desc:
                parts.append(f"<p>{html_mod.escape(desc)}</p>")
            if self._alt_texts:
                parts.append("<p>" + " / ".join(html_mod.escape(a) for a in self._alt_texts[:8]) + "</p>")
            body = "".join(parts) if parts else "<p>表示できるテキストがありませんでした。</p>"
        scripts_html = "".join(f"<script>{sc}</script>" for sc in self._inline_scripts)
        css_extra = ""
        if self.body_bg and "var(" not in self.body_bg.lower():
            css_extra += f"body{{background:{self.body_bg};padding:4px;}}"
        css_extra += _sanitize_style_block("".join(self._style_buf))
        style_tag = f"<style>{css_extra}</style>" if css_extra else ""
        html_out = (
            f"<html><head><title>{html_mod.escape(title)}</title>{style_tag}</head>"
            f"<body>{body}<a href=\"chrome://newtab\">ホームへ戻る</a>{scripts_html}</body></html>"
        )
        return title, html_out


class _DDGResultParser(html.parser.HTMLParser):
    """Lightweight parser for DuckDuckGo HTML search results (zero API key needed)."""

    def __init__(self, max_results: int = 6) -> None:
        super().__init__(convert_charrefs=True)
        self.max_results = max_results
        self.results: list[tuple[str, str]] = []
        self._in_res = False
        self._href = ""
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            ad = {k.lower(): (v or "") for k, v in attrs}
            cls = ad.get("class", "")
            if "result__a" in cls or "result-link" in cls:
                self._in_res = True
                href = ad.get("href", "")
                if "uddg=" in href:
                    qs = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
                    if qs.get("uddg"):
                        href = qs["uddg"][0]
                self._href = href
                self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._in_res:
            title = re.sub(r"\s+", " ", "".join(self._buf)).strip()
            if title and self._href.startswith(("http://", "https://")) and len(self.results) < self.max_results:
                self.results.append((title[:48], self._href))
            self._in_res = False

    def handle_data(self, data: str) -> None:
        if self._in_res:
            self._buf.append(data)


class CompactHTMLFetcher:
    """
    Zero-Chromium, pure-stdlib external web fetcher for Scratch-First mode (`CLD_KIND = 3`).
    Fetches ONLY the raw network bytes Scratch cannot access, trims to compact HTML5,
    and hands parsing/CSS layout/JS execution/rendering off to Scratch itself!
    """

    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    WIKI_USER_AGENT = "ScratchChrome/2.0 (https://github.com/hotate-pro/ScratchChromeBrowser)"

    def __init__(self, cache_ttl: float = 30.0, max_cache: int = 32) -> None:
        self._cache_ttl = cache_ttl
        self._max_cache = max_cache
        self._cache: dict[tuple[str, int], tuple[float, tuple[str, str, str, str]]] = {}
        self._cache_lock = threading.Lock()

    def fetch_compact_html_with_raw(
        self,
        query_or_url: str,
        max_chars: int = 18000,
        search_engine: str = "google",
    ) -> tuple[str, str, str, str]:
        """Returns `(resolved_url, title, compact_html, raw_html)` with 30s in-memory cache."""
        raw = (query_or_url or "").strip()
        if not raw:
            empty_h = "<html><head><title>新しいタブ</title></head><body><h1>新しいタブ</h1></body></html>"
            return "chrome://newtab", "新しいタブ", empty_h, empty_h
        cache_key = (raw, max_chars, search_engine)
        now = time.monotonic()
        with self._cache_lock:
            hit = self._cache.get(cache_key)
            if hit and now - hit[0] < self._cache_ttl:
                return hit[1]
        res = self._fetch_uncached(raw, max_chars=max_chars, search_engine=search_engine)
        if res[1] not in ("取得エラー", "検索エラー"):
            with self._cache_lock:
                self._cache[cache_key] = (now, res)
                if len(self._cache) > self._max_cache:
                    oldest = min(self._cache, key=lambda k: self._cache[k][0])
                    self._cache.pop(oldest, None)
        return res

    def fetch_compact_html(
        self,
        query_or_url: str,
        max_chars: int = 18000,
        search_engine: str = "google",
    ) -> tuple[str, str, str]:
        """Returns `(resolved_url, title, compact_html)` with 30s in-memory cache."""
        final_url, title, compact_html, _ = self.fetch_compact_html_with_raw(
            query_or_url, max_chars=max_chars, search_engine=search_engine
        )
        return final_url, title, compact_html

    def _search_web_results(self, query: str, ctx: ssl.SSLContext, max_results: int = 8) -> list[tuple[str, str]]:
        """Query DuckDuckGo HTML -> DuckDuckGo Lite -> Japanese Wikipedia OpenSearch API."""
        q_enc = urllib.parse.quote(query)
        headers = {
            "User-Agent": self.USER_AGENT,
            "Accept-Language": "ja,en;q=0.9",
        }
        # 1. DuckDuckGo HTML
        for ddg_url in (
            f"https://html.duckduckgo.com/html/?q={q_enc}",
            f"https://lite.duckduckgo.com/lite/?q={q_enc}",
        ):
            try:
                req = urllib.request.Request(ddg_url, headers=headers)
                with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                    text = resp.read(300_000).decode("utf-8", errors="replace")
                ddg = _DDGResultParser(max_results=max_results)
                ddg.feed(text)
                if ddg.results:
                    return ddg.results
            except Exception:
                continue
        # 2. Japanese Wikipedia OpenSearch API fallback (datacenter-friendly, zero CAPTCHA)
        try:
            wiki_url = f"https://ja.wikipedia.org/w/api.php?action=opensearch&search={q_enc}&limit={max_results}&format=json"
            req = urllib.request.Request(wiki_url, headers={"User-Agent": self.WIKI_USER_AGENT})
            with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                data = json.loads(resp.read(150_000).decode("utf-8", errors="replace"))
            if isinstance(data, list) and len(data) >= 4:
                titles, urls = data[1], data[3]
                out = [(str(t)[:48], str(u)) for t, u in zip(titles, urls) if str(u).startswith(("http://", "https://"))]
                if out:
                    return out[:max_results]
        except Exception:
            pass
        return []

    def _fetch_uncached(
        self,
        raw: str,
        max_chars: int = 18000,
        search_engine: str = "google",
    ) -> tuple[str, str, str, str]:
        raw = (raw or "").strip()
        if raw.startswith(("MHTML_FB1", "MHTML_V")):
            hint_html = (
                "<html><head><title>MHTML読込案内</title></head>"
                "<body><h1>MHTML データです</h1>"
                "<p>アドレスバーではなく、MHTMLインポートボタン（chrome://mhtml）から読み込んでください。</p>"
                "<a href=\"chrome://newtab\">ホームへ戻る</a></body></html>"
            )
            return "chrome://mhtml", "MHTML読込案内", hint_html, hint_html

        is_url = True
        if raw.lower().startswith("search://"):
            raw = urllib.parse.unquote(raw[9:]).strip()
            is_url = False
        else:
            is_url = raw.startswith(("http://", "https://")) or ("." in raw and " " not in raw and "\u3000" not in raw)

        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()

        # Route search keywords directly to the configured real search engine (Yahoo! JAPAN / Google)
        if not is_url:
            q_enc = urllib.parse.quote(raw)
            if (search_engine or "").strip().lower() == "yahoo":
                url = f"https://search.yahoo.co.jp/search?p={q_enc}"
            else:
                url = f"https://www.google.com/search?hl=ja&q={q_enc}"
        else:
            url = raw if raw.startswith(("http://", "https://")) else "https://" + raw
            # Percent-encode any unescaped Japanese/space chars in URL query/path
            p_u = urllib.parse.urlsplit(url)
            url = urllib.parse.urlunsplit((
                p_u.scheme,
                p_u.netloc,
                urllib.parse.quote(p_u.path, safe="/:@!$&'()*+,;=-._~%"),
                urllib.parse.quote(p_u.query, safe="=&/:@!$()*+,;?-._~%"),
                urllib.parse.quote(p_u.fragment, safe="/:@!$&'()*+,;=-._~%"),
            ))
        try:
            def _fetch_decoded(target_url: str) -> tuple[str, str]:
                import gzip as _gzip
                import zlib as _zlib
                ua_list = (
                    (self.WIKI_USER_AGENT,)
                    if "wikipedia.org" in target_url.lower()
                    else (
                        self.USER_AGENT,
                        "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
                    )
                )
                last_err: Exception | None = None
                for ua_try in ua_list:
                    try:
                        r = urllib.request.Request(
                            target_url,
                            headers={
                                "User-Agent": ua_try,
                                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                                "Accept-Language": "ja,en-US;q=0.9,en;q=0.8,ko;q=0.6,zh-CN;q=0.6",
                                "Accept-Encoding": "gzip, deflate",
                            },
                        )
                        with urllib.request.urlopen(r, timeout=10, context=ctx) as resp:
                            ct = (resp.headers.get("Content-Type") or "").lower()
                            ce = (resp.headers.get("Content-Encoding") or "").lower()
                            rb = resp.read(500_000)
                            furl = resp.geturl() or target_url
                        if ce == "gzip":
                            rb = _gzip.decompress(rb)
                        elif ce == "deflate":
                            try:
                                rb = _zlib.decompress(rb)
                            except Exception:
                                rb = _zlib.decompress(rb, -_zlib.MAX_WBITS)
                        break
                    except urllib.error.HTTPError as he:
                        last_err = he
                        if he.code in (403, 406) and ua_try != ua_list[-1]:
                            continue
                        raise
                else:
                    if last_err:
                        raise last_err
                    rb, ct, furl = b"", "", target_url
                m_hdr = re.search(r"charset=([^\s;]+)", ct)
                enc_cand = m_hdr.group(1).strip().strip("\"'") if m_hdr else ""
                if not enc_cand:
                    head_ascii = rb[:4096].decode("latin-1", errors="ignore")
                    m_meta = re.search(r"charset\s*=\s*['\"]?([a-zA-Z0-9_\-]+)", head_ascii, flags=re.I)
                    if m_meta:
                        enc_cand = m_meta.group(1).strip()
                norm = enc_cand.lower()
                if norm in ("shift_jis", "shift-jis", "sjis", "x-sjis", "ms932", "windows-31j"):
                    enc_cand = "cp932"
                if enc_cand:
                    try:
                        return furl, rb.decode(enc_cand, errors="replace")
                    except LookupError:
                        pass
                for trial in ("utf-8", "cp932", "euc_jp"):
                    try:
                        return furl, rb.decode(trial)
                    except UnicodeDecodeError:
                        continue
                return furl, rb.decode("utf-8", errors="replace")

            final_url, html_text = _fetch_decoded(url)

            # Smart main-content extraction for heavy modern sites (GitHub, Wikipedia, news, blogs)
            parse_source = html_text
            if not re.search(r'<frame[^>]+src=', html_text, flags=re.I):
                parse_source = _extract_main_html(html_text)

            max_images = int(os.environ.get("MAX_IMAGES", "24"))
            img_cb = lambda iurl, mw=16, mh=12: _fetch_image_data_px(iurl, ctx, self.USER_AGENT, max_w=mw, max_h=mh)
            parser = _CompactHTMLParser(final_url, max_chars=max_chars, max_images=max_images, image_fetcher=img_cb)
            parser.feed(parse_source)
            title, compact = parser.build()

            # Fetch up to 3 external CSS stylesheets in parallel and inject normalized rules
            ext_css_list = _fetch_external_css(html_text, final_url, ctx, self.USER_AGENT, max_files=3)
            inline_css_list = re.findall(r"<style\b[^>]*>(.*?)</style>", html_text, flags=re.S | re.I)
            css_cascade = _CSSCascadeEngine(ext_css_list + inline_css_list)
            compact_css = css_cascade.build_compact_css(max_chars=1600)

            # Retry on full raw HTML (including <noscript> text) if extracted visible text is nearly empty
            if _visible_text_len(compact.replace("ホームへ戻る", "")) < 40 and parse_source != html_text:
                raw_fallback = re.sub(r"</?noscript\b[^>]*>", " ", html_text, flags=re.I)
                parser_fb = _CompactHTMLParser(final_url, max_chars=max_chars, max_images=max_images, image_fetcher=img_cb)
                parser_fb.feed(raw_fallback)
                fb_title, fb_compact = parser_fb.build()
                if _visible_text_len(fb_compact.replace("ホームへ戻る", "")) > _visible_text_len(compact.replace("ホームへ戻る", "")):
                    title, compact, parser = fb_title, fb_compact, parser_fb

            # Universal structured fallback: Next.js __NEXT_DATA__, JSON-LD, OpenGraph/Twitter
            if _visible_text_len(compact.replace("ホームへ戻る", "")) < 45:
                struct_html = _extract_structured_fallback_html(html_text, final_url)
                if struct_html and _visible_text_len(struct_html) > _visible_text_len(compact.replace("ホームへ戻る", "")):
                    compact = struct_html[:max_chars]

            # Merge normalized external/root CSS into compact HTML <style>
            if compact_css and "<style>" in compact and len(compact) + len(compact_css) < max_chars + 1200:
                compact = compact.replace("<style>", f"<style>{compact_css}", 1)
            elif compact_css and "</head>" in compact and len(compact) + len(compact_css) < max_chars + 1200:
                compact = compact.replace("</head>", f"<style>{compact_css}</style></head>", 1)

            # Support classic <frameset> / <frame src="..."> pages with real 2-column Flex layout!
            frame_srcs = re.findall(r'<frame[^>]+src=["\']?([^"\'\s>]+)["\']?', html_text, flags=re.I)
            if frame_srcs and (len(parser._out) <= 2 or "表示できるテキストがありませんでした" in compact):
                if len(frame_srcs) >= 2:
                    left_url = urllib.parse.urljoin(final_url, frame_srcs[0])
                    right_url = urllib.parse.urljoin(final_url, frame_srcs[1])

                    def _load_left() -> tuple[str, str]:
                        l_html, l_bg = "", "#f0f0ff"
                        try:
                            lu, lraw = _fetch_decoded(left_url)
                            lp = _CompactHTMLParser(lu, max_chars=900, max_images=0)
                            lp.feed(lraw)
                            lp._flush_block()
                            l_html = "".join(lp._out)
                            if lp.body_bg:
                                l_bg = lp.body_bg
                        except Exception:
                            pass
                        return l_html, l_bg

                    def _load_right() -> tuple[str, str]:
                        r_html, r_bg = "", "#ffffff"
                        try:
                            ru, rraw = _fetch_decoded(right_url)
                            rp_p = _CompactHTMLParser(ru, max_chars=max(1600, max_chars - 1120), max_images=1, image_fetcher=img_cb)
                            rp_p.feed(rraw)
                            rp_p._flush_block()
                            r_html = "".join(rp_p._out)
                            if rp_p.body_bg:
                                r_bg = rp_p.body_bg
                        except Exception:
                            pass
                        return r_html, r_bg

                    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as fp_pool:
                        fl = fp_pool.submit(_load_left)
                        fr = fp_pool.submit(_load_right)
                        left_html, left_bg = fl.result()
                        right_html, right_bg = fr.result()
                    if left_html or right_html:
                        compact = (
                            f"<html><head><title>{html_mod.escape(title)}</title>"
                            f"<style>body{{background:#f8fafc;padding:2px;}}</style></head>"
                            f"<body><div style=\"display:flex;gap:6px;\">"
                            f"<div style=\"background:{left_bg};border:1px solid #d0d7e4;border-radius:4px;padding:4px;\">{left_html}</div>"
                            f"<div style=\"background:{right_bg};border:1px solid #d0d7e4;border-radius:4px;padding:6px;\">{right_html}</div>"
                            f"</div></body></html>"
                        )
                else:
                    furl = urllib.parse.urljoin(final_url, frame_srcs[0])
                    try:
                        fu, fhtml = _fetch_decoded(furl)
                        fp = _CompactHTMLParser(fu, max_chars=max_chars, max_images=1, image_fetcher=img_cb)
                        fp.feed(fhtml)
                        _, compact = fp.build()
                    except Exception:
                        pass
            return final_url, title, compact, html_text
        except Exception as exc:
            err_html = (
                f"<html><head><title>取得エラー</title></head>"
                f"<body><h1>ページを取得できませんでした</h1><p>{html_mod.escape(url[:80])}</p>"
                f"<p>{html_mod.escape(str(exc)[:120])}</p>"
                f"<a href=\"chrome://newtab\">新しいタブへ戻る</a></body></html>"
            )
            return url, "取得エラー", err_html, ""

    def fetch_raw_text(self, url: str, max_chars: int = 900) -> tuple[int, str]:
        """Proxy an external JS fetch(url) request and return compact `(status, body_text)`."""
        target = (url or "").strip()
        if not target.startswith(("http://", "https://")):
            target = "https://" + target
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()
        try:
            req = urllib.request.Request(target, headers={"User-Agent": self.USER_AGENT, "Accept-Language": "ja,en;q=0.8"})
            with urllib.request.urlopen(req, timeout=10, context=ctx) as resp:
                status = getattr(resp, "status", 200)
                ctype = (resp.headers.get("Content-Type") or "").lower()
                raw = resp.read(200_000)
            m = re.search(r"charset=([^\s;]+)", ctype)
            enc = m.group(1).strip().strip("\"'") if m else "utf-8"
            text = raw.decode(enc, errors="replace")
            if "html" in ctype:
                text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
                text = re.sub(r"<[^>]+>", " ", text)
            elif "json" in ctype:
                try:
                    text = json.dumps(json.loads(text), ensure_ascii=False, separators=(",", ":"))
                except Exception:
                    pass
            text = re.sub(r"\s+", " ", text).strip()
            return status, text[:max_chars]
        except Exception as exc:
            return 0, f"ERROR: {exc}"[:max_chars]


_STATIC_GET_PATHS = frozenset({
    "/",
    "/play",
    "/health",
    "/scaffolding-min.js",
    "/dist/ScratchChrome.sb3",
    "/mhtml_converter.html",
    "/favicon.ico",
    "/newtab",
    "/corp-demo",
    "/test-suite",
})


def start_healthcheck_server(
    port: int,
    info_getter: Callable[[], dict[str, Any]],
    pool_getter: Callable[[], Any] | None = None,
    on_play_activity: Callable[[], None] | None = None,
) -> socketserver.ThreadingTCPServer:
    """
    HTTP server on 0.0.0.0:$PORT so opening the server URL directly opens `/play`,
    `/health` returns 200 OK JSON for PaaS (belmo.io / Render), and `/api/cloud/*`
    runs lazily with < 40 MB startup RAM!
    """
    state: dict[str, Any] = {"pool": None, "mgr": None}
    init_lock = threading.Lock()

    def _ensure_web_pool():
        with init_lock:
            if pool_getter is not None:
                p = pool_getter()
                if p is not state["pool"]:
                    state["pool"] = p
                    state["mgr"] = HTTPCloudManager(p)
                return state["pool"], state["mgr"]
            if state["pool"] is None:
                p = None
                try:
                    from chromium_server import ChromiumPool as _CPool
                    cp = _CPool(http_port=0)
                    cp.start()
                    p = cp
                    print(f"[web] Started Real ChromiumPool ({cp.bin}) for /play!", flush=True)
                except Exception as exc:
                    print(f"[web] Real ChromiumPool unavailable ({exc}); falling back to LiteBrowserPool", flush=True)
                    p = LiteBrowserPool(http_port=0)
                state["pool"] = p
                state["mgr"] = HTTPCloudManager(p)
            return state["pool"], state["mgr"]

    class PlayAndHealthHandler(http.server.BaseHTTPRequestHandler):
        def _send(self, code: int, ctype: str, data: bytes, hdrs: list[tuple[str, str]] | None = None) -> None:
            try:
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                for k, v in (hdrs or []):
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                if data:
                    self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def _dispatch(self, method: str) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/health" and method == "GET":
                self._send(200, "application/json; charset=utf-8", json.dumps(info_getter(), ensure_ascii=False).encode("utf-8"))
                return
            is_static = (
                method == "OPTIONS"
                or (
                    method == "GET"
                    and (parsed.path in _STATIC_GET_PATHS or parsed.path.startswith("/builtin/"))
                )
            )
            if is_static:
                code, ctype, data, hdrs = dispatch_http(None, None, method, parsed.path, parsed.query, b"", ws_port=0, ws_server=None)
                self._send(code, ctype, data, hdrs)
                return
            if on_play_activity is not None and parsed.path in ("/api/cloud/tx", "/api/cloud/poll"):
                on_play_activity()
            pool, mgr = _ensure_web_pool()
            length = int(self.headers.get("Content-Length") or "0")
            body = self.rfile.read(length) if length > 0 else b""
            code, ctype, data, hdrs = dispatch_http(pool, mgr, method, parsed.path, parsed.query, body, ws_port=0, ws_server=None)
            self._send(code, ctype, data, hdrs)

        def do_OPTIONS(self) -> None:
            self._dispatch("OPTIONS")

        def do_GET(self) -> None:
            self._dispatch("GET")

        def do_POST(self) -> None:
            self._dispatch("POST")

        def log_message(self, format: str, *args: Any) -> None:
            pass

    class ReuseServer(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    srv = ReuseServer(("0.0.0.0", port), PlayAndHealthHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"[web] Live player (/) + healthcheck (/health) listening on 0.0.0.0:{port}/")
    return srv


COMPLEX_SPA_DOMAINS = (
    "youtube.com", "youtu.be", "m.youtube.com",
    "yahoo.co.jp", "www.yahoo.co.jp", "search.yahoo.co.jp",
    "google.com", "www.google.com", "google.co.jp", "www.google.co.jp",
    "x.com", "twitter.com", "instagram.com", "tiktok.com",
    "twitch.tv", "open.spotify.com", "discord.com", "notion.so",
    "figma.com", "canva.com", "scratch.mit.edu", "turbowarp.org",
    "nicovideo.jp", "bilibili.com", "pixiv.net",
    "amazon.co.jp", "rakuten.co.jp", "note.com", "qiita.com", "zenn.dev",
    "chatgpt.com", "claude.ai", "maps.google.",
)


def is_complex_spa_url(url: str) -> bool:
    u = (url or "").strip().lower()
    if not u:
        return False
    if u.startswith(("search://", "chrome://")):
        return False
    parsed = urllib.parse.urlparse(u if u.startswith(("http://", "https://")) else "https://" + u)
    host = (parsed.hostname or "").lower()
    if not host:
        return False
    return any(host == d or host.endswith("." + d) or d in host for d in COMPLEX_SPA_DOMAINS)


def is_js_spa_shell(raw_html: str, compact_html: str) -> bool:
    """Detect JS-only SPA shells & heavy external JS library bundles (React/Vue/Three/Chart/D3/etc.)."""
    low_raw = (raw_html or "").lower()
    if "<script" not in low_raw:
        return False
    markers = (
        "<ytd-app", 'id="root"', "id='root'", 'id="app"', "id='app'",
        'id="__next"', 'id="__nuxt"', 'type="module"', "type='module'",
        "enable javascript", "javascriptを有効",
        "javascript is required", "need to enable javascript",
    )
    heavy_libs = (
        "react.production", "react-dom", "vue.global", "vue.runtime",
        "three.min.js", "three.module", "chart.js", "chart.umd",
        "d3.min.js", "pixi.min.js", "gsap.min.js", "svelte", "angular",
    )
    has_marker = any(m in low_raw for m in markers)
    has_heavy_lib = any(lib in low_raw for lib in heavy_libs)
    plain = re.sub(r"<[^>]+>", " ", compact_html or "")
    plain = re.sub(r"\s+", " ", plain).replace("ホームへ戻る", "").strip()
    if "表示できるテキストがありませんでした" in (compact_html or ""):
        return True
    if has_heavy_lib and len(plain) < 420:
        return True
    if has_marker and len(plain) < 220:
        return True
    if len(plain) < 60 and len(raw_html or "") > 4000:
        return True
    return False


class ScratchAttachBridge:
    """
    Drives ScratchChrome over any 256-digit-safe `ScratchAttachCloudAdapter`.

    Render Modes:
      - `auto` (default, Auto-Hybrid!):
          * Normal sites (Google, Search, Abe Hiroshi, Wikipedia, GitHub, blogs, forms)
            -> Scratch-First `dom` mode (`CLD_KIND = 3`, ZERO Chromium RAM < 40 MB!)
          * Complex JS/SPA sites (YouTube, X, Discord, TikTok, etc. or detected SPA shells)
            -> Lazy-started 512MB-optimized Chromium V8 (`CLD_KIND = 2` Display-List)
            with automatic idle shutdown to reclaim RAM on belmo.io!
      - `dom`: Always Scratch-First raw HTML (zero Chromium).
      - `dl` / `fb`: Always Headless Chromium Blink Display-List / RLE bitmap streaming.
    """

    def __init__(
        self,
        pool: ChromiumPool | None,
        transport: Any,
        render_mode: str = "auto",
        raster_step: int = 2,
        ack_timeout: float = 0.45,
        max_dom_chars: int = 12000,
        v8_idle_seconds: float = 120.0,
        reconnect_fn: Callable[[], Any] | None = None,
        shared_pool_getter: Callable[[], Any] | None = None,
        shared_pool_reaper: Callable[[float], bool] | None = None,
        bookmarks: FirebaseBookmarkStore | None = None,
        inter_user_delay: float | None = None,
    ) -> None:
        self.pool = pool
        self.transport = transport
        self.reconnect_fn = reconnect_fn
        self._shared_pool_getter = shared_pool_getter
        self._shared_pool_reaper = shared_pool_reaper
        self.bookmarks = bookmarks or FirebaseBookmarkStore()
        self.search_engine = "google"
        self.render_mode = render_mode
        self.raster_step = raster_step
        self.ack_timeout = ack_timeout
        self.max_dom_chars = max_dom_chars
        self.v8_idle_seconds = v8_idle_seconds
        is_official = bool(getattr(transport, "is_official_scratch", False))
        if inter_user_delay is None:
            self.inter_user_delay = float(os.environ.get("INTER_USER_DELAY_SEC", "0.65" if is_official else "0.15"))
        else:
            self.inter_user_delay = max(0.0, float(inter_user_delay))
        if pool is not None:
            self.chars = pool.chars
            self.char_idx = pool.char_idx
        else:
            self.chars, self.char_idx = _load_char_map()
        self.fetcher = CompactHTMLFetcher()
        self.reasm = CommandReassembler(self.chars)
        self.frame_id = 0
        self.last_cmd = ""
        self.last_cmd_at = 0.0
        self.frames_sent = 0
        self._ack_val = -1
        self._ack_event = threading.Event()
        self._tx_cancel = threading.Event()
        self._cmd_lock = threading.Lock()
        self._send_lock = threading.Lock()
        self._rx_lock = threading.Lock()
        self._pool_lock = threading.Lock()
        self._reconnect_lock = threading.Lock()
        self._event_reconnect_lock = threading.Lock()
        self._event_reconnect_guard = threading.Lock()
        self._last_event_reconnect_at = 0.0
        self._active_v8 = render_mode in ("dl", "fb")
        self._v8_last_used = 0.0
        self._stop_event = threading.Event()
        # Fair multi-user FIFO queue with per-user coalescing & inter-user anti-spam spacing
        self._cmd_queue: collections.deque[tuple[str, str]] = collections.deque()
        self._cmd_cond = threading.Condition()
        self._current_tx_user = ""
        self._last_served_user = ""
        self._pending_req_user = ""
        threading.Thread(target=self._cmd_queue_worker, name="scratchchrome-fifo-worker", daemon=True).start()
        if render_mode == "auto":
            threading.Thread(target=self._v8_idle_reaper, daemon=True).start()
        if reconnect_fn is not None:
            threading.Thread(target=self._cloud_heartbeat_loop, daemon=True).start()

    def _announce_ping(self, reason: str, *, blocking: bool = True) -> bool:
        """Force a fresh cloud event with PING=3 -> PING=2.

        Writing 2 when the cloud variable is already 2 may not produce a new
        event for Scratch clients that are still waiting at PING=0.
        """
        acquired = self._send_lock.acquire(blocking=blocking)
        if not acquired:
            return False
        try:
            transport = self.transport
            transport.set_var("PING", "3")
            time.sleep(PING_TOGGLE_DELAY)
            transport.set_var("PING", "2")
            print(f"[scratchattach] PING re-announced ({reason}).", flush=True)
            return True
        finally:
            self._send_lock.release()

    def _reconnect_cloud(self, cause: str) -> bool:
        """Reconnect the cloud transport with bounded backoff, then wake Scratch clients."""
        if self.reconnect_fn is None:
            return False
        if not self._reconnect_lock.acquire(blocking=False):
            return False

        retry_delays = (5.0, 15.0, 30.0, 60.0)
        try:
            for attempt, delay in enumerate(retry_delays, 1):
                if self._stop_event.wait(timeout=delay):
                    return False
                candidate = None
                try:
                    old_transport = self.transport
                    try:
                        old_transport.close()
                    except Exception:
                        pass

                    candidate = self.reconnect_fn()
                    # Publish the replacement before starting its event thread so
                    # an immediate ACK callback cannot write through the stale socket.
                    self.transport = candidate
                    candidate.on_set(self._handle_var_update)
                    self._announce_ping(f"transport reconnect #{attempt}")
                    print(f"[scratchattach] Cloud transport reconnected after: {cause}", flush=True)
                    return True
                except Exception as reconnect_error:
                    if candidate is not None:
                        try:
                            candidate.close()
                        except Exception:
                            pass
                    print(
                        f"[scratchattach] Cloud reconnect attempt {attempt}/{len(retry_delays)} failed "
                        f"({reconnect_error}); next retry in {int(delay)}s.",
                        flush=True,
                    )
            print("[scratchattach] Cloud reconnect retries exhausted; heartbeat will retry.", flush=True)
            return False
        finally:
            self._reconnect_lock.release()

    def _cloud_heartbeat_loop(self) -> None:
        """Re-announce PING regularly and recover a dead cloud write connection."""
        while not self._stop_event.wait(timeout=PING_REANNOUNCE_INTERVAL):
            try:
                self._announce_ping("heartbeat", blocking=False)
            except Exception as exc:
                print(f"[scratchattach] Heartbeat failed ({exc}); attempting reconnect...", flush=True)
                self._reconnect_cloud(str(exc))

    def _ensure_v8_pool(self) -> ChromiumPool | None:
        with self._pool_lock:
            self._v8_last_used = time.monotonic()
            if self._shared_pool_getter is not None:
                p = self._shared_pool_getter()
                if isinstance(p, ChromiumPool):
                    self.pool = p
                    return p
                self.pool = None
                return None
            if self.pool is not None:
                return self.pool
            try:
                print("[Auto-Hybrid] Complex SPA detected -> launching lazy 512MB-optimized Chromium (V8)...")
                p = ChromiumPool(http_port=0)
                p.start()
                self.pool = p
                return p
            except Exception as exc:
                print(f"[Auto-Hybrid] Chromium unavailable ({exc}); staying in Scratch-First dom mode.")
                return None

    def _stop_v8_pool(self) -> None:
        with self._pool_lock:
            if self.render_mode != "auto":
                return
            if self._shared_pool_reaper is not None:
                if self._shared_pool_reaper(self.v8_idle_seconds):
                    self.pool = None
                    self._active_v8 = False
                return
            if self.pool is not None:
                print("[Auto-Hybrid] Reclaiming RAM: shutting down idle Chromium (V8)...")
                try:
                    self.pool.stop()
                except Exception:
                    pass
                self.pool = None
                self._active_v8 = False

    def _v8_idle_reaper(self) -> None:
        while not self._stop_event.wait(timeout=15.0):
            if self.pool is not None and self.v8_idle_seconds > 0:
                if time.monotonic() - self._v8_last_used > self.v8_idle_seconds:
                    self._stop_v8_pool()

    def close(self) -> None:
        self._stop_event.set()
        with self._cmd_cond:
            self._cmd_cond.notify_all()
        if self.pool is not None and self.render_mode == "auto":
            self._stop_v8_pool()

    def start(self, push_initial: bool = True) -> None:
        self.transport.on_set(self._handle_var_update)
        self._announce_ping("bridge startup")
        if push_initial and self.render_mode in ("dl", "fb"):
            self.push_current_view()

    def _schedule_event_reconnect_announcement(self) -> None:
        """Debounce CloudEvents reconnect notifications and re-wake the Scratch project."""
        now = time.monotonic()
        with self._event_reconnect_guard:
            if now - self._last_event_reconnect_at < PING_REANNOUNCE_INTERVAL:
                return
            self._last_event_reconnect_at = now
            if not self._event_reconnect_lock.acquire(blocking=False):
                return

        def worker() -> None:
            try:
                # Let scratchattach finish its source_stream reconnect before writing.
                if self._stop_event.wait(timeout=0.5):
                    return
                try:
                    self._announce_ping("event stream reconnect")
                except Exception as exc:
                    print(f"[scratchattach] PING announce after event reconnect failed ({exc}).", flush=True)
                    self._reconnect_cloud(str(exc))
            finally:
                self._event_reconnect_lock.release()

        threading.Thread(target=worker, name="scratchchrome-cloud-reannounce", daemon=True).start()

    def _is_coalescible_cmd(self, cmd: str) -> bool:
        return cmd.startswith(("NAV:", "CLICK:", "SCROLL:", "SCROLLTO:", "BACK", "FWD", "RELOAD"))

    def _enqueue_cmd(self, user: str, cmd: str) -> None:
        u = str(user or "").strip()
        coalescible = self._is_coalescible_cmd(cmd)
        with self._cmd_cond:
            # Cancel ONLY an in-flight frame belonging to the SAME user — never cancel another user!
            if u and coalescible and self._current_tx_user == u:
                self._tx_cancel.set()
            # Replace any queued stale command for the SAME user in place to preserve FIFO order across users
            if u and coalescible:
                for idx, (qu, qcmd) in enumerate(self._cmd_queue):
                    if qu == u and self._is_coalescible_cmd(qcmd):
                        self._cmd_queue[idx] = (u, cmd)
                        self._cmd_cond.notify()
                        return
            self._cmd_queue.append((u, cmd))
            self._cmd_cond.notify()

    def _cmd_queue_worker(self) -> None:
        while not self._stop_event.is_set():
            with self._cmd_cond:
                while not self._cmd_queue and not self._stop_event.is_set():
                    self._cmd_cond.wait(timeout=0.5)
                if self._stop_event.is_set():
                    return
                user, cmd = self._cmd_queue.popleft()
                prev_user = self._last_served_user
                self._current_tx_user = user
            try:
                if prev_user and user and user != prev_user and self.inter_user_delay > 0:
                    print(
                        f"[FIFO] Inter-user spacing {self.inter_user_delay:.2f}s ({prev_user} -> {user})",
                        flush=True,
                    )
                    if self._stop_event.wait(timeout=self.inter_user_delay):
                        return
                self._run_cmd_and_push(cmd)
            finally:
                with self._cmd_cond:
                    if user:
                        self._last_served_user = user
                    self._current_tx_user = ""

    def queue_len(self) -> int:
        with self._cmd_cond:
            return len(self._cmd_queue)

    def _handle_var_update(self, name: str, value: str, user: str = "") -> None:
        clean = normalize_var_name(name)
        sval = str(value).strip()
        u = str(user or "").strip()
        with self._rx_lock:
            if clean == "_CLOUD_RECONNECTED":
                # Do not block scratchattach's event-reader thread or spawn an
                # unbounded number of PING writers during repeated disconnects.
                self._schedule_event_reconnect_announcement()
            elif clean == "ACK":
                try:
                    self._ack_val = int(float(sval))
                    print(f"[scratchattach] ACK accepted by bridge: {self._ack_val}", flush=True)
                    self._ack_event.set()
                except ValueError:
                    print(f"[scratchattach] ACK ignored (non-numeric): {sval[:80]!r}", flush=True)
            elif clean == "REQ":
                self._pending_req_user = u
                self.reasm.push_req(sval)
            elif clean == "REQ_SEQ":
                cmd, needs_ack, seq_int = self.reasm.push_req_seq(sval)
                eff_user = u or self._pending_req_user
                if needs_ack and seq_int > 0:
                    try:
                        self.transport.set_var("ACK", str(seq_int))
                    except Exception as exc:
                        print(f"[scratchattach] ACK send error ({exc})", flush=True)
                if cmd:
                    print(f"[scratchattach] RX complete ({clean}={sval}, user={eff_user or '-'}): {cmd[:80]}", flush=True)
                    self._enqueue_cmd(eff_user, cmd)

    def _send_envelope(self, kind: int, env_digits: str, label: str = "") -> dict[str, Any]:
        chunks = [env_digits[i : i + BURST_PAYLOAD_DIGITS] for i in range(0, len(env_digits), BURST_PAYLOAD_DIGITS)]
        if not chunks:
            chunks = [""]
        if len(chunks) > 99:
            chunks = chunks[:99]
        total_bursts = len(chunks)

        is_official = bool(getattr(self.transport, "is_official_scratch", False))
        consecutive_timeouts = 0
        aborted = False

        with self._send_lock:
            self._tx_cancel.clear()
            self.frame_id = (self.frame_id % 899) + 1
            for bidx, burst_payload in enumerate(chunks, 1):
                if self._tx_cancel.is_set() or self._stop_event.is_set():
                    aborted = True
                    print(f"[scratchattach] Aborting frame #{self.frame_id} at burst {bidx}/{total_bursts} (superseded by new command).", flush=True)
                    break
                seq = self.frame_id * 100000 + kind * 10000 + bidx * 100 + total_bursts
                data_batch: dict[str, str] = {}
                for ci, ch_name in enumerate(DATA_CHANNELS):
                    start = ci * CHUNK_PAYLOAD_DIGITS
                    part = burst_payload[start : start + CHUNK_PAYLOAD_DIGITS]
                    data_batch[ch_name] = "1" + part
                full_batch = dict(data_batch)
                full_batch["SEQ"] = str(seq)

                max_attempts = 2 if bidx < total_bursts else 1
                got_ack = (bidx >= total_bursts)
                for attempt in range(max_attempts):
                    if self._tx_cancel.is_set() or self._stop_event.is_set():
                        aborted = True
                        break
                    self._ack_event.clear()
                    if bidx == 1 and attempt == 0:
                        cloud_type = type(getattr(self.transport, "cloud", self.transport)).__name__
                        print(
                            f"[scratchattach] TX first burst seq={seq} transport={cloud_type} "
                            f"fields={','.join(full_batch.keys())}",
                            flush=True,
                        )
                    if is_official and hasattr(self.transport, "set_vars_batch"):
                        # Send 5 data channels strictly BEFORE SEQ on Official Scratch so Scratch
                        # never triggers cloud_apply_burst before PAL..C5 finish arriving!
                        try:
                            self.transport.set_vars_batch(data_batch, force=(attempt > 0))
                        except TypeError:
                            self.transport.set_vars_batch(data_batch)
                        time.sleep(0.06)
                        self.transport.set_var("SEQ", str(seq))
                    elif hasattr(self.transport, "set_vars_batch"):
                        try:
                            self.transport.set_vars_batch(full_batch, force=(attempt > 0))
                        except TypeError:
                            self.transport.set_vars_batch(full_batch)
                    else:
                        for k, v in full_batch.items():
                            self.transport.set_var(k, v)
                    if bidx >= total_bursts:
                        break
                    deadline = time.monotonic() + self.ack_timeout
                    while self._ack_val != seq and time.monotonic() < deadline:
                        if self._tx_cancel.is_set() or self._stop_event.is_set():
                            aborted = True
                            break
                        self._ack_event.wait(timeout=min(0.04, max(0.0, deadline - time.monotonic())))
                        self._ack_event.clear()
                    if aborted:
                        break
                    if self._ack_val == seq:
                        got_ack = True
                        consecutive_timeouts = 0
                        break
                    if attempt + 1 < max_attempts:
                        print(f"[scratchattach] ACK timeout on burst {bidx}/{total_bursts} (seq={seq}), retrying...", flush=True)
                if aborted:
                    break
                if not got_ack:
                    consecutive_timeouts += 1
                    if consecutive_timeouts >= 3:
                        aborted = True
                        print(f"[scratchattach] Aborting frame #{self.frame_id} after 3 consecutive ACK timeouts (client disconnected/stale).", flush=True)
                        break

        self.frames_sent += 1
        stats = {"kind": kind, "digits": len(env_digits), "bursts": total_bursts, "label": label, "aborted": aborted}
        if not aborted:
            print(f"[scratchattach] Sent frame #{self.frame_id} (kind={kind}, {len(env_digits):,} digits, {total_bursts} bursts) {label}", flush=True)
        return stats

    def build_dom_envelope(self, url: str, title: str, compact_html: str) -> tuple[int, str]:
        # In Scratch-First DOM mode, META carries ONLY the URL so Scratch preserves all local tabs!
        meta_d = encode_char_map_digits(url[:120], self.char_idx, max_chars=120)
        pal_d = "1000"
        body_d = encode_char_map_digits(compact_html, self.char_idx, max_chars=self.max_dom_chars)
        env = f"{len(pal_d):05d}{pal_d}{len(meta_d):05d}{meta_d}{body_d}"
        return 3, env

    def push_dom_url(self, query_or_url: str) -> dict[str, Any]:
        final_url, title, compact_html = self.fetcher.fetch_compact_html(
            query_or_url, max_chars=self.max_dom_chars, search_engine=self.search_engine
        )
        kind, env = self.build_dom_envelope(final_url, title, compact_html)
        stats = self._send_envelope(kind, env, label=f"DOM {title} ({final_url})")
        stats.update({"url": final_url, "title": title, "html_chars": len(compact_html)})
        return stats

    def build_bookmarks_envelope(self) -> tuple[int, str]:
        """Encode Firebase/local bookmark list (`title|url` lines) as `CLD_KIND = 5`."""
        text = self.bookmarks.format_for_scratch(max_items=16)
        pal_d = "1000"
        body_d = encode_char_map_digits(text, self.char_idx, max_chars=1600)
        env = f"{len(pal_d):05d}{pal_d}{0:05d}{body_d}"
        return 5, env

    def push_bookmarks(self) -> dict[str, Any]:
        kind, env = self.build_bookmarks_envelope()
        src = "Firebase" if self.bookmarks.is_firebase_enabled() else "Local"
        return self._send_envelope(kind, env, label=f"BOOKMARKS ({src})")

    def push_fetch_response(self, url: str) -> dict[str, Any]:
        """Proxy JS `fetch(url)` via `CLD_KIND = 4` without touching tabs/URL in Scratch."""
        status, body_text = self.fetcher.fetch_raw_text(url, max_chars=900)
        pal_d = "1000"
        body_d = encode_char_map_digits(body_text, self.char_idx, max_chars=900)
        env = f"{len(pal_d):05d}{pal_d}{0:05d}{body_d}"
        stats = self._send_envelope(4, env, label=f"FETCH HTTP {status} ({url[:48]})")
        stats.update({"status": status, "url": url, "body": body_text})
        return stats

    def _push_v8_nav(self, raw_url: str) -> dict[str, Any] | None:
        p = self._ensure_v8_pool()
        if p is None:
            return None
        target = raw_url.strip()
        if not target.startswith(("http://", "https://", "file://", "data:")):
            target = "https://" + target
        p.execute_command(f"NAV:{target}")
        self._active_v8 = True
        self._v8_last_used = time.monotonic()
        return self.push_current_view(mode_override="dl")

    def _missing_utf8_ratio(self, compact_html: str) -> float:
        """Return fraction of visible non-whitespace chars missing from native `self.char_idx`."""
        plain = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", compact_html or "", flags=re.S | re.I)
        plain = re.sub(r"<[^>]+>", "", plain)
        plain = html_mod.unescape(plain)
        vis = [ch for ch in plain if not ch.isspace()]
        if len(vis) < 12:
            return 0.0
        missing = sum(1 for ch in vis if self.char_idx.get(ch, 0) == 0)
        return missing / len(vis)

    def _resolve_nav_target(self, raw_input: str) -> str:
        raw = (raw_input or "").strip()
        if raw.lower().startswith("search://"):
            q_str = urllib.parse.unquote(raw[9:]).strip()
            q_enc = urllib.parse.quote(q_str)
            return f"https://search.yahoo.co.jp/search?p={q_enc}" if self.search_engine == "yahoo" else f"https://www.google.com/search?hl=ja&q={q_enc}"
        is_url = raw.startswith(("http://", "https://", "file://", "data:")) or ("." in raw and " " not in raw and "\u3000" not in raw)
        if not is_url:
            q_enc = urllib.parse.quote(raw)
            return f"https://search.yahoo.co.jp/search?p={q_enc}" if self.search_engine == "yahoo" else f"https://www.google.com/search?hl=ja&q={q_enc}"
        return raw if raw.startswith(("http://", "https://", "file://", "data:")) else "https://" + raw

    def push_auto_url(self, query_or_url: str) -> dict[str, Any]:
        """Auto-Hybrid router: Scratch-First DOM for normal sites, lazy V8 Chromium for Google/Yahoo/YouTube/SPAs/JS libs."""
        raw = (query_or_url or "").strip()
        if raw.lower().startswith(("v8:", "cr:")):
            target = self._resolve_nav_target(raw.split(":", 1)[1].strip())
            v8_res = self._push_v8_nav(target)
            if v8_res is not None:
                return v8_res
            raw = target
        else:
            raw = self._resolve_nav_target(raw)

        if self.render_mode == "auto" and is_complex_spa_url(raw):
            v8_res = self._push_v8_nav(raw)
            if v8_res is not None:
                return v8_res

        # Try lightweight Scratch-First DOM fetch first (retaining actual raw_html for SPA/JS-lib detection!)
        final_url, title, compact_html, raw_html = self.fetcher.fetch_compact_html_with_raw(
            raw, max_chars=self.max_dom_chars, search_engine=self.search_engine
        )
        if self.render_mode == "auto":
            if is_js_spa_shell(raw_html, compact_html) or self._missing_utf8_ratio(compact_html) > 0.20:
                v8_res = self._push_v8_nav(final_url)
                if v8_res is not None:
                    return v8_res

        self._active_v8 = False
        kind, env = self.build_dom_envelope(final_url, title, compact_html)
        stats = self._send_envelope(kind, env, label=f"DOM {title} ({final_url})")
        stats.update({"url": final_url, "title": title, "html_chars": len(compact_html)})
        return stats

    def _run_cmd_and_push(self, cmd: str) -> None:
        # On datacenter hosts where Official Scratch drops writes (write_verified=False),
        # do not waste RAM or race with a residential Windows bridge.
        if getattr(self.transport, "is_official_scratch", False) and not getattr(self.transport, "write_verified", True):
            return
        with self._cmd_lock:
            try:
                self.last_cmd = cmd[:80]
                self.last_cmd_at = time.time()
                print(f"[scratchattach] CMD: {cmd[:80]}", flush=True)
                if cmd == "HELLO":
                    # Use the same explicit transition as startup and heartbeat.
                    self._announce_ping("HELLO")
                    if self.render_mode in ("dl", "fb") and self.pool is not None:
                        self.push_current_view()
                    elif self.bookmarks.is_firebase_enabled():
                        self.push_bookmarks()
                    return
                if cmd.startswith("SET_ENGINE:"):
                    eng = cmd.split(":", 1)[1].strip().lower()
                    if eng in ("google", "yahoo"):
                        self.search_engine = eng
                        if self.pool is not None:
                            self.pool.execute_command(cmd)
                        print(f"[scratchattach] Search engine set -> {eng}", flush=True)
                    return
                if cmd == "BM_SYNC":
                    self.push_bookmarks()
                    return
                if cmd.startswith("BM_ADD:"):
                    rest = cmd[7:]
                    if "|" in rest:
                        bt, bu = rest.split("|", 1)
                        self.bookmarks.add_bookmark(bu.strip(), bt.strip())
                    else:
                        self.bookmarks.add_bookmark(rest.strip(), rest.strip())
                    self.push_bookmarks()
                    return
                if cmd.startswith("BM_DEL:"):
                    self.bookmarks.delete_bookmark(cmd[7:].strip())
                    self.push_bookmarks()
                    return
                if cmd.startswith("FETCH:"):
                    # JS external network proxy works in ALL modes!
                    self.push_fetch_response(cmd[6:].strip())
                    return
                if self.render_mode == "dom":
                    if cmd.startswith("NAV:"):
                        self.push_dom_url(cmd[4:].strip())
                    return
                if self.render_mode == "auto":
                    if cmd.startswith("NAV:"):
                        self.push_auto_url(cmd[4:].strip())
                        return
                    if self._active_v8:
                        p = self._ensure_v8_pool()
                        if p is not None:
                            self._v8_last_used = time.monotonic()
                            p.execute_command(cmd)
                            self.push_current_view(mode_override="dl")
                    return
                if self.pool is not None:
                    self.pool.execute_command(cmd)
                    self.push_current_view()
            except Exception as exc:
                import traceback
                print(f"[scratchattach] ERROR handling CMD {cmd[:60]!r}: {exc}")
                traceback.print_exc()
                try:
                    err_html = (
                        f"<html><head><title>通信エラー</title></head>"
                        f"<body><h1>処理中にエラーが発生しました</h1>"
                        f"<p>{html_mod.escape(str(exc)[:140])}</p>"
                        f"<a href=\"chrome://newtab\">ホームへ戻る</a></body></html>"
                    )
                    kind, env = self.build_dom_envelope("chrome://error", "通信エラー", err_html)
                    self._send_envelope(kind, env, label="DOM error")
                except Exception:
                    pass

    def push_current_view(self, mode_override: str | None = None) -> dict[str, Any]:
        if self.pool is None:
            raise RuntimeError("push_current_view requires ChromiumPool (dl/fb mode)")
        mode = mode_override or self.render_mode
        is_official = bool(getattr(self.transport, "is_official_scratch", False))
        # Official Scratch uses fast_mode (2px-3px patch step) capped at 13.5k digits (~10-11 bursts)
        # for snappy loads and zero backdrop/warp stalls; TurboWarp uses full 48k ultra-HD!
        max_d = 13500 if is_official else 48000
        kind, env_digits, stats = self.pool.build_burst_payload(
            mode=mode,
            max_digits=max_d,
            raster_step=self.raster_step,
            fast_mode=is_official,
        )
        sent = self._send_envelope(kind, env_digits, label=f"{stats['kind']} ({stats['colors']} colors)")
        stats.update(sent)
        return stats


def main() -> int:
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser(description="ScratchChrome scratchattach Bridge (Scratch-First DOM + Optional Chromium)")
    ap.add_argument("--platform", choices=("turbowarp", "scratch"), default=os.environ.get("SCRATCH_PLATFORM", "turbowarp"))
    ap.add_argument("--project-id", default=os.environ.get("SCRATCH_PROJECT_ID", ""), help="Numeric Scratch / TurboWarp project ID")
    ap.add_argument(
        "--render-mode",
        choices=("auto", "dom", "dl", "fb"),
        default=os.environ.get("RENDER_MODE", "auto"),
        help="auto=Scratch-First + lazy V8 for YouTube/SPAs (default), dom=always Scratch-First, dl/fb=always Chromium",
    )
    ap.add_argument("--max-dom-chars", type=int, default=int(os.environ.get("MAX_DOM_CHARS", "18000")))
    ap.add_argument("--raster-step", type=int, default=2, help="Pixel step for --render-mode fb (2..4)")
    ap.add_argument("--var-delay", type=float, default=None, help="Delay seconds between cloud var sets")
    ap.add_argument("--http-port", type=int, default=8765, help="Internal local HTTP port (dl/fb mode only)")
    ap.add_argument("--initial-url", default=None, help="Optional initial URL (dl/fb mode only)")
    args = ap.parse_args()

    if not args.project_id:
        print("[ERROR] SCRATCH_PROJECT_ID 環境変数または --project-id を指定してください。", flush=True)
        return 1

    started_at = time.monotonic()
    stop_main = threading.Event()
    status_lock = threading.Lock()
    status_state: dict[str, Any] = {
        "scratch_connected": False,
        "scratch_write_verified": False,
        "scratch_error": "",
        "turbowarp_connected": False,
        "turbowarp_error": "",
    }
    primary_holder: dict[str, Any] = {"adapter": None, "bridge": None}
    tw_holder: dict[str, Any] = {"adapter": None, "bridge": None}
    shared_fetcher = CompactHTMLFetcher()
    shared_bookmarks = FirebaseBookmarkStore()

    def _health_info() -> dict[str, Any]:
        pb = primary_holder.get("bridge")
        tb = tw_holder.get("bridge")
        last_cmd = ""
        frames_sent = 0
        if pb is not None:
            frames_sent += int(getattr(pb, "frames_sent", 0))
            if getattr(pb, "last_cmd", ""):
                last_cmd = pb.last_cmd
        if tb is not None:
            frames_sent += int(getattr(tb, "frames_sent", 0))
            if not last_cmd and getattr(tb, "last_cmd", ""):
                last_cmd = tb.last_cmd
        with status_lock:
            sc_ok = bool(status_state["scratch_connected"])
            sc_wv = bool(status_state["scratch_write_verified"])
            sc_err = str(status_state["scratch_error"])
            tw_ok = bool(status_state["turbowarp_connected"])
            tw_err = str(status_state["turbowarp_error"])
        try:
            from chromium_server import find_chromium_binary as _find_cb
            cbin = _find_cb()
        except Exception:
            cbin = ""
        return {
            "ok": True,
            "service": "ScratchChrome scratchattach Bridge",
            "project_id": args.project_id,
            "render_mode": args.render_mode,
            "chromium_available": bool(cbin),
            "chromium_bin": pathlib.Path(cbin).name if cbin else "lite-python",
            "uptime_sec": int(time.monotonic() - started_at),
            "scratch_connected": sc_ok,
            "scratch_write_verified": sc_wv,
            "scratch_error": sc_err,
            "turbowarp_connected": tw_ok,
            "turbowarp_error": tw_err,
            "firebase_enabled": shared_bookmarks.is_firebase_enabled(),
            "last_cmd": last_cmd,
            "frames_sent": frames_sent,
            "queue_len": (
                (pb.queue_len() if pb is not None else 0)
                + (tb.queue_len() if tb is not None else 0)
            ),
            "active_user": (
                getattr(pb, "_current_tx_user", "") if pb is not None else ""
            ),
        }

    shared_pool_lock = threading.Lock()
    shared_pool_state: dict[str, Any] = {
        "pool": None,
        "last_used": 0.0,
        "last_play_active": 0.0,
    }

    def _touch_play_activity() -> None:
        now = time.monotonic()
        shared_pool_state["last_play_active"] = now
        shared_pool_state["last_used"] = now

    def _get_shared_browser_pool() -> ChromiumPool | LiteBrowserPool:
        with shared_pool_lock:
            shared_pool_state["last_used"] = time.monotonic()
            if shared_pool_state["pool"] is None:
                p: ChromiumPool | LiteBrowserPool
                try:
                    cp = ChromiumPool(http_port=0)
                    cp.start()
                    p = cp
                    print(f"[SharedPool] Started single Real ChromiumPool ({pathlib.Path(cp.bin).name}, CDP port {cp.cdp_port})", flush=True)
                except Exception as exc:
                    print(f"[SharedPool] Real ChromiumPool unavailable ({exc}); falling back to LiteBrowserPool", flush=True)
                    p = LiteBrowserPool(http_port=0)
                shared_pool_state["pool"] = p
            return shared_pool_state["pool"]

    def _reap_shared_pool_if_idle(idle_sec: float) -> bool:
        with shared_pool_lock:
            p = shared_pool_state["pool"]
            if p is None:
                return False
            now = time.monotonic()
            if now - shared_pool_state["last_play_active"] <= idle_sec:
                return False
            if now - shared_pool_state["last_used"] <= idle_sec:
                return False
            print("[Auto-Hybrid] Reclaiming RAM: shutting down idle shared Chromium (V8)...", flush=True)
            try:
                p.stop()
            except Exception:
                pass
            shared_pool_state["pool"] = None
            return True

    # Start lightweight healthcheck server FIRST so /play and /health never go down
    health_srv = None
    env_port = os.environ.get("PORT", "").strip()
    if env_port.isdigit():
        health_srv = start_healthcheck_server(
            int(env_port),
            _health_info,
            pool_getter=_get_shared_browser_pool,
            on_play_activity=_touch_play_activity,
        )

    pool: ChromiumPool | None = None
    httpd = None
    if args.render_mode in ("dl", "fb"):
        pool = ChromiumPool(http_port=args.http_port)
        pool.start()
        with shared_pool_lock:
            shared_pool_state["pool"] = pool
            shared_pool_state["last_used"] = time.monotonic()
        httpd = socketserver.ThreadingTCPServer(("127.0.0.1", args.http_port), make_http_handler(pool, 8766))
        httpd.allow_reuse_address = True
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        start_url = args.initial_url or f"http://127.0.0.1:{args.http_port}/newtab"
        pool.active_tab().navigate(start_url, wait_sec=4.0)
    elif args.render_mode == "auto":
        print("[Auto-Hybrid] auto mode enabled: Scratch-First (<40MB) by default, single shared 512MB V8/Chromium for YouTube/SPAs & /play!", flush=True)
    else:
        print("[Scratch-First] dom mode enabled: ZERO Chromium (pure Python fetcher, < 40 MB RAM!)", flush=True)

    # Start TurboWarp bridge independently BEFORE Official Scratch login so a Scratch login/rate-limit
    # error can never block TurboWarp or /play!
    def _start_turbowarp_bridge() -> None:
        backoff = (5.0, 15.0, 30.0, 60.0)
        attempt = 0
        while not stop_main.is_set():
            try:
                tw_ad = connect_scratchattach_cloud("turbowarp", args.project_id, var_delay=0.0)
                tw_br = ScratchAttachBridge(
                    pool,
                    tw_ad,
                    render_mode=args.render_mode,
                    raster_step=args.raster_step,
                    ack_timeout=1.1,
                    max_dom_chars=args.max_dom_chars,
                    reconnect_fn=lambda: connect_scratchattach_cloud("turbowarp", args.project_id, var_delay=0.0),
                    shared_pool_getter=_get_shared_browser_pool,
                    shared_pool_reaper=_reap_shared_pool_if_idle,
                    bookmarks=shared_bookmarks,
                )
                tw_br.fetcher = shared_fetcher
                tw_br.start(push_initial=(args.render_mode in ("dl", "fb")))
                tw_holder["adapter"] = tw_ad
                tw_holder["bridge"] = tw_br
                with status_lock:
                    status_state["turbowarp_connected"] = True
                    status_state["turbowarp_error"] = ""
                print(f"[OPEN] TurboWarp: https://turbowarp.org/{args.project_id} (ログイン不要・高速起動)", flush=True)
                return
            except Exception as tw_exc:
                with status_lock:
                    status_state["turbowarp_connected"] = False
                    status_state["turbowarp_error"] = str(tw_exc)[:180]
                wait_s = backoff[min(attempt, len(backoff) - 1)]
                print(f"[scratchattach] TurboWarp connect failed ({tw_exc}); retrying in {int(wait_s)}s...", flush=True)
                attempt += 1
                stop_main.wait(timeout=wait_s)

    def _primary_supervisor() -> None:
        backoff = (5.0, 15.0, 30.0, 60.0)
        attempt = 0
        ack_t = 2.5 if args.platform == "scratch" else 1.1
        while not stop_main.is_set():
            try:
                ad = connect_scratchattach_cloud(args.platform, args.project_id, var_delay=args.var_delay)
                br = ScratchAttachBridge(
                    pool,
                    ad,
                    render_mode=args.render_mode,
                    raster_step=args.raster_step,
                    ack_timeout=ack_t,
                    max_dom_chars=args.max_dom_chars,
                    reconnect_fn=lambda: connect_scratchattach_cloud(args.platform, args.project_id, var_delay=args.var_delay),
                    shared_pool_getter=_get_shared_browser_pool,
                    shared_pool_reaper=_reap_shared_pool_if_idle,
                    bookmarks=shared_bookmarks,
                )
                br.fetcher = shared_fetcher
                br.start(push_initial=(args.render_mode in ("dl", "fb")))
                primary_holder["adapter"] = ad
                primary_holder["bridge"] = br
                with status_lock:
                    if args.platform == "scratch":
                        wv = bool(getattr(ad, "write_verified", False))
                        status_state["scratch_connected"] = True
                        status_state["scratch_write_verified"] = wv
                        status_state["scratch_error"] = (
                            ""
                            if wv
                            else "Cloud WS connected but clouddata.scratch.mit.edu did not record PING write (possible datacenter IP block or unlinked vars)"
                        )
                    else:
                        status_state["turbowarp_connected"] = True
                        status_state["turbowarp_error"] = ""
                print(f"[OPEN] Scratch  : https://scratch.mit.edu/projects/{args.project_id}/", flush=True)
                return
            except Exception as exc:
                with status_lock:
                    if args.platform == "scratch":
                        status_state["scratch_connected"] = False
                        status_state["scratch_error"] = str(exc)[:180]
                    else:
                        status_state["turbowarp_connected"] = False
                        status_state["turbowarp_error"] = str(exc)[:180]
                wait_s = backoff[min(attempt, len(backoff) - 1)]
                print(f"[scratchattach] Primary ({args.platform}) connect failed ({exc}); retrying in {int(wait_s)}s...", flush=True)
                attempt += 1
                stop_main.wait(timeout=wait_s)

    def _keepalive_loop(public_url: str) -> None:
        target = public_url.rstrip("/") + "/health"
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ctx = ssl.create_default_context()
        while not stop_main.wait(timeout=240.0):
            try:
                req = urllib.request.Request(target, headers={"User-Agent": "ScratchChrome-Keepalive/2.0"})
                with urllib.request.urlopen(req, timeout=10, context=ctx):
                    pass
            except Exception:
                pass

    keepalive_url = (
        os.environ.get("KEEPALIVE_URL")
        or os.environ.get("PUBLIC_URL")
        or os.environ.get("BELMO_PUBLIC_URL")
        or ""
    ).strip()
    if keepalive_url.startswith(("http://", "https://")):
        threading.Thread(target=_keepalive_loop, args=(keepalive_url,), daemon=True).start()
        print(f"[keepalive] Self-ping active every 240s -> {keepalive_url.rstrip('/')}/health", flush=True)

    try:
        if args.platform == "scratch" and os.environ.get("DISABLE_TW_MIRROR", "").strip() != "1":
            threading.Thread(target=_start_turbowarp_bridge, daemon=True).start()
        threading.Thread(target=_primary_supervisor, daemon=True).start()
        print("[INFO] Ctrl+C で終了します。", flush=True)
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nShutting down scratchattach bridge.", flush=True)
    finally:
        stop_main.set()
        if tw_holder["bridge"] is not None:
            tw_holder["bridge"].close()
        if tw_holder["adapter"] is not None:
            tw_holder["adapter"].close()
        if primary_holder["bridge"] is not None:
            primary_holder["bridge"].close()
        if primary_holder["adapter"] is not None:
            primary_holder["adapter"].close()
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()
        if health_srv is not None:
            health_srv.shutdown()
            health_srv.server_close()
        if shared_pool_state["pool"] is not None:
            try:
                shared_pool_state["pool"].stop()
            except Exception:
                pass
            shared_pool_state["pool"] = None
        elif pool is not None:
            pool.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
