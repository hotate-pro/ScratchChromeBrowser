#!/usr/bin/env python3
"""
MHTML (.mhtml / .mht / .html) -> ScratchChrome PapaParse-Safe `MHTML_V2` (.txt) Converter.

Key guarantees:
  - ZERO CSV delimiters (`,`, `;`, `"`, `'`, `|`, `\t`) in output `.txt` via `MHTML_V2` escaping:
      `~` -> `~~`, `,` -> `~c`, `;` -> `~s`, `"` -> `~q`, `'` -> `~a`, `|` -> `~p`, `\t` -> ` `
    so Official Scratch 3.0's List Import (PapaParse) NEVER truncates or rejects a file!
  - Bulletproof `<script>`, `<noscript>`, `<template>`, and `<!--comment-->` stripping:
    zero JS/script text ever leaks into the rendered page.
  - `@media` unwrapping, `!important` stripping, compound selector tail simplification,
    and up to 500 CSS3 rules preserved for real corporate websites.
  - Embedded MHTML images (`Content-Location`, `cid:`) and `data:image/...` URIs
    converted to compact `#rgb` `data:image/px,WxH;#rgb,...` bitmaps via Pillow.

Usage:
  py tools/mhtml_to_scratch.py input.mhtml [output.txt] [--img-w 32] [--img-h 20] [--max-images 8]
"""
from __future__ import annotations

import argparse
import base64
import email
import email.policy
import io
import pathlib
import re
from html import unescape
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin

from PIL import Image

SUPPORTED_CSS_PROPS = {
    "color", "background", "background-color", "border", "border-left",
    "border-bottom", "border-radius", "box-shadow", "padding", "margin",
    "font-size", "display", "grid-template-columns", "gap", "text-align",
    "width", "min-height",
}

KEEP_TAGS = {
    "h1", "h2", "h3", "h4", "h5", "h6",
    "p", "div", "section", "article", "header", "footer", "main", "nav", "aside",
    "figure", "figcaption", "address", "blockquote", "pre",
    "a", "button", "img", "canvas", "progress", "meter", "video", "audio",
    "table", "caption", "thead", "tbody", "tfoot", "tr", "th", "td",
    "ul", "ol", "li", "dl", "dt", "dd",
    "form", "fieldset", "legend", "label", "input", "textarea", "select", "option", "output",
    "details", "summary", "dialog",
    "b", "strong", "i", "em", "u", "ins", "s", "del", "mark", "code", "kbd", "samp",
    "small", "sub", "sup", "q", "cite", "time", "abbr", "span", "br", "hr",
}

VOID_TAGS = {"br", "hr", "img", "input", "meta", "link", "source"}
DROP_SUBTREE_TAGS = {"script", "noscript", "svg", "iframe", "object", "embed", "template", "head", "title", "style"}


def mhtml_escape(s: str) -> str:
    """Encode string so Scratch 3.0 PapaParse List Import NEVER sees CSV delimiters or quotes."""
    return (
        s.replace("\r", " ")
        .replace("\n", " ")
        .replace("\t", " ")
        .replace("~", "~~")
        .replace(",", "~c")
        .replace(";", "~s")
        .replace('"', "~q")
        .replace("'", "~a")
        .replace("|", "~p")
    )


def _decode_bytes(data: bytes, charset_hint: str | None = None) -> str:
    candidates = []
    if charset_hint:
        candidates.append(charset_hint)
    candidates.extend(["utf-8", "cp932", "shift_jis", "euc_jp", "latin-1"])
    for enc in candidates:
        try:
            return data.decode(enc)
        except Exception:
            continue
    return data.decode("utf-8", errors="replace")


def _rgb_to_hex3(r: int, g: int, b: int) -> str:
    return f"#{min(15, r // 16):x}{min(15, g // 16):x}{min(15, b // 16):x}"


def _image_bytes_to_data_px(img_bytes: bytes, w: int = 32, h: int = 20) -> tuple[str, int, int] | None:
    try:
        im = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        rgb = bg.convert("RGB")
        iw, ih = rgb.size
        if iw <= 0 or ih <= 0:
            return None
        scale = min(w / iw, h / ih)
        nw = max(1, min(w, int(round(iw * scale))))
        nh = max(1, min(h, int(round(ih * scale))))
        small = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
        rows: list[str] = []
        for py in range(nh):
            rows.append(",".join(_rgb_to_hex3(*small.getpixel((px, py))) for px in range(nw)))
        uri = f"data:image/px,{nw}x{nh};" + ";".join(rows)
        return uri, min(220, nw * 4), min(120, nh * 4)
    except Exception:
        return None


def _image_bytes_to_data_rle(
    img_bytes: bytes,
    w: int = 56,
    h: int = 40,
    max_colors: int = 32,
) -> tuple[str, int, int] | None:
    """Encode image to high-detail `data:image/rle,WxH;#rgb,...;LENxIDX,...` decoded natively in Scratch."""
    try:
        im = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        rgb = bg.convert("RGB")
        iw, ih = rgb.size
        if iw <= 0 or ih <= 0:
            return None
        scale = min(w / iw, h / ih)
        nw = max(4, min(w, int(round(iw * scale))))
        nh = max(4, min(h, int(round(ih * scale))))
        small = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
        q = small.quantize(colors=max(2, min(64, max_colors)), method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        qpal = q.getpalette() or [255, 255, 255]
        qpx = q.load()
        used: dict[int, int] = {}
        pal_hex: list[str] = []
        runs: list[str] = []
        for py in range(nh):
            px = 0
            while px < nw:
                ri = qpx[px, py]
                if ri not in used:
                    used[ri] = len(pal_hex) + 1
                    pal_hex.append(_rgb_to_hex3(qpal[ri * 3], qpal[ri * 3 + 1], qpal[ri * 3 + 2]))
                ci = used[ri]
                run = 1
                while px + run < nw and qpx[px + run, py] == ri:
                    run += 1
                runs.append(f"{run}x{ci}")
                px += run
        uri = f"data:image/rle,{nw}x{nh};" + ",".join(pal_hex) + ";" + ",".join(runs)
        disp_w = min(240, max(48, nw * 3))
        disp_h = min(160, max(36, nh * 3))
        return uri, disp_w, disp_h
    except Exception:
        return None


def _unwrap_media_blocks(css: str) -> str:
    """Keep inner rules of screen/all @media blocks and strip @font-face/@keyframes."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"@(?:keyframes|-webkit-keyframes|font-face|charset|import|supports|namespace)\b[^{;]*(\{[^{}]*(\{[^{}]*\}[^{}]*)*\}|;)", "", css, flags=re.I)
    # Unwrap simple @media { ... } blocks
    def _unwrap(m: re.Match[str]) -> str:
        cond = m.group(1).lower()
        if "print" in cond:
            return ""
        return m.group(2)
    for _ in range(2):
        css = re.sub(r"@media([^{]*)\{((?:[^{}]|\{[^{}]*\})*)\}", _unwrap, css, flags=re.I)
    return css


def _filter_css(raw_css: str, max_rules: int = 500) -> str:
    css = _unwrap_media_blocks(raw_css)
    out_rules: list[str] = []
    for m in re.finditer(r"([^{}]+)\{([^{}]+)\}", css):
        sel_raw = re.sub(r"\s+", " ", m.group(1)).strip()
        if not sel_raw or sel_raw.startswith("@"):
            continue
        # Use tail simple selector for compound selectors (e.g. ".hero .title" -> ".title")
        first_sel = sel_raw.split(",")[0].strip()
        tail_sel = re.split(r"[\s>+~]+", first_sel)[-1].strip()
        tail_sel = re.sub(r"::?(?:before|after|hover|focus|active|visited|first-child|last-child|nth-child\([^)]*\))", "", tail_sel).strip()
        if not tail_sel:
            continue
        kept: list[str] = []
        for d in m.group(2).split(";"):
            if ":" not in d:
                continue
            prop, val = d.split(":", 1)
            prop = prop.strip().lower()
            val = re.sub(r"\s*!important\s*", "", val, flags=re.I)
            val = re.sub(r"\s+", " ", val).strip()
            if not prop or not val:
                continue
            if prop.startswith("--") or prop in SUPPORTED_CSS_PROPS:
                if prop in ("border-radius", "padding", "margin", "font-size", "gap"):
                    vm = re.match(r"^(-?\d+(?:\.\d+)?)", val)
                    if vm:
                        val = vm.group(1)
                kept.append(f"{prop}:{val}")
        if kept:
            out_rules.append(f"{tail_sel}{{{';'.join(kept)};}}")
            if len(out_rules) >= max_rules:
                break
    return "".join(out_rules)


class _ScratchHTMLSimplifier(HTMLParser):
    def __init__(
        self,
        base_url: str,
        parts_by_loc: dict[str, tuple[str, bytes]],
        parts_by_cid: dict[str, tuple[str, bytes]],
        img_w: int,
        img_h: int,
        max_images: int,
    ) -> None:
        super().__init__(convert_charrefs=False)
        self.base_url = base_url
        self.parts_by_loc = parts_by_loc
        self.parts_by_cid = parts_by_cid
        self.img_w = img_w
        self.img_h = img_h
        self.max_images = max_images
        self.img_count = 0
        self.title = ""
        self.css_chunks: list[str] = []
        self.body_parts: list[str] = []
        self._drop_stack: list[str] = []
        self._in_title = False
        self._in_style = False
        self._in_body = False
        self._saw_body = False
        self._buf: list[str] = []

    def _lookup_part(self, ref: str) -> tuple[str, bytes] | None:
        if not ref:
            return None
        if ref.startswith("cid:"):
            return self.parts_by_cid.get(ref[4:].strip().strip("<>"))
        if ref in self.parts_by_loc:
            return self.parts_by_loc[ref]
        abs_url = urljoin(self.base_url, ref) if self.base_url else ref
        if abs_url in self.parts_by_loc:
            return self.parts_by_loc[abs_url]
        base_name = ref.split("?")[0].split("#")[0].rsplit("/", 1)[-1]
        if base_name:
            for k, v in self.parts_by_loc.items():
                if k.split("?")[0].rsplit("/", 1)[-1] == base_name:
                    return v
        return None

    def _resolve_img_src(self, src: str) -> tuple[str, int, int] | None:
        if self.img_count >= self.max_images:
            return None
        img_bytes: bytes | None = None
        if src.startswith("data:image/px,"):
            self.img_count += 1
            return src, self.img_w * 4, self.img_h * 4
        if src.startswith("data:image/"):
            m = re.match(r"^data:image/[^;]+;base64,(.+)$", src, flags=re.S | re.I)
            if m:
                try:
                    img_bytes = base64.b64decode(m.group(1).strip())
                except Exception:
                    img_bytes = None
        else:
            part = self._lookup_part(src)
            if part and part[0].startswith("image/"):
                img_bytes = part[1]
        if not img_bytes:
            return None
        res = _image_bytes_to_data_px(img_bytes, w=self.img_w, h=self.img_h)
        if not res:
            return None
        self.img_count += 1
        return res

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        ad = {k.lower(): (v or "") for k, v in attrs}
        if t == "title":
            self._in_title = True
            self._buf = []
            return
        if t == "style":
            self._in_style = True
            self._buf = []
            return
        if t == "link" and "stylesheet" in ad.get("rel", "").lower():
            part = self._lookup_part(ad.get("href", ""))
            if part and "css" in part[0]:
                self.css_chunks.append(_decode_bytes(part[1]))
            return
        if t in ("script", "noscript", "svg", "iframe", "object", "embed", "template"):
            self._drop_stack.append(t)
            return
        if self._drop_stack:
            return
        if t == "body":
            self._in_body = True
            self._saw_body = True
            return
        if t not in KEEP_TAGS:
            return
        if t == "img":
            res = self._resolve_img_src(ad.get("src", ""))
            if res:
                px_uri, dw, dh = res
                self.body_parts.append(f'<img src="{px_uri}" width="{dw}" height="{dh}">')
            else:
                alt = ad.get("alt", "").strip()
                if alt:
                    self.body_parts.append(f"<p>[画像: {alt.replace('<', '&lt;').replace('>', '&gt;')}]</p>")
            return

        kept_attrs: list[str] = []
        for k in ("id", "class", "href", "value", "width", "height", "type", "placeholder", "style"):
            if ad.get(k):
                val = ad[k].replace("\r", " ").replace("\n", " ").replace('"', "'")
                kept_attrs.append(f'{k}="{val}"')
        for bool_k in ("checked", "open"):
            if bool_k in ad:
                kept_attrs.append(bool_k)
        attr_str = (" " + " ".join(kept_attrs)) if kept_attrs else ""
        self.body_parts.append(f"<{t}{attr_str}>")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.title = re.sub(r"\s+", " ", "".join(self._buf)).strip()
            self._in_title = False
            self._buf = []
            return
        if t == "style":
            self.css_chunks.append("".join(self._buf))
            self._in_style = False
            self._buf = []
            return
        if self._drop_stack:
            if t == self._drop_stack[-1]:
                self._drop_stack.pop()
            return
        if t == "body":
            self._in_body = False
            return
        if t in KEEP_TAGS and t not in VOID_TAGS:
            self.body_parts.append(f"</{t}>")

    def handle_data(self, data: str) -> None:
        if self._in_title or self._in_style:
            self._buf.append(data)
            return
        if self._drop_stack:
            return
        if self._in_body or not self._saw_body:
            cleaned = re.sub(r"\s+", " ", data)
            if cleaned.strip():
                self.body_parts.append(cleaned.replace("<", "&lt;").replace(">", "&gt;"))

    def handle_entityref(self, name: str) -> None:
        self.handle_data(unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        self.handle_data(unescape(f"&#{name};"))

    def build_html(self) -> str:
        filtered_css = _filter_css("\n".join(self.css_chunks))
        safe_title = re.sub(r"[\r\n<>]+", " ", self.title or "MHTMLページ").strip()
        parts = [f"<!DOCTYPE html><html><head><title>{safe_title}</title>"]
        if filtered_css:
            parts.append(f"<style>{filtered_css}</style>")
        parts.append("</head><body>")
        parts.append("".join(self.body_parts))
        parts.append("</body></html>")
        return re.sub(r"[\r\n]+", " ", "".join(parts)).strip()


def convert_html_to_lines(
    html_text: str,
    source_url: str,
    parts_by_loc: dict[str, tuple[str, bytes]] | None = None,
    parts_by_cid: dict[str, tuple[str, bytes]] | None = None,
    img_w: int = 32,
    img_h: int = 20,
    max_images: int = 8,
    chunk_size: int = 800,
) -> tuple[list[str], dict[str, Any]]:
    parser = _ScratchHTMLSimplifier(
        base_url=source_url,
        parts_by_loc=parts_by_loc or {},
        parts_by_cid=parts_by_cid or {},
        img_w=img_w,
        img_h=img_h,
        max_images=max_images,
    )
    parser.feed(html_text)
    parser.close()
    out_html = parser.build_html()
    safe_url = re.sub(r"[\r\n]+", " ", source_url).strip()
    safe_title = re.sub(r"[\r\n]+", " ", parser.title or "Webページ").strip()

    enc_url = mhtml_escape(safe_url)
    enc_title = mhtml_escape(safe_title)
    enc_html = mhtml_escape(out_html)

    lines = [
        "MHTML_V2",
        f"URL:{enc_url}",
        f"TITLE:{enc_title}",
    ]
    for i in range(0, len(enc_html), chunk_size):
        lines.append("HTML:" + enc_html[i : i + chunk_size])

    stats = {
        "source_url": safe_url,
        "title": safe_title,
        "html_bytes": len(out_html.encode("utf-8")),
        "images_converted": parser.img_count,
        "lines": len(lines),
        "out_html": out_html,
    }
    return lines, stats


def convert_mhtml_to_lines(
    mhtml_path: pathlib.Path,
    img_w: int = 32,
    img_h: int = 20,
    max_images: int = 8,
    chunk_size: int = 800,
) -> tuple[list[str], dict[str, Any]]:
    raw = mhtml_path.read_bytes()
    msg = email.message_from_bytes(raw, policy=email.policy.default)

    parts_by_loc: dict[str, tuple[str, bytes]] = {}
    parts_by_cid: dict[str, tuple[str, bytes]] = {}
    html_candidates: list[tuple[int, str, str]] = []  # (size, url, html)

    if msg.is_multipart():
        for part in msg.walk():
            if part.is_multipart():
                continue
            ctype = (part.get_content_type() or "").lower()
            payload = part.get_payload(decode=True) or b""
            loc = (part.get("Content-Location") or "").strip()
            cid = (part.get("Content-ID") or "").strip().strip("<>")
            charset = part.get_content_charset()
            if loc:
                parts_by_loc[loc] = (ctype, payload)
            if cid:
                parts_by_cid[cid] = (ctype, payload)
            if ctype == "text/html":
                html_candidates.append((len(payload), loc or f"mhtml://{mhtml_path.name}", _decode_bytes(payload, charset)))
    else:
        payload = msg.get_payload(decode=True) or raw
        loc = (msg.get("Content-Location") or "").strip()
        charset = msg.get_content_charset()
        html_candidates.append((len(payload), loc or f"mhtml://{mhtml_path.name}", _decode_bytes(payload, charset)))

    if not html_candidates:
        raise ValueError(f"No text/html part found in {mhtml_path}")

    # Pick the largest text/html part as root document (skips tiny tracker/ad iframes)
    html_candidates.sort(key=lambda x: x[0], reverse=True)
    _, source_url, html_text = html_candidates[0]
    return convert_html_to_lines(
        html_text=html_text,
        source_url=source_url,
        parts_by_loc=parts_by_loc,
        parts_by_cid=parts_by_cid,
        img_w=img_w,
        img_h=img_h,
        max_images=max_images,
        chunk_size=chunk_size,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Convert .mhtml/.mht/.html to ScratchChrome MHTML_V2 .txt")
    ap.add_argument("input", type=pathlib.Path, help="Input .mhtml, .mht, or .html file")
    ap.add_argument("output", type=pathlib.Path, nargs="?", default=None, help="Output .txt file")
    ap.add_argument("--img-w", type=int, default=32, help="Max converted image width in pixels")
    ap.add_argument("--img-h", type=int, default=20, help="Max converted image height in pixels")
    ap.add_argument("--max-images", type=int, default=8, help="Max embedded images to convert")
    ap.add_argument("--chunk-size", type=int, default=800, help="Characters per HTML: line")
    args = ap.parse_args()

    inp = args.input
    out = args.output or inp.with_name(f"{inp.stem}_scratch.txt")
    lines, stats = convert_mhtml_to_lines(
        inp, img_w=args.img_w, img_h=args.img_h, max_images=args.max_images, chunk_size=args.chunk_size
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"Converted (MHTML_V2 PapaParse-safe): {inp.name} -> {out}")
    print(f"  Title   : {stats['title']}")
    print(f"  URL     : {stats['source_url']}")
    print(f"  Images  : {stats['images_converted']} (data:image/px)")
    print(f"  HTML    : {stats['html_bytes']:,} bytes across {stats['lines']} lines")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
