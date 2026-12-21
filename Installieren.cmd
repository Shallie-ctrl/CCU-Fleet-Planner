@echo off
setlocal
cd /d "%~dp0"
set "ZIEL=%LOCALAPPDATA%\CCU Fleet Planner"
if exist "%ZIEL%\FleetPlanner.exe" (
  echo Bitte vor der Aktualisierung den Planer im Infobereich beenden.
  choice /C JN /M "Vorhandene Programmdateien aktualisieren"
  if errorlevel 2 exit /b
)
runtime\python.exe updater.py
if errorlevel 1 goto fehler
powershell.exe -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut([IO.Path]::Combine([Environment]::GetFolderPath('Programs'),'CCU Fleet Planner.lnk'));$s.TargetPath=$env:ZIEL+'\FleetPlanner.exe';$s.WorkingDirectory=$env:ZIEL;$s.IconLocation=$env:ZIEL+'\CCU_Fleet_Planer.ico';$s.Save()"
if errorlevel 1 goto fehler
start "" "%ZIEL%\FleetPlanner.exe"
exit /b
:fehler
echo Installation fehlgeschlagen. FleetPlanner.exe kann auch direkt gestartet werden.
pause
