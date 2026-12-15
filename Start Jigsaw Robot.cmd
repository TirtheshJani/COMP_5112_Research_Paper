@echo off
rem Double-click: check the robot answers, open Reachy Mini Control, start the jigsaw demo on the real robot.
rem Uses the robot's name, not an IP, because the IP changes between networks (10.0.0.100 on 30 Nov,
rem 10.135.18.140 on 1 Dec). To force an address: Start Jigsaw Robot.cmd --host <IP>
cd /d "%~dp0"
set SSL_CERT_FILE=
set JIGSAW_HOST=reachy-mini.local

echo Checking the robot at %JIGSAW_HOST% ...
curl -s -m 5 http://%JIGSAW_HOST%:8000/api/daemon/status | findstr /c:running >nul
if errorlevel 1 (
    echo.
    echo The robot does not answer at %JIGSAW_HOST%.
    echo Check it is switched on and on the same Wi-Fi as this laptop, wait a minute, then run this again.
    echo For the simulation instead, double-click "Start Jigsaw Demo.cmd" and pass --mode sim.
    echo.
    pause
    exit /b 2
)
echo Robot found.

if exist "C:\Program Files\Reachy Mini Control\reachy-mini-control.exe" (
    echo Opening Reachy Mini Control ...
    start "" "C:\Program Files\Reachy Mini Control\reachy-mini-control.exe"
)

echo Starting the jigsaw demo on the robot. Stop it with Ctrl+C.
uv run --no-sync jigsaw-demo --mode robot --host %JIGSAW_HOST% %*
echo.
pause
