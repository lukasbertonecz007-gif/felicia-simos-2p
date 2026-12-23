param([string]$WebViewPackage="$env:USERPROFILE\.nuget\packages\microsoft.web.webview2\1.0.2739.15")
$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
 $csc=Get-ChildItem "$env:ProgramFiles\dotnet\sdk\*\Roslyn\bincore\csc.dll" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
 $fx="\Microsoft.NET\Framework64\v4.0.30319"
 $fw=Join-Path $env:WINDIR $fx
 $wv=Join-Path $WebViewPackage 'lib\net462'
 if (!(Test-Path "$wv\Microsoft.Web.WebView2.Core.dll")){throw 'NuGet Microsoft.Web.WebView2 1.0.2739.15 is required.'}
 python -B -X utf8 src/prepare.py
 if($LASTEXITCODE){throw 'Catalogue preparation failed'}
 $exe="Simos 2P Map Editor.exe"
 $opts=@("/nologo","/noconfig","/nostdlib+","/optimize+","/deterministic+","/target:winexe","/platform:x64","/utf8output","/codepage:65001","/out:build\$exe","/win32icon:build\app.ico","/win32manifest:src\app.manifest")
 foreach($ref in 'mscorlib','System','System.Core','System.Windows.Forms','System.Drawing','System.Web.Extensions','System.IO.Compression','System.IO.Compression.FileSystem','System.Xml','System.Net.Http'){$opts+="/reference:$fw\$ref.dll"}
 foreach($id in 'Core','WinForms'){
   $name="Microsoft.Web.WebView2.$id"
   $opts+="/reference:$wv\$name.dll"
   $opts+="/resource:$wv\$name.dll,$name"
 }
 $opts+="/resource:$WebViewPackage\runtimes\win-x64\native\WebView2Loader.dll,loader"
 $opts+='/resource:build\app.html,app','/resource:build\refs.json,refs','/resource:build\ranges.txt,ranges','src\Program.cs'
 dotnet $csc.FullName @opts
 if($LASTEXITCODE){throw 'Compilation failed'}
 Copy-Item -LiteralPath "build\$exe" -Destination $exe -Force
 Get-FileHash -LiteralPath $exe
} finally {Pop-Location}
