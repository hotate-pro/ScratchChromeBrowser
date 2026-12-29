#!/usr/bin/env python3
"""Creates samples/sample_jp.mhtml for testing the MHTML -> ScratchChrome pipeline."""
from __future__ import annotations

import io
import pathlib
from email.message import EmailMessage

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> int:
    out = ROOT / "samples" / "sample_jp.mhtml"
    out.parent.mkdir(parents=True, exist_ok=True)

    im = Image.new("RGB", (80, 48), (232, 240, 254))
    d = ImageDraw.Draw(im)
    d.rectangle((8, 8, 72, 40), fill=(26, 115, 232))
    d.ellipse((26, 12, 54, 36), fill=(251, 188, 4))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    html = """<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>MHTMLテスト記事 - 日本語ページ</title>
  <link rel="stylesheet" href="https://example.jp/style.css">
  <script>if (1 < 2 && 3 > 1) { alert("SHOULD_NOT_LEAK"); }</script>
  <!-- コメント内 > テスト -->
</head>
<body>
  <h1>MHTML変換テスト成功！</h1>
  <div class="card">
    <p>これは .mhtml ファイルから変換された日本語ページです。</p>
    <img src="https://example.jp/banner.png" alt="バナー画像">
  </div>
  <div class="note">CSS3 スタイルと画像がリスト経由で描画されます。</div>
</body>
</html>"""

    css = """
body { background: #f4f7fb; color: #202124; padding: 8px; }
h1 { color: #0b57d0; font-size: 18px; }
.card { background: #ffffff; border: 1px solid #dadce0; border-radius: 8px; padding: 8px; margin: 6px; }
.note { background: #e8f0fe; color: #1967d2; border-radius: 6px; padding: 6px; font-size: 11px; }
"""

    msg = EmailMessage()
    msg["From"] = "<Saved by ScratchChrome>"
    msg["Subject"] = "MHTML Test"
    msg["MIME-Version"] = "1.0"
    msg.make_related()

    p_html = EmailMessage()
    p_html.set_content(html, subtype="html", charset="utf-8")
    p_html["Content-Location"] = "https://example.jp/article.html"
    msg.attach(p_html)

    p_css = EmailMessage()
    p_css.set_content(css, subtype="css", charset="utf-8")
    p_css["Content-Location"] = "https://example.jp/style.css"
    msg.attach(p_css)

    p_img = EmailMessage()
    p_img.set_content(png_bytes, maintype="image", subtype="png")
    p_img["Content-Location"] = "https://example.jp/banner.png"
    msg.attach(p_img)

    out.write_bytes(bytes(msg))
    print(f"Wrote {out} ({out.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
