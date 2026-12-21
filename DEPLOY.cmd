@echo off
setlocal
cd /d "%~dp0" || exit /b 1
runtime\python.exe -B deploy.py %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" echo Abbruch. Details oben und in deploy.log
pause
exit /b %RESULT%
