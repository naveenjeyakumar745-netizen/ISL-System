@echo off
setlocal
title ISL Real-Time Recognition System
cd /d "%~dp0"
if not exist "backend\app.py" (
    cd /d "c:\Users\navee\.gemini\antigravity-ide\scratch\isl-system"
)

echo ========================================================
echo   ISL Recognition System - Starting Backend Server
echo ========================================================

:: Free port 8080 if previously occupied
for /f "tokens=5" %%p in ('netstat -aon ^| findstr :8080 ^| findstr LISTENING') do (
    taskkill /F /PID %%p >nul 2>&1
)

set "PYTHON_EXE=C:\Users\navee\AppData\Local\Python\pythoncore-3.14-64\python.exe"
if not exist "%PYTHON_EXE%" (
    set "PYTHON_EXE=python"
)

echo [OK] Using Python: %PYTHON_EXE%
echo [OK] Starting Flask-SocketIO server...
echo [OK] Open in browser: http://localhost:8080/
echo.
echo ========================================================
echo   KEEP THIS WINDOW OPEN DURING YOUR DEMO/PRESENTATION!
echo   Press Ctrl+C to stop the server when finished.
echo ========================================================
echo.

"%PYTHON_EXE%" backend\app.py

if errorlevel 1 (
    echo.
    echo [ERROR] The server stopped with error code %errorlevel%.
    pause
)
