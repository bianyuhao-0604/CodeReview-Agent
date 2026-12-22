param([int]$Port = 8765, [switch]$NoBrowser, [string]$DockerWslDistro = '')
$ErrorActionPreference = 'Stop'
if ($DockerWslDistro) { $env:REVIEW_DOCKER_WSL_DISTRO = $DockerWslDistro }
$root = Split-Path -Parent $PSScriptRoot
$web = Join-Path $root 'apps/web'
$runtime = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies'
$nodeCommand = Get-Command node.exe -ErrorAction SilentlyContinue
$nodePath = if ($nodeCommand) { $nodeCommand.Source } else { Join-Path $runtime 'node/bin/node.exe' }
if (-not (Test-Path -LiteralPath $nodePath)) { throw 'Node.js not found. Install Node.js first.' }
$env:Path = "$(Split-Path -Parent $nodePath);$env:Path"
$python = Join-Path $root 'apps/api/.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    $python = Join-Path $runtime 'python/python.exe'
    if (-not (Test-Path -LiteralPath $python) -or -not (Test-Path "$root/.deps")) { throw 'Install Python dependencies with uv sync in apps/api first.' }
    $env:PYTHONPATH = "$root/.deps;$root/apps/api/src"
}
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $Port)
try { $listener.Start() } catch { throw "Port $Port is already in use. Choose another free port with -Port." } finally { $listener.Stop() }
$api = $null
Push-Location $web
try {
    if (-not (Test-Path 'node_modules/vite/bin/vite.js')) { pnpm install --frozen-lockfile; if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' } }
    & $nodePath node_modules/typescript/bin/tsc --noEmit
    if ($LASTEXITCODE -ne 0) { throw 'TypeScript validation failed.' }
    & $nodePath node_modules/vite/bin/vite.js build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
    $logs = Join-Path $root "data/local-launch/$Port"
    New-Item -ItemType Directory -Force -Path $logs | Out-Null
    $api = Start-Process -FilePath $python -ArgumentList '-m','uvicorn','code_review_agent.local_app:app','--host','127.0.0.1','--port',"$Port" -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput "$logs/server.out.log" -RedirectStandardError "$logs/server.err.log"
    $url = "http://127.0.0.1:$Port"
    $ready = $false
    for ($i = 0; $i -lt 40; $i++) {
        if ($api.HasExited) { break }
        try { $response = Invoke-WebRequest -Uri "$url/health" -UseBasicParsing -TimeoutSec 1; if ($response.StatusCode -eq 200) { $ready = $true; break } } catch { }
        Start-Sleep -Milliseconds 500
    }
    if (-not $ready) { Get-Content "$logs/server.err.log" -Tail 30; throw 'Server failed to start.' }
    Write-Host "CodeReview Agent: $url" -ForegroundColor Green
    Write-Host 'Press Ctrl+C to stop the server.'
    if (-not $NoBrowser) { Start-Process $url }
    Wait-Process -Id $api.Id
} finally {
    if ($api -and -not $api.HasExited) { Stop-Process -Id $api.Id }
    Pop-Location
}
