param([string]$Scenario="ui-mobile",[string]$Output)
if (-not $Output) { throw "Provide a new output directory inside the repository data folder." }
$root=Split-Path -Parent $PSScriptRoot
$target=[IO.Path]::GetFullPath((Join-Path $root $Output))
$allowed=[IO.Path]::GetFullPath((Join-Path $root "data"))+[IO.Path]::DirectorySeparatorChar
if (-not $target.StartsWith($allowed,[StringComparison]::OrdinalIgnoreCase) -or (Test-Path $target)) { throw "Choose a new directory under data." }
$env:PYTHONPATH=Join-Path $root "apps/api/src"
& "$root/apps/api/.venv/Scripts/python.exe" -c 'import sys; from pathlib import Path; from code_review_agent.repair import scenarios,source_snapshot,write_snapshot; write_snapshot(Path(sys.argv[2]),source_snapshot(scenarios()[sys.argv[1]]))' $Scenario $target


