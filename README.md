# ScratchChrome 2.0 — Scratch 3.0 製 日本語対応モダン・マルチタブブラウザ

Official Scratch 3.0（コアブロック＋公式 `pen` 拡張機能のみ）で動作し、**フルデスクトップ 1080px 表示・単一インタラクティブスクロールバー（ドラッグ / ▲▼ / 矢印キー / W・S / Space）・ズーム切替（－ / ＋）** に対応した日本語マルチタブブラウザです。

## 4つの使い方（統合型HTMLコピペ対応！）

### 統合型HTMLをそのままコピペして描画（一番かんたん！）
見ている人が作った単一ファイル HTML（`<!DOCTYPE html>` + `<style>` + `<body>` + `<script>` 込み）を変換なしでそのまま表示できます。
- **本家 Scratch / TurboWarp 上**: ブックマークバーの **`HTML貼付`**（または新しいタブの **`📋 統合型HTML貼付`**、あるいはアドレスバーへ `<...` を直接 `Ctrl+V`）を押して貼り付けるだけ！
  - オフライン＆`scratchattach` では内蔵 HTML5/CSS3/JS エンジンが即座に描画します（CSS コメント・`@media`・子孫セレクタ・`flex-direction: column`・`+`/`-`/`*`/`/`・`++`/`+=`・`querySelector`・`.innerText`/`.value`/`.style`/`.addEventListener` に対応）。
  - ローカル `/play`（`☁ PING = 1`）では **`HTML:`** 経由で Real Chromium へ直接送信して完全描画します。
- **`/play` プレイヤーのボタン**: 上部の **「📋 統合型HTMLをコピペして描画」** モーダルから改行付き HTML を丸ごと貼り付けできます。
- **変換機（[mhtml_converter.html](file:///c:/Users/harut/OneDrive/画像/ドキュメント/Box/ScratchChromeBrowser/mhtml_converter.html)）**: 「統合型HTMLコードをそのままコピペして変換」欄からも `MHTML_FB1` / `MHTML_V2` `.txt` に変換できます。

### モードA：1クリック ライブプレイヤー（ローカル Real Chromium 接続・推奨）
TurboWarp の `/editor` ではクラウド変数が無効化されるため、専用のローカルプレイヤー（`/play`）を用意しています。
1. **[start_https_bridge.bat](file:///c:/Users/harut/OneDrive/画像/ドキュメント/Box/ScratchChromeBrowser/start_https_bridge.bat)** をダブルクリックします。
2. 自動で **`http://127.0.0.1:8765/play`** が開き、`dist/ScratchChrome.sb3` の読込・クラウド接続・緑の旗が自動実行されます。
3. アドレスバーから **Google 検索・Wikipedia・企業サイトなど本物の `https://` サイト** をフルデスクトップ 1080px 幅で閲覧・操作できます。
4. 変換済みの `_scratch.txt` も上部の **「📄 .txt を MHTML_IMPORT へ投入」** ボタンで 1 クリック表示できます。

### モードB：`scratchattach` ライブ接続モード（本家 Scratch / TurboWarp クラウド）
**公式 Scratch の制約（クラウド変数 10個まで・1変数 256桁の数字のみ）に完全準拠**（`☁ PING = 2`）。
1. `dist/ScratchChrome.sb3` を **本家 Scratch（`scratch.mit.edu`）** または **TurboWarp** にアップロードして共有します。
2. **[start_scratchattach.bat](file:///c:/Users/harut/OneDrive/画像/ドキュメント/Box/ScratchChromeBrowser/start_scratchattach.bat)** を起動します。
   - **TurboWarp（ログイン不要・高速）**: 必ず **`/editor` を付けない** `https://turbowarp.org/<ID>` を開いてください（`/editor` ではクラウド変数が無効になります）。
     ```powershell
     py tools\scratchattach_bridge.py --platform turbowarp --project-id <プロジェクトID>
     ```
   - **本家 Scratch（`scratch.mit.edu`）**:
     ```powershell
     py tools\scratchattach_bridge.py --platform scratch --project-id <プロジェクトID>
     ```
     認証情報は環境変数（`SCRATCH_USERNAME` / `SCRATCH_PASSWORD` または `SCRATCH_SESSION_ID`）、ローカル `.env`（git管理外）、または端末の非表示入力（`getpass`）から読み込みます。
3. 緑の旗を押すと `HELLO` ハンドシェイクが送信され、自動で接続されます。

### モードC：オフライン単体 + MHTML / HTTPS リスト読込モード
1. **[mhtml_converter.html](file:///c:/Users/harut/OneDrive/画像/ドキュメント/Box/ScratchChromeBrowser/mhtml_converter.html)**（または `convert_mhtml.bat` / `py tools\chromium_server.py https://...`）で `.mhtml` / `.mht` / `.html` / `https://` URL を変換します（`MHTML_FB1` は最大 2200px 長尺スクロール出力）。
2. `dist/ScratchChrome.sb3` の **`MHTML`** → **`リストを表示 (インポート用)`** → `MHTML_IMPORT` を右クリック→インポートし、**`リストから描画`**（または **`m`** キー）を押します。
3. 右端の **単一スクロールバー（ドラッグ・▲▼ボタン）** または **↑↓矢印 / W・S / Space キー** で上下スクロールできます。

## 主なファイル構成
- `dist/ScratchChrome.sb3` — Scratch 3.0 プロジェクト（100% 公式オペコード・クラウド変数 10/10 個・スリムUI 62px・ズーム `－`/`＋`・単一スクロールバー・スマート検索）
- `tools/chromium_server.py` — Real Headless Chromium CDP + `/play` ライブプレイヤー + HTTP API + WebSocket サーバー（`1080px` フルデスクトップ表示・ネイティブスクロールバー非表示）
- `start_https_bridge.bat` — 1クリック `/play` 起動バッチ
- `tools/scratchattach_bridge.py` / `start_scratchattach.bat` — `scratchattach` ライブブリッジ & ランチャー
- `mhtml_converter.html` — 単体 HTML5 変換機（`MHTML_FB1` / `MHTML_V2`）
