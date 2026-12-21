$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase,System.IO.Compression.FileSystem
$root=$env:CLIN_ROOT
$homeDir=$env:CLIN_HOME
$url=$env:CLIN_URL
$base=$url.Split('#')[0]
Remove-Item Env:CLIN_URL
$position=Join-Path $homeDir 'window.json'
try {
$versionLabel=[IO.File]::ReadAllText((Join-Path $root 'VERSION')).Trim().Replace('-beta.', ' Beta ')
$layoutText=@'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" Title="CCU Fleet Planner by CLIN" WindowStyle="None" ResizeMode="CanResize" Width="1280" Height="820" MinWidth="820" MinHeight="540" Background="#0D131C" WindowStartupLocation="CenterScreen">
<WindowChrome.WindowChrome><WindowChrome CaptionHeight="0" ResizeBorderThickness="6" GlassFrameThickness="0" CornerRadius="0" UseAeroCaptionButtons="False"/></WindowChrome.WindowChrome>
<Window.Resources><Style TargetType="Button"><Setter Property="Background" Value="#182833"/><Setter Property="Foreground" Value="White"/><Setter Property="BorderThickness" Value="0"/><Setter Property="Padding" Value="13,5"/><Setter Property="Margin" Value="2"/></Style></Window.Resources>
<DockPanel Margin="6">
<DockPanel x:Name="bar" DockPanel.Dock="Top" Background="#101B26" Height="39">
<StackPanel DockPanel.Dock="Right" Orientation="Horizontal"><Button x:Name="tray" Content="In Tray"/><Button x:Name="mini" Content="─"/><Button x:Name="maxi" Content="□"/><Button x:Name="exitApp" Content="✕"/></StackPanel>
<Image x:Name="logo" Width="25" Margin="9,0"/><TextBlock Foreground="#E5BE85" VerticalAlignment="Center" FontWeight="SemiBold" Text="CLIN   /   CCU Fleet Planner     ·     vVERSION_LABEL"/>
</DockPanel>
<WrapPanel x:Name="tools" DockPanel.Dock="Top" Visibility="Collapsed" Orientation="Horizontal"><Button x:Name="back" Content="← Zum Planer"/><Button x:Name="prevSite" Content="←"/><Button x:Name="nextSite" Content="→"/><Button x:Name="reloadSite" Content="Neu laden"/><Button x:Name="homeSite" Content="Shop"/><Button x:Name="hang" Content="Hangar"/><Button x:Name="buy" Content="Buybacks"/><Button x:Name="readRows" Content="Diese Seite prüfen"/><Button x:Name="forget" Content="Sitzung trennen"/><Button x:Name="outside" Content="Extern öffnen"/><TextBlock x:Name="origin" Foreground="White" VerticalAlignment="Center"/></WrapPanel>
<Grid x:Name="contentArea"><TextBlock x:Name="progress" Foreground="White" FontSize="17" VerticalAlignment="Center" HorizontalAlignment="Center" Text="WebView2 wird vorbereitet …"/></Grid>
</DockPanel></Window>
'@
[xml]$layout=$layoutText.Replace('VERSION_LABEL',$versionLabel)
$win=[Windows.Markup.XamlReader]::Load([Xml.XmlNodeReader]::new($layout))
function part($n){$win.FindName($n)}
Add-Type -TypeDefinition 'using System.Runtime.InteropServices; public static class ClinApp { [DllImport("shell32.dll",CharSet=CharSet.Unicode)] public static extern int SetCurrentProcessExplicitAppUserModelID(string id); }'
[void][ClinApp]::SetCurrentProcessExplicitAppUserModelID('CLIN.CCUFleetPlanner')
$win.Icon=[Windows.Media.Imaging.BitmapFrame]::Create([uri](Join-Path $root 'CCU_Fleet_Planer.ico'))
(part logo).Source=$win.Icon
function maximize {if($win.WindowState -eq 'Maximized'){$win.WindowState='Normal'}else{$win.WindowState='Maximized'}}
(part bar).Add_MouseLeftButtonDown({param($sender,$eventArgs) if($eventArgs.ClickCount -eq 2){maximize}elseif($eventArgs.LeftButton -eq 'Pressed'){$win.DragMove()}})
(part maxi).Add_Click({maximize})
(part mini).Add_Click({$win.WindowState='Minimized'})
(part tray).Add_Click({$win.Hide()})
(part exitApp).Add_Click({$win.Close()})
if(Test-Path -LiteralPath $position){
 try{
 $b=Get-Content -LiteralPath $position -Raw|ConvertFrom-Json
 $area=[Windows.SystemParameters]::WorkArea
 $win.Width=[math]::Min([double]$b.Width,[double]$area.Width)
 $win.Height=[math]::Min([double]$b.Height,[double]$area.Height)
 if($b.Left -ge $area.Left -and $b.Top -ge $area.Top -and $b.Left+150 -lt $area.Right -and $b.Top+50 -lt $area.Bottom){
 $win.WindowStartupLocation='Manual';$win.Left=$b.Left;$win.Top=$b.Top
 }
 }catch{}
}
$win.Add_Closing({
 $bounds=$win.RestoreBounds
 try{@{Left=$bounds.Left;Top=$bounds.Top;Width=$bounds.Width;Height=$bounds.Height}|ConvertTo-Json|Set-Content -LiteralPath $position}catch{}
 try{
 $wc=[Net.WebClient]::new()
 $wc.Headers['Origin']=([uri]$base).GetLeftPart([UriPartial]::Authority)
 [void]$wc.UploadString(($base+'quit'),'POST','{}')
 }catch{}
})
$win.Show()
$ver='1.0.2903.40'
$dir=Join-Path $homeDir "WebView2-$ver"
$libs=@('lib/net462/Microsoft.Web.WebView2.Core.dll','lib/net462/Microsoft.Web.WebView2.Wpf.dll','runtimes/win-x64/native/WebView2Loader.dll')
[void][IO.Directory]::CreateDirectory($dir)
if(!(Test-Path -LiteralPath (Join-Path $dir 'ready'))){
 [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
 $file=Join-Path $dir 'sdk.zip'
 (New-Object Net.WebClient).DownloadFile("https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/$ver/microsoft.web.webview2.$ver.nupkg",$file)
 $zip=[IO.Compression.ZipFile]::OpenRead($file)
 try{foreach($lib in $libs){
 $dest=Join-Path $dir ([IO.Path]::GetFileName($lib))
 [IO.Compression.ZipFileExtensions]::ExtractToFile($zip.GetEntry($lib),$dest,$true)
 }}finally{$zip.Dispose();Remove-Item -LiteralPath $file}
}
foreach($lib in $libs){
 $dest=Join-Path $dir ([IO.Path]::GetFileName($lib))
 $sig=Get-AuthenticodeSignature -LiteralPath $dest
 if($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'CN=Microsoft Corporation,'){throw "Microsoft-Signatur fehlt: $dest"}
}
[IO.File]::WriteAllText((Join-Path $dir 'ready'),'ok')
$env:PATH="$dir;"+$env:PATH
[void][Reflection.Assembly]::LoadFrom((Join-Path $dir 'Microsoft.Web.WebView2.Core.dll'))
[void][Reflection.Assembly]::LoadFrom((Join-Path $dir 'Microsoft.Web.WebView2.Wpf.dll'))
[Microsoft.Web.WebView2.Core.CoreWebView2Environment]::SetLoaderDllFolderPath($dir)
function createView($profile){
 $v=[Microsoft.Web.WebView2.Wpf.WebView2]::new()
 $cp=[Microsoft.Web.WebView2.Wpf.CoreWebView2CreationProperties]::new()
 $cp.UserDataFolder=Join-Path $homeDir $profile
 $v.CreationProperties=$cp
 [void](part contentArea).Children.Add($v)
 return $v
}
$app=createView 'PlannerView'
$rsi=createView 'RsiView'
$rsi.Visibility='Collapsed'
$mmo=createView 'MmopixelView'
$mmo.Visibility='Collapsed'
$script:site=$rsi
$busyFile=Join-Path $homeDir 'shop.active'
function plannerView {
 $script:deadline=$null
 (part readRows).IsEnabled=$true
 $mmo.Visibility='Collapsed'
 $rsi.Visibility='Collapsed'
 (part tools).Visibility='Collapsed'
 $app.Visibility='Visible'
 Remove-Item -LiteralPath $busyFile -Force -ErrorAction SilentlyContinue
}
function showShop($address){
 $uri=[uri]$address
 if($uri.Scheme -ne 'https' -or !$uri.IsDefaultPort -or $uri.UserInfo){return}
 if($uri.Host -match '^(www\.)?mmopixel\.com$'){$script:site=$mmo}
 elseif($uri.Host -match '^([\w-]+\.)*robertsspaceindustries\.com$'){$script:site=$rsi}
 else{return}
 [IO.File]::WriteAllText($busyFile,'shop')
 $app.Visibility='Collapsed'
 $mmo.Visibility='Collapsed'
 $rsi.Visibility='Collapsed'
 $script:site.Visibility='Visible'
 (part tools).Visibility='Visible'
 (part origin).Text=$uri.Host
 (part readRows).Visibility=if($script:site -eq $rsi){'Visible'}else{'Collapsed'}
 if($script:site.Source -ne $uri){$script:site.Source=$uri}
}
function browserLogin {
 $answer=[Windows.MessageBox]::Show('Der Anbieter benötigt möglicherweise einen externen Browser. Die externe Sitzung bleibt dort. Anmeldeseite öffnen?','Anmeldung','YesNo')
 if($answer -eq 'Yes'){
  $login=if($script:site -eq $rsi){'https://robertsspaceindustries.com/en/connect'}else{'https://www.mmopixel.com/'}
  [void][Diagnostics.Process]::Start($login)
 }
}
function openRsi($path){showShop ('https://robertsspaceindustries.com/'+$path)}
(part prevSite).Add_Click({if($script:site.CanGoBack){$script:site.GoBack()}})
(part nextSite).Add_Click({if($script:site.CanGoForward){$script:site.GoForward()}})
(part reloadSite).Add_Click({if($script:site.CoreWebView2){$script:site.Reload()}})
(part homeSite).Add_Click({if($script:site -eq $rsi){openRsi 'en/pledge'}else{showShop 'https://www.mmopixel.com/'}})
(part outside).Add_Click({
 $u=$script:site.Source
 if($u.Scheme -eq 'https' -and !$u.Query -and !$u.Fragment -and $u.AbsolutePath -notmatch 'auth|token|payment|callback'){[void][Diagnostics.Process]::Start($u.AbsoluteUri)}
 else{browserLogin}
})
$mmo.Add_CoreWebView2InitializationCompleted({param($sender,$e)
 if(!$e.IsSuccess){(part origin).Text='Shop konnte nicht starten';return}
 $core=$sender.CoreWebView2
 $core.Settings.IsPasswordAutosaveEnabled=$false
 $core.Settings.IsGeneralAutofillEnabled=$false
 $core.Add_SourceChanged({param($sender,$e) if($script:site -eq $mmo){(part origin).Text=([uri]$sender.Source).Host}})
 $core.Add_NavigationStarting({param($sender,$e)
 if($e.Uri -ne 'about:blank' -and $e.Uri -notmatch '^https://([\w-]+\.)*mmopixel\.com/'){
  $e.Cancel=$true
  (part origin).Text='Externer Anbieter blockiert · Extern öffnen'
 }
 })
 $core.Add_NewWindowRequested({param($sender,$e)
 $e.Handled=$true
 if($e.IsUserInitiated -and $e.Uri -match '^https://(www\.)?mmopixel\.com/'){$sender.Navigate($e.Uri)}
 })
})
(part back).Add_Click({plannerView})
(part hang).Add_Click({openRsi 'account/pledges'})
(part buy).Add_Click({openRsi 'account/buy-back-pledges'})
(part forget).Add_Click({
 if($script:site.CoreWebView2){$script:site.CoreWebView2.CookieManager.DeleteAllCookies();$script:site.CoreWebView2.Navigate('about:blank')}
 plannerView
})
$scan=[IO.File]::ReadAllText((Join-Path $root 'HangarImport\scan.js'))
(part readRows).Add_Click({
 if(!$rsi.CoreWebView2 -or $rsi.Source.AbsoluteUri -notmatch '^https://robertsspaceindustries\.com/(?:[a-z]{2}/)?account/(pledges|buy-back-pledges|buyback|hangar)(/|\?|#|$)'){
 [void][Windows.MessageBox]::Show('Zuerst den RSI-Hangar oder die Rückkaufliste öffnen.');return}
 $script:automatic=$false
 (part readRows).IsEnabled=$false
 $script:deadline=[datetime]::UtcNow.AddSeconds(12)
 [void]$rsi.ExecuteScriptAsync("($scan)().then(rows=>window.chrome.webview.postMessage(rows)).catch(()=>window.chrome.webview.postMessage([]))")
})
$rsi.Add_CoreWebView2InitializationCompleted({param($sender,$e)
 if(!$e.IsSuccess){[void][Windows.MessageBox]::Show($e.InitializationException.Message);return}
 $core=$sender.CoreWebView2
 $core.Settings.IsPasswordAutosaveEnabled=$false
 $core.Settings.IsGeneralAutofillEnabled=$false
 $core.Add_NavigationCompleted({param($sender,$e)
 if($e.IsSuccess -and $script:site -eq $rsi -and $rsi.Visibility -eq 'Visible' -and $sender.Source -match '^https://robertsspaceindustries\.com/(?:[a-z]{2}/)?account/(pledges|buy-back-pledges|buyback|hangar)(/|\?|#|$)'){
  $script:deadline=[datetime]::UtcNow.AddSeconds(15)
  [void]$rsi.ExecuteScriptAsync("setTimeout(async()=>{try{const rows=await ($scan)();if(rows.length)window.chrome.webview.postMessage(rows)}catch{}},1800)")
  $script:automatic=$true
 }
 })
 $core.Add_WebMessageReceived({param($sender,$e)
 if(!$script:deadline -or $e.Source -notmatch '^https://robertsspaceindustries\.com/(?:[a-z]{2}/)?account/(pledges|buy-back-pledges|buyback|hangar)(/|\?|#|$)'){return}
 $script:deadline=$null;(part readRows).IsEnabled=$true
 $rows=$e.WebMessageAsJson
 if(!$rows.StartsWith('[') -or $rows.Length -gt 400000 -or $rows -eq '[]'){
 [void][Windows.MessageBox]::Show('Keine Einträge erkannt. Details öffnen und erneut prüfen.');return}
 $app.CoreWebView2.PostWebMessageAsJson($rows)
 plannerView
 })
 $core.Add_NavigationStarting({param($sender,$e)
 if($e.Uri -ne 'about:blank' -and $e.Uri -notmatch '^https://([\w-]+\.)*robertsspaceindustries\.com/'){
 $e.Cancel=$true
 if($e.Uri -match '^https://accounts\.google\.com/'){$win.Dispatcher.InvokeAsync([Action]{browserLogin}) | Out-Null}
 }
 })
 $core.Add_SourceChanged({param($sender,$e) (part origin).Text=([uri]$sender.Source).Host})
 $core.Add_NewWindowRequested({param($sender,$e)
 $e.Handled=$true
 if($e.IsUserInitiated -and $e.Uri -match '^https://([\w-]+\.)*robertsspaceindustries\.com/'){$sender.Navigate($e.Uri)}
 elseif($e.IsUserInitiated){$win.Dispatcher.InvokeAsync([Action]{browserLogin}) | Out-Null}
 })
})
$app.Add_CoreWebView2InitializationCompleted({param($sender,$e)
 if(!$e.IsSuccess){[void][Windows.MessageBox]::Show($e.InitializationException.Message);return}
 $core=$sender.CoreWebView2
 $core.Add_NavigationStarting({param($sender,$e) if($e.Uri.Split('#')[0] -ne $base -and !$e.Uri.StartsWith('blob:')){$e.Cancel=$true}})
 $core.Add_NewWindowRequested({param($sender,$e)
 $e.Handled=$true
 if($e.Uri -match '^https://(([\w-]+\.)*robertsspaceindustries\.com|(www\.)?mmopixel\.com)/'){showShop $e.Uri}
 elseif($e.Uri -match '^https://(openhangar\.space|github\.com|app\.openhangar\.space)/'){[void][Diagnostics.Process]::Start([string]$e.Uri)}
 })
 $core.Add_WebMessageReceived({param($sender,$e)
 if($e.Source.Split('#')[0] -ne $base){return}
 switch($e.TryGetWebMessageAsString()){
 'login'{openRsi 'en/connect'}
 'mmo'{showShop 'https://www.mmopixel.com/'}
 'hangar'{openRsi 'account/pledges'}
 'buyback'{openRsi 'account/buy-back-pledges'}
 'galaxy'{openRsi 'en/pledge/ships/galaxy/Galaxy'}
 }
 })
})
$app.Source=[uri]$url
$reader=[IO.StreamReader]::new([Console]::OpenStandardInput())
$script:line=$reader.ReadLineAsync()
$t=[Windows.Threading.DispatcherTimer]::new()
$t.Interval=[timespan]::FromMilliseconds(180)
$t.Add_Tick({
 if($script:deadline -and [datetime]::UtcNow -gt $script:deadline){
 $script:deadline=$null;(part readRows).IsEnabled=$true
 if(!$script:automatic){[void][Windows.MessageBox]::Show('RSI-Seite konnte nicht gelesen werden.')}
 }
 if($script:line.IsCompleted){
 $lineValue=$script:line.Result
 if($null -eq $lineValue){$t.Stop();$win.Close();return}
 $script:line=$reader.ReadLineAsync()
 if(($lineValue.StartsWith('#ship=') -or $lineValue -eq '#updates') -and $app.CoreWebView2){plannerView;$app.CoreWebView2.PostWebMessageAsString($lineValue)}
 $win.Show();if($win.WindowState -eq 'Minimized'){$win.WindowState='Normal'};[void]$win.Activate()
 }
})
$t.Start()
$win.Add_Closed({$t.Stop();$app.Dispose();$rsi.Dispose();$mmo.Dispose();[Windows.Threading.Dispatcher]::ExitAllFrames()})
[Windows.Threading.Dispatcher]::Run()
}catch{
 [void][Windows.MessageBox]::Show("Desktop-Start fehlgeschlagen. Internet und WebView2 Runtime prüfen. Details in desktop.log. "+$_.Exception.Message,'CCU Fleet Planner')
 throw
}
