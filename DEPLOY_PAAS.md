# ScratchChrome × belmo.io デプロイガイド（Scratch-First / `scratchattach` 専用）

## コンセプト（技術実証）
サーバーには **超軽量な `scratchattach` ブリッジ（Chromium 不要 / メモリ 40 MB 未満）** だけを置きます。  
HTML5 解析・CSS3 レイアウト・JS 実行・ボタン・フォーム・タブ・履歴・ブックマーク・スクロール・内蔵サイト・統合型HTML貼付は **すべて Scratch の中でネイティブ処理**し、サーバーは **Scratch 単体では物理的に不可能な「外部 HTTP/HTTPS の生 HTML 取得」** だけを担当します（`CLD_KIND = 3` 256桁数値バースト送信）。

---

## belmo.io（Starter 無料枠: \$0 / 512 MB / スリープなし）手順
1. `ScratchChromeBrowser` を GitHub リポジトリに push。
2. [belmo.io](https://belmo.io/) で **New Service** → GitHub リポジトリを選択（[Dockerfile](Dockerfile) を自動検出）。
3. **Environment Variables** に以下を設定：
   | 変数名 | 必須 | 例 / 既定値 | 説明 |
   | --- | --- | --- | --- |
   | `SCRATCH_PROJECT_ID` | **必須** | `123456789` | 公開した Scratch / TurboWarp プロジェクトID（数字） |
   | `SCRATCH_PLATFORM` | 任意 | `turbowarp` | `turbowarp`（ログイン不要）または `scratch`（本家） |
   | `RENDER_MODE` | 任意 | `auto` | `auto`（通常=Scratch内超軽量・YouTube等の複雑なサイトだけ自動で512MB省メモリV8起動） / `dom` |
   | `MAX_DOM_CHARS` | 任意 | `4800` | 外部 HTML（画像・レイアウト込み）の最大文字数 |
   | `SCRATCH_USERNAME` | 本家時 | — | 本家 `scratch.mit.edu` 接続時のみ |
   | `SCRATCH_SESSION_ID` | 本家時 | — | 本家接続時の `scratchsessionsid`（または `SCRATCH_PASSWORD`） |
4. Deploy 完了後、**TurboWarp** の場合：
   - 必ず `/editor` を付けない URL（`https://turbowarp.org/<プロジェクトID>`）で開くとクラウド接続が有効になります。
   - 起動直後のホーム画面・内蔵サイト・HTML貼付・スクロールはすべて Scratch 内で完結し、外部 URL や検索語を入力したときだけ belmo.io 経由で取得して Scratch の HTML5 エンジンで描画します。

> [!TIP]
> `PORT` 環境変数が設定されている場合（belmo.io / Render の Web Service モード）、`scratchattach_bridge.py` は自動で `GET /` と `GET /health`（`200 OK`）の軽量ヘルスチェックも応答します。
