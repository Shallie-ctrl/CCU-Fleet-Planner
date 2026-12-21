@echo off
setlocal
cd /d "%~dp0"
runtime\python.exe restore.py
pause
