#!/usr/bin/env python3
"""
Preloaded Japanese HTML5 + CSS3 + Modern JS (ES6–ES2024+) built-in websites
for ScratchChrome.
"""
from __future__ import annotations

BUILTIN_SITES: list[tuple[str, str, str]] = [
    (
        "chrome://newtab",
        "新しいタブ",
        """<!DOCTYPE html><html><head><title>新しいタブ</title>
<style>
:root{--accent:#1a73e8;--card:#ffffff;--ink:#202124;--sub:#5f6368;}
body{background:linear-gradient(180deg,#f8fbff,#eef3fd);color:var(--ink);font-size:13px;padding:12px;}
.hero{text-align:center;margin:8px 0;}
.logo{font-size:28px;font-weight:bold;color:#1a73e8;}
.clock{font-size:14px;color:var(--sub);margin:4px 0;}
.search{background:#fff;border:1px solid #dadce0;border-radius:16px;padding:8px 14px;margin:8px 24px;color:#5f6368;}
.grid{display:grid;grid-template-columns:3;gap:8px;margin:10px 8px;}
.tile{background:var(--card);border:1px solid #e0e3eb;border-radius:10px;padding:8px;text-align:center;color:#202124;}
.badge{font-size:11px;color:#1a73e8;font-weight:bold;}
</style></head><body>
<div class="hero">
<img src="img_logo" width="44" height="44">
<div class="logo">ScratchChrome</div>
<div id="clock" class="clock">日本語対応モダンブラウザ</div>
</div>
<div class="search"><button onclick="browser_omni">🔍 URLを入力 または ウェブ検索...</button><button onclick="html_paste">📋 統合型HTML貼付</button></div>
<div class="grid">
<div class="tile"><a href="https://search.scratch.jp">🔍 検索</a><div class="badge">search.jp</div></div>
<div class="tile"><a href="https://formslab.scratch.jp">📝 フォーム</a><div class="badge">全Input</div></div>
<div class="tile"><a href="https://jslab.scratch.jp">⚡ JSラボ</a><div class="badge">V8互換</div></div>
<div class="tile"><a href="https://css3.scratch.jp">🎨 CSS3</a><div class="badge">HTML5</div></div>
<div class="tile"><a href="https://news.scratch.jp">📰 ニュース</a><div class="badge">news.jp</div></div>
<div class="tile"><a href="chrome://editor">💻 編集</a><div class="badge">エディタ</div></div>
</div>
<script>
const el = document.getElementById("clock");
const d = new Date();
const pad = (n) => (n < 10 ? "0" + n : "" + n);
const msg = `ES2024+ 稼働中 | ${d.toLocaleTimeString()}`;
el.textContent = msg;
console.log("NewTab ready:", msg);
</script></body></html>""",
    ),
    (
        "https://search.scratch.jp",
        "Scratch検索",
        """<!DOCTYPE html><html><head><title>Scratch検索</title>
<style>
body{background:#ffffff;color:#202124;padding:10px;}
h1{color:#1a73e8;font-size:20px;margin:4px 0;}
.bar{background:#f1f3f4;border:1px solid #dadce0;border-radius:12px;padding:6px 10px;margin:6px 0;}
.res{border:1px solid #e8eaed;border-radius:8px;padding:7px;margin:6px 0;background:#fbfdff;}
.url{color:#137333;font-size:10px;}
.desc{color:#5f6368;font-size:11px;}
</style></head><body>
<h1>Scratch検索</h1>
<div class="bar"><button id="qbtn" onclick="doFilter()">🔍 検索キーワードを変更</button><button onclick="browser_omni">🌐 URLまたは検索語を入力</button></div>
<div id="stat" class="desc">全5件の日本語サイトを表示中</div>
<div id="results">
<div class="res"><a href="https://gallery.scratch.jp">画像ギャラリー - SVG・PNG・Canvas描画</a><div class="url">https://gallery.scratch.jp</div><div class="desc">高解像度ビットマップ、データURL画素描画、Canvas2D図形。</div></div>
<div class="res"><a href="https://jslab.scratch.jp">JSラボ - ES2024+ 実行テスト</a><div class="url">https://jslab.scratch.jp</div><div class="desc">アロー関数、クラス、分割代入、map/filter/reduce、JSON、DOM操作。</div></div>
<div class="res"><a href="https://css3.scratch.jp">CSS3 &amp; HTML5 ショーケース</a><div class="url">https://css3.scratch.jp</div><div class="desc">Flexbox、Grid、CSS変数、グラデーション、角丸、影、テーブル。</div></div>
<div class="res"><a href="https://news.scratch.jp">日本語ニュース＆天気</a><div class="url">https://news.scratch.jp</div><div class="desc">最新テクノロジー、Scratch、天気予報をJSで切替表示。</div></div>
<div class="res"><a href="chrome://editor">HTML/CSS/JS ライブエディタ</a><div class="url">chrome://editor</div><div class="desc">自分で書いたコードをその場でブラウザ描画！</div></div>
</div>
<script>
const items = [
  {t:"画像ギャラリー",u:"https://gallery.scratch.jp",d:"SVG/PNG/Canvas2D描画デモ"},
  {t:"JSラボ ES2024+",u:"https://jslab.scratch.jp",d:"最新JavaScript互換エンジン"},
  {t:"CSS3 HTML5",u:"https://css3.scratch.jp",d:"Flex/Grid/var()/グラデーション"},
  {t:"日本語ニュース",u:"https://news.scratch.jp",d:"カテゴリ切替＆天気ポータル"},
  {t:"ライブエディタ",u:"chrome://editor",d:"カスタムHTML5を即座に実行"}
];
function doFilter(){
  const q = prompt("検索語を入力 (空で全件):");
  const hit = q ? items.filter(x => x.t.includes(q) || x.d.includes(q)) : items;
  document.getElementById("stat").textContent = `検索結果: ${hit.length}件`;
  console.log("Search:", q, "hits:", hit.length);
}
</script></body></html>""",
    ),
    (
        "https://gallery.scratch.jp",
        "画像ギャラリー",
        """<!DOCTYPE html><html><head><title>画像ギャラリー</title>
<style>
body{background:#f4f7fb;color:#202124;padding:8px;}
h1{font-size:18px;color:#0b57d0;margin:4px 0;}
.grid{display:grid;grid-template-columns:2;gap:8px;margin:6px 0;}
.card{background:#fff;border:1px solid #d7e0ef;border-radius:10px;padding:6px;text-align:center;}
.cap{font-size:11px;color:#444746;margin:3px 0;}
</style></head><body>
<h1>画像ギャラリー (PNG / Bitmap / Canvas)</h1>
<div class="grid">
<div class="card"><img src="img_fuji" width="120" height="72"><div class="cap">富士山と桜</div></div>
<div class="card"><img src="img_space" width="120" height="72"><div class="cap">宇宙と惑星</div></div>
<div class="card"><img src="img_cat" width="120" height="72"><div class="cap">マスコット猫</div></div>
<div class="card"><img src="img_city" width="120" height="72"><div class="cap">夜景シティ</div></div>
</div>
<div class="card">
<div class="cap">Canvas 2D &amp; データURL画素描画デモ</div>
<canvas id="cv" width="280" height="60"></canvas>
<img src="data:image/px,8x4;#e53935,#fb8c00,#fdd835,#43a047,#1e88e5,#8e24aa,#d81b60,#00acc1;#fff,#e53935,#fb8c00,#fdd835,#43a047,#1e88e5,#8e24aa,#fff;#00acc1,#1e88e5,#43a047,#fdd835,#fb8c00,#e53935,#000,#fff;#202124,#5f6368,#9aa0a6,#dadce0,#f1f3f4,#1a73e8,#34a853,#fbbc04" width="160" height="32">
</div>
<script>
const cv = document.getElementById("cv");
const ctx = cv.getContext("2d");
ctx.fillStyle = "#e8f0fe";
ctx.fillRect(0, 0, 280, 60);
ctx.fillStyle = "#1a73e8";
ctx.fillRect(10, 10, 60, 40);
ctx.fillStyle = "#ea4335";
ctx.beginPath();
ctx.arc(120, 30, 18, 0, 6.28);
ctx.fill();
ctx.fillStyle = "#34a853";
ctx.fillRect(160, 18, 90, 24);
ctx.fillStyle = "#ffffff";
ctx.fillText("Canvas2D!", 175, 34);
console.log("Gallery Canvas2D rendered");
</script></body></html>""",
    ),
    (
        "https://formslab.scratch.jp",
        "HTML5全Input実験室",
        """<!DOCTYPE html><html><head><title>HTML5全Input実験室</title>
<style>
body{background:linear-gradient(180deg,#f5f8ff,#e9f0fc);color:#1f2430;padding:8px;}
h1{font-size:17px;color:#0b57d0;margin:4px 0;}
.card{background:#ffffff;border:1px solid #d0d7e4;border-radius:8px;padding:7px;margin:5px 0;}
.row{display:flex;gap:6px;margin:4px 0;}
.lbl{font-size:10px;color:#5f6368;}
</style></head><body>
<h1>📝 HTML5 全 Input / フォーム完全対応ラボ</h1>
<form action="search://" method="get">
<div class="card">
<div class="lbl">text / search / password / email / url / tel</div>
<input id="in_txt" name="q" type="text" placeholder="テキスト入力..." value="">
<input id="in_srch" name="s" type="search" placeholder="検索キーワード..." value="">
<input id="in_pw" name="pw" type="password" value="secret12">
<input id="in_em" name="em" type="email" placeholder="name@example.com" value="">
</div>
<div class="card">
<div class="lbl">number / date / time / color / range / file / hidden</div>
<input id="in_num" name="age" type="number" min="0" max="120" value="25">
<input id="in_dt" name="day" type="date" value="2026-12-30">
<input id="in_tm" name="tm" type="time" value="14:30">
<input id="in_col" name="color" type="color" value="#1a73e8">
<input id="in_rng" name="vol" type="range" min="0" max="100" step="5" value="65">
<input id="in_file" name="file" type="file" value="">
<input name="csrf" type="hidden" value="sc30_ok">
</div>
<div class="card">
<div class="lbl">checkbox / radio (排他) / select / textarea</div>
<input id="in_chk" name="agree" type="checkbox" checked>利用規約に同意する
<div class="row">
<input name="plan" type="radio" value="free" checked>無料
<input name="plan" type="radio" value="pro">プロ
<input name="plan" type="radio" value="biz">法人
</div>
<select id="in_sel" name="lang">
<option value="ja" selected>日本語</option>
<option value="en">English</option>
<option value="ko">한국어</option>
</select>
<textarea id="in_ta" name="note" placeholder="複数行メモを入力..."></textarea>
</div>
<div class="row">
<input type="submit" value="送信 (GETシリアライズ)">
<input type="reset" value="リセット">
</div>
</form>
</body></html>""",
    ),
    (
        "https://jslab.scratch.jp",
        "JSラボ V8互換",
        """<!DOCTYPE html><html><head><title>JSラボ V8互換</title>
<style>
body{background:#181a20;color:#e8eaed;padding:8px;}
h1{color:#8ab4f8;font-size:16px;margin:4px 0;}
.box{background:#23262f;border:1px solid #3c4043;border-radius:8px;padding:6px;margin:4px 0;font-size:10px;}
</style></head><body>
<h1>⚡ V8互換 汎用JSエンジン ライブ検証</h1>
<div id="out1" class="box">実行待機中...</div>
<div id="out2" class="box">実行待機中...</div>
<div id="out3" class="box">実行待機中...</div>
<div id="out4" class="box">実行待機中...</div>
<div id="out5" class="box">実行待機中...</div>
<div id="secret" class="box" style="display:none">display:none で非表示</div>
<div class="box"><button onclick="runLab()">▶ もう一度JSを実行</button><button onclick="toggleSecret()">👁 非表示要素を切替</button></div>
<script>
function calcTri(n) {
  let acc = 0;
  for (let i = 1; i <= n; i++) {
    acc += i;
  }
  return acc;
}
function runLab() {
  const nums = [2, 3, 4, 5, 6];
  const sq = nums.map(x => x * x);
  const big = nums.filter(x => x >= 4);
  const sum = nums.reduce((a, b) => a + b, 0);
  const tri = calcTri(10);
  const obj = { ok: true, ver: 3 };
  const j = JSON.stringify(obj);
  const root = Math.sqrt(144);
  localStorage.setItem("sc_ver", "3.0");
  const lv = localStorage.getItem("sc_ver");
  document.getElementById("out1").textContent = `map/filter: [${sq.join(",")}] / [${big.join(",")}]`;
  document.getElementById("out2").textContent = `reduce sum=${sum} | for calcTri(10)=${tri}`;
  document.getElementById("out3").textContent = `Math.sqrt(144)=${root} | 2**5=${2 ** 5}`;
  document.getElementById("out4").textContent = `JSON=${j} | LS=${lv}`;
  const grade = tri === 55 ? "ALL PASS" : "CHECK";
  document.getElementById("out5").textContent = `判定: ${grade} (ハードコード無し実演算)`;
  console.log("JSLab:", grade, sum, tri, j);
}
function toggleSecret() {
  document.getElementById("secret").style.display = "block";
}
runLab();
</script></body></html>""",
    ),
    (
        "https://css3.scratch.jp",
        "CSS3 & HTML5",
        """<!DOCTYPE html><html><head><title>CSS3 & HTML5</title>
<style>
:root{--brand:#673ab7;--ok:#2e7d32;}
body{background:#fafafa;color:#212121;padding:8px;}
h1{color:var(--brand);font-size:18px;margin:4px 0;}
.grad{background:linear-gradient(90deg,#673ab7,#2196f3);color:#fff;border-radius:10px;padding:8px;margin:5px 0;font-weight:bold;}
.row{display:flex;gap:6px;margin:6px 0;}
.pill{background:#ede7f6;border:1px solid #b39ddb;border-radius:8px;padding:5px;color:#4527a0;font-size:11px;}
.card{background:#fff;border:1px solid #ddd;border-radius:8px;padding:6px;margin:5px 0;}
</style></head><body>
<h1>CSS3 &amp; HTML5 ショーケース</h1>
<div class="grad">線形グラデーション + 角丸 + CSS変数 var(--brand)</div>
<div class="row">
<div class="pill">Flex 1</div>
<div class="pill">Flex 2</div>
<div class="pill">Flex 3</div>
</div>
<div class="card">
<p>HTML5要素: <b>太字</b> / <i>斜体</i> / <u>下線</u> / <code>code()</code></p>
<progress value="75" max="100"></progress>
<img src="img_chart" width="200" height="58">
</div>
<table>
<tr><th>機能</th><th>対応</th></tr>
<tr><td>HTML5 DOM</td><td>○ 対応</td></tr>
<tr><td>CSS3 Flex/Grid</td><td>○ 対応</td></tr>
<tr><td>JS ES2024+</td><td>○ 対応</td></tr>
</table>
</body></html>""",
    ),
    (
        "https://news.scratch.jp",
        "日本語ニュース",
        """<!DOCTYPE html><html><head><title>日本語ニュース</title>
<style>
body{background:#f8f9fa;color:#202124;padding:8px;}
h1{font-size:17px;color:#c5221f;margin:4px 0;}
.tabs{display:flex;gap:6px;margin:6px 0;}
.item{background:#fff;border:1px solid #dadce0;border-radius:8px;padding:6px;margin:5px 0;}
.meta{font-size:10px;color:#5f6368;}
</style></head><body>
<h1>📰 日本語ニュース &amp; 天気</h1>
<div class="tabs">
<button onclick="showTech()">テック</button>
<button onclick="showWeather()">天気</button>
<button onclick="showAll()">すべて</button>
</div>
<div id="feed">
<div id="n1" class="item"><b>ScratchChrome 1.0 が公開されました</b><div class="meta">テック ・ 10分前</div></div>
<div id="n2" class="item"><b>東京の天気: 晴れ 18℃ / 降水10%</b><div class="meta">天気 ・ たった今</div></div>
<div id="n3" class="item"><b>日本語フォント描画とCanvas2Dに対応</b><div class="meta">テック ・ 1時間前</div></div>
</div>
<script>
function showTech(){
  document.getElementById("n1").textContent = "★ テック: ScratchChrome ES2024+ エンジン稼働";
  document.getElementById("n2").textContent = "★ テック: HTML5/CSS3/DOM/Canvas をネイティブ描画";
}
function showWeather(){
  document.getElementById("n1").textContent = "☀ 東京: 晴れ 18℃ 湿度45%";
  document.getElementById("n2").textContent = "⛅ 大阪: くもり 17℃ 湿度52%";
}
function showAll(){
  document.getElementById("n1").textContent = "ScratchChrome 1.0 が公開されました";
  document.getElementById("n2").textContent = "東京の天気: 晴れ 18℃ / 降水10%";
}
</script></body></html>""",
    ),
    (
        "https://corp.scratch.jp",
        "企業HPデモ",
        """<!DOCTYPE html><html><head><title>企業HPデモ</title>
<style>
:root{--primary:#0b57d0;--ink:#1f2430;--muted:#5f6368;}
body{background:#f5f7fb;color:var(--ink);padding:6px;}
.hdr{background:#ffffff;border-bottom:1px solid #d8e0ed;padding:6px;display:flex;gap:6px;}
.brand{font-size:13px;font-weight:bold;color:var(--primary);}
.hero{background:linear-gradient(90deg,#0b57d0,#3f83f8);color:#ffffff;border-radius:10px;padding:12px;text-align:center;box-shadow:0 2px 6px rgba(0,0,0,0.12);}
.htitle{font-size:16px;color:#ffffff;}
.hsub{font-size:10px;color:#e8f0fe;}
.grid3{display:grid;grid-template-columns:3;gap:6px;}
.scard{background:#ffffff;border:1px solid #d8e0ed;border-radius:8px;padding:7px;box-shadow:0 1px 3px rgba(0,0,0,0.06);}
.stitle{font-size:11px;color:var(--primary);}
.sdesc{font-size:9px;color:var(--muted);}
.faq{background:#ffffff;border:1px solid #d8e0ed;border-radius:8px;padding:6px;}
.formbox{background:#ffffff;border:1px solid #d8e0ed;border-radius:8px;padding:7px;}
.ftr{background:#1f2430;color:#e8eaed;padding:6px;text-align:center;font-size:9px;border-radius:6px;}
</style></head><body>
<header class="hdr">
<div class="brand">ACME 技術株式会社</div>
<a href="https://corp.scratch.jp">ホーム</a>
<a href="https://gallery.scratch.jp">実績</a>
<a href="https://news.scratch.jp">お知らせ</a>
</header>
<section class="hero">
<h1 class="htitle">次世代クラウドで未来を創る</h1>
<p class="hsub">企業向けHTML5・CSS3・MHTML・HTTPSブリッジ対応</p>
</section>
<div class="grid3">
<article class="scard"><h2 class="stitle">クラウド基盤</h2><p class="sdesc">高速・安全・高可用な分散設計。</p></article>
<article class="scard"><h2 class="stitle">AIデータ分析</h2><p class="sdesc">業務自動化と予測モデルを提供。</p></article>
<article class="scard"><h2 class="stitle">Web最適化</h2><p class="sdesc">日本語UIとモダン標準に対応。</p></article>
</div>
<table>
<tr><th>プラン</th><th>月額</th><th>サポート</th></tr>
<tr><td>スタンダード</td><td>9,800円</td><td>メール</td></tr>
<tr><td>エンタープライズ</td><td>要相談</td><td>24時間専任</td></tr>
</table>
<details class="faq" open>
<summary>よくある質問: HTTPSサイトは開けますか？</summary>
<p>はい。Python HTTPSブリッジを起動すれば実サイトも変換・表示できます。</p>
</details>
<section class="formbox">
<h2>お問い合わせ</h2>
<input type="text" placeholder="お名前を入力" value="">
<input type="checkbox" checked>プライバシーポリシーに同意する
<button onclick="alert('送信を受け付けました')">送信する</button>
</section>
<footer class="ftr">© 2026 ACME技術株式会社 All Rights Reserved.</footer>
</body></html>""",
    ),
    (
        "chrome://editor",
        "HTMLエディタ",
        """<!DOCTYPE html><html><head><title>統合型HTML コピペ＆エディタ</title>
<style>
body{background:#1e1e2e;color:#cdd6f4;padding:10px;}
h1{color:#89b4fa;font-size:16px;margin:4px 0;}
.box{background:#313244;border:1px solid #45475a;border-radius:8px;padding:8px;margin:6px 0;font-size:11px;}
</style></head><body>
<h1>💻 統合型HTML コピペ＆エディタ</h1>
<div class="box">他の人が作った単一ファイルHTML (&lt;style&gt; / &lt;script&gt; 込み) をそのまま Ctrl+V で貼り付けるだけで即描画できます！アドレスバーにそのまま貼ってもOKです。</div>
<button onclick="html_paste">📋 統合型HTMLをコピペして即描画 (Ctrl+V)</button>
<button onclick="html_sample">🎨 サンプル統合型サイトを描画</button>
<button onclick="html_export">📄 現在のHTMLをリストに出力</button>
<button onclick="runJs()">⚡ JSを直接実行</button>
<script>
function runJs(){
  const code = prompt("JSコードを入力:");
  if (code) {
    console.log("Exec:", code);
  }
}
</script></body></html>""",
    ),
]

# Extra strings appearing in Browser Chrome UI, dynamic internal pages, and menus
EXTRA_UI_TEXT = (
    "ScratchChrome 新しいタブ ブックマーク 履歴 設定 テーマ 開発者ツール "
    "ライト ダーク 戻る 進む 更新 ホーム 追加 削除 閉じる 検索 実行 完了 "
    "URLまたは検索語を入力 JavaScript エラー 警告 情報 出力 空 "
    "タブ上限(6)です ページ読込中 見つかりません 内部ページ "
    "chrome://bookmarks chrome://history chrome://settings "
    "★ ☆ ↻ ← → ＋ × ⋮ 🌙 ☀ 🔍 🖼 ⚡ 🎨 📰 💻 ✏ ▶ ○ ● ▲ ▼ "
    "・ 。 、 「 」 『 』 （ ） 【 】 ！ ？ ： ； ／ ＼ 〜 ー 　 "
    "０１２３４５６７８９ ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ "
    "ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ "
    "℃ ％ ＋ － ＝ ＜ ＞ ≤ ≥ ≠ ± × ÷ √ ∞ → ← ↑ ↓ "
    "日本語英語韓国語中国語画面文字画像描画色形線角丸影透明 "
    "設定変更 ブラウザ情報 バージョン エンジン 状態 正常 待機 準備 "
    "名前 値 件数 行 列 幅 高さ 位置 速度 時間 日付 曜日 "
    "保存 読込 消去 編集 作成 確認 取消 開く 戻る 進む 選択 "
    "一覧 詳細 比較 統計 結果 成功 失敗 既定 有効 無効 切替 "
    "現在 過去 未来 最新 人気 注目 全部 なし あり はい いいえ "
    "東京 大阪 京都 横浜 札幌 福岡 名古屋 仙台 晴れ 雨 雪 曇り 気温 湿度 "
    "機能 対応 非対応 テスト サンプル デモ 解説 説明 手順 操作 方法 "
    "マウス キーボード クリック スクロール 入力 出力 表示 非表示 "
    "MHTML読込 リストから描画 リストを表示 インポート 右クリック 変換 消去 "
    "保存済 記事 見出し 本文 詳細 概要 公開 発表 更新 登録 送信 受信 "
    "開発 設計 実装 検証 改善 修正 追加 削除 変更 確認 準備 完了 終了 "
    "開始 停止 再開 続行 中止 失敗 成功 正常 異常 警告 通知 連絡 質問 "
    "回答 説明 解説 案内 紹介 比較 評価 分析 調査 研究 学習 教育 練習 "
    "世界 日本 国内 海外 国際 社会 政治 経済 文化 歴史 科学 技術 環境 "
    "自然 宇宙 地球 海洋 山川 森林 動物 植物 食品 料理 健康 医療 生活 "
    "仕事 会社 企業 事業 商品 価格 市場 販売 購入 注文 予約 利用 無料 "
    "有料 会員 個人 団体 地域 都市 交通 電車 航空 道路 旅行 観光 宿泊 "
    "天気 予報 気温 湿度 降水 風速 地震 台風 安全 対策 注意 危険 緊急 "
    "画像 写真 動画 音声 音楽 映画 番組 放送 記事 新聞 雑誌 書籍 漫画 "
    "ゲーム 趣味 野球 足球 競技 試合 優勝 結果 記録 予定 日程 場所 "
    "人物 名前 年齢 住所 電話 番号 合計 平均 最大 最小 以上 以下 未満 "
    "重要 必要 可能 不可能 簡単 複雑 便利 快適 高速 低速 安定 最新 "
    "特別 限定 公式 専用 共通 一般 標準 基本 応用 実際 予定 目標 "
    "一二三四五六七八九十百千万億年月日週時分秒回件名個台本枚匹 "
    "大小高低長短新旧多少強弱明暗早遅近遠広狭重軽深浅正誤男女 "
    "上下左右前後内外中東西南北中央隅角面体部種品物事柄理由原因 "
    "方法手順状態性質条件範囲期間場合問題解決効果影響関係変化 "
    "📂 🗑 ⚙ ★ ☆ ✓ ● ○ ▲ ▼ ▶ ▾ ▸ • © ™ ® ¥ 命令容遅堅牢護話－＋貼付統合試即 "
    # High-frequency Joyo Kanji for corporate/news/tech/Wikipedia Japanese pages
    "株式会社有限合同会社代表取締社長副専務常務取締役監査役員部長課長係長主任担当社員"
    "企業経営事業業務戦略計画予算決算収益売上利益費用原価投資資金金融銀行証券保険税務"
    "法律規約契約権利義務責任承認許可申請届出証明登録認証設定管理運用保守監視改善革新"
    "技術製品機能仕様品質性能安全性信頼効率高速軽量拡張互換統合連携移行自動化最適化"
    "情報通信網接続端末画面表示操作入力出力保存読込検索閲覧送信受信共有同期暗号復号"
    "開発設計構築検証試験評価分析調査研究報告資料文書記録履歴統計数値図表画像動画音声"
    "顧客利用消費者提供販売購入注文決済配送在庫店舗工場支店本社営業広報採用求人教育研修"
    "案内説明解説質問回答相談連絡通知警告確認選択同意変更追加削除修正更新開始停止完了"
    "社会政治経済産業市場国際国内地域都市交通道路鉄道航空船舶旅行観光宿泊飲食医療健康"
    "環境自然資源気候天気温度湿度降水台風地震防災安全対策緊急避難救援支援協力交流文化"
    "歴史伝統芸術音楽映画書籍新聞雑誌記事見出し本文要約詳細目次一覧概要特徴実績事例"
    "未来現在過去世界地球宇宙海洋山川森林動物植物人間家族友人学校大学先生生徒学生卒業"
    "問題課題解決方法手順条件範囲期間対象目的理由原因結果影響関係変化成長発展創造挑戦"
    "重要必要可能簡単便利快適安定最新特別限定公式専用共通一般標準基本応用実際予定目標"
    "一二三四五六七八九十百千万億兆円年月日週時分秒回件名個台本枚匹冊箇所章節段項目"
    "大小高低長短新旧多少強弱明暗早遅近遠広狭重軽深浅正誤良悪真偽男女老幼親子兄弟姉妹"
    "上下左右前後内外中東西南北中央端隅角面体部種品物事柄言話語声力心手足目耳口頭顔身"
    "見聞思知考覚忘読写描作創使働休寝起歩走飛泳食飲買売貸借開閉出入起立座待会送届勝敗"
    "笑泣怒喜楽愛憎信疑望願祈学教習試練続止始終変替残消増減集散結合分切離守助救防犯"
    "赤青黄緑紫黒白灰茶銀金桃橙紺藍朱桜空海雲雪雨霧風雷光影熱冷温氷火水木土石鉄鋼紙"
    "布糸針刀車船機銃剣鐘鏡窓扉床壁屋根庭橋塔城館殿寺社駅港空港島半島大陸国都道府県市"
    "区町村郡島駅番地号階室席窓机椅子箱袋瓶皿杯鍋釜服靴帽子傘時計鍵灯電油塩砂糖米麦豆"
    "肉魚野菜果物卵乳茶酒水湯飯麺パン菓子花草葉枝幹根鳥犬猫馬牛豚羊熊狼狐狸亀蛇虫貝"
    # Additional high-frequency kanji for Japanese sites, profiles, news & Wikipedia
    "阿寛得取渡辺佐伊鈴高橋田中藤山岡松井林森池沢川村田野原谷島崎川口石黒白青赤坂港"
    "血液型所属誕生出身俳優女優監督脚本制作製作公開上映放送配信連載執筆著者出版受賞歴"
    "経歴業績作品一覧公式関連外部参考出典脚注索引編集閲覧履歴議論特別利用規約免責事項"
    "寄付連絡先言語翻訳辞書百科事典項目解説概要定義特徴歴史背景仕組み構造種類分類比較"
    "導入手順使い方応用例注意制限対応環境動作要件依存関係設定値引数返値例外処理同期非"
    "公式版最新版無料版有料版体験版試用版公開中受付中開催中販売中連載中放送中配信中"
    "東京都神奈川県埼玉県千葉県大阪府京都府兵庫県愛知県福岡県北海道宮城県広島県静岡県"
    "郵便番号番地丁目階号室電話携帯メール住所氏名性別年齢職業趣味特技資格免許経歴志望"
    "株式会社有限会社合同会社財団法人社団法人特定非営利活動法人国立大学私立大学研究所"
    "政治経済国際国内地域スポーツ芸能音楽映画アニメ漫画ゲーム科学医療教育グルメ旅行"
    "速報主要話題注目ランキング特集連載コラム解説インタビューレビュー評価口コミ体験談"
)


def _collect_jis_level1_kanji() -> list[str]:
    """Return all 2,965 JIS X 0208 Level-1 Kanji using stdlib cp932."""
    out: list[str] = []
    for hi in range(0x88, 0x99):
        for lo in range(0x40, 0xFD):
            if lo == 0x7F:
                continue
            if hi == 0x88 and lo < 0x9F:
                continue
            if hi == 0x98 and lo > 0x72:
                continue
            try:
                ch = bytes([hi, lo]).decode("cp932")
                if len(ch) == 1 and "\u4e00" <= ch <= "\u9fff":
                    out.append(ch)
            except Exception:
                pass
    return out


def collect_required_chars() -> set[str]:
    chars: set[str] = set()
    # ASCII printable
    for cp in range(0x20, 0x7F):
        chars.add(chr(cp))
    # Hiragana & Katakana
    for cp in range(0x3041, 0x3097):
        chars.add(chr(cp))
    for cp in range(0x30A1, 0x30FB):
        chars.add(chr(cp))
    # All 2,965 JIS X 0208 Level-1 Kanji
    for ch in _collect_jis_level1_kanji():
        chars.add(ch)
    # Multi-language scripts:
    # European Latin (French, German, Spanish, Portuguese, Italian, Polish, Turkish, Nordic, Czech...)
    for cp in range(0x00A1, 0x0180):
        chars.add(chr(cp))
    # Greek
    for cp in range(0x0391, 0x03CA):
        chars.add(chr(cp))
    # Cyrillic (Russian, Ukrainian...)
    for cp in range(0x0401, 0x0450):
        chars.add(chr(cp))
    for ch in "ёЁєЄїЇіІґҐ":
        chars.add(ch)
    # Arabic (basic letters)
    for cp in range(0x0621, 0x064B):
        chars.add(chr(cp))
    # High-frequency Simplified/Traditional Chinese web/UI characters
    for ch in (
        "这个们为说会时国来没着里么样给让对把过还从很都就也而但如所与和的了在是"
        "我有不人他她它你好请谢欢迎页网站搜索登录注册视频图片新闻体育科技游戏音乐"
        "电影书籍购物地图翻译邮箱设置帮助关于联系隐私条款版权发现推荐热门首查看更"
        "多返回下载上传分享评论点赞收藏订阅消息通知账号密码确认取消编辑删除保存创"
        "建开始结束成功失败错误载入中浏览"
    ):
        chars.add(ch)
    # High-frequency Korean Hangul syllables
    for ch in (
        "가각간갈감갑갓강개객거건걸검것게겨격견결경계고곡곤골공과관광교구국군굴궁권"
        "귀규균그극근글금급기긴길김까깨꺼꼬꾸꿈끝나낙난날남납낭내냉너넉널넓네녀년념"
        "녕노녹논놀농뇌누눈눌느는늘능니단달담답당대덕던덜덤데도독돈돌동돼되두둔둘드"
        "득든들등디따때떠또뚜뛰라락란랄람랍랑래랭러럭런럴럼럽레려력련렬령례로록론롤"
        "롱료루류륙률륭르른를름리릭린림립마막만말망맞매맥맨맹머먹먼멀메며면멸명모목"
        "몰몸못몽무묵문물미민밀믿바박반발밤밥방배백번벌범법베벽변별병보복본볼봉부북"
        "분불붕비빈빌빗사삭산살삼상새색생서석선설섬섭성세셔소속손솔송쇄쇠수숙순술숨"
        "숫쉬슈스슬습승시식신실심십싸쌍써쏘쓰씨아악안알암압앙애액야약양어억언얼엄업"
        "에여역연열염영예오옥온올옴옹와완왕왜외요욕용우욱운울움웅원월위유육윤율융으"
        "은을음응의이익인일임입있자작잔잘잠잡장재쟁저적전절점접정제조족존졸종좌죄주"
        "죽준줄중즉즐즘증지직진질짐집징짜째쩌쪼찌차착찬찰참창채책처척천철청체초촉총"
        "최추축춘출충취측층치칙친칠침칭카캐커컨컬컴케코콜콤콩쿠크큰클키타탁탄탈탐탑"
        "탕태택터테토통투트특티파판팔패퍼페편평포폭표푸품풍프플피필하학한할함합항해"
        "핵행향허헌험헤혀혁현혈협형혜호혹혼홀홍화확환활황회획효후훈훌휘휴흐흑흔흘흥"
        "희히힘"
    ):
        chars.add(ch)
    # Vietnamese accented Latin (Latin Extended Additional)
    for cp in range(0x1EA0, 0x1EFA):
        chars.add(chr(cp))
    # Thai basic letters, vowels, and tone marks
    for cp in range(0x0E01, 0x0E50):
        chars.add(chr(cp))
    # Additional high-frequency CJK / JIS Level-2 kanji
    for ch in (
        "鬱薔薇緻麺醬拉餃麺饅炒飯煎餅餡餅鍋貼麻辣火鍋豆腐皮蛋搾菜杏仁酥"
        "櫻桃苺檸柚橙柿栗桃杏棗梨梅枇杷柘榴檸檬葡萄橄欖林檎西瓜南瓜胡瓜"
        "茄子大根人参牛蒡蓮根生姜大蒜葱韮白菜菠菜芹菜茸椎茸舞茸松茸筍芋"
        "鯵鰯鮎鰹鮭鯖鯛蛸鱈鱧鰻鮪鯨鰹節蟹海老蝦貝牡蠣蛤帆立鮑烏賊雲丹"
        "狐狸狼熊豹虎獅子象犀河馬麒麟駱駝鹿猿猩々鼠兎栗鼠鼬狸狢蝙蝠鷹鷲"
        "鳶烏雀燕鶴鷺鴨雁鳩鴉鷺鳳凰麒麟龍竜蛇蛙亀蜥蜴蜘蛛蝶蜂蛾蛍蝉蜻蛉"
        "曖昧逡巡躊躇齟齬苛烈慷慨憤怒羨望嫉妬傲慢謙遜温和狡猾臆病勇敢繊細"
        "瀟洒優雅絢爛華麗質素簡潔荘厳神秘幻想懐古郷愁哀愁憂鬱愉悦歓喜陶酔"
        "瑕疵瑕瑾網羅悉皆俯瞰瞰覧乖離逡巡齟齬斡旋擁護糾弾弾劾罷免稟議捺印"
        "宛先郵便小包宅配便領収書請求書見積書契約書捺印印鑑署名捺印稟議"
        "繋繋がる捗る囁く呟く蹲る蹲踞佇む彷徨う睨む嘲る罵る労う犒う繕う"
        "軋む歪む捻る捏ねる掬う濯ぐ漱ぐ紡ぐ綴る絆繋紐釘鋏鋸鑿鉋槌釜鍋"
        "壺甕盃椀箸膳箪笥襖障子畳軒庇瓦棟梁柱桁垂木梯子欄干縁側床間"
    ):
        chars.add(ch)
    # Guaranteed UI & HTML5 form vector icons
    for ch in "📅🕒📝👁📋±🔍🌐★☀＋－×←→↻✓●○▼▶▾▸▲":
        chars.add(ch)
    # Extra UI & all built-in site text
    for ch in EXTRA_UI_TEXT:
        if ch >= " ":
            chars.add(ch)
    for url, title, html in BUILTIN_SITES:
        for ch in url + title + html:
            if ch >= " ":
                chars.add(ch)
    return chars
