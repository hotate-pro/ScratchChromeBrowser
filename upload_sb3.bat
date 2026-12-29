@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ================================================================
echo  ScratchChrome.sb3 -> 本家 Scratch プロジェクト直接上書きツール
echo  (.env の SCRATCH_PROJECT_ID / SCRATCH_USERNAME / SCRATCH_PASSWORD を使用)
echo ================================================================
echo.
py tools\upload_sb3.py
pause
