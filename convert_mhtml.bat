@echo off
chcp 65001 >nul
if "%~1"=="" (
  echo [使い方] .mhtml ファイルをこの convert_mhtml.bat にドラッグ＆ドロップしてください。
  pause
  exit /b 1
)
py "%~dp0tools\mhtml_to_scratch.py" "%~1"
echo.
pause
