#!/usr/bin/env python3
"""
Overwrite an Official Scratch 3.0 project directly from dist/ScratchChrome.sb3
using `scratchattach` + `.env` credentials (no Scratch Editor required!).

Usage:
  1. Copy `.env.example` -> `.env` and fill in:
       SCRATCH_PROJECT_ID=<numeric id>
       SCRATCH_USERNAME=<your username>
       SCRATCH_PASSWORD=<your password>   (or SCRATCH_SESSION_ID=<cookie>)
  2. Run:
       py tools/upload_sb3.py
     (or double-click `upload_sb3.bat`)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import pathlib
import sys
import time
import zipfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent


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


def _collect_existing_assets(project_json: dict[str, Any] | None) -> set[str]:
    found: set[str] = set()
    if not isinstance(project_json, dict):
        return found
    for target in project_json.get("targets", []):
        for key in ("costumes", "sounds"):
            for item in target.get(key, []):
                md5ext = item.get("md5ext")
                if md5ext:
                    found.add(str(md5ext))
                else:
                    aid = item.get("assetId")
                    fmt = item.get("dataFormat")
                    if aid and fmt:
                        found.add(f"{aid}.{fmt}")
    return found


def main() -> int:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser(description="Overwrite a Scratch project with a local .sb3 via scratchattach")
    ap.add_argument("--sb3", type=pathlib.Path, default=ROOT / "dist" / "ScratchChrome.sb3")
    ap.add_argument("--project-id", default=os.environ.get("SCRATCH_PROJECT_ID", ""))
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    pid = str(args.project_id).strip()
    username = os.environ.get("SCRATCH_USERNAME", "").strip()
    password = os.environ.get("SCRATCH_PASSWORD", "")
    session_id = os.environ.get("SCRATCH_SESSION_ID", "").strip()

    if not args.sb3.exists():
        print(f"[ERROR] .sb3 file not found: {args.sb3}")
        return 1
    if not pid.isdigit():
        print("[ERROR] SCRATCH_PROJECT_ID (数字) が .env または環境変数に設定されていません。")
        return 1
    if not session_id and not (username and password):
        print("[ERROR] .env に SCRATCH_USERNAME + SCRATCH_PASSWORD (または SCRATCH_SESSION_ID) を設定してください。")
        return 1

    import scratchattach as sa

    print(f"[login] Connecting to scratch.mit.edu as {username or '(session_id)'}...")
    if session_id:
        session = sa.login_by_id(session_id, username=username or None)
    else:
        session = sa.login(username, password)

    project = session.connect_project(pid)
    print(f"[sb3] Reading {args.sb3} ...")
    with zipfile.ZipFile(args.sb3, "r") as zf:
        project_json = json.loads(zf.read("project.json").decode("utf-8"))
        assets: list[tuple[str, str, str, bytes]] = []
        for name in zf.namelist():
            if name == "project.json" or name.endswith("/"):
                continue
            p = pathlib.Path(name)
            ext = p.suffix.lstrip(".")
            aid = p.stem
            if ext and aid:
                assets.append((name, aid, ext, zf.read(name)))

    # Skip assets already present in the remote project to make updates much faster
    existing: set[str] = set()
    try:
        old_json = project.get_json()
        existing = _collect_existing_assets(old_json)
    except Exception:
        existing = set()

    to_upload = [a for a in assets if a[0] not in existing]
    print(f"[assets] Total={len(assets)}, already on Scratch={len(assets) - len(to_upload)}, uploading={len(to_upload)}")

    def _upload_one(entry: tuple[str, str, str, bytes]) -> str:
        fname, aid, ext, data = entry
        last_exc: Exception | None = None
        for attempt in range(3):
            try:
                session.upload_asset(data, asset_id=aid, file_ext=ext)
                return fname
            except Exception as exc:
                last_exc = exc
                time.sleep(0.4 * (attempt + 1))
        raise RuntimeError(f"Failed to upload {fname}: {last_exc}")

    if to_upload:
        done = 0
        failed: list[str] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            futs = {pool.submit(_upload_one, a): a[0] for a in to_upload}
            for fut in concurrent.futures.as_completed(futs):
                fname = futs[fut]
                try:
                    fut.result()
                except Exception as exc:
                    failed.append(str(exc))
                done += 1
                if done % 100 == 0 or done == len(to_upload):
                    print(f"  uploaded {done}/{len(to_upload)} assets...")
        if failed:
            print(f"[WARN] {len(failed)} asset upload(s) failed; first error: {failed[0]}")
            return 1

    print(f"[project.json] Overwriting project {pid} ({len(json.dumps(project_json)):,} B)...")
    try:
        resp = project.set_json(project_json)
    except Exception as exc:
        if username and password and any(k in str(exc).lower() for k in ("unauthorized", "forbidden", "403", "401")):
            print("[login] Session expired during asset upload; re-logging in once...")
            session = sa.login(username, password)
            project = session.connect_project(pid)
            resp = project.set_json(project_json)
        else:
            raise
    print(f"[OK] Saved! Response: {resp}")
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        from scratchattach_bridge import ensure_scratch_cloud_vars_registered
        ensure_scratch_cloud_vars_registered(session.connect_cloud(pid), pid, verify_logs=True)
    except Exception as exc:
        print(f"[WARN] Cloud var re-registration skipped: {exc}")
    print(f"[OPEN] https://scratch.mit.edu/projects/{pid}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
