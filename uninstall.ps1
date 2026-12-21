$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework
$homeDir=Join-Path $env:USERPROFILE '.ccu-fleet'
$pointer=Join-Path $homeDir 'installation.json'
$root=([IO.File]::ReadAllText($pointer)|ConvertFrom-Json).path
$exe=Join-Path $root 'FleetPlanner.exe'
$manifest=Join-Path $root 'manifest.json'
if(!(Test-Path -LiteralPath $exe) -or !(Test-Path -LiteralPath $manifest)){throw 'Installation nicht gefunden'}
if([Windows.MessageBox]::Show("CCU Fleet Planner aus $root entfernen? Persönliche Daten und Sicherungen bleiben erhalten.",'CLIN','YesNo') -ne 'Yes'){return}
$created=$false
$guard=[Threading.EventWaitHandle]::new($false,[Threading.EventResetMode]::AutoReset,'Local\CCU02Open',[ref]$created)
if(!$created -or (Test-Path (Join-Path $homeDir 'update-journal.json'))){[void][Windows.MessageBox]::Show('Zuerst Planer und Update beenden.');return}
$spec=[IO.File]::ReadAllText($manifest)|ConvertFrom-Json
$files=@()
foreach($prop in $spec.files.psobject.Properties){
 if($prop.Name -notmatch '^(runtime/|HangarImport/)?[\w .()+-]+$' -or $prop.Name.Contains('..')){throw 'Pfad im Manifest prüfen'}
 $f=Join-Path $root $prop.Name
 if(Test-Path -LiteralPath $f -PathType Leaf){
  if(((Get-Item -LiteralPath (Split-Path $f)).Attributes -band [IO.FileAttributes]::ReparsePoint) -or (Get-FileHash -LiteralPath $f).Hash -ne $prop.Value){throw 'Geänderte Programmdateien gefunden. Deinstallation gestoppt.'}
  $files+=$f
 }
}
& "$root\runtime\python.exe" -B -X utf8 "$root\connector.py" remove
if($LASTEXITCODE){throw 'Connector konnte nicht getrennt werden'}
$shell=New-Object -ComObject WScript.Shell
foreach($folder in @('Programs','DesktopDirectory')){
 $lnk=Join-Path ([Environment]::GetFolderPath($folder)) 'CCU Fleet Planner.lnk'
 if((Test-Path -LiteralPath $lnk) -and $shell.CreateShortcut($lnk).TargetPath -eq $exe){Remove-Item -LiteralPath $lnk}
}
$run='HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
if(((Get-ItemProperty -LiteralPath $run -ErrorAction SilentlyContinue).'CCU Fleet Planner') -eq ('"'+$exe+'"')){Remove-ItemProperty $run -Name 'CCU Fleet Planner'}
foreach($f in $files){Remove-Item -LiteralPath $f}
Remove-Item -LiteralPath $manifest
Remove-Item -LiteralPath $pointer
Remove-Item -LiteralPath 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\CLIN.CCUFleetPlanner'
$guard.Dispose()
