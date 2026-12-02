# ISL Recognition System - PowerShell Startup Script
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "  ISL Recognition System - Starting Backend Server" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

$python = "$env:LOCALAPPDATA\Python\bin\python.exe"
if (-not (Test-Path $python)) {
    $python = "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\python.exe"
}
if (-not (Test-Path $python)) {
    $python = "python"
}

Write-Host "[OK] Using Python: $python" -ForegroundColor Gray
Write-Host "[OK] Starting server... browser will open automatically!" -ForegroundColor Green
Write-Host "Keep this window OPEN during your presentation. Press Ctrl+C to stop." -ForegroundColor Yellow
Write-Host ""

& $python backend/app.py
