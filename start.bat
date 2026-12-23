@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Avatar Arena - TikTok LIVE
where python >nul 2>nul
if not errorlevel 1 (
    python launch.py %*
    if errorlevel 1 pause
    exit /b
)
where py >nul 2>nul
if not errorlevel 1 (
    py -3 launch.py %*
    if errorlevel 1 pause
    exit /b
)
echo Python 3.10 ou superior e necessario.
pause
