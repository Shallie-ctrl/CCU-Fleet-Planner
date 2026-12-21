@echo off
setlocal
cd /d "%~dp0" || exit /b 1
chcp 65001 >nul
powershell.exe -NoProfile -STA -Command "& ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $pwd 'setup.ps1'))))"
if errorlevel 1 pause
