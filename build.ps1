param([switch]$TestBuild, [string]$PythonExe)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if ($PythonExe) { & $PythonExe prepare.py } else { & py -3.12 prepare.py }
if($LASTEXITCODE){throw "Dependency setup failed"}
New-Item -ItemType Directory -Force dist | Out-Null
Set-Location .build
$files=@('web/lib/net462/Microsoft.Web.WebView2.Core.dll','web/lib/net462/Microsoft.Web.WebView2.WinForms.dll','web/runtimes/win-x64/native/WebView2Loader.dll','web/LICENSE.txt','web/NOTICE.txt')
$screen=(Get-Content -Raw -Encoding UTF8 ..\src\index.html).Replace('/*STYLE*/',(Get-Content -Raw -Encoding UTF8 ..\src\style.css)).Replace('<!--MAP-->',(Get-Content -Raw -Encoding UTF8 ..\src\map.svg)).Replace('/*SCRIPT*/',(Get-Content -Raw -Encoding UTF8 ..\src\app.js))
$reiFiles=Get-ChildItem ..\src\rei -File | Where-Object Extension -In '.py','.txt','.json'
Compress-Archive -LiteralPath ($reiFiles.FullName + (Get-ChildItem ..\docs\licenses -File).FullName) -DestinationPath rei.zip -Force
$screen=$screen.Replace('/*REI_STYLE*/',(Get-Content -Raw -Encoding UTF8 ..\src\rei.css)).Replace('<!--REI-->',(Get-Content -Raw -Encoding UTF8 ..\src\rei.html)).Replace('/*REI_SCRIPT*/',(Get-Content -Raw -Encoding UTF8 ..\src\rei.js))
[IO.File]::WriteAllText("$PSScriptRoot\.build\screen.html",$screen)
Add-Type -AssemblyName System.Drawing
$bmp=[Drawing.Bitmap]::new(128,128)
$g=[Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode='AntiAlias'
$g.Clear([Drawing.ColorTranslator]::FromHtml('#100c09'))
$pen=[Drawing.Pen]::new([Drawing.ColorTranslator]::FromHtml('#ff8025'),4)
$brush=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#38e4ba'))
function Draw-MagiNode([int[]]$coords){
$pts=for($i=0;$i -lt $coords.Length;$i+=2){[Drawing.Point]::new($coords[$i],$coords[$i+1])}
$g.FillPolygon($brush,[Drawing.Point[]]$pts)
$g.DrawPolygon($pen,[Drawing.Point[]]$pts)
}
Draw-MagiNode @(47,9,81,9,91,20,91,38,81,48,47,48,37,38,37,20)
Draw-MagiNode @(7,68,18,56,32,56,56,89,56,109,45,119,18,119,7,108)
Draw-MagiNode @(121,68,110,56,96,56,72,89,72,109,83,119,110,119,121,108)
$ico=[Drawing.Icon]::FromHandle($bmp.GetHicon())
$stream=[IO.File]::Create("$PSScriptRoot\.build\MAGI.ico")
$ico.Save($stream)
$stream.Dispose()
$g.Dispose()
$bmp.Dispose()
$flags=@('/nologo','/target:winexe','/platform:x64','/optimize+','/win32icon:MAGI.ico','/resource:rei.zip,rei','/resource:screen.html,screen','/r:System.Web.Extensions.dll','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/resource:..\assets\sunset.png,sunset','/resource:..\assets\Mincho.ttf,mincho','/resource:..\assets\OFL.txt,Shippori-OFL.txt','/resource:model.zip,model','/resource:..\src\engine.py,engine')
foreach($asset in @('dm-sans-normal.woff2','newsreader-normal.woff2','newsreader-italic.woff2','dm-sans-OFL.txt','newsreader-OFL.txt')){
    $flags+="/resource:..\assets\$asset,$asset"
}
foreach($f in $files){$flags+="/resource:$f,$([IO.Path]::GetFileName($f))"}
$flags+="/r:$($files[0])","/r:$($files[1])"
if(!$TestBuild){$flags+='/out:..\dist\MAGI Control Centre.exe'}else{$flags+='/define:QA','/out:MAGItest.exe'}
& "$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe" @flags ..\src\magi.cs ..\src\services.cs ..\src\assistant.cs ..\src\glass.cs
if($LASTEXITCODE){throw 'Compilation failed'}
if($TestBuild){
    if ($PythonExe) { & $PythonExe -I -B -X utf8 ..\src\rei\setup_rei.py } else { & py -3.12 -I -B -X utf8 ..\src\rei\setup_rei.py }
    if($LASTEXITCODE){throw 'Rei setup failed'}
    Copy-Item ../tests/qa.js qa.js -Force
    $test=Start-Process -FilePath "$PSScriptRoot\.build\MAGItest.exe" -WorkingDirectory "$PSScriptRoot\.build" -WindowStyle Hidden -PassThru
    if(!$test.WaitForExit(90000)){throw "Test build did not finish within 90 seconds"}
    if(!(Test-Path qa.log) -or (Get-Content qa.log -Tail 1) -notmatch 'PASS'){throw 'Inspect .build/qa.log'}
}
Set-Location $PSScriptRoot
