$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (-not (Test-Path .venv/Scripts/python.exe)) {
    py -3.12 -m venv .venv
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
& .venv/Scripts/python.exe -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& .venv/Scripts/python.exe -m pip install -r requirements-ml.txt -r requirements-dev.txt
exit $LASTEXITCODE
