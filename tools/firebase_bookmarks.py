#!/usr/bin/env python3
"""
Firebase Cloud Firestore REST API + Local JSON Fallback Bookmark Store
for ScratchChrome 4.0.

Zero heavy external SDK required (pure Python stdlib `urllib.request`),
working identically on Windows and Render 512 MB Python runtimes.

Environment variables (read from `.env` or process env):
  - `FIREBASE_PROJECT_ID` : Firebase / GCP project ID (e.g. `scratchchrome-bm-xxxxxx`)
  - `FIREBASE_API_KEY`    : Optional Firebase Web API key (for REST `?key=...`)
  - `FIREBASE_ID_TOKEN`   : Optional Bearer ID token / OAuth access token
  - `FIREBASE_DATABASE_ID`: Firestore database ID (default `(default)`)
  - `FIREBASE_COLLECTION` : Firestore collection name (default `bookmarks`)
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOCAL_STORE_PATH = ROOT / "data" / "bookmarks.json"

DEFAULT_BOOKMARKS: list[dict[str, str]] = [
    {"title": "ホーム", "url": "chrome://newtab"},
    {"title": "Yahoo!", "url": "https://www.yahoo.co.jp/"},
    {"title": "Google", "url": "https://www.google.com/"},
    {"title": "フォーム", "url": "https://formslab.scratch.jp"},
    {"title": "JSラボ", "url": "https://jslab.scratch.jp"},
    {"title": "CSS3", "url": "https://css3.scratch.jp"},
    {"title": "HTML貼付", "url": "chrome://paste"},
    {"title": "設定", "url": "chrome://settings"},
]


def _make_ssl_ctx() -> ssl.SSLContext:
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _doc_id_for_url(url: str) -> str:
    return "bm_" + hashlib.sha256(url.strip().encode("utf-8")).hexdigest()[:20]


class FirebaseBookmarkStore:
    """Manages ScratchChrome bookmarks in Cloud Firestore with automatic local JSON fallback."""

    def __init__(
        self,
        project_id: str | None = None,
        api_key: str | None = None,
        database_id: str | None = None,
        collection: str | None = None,
        local_path: pathlib.Path | None = None,
    ) -> None:
        self.project_id = (project_id if project_id is not None else os.environ.get("FIREBASE_PROJECT_ID", "")).strip()
        self.api_key = (api_key if api_key is not None else os.environ.get("FIREBASE_API_KEY", "")).strip()
        self.id_token = os.environ.get("FIREBASE_ID_TOKEN", "").strip()
        self.database_id = (database_id or os.environ.get("FIREBASE_DATABASE_ID", "(default)")).strip() or "(default)"
        self.collection = (collection or os.environ.get("FIREBASE_COLLECTION", "bookmarks")).strip() or "bookmarks"
        self.local_path = local_path or LOCAL_STORE_PATH
        self._lock = threading.Lock()
        self._ctx = _make_ssl_ctx()
        self.last_error = ""

    def is_firebase_enabled(self) -> bool:
        return bool(self.project_id)

    def _base_url(self) -> str:
        db = urllib.parse.quote(self.database_id, safe="()")
        col = urllib.parse.quote(self.collection, safe="")
        return f"https://firestore.googleapis.com/v1/projects/{self.project_id}/databases/{db}/documents/{col}"

    def _request_json(self, method: str, url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        if self.api_key:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}key={urllib.parse.quote(self.api_key, safe='')}"
        headers = {
            "User-Agent": "ScratchChrome-Firestore/4.0",
            "Accept": "application/json",
        }
        data: bytes | None = None
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        if self.id_token:
            headers["Authorization"] = f"Bearer {self.id_token}"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=8, context=self._ctx) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}

    def _load_local(self) -> list[dict[str, str]]:
        try:
            if self.local_path.exists():
                raw = json.loads(self.local_path.read_text(encoding="utf-8"))
                if isinstance(raw, list) and raw:
                    out: list[dict[str, str]] = []
                    for item in raw:
                        if isinstance(item, dict) and item.get("url"):
                            out.append({
                                "title": str(item.get("title") or item["url"])[:40],
                                "url": str(item["url"])[:240],
                            })
                    if out:
                        return out
        except Exception:
            pass
        return [dict(x) for x in DEFAULT_BOOKMARKS]

    def _save_local(self, items: list[dict[str, str]]) -> None:
        try:
            self.local_path.parent.mkdir(parents=True, exist_ok=True)
            self.local_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _firestore_list(self) -> list[dict[str, str]] | None:
        if not self.project_id:
            return None
        try:
            res = self._request_json("GET", self._base_url() + "?pageSize=50")
            docs = res.get("documents")
            if not isinstance(docs, list):
                return []
            rows: list[tuple[int, dict[str, str]]] = []
            for d in docs:
                fields = d.get("fields", {})
                url = str(fields.get("url", {}).get("stringValue", "")).strip()
                title = str(fields.get("title", {}).get("stringValue", "")).strip() or url
                order_raw = fields.get("createdAt", {}).get("integerValue", "0")
                try:
                    order = int(order_raw)
                except ValueError:
                    order = 0
                if url:
                    rows.append((order, {"title": title[:40], "url": url[:240]}))
            rows.sort(key=lambda x: x[0])
            self.last_error = ""
            return [r[1] for r in rows]
        except Exception as exc:
            self.last_error = f"Firestore list error: {exc}"
            return None

    def _firestore_upsert(self, url: str, title: str, created_at: int | None = None) -> bool:
        if not self.project_id:
            return False
        doc_id = _doc_id_for_url(url)
        ts = int(created_at if created_at is not None else time.time() * 1000)
        body = {
            "fields": {
                "url": {"stringValue": url[:240]},
                "title": {"stringValue": (title or url)[:40]},
                "createdAt": {"integerValue": str(ts)},
            }
        }
        try:
            self._request_json("PATCH", f"{self._base_url()}/{doc_id}", body)
            self.last_error = ""
            return True
        except Exception as exc:
            self.last_error = f"Firestore upsert error: {exc}"
            return False

    def _firestore_delete(self, url: str) -> bool:
        if not self.project_id:
            return False
        doc_id = _doc_id_for_url(url)
        try:
            self._request_json("DELETE", f"{self._base_url()}/{doc_id}")
            self.last_error = ""
            return True
        except urllib.error.HTTPError as he:
            if he.code == 404:
                return True
            self.last_error = f"Firestore delete HTTP {he.code}: {he}"
            return False
        except Exception as exc:
            self.last_error = f"Firestore delete error: {exc}"
            return False

    def list_bookmarks(self) -> list[dict[str, str]]:
        with self._lock:
            remote = self._firestore_list()
            if remote is not None:
                if not remote:
                    # Seed Firestore on first connection with default bookmarks
                    seed = self._load_local()
                    base_ts = int(time.time() * 1000)
                    for i, bm in enumerate(seed):
                        self._firestore_upsert(bm["url"], bm["title"], created_at=base_ts + i)
                    self._save_local(seed)
                    return seed
                self._save_local(remote)
                return remote
            return self._load_local()

    def add_bookmark(self, url: str, title: str = "") -> list[dict[str, str]]:
        u = (url or "").strip()[:240]
        t = (title or u).replace("\t", " ").replace("\n", " ").strip()[:40]
        if not u:
            return self.list_bookmarks()
        with self._lock:
            items = self._load_local()
            items = [x for x in items if x["url"] != u]
            items.append({"title": t, "url": u})
            items = items[-32:]
            self._save_local(items)
            self._firestore_upsert(u, t)
            remote = self._firestore_list()
            if remote:
                self._save_local(remote)
                return remote
            return items

    def delete_bookmark(self, url: str) -> list[dict[str, str]]:
        u = (url or "").strip()
        if not u:
            return self.list_bookmarks()
        with self._lock:
            items = [x for x in self._load_local() if x["url"] != u]
            if not items:
                items = [dict(DEFAULT_BOOKMARKS[0])]
            self._save_local(items)
            self._firestore_delete(u)
            remote = self._firestore_list()
            if remote is not None:
                if remote:
                    self._save_local(remote)
                    return remote
            return items

    def format_for_scratch(self, max_items: int = 24) -> str:
        """Encode bookmarks as `title|url` lines for Scratch `CLD_KIND = 5`."""
        items = self.list_bookmarks()[:max(1, int(max_items))]
        lines = []
        for bm in items:
            t = bm["title"].replace("|", " ").replace("\n", " ").strip()[:24]
            u = bm["url"].replace("|", "").replace("\n", "").strip()[:120]
            if u:
                lines.append(f"{t or u}|{u}")
        return "\n".join(lines)
