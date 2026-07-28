$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

if (-not (Test-Path -LiteralPath ".\.venv\Scripts\python.exe")) {
    throw "Setup has not been completed. Run .\scripts\setup.ps1 first."
}

$env:PYTHONPATH = Join-Path $ProjectRoot "src"
Write-Host "NOC Assurance Copilot: http://localhost:8501"
& ".\.venv\Scripts\python.exe" -m streamlit run app.py
