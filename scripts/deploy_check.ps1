$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

if (-not (Test-Path -LiteralPath ".\.venv\Scripts\python.exe")) {
    throw "Setup has not been completed. Run .\scripts\setup.ps1 first."
}

$env:PYTHONPATH = Join-Path $ProjectRoot "src"
& ".\.venv\Scripts\python.exe" ".\scripts\privacy_audit.py"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& ".\.venv\Scripts\python.exe" ".\scripts\deploy_check.py"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
