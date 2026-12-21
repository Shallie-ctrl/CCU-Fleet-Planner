@echo off
setlocal
cd /d "%~dp0"
echo Zuerst alle laufenden Fleet Planner im Tray beenden.
echo Testprofil ohne eigenen Hangar. Bitte keinen Autostart aktivieren.
set "CCU_HOME=%USERPROFILE%\.ccu-fleet-beta"
start "" "FleetPlanner.exe"
