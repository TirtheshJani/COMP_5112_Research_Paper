@echo off
cd /d "%~dp0"
set SSL_CERT_FILE=
uv run --no-sync jigsaw-demo %*
echo.
pause
