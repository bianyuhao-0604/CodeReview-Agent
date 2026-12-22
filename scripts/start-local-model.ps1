param([string]$ModelDirectory = 'D:\models\qwen2.5-1.5b', [string]$PythonPath = '', [int]$Port = 8015, [string]$ModelAlias = 'qwen2.5-1.5b-local')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not $PythonPath) {
    $candidate = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($candidate) { $PythonPath = $candidate.Source }
    else { $PythonPath = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python311/python.exe' }
}
if (-not (Test-Path -LiteralPath $PythonPath)) { throw 'Provide -PythonPath to an environment with PyTorch and Transformers.' }
if (-not (Test-Path -LiteralPath $ModelDirectory)) { throw 'Provide an existing Hugging Face model directory.' }
$deps = Join-Path $root 'data/local-model-deps'
if (Test-Path -LiteralPath $deps) { $env:PYTHONPATH = $deps }
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
& $PythonPath (Join-Path $root 'scripts/serve_local_model.py') --model-dir $ModelDirectory --port $Port --alias $ModelAlias --threads 6
if ($LASTEXITCODE -ne 0) { throw 'Model service failed.' }
