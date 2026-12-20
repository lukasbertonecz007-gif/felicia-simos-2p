param([switch]$OnlyPC)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Test-ProcessResult {
    if ($LASTEXITCODE -ne 0) { throw "Předchozí krok selhal ($LASTEXITCODE)" }
}
$null=New-Item -ItemType Directory -Force -Path 'build','balicek','balicek/Firmware_ESP32C3'
python -B -X utf8 prepare.py
Test-ProcessResult
if (-not $OnlyPC) {
    g++ -std=c++17 -Wall -Wextra -Werror -Itests tests/firmware_test.cpp -o build/fw-test.exe
    Test-ProcessResult
    & '.\build\fw-test.exe'
    Test-ProcessResult
    arduino-cli compile --fqbn 'esp32:esp32:esp32c3:CDCOnBoot=cdc,FlashSize=4M,PartitionScheme=default' --jobs 4 --build-path "$PSScriptRoot\build\c3" --output-dir "$PSScriptRoot\build\images" '.\esp32\FeliciaLogC3'
    Test-ProcessResult
}
python -B -X utf8 -m unittest discover -s tests -p "test_*.py"
Test-ProcessResult
$assets = (Resolve-Path 'pc').Path
$decoder = (Resolve-Path '../04_Skripty').Path
$profile = (Resolve-Path '../03_Analyzy/RE_2026-12-16/profil_4091cz.json').Path
python -m PyInstaller --noconfirm --onefile --console --noupx --log-level WARN --name FeliciaLog --specpath build --distpath balicek --workpath build/package --paths "$decoder" --add-data "$assets\index.html;." --add-data "$assets\mapy.json;." --add-data "$profile;." "$assets\felicia.py"
Test-ProcessResult
Copy-Item -LiteralPath 'build/images/FeliciaLogC3.ino.merged.bin' -Destination 'balicek/Firmware_ESP32C3/FeliciaLogC3.merged.bin'
$null=New-Item -ItemType Directory -Force -Path 'balicek/Firmware_ESP32C3/FeliciaLogC3'
Copy-Item -LiteralPath 'esp32/FeliciaLogC3/FeliciaLogC3.ino','esp32/FeliciaLogC3/FeliciaRead.h' -Destination 'balicek/Firmware_ESP32C3/FeliciaLogC3'
Copy-Item -LiteralPath 'README.md' -Destination 'balicek/START.md'
Copy-Item -LiteralPath 'README.md' -Destination 'balicek/START.txt'
Get-ChildItem 'balicek' -Recurse -File | Where-Object Name -ne 'SHA256.txt' | Sort-Object FullName | ForEach-Object {
    $relative=$_.FullName.Substring((Resolve-Path 'balicek').Path.Length+1)
    (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash+'  '+$relative
} | Set-Content -LiteralPath 'balicek/SHA256.txt' -Encoding ascii
Compress-Archive -Path 'balicek/*' -DestinationPath 'FeliciaLog-C3.zip' -Force
