#!/bin/sh
# Démo Linux : venv, installation, diagnostic hors ligne, rapport si une exécution existe.
set -e
cd "$(dirname "$0")/.."
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -e ".[dev]"
.venv/bin/tmender doctor --mode replay
run=$(find results/runs -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort | tail -n 1 || true)
if [ -z "$run" ]; then
  echo "Aucune exécution versionnée. Live : tmender run --config configs/reference.yaml"
  exit 0
fi
id=$(basename "$run")
.venv/bin/tmender report "$id"
echo "Rapport : results/runs/$id/report.html"
echo "Rejeu : tmender run --replay $id --config configs/reference.yaml"
