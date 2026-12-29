@echo off
chcp 65001 >nul
echo ====================================================================
echo  ScratchChrome Real Chromium (Blink + V8) Server を起動します
echo  フルデスクトップ 1080px 表示 / 単一スクロールバー / 全命令対応
echo ====================================================================
echo.
echo 1) 1クリック ライブプレイヤー: http://127.0.0.1:8765/play
echo 2) MHTML/HTTPS 変換機        : http://127.0.0.1:8765/mhtml_converter.html
echo.
py "%~dp0tools\chromium_server.py" --open
pause
