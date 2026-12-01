# Create/refresh the SF virtualenv. Paths are derived from the script location,
# so the checkout can live anywhere.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSCommandPath)   # deploy\
$sfRoot = Split-Path -Parent $root                              # repo root
$venv = Join-Path $sfRoot ".venv"
$req = Join-Path $root "requirements-sf-win.txt"

if (-not (Test-Path $venv)) { python -m venv $venv }
$py = Join-Path $venv "Scripts\python.exe"

& $py -m pip install --upgrade "pip" "setuptools>=68,<81" wheel --no-input
& $py -m pip install --no-input -r $req

Write-Host ("venv ready: " + $venv)
