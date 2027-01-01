#!/usr/bin/env python3
"""
Gate 5 End-to-End Test: `scratchattach` 256-Digit Safe Burst Mode (`☁ PING = 2`).

Verifies:
  5.1 `import scratchattach` works and `ScratchAttachCloudAdapter` enforces strict
      <= 256 pure-digit validation + `"☁ "` prefix normalization.
  5.2 Multi-packet client -> server `☁ REQ` + `☁ REQ_SEQ` command (> 95 chars = 2 packets,
      each <= 241 digits) round-trips from `VisualScratchVM(dist/ScratchChrome.sb3)`
      `cloud_send_cmd` / `cloud_pump_tx` through `StrictScratch256Cloud` into
      `ScratchAttachBridge`.
  5.3 Real Headless Chromium `/test-suite` streams via `☁ PING = 2` (`mode="dl"`) into
      `VisualScratchVM` (`cloud_apply_burst` + `browser_redraw`), saving
      `preview_scratchattach_testsuite.png`.
  5.4 Real Headless Chromium `/corp-demo` + V8 JS mutation via `REPL:` streams via
      `☁ PING = 2` (`mode="dl"`) into `VisualScratchVM`, saving
      `preview_scratchattach_corp.png`.
  5.5 Compact RLE framebuffer (`mode="fb"`, `step=2`) streams via `☁ PING = 2` into
      `VisualScratchVM`, saving `preview_scratchattach_raster.png`.
"""
from __future__ import annotations

import pathlib
import socketserver
import sys
import threading
import time
from typing import Any, Callable

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from chromium_server import ChromiumPool, make_http_handler
from render_preview import OUT_DIR, VisualScratchVM
from scratchattach_bridge import (
    ScratchAttachBridge,
    ScratchAttachCloudAdapter,
    find_pending_startup_request,
    normalize_var_name,
    validate_cloud_value,
    verify_official_scratch_session,
)


class StrictScratch256Cloud:
    """
    In-memory Official Scratch (`scratch.mit.edu`) cloud simulator enforcing:
      - Max 10 cloud variables
      - Max 256 digits (0-9 only) per `set_var` from EITHER server or Scratch VM!
    """

    def __init__(self, vm: VisualScratchVM) -> None:
        self.vm = vm
        self.vars: dict[str, str] = {}
        self.callback: Callable[[str, str], None] | None = None
        self.total_sets = 0
        self.max_len_seen = 0
        self.set_history: list[tuple[str, str]] = []
        self.bridge_seen_cmds: list[str] = []

    def on_set(self, cb: Callable[[str, str], None]) -> None:
        self.callback = cb

    def set_var(self, name: str, value: Any) -> None:
        clean = normalize_var_name(name)
        sval = validate_cloud_value(clean, value)
        if clean not in self.vars and len(self.vars) >= 10:
            raise AssertionError(f"Exceeded Official Scratch 10 cloud variable cap: {list(self.vars)} + {clean}")
        self.vars[clean] = sval
        self.set_history.append((clean, sval))
        self.total_sets += 1
        self.max_len_seen = max(self.max_len_seen, len(sval))

        # Mirror into Scratch VM using `☁ <name>`
        vm_key = f"☁ {clean}"
        self.vm.vars[vm_key] = sval

        # When server pushes a burst header `☁ SEQ`, run the REAL .sb3 `cloud_apply_burst` blocks!
        if clean == "SEQ" and str(self.vm.vars.get("☁ PING")) == "2":
            prev_ack = str(self.vm.vars.get("☁ ACK", ""))
            self.vm.call("cloud_apply_burst", [])
            new_ack = str(self.vm.vars.get("☁ ACK", ""))
            if new_ack != prev_ack:
                new_ack_s = validate_cloud_value("ACK", new_ack)
                self.vars["ACK"] = new_ack_s
                if self.callback:
                    self.callback("ACK", new_ack_s)

    def push_from_vm(self, names: tuple[str, ...]) -> None:
        for nm in names:
            vm_key = f"☁ {nm}"
            val = self.vm.vars.get(vm_key, "0")
            # Scratch stores integers cleanly; normalize float-like ints (e.g. 101.0 -> "101")
            if isinstance(val, float) and val.is_integer():
                sval = str(int(val))
            else:
                sval = str(val)
            sval = validate_cloud_value(nm, sval)
            self.vars[nm] = sval
            self.max_len_seen = max(self.max_len_seen, len(sval))
            if self.callback:
                self.callback(nm, sval)


def main() -> int:
    # Gate 5.0: Startup catch-up must use wall-clock age, not merely distance
    # from the newest entry in a potentially stale cloud log.
    now_ms = 1_800_000_000_000
    req_ts = now_ms - 5_000
    seq_ts = now_ms - 4_000
    fresh_pair = [
        {"timestamp": req_ts, "name": "☁ REQ", "value": "NAV:https://example.com"},
        {"timestamp": seq_ts, "name": "☁ REQ_SEQ", "value": "812"},
    ]
    assert find_pending_startup_request(fresh_pair, now_ms) == (
        (req_ts, "NAV:https://example.com"),
        (seq_ts, "812"),
    )

    stale_ts = now_ms - 33 * 60 * 60 * 1000
    stale_pair = [
        {"timestamp": stale_ts, "name": "☁ REQ", "value": "NAV:https://old.example"},
        {"timestamp": stale_ts + 1_000, "name": "☁ REQ_SEQ", "value": "811"},
        {"timestamp": stale_ts + 2_000, "name": "☁ PING", "value": "2"},
    ]
    assert find_pending_startup_request(stale_pair, now_ms) is None

    already_replied = fresh_pair + [
        {"timestamp": now_ms - 3_000, "name": "☁ ACK", "value": "812"},
    ]
    assert find_pending_startup_request(already_replied, now_ms) is None

    expired_boundary = [
        {"timestamp": now_ms - 30_001, "name": "☁ REQ", "value": "NAV:https://expired.example"},
        {"timestamp": now_ms - 30_000, "name": "☁ REQ_SEQ", "value": "813"},
    ]
    assert find_pending_startup_request(expired_boundary, now_ms) is None
    print("[Gate 5.0] Startup catch-up wall-clock age guard: PASS")

    # Gate 5.0b: Official Scratch sessions must be validated, not merely decoded.
    class FakeSession:
        def __init__(self, *, username="server_account", valid=True, new_scratcher=False, banned=False):
            self.username = username
            self.valid = valid
            self.new_scratcher = new_scratcher
            self.banned = banned

        def update(self):
            return self.valid

    assert verify_official_scratch_session(FakeSession(), "server_account") == "server_account"
    for fake, expected_error in [
        (FakeSession(valid=False), "rejected"),
        (FakeSession(new_scratcher=True), "New Scratcher"),
        (FakeSession(banned=True), "banned"),
        (FakeSession(username="different_account"), "does not match"),
    ]:
        try:
            verify_official_scratch_session(fake, "server_account")
            raise AssertionError("Invalid Official Scratch session was accepted")
        except RuntimeError as exc:
            assert expected_error in str(exc), str(exc)
    print("[Gate 5.0b] Official Scratch session validation: PASS")

    # Gate 5.1: Verify real scratchattach import & adapter validation
    import scratchattach as sa

    assert hasattr(sa, "get_tw_cloud") and hasattr(sa, "login") and hasattr(sa, "login_by_id")
    sent_dummy: list[tuple[str, str]] = []

    class DummyCloud:
        def set_var(self, k: str, v: str) -> None:
            sent_dummy.append((k, v))

    adapter = ScratchAttachCloudAdapter(DummyCloud(), var_delay=0.0)
    adapter.set_var("☁ PING", "2")
    assert sent_dummy == [("PING", "2")], f"Expected stripped prefix, got {sent_dummy}"
    try:
        adapter.set_var("REQ", "1" * 257)
        raise AssertionError("Should have rejected 257-digit cloud value!")
    except ValueError:
        pass
    try:
        adapter.set_var("REQ", "abc")
        raise AssertionError("Should have rejected non-digit cloud value!")
    except ValueError:
        pass
    print("[Gate 5.1] scratchattach import, prefix normalization & 256-digit guard: PASS")

    # Boot Scratch VM + Real Headless Chromium
    sb3 = ROOT / "dist" / "ScratchChrome.sb3"
    vm = VisualScratchVM(sb3)
    vm.call("browser_init", [])
    http_port = 18775
    pool = ChromiumPool(http_port=http_port)
    pool.start()
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", http_port), make_http_handler(pool, 18776))
    httpd.allow_reuse_address = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    try:
        cloud = StrictScratch256Cloud(vm)
        bridge = ScratchAttachBridge(pool, cloud, render_mode="dl", raster_step=2, ack_timeout=0.3)

        # Spy on executed commands cleanly
        received_cmds: list[str] = []
        orig_exec = pool.execute_command

        def spy_exec(cmd: str) -> None:
            received_cmds.append(cmd)
            orig_exec(cmd)

        pool.execute_command = spy_exec  # type: ignore[method-assign]

        pool.active_tab().navigate(f"http://127.0.0.1:{http_port}/newtab", wait_sec=0.5)
        bridge.start(push_initial=True)
        assert vm.vars["RENDER_MODE"] == "dl_cloud", f"Expected dl_cloud, got {vm.vars['RENDER_MODE']}"
        startup_ping = [value for name, value in cloud.set_history if name == "PING"]
        assert startup_ping[:2] == ["3", "2"], (
            f"Startup must force a fresh PING=3 -> PING=2 event, got {startup_ping[:2]}"
        )
        print("[Gate 5.1b] Startup PING re-announcement (3 -> 2): PASS")

        # Simulate scratchattach's CloudEvents on_reconnect notification and verify
        # the bridge sends another fresh PING transition without blocking the reader.
        ping_count_before_reconnect = len(startup_ping)
        bridge._handle_var_update("_CLOUD_RECONNECTED", "")
        reconnect_deadline = time.monotonic() + 3.0
        while time.monotonic() < reconnect_deadline:
            current_ping = [value for name, value in cloud.set_history if name == "PING"]
            if len(current_ping) >= ping_count_before_reconnect + 2:
                break
            time.sleep(0.05)
        current_ping = [value for name, value in cloud.set_history if name == "PING"]
        assert current_ping[ping_count_before_reconnect:ping_count_before_reconnect + 2] == ["3", "2"], (
            f"CloudEvents reconnect must force PING=3 -> PING=2, got {current_ping}"
        )
        print("[Gate 5.1c] CloudEvents reconnect PING re-announcement: PASS")

        # Gate 5.2: Multi-packet REQ (> 95 chars -> 2 chunks, each <= 241 digits!)
        long_url = f"http://127.0.0.1:{http_port}/corp-demo?ref=" + ("scratchattach_256_" * 4)
        long_cmd = f"NAV:{long_url}"
        assert len(long_cmd) > 95
        vm.call("cloud_send_cmd %s", [long_cmd])
        # Part 1 already pumped synchronously by cloud_send_cmd
        assert len(str(vm.vars["☁ REQ"])) <= 241
        cloud.push_from_vm(("REQ", "REQ_SEQ"))
        # Mirror server ACK into VM and pump part 2
        vm.vars["☁ ACK"] = cloud.vars.get("ACK", 0)
        for _ in range(4):
            if len(vm.lists["CLD_TX_REQ"]) == 0:
                break
            vm.call("cloud_pump_tx", [])
            cloud.push_from_vm(("REQ", "REQ_SEQ"))
            vm.vars["☁ ACK"] = cloud.vars.get("ACK", 0)
        deadline = time.monotonic() + 5.0
        while long_cmd not in received_cmds and time.monotonic() < deadline:
            time.sleep(0.05)
        assert long_cmd in received_cmds, f"Multi-packet command failed! Got: {received_cmds}"
        assert len(cloud.vars) <= 10 and cloud.max_len_seen <= 256
        print(f"[Gate 5.2] Multi-packet 256-digit CMD ({len(long_cmd)} chars -> 2 packets, max={cloud.max_len_seen}/256 digits): PASS")

        # Wait for the /corp-demo render triggered by that command
        time.sleep(1.0)

        # Gate 5.3: /test-suite (ES2025+, Canvas2D, WebGL, Inline SVG) over Mode 2 Blink DL
        pool.active_tab().navigate(f"http://127.0.0.1:{http_port}/test-suite", wait_sec=0.9)
        st_ts = bridge.push_current_view(mode_override="dl")
        p_ts = OUT_DIR / "preview_scratchattach_testsuite.png"
        vm.save_png(p_ts)
        print(f"[Gate 5.3] /test-suite Blink DL ({st_ts['bursts']} bursts, {st_ts['digits']:,} digits, {st_ts['patches']} patches) -> {p_ts}")

        # Gate 5.4: /corp-demo + V8 JS mutation via REPL: over Mode 2 Blink DL
        pool.active_tab().navigate(f"http://127.0.0.1:{http_port}/corp-demo", wait_sec=0.7)
        pool.active_tab().eval_js('document.querySelector(".hero h1").textContent = "scratchattach 接続成功!"')
        st_corp = bridge.push_current_view(mode_override="dl")
        p_corp = OUT_DIR / "preview_scratchattach_corp.png"
        vm.save_png(p_corp)
        print(f"[Gate 5.4] /corp-demo + V8 REPL Blink DL ({st_corp['bursts']} bursts, {st_corp['digits']:,} digits, {st_corp['texts']} texts) -> {p_corp}")

        # Gate 5.5: Compact RLE Raster (`mode="fb"`, `step=2`) over Mode 2 bursts
        st_fb = bridge.push_current_view(mode_override="fb")
        assert vm.vars["RENDER_MODE"] == "fb_cloud"
        p_fb = OUT_DIR / "preview_scratchattach_raster.png"
        vm.save_png(p_fb)
        print(f"[Gate 5.5] /corp-demo compact RLE (step=2, {st_fb['bursts']} bursts, {st_fb['digits']:,} digits) -> {p_fb}")

        print(f"[Summary] Cloud vars used: {len(cloud.vars)}/10, total set_var calls: {cloud.total_sets}, max value len: {cloud.max_len_seen}/256 digits")
        print("ALL SCRATCHATTACH E2E GATES PASSED!")
        return 0
    finally:
        pool.stop()
        httpd.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
