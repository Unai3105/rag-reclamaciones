# Equivalente a `make test` y `make lint` en Windows.
$ErrorActionPreference = "Stop"
$py = Join-Path $PSScriptRoot "..\.venv\Scripts\python.exe"
& $py -m ruff check .
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $py -m pytest
exit $LASTEXITCODE
