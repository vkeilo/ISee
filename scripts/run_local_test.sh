#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

conda run -n ISee python -m isee.cli init-db
conda run -n ISee python -m isee.cli import testurl_list.txt
conda run -n ISee python -m isee.cli capture --all
conda run -n ISee python -m isee.cli auto-activate --all
conda run -n ISee python -m isee.cli monitor
