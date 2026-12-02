@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 serve_3d.py
) else (
    python serve_3d.py
)
if errorlevel 1 (
    echo.
    echo CyberTwin-3D could not start. Install Python 3 and select "Add Python to PATH".
    pause
)
