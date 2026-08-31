Set-Location $PSScriptRoot
$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) { & py -3 launcher.py; exit $LASTEXITCODE }
$python = Get-Command python -ErrorAction SilentlyContinue
if ($python) { & python launcher.py; exit $LASTEXITCODE }
$python3 = Get-Command python3 -ErrorAction SilentlyContinue
if ($python3) { & python3 launcher.py; exit $LASTEXITCODE }
Write-Host "Python not found"
Read-Host "Press Enter"
