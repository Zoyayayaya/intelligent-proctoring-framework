@echo off
setlocal EnableExtensions
title Intelligent Proctoring - Server
cd /d "%~dp0"

set "PYTHON=%CD%\venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=%~dp0..\Intelligent-Proctoring-Detection-Framework\venv\Scripts\python.exe"
if not exist "%PYTHON%" for /f "delims=" %%P in ('where python 2^>nul') do if not defined PYTHON set "PYTHON=%%P"
set "APP_URL=http://127.0.0.1:5001/"

if not exist "%PYTHON%" (
    echo [ERROR] Python virtual environment not found:
    echo         %PYTHON%
    echo.
    echo Create it with:
    echo     python -m venv venv
    echo     venv\Scripts\python.exe -m pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

REM Already running? Just open the UI instead of starting a second camera.
netstat -ano | findstr ":5001" | findstr "LISTENING" >nul
if not errorlevel 1 (
    echo The proctoring server is already running.
    start "" "%APP_URL%"
    exit /b 0
)

REM MongoDB is required for registration and verification.
sc query MongoDB | find /i "RUNNING" >nul
if errorlevel 1 (
    echo [WARN] MongoDB is not running. Attempting to start the service...
    net start MongoDB >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Could not start MongoDB. Start it manually, then run this file again.
        pause
        exit /b 1
    )
)

echo ============================================================
echo   Intelligent Proctoring Detection Framework
echo ============================================================
echo   URL: %APP_URL%
echo.
echo   Keep this window open while proctoring.
echo   Press Ctrl+C or close this window to stop the server and
echo   release the camera and microphone.
echo ============================================================
echo.

REM Wait until Flask is listening, then open the default browser.
start "" /b powershell -NoProfile -WindowStyle Hidden -Command "for ($i = 0; $i -lt 120; $i++) { if (Get-NetTCPConnection -LocalPort 5001 -State Listen -ErrorAction SilentlyContinue) { Start-Process '%APP_URL%'; break }; Start-Sleep -Milliseconds 500 }"

"%PYTHON%" -u app.py

echo.
echo Server stopped. Camera and microphone have been released.
pause
