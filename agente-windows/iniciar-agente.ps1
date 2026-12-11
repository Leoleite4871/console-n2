$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$env:AGENTE_TOKEN = (Get-Content ".\seguranca\token.txt" -Raw).Trim()

if ([string]::IsNullOrWhiteSpace($env:AGENTE_TOKEN)) {
    throw "Token do agente indisponivel."
}

& ".\.venv\Scripts\python.exe" -m uvicorn agente:app --host 192.168.56.1 --port 8765 --no-proxy-headers --ssl-certfile ".\seguranca\agente.crt" --ssl-keyfile ".\seguranca\agente.key"
