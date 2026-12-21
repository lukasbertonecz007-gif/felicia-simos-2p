# Windows 10/11, Python 3.13, pyserial 3.5, PyInstaller 6.20. No hardware needed.
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$null=New-Item -ItemType Directory -Force -Path 'build/auto'
function Confirm-FeliciaStep {
    if ($LASTEXITCODE -ne 0) { throw "Chyba při sestavení nebo testu ($LASTEXITCODE)" }
}
python -B -X utf8 -m unittest discover -s tests -p test_trip.py
Confirm-FeliciaStep
python -B -X utf8 -m unittest discover -s tests -p test_road.py
Confirm-FeliciaStep
python -B -X utf8 -m unittest discover -s tests -p test_crank.py
Confirm-FeliciaStep
$assets=(Resolve-Path 'pc').Path
$decoder=(Resolve-Path '../04_Skripty').Path
$profile=(Resolve-Path '../03_Analyzy/RE_2026-12-16/profil_4091cz.json').Path
python -m PyInstaller --noconfirm --onefile --windowed --noupx --log-level WARN --name FeliciaDiag-Sber --distpath "$PSScriptRoot" --specpath build/auto --workpath build/auto/work --paths "$decoder" --add-data "$assets\mapy.json;." --add-data "$profile;." "$assets\autodiag.py"
Confirm-FeliciaStep
$demo='build/auto/test-'+[guid]::NewGuid().ToString('N')
$test=Start-Process -FilePath "$PSScriptRoot\FeliciaDiag-Sber.exe" -WorkingDirectory $PSScriptRoot -ArgumentList @('--demo','--test-output',$demo) -Wait -WindowStyle Hidden -PassThru
if ($test.ExitCode -ne 0) { throw 'Test EXE se nezdařil.' }
$zip=Get-ChildItem -LiteralPath $demo -File -Filter 'UKAZKA_*.zip'
if (@($zip).Count -ne 1) {throw 'Chybí testovací archiv'}
python -B -X utf8 pc/check_trip.py $zip.FullName
Confirm-FeliciaStep
foreach ($mode in @('drive','mix','spark','coolant')) {
    $folder=Join-Path $demo $mode
    $test=Start-Process -FilePath "$PSScriptRoot\FeliciaDiag-Sber.exe" -WorkingDirectory $PSScriptRoot -ArgumentList @('--demo','--mode',$mode,'--test-output',$folder) -Wait -WindowStyle Hidden -PassThru
    if ($test.ExitCode -ne 0) {throw "Selhala ukázka $mode"}
    $zip=Get-ChildItem -LiteralPath $folder -File -Filter 'UKAZKA_*.zip'
    if (@($zip).Count -ne 1) {throw "Chybí testovací archiv $mode"}
    $report=python -B -X utf8 pc/check_trip.py $zip.FullName
    Confirm-FeliciaStep
    $result=$report | ConvertFrom-Json
    if ($result.result -ne 'OK' -or $result.source -ne 'DEMO' -or $result.road_mode -ne $mode -or !$result.road_csv_verified -or !$result.vag_csv_verified) {throw "Chyba kontroly $mode"}
    if ($mode -in @('spark','mix') -and (!$result.timing_csv_verified -or !$result.timing_valid)) {throw "Chybí časování $mode"}
    Write-Output "$mode OK · $($result.samples)"
}
(Get-FileHash -LiteralPath 'FeliciaDiag-Sber.exe').Hash
