# Equivalente a Makefile en Windows: .\scripts\tareas.ps1 <setup|test|lint|corpus|ingest|retrieval|eval|tabla|search|dictamen|api|ui> [args]
param(
    [Parameter(Mandatory = $true)][string]$Tarea,
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Resto
)
$ErrorActionPreference = "Stop"
$raiz = Split-Path $PSScriptRoot -Parent
$py = Join-Path $raiz ".venv\Scripts\python.exe"
Set-Location $raiz
switch ($Tarea) {
    "setup" {
        if (-not (Test-Path $py)) { python -m venv .venv }
        & $py -m pip install -r requirements.lock
        & $py -m pip install -e . --no-deps
    }
    "test" { & $py -m pytest @Resto }
    "lint" { & $py -m ruff check . }
    "corpus" { & $py scripts/descargar_corpus.py }
    "ingest" { & $py -m reclamaciones.cli ingest }
    "retrieval" { & $py eval/retrieval.py @Resto }
    "eval" { & $py eval/run_eval.py @Resto }
    "tabla" { & $py eval/tabla.py @Resto }
    "search" { & $py -m reclamaciones.cli search @Resto }
    "dictamen" { & $py -m reclamaciones.cli dictamen @Resto }
    "api" { & $py -m uvicorn reclamaciones.api:app --host 127.0.0.1 --port 8000 }
    "ui" {
        Write-Host "Interfaz en http://127.0.0.1:8000"
        & $py -m uvicorn reclamaciones.api:app --host 127.0.0.1 --port 8000
    }
    default { Write-Error "Tarea desconocida: $Tarea"; exit 2 }
}
exit $LASTEXITCODE
