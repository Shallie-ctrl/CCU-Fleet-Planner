@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0" || exit /b 1
runtime\python.exe -B deploy.py %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" echo Abbruch. Details oben und in deploy.log
pause
exit /b %RESULT%
