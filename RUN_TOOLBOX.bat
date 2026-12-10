@echo off
title Portable PHP + SQL Live Toolbox
cd /d "%~dp0source"
python main.py
if errorlevel 1 (
    echo.
    echo [ERROR] Could not start tool. Press any key to exit.
    pause
)
