@echo off
rem Double-click: the jigsaw demo in simulation, no robot needed. Opens the viewer (the GUI) in the browser.
rem The simulated pieces loop until you close this window or press Ctrl+C.
cd /d "%~dp0"
set SSL_CERT_FILE=
echo Starting the Reachy Jigsaw simulation. The viewer opens in your browser.
echo Click the page once so the browser allows sound. Stop with Ctrl+C or close this window.
uv run --no-sync jigsaw-demo --mode sim %*
echo.
pause
