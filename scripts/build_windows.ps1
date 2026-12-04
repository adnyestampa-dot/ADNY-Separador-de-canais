param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
Push-Location (Join-Path $taskRoot 'Interface')
try {
    & $Python -m PyInstaller --noconfirm --distpath '../dist' --workpath '../build/pyinstaller' separador_canais.spec
    if ($LASTEXITCODE -ne 0) { throw 'O build do aplicativo falhou.' }
} finally { Pop-Location }
