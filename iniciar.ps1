$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$frontend = Join-Path $PSScriptRoot 'web\dist\index.html'

if (-not (Test-Path -LiteralPath $python)) {
    throw 'Ambiente Python ausente. Siga a instalação no README.'
}
if (-not (Test-Path -LiteralPath $frontend)) {
    throw 'Frontend ainda não compilado. Execute npm.cmd run build na pasta web.'
}

Push-Location $PSScriptRoot
try {
    New-Item -ItemType Directory -Path '.local' -Force | Out-Null
    & $python -m uvicorn app.api:app --app-dir backend --host 127.0.0.1 --port 8765 --log-config backend/logging.json
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
