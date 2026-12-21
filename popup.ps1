$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework
$d=ConvertFrom-Json $env:CLIN_DATA
[xml]$layout=@'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" WindowStyle="None" AllowsTransparency="True" Background="Transparent" ShowInTaskbar="False" ShowActivated="False" Topmost="True" ResizeMode="NoResize" Width="422" SizeToContent="Height" Foreground="#F6F7FA" FontFamily="Segoe UI" FontSize="14">
<Border Background="#0D131C" CornerRadius="15" BorderBrush="#39404A" BorderThickness="1" Padding="19">
<StackPanel>
<DockPanel><Image Name="logo" Width="34" Height="34" Margin="0,0,11,0"/>
<Button Name="dismiss" DockPanel.Dock="Right" Content="×" Background="Transparent" BorderThickness="0" Foreground="#C3CFDA" FontSize="22" Width="28"/>
<StackPanel><TextBlock Foreground="#C9A574" FontWeight="SemiBold">CLIN • CCU Fleet Planner</TextBlock><TextBlock Name="stamp" Foreground="#A1ADBF" FontSize="12"/></StackPanel></DockPanel>
<TextBlock Name="headline" FontWeight="SemiBold" FontSize="20" Margin="0,15,0,11"/>
<Grid Name="details"><Grid.ColumnDefinitions><ColumnDefinition Width="120"/><ColumnDefinition/></Grid.ColumnDefinitions>
<Grid Name="art" Height="84" Width="112" HorizontalAlignment="Left"><Image Name="fallback" Width="52"/><Image Name="ship" Stretch="UniformToFill"/></Grid>
<StackPanel Grid.Column="1"><TextBlock Name="route" FontWeight="SemiBold" TextWrapping="Wrap"/>
<TextBlock Name="relevance" Text="Relevant für deine Wunschflotte" Foreground="#ACB9CA" FontSize="12"/>
<TextBlock Name="saving" Foreground="#72E2AE" FontSize="16" FontWeight="SemiBold" TextWrapping="Wrap" Margin="0,5,0,2"/>
<TextBlock Name="cost" FontSize="12" TextWrapping="Wrap"/></StackPanel></Grid>
<DockPanel><Button Name="later" DockPanel.Dock="Right" Visibility="Collapsed" Content="Später" Width="110" Margin="9,17,0,0" Background="#182639" Foreground="White" BorderThickness="0"/><Button Name="action" Margin="0,17,0,0" Background="#C9A574" BorderThickness="0" Foreground="#10141B" FontWeight="SemiBold" Height="37" Cursor="Hand"/></DockPanel>
</StackPanel></Border></Window>
'@
$window=[Windows.Markup.XamlReader]::Load([System.Xml.XmlNodeReader]::new($layout))
$icon=[Windows.Media.Imaging.BitmapImage]::new([uri](Join-Path $PWD 'CCU_Fleet_Planer.ico'))
$window.FindName('logo').Source=$icon
$window.FindName('fallback').Source=$icon
if($d.img -match '^https://media\.openhangar\.space/[a-zA-Z0-9._/-]+$'){
    $photo=$window.FindName('ship')
    $photo.Add_ImageFailed({$photo.Visibility='Collapsed';$args[1].Handled=$true})
    $photo.Source=[Windows.Media.Imaging.BitmapImage]::new([uri]$d.img)
}
$window.FindName('stamp').Text=$(if($d.demo){'Vorschau · Beispieldaten'}else{'Gerade eben'})
$window.FindName('headline').Text=$d.title
foreach($key in 'route','saving','cost'){$window.FindName($key).Text=$d.$key}
$window.FindName('action').Content=$d.button
$window.FindName('action').Add_Click({$window.Tag='OPEN';$window.Close()})
$window.FindName('dismiss').Add_Click({$window.Close()})
$window.Add_Loaded({
    $area=[Windows.SystemParameters]::WorkArea
    $window.Left=$area.Right-$window.ActualWidth-16
    $window.Top=$area.Bottom-$window.ActualHeight-16
})
if($d.update){
    $window.FindName('details').ColumnDefinitions[0].Width=[Windows.GridLength]::new(0)
    $window.FindName('art').Visibility='Collapsed'
    $window.FindName('relevance').Visibility='Collapsed'
    $window.FindName('saving').Foreground=[Windows.Media.Brushes]::LightGray
    $window.FindName('saving').FontSize=14
    $window.FindName('later').Visibility='Visible'
    $window.FindName('later').Add_Click({$window.Tag='LATER';$window.Close()})
}
$timer=[Windows.Threading.DispatcherTimer]::new()
$timer.Interval=[timespan]::FromSeconds(14)
$timer.Add_Tick({$timer.Stop();$window.Close()})
$timer.Start()
[void]$window.ShowDialog()
Write-Output $window.Tag
