# Instala los modelos reales (los descarga: varios GB). Ejecútalo tú, una vez.
#   1) Ollama (winget) + qwen2.5:7b-instruct
#   2) extra [modelos]: sentence-transformers + embeddings HuggingFace
#   3) pre-descarga BAAI/bge-m3 (embeddings) y BAAI/bge-reranker-v2-m3 (reranker)
# Después: $env:RECL_EMBEDDER="hf"; $env:RECL_RERANKER="cross-encoder" (por defecto; "none" lo desactiva).
$ErrorActionPreference = "Stop"
$raiz = Split-Path $PSScriptRoot -Parent
$py = Join-Path $raiz ".venv\Scripts\python.exe"

if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    winget install --id Ollama.Ollama -e --accept-package-agreements --accept-source-agreements
    Write-Host "Ollama instalado. Si 'ollama' no se encuentra, abre una terminal nueva y repite."
}
ollama pull qwen2.5:7b-instruct

# torch con CUDA (el de PyPI en Windows es solo CPU) y el resto con los pines medidos.
& $py -m pip install -r (Join-Path $raiz "requirements-modelos.txt")
& $py -m pip install -e "$raiz[modelos]" --no-deps
& $py -c @"
from sentence_transformers import CrossEncoder, SentenceTransformer
SentenceTransformer('BAAI/bge-m3')
CrossEncoder('BAAI/bge-reranker-v2-m3')
print('Modelos descargados.')
"@
Write-Host "Listo. Prueba: .\scripts\tareas.ps1 dictamen 'Me cobraron una comisión que no pedí'"
