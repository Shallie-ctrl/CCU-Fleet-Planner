@echo off
setlocal
set "CCUROOT=%~dp0"
cd /d "%USERPROFILE%"
"%CCUROOT%runtime\python.exe" -B -X utf8 "%CCUROOT%diagnose.py"
pause
