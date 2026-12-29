@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ================================================================
echo  ScratchChrome × scratchattach ライブ接続ランチャー
echo  Real Chromium (Blink + V8 + 1080px 表示) を本家Scratch / TurboWarpへ接続
echo ================================================================
echo.
echo [1] TurboWarp パブリッククラウド (Scratchログイン不要・高速)
echo     ※ 開くURLは必ず /editor を付けない https://turbowarp.org/ID を使ってください
echo [2] 本家 Scratch (scratch.mit.edu / 256文字×10変数ルール完全準拠)
echo.
set /p MODE="接続先を選択 [1 or 2] (default=1): "
if "%MODE%"=="" set MODE=1

set /p PID="プロジェクトID (数字のみ): "
if "%PID%"=="" (
  echo [ERROR] プロジェクトIDが未入力です。
  pause
  exit /b 1
)

echo.
echo [auto] Auto-Hybrid (通常サイト=Scratch内超軽量・YouTube等の複雑なサイトだけ自動でV8起動・デフォルト)
echo [dom] Scratch-First (外部HTML取得のみ・HTML/CSS/JS/スクロールはScratch内・超軽量)
echo [dl] Blink Display-List (常時 Real Chromium・高速)
echo [fb] コンパクトRLEラスタ (常時 Real Chromium・全ピクセル再現)
set /p RMODE="描画モード [auto, dom, dl, or fb] (default=auto): "
if "%RMODE%"=="" set RMODE=auto

if "%MODE%"=="2" (
  echo [OPEN] https://scratch.mit.edu/projects/%PID%/
  py tools\scratchattach_bridge.py --platform scratch --project-id "%PID%" --render-mode "%RMODE%"
) else (
  echo [OPEN] https://turbowarp.org/%PID%  ^(※ /editor なし!^)
  py tools\scratchattach_bridge.py --platform turbowarp --project-id "%PID%" --render-mode "%RMODE%"
)
pause
