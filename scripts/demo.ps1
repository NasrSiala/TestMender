# Démo Windows : venv, installation, diagnostic hors ligne, rapport si une exécution existe.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path .venv)) {
    python -m venv .venv
}
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\tmender doctor --mode replay

$runs = Get-ChildItem results\runs -Directory -ErrorAction SilentlyContinue | Sort-Object Name
if (-not $runs) {
    Write-Output "Aucune exécution versionnée. Live : tmender run --config configs/reference.yaml"
    exit 0
}
$latest = $runs[-1].Name
.\.venv\Scripts\tmender report $latest
Write-Output "Rapport : results/runs/$latest/report.html"
Write-Output "Rejeu : tmender run --replay $latest --config configs/reference.yaml"
