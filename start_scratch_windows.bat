@echo off
chcp 65001 >nul
cd /d "%~dp0"
set DISABLE_TW_MIRROR=1
set PORT=8765
set PYTHONUTF8=1
echo ================================================================
echo  ScratchChrome Windows Bridge (Official Scratch Dedicated)
echo  Scratch : https://scratch.mit.edu/projects/1454858754/
echo  Health  : http://127.0.0.1:8765/health
echo  (TurboWarp は Render 側が担当するため DISABLE_TW_MIRROR=1)
echo ================================================================
echo.
py tools\scratchattach_bridge.py --platform scratch --project-id 1454858754 --render-mode auto
pause
