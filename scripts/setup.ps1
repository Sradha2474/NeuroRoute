# One-time setup (Windows PowerShell). Never overwrites existing .env files.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

function Assert-Ok($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed" } }

Set-Location "$root\backend"
if (-not (Test-Path .venv)) {
    if (Get-Command py -ErrorAction SilentlyContinue) { py -3 -m venv .venv } else { python -m venv .venv }
    Assert-Ok "Creating the virtual environment"
}
.\.venv\Scripts\python.exe -c "import sys; sys.exit(sys.version_info < (3, 11))"
Assert-Ok "Python 3.11+ check"
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Assert-Ok "pip install"
if (-not (Test-Path .env)) { Copy-Item .env.example .env }

Set-Location "$root\frontend"
npm ci
Assert-Ok "npm ci"
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Set-Location $root
Write-Host "Setup complete."
