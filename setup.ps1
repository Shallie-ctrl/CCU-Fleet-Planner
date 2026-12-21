$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework, System.Windows.Forms
$root=$PWD.Path
$profileDir=Join-Path $env:USERPROFILE '.ccu-fleet'
$pointer=Join-Path $profileDir 'installation.json'
$dest=Join-Path $env:LOCALAPPDATA 'CLIN\CCU Fleet Planner'
if(Test-Path -LiteralPath $pointer){$dest=([IO.File]::ReadAllText($pointer)|ConvertFrom-Json).path}
elseif(Test-Path "$env:LOCALAPPDATA\CCU Fleet Planner\FleetPlanner.exe"){$dest="$env:LOCALAPPDATA\CCU Fleet Planner"}
[xml]$xml=@'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" Title="CLIN · Installation" Background="#101B26" Foreground="White" Width="640" SizeToContent="Height" WindowStartupLocation="CenterScreen" ResizeMode="NoResize">
<StackPanel Margin="28">
<TextBlock FontSize="23" Foreground="#E8C489" Text="CCU Fleet Planner by CLIN"/>
<TextBlock Text="Programmordner" Foreground="#64D7CC" Margin="0,18,0,6"/>
<DockPanel><Button Name="browse" DockPanel.Dock="Right" Padding="12,6" Content="Durchsuchen …"/><TextBox Name="folder" Padding="6"/></DockPanel>
<TextBlock Margin="0,12" TextWrapping="Wrap" Text="Wähle einen leeren Ordner oder deine bestehende Installation. Hangar und Wunschflotte bleiben im Benutzerprofil."/>
<CheckBox Foreground="White" Name="menu" IsChecked="True" Content="Im Startmenü anzeigen"/>
<CheckBox Foreground="White" Name="desk" Margin="0,8" Content="Desktop-Verknüpfung"/>
<CheckBox Foreground="White" Name="auto" Content="Mit Windows starten"/>
<CheckBox Foreground="White" Name="launch" Margin="0,8" IsChecked="True" Content="Nach der Installation öffnen"/>
<TextBlock Name="status" Foreground="#E8C489" TextWrapping="Wrap" Margin="0,10"/>
<StackPanel Orientation="Horizontal" HorizontalAlignment="Right"><Button IsCancel="True" Padding="16,8" Content="Abbrechen"/><Button Name="go" Background="#64D7CC" Padding="16,8" Margin="12,0,0,0" Content="Installieren"/></StackPanel>
</StackPanel></Window>
'@
$w=[Windows.Markup.XamlReader]::Load([Xml.XmlNodeReader]::new($xml))
function ui($key){$w.FindName($key)}
(ui folder).Text=$dest
$run='HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
(ui auto).IsChecked=[bool]((Get-ItemProperty -LiteralPath $run -ErrorAction SilentlyContinue).'CCU Fleet Planner')
(ui browse).Add_Click({
 $dialog=New-Object Windows.Forms.FolderBrowserDialog
 $dialog.Description='Übergeordneten Ordner auswählen'
 if($dialog.ShowDialog() -eq 'OK'){(ui folder).Text=Join-Path $dialog.SelectedPath 'CCU Fleet Planner'}
 $dialog.Dispose()
})
(ui go).Add_Click({
 try {
  $path=(ui folder).Text.Trim()
  if($path -notmatch '^[A-Za-z]:\\'){throw 'Lokalen Ordner mit Laufwerksbuchstaben wählen.'}
  $path=[IO.Path]::GetFullPath($path)
  (ui go).IsEnabled=$false
  (ui status).Text='Paket und Datenbank werden geprüft …'
  $w.Dispatcher.Invoke([Action]{},[Windows.Threading.DispatcherPriority]::Render)
  & "$root\runtime\python.exe" -X utf8 updater.py $path
  if($LASTEXITCODE){throw 'Installation abgebrochen. Planer im Tray schließen und Konsolenmeldung prüfen.'}
  $exe=Join-Path $path 'FleetPlanner.exe'
  & "$path\runtime\python.exe" -B -X utf8 "$path\connector.py" register
  if($LASTEXITCODE){[void][Windows.MessageBox]::Show('Connector in Mein Hangar erneut aktivieren.')}
  $shell=New-Object -ComObject WScript.Shell
  foreach($entry in @('Programs','DesktopDirectory')){
   $enabled=if($entry -eq 'Programs'){(ui menu).IsChecked}else{(ui desk).IsChecked}
   if($enabled){
    $link=$shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath($entry)) 'CCU Fleet Planner.lnk'))
    $link.TargetPath=$exe
    $link.WorkingDirectory=$path
    $link.IconLocation=Join-Path $path 'CCU_Fleet_Planer.ico'
    $link.Save()
   }
  }
  if((ui auto).IsChecked){[void](New-Item -Path $run -Force);Set-ItemProperty $run -Name 'CCU Fleet Planner' -Value ('"'+$exe+'"')}
  elseif($null -ne (Get-ItemProperty -LiteralPath $run -ErrorAction SilentlyContinue).'CCU Fleet Planner'){Remove-ItemProperty -LiteralPath $run -Name 'CCU Fleet Planner'}
  $reg='HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\CLIN.CCUFleetPlanner'
  [void](New-Item $reg -Force)
  Set-ItemProperty $reg DisplayName 'CCU Fleet Planner by CLIN'
  Set-ItemProperty $reg DisplayIcon $exe
  Set-ItemProperty $reg InstallLocation $path
  $scriptPath=Join-Path $path 'uninstall.ps1'
  $cmd="& ([scriptblock]::Create([IO.File]::ReadAllText('"+$scriptPath.Replace("'","''")+"')))"
  Set-ItemProperty $reg UninstallString ('powershell.exe -NoProfile -STA -EncodedCommand '+[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($cmd)))
  if((ui launch).IsChecked){Start-Process -FilePath $exe -WorkingDirectory $path}
  $w.Close()
 }catch{(ui status).Text=$_.Exception.Message;(ui go).IsEnabled=$true}
})
[void]$w.ShowDialog()
