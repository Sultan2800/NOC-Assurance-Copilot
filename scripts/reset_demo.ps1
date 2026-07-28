$ErrorActionPreference = "Stop"
$ProjectRoot = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path
Set-Location -LiteralPath $ProjectRoot
$RuntimeDir = (Resolve-Path -LiteralPath (Join-Path $ProjectRoot "data\runtime")).Path
$Database = Join-Path $RuntimeDir "demo.db"

if ((Split-Path -Parent $Database) -ne $RuntimeDir) {
    throw "Refusing reset: runtime database resolved outside the intended directory."
}
if (Test-Path -LiteralPath $Database) {
    Remove-Item -LiteralPath $Database -Force
}

$env:PYTHONPATH = Join-Path $ProjectRoot "src"
& ".\.venv\Scripts\python.exe" -m noc_assurance.synthetic.generator
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& ".\.venv\Scripts\python.exe" -c "from noc_assurance.repositories import StateRepository; from noc_assurance.config import ROOT; StateRepository(ROOT / 'data' / 'runtime' / 'demo.db'); print('Demo reset complete')"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
