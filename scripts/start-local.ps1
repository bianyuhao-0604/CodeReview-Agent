$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$runtime = Join-Path $env:USERPROFILE ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$api = $null
if (Test-Path "$root/apps/api/.venv/Scripts/python.exe") {
    $api = Start-Process -FilePath "$root/apps/api/.venv/Scripts/python.exe" -ArgumentList "-m","uvicorn","code_review_agent.main:app","--host","127.0.0.1","--port","8000" -WorkingDirectory $root -WindowStyle Hidden -PassThru
} elseif ((Test-Path "$root/.deps/fastapi") -and (Test-Path $runtime)) {
    $env:PYTHONPATH = "$root/.deps;$root/apps/api/src"
    $api = Start-Process -FilePath $runtime -ArgumentList "-m","uvicorn","code_review_agent.main:app","--host","127.0.0.1","--port","8000" -WorkingDirectory $root -WindowStyle Hidden -PassThru
} elseif (Get-Command uv -ErrorAction SilentlyContinue) {
    $api = Start-Process -FilePath "uv" -ArgumentList "run","uvicorn","code_review_agent.main:app","--host","127.0.0.1","--port","8000" -WorkingDirectory "$root/apps/api" -WindowStyle Hidden -PassThru
} else {
    throw "Install Python 3.11+, uv and pnpm using the README."
}
try {
    Set-Location "$root/apps/web"
    if (-not (Test-Path "node_modules/vite/bin/vite.js")) { pnpm install }
    Write-Host "Open http://127.0.0.1:5173 in your browser."
    node node_modules/vite/bin/vite.js --host 127.0.0.1
} finally {
    if ($api -and -not $api.HasExited) { Stop-Process -Id $api.Id }
}


