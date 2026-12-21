$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Start-Process -WindowStyle Hidden -FilePath "uv" -ArgumentList "run","uvicorn","code_review_agent.main:app","--host","127.0.0.1","--port","8000" -WorkingDirectory "$root/apps/api"
Set-Location "$root/apps/web"
pnpm dev

