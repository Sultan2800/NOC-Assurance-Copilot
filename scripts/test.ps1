$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

if (-not (Test-Path -LiteralPath ".\.venv\Scripts\python.exe")) {
    throw "Setup has not been completed. Run .\scripts\setup.ps1 first."
}

$Python = ".\.venv\Scripts\python.exe"
$env:PYTHONPATH = Join-Path $ProjectRoot "src"

function Invoke-CheckedPython {
    param([string[]]$Arguments)
    & $Python @Arguments
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

Invoke-CheckedPython @("scripts/privacy_audit.py")
Invoke-CheckedPython @("-m", "pytest")
Invoke-CheckedPython @("-m", "pytest", "--cov=noc_assurance", "--cov-report=term-missing")
Invoke-CheckedPython @("-m", "ruff", "check", ".")
Invoke-CheckedPython @("-m", "ruff", "format", "--check", ".")
Invoke-CheckedPython @("-m", "mypy", "src")
